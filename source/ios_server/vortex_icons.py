"""Read-only native dungeon-icon dependencies for the upfront Vortex pack."""
import hashlib
import re
from typing import Protocol

from ios_server import cpk, native_tables as rules
from ios_server.table_codec import iter_master_payloads
from ios_server.verified_blob import CHUNK


class CpkOpener(Protocol):
    """Open a contained candidate resource CPK stream without reading all bytes."""
    def __call__(self, relative: str): ...


def _rows(sources, name):
    table = rules.BY_NAME[name]
    return iter_master_payloads(sources[name][1], table.key, mode=table.cipher)


def _hash_stream(stream, size: int) -> str:
    digest, seen = hashlib.sha256(), 0
    while seen <= size:
        block = stream.read(min(CHUNK, size + 1 - seen))
        if not block:
            break
        digest.update(block)
        seen += len(block)
    if seen != size:
        raise ValueError('Vortex source CPK size changed while hashing')
    return digest.hexdigest()


def _read_exact(stream, length: int) -> bytes:
    if length == 0:
        return b''
    chunks, remaining = [], length
    while remaining > 0:
        block = stream.read(remaining)
        if not block:
            raise ValueError('Truncated Vortex source CPK member')
        chunks.append(block)
        remaining -= len(block)
    return chunks[0] if len(chunks) == 1 else b''.join(chunks)


def _record_member(name, entry, blob, record, validate, images, records, remaining, keep_images):
    validate(name, blob)
    if keep_images:
        images[name] = blob
    records[name] = {**record, 'member': entry['FileName'],
                     'member_sha256': hashlib.sha256(blob).hexdigest()}
    del remaining[entry['FileName'].upper()]


def collect(sources, dungeons, present, read, validate, *, keep_images: bool = True, open_cpk: CpkOpener | None = None):
    """Copy available originals, never remap shared icon IDs or synthesize art."""
    icons = {row.get('0HUPxDf1'): row.get('qtkvrS60') for row in _rows(sources, 'F_ICON_MST')}
    names = {icons.get(row.get('0HUPxDf1')) for row in _rows(sources, 'F_DUNGEON_MST')
             if str(row.get('U9iHsau3')) in dungeons}
    names.discard(None)
    names.discard('')
    if any(not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:png|jpe?g)', name) for name in names):
        raise ValueError('Invalid Vortex inner icon filename')
    return collect_from_resources(
        sources, names, present, read, validate,
        keep_images=keep_images, open_cpk=open_cpk,
    )


def _resource_entries(sources, table_name, version_table_name, id_field, directories, suffix):
    entries = []
    for row in _rows(sources, table_name):
        name, directory = row.get('pJ56sAEo', ''), row.get('3LHdc6Qa')
        if directory in directories and name.endswith(suffix):
            entries.append((name, directory, row.get(id_field)))
    wanted_ids = {rid for _, _, rid in entries}
    versions = {}
    for row in _rows(sources, version_table_name):
        rid = row.get(id_field)
        if rid in wanted_ids:
            versions[rid] = (row.get('86SWOBTb', '0'), row.get('OzT5lSz3', '0'))
    return [(name, directory, versions.get(rid, ('0', '0'))) for name, directory, rid in entries]


def collect_from_resources(
    sources, names, present, read, validate, *,
    directories=('area', 'banner'), keep_images: bool = True, open_cpk: CpkOpener | None = None,
):
    """Resolve artwork names from en/common_lang loose files and resource CPKs."""
    remaining = {name.upper(): name for name in names if name.upper() not in present}
    images, records = {}, {}
    # English resources take precedence over common-language artwork. Each read
    # independently retains the configured overlay-before-native precedence.
    resources = _resource_entries(
        sources, rules.RESOURCE.name, rules.VERSIONS.name, '9ZCEWn0z', directories, '.cpk',
    )
    if 'F_RESOURCE_MAP_VERSION_MST_LOCALIZE' in sources and 'F_RESOURCE_MAP_MST' in sources:
        # Map resources also contain indexed/encrypted scene archives. Their flat
        # *_common.cpk companions supply the original menu icons without scene keys.
        resources.extend(_resource_entries(
            sources, 'F_RESOURCE_MAP_MST', 'F_RESOURCE_MAP_VERSION_MST_LOCALIZE',
            'Nnb20keZ', directories, '_common.cpk',
        ))
    resources.sort(key=lambda item: str(item[0]))
    for locale, field_idx in (('en', 0), ('common_lang', 1)):
        for key, name in list(remaining.items()):
            raw, record = read(f'{locale}/sd/area/{name}')
            if raw is not None:
                validate(name, raw)
                if keep_images:
                    images[name] = raw
                records[name] = record
                del remaining[key]
        for name, directory, pair in resources:
            if not remaining:
                break
            if not re.fullmatch(r'[A-Za-z0-9_.-]+\.cpk', name):
                raise ValueError('Invalid Vortex icon source pack name')
            version = pair[field_idx]
            if not isinstance(version, str) or not version.isascii() or not version.isdigit():
                raise ValueError('Invalid Vortex icon source version')
            if int(version) == 0:
                continue
            cpk_rel = f'{locale}/sd/{directory}/Ver{version}_{name}'
            if open_cpk is not None:
                opened = open_cpk(cpk_rel)
                if opened is None:
                    continue
                stream, size, rel_path = opened
                try:
                    header, _, _, entries = cpk.inspect_stream(stream, size, allow_indexed=True)
                    matches, seen_keys = [], set()
                    for entry in entries:
                        key = entry['FileName'].upper()
                        if key in remaining and key not in seen_keys and entry['ExtractSize'] == entry['FileSize']:
                            matches.append(entry)
                            seen_keys.add(key)
                    if not matches:
                        continue
                    stream.seek(0)
                    record = {'path': rel_path, 'sha256': _hash_stream(stream, size)}
                    for entry in matches:
                        key = entry['FileName'].upper()
                        begin = header['TocOffset'] + entry['FileOffset']
                        stream.seek(begin)
                        blob = _read_exact(stream, entry['FileSize'])
                        _record_member(remaining[key], entry, blob, record, validate, images, records, remaining, keep_images)
                finally:
                    if hasattr(stream, 'close'):
                        stream.close()
                continue
            raw, record = read(cpk_rel)
            if raw is None:
                continue
            header, _, _, entries = cpk.inspect(raw, allow_indexed=True)
            for entry in entries:
                key = entry['FileName'].upper()
                if key not in remaining:
                    continue
                if entry['ExtractSize'] != entry['FileSize']:
                    # Compressed source images need a decoder; report the gap.
                    continue
                begin = header['TocOffset'] + entry['FileOffset']
                blob = raw[begin:begin + entry['FileSize']]
                _record_member(remaining[key], entry, blob, record, validate, images, records, remaining, keep_images)
    return images, records, {'required': len(names), 'available': len(names) - len(remaining),
                              'missing': sorted(remaining.values())}
