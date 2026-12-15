"""Read-only Vortex inputs and pure pack/table projection; no engine bindings."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import zlib

from ios_server import cpk, native_tables as rules, version_policy
from ios_server.table_codec import iter_master_payloads, patch_master
from ios_server.verified_blob import CHUNK, VerifiedBlob, VerifiedBlobSource, open_contained_blob, verify_and_rewind

HERE = Path(__file__).resolve().parents[1] / 'server'
DOCUMENTS = ('event_art.json', 'event_archive.json', 'event_history.json', 'raid_archive.json')
PACK = 'spdungeon1.cpk'
RESOURCE_ID = '6108101'
MANIFEST_SCHEMA_VERSION = 6
PIPELINE = 4  # Publish a higher version of the pre-trial native menu inventory.
# Revision 3 passed host checks but failed physical iPhone acceptance (missing
# Home icons and an exit at GateEntryScene). Keep its collector testable without
# shipping its extra world-icon entries until native compatibility is resolved.
INNER_ICONS_ENABLED = False
RESOURCE = rules.RESOURCE
VERSIONS = rules.VERSIONS
CHECKSUM = rules.BY_NAME['F_RESOURCE_CHECKSUM_MST']
TABLES = (RESOURCE, VERSIONS, CHECKSUM)


def _image(name, raw):
    if not name.endswith('.png'):
        if not (raw.startswith(b'\xff\xd8') and raw.endswith(b'\xff\xd9')):
            raise ValueError('Invalid Vortex JPEG: ' + name)
        return
    if (len(raw) < 45 or raw[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
            or not all(struct.unpack_from('>II', raw, 16))):
        raise ValueError('Invalid Vortex PNG: ' + name)
    cursor = 8
    while cursor + 12 <= len(raw):
        size = struct.unpack_from('>I', raw, cursor)[0]
        end = cursor + 8 + size
        if end + 4 > len(raw) or zlib.crc32(raw[cursor + 4:end]) != struct.unpack_from('>I', raw, end)[0]:
            raise ValueError('Invalid Vortex PNG chunk: ' + name)
        kind = raw[cursor + 4:cursor + 8]
        cursor = end + 4
        if kind == b'IEND':
            if size == 0 and cursor == len(raw):
                return
            break
    raise ValueError('Invalid Vortex PNG ending: ' + name)


def pack_path(version):
    return f'en/sd/area/Ver{version}_{PACK}'


def owns(relative):
    return bool(re.fullmatch(r'en/sd/area/Ver[0-9]+_spdungeon1\.cpk', relative))


def resource(raw, table):
    rows = [row for row in iter_master_payloads(raw, table.key, mode=table.cipher)
            if str(row.get('9ZCEWn0z')) == RESOURCE_ID]
    if len(rows) != 1:
        raise ValueError('Missing or duplicate Vortex resource row: ' + table.name)
    return rows[0]


@dataclass(frozen=True)
class SourceInventory:
    version: int
    provenance: dict
    coverage: dict


@dataclass(frozen=True)
class Inputs:
    raw: bytes
    images: dict
    version: int
    provenance: dict
    coverage: dict


def _hash_stream(stream, expected_size: int) -> str:
    digest, seen = hashlib.sha256(), 0
    while seen <= expected_size:
        block = stream.read(min(CHUNK, expected_size + 1 - seen))
        if not block:
            break
        digest.update(block)
        seen += len(block)
    if seen != expected_size:
        raise ValueError('Vortex source size disagrees with resource checksum table')
    return digest.hexdigest()


def _scan(config, sources, *, keep_payloads: bool):
    """Hash content, not mtimes/sizes; preserve overlay precedence and containment."""
    resource_row = resource(sources[RESOURCE.name][1], RESOURCE)
    version = resource(sources[VERSIONS.name][1], VERSIONS).get('86SWOBTb')
    size = resource(sources[CHECKSUM.name][1], CHECKSUM).get('MLOSu5E0')
    if (resource_row.get('pJ56sAEo') != PACK or resource_row.get('3LHdc6Qa') != 'area'
            or not isinstance(version, str) or not version.isascii() or not version.isdigit() or int(version) < 1
            or not isinstance(size, str) or not size.isascii() or not size.isdigit()):
        raise ValueError('Invalid Vortex source resource identity/version/size')
    version = int(version)
    expected_size = int(size)
    data_root = config.data.resolve()
    env = config.engine_environment()
    roots = list(dict.fromkeys(Path(env[key]) for key in ('CDN_OVERLAY', 'CDN_ROOT')))
    for root in roots:
        if not root.resolve().is_relative_to(data_root):
            raise ValueError('Vortex source escapes shared data: ' + str(root))
    checked_dirs = set()

    def resolve_source(relative):
        rel_path = Path(relative)
        if not relative or rel_path.is_absolute() or '..' in rel_path.parts:
            raise ValueError('Vortex source escapes shared data: ' + str(relative))
        for root in roots:
            parent_key = (root, rel_path.parent)
            if parent_key not in checked_dirs:
                parent = root / rel_path.parent
                if parent.exists() or parent.is_symlink():
                    if not parent.resolve().is_relative_to(data_root):
                        raise ValueError('Vortex source escapes shared data: ' + str(parent))
                checked_dirs.add(parent_key)
            path = root / rel_path
            if not path.exists() and not path.is_symlink():
                continue
            if not path.resolve().is_relative_to(data_root):
                raise ValueError('Vortex source escapes shared data: ' + str(path))
            if path.is_file():
                return path, str(path.relative_to(config.data))
            if path.is_symlink():
                raise ValueError('Invalid Vortex source link: ' + str(path))
        return None

    def read(relative, required=False):
        resolved = resolve_source(relative)
        if resolved is None:
            if required:
                raise ValueError('Missing Vortex source: ' + relative)
            return None, None
        path, rel_path = resolved
        raw = path.read_bytes()
        return raw, {'path': rel_path, 'sha256': hashlib.sha256(raw).hexdigest()}

    def open_cpk(relative):
        resolved = resolve_source(relative)
        if resolved is None:
            return None
        path, rel_path = resolved
        stream = path.open('rb')
        try:
            st = os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode):
                raise ValueError('Invalid Vortex source CPK: ' + str(path))
            return stream, st.st_size, rel_path
        except BaseException:
            stream.close()
            raise

    if keep_payloads:
        raw, pack_record = read(pack_path(version), True)
        if len(raw) != expected_size:
            raise ValueError('Vortex source size disagrees with resource checksum table')
        _, _, _, entries = cpk.inspect(raw)
    else:
        raw = b''
        opened_pack = open_cpk(pack_path(version))
        if opened_pack is None:
            raise ValueError('Missing Vortex source: ' + pack_path(version))
        stream, pack_size, rel_path = opened_pack
        try:
            if pack_size != expected_size:
                raise ValueError('Vortex source size disagrees with resource checksum table')
            pack_sha256 = _hash_stream(stream, expected_size)
            stream.seek(0)
            _, _, _, entries = cpk.inspect_stream(stream, pack_size)
            pack_record = {'path': rel_path, 'sha256': pack_sha256}
        finally:
            stream.close()
    present = {row['FileName'].upper() for row in entries}
    found_upper = set(present)
    # The canonical dummy is mounted from spdungeon1_common.cpk, not this English pack.
    documents, names, added, raid_bgs = {}, set(), set(), set()
    dungeon_ids = frozenset()
    for name in DOCUMENTS:
        content = (HERE / name).read_bytes()
        documents[name] = hashlib.sha256(content).hexdigest()
        doc = json.loads(content)
        del content
        if name == 'event_art.json':
            for section in ('events', 'dungeons'):
                names.update(row['filename'] for row in doc[section].values() if row.get('filename'))
            if INNER_ICONS_ENABLED:
                dungeon_ids = frozenset(doc['dungeons'])
        elif name == 'event_archive.json':
            names.update(row['filename'] for row in doc['events'] if row.get('filename'))
        elif name == 'event_history.json':
            added = {row['filename'] for row in doc['added'] if row.get('filename')}
            names.update(added)
        elif name == 'raid_archive.json':
            raid_bgs = {row['menu_background'] for row in doc['events'] if row.get('menu_background')}
            names.update(raid_bgs)
        del doc
    if any(not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:png|jpe?g)', name) for name in names):
        raise ValueError('Invalid Vortex artwork filename')
    images, records, missing, missing_raid = {}, {}, [], []
    for name in sorted(names):
        content, record = read('en/sd/area/' + name)
        if content is None:
            if name.upper() not in present:
                if name in raid_bgs:
                    missing_raid.append(name)
                elif name in added:
                    missing.append(name)
                else:
                    raise ValueError('Missing required Vortex image: ' + name)
            continue
        _image(name, content)
        found_upper.add(name.upper())
        if keep_payloads:
            images[name] = content
        records[name] = record
    if missing_raid:
        from ios_server import vortex_icons
        raid_images, raid_records, raid_cov = vortex_icons.collect_from_resources(
            sources, missing_raid, found_upper, read, _image,
            directories=('area',), keep_images=keep_payloads, open_cpk=open_cpk,
        )
        if raid_cov['missing']:
            raise ValueError('Missing required Vortex image: ' + raid_cov['missing'][0])
        if keep_payloads:
            images.update(raid_images)
        records.update(raid_records)
        found_upper.update(name.upper() for name in raid_records)
    coverage = {'named': len(names), 'available': len(names) - len(missing), 'missing_added': missing}
    if INNER_ICONS_ENABLED:
        from ios_server import vortex_icons
        inner, inner_records, coverage['inner_icons'] = vortex_icons.collect(
            sources, dungeon_ids, found_upper, read, _image,
            keep_images=keep_payloads, open_cpk=open_cpk,
        )
        if keep_payloads:
            images.update(inner)
        records.update(inner_records)
    provenance = {'pipeline': PIPELINE, 'pack': {**pack_record, 'version': version},
                  'images': records, 'documents': documents, 'coverage': coverage}
    if keep_payloads:
        return Inputs(raw, images, version, provenance, coverage)
    return SourceInventory(version, provenance, coverage)


def inspect(config, sources) -> SourceInventory:
    """Read-only Vortex source inspection without retaining CPK or image payloads."""
    return _scan(config, sources, keep_payloads=False)


def collect(config, sources) -> Inputs:
    """Hash content, not mtimes/sizes; preserve overlay precedence and containment."""
    return _scan(config, sources, keep_payloads=True)


def project(outputs, version, raw):
    """Coordinate the pack's upfront class, English version and exact byte size."""
    values = {RESOURCE.name: {'81fTkEDP': 'TUTO'}, VERSIONS.name: {'86SWOBTb': str(version)},
              CHECKSUM.name: {'MLOSu5E0': str(len(raw))}}
    changed = {}
    for table in TABLES:
        resource(outputs[table.name], table)
        def update(row):
            if str(row.get('9ZCEWn0z')) == RESOURCE_ID:
                row.update(values[table.name])
            return row
        outputs[table.name], changed[table.name] = patch_master(outputs[table.name], table.key, update, mode=table.cipher)
    return changed


def _validate_entry_metadata(entry, schema_version):
    expected = {'path', 'version', 'source_version', 'size', 'sha256', 'md5', 'files', 'added'}
    if schema_version >= 6:
        expected |= {'version_generation'}
    if (set(entry) != expected or type(entry['version']) is not int or not 1 <= entry['version'] <= 2147483647
            or type(entry['source_version']) is not int or entry['source_version'] < 1
            or entry['path'] != pack_path(entry['version']) or type(entry['size']) is not int or entry['size'] < 1):
        raise ValueError('Invalid Vortex pack identity/checksum')


def _validate_cpk_and_tables(outputs, entry, actual_size, header, entries):
    if (header['FileSize'] != actual_size or header['TotalDataSize'] != header['ContentSize']
            or type(entry['files']) is not int or entry['files'] != len(entries)
            or not isinstance(entry['added'], list) or len(set(entry['added'])) != len(entry['added'])
            or not set(entry['added']) <= {row['FileName'] for row in entries}):
        raise ValueError('Invalid Vortex pack inventory')
    expected = {RESOURCE.name: ('81fTkEDP', 'TUTO'), VERSIONS.name: ('86SWOBTb', str(entry['version'])),
                CHECKSUM.name: ('MLOSu5E0', str(actual_size))}
    for table in TABLES:
        field, value = expected[table.name]
        if resource(outputs[table.name], table).get(field) != value:
            raise ValueError('Vortex table disagrees with prepared pack: ' + table.name)


def validate(outputs, entry, raw, *, schema_version=MANIFEST_SCHEMA_VERSION):
    _validate_entry_metadata(entry, schema_version)
    if (len(raw) != entry['size']
            or hashlib.sha256(raw).hexdigest() != entry['sha256'] or hashlib.md5(raw).hexdigest() != entry['md5']):
        raise ValueError('Invalid Vortex pack identity/checksum')
    header, _, _, entries = cpk.inspect(raw)
    _validate_cpk_and_tables(outputs, entry, len(raw), header, entries)


def build_pack(inputs, generation, *, prior=None):
    """Build and version-resolve the Vortex pack in memory without touching master outputs."""
    version_policy.check_bounds(inputs.version, generation, label='Native pack')
    raw, added = cpk.rebuild(inputs.raw, inputs.images)
    sha256 = hashlib.sha256(raw).hexdigest()
    resolved = version_policy.resolve_managed(inputs.version, sha256, prior, generation, label='Native pack')
    entry = {'path': pack_path(resolved.version), 'version': resolved.version, 'source_version': inputs.version,
             'version_generation': resolved.version_generation, 'size': len(raw), 'sha256': sha256,
             'md5': hashlib.md5(raw).hexdigest(), 'files': cpk.inspect(raw)[0]['Files'], 'added': added}
    return entry, raw


def prepare(inputs, generation, outputs, *, prior=None):
    """Build one validated artifact and its coordinated table projection in memory."""
    entry, raw = build_pack(inputs, generation, prior=prior)
    changes = project(outputs, entry['version'], raw)
    validate(outputs, entry, raw, schema_version=MANIFEST_SCHEMA_VERSION)
    return entry, raw, changes


PackSource = VerifiedBlobSource


@dataclass(frozen=True)
class PackArtifact:
    """Verified metadata for one immutable published Vortex pack."""
    path: str
    size: int
    sha256: str
    md5: str
    version: int


@dataclass(frozen=True)
class Delivery:
    """Query/HTTP-side read-only verifier and streamed file server for Vortex packs."""
    root: Path
    directory: Path
    artifacts: dict[str, PackArtifact]

    @classmethod
    def from_manifest(cls, root: Path, directory: Path, packs: dict[str, dict]):
        artifacts = {
            entry['path']: PackArtifact(
                path=entry['path'],
                size=entry['size'],
                sha256=entry['sha256'],
                md5=entry['md5'],
                version=entry['version'],
            )
            for entry in packs.values()
        }
        return cls(Path(root).resolve(), Path(directory).resolve(), artifacts)

    def verified_size(self, relative: str) -> int | None:
        """Verify in bounded chunks without retaining a body or caching integrity."""
        with self.open_verified(relative) as opened:
            return None if opened is None else opened.size

    @contextmanager
    def open_verified(self, relative: str):
        """Verify then rewind the same descriptor for bounded, exact-byte delivery."""
        artifact = self.artifacts.get(relative)
        if artifact is None:
            yield None
            return
        with open_contained_blob(self.root, self.directory, artifact.path) as stream:
            verify_and_rewind(stream, artifact.size, artifact.sha256, 'Prepared Vortex pack checksum mismatch')
            yield VerifiedBlob(stream, artifact.size)

    def lookup(self, relative: str) -> bytes | None:
        """One-off verified compatibility helper; never cache returned bytes."""
        with self.open_verified(relative) as opened:
            return None if opened is None else opened.stream.read(opened.size)


def load(config, directory, manifest, outputs) -> Delivery:
    """Read and validate the pack against the immutable generation's recorded facts."""
    if set(manifest['packs']) != {PACK}:
        raise ValueError('invalid prepared pack inventory')
    entry = manifest['packs'][PACK]
    source = manifest['sources']['art']
    if (set(source) != {'pipeline', 'pack', 'images', 'documents', 'coverage'}
            or type(source['pipeline']) is not int or source['pipeline'] < 1
            or source['coverage'] != manifest['preparation']['art']
            or entry['source_version'] != source['pack']['version']
            or entry['path'] != pack_path(entry['version'])):
        raise ValueError('invalid Vortex pack provenance/version')
    if manifest['version'] < 6:
        if entry['version'] != entry['source_version'] + rules.VERSION_OFFSET + manifest['generation'] * rules.VERSION_STEP:
            raise ValueError('invalid Vortex pack provenance/version')
    else:
        if 'version_generation' not in entry:
            raise ValueError('missing Vortex pack version_generation')
        version_policy.validate_version(
            entry['version'], entry['version_generation'], entry['source_version'],
            manifest['generation'], label='Vortex pack')
    _validate_entry_metadata(entry, manifest['version'])
    expected_size = entry['size']
    with open_contained_blob(config.root, directory, entry['path']) as stream:
        sha256, md5, seen = hashlib.sha256(), hashlib.md5(), 0
        while seen <= expected_size:
            block = stream.read(min(CHUNK, expected_size + 1 - seen))
            if not block:
                break
            sha256.update(block)
            md5.update(block)
            seen += len(block)
        if seen != expected_size or sha256.hexdigest() != entry['sha256'] or md5.hexdigest() != entry['md5']:
            raise ValueError('Invalid Vortex pack identity/checksum')
        stream.seek(0)
        header, _, _, entries = cpk.inspect_stream(stream, expected_size)
    _validate_cpk_and_tables(outputs, entry, expected_size, header, entries)
    return Delivery.from_manifest(config.root, directory, manifest['packs'])
