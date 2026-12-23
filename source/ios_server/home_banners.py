"""Explicit immutable home-carousel PNG snapshots and narrow artwork bindings."""
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Protocol

from ios_server import banner_fit
from ios_server.preparation import _publish
from ios_server.runtime import InstanceLock, private_path
from ios_server.verified_blob import (
    VerifiedBlob,
    VerifiedBlobSource,
    open_contained_blob,
    open_regular,
    verify_and_rewind,
)
from revival_marquee import ID_BASE

HERE = Path(__file__).resolve().parents[1] / 'server'
DOCUMENTS = ('event_art.json', 'event_history.json')
POINTER = 'assets/home-banners/current.json'
SCOPE = 'replay-home-banners'
PIPELINE = 1
PREFIX = 'banner/en/sd/static_banner/marquee/'
SHA = r'[a-f0-9]{64}'


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_name(name):
    return isinstance(name, str) and bool(re.fullmatch(r'[A-Za-z0-9_.-]+\.png', name))


def owns(relative):
    return bool(re.match(r'(?:banner/)?(?:en|common_lang)/sd/static_banner/marquee/ios-home-', relative))


def image_url(area, sha):
    return f'{PREFIX}ios-home-{sha}/HomeBanner_{ID_BASE + int(area)}.png'


def _areas(documents):
    areas = {str(area): row['filename'] for area, row in documents['event_art.json']['events'].items()
             if row.get('filename')}
    for row in documents['event_history.json']['added']:
        if row.get('filename'):
            areas.setdefault(str(row['area']), row['filename'])
    if (not areas or any(not area.isascii() or not area.isdigit() or not 1 <= int(area) <= 2147483647 - ID_BASE
                         or str(int(area)) != area or not safe_name(name) for area, name in areas.items())):
        raise ValueError('Invalid replay home artwork identity')
    return areas


HomeSource = VerifiedBlobSource  # banner_delivery needs queries only


class HomePngInspector(Protocol):
    """Read-only PNG validation seam separating full decode from dimension/structure checks."""

    def inspect(self, raw: bytes) -> tuple[int, int]: ...

    def inspect_dimensions(self, raw: bytes) -> tuple[int, int]: ...


@dataclass(frozen=True)
class BannerFitPngInspector:
    """Default inspector delegating to banner_fit's full and non-decoding PNG validators."""

    def inspect(self, raw: bytes) -> tuple[int, int]:
        return banner_fit.inspect(raw)

    def inspect_dimensions(self, raw: bytes) -> tuple[int, int]:
        return banner_fit.inspect_dimensions(raw)


DEFAULT_PNG_INSPECTOR = BannerFitPngInspector()


@dataclass(frozen=True)
class SourceInventory:
    """Read-only home source metadata and fingerprint without retained PNG bodies."""
    sources: dict
    fingerprint: str


@dataclass(frozen=True)
class ImageArtifact:
    """Verified metadata for one immutable home-carousel PNG."""
    path: str
    size: int
    sha256: str
    width: int
    height: int


@dataclass(frozen=True)
class Inputs:
    sources: dict
    images: dict
    fingerprint: str


def _resolve_sources(config):
    documents, hashes = {}, {}
    for name in DOCUMENTS:
        path = HERE / name
        if not path.resolve().is_relative_to(HERE.resolve()):
            raise ValueError('Home artwork metadata escapes its source tree')
        raw = path.read_bytes()
        documents[name] = json.loads(raw)
        hashes[name] = digest(raw)
        del raw
    areas = _areas(documents)
    env = config.engine_environment()
    roots = list(dict.fromkeys(Path(env[key]) for key in ('CDN_OVERLAY', 'CDN_ROOT')))
    selected_paths, missing = [], []
    for name in sorted(set(areas.values())):
        selected = None
        for root in roots:
            path = root / 'en/sd/area' / name
            if not path.resolve().is_relative_to(config.data):
                raise ValueError('Home artwork escapes shared data: ' + str(path))
            if path.is_file():
                selected = path
                break
            if path.is_symlink():
                raise ValueError('Invalid home artwork link: ' + str(path))
        if selected is None:
            missing.append(name)
            continue
        selected_paths.append((name, selected, str(selected.relative_to(config.data))))
    return hashes, areas, selected_paths, missing


def _source_matches_snapshot(snapshot_sources, name: str, relative_path: str, sha256: str) -> bool:
    if not isinstance(snapshot_sources, dict):
        return False
    expected = snapshot_sources.get(name)
    return (
        isinstance(expected, dict)
        and expected.get('path') == relative_path
        and expected.get('sha256') == sha256
    )


def _inspect_inventory(config, *, inspector: HomePngInspector | None = None, snapshot_sources=None) -> SourceInventory:
    active_inspector = DEFAULT_PNG_INSPECTOR if inspector is None else inspector
    hashes, areas, selected_paths, missing = _resolve_sources(config)
    records = {}
    for name, selected, rel_path in selected_paths:
        raw = selected.read_bytes()
        sha = digest(raw)
        if _source_matches_snapshot(snapshot_sources, name, rel_path, sha):
            width, height = active_inspector.inspect_dimensions(raw)
        else:
            width, height = active_inspector.inspect(raw)
        records[name] = {'path': rel_path, 'sha256': sha, 'width': width, 'height': height}
        del raw
    sources = {'pipeline': PIPELINE, 'documents': hashes, 'areas': areas, 'images': records, 'missing': missing}
    return SourceInventory(sources, digest(encoded(sources)))


def collect(config) -> Inputs:
    """Collect source metadata and raw PNG bytes with full validation for snapshot preparation."""
    try:
        hashes, areas, selected_paths, missing = _resolve_sources(config)
        records, images = {}, {}
        for name, selected, rel_path in selected_paths:
            raw = selected.read_bytes()
            width, height = banner_fit.inspect(raw)
            records[name] = {'path': rel_path, 'sha256': digest(raw), 'width': width, 'height': height}
            images[name] = raw
            del raw
        sources = {'pipeline': PIPELINE, 'documents': hashes, 'areas': areas, 'images': records, 'missing': missing}
        return Inputs(sources, images, digest(encoded(sources)))
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f'Invalid home artwork metadata: {exc}') from exc


def inspect(config, *, inspector: HomePngInspector | None = None) -> SourceInventory:
    """Inspect home source freshness facts with full PNG validation and no retained bodies."""
    try:
        return _inspect_inventory(config, inspector=inspector)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f'Invalid home artwork metadata: {exc}') from exc


@dataclass(frozen=True)
class Banners:
    root: Path
    directory: Path
    manifest: dict
    files: dict[str, ImageArtifact]

    def image(self, area):
        name = self.manifest['sources']['areas'].get(area)
        entry = self.manifest['images'].get(name)
        return {**entry, 'source': name, 'url': image_url(area, entry['sha256'])} if entry is not None else None

    def _artifact(self, relative):
        match = re.fullmatch(
            r'(?:banner/)?(?:en|common_lang)/sd/static_banner/marquee/ios-home-('
            + SHA
            + r')/HomeBanner_([1-9][0-9]{0,9})\.png',
            relative,
        )
        if match is None:
            return None
        image = self.image(str(int(match[2]) - ID_BASE))
        if image is None or image['sha256'] != match[1]:
            return None
        return self.files.get(image['path'])

    def verified_size(self, relative: str) -> int | None:
        """Verify in bounded chunks without retaining a body or caching integrity."""
        with self.open_verified(relative) as opened:
            return None if opened is None else opened.size

    @contextmanager
    def open_verified(self, relative: str) -> Iterator[VerifiedBlob | None]:
        """Verify then rewind the same descriptor for bounded, exact-byte delivery."""
        artifact = self._artifact(relative)
        if artifact is None:
            yield None
            return
        with open_contained_blob(self.root, self.directory, artifact.path) as stream:
            verify_and_rewind(stream, artifact.size, artifact.sha256, 'Prepared home artwork checksum mismatch')
            yield VerifiedBlob(stream, artifact.size)

    def lookup(self, relative):
        """One-image verified compatibility helper; never cache returned bytes."""
        with self.open_verified(relative) as opened:
            return None if opened is None else opened.stream.read(opened.size)

    def describe(self):
        return {'ok': True, 'scope': SCOPE, 'generation': self.manifest['generation'],
                'directory': str(self.directory), 'areas': len(self.manifest['sources']['areas']),
                'images': len(self.manifest['images']), 'files': len(self.files),
                'missing': list(self.manifest['sources']['missing']), 'gameplay_ready': False}


def _validate_sources(source):
    if (set(source) != {'pipeline', 'documents', 'areas', 'images', 'missing'}
            or type(source['pipeline']) is not int or source['pipeline'] < 1
            or set(source['documents']) != set(DOCUMENTS)
            or any(not re.fullmatch(SHA, value) for value in source['documents'].values())
            or not source['areas']
            or any(not isinstance(area, str) or not area.isascii() or not area.isdigit()
                   or not 1 <= int(area) <= 2147483647 - ID_BASE or str(int(area)) != area or not safe_name(name)
                   for area, name in source['areas'].items())
            or not isinstance(source['images'], dict)
            or not set(source['images']) <= set(source['areas'].values())
            or source['missing'] != sorted(set(source['areas'].values()) - set(source['images']))):
        raise ValueError('Invalid home artwork inventory')


def _read_manifest(root, pointer):
    with open_regular(pointer) as stream:
        ref = json.loads(stream.read())
    if (set(ref) != {'version', 'directory', 'manifest_sha256'} or type(ref['version']) is not int or ref['version'] != 1
            or not re.fullmatch(r'[0-9]{8}-' + SHA, ref['directory'])):
        raise ValueError('Invalid home artwork pointer')
    directory = private_path(root, Path(POINTER).parent / ref['directory'])
    with open_contained_blob(root, directory, 'manifest.json') as stream:
        raw = stream.read()
    if digest(raw) != ref['manifest_sha256']:
        raise ValueError('Home artwork manifest checksum mismatch')
    doc = json.loads(raw)
    if (set(doc) != {'version', 'scope', 'source_root', 'generation', 'fingerprint', 'sources', 'images'}
            or type(doc['version']) is not int or doc['version'] != 1 or doc['scope'] != SCOPE
            or type(doc['generation']) is not int or not 1 <= doc['generation'] <= 99999999
            or not isinstance(doc['source_root'], str) or not Path(doc['source_root']).is_absolute()
            or doc['fingerprint'] != digest(encoded(doc['sources']))
            or ref['directory'] != f"{doc['generation']:08d}-{doc['fingerprint']}"
            or set(doc['images']) != set(doc['sources']['images'])):
        raise ValueError('Invalid home artwork manifest')
    return directory, doc


def _load_image(root, directory, name, entry, source_images, verified, *, skip_inspect=False):
    source = source_images[name]
    relative = Path(source['path'])
    if (set(source) != {'path', 'sha256', 'width', 'height'} or relative.is_absolute() or '..' in relative.parts
            or '\\' in source['path'] or not re.fullmatch(SHA, source['sha256'])
            or type(source['width']) is not int or type(source['height']) is not int
            or min(source['width'], source['height']) < 1
            or set(entry) != {'path', 'sha256', 'size', 'width', 'height'}
            or entry['path'] != 'images/' + source['sha256'] + '.png' or entry['sha256'] != source['sha256']
            or type(entry['size']) is not int or entry['size'] < 1
            or type(entry['width']) is not int or type(entry['height']) is not int
            or (entry['width'], entry['height']) != (source['width'], source['height'])):
        raise ValueError('Invalid home artwork identity')
    artifact = ImageArtifact(
        path=entry['path'],
        size=entry['size'],
        sha256=entry['sha256'],
        width=entry['width'],
        height=entry['height'],
    )
    cached = verified.get(artifact.path)
    if cached is not None:
        if cached != artifact:
            raise ValueError('Home artwork identity mismatch')
        return artifact
    with open_contained_blob(root, directory, artifact.path) as stream:
        if skip_inspect:
            verify_and_rewind(stream, artifact.size, artifact.sha256, 'Home artwork checksum or dimensions mismatch')
            return artifact
        image = stream.read(artifact.size + 1)
    if (len(image) != artifact.size or digest(image) != artifact.sha256
            or banner_fit.inspect(image) != (artifact.width, artifact.height)):
        raise ValueError('Home artwork checksum or dimensions mismatch')
    return artifact


def _open_snapshot_header(config):
    pointer = private_path(config.root, POINTER)
    if not pointer.exists():
        if pointer.is_symlink():
            raise ValueError('Invalid home artwork pointer')
        return None
    try:
        directory, doc = _read_manifest(config.root, pointer)
        _validate_sources(doc['sources'])
        return directory, doc
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f'Invalid home artwork snapshot: {exc}') from exc


def _load_images(root, directory, doc, *, validated_sources=None):
    try:
        files = {}
        sources_match = validated_sources is not None and doc['sources'] == validated_sources.sources
        source_images = doc['sources']['images']
        for name, entry in doc['images'].items():
            skip_inspect = (
                sources_match
                and isinstance(entry, dict)
                and entry.get('sha256') == source_images[name].get('sha256')
            )
            artifact = _load_image(root, directory, name, entry, source_images, files, skip_inspect=skip_inspect)
            files[artifact.path] = artifact
        return Banners(root, directory, doc, files)
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f'Invalid home artwork snapshot: {exc}') from exc


def load(config):
    header = _open_snapshot_header(config)
    if header is None:
        return None
    directory, doc = header
    return _load_images(config.root, directory, doc)


def current(config, *, inspector: HomePngInspector | None = None):
    header = _open_snapshot_header(config)
    if header is None:
        return None
    directory, doc = header
    snapshot_sources = doc['sources']['images'] if doc['source_root'] == str(config.data) else None
    try:
        sources = _inspect_inventory(config, inspector=inspector, snapshot_sources=snapshot_sources)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f'Invalid home artwork metadata: {exc}') from exc
    if (doc['source_root'] != str(config.data) or doc['sources'] != sources.sources
            or doc['fingerprint'] != sources.fingerprint):
        raise ValueError('Home artwork is stale. Run prepare-home-banners.')
    return _load_images(config.root, directory, doc, validated_sources=sources)


def verify(config):
    try:
        snapshot = current(config)
        if snapshot is None:
            return {'ok': False, 'scope': SCOPE, 'prepared': False, 'gameplay_ready': False,
                    'error': 'No home artwork snapshot. Run prepare-home-banners.'}
        return {**snapshot.describe(), 'prepared': True}
    except (OSError, ValueError) as exc:
        return {'ok': False, 'scope': SCOPE, 'error': str(exc), 'gameplay_ready': False}


def prepare(config):
    with InstanceLock(config.root):
        old = load(config); inputs = collect(config)
        if old is not None and old.manifest['fingerprint'] == inputs.fingerprint:
            if old.manifest['sources'] != inputs.sources or old.manifest['source_root'] != str(config.data):
                raise ValueError('Invalid home artwork provenance')
            return {**old.describe(), 'prepared_now': False}
        generation = old.manifest['generation'] + 1 if old is not None else 1
        if generation > 99999999:
            raise ValueError('Home artwork generation is out of range')
        entries = {name: {'path': 'images/' + digest(raw) + '.png', 'sha256': digest(raw), 'size': len(raw),
                          'width': inputs.sources['images'][name]['width'], 'height': inputs.sources['images'][name]['height']}
                   for name, raw in inputs.images.items()}
        doc = {'version': 1, 'scope': SCOPE, 'source_root': str(config.data), 'generation': generation,
               'fingerprint': inputs.fingerprint, 'sources': inputs.sources, 'images': entries}
        directory = _publish(config, doc, inputs.images, pointer_name=POINTER, entries=entries)
        files = {
            entry['path']: ImageArtifact(
                path=entry['path'],
                size=entry['size'],
                sha256=entry['sha256'],
                width=entry['width'],
                height=entry['height'],
            )
            for entry in entries.values()
        }
        return {**Banners(config.root, directory, doc, files).describe(), 'prepared_now': True}


@dataclass(frozen=True)
class Artwork:
    summons: object
    home: Banners

    def project(self, spec):
        return self.summons.project(spec) if self.summons is not None else spec

    def lookup(self, relative):
        if owns(relative):
            return self.home.lookup(relative)
        return self.summons.lookup(relative) if self.summons is not None else None


def bind(summons, home):
    return Artwork(summons, home) if home is not None else summons
