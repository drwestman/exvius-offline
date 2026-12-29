"""Explicit immutable summon artwork generations, independent of table versions."""
from collections.abc import Iterator
from contextlib import contextmanager
import copy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from ios_server import banner_fit, banner_inputs
from ios_server.preparation import _publish
from ios_server.runtime import InstanceLock, private_path
from ios_server.verified_blob import (
    VerifiedBlob,
    VerifiedBlobSource,
    open_contained_blob,
    open_regular,
    verify_and_rewind,
)

POINTER = 'assets/banners/current.json'
SCOPE = 'summon-banners'
PREFIX = banner_inputs.DETAIL_URL + '/'
SummonSource = VerifiedBlobSource  # banner_delivery needs queries only
_open_contained_blob = open_contained_blob  # Compatibility alias for tests.


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def owned_name(relative):
    match = re.fullmatch(r'(?:banner/)?(?:en|common_lang)/sd/static_banner/gacha/sub/(ios-fit-[a-f0-9]{64}\.png)', relative)
    return match[1] if match else None


@dataclass(frozen=True)
class ImageArtifact:
    """Verified metadata for one immutable fitted summon PNG."""
    path: str
    size: int
    sha256: str
    width: int
    height: int


@dataclass(frozen=True)
class Banners:
    root: Path
    directory: Path
    manifest: dict
    files: dict[str, ImageArtifact]

    def _artifact(self, relative):
        name = owned_name(relative)
        return self.files.get(PREFIX + name) if name else None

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
        with _open_contained_blob(self.root, self.directory, artifact.path) as stream:
            verify_and_rewind(stream, artifact.size, artifact.sha256, 'Prepared summon artwork checksum mismatch')
            yield VerifiedBlob(stream, artifact.size)

    def lookup(self, relative):
        """One-image verified compatibility helper; never cache returned bytes."""
        with self.open_verified(relative) as opened:
            return None if opened is None else opened.stream.read(opened.size)

    def describe(self):
        source = self.manifest['sources']
        return {'ok': True, 'scope': SCOPE, 'generation': self.manifest['generation'],
                'images': len(self.manifest['images']), 'files': len(self.files),
                'sources': len(source['images']), 'missing': list(source['missing']),
                'directory': str(self.directory), 'gameplay_ready': False}

    def project(self, spec):
        """Fit detail/carousel names using actual wire layout; preserve bare list names."""
        if not isinstance(spec, dict):
            return spec
        out = copy.deepcopy(spec)
        layouts = {str(row.get('X1IuZnj2')): 'paid' if str(row.get('7xBNR2MH', '0')) in ('1', '2') else 'base'
                   for row in out.get('PcUrGH13', []) if isinstance(row, dict)}
        for tag in ('IC0ueV5s', '4D5k8dpI'):
            for row in out.get(tag, []):
                if not isinstance(row, dict) or not isinstance(row.get('4yT7FUqj'), str):
                    continue
                mode = layouts.get(str(row.get('X1IuZnj2')))
                if mode is None:
                    continue
                parts = row['4yT7FUqj'].split(',')
                for index, part in enumerate(parts):
                    fields = part.split(':')
                    if len(fields) == 2 and fields[0].isdigit():
                        image = self.manifest['images'].get(mode + ':' + fields[1])
                        if image is not None:
                            parts[index] = fields[0] + ':' + Path(image['path']).name
                row['4yT7FUqj'] = ','.join(parts)
        return out


def collect(config, *, pipeline: int | None = None):
    try:
        return banner_inputs.collect(config, pipeline=pipeline)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f'Invalid summon artwork metadata: {exc}') from exc


def inspect(config, *, pipeline: int | None = None, snapshot_sources=None):
    try:
        return banner_inputs.inspect(config, pipeline=pipeline, snapshot_sources=snapshot_sources)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f'Invalid summon artwork metadata: {exc}') from exc


def _read_manifest(root, pointer):
    """Verify the snapshot pointer, manifest digest, and top-level manifest header."""
    with open_regular(pointer) as stream:
        ref = json.loads(stream.read())
    if (set(ref) != {'version', 'directory', 'manifest_sha256'} or type(ref['version']) is not int or ref['version'] != 1
            or not re.fullmatch(r'[0-9]{8}-[a-f0-9]{64}', ref['directory'])):
        raise ValueError('invalid pointer')
    directory = private_path(root, Path(POINTER).parent / ref['directory'])
    with _open_contained_blob(root, directory, 'manifest.json') as stream:
        raw = stream.read()
    if digest(raw) != ref['manifest_sha256']:
        raise ValueError('manifest checksum mismatch')
    doc = json.loads(raw)
    if (set(doc) != {'version', 'scope', 'source_root', 'generation', 'fingerprint', 'sources', 'images'}
            or type(doc['version']) is not int or doc['version'] != 1 or doc['scope'] != SCOPE
            or type(doc['generation']) is not int or not 1 <= doc['generation'] <= 99999999
            or not isinstance(doc['source_root'], str) or not Path(doc['source_root']).is_absolute()
            or not re.fullmatch(r'[a-f0-9]{64}', doc['fingerprint'])
            or ref['directory'] != f"{doc['generation']:08d}-{doc['fingerprint']}"):
        raise ValueError('invalid manifest')
    return directory, doc


def _validate_sources(doc):
    """Validate recorded source inventory and expected frame keys before reading PNGs."""
    source = doc['sources']
    if (set(source) != {'documents', 'images', 'missing', 'requested', 'banners', 'pipeline', 'pillow'}
            or set(source['documents']) not in (
                set(banner_inputs.DOCUMENTS),
                set(banner_inputs.PRIOR_ALL_DOCUMENTS),
                set(banner_inputs.ALL_DOCUMENTS),
            )
            or any(not re.fullmatch(r'[a-f0-9]{64}', value) for value in source['documents'].values())
            or type(source['pipeline']) is not int or source['pipeline'] < 1 or not isinstance(source['pillow'], str)
            or type(source['banners']) is not int or source['banners'] < 1
            or source['requested'] != sorted(set(source['requested']))
            or source['missing'] != sorted(set(source['requested']) - set(source['images']))
            or not set(source['images']) <= set(source['requested'])
            or not all(banner_inputs.safe_name(name) for name in source['requested'])
            or set(doc['images']) != {mode + ':' + name for name in source['images'] for mode in banner_fit.FRAMES}):
        raise ValueError('invalid source inventory')


def _load_image(root, directory, key, entry, source_images, verified, *, dimensions_only=False):
    """Validate one recorded output entry and return its verified ImageArtifact metadata."""
    name, mode = entry['source'], entry['mode']
    original = source_images[name]
    if (set(original) != {'path', 'sha256', 'width', 'height'}
            or not re.fullmatch(r'[a-f0-9]{64}', original['sha256'])
            or type(original['width']) is not int or original['width'] < 1
            or type(original['height']) is not int or original['height'] < 1
            or set(entry) != {'source', 'mode', 'path', 'sha256', 'size', 'width', 'height'}
            or key != mode + ':' + name or mode not in banner_fit.FRAMES
            or not re.fullmatch(r'[a-f0-9]{64}', entry['sha256'])
            or entry['path'] != PREFIX + 'ios-fit-' + entry['sha256'] + '.png'
            or type(entry['size']) is not int or entry['size'] < 1
            or type(entry['width']) is not int or type(entry['height']) is not int):
        raise ValueError('invalid image identity')
    expected = banner_fit.dimensions((original['width'], original['height']), mode)
    if ((entry['width'], entry['height']) != expected
            or (entry['width'], entry['height']) == (original['width'], original['height'])
            and entry['sha256'] != original['sha256']):
        raise ValueError('image checksum or dimensions disagree')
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
            raise ValueError('image checksum or dimensions disagree')
        return artifact
    with _open_contained_blob(root, directory, artifact.path) as stream:
        image = stream.read(artifact.size + 1)
    if len(image) != artifact.size or digest(image) != artifact.sha256:
        raise ValueError('image checksum or dimensions disagree')
    inspector = banner_fit.inspect_dimensions if dimensions_only else banner_fit.inspect
    if inspector(image) != (artifact.width, artifact.height):
        raise ValueError('image checksum or dimensions disagree')
    return artifact


def _open_snapshot_header(config):
    """Verify pointer, manifest, and source inventory without reading PNG blobs."""
    pointer = private_path(config.root, POINTER)
    if not pointer.exists():
        if pointer.is_symlink():
            raise ValueError('Invalid summon artwork pointer')
        return None
    try:
        directory, doc = _read_manifest(config.root, pointer)
        _validate_sources(doc)
        return directory, doc
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f'Invalid summon artwork snapshot: {exc}') from exc


def _load_images(root, directory, doc, *, validated_sources=None):
    """Validate and bind all recorded output images for an opened snapshot header."""
    try:
        dimensions_only = validated_sources is not None and doc['sources'] == validated_sources.sources
        files = {}
        for key, entry in doc['images'].items():
            artifact = _load_image(
                root,
                directory,
                key,
                entry,
                doc['sources']['images'],
                files,
                dimensions_only=dimensions_only,
            )
            files[artifact.path] = artifact
        return Banners(root, directory, doc, files)
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f'Invalid summon artwork snapshot: {exc}') from exc


def load(config):
    """Load recorded facts only; a missing snapshot is distinct from a corrupt one."""
    header = _open_snapshot_header(config)
    if header is None:
        return None
    directory, doc = header
    return _load_images(config.root, directory, doc)


def current(config):
    header = _open_snapshot_header(config)
    if header is None:
        return None
    directory, doc = header
    snapshot_sources = doc['sources']['images'] if doc['source_root'] == str(config.data) else None
    inputs = inspect(config, snapshot_sources=snapshot_sources)
    if (doc['fingerprint'] != inputs.fingerprint or doc['sources'] != inputs.sources
            or doc['source_root'] != str(config.data)):
        raise ValueError('Summon artwork is stale. Run prepare-banners.')
    return _load_images(config.root, directory, doc, validated_sources=inputs)


def verify(config):
    try:
        snapshot = current(config)
        if snapshot is None:
            return {'ok': False, 'scope': SCOPE, 'prepared': False, 'gameplay_ready': False,
                    'error': 'No summon artwork snapshot. Run prepare-banners.'}
        return {**snapshot.describe(), 'prepared': True}
    except (OSError, ValueError) as exc:
        return {'ok': False, 'scope': SCOPE, 'error': str(exc), 'gameplay_ready': False}


def prepare(config, *, renderer: banner_fit.BannerFrameRenderer | None = None):
    with InstanceLock(config.root):
        old = load(config)
        active_renderer = banner_fit.DEFAULT_RENDERER if renderer is None else renderer
        inputs = collect(config, pipeline=active_renderer.pipeline)
        if old is not None and old.manifest['fingerprint'] == inputs.fingerprint:
            if old.manifest['sources'] != inputs.sources or old.manifest['source_root'] != str(config.data):
                raise ValueError('Invalid summon snapshot provenance')
            return {**old.describe(), 'prepared_now': False}
        generation = old.manifest['generation'] + 1 if old else 1
        if generation > 99999999:
            raise ValueError('Summon artwork generation is out of range')
        modes = tuple(banner_fit.FRAMES)
        entries, outputs = {}, {}
        for name, raw in inputs.images.items():
            original = inputs.sources['images'][name]
            size = (original['width'], original['height'])
            seen = set()
            for frame in active_renderer.render_frames(raw, modes):
                mode = frame.mode
                if mode not in banner_fit.FRAMES or mode in seen:
                    raise ValueError('Fitted summon image returned unexpected frame mode')
                seen.add(mode)
                image = frame.raw
                sha = digest(image); width, height = banner_fit.inspect(image)
                if ((width, height) != banner_fit.dimensions(size, mode)
                        or (width, height) == size and sha != original['sha256']):
                    raise ValueError('Fitted summon image disagrees with its source dimensions')
                key = mode + ':' + name
                entries[key] = {'source': name, 'mode': mode, 'path': PREFIX + 'ios-fit-' + sha + '.png',
                                'sha256': sha, 'size': len(image), 'width': width, 'height': height}
                outputs[key] = image
            if seen != set(modes):
                raise ValueError('Fitted summon image missed required frame modes')
        doc = {'version': 1, 'scope': SCOPE, 'source_root': str(config.data), 'generation': generation,
               'fingerprint': inputs.fingerprint, 'sources': inputs.sources, 'images': entries}
        directory = _publish(config, doc, outputs, pointer_name=POINTER, entries=entries)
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
        snapshot = Banners(config.root, directory, doc, files)
        return {**snapshot.describe(), 'prepared_now': True}
