"""Recreate recorded story scenes with the original native map/event formats.

The source is data/events/season2-story-scenes.json. Terrain uses complete
PNG atlases and native UV references. Explicitly approved generated artwork
is recorded separately from original archive assets.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import io
import json
import struct
import subprocess
import sys
import shutil
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "source/exvius"), str(ROOT / "tools/vendor/python")]
from PIL import Image
import cv2
import numpy as np
from cricodecs import cpk
from repair_quest_chains import encode_events

SOURCE = ROOT / "data/events/season2-story-scenes.json"
REPORT = ROOT / "build/release/beta/r55/scene-recreation-work.json"
TERRAIN = (
    "data/client/files/common_lang/sd/map2/02/Ver25_550210100.cpk",
    "data/client/files/common_lang/sd/map/11/Ver27_111010200.cpk",
)
FFMPEG = "C:/Program Files/FFmpeg/bin/ffmpeg.exe"
TILE = 58
SCENE_FILES = {
    "7500101": ("397500101", "750010101", 7),
    "7500106": ("397500102", "750010102", 6),
    "7500108": ("397500103", "750010103", 7),
    "7500201": ("397500201", "750020101", 11),
    "7500207": ("397500202", "750020102", 16),
    "7500301": ("397500301", "750030101", 12),
    "7500307": ("397500302", "750030102", 12),
    "7500401": ("397500401", "750040101", 6),
    "7500407": ("397500402", "750040102", 9),
    "7500501": ("397500501", "750050101", 14),
    "7500507": ("397500502", "750050102", 13),
    "7500601": ("397500601", "750060101", 6),
    "7500606": ("397500602", "750060102", 9),
    "7500608": ("397500603", "750060103", 12),
    "7500701": ("397500701", "750070101", 15),
    "7500707": ("397500702", "750070102", 6),
    "7500801": ("397500801", "750080101", 6),
    "7500807": ("397500802", "750080102", 15),
}
SCENE_BATCH_MODULES = ("recreate_story_batch_a", "recreate_story_batch_b", "recreate_story_batch_c",
                       "recreate_story_batch_root", "recreate_story_batch_828", "recreate_story_batch_801",
                       "recreate_story_batch_801_p2", "recreate_story_batch_823", "recreate_story_batch_823_p2",
                       "recreate_story_batch_878", "recreate_story_batch_878_p2",
                       "recreate_story_batch_775", "recreate_story_batch_775_p2",
                       "recreate_story_batch_780", "recreate_story_batch_780_p2",
                       "recreate_story_batch_806", "recreate_story_batch_806_p2")


def scene_batches():
    for name in SCENE_BATCH_MODULES:
        if (ROOT/"source/exvius"/(name+".py")).is_file():
            yield __import__(name)


def scene_file(mission_id):
    if mission_id in SCENE_FILES:
        return SCENE_FILES[mission_id]
    for module in scene_batches():
        if mission_id in module.SCENE_FILES:
            return module.SCENE_FILES[mission_id]
    raise ValueError(f"No individually authored script binding for {mission_id}")


def script_binding(scene):
    binding = scene["native"].get("script_binding")
    if binding:
        ident, filename, version = binding
        if ident not in scene["resource_plan"]["scripts"] or resource_versions()[ident] != version:
            raise ValueError("Additional script must retain its existing Exvius resource and version")
        return ident, filename, version
    return scene_file(scene["mission_id"])


def scene_parts(scene):
    yield scene
    for part in scene["native"].get("additional_event_parts", ()):
        yield {**scene, "native": part}


def expanded_scenes(value):
    return [part for scene in value["scenes"] if "native" in scene for part in scene_parts(scene)]


def bind_scene_phases(scene, value):
    """Use the native engine's existing explicit map/event phase contract."""
    parts = list(scene_parts(scene))
    common = list(dict.fromkeys(rid for p in parts for rid in p["native"].get("common_resource_ids", ())))
    if len(parts) == 1 and not common:
        return
    resources = {r["9ZCEWn0z"]: r for r in map(json.loads,
        (ROOT/"data/mst_decoded/F_RESOURCE_MST.ndjson").read_text(encoding="utf8").splitlines())}
    if any(rid not in resources for rid in common):
        raise ValueError("A scene common dependency must retain an existing Exvius resource")
    phases = [[p["native"]["existing_map"]["resource_id"] if "existing_map" in p["native"]
               else map_binding(p, value)[0], script_binding(p)[0]] for p in parts]
    paths = [ROOT/"data/mst_decoded/F_MAP_EXT_RESOURCE_MST.ndjson",
             ROOT/"data/overlay/mst/Ver116_En90A5BC.dat"]
    for path in paths:
        backup = ROOT/"backup/story-scene-recreation"/path.relative_to(ROOT)
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, backup)
        raw = path.read_bytes()
        lines = raw.splitlines(keepends=True)
        found = [i for i, line in enumerate(lines) if line.strip()
                 and (r := json.loads(line)).get("Lxj5u3WB") == "1"
                 and r.get("6uIYE15X") == scene["mission_id"]]
        if len(found) > 1:
            raise ValueError("Conflicting original scene resource phase owners")
        row = json.loads(lines[found[0]]) if found else {
            "Lxj5u3WB": "1", "6uIYE15X": scene["mission_id"], "a3u6d1re": "0", "ECcDwp14": "", "Y4PER0gB": ""}
        existing = row.get("exvius_map_phases")
        if existing is not None and existing != phases:
            raise ValueError("An existing explicit map/event phase binding differs")
        ids = list(filter(None, row["Y4PER0gB"].split(",")))
        row["Y4PER0gB"] = ",".join(dict.fromkeys([*ids, *common]))
        row.update(exvius_map_phase_start="0", exvius_map_phases=phases,
            provenance="Recorded scene recreation. Existing Exvius map/event resources and original common-bank IDs retained. Explicit phase grouping follows native op_mission_data.cpp resources() and the existing7331006 two-map binding.")
        encoded = json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode("utf8")+b"\n"
        if found:
            lines[found[0]] = encoded
        else:
            if lines and not lines[-1].endswith(b"\n"):
                lines[-1] += b"\n"
            lines.append(encoded)
        path.write_bytes(b"".join(lines))


def save_source(value):
    scenes = value.get("scenes") if isinstance(value, dict) else None
    if (not isinstance(scenes, list) or len(scenes) != 299
            or len({s["mission_id"] for s in scenes}) != 299
            or len(value.get("sources", {})) != 15):
        raise ValueError("Refusing to overwrite the complete scene source with an incomplete record")
    SOURCE.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


def save_scene(scene):
    """Commit one owned scene without overwriting another author's progress."""
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(value["scenes"]) if s["mission_id"] == scene["mission_id"])
        value["scenes"][index] = scene
        save_source(value)


def load_source():
    from plan_story_scenes import source_lock
    with source_lock():
        return json.loads(SOURCE.read_text(encoding="utf8"))


@lru_cache(maxsize=1)
def resource_versions():
    return {r["Nnb20keZ"]: int(r["OzT5lSz3"]) for r in map(json.loads,
        (ROOT/"data/mst_decoded/F_RESOURCE_MAP_VERSION_MST_LOCALIZE.ndjson").read_text(encoding="utf8").splitlines())}


def map_binding(scene, value):
    maps = scene["resource_plan"]["maps"]
    ident = scene["native"].get("map_resource_id")
    if "existing_map_extension" in scene["native"]:
        extension = scene["native"]["existing_map_extension"]
        ident = extension["resource_id"]
        if ident not in maps:
            raise ValueError("The extended map must retain its Exvius resource")
        name = Path(extension["cpk"]).name
        return ident, name.split("_", 1)[1].removesuffix(".cpk"), extension["version"]
    if ident is None:
        if len(maps) != 1:
            raise ValueError("A scene with multiple maps must name its authored map resource")
        ident = maps[0]
    if ident not in maps:
        raise ValueError("The authored map must preserve an existing Exvius resource")
    if ident == "297501":
        return ident, "750010100", 11
    first = next(s for s in value["scenes"] if ident in s["resource_plan"]["maps"])
    _, event_file, _ = scene_file(first["mission_id"])
    return ident, event_file[:-2]+"00", resource_versions()[ident]


def event_relative(scene):
    _, file_id, version = script_binding(scene)
    return f"common_lang/sd/event/SPR6/Ver{version}_{file_id}.cpk"


def map_relative(scene, value):
    extension = scene["native"].get("existing_map_extension")
    if extension:
        return extension["cpk"].removeprefix("data/client/files/")
    _, file_id, version = map_binding(scene, value)
    return f"common_lang/sd/map/SPR6/Ver{version}_{file_id}.cpk"


def original_map_reader():
    spec = importlib.util.spec_from_file_location("story_map_header", ROOT / "source/build/audit-map-backgrounds-20261102.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.map_header


def package(relative):
    archive = cpk.load(str(ROOT / relative))
    members = {entry.full_path: i for i, entry in enumerate(archive.file_infos())}
    return archive, members


def original_room_objects(raw, version, room):
    """Read the same original object records emitted by scene_binaries."""
    _, _, width, height, _, _, start, _ = room
    cells = width*height
    offset = start+15
    for _ in range(4):
        present = raw[offset]
        offset += 1+(cells*4 if present else 0)
    offset += cells*4 if version >= 1033 else 0
    offset += cells*(2 if version >= 1015 else 1)
    if version >= 1019:
        for _ in range(2 if version >= 1040 else 1):
            count = struct.unpack_from(">i", raw, offset)[0]
            offset += 4+9*count
    count = struct.unpack_from(">h", raw, offset)[0]
    offset += 2
    result = []
    for _ in range(count):
        x, y, w, h, hit, display = struct.unpack_from(">iihhBB", raw, offset)
        offset += 14
        if display:
            tex, u, v, setting, pattern, interval, layer, flip, scale = struct.unpack_from(">hhhBBBBBh", raw, offset)
            offset += 13
            result.append((x, y, w, h, tex, u, v, layer, flip, scale))
        if hit:
            offset += 8
    return result


def original_room_candidates(mission_id, relative, seconds, scale=(1.535, 1.535), include_objects=True):
    """Register an actual source frame against intact original native rooms."""
    value = load_source()
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission_id)
    archive, members = package(relative)
    raw = archive.file_bytes(members["map.bin"])
    version, names, rooms, _ = original_map_reader()(raw)
    atlases = {i: Image.open(io.BytesIO(archive.file_bytes(members[n]))).convert("RGBA")
               for i, n in names.items() if n in members}
    image = frame(recording(scene["source"]["recording"]), seconds)[:463]
    sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=.01)
    source_keys, source_desc = sift.detectAndCompute(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), None)
    cache, candidates = {}, []
    sx, sy = scale if scale is not None else (1.535, 1.535)
    for room_record in rooms:
        room, _, width, height, _, layers, _, _ = room_record
        canvas = Image.new("RGBA", (width*TILE, height*TILE))
        planes = [list(struct.iter_unpack(">hh", p)) if p else [(-1, -1)]*(width*height) for p in layers]
        objects = original_room_objects(raw, version, room_record) if include_objects else []
        def draw_plane(plane):
            for index, (atlas, uv) in enumerate(plane):
                if atlas < 0 or uv < 0 or atlas not in atlases:
                    continue
                key = atlas, uv
                if key not in cache:
                    texture = atlases[atlas]
                    columns = texture.width//TILE
                    x, y = uv % columns*TILE, uv//columns*TILE
                    cache[key] = texture.crop((x, y, x+TILE, y+TILE))
                canvas.alpha_composite(cache[key], (index % width*TILE, index//width*TILE))
        if len(planes) == 5:
            draw_plane(planes[-1])
            planes = planes[:-1]
        for layer in range(5):
            if layer < len(planes):
                draw_plane(planes[layer])
            for x, y, w, h, tex, u, v, z, flip, percent in objects:
                if z != layer or tex not in atlases or flip not in (0, 1) or percent <= 0:
                    continue
                # This is the client's original UV sampling for a full map
                # render, never an exported frame or artwork partition.
                graphic = atlases[tex].crop((u, v, u+w, v+h))
                if flip:
                    graphic = graphic.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                if percent != 100:
                    graphic = graphic.resize((max(1, round(w*percent/100)), max(1, round(h*percent/100))), Image.Resampling.NEAREST)
                canvas.alpha_composite(graphic, (x, y))
        small = cv2.resize(np.array(canvas.convert("RGB")), None,
                           fx=1/sx, fy=1/sy, interpolation=cv2.INTER_AREA)
        keys, descriptors = sift.detectAndCompute(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), None)
        if source_desc is None or descriptors is None:
            continue
        matches = [a for a, b in cv2.BFMatcher().knnMatch(source_desc, descriptors, k=2)
                   if a.distance < .72*b.distance]
        if len(matches) < 5:
            continue
        source = np.float32([source_keys[a.queryIdx].pt for a in matches])
        target = np.float32([keys[a.trainIdx].pt for a in matches])*[sx, sy]
        matrix, mask = cv2.estimateAffine2D(source, target, method=cv2.RANSAC, ransacReprojThreshold=2)
        if (matrix is not None and int(mask.sum()) >= 5
                and (scale is None or (abs(matrix[0, 0]-sx) < .04 and abs(matrix[1, 1]-sy) < .04))
                and abs(matrix[0, 1]) < .02 and abs(matrix[1, 0]) < .02):
            candidates.append({"room": room, "matrix": matrix.tolist(),
                               "inliers": int(mask.sum()), "pairs": len(matches),
                               "original_objects": len(objects),
                               "dimensions": [width, height]})
    return {"original_cpk": relative, "format_version": version, "source_seconds": seconds,
            "candidates": sorted(candidates, key=lambda a: -a["inliers"])}


def recording(video="WWQ4jXAcRpM"):
    source = load_source()["sources"][video]
    path = ROOT / source["file"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError("The inspected source recording changed")
    return path


@lru_cache(maxsize=1)
def recording_viewports():
    sources = load_source()["sources"]
    return {str((ROOT/s["file"]).resolve()).lower():
            ([436, 0, 410, 720] if video == "WWQ4jXAcRpM" else s["viewport"])
            for video, s in sources.items()}


def frame(path, seconds, viewport=None):
    result = subprocess.run([FFMPEG, "-v", "error", "-ss", str(seconds), "-i", str(path),
                             "-frames:v", "1", "-an", "-f", "image2pipe", "-vcodec", "png", "pipe:1"],
                            capture_output=True, check=True)
    full = np.array(Image.open(io.BytesIO(result.stdout)).convert("RGB"))
    viewport = viewport or recording_viewports().get(str(Path(path).resolve()).lower())
    if viewport is None:
        raise ValueError("A verified recording viewport is required")
    x, y, width, height = viewport
    world = full[y:y+height, x:x+width]
    if world.shape[:2] != (height, width):
        raise ValueError("The recorded viewport extends beyond its source")
    return np.array(Image.fromarray(world).resize((410, 720), Image.Resampling.LANCZOS))


def terrain_sources(extra=(), authored=()):
    read = original_map_reader()
    textures = {}
    maps = []
    for relative in dict.fromkeys((*TERRAIN, *extra)):
        archive, members = package(relative)
        _, atlas, blocks, _ = read(archive.file_bytes(members["map.bin"]))
        names = list(atlas.values())
        if relative in extra:
            names += [name for name in members if name.startswith("mapchip_") and name.endswith(".png")]
        for name in dict.fromkeys(names):
            if name not in members:
                continue
            body = archive.file_bytes(members[name])
            key = hashlib.sha256(body).hexdigest()
            textures.setdefault(key, {"name": name, "source": relative, "bytes": body,
                                      "rgba": np.array(Image.open(io.BytesIO(body)).convert("RGBA"))})
        maps.append((relative, archive, members, atlas, blocks))
    for asset in authored:
        path = (ROOT / asset["path"]).resolve()
        if not path.is_relative_to((ROOT / "data/events/art").resolve()):
            raise ValueError("Authored terrain must use the established scene art source")
        body = path.read_bytes()
        key = hashlib.sha256(body).hexdigest()
        if key != asset["sha256"]:
            raise ValueError("Authored terrain differs from its recorded source")
        textures.setdefault(key, {"name": asset["name"], "source": asset["path"],
                                  "provenance": asset["provenance"], "bytes": body,
                                  "rgba": np.array(Image.open(io.BytesIO(body)).convert("RGBA"))})
    return textures, maps


def native_grid_evidence(image, textures, *, contrast_threshold=.04, dialogue_top=None):
    """Fit original atlas feature positions to the recorded native tile grid."""
    sift = cv2.SIFT_create(nfeatures=5000, contrastThreshold=contrast_threshold)
    mask = np.full(image.shape[:2], 255, np.uint8)
    mask[:62, :110] = 0
    mask[:62, -65:] = 0
    if dialogue_top is not None:
        mask[dialogue_top:] = 0
    mask[160:310, 170:285] = 0
    keys, descriptors = sift.detectAndCompute(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), mask)
    pairs = []
    for key, texture in textures.items():
        atlas = cv2.cvtColor(texture["rgba"], cv2.COLOR_RGBA2GRAY)
        original, values = sift.detectAndCompute(atlas, None)
        if values is None:
            continue
        for candidates in cv2.BFMatcher().knnMatch(descriptors, values, k=2):
            if len(candidates) != 2:
                continue
            match, runner_up = candidates
            x, y = original[match.trainIdx].pt
            if match.distance >= .65 * runner_up.distance or min(x % TILE, y % TILE, TILE-x % TILE, TILE-y % TILE) <= 6:
                continue
            pairs.append({"frame": list(keys[match.queryIdx].pt), "atlas": [x, y], "texture": key})
    if len(pairs) < 20:
        raise ValueError("Insufficient original terrain feature matches")
    p = np.array([[*r["frame"], r["atlas"][0] % TILE, r["atlas"][1] % TILE] for r in pairs])
    results = []
    for sx in np.arange(1.44, 1.641, .002):
        for sy in np.arange(1.44, 1.641, .002):
            residual = np.column_stack(((p[:, 0]*sx-p[:, 2]) % TILE, (p[:, 1]*sy-p[:, 3]) % TILE))
            histogram, _, _ = np.histogram2d(residual[:, 0], residual[:, 1], bins=29, range=[[0, TILE], [0, TILE]])
            peak = np.unravel_index(histogram.argmax(), histogram.shape)
            results.append((int(histogram.max()), float(sx), float(sy), [int(i)*2+1 for i in peak]))
    results.sort(reverse=True)
    if results[0][0] < 20:
        raise ValueError("Original atlas candidates do not establish the native terrain grid")
    return {"feature_pairs": pairs, "best_grid_fits": results[:12],
            "method": "Original native 58px atlas feature positions, modulo the native tile size. Observed video-to-native scale and phase only."}


def scene_profile(mission_id):
    if mission_id == "7500101":
        return None
    if mission_id == "7500106":
        return {"frames": [148.25, 144, 142, 140.75, 161.575, 180.175], "dialogue_top": 463,
                "full_view_frames": [140.75, 142, 144],
                "canvas_cells": [20, 40], "register_neighbours": True,
                "actor_bounds": [], "tracked_npcs": ["100008400", "100008700"],
                "reference_seconds": 148.25}
    if mission_id == "7500108":
        return {"frames": [212.125, 208, 220.875, 226.125, 228.5, 231.019, 234.875, 243.25, 245],
                "dialogue_top": 463, "canvas_cells": [20, 32],
                "grid_origin_cells": [9, 9], "full_view_frames": [208, 228.5, 245],
                "actor_bounds": [], "tracked_npcs": ["100008400"],
                "reference_seconds": 212.125}
    if mission_id == "7500201":
        return {"frames": [261.72, 250, 283, 340.375, 351, 360.5, 369.125],
                "dialogue_top": 463, "canvas_cells": [20, 23],
                "full_view_frames": [250], "actor_bounds": [],
                "actor_bounds_by_seconds": {250: [[110, 175, 205, 300]]},
                "skip_tracked_npcs": {250: ["100008700"]},
                "tracked_npcs": ["100008700", "100008800"], "reference_seconds": 261.72,
                "terrain_theme": "mountain",
                "terrain_sources": ["data/client/files/common_lang/sd/map/13/Ver32_113010200.cpk",
                                    "data/client/files/common_lang/sd/map/12/Ver15_112010300.cpk"]}
    if mission_id == "7500207":
        return {"frames": [385, 375, 377, 379, 436.75, 440.5, 452.5, 457.375,
                           464.5, 473.125, 485.625, 493.625, 495.25],
                "dialogue_top": 463, "canvas_cells": [20, 40],
                "grid_origin_cells": [9, 9], "register_neighbours": True,
                "full_view_frames": [375, 377, 495.25], "actor_bounds": [],
                "tracked_npcs": ["100008700", "100008800"],
                "skip_tracked_npcs": {t: ["100008800"] for t in [464.5, 473.125, 485.625, 493.625, 495.25]},
                "reference_seconds": 385, "terrain_theme": "mountain", "pines": False,
                "water_texture": "mapchip_0018_501.png", "water_uv_y": 464,
                "water_interval": 20,
                "waterfalls": [("left waterfall", 552, 59, [59], 464, 58)],
                "additional_objects": [{"name": "left waterfall splash", "texture_name": "mapchip_0027_501.png",
                    "provenance": "375-second source alpha correlation 0.84063. Original 111010300 object at 988466 supplies the complete 116x116 foam graphic and its four-frame, 10-tick animation.",
                    "parts": [{"rectangle": [232, 812, 116, 116], "translation": [258, -269],
                               "scale_percent": 100, "layer": 1, "animation": [1, 4, 10]}]}],
                "terrain_sources": ["data/client/files/common_lang/sd/map/13/Ver32_113010200.cpk",
                                    "data/client/files/common_lang/sd/map/12/Ver15_112010300.cpk"]}
    if mission_id == "7500401":
        return {"frames": [714.875, 710, 730.5, 737, 742.125, 756.25, 761.5,
                           768, 776.5, 781.875, 785],
                "dialogue_top": 463, "canvas_cells": [20, 25],
                "actor_bounds": [], "reference_seconds": 714.875, "full_view_frames": [785],
                "register_neighbours": True, "pines": False, "terrain_theme": "mountain",
                "terrain_textures": ["mapchip_0018_001.png", "mapchip_0003_001.png", "mapchip_0003_002.png"],
                "water_texture": "mapchip_0003_502.png", "water_uv_y": 754,
                "water_phase_count": 1, "water_minimum_blue": 130, "water_interval": 0,
                "waterfalls": [("wide shore waterfall", 928, -112, [-112], 0, 116)],
                "waterfall_layer": 3, "foreground_waterfalls": True,
                "additional_objects": [{"name": "paired waterfall foam", "texture_name": "mapchip_0027_501.png",
                    "provenance": "Original 111010300 object records at offsets 988466 and 988493 supply the complete unflipped and mirrored 116px foam graphics. Recorded phase-one alpha correlations are 0.83238 at [870,290] and 0.85733 at [987,290].",
                    "parts": [{"rectangle": [232, 812, 116, 116], "translation": [638, -522],
                               "scale_percent": 100, "layer": 3, "animation": [1, 4, 10]},
                              {"rectangle": [232, 812, 116, 116], "translation": [755, -522],
                               "scale_percent": 100, "layer": 3, "animation": [1, 4, 10], "flip": 1}]}],
                "tracked_npcs": ["100008400", "100008800", "100008500", "100008600"],
                "skip_tracked_npcs": {
                    t: (["100008800"] if t < 730.5 or t >= 761.5 else [])
                       +(["100008400"] if t >= 768 else [])
                       +(["100008500", "100008600"] if t < 776.5 else [])
                    for t in [714.875, 710, 730.5, 737, 742.125, 756.25, 761.5,
                              768, 776.5, 781.875, 785]},
                "terrain_sources": ["data/client/files/common_lang/sd/map/11/Ver34_111010300.cpk",
                                    "data/client/files/common_lang/sd/map/13/Ver32_113010200.cpk",
                                    "data/client/files/common_lang/sd/map/12/Ver15_112010300.cpk"]}
    if mission_id == "7500407":
        return {"frames": [793.5, 810.75, 832.5, 853.75, 886.25, 907.25,
                           925, 938.5, 953.25, 979, 982, 984],
                "dialogue_top": 463, "canvas_cells": [20, 23],
                "actor_bounds": [], "reference_seconds": 793.5, "full_view_frames": [982, 984],
                "register_neighbours": True, "pines": False, "terrain_theme": "mountain",
                "terrain_textures": ["mapchip_0018_001.png", "mapchip_0003_001.png", "mapchip_0003_003.png"],
                "ground_shadow_pairs": True,
                "shade_uv_regions": [[13, 7, 3, 2], [11, 9, 6, 3]],
                "water_texture": "mapchip_0003_502.png", "water_uv_y": 754,
                "water_phase_count": 1, "water_minimum_blue": 130, "water_interval": 0,
                "waterfalls": [("waterfall above the pool", 696, -285, [-285], 0, 116)],
                "waterfall_layer": 3, "foreground_waterfalls": True,
                "additional_objects": [{"name": "paired pool foam", "texture_name": "mapchip_0027_501.png",
                    "provenance": "Original whole 116px foam objects, including the native mirror flag. Phase-one source correlations are 0.91178 at [636,115] and 0.89169 at [755,115].",
                    "parts": [{"rectangle": [232, 812, 116, 116], "translation": [404, -697],
                               "scale_percent": 100, "layer": 3, "animation": [1, 4, 10]},
                              {"rectangle": [232, 812, 116, 116], "translation": [523, -697],
                               "scale_percent": 100, "layer": 3, "animation": [1, 4, 10], "flip": 1}]}],
                "tracked_npcs": ["100008400", "100008500", "100008600"],
                "skip_tracked_npcs": {t: (["100008500"] if t >= 938.5 else [])
                    +(["100008600"] if t >= 982 else [])
                    for t in [793.5, 810.75, 832.5, 853.75, 886.25, 907.25, 925, 938.5, 953.25, 979, 982, 984]},
                "terrain_sources": ["data/client/files/common_lang/sd/map/11/Ver34_111010300.cpk",
                                    "data/client/files/common_lang/sd/map/13/Ver32_113010200.cpk",
                                    "data/client/files/common_lang/sd/map/12/Ver15_112010300.cpk"]}
    if mission_id == "7500501":
        return {"frames": [1005.375, 988, 1014.375, 1023.5, 1031.375,
                           1048.25, 1059.75, 1062.5, 1064, 1067.625, 1077, 1081],
                "dialogue_top": 463, "canvas_cells": [30, 26],
                "actor_bounds": [], "reference_seconds": 1005.375,
                "feature_contrast_threshold": .004,
                "register_neighbours": True, "pines": False, "terrain_theme": "mountain",
                "full_view_frames": [1081], "terrain_textures": ["scene_7500501_cave.png"],
                "terrain_geometry_reference": "mapchip_0026_001.png",
                "exclude_emissive_terrain": True, "terrain_structure_minimum_correlation": .35,
                "water_registration_boxes": [[493, 550, 620, 700]],
                "waterfalls": [("left cave waterfall", 523, -2, [-2], 0, 116)],
                "waterfall_layer": 4, "foreground_waterfalls": True,
                "additional_objects": [
                    {"name": "left pool paired foam", "texture_name": "mapchip_0027_501.png",
                     "provenance": "Complete original foam objects. Recorded phase-three correlations are 0.92531 for the partly clipped left figure at [464,407] and 0.91907 for the mirrored right figure at [581,405].",
                     "parts": [{"rectangle": [232, 812, 116, 116], "translation": [232, -405],
                                "scale_percent": 100, "layer": 4, "animation": [1, 4, 10]},
                               {"rectangle": [232, 812, 116, 116], "translation": [349, -407],
                                "scale_percent": 100, "layer": 4, "animation": [1, 4, 10], "flip": 1}]},
                    {"name": "right cave waterfall", "texture_name": "mapchip_0027_501.png",
                     "provenance": "The complete original wide middle graphic matches the revealed right waterfall at correlation 0.97364, native [1219,465]. Original 232px segments continue out of the recorded view; no unseen mouth or foot is supplied.",
                     "parts": [{"rectangle": [0, 232, 116, 232], "translation": [1219, y-232],
                                "scale_percent": 100, "layer": 4, "animation": [1, 4, 10]}
                               for y in [1, 233, 465, 697, 929, 1161]]}],
                "tracked_npcs": ["100008700", "100008800"],
                "skip_tracked_npcs": {988: ["100008800"], 1005.375: ["100008800"]},
                "terrain_sources": ["data/client/files/common_lang/sd/map/12/Ver18_112030200.cpk",
                                    "data/client/files/common_lang/sd/map/11/Ver34_111010300.cpk"]}
    if mission_id == "7500507":
        return {"frames": [1094.625, 1086, 1088, 1090, 1116.75, 1137.625,
                           1169.75, 1184, 1191.625, 1203.125, 1225.125, 1233,
                           1234, 1234.5, 1235, 1235.5, 1236, 1236.5, 1237, 1237.5,
                           1238, 1240, 1248.375, 1249.5],
                "dialogue_top": 463, "canvas_cells": [28, 42],
                "actor_bounds": [], "reference_seconds": 1094.625,
                "feature_contrast_threshold": .004, "register_neighbours": True,
                "registration_reference_limit": 4,
                "complete_background": True,
                "pines": False, "terrain_theme": "mountain",
                "full_view_frames": [], "terrain_textures": ["scene_7500501_cave.png", "mapchip_0037_001.png"],
                "terrain_uv_regions": {"mapchip_0037_001.png": [[3, 2, 3, 8]]},
                "terrain_colour_guard": ["mapchip_0037_001.png"],
                "terrain_geometry_reference": "mapchip_0026_001.png",
                "exclude_emissive_terrain": True, "terrain_structure_minimum_correlation": .35,
                "water_registration_boxes": [[770, 430, 850, 510]],
                "waterfalls": [],
                "tracked_npcs": ["100008700", "100008800"],
                "skip_tracked_npcs": {**{t: ["100008700"] for t in [1233, 1234, 1234.5, 1235, 1235.5]},
                    1236: ["100008700", "100008800"],
                    **{t: ["100008800"] for t in [1236.5, 1237, 1237.5, 1238, 1240, 1248.375, 1249.5]}},
                "terrain_sources": ["data/client/files/common_lang/sd/map/12/Ver18_112030200.cpk"]}
    if mission_id == "7500601":
        return {"frames": [1263.25, 1255, 1257, 1268, 1270, 1272, 1274, 1276, 1280.375,
                           1294.875, 1313.625, 1332, 1334],
                "dialogue_top": 463, "canvas_cells": [24, 32], "actor_bounds": [],
                "reference_seconds": 1263.25, "register_neighbours": True,
                "registration_reference_limit": 4, "terrain_theme": "rock_gorge", "pines": False,
                "complete_background": True,
                "terrain_textures": ["mapchip_0036_001.png"],
                "mask_actor_silhouettes": True,
                "full_view_frames": [], "tracked_npcs": ["100008400", "100008500", "100008600"],
                "skip_tracked_npcs": {t: ["100008500"] for t in [1274, 1276, 1280.375, 1294.875, 1313.625, 1332, 1334]},
                "terrain_sources": ["data/client/files/common_lang/sd/map/13/Ver32_113010200.cpk",
                                    "data/client/files/common_lang/sd/map/12/Ver15_112010300.cpk",
                                    "data/client/files/common_lang/sd/map/12/Ver18_112030200.cpk",
                                    "data/client/files/common_lang/sd/map/SP6/Ver1_5001900200.cpk"]}
    if mission_id == "7500606":
        return {"frames": [1340.5, 1344, 1346, 1348, 1370, 1372, 1374, 1376,
                           1378, 1380, 1382, 1384, 1393, 1402.25, 1411.125],
                "dialogue_top": 460, "canvas_cells": [24, 36], "actor_bounds": [],
                "reference_seconds": 1340.5, "register_neighbours": True,
                "registration_reference_limit": 4, "complete_background": True,
                "mask_actor_silhouettes": True,
                "actor_bounds_by_seconds": {1346: [[130, 0, 280, 230]], 1348: [[130, 0, 280, 230]],
                                             1372: [[100, 390, 250, 460]]},
                "full_view_frames": [], "tracked_npcs": ["100008400", "100008500", "100008600", "100008700"],
                "skip_tracked_npcs": {t: ["100008500", "100008600"] for t in [1340.5, 1344, 1346, 1348, 1370, 1372]},
                "terrain_sources": ["data/client/files/common_lang/sd/map/SP6/Ver1_5001900200.cpk"]}
    if mission_id in ("7500608", "7500701"):
        return {"terrain_sources": []}
    if mission_id in ("7500707", "7500801"):
        return {"terrain_sources": [], "complete_background": True, "canvas_cells": [24, 26]}
    if mission_id == "7500807":
        moments = [1770, 1830, 1836.667, 1846.5, 1878.625, 1880, 1882, 1884,
                   1886, 1888, 1890, 1894.75, 1910.25, 1915, 1918, 1920, 1922,
                   1924, 1926, 1928, 1930, 1932, 1934, 1936, 1938, 1940, 1950, 1963.125, 1975]
        masks = {t: [[75, 95, 340, 450]] for t in moments}
        masks[1770] = [[110, 65, 295, 220], [80, 235, 335, 425]]
        masks[1830] = [[80, 235, 335, 425]]
        for t in [1915, 1918, 1920, 1922, 1924, 1926, 1928, 1930]:
            masks[t] = [[90, 0, 335, 400]]
        for t in [1932, 1934, 1936, 1938, 1940]:
            masks[t] = [[140, 230, 330, 720]]
        masks[1950] = masks[1963.125] = [[180, 260, 240, 340]]
        masks[1975] = []
        normal = [t for t in moments if 1836 <= t <= 1911]
        for t in normal:
            masks[t] = []
        party = ["100008400", "100008500", "100008600", "100008700"]
        return {"frames": moments, "reference_seconds": 1770, "dialogue_top": 463,
                "canvas_cells": [24, 70], "grid_origin_cells": [9, 15],
                "actor_bounds": [], "actor_bounds_by_seconds": masks,
                "tracked_npcs": party, "mask_actor_silhouettes": True,
                "skip_tracked_npcs": {t: party for t in moments if t not in normal},
                "register_neighbours": True, "feature_contrast_threshold": .01,
                "complete_background": True, "terrain_sources": [],
                "full_view_frames": [1830, 1915, 1918, 1920, 1922, 1924, 1926, 1928,
                                     1930, 1932, 1934, 1936, 1938, 1940]}
    for module in scene_batches():
        profile = module.scene_profile(mission_id)
        if profile is not None:
            return profile
    raise ValueError(f"No individually authored geometry profile for {mission_id}")


def work_report(mission_id):
    return REPORT if mission_id == "7500101" else REPORT.with_name(f"scene-{mission_id}-work.json")


def analyse(mission_id="7500101"):
    path = recording()
    profile = scene_profile(mission_id)
    textures, _ = terrain_sources(profile.get("terrain_sources", ()) if profile else ())
    seconds = profile["reference_seconds"] if profile else 128
    evidence = native_grid_evidence(frame(path, seconds), textures,
        contrast_threshold=profile.get("feature_contrast_threshold", .04) if profile else .04,
        dialogue_top=profile.get("dialogue_top") if profile and "feature_contrast_threshold" in profile else None)
    evidence.update(scene=mission_id, frame_seconds=seconds,
                    original_textures={key: {k: v for k, v in t.items() if k not in ("bytes", "rgba")}
                                       for key, t in textures.items()})
    work_report(mission_id).write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"feature_pairs": len(evidence["feature_pairs"]), "fits": evidence["best_grid_fits"][:5]}))


def refined_grid(evidence):
    p = np.array([[*r["frame"], r["atlas"][0] % TILE, r["atlas"][1] % TILE]
                  for r in evidence["feature_pairs"]])
    _, sx, sy, phase = evidence["best_grid_fits"][0]
    result = []
    for axis, scale in enumerate((sx, sy)):
        q = phase[axis]
        for _ in range(5):
            cells = np.round((scale*p[:, axis]-p[:, axis+2]-q)/TILE)
            error = scale*p[:, axis]-p[:, axis+2]-q-TILE*cells
            keep = np.abs(error) < 2
            fit = np.column_stack((p[keep, axis], -np.ones(keep.sum())))
            scale, q = np.linalg.lstsq(fit, p[keep, axis+2]+TILE*cells[keep], rcond=None)[0]
        result.append((float(scale), float(q), int(keep.sum())))
    return result


def native_cell_library(textures, maps):
    signatures = {}
    tiles = {}
    for relative, archive, members, atlas, blocks in maps:
        keys = {ident: hashlib.sha256(archive.file_bytes(members[name])).hexdigest()
                for ident, name in atlas.items() if name in members}
        for room, _, width, height, _, layers, _, _ in blocks:
            decoded = [list(struct.iter_unpack(">hh", layer)) if layer else [(-1, -1)]*(width*height)
                       for layer in layers]
            # GL9 drawMapChipBase (0x1faea24) draws the post-1033 base
            # plane before drawMapChip's four ordinary layers. The coverage
            # reader returns it last because that is its serialized position.
            if len(decoded) == 5:
                decoded = [decoded[4], *decoded[:4]]
            for cell in range(width*height):
                signature = tuple((keys[i], n) if i in keys and n >= 0 else None
                                  for i, n in (layer[cell] for layer in decoded))
                if not any(signature) or signature in signatures:
                    continue
                canvas = Image.new("RGBA", (TILE, TILE))
                for entry in signature:
                    if entry is None:
                        continue
                    if entry not in tiles:
                        key, index = entry
                        im = Image.fromarray(textures[key]["rgba"])
                        columns = im.width//TILE
                        x, y = (index % columns)*TILE, (index//columns)*TILE
                        tiles[entry] = im.crop((x, y, x+TILE, y+TILE))
                    canvas.alpha_composite(tiles[entry])
                signatures[signature] = {"pixels": np.array(canvas.convert("RGB")),
                                         "source": [relative, room, cell % width, cell//width]}
    return signatures


def atlas_uv_library(textures):
    entries, rgba = [], []
    for key, texture in textures.items():
        im = texture["rgba"]
        columns = im.shape[1]//TILE
        for y in range(im.shape[0]//TILE):
            for x in range(columns):
                pixels = im[y*TILE:(y+1)*TILE, x*TILE:(x+1)*TILE]
                if np.mean(pixels[:, :, 3] > 0) < .01:
                    continue
                entries.append((key, y*columns+x))
                rgba.append(pixels)
    return entries, np.stack(rgba)


@lru_cache(maxsize=1)
def native_npc_archive():
    return package("data/client/files/common_lang/sd/npc/Ver65_npc1_common.cpk")


@lru_cache(maxsize=64)
def native_npc_sheet(npc_id):
    archive, members = native_npc_archive()
    return np.array(Image.open(io.BytesIO(archive.file_bytes(members[f"npc{npc_id}.png"]))).convert("RGBA"))


def recorded_npc_bounds(image, npc_id, grid, *, mask=None, world_height=463, frame_size=58,
                        native_scale=1.86, columns=4):
    """Locate an original native 58px NPC graphic without exporting frames."""
    sheet = native_npc_sheet(npc_id)
    sx, sy = grid[0][0], grid[1][0]
    region = image[:world_height]
    best = None
    for pose in range(columns*4):
        x, y = pose % columns*frame_size, pose//columns*frame_size
        graphic = sheet[y:y+frame_size, x:x+frame_size]
        target = cv2.resize(graphic, None, fx=native_scale/sx, fy=native_scale/sy, interpolation=cv2.INTER_LINEAR)
        owner = (target[:, :, 3] > 230).astype(np.uint8)*255
        score = cv2.matchTemplate(region, target[:, :, :3], cv2.TM_SQDIFF, mask=owner)
        _, _, (left, top), _ = cv2.minMaxLoc(score)
        h, w = target.shape[:2]
        observed = region[top:top+h, left:left+w]
        error = float(np.abs(target[:, :, :3].astype(np.float32)-observed)[owner > 0].mean())
        found = (error, pose, left, top, w, h)
        if best is None or found < best:
            best = found
    if best[0] > 50:
        raise ValueError(f"Unresolved recorded actor {npc_id}: {best}")
    error, pose, x, y, w, h = best
    if mask is not None:
        u, v = pose % columns*frame_size, pose//columns*frame_size
        alpha = cv2.resize(sheet[v:v+frame_size, u:u+frame_size, 3], (w, h), interpolation=cv2.INTER_LINEAR)
        silhouette = cv2.dilate((alpha > 1).astype(np.uint8), np.ones((3, 3), np.uint8))
        mask[y:y+h, x:x+w][silhouette > 0] = 0
    return [max(0, x-3), max(0, y-3), min(image.shape[1], x+w+3), min(image.shape[0], y+h+3)], {"npc_id": npc_id, "pose": pose, "video_xy": [x, y], "rgb_error": error}


def background_mosaic(path, grid, profile=None):
    sx, px, _ = grid[0]
    sy, py, _ = grid[1]
    origin_cells = profile.get("grid_origin_cells", [9, 1]) if profile else [9, 1]
    origin = (origin_cells[0]*TILE-px, origin_cells[1]*TILE-py)
    seconds_list = profile["frames"] if profile else (128, 130, 132, 134, 136, 137)
    frames = [(t, frame(path, t)) for t in seconds_list]
    if profile and profile.get("frame_gains"):
        frames = [(t, np.clip(image.astype(np.float32)*profile["frame_gains"].get(t, 1), 0, 255).astype(np.uint8))
                  for t, image in frames]
    sift = cv2.SIFT_create(nfeatures=5000, contrastThreshold=profile.get("feature_contrast_threshold", .04) if profile else .04)
    ref = frames[0][1]
    reference_keys, reference_desc = sift.detectAndCompute(cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY), None)
    canvas_cells = profile["canvas_cells"] if profile else [20, 22]
    canvas_size = tuple(v*TILE for v in canvas_cells)
    total = np.zeros((canvas_size[1], canvas_size[0], 3), np.float32)
    weight = np.zeros(total.shape[:2], np.float32)
    translations = []
    actor_observations = []
    registered = []
    for seconds, image in frames:
        mask = np.ones(image.shape[:2], np.float32)
        mask[:62, :110] = 0
        mask[:62, -65:] = 0
        if profile:
            panel = np.median(image[480:690, 20:-20].astype(np.float32), axis=(0, 1))
            blue_panel = panel[2] > 45 and panel[2] > panel[0]*2 and panel[2] > panel[1]*1.3
            if blue_panel or seconds not in profile.get("full_view_frames", []):
                mask[profile["dialogue_top"]:] = 0
            for x0, y0, x1, y1 in profile["actor_bounds"]:
                mask[y0:y1, x0:x1] = 0
            for x0, y0, x1, y1 in profile.get("actor_bounds_by_seconds", {}).get(seconds, []):
                mask[y0:y1, x0:x1] = 0
            for npc_id in profile.get("tracked_npcs", []):
                if npc_id in profile.get("skip_tracked_npcs", {}).get(seconds, []):
                    continue
                silhouette = profile.get("mask_actor_silhouettes", False)
                (x0, y0, x1, y1), observed = recorded_npc_bounds(image, npc_id, grid,
                                                               mask=mask if silhouette else None)
                if not silhouette:
                    mask[y0:y1, x0:x1] = 0
                actor_observations.append({"seconds": seconds, **observed})
        elif seconds == 128:
            mask[155:310, 170:285] = 0
        else:
            # The red armour and purple costume locate the two original actors
            # in this interval. Mask their complete visible bounds, leaving
            # terrain revealed by their departure available to the mosaic.
            rgb = image.astype(np.float32)
            red = (rgb[:, :, 0] > 70) & (rgb[:, :, 0] > rgb[:, :, 1]*1.4) & (rgb[:, :, 0] > rgb[:, :, 2]*1.2)
            purple = (rgb[:, :, 2] > 60) & (rgb[:, :, 2] > rgb[:, :, 1]*1.4) & (rgb[:, :, 2] > rgb[:, :, 0]*1.05)
            actors = (red | purple).astype(np.uint8)
            actors[:140] = 0
            actors[315:] = 0
            count, _, bounds, _ = cv2.connectedComponentsWithStats(actors)
            for left, top, width, height, area in bounds[1:]:
                if area >= 8:
                    mask[max(0, top-20):min(720, top+height+20), max(0, left-14):min(410, left+width+14)] = 0
        if not profile and 130 <= seconds <= 136:
            mask[335:425, :] = 0
        keys, descriptors = sift.detectAndCompute(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), (mask*255).astype(np.uint8))
        references = registered if profile and profile.get("register_neighbours") and registered else [(reference_keys, reference_desc, 0., 0.)]
        if profile and profile.get("registration_reference_limit"):
            references = references[-profile["registration_reference_limit"]:]
        registrations = []
        for reference_keys_i, reference_desc_i, gx, gy in references:
            pairs = [m for m, n in cv2.BFMatcher().knnMatch(descriptors, reference_desc_i, k=2) if m.distance < .65*n.distance]
            if len(pairs) < 40:
                continue
            a = np.float32([keys[m.queryIdx].pt for m in pairs])
            b = np.float32([reference_keys_i[m.trainIdx].pt for m in pairs])
            transform, inliers = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1)
            if transform is None or inliers.sum() < 40 or np.max(np.abs(transform[:, :2]-np.eye(2))) > .003:
                continue
            dx, dy = np.median(b[inliers[:, 0] != 0]-a[inliers[:, 0] != 0], axis=0)
            registrations.append((int(inliers.sum()), float(dx)+gx, float(dy)+gy))
        if not registrations:
            raise ValueError(f"Unresolved recorded camera displacement at {seconds}")
        _, dx, dy = max(registrations)
        registered.append((keys, descriptors, dx, dy))
        translations.append([seconds, float(dx), float(dy)])
        projection = np.array([[sx, 0, origin[0]+sx*dx], [0, sy, origin[1]+sy*dy]])
        warped = cv2.warpAffine(image.astype(np.float32)*mask[:, :, None], projection, canvas_size, flags=cv2.INTER_LINEAR)
        visible = cv2.warpAffine(mask, projection, canvas_size, flags=cv2.INTER_LINEAR)
        total += warped
        weight += visible
    pixels = total/np.maximum(weight[:, :, None], 1e-6)
    return pixels, weight, {"origin_native": origin, "translations_to_frame_128": translations,
                            "native_grid": grid, "canvas_cells": canvas_cells,
                            "reference_seconds": seconds_list[0],
                            "actor_observations": actor_observations}


def foreground_objects(pixels, weights, textures, profile=None):
    """Register complete tree silhouettes, including their associated trunks.

    These are native object UVs into an unchanged source texture, not exported
    pieces of artwork. Similarity fitting distinguishes repeated tree instances.
    """
    mountain = profile and profile.get("terrain_theme") == "mountain"
    key = next(k for k, t in textures.items()
               if (t["name"] == "mapchip_0024_003.png" if mountain else
                   t["name"] == "mapchip_0003_003.png" and "/map/11/" in t["source"]))
    atlas = textures[key]["rgba"]
    sift = cv2.SIFT_create(nfeatures=12000)
    target_keys, target_values = sift.detectAndCompute(
        cv2.cvtColor(pixels.astype(np.uint8), cv2.COLOR_RGB2GRAY),
        (weights > .5).astype(np.uint8)*255)
    definitions = [
        ("broad tree", [(0, 580, 290, 232), (58, 812, 174, 174)]),
        ("slender tree", [(290, 638, 174, 232)]),
        ("forked tree", [(638, 696, 290, 290)]),
    ]
    if mountain:
        # Original 113010200 map.bin object records at 23703 and 23838.
        # Each UV rectangle owns one complete tree in the original atlas.
        definitions = [("large pine", [(0, 522, 348, 464)]),
                       ("small pine", [(348, 638, 290, 348)])]
    objects = []
    for name, rectangles in definitions:
        owner = np.zeros(atlas.shape[:2], np.uint8)
        for x, y, w, h in rectangles:
            owner[y:y+h, x:x+w] = atlas[y:y+h, x:x+w, 3]
        owner = cv2.erode(owner, np.ones((5, 5), np.uint8))
        keys, values = sift.detectAndCompute(cv2.cvtColor(atlas, cv2.COLOR_RGBA2GRAY), owner)
        pairs = [m for m, n in cv2.BFMatcher().knnMatch(target_values, values, k=2)
                 if m.distance < .68*n.distance]
        src = np.float32([keys[m.trainIdx].pt for m in pairs])
        dst = np.float32([target_keys[m.queryIdx].pt for m in pairs])
        for _ in range(4):
            if len(src) < 4:
                break
            affine, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC,
                                                       ransacReprojThreshold=2.5, maxIters=10000)
            if affine is None or inliers.sum() < 4:
                break
            keep = inliers[:, 0] != 0
            fitted = float(np.hypot(affine[0, 0], affine[1, 0]))
            scale = min((1., 1.5), key=lambda s: abs(s-fitted))
            if abs(scale-fitted) < .035 and abs(affine[1, 0]) < .015:
                translation = np.median(dst[keep]-src[keep]*scale, axis=0)
                residual = np.linalg.norm(dst[keep]-(src[keep]*scale+translation), axis=1)
                if np.median(residual) < 2:
                    objects.append({"name": name, "texture": key, "rectangles": rectangles,
                                    "scale_percent": round(scale*100),
                                    "translation": [round(float(v)) for v in translation],
                                    "matched_features": int(keep.sum()),
                                    "median_feature_error": float(np.median(residual))})
            src, dst = src[~keep], dst[~keep]
    if not profile and len(objects) != 5:
        raise ValueError(f"Expected the five trees revealed across the camera pan, fitted {objects}")
    # Original map 111010200 room 68 authors this complete central trunk at
    # UV (116,812,58,174), separately from its complete canopy. The recording
    # overlaps the trunk behind the canopy. A rigid canopy/body translation
    # incorrectly lengthens the exposed trunk and changes tree ownership.
    broad = next((o for o in objects if o["name"] == "broad tree"), None)
    if not profile:
        broad["rectangles"] = [(0, 580, 290, 232)]
    for obj in objects:
        obj["layer"] = (3 if profile else 1 if obj["name"] == "forked tree" and obj["scale_percent"] == 100
                        else 2 if obj is broad else 3)
        obj["parts"] = [{"rectangle": rect, "scale_percent": obj["scale_percent"],
                         "translation": obj["translation"], "layer": obj["layer"]}
                        for rect in obj["rectangles"]]
    occluded = np.zeros(weights.shape, np.uint8)
    for obj in objects:
        if obj["layer"] < 2:
            continue
        alpha = np.zeros(atlas.shape[:2], np.uint8)
        for x, y, w, h in obj["rectangles"]:
            alpha[y:y+h, x:x+w] = atlas[y:y+h, x:x+w, 3]
        scale = obj["scale_percent"]/100
        matrix = np.array([[scale, 0, obj["translation"][0]], [0, scale, obj["translation"][1]]])
        occluded = np.maximum(occluded, cv2.warpAffine(alpha, matrix, (weights.shape[1], weights.shape[0])))
    if not profile:
        fit_first_scene_trunk(broad, atlas, occluded, weights, pixels)
    foreground = np.zeros((*weights.shape, 4), np.uint8)
    parts = [part for obj in sorted(objects, key=lambda o: o["layer"]) for part in obj["parts"]]
    for part in parts:
        source = np.zeros_like(atlas)
        x, y, w, h = part["rectangle"]
        if w and h:
            source[y:y+h, x:x+w] = atlas[y:y+h, x:x+w]
        scale = part["scale_percent"]/100
        affine = np.array([[scale, 0, part["translation"][0]], [0, scale, part["translation"][1]]])
        warped = cv2.warpAffine(source, affine, (weights.shape[1], weights.shape[0]), flags=cv2.INTER_LINEAR)
        alpha = warped[:, :, 3:4].astype(np.float32)/255
        foreground[:, :, :3] = (warped[:, :, :3]*alpha+foreground[:, :, :3]*(1-alpha)).astype(np.uint8)
        foreground[:, :, 3] = np.maximum(foreground[:, :, 3], warped[:, :, 3])
    return objects, foreground


def fit_first_scene_trunk(broad, atlas, occluded, weights, pixels):
    trunk = cv2.resize(atlas[812:986, 116:174], (87, 261), interpolation=cv2.INTER_LINEAR)
    best = None
    for y in range(720, 821):
        for x in range(500, 561):
            valid = (trunk[:, :, 3] > 245) & (occluded[y:y+261, x:x+87] < 10) & (weights[y:y+261, x:x+87] > .5)
            if valid.sum() < 700:
                continue
            error = float(np.mean(np.abs(trunk[:, :, :3].astype(np.float32)-pixels[y:y+261, x:x+87])[valid]))
            if best is None or error < best[0]:
                best = (error, x, y, int(valid.sum()))
    if best is None or best[0] > 20:
        raise ValueError(f"Unresolved complete broad-tree trunk: {best}")
    error, x, y, pixels_matched = best
    broad["parts"].insert(0, {"rectangle": [116, 812, 58, 174], "scale_percent": 150,
                              "translation": [x-174, y-1218], "layer": 2})
    broad["trunk_evidence"] = {"position": [x, y], "visible_pixels": pixels_matched,
                                "mean_absolute_rgb_error": error,
                                "source_object": "Ver27_111010200.cpk room 68 complete central trunk UV 116,812,58,174"}


def continuous_floor(authored, library, textures, pixels, weights, profile=None):
    """Fit native grass/shade together, retaining partly visible ground.

    A tree hides most of several cells, not their complete visible corners.
    Those corners still constrain the ground. Neighbour edge costs distinguish
    near-identical grass texels without introducing abrupt square shadows.
    """
    ground = next(k for k, t in textures.items() if t["name"] == "mapchip_0003_001.png")
    shade = next(k for k, t in textures.items() if t["name"] == "mapchip_0003_003.png" and "/map/11/" in t["source"])
    def tile(key, x, y):
        return textures[key]["rgba"][y*TILE:(y+1)*TILE, x*TILE:(x+1)*TILE].astype(np.float32)
    signatures, images = [], []
    for y in range(10, 14):
        for x in range(8):
            base = tile(ground, x, y)[:, :, :3]
            overlays = [(None, base)]
            for sy in (7, 8):
                for sx in (13, 14, 15):
                    p = tile(shade, sx, sy)
                    a = p[:, :, 3:4]/255
                    overlays.append(((shade, sy*17+sx), p[:, :, :3]*a+base*(1-a)))
            for first, im in overlays:
                entries = [(ground, y*17+x)]+([first] if first else [])
                signatures.append(tuple(entries+[None]*(5-len(entries))))
                images.append(im)
                if first:
                    for sy in (7, 8):
                        for sx in (13, 14, 15):
                            p = tile(shade, sx, sy)
                            a = p[:, :, 3:4]/255
                            signatures.append(tuple(entries+[(shade, sy*17+sx), None, None]))
                            images.append(p[:, :, :3]*a+im*(1-a))
    images = np.stack(images)
    candidates, chosen = {}, {}
    def grass(entry):
        return (entry is None or entry[0] == shade or
                entry[0] == ground and entry[1] % 17 < 8 and 10 <= entry[1]//17 < 14)
    floor = {tuple(c["xy"]): c for c in authored
             if (not profile and c["xy"][0] >= 3 and 10 <= c["xy"][1] < 18)
             or all(grass(e) for e in c["layers"])}
    for (x, y), cell in floor.items():
        reference = pixels[y*TILE:(y+1)*TILE, x*TILE:(x+1)*TILE]
        valid = weights[y*TILE:(y+1)*TILE, x*TILE:(x+1)*TILE] > .5
        if valid.sum() >= 12:
            errors = np.abs(images-reference).mean(axis=3)[:, valid].mean(axis=1)
            phase = np.array([(sig[0][1] % 17) % 2 == x % 2 and
                              (sig[0][1]//17) % 2 == y % 2 for sig in signatures])
            minimum = errors[phase].min()
            order = np.flatnonzero(phase & (errors <= minimum+5))
        else:
            errors = np.zeros(len(images), np.float32)
            order = np.arange(len(images))
        # Keep all candidates when the recording cannot see this cell. Its
        # neighbours supply continuity only, never invented scene evidence.
        candidates[x, y] = (order, errors, valid)
        chosen[x, y] = int(order[np.argmin(errors[order])])
    for iteration in range(10):
        changed = 0
        for xy in (list(floor) if iteration % 2 == 0 else list(floor)[::-1]):
            x, y = xy
            order, errors, valid = candidates[xy]
            score = errors[order].copy()*min(1., valid.sum()/180)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                neighbour = x+dx, y+dy
                if neighbour not in floor:
                    continue
                other = images[chosen[neighbour]]
                nx, ny = neighbour
                neighbour_valid = weights[ny*TILE:(ny+1)*TILE, nx*TILE:(nx+1)*TILE] > .5
                if dx == -1:
                    diff = np.abs(images[order, :, 0]-other[:, -1]).mean(axis=2)
                    edge_valid = valid[:, 0] & neighbour_valid[:, -1]
                elif dx == 1:
                    diff = np.abs(images[order, :, -1]-other[:, 0]).mean(axis=2)
                    edge_valid = valid[:, -1] & neighbour_valid[:, 0]
                elif dy == -1:
                    diff = np.abs(images[order, 0]-other[-1]).mean(axis=2)
                    edge_valid = valid[0] & neighbour_valid[-1]
                else:
                    diff = np.abs(images[order, -1]-other[0]).mean(axis=2)
                    edge_valid = valid[-1] & neighbour_valid[0]
                # Real grass has texture variation. Penalize only the excess
                # discontinuity that produces a visible rectangular edge.
                if edge_valid.any():
                    edges = diff[:, edge_valid].mean(axis=1)
                    score += np.maximum(edges-6, 0)*2
            selected = int(order[np.argmin(score)])
            changed += selected != chosen[xy]
            chosen[xy] = selected
        if not changed:
            break
    for xy, cell in floor.items():
        index = chosen[xy]
        cell["layers"] = signatures[index]
        _, errors, valid = candidates[xy]
        cell["observed_fraction"] = float(valid.mean())
        cell["mean_absolute_rgb_error"] = float(errors[index]) if valid.sum() >= 12 else None
        library[signatures[index]] = {"pixels": images[index].astype(np.uint8)}


def geometry(mission_id="7500101"):
    profile = scene_profile(mission_id)
    if profile and profile.get("complete_background"):
        return complete_background_geometry(mission_id, profile)
    if profile and profile.get("terrain_theme") == "mountain":
        return mountain_geometry(mission_id, profile)
    report = work_report(mission_id)
    evidence = json.loads(report.read_text(encoding="utf8"))
    grid = refined_grid(evidence)
    textures, maps = terrain_sources(profile.get("terrain_sources", ()) if profile else ())
    mountain = profile and profile.get("terrain_theme") in ("mountain", "rock_gorge")
    library = native_cell_library(textures, maps)
    # The reference uses this forest's ground and cliff textures. Reject
    # unrelated effects and props rather than fitting compression noise with
    # smoke, buildings or pieces of an object.
    def terrain_uv(entry):
        if entry is None:
            return True
        key, index = entry
        name = textures[key]["name"]
        if profile and profile.get("terrain_textures"):
            return name in profile["terrain_textures"]
        if mountain:
            return name in ("mapchip_0114_001.png", "mapchip_0018_001.png")
        if name in ("mapchip_0003_001.png", "mapchip_0003_002.png"):
            return True
        # The native forest has a dappled shade overlay. Its 174 by 116
        # texture rectangle is separate from all five foreground trees.
        return (name == "mapchip_0003_003.png" and "/map/11/" in textures[key]["source"]
                and 13 <= index % 17 <= 15 and 7 <= index//17 <= 8)
    library = {signature: row for signature, row in library.items() if all(map(terrain_uv, signature))}
    signatures = list(library)
    uv_entries, uv_rgba = atlas_uv_library(textures)
    allowed = [i for i, entry in enumerate(uv_entries) if terrain_uv(entry)]
    uv_entries = [uv_entries[i] for i in allowed]
    uv_rgba = uv_rgba[allowed]
    uv_small = np.stack([cv2.resize(p, (12, 12), interpolation=cv2.INTER_AREA) for p in uv_rgba]).astype(np.float32)
    opaque = np.where(np.mean(uv_rgba[:, :, :, 3] >= 254, axis=(1, 2)) >= .995)[0]
    foreground = np.where(np.mean(uv_rgba[:, :, :, 3] > 0, axis=(1, 2)) < .995)[0]
    alpha_small = uv_small[foreground, :, :, 3:4]/255
    alpha_full = uv_rgba[foreground, :, :, 3:4].astype(np.float32)/255
    pixels, weights, projection = background_mosaic(recording(), grid, profile)
    width, height = projection["canvas_cells"]
    if profile and not profile.get("pines", True):
        objects = []
        object_pixels = np.zeros((*pixels.shape[:2], 4), np.uint8)
    else:
        objects, object_pixels = foreground_objects(pixels, weights, textures, profile)
    padding = 3 if mountain else 7
    weights[cv2.dilate(object_pixels[:, :, 3], np.ones((padding, padding), np.uint8)) > 0] = 0
    candidates = np.stack([cv2.resize(row["pixels"], (12, 12), interpolation=cv2.INTER_AREA)
                           for row in library.values()]).astype(np.float32)
    authored = []
    for y in range(height):
        for x in range(width):
            # The recording shows continuous grass behind the foreground
            # trees, with its cliff edge only at the bottom. Shadowed grass
            # must not be replaced with a darker, unrelated cliff texel.
            grass_floor = not profile and x >= 3 and 10 <= y < 18
            def floor_entry(entry):
                if entry is None:
                    return True
                name = textures[entry[0]]["name"]
                return (name == "mapchip_0003_003.png" or
                        name == "mapchip_0003_001.png" and 10 <= entry[1]//17 <= 13 and entry[1] % 17 < 8)
            reference = pixels[y*TILE:(y+1)*TILE, x*TILE:(x+1)*TILE]
            valid = weights[y*TILE:(y+1)*TILE, x*TILE:(x+1)*TILE] > .5
            if valid.sum() < 12:
                continue
            if profile and not mountain and valid.mean() < .1:
                observed = reference[valid].mean(axis=0)
                grass_floor = observed[1] > observed[0]*1.15 and observed[1] > observed[2]*1.1
            mask = cv2.resize(valid.astype(np.float32), (12, 12), interpolation=cv2.INTER_AREA)
            small = (cv2.resize(reference*valid[:, :, None], (12, 12), interpolation=cv2.INTER_AREA)
                     /np.maximum(mask[:, :, None], 1e-6))
            error = (((candidates-small)**2)*mask[None, :, :, None]).sum(axis=(1, 2, 3))/max(mask.sum()*3, 1)
            if grass_floor:
                error[[not all(map(floor_entry, signature)) for signature in signatures]] = np.inf
            order = [i for i in np.argsort(error)[:12] if np.isfinite(error[i])]
            refined = []
            # Match the actual video resampling, rather than comparing sharp
            # atlas texels with the recording's compressed low-resolution texels.
            for index in order:
                target = library[signatures[index]]["pixels"].astype(np.float32)
                diff = np.mean(np.abs(target-reference)[valid])
                refined.append((float(diff), int(index)))
            error, index = min(refined)
            signature = signatures[index]
            rendered = library[signature]["pixels"].astype(np.float32)
            cell_opaque = np.array([i for i in opaque if not grass_floor or floor_entry(uv_entries[i])])
            base_error = (((uv_small[cell_opaque, :, :, :3]-small)**2)*mask[None, :, :, None]).sum(axis=(1, 2, 3))/max(mask.sum()*3, 1)
            for candidate in cell_opaque[np.argsort(base_error)[:12]]:
                target = uv_rgba[candidate, :, :, :3].astype(np.float32)
                diff = float(np.mean(np.abs(target-reference)[valid]))
                if diff < error:
                    error, signature, rendered = diff, (uv_entries[candidate], None, None, None, None), target
            # Select ground and shade together. Selecting an unshaded base
            # first can mistake dark grass under a canopy for a cliff face.
            shade = [i for i, candidate in enumerate(foreground)
                     if textures[uv_entries[candidate][0]]["name"] == "mapchip_0003_003.png"]
            joint = (uv_small[cell_opaque, None, :, :, :3]*(1-alpha_small[shade][None])+
                     uv_small[foreground[shade], :, :, :3][None]*alpha_small[shade][None])
            score = (((joint-small)**2)*mask[None, None, :, :, None]).sum(axis=(2, 3, 4))/max(mask.sum()*3, 1)
            for pair in np.argsort(score, axis=None)[:20]:
                base_index, shade_index = np.unravel_index(pair, score.shape)
                overlay_index = shade[shade_index]
                base_candidate, overlay_candidate = cell_opaque[base_index], foreground[overlay_index]
                target = (uv_rgba[base_candidate, :, :, :3]*(1-alpha_full[overlay_index])+
                          uv_rgba[overlay_candidate, :, :, :3]*alpha_full[overlay_index])
                diff = float(np.mean(np.abs(target-reference)[valid]))
                if diff < error:
                    error, signature, rendered = diff, (uv_entries[base_candidate], uv_entries[overlay_candidate], None, None, None), target
            for _ in range(3):
                if sum(s is not None for s in signature) >= 4:
                    break
                under = cv2.resize(rendered, (12, 12), interpolation=cv2.INTER_AREA)
                composite = uv_small[foreground, :, :, :3]*alpha_small+under[None]*(1-alpha_small)
                score = (((composite-small)**2)*mask[None, :, :, None]).sum(axis=(1, 2, 3))/max(mask.sum()*3, 1)
                if grass_floor:
                    score[[i for i in range(len(foreground)) if i not in shade]] = np.inf
                improved = None
                for offset in np.argsort(score)[:12]:
                    if not np.isfinite(score[offset]):
                        continue
                    candidate = foreground[offset]
                    target = uv_rgba[candidate, :, :, :3]*alpha_full[offset]+rendered*(1-alpha_full[offset])
                    diff = float(np.mean(np.abs(target-reference)[valid]))
                    if diff < error-.15 and (improved is None or diff < improved[0]):
                        improved = diff, candidate, target
                if improved is None:
                    break
                error, candidate, rendered = improved
                signature = tuple(s for s in signature if s is not None)+(uv_entries[candidate],)
                signature += (None,)*(5-len(signature))
            authored.append({"xy": [x, y], "layers": signature,
                             "observed_fraction": float(valid.mean()), "mean_absolute_rgb_error": error})
            library.setdefault(signature, {"pixels": rendered.astype(np.uint8)})
    # Continue the observed grass below opaque foreground objects and outside
    # the recorded camera rectangle. This is authored backing terrain. It is
    # never claimed as recovered original map data.
    covered = {tuple(c["xy"]) for c in authored}
    ground = next(k for k, t in textures.items() if t["name"] == "mapchip_0003_001.png")
    for y in range(height):
        for x in range(width):
            if (x, y) in covered:
                continue
            if mountain:
                authored.append({"xy": [x, y], "layers": [None]*5,
                                 "observed_fraction": 0, "mean_absolute_rgb_error": None,
                                 "provenance": "Outside the recovered visible terrain. No substitute ground inserted."})
                continue
            index = (10+y % 4)*17+x % 8
            if y == 0:
                below = next((c for c in authored if c["xy"] == [x, 1]), None)
                if below:
                    signature = tuple(tuple(v) if v is not None else None for v in below["layers"])
                    authored.append({"xy": [x, y], "layers": signature,
                                     "observed_fraction": 0, "mean_absolute_rgb_error": None,
                                     "provenance": "Authored continuation of the observed cliff behind the native top controls."})
                    continue
            if not profile and x == 7 and y in (7, 8):
                neighbour = next(c for c in authored if c["xy"] == [8, y])
                base = next((s for s in neighbour["layers"] if s and s[0] == ground), None)
                if base:
                    index = base[1]-1
            signature = ((ground, index), None, None, None, None)
            im = textures[ground]["rgba"]
            u, v = index % 17*TILE, index//17*TILE
            library.setdefault(signature, {"pixels": im[v:v+TILE, u:u+TILE, :3]})
            authored.append({"xy": [x, y], "layers": signature,
                             "observed_fraction": 0, "mean_absolute_rgb_error": None,
                             "provenance": "Authored continuation of the observed ground behind occluding actors, trees or the recorded viewport."})
    if not mountain:
        continuous_floor(authored, library, textures, pixels, weights, profile)
    evidence["geometry"] = dict(projection, observed_cells=authored, objects=objects,
                                 method="Recorded camera registration and native cell compositions from original map data. Original complete PNG atlases remain unchanged.")
    report.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
    rendered = Image.new("RGB", (width*TILE, height*TILE))
    for cell in authored:
        signature = tuple(tuple(v) if v is not None else None for v in cell["layers"])
        if not any(signature):
            continue
        rendered.paste(Image.fromarray(library[signature]["pixels"]), tuple(i*TILE for i in cell["xy"]))
    rendered = rendered.convert("RGBA")
    # The foreground buffer is premultiplied only for compositing above.
    alpha = object_pixels[:, :, 3:4].astype(np.float32)/255
    rgb = np.array(rendered)[:, :, :3].astype(np.float32)*(1-alpha)+object_pixels[:, :, :3]
    rendered = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    rendered.save(report.with_name(f"scene-{mission_id}-map.png"))
    errors = [c["mean_absolute_rgb_error"] for c in authored if c["mean_absolute_rgb_error"] is not None]
    print(json.dumps({"grid": grid, "translations": projection["translations_to_frame_128"],
                      "library_cells": len(library), "observed_cells": len(authored),
                      "median_pixel_error": float(np.median(errors)),
                      "largest_cell_error": max(errors)}))


def register_water_field(pixels, weights, atlas, uv_y=348, phase_count=4, minimum_blue=0):
    """Register the original repeating water against observed blue pixels."""
    blue = ((pixels[:, :, 2] > pixels[:, :, 0]*1.25)
            & (pixels[:, :, 2] > pixels[:, :, 1]*1.08)
            & (pixels[:, :, 0] < 100) & (pixels[:, :, 2] >= minimum_blue) & (weights > .5))
    yy, xx = np.nonzero(blue)
    if len(xx) < 1000:
        raise ValueError("Insufficient unobscured water for source registration")
    count = np.zeros((232, 232), np.float64)
    summed = np.zeros((232, 232, 3), np.float64)
    np.add.at(count, (yy % 232, xx % 232), 1)
    np.add.at(summed, (yy % 232, xx % 232), pixels[yy, xx])
    phases = []
    for i in range(phase_count):
        rgba = atlas[uv_y:uv_y+232, i*232:(i+1)*232].astype(np.float64)
        phases.append(rgba[:, :, :3]*(rgba[:, :, 3:4]/255))
    reference = np.mean(phases, axis=0)
    count_fft = np.fft.fft2(count)
    square = np.sum(reference**2, axis=2)
    cost = np.fft.ifft2(count_fft*np.conj(np.fft.fft2(square))).real
    for channel in range(3):
        cost -= 2*np.fft.ifft2(np.fft.fft2(summed[:, :, channel])
                             *np.conj(np.fft.fft2(reference[:, :, channel]))).real
    y, x = np.unravel_index(cost.argmin(), cost.shape)
    fitted = reference[(yy-y) % 232, (xx-x) % 232]
    return {"origin_modulo_232": [int(x), int(y)], "source_blue_pixels": len(xx),
            "mean_absolute_rgb_error": float(np.abs(fitted-pixels[yy, xx]).mean()),
            "method": "Weighted cyclic correlation of the original "+str(phase_count)+"-phase water texture against unobscured recorded water. Original 232px dimensions retained."}


def complete_background_geometry(mission_id, profile):
    """Place one source-matched complete backdrop without dividing artwork."""
    value = json.loads(SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission_id)
    backdrop = scene["backdrop"]
    textures, _ = terrain_sources((), scene["authored_textures"])
    key = next(k for k, t in textures.items() if t["name"] == backdrop["texture_name"])
    x0, y0, x1, y1 = backdrop["bounds_native"]
    image = textures[key]["rgba"]
    if image.shape[:2] != (y1-y0, x1-x0) or not np.all(image[:, :, 3] == 255):
        raise ValueError("The complete cave background must match its recorded bounds and remain opaque")
    report = work_report(mission_id)
    evidence = json.loads(report.read_text(encoding="utf8"))
    projection = evidence["background_source"]["projection"]
    if backdrop["bounds_native"] != evidence["background_source"]["bounds_native"]:
        raise ValueError("The backdrop does not cover the complete recorded camera movement")
    width, height = profile["canvas_cells"]
    evidence["geometry"] = dict(projection,
        canvas_cells=[width, height], recorded_background_texture=key,
        observed_cells=[{"xy": [x, y], "layers": [None]*5}
                        for y in range(height) for x in range(width)],
        objects=[{"name": "complete recorded cave backdrop", "texture": key,
                  "provenance": backdrop["provenance"],
                  "parts": [{"rectangle": [0, 0, x1-x0, y1-y0], "translation": [x0, y0],
                             "scale_percent": 100, "layer": 1}]}],
        method="One complete opaque cave backdrop recreated from the registered original recording. Actors, camera and dialogue remain native. No grid or artwork-frame separation.")
    report.write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")
    print(json.dumps({"mission": mission_id, "background_size": [x1-x0, y1-y0], "objects": 1}))


def mountain_geometry(mission_id, profile):
    """Fit the recorded plateau over the original translucent water objects."""
    report = work_report(mission_id)
    evidence = json.loads(report.read_text(encoding="utf8"))
    grid = refined_grid(evidence)
    scene = next(s for s in json.loads(SOURCE.read_text(encoding="utf8"))["scenes"]
                 if s["mission_id"] == mission_id)
    textures, _ = terrain_sources(profile["terrain_sources"], scene.get("authored_textures", ()))
    pixels, weights, projection = background_mosaic(recording(), grid, profile)
    evidence["source_projection"] = projection
    report.write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")
    width, height = projection["canvas_cells"]
    size = (width*TILE, height*TILE)
    pines = foreground_objects(pixels, weights, textures, profile)[0] if profile.get("pines", True) else []
    pine_key = next(k for k, t in textures.items() if t["name"] == "mapchip_0024_003.png")
    if mission_id == "7500201" and not any(np.linalg.norm(np.array(o["translation"])-[557, 332]) < 8 for o in pines):
        pines.append({"name": "small pine at the right edge", "texture": pine_key,
                      "translation": [557, 332], "matched_features": 6,
                      "provenance": "Six original full-frame feature matches in scene-7500201-pine-placement-source.json. Original 113010200 object at 23838 owns UV 348,638,290,348.",
                      "parts": [{"rectangle": [348, 638, 290, 348], "scale_percent": 100,
                                 "translation": [557, 332], "layer": 3}]})
    water_name = profile.get("water_texture", "mapchip_0003_502.png")
    water_y = profile.get("water_uv_y", 348)
    water_interval = profile.get("water_interval", 10)
    water_phase_count = profile.get("water_phase_count", 4)
    water_key = next(k for k, t in textures.items() if t["name"] == water_name)
    fall_key = next((k for k, t in textures.items() if t["name"] == "mapchip_0027_501.png"), None)
    water = {"name": "original animated water bed", "texture": water_key, "parts": [],
             "provenance": ("Original complete 232x232 water object, UV 0,"+str(water_y)
                            +", pattern 4, interval "+str(water_interval)+", scale 100. "
                            +("113010200 original object records." if water_y == 464 else "111010200 room 55 original object records."))}
    if water_phase_count == 1:
        water.update(name="original blue water field",
                     provenance="Original mapchip_0003_502.png blue field, UV 0,754,232,232. Intact 111010200 room 66 background-plane entries reference all sixteen constituent native UVs, indices 221-224, 238-241, 255-258 and 272-275. The unchanged full atlas is retained and the complete field is positioned from its source-video colour pattern. It has no animation frames.")
    # The measured source registration is the origin of a whole original
    # repeating water object. No animation frames are separated or exported.
    water_weights = weights
    if profile.get("water_registration_boxes"):
        water_weights = np.zeros_like(weights)
        for x0, y0, x1, y1 in profile["water_registration_boxes"]:
            water_weights[y0:y1, x0:x1] = weights[y0:y1, x0:x1]
    water_registration = register_water_field(pixels, water_weights, textures[water_key]["rgba"], water_y,
                                              water_phase_count, profile.get("water_minimum_blue", 0))
    ox, oy = water_registration["origin_modulo_232"]
    for y in range(oy-((oy+231)//232)*232, size[1], 232):
        for x in range(ox-((ox+231)//232)*232, size[0], 232):
            water["parts"].append({"rectangle": [0, water_y, 232, 232], "scale_percent": 100,
                                   "translation": [x, y-water_y], "layer": 0,
                                   "animation": [1, 4, water_interval] if water_phase_count > 1 else [0, 0, 0]})
    falls = []
    fall_specs = profile.get("waterfalls", [
            ("waterfall behind the plateau", 985, 118, [118], 464, 58),
            ("waterfall at the right edge", 1133, 641, [177, 409, 641, 873, 1105], 0, 116)] if mission_id == "7500201" else [])
    for name, x, middle, span, u, w in fall_specs:
        if fall_key is None:
            raise ValueError("A source-matched waterfall atlas is required for this scene")
        rows = [(span[0]-232, 0), *[(y, 232) for y in span], (span[-1]+232, 464)]
        falls.append({"name": name, "texture": fall_key,
                      "provenance": "Original 111010300 waterfall object metadata: UV top/middle/end, pattern 4, interval 10. Recorded pattern and placement correlations are retained in scene-7500201-waterfall-fit-source.json and scene-7500201-right-waterfall-fit-source.json.",
                      "parts": [{"rectangle": [u, v, w, 232], "scale_percent": 100,
                                 "translation": [x-u, y-v], "layer": profile.get("waterfall_layer", 1),
                                 "animation": [1, 4, 10]} for y, v in rows]})
    for source_object in profile.get("additional_objects", []):
        obj = {k: v for k, v in source_object.items() if k != "texture_name"}
        obj["texture"] = next(k for k, t in textures.items() if t["name"] == source_object["texture_name"])
        falls.append(obj)

    def draw_objects(objects, phase=1):
        canvas = Image.new("RGBA", size)
        for obj in objects:
            atlas = Image.fromarray(textures[obj["texture"]]["rgba"])
            for part in obj["parts"]:
                u, v, w, h = part["rectangle"]
                animation = part.get("animation", [0, 0, 0])
                shift = phase*w if animation[0] else 0
                image = atlas.crop((u+shift, v, u+shift+w, v+h))
                if part.get("flip", 0) & 1:
                    image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                scale = part["scale_percent"]/100
                if scale != 1:
                    image = image.resize((round(w*scale), round(h*scale)), Image.Resampling.BILINEAR)
                x = round(u*scale+part["translation"][0])
                y = round(v*scale+part["translation"][1])
                canvas.alpha_composite(image, (x, y))
        return canvas

    background = Image.new("RGBA", size, (0, 0, 0, 255))
    background.alpha_composite(draw_objects([water]))
    bg = np.array(background.convert("RGB")).astype(np.float32)
    fall_pixels = np.array(draw_objects(falls))
    pine_pixels = np.array(draw_objects(pines))
    weights[cv2.dilate(pine_pixels[:, :, 3], np.ones((3, 3), np.uint8)) > 0] = 0
    neutral = np.max(pixels, axis=2)-np.min(pixels, axis=2) < 45
    pale = (np.min(pixels, axis=2) > 75) & neutral
    weights[(fall_pixels[:, :, 3] > 15) & pale] = 0
    entries, rgba = atlas_uv_library(textures)
    allowed_names = profile.get("terrain_textures", ("mapchip_0114_001.png", "mapchip_0018_001.png"))
    def allowed_terrain(entry):
        key, index = entry
        name = textures[key]["name"]
        if name not in allowed_names:
            return False
        regions = profile.get("terrain_uv_regions", {}).get(name)
        if regions and not any(xx <= index % 17 < xx+w and yy <= index//17 < yy+h
                               for xx, yy, w, h in regions):
            return False
        if profile.get("exclude_emissive_terrain"):
            atlas = textures[key]["rgba"]
            columns = atlas.shape[1]//TILE
            patch = atlas[(index//columns)*TILE:(index//columns+1)*TILE,
                          (index%columns)*TILE:(index%columns+1)*TILE]
            # This recorded chamber has no crystal or glowing aperture.
            # Those unrelated atlas graphics cannot be selected as stone.
            if np.mean((patch[:, :, :3].max(axis=2) > 130) & (patch[:, :, 3] > 128)) > .02:
                return False
        if name == "mapchip_0003_003.png" and profile.get("shade_uv_regions"):
            x, y = index % 17, index//17
            return any(xx <= x < xx+w and yy <= y < yy+h for xx, yy, w, h in profile["shade_uv_regions"])
        return True
    allowed = [i for i, entry in enumerate(entries) if allowed_terrain(entry)]
    entries = [entries[i] for i in allowed]
    rgba = rgba[allowed].astype(np.float32)
    structure_rgba = None
    if profile.get("terrain_geometry_reference"):
        reference_tiles, reference_entries = [], []
        for key, index in entries:
            name = (profile["terrain_geometry_reference"] if textures[key].get("provenance")
                    else textures[key]["name"])
            reference = next(t["rgba"] for t in textures.values() if t["name"] == name)
            columns = reference.shape[1]//TILE
            reference_tiles.append(reference[(index//columns)*TILE:(index//columns+1)*TILE,
                                             (index%columns)*TILE:(index%columns+1)*TILE])
            reference_entries.append((name, index))
        structure_rgba = np.stack(reference_tiles).astype(np.float32)
        index_lookup = {entry: i for i, entry in enumerate(reference_entries)}
        sequences = {(i,) for i in range(len(entries))}
        # Preserve the archive's actual layered cave cells. A cliff edge may
        # need its original floor underneath before its pattern can match.
        for relative in profile["terrain_sources"]:
            archive, members = package(relative)
            _, atlas_names, blocks, _ = original_map_reader()(archive.file_bytes(members["map.bin"]))
            identifiers = {i for i, name in atlas_names.items()
                           if any(name == entry[0] for entry in reference_entries)}
            if not identifiers:
                continue
            for _, _, w, h, _, planes, _, _ in blocks:
                decoded = [list(struct.iter_unpack(">hh", plane)) if plane else [(-1, -1)]*(w*h)
                           for plane in planes]
                if len(decoded) == 5:
                    decoded = [decoded[4], *decoded[:4]]
                for cell in range(w*h):
                    indices = [(atlas_names[i], n) for plane in decoded for i, n in [plane[cell]]
                               if i in identifiers and n >= 0]
                    if not indices or any(n not in index_lookup for n in indices):
                        continue
                    sequence = []
                    for n in indices:
                        i = index_lookup[n]
                        if np.all(structure_rgba[i, :, :, 3] == 255):
                            sequence = []
                        sequence.append(i)
                    sequences.add(tuple(sequence))
        structure_sequences = sorted(sequences)
        structure_patterns, generated_patterns = [], []
        for sequence in structure_sequences:
            pair = []
            for library in (structure_rgba, rgba):
                composed = Image.new("RGBA", (TILE, TILE))
                for i in sequence:
                    composed.alpha_composite(Image.fromarray(library[i].astype(np.uint8)))
                pair.append(np.array(composed).astype(np.float32))
            structure_patterns.append(pair[0])
            generated_patterns.append(pair[1])
        structure_patterns = np.stack(structure_patterns)
        generated_patterns = np.stack(generated_patterns)
        colour_guard = np.array([any(textures[entries[i][0]]["name"] in profile.get("terrain_colour_guard", ())
                                     for i in sequence) for sequence in structure_sequences])

    def structure_error(candidates, target, mask):
        # A palette edit changes colour and brightness. Preserve the actual
        # source rock pattern by matching its normalized grayscale structure.
        values = np.asarray(candidates, dtype=np.float32)
        gray = values[..., 0]*.299+values[..., 1]*.587+values[..., 2]*.114
        observed = target[..., 0]*.299+target[..., 1]*.587+target[..., 2]*.114
        count = max(float(mask.sum()), 1)
        centered = gray-(gray*mask).sum(axis=(-2, -1), keepdims=True)/count
        observed = observed-float((observed*mask).sum())/count
        numerator = (centered*observed*mask).sum(axis=(-2, -1))
        denominator = np.sqrt((centered**2*mask).sum(axis=(-2, -1))
                              *float((observed**2*mask).sum()))
        return 1-numerator/np.maximum(denominator, 1e-6)
    small = np.stack([cv2.resize(image, (12, 12), interpolation=cv2.INTER_AREA) for image in rgba])
    alpha = rgba[:, :, :, 3:4]/255
    small_alpha = small[:, :, :, 3:4]/255
    opaque_ground = np.where(np.mean(rgba[:, :, :, 3] > 254, axis=(1, 2)) > .995)[0]
    shade_indices = np.array([i for i, (key, _) in enumerate(entries)
                              if textures[key]["name"] == "mapchip_0003_003.png"], dtype=int)
    cells, errors = [], []
    terrain = Image.new("RGBA", size)
    for y in range(height):
        for x in range(width):
            yy, xx = y*TILE, x*TILE
            valid = weights[yy:yy+TILE, xx:xx+TILE] > .5
            layers = [None]*5
            error = None
            if valid.sum() >= 12:
                target = pixels[yy:yy+TILE, xx:xx+TILE]
                rendered = bg[yy:yy+TILE, xx:xx+TILE].copy()
                error = float(np.abs(rendered-target)[valid].mean())
                mask = cv2.resize(valid.astype(np.float32), (12, 12), interpolation=cv2.INTER_AREA)
                observed = cv2.resize(target*valid[:, :, None], (12, 12), interpolation=cv2.INTER_AREA)/np.maximum(mask[:, :, None], 1e-6)
                selected = []
                structure_rendered = rendered.copy()
                structure_score = float(structure_error(structure_rendered, target, valid))
                for slot in range(2):
                    if structure_rgba is not None:
                        reference_alpha = structure_patterns[:, :, :, 3:4]/255
                        candidates = structure_patterns[:, :, :, :3]*reference_alpha+structure_rendered[None]*(1-reference_alpha)
                        scores = structure_error(candidates, target, valid)
                        if np.any(colour_guard):
                            pure = np.where(~colour_guard)[0]
                            floor_choice = pure[np.argmin(scores[pure])]
                            generated_alpha = generated_patterns[:, :, :, 3:4]/255
                            colour_candidates = generated_patterns[:, :, :, :3]*generated_alpha+rendered[None]*(1-generated_alpha)
                            colour_errors = (np.abs(colour_candidates-target)*valid[None, :, :, None]).sum(axis=(1, 2, 3))/(valid.sum()*3)
                            scores[colour_guard & (colour_errors >= colour_errors[floor_choice]-2)] = np.inf
                        i = int(scores.argmin())
                        minimum_correlation = max(profile.get("terrain_structure_minimum_correlation", 0),
                                                  .65 if error < 5 else 0)
                        if (scores[i] >= structure_score-.03
                                or scores[i] > 1-minimum_correlation):
                            break
                        selected = list(structure_sequences[i])
                        generated_alpha = generated_patterns[i, :, :, 3:4]/255
                        rendered = generated_patterns[i, :, :, :3]*generated_alpha+rendered*(1-generated_alpha)
                        error = float(np.abs(rendered-target)[valid].mean())
                        if len(selected) > len(layers):
                            raise ValueError("Original cave composition exceeds native terrain planes")
                        layers[len(layers)-len(selected):] = [entries[j] for j in selected]
                        break
                    under = cv2.resize(rendered, (12, 12), interpolation=cv2.INTER_AREA)
                    candidates = small[:, :, :, :3]*small_alpha+under[None]*(1-small_alpha)
                    score = (((candidates-observed)**2)*mask[None, :, :, None]).sum(axis=(1, 2, 3))/max(mask.sum()*3, 1)
                    if profile.get("ground_shadow_pairs"):
                        # Shade UVs belong over ground, never directly over
                        # the water field. Evaluate those pairs below.
                        score[shade_indices] = np.inf
                    best = None
                    for i in np.argsort(score)[:16]:
                        if int(i) in selected:
                            continue
                        composite = rgba[i, :, :, :3]*alpha[i]+rendered*(1-alpha[i])
                        diff = float(np.abs(composite-target)[valid].mean())
                        if diff < error-2 and (best is None or diff < best[0]):
                            best = (diff, int(i), composite)
                    if best is None:
                        break
                    error, i, rendered = best
                    selected.append(i)
                    layers[3+slot] = entries[i]
                if profile.get("ground_shadow_pairs") and len(shade_indices):
                    # Native black alpha UVs shade the original grass. Match
                    # their composition rather than using a dark opaque cliff.
                    observed_chroma = observed/(observed.sum(axis=2, keepdims=True)+1)
                    bases = small[opaque_ground, :, :, :3]
                    chroma = bases/(bases.sum(axis=3, keepdims=True)+1)
                    hue_error = (((chroma-observed_chroma)**2)*mask[None, :, :, None]).sum(axis=(1, 2, 3))
                    candidates_ground = opaque_ground[np.argsort(hue_error)[:12]]
                    candidates_pairs = [(int(base), int(shade)) for base in candidates_ground for shade in shade_indices]
                    scored = []
                    for base, shade in candidates_pairs:
                        composition = small[shade, :, :, :3]*small_alpha[shade]+small[base, :, :, :3]*(1-small_alpha[shade])
                        score = float((((composition-observed)**2)*mask[:, :, None]).sum())
                        scored.append((score, base, shade))
                    for _, base, shade in sorted(scored)[:16]:
                        composition = rgba[shade, :, :, :3]*alpha[shade]+rgba[base, :, :, :3]*(1-alpha[shade])
                        diff = float(np.abs(composition-target)[valid].mean())
                        if diff < error-2:
                            error, selected, rendered = diff, [base, shade], composition
                            layers[3], layers[4] = entries[base], entries[shade]
                cell = Image.new("RGBA", (TILE, TILE))
                for i in selected:
                    cell.alpha_composite(Image.fromarray(rgba[i].astype(np.uint8)))
                terrain.alpha_composite(cell, (xx, yy))
                errors.append(error)
            cells.append({"xy": [x, y], "layers": layers, "observed_fraction": float(valid.mean()),
                          "mean_absolute_rgb_error": error})
    objects = [water, *falls, *pines]
    evidence["geometry"] = dict(projection, observed_cells=cells, objects=objects,
        water_registration=water_registration,
        method=("Original translucent animated water beneath the recorded plateau, with complete original waterfall and pine objects. "
                +("The cave terrain uses the explicitly approved generated palette recreation; its source and hash are recorded in authored_textures."
                  if scene.get("authored_textures") else "Native terrain UVs remain in unchanged original atlases.")),
        layer_evidence="Pinned GL9 drawMapChip uses z=11+3*layer; drawObject uses z=12+3*layer. Water is object layer 0, waterfalls object layer 1, plateau tile layers 2/3 and actors/pines object layer 3.")
    report.write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")
    if not profile.get("foreground_waterfalls"):
        background.alpha_composite(Image.fromarray(fall_pixels))
    background.alpha_composite(terrain)
    if profile.get("foreground_waterfalls"):
        background.alpha_composite(Image.fromarray(fall_pixels))
    background.alpha_composite(Image.fromarray(pine_pixels))
    background.convert("RGB").save(report.with_name(f"scene-{mission_id}-map.png"))
    print(json.dumps({"mission": mission_id, "objects": len(objects), "terrain_cells": len(cells),
                      "median_pixel_error": float(np.median(errors)), "largest_cell_error": max(errors)}))


def title_texture():
    """Recover the complete title lettering by its two-dimensional silhouette."""
    rgb = frame(recording(), 134)
    r, g, b = [rgb[:, :, i].astype(np.int16) for i in range(3)]
    candidates = ((r > 55) & (b > 55) & (b-g > -5) & (r-g > -5)).astype(np.uint8)
    count, labels, bounds, centres = cv2.connectedComponentsWithStats(candidates)
    owned = np.zeros(candidates.shape, np.uint8)
    for ident in range(1, count):
        x, y, w, h, area = bounds[ident]
        cx, cy = centres[ident]
        # The observed title is one complete foreground object. Select whole
        # glyph components by their observed position, including detached dots.
        if 32 < cx < 384 and 354 < cy < 396 and area >= 1 and w < 360 and h < 48:
            owned[labels == ident] = 255
    owned = cv2.dilate(owned, np.ones((3, 3), np.uint8))
    yy, xx = np.nonzero(owned)
    if len(xx) < 1800 or xx.min() > 40 or xx.max() < 373:
        raise ValueError("Incomplete source title silhouette")
    x0, x1, y0, y1 = xx.min()-3, xx.max()+4, yy.min()-3, yy.max()+4
    alpha = np.clip((b.astype(np.float32)-20)/100, 0, 1)*(owned/255)
    rgba = np.dstack((rgb, np.round(alpha*255).astype(np.uint8)))
    whole = Image.fromarray(rgba).crop((x0, y0, x1, y1))
    scale = refined_grid(json.loads(REPORT.read_text(encoding="utf8")))[0][0]
    whole = whole.resize((round(whole.width*scale), round(whole.height*scale)), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    whole.save(output, format="PNG")
    return output.getvalue(), {"source_seconds": 134, "silhouette_bounds_video": [int(x0), int(y0), int(x1), int(y1)],
                              "native_size": list(whole.size), "source": "WWQ4jXAcRpM, complete title lettering. Native eventname_bg supplies its own background and ornament."}


def recorded_actor_pose(spec):
    """Recover one complete recorded pose against its revealed background.

    Ownership follows the complete two-dimensional difference component and
    its adjacent detached pixels. The source's body and shadow stay together.
    This does not divide an atlas, animation strip, row or column into assets.
    """
    path = recording()
    rgb = frame(path, spec["seconds"]).astype(np.float32)
    background = frame(path, spec["background_seconds"]).astype(np.float32)
    delta = np.max(np.abs(rgb-background), axis=2)
    x0, y0, x1, y1 = spec["ownership_region"]
    binary = np.zeros(delta.shape, np.uint8)
    binary[y0:y1, x0:x1] = (delta[y0:y1, x0:x1] > 14)*255
    count, labels, bounds, _ = cv2.connectedComponentsWithStats(binary)
    if count < 2:
        raise ValueError("The complete recorded actor could not be identified")
    ident = 1+int(np.argmax(bounds[1:, 4]))
    if bounds[ident].tolist() != spec["reviewed_component"]:
        raise ValueError("The recorded actor silhouette differs from its reviewed source")
    owner = (labels == ident).astype(np.uint8)
    support = cv2.dilate(owner, np.ones((3, 3), np.uint8))
    owner = (delta > 8) & (support > 0)
    alpha = np.clip((delta-5)/10, 0, 1)*owner
    whole = Image.fromarray(np.dstack((rgb, np.round(alpha*255))).astype(np.uint8))
    left, top, right, bottom = whole.getbbox()
    box = [left-3, top-3, right+3, bottom+3]
    if box != spec["reviewed_bounds"]:
        raise ValueError("The recorded actor's complete bounds changed")
    whole = whole.crop(box)
    sx, sy = spec["video_to_native_scale"]
    whole = whole.resize((round(whole.width*sx), round(whole.height*sy)), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    whole.save(output, format="PNG")
    return output.getvalue(), {"source_seconds": spec["seconds"],
                              "background_seconds": spec["background_seconds"],
                              "silhouette_bounds_video": box, "native_size": list(whole.size)}


def generated_animation_frames(asset):
    """Export complete owned effect silhouettes, without sheet partitions."""
    path = (ROOT / asset["path"]).resolve()
    if not path.is_relative_to((ROOT / "data/events/art").resolve()):
        raise ValueError("Animation sources must use the established scene art location")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != asset["sha256"]:
        raise ValueError("Generated animation source differs from its ownership record")
    rgba = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))
    if "ownership_rgb_max" in asset:
        limit = asset["ownership_rgb_max"]
        if not isinstance(limit, int) or not 1 <= limit <= 256:
            raise ValueError("Whole-object color ownership needs an explicit RGB limit")
        eligible = np.max(rgba[:, :, :3], axis=2) < limit
        rgba[:, :, 3][~eligible] = 0
        if "ownership_alpha" in asset:
            opacity = asset["ownership_alpha"]
            if not isinstance(opacity, int) or not 1 <= opacity <= 255:
                raise ValueError("Owned silhouette opacity must match its source evidence")
            rgba[:, :, 3] = np.where(eligible & (rgba[:, :, 3] > asset["alpha_threshold"]), opacity, 0).astype(np.uint8)
    alpha = rgba[:, :, 3]
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > asset["alpha_threshold"]).astype(np.uint8))
    groups = asset.get("frame_component_groups")
    if groups is None:
        groups = [[ident] for ident in asset["frame_components"]]
    selected = [ident for group in groups for ident in group]
    count = asset.get("frame_count", 16)
    if len(groups) != count or any(not group for group in groups) or len(set(selected)) != len(selected):
        raise ValueError("The complete animation requires every owned frame")
    main = np.isin(labels, selected)
    distance, nearest = cv2.distanceTransformWithLabels((~main).astype(np.uint8),
        cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP)
    component_to_frame = {}
    for index, group in enumerate(groups):
        for ident in group:
            if stats[ident].tolist() != asset["components"][str(ident)]:
                raise ValueError("A complete animation silhouette changed")
            yy, xx = np.nonzero(labels == ident)
            owner = int(nearest[yy[0], xx[0]])
            if owner in component_to_frame:
                raise ValueError("Animation silhouettes are not independently owned")
            component_to_frame[owner] = index+1
    owned = np.zeros(alpha.shape, np.uint8)
    for ident, frame_index in component_to_frame.items():
        owned[(nearest == ident) & main] = frame_index
    # Associate complete nearby detached components with one body. Distant
    # generated speckle is unowned background, rather than a frame partition.
    for ident in range(1, len(stats)):
        if ident in selected:
            continue
        x, y, w, h, _ = stats[ident]
        local = labels[y:y+h, x:x+w] == ident
        owners = nearest[y:y+h, x:x+w][local]
        frame_owners = {component_to_frame.get(int(owner)) for owner in owners}
        if len(frame_owners) == 1 and None not in frame_owners and float(distance[y:y+h, x:x+w][local].max()) <= 12:
            owned[y:y+h, x:x+w][local] = next(iter(frame_owners))
    for ident, frame_index in component_to_frame.items():
        owned[(nearest == ident) & (alpha > 0) & (alpha <= asset["alpha_threshold"])
              & (distance <= 4)] = frame_index
    complete, origins = [], []
    for index in range(1, count+1):
        mask = owned == index
        yy, xx = np.nonzero(mask)
        x0, y0 = max(0, int(xx.min())-4), max(0, int(yy.min())-4)
        x1, y1 = min(rgba.shape[1], int(xx.max())+5), min(rgba.shape[0], int(yy.max())+5)
        pixels = rgba[y0:y1, x0:x1].copy()
        pixels[:, :, 3] *= mask[y0:y1, x0:x1]
        complete.append(Image.fromarray(pixels))
        origins.append((x0, y0))
    width, height = asset["frame_size"]
    content_width, content_height = asset.get("content_size", [width-16, height-16])
    sx = content_width/max(image.width for image in complete)
    sy = content_height/max(image.height for image in complete)
    pivots = asset.get("source_pivots")
    target = asset.get("target_pivot", [width/2, height/2])
    if pivots:
        relative = [(px-x, py-y) for (px, py), (x, y) in zip(pivots, origins)]
        sx = min((target[0]-8)/max(p[0] for p in relative),
                 (width-target[0]-8)/max(image.width-p[0] for image, p in zip(complete, relative)))
        sy = min((target[1]-8)/max(p[1] for p in relative),
                 (height-target[1]-8)/max(image.height-p[1] for image, p in zip(complete, relative)))
    if asset.get("normalization", "uniform") == "uniform":
        sx = sy = min(sx, sy)
    output = []
    for index, image in enumerate(complete):
        image = image.resize((max(1, round(image.width*sx)), max(1, round(image.height*sy))), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (width, height))
        x = (width-image.width)//2
        y = 8 if asset.get("alignment") == "top_center" else height-asset.get("bottom_padding", 8)-image.height
        if asset.get("alignment") == "center":
            y = (height-image.height)//2
        if pivots:
            x, y = round(target[0]-relative[index][0]*sx), round(target[1]-relative[index][1]*sy)
        canvas.alpha_composite(image, (x, y))
        opacity = asset.get("alpha_scale", 1)
        if not 0 <= opacity <= 1:
            raise ValueError("Normalized animation opacity must be between0and1")
        if opacity != 1:
            canvas.putalpha(canvas.getchannel("A").point(lambda alpha: round(alpha*opacity)))
        encoded = io.BytesIO()
        canvas.save(encoded, format="PNG")
        output.append(encoded.getvalue())
    return output


def generated_animation_strip(asset, frames=None, direction_rows=1, direction_frame_indices=None):
    frames = generated_animation_frames(asset) if frames is None else frames
    width, height = asset["frame_size"]
    if direction_frame_indices is None:
        directions = [list(range(len(frames)))]*direction_rows
    else:
        directions = direction_frame_indices
        if (len(directions) != 4 or not directions[0]
                or any(len(indices) != len(directions[0]) for indices in directions)
                or any(not isinstance(index, int) or isinstance(index, bool)
                       or index < 0 or index >= len(frames)
                       for indices in directions for index in indices)):
            raise ValueError("Directional animation needs four equal nonempty whole-frame index lists")
    strip = Image.new("RGBA", (width*len(directions[0]), height*len(directions)))
    for row, indices in enumerate(directions):
        for column, index in enumerate(indices):
            strip.alpha_composite(Image.open(io.BytesIO(frames[index])).convert("RGBA"), (column*width, row*height))
    encoded = io.BytesIO()
    strip.save(encoded, format="PNG")
    return encoded.getvalue()


def native_command(op, payload=b""):
    return {"op": op, "payload_hex": payload.hex()}


def extend_native_canvas(native, rows):
    """Extend only an authored room's unpainted native canvas."""
    if "existing_map" in native:
        raise ValueError("Never change an intact original room's canvas")
    width, height = native["dimensions"]
    if rows < height:
        raise ValueError("Canvas extension cannot remove original authored cells")
    native["dimensions"] = [width, rows]
    native["terrain"] = native["terrain"]+[
        {"xy": [x, y], "layers": [None]*5}
        for y in range(height, rows) for x in range(width)]
    native.setdefault("provenance", {})["canvas_baseline"] = (
        "Original render scroll clamps against the full runtime window; cinema is only an overlay. "
        "Authored portrait640x1385(type33,display_geometry.h:169)and640x1136reference are retained. "
        "Only unpainted native rows are extended, preserving all source art, actors and commands. "
        "Actual-device framing and final cumulative headless playback remain pending.")


class SceneScript:
    """Emit the established GL9 commands for an individually authored scene."""
    def __init__(self, cinema_continuous=False):
        self.commands = []
        self.cinema_continuous = cinema_continuous

    def add(self, op, payload=b"", wait=False):
        self.commands.append(native_command(op, payload))
        if wait:
            self.commands.append(native_command(1))

    @staticmethod
    def actor(ident, kind=1):
        return struct.pack(">Bi", kind, ident)

    def initialize(self, camera):
        self.add(46, wait=True)
        self.add(90, b"\0")
        self.add(91, b"\0")
        for ident in range(19):
            self.add(12, self.actor(ident, 0)+b"\0")
        self.camera(*camera)
        self.window(self.cinema_continuous)

    def camera(self, x, y, speed=0, relative=False, wait=True, vertical_first=False):
        self.add(6, struct.pack(">BhhBB", int(relative), x, y,
                               1 if speed and not vertical_first else 0, speed), wait=wait)

    def window(self, visible, wait=False, force=False):
        """Toggle native cinema framing. Opcode 8 owns the standard dialogue."""
        if not visible and self.cinema_continuous and not force:
            if wait:
                self.add(1)
            return
        self.add(103, bytes([visible]), wait=wait)

    def face(self, ident, direction, wait=True):
        self.add(11, self.actor(ident)+bytes([direction]), wait=wait)

    def move(self, ident, x, y, speed, relative=False, wait=True, vertical_first=False, auto_face=True):
        # The first byte selects axis order in the original opcode 7 reader.
        # Zero completes Y before X; one completes X before Y.
        # Second byte after speed (+0x70) is direction policy: 1 turns toward velocity, 0 preserves facing.
        self.add(
            7,
            self.actor(ident)
            + struct.pack(">BBhhBBBB", int(not vertical_first), int(relative), x, y, speed, 0, int(auto_face and speed > 0), 1),
            wait=wait,
        )

    def music(self, filename):
        self.add(15, native_string(filename))

    def visible(self, ident, visible):
        self.add(12, self.actor(ident)+bytes([visible]))

    def say(self, index, wait=True):
        self.add(8, struct.pack(">i", 210001+index), wait=wait)

    def pause(self, ticks):
        self.add(2, struct.pack(">h", ticks))

    def finish(self):
        self.add(14, bytes.fromhex("010000000303"), wait=True)
        if self.cinema_continuous:
            self.window(False, force=True)
        branch = len(self.commands)
        self.add(24, bytes.fromhex("00010123716a0100"), wait=True)
        self.add(67, b"\1", wait=True)
        self.add(4, b"\0\1", wait=True)
        label = len(self.commands)
        self.add(92)
        return {"commands": self.commands, "label_command_indices": [label, len(self.commands)],
                "exit_branch_command_index": branch}


def native_scene(mission_id="7500101"):
    """Author the recorded action sequence in the original native bytecode."""
    value = load_source()
    if mission_id == "7500106":
        return native_dukes_resolution(value)
    if mission_id == "7500108":
        return native_dragons_village(value)
    if mission_id == "7500201":
        return native_strange_youngster(value)
    if mission_id == "7500207":
        return native_way_youngster(value)
    if mission_id == "7500301":
        return native_dragoons_burden(value)
    if mission_id == "7500307":
        return native_dukes_impatience(value)
    if mission_id == "7500401":
        return native_ryunans_warning(value)
    if mission_id == "7500407":
        return native_mysteas_caution(value)
    if mission_id == "7500501":
        return native_ryunans_way(value)
    if mission_id == "7500507":
        return native_bond_comrade(value)
    if mission_id == "7500601":
        return native_division_responsibility(value)
    if mission_id == "7500606":
        return native_mysteas_tactics(value)
    if mission_id == "7500608":
        return native_chance_compromise(value)
    if mission_id == "7500701":
        return native_heros_truth(value)
    if mission_id == "7500707":
        return native_duke_matures(value)
    if mission_id == "7500801":
        return native_battle_to_live(value)
    if mission_id == "7500807":
        return native_drakeseal_spear(value)
    for module in scene_batches():
        if module.native_scene(value, mission_id):
            return
    if mission_id != "7500101":
        raise ValueError(f"Native actions have not yet been authored for {mission_id}")
    scene = value["scenes"][0]
    geometry = json.loads(REPORT.read_text(encoding="utf8"))["geometry"]
    commands = []
    def add(op, payload=b"", wait=False):
        commands.append(native_command(op, payload))
        if wait:
            commands.append(native_command(1))
    def actor(ident, kind=1):
        return struct.pack(">Bi", kind, ident)
    def face(ident, direction):
        add(11, actor(ident)+bytes([direction]), wait=True)
    def move(ident, x, y, speed, relative=False, wait=True, auto_face=True):
        add(7, actor(ident)+struct.pack(">BBhhBBBB", 1, int(relative), x, y, speed, 0, int(auto_face and speed > 0), 1), wait=wait)
    add(46, wait=True)
    add(90, b"\0")
    add(91, b"\0")
    for ident in range(19):
        add(12, actor(ident, 0)+b"\0")
    add(6, struct.pack(">BhhBB", 0, 812, 605, 0, 0), wait=True)
    add(103, b"\1")
    bgm = b"la302_dungeon_forest1.acb"
    add(15, struct.pack(">h", len(bgm))+bgm)
    move(200001, 749, 254, 0)
    move(200002, 834, 370, 0)
    face(200001, 2)
    face(200002, 1)
    motions = {2: lambda: face(200001, 0),
               3: lambda: (move(200002, -58, 0, 2, relative=True), face(200002, 2)),
               6: lambda: face(200002, 1), 8: lambda: face(200002, 2),
               11: lambda: face(200002, 1), 15: lambda: face(200001, 2),
               17: lambda: face(200001, 0)}
    for i, line in enumerate(scene["dialogue"]):
        if i in motions:
            motions[i]()
        add(8, struct.pack(">i", 210001+i), wait=True)
    add(103, b"\0", wait=True)
    move(200001, -1000, 0, 2, relative=True, wait=False)
    add(2, struct.pack(">h", 30))
    move(200002, -1000, 0, 2, relative=True, wait=False)
    add(6, struct.pack(">BhhBB", 0, 320, 605, 1, 1))
    add(2, struct.pack(">h", 240))
    name = b"event_title_750.png"
    add(121, struct.pack(">h", len(name))+name+struct.pack(">i", 180))
    add(1)
    # Original GL9 fade-to-black operands, including the post-1039 duration
    # field only when that version requests it. Version 1033 uses the original
    # six byte fade settings and its native 40-tick hold after full opacity.
    add(14, bytes.fromhex("010000000303"), wait=True)
    branch = len(commands)
    add(24, bytes.fromhex("00010123716a0100"), wait=True)
    add(67, b"\1", wait=True)
    add(4, b"\0\1", wait=True)
    label0 = len(commands)
    add(92)
    scene["native"] = {"format_version": 1033, "start_position": [0, 13, 9],
                       "camera_origin": [492, 37], "camera_target": [812, 605],
                       "dimensions": geometry["canvas_cells"],
                       "terrain": geometry["observed_cells"], "objects": geometry["objects"],
                       "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [749, 254]},
                                  {"event_id": 200002, "npc_id": 100008700, "xy": [834, 370]}],
                       "commands": commands, "label_command_indices": [label0, len(commands)],
                       "exit_branch_command_index": branch,
                       "provenance": {"source": "WWQ4jXAcRpM:0-139.874", "format": "Pinned GL9 MapDrawManager::loadMapData/loadAppendData, MapScriptData::doScript (0x1fc9638)",
                                      "termination": "Original 550210101 room 7 event 200000: switch 19100010 branch to native op92, otherwise op67(1)."}}
    title, evidence = title_texture()
    scene["native"]["title"] = evidence
    extend_native_canvas(scene["native"], 24)
    scene["status"] = "Native map and script authored from the recording. Playback not yet verified."
    save_scene(scene)
    REPORT.with_name("scene-7500101-title.png").write_bytes(title)
    print(json.dumps({"commands": len(commands), "terrain_cells": len(geometry["observed_cells"]), "title": evidence}))


def native_dukes_resolution(value):
    """Recreate the path entrance, conversation and approaching drake."""
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500106")
    geometry = json.loads(work_report("7500106").read_text(encoding="utf8"))["geometry"]
    dragon_source = ("Data dump/FFBE JP EOS Archive/FFBE JP Complete Recovery - Multipart RAR/"
                     "Decoded Assets/3050010302.cpk/npc900104910.png")
    dragon_hash = "f0eda22bd6daba41039d3370969aaaedec124c2f0cbf5a7fbc9533d78385ddeb"
    if hashlib.sha256((ROOT/dragon_source).read_bytes()).hexdigest() != dragon_hash:
        raise ValueError("The original drake sheet changed")
    commands = []
    def add(op, payload=b"", wait=False):
        commands.append(native_command(op, payload))
        if wait:
            commands.append(native_command(1))
    def actor(ident, kind=1):
        return struct.pack(">Bi", kind, ident)
    def face(ident, direction):
        add(11, actor(ident)+bytes([direction]), wait=True)
    def move(ident, x, y, speed, wait=True, auto_face=True):
        add(7, actor(ident)+struct.pack(">BBhhBBBB", 1, 0, x, y, speed, 0, int(auto_face and speed > 0), 1), wait=wait)
    add(46, wait=True)
    add(90, b"\0")
    add(91, b"\0")
    for ident in range(19):
        add(12, actor(ident, 0)+b"\0")
    add(12, actor(200003)+b"\0")
    add(6, struct.pack(">BhhBB", 0, 841, 1334, 0, 0), wait=True)
    add(103, b"\0")
    add(15, native_string("la302_dungeon_forest1.acb"))
    for ident in (200001, 200002):
        face(ident, 3)
    move(200001, 812, 465, 2, wait=False)
    move(200002, 755, 580, 2, wait=False)
    add(6, struct.pack(">BhhBB", 0, 841, 605, 1, 2), wait=True)
    add(103, b"\1")
    for index, line in enumerate(scene["dialogue"]):
        if index == 2:
            face(200001, 2)
        elif index == 6:
            face(200001, 0)
        elif index == 7:
            add(103, b"\0", wait=True)
            add(12, actor(200003)+b"\1")
            move(200003, 755, 144, 4)
            add(15, native_string("la107_event_emergency.acb"))
            add(103, b"\1")
        elif index == 8:
            face(200001, 1)
        elif index == 9:
            add(103, b"\0", wait=True)
            move(200003, 755, 203, 2)
            add(103, b"\1")
        add(8, struct.pack(">i", 210001+index), wait=True)
    add(103, b"\0", wait=True)
    add(14, bytes.fromhex("010000000303"), wait=True)
    branch = len(commands)
    add(24, bytes.fromhex("00010123716a0100"), wait=True)
    add(67, b"\1", wait=True)
    add(4, b"\0\1", wait=True)
    label = len(commands)
    add(92)
    scene["native"] = {
        "format_version": 1033, "room_id": 1, "start_position": [1, 13, 23],
        "camera_origin": geometry["origin_native"], "camera_target": [841, 605],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [767, 1043]},
                   {"event_id": 200002, "npc_id": 100008700, "xy": [592, 1102]},
                   {"event_id": 200003, "event_kind": 0, "xy": [755, -174],
                    "image": {"atlas_id": 30003, "name": "npc900104910.png",
                              "source": dragon_source, "sha256": dragon_hash,
                              "event_fields": [116, 116, 0, 0, 0, 0, 186],
                              "page_image_hex": "0000000001041400020100",
                              "page_flags_hex": "00000000"}}],
        "commands": commands, "label_command_indices": [label, len(commands)],
        "exit_branch_command_index": branch,
        "provenance": {
            "source": "WWQ4jXAcRpM:139.875-202.5",
            "actor_positions": "scene-7500106-work.json records the initial right-facing actors at 140.75 seconds, their approach through 142 and 144 seconds, and their final formation. The initial camera is 475.537 video pixels south of the dialogue view.",
            "camera_operands": "Pinned GL9 MapScriptData::doScript opcode 6: coordinate mode, two signed shorts, axis-order byte, speed byte. Camera speed is the final byte, not the axis-order byte.",
            "drake_graphic": "Original 3050010302_event.bin room 5 event 200004: complete npc900104910.png, 116px graphic, four-frame pattern, 20-frame interval, scale 186 percent. Internal atlas index is not a master NPC ID.",
            "sprite_anchor": "Pinned GL9 MapDrawManager::drawObject, 0x1faf948: Vec2::ANCHOR_TOP_LEFT",
            "music": "Silent source PCM matching: forest correlation 0.97848 at 180 seconds; emergency correlation 0.95326 at 192 seconds, cue start 188.738 seconds. See scene-7500106-music-source.json.",
            "termination": "The same normal op24/op67/op4/op92 scene completion contract used by Trembling Seal."}}
    scene["status"] = "Native map room and script authored from the recording. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["creature"] = "Exact original animated drake sheet located and bound as an atlas graphic with its original native settings."
    scene["plan"]["camera_plan"] = "Follow the pair north during the opening walk, then hold the forest path view for their discussion and the drake entrance."
    scene["plan"]["storyboard"][0]["action"] = "Open with Duke and Charie walking north; follow them with the camera until Duke stops farther up the path and Charie stops below him."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 3}))


def native_dragons_village(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500108")
    geometry = json.loads(work_report("7500108").read_text(encoding="utf8"))["geometry"]
    script = SceneScript()
    script.initialize([841, 1069])
    script.add(87)
    script.face(200001, 1)
    script.pause(80)
    script.face(200001, 0)
    script.pause(80)
    script.face(200001, 1)
    script.pause(80)
    script.music("la302_dungeon_forest1.acb")
    script.pause(120)
    script.window(True)
    for index in range(3):
        script.say(index)
    script.window(False, wait=True)
    script.add(70, script.actor(200001)+struct.pack(">4i", 1, 80, 0, 0), wait=True)
    script.face(200001, 2)
    script.window(True)
    script.say(3)
    script.window(False, wait=True)
    script.move(200001, 812, 465, 2)
    script.camera(841, 663, 4)
    script.face(200001, 2)
    script.window(True)
    for index in range(4, 7):
        script.say(index)
    script.window(False, wait=True)
    script.face(200001, 0)
    script.pause(80)
    script.move(200001, 0, 1000, 2, relative=True, wait=False)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 2, "start_position": [2, 13, 16],
        "camera_origin": geometry["origin_native"], "camera_target": [841, 1069],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [812, 929]}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:202.5-246.75",
            "movement": "Registered source frames: Duke at native [812,929] before the search, [811,696] at 228.5 seconds and [812,465] after the northward walk. The camera then shifts 264.8 video pixels north. The final recorded pose faces south.",
            "reaction": "Pinned GL9 MapScriptData::doScript opcode 70: actor, four integers. Icon 1 is emo_bikkuri/anime in spritestudio/emote_icon/emote_icon_animation.ssbp. Original 550210100 room 1 event 21 supplies the icon-1, 80-tick, zero-offset operand pattern.",
            "dialogue": "Seven complete English pages transcribed from their original frames; no dialogue page timed from the recorder's reading delay.",
            "music": "The 204 and 206 second source windows contain digital silence. The forest cue starts at approximately 207.191 seconds; correlation is 0.94869 at 208 and 0.99117 at 232. The opening actor turns, music entrance and closed-window pause are retained. Native opcode 87 stops BGM with no operands in version 1033.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native room, actor staging, exclamation reaction, camera movement and seven English pages authored. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 1}))


def native_strange_youngster(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500201")
    geometry = json.loads(work_report("7500201").read_text(encoding="utf8"))["geometry"]
    specs = scene["authoring_progress"]["recorded_pose_sources"]
    graphics = []
    for index, (name, spec) in enumerate(zip(("collapsed", "seated"), specs)):
        raw, evidence = recorded_actor_pose(spec)
        w, h = evidence["native_size"]
        x, y = evidence["silhouette_bounds_video"][:2]
        sx, sy = spec["video_to_native_scale"]
        origin = geometry["origin_native"]
        graphics.append({"event_id": 200003+index, "event_kind": 0,
            "xy": [round(origin[0]+x*sx), round(origin[1]+y*sy)],
            "image": {"atlas_id": 30004+index, "name": f"scene_7500201_charie_{name}.png",
                      "recorded_pose": spec, "source_evidence": evidence,
                      "sha256": hashlib.sha256(raw).hexdigest(),
                      "event_fields": [w, h, 0, 0, 0, 0, 100],
                      "page_image_hex": "000000000000000003"+("01" if index == 0 else "00")+"00",
                      "page_flags_hex": "00000000"}})
    script = SceneScript()
    script.initialize([841, 605])
    script.music("la318_dungeon_barren1.acb")
    script.face(200002, 3)
    script.pause(180)
    script.add(12, script.actor(200003)+b"\0")
    script.add(12, script.actor(200004)+b"\1")
    script.window(True)
    script.say(0)
    script.window(False, wait=True)
    script.move(200002, 811, 290, 2)
    script.face(200002, 2)
    script.window(True)
    for index in range(1, 19):
        if index == 5:
            script.window(False, wait=True)
            script.add(12, script.actor(200004)+b"\0")
            script.add(12, script.actor(200001)+b"\1")
            script.face(200001, 3)
            script.window(True)
        elif index == 14:
            script.window(False, wait=True)
            script.move(200001, 696, 348, 2)
            script.face(200001, 0)
            script.window(True)
        elif index == 16:
            script.face(200001, 3)
        elif index == 17:
            script.window(False, wait=True)
            script.move(200002, 928, 406, 2)
            script.face(200002, 2)
            script.window(True)
        elif index == 18:
            script.window(False, wait=True)
            script.move(200001, 754, 406, 2)
            script.face(200001, 3)
            script.window(True)
        script.say(index)
    script.window(False, wait=True)
    scene["native"] = {
        "format_version": 1033, "room_id": 3, "start_position": [3, 13, 9],
        "camera_origin": geometry["origin_native"], "camera_target": [841, 605],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008700, "xy": [696, 290],
                    "layer": 3, "initial_visible": False},
                   {"event_id": 200002, "npc_id": 100008800, "xy": [870, 173], "layer": 3},
                   *graphics],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:246.75-372.125",
            "dialogue": "Nineteen English pages checked against scene-7500201-dialogue-source.png. The youngster's speaker label remains ??? throughout this scene.",
            "poses": "Complete Charie figures recovered from 250 and 261.72 seconds against the later revealed background. The entire body, shadow and adjacent detached pixels share one two-dimensional ownership mask. Bounds and original recording times are pinned in recorded_pose_sources.",
            "staging": "The initial fallen pose becomes seated before the first page. The youngster approaches between pages one and two. Charie stands before asking who he is, turns away to describe the dragon's feelings, then follows him toward the right path.",
            "scenery": "Original complete rock, pine, animated water and waterfall atlases retained. Waterfall phases and 10-tick period are established by eight recorded frames and the original object records.",
            "music": "Preserved la318_dungeon_barren1.acb; silent waveform correlations 0.97963 and 0.96599 at source times 250 and 300.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native scene authored with original animated scenery, recorded opening poses and nineteen English pages. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored. No compilation, cumulative staging, headless or phone pass yet."
    extend_native_canvas(scene["native"], 24)
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 4}))


def native_way_youngster(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500207")
    geometry = json.loads(work_report("7500207").read_text(encoding="utf8"))["geometry"]
    script = SceneScript()
    script.initialize([841, 581])
    script.music("la318_dungeon_barren1.acb")
    script.face(200001, 0)
    script.face(200002, 0)
    script.move(200001, 827, 696, 1, wait=False)
    script.move(200002, 755, 812, 1, wait=False)
    script.camera(841, 1069, 1, wait=False)
    script.pause(360)
    script.window(True)
    script.say(0, wait=False)
    script.pause(186)
    script.face(200002, 1)
    script.say(1)
    for index in range(2, 19):
        if index == 2:
            script.window(False, wait=True)
            script.move(200001, 827, 812, 2)
            script.face(200001, 2)
            script.face(200002, 3)
            script.window(True)
        elif index == 12:
            script.window(False, wait=True)
            script.face(200002, 1)
            script.move(200002, 755, 696, 2, wait=False)
            script.face(200001, 1, wait=False)
            script.window(True)
        elif index == 13:
            script.face(200002, 0)
        elif index == 14:
            script.window(False, wait=True)
            script.face(200002, 1)
            script.move(200002, 755, 266, 2)
            script.face(200001, 1)
            script.window(True)
        elif index == 15:
            script.window(False, wait=True)
            script.face(200001, 0)
            script.move(200001, 827, 986, 2, wait=False)
            script.camera(841, 1359, 2)
            script.face(200001, 2)
            script.window(True)
        elif index == 17:
            script.face(200001, 0)
        elif index == 18:
            script.window(False, wait=True)
            script.move(200001, 827, 1102, 2)
            script.face(200001, 3)
            script.window(True)
        script.say(index)
    script.window(False, wait=True)
    script.move(200001, 943, 1334, 2, wait=False)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 4, "start_position": [4, 13, 9],
        "camera_origin": geometry["origin_native"], "camera_target": [841, 581],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008700, "xy": [827, 208], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008800, "xy": [755, 266], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:372.125-497.5",
            "dialogue": "Nineteen complete English pages checked against scene-7500207-dialogue-source.png. Only Ryunan's self-introduction retains ???; later pages resolve the original English NPC name.",
            "movement": "Registered original frames establish the opening southward walk and camera follow, Charie's approach, Ryunan's northward departure, the second southward camera pan and Charie's turn onto the right branch. Native coordinates and source-frame translations are retained in scene-7500207-work.json and scene-7500207-opening-source.json.",
            "timing": "The first page starts during the opening walk. Original asynchronous movement, camera and dialogue commands retain that overlap. The final window closes before the rightward departure and 60-tick pause. Opcode 14 fades at speed 3 then holds 40 ticks at full opacity; source brightness falls from 495.53 to 497.0 seconds before the stage exits at 497.5.",
            "scenery": "Complete original mountain, animated water and waterfall PNG atlases. Water UV 464 uses the original mapchip_0018_501 four-phase, 20-tick object; the narrow waterfall and foam retain their original four-phase, 10-tick records. The clear 495.25-second frame supplies the revealed fork rather than the fading 496-second frame.",
            "music": "Continues the preserved la318_dungeon_barren1.acb mountain cue from the preceding scene. No audio bank replacement.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native scene authored with nineteen English pages, opening camera follow, Ryunan's departure and Charie's fork sequence. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored. No compilation, cumulative staging, headless or phone pass yet."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 2}))


def native_dragoons_burden(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500301")
    original = "data/client/files/common_lang/sd/map2/02/Ver28_550220100.cpk"
    script = SceneScript()
    script.initialize([782, 837])
    script.music("la209_la2_a001_town_D.acb")
    script.face(200001, 3)
    for ident in range(200004, 200008):
        script.face(ident, 2)
    script.move(200005, 782, 639, 1)
    script.window(True)
    for index in range(20):
        if index == 2:
            script.face(200005, 0)
        elif index == 3:
            script.face(200005, 3)
        elif index == 5:
            script.window(False, wait=True)
            script.face(200001, 1)
            for ident in range(200004, 200008):
                script.face(ident, 1)
            script.face(200002, 0)
            script.face(200003, 0)
            script.move(200002, 667, 406, 2, wait=False)
            script.move(200003, 608, 464, 2)
            script.window(True)
        elif index == 8:
            script.face(200001, 3)
            for ident in range(200004, 200008):
                script.face(ident, 2)
        elif index == 12:
            script.window(False, wait=True)
            for ident, y in [(200004, 668), (200005, 639), (200006, 697), (200007, 725)]:
                script.move(ident, 1160, y, 2, wait=False)
            script.add(1)
            for ident in range(200004, 200008):
                script.add(12, script.actor(ident)+b"\0")
            script.move(200002, 667, 522, 2, wait=False)
            script.move(200003, 608, 551, 2)
            script.face(200001, 1)
            script.window(True)
        elif index == 18:
            script.face(200001, 3)
        script.say(index)
    script.window(False, wait=True)
    script.move(200001, 1160, 668, 2, wait=False)
    script.move(200002, 667, 668, 1, wait=False)
    script.move(200003, 608, 725, 2, wait=False)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 17, "start_position": [17, 13, 13],
        "camera_origin": [462, 269], "camera_target": [782, 837], "dimensions": [40, 47],
        "existing_map": {"resource_id": "502201", "cpk": original, "format_version": 1048,
                         "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
        "actors": [
            {"event_id": 200001, "npc_id": 100008400, "xy": [637, 668]},
            {"event_id": 200002, "npc_id": 100008500, "xy": [667, 58]},
            {"event_id": 200003, "npc_id": 100008600, "xy": [608, 116]},
            {"event_id": 200004, "npc_id": 200105000, "xy": [870, 668]},
            {"event_id": 200005, "npc_id": 200105020, "xy": [811, 639]},
            {"event_id": 200006, "npc_id": 200105110, "xy": [753, 697]},
            {"event_id": 200007, "npc_id": 200105120, "xy": [811, 725]}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:497.5-622.5",
            "map": "Original map resource 502201, intact 550220100 room 17. Its gallery tile layers match room 1, but it has no exploration NPC events. Recorded staircase, carpets, balustrade and cavern remain in the original unmodified package. Source projection and original-room selection are retained in scene-7500301-map-source.json.",
            "dialogue": "Twenty complete English pages in scene-7500301-dialogue-source.png. Recorded Man, Woman and initial ??? labels use local event tellers rather than exposing generic NPC internal names. Existing Exvius NPC IDs remain unchanged.",
            "actors": "Four distinct original villager sheets matched by native UV projection and checked as whole sheets. Actor observations, facing changes and movement are retained in scene-7500301-actor-source.json. Duke faces the villagers, then the two mages. The villagers leave right; Mystea and Olif approach from the staircase. After the last exchange Duke turns right, then the three depart during the final fade.",
            "music": "Preserved original la209_la2_a001_town_D.acb, resource 400209. Silent PCM correlations 0.91913 at 504 seconds, 0.96825 at 550 and 0.98129 at 610. Bank bytes unchanged.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native event authored against the intact original village map with seven original actors and twenty English pages. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native event authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "existing_map": "502201", "room": 17, "actors": 7}))


def native_dukes_impatience(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500307")
    original = "data/client/files/common_lang/sd/map/11/Ver27_111010200.cpk"
    script = SceneScript()
    script.initialize([3045, 605])
    script.music("la302_dungeon_forest1.acb")
    # Original room 63 event 1 supplies this complete native sunbeam command.
    # Version 1033 has no trailing mode byte. The map_effect filename selects
    # the same native effect mode in MapScriptData::doScript, 0x1fcda88.
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.move(200001, 3017, 523, 2, wait=False)
    script.move(200002, 3074, 348, 2, wait=False)
    script.move(200003, 2958, 348, 1)
    script.face(200001, 1)
    script.face(200002, 2)
    script.face(200003, 0)
    script.window(True)
    for index in range(14):
        if index == 2:
            script.face(200002, 0)
        elif index == 4:
            script.window(False, wait=True)
            script.move(200001, 3017, 1160, 4)
            script.add(12, script.actor(200001)+b"\0")
            script.window(True)
        elif index == 10:
            script.face(200003, 3)
        elif index == 11:
            script.face(200002, 2)
        script.say(index)
    script.window(False, wait=True)
    script.move(200002, 3074, 812, 1, wait=False)
    script.move(200003, 2958, 812, 2, wait=False)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 56, "start_position": [56, 52, 9],
        "camera_origin": [2725, 37], "camera_target": [3045, 605], "dimensions": [100, 100],
        "existing_map": {"resource_id": "211102", "cpk": original, "format_version": 1045,
                         "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
        "common_resource_ids": ["5111001"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [3017, 436]},
                   {"event_id": 200002, "npc_id": 100008500, "xy": [3074, 262]},
                   {"event_id": 200003, "npc_id": 100008600, "xy": [2958, 320]}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:622.5-704.375",
            "map": "Intact original 111010200 room 56. 107 distinct source features establish native camera origin [2724.84,36.81]. Room 66 shares this glade. The room 63 candidate was rejected with only four inliers. See scene-7500307-map-source.json and scene-7500307-map-candidates.json.",
            "dialogue": "Fourteen complete English pages checked against scene-7500307-dialogue-source.png. All names use their existing English NPC records.",
            "movement": "The opening walk ends at Duke [3017,523], Mystea [3074,348], Olif [2958,348]. Duke faces back toward the mages before hurrying south. Both mages watch him, then Olif turns right before page eleven and Mystea turns left before page twelve. Both depart south after the final page. Pose observations and camera projection are retained in scene-7500307-actor-source.json.",
            "effect": "Original map_effect.ssbp sunbeam/anime and complete supporting PNGs from Ver26_mapEffect1_common_tutorial.cpk. Opcode 85 operands come from original 111010200 room 63 event 1; only the >=1041 trailing mode byte is omitted for the 1033 reader. MapScriptData::doScript and MapEffectSsbp::setParams inspected in pinned original libgame.so. No generated or substituted light artwork.",
            "music": "Existing original resource 400302, la302_dungeon_forest1.acb. Working bank unchanged.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native event authored with fourteen English pages, original forest glade, native sunbeam and actor movement. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native event authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "existing_map": "211102", "room": 56, "actors": 3}))


def native_ryunans_warning(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500401")
    geometry = json.loads(work_report("7500401").read_text(encoding="utf8"))["geometry"]
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la303_dungeon_cave1.acb")
    script.move(200001, 755, 407, 2)
    script.face(200001, 0)
    script.window(True)
    for index in range(11):
        if index == 2:
            script.face(200001, 3)
            script.move(200002, 755, 174, 2, wait=False)
        elif index == 4:
            script.window(False, wait=True)
            script.face(200001, 1)
            script.add(70, script.actor(200001)+struct.pack(">4i", 1, 80, 0, 0), wait=True)
            script.window(True)
        elif index == 5:
            script.window(False, wait=True)
            script.move(200002, 755, 232, 2)
            script.window(True)
        elif index == 7:
            script.face(200002, 1)
        elif index == 8:
            script.window(False, wait=True)
            script.move(200002, 755, -174, 2)
            script.add(12, script.actor(200002)+b"\0")
            script.window(True)
        elif index == 9:
            script.window(False, wait=True)
            script.move(200001, 755, -174, 2)
            script.add(12, script.actor(200001)+b"\0")
            script.add(12, script.actor(200003)+b"\1")
            script.add(12, script.actor(200004)+b"\1")
            script.move(200003, 783, 407, 2, wait=False)
            script.move(200004, 696, 465, 2)
            script.window(True)
        script.say(index)
    script.window(False, wait=True)
    script.move(200003, 783, -174, 2, wait=False)
    script.move(200004, 696, -116, 2, wait=False)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 5, "start_position": [5, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [755, 754], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008800, "xy": [755, -174], "layer": 3},
                   {"event_id": 200003, "npc_id": 100008500, "xy": [783, 754], "layer": 3, "initial_visible": False},
                   {"event_id": 200004, "npc_id": 100008600, "xy": [696, 754], "layer": 3, "initial_visible": False}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:704.375-787",
            "dialogue": "Eleven complete English pages checked against scene-7500401-dialogue-source.png. Ryunan keeps the recorded ??? label throughout this scene.",
            "movement": "153 inlier native-grid feature matches and registered actor observations establish the shore camera and positions. Duke walks in from below, Ryunan enters from above during Duke's third page and takes another 58px step toward him. Ryunan leaves before Duke's final line. Duke then leaves north before the two mages enter from below. Movement slopes from source seconds 707-708.5, 758-759, 762-763 and 770-771 establish speed two. See scene-7500401-work.json and scene-7500401-movement-source.json.",
            "scenery": "Complete original grass/cliff, pebble, blue-water and waterfall PNG atlases. The waterfall's four-phase end matches source710 at correlation0.86063. Paired original 116px foam objects match at0.83238 and0.85733, including the native mirrored flag. The blue water field uses the exact original sixteen background UVs from 111010200 room66 as one complete 232px field in the unchanged atlas. No image or animation frame was grid-sliced or exported.",
            "reaction": "Duke's source exclamation uses original GL9 opcode70, icon1,80ticks,zero offsets, as in the earlier recorded native reaction.",
            "music": "Original Exvius resource400303 resolves la303_dungeon_cave1.acb. Existing working bank retained.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native scene authored with eleven English pages, successive actor groups, waterfall and paired foam. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 4}))


def native_mysteas_caution(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500407")
    geometry = json.loads(work_report("7500407").read_text(encoding="utf8"))["geometry"]
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la316_dungeon_snowfield1.acb")
    for ident in range(200001, 200004):
        script.face(ident, 2)
    script.window(True)
    for index in range(24):
        if index == 1:
            script.face(200001, 3)
        elif index == 2:
            script.window(False, wait=True)
            script.move(200002, 929, 523, 2)
            script.window(True)
        elif index == 6:
            script.move(200002, 755, 523, 2, wait=False)
        elif index == 9:
            script.move(200003, 870, 464, 2, wait=False, vertical_first=True)
        elif index == 12:
            script.move(200002, 755, 464, 2, wait=False)
        elif index == 18:
            script.window(False, wait=True)
            script.move(200002, 348, 551, 2, vertical_first=True)
            script.add(12, script.actor(200002)+b"\0")
            script.face(200001, 0)
            script.pause(120)
            script.window(True)
        elif index == 19:
            script.window(False, wait=True)
            script.move(200003, 755, 464, 2)
            script.window(True)
        elif index == 23:
            script.face(200003, 0)
            script.say(index, wait=False)
            script.move(200003, 348, 581, 2, wait=False, vertical_first=True)
            script.add(1)
            continue
        script.say(index)
    script.window(False, wait=True)
    script.pause(120)
    script.face(200001, 2)
    script.move(200001, 348, 464, 2, wait=False)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 6, "start_position": [6, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [638, 464], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008500, "xy": [958, 523], "layer": 3},
                   {"event_id": 200003, "npc_id": 100008600, "xy": [987, 349], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:787-986",
            "dialogue": "Twenty-four complete English pages checked against the original source panels and later reveal panels. One duplicate candidate was removed, three omitted pages were restored and partial sentence endings were resolved from later original frames. The exact reconciliation is retained in plan.dialogue_candidate_review.",
            "movement": "Original native-grid actor observations establish Duke [638,464], Mystea [958,523] and Olif [987,349]. Mystea first steps 29px left, then approaches Duke, then steps north. Olif comes down and left. Mystea exits south then west after her final rebuke. Olif later joins Duke, then walks south and west while delivering his last line. Duke follows west after the recorded pause. Native opcode7 byte0 selects Y before X, as established from pinned MapScriptData::doScript. See scene-7500407-work.json and scene-7500407-movement-source.json.",
            "scenery": "Distinct pool composition with unchanged original grass, dirt, pebble, water and waterfall atlases. Original native black alpha shade UVs are composited over original ground; cliffs are excluded from this grass-only scene. Both complete foam figures are source-matched at correlations0.91178 and0.89169. The waterfall end is partly above the source viewport; full original dimensions are retained.",
            "music": "Existing original resource400316. Preserve the working bank; no audio replacement.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native scene authored with twenty-four English pages, original shaded ground, pool animation and actor approaches and departures. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging remain pending."
    extend_native_canvas(scene["native"], 24)
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 3}))


def native_ryunans_way(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500501")
    geometry = json.loads(work_report("7500501").read_text(encoding="utf8"))["geometry"]
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 3)
    script.face(200002, 2)
    script.pause(120)
    script.face(200001, 2)
    script.window(True)
    for index in range(13):
        if index == 1:
            script.move(200002, 929, 407, 2)
            script.face(200001, 3)
        elif index == 3:
            script.move(200001, 812, 407, 2)
            script.face(200001, 3)
        elif index == 4:
            script.face(200001, 0)
        elif index == 6:
            script.face(200001, 3)
        elif index == 8:
            script.face(200002, 0)
        elif index == 9:
            script.face(200001, 0)
        elif index == 10:
            script.move(200001, 1102, 465, 2, wait=False, vertical_first=True)
            script.camera(1044, 634, 2, vertical_first=True)
            script.face(200001, 2)
            script.face(200002, 3)
        elif index == 12:
            script.face(200002, 0)
        script.say(index)
    script.window(False, wait=True, force=True)
    script.move(200002, 1276, 638, 2, wait=False, vertical_first=True)
    script.pause(90)
    script.face(200001, 0, wait=False)
    script.pause(172)
    script.move(200001, 1276, 638, 4, wait=False, vertical_first=True)
    script.pause(15)
    scene["native"] = {
        "format_version": 1033, "room_id": 7, "start_position": [7, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008700, "xy": [755, 407], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008800, "xy": [1276, 407], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:986-1084",
            "dialogue": "Thirteen complete English pages checked against the original panels. The eighth page's final question mark is confirmed at1048.25seconds. Charie and Ryunan use their existing English NPC names.",
            "scenery": "Original mapchip_0026_001.png from Ver18_112030200.cpk establishes the cave's native grid with82 feature correspondences. Its archived cyan palette differs from the recording. The user-approved generated cave atlas supplies dark teal and charcoal terrain, with explicit provenance in authored_textures. It is generated artwork, not original archive pixels. Original animated water, waterfalls and foam are unchanged. The left waterfall end matches at0.98743 and the revealed right middle at0.97364. Right waterfall segments continue outside the viewport without an invented mouth or foot.",
            "camera": "Registered source frames show a232px eastward and58px southward native camera shift. Charie takes a southward58px step before walking east290px. Both movements use native Y-before-X order at speed2. Ryunan stays at the original position while the camera follows Charie, then turns toward her. See source_projection and actor_observations in scene-7500501-work.json.",
            "exit": "The cinema framing closes after the last page, as confirmed by footer medians at1077 and1077.5seconds. Ryunan walks south then east into the foreground waterfall at speed2. Charie turns south after90ticks, then follows at speed4 once Ryunan reaches the waterfall edge. The262-tick lead is derived from the523px observed travel to that edge at speed2. Source ending frames record the separate departures and the fade onset; no actor is teleported or replaced.",
            "music": "Existing original resource400303, la303_dungeon_cave1.acb. Working bank unchanged.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native blue-cave scene authored with thirteen English pages, original waterfalls, the camera follow and separate departures. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands),
                      "terrain_cells": len(geometry["observed_cells"]), "actors": 2}))


def native_bond_comrade(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500507")
    geometry = json.loads(work_report("7500507").read_text(encoding="utf8"))["geometry"]
    if not geometry.get("recorded_background_texture"):
        raise ValueError("The source-matched complete cave backdrop is not ready")
    script = SceneScript(cinema_continuous=True)
    script.initialize([841, 576])
    script.music("la316_dungeon_snowfield1.acb")
    script.move(200002, 847, 296, 1, wait=False, vertical_first=True)
    script.move(200001, 586, 180, 1)
    script.move(200001, 731, 180, 1)
    script.move(200001, 731, 296, 1)
    script.face(200001, 3)
    script.face(200002, 2)
    for index in range(23):
        if index == 4:
            script.face(200001, 0)
        elif index == 5:
            script.move(200001, 944, 355, 1, vertical_first=True)
            script.face(200001, 3)
            script.face(200002, 3)
        elif index == 7:
            script.face(200001, 2)
        elif index == 12:
            script.move(200001, 944, 529, 1, wait=False)
            script.camera(841, 692, 1)
            script.face(200002, 0)
            script.face(200001, 1)
        elif index == 13:
            script.add(70, script.actor(200001)+struct.pack(">4i", 1, 80, 0, 0), wait=True)
            script.move(200001, 944, 296, 4)
            script.face(200001, 2)
            script.face(200002, 3)
        elif index == 15:
            script.move(200001, 944, 442, 2)
            script.face(200001, 0)
            script.face(200002, 0)
        elif index == 19:
            script.move(200001, 944, 790, 2, wait=False)
        elif index == 20:
            script.say(index, wait=False)
            script.move(200001, 1079, 1130, 2)
            continue
        elif index == 21:
            script.move(200002, 557, 296, 2, wait=False)
            script.pause(30)
            script.camera(1131, 1475, 7, wait=False)
            script.pause(90)
            script.move(200001, 1079, 1225, 2)
            script.face(200001, 2)
            script.pause(40)
            script.face(200001, 0)
            script.pause(40)
            script.face(200001, 1)
        elif index == 22:
            script.face(200001, 0)
        script.say(index)
    script.move(200001, 1079, 1399, 2, wait=False)
    script.pause(40)
    scene["native"] = {
        "format_version": 1033, "room_id": 8, "start_position": [8, 14, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [841, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008700, "xy": [586, 122], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008800, "xy": [731, 180], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1084-1251.875",
            "dialogue": "23 complete English pages transcribed from the original panels. Existing Charie and Ryunan NPC records supply both English names.",
            "scenery": "One complete cave backdrop recreated from the registered recording, preserving the pool and pillar arrangement. Its generated-art source and limitations are recorded in authored_textures. No artwork was divided into rows or cells.",
            "camera": "The native grid fit has59 horizontal and61 vertical inliers. Registered source frames establish the first116px downward camera shift and final290px eastward,899px downward displacement. The final pan's observed420px per second matches native speed7 at60 updates per second.",
            "actors": "Original complete NPC sheets. Source poses and positions are recorded in scene-7500507-actor-source.json and the work report. Preserve Charie's slow pool-side walk, southward approach, exclamation, quick northward return, later departure and search turns. Ryunan leaves west separately. The intermediate offscreen Charie route is reconstructed between observed positions; it is not claimed to be recovered original bytecode.",
            "cinema": "The source retains its cinema framing through movements and the final fade. The native framing is closed under black before the normal completion route.",
            "music": "Existing Exvius resource400316, la316_dungeon_snowfield1.acb. Original working bank unchanged.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native cave scene authored with23 English pages, original actors, source camera movements and separate departures. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": 2}))


def native_division_responsibility(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500601")
    geometry = json.loads(work_report("7500601").read_text(encoding="utf8"))["geometry"]
    if not geometry.get("recorded_background_texture"):
        raise ValueError("The recorded gorge backdrop is not ready")
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la106_event_bonds.acb")
    script.move(200003, 840, 464, 2, wait=False)
    script.move(200001, 696, 407, 2, wait=False)
    script.move(200002, 609, 232, 2)
    script.face(200001, 1)
    script.face(200002, 0)
    script.face(200003, 2)
    for index in range(12):
        if index == 1:
            script.face(200003, 1)
        elif index == 2:
            script.move(200002, 609, -116, 2, wait=False)
            script.pause(10)
            script.camera(812, 692, 2, wait=False)
            script.pause(45)
            script.add(70, script.actor(200001)+struct.pack(">4i", 6, 80, 0, 0), wait=True)
            script.pause(75)
            script.move(200001, 696, 465, 1)
            script.face(200001, 1)
            script.pause(60)
            script.face(200001, 3)
        elif index == 4:
            script.face(200003, 0)
        elif index == 8:
            script.face(200003, 2)
        elif index == 11:
            script.face(200001, 2)
        script.say(index)
    script.pause(70)
    scene["native"] = {
        "format_version": 1033, "room_id": 9, "start_position": [9, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [1102, 522], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008500, "xy": [1073, 407], "layer": 3},
                   {"event_id": 200003, "npc_id": 100008600, "xy": [1218, 464], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1251.875-1335.125",
            "dialogue": "Twelve complete original English pages. Duke uses judgment and Mystea uses judgement. The last page's final ellipsis is confirmed at1332seconds.",
            "scenery": "Complete gorge backdrop generated from the registered recording under the user's direct generation fallback. Original pool, boulder and cliff layout is retained as the reference; generated-art limitations and source are explicit in authored_textures.",
            "actors": "Original Duke, Mystea and Olif NPC sheets. The staggered westward entrance, Duke's and Mystea's northward steps, Mystea's separate departure and Duke's58px southward move come from the recorded poses and positions in background_source.projection. The final turns preserve Olif's reflective front-facing answer and Duke looking away on the final page.",
            "camera": "Original atlas features establish45 horizontal and46 vertical grid inliers. Source registration measures the116px downward camera shift after Mystea's reply.",
            "reaction": "Duke's question reaction uses original native opcode70 icon6, emo_hatena/anime, verified from the original reader's switch and string table in story-native-reaction-source.json. It accompanies Mystea's departure and the camera move.",
            "music": "Existing Exvius resource400106 resolves to la106_event_bonds.acb in F_RESOURCE_MAP_MST. The original working bank is unchanged.",
            "termination": "Native cinema framing remains through the final pause and fade, then closes under black before the established normal op24/op67/op4/op92 completion contract."}}
    scene["status"] = "Native gorge scene authored with12 English pages, original actors, camera movement and Duke's question reaction. Compilation, staging and playback remain pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging remain pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": 3}))


def native_mysteas_tactics(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500606")
    geometry = json.loads(work_report("7500606").read_text(encoding="utf8"))["geometry"]
    if not geometry.get("recorded_background_texture") or len(scene["dialogue"]) != 8:
        raise ValueError("The complete gorge backdrop and eight source pages are required")
    assets = scene["animation_assets"]
    actors = [{"event_id": 200001, "npc_id": 100008400, "xy": [755, 580], "layer": 3},
              {"event_id": 200002, "npc_id": 100008500, "xy": [755, 812], "layer": 3},
              {"event_id": 200003, "npc_id": 100008600, "xy": [638, 812], "layer": 3},
              {"event_id": 200004, "npc_id": 100008700, "xy": [755, 116], "layer": 3}]

    def graphic(ident, name, xy, frame=None, scale=100, layer=4, rows=1):
        asset = assets[name]
        width, height = asset["frame_size"]
        spec = {"animation": name}
        if frame is None:
            setting, pattern, interval = 1, asset["frame_count"], asset["frame_ticks"]
            spec["direction_rows"] = rows
            source = {"generated_strip": spec}
            digest = asset["native_strip_sha256"]
            suffix = name
        else:
            setting, pattern, interval = 0, 0, 0
            spec["index"] = frame
            source = {"generated_frame": spec}
            digest = asset["native_frame_sha256"][frame]
            suffix = f"{name}_{frame:02d}"
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy,
                       "image": {"atlas_id": 30000+ident-200000,
                                 "name": f"scene_7500606_{suffix}.png", "sha256": digest,
                                 "page_image_hex": struct.pack(">hh7B", 0, 0, setting, pattern, interval, 0, layer, 0, 0).hex(),
                                 "page_flags_hex": "00000000",
                                 "event_fields": [width, height, 0, 0, 0, 0, scale], **source}})

    graphic(200005, "drake", [711, -174], scale=150, layer=3, rows=4)
    for index in range(16):
        graphic(200006+index, "fire", [634, 36], frame=index)
        graphic(200022+index, "barrier", [699, 408], frame=index)
    for ident, name, xy in [(200038, "duke_ready", [754, 423]),
                            (200039, "mystea_ready", [754, 597]),
                            (200040, "olif_ready", [637, 626]),
                            (200041, "charie_ready", [818, 423])]:
        graphic(ident, name, xy, layer=3)

    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.move(200004, 755, 290, 1)
    script.face(200004, 0)
    script.say(0)
    script.move(200004, 755, 436, 2)
    script.say(1)
    script.music("la107_event_emergency.acb")
    script.visible(200005, True)
    script.move(200005, 711, 232, 3)
    script.say(2)
    script.move(200004, 819, 464, 4, wait=False)
    script.move(200001, 755, 464, 4)
    script.face(200001, 1, wait=False)
    script.face(200004, 2, wait=False)

    # Drive each whole effect silhouette on the native script clock. This
    # retains the observed overlap with Charie's ordinary dialogue window.
    timeline = {}
    for name, first in [("fire", 200006), ("barrier", 200022)]:
        ticks = assets[name]["frame_ticks"]
        for index in range(16):
            timeline.setdefault(index*ticks, []).append((first+index, True))
            timeline.setdefault((index+1)*ticks, []).append((first+index, False))
    timeline.setdefault(160, [])
    timeline.setdefault(290, [])
    previous = 0
    for tick, changes in sorted(timeline.items()):
        if tick > previous:
            script.pause(tick-previous)
        for ident, visible in changes:
            script.visible(ident, visible)
        if tick == 160:
            script.move(200005, 711, -174, 3, wait=False)
        if tick == 290:
            script.say(3, wait=False)
        previous = tick
    script.add(1)
    script.visible(200005, False)
    script.face(200001, 3)
    script.say(4, wait=False)
    script.pause(80)
    script.face(200004, 0, wait=False)
    script.add(1)
    script.camera(812, 866, 1)
    script.pause(195)
    script.move(200002, 755, 638, 1, wait=False)
    script.move(200003, 638, 667, 1, wait=False)
    script.camera(812, 692, 1)
    script.face(200001, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 3)
    script.pause(60)
    script.say(5)
    script.say(6)
    for ident in range(200001, 200005):
        script.face(ident, 1, wait=False)
    script.say(7)
    for original, ready in zip(range(200001, 200005), range(200038, 200042)):
        script.visible(original, False)
        script.visible(ready, True)
    script.pause(120)
    script.move(200005, 711, -174, 0)
    script.visible(200005, True)
    script.move(200005, 711, 377, 3)
    script.pause(15)
    scene["native"] = {
        "format_version": 1033, "room_id": 10, "start_position": [10, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"], "actors": actors, **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1335.125-1422.125",
            "dialogue": "Eight complete original English pages with the existing Duke, Charie, Mystea and Olif master records. Standard native opcode8 dialogue.",
            "scenery": "Complete generated gorge backdrop includes the full registered camera coverage. Source and generated-art limitations are explicit in authored_textures.",
            "effects": "Complete sixteen-frame fire and pink barrier animations use explicit two-dimensional silhouette ownership and native visibility commands. The fire ends at160ticks; the barrier persists to384ticks and disappears while Charie's ordinary dialogue is active. No custom dialogue renderer or engine changes.",
            "actors": "Original four NPC sheets supply movement and conversation. Generated full-loop stance adaptations preserve the final north-facing raised spear, guarded cast, raised staff and raised arms. The small gray and mauve flyer is separately generated from this scene, not the different bulky creature in Duke's Resolution. Each entire animation was generated in one call.",
            "camera": "Registered recording establishes camera targets812,576 then812,866 then812,692. The mages begin at812px south, walk north to638/667, and the camera returns174px upward. No additional final camera shift.",
            "timing": "Source-observed motion and effects reconstructed in native script ticks. Human dialogue dwell times remain user-controlled. This is authored recreation, not recovered original bytecode.",
            "music": "Existing Exvius400303 la303_dungeon_cave1.acb and400107 la107_event_emergency.acb. Original working banks unchanged.",
            "termination": "Native cinema framing remains through the returning flyer and final fade, then closes under black before normal op24/op67/op4/op92 completion."}}
    scene["status"] = "Native Mystea's Tactics authored with eight English pages, rescue, complete attack and barrier animations, mage camera route, final ready loops and returning flyer. Compilation, staging and playback pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging pending."
    scene["authoring_progress"]["effects"] = "All seven generated animations integrated into native graphical events with explicit provenance. Playback remains pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": len(actors)}))


def native_chance_compromise(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500608")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "7500606")
    geometry = previous["native"]
    if len(scene["dialogue"]) != 11:
        raise ValueError("Eleven complete source dialogue pages are required")
    scene["authored_textures"] = previous["authored_textures"]
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 2)
    for index in range(11):
        if index == 1:
            script.face(200001, 0)
        elif index == 7:
            script.face(200001, 3)
        elif index == 8:
            script.move(200005, 755, 232, 2)
            script.face(200005, 0, wait=False)
            script.face(200001, 1, wait=False)
            script.face(200004, 1)
        elif index == 10:
            script.add(70, script.actor(200001)+struct.pack(">4i", 1, 80, 0, 0), wait=True)
        script.say(index)
    script.pause(35)
    scene["native"] = {
        "format_version": 1033, "room_id": 11, "start_position": [11, 13, 8],
        "camera_origin": geometry["camera_origin"], "camera_target": [812, 576],
        "dimensions": geometry["dimensions"], "terrain": geometry["terrain"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [755, 407], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008500, "xy": [812, 522], "layer": 3},
                   {"event_id": 200003, "npc_id": 100008600, "xy": [696, 551], "layer": 3},
                   {"event_id": 200004, "npc_id": 100008700, "xy": [870, 407], "layer": 3},
                   {"event_id": 200005, "npc_id": 100008800, "xy": [755, -116], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1422.125-1497.5",
            "dialogue": "Eleven complete English pages transcribed from the original dialogue panels. Existing Exvius NPC masters supply all five names.",
            "scenery": "The same verified gorge layout as Mystea's Tactics. Reuse its complete generated backdrop, retaining its explicit provenance. No additional artwork search or generation needed.",
            "camera": "Source registration to1411.125 has63 and74 background inliers, a75.5video-pixel upward source displacement, and establishes the reset camera812,576. The rest of this scene holds that camera.",
            "actors": "Original NPC graphics. Native positions and turns are measured in scene-7500608-actor-source.json. Duke turns from Charie to address the mages, then back to Charie. Ryunan approaches from the upper passage; Duke and Charie turn north. Duke's exclamation follows Charie's use of Ryunan's name.",
            "reaction": "Native opcode70 icon1 emo_bikkuri/anime, as verified from the original reader.",
            "music": "Existing Exvius400303 la303_dungeon_cave1.acb, original working bank unchanged.",
            "termination": "Established normal native completion after the final fade. Playback remains pending."}}
    scene["status"] = "Native Chance and Compromise authored with eleven English pages, five original actors, Ryunan's approach and Duke's exclamation. Compilation, staging and playback pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": 5}))


def native_heros_truth(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500701")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "7500608")
    geometry = previous["native"]
    if len(scene["dialogue"]) != 25:
        raise ValueError("Twenty-five complete source dialogue pages are required")
    scene["authored_textures"] = previous["authored_textures"]
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la310_dungeon_bog1.acb")
    for ident, direction in [(200001, 3), (200002, 1), (200003, 1), (200004, 2), (200005, 0)]:
        script.face(ident, direction, wait=False)
    for index in range(25):
        if index == 1:
            script.face(200001, 0, wait=False)
            script.move(200003, 696, 522, 1)
            script.face(200003, 1)
        elif index == 4:
            script.face(200001, 1, wait=False)
            script.face(200004, 1)
        elif index == 5:
            # Native visibility pulses reproduce the brief memory flicker
            # between Ryunan's unfinished answer and Duke's recognition.
            for _ in range(12):
                script.visible(200005, False)
                script.pause(2)
                script.visible(200005, True)
                script.pause(4)
            script.pause(20)
        elif index == 9:
            script.move(200005, 1015, 290, 2, wait=False, vertical_first=True)
            for ident in range(200001, 200005):
                script.face(ident, 3, wait=False)
            script.add(1)
            script.face(200005, 3)
        elif index == 16:
            script.move(200005, 755, 319, 2)
            script.face(200005, 0, wait=False)
            for ident in range(200001, 200005):
                script.face(ident, 1, wait=False)
            script.add(1)
        elif index == 21:
            script.move(200005, 987, 290, 2, vertical_first=True)
            script.face(200005, 2, wait=False)
            for ident in range(200001, 200005):
                script.face(ident, 3, wait=False)
            script.add(1)
        script.say(index)
    script.move(200005, 1276, 290, 2)
    script.pause(100)
    script.face(200001, 0)
    script.pause(60)
    script.face(200001, 3)
    script.move(200003, 696, 493, 1)
    script.face(200003, 3)
    script.move(200004, 1363, 407, 2, wait=False)
    script.move(200001, 1247, 407, 2, wait=False)
    script.pause(20)
    script.move(200002, 1247, 522, 2, wait=False)
    script.move(200003, 1189, 493, 2, wait=False)
    script.pause(210)
    scene["native"] = {
        "format_version": 1033, "room_id": 12, "start_position": [12, 13, 8],
        "camera_origin": geometry["camera_origin"], "camera_target": [812, 576],
        "dimensions": geometry["dimensions"], "terrain": geometry["terrain"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [755, 407], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008500, "xy": [812, 522], "layer": 3},
                   {"event_id": 200003, "npc_id": 100008600, "xy": [696, 551], "layer": 3},
                   {"event_id": 200004, "npc_id": 100008700, "xy": [870, 407], "layer": 3},
                   {"event_id": 200005, "npc_id": 100008800, "xy": [755, 232], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1497.5-1656.5",
            "dialogue": "25 complete English pages transcribed from the recorded panels with existing English NPC masters and standard native dialogue.",
            "scenery": "Same verified gorge composition as Chance and Compromise. Reuses its complete generated backdrop with its provenance, without another artwork search.",
            "actors": "Original five NPC sheets. Positions and turns measured in scene-7500701-actor-source.json. Olif steps north29px. Ryunan moves to1015,290, returns to755,319, then moves to987,290 for his request. The group turns with him; his departure precedes Duke's pause and the party's separate eastward paths.",
            "memory": "Native opcode12 visibility pulses reproduce the brief source memory flicker before Duke's recognition. This is reconstructed flicker timing, not recovered original bytecode or a claim of original opacity settings.",
            "camera": "The recorded gorge camera remains fixed at812,576. Background registration is retained with the actor observations.",
            "music": "Existing Exvius400310 la310_dungeon_bog1.acb, original working bank unchanged.",
            "termination": "Established normal native completion after the final fade. Playback remains pending."}}
    scene["status"] = "Native The Hero's Truth authored with25 English pages, original five actors, memory flicker, Ryunan's paths and party departure. Compilation, staging and playback pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": 5}))


def native_duke_matures(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500707")
    geometry = json.loads(work_report("7500707").read_text(encoding="utf8"))["geometry"]
    if len(scene["dialogue"]) != 12 or not geometry.get("recorded_background_texture"):
        raise ValueError("The marsh backdrop and twelve complete English pages are required")
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la305_dungeon_grass1.acb")
    script.move(200003, 667, 436, 2, wait=False)
    script.pause(120)
    script.move(200004, 841, 378, 2, wait=False)
    script.move(200002, 773, 493, 2, wait=False)
    script.move(200001, 899, 483, 2)
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 3, wait=False)
    script.face(200004, 2)
    for index in range(11):
        if index == 1:
            script.face(200004, 0)
        elif index == 2:
            script.move(200002, 802, 493, 1)
            script.face(200002, 3)
        elif index == 5:
            script.face(200001, 1)
        elif index == 7:
            script.face(200001, 2, wait=False)
            script.face(200002, 2, wait=False)
            script.face(200004, 2)
        elif index == 9:
            script.move(200001, 852, 425, 2, vertical_first=True)
            script.face(200001, 2)
        elif index == 10:
            script.face(200003, 2)
        script.say(index)
    script.move(200004, 377, 378, 2, wait=False)
    script.move(200002, 338, 493, 2, wait=False)
    script.move(200003, 203, 436, 2, wait=False)
    script.say(11, wait=False)
    script.pause(95)
    script.move(200001, 388, 425, 2)
    scene["native"] = {
        "format_version": 1033, "room_id": 13, "start_position": [13, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"],
        "actors": [{"event_id": 200001, "npc_id": 100008400, "xy": [1247, 483], "layer": 3},
                   {"event_id": 200002, "npc_id": 100008500, "xy": [1121, 493], "layer": 3},
                   {"event_id": 200003, "npc_id": 100008600, "xy": [1058, 436], "layer": 3},
                   {"event_id": 200004, "npc_id": 100008700, "xy": [1189, 378], "layer": 3}],
        **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1656.5-1723.25",
            "dialogue": "Twelve complete original English pages and existing English NPC master names, in the standard native dialogue UI.",
            "scenery": "One targeted Data dump search did not find the shared original scene map. The marsh clearing was generated directly from three actual source stills. Explicit artwork provenance and limitations are in authored_textures. The purple tree, pink pools and foreground log retain the recorded composition.",
            "actors": "Original four NPC sheets. Source-matched positions and facing directions are recorded in scene-7500707-actor-source.json. Olif enters first from the east. Mystea steps29px east to address Duke, Charie turns to her lively front pose, Duke turns north then approaches her, and the others depart west before him. Charie is partially occluded by Duke late in the scene; those high-error template fits are not used to invent another pose.",
            "camera": "Fixed812,576 composition. Projection uses the same recording viewport and original NPC scale, not a claim of recovered marsh tile bytes.",
            "timing": "Entrances and exits reconstruct the recorded staging. Unseen route origins are offscreen native positions, not recovered original commands. Human dialogue dwell remains user-controlled.",
            "music": "Existing Exvius400305. Original working music bank unchanged.",
            "termination": "Duke follows the group west while his final standard dialogue is active, then the established native fade and normal completion route."}}
    scene["status"] = "Native Duke Matures authored with twelve English pages, generated marsh clearing, original actors, staggered entrance, teasing turns and separate westward departures. Compilation, staging and playback pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": 4}))


def native_battle_to_live(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500801")
    geometry = json.loads(work_report("7500801").read_text(encoding="utf8"))["geometry"]
    if len(scene["dialogue"]) != 8 or not geometry.get("recorded_background_texture"):
        raise ValueError("The marsh path backdrop and eight complete English pages are required")
    actors = [{"event_id": 200001, "npc_id": 100008400, "xy": [726, 348], "layer": 3},
              {"event_id": 200002, "npc_id": 100008500, "xy": [812, 378], "layer": 3},
              {"event_id": 200003, "npc_id": 100008600, "xy": [696, 522], "layer": 3},
              {"event_id": 200004, "npc_id": 100008700, "xy": [841, 493], "layer": 3}]
    for ident, name, xy in [(200005, "duke_ready", [725, 249]),
                            (200006, "mystea_ready", [811, 337]),
                            (200007, "olif_ready", [695, 481]),
                            (200008, "charie_ready", [840, 452])]:
        asset = scene["animation_assets"][name]
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy,
                       "image": {"atlas_id": 30000+ident-200000,
                                 "name": f"scene_7500801_{name}.png",
                                 "sha256": asset["native_strip_sha256"],
                                 "generated_strip": {"animation": name, "direction_rows": 1},
                                 "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100],
                                 "page_image_hex": struct.pack(">hh7B", 0, 0, 1, 4, asset["frame_ticks"], 0, 3, 0, 0).hex(),
                                 "page_flags_hex": "00000000"}})
    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 576])
    script.music("la307_dungeon_castle1.acb")
    for ident, direction in [(200001, 1), (200002, 1), (200003, 1), (200004, 0)]:
        script.face(ident, direction, wait=False)

    def ready(original, graphic):
        script.visible(original, False)
        script.visible(graphic, True)

    for index in range(8):
        if index == 1:
            script.face(200001, 0, wait=False)
            script.face(200002, 0, wait=False)
            script.face(200004, 1)
        elif index == 3:
            script.face(200004, 2)
        elif index == 4:
            script.move(200001, 726, 290, 1)
            script.face(200001, 1, wait=False)
            ready(200003, 200007)
        elif index == 5:
            script.face(200002, 1, wait=False)
            script.face(200004, 1, wait=False)
            ready(200001, 200005)
        elif index == 6:
            ready(200004, 200008)
        elif index == 7:
            ready(200002, 200006)
        script.say(index)
    script.pause(60)
    scene["native"] = {
        "format_version": 1033, "room_id": 14, "start_position": [14, 13, 8],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 576],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"], "actors": actors, **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1723.25-1768.625",
            "dialogue": "Eight complete original English pages in the standard native dialogue window, with existing English NPC names.",
            "scenery": "A distinct complete marsh path generated directly from the three actual video stills after the missing shared-map search. It preserves the narrow route, left log and purple trees. Source and limitations are recorded in authored_textures.",
            "actors": "Original NPC sheets, measured in scene-7500801-actor-source.json. Duke advances58px north before the group's preparation. Each actor turns toward the current speaker, then transitions to the recorded north-facing raised spear, staff, arms or guarded cast. High-error template fits on ready poses are not treated as movement evidence.",
            "ready_art": "The same four complete generated stance loops already integrated for Mystea's Tactics, each originally generated in one call and exported through whole two-dimensional silhouette ownership. No regeneration of an already matching action.",
            "camera": "Fixed812,576 composition and the same source viewport/original NPC scale. No recovered tile-grid claim.",
            "music": "Existing Exvius400307 la307_dungeon_castle1.acb, original working bank unchanged.",
            "termination": "Retains cinematic preparation without adding a battle wave. Standard native final fade and normal completion route."}}
    scene["status"] = "Native A Battle to Live authored with eight English pages, distinct generated marsh path, original actors, Duke's approach and all four ready loops. Compilation, staging and playback pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": len(actors)}))


def native_drakeseal_spear(value):
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7500807")
    geometry = json.loads(work_report("7500807").read_text(encoding="utf8"))["geometry"]
    if len(scene["dialogue"]) != 13 or not geometry.get("recorded_background_texture"):
        raise ValueError("The full recorded clearing and thirteen English pages are required")
    assets = scene["animation_assets"]
    actors = [{"event_id": 200001, "npc_id": 100008400, "xy": [755, 1219], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100008500, "xy": [609, 1334], "layer": 3, "initial_visible": False},
              {"event_id": 200003, "npc_id": 100008600, "xy": [899, 1334], "layer": 3, "initial_visible": False},
              {"event_id": 200004, "npc_id": 100008700, "xy": [727, 1334], "layer": 3, "initial_visible": False},
              {"event_id": 200012, "npc_id": 100008800, "xy": [753, 755], "layer": 3, "initial_visible": False}]

    def graphic(ident, name, xy, frame=None, visible=False, layer=4, rows=1):
        asset = assets[name]
        width, height = asset["frame_size"]
        spec = {"animation": name}
        if frame is None:
            spec["direction_rows"] = rows
            setting, pattern, interval = 1, asset["frame_count"], asset["frame_ticks"]
            source, digest, suffix = {"generated_strip": spec}, asset["native_strip_sha256"], name
        else:
            spec["index"] = frame
            setting, pattern, interval = 0, 0, 0
            source, digest, suffix = {"generated_frame": spec}, asset["native_frame_sha256"][frame], f"{name}_{frame:02d}"
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy,
                       "image": {"atlas_id": 30000+ident-200000, "name": f"scene_7500807_{suffix}.png",
                                 "sha256": digest, "event_fields": [width, height, 0, 0, 0, 0, 100],
                                 "page_image_hex": struct.pack(">hh7B", 0, 0, setting, pattern, interval, 0, layer, int(visible), 0).hex(),
                                 "page_flags_hex": "00000000", **source}})

    for ident, name, xy in [(200005, "duke_ready", [754, 1178]),
                            (200006, "mystea_ready", [608, 1293]),
                            (200007, "olif_ready", [898, 1293]),
                            (200008, "charie_ready", [726, 1293])]:
        graphic(ident, name, xy, visible=True, layer=3)
    dragon = next(s for s in value["scenes"] if s["mission_id"] == "7500106")["native"]["actors"][2]["image"].copy()
    dragon["atlas_id"] = 30009
    actors.append({"event_id": 200009, "event_kind": 0, "xy": [696, 935], "image": dragon})
    graphic(200010, "star", [674, 1254], rows=4)
    graphic(200011, "spear", [779, 695], frame=0, visible=True, layer=3)
    for index in range(16):
        graphic(200013+index, "barrier", [704, 1191], frame=index)
        graphic(200029+index, "rays", [351, 708], frame=index)
        graphic(200045+index, "memory", [719, 169], frame=index)

    script = SceneScript(cinema_continuous=True)
    script.initialize([812, 1388])
    script.music("la107_event_emergency.acb")
    for ident in range(200001, 200005):
        script.face(ident, 1, wait=False)
    script.face(200012, 0, wait=False)

    def effect(first, ticks, memory=False):
        for index in range(16):
            if index:
                script.visible(first+index-1, False)
            script.visible(first+index, True)
            if memory and index in (5, 6):
                script.visible(200012, False)
                script.pause(3 if index == 5 else 6)
                script.visible(200012, True)
                script.pause(ticks-(3 if index == 5 else 6))
            else:
                if memory and index == 7:
                    script.visible(200012, False)
                script.pause(ticks)
        script.visible(first+15, False)

    script.say(0, wait=False)
    effect(200013, assets["barrier"]["frame_ticks"])
    script.add(1)
    script.say(1)
    script.say(2)
    script.visible(200010, True)
    script.move(200010, 705, 1106, 2)
    script.say(3)
    script.window(False, force=True)
    effect(200029, assets["rays"]["frame_ticks"])
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.visible(200009, False)
    script.visible(200010, False)
    script.pause(100)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.music("la310_dungeon_bog1.acb")
    script.pause(120)
    for original, ready in zip(range(200001, 200005), range(200005, 200009)):
        script.visible(ready, False)
        script.visible(original, True)
    script.window(True)
    for index in range(4, 12):
        if index == 5:
            script.move(200004, 725, 1306, 1, vertical_first=True)
            script.face(200004, 1)
        elif index == 6:
            script.move(200003, 899, 1305, 1)
            script.face(200003, 1, wait=False)
            script.face(200001, 0)
        elif index == 10:
            script.move(200001, 755, 812, 2, wait=False)
            script.move(200002, 609, 928, 2, wait=False)
            script.move(200003, 899, 899, 2, wait=False)
            script.move(200004, 696, 899, 2, wait=False)
            script.camera(812, 1156, 1)
            for ident in range(200001, 200005):
                script.face(ident, 1, wait=False)
            script.add(1)
        script.say(index)
    script.visible(200011, False)
    script.window(False, force=True)
    script.move(200001, 755, 2202, 1, wait=False)
    script.pause(94)
    script.camera(812, 2084, 1, wait=False)
    script.pause(32)
    script.move(200004, 782, 2293, 1, wait=False)
    script.pause(24)
    script.move(200003, 762, 2293, 1, wait=False)
    script.pause(72)
    script.move(200002, 775, 2293, 1, wait=False)
    script.pause(800)
    script.camera(812, 924, 2)
    script.visible(200012, True)
    script.pause(180)
    script.window(True)
    script.say(12)
    effect(200045, assets["memory"]["frame_ticks"], memory=True)
    script.visible(200012, False)
    script.pause(480)
    scene["native"] = {
        "format_version": 1033, "room_id": 15, "start_position": [15, 13, 22],
        "camera_origin": geometry["origin_native"], "camera_target": [812, 1388],
        "dimensions": geometry["canvas_cells"], "terrain": geometry["observed_cells"],
        "objects": geometry["objects"], "actors": actors, **script.finish(),
        "provenance": {
            "source": "WWQ4jXAcRpM:1768.625-1987.5",
            "dialogue": "Thirteen complete original English pages with standard native opcode8 dialogue and existing five English NPC names.",
            "scenery": "One complete registered clearing, cliff and lower path recreation covers all recorded camera positions. Native artwork generation and its whole-image landmark correction retain explicit provenance and limitations.",
            "dragon": "Verified original npc900104910.png,116px graphic, four-frame20-tick loop at186percent, preserved from the same original record used by Duke's Resolution. Source1770 fit RGB error22.725, position696,935. No new creature substitute.",
            "effects": "Whole generated pink barrier, spear charge, sixteen-frame violet sealing crescendo and sixteen-frame golden memory departure use explicit two-dimensional silhouette ownership. The white full-screen flash uses pinned native opcode14 FadeOut/Fade constructors. No engine changes.",
            "actors": "Original NPCs and existing four complete ready loops. Charie and Olif step north before their outcome lines. The group approaches the revealed spear, then forms a spaced southbound column with Duke first. Positions, rejected partly offscreen fits and the dragon fit are recorded in scene-7500807-actor-source.json.",
            "camera": "Source registration measures camera targets812,1388 then812,1156, down to812,2084 and back north to812,924 for Ryunan alone. Full-height native cinema framing opens during sealing and the long departure, then restores standard dialogue framing. No artificial scene skip.",
            "timing": "Effects and camera choreography are authored reconstructions from the recorded actions. Offscreen route destinations and script ticks are not claimed as recovered original bytecode. Dialogue dwell remains user-controlled.",
            "music": "Existing400107 la107_event_emergency.acb then400310 la310_dungeon_bog1.acb. Working banks unchanged.",
            "termination": "The memory disappears through the gold-light effect, leaves the recorded empty clearing hold, then follows the established normal native completion contract."}}
    scene["status"] = "Native The Drakeseal Spear authored with thirteen English pages, original dragon, full sealing sequence, spear reveal, party departure and Ryunan's memory finale. Compilation, staging and playback pending."
    scene["authoring_progress"]["runtime"] = "Native scene authored; compilation and cumulative staging pending."
    save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "commands": len(script.commands), "actors": len(actors)}))


def sized(body):
    return struct.pack(">i", len(body)+4)+body


def native_string(value):
    raw = value.encode("utf8")
    return struct.pack(">h", len(raw))+raw


def object_texture_keys(native):
    """Keep the original non-rendering atlas-zero object without a texture."""
    keys = set()
    for obj in native["objects"]:
        if "unbound_texture_id" in obj:
            if type(obj["unbound_texture_id"]) is not int or obj["unbound_texture_id"] != 0 or "texture" in obj:
                raise ValueError("Only the source-proven unbound atlas-zero record is supported")
        else:
            keys.add(obj["texture"])
    return keys


def scene_binaries(scene, textures, keys=None, version=1033):
    """Serialize GL9 version 1033 without changing any client implementation."""
    native = scene["native"]
    width, height = native["dimensions"]
    used = {entry[0] for cell in native["terrain"] for entry in cell["layers"] if entry}
    used.update(object_texture_keys(native))
    keys = keys if keys is not None else {key: i for i, key in enumerate(sorted(used))}
    room_id = native.get("room_id", 0)
    atlases = b"".join(struct.pack(">h", ident)+native_string(textures[key].get("packed_name", textures[key]["name"]))
                       for key, ident in keys.items())
    if len({textures[key].get("packed_name", textures[key]["name"]) for key in keys}) != len(keys):
        raise ValueError("Conflicting original texture filenames")
    header = struct.pack(">5i", version, *native["start_position"], 0)
    base = header+struct.pack(">ii", 0, len(keys))+atlases+struct.pack(">hh", 0, 1)
    cells = {tuple(c["xy"]): c for c in native["terrain"]}
    planes = [bytearray() for _ in range(5)]
    for y in range(height):
        for x in range(width):
            layers = cells[x, y]["layers"]
            for i in range(5):
                entry = layers[i]
                planes[i] += struct.pack(">hh", keys[entry[0]], entry[1]) if entry else struct.pack(">hh", -1, -1)
    room = struct.pack(">hihhB", room_id, 0, width, height, 0)
    for plane in planes[1:]:
        room += b"\1"+plane
    room += planes[0]+bytes(width*height)*2+struct.pack(">i", 0)
    if version >= 1040:
        room += struct.pack(">i", 0)
    objects = []
    for obj in native["objects"]:
        texture_id = obj["unbound_texture_id"] if "unbound_texture_id" in obj else keys[obj["texture"]]
        if "unbound_texture_id" in obj and texture_id in keys.values():
            raise ValueError("An original non-rendering object cannot acquire a bound atlas")
        for part in obj["parts"]:
            x, y, w, h = part["rectangle"]
            scale = part["scale_percent"]/100
            wx, wy = round(x*scale+part["translation"][0]), round(y*scale+part["translation"][1])
            setting, pattern, interval = part.get("animation", [0, 0, 0])
            objects.append(struct.pack(">iihhBBhhhBBBBBh", wx, wy, w, h, 0, 1,
                                       texture_id, x, y, setting, pattern, interval, part["layer"], part.get("flip", 0), part["scale_percent"]))
    room += struct.pack(">h", len(objects))+b"".join(objects)+struct.pack(">h", 0)
    base = sized(base+sized(room))
    return base, scene_event_binary(scene), keys


def scene_event_binary(scene):
    native = scene["native"]
    width, height = native["dimensions"]
    room_id = native.get("room_id", 0)
    header = struct.pack(">5i", 1033, *native["start_position"], 0)
    commands = [struct.pack(">Bh", c["op"], len(bytes.fromhex(c["payload_hex"])))+
                bytes.fromhex(c["payload_hex"]) for c in native["commands"]]
    labels = [sum(map(len, commands[:i])) for i in native["label_command_indices"]]
    script = b"".join(commands)
    page = b"\0"+bytes.fromhex("00040000")+b"\0"+bytes([len(labels)])
    page += b"".join(struct.pack(">h", offset) for offset in labels)+struct.pack(">i", len(script))+script
    event = struct.pack(">iBii", 200000, 0, 0, 0)+bytes.fromhex("003a003a00000000003a003a0064")+b"\1"+page
    image_table = {}
    for actor in native["actors"]:
        image = actor.get("image")
        if image:
            ident = image["atlas_id"]
            if ident in image_table and image_table[ident] != image["name"]:
                raise ValueError("Conflicting native graphic image index")
            image_table[ident] = image["name"]
            page = b"\1"+struct.pack(">h", ident)+bytes.fromhex(image["page_image_hex"])
            page += bytes.fromhex(image["page_flags_hex"])+b"\0\0"+struct.pack(">i", 0)
            fields = struct.pack(">7h", *image["event_fields"])
        else:
            image_settings = bytearray.fromhex(actor.get("npc_image_settings_hex", "0000000001041400020100"))
            if len(image_settings) != 11:
                raise ValueError("A normal NPC image-settings override must contain exactly11bytes")
            image_settings[8] = actor.get("layer", image_settings[8])
            image_settings[9] = int(actor.get("initial_visible", bool(image_settings[9])))
            page = b"\1"+struct.pack(">i", actor["npc_id"])+image_settings
            page += bytes.fromhex("01000000")+b"\0\0"+struct.pack(">i", 0)
            fields = (struct.pack(">7h", *actor["event_fields"]) if "event_fields" in actor
                      else bytes.fromhex("003a003a00170034003a003a00ba"))
        event += struct.pack(">iBii", actor["event_id"], actor.get("event_kind", 1), *actor["xy"])
        event += fields+b"\1"+page
    append_room = struct.pack(">hii", room_id, width, height)+bytes(width*height)
    append_room += struct.pack(">h", 1+len(native["actors"]))+event
    image_entries = b"".join(struct.pack(">h", ident)+native_string(name) for ident, name in image_table.items())
    append = sized(header+struct.pack(">i", len(image_table))+image_entries+struct.pack(">h", 1)+sized(append_room))
    return append


def compile_scene(mission_id="7500101", _scene=None):
    value = load_source()
    scene = _scene or next(s for s in value["scenes"] if s["mission_id"] == mission_id)
    if _scene is None and scene["native"].get("additional_event_parts"):
        for part in scene_parts(scene):
            compile_scene(mission_id, _scene=part)
        return
    if "existing_map" in scene["native"]:
        # This scene uses an intact original map. Only its missing event is authored.
        _, file_id, version = script_binding(scene)
        relative = event_relative(scene)
        raw = scene_script_package(scene, scene_event_binary(scene))
        target = ROOT/"data/overlay"/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        print(json.dumps({"native/"+relative: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}}))
        return
    map_id, _, _ = map_binding(scene, value)
    shared = [s for s in expanded_scenes(value) if "existing_map" not in s["native"]
              and map_binding(s, value)[0] == map_id]
    extra = []
    for source in shared:
        profile = scene_profile(source["mission_id"])
        extra.extend(profile.get("terrain_sources", ()) if profile else ())
    textures, _ = terrain_sources(extra, [asset for source in shared
                                         for asset in source.get("authored_textures", ())])
    keys = {}
    for source in shared:
        used = {e[0] for c in source["native"]["terrain"] for e in c["layers"] if e}
        used.update(object_texture_keys(source["native"]))
        for key in sorted(used):
            keys.setdefault(key, len(keys))
    names = {}
    for key in keys:
        name = textures[key]["name"]
        if name in names:
            stem, suffix = name.rsplit(".", 1)
            name = stem+"_"+key[:12]+"."+suffix
        if name in names:
            raise ValueError("Conflicting packed texture alias")
        names[name] = key
        textures[key]["packed_name"] = name
    extension = scene["native"].get("existing_map_extension")
    if extension:
        compile_map_extension(scene, shared, textures, value)
        return
    bases, room_ids, append = [], [], None
    for source in shared:
        raw, event, _ = scene_binaries(source, textures, keys)
        _, _, blocks, count = original_map_reader()(raw)
        if count != 1 or len(blocks) != 1:
            raise ValueError("Expected one authored room per scene source")
        room, _, _, _, _, _, start, length = blocks[0]
        if room in room_ids:
            raise ValueError("Shared scene map room collision")
        room_ids.append(room)
        bases.append(raw[start:start+length])
        if len(bases) == 1:
            prefix = raw[4:start-2]
        if event_relative(source) == event_relative(scene):
            append = event
    if append is None:
        raise ValueError("Selected scene has no compiled event")
    base = sized(prefix+struct.pack(">h", len(bases))+b"".join(bases))
    map_pack = cpk.create(cpk.CpkPreset.FILENAME, 2048)
    map_pack.add_bytes(base, "map.bin")
    for key in keys:
        map_pack.add_bytes(textures[key]["bytes"], textures[key]["packed_name"])
    _, file_id, version = script_binding(scene)
    outputs = {map_relative(scene, value): map_pack.save_bytes(),
               event_relative(scene): scene_script_package(scene, append)}
    for relative, raw in outputs.items():
        target = ROOT/"data/overlay"/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    print(json.dumps({"native/"+k: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                      for k, raw in outputs.items()}))


def compile_map_extension(scene, shared, textures, value):
    """Append authored rooms while retaining every original room and member."""
    extension = scene["native"]["existing_map_extension"]
    path = ROOT/extension["cpk"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != extension["sha256"]:
        raise ValueError("The original map extension input changed")
    archive, members = package(extension["cpk"])
    original = archive.file_bytes(members["map.bin"])
    version, atlases, rooms, count = original_map_reader()(original)
    if version not in (1042, 1045, 1046, 1048) or version != extension["format_version"] or count != len(rooms):
        raise ValueError("Unverified original map extension format")
    if any(s["native"].get("existing_map_extension") != extension for s in shared):
        raise ValueError("Shared authored rooms disagree about the original map")
    if any(obj.get("unbound_texture_id") in atlases
           for source in shared for obj in source["native"]["objects"] if "unbound_texture_id" in obj):
        raise ValueError("The destination original map binds a source non-rendering atlas")
    keys, additions = {}, {}
    next_id = max(atlases, default=-1)+1
    names = set(atlases.values()) | set(members)
    for source in shared:
        used = {e[0] for c in source["native"]["terrain"] for e in c["layers"] if e}
        used.update(object_texture_keys(source["native"]))
        for key in sorted(used):
            if key in keys:
                continue
            if next_id > 32767:
                raise ValueError("Original map atlas ID range exhausted")
            name = textures[key]["name"]
            if name in names:
                stem, suffix = name.rsplit(".", 1)
                name = stem+"_scene_"+key[:12]+"."+suffix
            if name in names:
                raise ValueError("Original map texture collision")
            names.add(name)
            textures[key]["packed_name"] = name
            keys[key] = next_id
            additions[next_id] = name
            next_id += 1
    original_ids = {r[0] for r in rooms}
    added_ids, blocks = {}, []
    append = None
    for source in shared:
        raw, event, _ = scene_binaries(source, textures, keys, version=version)
        _, _, authored, _ = original_map_reader()(raw)
        if len(authored) != 1:
            raise ValueError("Expected one complete authored room")
        ident, _, _, _, _, _, start, length = authored[0]
        block = raw[start:start+length]
        if ident in original_ids or (ident in added_ids and added_ids[ident] != block):
            raise ValueError("Original map room ID collision")
        if ident not in added_ids:
            added_ids[ident] = block
            blocks.append(block)
        if event_relative(source) == event_relative(scene):
            append = event
    if append is None:
        raise ValueError("Missing selected extension event")
    # Preserve the original fixed header and atlas-extension bytes verbatim.
    offset = 28
    old_count = struct.unpack_from(">i", original, offset)[0]
    offset += 4
    for _ in range(old_count):
        length = struct.unpack_from(">h", original, offset+2)[0]
        offset += 4+length
    atlas_end = offset
    extension_count = struct.unpack_from(">h", original, offset)[0]
    offset += 2+4*extension_count
    if offset+2 != rooms[0][6]:
        raise ValueError("Original map header boundary mismatch")
    added_entries = b"".join(struct.pack(">h", ident)+native_string(name)
                             for ident, name in additions.items())
    base = sized(original[4:28]+struct.pack(">i", old_count+len(additions))
                 +original[32:atlas_end]+added_entries+original[atlas_end:offset]
                 +struct.pack(">h", count+len(blocks))+original[offset+2:]+b"".join(blocks))
    output = cpk.create(cpk.CpkPreset.FILENAME, 2048)
    for name, index in members.items():
        output.add_bytes(base if name == "map.bin" else archive.file_bytes(index), name)
    for key in keys:
        output.add_bytes(textures[key]["bytes"], textures[key]["packed_name"])
    outputs = {map_relative(scene, value): output.save_bytes(),
               event_relative(scene): scene_script_package(scene, append)}
    for relative, raw in outputs.items():
        target = ROOT/"data/overlay"/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    print(json.dumps({"original_map": extension["cpk"], "preserved_rooms": count,
                      "added_rooms": sorted(added_ids),
                      "outputs": {k: hashlib.sha256(v).hexdigest() for k, v in outputs.items()}}))


def scene_script_package(scene, append):
    mission_id = scene["mission_id"]
    script_pack = cpk.create(cpk.CpkPreset.FILENAME, 2048)
    _, file_id, version = script_binding(scene)
    stem = file_id+"_event"
    script_pack.add_bytes(append, stem+".bin")
    dialogue = {}
    tellers = {"???": 300013}
    for i, line in enumerate(scene["dialogue"]):
        if line["display_name"] in ("Man", "Woman") or line.get("native_teller"):
            # These recorded generic labels differ from the underlying NPC's name.
            tellers.setdefault(line["display_name"], 300013+len(tellers))
        name = ("" if line.get("narration") else
                f'<name={tellers[line["display_name"]]}>' if line["display_name"] in tellers else
                f'<name_npc={line["actor_npc_id"]}>')
        dialogue[210001+i] = f'{name}<br>{line["text"]}<keywait>'
    for suffix, values in (("text", dialogue), ("teller", {v: k for k, v in tellers.items()})):
        script_pack.add_bytes("".join(f"{i},{text}\r\n" for i, text in values.items()).encode("utf8"), stem+"_"+suffix+".txt")
        script_pack.add_bytes("".join(str(i)+"^"+"^".join([text]*8)+"\r\n" for i, text in values.items()).encode("utf8"), stem+"_"+suffix+"_sg.txt")
    original, members = package("data/client/files/common_lang/sd/npc/Ver65_npc1_common.cpk")
    for actor in scene["actors"]:
        script_pack.add_bytes(original.file_bytes(members[actor["npc_asset"]]), actor["npc_asset"])
    generated = {}
    for actor in scene["native"]["actors"]:
        if "image" in actor:
            image = actor["image"]
            if "recorded_pose" in image:
                raw, evidence = recorded_actor_pose(image["recorded_pose"])
                if evidence != image["source_evidence"]:
                    raise ValueError("The complete recorded pose differs from its authoring evidence")
            elif "generated_frame" in image or "generated_strip" in image:
                spec = image.get("generated_frame", image.get("generated_strip"))
                name = spec["animation"]
                if name not in generated:
                    generated[name] = generated_animation_frames(scene["animation_assets"][name])
                if "generated_frame" in image:
                    raw = generated[name][spec["index"]]
                else:
                    selected = generated[name]
                    if "frame_indices" in spec:
                        if "direction_frame_indices" in spec:
                            raise ValueError("Directional whole-frame lists cannot also use a frame subset")
                        indices = spec["frame_indices"]
                        if not indices or any(i < 0 or i >= len(selected) for i in indices):
                            raise ValueError("Invalid owned animation frame selection")
                        selected = [selected[i] for i in indices]
                    raw = generated_animation_strip(scene["animation_assets"][name], selected,
                                                    spec.get("direction_rows", 1),
                                                    spec.get("direction_frame_indices"))
            else:
                raw = (ROOT/image["source"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != image["sha256"]:
                raise ValueError("Original scene graphic changed")
            script_pack.add_bytes(raw, image["name"])
    if "title" in scene["native"]:
        title, evidence = title_texture()
        if scene["native"]["title"] != evidence:
            raise ValueError("The source title changed since authoring")
        script_pack.add_bytes(title, "event_title_750.png")
    if "title_asset" in scene["native"]:
        title = scene["native"]["title_asset"]
        raw = (ROOT/title["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != title["sha256"]:
            raise ValueError("The complete source title changed")
        script_pack.add_bytes(raw, title["name"])
    return script_pack.save_bytes()


def bind_scene(mission_id="7500101", _scene=None):
    """Bind an authored scene using its existing Exvius resource IDs."""
    from native_master_index import build_index_plain
    from test_quest_chain_repairs import parse_map, member
    value = load_source()
    scene = _scene or next(s for s in value["scenes"] if s["mission_id"] == mission_id)
    if _scene is None and scene["native"].get("additional_event_parts"):
        for part in scene_parts(scene):
            bind_scene(mission_id, _scene=part)
        bind_scene_phases(scene, value)
        scene["native"]["bound_resources"] = {"event_parts": [event_relative(p) for p in scene_parts(scene)]}
        scene["status"] = "All native script parts compiled and bound; cumulative staging and playback pending."
        scene["authoring_progress"]["runtime"] = "All native parts compiled and bound; staging and playback pending."
        save_scene(scene)
        return
    base_path = ROOT/"data/overlay"/map_relative(scene, value) if "existing_map" not in scene["native"] else None
    resource_id, file_id, version_number = script_binding(scene)
    existing_map = scene["native"].get("existing_map")
    extension = scene["native"].get("existing_map_extension")
    if existing_map:
        base_path = ROOT/existing_map["cpk"]
        if hashlib.sha256(base_path.read_bytes()).hexdigest() != existing_map["sha256"]:
            raise ValueError("The original map changed after scene authoring")
    event_path = ROOT/"data/overlay"/event_relative(scene)
    version, rooms = parse_map(member(base_path, "map.bin"), True)
    ev_version, events = parse_map(member(event_path, file_id+"_event.bin"), False)
    room_id = scene["native"].get("room_id", 0)
    expected_version = (existing_map or extension or {}).get("format_version", 1033)
    if (version != expected_version
            or ev_version != 1033 or room_id not in rooms or room_id not in events
            or len(events[room_id]["events"]) != 1+len(scene["native"]["actors"])):
        raise ValueError("Incomplete native scene")
    rows = [{"Nnb20keZ": ident, "dX0SkK3j": kind, "3LHdc6Qa": folder,
             "drE35YcF": label, "pJ56sAEo": name, "6uvHX2JG": "",
             "provenance": "Recorded scene recreation: https://www.youtube.com/watch?v=WWQ4jXAcRpM 0-139.874. Existing Exvius mission 7500101 and resource-version IDs retained."}
            for ident, kind, folder, label, name in [
                ("297501", "200", "map/SPR6", "map", "750010100.cpk"),
                ("397500101", "300", "event/SPR6", "event", "750010101.cpk")]]
    if mission_id != "7500101":
        a, b = scene["plan"]["source_interval_seconds"]
        rows[1] = {"Nnb20keZ": resource_id, "dX0SkK3j": "300", "3LHdc6Qa": "event/SPR6",
                   "drE35YcF": "event", "pJ56sAEo": file_id+".cpk", "6uvHX2JG": "",
                   "provenance": f"Recorded scene recreation: https://www.youtube.com/watch?v={scene['source']['recording']} {a}-{b}. Existing Exvius mission {mission_id} and resource-version IDs retained. Original binding absent; native event filename follows the surviving event format."}
    if existing_map or extension:
        rows = rows[1:]
    else:
        map_id, map_file, _ = map_binding(scene, value)
        if map_id != "297501":
            rows[0] = {"Nnb20keZ": map_id, "dX0SkK3j": "200", "3LHdc6Qa": "map/SPR6",
                       "drE35YcF": "map", "pJ56sAEo": map_file+".cpk", "6uvHX2JG": "",
                       "provenance": f"Recorded native recreation from {scene['source']['recording']}. Existing Exvius map master and version retained. Original binding absent; authored filename follows the surviving native format."}
    paths = [ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson", ROOT/"data/overlay/mst/Ver265_B7LnP2TH.dat"]
    paths += [ROOT/"data/overlay/mst/B7LnP2TH.i", ROOT/"source/server/event_encounters.json"]
    backup = ROOT/"backup/story-scene-recreation"
    for path in paths:
        target = backup/path.relative_to(ROOT)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    for path in paths[:2]:
        raw = path.read_bytes()
        records = [json.loads(line) for line in raw.splitlines() if line]
        ids = [r["Nnb20keZ"] for r in records]
        if len(ids) != len(set(ids)):
            raise ValueError("Existing resource ID collision")
        if extension:
            original = [r for r in records if r["Nnb20keZ"] == extension["resource_id"]]
            relative = Path(extension["cpk"].removeprefix("data/client/files/common_lang/sd/"))
            expected_name = relative.name.split("_", 1)[1]
            if (len(original) != 1 or original[0]["dX0SkK3j"] != "200"
                    or original[0]["3LHdc6Qa"] != relative.parent.as_posix()
                    or original[0]["pJ56sAEo"] != expected_name
                    or resource_versions()[extension["resource_id"]] != extension["version"]):
                raise ValueError("The preserved original map binding disagrees with its source")
        new = []
        for row in rows:
            found = [r for r in records if r["Nnb20keZ"] == row["Nnb20keZ"]]
            if found and found != [row]:
                raise ValueError("Conflicting Exvius resource binding")
            if not found:
                new.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode("utf8"))
        if new:
            path.write_bytes(raw+(b"" if raw.endswith(b"\n") else b"\n")+b"\n".join(new)+b"\n")
    paths[2].write_bytes(build_index_plain("F_RESOURCE_MAP_MST", paths[1].read_bytes(), 265))
    raw = paths[3].read_text(encoding="utf8")
    key = '"'+mission_id+'":'
    if key in raw:
        if raw.count(key) != 1:
            raise ValueError("Ambiguous scene override")
        start = raw.index(key)
        override, length = json.JSONDecoder().raw_decode(raw[start+len(key):])
        if override != {"bundle": {"an6TB4WS": [], "1IfDqR4n": []},
                     "source": "approved_offline_adaptation 2026-12-15 temporary Season 2 cutscene skip"}:
            raise ValueError("The scene override changed")
        end = start+len(key)+length
        if raw[end:end+1] == ",":
            end += 1
        elif raw[start-1:start] == ",":
            start -= 1
        else:
            raise ValueError("Unexpected override boundary")
        paths[3].write_text(raw[:start]+raw[end:], encoding="utf8", newline="")
    if mission_id != "7500101" and _scene is None:
        bind_scene_phases(scene, value)
        scene["native"]["bound_resources"] = {"event": event_relative(scene),
            **({"map": map_relative(scene, value)} if not existing_map else {})}
        scene["status"] = "Native room, original actors, English dialogue and script compiled and bound in local source. Cumulative staging and headless playback remain pending."
        scene["authoring_progress"]["runtime"] = "Native files compiled and bound; this scene's temporary skip is removed in source. Cumulative staging and headless remain pending."
        save_scene(scene)
    print(json.dumps({str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}))


def stage_scene():
    """Repack the current cumulative r55 candidate, preserving every prior member."""
    import zipfile
    stage = REPORT.parent
    pack_path = stage/"exvius-content-r55.zip"
    manifest_path = stage/"data/latest.json"
    manifest = json.loads(manifest_path.read_bytes())
    receipt = json.loads((stage/"stage-receipt.json").read_bytes())
    expected = next(p for p in manifest["packs"] if p["id"] == "content-r55")
    if hashlib.sha256(pack_path.read_bytes()).hexdigest() != expected["sha256"]:
        raise ValueError("The staged input pack does not match its manifest")
    with zipfile.ZipFile(pack_path) as old:
        entries = {e.filename: (e, old.read(e.filename)) for e in old.infolist()}
    game_name = "static/client/game-assets.apk"
    game_buffer = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(entries[game_name][1])) as old, zipfile.ZipFile(game_buffer, "w") as new:
        targets = {"assets/rules/event_encounters.json": ROOT/"source/server/event_encounters.json",
                   "assets/rules/content/changelog.json": ROOT/"source/server/content/changelog.json"}
        found = set()
        for info in old.infolist():
            body = targets[info.filename].read_bytes() if info.filename in targets else old.read(info.filename)
            if info.filename in targets:
                found.add(info.filename)
            new.writestr(info, body)
        if found != set(targets):
            raise ValueError("Missing existing encounter rule asset")
    entries[game_name] = (entries[game_name][0], game_buffer.getvalue())
    replacements = {
        "native/common_lang/sd/map/SPR6/Ver11_750010100.cpk": ROOT/"data/overlay/common_lang/sd/map/SPR6/Ver11_750010100.cpk",
        "native/common_lang/sd/event/SPR6/Ver7_750010101.cpk": ROOT/"data/overlay/common_lang/sd/event/SPR6/Ver7_750010101.cpk",
        "native/mst/Ver265_B7LnP2TH.dat": ROOT/"data/overlay/mst/Ver265_B7LnP2TH.dat",
        "native/mst/B7LnP2TH.i": ROOT/"data/overlay/mst/B7LnP2TH.i",
        "static/mst_decoded/F_RESOURCE_MAP_MST.ndjson": ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson",
    }
    source_value = load_source()
    binding_rows = {r["Nnb20keZ"]: r for r in map(json.loads,
        (ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())}
    rule_text = (ROOT/"source/server/event_encounters.json").read_text(encoding="utf8")
    authored = [s for s in source_value["scenes"] if "native" in s
                and '"'+s["mission_id"]+'":' not in rule_text
                and all(script_binding(p)[0] in binding_rows
                        and (ROOT/"data/overlay"/event_relative(p)).is_file() for p in scene_parts(s))]
    authored_parts = [part for scene in authored for part in scene_parts(scene)]
    if any(s["native"].get("additional_event_parts") or s["native"].get("common_resource_ids") for s in authored):
        replacements.update({
            "native/mst/Ver116_En90A5BC.dat": ROOT/"data/overlay/mst/Ver116_En90A5BC.dat",
            "static/mst_decoded/F_MAP_EXT_RESOURCE_MST.ndjson": ROOT/"data/mst_decoded/F_MAP_EXT_RESOURCE_MST.ndjson"})
    for scene in authored_parts:
        _, file_id, version = script_binding(scene)
        name = "native/"+event_relative(scene)
        replacements[name] = ROOT/"data/overlay"/name.removeprefix("native/")
        if "existing_map" not in scene["native"]:
            name = "native/"+map_relative(scene, source_value)
            replacements[name] = ROOT/"data/overlay"/name.removeprefix("native/")
    for name, path in replacements.items():
        info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        entries[name] = (info, path.read_bytes())
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as new:
        for name, (info, body) in entries.items():
            new.writestr(info, body)
    raw = output.getvalue()
    pack_path.write_bytes(raw)
    expected.update(size=len(raw), unpackedSize=sum(len(body) for info, body in entries.values()),
                    sha256=hashlib.sha256(raw).hexdigest())
    sys.path.insert(0, str(ROOT/"tools/release"))
    from scan_release import Install
    installed = Install(manifest)
    try:
        manifest.update(files=len(installed.files), installedBytes=sum(v[2] for v in installed.files.values()),
                        downloadBytes=sum(p["size"] for p in manifest["packs"]))
    finally:
        for archive in installed.zips.values():
            archive.close()
    encoded = (json.dumps(manifest, indent=2)+"\n").encode("utf8")
    manifest_path.write_bytes(encoded)
    (stage/"update/latest.json").write_bytes(encoded)
    receipt.update(manifest_sha256=hashlib.sha256(encoded).hexdigest(), pack=expected,
                   members={name: hashlib.sha256(body).hexdigest() for name, (info, body) in entries.items()})
    receipt["provenance"][game_name]["sha256"] = hashlib.sha256((ROOT/"source/server/event_encounters.json").read_bytes()).hexdigest()
    receipt["provenance"][game_name]["scene_7500101"] = "Remove only the temporary skip for the recorded native recreation. Other scene repairs and skips retained."
    for scene in authored:
        receipt["provenance"][game_name]["scene_"+scene["mission_id"]] = "Remove only this authored scene's temporary skip. Remaining unfinished scene skips retained."
    for name, path in replacements.items():
        consumers = [s for s in authored_parts if name == "native/"+event_relative(s)
                     or ("existing_map" not in s["native"] and name == "native/"+map_relative(s, source_value))]
        if name in ("native/mst/Ver116_En90A5BC.dat", "static/mst_decoded/F_MAP_EXT_RESOURCE_MST.ndjson"):
            consumers = [s for s in authored if s["native"].get("additional_event_parts")
                         or any(p["native"].get("common_resource_ids") for p in scene_parts(s))]
        consumers = consumers or authored
        receipt["provenance"][name] = {"source": path.relative_to(ROOT).as_posix(),
                                       "scenes": [s["mission_id"] for s in consumers],
                                       "source_windows": [{"mission": s["mission_id"],
                                           "recording": s["source"]["recording"],
                                           "seconds": s["source"]["window_seconds"]} for s in consumers]}
    (stage/"stage-receipt.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf8")
    replay_rules = ROOT/"custom-engine/build/replay/rules/event_encounters.json"
    replay_rules.write_bytes((ROOT/"source/server/event_encounters.json").read_bytes())
    from plan_story_scenes import source_lock
    with source_lock():
        # Frame scans may have committed while the cumulative pack was written.
        # Reload here and update only staging metadata in this short lock.
        source_value = json.loads(SOURCE.read_text(encoding="utf8"))
        staged_ids = {s["mission_id"] for s in authored}
        staged = [s for s in source_value["scenes"] if s["mission_id"] in staged_ids]
        rows = {r["Nnb20keZ"]: r for r in map(json.loads, (ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())}
        evidence = source_value["resource_evidence"]
        for scene in staged:
            if scene["mission_id"] != "7500101":
                scene["status"] = f"Native room, original actors, {len(scene['dialogue'])} English dialogue pages and script compiled, bound and staged in local Beta r55. Headless and Android playback remain pending."
                scene["authoring_progress"]["runtime"] = "Compiled, bound and staged in local r55; no headless or Android pass yet."
            for part in scene_parts(scene):
                resource, file_id, version = script_binding(part)
                path = "native/"+event_relative(part)
                evidence[resource].update(catalog_row=rows[resource], packaged_paths=[path],
                    package_owners={path: "content-r55"},
                    availability="Recorded native recreation staged. Final cumulative headless and phone playback not yet verified.")
        staged_parts = [part for scene in staged for part in scene_parts(scene)]
        for map_id in {map_binding(s, source_value)[0] for s in staged_parts if "existing_map" not in s["native"]}:
            consumers = [s for s in staged_parts if "existing_map" not in s["native"]
                         and map_binding(s, source_value)[0] == map_id]
            room_ids = sorted(s["native"].get("room_id", 0) for s in consumers)
            path = "native/"+map_relative(consumers[0], source_value)
            extension = consumers[0]["native"].get("existing_map_extension")
            availability = (f"Original map retained with additional authored rooms {room_ids}."
                            if extension else
                            f"Recreated shared map contains authored rooms {room_ids}. Original resource remains missing.")
            evidence[map_id].update(catalog_row=rows[map_id], packaged_paths=[path],
                package_owners={path: "content-r55"},
                availability=availability)
        source_value["runtime_status"] = f"All 299 scene plans are written. {len(staged)} scenes have native resources in local Beta r55; {299-len(staged)} temporary skips remain. Trembling Seal's earlier normal dialogue and completion phone pass does not verify the final cumulative candidate. Headless testing of the completed set and its later phone test remain pending."
        save_source(source_value)
    print(json.dumps({"revision": 55, "manifest_sha256": receipt["manifest_sha256"],
                      "pack": expected, "members": len(entries)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("analyse", "geometry", "author", "compile", "bind", "stage"))
    parser.add_argument("--mission", default="7500101", choices=tuple(s["mission_id"] for s in json.loads(SOURCE.read_text(encoding="utf8"))["scenes"]))
    args = parser.parse_args()
    if args.action == "analyse":
        analyse(args.mission)
    elif args.action == "geometry":
        geometry(args.mission)
    elif args.action == "author":
        native_scene(args.mission)
    elif args.action == "compile":
        compile_scene(args.mission)
    elif args.action == "bind":
        bind_scene(args.mission)
    elif args.action == "stage":
        stage_scene()


if __name__ == "__main__":
    main()
