"""Read-only upfront CPK facts and pure iOS byte-size/version table projection."""
import concurrent.futures
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
from typing import Protocol

from ios_server import cpk_foreground_policy, native_tables as rules, version_policy
from ios_server.table_codec import append_master, build_checksum_row, master_rows, patch_master
from ios_server.upfront_store import BLOB_PATTERN, unversioned_path

HASH_WORKERS = 4
HASH_CHUNK_BYTES = 1024 * 1024
CHECKSUM = 'F_RESOURCE_CHECKSUM_MST'
VERSIONS = 'F_RESOURCE_VERSION_MST_LOCALIZE'
FIELDS = (('common_lang', 'OzT5lSz3', 'JwbkKrjA'), ('en', '86SWOBTb', 'MLOSu5E0'))
KEY = r'[1-9][0-9]*:(?:JwbkKrjA|MLOSu5E0)'
POLICY_KEYS = {
    1: {'path', 'size', 'sha256', 'advertised'},
    2: {'path', 'relative', 'source_version', 'size', 'sha256', 'advertised'},
}
UPFRONT_PACK_KEYS = {'path', 'version', 'source_version', 'version_generation', 'size', 'sha256', 'advertised', 'blob'}


@dataclass(frozen=True)
class CpkInput:
    """Selected, containment-checked upfront CPK target for read-only hashing."""
    data_root: Path
    path: Path
    key: str
    relative: str
    source_version: int
    advertised: int


@dataclass(frozen=True)
class FileFacts:
    """Measured full-content size and SHA-256 digest from streaming reads."""
    size: int
    sha256: str


class CpkFileHasher(Protocol):
    """Narrow CQRS read-only contract for computing one CPK's content facts."""
    def fingerprint(self, source: CpkInput) -> FileFacts: ...


@dataclass(frozen=True)
class StreamingCpkFileHasher:
    """Default bounded-buffer SHA-256 streaming hasher with pre-open containment check."""
    chunk_size: int = HASH_CHUNK_BYTES

    def __post_init__(self):
        if type(self.chunk_size) is not int or self.chunk_size < 1:
            raise ValueError('Invalid upfront CPK hash chunk size')

    def fingerprint(self, source: CpkInput) -> FileFacts:
        if not source.path.resolve().is_relative_to(source.data_root.resolve()):
            raise ValueError('Upfront CPK escapes shared content')
        digest, size = hashlib.sha256(), 0
        with source.path.open('rb') as stream:
            for block in iter(lambda: stream.read(self.chunk_size), b''):
                digest.update(block)
                size += len(block)
        return FileFacts(size=size, sha256=digest.hexdigest())


def safe_path(value):
    return (isinstance(value, str) and bool(value) and not any(c in value for c in '\\\0:')
            and all(part not in ('', '.', '..') for part in value.split('/')))


def versioned_relative(relative: str, version: int) -> str:
    parent, sep, name = relative.rpartition('/')
    return f"{parent}{sep}{re.sub(r'^Ver[0-9]+_', f'Ver{version}_', name)}"


def validate(records):
    if (not isinstance(records, dict) or set(records) != {'policy', 'files', 'missing'}
            or type(records['policy']) is not int or records['policy'] not in (1, 2)
            or not isinstance(records['files'], dict) or not isinstance(records['missing'], list)
            or records['missing'] != sorted(set(records['missing']))):
        raise ValueError('Invalid upfront CPK provenance')
    for key in [*records['files'], *records['missing']]:
        if not isinstance(key, str) or not re.fullmatch(KEY, key):
            raise ValueError('Invalid upfront CPK resource identity')
    if set(records['files']) & set(records['missing']):
        raise ValueError('Conflicting upfront CPK provenance')
    expected_keys = POLICY_KEYS[records['policy']]
    for row in records['files'].values():
        if (not isinstance(row, dict) or set(row) != expected_keys
                or not safe_path(row['path']) or not row['path'].endswith('.cpk')
                or type(row['size']) is not int or row['size'] < 1
                or type(row['advertised']) is not int or row['advertised'] < 0
                or not isinstance(row['sha256'], str) or not re.fullmatch(r'[a-f0-9]{64}', row['sha256'])):
            raise ValueError('Invalid upfront CPK file identity')
        if records['policy'] >= 2:
            if (not safe_path(row['relative']) or not row['relative'].endswith('.cpk')
                    or type(row['source_version']) is not int or row['source_version'] < 1
                    or not Path(row['relative']).name.startswith(f"Ver{row['source_version']}_")
                    or not (row['path'] == row['relative'] or row['path'].endswith('/' + row['relative']))):
                raise ValueError('Invalid upfront CPK relative identity')


def coverage(records):
    validate(records)
    return {'checked': len(records['files']), 'corrected': sum(row['size'] != row['advertised'] for row in records['files'].values()),
            'missing': list(records['missing'])}


def _rows(sources, name):
    table = rules.BY_NAME[name]
    return [row for _, row, _ in master_rows(sources[name][1], table.key, mode=table.cipher)]


def _find(config, roots, relative):
    if not safe_path(relative):
        raise ValueError('Invalid upfront CPK path')
    for root in roots:
        path = root / relative
        if not path.resolve().is_relative_to(config.data):
            raise ValueError('Upfront CPK escapes shared content')
        if path.is_file():
            return path
    return None


def _collect_inputs(config, sources, exclude_resources, cpk_policy):
    excluded = frozenset(exclude_resources)
    versions = {row.get('9ZCEWn0z'): row for row in _rows(sources, VERSIONS)}
    checksums = {row.get('9ZCEWn0z'): row for row in _rows(sources, CHECKSUM)}
    env = config.engine_environment()
    roots = tuple(dict.fromkeys(Path(env[key]) for key in ('CDN_OVERLAY', 'CDN_ROOT')))
    inputs, missing, seen_keys = [], [], set()
    for row in _rows(sources, 'F_RESOURCE_MST'):
        name, identity = row.get('pJ56sAEo', ''), row.get('9ZCEWn0z', '')
        if not cpk_foreground_policy.should_audit_upfront(row, cpk_policy, exclude_resources=excluded):
            continue
        if not isinstance(identity, str) or not identity.isascii() or not identity.isdigit() or int(identity) < 1:
            raise ValueError('Invalid upfront CPK resource ID')
        directory = row.get('3LHdc6Qa') or ('resources' if name in cpk_foreground_policy.EARLY_PACKS else '')
        for locale, version_field, size_field in FIELDS:
            version = versions.get(identity, {}).get(version_field, '0')
            if not isinstance(version, str) or not version.isascii() or not version.isdigit() or int(version) < 1:
                continue
            key = identity + ':' + size_field
            if key in seen_keys:
                raise ValueError('Duplicate upfront CPK resource identity')
            seen_keys.add(key)
            relative = f'{locale}/sd/{directory}/Ver{version}_{name}'
            path = _find(config, roots, relative)
            if path is None:
                missing.append(key)
                continue
            checksum_row = checksums.get(identity)
            advertised = '0' if checksum_row is None else checksum_row.get(size_field)
            if not isinstance(advertised, str) or not advertised.isascii() or not advertised.isdigit():
                raise ValueError('Missing upfront iOS resource size: ' + key)
            inputs.append(CpkInput(
                data_root=config.data,
                path=path,
                key=key,
                relative=relative,
                source_version=int(version),
                advertised=int(advertised),
            ))
    return inputs, missing


def _drain_pending(pending):
    for remaining in pending:
        remaining.cancel()
    if pending:
        concurrent.futures.wait(pending)


def _fingerprint_batch(inputs: list[CpkInput], hasher: CpkFileHasher) -> list[FileFacts]:
    """Fingerprint selected CPKs in bounded 4-worker sliding window, preserving input order."""
    if not inputs:
        return []
    if len(inputs) == 1:
        return [hasher.fingerprint(inputs[0])]
    results: list[FileFacts | None] = [None] * len(inputs)
    max_workers = min(HASH_WORKERS, len(inputs))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        pending: dict[concurrent.futures.Future[FileFacts], int] = {}
        iterator = enumerate(inputs)
        first_error: BaseException | None = None
        try:
            for _ in range(max_workers):
                index, item = next(iterator)
                pending[executor.submit(hasher.fingerprint, item)] = index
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
                    index, item = nxt
                    pending[executor.submit(hasher.fingerprint, item)] = index
        except BaseException:
            _drain_pending(pending)
            raise
    return [facts for facts in results if facts is not None]


def collect(
    config,
    sources,
    *,
    exclude_resources=(),
    cpk_policy=cpk_foreground_policy.DEFAULT_POLICY,
    hasher: CpkFileHasher | None = None,
):
    active_hasher = StreamingCpkFileHasher() if hasher is None else hasher
    inputs, missing = _collect_inputs(config, sources, exclude_resources, cpk_policy)
    facts_list = _fingerprint_batch(inputs, active_hasher)
    files = {
        item.key: {
            'path': item.path.relative_to(config.data).as_posix(),
            'relative': item.relative,
            'source_version': item.source_version,
            'size': facts.size,
            'sha256': facts.sha256,
            'advertised': item.advertised,
        }
        for item, facts in zip(inputs, facts_list, strict=True)
    }
    records = {'policy': 2, 'files': files, 'missing': sorted(missing)}
    validate(records)
    return records


def resolve(records, generation, prior_upfront=None):
    """Resolve version bumps/carry-forward for drifted or changed upfront CPKs."""
    validate(records)
    prior_upfront = prior_upfront or {}
    upfront_packs = {}
    seen_paths, seen_identities = set(), set()
    for key, row in records['files'].items():
        source_version = (row['source_version'] if 'source_version' in row
                          else int(re.match(r'^Ver([0-9]+)_', Path(row['path']).name)[1]))
        relative = row['relative'] if 'relative' in row else row['path']
        resolved = version_policy.resolve_upfront(
            source_version, row['size'], row['advertised'], row['sha256'], prior_upfront.get(key), generation)
        if resolved.managed:
            published_path = versioned_relative(relative, resolved.version)
            ident = unversioned_path(published_path)
            if published_path in seen_paths or ident in seen_identities:
                raise ValueError('Conflicting bumped upfront CPK paths')
            seen_paths.add(published_path)
            seen_identities.add(ident)
            upfront_packs[key] = {
                'path': published_path,
                'version': resolved.version,
                'source_version': source_version,
                'version_generation': resolved.version_generation,
                'size': row['size'],
                'sha256': row['sha256'],
                'advertised': row['advertised'],
                'blob': f"assets/upfront/blobs/{row['sha256']}.cpk",
            }
    return upfront_packs


def project(records, outputs, *, bumped=None, verify=False):
    validate(records)
    bumped = bumped or {}
    changes = {}
    for table_name, is_version in ((CHECKSUM, False), (VERSIONS, True)):
        table = rules.BY_NAME[table_name]
        seen = set()

        def update(row):
            identity = row.get('9ZCEWn0z')
            for _locale, version_field, size_field in FIELDS:
                key = str(identity) + ':' + size_field
                if key in records['files']:
                    if key in seen:
                        raise ValueError('Duplicate upfront checksum resource')
                    seen.add(key)
                    if not is_version:
                        expected = str(records['files'][key]['size'])
                        if verify and row.get(size_field) != expected:
                            raise ValueError('Upfront iOS resource size disagrees with served file: ' + key)
                        row[size_field] = expected
                    else:
                        if key in bumped:
                            expected = str(bumped[key]['version'])
                        elif 'source_version' in records['files'][key]:
                            expected = str(records['files'][key]['source_version'])
                        else:
                            expected = None
                        if expected is not None:
                            if verify and row.get(version_field) != expected:
                                raise ValueError('Upfront iOS resource version disagrees with served file: ' + key)
                            row[version_field] = expected
            return row

        raw, count = patch_master(outputs[table_name], table.key, update, mode=table.cipher)
        missing = set(records['files']) - seen
        if missing and not is_version and not verify:
            by_identity = {}
            for key in sorted(missing):
                identity, size_field = key.split(':', 1)
                by_identity.setdefault(identity, {})[size_field] = str(records['files'][key]['size'])
                seen.add(key)
            existing_rows = [row for _, row, _ in master_rows(raw, table.key, mode=table.cipher)]
            template = existing_rows[0]
            additions = [
                build_checksum_row(template, '9ZCEWn0z', identity, updates)
                for identity, updates in sorted(by_identity.items())
            ]
            raw = append_master(raw, table.key, additions, mode=table.cipher)
            count += len(additions)
        if seen != set(records['files']):
            raise ValueError('Upfront resource is missing from the resource table: ' + table_name)
        if not verify:
            outputs[table_name] = raw
        changes[table_name] = count
    return changes


def verify_manifest(manifest, outputs):
    """Validate schema-6 upfront provenance, bumped pack entries, and cross-table agreement."""
    records = manifest['sources']['upfront']
    validate(records)
    if records['policy'] != 2:
        raise ValueError('Schema 6 requires upfront provenance policy 2')
    upfront_packs = manifest.get('upfront_packs', {})
    if 'packs' in manifest:
        from ios_server.vortex_art import RESOURCE_ID
        if any(key.startswith(RESOURCE_ID + ':') for key in [*records['files'], *records['missing']]):
            raise ValueError('Vortex resource cannot also be owned by upfront resources')
    for key, row in records['files'].items():
        if row['size'] != row['advertised'] and key not in upfront_packs:
            raise ValueError('Drifted upfront CPK must be version-bumped: ' + key)
    seen_paths, seen_identities = set(), set()
    for key, entry in upfront_packs.items():
        if key not in records['files']:
            raise ValueError('Unknown upfront pack entry: ' + key)
        row = records['files'][key]
        if (not isinstance(entry, dict) or set(entry) != UPFRONT_PACK_KEYS
                or entry['source_version'] != row['source_version']
                or entry['size'] != row['size']
                or entry['sha256'] != row['sha256']
                or entry['advertised'] != row['advertised']
                or entry['path'] != versioned_relative(row['relative'], entry['version'])
                or not BLOB_PATTERN.fullmatch(entry['blob'])
                or entry['blob'] != f"assets/upfront/blobs/{entry['sha256']}.cpk"):
            raise ValueError('Invalid bumped upfront CPK entry: ' + key)
        version_policy.validate_version(
            entry['version'], entry['version_generation'], entry['source_version'],
            manifest['generation'], label='Upfront CPK')
        ident = unversioned_path(entry['path'])
        if entry['path'] in seen_paths or ident in seen_identities:
            raise ValueError('Conflicting bumped upfront CPK paths')
        seen_paths.add(entry['path'])
        seen_identities.add(ident)
    project(records, outputs, bumped=upfront_packs, verify=True)
