"""Collect summon artwork without importing the engine or populating its indexes."""
from dataclasses import dataclass
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path

from ios_server import banner_fit
from revival_late_summons import (
    AUTHORED_ART_HYDRATION_IDS,
    LATE_JP_BANNER_IDS,
    PRIOR_LATE_JP_BANNER_IDS,
    load_art_overrides as load_late_art_overrides,
    load_banners as load_late_banners,
)

HERE = Path(__file__).resolve().parents[1] / 'server'
DOCUMENTS = tuple('gacha_' + name + '.json' for name in ('catalogue', 'community', 'named', 'authored', 'deals', 'standard'))
PRIOR_LATE_DOCUMENTS = tuple(f'summon/full/{bid}.json' for bid in PRIOR_LATE_JP_BANNER_IDS)
PRIOR_ALL_DOCUMENTS = DOCUMENTS + PRIOR_LATE_DOCUMENTS
LATE_DOCUMENTS = tuple(f'summon/full/{bid}.json' for bid in LATE_JP_BANNER_IDS)
AUTHORED_ART_DOCUMENTS = tuple(f'summon/full/{bid}.json' for bid in AUTHORED_ART_HYDRATION_IDS)
ALL_DOCUMENTS = DOCUMENTS + LATE_DOCUMENTS + AUTHORED_ART_DOCUMENTS
DEFAULT = 'generalpu_bn_gacha1_blackfriday.png'
DETAIL_URL = 'banner/en/sd/static_banner/gacha/sub'
_DOCUMENT_KEYS = frozenset((
    'banners',
    'id',
    'serve',
    'art',
    'banner',
    'banner_en',
    'detail_banner',
    'detail_banner_en',
    'detail_extra',
))
_PRUNED = {'__pruned__': None}


def _slim_object(obj):
    """Discard gacha subtrees outside names() while keeping empty vs non-empty dict semantics."""
    if not obj:
        return obj
    kept = {key: obj[key] for key in _DOCUMENT_KEYS if key in obj}
    return kept if kept else _PRUNED


def safe_name(name):
    return (isinstance(name, str) and name.lower().endswith('.png') and name not in ('.', '..')
            and not any(char in name for char in '/\\\0,:'))


def names(documents, default, *, extra_banners=(), art_overrides=None):
    """Mirror catalogue identity precedence; collect both locale overrides and step extras."""
    by_id = {}
    for name in DOCUMENTS[:-2]:
        for row in documents[name]['banners']:
            by_id[str(row['id'])] = row
    for row in extra_banners:
        by_id[str(row['id'])] = row
    if art_overrides:
        for bid, art in art_overrides.items():
            if bid in by_id and not by_id[bid].get('art'):
                by_id[bid] = dict(by_id[bid], art=art)
    for row in documents[DOCUMENTS[-2]]['banners']:
        by_id[str(row['id'])] = row
    for row in documents[DOCUMENTS[-1]]['banners']:
        if row.get('serve', True):
            by_id.setdefault(str(row['id']), row)
    result = set()
    for row in by_id.values():
        art = row.get('art') or {}
        for suffix in ('', '_en'):
            # English falls back to the non-localized field, just like _gacha_art.
            detail = art.get('detail_banner' + suffix) or art.get('detail_banner')
            main = art.get('banner' + suffix) or art.get('banner') or default
            result.add(detail or main)
        result.update(art.get('detail_extra') or [])
    if not all(safe_name(name) for name in result):
        raise ValueError('Invalid summon artwork filename')
    return sorted(result), len(by_id)


@dataclass(frozen=True)
class SourceInventory:
    """Read-only summon source metadata and fingerprint without retained PNG bodies."""
    sources: dict
    fingerprint: str


@dataclass(frozen=True)
class Inputs:
    images: dict
    sources: dict
    fingerprint: str


def _load_sources():
    """Read and hash summon metadata documents and resolve requested artwork names."""
    docs, hashes = {}, {}
    for name in DOCUMENTS:
        path = HERE / name
        if not path.resolve().is_relative_to(HERE.resolve()):
            raise ValueError('Summon metadata escapes the server content tree')
        raw = path.read_bytes()
        hashes[name] = hashlib.sha256(raw).hexdigest()
        docs[name] = json.loads(raw, object_hook=_slim_object)
        del raw
    extra_banners, extra_hashes = load_late_banners(HERE, object_hook=_slim_object, with_hashes=True)
    hashes.update(extra_hashes)
    art_overrides, art_hashes = load_late_art_overrides(HERE, object_hook=_slim_object, with_hashes=True)
    hashes.update(art_hashes)
    wanted, count = names(
        docs,
        os.environ.get('GACHA_DEFAULT_BANNER_ART') or DEFAULT,
        extra_banners=extra_banners,
        art_overrides=art_overrides,
    )
    return hashes, wanted, count


def _fallback_index(data_root, env, wanted):
    """Index canonical extracted and community artwork paths by filename within data_root."""
    native = Path(env['CDN_ROOT']); extracted = Path(env['ART_ROOT'])
    summon_art = extracted.parent / 'summon_art'
    roots = [extracted / relative for relative in ('en/banner', 'en/gacha', 'common_lang/banner', 'common_lang/gacha')]
    roots += [Path(env['COMMUNITY_ART_ROOT']), native/'en/sd/static_banner', native/'common_lang/sd/static_banner',
              native/'en/sd/area', native/'common_lang/sd/area',
              summon_art/'sub', summon_art/'main', summon_art/'base']
    index = {}
    for root in dict.fromkeys(roots):
        if not root.resolve().is_relative_to(data_root):
            raise ValueError('Summon artwork root escapes shared data: ' + str(root))
        for path in sorted(root.rglob('*')):
            if path.name in wanted:
                if not path.resolve().is_relative_to(data_root):
                    raise ValueError('Summon artwork escapes shared data: ' + str(path))
                if path.is_file():
                    index.setdefault(path.name, path)
    return index


def _source_matches_snapshot(snapshot_sources, name: str, relative_path: str, sha256: str) -> bool:
    if not isinstance(snapshot_sources, dict):
        return False
    expected = snapshot_sources.get(name)
    return (
        isinstance(expected, dict)
        and expected.get('path') == relative_path
        and expected.get('sha256') == sha256
    )


def _collect_images(data_root, env, wanted, index, *, keep_images=True, snapshot_sources=None):
    """Select exact or fallback PNGs inside data_root and verify/release each buffer."""
    # Exact native URLs win before the canonical extracted/community basename fallback.
    exact = [Path(env[key]) for key in ('CDN_OVERLAY', 'CDN_ROOT')]
    images, records, missing = {}, {}, []
    for name in wanted:
        selected = None
        for root in exact:
            path = root / DETAIL_URL / name
            if not path.resolve().is_relative_to(data_root):
                raise ValueError('Summon artwork escapes shared data: ' + str(path))
            if path.is_file():
                selected = path; break
        selected = selected or index.get(name)
        if selected is None:
            missing.append(name)
            continue
        raw = selected.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        rel_path = str(selected.relative_to(data_root))
        if _source_matches_snapshot(snapshot_sources, name, rel_path, sha):
            size = banner_fit.inspect_dimensions(raw)
        else:
            size = banner_fit.inspect(raw)
        records[name] = {'path': rel_path, 'sha256': sha, 'width': size[0], 'height': size[1]}
        if keep_images:
            images[name] = raw
    return images, records, missing


def _build_inventory(config, *, pipeline: int | None = None, keep_images: bool = True, snapshot_sources=None):
    active_pipeline = banner_fit.DEFAULT_RENDERER.pipeline if pipeline is None else pipeline
    if type(active_pipeline) is not int or active_pipeline < 1:
        raise ValueError('Invalid summon renderer pipeline')
    env = config.engine_environment()
    hashes, wanted, count = _load_sources()
    index = _fallback_index(config.data, env, wanted)
    images, records, missing = _collect_images(
        config.data, env, wanted, index, keep_images=keep_images, snapshot_sources=snapshot_sources
    )
    sources = {'documents': hashes, 'images': records, 'missing': missing, 'requested': wanted,
               'banners': count, 'pipeline': active_pipeline, 'pillow': version('Pillow')}
    fingerprint = hashlib.sha256(json.dumps(sources, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    return Inputs(images, sources, fingerprint) if keep_images else SourceInventory(sources, fingerprint)


def collect(config, *, pipeline: int | None = None) -> Inputs:
    """Collect source metadata and raw PNG bytes for explicit snapshot preparation."""
    return _build_inventory(config, pipeline=pipeline, keep_images=True)


def inspect(config, *, pipeline: int | None = None, snapshot_sources=None) -> SourceInventory:
    """Inspect source freshness facts without retaining gacha subtrees or PNG bodies."""
    return _build_inventory(config, pipeline=pipeline, keep_images=False, snapshot_sources=snapshot_sources)
