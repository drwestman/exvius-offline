"""Read-only preparation inputs, isolated from engine bindings and state repair."""
import concurrent.futures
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
from revival_late_summons import LATE_JP_BANNER_IDS, load_banners as load_late_banners
from revival_summons import HERE
from ios_server import native_tables as rules, table_codec
from ios_server.native_text import SHIPPED_TEXT_TABLES, plan
from ios_server.queries import _saved
from ios_server.native_registry import registered

DOCUMENTS = ('content/revival_bundles.json', 'content/exbonus_text.json', 'battle_names.json', 'colosseum_names.json',
             'content/ios_text_items.json', 'event_archive.json', 'content/permanent_shops.json',
             'content/event_shops.json', 'gacha_deals.json')

_PRIMARY_BANNER_FILES = (
    'gacha_catalogue.json',
    'gacha_community.json',
    'gacha_named.json',
    'gacha_authored.json',
    'gacha_deals.json',
    'gacha_standard.json',
)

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

_ALL_INPUT_TABLES = frozenset(table.name for table in rules.INPUT_TABLES)
_HASH_CHUNK_BYTES = 1024 * 1024
HASH_WORKERS = 4


@dataclass(frozen=True)
class InspectedInputs:
    """Read-only native table inspection result with bounded raw table retention."""
    retained_sources: dict
    provenance: dict
    fingerprint: str
    context: dict
    labels: dict


@dataclass(frozen=True)
class VerifiedInputs:
    """Read-only snapshot-verification result; labels is None on a verified provenance hit."""
    retained_sources: dict
    provenance: dict
    fingerprint: str
    context: dict
    labels: dict | None


@dataclass(frozen=True)
class HashTarget:
    """Containment-checked file target for read-only streaming SHA-256/MD5 hashing."""
    path: Path
    root: Path
    error_label: str
    with_md5: bool = False


@dataclass(frozen=True)
class FileHashResult:
    """Full-content digest and byte size computed from streaming reads."""
    sha256: str
    md5: str | None = None
    size: int = 0


class TableFileHasher(Protocol):
    """Narrow CQRS read-only contract for computing one input file's content digests."""

    def hash_file(self, target: HashTarget) -> FileHashResult:
        ...


@dataclass(frozen=True)
class StreamingTableFileHasher:
    """Default bounded-buffer SHA-256/MD5 hasher with pre-open containment validation."""

    chunk_size: int = _HASH_CHUNK_BYTES

    def __post_init__(self):
        if type(self.chunk_size) is not int or self.chunk_size < 1:
            raise ValueError('Invalid native input hash chunk size')

    def hash_file(self, target: HashTarget) -> FileHashResult:
        if not target.path.resolve().is_relative_to(target.root.resolve()):
            raise ValueError(target.error_label)
        if not target.with_md5:
            with target.path.open('rb') as stream:
                return FileHashResult(sha256=hashlib.file_digest(stream, 'sha256').hexdigest())
        sha = hashlib.sha256()
        md5 = hashlib.md5()
        size = 0
        with target.path.open('rb') as stream:
            for block in iter(lambda: stream.read(self.chunk_size), b''):
                sha.update(block)
                md5.update(block)
                size += len(block)
        return FileHashResult(sha256=sha.hexdigest(), md5=md5.hexdigest(), size=size)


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


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _drain_pending(pending):
    for remaining in pending:
        remaining.cancel()
    if pending:
        concurrent.futures.wait(pending)


def _hash_batch(targets: list[HashTarget], hasher: TableFileHasher) -> list[FileHashResult]:
    """Hash input targets in a bounded 4-worker sliding window, preserving input order."""
    if not targets:
        return []
    if len(targets) == 1:
        return [hasher.hash_file(targets[0])]
    results: list[FileHashResult | None] = [None] * len(targets)
    max_workers = min(HASH_WORKERS, len(targets))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        pending: dict[concurrent.futures.Future[FileHashResult], int] = {}
        iterator = enumerate(targets)
        first_error: BaseException | None = None
        try:
            for _ in range(max_workers):
                index, target = next(iterator)
                pending[executor.submit(hasher.hash_file, target)] = index
            while pending:
                done, _ = concurrent.futures.wait(
                    pending, return_when=concurrent.futures.FIRST_COMPLETED
                )
                for future in done:
                    index = pending.pop(future)
                    try:
                        results[index] = future.result()
                    except BaseException as exc:
                        if first_error is None:
                            first_error = exc
                if first_error is not None:
                    raise first_error
                while len(pending) < max_workers:
                    nxt = next(iterator, None)
                    if nxt is None:
                        break
                    index, target = nxt
                    pending[executor.submit(hasher.hash_file, target)] = index
        except BaseException:
            _drain_pending(pending)
            raise
    return [result for result in results if result is not None]


def _banner_source_targets(banner_root: Path, here_resolved: Path) -> list[tuple[str, HashTarget]]:
    """Enumerate and containment-check all primary and supplemental banner JSON sources."""
    banner_base = banner_root.resolve()
    targets: list[tuple[str, HashTarget]] = []
    for filename in _PRIMARY_BANNER_FILES:
        if filename == 'gacha_deals.json':
            if banner_base == here_resolved:
                continue
            key = 'banners/gacha_deals.json'
        else:
            key = filename
        error_label = 'Summon metadata escapes the server content tree: ' + filename
        path = banner_base / filename
        if not path.resolve().is_relative_to(banner_base):
            raise ValueError(error_label)
        targets.append((key, HashTarget(path=path, root=banner_base, error_label=error_label)))
    folder = banner_base / 'summon' / 'full'
    if folder.is_symlink() and not folder.resolve().is_relative_to(banner_base):
        raise ValueError('Summon metadata escapes the server content tree: summon/full')
    if folder.is_dir():
        if not folder.resolve().is_relative_to(banner_base):
            raise ValueError('Summon metadata escapes the server content tree: summon/full')
        for bid in LATE_JP_BANNER_IDS:
            relative = f'summon/full/{bid}.json'
            error_label = 'Summon metadata escapes the server content tree: ' + relative
            path = banner_base / relative
            if not path.resolve().is_relative_to(banner_base):
                raise ValueError(error_label)
            targets.append((relative, HashTarget(path=path, root=banner_base, error_label=error_label)))
    return targets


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


def _decode_shipped_entries(raw: bytes, key: str, reader: table_codec.MasterPayloadReader) -> dict[str, str]:
    entries = {}
    for line in reader.read_text_records(raw, key):
        entry_key, _, rest = line.partition('^')
        if '^' not in rest:
            entries[entry_key] = rest
        else:
            value = ''
            for part in rest.split('^'):
                if part:
                    value = part
                    break
            entries[entry_key] = value
    return entries


def _scan_sources(
    config,
    *,
    retain_tables=frozenset(),
    payload_reader: table_codec.MasterPayloadReader | None = None,
    table_hasher: TableFileHasher | None = None,
    read_labels: bool = True,
):
    """Validate containment, read required inputs, and concurrently hash all remaining files."""
    retain = frozenset(retain_tables)
    reader = table_codec if payload_reader is None else payload_reader
    hasher = StreamingTableFileHasher() if table_hasher is None else table_hasher
    env = config.engine_environment()
    roots = list(dict.fromkeys(Path(env[key]) for key in ('CDN_OVERLAY', 'CDN_ROOT')))
    retained_sources: dict = {}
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
    table_meta: dict[str, tuple[int, str]] = {}
    table_sha: dict[str, str] = {}
    hash_targets: list[HashTarget] = []
    hash_slots: list[tuple[str, str, tuple[str, str] | None]] = []

    for table in rules.INPUT_TABLES:
        if table.localized:
            continue
        base, path, rel_path = _locate_table(roots, folders, config.data, table, latest)
        table_meta[table.name] = (base, rel_path)
        need_bytes = table.name in retain or table.name == rules.INDEX.name or (read_labels and table.name == medal.name)
        if need_bytes:
            raw = path.read_bytes()
            table_sha[table.name] = _sha(raw)
            if table.name == rules.INDEX.name:
                index_raw = raw
            if read_labels and table.name == medal.name:
                medal_raw = raw
            if table.name in retain:
                retained_sources[table.name] = (base, raw)
            del raw
        else:
            hash_slots.append(('table', table.name, None))
            hash_targets.append(HashTarget(
                path=path,
                root=config.data,
                error_label='Native table source escapes shared data: ' + str(path),
                with_md5=False,
            ))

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
        table_meta[table.name] = (base, rel_path)
        expected_size, expected_md5 = localized_expected[table.name]
        need_shipped = read_labels and table.name in SHIPPED_TEXT_TABLES
        if need_shipped or table.name in retain:
            raw = path.read_bytes()
            table_sha[table.name] = _sha(raw)
            size, md5 = len(raw), hashlib.md5(raw).hexdigest()
            if str(size) != expected_size or md5 != expected_md5:
                raise ValueError('English source checksum disagrees with localized index: ' + table.name)
            if need_shipped:
                shipped[table.name] = _decode_shipped_entries(raw, table.key, reader)
            if table.name in retain:
                retained_sources[table.name] = (base, raw)
            del raw
        else:
            hash_slots.append(('table', table.name, (expected_size, expected_md5)))
            hash_targets.append(HashTarget(
                path=path,
                root=config.data,
                error_label='Native table source escapes shared data: ' + str(path),
                with_md5=True,
            ))

    unregistered = []
    for name in unregistered_candidates:
        if name not in rules.CLIENT_REGISTRY['unregistered_localized']:
            raise ValueError('Unmapped localized index entry: ' + str(name))
        unregistered.append(name)

    from revival_update import document as update_document, settings as update_settings
    data = _saved(config) or {}
    update = update_settings(data)
    here_resolved = HERE.resolve()
    documents: dict = {}
    doc_sha: dict[str, str] = {}
    for name in DOCUMENTS:
        path = HERE / name
        error_label = 'Native metadata escapes the server content tree: ' + name
        if not path.resolve().is_relative_to(here_resolved):
            raise ValueError(error_label)
        if read_labels:
            raw = path.read_bytes()
            documents[name] = json.loads(raw)
            doc_sha[name] = _sha(raw)
        else:
            hash_slots.append(('document', name, None))
            hash_targets.append(HashTarget(path=path, root=here_resolved, error_label=error_label))

    banner_targets = _banner_source_targets(revival_summons.HERE, here_resolved)
    for key, target in banner_targets:
        hash_slots.append(('document', key, None))
        hash_targets.append(target)

    hash_results = _hash_batch(hash_targets, hasher)
    for (kind, name, localized_check), result in zip(hash_slots, hash_results, strict=True):
        if kind == 'table':
            if localized_check is not None:
                expected_size, expected_md5 = localized_check
                if str(result.size) != expected_size or result.md5 != expected_md5:
                    raise ValueError('English source checksum disagrees with localized index: ' + name)
            table_sha[name] = result.sha256
        else:
            doc_sha[name] = result.sha256

    records = {
        table.name: {
            'path': table_meta[table.name][1],
            'version': table_meta[table.name][0],
            'sha256': table_sha[table.name],
        }
        for table in rules.INPUT_TABLES
    }
    document_records = {name: doc_sha[name] for name in DOCUMENTS}
    for key, _ in banner_targets:
        document_records[key] = doc_sha[key]

    saved = revival_economy.settings(data)
    policy = {'source': 'campaign' if saved is not None else 'provisional', 'slot': config.slot,
              'settings': saved if saved is not None else revival_economy.defaults()}
    partial_context = {
        'economy': policy,
        'coverage': {
            'registered': len(registrations),
            'masters': sum(not t.localized for t in rules.TABLES),
            'english': len(localized),
            'unregistered_localized': sorted(unregistered),
        },
    }
    if update:
        from revival_update import HERE as update_root, REVISION as update_revision
        provenance_rows = json.loads((update_root / 'provenance.json').read_bytes())
        for name, checksum in provenance_rows['documents'].items():
            update_document(name)
            document_records['upstream/' + name] = checksum
        partial_context['update'] = {'revision': update_revision, 'settings': update}
    provenance = {
        'tables': records,
        'documents': document_records,
        'registry': {
            'versions': registrations,
            'sha256': _sha(version_raw),
            'definition_sha256': rules.REGISTRY_SHA256,
        },
    }
    return retained_sources, provenance, partial_context, shipped, documents, medal, medal_raw, update


def _collect_inputs(
    config,
    *,
    retain_tables=frozenset(),
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
    table_hasher: TableFileHasher | None = None,
) -> InspectedInputs:
    reader = table_codec if payload_reader is None else payload_reader
    retained_sources, provenance, partial_context, shipped, documents, medal, medal_raw, update = _scan_sources(
        config,
        retain_tables=retain_tables,
        payload_reader=reader,
        table_hasher=table_hasher,
        read_labels=True,
    )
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
    context = {'economy': partial_context['economy'], 'labels': coverage, 'coverage': partial_context['coverage']}
    if 'update' in partial_context:
        context['update'] = partial_context['update']
    raw = json.dumps({'pipeline': rules.PIPELINE_VERSION, 'reference': REVIVAL_COMMIT,
                     'source_root': str(config.data), 'sources': provenance, 'labels': labels, 'preparation': context},
                    sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    return InspectedInputs(retained_sources, provenance, _sha(raw), context, labels)


def inspect_against_snapshot(
    config,
    snapshot_manifest: dict | None,
    *,
    retain_tables=frozenset(),
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
    table_hasher: TableFileHasher | None = None,
) -> VerifiedInputs:
    """Verify full-byte freshness against a verified snapshot manifest, skipping unchanged catalogue parses."""
    can_fast_path = (
        banner_loader is None
        and payload_reader is None
        and isinstance(snapshot_manifest, dict)
        and snapshot_manifest.get('version') in (3, 4, 5, 6)
        and snapshot_manifest.get('pipeline_version') == rules.PIPELINE_VERSION
        and snapshot_manifest.get('reference_commit') == REVIVAL_COMMIT
        and snapshot_manifest.get('source_root') == str(config.data)
        and isinstance(snapshot_manifest.get('sources'), dict)
        and isinstance(snapshot_manifest.get('preparation'), dict)
        and isinstance(snapshot_manifest.get('fingerprint'), str)
        and 'labels' in snapshot_manifest['preparation']
    )
    if can_fast_path:
        retained_sources, provenance, partial_context, *_ = _scan_sources(
            config,
            retain_tables=retain_tables,
            payload_reader=None,
            table_hasher=table_hasher,
            read_labels=False,
        )
        expected_sources = snapshot_manifest['sources']
        expected_prep = snapshot_manifest['preparation']
        sources_match = (
            expected_sources.get('tables') == provenance['tables']
            and expected_sources.get('documents') == provenance['documents']
            and expected_sources.get('registry') == provenance['registry']
        )
        prep_match = (
            expected_prep.get('economy') == partial_context['economy']
            and expected_prep.get('coverage') == partial_context['coverage']
            and expected_prep.get('update') == partial_context.get('update')
            and ('update' in expected_prep) == ('update' in partial_context)
        )
        if sources_match and prep_match:
            context = {'economy': partial_context['economy'], 'labels': expected_prep['labels'],
                       'coverage': partial_context['coverage']}
            if 'update' in partial_context:
                context['update'] = partial_context['update']
            return VerifiedInputs(retained_sources, provenance, snapshot_manifest['fingerprint'], context, None)

    inspected = _collect_inputs(
        config,
        retain_tables=retain_tables,
        banner_loader=banner_loader,
        payload_reader=payload_reader,
        table_hasher=table_hasher,
    )
    return VerifiedInputs(
        inspected.retained_sources,
        inspected.provenance,
        inspected.fingerprint,
        inspected.context,
        inspected.labels,
    )


def inspect(
    config,
    *,
    retain_tables=frozenset(),
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
    table_hasher: TableFileHasher | None = None,
) -> InspectedInputs:
    """Inspect all 364 native tables read-only while retaining raw bytes only for retain_tables."""
    return _collect_inputs(
        config,
        retain_tables=retain_tables,
        banner_loader=banner_loader,
        payload_reader=payload_reader,
        table_hasher=table_hasher,
    )


def collect(
    config,
    *,
    banner_loader: BannerLabelLoader | None = None,
    payload_reader: table_codec.MasterPayloadReader | None = None,
    table_hasher: TableFileHasher | None = None,
):
    """Collect all 364 native source tables for explicit snapshot preparation."""
    inspected = _collect_inputs(
        config,
        retain_tables=_ALL_INPUT_TABLES,
        banner_loader=banner_loader,
        payload_reader=payload_reader,
        table_hasher=table_hasher,
    )
    return (
        inspected.retained_sources,
        inspected.provenance,
        inspected.fingerprint,
        inspected.context,
        inspected.labels,
    )
