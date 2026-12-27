"""Read-only preparation inputs, isolated from engine bindings and state repair."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Protocol

from engine_profile import REVIVAL_COMMIT
from exchange_catalogue import build_catalogue
from reward_tuples import parse
import revival_economy
from revival_daily import text_rows
import revival_summons
from revival_late_summons import load_banners as load_late_banners
from revival_summons import HERE
from ios_server import native_tables as rules, table_codec
from ios_server.native_text import SHIPPED_TEXT_TABLES, plan
from ios_server.queries import _saved
from ios_server.native_registry import registered

DOCUMENTS = ('content/revival_bundles.json', 'content/exbonus_text.json', 'battle_names.json', 'colosseum_names.json',
             'content/ios_text_items.json', 'event_archive.json', 'content/permanent_shops.json',
             'content/event_shops.json', 'gacha_deals.json')

# Upstream v0.1.92/v0.1.93 packs ship these inert mst tables that are absent from
# the stock iOS client's gamedata.xml / CLIENT_REGISTRY.
IGNORED_TOKENS = frozenset({'gJTPrUcS', '5WJ9MQ3n', 'JS1Yuw4I'})

# Contract with native_text.plan(): only these banner/document keys affect F_TEXT_GACHA labels.
_BANNER_LABEL_KEYS = frozenset((
    'banners',
    'id',
    'serve',
    'name',
    'name_override',
    'selection',
    'steps',
    'draws',
    'campaign_identity',
))
_PRUNED = {'__pruned__': None}


@dataclass(frozen=True)
class InspectedInputs:
    """Read-only native table inspection result with bounded raw table retention."""
    retained_sources: dict
    provenance: dict
    fingerprint: str
    context: dict
    labels: dict


class BannerLabelLoader(Protocol):
    """Narrow CQRS read-only contract returning banner label summaries for native_text.plan()."""

    def load(self) -> tuple[dict, ...]:
        ...


def _slim_banner_object(obj):
    """Discard gacha subtrees outside native_text.plan() while keeping dict truthiness."""
    if not obj:
        return obj
    keys = obj.keys()
    if keys.isdisjoint(_BANNER_LABEL_KEYS):
        return _PRUNED
    return {key: obj[key] for key in _BANNER_LABEL_KEYS & keys}


def _summarize_banner(row):
    summary = {'id': row['id']}
    for key in ('name', 'name_override', 'draws'):
        if key in row:
            summary[key] = row[key]
    if 'selection' in row:
        summary['selection'] = bool(row['selection'])
    if 'steps' in row:
        steps = row['steps']
        summary['steps'] = (_PRUNED,) * len(steps) if steps else ()
    return summary


@dataclass(frozen=True)
class SlimBannerLabelLoader:
    """Load the six banner fields read by native_text.plan() without populating revival_summons.catalogue."""

    root: Path | None = None
    updated: bool = False

    def load(self) -> tuple[dict, ...]:
        base = (revival_summons.HERE if self.root is None else self.root).resolve()

        def read_banners(filename):
            path = base / filename
            if not path.resolve().is_relative_to(base):
                raise ValueError('Summon metadata escapes the server content tree: ' + filename)
            raw = path.read_bytes()
            doc = json.loads(raw, object_hook=_slim_banner_object)
            del raw
            return doc['banners']

        by_id = {}
        for name in ('catalogue', 'community', 'named', 'authored'):
            for banner in read_banners(f'gacha_{name}.json'):
                by_id[str(banner['id'])] = banner
        for banner in load_late_banners(base, object_hook=_slim_banner_object):
            by_id[str(banner['id'])] = banner
        try:
            deal_rows = read_banners('gacha_deals.json')
            if (not isinstance(deal_rows, list) or not deal_rows
                    or any(not isinstance(row, dict) or not row.get('id') for row in deal_rows)):
                raise ValueError('expected a nonempty banner list')
            if len({str(row['id']) for row in deal_rows}) != len(deal_rows):
                raise ValueError('duplicate deal IDs')
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'Invalid pinned summon deals: {exc}') from exc
        for banner in deal_rows:
            by_id[str(banner['id'])] = banner
        for banner in read_banners('gacha_standard.json'):
            if banner.get('serve', True):
                by_id.setdefault(str(banner['id']), banner)
        if self.updated:
            from revival_history import apply as apply_history, late_banners
            late = late_banners()
            late_ids = {str(b['id']) for b in late}
            # Mirror revival_summons.catalogue(updated=True): keep Promo Units Summon
            # distinct from checksum-pinned late_banners.json 9700001.
            promo = by_id.get('9700001')
            if promo is not None and promo.get('campaign_identity') == 'offline:promo-units' and '9700001' in late_ids:
                remap_id = '9700999'
                if remap_id in by_id or remap_id in late_ids:
                    raise ValueError('Remapped Promo Units Summon ID collides: ' + remap_id)
                by_id[remap_id] = dict(promo, id=remap_id)
            by_id.update((str(b['id']), b) for b in late)
            apply_history(by_id)
        return tuple(_summarize_banner(row) for row in by_id.values())


_ALL_INPUT_TABLES = frozenset(table.name for table in rules.INPUT_TABLES)
_HASH_CHUNK_BYTES = 1024 * 1024


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _stream_hashes(path: Path, *, with_md5: bool = False) -> tuple[str, str | None, int]:
    if not with_md5:
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest(), None, 0
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    size = 0
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(_HASH_CHUNK_BYTES), b''):
            sha.update(block)
            md5.update(block)
            size += len(block)
    return sha.hexdigest(), md5.hexdigest(), size


def _locate_table(roots, folders, data_root, table, latest, version=None):
    relative = 'localized_texts/en' if table.localized else 'mst'
    filename = f'Ver{version}_{table.token}.dat' if version is not None else None
    for root in roots:
        folder, folder_rel = folders[(root, relative)]
        if version is None:
            base, path = latest.get((root, table.token), (0, None))
        else:
            path = folder / filename
            if not path.exists():
                path = None
            base = version
        if path is not None:
            if path.is_symlink() and not path.resolve().is_relative_to(data_root):
                raise ValueError('Native table source escapes shared data: ' + str(path))
            if base < 1:
                raise ValueError('Native source version must be positive: ' + str(path))
            return base, path, f'{folder_rel}/{path.name}'
    raise ValueError('Missing native source table: ' + table.name + (f' Ver{version}' if version else ''))


def _collect_inputs(
    config,
    *,
    retain_tables=frozenset(),
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
) -> InspectedInputs:
    retain = frozenset(retain_tables)
    reader = table_codec if payload_reader is None else payload_reader
    env = config.engine_environment()
    roots = list(dict.fromkeys(Path(env[key]) for key in ('CDN_OVERLAY', 'CDN_ROOT')))
    retained_sources, records = {}, {}
    version_raw = Path(env['VERSION_TABLE_XML']).read_bytes()
    registrations = registered(version_raw, rules.BY_NAME)
    expected = {'mst': {table.token for table in rules.TABLES if not table.localized},
                'localized_texts/en': {table.token for table in rules.TABLES if table.localized}}
    # Reuse the validation walk for latest master versions. This inventory belongs
    # to one collection only; the next query rescans and rehashes every input.
    folders, latest = {}, {}
    for root in roots:
        for relative, tokens in expected.items():
            folder = root / relative
            if not folder.resolve().is_relative_to(config.data):
                raise ValueError('Native table folder escapes shared data: ' + str(folder))
            folders[(root, relative)] = (folder, str(folder.relative_to(config.data)))
            for path in folder.glob('Ver*_*.dat'):
                match = re.fullmatch(r'Ver([0-9]+)_([A-Za-z0-9]{8})\.dat', path.name)
                if match is None:
                    raise ValueError('Unmapped native table source: ' + str(path))
                if match[2] in IGNORED_TOKENS:
                    continue
                if match[2] not in tokens:
                    raise ValueError('Unmapped native table source: ' + str(path))
                if relative == 'mst':
                    key, version = (root, match[2]), int(match[1])
                    if key not in latest or version > latest[key][0]:
                        latest[key] = (version, path)

    medal = next(table for table in rules.SUPPLEMENTS if not table.localized)
    index_raw = None
    medal_raw = None
    for table in rules.INPUT_TABLES:
        if table.localized:
            continue
        base, path, rel_path = _locate_table(roots, folders, config.data, table, latest)
        need_bytes = table.name in retain or table.name in (rules.INDEX.name, medal.name)
        if need_bytes:
            raw = path.read_bytes()
            sha256 = _sha(raw)
            if table.name == rules.INDEX.name:
                index_raw = raw
            if table.name == medal.name:
                medal_raw = raw
            if table.name in retain:
                retained_sources[table.name] = (base, raw)
            del raw
        else:
            sha256, _, _ = _stream_hashes(path)
        records[table.name] = {'path': rel_path, 'version': base, 'sha256': sha256}

    wanted_localized = {table.name for table in rules.INPUT_TABLES if table.localized}
    localized = {}
    localized_expected = {}
    unregistered_candidates = []
    for row in reader.iter_master_payloads(index_raw, rules.INDEX.key, mode=rules.INDEX.cipher):
        name = row.get('a4hXTIm0')
        if name in wanted_localized:
            value = row.get('00zAYGYS')
            if (name in localized or not isinstance(value, str)
                    or not value.isascii() or not value.isdigit() or int(value) < 1):
                raise ValueError('Invalid English localized version: ' + name)
            localized[name] = int(value)
            localized_expected[name] = (str(row.get('MLOSu5E0')), str(row.get('zptmZGqa')).lower())
        elif name not in rules.BY_NAME and int(row.get('00zAYGYS') or 0) > 0:
            unregistered_candidates.append(name)
    if set(localized) != wanted_localized:
        raise ValueError('Localized text tables are missing from the index: ' + ', '.join(sorted(wanted_localized - localized.keys())))
    del index_raw

    shipped = {}
    for table in rules.INPUT_TABLES:
        if not table.localized:
            continue
        base, path, rel_path = _locate_table(roots, folders, config.data, table, latest, localized[table.name])
        expected_size, expected_md5 = localized_expected[table.name]
        need_shipped = table.name in SHIPPED_TEXT_TABLES
        if need_shipped or table.name in retain:
            raw = path.read_bytes()
            sha256 = _sha(raw)
            size, md5 = len(raw), hashlib.md5(raw).hexdigest()
            if str(size) != expected_size or md5 != expected_md5:
                raise ValueError('English source checksum disagrees with localized index: ' + table.name)
            if need_shipped:
                entries = {}
                for line in reader.read_text_records(raw, table.key):
                    key, _, rest = line.partition('^')
                    if '^' not in rest:
                        entries[key] = rest
                    else:
                        value = ''
                        for part in rest.split('^'):
                            if part:
                                value = part
                                break
                        entries[key] = value
                shipped[table.name] = entries
            if table.name in retain:
                retained_sources[table.name] = (base, raw)
            del raw
        else:
            sha256, md5, size = _stream_hashes(path, with_md5=True)
            if str(size) != expected_size or md5 != expected_md5:
                raise ValueError('English source checksum disagrees with localized index: ' + table.name)
        records[table.name] = {'path': rel_path, 'version': base, 'sha256': sha256}

    unregistered = []
    for name in unregistered_candidates:
        if name not in rules.CLIENT_REGISTRY['unregistered_localized']:
            raise ValueError('Unmapped localized index entry: ' + str(name))
        unregistered.append(name)

    from revival_update import document as update_document, settings as update_settings
    update = update_settings(_saved(config) or {})
    documents, document_records = {}, {}
    for name in DOCUMENTS:
        path = HERE / name
        if not path.resolve().is_relative_to(HERE.resolve()):
            raise ValueError('Native metadata escapes the server content tree: ' + name)
        raw = path.read_bytes()
        documents[name] = json.loads(raw)
        document_records[name] = _sha(raw)
    medal_rows = list(reader.iter_master_payloads(medal_raw, medal.key, mode=medal.cipher))
    del medal_raw
    tickets = sorted({str(ticket) for row in documents['gacha_deals.json']['banners']
                      for ticket in row.get('unit_select_tickets', [])}, key=int)
    _, products, _ = build_catalogue(lambda _: medal_rows,
        {key.rsplit('_', 1)[-1]: value for key, value in shipped['F_TEXT_ITEM_NAME'].items()},
        lambda raw: parse(raw, lambda _: None), permanent_shops=documents['content/permanent_shops.json']['shops'],
        tickets=tickets, event_shops=documents['content/event_shops.json']['shops'])
    loader = (
        SlimBannerLabelLoader(updated=bool(update and update.get('late_banners')))
        if banner_loader is None
        else banner_loader
    )
    labels, coverage = plan(shipped, documents, loader.load(), products, text_rows())
    data = _saved(config) or {}
    saved = revival_economy.settings(data)
    policy = {'source': 'campaign' if saved is not None else 'provisional', 'slot': config.slot,
              'settings': saved if saved is not None else revival_economy.defaults()}
    context = {'economy': policy, 'labels': coverage, 'coverage': {
        'registered': len(registrations), 'masters': sum(not t.localized for t in rules.TABLES),
        'english': len(localized), 'unregistered_localized': sorted(unregistered)}}
    if update:
        from revival_update import HERE as update_root, REVISION as update_revision
        provenance_rows = json.loads((update_root / 'provenance.json').read_bytes())
        for name, checksum in provenance_rows['documents'].items():
            update_document(name)
            document_records['upstream/' + name] = checksum
        context['update'] = {'revision': update_revision, 'settings': update}
    provenance = {'tables': records, 'documents': document_records, 'registry': {
        'versions': registrations, 'sha256': _sha(version_raw), 'definition_sha256': rules.REGISTRY_SHA256}}
    raw = json.dumps({'pipeline': rules.PIPELINE_VERSION, 'reference': REVIVAL_COMMIT,
                     'source_root': str(config.data), 'sources': provenance, 'labels': labels, 'preparation': context},
                    sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    return InspectedInputs(retained_sources, provenance, _sha(raw), context, labels)


def inspect(
    config,
    *,
    retain_tables=frozenset(),
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
) -> InspectedInputs:
    """Inspect all 364 native tables read-only while retaining raw bytes only for retain_tables."""
    return _collect_inputs(
        config,
        retain_tables=retain_tables,
        banner_loader=banner_loader,
        payload_reader=payload_reader,
    )


def collect(
    config,
    *,
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
):
    """Collect all 364 native source tables for explicit snapshot preparation."""
    inspected = _collect_inputs(
        config,
        retain_tables=_ALL_INPUT_TABLES,
        banner_loader=banner_loader,
        payload_reader=payload_reader,
    )
    return (
        inspected.retained_sources,
        inspected.provenance,
        inspected.fingerprint,
        inspected.context,
        inspected.labels,
    )
