"""Individually authored native scenes from the three assigned recordings.

Scene ownership stays in the canonical season2-story-scenes.json. Compilation,
shared map binding and cumulative staging belong to recreate_story_scenes.
"""
from pathlib import Path
import hashlib
import io
import json
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
VIDEOS = {"KHX_fQmiFW4", "rleruhFvrEE", "hoGuJY9k3Xg", "N4cHnG0Cn0g"}
SCENE_FILES = {'8120101': ('398120101', '812010101', 5), '8120107': ('398120102', '812010102', 5), '8120201': ('398120201', '812020101', 5), '8120206': ('398120202', '812020102', 7), '8120208': ('398120203', '812020103', 4), '8120301': ('398120301', '812030101', 5), '8120306': ('398120302', '812030102', 6), '8120308': ('398120303', '812030103', 5), '8120401': ('398120401', '812040101', 5), '8120407': ('398120402', '812040102', 6), '8120501': ('398120501', '812050101', 5), '8120504': ('398120502', '812050102', 5), '8120508': ('398120503', '812050103', 5), '8120601': ('398120601', '812060101', 5), '8120603': ('398120602', '812060102', 5), '8120605': ('398120603', '812060103', 6), '8120607': ('398120604', '812060104', 5), '8120701': ('398120701', '812070101', 6), '8120705': ('398120702', '812070102', 5), '8120707': ('398120703', '812070103', 6), '8120801': ('398120801', '812080101', 5), '8120809': ('398120802', '812080102', 5), '8170101': ('398170101', '817010101', 6), '8170107': ('398170102', '817010102', 6), '8170201': ('398170201', '817020101', 7), '8170206': ('398170202', '817020102', 6), '8170208': ('398170203', '817020103', 5), '8170301': ('398170301', '817030101', 7), '8170306': ('398170302', '817030102', 6), '8170308': ('398170303', '817030103', 7), '8170401': ('398170401', '817040101', 6), '8170407': ('398170402', '817040102', 5), '8170506': ('398170501', '817050101', 7), '8170508': ('398170502', '817050102', 6), '8170601': ('398170601', '817060101', 6), '8170607': ('398170602', '817060102', 6), '8170701': ('398170701', '817070101', 6), '8170705': ('398170702', '817070102', 6), '8170707': ('398170703', '817070103', 7), '8170801': ('398170801', '817080101', 6), '8170807': ('398170802', '817080102', 6), '8230101': ('398230101', '823010101', 7), '8230106': ('398230102', '823010102', 7), '8230108': ('398230103', '823010103', 7), '8230201': ('398230201', '823020101', 7), '8230207': ('398230202', '823020102', 7), '8230301': ('398230301', '823030101', 8), '8230306': ('398230302', '823030102', 7), '8230308': ('398230303', '823030103', 7), '8230401': ('398230401', '823040101', 8), '8230405': ('398230402', '823040102', 8), '8230501': ('398230501', '823050101', 7), '8230507': ('398230502', '823050102', 8), '8230601': ('398230601', '823060101', 7), '8230607': ('398230602', '823060102', 7), '8230701': ('398230701', '823070101', 7), '8230703': ('398230702', '823070102', 8), '8230707': ('398230703', '823070103', 7), '8230801': ('398230801', '823080101', 8), '8230806': ('398230802', '823080102', 7)}


# Daybreak filename stems are reconstructed using the established native event
# convention because every catalog filename is absent. Master IDs and exact
# versions come from effective Exvius tables, not inferred archive IDs.
SCENE_FILES.update({
    "8780101": ("398780101", "878010101", 2),
    "8780107": ("398780102", "878010102", 2),
    "8780201": ("398780201", "878020101", 2),
    "8780207": ("398780202", "878020102", 3),
    "8780301": ("398780301", "878030101", 2),
    "8780305": ("398780302", "878030102", 2),
    "8780307": ("398780303", "878030103", 2),
    "8780401": ("398780401", "878040101", 2),
    "8780407": ("398780402", "878040102", 2),
    "8780501": ("398780501", "878050101", 2),
    "8780507": ("398780502", "878050102", 2),
    "8780601": ("398780601", "878060101", 2),
    "8780607": ("398780602", "878060102", 2),
    "8780701": ("398780701", "878070101", 2),
    "8780707": ("398780702", "878070102", 2),
    "8780805": ("398780801", "878080101", 2),
    "8780807": ("398780802", "878080102", 2),
})

_PCM_BANKS = {}


def match_recorded_music(mission, seconds, extra_resource_ids=()):
    """Use the established silent original HCA/PCM matching path, never playback."""
    import recreate_story_scenes as r
    import numpy as np
    import cv2
    from cricodecs import acb, hca
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    resources = {row["Nnb20keZ"]: row for row in map(json.loads,
        (ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())}
    banks = {}
    for ident in dict.fromkeys([*scene["resource_plan"]["audio"], *extra_resource_ids]):
        filename = resources[ident]["pJ56sAEo"]
        path = ROOT/"data/memorial/external/files/assetpacks/on_demand_asset5/199/199/assets"/filename
        if filename not in _PCM_BANKS:
            bank = acb.load(str(path))
            wav = hca.load(bank.waveform_bytes(0)).decode()
            result = subprocess.run([r.FFMPEG, "-v", "error", "-i", "pipe:0", "-ar", "8000", "-ac", "1", "-f", "f32le", "pipe:1"],
                                    input=wav, capture_output=True, check=True)
            pcm = np.frombuffer(result.stdout, dtype="<f4").copy()
            _PCM_BANKS[filename] = (pcm, hashlib.sha256(path.read_bytes()).hexdigest())
        banks[ident] = (filename, *_PCM_BANKS[filename])
    video = r.recording(scene["source"]["recording"])
    observations = []
    for second in seconds:
        result = subprocess.run([r.FFMPEG, "-v", "error", "-ss", str(second), "-i", str(video), "-vn", "-t", "5", "-ar", "8000", "-ac", "1", "-f", "f32le", "pipe:1"],
                                capture_output=True, check=True)
        query = np.frombuffer(result.stdout, dtype="<f4").copy()
        row = {"source_seconds": second, "source_pcm_rms": float(np.sqrt(np.mean(query**2)))}
        if len(query) < 8000 or float(query.std()) < 1e-7:
            row["rejected"] = "Constant/silent window cannot establish a cue. Degenerate correlation1is invalid."
        else:
            scores = {}
            for ident, (filename, pcm, sha) in banks.items():
                correlation = cv2.matchTemplate(pcm.reshape(1, -1), query.reshape(1, -1), cv2.TM_CCOEFF_NORMED)
                _, score, _, where = cv2.minMaxLoc(correlation)
                scores[ident] = {"filename": filename, "correlation": score,
                    "bank_seconds": where[0]/8000, "sha256": sha}
            row["scores"] = scores
        observations.append(row)
    evidence = {"source": f'{scene["source"]["recording"]}:{scene["source"]["window_seconds"]}',
        "method": "Established silent in-memory HCA/PCM comparison at8kHz. Original working banks read unchanged. No playback, audio emission, system-volume change or bank replacement.",
        "observations": observations}
    (ROOT/f"build/release/beta/r55/scene-{mission}-music-source.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")


def measure_source_cameras(mission, reference_seconds, seconds, mask_rectangles=()):
    """Retain static-feature evidence without making actor or failed-fit guesses."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    path = r.recording("KHX_fQmiFW4")
    reference = r.frame(path, reference_seconds)
    mask = np.zeros(reference.shape[:2], np.uint8)
    mask[62:438] = 255
    for x0, y0, x1, y1 in mask_rectangles:
        mask[y0:y1, x0:x1] = 0
    sift = cv2.SIFT_create(nfeatures=7000, contrastThreshold=.008)
    rk, rd = sift.detectAndCompute(cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY), mask)
    observations = []
    for second in seconds:
        im = r.frame(path, second)
        keys, desc = sift.detectAndCompute(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), mask)
        matches = [] if desc is None else [a for a, b in cv2.BFMatcher().knnMatch(desc, rd, k=2) if a.distance < .7*b.distance]
        if len(matches) < 3:
            observations.append({"seconds": second, "unresolved": "Insufficient actual static matches", "matches": len(matches)})
            continue
        src = np.float32([keys[m.queryIdx].pt for m in matches])
        dst = np.float32([rk[m.trainIdx].pt for m in matches])
        affine, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=1)
        observations.append({"seconds": second, "affine": None if affine is None else affine.tolist(),
            "inliers": 0 if inliers is None else int(inliers.sum())})
    evidence = {"source": "KHX_fQmiFW4", "reference_seconds": reference_seconds,
        "method": "Actual original static scenery SIFT registration, UI and listed animated/person regions masked. Failed/low-inlier fits remain unresolved, not replacement coordinates. No generated artwork used as geometry oracle.",
        "masked_rectangles_source": list(mask_rectangles), "observations": observations}
    (ROOT/f"build/release/beta/r55/scene-{mission}-static-camera-source.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")


def measure_blessed_determination():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120701")
    path = r.recording("KHX_fQmiFW4")
    observations = []
    for index, line in enumerate(scene["dialogue"]):
        second = line["evidence_seconds"]
        area = "facility" if index < 18 else "private spotlight" if index < 21 else "lower salon"
        origin = 0 if index < 18 else 900 if index < 21 else 1800
        cast = [("Sieghard", "100010100")]
        if index < 18:
            cast.append(("Fina", "100000310"))
        elif index >= 21:
            cast += [("Theobald", "100016300"), ("Dietlinde", "100016400")]
        image = r.frame(path, second)
        actors = []
        for name, npc in cast:
            try:
                _, fit = r.recorded_npc_bounds(image, npc, [[640/410, 0, 0], [640/410, 0, 0]], world_height=438)
            except ValueError as error:
                actors.append({"name": name, "unresolved_template": str(error)})
                continue
            fit.update(name=name, direction=fit["pose"]//4,
                native_xy=[round(fit["video_xy"][0]*640/410)+origin, round(fit["video_xy"][1]*640/410)])
            actors.append(fit)
        observations.append({"index": index, "seconds": second, "area": area,
            "authored_area_origin_native": [origin, 0], "camera": [320+origin, 568], "actors": actors})
    report = {"source": "KHX_fQmiFW4", "method": "Actual original whole NPC frame fits per separately confirmed source location. Three local areas are authored side by side in one native room; origins are explicit packaging geometry, not a claim that source camera pans between unrelated rooms. Real inter-location black fades retained. Failed/absent/held-pose fits require independent source interpretation.", "observations": observations}
    (ROOT/"build/release/beta/r55/scene-8120701-actor-area-source.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")


def register_parlor_night_wash():
    """Own the complete generated dark veil, excluding its white background."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    from PIL import Image
    from plan_story_scenes import source_lock
    path = ROOT/"data/events/art/8120707-parlor-night-wash-corrected.png"
    report_path = ROOT/"build/release/beta/r55/scene-8120707-night-wash-correction-generation.json"
    report = json.loads(report_path.read_text(encoding="utf8"))
    native = ROOT/Path(report["native"]["path"])
    original = Image.open(native).convert("RGBA")
    # Whole-image normalization aligns the complete generated openings to the
    # actual source pane bottom278. No part or source row is separately cut.
    logical_size = [640, 784]
    original.resize(tuple(logical_size), Image.Resampling.LANCZOS).save(path)
    rgba = np.array(Image.open(path).convert("RGBA"))
    qualified = (rgba[:, :, :3].max(2) < 80) & (rgba[:, :, 3] > 16)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(qualified.astype(np.uint8))
    ident = max(range(1, len(stats)), key=lambda i: stats[i, 4])
    ink = np.median(rgba[labels == ident, :3], axis=0)
    im = r.frame(r.recording("KHX_fQmiFW4"), 5299.75)
    fits = []
    for npc, pose, x, y in [("100010100", 4, 167, 331), ("100016300", 0, 149, 180), ("100016400", 0, 186, 180)]:
        sheet = r.native_npc_sheet(npc)
        cell = sheet[pose//4*58:(pose//4+1)*58, pose%4*58:(pose%4+1)*58]
        target = cv2.resize(cell, None, fx=1.86/(640/410), fy=1.86/(640/410))
        mask = (target[:, :, 3] > 230) & (target[:, :, :3].min(2) > 30)
        color = target[:, :, :3][mask].astype(float)
        observed = im[y:y+target.shape[0], x:x+target.shape[1], :3][mask].astype(float)
        delta = color-ink
        alpha = float(np.sum(delta*(color-observed))/np.sum(delta*delta))
        fits.append({"npc_id": npc, "pose": pose, "video_xy": [x, y], "fitted_black_alpha": alpha})
    opacity = int(round(float(np.median([f["fitted_black_alpha"] for f in fits]))*255))
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "alpha_threshold": 16, "ownership_rgb_max": 80, "ownership_alpha": opacity,
        "frame_count": 1, "frame_component_groups": [[ident]], "components": {str(ident): stats[ident].tolist()},
        "frame_size": [656, 800], "content_size": logical_size, "normalization": "uniform", "bottom_padding": 8,
        "frame_ticks": 1, "loop": False,
        "ownership": "One complete connected dark-ink veil silhouette with three real interior white-background openings excluded by exact maxRGB<80qualification. No row/column/grid/cell/gap partition; all source pixels/offsets preserved. Tiny detached generated residue stays unowned.",
        "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
            "recording": "KHX_fQmiFW4:5299.75", "generation_report": report_path.relative_to(ROOT).as_posix(),
            "normalization_report": "build/release/beta/r55/scene-8120707-night-wash-ownership-source.json",
            "limitations": "Native generation twice failed direct transparency. Corrective complete dark ink is unambiguously separable from its white background, with source-fitted constant alpha applied only to that whole qualified object. Window shape/edge differences remain. Whole image normalized to align pane bottom278, covering the complete recorded684pxupper view plus100pxmargin; the unrecorded lower corridor is not claimed as source-matched night lighting."}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(b).hexdigest() for b in frames]
    evidence = {"source": "KHX_fQmiFW4:5299.75", "original_native": report["native"],
        "whole_image_normalization": {"dimensions": logical_size, "scale_x": 640/original.width, "scale_y": 784/original.height,
            "reason": "Generated three openings end at native472/1331height, actual source window pane bottom178*640/410approximately278. Entire layer uniformly maps its X and Y axes, no local cuts or separate lower-region operation."},
        "qualification": {"ownership_rgb_max": 80, "alpha_threshold": 16, "selected_component": ident, "stats": stats[ident].tolist(), "ink_rgb_median": ink.tolist()},
        "original_actor_fits": fits, "ownership_alpha": opacity,
        "native_frame": {"dimensions": [656, 800], "placement": [-8, -8], "sha256": asset["native_frame_sha256"][0]},
        "method": "Actual source-fitted opacity over unchanged original NPC pixels. Complete whole-object ink/background ownership, not artwork row/cell cutting or new pixel drawing. Raw native generation remains byte-identical at recorded path. No runtime test."}
    (ROOT/"build/release/beta/r55/scene-8120707-night-wash-ownership-source.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120707")
        scene.setdefault("animation_assets", {})["night_wash"] = asset
        r.save_source(value)


def fit_whole_original_uv(image, npc_id, frame_dimensions=(58, 58), native_scale=1.86,
                          roi=None, uv_candidates=None):
    """Inspect native UV frames in place; never export or partition the sheet."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    sheet = r.native_npc_sheet(npc_id)
    width, height = frame_dimensions
    x0, y0, x1, y1 = roi or (0, 0, image.shape[1], min(438, image.shape[0]))
    region = image[y0:y1, x0:x1]
    candidates = uv_candidates or [(x, y) for y in range(0, sheet.shape[0]-height+1, height)
                                   for x in range(0, sheet.shape[1]-width+1, width)]
    found = []
    for u, v in candidates:
        target = cv2.resize(sheet[v:v+height, u:u+width], None,
            fx=native_scale/(640/410), fy=native_scale/(640/410))
        mask = (target[:, :, 3] > 230).astype(np.uint8)
        if mask.sum() < 30 or target.shape[0] > region.shape[0] or target.shape[1] > region.shape[1]:
            continue
        scores = cv2.matchTemplate(region, target[:, :, :3], cv2.TM_CCOEFF_NORMED, mask=mask)
        scores = np.nan_to_num(scores, nan=-1, posinf=-1, neginf=-1)
        _, score, _, point = cv2.minMaxLoc(scores)
        x, y = point
        observed = region[y:y+target.shape[0], x:x+target.shape[1]]
        error = float(np.abs(observed.astype(float)-target[:, :, :3])[mask > 0].mean())
        found.append({"npc_id": npc_id, "uv_pixels": [u, v], "frame_dimensions": list(frame_dimensions),
            "native_scale": native_scale, "video_xy": [x+x0, y+y0], "normalized_correlation": score,
            "rgb_error": error})
    if not found:
        raise ValueError(f"No complete original frame fits bounded source region for{npc_id}")
    return sorted(found, key=lambda f: (-round(f["normalized_correlation"], 5), f["rgb_error"], f["uv_pixels"][1], f["uv_pixels"][0]))[0]


def fit_ui_occluded_original(image, npc_id, *, frame_size=58, columns=4,
                             x_range=(120, 250), y_range=(300, 416), map_bottom=438):
    """Fit complete native UV coordinates while excluding screenshot UI pixels."""
    import cv2
    import numpy as np
    import recreate_story_scenes as r
    sheet = r.native_npc_sheet(npc_id)
    found = []
    for row in range(4):
        for phase in range(columns):
            u, v = phase*frame_size, row*frame_size
            original = sheet[v:v+frame_size, u:u+frame_size]
            target = cv2.resize(original, None, fx=1.86/(640/410), fy=1.86/(640/410))
            opaque = target[:, :, 3] > 230
            for y in range(*y_range):
                height = min(target.shape[0], map_bottom-y)
                if height < target.shape[0]*.35:
                    continue
                mask = opaque[:height].astype(np.uint8)
                if mask.sum() < 70:
                    continue
                observed = image[y:y+height, x_range[0]:min(image.shape[1], x_range[1]+target.shape[1])]
                scores = cv2.matchTemplate(observed, target[:height, :, :3], cv2.TM_CCOEFF_NORMED, mask=mask)
                scores = np.nan_to_num(scores, nan=-1, posinf=-1, neginf=-1)
                _, score, _, point = cv2.minMaxLoc(scores)
                x = point[0]
                error = float(np.abs(observed[:, x:x+target.shape[1]].astype(float)-target[:height, :, :3])[mask > 0].mean())
                found.append({"npc_id": npc_id, "uv_pixels": [u, v], "frame_size": frame_size,
                    "video_xy": [x+x_range[0], y], "visible_map_rows": height,
                    "visible_opaque_pixels": int(mask.sum()), "normalized_correlation": score, "rgb_error": error})
    if not found:
        raise ValueError("No source-visible original UV pixels outside the native dialogue overlay")
    return sorted(found, key=lambda f: (-f["normalized_correlation"], f["rgb_error"]))[0]


def measure_armor_choreography():
    import recreate_story_scenes as r
    path = r.recording("KHX_fQmiFW4")
    observations = []
    requests = [(5481.625, ["100010100"]), (5547.25, ["100004200"]), (5552.875, ["100001800"])]
    group = ["100000800", "100001600", "100001700", "100001800", "100002000", "100004200", "100004300"]
    requests += [(5559.625, group), (5572.625, group)]
    requests += [(t, ["100001900"]) for t in [5500, 5509, 5513, 5517, 5522, 5534.875, 5547.25, 5572.625]]
    for second, npcs in requests:
        image = r.frame(path, second)
        actors = []
        offset_y = 117 if 5499 <= second <= 5513 else 0
        for npc in npcs:
            size = (58, 58) if npc == "100010100" else (116, 116) if npc == "100001800" else (58, 116)
            fit = fit_whole_original_uv(image, npc, size)
            if fit["normalized_correlation"] >= .65:
                fit["native_xy"] = [round(fit["video_xy"][0]*640/410), round(fit["video_xy"][1]*640/410)+offset_y]
            else:
                fit["rejected"] = "Low actual original UV correlation, no authoritative position inferred."
            actors.append(fit)
        observations.append({"seconds": second, "camera_offset_native": [0, offset_y], "actors": actors})
    (ROOT/"build/release/beta/r55/scene-8120801-armor-choreography-source.json").write_text(json.dumps({
        "source": "KHX_fQmiFW4", "method": "Specific complete original native PNGs inspected by source-fitted UVs; no exported original frame, no row/grid separation. Actual independent static background registration supplies117native cameraYoffset during armor inspection.",
        "observations": observations}, indent=2)+"\n", encoding="utf8")


def measure_beautiful_end():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120809")
    path = r.recording("KHX_fQmiFW4")
    observations = []
    for line in scene["dialogue"]:
        second = line["evidence_seconds"]
        gallery = second < 6220
        cast = [("Sieghard", "100001900", (58, 116)), ("Fina", "100000310", (58, 58))] if gallery else [
            (name, CAST[name], (116, 116) if name == "Ignacio" else (58, 58)) for name in
            ("Sieghard", "Ignacio", "Raegen", "Cid", "Citra", "Folka")]
        image = r.frame(path, second)
        offset_x = 113 if second == 6039.625 else 0
        offset_y = 119 if second >= 6285 else 0
        actors = []
        for name, npc, size in cast:
            fit = fit_whole_original_uv(image, npc, size)
            fit["name"] = name
            if fit["normalized_correlation"] >= .65:
                fit["native_xy"] = [round(fit["video_xy"][0]*640/410)+offset_x, round(fit["video_xy"][1]*640/410)+offset_y]
            else:
                fit["rejected"] = "Absent, clipped, held or low-correlation source figure; no authoritative position inferred."
            actors.append(fit)
        observations.append({"seconds": second, "area": "gallery" if gallery else "camp",
            "camera_offset_native": [offset_x, offset_y], "actors": actors})
    (ROOT/"build/release/beta/r55/scene-8120809-original-actor-source.json").write_text(json.dumps({
        "source": "KHX_fQmiFW4", "method": "Individually reviewed complete original native PNG UV/source frame fits. Gallery113Xandcamp119Yare independently established static architecture translations. Native positions include those offsets, no source rows/frames exported or split. Failed fits retained/rejected.",
        "observations": observations}, indent=2)+"\n", encoding="utf8")


def scene_profile(mission):
    if mission == "8120101":
        return {"frames": [75.01, 157.925, 266.075, 348.99],
                "canvas_cells": [28, 24], "reference_seconds": 75.01,
                "dialogue_top": 440, "terrain_sources": []}
    if mission == "8120107":
        return {"frames": [702.73, 748.212, 807.538, 853.02],
                "canvas_cells": [12, 24], "reference_seconds": 702.73,
                "dialogue_top": 440, "terrain_sources": []}
    if mission == "8120201":
        return {"frames": [958.345, 989.194, 1029.431, 1060.28],
                "canvas_cells": [12, 24], "reference_seconds": 958.345,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8120206":
        return {"frames": [1348.93, 1397.431, 1440.875, 1528.125],
                "canvas_cells": [31, 27], "reference_seconds": 1348.93,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120208":
        return {"frames": [1579.75, 1593.406, 1611.219, 1624.875],
                "canvas_cells": [31, 25], "reference_seconds": 1579.75,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120301":
        return {"frames": [1701.99, 1738.388, 1785.862, 1822.26],
                "canvas_cells": [13, 24], "reference_seconds": 1701.99,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120306":
        return {"frames": [2124.72, 2143.35, 2167.65, 2186.28],
                "canvas_cells": [12, 24], "reference_seconds": 2124.72,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120308":
        return {"frames": [2275.42, 2325.819, 2391.556, 2441.955],
                "canvas_cells": [12, 24], "reference_seconds": 2275.42,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120401":
        return {"frames": [2529.06, 2535.644, 2544.231, 2550.815],
                "canvas_cells": [12, 24], "reference_seconds": 2529.06,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120407":
        return {"frames": [2869.1, 2907, 2911.75, 2919, 2952.906, 2989.275],
                "canvas_cells": [12, 29], "reference_seconds": 2869.1,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120501":
        return {"frames": [3089.375, 3102.375, 3116.5, 3189.125],
                "canvas_cells": [12, 24], "reference_seconds": 3089.375,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120504":
        return {"frames": [3338.25, 3350.875, 3370.375, 3441.875],
                "canvas_cells": [12, 24], "reference_seconds": 3338.25,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120508":
        return {"frames": [3713.625, 3741, 3750.625, 3780.375],
                "canvas_cells": [13, 24], "reference_seconds": 3713.625,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120601":
        return {"frames": [3854.415, 3864.794, 3878.331, 3888.71],
                "canvas_cells": [12, 24], "reference_seconds": 3854.415,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120603":
        return {"frames": [3941.525, 3959.062, 3981.938, 3999.475],
                "canvas_cells": [12, 24], "reference_seconds": 3941.525,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120605":
        return {"frames": [4091.415, 4106.106, 4125.269, 4139.96],
                "canvas_cells": [12, 24], "reference_seconds": 4091.415,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120607":
        return {"frames": [4255.29, 4303.044, 4365.331, 4413.085],
                "canvas_cells": [12, 24], "reference_seconds": 4255.29,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120701":
        return {"frames": [4515.875, 4614.375, 4680.5, 4713.875, 4775.625],
                "canvas_cells": [43, 24], "reference_seconds": 4515.875,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120705":
        return {"frames": [4971.875, 4992.125, 5046.625, 5085.875],
                "canvas_cells": [12, 30], "reference_seconds": 4992.125,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120707":
        return {"frames": [5299.75, 5321.5, 5350.625, 5373.625],
                "canvas_cells": [12, 24], "reference_seconds": 5299.75,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120801":
        return {"frames": [5481.625, 5503, 5547.25, 5572.625],
                "canvas_cells": [12, 24], "reference_seconds": 5481.625,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8120809":
        return {"frames": [6039.625, 6145.75, 6234.25, 6343.625],
                "canvas_cells": [29, 24], "reference_seconds": 6048.25,
                "dialogue_top": 438, "terrain_sources": []}
    if mission == "8170101":
        return {"frames": [11.49, 30.637, 55.613, 74.76],
                "canvas_cells": [12, 30], "reference_seconds": 11.49,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170107":
        return {"frames": [183.63, 222.213, 243, 311.12],
                "canvas_cells": [18, 30], "reference_seconds": 183.63,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170201":
        return {"frames": [348.415, 378.919, 426, 455.375],
                "canvas_cells": [36, 30], "reference_seconds": 348.415,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170206":
        return {"frames": [502.225, 514.156, 529.719, 541.65],
                "canvas_cells": [12, 24], "reference_seconds": 502.225,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170208":
        return {"frames": [561, 605.925, 635, 694.5],
                "canvas_cells": [29, 24], "reference_seconds": 561,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170301":
        return {"frames": [729.17, 756.569, 792.306, 819.705],
                "canvas_cells": [12, 24], "reference_seconds": 729.17,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170306":
        return {"frames": [921.25, 931, 939, 951],
                "canvas_cells": [12, 27], "reference_seconds": 921.25,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170308":
        return {"frames": [989.25, 1018.5, 1089.25, 1144.125],
                "canvas_cells": [32, 28], "reference_seconds": 989.25,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170401":
        return {"frames": [1147.75, 1164.125, 1179.625, 1188.875],
                "canvas_cells": [15, 24], "reference_seconds": 1147.75,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170407":
        return {"frames": [1244.875, 1275.875, 1289.5, 1314.125],
                "canvas_cells": [12, 25], "reference_seconds": 1244.875,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170506":
        return {"frames": [1431.75, 1464.25, 1502.125, 1539.375],
                "canvas_cells": [12, 24], "reference_seconds": 1431.75,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170508":
        return {"frames": [1557.25, 1574.125, 1636.25, 1659.5],
                "canvas_cells": [12, 24], "reference_seconds": 1557.25,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170601":
        return {"frames": [1675.125, 1687.375, 1700.125, 1742.375],
                "canvas_cells": [30, 32], "reference_seconds": 1675.125,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170607":
        return {"frames": [1795.5, 1811.75, 1832.125, 1863.5],
                "canvas_cells": [12, 24], "reference_seconds": 1795.5,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170701":
        return {"frames": [1875, 1898.5, 1906.625, 1988.25],
                "canvas_cells": [12, 24], "reference_seconds": 1875,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170705":
        return {"frames": [2016.88, 2036.38, 2057.88, 2080.63],
                "canvas_cells": [12, 24], "reference_seconds": 2016.88,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170707":
        return {"frames": [2090.125, 2145, 2182.75, 2207.375],
                "canvas_cells": [32, 24], "reference_seconds": 2090.125,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170801":
        return {"frames": [2260.375, 2339, 2345.5, 2474.125, 2500.25],
                "canvas_cells": [32, 30], "reference_seconds": 2260.375,
                "dialogue_top": 442, "terrain_sources": []}
    if mission == "8170807":
        return {"frames": [2549.875, 2556.625, 2573.25, 2654.625, 2735],
                "canvas_cells": [16, 31], "reference_seconds": 2549.875,
                "dialogue_top": 442, "terrain_sources": []}
    if mission in {"8230101", "8230106", "8230108", "8230201"}:
        reference, rows, frames = {
            "8230101": (26.625, 31, [12.625, 26.625, 74.25, 102.625]),
            "8230106": (183.55, 24, [180, 184.5, 192, 203.094]),
            "8230108": (259.625, 31, [259.625, 308.375, 341.125, 365.75]),
            "8230201": (392.5, 28, [392.5, 428.5, 442.125, 449])}[mission]
        return {"frames": frames, "canvas_cells": [17, rows], "reference_seconds": reference,
                "dialogue_top": 450, "terrain_sources": []}
    return None


def native_scene(value, mission):
    if mission == "8120101":
        native_beautiful_clan(value)
        return True
    if mission == "8120107":
        native_ingenius_viewpoint(value)
        return True
    if mission == "8120201":
        native_incident(value)
        return True
    if mission == "8120206":
        native_magnificent_resolution(value)
        return True
    if mission == "8120208":
        native_sibling_triumph(value)
        return True
    if mission == "8120301":
        native_dietlinde_proclamation(value)
        return True
    if mission == "8120306":
        native_beautiful_restraint(value)
        return True
    if mission == "8120308":
        native_beautiful_philosophy(value)
        return True
    if mission == "8120401":
        native_novel_complaint(value)
        return True
    if mission == "8120407":
        native_first_defeat(value)
        return True
    if mission == "8120501":
        native_secret_investigation(value)
        return True
    if mission == "8120504":
        native_straightforward_question(value)
        return True
    if mission == "8120508":
        native_investigation_report(value)
        return True
    if mission == "8120601":
        native_sieghards_challenge(value)
        return True
    if mission == "8120603":
        native_redrawing_boundaries(value)
        return True
    if mission == "8120605":
        native_all_out_battle(value)
        return True
    if mission == "8120607":
        native_birth_of_rival(value)
        return True
    if mission == "8120701":
        native_blessed_determination(value)
        return True
    if mission == "8120705":
        native_test_of_resolution(value)
        return True
    if mission == "8120707":
        native_sieghards_departure(value)
        return True
    if mission == "8120801":
        native_armor_of_veritas(value)
        return True
    if mission == "8120809":
        native_beautiful_end(value)
        return True
    if mission == "8170101":
        native_rite_of_prayer(value)
        return True
    if mission == "8170107":
        native_goddess_appears(value)
        return True
    if mission == "8170201":
        native_goddess_or_illusion(value)
        return True
    if mission == "8170206":
        native_lost_but_found(value)
        return True
    if mission == "8170208":
        native_encounter_with_goddess(value)
        return True
    if mission == "8170301":
        native_fathomless_flood(value)
        return True
    if mission == "8170306":
        native_suspicious_shadow(value)
        return True
    if mission == "8170308":
        native_opposing_views(value)
        return True
    if mission == "8170401":
        native_to_rampaging_serpent(value)
        return True
    if mission == "8170407":
        native_question(value)
        return True
    if mission == "8170506":
        native_conversation_with_serpent(value)
        return True
    if mission == "8170508":
        native_calmed_water_god(value)
        return True
    if mission == "8170601":
        native_quiet_days(value)
        return True
    if mission == "8170607":
        native_doubt(value)
        return True
    if mission == "8170701":
        native_to_each_their_own(value)
        return True
    if mission == "8170705":
        native_cold_rejection(value)
        return True
    if mission == "8170707":
        native_star_crossed_parting(value)
        return True
    if mission == "8170801":
        native_passage_of_time(value)
        return True
    if mission == "8170807":
        native_protector_of_aquapolis(value)
        return True
    if mission == "8230101":
        native_usual_request(value)
        return True
    if mission == "8230106":
        native_desired_weapon(value)
        return True
    if mission == "8230108":
        native_blacksmith_pride(value)
        return True
    if mission == "8230201":
        native_invitation_visectrum(value)
        return True
    return False


CAST = {
    "Sieghard": "100010100", "Ignacio": "100010000", "Raegen": "100002300",
    "Cid": "100009800", "Citra": "100005500", "Folka": "100009900",
    "Theobald": "100016300", "Dietlinde": "100016400",
}

VERITAS = {"Veritas of the Dark": "100000800", "Veritas of the Heavens": "100001600",
    "Veritas of the Waters": "100001700", "Veritas of the Flame": "100001800",
    "Veritas of the Earth": "100001900", "Veritas of the Light": "100002000",
    "Veritas of the Bolt": "100004200", "Veritas of the Frost": "100004300"}

LIGHTING_BEHIND_ACTORS = (
    "Source actor pixels retain original brightness while the theatrical wash changes the background. "
    "Background layer1, whole lighting layer2 and original actors layer3 reproduce that relation; foreground confetti stays layer4. "
    "Original Dark Fina matches11.1/24.8normal and12.6/25.9under source green wash; source9Theobald21.2lit/19.6normal "
    "and Dietlinde25.9lit/24.7normal. This corrects earlier above-actor overlay assumption before cumulative QA, not a passing game test.")

GENERATED_CANVAS_BASELINE = (
    "Known original native full runtime window design640x1385(type33), also documented at custom-engine/src/edits/display_geometry.h:169. "
    "Cinema is an overlay, not a smaller map window. Minimum generated canvas is ceil(max(1385,largest absolute authored cameraY+692.5)/58)rows. "
    "Only all-None rows appended, existing source art/actors/cameras/commands unchanged. This is a known design baseline, "
    "not an actual phone measurement or test pass.")


def reference_panels(mission):
    """Render only the assigned scene's retained source evidence for authoring."""
    import recreate_story_scenes as r
    from PIL import Image, ImageDraw
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    if scene["source"]["recording"] not in VIDEOS:
        raise ValueError("This module owns only its three assigned recordings")
    path = r.recording(scene["source"]["recording"])
    seconds = scene["plan"]["dialogue_frame_seconds"]
    # These are inspection contact sheets only, never exported game artwork.
    source = value["sources"][scene["source"]["recording"]]
    recovered = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames")
                 for f in window[field]}
    crops = [recovered[t]["dialogue_region"][0] for t in seconds]
    top = min(crops)
    height = max(160, 720-top)
    dialogue = Image.new("RGB", (410*4, (height+20)*((len(seconds)+3)//4)), "#dddddd")
    world = Image.new("RGB", (205*6, 240*((len(seconds)+5)//6)), "#dddddd")
    labels, stage_labels = ImageDraw.Draw(dialogue), ImageDraw.Draw(world)
    for index, time in enumerate(seconds):
        im = Image.fromarray(r.frame(path, time))
        x, y = index % 4*410, index//4*(height+20)
        dialogue.paste(im.crop((0, top, 410, 720)), (x, y+20))
        labels.text((x+4, y+2), f"{index} {time}", fill="black")
        x, y = index % 6*205, index//6*240
        world.paste(im.crop((0, 0, 410, top)).resize((205, 220)), (x, y+20))
        stage_labels.text((x+4, y+2), f"{index} {time}", fill="black")
    temporary = ROOT/"Temporary/story-scene-planning"
    dialogue.save(temporary/f"{mission}-dialogue.png")
    world.save(temporary/f"{mission}-staging.png")
    for index, time in enumerate(scene["plan"]["reference_frame_seconds"]):
        Image.fromarray(r.frame(path, time)[:top]).save(temporary/f"{mission}-reference-{index}.png")


def prepare_beautiful_clan():
    """Record the41 pages reviewed against the retained source contact sheet."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120101")
        source = value["sources"][scene["source"]["recording"]]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames")
                 for f in window[field]}
        dialogue = []
        aliases = {"Flashy Gentleman": "Theobald", "Dazzling Lady": "Dietlinde",
                   "Theobald & Dietlinde": "Theobald"}
        for index, seconds in enumerate(scene["plan"]["dialogue_frame_seconds"]):
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name = lines[0]
            text = " ".join(lines[1:])
            if index == 24:
                text = "Brother. Sister.<br>Today, I, Sieghard, come of age."
            dialogue.append({"evidence_seconds": seconds,
                "actor_npc_id": CAST[aliases.get(name, name)], "display_name": name,
                "native_teller": name in aliases, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "Visually checked against the complete original English panel in8120101-dialogue.png. Line24 OCR lowercase-l corrected to the visible capital I. Source line wraps joined; original wording and punctuation retained."}})
        scene["dialogue"] = dialogue
        scene["actors"] = [{"name": name, "npc_id": npc, "npc_asset": f"npc{npc}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={npc}",
                           f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{npc}"]}
            for name, npc in CAST.items()]
        scene["authoring_progress"] = {"dialogue": "41 complete English pages visually reviewed.",
            "runtime": "Native actions pending source actor measurements and complete generated effect assets."}
        scene["status"] = "41 original English pages and eight original NPC records authored. Scenery, effects and native actions in progress."
        r.save_source(value)


def prepare_ingenius_viewpoint():
    """Record the20 original panels inspected for this shield scene."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120107")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames")
                 for f in window[field]}
        dialogue = []
        for index, seconds in enumerate(scene["plan"]["dialogue_frame_seconds"]):
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            if index == 16:
                text = "H-how..."
            dialogue.append({"evidence_seconds": seconds, "actor_npc_id": CAST[name],
                "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "Visually checked against the complete original English panel in8120107-dialogue.png. H-hOW OCR corrected to visible H-how. Original chose and missing space after waver. retained from source; no editorial correction."}})
        scene["dialogue"] = dialogue
        scene["actors"] = [{"name": name, "npc_id": CAST[name], "npc_asset": f"npc{CAST[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={CAST[name]}",
                           f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{CAST[name]}"]}
            for name in ("Sieghard", "Theobald", "Dietlinde")]
        scene["authoring_progress"] = {"dialogue": "20 complete English panels visually reviewed.",
            "camera": "No camera displacement:436-583 background feature inliers establish the fixed recording view on all20 pages.",
            "runtime": "Full shield-presentation artwork and source choreography in progress."}
        scene["status"] = "20 original English panels and fixed-camera evidence authored. Complete shield-presentation animation and native actions in progress."
        r.save_source(value)


def prepare_incident():
    """Transcribe the16 complete complaint panels, rejecting a typing fragment."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120201")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames")
                 for f in window[field]}
        dialogue = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            if seconds == 1022.875:
                continue
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "Visually checked against the complete original English panel in8120201-dialogue.png. The zero-duration1022.875typewriter fragment belongs to the following full I shall go page and is not a separate native dialogue page."}}
            if name == "Local Merchant":
                entry["native_teller"] = True
            elif name == "Theobald & Sieghard":
                entry.update(native_teller=True, actor_npc_id=CAST["Theobald"])
            else:
                entry["actor_npc_id"] = CAST[name]
            dialogue.append(entry)
        scene["dialogue"] = dialogue
        scene["actors"] = [{"name": name, "npc_id": CAST[name], "npc_asset": f"npc{CAST[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={CAST[name]}",
                           f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{CAST[name]}"]}
            for name in ("Theobald", "Sieghard")]
        scene["rejected_dialogue_fragments"] = [{"seconds": 1022.875,
            "frame_sha256": pages[1022.875]["frame_sha256"],
            "reason": "Zero-duration source frame. Only the first I is typing below Theobald. Full I shall go text is represented by1030.5; adding the fragment would invent a separate blank/partial page."}]
        scene["authoring_progress"] = {"dialogue": "16complete original panels visually reviewed; one partial typing frame excluded with evidence.",
            "runtime": "Reception scenery ready. Complete generated Merchant walking source undergoing gait correction before native integration."}
        scene["status"] = "16complete English panels and two original nobles authored. Generated whole Merchant walking source and native choreography in progress."
        r.save_source(value)


def prepare_magnificent_resolution():
    """Author complete shop/inquiry panels and the recorded unknown-name reveal."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    path = r.recording("KHX_fQmiFW4")
    full_laugh_sha = hashlib.sha256(r.frame(path, 1420).tobytes()).hexdigest()
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120206")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames")
                 for f in window[field]}
        dialogue = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            if seconds == 1327.375:
                continue
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            sha = page["frame_sha256"]
            if seconds == 1417.625:
                name, text, seconds, sha = "???", "(Pfft... Heh heh...)", 1420, full_laugh_sha
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": sha,
                    "review": "Visually checked against8120206-dialogue.png. Full closing parenthesis and the actual ??? speaker reveal are visible at1420in8120206-laugh-source.png. Original tellers wording retained. The partial This is my typing state is not another page."}}
            if name in CAST:
                entry["actor_npc_id"] = CAST[name]
            else:
                entry["native_teller"] = True
            dialogue.append(entry)
        scene["dialogue"] = dialogue
        scene["actors"] = [{"name": name, "npc_id": CAST[name], "npc_asset": f"npc{CAST[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={CAST[name]}",
                           f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{CAST[name]}"]}
            for name in ("Theobald", "Sieghard")]
        scene["rejected_dialogue_fragments"] = [{"seconds": 1327.375,
            "frame_sha256": pages[1327.375]["frame_sha256"],
            "reason": "This is my s is a typing fragment of the full1332.125shop-introduction page."}]
        scene["authoring_progress"] = {"dialogue": "31complete original English panels visually reviewed, including full ??? laugh and source name reveal.",
            "camera": "Original shop x0/73.1/146.3normalized-pixel camera positions and canal y0/189/75.6positions measured. Whole generation references cover557x438shop and410x627canal.",
            "runtime": "Whole shop/canal backdrop generation and full crowd/suspect action assets in progress. No native source or playback claim yet."}
        scene["status"] = "31complete source dialogue panels and full original camera coverage authored. Whole scene artwork/actions in progress."
        r.save_source(value)


def prepare_sibling_triumph():
    """Transfer the five visually checked complete original panels."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120208")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "All five complete original panels visually checked against8120208-dialogue.png. Actual source includes the Accomplice, whose confession page is preserved."}}
            if name in CAST:
                entry["actor_npc_id"] = CAST[name]
            else:
                entry["native_teller"] = True
            scene["dialogue"].append(entry)
        scene["actors"] = [{"name": name, "npc_id": npc, "npc_asset": f"npc{npc}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={npc}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{npc}"]}
            for name, npc in (("Theobald", CAST["Theobald"]), ("Sieghard", CAST["Sieghard"]), ("Cannon", "100016500"))]
        scene["source_storyboard_correction"] = {
            "source": "KHX_fQmiFW4:1589-1602.625",
            "evidence": "Temporary/story-scene-planning/8120208-escort-source.png",
            "observed": "Original teal-haired pale-hatted Cannon enters from the east, approaches the Culprit, then leaves east with both suspects. The other fifteen extras remain through1599.5. The1600.375-1602.625fade clears them and repositions the merchant and nobles. A complete crowd departure is not shown. Culprit remains upright in the actual source; the draft prone-frame instruction is rejected."}
        scene["authoring_progress"] = {"dialogue": "Five complete original English panels visually checked.",
            "runtime": "Original Cannon arrest escort confirmed; missing complete east exit cycles are being generated before native authoring."}
        scene["status"] = "Five source panels and original arrest-escort identity authored; source-faithful native staging in progress."
        r.save_source(value)


def prepare_dietlinde_proclamation():
    """Author the twenty complete source panels, excluding typing/transitions."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120301")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            if seconds in (1757.875, 1765.25):
                continue
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            if seconds == 1804.5:
                text = "A-apologies, m'lord! If you will excuse me!"
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "Individually visually checked against8120301-dialogue.png. Source m'lord case retained. Da typing state and empty transition excluded. Final combined Dietlinde & Sieghard teller preserved exactly."}}
            if name in CAST:
                entry["actor_npc_id"] = CAST[name]
            else:
                entry["native_teller"] = True
            scene["dialogue"].append(entry)
        scene["actors"] = [{"name": name, "npc_id": npc, "npc_asset": f"npc{npc}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={npc}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{npc}"]}
            for name, npc in (("Dietlinde", CAST["Dietlinde"]), ("Sieghard", CAST["Sieghard"]), ("Cannon", "100016500"))]
        scene["rejected_dialogue_fragments"] = [{"seconds": t, "frame_sha256": pages[t]["frame_sha256"], "reason": reason}
            for t, reason in ((1757.875, "Da is a typing fragment of the full1764.125Dangerous page."),
                (1765.25, "Empty standard dialogue transition, no source utterance."))]
        scene["source_storyboard_correction"] = {"source": "KHX_fQmiFW4:1798.75-1815.125",
            "observed": "Original Cannon enters with Sieghard from the western stairs. Farmer Girl remains below/overlapping Dietlinde through1804.5, then visibly exits south at1805. Cannon remains aside through1815andthenleaves west. These actual cast/action details replace the draft's incomplete cast list.",
            "evidence": ["Temporary/story-scene-planning/8120301-entrance-source.png", "Temporary/story-scene-planning/8120301-petitioner-exit-source.png", "Temporary/story-scene-planning/8120301-farmer-exit-front.png"]}
        scene["authoring_progress"] = {"dialogue": "Twenty complete source panels visually reviewed.",
            "runtime": "Full left-extended reception and complete Farmer Girl animation generation in progress before native integration."}
        scene["status"] = "Twenty complete English source panels authored with original Dietlinde/Sieghard/Cannon IDs. Full assets and choreography in progress."
        r.save_source(value)


def measure_dietlinde_proclamation():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120301")
    camera = json.loads((ROOT/"build/release/beta/r55/scene-8120301-camera-source.json").read_text(encoding="utf8"))
    observations = []
    scale = 640/410
    for line in scene["dialogue"]:
        second = line["evidence_seconds"]
        registration = min(camera["observations"], key=lambda x: abs(x["seconds"]-second))
        dx, dy = [axis[2] for axis in registration["to_reception_reference"]]
        image = r.frame(r.recording("KHX_fQmiFW4"), second)
        actors = []
        cast = [("Dietlinde", CAST["Dietlinde"])]
        if second >= 1798:
            cast += [("Sieghard", CAST["Sieghard"])]
        if 1798 <= second <= 1815.125:
            cast += [("Cannon", "100016500")]
        for name, npc in cast:
            _, fit = r.recorded_npc_bounds(image, npc, [[scale, 0, 0], [scale, 0, 0]], world_height=438)
            fit.update(name=name, direction=fit["pose"]//4,
                native_xy=[round((fit["video_xy"][0]+dx)*scale+114),
                           round((fit["video_xy"][1]+dy)*scale+59)])
            actors.append(fit)
        observations.append({"seconds": second, "camera": [round(320+dx*scale+114), round(568+dy*scale+59)], "actors": actors})
    (ROOT/"build/release/beta/r55/scene-8120301-actor-source.json").write_text(json.dumps({"source": "KHX_fQmiFW4",
        "camera_canvas_origin_native": [-114, -59], "observations": observations,
        "method": "Original whole NPC frame templates transformed through independent SIFT background registrations, source evidence only, no game test."}, indent=2)+"\n", encoding="utf8")


def prepare_ruffian_scene(mission):
    """Transfer the individually reviewed confrontation or aftermath panels."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    if mission not in ("8120306", "8120308"):
        raise ValueError("This authoring operation owns only the two reviewed ruin scenes")
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": f"Every complete original panel individually visually checked against{mission}-dialogue.png. All descriptive ruffian teller names, source pauses, contracted forms and combined Ruffians label retained."}}
            if name in CAST:
                entry["actor_npc_id"] = CAST[name]
            else:
                entry["native_teller"] = True
            scene["dialogue"].append(entry)
        scene["actors"] = [{"name": name, "npc_id": CAST[name], "npc_asset": f"npc{CAST[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={CAST[name]}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{CAST[name]}"]}
            for name in ("Dietlinde", "Sieghard")]
        scene["authoring_progress"] = {"dialogue": f"All{len(scene['dialogue'])}complete source panels individually visually reviewed.",
            "runtime": "Whole ruined street and each complete source-used ruffian action animation are being generated before native integration."}
        scene["status"] = "Original complete English panels authored. Individual source actors, camera and full scenery/action integration in progress."
        r.save_source(value)


def measure_ruin_nobles(mission):
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    camera = json.loads((ROOT/"build/release/beta/r55/scene-8120306-8120308-camera-source.json").read_text(encoding="utf8"))
    observations = []
    scale = 640/410
    for line in scene["dialogue"]:
        second = line["evidence_seconds"]
        registration = min(camera["observations"], key=lambda x: abs(x["seconds"]-second))
        dx, dy = [axis[2] for axis in registration["to_reference"]]
        image = r.frame(r.recording("KHX_fQmiFW4"), second)
        actors = []
        for name in ("Dietlinde", "Sieghard"):
            _, fit = r.recorded_npc_bounds(image, CAST[name], [[scale, 0, 0], [scale, 0, 0]], world_height=438)
            fit.update(name=name, direction=fit["pose"]//4,
                native_xy=[round((fit["video_xy"][0]+dx)*scale), round((fit["video_xy"][1]+dy)*scale+30)])
            actors.append(fit)
        observations.append({"seconds": second, "camera": [round(320+dx*scale), round(568+dy*scale+30)], "actors": actors})
    (ROOT/f"build/release/beta/r55/scene-{mission}-actor-source.json").write_text(json.dumps({"source": "KHX_fQmiFW4",
        "camera_canvas_origin_native": [0, -30], "observations": observations,
        "method": "Actual original full NPC frames transformed through independent original static-architecture SIFT registrations. Source evidence only, no game test."}, indent=2)+"\n", encoding="utf8")


def measure_ruffiangrounds(mission):
    """Match the actual retained costume pixels, never generated sprite art."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    path = r.recording("KHX_fQmiFW4")
    ref = r.frame(path, 2167.65)[:438]
    early = r.frame(path, 2124.72)[:438]
    delta = np.max(np.abs(ref.astype(np.int16)-early.astype(np.int16)), axis=2)
    templates = {}
    for name, bounds in (("vulgar", [140, 300, 190, 390]), ("scary", [215, 300, 265, 395])):
        x0, y0, x1, y1 = bounds
        binary = np.zeros(delta.shape, np.uint8)
        binary[y0:y1, x0:x1] = (delta[y0:y1, x0:x1] > 16).astype(np.uint8)
        n, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
        ident = 1+int(np.argmax(stats[1:, 4]))
        owned = labels == ident
        x, y, w, h, _ = stats[ident]
        yy, xx = np.nonzero(owned & (np.indices(owned.shape)[0] >= y+h-5))
        templates[name] = {"rgb": ref[y:y+h, x:x+w], "mask": owned[y:y+h, x:x+w].astype(np.uint8)*255,
            "pivot": [float(xx.mean())-int(x), int(h)], "source_bounds": [int(x), int(y), int(w), int(h)]}
    rgb = early[295:365, 180:230]
    mask = ((rgb[:, :, 0] > 95) & (rgb[:, :, 1] > 45) & (rgb[:, :, 0] > rgb[:, :, 2]*1.5)).astype(np.uint8)*255
    templates["leader"] = {"rgb": rgb, "mask": mask, "pivot": [25, 67], "source_bounds": [180, 295, 50, 70]}
    binary = np.zeros(delta.shape, np.uint8)
    binary[335:438, 35:90] = (delta[335:438, 35:90] > 16).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
    ident = 1+int(np.argmax(stats[1:, 4]))
    owned = labels == ident
    x, y, w, h, _ = stats[ident]
    yy, xx = np.nonzero(owned & (np.indices(owned.shape)[0] >= y+h-5))
    templates["vulgar_east"] = {"rgb": early[y:y+h, x:x+w],
        "mask": owned[y:y+h, x:x+w].astype(np.uint8)*255,
        "pivot": [float(xx.mean())-int(x), int(h)], "source_bounds": [int(x), int(y), int(w), int(h)]}
    target = ROOT/f"build/release/beta/r55/scene-{mission}-actor-source.json"
    evidence = json.loads(target.read_text(encoding="utf8"))
    camera = json.loads((ROOT/"build/release/beta/r55/scene-8120306-8120308-camera-source.json").read_text(encoding="utf8"))
    for row in evidence["observations"]:
        second = row["seconds"]
        registration = min(camera["observations"], key=lambda x: abs(x["seconds"]-second))
        dx, dy = [axis[2] for axis in registration["to_reference"]]
        image = r.frame(path, second)[:438]
        measured = {}
        for name in ("vulgar", "scary", "leader"):
            template = templates["vulgar_east"] if name == "vulgar" and second < 2140 else templates[name]
            if name == "leader" and mission == "8120308" and second < 2290:
                measured[name] = {"native_ground": [320, 595], "pose": "collapsed_left",
                    "method": "Actual source horizontal orange/red/green whole body spans approximately175..233,358..381in the aftermath camera. Its complete bottom-body center maps to the original leader ground within5native pixels. Upright template deliberately not fitted to this different silhouette."}
                continue
            x0, x1 = (20, 200) if name == "vulgar" and mission == "8120306" else ((125, 205) if name == "vulgar" else ((210, 325) if name == "scary" else (170, 235)))
            crop = image[275:438, x0:x1]
            rgb, mask = template["rgb"], template["mask"]
            if name == "scary":
                # His initial lower hem lies behind the ordinary dialogue UI.
                # Source-used upper40px establishes the same full-body pivot.
                rgb, mask = rgb[:40], mask[:40]
            score = cv2.matchTemplate(crop, rgb, cv2.TM_SQDIFF, mask=mask)
            _, _, (x, y), _ = cv2.minMaxLoc(score)
            h, w = rgb.shape[:2]
            error = float(np.abs(crop[y:y+h, x:x+w].astype(np.float32)-rgb)[mask > 0].mean())
            pivot = [x+x0+template["pivot"][0], y+275+template["pivot"][1]]
            measured[name] = {"rgb_error": error, "source_ground": pivot,
                "native_ground": [round((pivot[0]+dx)*640/410), round((pivot[1]+dy)*640/410+30)],
                "source_template_bounds": template["source_bounds"],
                "method": "Actual retained north costume/body template. Vulgar/Scary complete foreground components are derived from their later position versus the actual earlier empty stone at that position. Scary initial hem is UI-occluded, so matching his original upper body preserves the independently visible full-body pivot. Leader uses actual orange/red costume pixels, not generated art."}
        row["ruffians"] = measured
    evidence["side_recesses"] = {"source_reference": 2124.72,
        "observations_mean_absolute_rgb": [{"seconds": 2125.2, "channel": 1.272, "stonewall": 1.206, "path": 1.440},
            {"seconds": 2143.35, "channel": 2.076, "stonewall": 3.479, "path": 2.870},
            {"seconds": 2186, "channel": 2.125, "stonewall": 3.427, "path": 2.722}],
        "interpretation": "Recess changes are no larger than adjacent static architecture under video compression/ambient light. No source-observed flowing-water action is established, so retain the full static scenery rather than invent a water effect."}
    target.write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")


def prepare_novel_complaint():
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120401")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "All six complete English panels individually visually checked against8120401-dialogue.png. New Inquirer ellipsis and final Trio teller retained exactly."}}
            if name in CAST:
                entry["actor_npc_id"] = CAST[name]
            else:
                entry["native_teller"] = True
            scene["dialogue"].append(entry)
        scene["actors"] = [{"name": name, "npc_id": CAST[name], "npc_asset": f"npc{CAST[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={CAST[name]}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{CAST[name]}"]}
            for name in ("Sieghard", "Theobald", "Dietlinde")]
        scene["source_storyboard_correction"] = {"source": "KHX_fQmiFW4:2525.625-2554.25",
            "observed": "Source opens with Sieghard already volunteering under the shared spotlight. New Inquirer has not yet described the problem. Spotlight disappears before his hesitant third panel. Sieghard turns north for the siblings' encouragement, then south for the final shared To somewhere!confetti. All four people remain in place at2552.625; a full departure is not shown.",
            "evidence": ["Temporary/story-scene-planning/8120401-staging.png", "Temporary/story-scene-planning/8120401-ending-source.png"]}
        scene["authoring_progress"] = {"dialogue": "Six complete original English panels visually reviewed.",
            "runtime": "Lower-framed hall and complete New Inquirer ready; whole confetti source-size correction pending native integration."}
        scene["status"] = "Six complete panels and original sibling identities authored. Full celebration and native staging in progress."
        r.save_source(value)


def measure_novel_complaint():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120401")
    observations = []
    scale = 640/410
    for line in scene["dialogue"]:
        second = line["evidence_seconds"]
        image = r.frame(r.recording("KHX_fQmiFW4"), second)
        actors = []
        for name in ("Sieghard", "Theobald", "Dietlinde"):
            _, fit = r.recorded_npc_bounds(image, CAST[name], [[scale, 0, 0], [scale, 0, 0]], world_height=438)
            fit.update(name=name, direction=fit["pose"]//4,
                native_xy=[round(fit["video_xy"][0]*scale), round(fit["video_xy"][1]*scale)])
            actors.append(fit)
        observations.append({"seconds": second, "actors": actors})
    (ROOT/"build/release/beta/r55/scene-8120401-actor-source.json").write_text(json.dumps({"source": "KHX_fQmiFW4",
        "observations": observations, "inquirer_ground_native": [320, 621],
        "method": "Actual original full58pxNPC templates at1.86native scale. New Inquirer remains stationary; visible original source shadow center approximately205,398normalized pixels gives320,621native. Architectural edges and stair corners hold through all six inspected source pages. Source evidence, no game test."}, indent=2)+"\n", encoding="utf8")


def register_novel_confetti():
    """Own complete papers by identity across the four generated states."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    from PIL import Image
    from plan_story_scenes import source_lock
    path = ROOT/"data/events/art/8120401-confetti-animation.png"
    raw = path.read_bytes()
    rgba = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))
    _, labels, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 16).astype(np.uint8))
    # Explicit full-paper identities, reviewed across the whole compositions.
    # No coordinate partition, layout cell or gap selects a paper or frame.
    owners = [[1, 2, 27, 28], [5, 6, 31, 33], [7, 8, 32, 34], [9, 10, 35, 36],
              [11, 12, 37, 39], [13, 14, 38, 41], [15, 16, 40, 42], [17, 18, 43, 45],
              [21, 23, 47, 48], [22, 24, 25, 26]]
    assets = {}
    for index, group in enumerate(owners):
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(raw).hexdigest(),
            "alpha_threshold": 16, "frame_count": 4, "frame_component_groups": [[ident] for ident in group],
            "components": {str(ident): stats[ident].tolist() for ident in group},
            "frame_size": [32, 32], "content_size": [12, 12], "normalization": "uniform",
            "source_pivots": [[float(stats[ident, 0]+stats[ident, 2]/2), float(stats[ident, 1]+stats[ident, 3]/2)] for ident in group],
            "target_pivot": [16, 16], "frame_ticks": 8, "loop": True, "bottom_padding": 8,
            "ownership": "Four explicit complete2D connected paper silhouettes of the same color/shape identity, one in each complete generated state. No measured row/column cuts, grid/cell slicing or gap partition. Small detached distant speckle remains unowned.",
            "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
                "recording": "KHX_fQmiFW4:2548-2552.5",
                "generation_report": "build/release/beta/r55/scene-8120401-confetti-generation-correction.json",
                "generation": "All four whole effect states and all papers generated together in one native call, followed by one whole-source size correction. Complete existing paper silhouettes only are owned and normalized; no particle drawing or individual image-generation calls.",
                "normalization": "Each entire paper cycle is uniformly normalized around its actual complete-object center into a32pxnative transparent frame with8pxsafe padding. This brings the model's oversized whole papers to approximately8-12native pixels without rescaling their entire sparse layout or adding image pixels. Native event coordinates independently follow the actual recorded ten visible papers.",
                "limitations": "Whole correction retained papers7-13source pixels rather than requested4-6, and slight position/color/partial-alpha differences. Object normalization corrects logical scale; generated shape/rotation and inferred fall path remain adaptations. The two blue paper families absent from the selected actual source frame are not packaged."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        assets[f"confetti_{index}"] = asset
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120401")
        scene.setdefault("animation_assets", {}).update(assets)
        r.save_source(value)


def prepare_first_defeat():
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": "All24complete original English panels individually visually checked against8120407-dialogue.png. Original Boy/Girl captions and every???identity label retained; no early Dark Fina name reveal."}}
            if name == "Sieghard":
                entry["actor_npc_id"] = CAST[name]
            else:
                entry["native_teller"] = True
                if name == "???":
                    entry["actor_npc_id"] = "100000310"
            scene["dialogue"].append(entry)
        scene["actors"] = [{"name": name, "npc_id": npc, "npc_asset": f"npc{npc}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={npc}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{npc}"]}
            for name, npc in (("Sieghard", CAST["Sieghard"]), ("Dark Fina", "100000310"))]
        scene["source_storyboard_correction"] = {"source": "KHX_fQmiFW4:2904.125-2929.875",
            "observed": "After the warning, camera pans north to the bright upper doorway. Original Dark Fina emerges there, disappears from that upper view, then appears east of Belphegor at the returned junction. Violet starburst/horizontal attack precedes first full white flash, which removes Belphegor and shows the rescuer under green-gold spotlight. She turns from back to front, foreground red/pink rose petals fall, and a second full white flash restores normal lighting before Sieghard's beauty reaction. Exactly two full white-screen flashes, not three. Five children later gather individually around her; four hold their gathered places while the green-clad child steps south after her departure.",
            "evidence": ["Temporary/story-scene-planning/8120407-fina-intervention-source.png", "Temporary/story-scene-planning/8120407-intervention-detail-source.png"]}
        scene["authoring_progress"] = {"dialogue": "All24complete original panels visually reviewed.",
            "runtime": "Full upper/lower map, five-child entire80-pose crowd source, missing kneel/creature and source-specific reveal effects in native integration."}
        scene["status"] = "24complete original English panels and verified original Dark Fina/Sieghard identities authored. Full rescue action source and assets in progress."
        r.save_source(value)


def measure_first_defeat_originals():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
    seconds = sorted(set([line["evidence_seconds"] for line in scene["dialogue"]]+[2907, 2911, 2911.75, 2917, 2919, 2925]))
    observations = []
    scale = 640/410
    for second in seconds:
        if second < 2904:
            continue
        image = r.frame(r.recording("KHX_fQmiFW4"), second)
        dy = -265.41 if second == 2907 else 0
        actors = []
        names = [("Sieghard", CAST["Sieghard"])] if second != 2907 else []
        if second >= 2907 and second <= 2982.875:
            names.append(("Dark Fina", "100000310"))
        for name, npc in names:
            try:
                _, fit = r.recorded_npc_bounds(image, npc, [[scale, 0, 0], [scale, 0, 0]], world_height=438)
            except ValueError as error:
                actors.append({"name": name, "unresolved_original_template": str(error)})
                continue
            fit.update(name=name, direction=fit["pose"]//4,
                native_xy=[round(fit["video_xy"][0]*scale), round((fit["video_xy"][1]+dy)*scale+414)])
            actors.append(fit)
        observations.append({"seconds": second, "source_camera_origin_y": dy, "actors": actors})
    (ROOT/"build/release/beta/r55/scene-8120407-actor-source.json").write_text(json.dumps({"source": "KHX_fQmiFW4",
        "observations": observations, "native_canvas_origin_video_y": -265.41,
        "kneel_source_ground": {"normalized_xy": [205, 400], "native_xy": [320, 1038],
            "method": "Visible complete source low-kneeling body/shadow at2869.1, independent from the later ordinary standing NPC frame. Approximate contact center measured from actual source, not inferred from another ready pose."},
        "camera_review": "Source2916feature fit had only2inliers and is rejected; no105.77pxcamera jump. Actual surrounding2911/2917/2919/2925architecture holds the original lower-junction composition through the lighting/white-flash sequence. Source2907upper camera is independently established by25static feature inliers, y-265.41normalized pixels. Native origin adds414.",
        "method": "Whole original58px NPC frames at native1.86, independently source-matched. Unresolved special/glare poses retained as gaps rather than guessed pixel matches. No game test."}, indent=2)+"\n", encoding="utf8")


def register_first_defeat_children():
    """Explicit complete child identities/phases from the single crowd source."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    from PIL import Image
    from plan_story_scenes import source_lock
    path = ROOT/"data/events/art/8120407-children-animation.png"
    raw = path.read_bytes()
    rgba = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))
    _, labels, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 16).astype(np.uint8))
    # Every ID owns one whole child. Lists identify the actual visible costume,
    # direction and gait phase; no pixel cut or layout partition is performed.
    owners = {"blond_girl": [8, 10, 18, 20, 29, 31, 41, 42, 50, 52, 60, 62, 69, 73, 80, 82],
        "pigtail_girl": [1, 3, 12, 13, 22, 23, 33, 35, 43, 44, 53, 54, 64, 65, 74, 75],
        "pale_jacket_boy": [5, 9, 17, 19, 26, 30, 38, 39, 47, 51, 57, 61, 70, 72, 81, 83],
        "dark_hair_boy": [2, 4, 11, 14, 25, 24, 34, 36, 45, 46, 55, 56, 66, 67, 76, 77],
        "green_child": [6, 7, 15, 16, 27, 28, 37, 40, 48, 49, 58, 59, 68, 71, 78, 79]}
    assets = {}
    yy, xx = np.indices(labels.shape)
    for name, group in owners.items():
        pivots = []
        for ident in group:
            bottom = int(stats[ident, 1]+stats[ident, 3])
            weight = rgba[:, :, 3].astype(float)*(labels == ident)*(yy >= bottom-8)
            pivots.append([float((weight*xx).sum()/weight.sum()), bottom])
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(raw).hexdigest(),
            "alpha_threshold": 16, "frame_count": 16, "frame_component_groups": [[ident] for ident in group],
            "components": {str(ident): stats[ident].tolist() for ident in group}, "frame_size": [84, 96],
            "content_size": [64, 72], "normalization": "uniform", "source_pivots": pivots,
            "target_pivot": [42, 84], "frame_ticks": 12, "loop": True, "bottom_padding": 12,
            "ownership": "Every explicit ID is a reviewed complete2D child body with its whole hair, clothes, feet and shadow. Same child identity across north/south/west/east four-phase walks. No row/column/grid/cell/gap selection. All80bodies generated together in one native call; distant low-alpha residue is unowned.",
            "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
                "recording": "KHX_fQmiFW4:2850.125-3008.25",
                "generation_report": "build/release/beta/r55/scene-8120407-children-generation.json",
                "generation": "One native image_gen call produced all16cohort states, five complete children per state,80bodies. Whole2D component identity selection only, then direct whole-frame native atlas packing in S,N,W,E order. No separate child or individual frame calls.",
                "alpha": "At alpha>16all80complete bodies are independent. Raw nonzero alpha has faint red/background residue that joins widely separated regions. Existing complete2D exporter retains only selected whole components and nearby owned edge alpha; no layout cuts or invented manual masks.",
                "limitations": "Generated heads are larger than the source, blond girl's teal extends onto torso and pigtail girl's blouse reads cream/gold rather than pink. Several opposing gait phases are visually similar and anatomical opposite steps are not confirmed for all children. These are explicit generated source adaptations, not recovered original NPC pixels."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        assets[name] = asset
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
        scene.setdefault("animation_assets", {}).update(assets)
        r.save_source(value)


def register_first_defeat_effects():
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    from PIL import Image
    from plan_story_scenes import source_lock
    assets = {}

    def owned(name, filename, groups, size, target, report, kind):
        path = ROOT/"data/events/art"/filename
        raw = path.read_bytes()
        rgba = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))
        _, labels, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 16).astype(np.uint8))
        yy, xx = np.indices(labels.shape)
        pivots = []
        for group in groups:
            mask = np.isin(labels, group)
            if kind == "magic":
                core = mask & (rgba[:, :, 0] > 220) & (rgba[:, :, 1] > 200) & (rgba[:, :, 2] > 235) & (rgba[:, :, 3] > 150)
                weight = core*rgba[:, :, 3].astype(float)
                if not weight.sum():
                    raise ValueError("Original complete source effect has no clear white core")
                pivots.append([float((weight*xx).sum()/weight.sum()), float((weight*yy).sum()/weight.sum())])
            else:
                py, px = np.nonzero(mask)
                pivots.append([float((px.min()+px.max()+1)/2), float((py.min()+py.max()+1)/2)])
        selected = [ident for group in groups for ident in group]
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(raw).hexdigest(),
            "alpha_threshold": 16, "frame_count": len(groups), "frame_component_groups": groups,
            "components": {str(ident): stats[ident].tolist() for ident in selected}, "frame_size": size,
            "content_size": [size[0]-16, size[1]-16], "normalization": "uniform", "source_pivots": pivots,
            "target_pivot": target, "frame_ticks": 10 if kind == "magic" else 8,
            "loop": kind != "magic", "bottom_padding": 8,
            "ownership": "Every explicit component ID owns one complete2D magical state/attached source part or whole petal identity. No row/column/grid/cell/gap partition. Distant faint residue remains unowned.",
            "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
                "recording": "KHX_fQmiFW4:2911-2921.5", "generation_report": report,
                "generation": "Entire requested animation including every state/family was generated together in one native image_gen call through Codex CLI. Complete2D silhouette/component ownership only, followed by whole-object logical normalization and native atlas packing.",
                "pivot": "Actual white-core centroid per complete magic state" if kind == "magic" else "Actual complete petal silhouette bound center per phase",
                "limitations": "Generated shape, tiny rays, dust, pivot variation and alpha fringe differ from source. Explicit separate whole spikes/dust share their actual effect-state owner; no actor/scenery pixels are used." if kind == "magic" else "Raw source has widespread faint red haze/alpha residue. All24whole high-alpha petals are independent and owned; existing exporter excludes distant residue. Shape/rotation details remain generated adaptations. Native source-measured sizes/positions set each particle instance."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        assets[name] = asset

    owned("purple_magic", "8120407-purple-magic-animation.png",
        [[3], [1], [4, 6, 7], [5, 8, 10], [12, 13], [11], [15], [16]],
        [512, 192], [256, 96], "build/release/beta/r55/scene-8120407-purple-magic-generation.json", "magic")
    petal_owners = [[4, 1, 2, 3], [6, 7, 8, 5], [9, 11, 12, 10],
                    [15, 13, 16, 14], [18, 19, 20, 17], [22, 23, 24, 21]]
    for index, group in enumerate(petal_owners):
        owned(f"rose_petal_{index}", "8120407-rose-petals-animation.png", [[ident] for ident in group],
            [160, 160], [80, 80], "build/release/beta/r55/scene-8120407-petals-generation.json", "petal")
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
        scene.setdefault("animation_assets", {}).update(assets)
        r.save_source(value)


def measure_first_defeat_petals():
    """Measure actual foreground objects, not the generated particle layout."""
    import recreate_story_scenes as r
    import numpy as np
    import cv2
    a = r.frame(r.recording("KHX_fQmiFW4"), 2920.5)[:438]
    b = r.frame(r.recording("KHX_fQmiFW4"), 2919)[:438]
    rgb = a.astype(np.float32)
    delta = np.max(np.abs(a.astype(np.int16)-b.astype(np.int16)), axis=2)
    mask = ((delta > 45) & (rgb[:, :, 0] > 100) & (rgb[:, :, 0] > rgb[:, :, 1]*1.35)
            & (rgb[:, :, 0] > rgb[:, :, 2]*1.15)).astype(np.uint8)
    _, labels, stats, centroids = cv2.connectedComponentsWithStats(mask)
    # Complete source objects. Two detached portions3/4 belong to the same
    # upper-left curled petal, not to either child beneath it.
    ownership = [([1], 3), ([2], 0), ([3, 4], 4), ([5], 0), ([10], 2), ([12], 0),
                 ([23], 1), ([24], 3), ([25], 3), ([26], 3), ([27], 5), ([28], 5), ([30], 4), ([31], 3)]
    observations = []
    for group, family in ownership:
        yy, xx = np.nonzero(np.isin(labels, group))
        left, top, right, bottom = int(xx.min()), int(yy.min()), int(xx.max())+1, int(yy.max())+1
        center = [(left+right)/2, (top+bottom)/2]
        observations.append({"source_components": group, "family": family,
            "source_bounds": [left, top, right-left, bottom-top], "source_center": center,
            "native_center": [round(center[0]*640/410), round(center[1]*640/410+414)],
            "native_max_dimension": round(max(right-left, bottom-top)*640/410),
            "source_edge_clipped": left <= 3 or right >= 407 or bottom >= 438})
    (ROOT/"build/release/beta/r55/scene-8120407-petal-source.json").write_text(json.dumps({"source": "KHX_fQmiFW4:2920.5",
        "baseline_seconds": 2919, "observations": observations,
        "method": "Actual source red/pink foreground change versus preceding identical-camera frame, complete2D source component ownership. Stationary actor costume pixels7/9and tiny differences are excluded, not mistaken for petals. Whole visible object centers/sizes determine native instances. Source-edge-clipped parts remain explicit. Generated art is not the position/scale oracle. No game test."}, indent=2)+"\n", encoding="utf8")


def prepare_cannon_chapter(mission):
    """Author the three separately reviewed investigation conversations."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    if mission not in ("8120501", "8120504", "8120508"):
        raise ValueError("Only the three reviewed investigation scenes are owned here")
    named = {"Sieghard": CAST["Sieghard"], "Cannon": "100016500"}
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        source = value["sources"]["KHX_fQmiFW4"]
        pages = {f["seconds"]: f for window in source["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": f"Every complete panel individually visually checked against{mission}-dialogue.png. Original Maid-to-Cannon label reveal, Townsfolk A-E names and all wording/punctuation retained where applicable."}}
            if name in named:
                entry["actor_npc_id"] = named[name]
            else:
                entry["native_teller"] = True
                if name == "Maid":
                    entry["actor_npc_id"] = "100016500"
            scene["dialogue"].append(entry)
        used = ("Cannon",) if mission == "8120504" else ("Sieghard", "Cannon")
        scene["actors"] = [{"name": name, "npc_id": named[name], "npc_asset": f"npc{named[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={named[name]}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{named[name]}"]} for name in used]
        scene["authoring_progress"] = {"dialogue": f"All{len(scene['dialogue'])}complete source panels individually visually reviewed.",
            "runtime": "Recorded individual actor paths, camera coverage and source-used scenery integration in progress."}
        scene["status"] = "Complete original English conversation and named original NPC identities authored. Individual native choreography and scenery in progress."
        r.save_source(value)


def prepare_rival_chapter(mission):
    """Retain individually reviewed full panels and the source Fina alias."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    if mission not in ("8120601", "8120603", "8120605", "8120607"):
        raise ValueError("Only reviewed chapter six scenes")
    named = {"Sieghard": CAST["Sieghard"], "Fina": "100000310",
             "Cannon": "100016500", "Theobald": CAST["Theobald"], "Dietlinde": CAST["Dietlinde"]}
    excluded = {"8120603": [3964.125], "8120607": [4410.75]}.get(mission, [])
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        pages = {f["seconds"]: f for window in value["sources"]["KHX_fQmiFW4"]["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        dialogue = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            if seconds in excluded:
                continue
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": f"Individually visually checked complete English panel in{mission}-dialogue.png. Blank control and partial typing prefixes explicitly excluded, no dialogue invented."}}
            if name in named:
                entry["actor_npc_id"] = named[name]
            if name not in named or name == "Fina":
                entry["native_teller"] = True
            dialogue.append(entry)
        scene["dialogue"] = dialogue
        used = ("Sieghard", "Fina") if mission != "8120607" else ("Sieghard", "Theobald", "Dietlinde", "Cannon")
        scene["actors"] = [{"name": name, "npc_id": named[name], "npc_asset": f"npc{named[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={named[name]}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{named[name]}"]} for name in used]
        scene["authoring_progress"] = {"dialogue": f"All{len(dialogue)}complete source panels individually visually checked.",
            "runtime": "Individual native routes and source-used poses/effects in progress."}
        scene["source_control_candidates_excluded"] = {str(t): "Actually blank control" if mission == "8120603" else "Only typing prefix S; complete following page retained" for t in excluded}
        scene["status"] = "Original complete source dialogue and named NPC identities authored, individual native choreography in progress."
        r.save_source(value)


def prepare_determination_chapter(mission):
    """Individually reviewed last family scenes, without typing-prefix pages."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    if mission not in ("8120701", "8120705", "8120707"):
        raise ValueError("Only the three reviewed family scenes")
    named = {"Sieghard": CAST["Sieghard"], "Fina": "100000310",
             "Theobald": CAST["Theobald"], "Dietlinde": CAST["Dietlinde"]}
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        pages = {f["seconds"]: f for window in value["sources"]["KHX_fQmiFW4"]["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            if mission == "8120707" and seconds == 5361.5:
                continue
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "actor_npc_id": named[name], "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": f"Complete original English panel individually visually checked in{mission}-dialogue.png. Actual control/typing-prefix candidates excluded separately."}}
            if name == "Fina":
                entry["native_teller"] = True
            scene["dialogue"].append(entry)
        used = ["Sieghard", "Theobald", "Dietlinde"] + (["Fina"] if mission == "8120701" else [])
        scene["actors"] = [{"name": name, "npc_id": named[name], "npc_asset": f"npc{named[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={named[name]}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{named[name]}"]} for name in used]
        if mission == "8120707":
            scene["source_control_candidates_excluded"] = {"5361.5": "Yes, is the typing prefix of the following complete Yes, with extraordinary beauty panel, retained5366.25."}
        scene["authoring_progress"] = {"dialogue": f"All{len(scene['dialogue'])}complete source panels individually visually checked.",
            "runtime": "Individual source choreography/camera/scenery integration in progress."}
        scene["status"] = "Full original dialogue and named NPC identities authored, native source integration in progress."
        r.save_source(value)


def prepare_armored_conclusion(mission):
    import recreate_story_scenes as r
    from PIL import Image
    from plan_story_scenes import source_lock
    if mission not in ("8120801", "8120809"):
        raise ValueError("Only the two reviewed Sieghard conclusions")
    named = {**CAST, **VERITAS, "Fina": "100000310"}
    extra = None
    if mission == "8120809":
        extra_path = ROOT/"Temporary/story-scene-planning/8120809-complete-challenge-6204.png"
        Image.fromarray(r.frame(r.recording("KHX_fQmiFW4"), 6204)).save(extra_path)
        extra = {"path": extra_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(extra_path.read_bytes()).hexdigest()}
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        pages = {f["seconds"]: f for window in value["sources"]["KHX_fQmiFW4"]["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in window[field]}
        scene["dialogue"] = []
        for seconds in scene["plan"]["dialogue_frame_seconds"]:
            if mission == "8120809" and seconds in (6064.875, 6120.875, 6121.125):
                continue
            page = pages[seconds]
            lines = page["ocr_text"].splitlines()
            name, text = lines[0], " ".join(lines[1:])
            entry = {"evidence_seconds": seconds, "display_name": name, "text": text,
                "actor_npc_id": named[name], "provenance": {"source": "KHX_fQmiFW4", "frame_sha256": page["frame_sha256"],
                    "review": f"Every complete original panel individually visually checked in{mission}-dialogue.png. Actual complete source6204supplies the truncated challenge separately where applicable."}}
            if name == "Fina":
                entry["native_teller"] = True
            if mission == "8120809" and seconds == 6201.75:
                entry.update(evidence_seconds=6204, text="Oh? Let's see if your words ring true.")
                entry["provenance"].update(frame_sha256=extra["sha256"], frame_png_path=extra["path"],
                    review="Complete actual6204panel individually visually checked in8120809-complete-challenge-source.png. Earlier6201.75typing prefix ends truandisreplaced, exact final period retained.")
            scene["dialogue"].append(entry)
        used = (["Sieghard", "Veritas of the Dark", "Veritas of the Heavens", "Veritas of the Waters",
                 "Veritas of the Flame", "Veritas of the Light", "Veritas of the Bolt", "Veritas of the Frost"]
                if mission == "8120801" else ["Sieghard", "Fina", "Ignacio", "Raegen", "Cid", "Citra", "Folka"])
        scene["actors"] = [{"name": name, "npc_id": named[name], "npc_asset": f"npc{named[name]}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={named[name]}",
                f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{named[name]}"]} for name in used]
        scene["actors"].append({"name": "Sieghard", "npc_id": VERITAS["Veritas of the Earth"],
            "npc_asset": "npc100001900.png", "role": "Source-proven armored graphical form. Every caption remains original English Sieghard100010100, not armor master name.",
            "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT=100001900", "KHX_fQmiFW4:5500-5513,6035-6217"]})
        if mission == "8120801":
            scene["storyboard_source_correction"] = "The seventh high purple/gray winged non-speaker is original Veritas of the Frost100004300, not an already-worn Earth armor. All seven specific whole original sheets source-fitRGB16-21in scene-8120801-original-armor-fit-source.json. Earth is Sieghard's later form."
        else:
            scene["source_control_candidates_excluded"] = {"6064.875": "Actually blank native control", "6120.875": "Ah,typing prefix of complete6127.125", "6121.125": "Duplicate Ah,typing prefix", "6201.75": "Truncated truending, complete original6204substituted"}
        scene["authoring_progress"] = {"dialogue": f"All{len(scene['dialogue'])}full panels individually visually reviewed.",
            "runtime": "Source-fitted original armored UVs, routes and complete scenery integration in progress."}
        scene["status"] = "Complete original English conversation and source-proved existing graphical forms authored, native choreography in progress."
        r.save_source(value)


def measure_investigation_source(mission, reference_seconds, fixed_origin=None, extra_seconds=(), cast_override=None):
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    import math
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    path = r.recording("KHX_fQmiFW4")
    reference = r.frame(path, reference_seconds)
    sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=.01)
    mask = np.zeros(reference.shape[:2], np.uint8)
    mask[63:438] = 255
    mask[170:438, 135:295] = 0
    reference_keys, reference_desc = sift.detectAndCompute(cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY), mask)
    observations = []
    rejected = []
    seconds = sorted(set([line["evidence_seconds"] for line in scene["dialogue"]]+list(extra_seconds)))
    for second in seconds:
        image = r.frame(path, second)
        keys, desc = sift.detectAndCompute(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), mask)
        if desc is None:
            rejected.append({"seconds": second, "reason": "No static features during actual fade; no camera or actor coordinates inferred."})
            continue
        matches = [a for a, b in cv2.BFMatcher().knnMatch(desc, reference_desc, k=2) if a.distance < .65*b.distance]
        if len(matches) < 3:
            rejected.append({"seconds": second, "reason": "Insufficient original static feature matches during actual fade/effect; no coordinates inferred.", "matches": len(matches)})
            continue
        src = np.float32([keys[m.queryIdx].pt for m in matches])
        dst = np.float32([reference_keys[m.trainIdx].pt for m in matches])
        affine, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=1)
        if affine is None:
            rejected.append({"seconds": second, "reason": "Original static feature registration unresolved; no coordinates inferred."})
            continue
        actors = []
        cast = [("Cannon", "100016500")]
        if mission != "8120504":
            cast.insert(0, ("Sieghard", CAST["Sieghard"]))
        if cast_override is not None:
            cast = cast_override
        for name, npc in cast:
            try:
                _, fit = r.recorded_npc_bounds(image, npc, [[640/410, 0, 0], [640/410, 0, 0]], world_height=438)
            except ValueError as error:
                actors.append({"name": name, "unresolved_template": str(error)})
                continue
            fit.update(name=name, direction=fit["pose"]//4)
            actors.append(fit)
        observations.append({"seconds": second, "to_reference": affine.tolist(), "inliers": int(inliers.sum()), "actors": actors})
    scale = 640/410
    offsets = [[round(row["to_reference"][axis][2]*scale) for axis in (0, 1)] for row in observations]
    origin = fixed_origin or [-min(0, min(x[0] for x in offsets)), -min(0, min(x[1] for x in offsets))]
    for row, offset in zip(observations, offsets):
        row["camera"] = [320+origin[0]+offset[0], 568+origin[1]+offset[1]]
        dx, dy = [axis[2] for axis in row["to_reference"]]
        for actor in row["actors"]:
            if "video_xy" in actor:
                actor["native_xy"] = [round((actor["video_xy"][0]+dx)*scale+origin[0]),
                                      round((actor["video_xy"][1]+dy)*scale+origin[1])]
    bounds = [640+max(x[0] for x in offsets)-min(x[0] for x in offsets),
              round(438*scale)+max(x[1] for x in offsets)-min(x[1] for x in offsets)]
    report = {"source": "KHX_fQmiFW4", "reference_seconds": reference_seconds,
        "canvas_origin_native": origin, "source_coverage_native": bounds, "observations": observations,
        "rejected_observations": rejected,
        "minimum_runtime_rows": math.ceil(max(1385, max(row["camera"][1] for row in observations)+692.5)/58),
        "method": "Actual static original background SIFT registration and complete original NPC frame templates. Subpixel static registration jitter is rounded to native logical pixels. Source evidence only, no game test."}
    (ROOT/f"build/release/beta/r55/scene-{mission}-actor-camera-source.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")


def measure_ingenius_viewpoint():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120107")
    path = r.recording("KHX_fQmiFW4")
    scale = 640/410
    observations = []
    for seconds in scene["plan"]["dialogue_frame_seconds"]:
        image = r.frame(path, seconds)
        actors = []
        for name in ("Sieghard", "Theobald", "Dietlinde"):
            _, fit = r.recorded_npc_bounds(image, CAST[name], [[scale, 0, 0], [scale, 0, 0]], world_height=440)
            fit.update(name=name, native_xy=[round(x*scale) for x in fit["video_xy"]],
                       direction=fit["pose"]//4)
            actors.append(fit)
        observations.append({"seconds": seconds, "actors": actors})
    target = ROOT/"build/release/beta/r55/scene-8120107-actor-source.json"
    target.write_text(json.dumps({"source": "KHX_fQmiFW4", "reference_seconds": 702.73,
        "scale": scale, "observations": observations,
        "limitations": "Sieghard's raised-shield pose is generated separately. A high-error match during the shield presentation cannot establish his displacement. The full source staging shows him fixed centrally while the siblings step back, approach and turn."}, indent=2)+"\n", encoding="utf8")


def measure_incident():
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120201")
    path = r.recording("KHX_fQmiFW4")
    scale = 640/410
    # The merchant's two recorded positions expose each other's carpet.
    early = r.frame(path, 957.625)[:442]
    late = r.frame(path, 1059.375)[:442]
    background = late.copy()
    background[280:435, 90:170] = early[280:435, 90:170]
    # Later noble feet overlap the merchant's northern step. The early
    #frame exposes this exact carpet strip before the merchant reaches it.
    background[270:300, 170:300] = early[270:300, 170:300]
    observations = []
    reference_times = [944, 947, 950, 953] + [d["evidence_seconds"] for d in scene["dialogue"]]
    for seconds in reference_times:
        image = r.frame(path, seconds)[:442]
        actors = []
        if seconds < 1064:
            for name in (["Theobald"] if seconds < 1040 else ["Theobald", "Sieghard"]):
                _, fit = r.recorded_npc_bounds(image, CAST[name], [[scale, 0, 0], [scale, 0, 0]], world_height=442)
                fit.update(name=name, native_xy=[round(x*scale) for x in fit["video_xy"]], direction=fit["pose"]//4)
                actors.append(fit)
            x0, y0, x1, y1 = ([170, 270, 235, 442] if seconds < 1059.375 else [95, 270, 170, 442])
            difference = np.max(np.abs(image.astype(np.int16)-background.astype(np.int16)), axis=2)
            binary = np.zeros(difference.shape, np.uint8)
            binary[y0:y1, x0:x1] = (difference[y0:y1, x0:x1] > 16).astype(np.uint8)
            n, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
            if n == 1:
                merchant = None
            else:
                ident = 1+int(np.argmax(stats[1:, 4]))
                owner = labels == ident
                # Associate complete nearby detached arm/shadow pixels in2D.
                support = cv2.dilate(owner.astype(np.uint8), np.ones((7, 7), np.uint8))
                for part in range(1, n):
                    if part == ident:
                        continue
                    part_mask = labels == part
                    if np.any(part_mask & (support > 0)):
                        owner |= part_mask
                yy, xx = np.nonzero(owner)
                bottom = int(yy.max())+1
                ground = owner & (np.indices(owner.shape)[0] >= bottom-5)
                gy, gx = np.nonzero(ground)
                merchant = {"source_bounds": [int(xx.min()), int(yy.min()), int(xx.max())+1, bottom],
                    "source_ground_pivot": [float(np.mean(gx)), bottom],
                    "native_ground_pivot": [round(float(np.mean(gx))*scale), round(bottom*scale)],
                    "owned_pixels": int(owner.sum()),
                    "method": "Complete2D difference silhouette against later revealed carpet. Nearby disconnected pixels associated to the body in2D; no artwork exported."}
        else:
            # The final spotlight changes RGB, with the cast stationary in
            #the reviewed scene. Keep the preceding actual source coordinates.
            before = next(e for e in observations if e["seconds"] == 1059.375)
            actors = [dict(a, direction=0) for a in before["actors"]]
            merchant = dict(before["merchant"], direction=2,
                review="Source1064.875and1073.625show the same left-side merchant position under the spotlight. His final thought faces away from the nobles.")
        observations.append({"seconds": seconds, "actors": actors, "merchant": merchant})
    target = ROOT/"build/release/beta/r55/scene-8120201-actor-source.json"
    target.write_text(json.dumps({"source": "KHX_fQmiFW4", "scale": scale,
        "reference_background_seconds": [957.625, 1059.375],
        "observations": observations, "purpose": "Exact authoring source positions and original noble directions; no game test or generated result accepted as its own oracle."}, indent=2)+"\n", encoding="utf8")


def measure_magnificent_resolution():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120206")
    path = r.recording("KHX_fQmiFW4")
    camera = json.loads((ROOT/"build/release/beta/r55/scene-8120206-camera-source.json").read_text(encoding="utf8"))
    scale = 640/410
    observations = []
    for line in scene["dialogue"]:
        seconds = line["evidence_seconds"]
        section = "shop" if seconds < 1390 else "canal"
        registration = min((e for e in camera["observations"] if e["section"] == section),
                           key=lambda e: abs(e["seconds"]-seconds))
        dx, dy = [row[2] for row in registration["to_reference"]]
        image = r.frame(path, seconds)
        actors = []
        for name in ("Theobald", "Sieghard"):
            _, fit = r.recorded_npc_bounds(image, CAST[name], [[scale, 0, 0], [scale, 0, 0]], world_height=438)
            fit.update(name=name, direction=fit["pose"]//4,
                native_local_xy=[round((fit["video_xy"][0]+dx)*scale),
                                 round((fit["video_xy"][1]+dy)*scale)])
            correction = None
            if section == "shop" and name == "Sieghard" and seconds in (1345.25, 1349.5, 1353.125):
                correction = ([547, 435], 2, "The complete58px template extends outside the western camera viewport. Source1348.93shows the same eastern standing location as1332.125, facing west; the unconstrained fit matched wall goods.")
            elif section == "canal" and seconds in (1420, 1431.75, 1440.875):
                correction = ([262, 436] if name == "Theobald" else [376, 406], 0,
                    "Original full source staging shows both nobles stationary at the same world coordinates as1425.375and1450.5. Warm foreground light defeated the unconstrained RGB fit, which matched a crowd extra.")
            elif seconds == 1528.125 and name == "Theobald":
                _, bounded = r.recorded_npc_bounds(image[135:285, 145:250], CAST[name],
                    [[scale, 0, 0], [scale, 0, 0]], world_height=150)
                correction = ([round((bounded["video_xy"][0]+145+dx)*scale),
                               round((bounded["video_xy"][1]+135+dy)*scale)], bounded["pose"]//4,
                    "Complete actual source actor neighborhood bounded to145,135,250,285. The original unrestricted fit matched a crowd figure; bounded source fit follows his northward step.")
            if correction:
                fit["rejected_unconstrained_fit"] = dict(fit)
                fit.update(native_local_xy=correction[0], direction=correction[1], source_review=correction[2])
            actors.append(fit)
        observations.append({"seconds": seconds, "section": section,
            "world_origin_video": [dx, dy], "camera_local_native": [round(320+dx*scale), round(568+dy*scale)],
            "actors": actors})
    target = ROOT/"build/release/beta/r55/scene-8120206-actor-source.json"
    target.write_text(json.dumps({"source": "KHX_fQmiFW4", "scale": scale,
        "observations": observations,
        "method": "Actual complete original NPC template bounds transformed by independent fixed-scene SIFT registration to each setting's complete camera canvas. These are source measurements, not a game test."}, indent=2)+"\n", encoding="utf8")


def measure_resolution_merchant():
    """Track the same recorded merchant via complete source-owned body templates."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    path = r.recording("KHX_fQmiFW4")
    early = r.frame(path, 957.625)[:442]
    late = r.frame(path, 1059.375)[:442]
    background = late.copy()
    background[270:435, 90:170] = early[270:435, 90:170]
    background[270:300, 170:300] = early[270:300, 170:300]
    templates = []
    for time, rectangle in [(957.625, [170, 270, 235, 442]), (1059.375, [95, 270, 170, 442])]:
        source = r.frame(path, time)[:442]
        x0, y0, x1, y1 = rectangle
        delta = np.max(np.abs(source.astype(np.int16)-background.astype(np.int16)), axis=2)
        binary = np.zeros(delta.shape, np.uint8)
        binary[y0:y1, x0:x1] = (delta[y0:y1, x0:x1] > 16).astype(np.uint8)
        n, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
        ident = 1+int(np.argmax(stats[1:, 4]))
        owner = labels == ident
        support = cv2.dilate(owner.astype(np.uint8), np.ones((7, 7), np.uint8))
        for part in range(1, n):
            if part != ident and np.any((labels == part) & (support > 0)):
                owner |= labels == part
        yy, xx = np.nonzero(owner)
        left, top, right, bottom = int(xx.min()), int(yy.min()), int(xx.max())+1, int(yy.max())+1
        gy, gx = np.nonzero(owner & (np.indices(owner.shape)[0] >= bottom-5))
        templates.append({"seconds": time, "rgb": source[top:bottom, left:right],
            "mask": owner[top:bottom, left:right].astype(np.uint8)*255,
            "pivot": [float(np.mean(gx))-left, bottom-top], "source_bounds": [left, top, right, bottom]})
    target = ROOT/"build/release/beta/r55/scene-8120206-actor-source.json"
    evidence = json.loads(target.read_text(encoding="utf8"))
    for row in evidence["observations"]:
        seconds = row["seconds"]
        dx, dy = row["world_origin_video"]
        if row["section"] == "shop":
            bounds = [320, 290, 390, 430] if seconds < 1357 else [195, 140, 270, 300]
        else:
            bounds = [100, 250, 152, 350]
        x0, y0 = max(0, round(bounds[0]-dx)), max(0, round(bounds[1]-dy))
        x1, y1 = min(410, round(bounds[2]-dx)), min(438, round(bounds[3]-dy))
        image = r.frame(path, seconds)[y0:y1, x0:x1]
        best = None
        for template in templates:
            rgb, mask = template["rgb"], template["mask"]
            score = cv2.matchTemplate(image, rgb, cv2.TM_SQDIFF, mask=mask)
            _, _, (left, top), _ = cv2.minMaxLoc(score)
            h, w = rgb.shape[:2]
            error = float(np.abs(rgb.astype(np.float32)-image[top:top+h, left:left+w])[mask > 0].mean())
            candidate = (error, template["seconds"], left, top, template["pivot"])
            if best is None or candidate[:4] < best[:4]:
                best = candidate
        error, source_seconds, left, top, pivot = best
        ground = [left+x0+pivot[0]+dx, top+y0+pivot[1]+dy]
        row["merchant"] = {"source_template_seconds": source_seconds, "rgb_error": error,
            "ownership_region_world_video": bounds,
            "native_local_ground": [round(n*evidence["scale"]) for n in ground],
            "method": "Independent actual recorded north/west whole-body2D silhouette templates from8120201. Candidate region contains the observed merchant only, excluding all other actors. Source-used front costume is matched through the common whole red-vest/blue-trouser body. Generated art is not an oracle."}
    target.write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")


def measure_beautiful_clan():
    """Match complete original NPC frames, preserving their native UV lookup."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    from PIL import Image
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120101")
    path = r.recording("KHX_fQmiFW4")
    sx, sy = 640/410, 640/423
    measurements = []
    seconds = sorted(set([32.5, 35, 38, 170, 195, 220, 234, 240, 275, 390]
                         + scene["plan"]["dialogue_frame_seconds"]))
    for time in seconds:
        image = r.frame(path, time)[:440]
        names = list(CAST)[:6] if time < 237 else ["Sieghard"]
        if time >= 265:
            names.append("Theobald")
        if time >= 281:
            names.append("Dietlinde")
        actors = []
        for name in names:
            npc = CAST[name]
            sheet = r.native_npc_sheet(npc)
            fw, fh = sheet.shape[1]//4, sheet.shape[0]//4
            best = None
            for pose in range(16):
                x, y = pose % 4*fw, pose//4*fh
                complete = sheet[y:y+fh, x:x+fw]
                template = cv2.resize(complete, None, fx=1.86/sx, fy=1.86/sy,
                                      interpolation=cv2.INTER_LINEAR)
                owner = (template[:, :, 3] > 230).astype(np.uint8)*255
                scores = cv2.matchTemplate(image, template[:, :, :3], cv2.TM_SQDIFF, mask=owner)
                _, _, (left, top), _ = cv2.minMaxLoc(scores)
                h, w = template.shape[:2]
                observed = image[top:top+h, left:left+w]
                error = float(np.abs(template[:, :, :3].astype(np.float32)-observed)[owner > 0].mean())
                found = (error, pose, left, top)
                if best is None or found < best:
                    best = found
            error, pose, x, y = best
            actors.append({"name": name, "npc_id": npc, "pose": pose,
                "direction": pose//4, "video_xy": [x, y], "rgb_error": error,
                "frame_size": [fw, fh], "native_xy": [round(x*sx), round(y*sy)]})
        measurements.append({"seconds": time, "actors": actors})
    target = ROOT/"build/release/beta/r55/scene-8120101-actor-source.json"
    target.write_text(json.dumps({"source": "KHX_fQmiFW4", "viewport": [428, 0, 423, 720],
        "normalized_viewport": [410, 720], "native_scale": [sx, sy],
        "method": "Full original NPC frames matched through their documented native UV lookup. This records poses and observed placement without exporting or separating artwork. Ignacio uses the original116x116 frame.",
        "observations": measurements}, indent=2)+"\n", encoding="utf8")


def generated_asset(name, report, recording):
    path = ROOT/"data/events/art"/name
    if not path.is_file():
        raise ValueError(f"Required authored asset is not ready: {path}")
    return {"path": path.relative_to(ROOT).as_posix(), "name": name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
                "recording": recording, "generation_report": report,
                "limitations": "Generated video-reference recreation. Source framing and small details differ from the recording; not original archive pixels."}}


def register_owned_animation(mission, name, filename, groups, frame_size, content_size,
                             report, recording, limitations, *, pivots=None,
                             pivot_components=None, target_pivot=None, ticks=12, loop=False, alpha_threshold=16,
                             ownership_rgb_max=None, alpha_scale=None, alignment=None, ownership_alpha=None,
                             normalization="uniform"):
    """Bind explicitly reviewed complete2D component ownership to canonical data."""
    import recreate_story_scenes as r
    import cv2
    import numpy as np
    from PIL import Image
    from plan_story_scenes import source_lock
    path = ROOT/"data/events/art"/filename
    raw = path.read_bytes()
    image = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))
    qualified = image[:, :, 3] > alpha_threshold
    if ownership_rgb_max is not None:
        qualified &= image[:, :, :3].max(axis=2) < ownership_rgb_max
    _, labels, stats, _ = cv2.connectedComponentsWithStats(qualified.astype(np.uint8))
    selected = [ident for group in groups for ident in group]
    if pivot_components is not None:
        pivots = []
        yy, xx = np.indices(labels.shape)
        for ident in pivot_components:
            bottom = int(stats[ident, 1]+stats[ident, 3])
            body = (labels == ident) & (yy >= bottom-10)
            weight = image[:, :, 3].astype(float)*body
            pivots.append([float((weight*xx).sum()/weight.sum()), bottom])
    asset = {"path": path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(), "alpha_threshold": alpha_threshold,
        "frame_count": len(groups), "frame_component_groups": groups,
        "components": {str(ident): stats[ident].tolist() for ident in selected},
        "frame_size": frame_size, "content_size": content_size, "normalization": normalization,
        "frame_ticks": ticks, "loop": loop, "bottom_padding": 12,
        "ownership": "Every listed ID is an explicit reviewed complete2D connected body or complete touching ensemble. Detached people/parts are grouped by recorded identity and state, never by row, column or gap partitions.",
        "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
            "recording": recording, "generation_report": report,
            "generation": "The entire source animation, including every motion state, was generated in one native image_gen call through Codex CLI. Whole-sheet correction histories remain explicit in its report.",
            "limitations": limitations}}
    if pivots is not None:
        asset["source_pivots"] = pivots
        asset["target_pivot"] = target_pivot
    if ownership_rgb_max is not None:
        asset["ownership_rgb_max"] = ownership_rgb_max
    if alpha_scale is not None:
        asset["alpha_scale"] = alpha_scale
    if alignment is not None:
        asset["alignment"] = alignment
    if ownership_alpha is not None:
        asset["ownership_alpha"] = ownership_alpha
        # The established exporter applies explicit opacity in its color-owner
        # branch. Limit256 admits every RGB value for alpha-only ownership.
        asset.setdefault("ownership_rgb_max", 256)
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        scene.setdefault("animation_assets", {})[name] = asset
        r.save_source(value)


def prepare_blacksmith_panels(mission):
    """Transfer only individually reviewed Blacksmith source panels."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    if mission not in {"8230101", "8230106", "8230108", "8230201"}:
        raise ValueError("Only the four individually reviewed smithy scenes are prepared here")
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
        pages = {f["seconds"]: f for w in value["sources"]["hoGuJY9k3Xg"]["inspection_windows"]
                 for field in ("stable_text_frames", "unconfirmed_control_frames") for f in w[field]}
        scene["dialogue"] = []
        for second in scene["plan"]["dialogue_frame_seconds"]:
            page = pages[second]
            lines = page["ocr_text"].splitlines()
            name = lines[0]
            line = {"evidence_seconds": second, "display_name": name, "text": " ".join(lines[1:]),
                "provenance": {"source": "hoGuJY9k3Xg", "frame_sha256": page["frame_sha256"],
                    "review": "Every complete actual English panel individually reviewed in "+mission+"-dialogue.png. Source line wraps joined; exact visible wording and punctuation retained."}}
            if name == "Ignacio":
                line["actor_npc_id"] = 100010000
            else:
                line["native_teller"] = True
            scene["dialogue"].append(line)
        scene["actors"] = [{"name": "Ignacio", "npc_id": 100010000, "npc_asset": "npc100010000.png",
            "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT=100010000",
                           "data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_100010000"]}]
        scene["authoring_progress"] = {"dialogue": "All complete actual English panels individually visually reviewed.",
            "runtime": "Original large Ignacio and complete source-specific smithy/actions being integrated."}
        r.save_source(value)


def graphic(event_id, atlas, name, source, sha, xy, size, *, visible=True, layer=3, animation=None):
    setting, pattern, interval = animation or (0, 0, 0)
    return {"event_id": event_id, "event_kind": 0, "xy": xy,
        "image": {"atlas_id": atlas, "name": name, **source, "sha256": sha,
            "event_fields": [*size, 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, setting, pattern, interval, 0, layer, int(visible), 0).hex(),
            "page_flags_hex": "00000000"}}


def native_beautiful_clan(value):
    """Camp conversation, narrated memory, siblings' reveals and joint rally."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120101")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene.get("dialogue", [])) != 41:
        raise ValueError("All41 reviewed source dialogue pages are required")
    report_dir = "build/release/beta/r55/"
    camp = generated_asset("8120101-camp-background.png", report_dir+"scene-8120101-camp-generated-art.json", "KHX_fQmiFW4:31.75-237")
    salon = generated_asset("8120101-salon-background.png", report_dir+"scene-8120101-salon-generated-art.json", "KHX_fQmiFW4:237-392.25")
    spot = generated_asset("8120101-salon-spotlight.png", report_dir+"scene-8120101-spotlight-generation.json", "KHX_fQmiFW4:240-298,383-390")
    flame = scene["animation_assets"]["campfire"]
    strip = r.generated_animation_strip(flame, direction_rows=1)
    light = graphic(200010, 30010, "scene_8120101_spotlight.png", {"source": spot["path"]},
                    spot["sha256"], [900, 0], [640, 666], visible=False, layer=2)
    fire = graphic(200009, 30009, "scene_8120101_campfire.png",
        {"generated_strip": {"animation": "campfire", "direction_rows": 1}},
        hashlib.sha256(strip).hexdigest(), [146, 122], flame["frame_size"],
        animation=[1, 8, flame["frame_ticks"]])
    observation = json.loads((ROOT/report_dir/"scene-8120101-actor-source.json").read_text(encoding="utf8"))
    observed = {entry["seconds"]: {a["name"]: a for a in entry["actors"]} for entry in observation["observations"]}
    ids = {name: 200001+index for index, name in enumerate(CAST)}
    # The32.5-second frame is still under the opening fade. Use the first
    # clear ensemble at35seconds rather than its unreliable dark template fits.
    initial = observed[35]
    actors = []
    state = {}
    for name, npc in CAST.items():
        source = initial.get(name, observed[268.375].get(name, observed[285.0].get(name)))
        xy = list(source["native_xy"])
        if name in ("Theobald", "Dietlinde"):
            xy[0] += 900
        actor = {"event_id": ids[name], "npc_id": int(npc), "xy": xy,
                 "layer": 3, "initial_visible": name not in ("Theobald", "Dietlinde")}
        if name == "Ignacio":
            actor["event_fields"] = [116, 116, 23, 52, 58, 58, 186]
        actors.append(actor)
        state[name] = {"xy": xy, "direction": source["direction"]}
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la302_dungeon_forest1.acb")
    for name in initial:
        script.face(ids[name], initial[name]["direction"], wait=False)

    def synchronize(seconds, *, memory=False):
        for name, pose in observed[seconds].items():
            if pose["rgb_error"] > 50:
                raise ValueError(f"Unresolved original actor pose: {seconds} {name}")
            xy = list(pose["native_xy"])
            if memory:
                xy[0] += 900
            if name in ("Theobald", "Dietlinde") and seconds in (268.375, 285.0):
                script.move(ids[name], xy[0], xy[1]+180, 0)
                script.visible(ids[name], True)
                script.move(ids[name], *xy, 2)
            elif max(abs(xy[i]-state[name]["xy"][i]) for i in range(2)) > 12:
                script.move(ids[name], *xy, 2, wait=False)
            script.face(ids[name], pose["direction"], wait=False)
            state[name] = {"xy": xy, "direction": pose["direction"]}
        script.add(1)

    for index, line in enumerate(scene["dialogue"]):
        if index == 16:
            script.music("la308_dungeon_way1.acb")
        if index == 24:
            script.add(87)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            for name in list(CAST)[:6]:
                script.visible(ids[name], False)
            script.visible(200009, False)
            script.camera(1220, 568)
            script.move(ids["Sieghard"], observed[251.875]["Sieghard"]["native_xy"][0]+900,
                        observed[251.875]["Sieghard"]["native_xy"][1], 0)
            script.visible(ids["Sieghard"], True)
            script.visible(200010, True)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        if index == 30:
            script.visible(200010, False)
        if index == 39:
            script.visible(200010, True)
        if index == 26:
            script.music("la212_la2_a004_town_O.acb")
        synchronize(line["evidence_seconds"], memory=index >= 24)
        script.say(index)
    script.pause(45)
    textures = [camp, salon]
    objects = [{"name": label, "texture": asset["sha256"], "provenance": asset["provenance"],
        "parts": [{"rectangle": [0, 0, 640, 666], "translation": [x, 0],
                   "scale_percent": 100, "layer": 1}]}
        for label, asset, x in (("present-day forest camp", camp, 0), ("family salon", salon, 900))]
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "room_id": 0, "start_position": [0, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [28, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(28)],
        "objects": objects, "actors": [*actors, fire, light], **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:31.75-392.25", "lighting_layer": LIGHTING_BEHIND_ACTORS, "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All41 complete original English pages visually checked. Original descriptive and combined speaker labels retained through scene-local native tellers.",
            "actors": "Eight existing Exvius NPC master records and complete original NPC assets. Separate present camp and family memory. Original116px Ignacio dimensions come from F_NPC_MST7DTnc2Lt. The proven23,52,58,58 collision rectangle is unchanged, per pinned getDispWidth0x1fc6450/getDispHeight0x1fc6468 and the seven-short event reader. Measured source actor poses and camera-area transfer are in scene-8120101-actor-source.json.",
            "effects": "Single-call complete eight-frame campfire and smoke loop. Warm salon spotlight is a separate transparent native graphic, visible during the recorded introductions and final rally. Generated sources and defects are explicit.",
            "scenery": "Two complete individually generated scene backdrops from the actual retained video stills. No artwork partitions. Camp-to-memory transfer occurs under the native fade.",
            "limitations": "Reconstructed native choreography connects measured source placements. Generated scenery/light and flame differ in small details from the original recording. Playback remains unverified.",
            "music": "Silent original HCA/PCM matching, scene-8120101-music-source.json: forest400302correlations0.696at42and0.726at80; way400308correlation0.787at205with source cue start172.943, after the I apologize page. Memory opening has no accepted BGM match; native87stops the camp cue under transition. Town400212correlation0.982at273gives source cue start263.068, before Theobald's entrance. All working banks unchanged. No playback, volume change or emitted audio.",
            "termination": "Standard native op24/op67/op4/op92 completion after final fade. No battle or reward substitute."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["authoring_progress"]["runtime"] = "Native source authored. Compilation, staging, cumulative headless and phone playback pending."
    scene["status"] = "Native A Beautiful Clan authored with41 pages, eight original NPCs, separate camp and salon areas, full fire loop, spotlight and normal completion. Playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120101")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_ingenius_viewpoint(value):
    """Inherited weapons, the shield reveal, mirror glint and sibling approval."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120107")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene.get("dialogue", [])) != 20:
        raise ValueError("All20 reviewed original dialogue panels are required")
    bg = generated_asset("8120107-storeroom-background.png",
        "build/release/beta/r55/scene-8120107-storeroom-generated-art.json", "KHX_fQmiFW4:679-876.75")
    asset = scene["animation_assets"]["shield_presentation"]
    if asset["provenance"]["generation_report"].endswith("shield-generation.json"):
        raise ValueError("The rejected round-shield animation must not be used")
    frames = r.generated_animation_frames(asset)
    measured = json.loads((ROOT/"build/release/beta/r55/scene-8120107-actor-source.json").read_text(encoding="utf8"))
    poses = {e["seconds"]: {a["name"]: a for a in e["actors"]} for e in measured["observations"]}
    ids = {"Sieghard": 200001, "Theobald": 200002, "Dietlinde": 200003}
    state = {name: {"xy": list(pose["native_xy"]), "direction": pose["direction"]}
             for name, pose in poses[686.5].items()}
    actors = [{"event_id": ids[name], "npc_id": int(CAST[name]),
               "xy": state[name]["xy"], "layer": 3} for name in ids]
    pivot_source = json.loads((ROOT/"build/release/beta/r55/scene-8120107-shield-pivot-source.json").read_text(encoding="utf8"))
    pivots = pivot_source["exported_contact_shadow_centroids"]
    for index, frame in enumerate(frames):
        px, py = pivots[index]["ground_pivot"]
        shield_xy = [262+round(53.01-px), 347+round(106.02-py)]
        actors.append(graphic(200004+index, 30004+index,
            f"scene_8120107_shield_{index:02}.png",
            {"generated_frame": {"animation": "shield_presentation", "index": index}},
            hashlib.sha256(frame).hexdigest(), shield_xy, asset["frame_size"], visible=False))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la212_la2_a004_town_O.acb")
    for name in ids:
        script.face(ids[name], state[name]["direction"], wait=False)
    active = None

    def shield(index):
        nonlocal active
        if active is not None:
            script.visible(200004+active, False)
        script.visible(200001, False)
        script.visible(200004+index, True)
        active = index

    def present(*, flash=False):
        for index in range(12):
            shield(index)
            script.pause(asset["frame_ticks"])
            if index == 6 and flash:
                # Pinned1033 opcode14: type, RGB, speed and effect type.
                script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
                script.add(14, bytes.fromhex("00ffffff0303"), wait=True)

    for index, line in enumerate(scene["dialogue"]):
        if index == 6:
            script.add(87)
        if index == 8:
            script.music("la102_event_gathering.acb")
            present(flash=True)
        seconds = line["evidence_seconds"]
        for name, pose in poses[seconds].items():
            if name == "Sieghard" and index >= 8:
                # His generated full pose replaces the source's shield pose.
                # A partial match to the unarmed sheet cannot move the actor.
                continue
            xy = pose["native_xy"]
            if max(abs(xy[k]-state[name]["xy"][k]) for k in (0, 1)) > 12:
                script.move(ids[name], *xy, 2, wait=False)
            script.face(ids[name], pose["direction"], wait=False)
            state[name] = {"xy": list(xy), "direction": pose["direction"]}
        script.add(1)
        if index == 12:
            # The source lowers his shield while stating his resolve.
            shield(3)
        elif index == 13:
            present()
        elif index == 14:
            shield(8)
        elif index == 15:
            shield(11)
        script.say(index)
    script.pause(45)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 1, "start_position": [1, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete family storeroom", "texture": bg["sha256"],
            "provenance": bg["provenance"], "parts": [{"rectangle": [0, 0, 640, 687],
                "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:679-876.75", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All20complete original English panels visually checked. Original chose and waver.There retained. H-how corrected against actual visible text.",
            "scenery": "Individual complete storeroom recreation with all eight original chest positions/states. Single native image_gen call through Codex CLI; report explicitly records generated differences and slight edge loss.",
            "camera": "Fixed original composition established independently by436-583 background feature inliers for every panel, translation below0.07source pixels. No camera pan invented.",
            "actors": "Three original NPC master records and full sheets. Source-matched northern step, sibling recoil, separate approaches and approval turns are recorded in scene-8120107-actor-source.json. The raised-shield pose uses separately generated whole-body artwork, not a displaced unarmed-template fit.",
            "shield": "All12complete corrected poses generated together in one native whole-sheet call, full2D silhouette ownership. The first round-shield attempt was rejected. Current tall pale gray/tan kite follows the enlarged807.538source frame, with explicit remaining finial/pixel differences.",
            "pivot": "Original full58px figure whole alpha/shadow ground pivot28.5,57 at1.86scale gives53.01,106.02. Actual exported full alpha bottoms vary127-130pixels. Each complete graphic uses its measured contact-shadow horizontal centroid and full alpha bottom, keeping its own ground pivot on the original actor baseline. Exact per-frame evidence is in scene-8120107-shield-pivot-source.json; no nominal canvas margin was substituted for visible placement.",
            "flash": "Native1033 opcode14 type/RGB/speed/effect payloads01ffffff0303 and00ffffff0303 implement the source bright reveal without generated full-screen artwork.",
            "music": "Silent original HCA/PCM matching, scene-8120107-music-source.json: town400212correlation0.882at686. The745window has no accepted music match during the decision pause. Gathering400102correlation0.957at758gives source cue start749.096during shield reveal, with independent0.858at810and0.947at860. Native87stops the opening cue before the decision and gathering begins at the reveal. Working banks unchanged, no playback or volume changes.",
            "termination": "Normal native op24/op67/op4/op92 after final sibling approval and fade. No source, version, rewards or progression IDs substituted."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native Ingenius Viewpoint authored with20pages, three original actors, complete storeroom, twelve whole shield poses, reveal flash, recoil and approval. Compilation and playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback remain pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120107")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_incident(value):
    """The theft complaint, promise, brother's entrance and shared declaration."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120201")
    if len(scene.get("dialogue", [])) != 16:
        raise ValueError("The16 complete source panels must be authored first")
    bg = generated_asset("8120201-reception-background.png",
        "build/release/beta/r55/scene-8120201-reception-generated-art.json", "KHX_fQmiFW4:942.25-1076.375")
    spotlight = generated_asset("8120101-salon-spotlight.png",
        "build/release/beta/r55/scene-8120101-spotlight-generation.json", "KHX_fQmiFW4:240-298,383-390")
    asset = scene["animation_assets"]["local_merchant"]
    frames = r.generated_animation_frames(asset)
    source = json.loads((ROOT/"build/release/beta/r55/scene-8120201-actor-source.json").read_text(encoding="utf8"))
    observations = {e["seconds"]: e for e in source["observations"]}
    first = observations[957.625]
    original = {a["name"]: a for a in first["actors"]}
    ground = list(first["merchant"]["native_ground_pivot"])
    xy = [ground[0]-42, ground[1]-116]
    actors = [{"event_id": 200001, "npc_id": int(CAST["Theobald"]),
               "xy": original["Theobald"]["native_xy"], "layer": 3},
              {"event_id": 200002, "npc_id": int(CAST["Sieghard"]),
               "xy": [760, 347], "layer": 3, "initial_visible": False}]
    specs = [(200003, "merchant_north_idle", [0], False, True),
             (200004, "merchant_north_walk", [0, 1, 2, 3], True, False),
             (200005, "merchant_west_idle", [8], False, False),
             (200006, "merchant_west_walk", [8, 9, 10, 11], True, False)]
    for ident, name, indices, walk, shown in specs:
        strip = r.generated_animation_strip(asset, [frames[i] for i in indices], direction_rows=4)
        actors.append(graphic(ident, 30000+ident-200000, f"scene_8120201_{name}.png",
            {"generated_strip": {"animation": "local_merchant", "frame_indices": indices, "direction_rows": 4}},
            hashlib.sha256(strip).hexdigest(), xy, asset["frame_size"], visible=shown,
            animation=[1, 4, asset["frame_ticks"]] if walk else None))
    actors.append(graphic(200007, 30007, "scene_8120201_spotlight.png", {"source": spotlight["path"]},
        spotlight["sha256"], [-1, 137], [640, 666], visible=False, layer=2))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la212_la2_a004_town_O.acb")
    script.face(200001, 0)
    noble_state = {"Theobald": list(original["Theobald"]["native_xy"])}
    merchant_active = 200003

    def merchant(target, direction):
        nonlocal merchant_active, ground
        target = list(target)
        for axis in range(2):
            if abs(target[axis]-ground[axis]) < 8:
                target[axis] = ground[axis]
        idle, walk = (200003, 200004) if direction == 1 else (200005, 200006)
        if target == ground and merchant_active == idle:
            return
        script.visible(merchant_active, False)
        if target != ground:
            script.move(walk, ground[0]-42, ground[1]-116, 0, wait=False)
            script.visible(walk, True)
            script.move(walk, target[0]-42, target[1]-116, 2)
            script.visible(walk, False)
        script.move(idle, target[0]-42, target[1]-116, 0, wait=False)
        script.visible(idle, True)
        merchant_active, ground = idle, target

    for index, line in enumerate(scene["dialogue"]):
        seconds = line["evidence_seconds"]
        observed = observations[seconds]
        if index == 11:
            # Sieghard enters from the recorded eastern passage.
            script.visible(200002, True)
            script.move(200002, 348, 347, 2)
            noble_state["Sieghard"] = [348, 347]
        if index == 14:
            script.visible(200007, True)
        for pose in observed["actors"]:
            name, target = pose["name"], pose["native_xy"]
            if name not in noble_state:
                continue
            ident = 200001 if name == "Theobald" else 200002
            if max(abs(target[k]-noble_state[name][k]) for k in (0, 1)) > 12:
                script.move(ident, *target, 2, wait=False)
            script.face(ident, pose["direction"], wait=False)
            noble_state[name] = list(target)
        m = observed["merchant"]
        merchant(m["native_ground_pivot"], m.get("direction", 1 if seconds < 1040 else 2))
        script.add(1)
        script.say(index)
    script.pause(45)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 2, "start_position": [2, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete arched reception corridor", "texture": bg["sha256"],
            "provenance": bg["provenance"], "parts": [{"rectangle": [0, 0, 640, 687],
                "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:942.25-1076.375", "lighting_layer": LIGHTING_BEHIND_ACTORS, "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "16 complete source panels visually checked. A zero-duration typing fragment at1022.875is retained as rejected evidence, not invented as another page. Local Merchant and Theobald & Sieghard use exact standard native teller labels, without invented master IDs.",
            "scenery": "One individually generated whole arched red-carpet corridor, distinctly different from the earlier balcony salon. Explicit source/tool provenance and generated differences retained.",
            "camera": "Original fixed composition independently established by206-340 static background feature inliers through the ordinary-lit pages, with translation below0.07px. Final source spotlight changes illumination without a camera cut.",
            "merchant": "Source-used north and west full walk/idle poses come from one complete corrected16-frame generation. Only those eight actual direction frames are packaged. Corrected north boots alternate; north arm swing is restrained. The unused incorrect east direction is not integrated. Full2D body/shadow ownership and actual recorded ground coordinates are independent of generated art. No NPC master was invented or reassigned.",
            "staging": "Merchant is already below Theobald when the source fade opens, so no unobserved approach is added. Theobald steps south, turns north during his declaration and back to the merchant. Merchant makes the recorded northern thank-you step, then turns and walks west. Sieghard enters from the eastern passage. The brothers settle side by side for their shared declaration while the merchant thinks aside.",
            "positions": "Exact original noble templates and complete merchant difference-silhouette ground positions are in scene-8120201-actor-source.json. Tiny one-to-three native pixel shadow-centroid variation is not treated as movement. Later noble footprints are excluded by the actual carpet revealed in the early recording, with rejected composite-background fits retained.",
            "spotlight": "Reuses the source-matched complete native spotlight already generated for8120101, translated minus1,+137native pixels to the recorded lower ellipse around the two nobles. Original source centers approximately212,255of423px and205,335of410normalized pixels establish the offset. Its generated warmth/diffusion limitations remain explicit.",
            "music": "Existing original BGM400212, la212_la2_a004_town_O.acb, unchanged. Silent original HCA/PCM matching is0.978at1000in scene-8120201-music-source.json, independently confirming the actual recorded town cue. No playback or volume changes.",
            "termination": "Final merchant aside remains in the original dialogue window, then native fade and normal op24/op67/op4/op92 completion. No unobserved full departure walk or battle is inserted."}}
    scene["status"] = "Native The Incident authored with16complete pages, original nobles, full north/west Merchant motion, distinct reception hall, joint spotlight declaration and normal completion. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120201")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_magnificent_resolution(value):
    """The shop deduction, canal assembly, confession and threatened arrest."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120206")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 31:
        raise ValueError("All31 complete recorded panels are required")
    reports = "build/release/beta/r55/"
    shop = generated_asset("8120206-shop-background.png", reports+"scene-8120206-shop-generated-art.json", "KHX_fQmiFW4:1323.625-1385")
    base = generated_asset("8120206-canal-base.png", reports+"scene-8120206-canal-generated-art.json", "KHX_fQmiFW4:1390-1632")
    canal = generated_asset("8120206-canal-background.png", reports+"scene-8120206-canal-foreground-generation.json", "KHX_fQmiFW4:1390-1632")
    incident = next(s for s in value["scenes"] if s["mission_id"] == "8120201")
    scene["animation_assets"]["local_merchant"] = incident["animation_assets"]["local_merchant"]
    assets = scene["animation_assets"]
    actors = [{"event_id": 200001, "npc_id": int(CAST["Theobald"]), "xy": [463, 376], "layer": 3},
              {"event_id": 200002, "npc_id": int(CAST["Sieghard"]), "xy": [547, 435], "layer": 3}]
    next_id = 200003
    variants = {}

    def sprite(group, label, indices, xy, *, shown=False, animated=False, layer=3, rows=4):
        nonlocal next_id
        ident = next_id
        next_id += 1
        asset = assets[group]
        frames = r.generated_animation_frames(asset)
        strip = r.generated_animation_strip(asset, [frames[i] for i in indices], direction_rows=rows)
        actors.append(graphic(ident, 31000+ident-200000, f"scene_8120206_{label}.png",
            {"generated_strip": {"animation": group, "frame_indices": indices, "direction_rows": rows}},
            hashlib.sha256(strip).hexdigest(), list(xy), asset["frame_size"], visible=shown,
            layer=layer, animation=[1, len(indices), asset["frame_ticks"]] if animated else None))
        variants[label] = ident
        return ident

    for direction, indices in {"north": [0, 1, 2, 3], "south": [4, 5, 6, 7], "west": [8, 9, 10, 11]}.items():
        sprite("local_merchant", "merchant_"+direction, [indices[0]], [503, 482], shown=direction == "north")
        sprite("local_merchant", "merchant_"+direction+"_walk", indices, [503, 482], animated=True)
    sprite("water", "water", [0, 1, 2, 3], [1076, 121], shown=True, animated=True, layer=1, rows=1)
    for group, xy in (("crowd_left", [1100, 551]), ("crowd_center", [1358, 598]), ("crowd_right", [1403, 551])):
        for phase in range(2):
            sprite(group, group+str(phase), [phase], xy)
    for direction, indices in {"south": [0, 1, 2, 3], "north": [4, 5, 6, 7]}.items():
        sprite("culprit", "culprit_"+direction, [indices[0]], [1401, 797])
        sprite("culprit", "culprit_"+direction+"_walk", indices, [1401, 797], animated=True)
    for direction, indices in {"north": [0, 1, 2, 3], "south": [4, 5, 6, 7], "west": [8, 9, 10, 11], "east": [12, 13, 14, 15]}.items():
        sprite("accomplice", "accomplice_"+direction, [indices[0]], [1292, 534])
        if direction != "east":
            sprite("accomplice", "accomplice_"+direction+"_walk", indices, [1292, 534], animated=True)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([548, 568])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 1)
    script.face(200002, 1)
    active = {"merchant": "merchant_north"}
    grounds = {"merchant": [545, 598], "culprit": [1443, 893], "accomplice": [1334, 630]}

    def person(group, direction, ground, *, moving=False, speed=2):
        ground = list(ground)
        pivot = assets["local_merchant" if group == "merchant" else group]["target_pivot"]
        old = active.get(group)
        if old:
            script.visible(variants[old], False)
        key = group+"_"+direction
        if moving and ground != grounds[group]:
            walk = variants[key+"_walk"]
            script.move(walk, grounds[group][0]-pivot[0], grounds[group][1]-pivot[1], 0, wait=False)
            script.visible(walk, True)
            script.move(walk, ground[0]-pivot[0], ground[1]-pivot[1], speed)
            script.visible(walk, False)
        ident = variants[key]
        script.move(ident, ground[0]-pivot[0], ground[1]-pivot[1], 0, wait=False)
        script.visible(ident, True)
        active[group], grounds[group] = key, ground

    for index in range(31):
        if index == 1:
            script.camera(320, 568, 2)
            script.move(200001, 176, 259, 2)
        elif index == 3:
            script.move(200001, 234, 287, 2)
            script.face(200001, 0)
            script.face(200002, 2)
        elif index == 4:
            script.camera(434, 568, 2, wait=False)
            person("merchant", "west", [372, 396], moving=True)
            script.move(200002, 522, 346, 2)
        elif index == 5:
            script.music("la317_dungeon_ruins1.acb")
            script.move(200002, 433, 346, 2)
        elif index == 9:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.camera(1420, 568)
            script.move(200001, 1362, 406, 0, wait=False)
            script.move(200002, 1476, 406, 0, wait=False)
            script.face(200001, 0, wait=False)
            script.face(200002, 0, wait=False)
            person("merchant", "south", [1301, 511])
            person("culprit", "south", [1443, 893])
            person("accomplice", "north", [1334, 630])
            for group in ("crowd_left", "crowd_center", "crowd_right"):
                script.visible(variants[group+"0"], True)
            script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 10:
            script.move(200001, 1362, 436, 2)
        elif index == 12:
            script.camera(1420, 863, 2)
        elif index == 16:
            person("accomplice", "south", grounds["accomplice"])
            for group in ("crowd_left", "crowd_center", "crowd_right"):
                script.visible(variants[group+"0"], False)
                script.visible(variants[group+"1"], True)
        elif index == 17:
            script.music("la212_la2_a004_town_O.acb")
            script.camera(1420, 686, 2, wait=False)
            script.move(variants["crowd_left1"], 1070, 551, 2, wait=False)
            script.move(variants["crowd_right1"], 1433, 551, 2, wait=False)
            person("accomplice", "west", [1274, 630], moving=True)
            person("accomplice", "east", [1274, 630])
            person("culprit", "north", [1415, 796], moving=True)
        elif index == 27:
            person("culprit", "north", [1415, 650], moving=True)
        elif index == 28:
            script.music("la006_battle_normalboss.acb")
        elif index == 29:
            script.move(200001, 1362, 376, 2)
        elif index == 30:
            script.move(200002, 1390, 435, 2)
        script.say(index)
    script.pause(45)
    scene["authored_textures"] = [shop, base, canal]
    scene["native"] = {"format_version": 1033, "room_id": 3, "start_position": [3, 9, 9],
        "camera_origin": [0, 0], "camera_target": [548, 568], "dimensions": [31, 27],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(27) for x in range(31)],
        "objects": [{"name": label, "texture": asset["sha256"], "provenance": asset["provenance"],
            "parts": [{"rectangle": [0, 0, *size], "translation": xy, "scale_percent": 100, "layer": layer}]}
            for label, asset, size, xy, layer in (("complete shop", shop, [869, 684], [0, 0], 0),
                ("opaque canal base", base, [640, 979], [1100, 0], 0),
                ("canal bank and bridge foreground", canal, [640, 979], [1100, 0], 2))],
        "actors": actors, "common_resource_ids": ["5111001"], **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:1323.625-1534.5", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "31complete original English panels individually visually checked. The1327typing fragment is excluded, the1420???speaker and complete parenthesis are retained, and the source word tellers is unchanged. Normal native opcode8 dialogue and exact source descriptive teller labels.",
            "camera": "Independent original background-feature registrations in scene-8120206-camera-source.json establish the shop horizontal travel, real scene fade and canal downward then upward camera pans. Two separate camera areas occupy the same room. Native31x27cells include the known640x1385full-window baseline extent.",
            "scenery": "Individual whole shop and canal generated directly from retained video through native image_gen via Codex CLI. Canal has original generated opaque RGB base at layer0, animated water layer1, whole generated foreground with complete connected water opening transparent at layer2, and actors layer3. GL9 original drawObject z=12+3*layer establishes this order. Artwork source, alpha operation and explicit remaining generated detail differences are in the named reports.",
            "actors": "Original Exvius Theobald and Sieghard master IDs and sheets are retained. Original frame template positions and rejected lighting/crowd false matches are in scene-8120206-actor-source.json. Merchant costume and source positions are reused from the earlier recorded same character. No master is invented for generic suspects or extras.",
            "crowd": "One whole animation generation contains both observed ensemble states, followed by one whole-source correction. Explicit complete2D component groups own all15people in each state, including touching same-state groups. Actual central green-hat crouch is preserved and its own complete ground pivot corrects generated baseline drift. Left and right seven-person groups spread outward about30native pixels during the source upward pan. Their two observed states translate as complete ensembles; ungenerated intermediate footfalls are not represented as source-exact motion.",
            "suspects": "Each entire costume animation was generated in one native call. Complete2D silhouette ownership and actual alpha contact pivots are retained. Culprit faces north and approaches the nobles in two recorded stages. Accomplice turns south for the confession, steps west and faces east. Defective unused east walking frames are not packaged. Initial partly occluded Accomplice ground uses the later visible same-world baseline. Source crop occlusion and generated costume/pixel differences remain explicit.",
            "sunlight": "Exact proven native1033opcode85 map_effect.ssbp sunbeam/anime payload.1102is the native effect type, not a master ID. Explicit existing common resource5111001 supplies data/client/files/common_lang/sd/common/Ver26_mapEffect1_common_tutorial.cpk, mounted by the serialized map dependency writer. No working bank or shared table is edited by this author.",
            "music": "Silent original HCA/PCM comparisons in scene-8120206-music-source.json confirm Forest400302at1330(.965), Ruins400317at1360(.957), Town400212after1454.922and Boss400006after1514.59(.749at1524). Existing working banks remain unchanged. Native cue transitions follow these recorded moments.",
            "termination": "Source ends with Sieghard accepting the arrest request, followed by fade and normal op24/op67/op4/op92. No battle or unobserved arrest is inserted into this scene."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native Magnificent Resolution authored with31complete panels, shop deduction, canal assembly, fifteen reacting extras, animated water, sunlight, confession and threatened arrest. Compilation/playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120206")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_sibling_triumph(value):
    """Arrest escort exits east, then merchant thanks and sibling praise."""
    import copy
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120208")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "8120206")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 5:
        raise ValueError("Five original complete panels are required")
    for name in ("culprit_east", "accomplice_east"):
        if name not in scene.get("animation_assets", {}):
            raise ValueError(f"Required whole exit animation is not ready: {name}")
    assets = {**copy.deepcopy(previous["animation_assets"]), **scene["animation_assets"]}
    scene["animation_assets"] = assets
    native = copy.deepcopy(previous["native"])
    native.pop("bound_resources", None)
    native["room_id"] = 4
    native["start_position"] = [4, 24, 11]
    native["camera_target"] = [1420, 686]
    # Keep this existing generated room's25rows when reusing the preceding
    # scene, whose deeper camera now requires27rows. No room shrink occurs.
    native["dimensions"] = [31, 25]
    native["terrain"] = [{"xy": [x, y], "layers": [None]*5} for y in range(25) for x in range(31)]
    native["objects"] = [o for o in native["objects"] if o["name"] != "complete shop"]
    scene["authored_textures"] = [a for a in previous["authored_textures"] if "shop" not in a["name"]]
    actors = native["actors"]
    ids = {}
    for actor in actors:
        if "image" not in actor:
            actor["xy"] = [1362, 376] if actor["event_id"] == 200001 else [1390, 435]
            continue
        label = actor["image"]["name"].removeprefix("scene_8120206_").removesuffix(".png")
        ids[label] = actor["event_id"]
        shown = label in ("water", "merchant_south", "culprit_north", "accomplice_east", "crowd_left1", "crowd_center1", "crowd_right1")
        fields = bytearray.fromhex(actor["image"]["page_image_hex"])
        fields[9] = int(shown)
        actor["image"]["page_image_hex"] = fields.hex()
        if label == "merchant_south":
            actor["xy"] = [1259, 395]
        elif label == "culprit_north":
            actor["xy"] = [1373, 554]
        elif label == "accomplice_east":
            actor["xy"] = [1232, 534]
        elif label == "crowd_left1":
            actor["xy"] = [1070, 551]
        elif label == "crowd_right1":
            actor["xy"] = [1433, 551]
    cannon = max(a["event_id"] for a in actors)+1
    actors.append({"event_id": cannon, "npc_id": 100016500, "xy": [1810, 524], "layer": 3, "initial_visible": False})
    exit_ids = {}
    for index, name in enumerate(("culprit_east", "accomplice_east")):
        asset = assets[name]
        strip = r.generated_animation_strip(asset, direction_rows=4)
        ident = cannon+1+index
        xy = [1373, 554] if name == "culprit_east" else [1232, 534]
        actors.append(graphic(ident, 32001+index, f"scene_8120208_{name}.png",
            {"generated_strip": {"animation": name, "direction_rows": 4}},
            hashlib.sha256(strip).hexdigest(), xy, asset["frame_size"], visible=False,
            animation=[1, 4, asset["frame_ticks"]]))
        exit_ids[name] = ident
    merchant_asset = assets["local_merchant"]
    merchant_frames = r.generated_animation_frames(merchant_asset)
    merchant_strip = r.generated_animation_strip(merchant_asset, [merchant_frames[12]], direction_rows=4)
    merchant_east = cannon+3
    actors.append(graphic(merchant_east, 32003, "scene_8120208_merchant_east_idle.png",
        {"generated_strip": {"animation": "local_merchant", "frame_indices": [12], "direction_rows": 4}},
        hashlib.sha256(merchant_strip).hexdigest(), [1287, 506], merchant_asset["frame_size"], visible=False))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([1420, 686])
    script.music("la317_dungeon_ruins1.acb")
    script.face(200001, 0)
    script.face(200002, 0)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.say(0)
    script.say(1)
    script.visible(cannon, True)
    script.face(cannon, 2, wait=False)
    script.move(cannon, 1430, 524, 3)
    script.face(cannon, 3)
    script.move(cannon, 1810, 524, 3, wait=False)
    script.visible(ids["culprit_north"], False)
    script.visible(exit_ids["culprit_east"], True)
    script.move(exit_ids["culprit_east"], 1790, 554, 3, wait=False)
    script.visible(ids["accomplice_east"], False)
    script.visible(exit_ids["accomplice_east"], True)
    script.move(exit_ids["accomplice_east"], 1780, 534, 3)
    script.visible(cannon, False)
    for ident in exit_ids.values():
        script.visible(ident, False)
    script.pause(30)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for group in ("crowd_left1", "crowd_center1", "crowd_right1"):
        script.visible(ids[group], False)
    script.move(200001, 1362, 494, 0, wait=False)
    script.move(200002, 1418, 524, 0, wait=False)
    script.move(ids["merchant_south"], 1287, 506, 0, wait=False)
    script.visible(ids["merchant_south"], False)
    script.visible(merchant_east, True)
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.music("la212_la2_a004_town_O.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.say(2)
    script.face(200001, 3)
    script.say(3)
    script.say(4)
    script.pause(45)
    native.update(script.finish())
    native["provenance"] = {"source": "KHX_fQmiFW4:1572.625-1632",
        "dialogue": "All five complete original English panels visually checked, including the Accomplice omitted by the draft cast. Generic labels use scene-local native tellers and normal opcode8 windows.",
        "setting": "Same complete canal, opaque base, full generated water animation and transparent bank/bridge foreground as the immediately preceding scene. Same downward camera origin75.6normalized pixels, native118, at camera1420,686. Fifteen existing crowd extras retain their reacted identities and spread positions.",
        "escort": "Original existing Exvius NPC100016500Cannon matches the pale hat, teal hair and dark robe of the source escort. Actual1593.406original whole-sheet template match pose14, source224,260, RGB error30.702. Earlier/later high-error background fits are rejected in scene-8120208-actor-source.json. Source1589-1599.5inspection explicitly shows her entry from the right, approach, turnaround and eastward exit followed by both suspects. No master is invented.",
        "suspects": "Both suspects remain upright in the actual source; draft prone-pose instruction rejected. Complete east walk cycles were each generated in one native call with explicit source provenance, using complete2D silhouette ownership. Accomplice whole-source correction preserves distinct opposing arm phases; anatomical leading-leg ownership remains visually ambiguous in its small profile and is explicitly recorded in the correction report. Native paths preserve the three actors' separate eastward departure rather than treating the whole crowd as leaving.",
        "fade": "Source1600.375-1602.625fade clears the crowd and repositions the original nobles and Merchant. Those fifteen extras are hidden only under black; no unobserved departure route is fabricated.",
        "positions": "Original actor template evidence in scene-8120208-actor-source.json. Theobald's lighting-induced false crowd fits at1582/1593are rejected in favor of the stationary source location independently clear at1587/1598. Final original top-lefts are262,494and318,524, before canal offset1100. Merchant visible shadow ground approximately229,622. Generated pose ground pivots use actual complete alpha ownership.",
        "sunlight": "Exact proven native85sunbeam command with explicit existing Ver26common dependency5111001 retained from previous scene. Layer0opaque base, layer1water, layer2foreground and layer3actors follow pinned GL9z=12+3*layer.",
        "music": "Silent original PCM comparison scene-8120208-music-source.json confirms Ruins400317correlation0.969at1577and0.820at1590, then Town4002120.655at1612and0.852at1625. Source town cue begins1605.92after the internal fade. Existing working banks unchanged.",
        "termination": "Final mutual praise remains in standard native dialogue, followed by fade and normal op24/op67/op4/op92. No battle, rewards or other scene progression substituted."}
    if retained_binding:
        native["bound_resources"] = retained_binding
    scene["native"] = native
    scene["status"] = "Native Sibling Triumph authored with five original panels, original Cannon escort, two suspects' eastward departure, actual internal fade and final merchant thanks/sibling praise. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120208")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_dietlinde_proclamation(value):
    """Petition, Dietlinde's close approach, apology and the siblings' stroll."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120301")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 20:
        raise ValueError("Twenty complete source panels are required")
    bg = generated_asset("8120301-reception-left-extension.png",
        "build/release/beta/r55/scene-8120301-reception-generation.json", "KHX_fQmiFW4:1683-1841.25")
    spotlight = generated_asset("8120101-salon-spotlight.png",
        "build/release/beta/r55/scene-8120101-spotlight-generation.json", "KHX_fQmiFW4:240-298,383-390")
    asset = scene["animation_assets"]["farmer_girl"]
    frames = r.generated_animation_frames(asset)
    observations = json.loads((ROOT/"build/release/beta/r55/scene-8120301-actor-source.json").read_text(encoding="utf8"))["observations"]
    poses = {x["seconds"]: x for x in observations}
    actors = [{"event_id": 200001, "npc_id": int(CAST["Dietlinde"]), "xy": [376, 347], "layer": 3},
              {"event_id": 200002, "npc_id": int(CAST["Sieghard"]), "xy": [-146, 466], "layer": 3, "initial_visible": False},
              {"event_id": 200003, "npc_id": 100016500, "xy": [-100, 496], "layer": 3, "initial_visible": False}]
    for ident, label, indices, shown in ((200004, "farmer_north_idle", [0], True),
            (200005, "farmer_north_walk", [0, 1, 2, 3], False),
            (200006, "farmer_south_idle", [4], False), (200007, "farmer_south_walk", [4, 5, 6, 7], False)):
        walking = len(indices) == 4
        strip = r.generated_animation_strip(asset, [frames[i] for i in indices], direction_rows=4)
        actors.append(graphic(ident, 30020+ident-200000, f"scene_8120301_{label}.png",
            {"generated_strip": {"animation": "farmer_girl", "frame_indices": indices, "direction_rows": 4}},
            hashlib.sha256(strip).hexdigest(), [389, 526], asset["frame_size"], visible=shown,
            animation=[1, 4, asset["frame_ticks"]] if walking else None))
    actors.append(graphic(200008, 30028, "scene_8120301_spotlight.png", {"source": spotlight["path"]},
        spotlight["sha256"], [-1, 152], [640, 666], visible=False, layer=2))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([434, 568])
    script.music("la203_town_porttown.acb")
    script.face(200001, 0)
    farmer_ground = [431, 622]
    actor_state = {"Dietlinde": [376, 347]}

    def farmer_move(ground, south=False):
        nonlocal farmer_ground
        idle, walk = (200006, 200007) if south else (200004, 200005)
        script.visible(200004, False)
        script.visible(200006, False)
        script.move(walk, farmer_ground[0]-42, farmer_ground[1]-96, 0, wait=False)
        script.visible(walk, True)
        script.move(walk, ground[0]-42, ground[1]-96, 2)
        script.visible(walk, False)
        script.move(idle, ground[0]-42, ground[1]-96, 0, wait=False)
        script.visible(idle, True)
        farmer_ground = list(ground)

    for index, line in enumerate(scene["dialogue"]):
        seconds = line["evidence_seconds"]
        row = poses[seconds]
        if index == 8:
            farmer_move([431, 592])
        elif index == 14:
            script.camera(320, 568, 2, wait=False)
            script.visible(200002, True)
            script.visible(200003, True)
            script.move(200002, 177, 466, 2, wait=False)
            script.move(200003, 91, 496, 2)
            actor_state["Sieghard"] = [177, 466]
            actor_state["Cannon"] = [91, 496]
        elif index == 15:
            farmer_move([431, 622])
        elif index == 16:
            farmer_move([431, 810], south=True)
            script.visible(200006, False)
        elif index == 17:
            script.move(200003, -110, 496, 2)
            script.visible(200003, False)
        elif index == 19:
            script.visible(200008, True)
        for pose in row["actors"]:
            name, xy = pose["name"], pose["native_xy"]
            if name not in actor_state:
                continue
            ident = {"Dietlinde": 200001, "Sieghard": 200002, "Cannon": 200003}[name]
            if max(abs(xy[k]-actor_state[name][k]) for k in (0, 1)) > 12:
                script.move(ident, *xy, 2, wait=False)
            script.face(ident, pose["direction"], wait=False)
            actor_state[name] = list(xy)
        script.add(1)
        script.say(index)
    script.pause(45)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 5, "start_position": [5, 7, 9],
        "camera_origin": [0, 0], "camera_target": [434, 568], "dimensions": [13, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(13)],
        "objects": [{"name": "complete left-extended noble reception hall", "texture": bg["sha256"],
            "provenance": bg["provenance"], "parts": [{"rectangle": [0, 0, 754, 684],
                "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:1683-1841.25", "lighting_layer": LIGHTING_BEHIND_ACTORS, "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Twenty complete original English panels individually visually checked. Da typing fragment and empty dialogue transition excluded with hashes. m'lord case retained. Farmer Girl and final combined Dietlinde & Sieghard use exact standard scene-local native tellers.",
            "scenery": "The same noble hall now has the full left staircase reveal and upper balustrade. One native whole-image generation through Codex CLI,754x684whole proportional normalization, never background patch or row cuts. Explicit stair width, carpet alignment and generated detail differences in scene-8120301-reception-generation.json.",
            "camera": "Independent SIFT source registrations against957.625in scene-8120301-camera-source.json establish y-37.6normalized pixels and later x-73left reveal.95-105inliers establish initial stationary hall, later11-23with changed illumination. Native whole canvas origin adds114,59; camera434,568moves to320,568 with the actual sibling entrance. Subpixel light-induced registration jitter does not become invented camera movement.",
            "actors": "Original Dietlinde100016400, Sieghard100010100and Cannon100016500sheets and Exvius master IDs. Full original template evidence scene-8120301-actor-source.json records Dietlinde's115native-pixel approach, north-facing petitioner overlap, Sieghard/Cannon's separate western entrance, actual original costume poses and final inward steps. Cannon is present in the recording despite omission from the draft cast; she departs west after her aside attendance.",
            "petitioner": "Eight complete north/south Farmer Girl poses generated together in one native call, complete2D connected body ownership including whole attached skirt and shoes. Actual source1805front confirms blonde hair, pink blouse and brown skirt. Faint detached halo below threshold16is excluded; generated skirt motion is stronger than the original source and remains explicit. Actual north template measurements in actor-source.json establish ground431,622, northern30pxstep to431,592, and later backstep before southward exit. Occluded1798feet do not override same-world source baseline.",
            "spotlight": "Reuses the existing complete generated theatrical overlay. Source1838.875ellipse center approximately205,345normalized pixels compared with the source overlay's212,255of423x440gives native placement-1,152. This is this scene's own measured lighting baseline, not another pose's sprite offset.",
            "music": "Original unchanged400203la203_town_porttown.acb silently matches1695(.965),1775(.979),1820(.993), as recorded in scene-8120301-music-source.json. No playback, volume changes or sound-bank replacement.",
            "termination": "Original combined stroll declaration and final pause, fade and normal native op24/op67/op4/op92. No unobserved stroll route inserted after the final source panel."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native Dietlinde's Proclamation authored with20complete panels, leftward stair reveal, original Dietlinde/Sieghard/Cannon, whole Farmer Girl motion, apology/exit and joint spotlight declaration. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120301")
        latest["scenes"][index] = scene
        r.save_source(latest)


def ruffian_graphics(scene, initial, *, collapsed=False):
    """Package complete owned poses for these three individually staged men."""
    import recreate_story_scenes as r
    actors, variants = [], {}
    ident = 200003
    specs = {"leader": (("north", [0]), ("walk", [0, 1, 2, 3]), ("prone", [4]), ("west", [0])),
             "vulgar": (("north", [0]), ("walk", [0, 1, 2, 3]), ("east", [4]), ("eastwalk", [4, 5, 6, 7]), ("west", [8]), ("south", [9])),
             "scary": (("north", [0]), ("walk", [0, 1, 2, 3]), ("west", [4]), ("westwalk", [4, 5, 6, 7]), ("east", [8]), ("south", [9]))}
    for name, poses in specs.items():
        for label, indices in poses:
            asset_key = "leader_west" if name == "leader" and label == "west" else name
            asset = scene["animation_assets"][asset_key]
            frames = r.generated_animation_frames(asset)
            pivot = asset["target_pivot"]
            key = name+"_"+label
            shown = label == ("prone" if name == "leader" and collapsed else ("east" if name == "vulgar" and not collapsed else "north"))
            strip = r.generated_animation_strip(asset, [frames[i] for i in indices], direction_rows=4)
            variants[key] = ident
            actors.append(graphic(ident, 30040+ident-200000, f"scene_{scene['mission_id']}_{key}.png",
                {"generated_strip": {"animation": asset_key, "frame_indices": indices, "direction_rows": 4}},
                hashlib.sha256(strip).hexdigest(), [initial[name][0]-pivot[0], initial[name][1]-pivot[1]],
                asset["frame_size"], visible=shown,
                animation=[1, 4, asset["frame_ticks"]] if label.endswith("walk") else None))
            ident += 1
    return actors, variants


def native_beautiful_restraint(value):
    """Three separate advances, Dietlinde's rebuke and Sieghard's response."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120306")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 10:
        raise ValueError("Ten complete source panels required")
    bg = generated_asset("8120306-ruined-street-background.png",
        "build/release/beta/r55/scene-8120306-street-generation.json", "KHX_fQmiFW4:2115-2468.25")
    observations = json.loads((ROOT/"build/release/beta/r55/scene-8120306-actor-source.json").read_text(encoding="utf8"))["observations"]
    poses = {x["seconds"]: x for x in observations}
    initial = {name: list(p["native_ground"]) for name, p in observations[0]["ruffians"].items()}
    extras, variants = ruffian_graphics(scene, initial)
    actors = [{"event_id": 200001, "npc_id": int(CAST["Dietlinde"]), "xy": [265, 259], "layer": 3},
              {"event_id": 200002, "npc_id": int(CAST["Sieghard"]), "xy": [323, 141], "layer": 3}, *extras]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 598])
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 0)
    script.face(200002, 0)
    active = {name: name+"_"+("east" if name == "vulgar" else "north") for name in initial}
    ground = {name: list(xy) for name, xy in initial.items()}
    noble = {"Dietlinde": [265, 259], "Sieghard": [323, 141]}
    for index, line in enumerate(scene["dialogue"]):
        row = poses[line["evidence_seconds"]]
        for name, measured in row["ruffians"].items():
            target = list(measured["native_ground"])
            for axis in range(2):
                if abs(target[axis]-ground[name][axis]) < 8:
                    target[axis] = ground[name][axis]
            direction = "east" if name == "vulgar" and index < 2 else "north"
            idle = name+"_"+direction
            pivot = scene["animation_assets"][name]["target_pivot"]
            if target != ground[name]:
                script.visible(variants[active[name]], False)
                current = list(ground[name])
                if target[0] != current[0]:
                    label = "eastwalk" if target[0] > current[0] else "westwalk"
                    walking = variants[name+"_"+label]
                    script.move(walking, current[0]-pivot[0], current[1]-pivot[1], 0, wait=False)
                    script.visible(walking, True)
                    script.move(walking, target[0]-pivot[0], current[1]-pivot[1], 2)
                    script.visible(walking, False)
                    current[0] = target[0]
                if target[1] != current[1]:
                    walking = variants[name+"_walk"]
                    script.move(walking, current[0]-pivot[0], current[1]-pivot[1], 0, wait=False)
                    script.visible(walking, True)
                    script.move(walking, target[0]-pivot[0], target[1]-pivot[1], 2)
                    script.visible(walking, False)
            if idle != active[name] or target != ground[name]:
                script.visible(variants[active[name]], False)
                script.move(variants[idle], target[0]-pivot[0], target[1]-pivot[1], 0, wait=False)
                script.visible(variants[idle], True)
            active[name], ground[name] = idle, target
        for pose in row["actors"]:
            name, target = pose["name"], pose["native_xy"]
            ident = 200001 if name == "Dietlinde" else 200002
            if max(abs(target[k]-noble[name][k]) for k in (0, 1)) > 12:
                script.move(ident, *target, 2, wait=False)
            script.face(ident, pose["direction"], wait=False)
            noble[name] = list(target)
        script.add(1)
        script.say(index)
    script.pause(30)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 6, "start_position": [6, 5, 10],
        "camera_origin": [0, 0], "camera_target": [320, 598], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete recessed ruin street", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 644, 717], "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:2115-2196", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All ten complete original English pages individually visually checked. Ruffian Leader, Vulgar Ruffian and Scary-Looking Ruffian remain exact local native tellers; no NPC master records invented. Existing Dietlinde/Sieghard English master IDs retained and normal opcode8 windows used.",
            "background": "One whole native image generation recreates the full cobbled path, recessed dark green side channels, carved masonry, broken stumps and lower plaza. Entire retained1129x1393native source normalized to measured644x717logical bounds with horizontal aspect correction1.1082146479, explicitly recorded. No crop, filler, tiled patches or scenery partitions. Native object rectangle and source projection share exactly the same dimensions.",
            "static_recesses": "Actual source channel RGB changes1.27-2.13are no larger than static stonewall1.21-3.48under video compression/ambient light. Static insets are preserved; unobserved flowing water is not generated. Measurements in scene-8120306-actor-source.json.",
            "camera": "Original SIFT registrations721/288/282/294/292inliers establish fixed camera. Native logical origin adds30pixels above the first source. Camera320,598is fixed through this scene. Same full source canvas supports the slightly northern aftermath view.",
            "ruffians": "Each entire source-used character action was generated in one call, then complete2D connected silhouettes including shadows were explicitly owned. No row/column/grid/gap exports. Whole-source corrections supply actual Vulgar east gait, Scary west gait and Leader west idle, preserving north cycles and actual collapsed body. Sideward arms alternate; anatomical leading-leg shading is repeated or ambiguous in the small profile, explicitly recorded in the correction reports rather than claimed source-exact. Individual paths use actual retained costume pixel templates: Scary approaches west/north then30north, Vulgar walks east from the left then59north, Leader advances30north after his command. Full actual-source body/ground evidence and first east-facing Vulgar template are in scene-8120306-actor-source.json. Generated seam, outline, far-limb and proportion differences remain explicit.",
            "nobles": "Original Dietlinde100016400and Sieghard100010100full NPC sheets. Recorded ordinary gown phases use the original NPC normal motion and actual turns, without an invented pose opcode or unobserved move. Sieghard makes the recorded west/south advance from323,141to262,352before his reply. No magical restraint effect appears in the source, so no effect artwork is fabricated.",
            "music": "Existing unchanged400304la304_dungeon_tower1.acb silently matches2120(.620),2160(.911),2188(.992), scene-8120306-music-source.json. No playback or working bank replacement.",
            "termination": "Source ends after Sieghard's agreement. Fade and normal op24/op67/op4/op92 complete the scene; the subsequent battle remains its own existing phase."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native Beautiful Restraint authored with ten complete pages, full ruin street, three distinct ruffian approaches and original siblings' challenge/response. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120306")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_beautiful_philosophy(value):
    """The leader rises, three personal rebukes, employment and the last joke."""
    import copy
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120308")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "8120306")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 30:
        raise ValueError("Thirty complete source panels required")
    scene["animation_assets"] = copy.deepcopy(previous["animation_assets"])
    bg = generated_asset("8120306-ruined-street-background.png",
        "build/release/beta/r55/scene-8120306-street-generation.json", "KHX_fQmiFW4:2115-2468.25")
    evidence = json.loads((ROOT/"build/release/beta/r55/scene-8120308-actor-source.json").read_text(encoding="utf8"))
    observations = evidence["observations"]
    poses = {x["seconds"]: x for x in observations}
    initial = {name: list(p["native_ground"]) for name, p in observations[0]["ruffians"].items()}
    extras, variants = ruffian_graphics(scene, initial, collapsed=True)
    actors = [{"event_id": 200001, "npc_id": int(CAST["Dietlinde"]), "xy": [266, 260], "layer": 3},
              {"event_id": 200002, "npc_id": int(CAST["Sieghard"]), "xy": [323, 141], "layer": 3}, *extras]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([324, 568])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 0)
    script.face(200002, 0)
    active = {"leader": "leader_prone", "vulgar": "vulgar_north", "scary": "scary_north"}
    ground = {name: list(xy) for name, xy in initial.items()}
    noble = {"Dietlinde": [266, 260], "Sieghard": [323, 141]}
    for index, line in enumerate(scene["dialogue"]):
        row = poses[line["evidence_seconds"]]
        if index == 2:
            script.music("la310_dungeon_bog1.acb")
        elif index == 8:
            script.music("la318_dungeon_barren1.acb")
        elif index == 28:
            script.add(87)
        for name, measured in row["ruffians"].items():
            target = list(measured["native_ground"])
            for axis in range(2):
                if abs(target[axis]-ground[name][axis]) < 12:
                    target[axis] = ground[name][axis]
            label = "prone" if name == "leader" and index < 3 else "north"
            if (name == "vulgar" and 18 <= index <= 22) or (name in ("leader", "scary") and index >= 25):
                label = "west"
            idle = name+"_"+label
            pivot = scene["animation_assets"][name]["target_pivot"]
            if target != ground[name]:
                script.visible(variants[active[name]], False)
                walk = variants[name+"_walk"]
                script.move(walk, ground[name][0]-pivot[0], ground[name][1]-pivot[1], 0, wait=False)
                script.visible(walk, True)
                script.move(walk, target[0]-pivot[0], target[1]-pivot[1], 2)
                script.visible(walk, False)
            if idle != active[name] or target != ground[name]:
                script.visible(variants[active[name]], False)
                script.move(variants[idle], target[0]-pivot[0], target[1]-pivot[1], 0, wait=False)
                script.visible(variants[idle], True)
            active[name], ground[name] = idle, target
        for pose in row["actors"]:
            name, target = pose["name"], pose["native_xy"]
            ident = 200001 if name == "Dietlinde" else 200002
            if max(abs(target[k]-noble[name][k]) for k in (0, 1)) > 12:
                script.move(ident, *target, 2, wait=False)
            script.face(ident, pose["direction"], wait=False)
            noble[name] = list(target)
        script.add(1)
        if index == 14:
            script.add(70, script.actor(variants["scary_north"])+struct.pack(">4i", 1, 80, 0, 0), wait=True)
        script.say(index)
    script.pause(45)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 7, "start_position": [7, 5, 9],
        "camera_origin": [0, 0], "camera_target": [324, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete recessed ruin street aftermath", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 644, 717], "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:2249.125-2468.25", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All thirty complete English source panels individually visually checked. Original descriptive Ruffian Leader, Vulgar Ruffian, Scary-Looking Ruffian and combined Ruffians remain exact local native tellers in standard opcode8 windows. Original Dietlinde English NPC record retained.",
            "background_camera": "Same full individually generated644x717ruin street as preceding scene, with full retained source and explicit whole-image aspect normalization. Original static architecture SIFT registrations124-163inliers establish native camera324,568instead of preceding320,598. Tiny subpixel lighting/compression changes are not scripted as camera jitter. Source-matched fixed camera through the aftermath.",
            "actors": "Original Dietlinde100016400and Sieghard100010100full NPC sheets; three independently generated generic ruffian whole characters. No invented master IDs, cloned dialogue stand-ins or omitted speakers. Each complete character action is generated together in one native call, with whole-source corrections explicitly recorded and complete2D ownership. Leader's west pose whole-body direction normalization corrects its generated16percent height difference without pixel/body edits or frame partitions.",
            "aftermath": "Source starts with Leader actually collapsed sideways, head left and boots right. Complete whole prone silhouette is shown through the first three pages, then the recorded standing body replaces it for his lament. Scary and Vulgar approach in their separate recorded order; subsequent advances and backward steps are retained. Native movement uses source-owned complete north gait frames, not invented battle mechanics or rewards.",
            "positions_turns": "Actual retained character template coordinates in scene-8120308-actor-source.json. Original costume pixels are the measurement oracle, not generated artwork. West-facing Vulgar2398-2427and Leader/Scary2443onward are independently visible in8120308-turn-source.png. Their north-template false fits are rejected and the stationary baseline retained. Vulgar then makes his actual northern walk while the other two look west toward him. Dietlinde makes the original east58/west115/return58rebukes and her final west/south approach.",
            "reaction": "Actual white/red exclamation bubble at Scary's My face!? uses proven native70icon1,80ticks,zero offset. Pinned original GL9 reader/string evidence in story-native-reaction-source.json maps icon1toemo_bikkuri/anime. Existing native emote resource, no invented graphic or opcode.",
            "music": "Silent original HCA/PCM evidence scene-8120308-music-source.json: Forest400302.983at2256; Bog400310.844at2308implies cue2276.402; Barren400318.986at2342implies cue2327.247and independently.973at2415/.948at2442.2455is weak.248and2460RMS.000693with no cue match, supporting native stop before the final dry reply. Existing working banks unchanged and no playback/volume changes.",
            "termination": "The final Make up for it with personality and silent ellipsis remain distinct original panels. Normal fade and op24/op67/op4/op92; no off-source reward, recruitment mechanic or later scene inserted."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native Beautiful Philosophy authored with30complete pages, collapsed/standing Leader, individual ruffian advances/turns, original Dietlinde rebukes, exclamation and final joke pause. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120308")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_novel_complaint(value):
    """An interrupted commission, sibling encouragement and sparse confetti."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120401")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 6:
        raise ValueError("Six complete source panels required")
    bg = generated_asset("8120401-lower-reception-background.png",
        "build/release/beta/r55/scene-8120401-hall-generation.json", "KHX_fQmiFW4:2525.625-2554.25")
    spot = generated_asset("8120101-salon-spotlight.png",
        "build/release/beta/r55/scene-8120101-spotlight-generation.json", "KHX_fQmiFW4:240-298,383-390")
    source = json.loads((ROOT/"build/release/beta/r55/scene-8120401-actor-source.json").read_text(encoding="utf8"))
    poses = {x["seconds"]: x for x in source["observations"]}
    ids = {"Sieghard": 200001, "Theobald": 200002, "Dietlinde": 200003}
    first = source["observations"][0]["actors"]
    actors = [{"event_id": ids[a["name"]], "npc_id": int(CAST[a["name"]]), "xy": a["native_xy"], "layer": 3} for a in first]
    asset = scene["animation_assets"]["new_inquirer"]
    frames = r.generated_animation_frames(asset)
    ground = source["inquirer_ground_native"]
    actors.append(graphic(200004, 30074, "scene_8120401_new_inquirer.png",
        {"generated_frame": {"animation": "new_inquirer", "index": 0}},
        hashlib.sha256(frames[0]).hexdigest(), [ground[0]-58, ground[1]-104], asset["frame_size"]))
    actors.append(graphic(200005, 30075, "scene_8120401_spotlight.png", {"source": spot["path"]},
        spot["sha256"], [-1, 20], [640, 666], layer=2))
    # Centers of complete visible source papers at2550.815, not a sheet grid.
    centers = [[346, 34], [343, 172], [34, 667], [334, 336], [422, 403],
               [37, 425], [72, 455], [78, 505], [92, 600], [384, 663]]
    particle_sources = [0, 1, 5, 3, 4, 5, 6, 7, 8, 9]
    for index, center in enumerate(centers):
        animation = f"confetti_{particle_sources[index]}"
        asset = scene["animation_assets"][animation]
        strip = r.generated_animation_strip(asset, direction_rows=4)
        actors.append(graphic(200006+index, 30076+index, f"scene_8120401_paper_{index}.png",
            {"generated_strip": {"animation": animation, "direction_rows": 4}},
            hashlib.sha256(strip).hexdigest(), [center[0]-16, center[1]-16], asset["frame_size"],
            visible=False, layer=4, animation=[1, 4, asset["frame_ticks"]]))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la212_la2_a004_town_O.acb")
    state = {a["name"]: list(a["native_xy"]) for a in first}
    for name, ident in ids.items():
        script.face(ident, 0)
    for index, line in enumerate(scene["dialogue"]):
        if index == 2:
            script.visible(200005, False)
        for pose in poses[line["evidence_seconds"]]["actors"]:
            name, target = pose["name"], pose["native_xy"]
            if max(abs(target[k]-state[name][k]) for k in (0, 1)) > 12:
                script.move(ids[name], *target, 2, wait=False)
            script.face(ids[name], pose["direction"], wait=False)
            state[name] = list(target)
        script.add(1)
        if index == 5:
            for paper, center in enumerate(centers):
                script.visible(200006+paper, True)
                script.move(200006+paper, center[0]-16, center[1]+96, 1, wait=False)
        script.say(index)
    script.pause(30)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 8, "start_position": [8, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete lower-framed family reception", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 687], "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:2525.625-2554.25", "lighting_layer": LIGHTING_BEHIND_ACTORS, "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Six complete original panels individually visually reviewed. Source opens with Sieghard already volunteering; no unseen petitioner speech is added. Exact New Inquirer ellipsis, hesitant line and combined Trio teller use local native standard strings, with original three sibling English NPC records retained.",
            "scenery_camera": "Whole lower-framed same reception hall generated once from actual normal-light2538.375frame, with complete continuous carpet and lower stair corners. Whole-image640x687normalization only, explicit source/report dimensions and limitations. Fixed architectural corners through all source pages establish camera320,568, no unobserved departure-follow pan.",
            "nobles": "Original Sieghard100010100,Theobald100016300,Dietlinde100016400full sheets and source58pxframe positions/directions measured in scene-8120401-actor-source.json. Sieghard turns north for encouragement and back south for Trio; Theobald and Dietlinde take their separate recorded inward steps. Original normal NPC gown/arm motion retained, no invented pose opcode or full exit.",
            "petitioner": "One individually generated complete north-facing New Inquirer body, same source red hat, red/black clothing and pale cuffs. Explicit approved adaptation and hat/feather/seam/alpha differences in its report. Whole2D source component and actual visible shadow ground320,621place it; no NPC master guessed or allocated.",
            "spotlight": "Same complete approved theatrical overlay, its own source-centered placement-1,20for the lower-framed ellipse. It is visible for the opening claim and ellipsis, hidden before the actual hesitant third page. Source stays normally lit after that.",
            "confetti": "Known original common5111001SSBPASCII inventory has no confetti/paper animation, so authorized native image_gen fallback generated all four whole states/all papers in one call, then a whole-source size correction. Every used paper has four explicit complete2D component owners by color/shape identity across those states. No row/column/grid/cell/gap partition. Complete individual paper cycles are uniformly normalized to actual8-12native-pixel size and placed at independently observed source2550.815paper centers; this avoids scaling the entire sparse composition and making giant paper blocks. Ten actual visible paper positions are packaged, reusing the same whole red-paper cycle at the two recorded red-square positions; unobserved blue families are omitted. Native events fall while cycling full owned paper rotations, with generated shape/color/alpha and inferred fall-path limitations explicit in each asset.",
            "music": "Existing unchanged400212la212_la2_a004_town_O.acb silently matches2528(.995),2544(.445during action),2550(.928). Source evidence scene-8120401-music-source.json, no playback or bank replacement.",
            "termination": "Source2552.625still shows all four actors in place after the celebration. Normal fade and op24/op67/op4/op92 complete this scene, without inventing a full departure or missing complaint content."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native A Novel Complaint authored with six complete pages, original three siblings, source-used New Inquirer, opening spotlight and sparse full-paper confetti celebration. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120401")
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_first_defeat(value):
    """Injury, doorway arrival, actual rescue effects and five-child gathering."""
    import recreate_story_scenes as r
    from PIL import Image
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
    retained_binding = scene.get("native", {}).get("bound_resources")
    if len(scene["dialogue"]) != 24:
        raise ValueError("All24complete source panels required")
    bg = generated_asset("8120407-complete-junction-background.png",
        "build/release/beta/r55/scene-8120407-background-generation.json", "KHX_fQmiFW4:2850.125-3008.25")
    light = generated_asset("8120407-green-spotlight.png",
        "build/release/beta/r55/scene-8120407-spotlight-generation.json", "KHX_fQmiFW4:2916-2921.5")
    assets = scene["animation_assets"]
    actors = [{"event_id": 200001, "npc_id": int(CAST["Sieghard"]), "xy": [262, 938], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100000310, "xy": [262, 83], "layer": 3, "initial_visible": False}]

    def loop_graphic(ident, name, xy, *, shown=False, layer=3, rows=4, ticks=None, scale=100):
        asset = assets[name]
        strip = r.generated_animation_strip(asset, direction_rows=rows)
        actor = graphic(ident, 30100+ident-200000, f"scene_8120407_{name}.png",
            {"generated_strip": {"animation": name, "direction_rows": rows}},
            hashlib.sha256(strip).hexdigest(), list(xy), asset["frame_size"], visible=shown, layer=layer,
            animation=[1, asset["frame_count"], ticks or asset["frame_ticks"]])
        actor["image"]["event_fields"][-1] = scale
        actors.append(actor)

    loop_graphic(200003, "belphegor", [230, 737], shown=True, rows=1)
    child_names = ["blond_girl", "pigtail_girl", "pale_jacket_boy", "dark_hair_boy", "green_child"]
    initial_source_ground = [[36, 191], [55, 174], [72, 210], [90, 156], [111, 193]]
    final_source_ground = [[159, 285], [165, 238], [201, 222], [238, 240], [245, 286]]
    child_ground = [[round(x*640/410), round(y*640/410+414)] for x, y in initial_source_ground]
    child_ids = []
    idle_directions = [[4], [0], [8], [12]]
    walk_directions = [[4, 5, 6, 7], [0, 1, 2, 3], [8, 9, 10, 11], [12, 13, 14, 15]]
    for index, name in enumerate(child_names):
        pair = (200004+index*2, 200005+index*2)
        child_ids.append(pair)
        asset = assets[name]
        for walking, ident in enumerate(pair):
            directions = walk_directions if walking else idle_directions
            strip = r.generated_animation_strip(asset, direction_frame_indices=directions)
            actors.append(graphic(ident, 30100+ident-200000, f"scene_8120407_{name}_{'walk' if walking else 'idle'}.png",
                {"generated_strip": {"animation": name, "direction_frame_indices": directions}},
                hashlib.sha256(strip).hexdigest(), [child_ground[index][0]-42, child_ground[index][1]-84],
                asset["frame_size"], visible=not walking,
                animation=[1, 4, asset["frame_ticks"]] if walking else None))
    loop_graphic(200014, "hurt_sieghard", [262, 934], shown=True, rows=1)
    loop_graphic(200015, "fina_attack", [442, 758], ticks=20)
    # Eight512pxowned frames keep the packed atlas within4096px. Native125%
    # displays the complete effect at640x240without any artwork frame slicing.
    loop_graphic(200016, "purple_magic", [180, 684], layer=4, rows=4, scale=125)
    actors.append(graphic(200017, 30117, "scene_8120407_green_spotlight.png", {"source": light["path"]},
        light["sha256"], [0, 414], [640, 687], visible=False, layer=2))
    petal_source = json.loads((ROOT/"build/release/beta/r55/scene-8120407-petal-source.json").read_text(encoding="utf8"))["observations"]
    petal_specs = []
    for index, measured in enumerate(petal_source):
        name = f"rose_petal_{measured['family']}"
        asset = assets[name]
        frames = r.generated_animation_frames(asset)
        dimensions = []
        for frame in frames:
            box = Image.open(io.BytesIO(frame)).getchannel("A").getbbox()
            dimensions.append(max(box[2]-box[0], box[3]-box[1]))
        scale = max(1, round(measured["native_max_dimension"]/max(dimensions)*100))
        center = measured["native_center"]
        xy = [round(center[0]-80*scale/100), round(center[1]-80*scale/100)]
        ident = 200018+index
        loop_graphic(ident, name, xy, layer=4, scale=scale)
        # Repeated whole petal families have distinct local image names/IDs.
        actors[-1]["image"]["name"] = f"scene_8120407_rose_instance_{index}.png"
        petal_specs.append((ident, xy))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 982])
    script.music("la317_dungeon_ruins1.acb")
    pending_children = {}

    def child_start(index, target):
        idle, walking = child_ids[index]
        script.visible(idle, False)
        script.move(walking, child_ground[index][0]-42, child_ground[index][1]-84, 0, wait=False)
        script.visible(walking, True)
        script.move(walking, target[0]-42, target[1]-84, 2, wait=False)
        pending_children[index] = list(target)

    def child_settle():
        script.add(1)
        for index, target in pending_children.items():
            idle, walking = child_ids[index]
            script.visible(walking, False)
            script.move(idle, target[0]-42, target[1]-84, 0, wait=False)
            script.face(idle, 0, wait=False)
            script.visible(idle, True)
            child_ground[index] = target
        pending_children.clear()
        script.add(1)

    def rescue():
        # The actual upper-door shot precedes the attack, not a cut to an
        # unrelated room. All source coordinates share the same native map.
        script.camera(320, 568, 2)
        script.face(200002, 0, wait=False)
        script.visible(200002, True)
        script.pause(60)
        script.music("la325_dungeon_sirentower1.acb")
        script.visible(200002, False)
        script.camera(320, 982, 2)
        script.visible(200015, True)
        script.visible(200016, True)
        script.move(200015, 387, 758, 3, wait=False)
        # All four direction rows repeat the same complete magic states, so
        # native westward travel cannot select a missing UV row.
        script.pause(20)
        script.move(200016, 62, 684, 3, wait=False)
        script.pause(60)
        script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
        script.visible(200003, False)
        script.visible(200015, False)
        script.visible(200016, False)
        script.move(200002, 262, 731, 0, wait=False)
        script.face(200002, 1, wait=False)
        script.visible(200002, True)
        script.visible(200017, True)
        script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
        script.pause(45)
        script.face(200002, 0)
        for ident, xy in petal_specs:
            script.visible(ident, True)
            script.move(ident, xy[0], xy[1]+96, 1, wait=False)
        script.pause(80)
        script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
        script.visible(200017, False)
        for ident, xy in petal_specs:
            script.visible(ident, False)
        script.move(200001, 262, 967, 0, wait=False)
        script.face(200001, 1, wait=False)
        script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
        script.pause(30)

    for index, line in enumerate(scene["dialogue"]):
        if index == 10:
            script.add(87)
        elif index == 11:
            script.visible(200014, False)
            script.visible(200001, True)
            script.face(200001, 1)
        elif index == 12:
            rescue()
        elif index == 13:
            script.face(200002, 1)
        elif index == 16:
            # Source2952.906shows Green first and jacket boy second in transit,
            # with the other three still waiting at their initial positions.
            targets = [[round(x*640/410), round(y*640/410+414)] for x, y in final_source_ground]
            child_start(4, targets[4])
            script.pause(12)
            child_start(2, targets[2])
            script.pause(12)
            for child in (0, 1, 3):
                child_start(child, targets[child])
            child_settle()
        elif index == 19:
            script.face(200002, 0)
        elif index == 20:
            script.face(200001, 0, wait=False)
            script.move(200002, 262, 1180, 3, wait=False)
        elif index == 21:
            script.add(1)
            script.visible(200002, False)
            child_start(4, [round(245*640/410), round(323*640/410+414)])
            child_settle()
        script.say(index)
    script.pause(45)
    scene["authored_textures"] = [bg]
    scene["native"] = {"format_version": 1033, "room_id": 9, "start_position": [9, 5, 16],
        "camera_origin": [0, 0], "camera_target": [320, 982], "dimensions": [12, 29],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(29) for x in range(12)],
        "objects": [{"name": "complete upper-doorway and lower-junction ruin", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 1102], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:2850.125-3008.25",
            "dialogue": "All24complete original panels individually visually checked. Every rescuer utterance retains???through the end, despite verified original Dark Fina100000310graphic identity. Boy/Girl use exact local tellers; original Sieghard100010100name retained. Standard native opcode8 throughout, no early name reveal or invented rescue dialogue.",
            "map_camera": "One individually generated complete640x1102map covers the actual upper doorway/platform/bridge and lower junction, with unchanged native source retained and whole logical normalization recorded. Source SIFT y-265.41with25inliers establishes the upper shot; lower fixed shot has104-355inliers. Native origin414gives camera320,982for junction and320,568for doorway. Source2916fit with2inliers is rejected, not converted into a camera jump.",
            "canvas_baseline": "Existing custom-engine/src/edits/display_geometry.h:169documents640x1385portrait type33alongside the1136reference. B's bounded native reader confirms cinema is an overlay and MapDrawManagerkeeps the full runtime window. Camera982requires982+1385/2=1674.5native lower extent;29rows give1682. Only unpainted runtime canvas is extended27to29rows, source art/actors/cameras/commands unchanged. This is a known design baseline, not actual phone geometry or a game test pass.",
            "originals": "Original ordinary Sieghard and Dark Fina full NPC sheets/master IDs preserved. Original Dark Fina2941whole-frame matchRGB11.117establishes identity. Source actor evidence records normal frames and rejects glare/attack-template false matches. Missing original hurt/kneeling and wide-arm attack poses use separate complete generated action graphics, not displaced ordinary walking-template matches or invented masters.",
            "injury": "One whole four-pose low-kneeling Sieghard action generated from actual2869.1and his original sheet. Actual source complete shadow ground approximately320,1038; each owned generated body has its own measured whole alpha/shadow pivot, so placement262,934pins ground104to that source baseline. He stands at original NPC262,938for his warning, before the rescuer appears.",
            "creature": "Exact source blue/gray bat-gargoyle Belphegor identity, four complete wing states generated together because no usable original map sheet is verified. Complete wings/body/feet/shadow ownership, mapped to source ground320,881. Far foot/wing finger and small armor details differ explicitly. It disappears only under the first actual white flash, not through an invented red hit or death animation.",
            "intervention": "Full source2907doorway reveal, returned camera, generated source-used leftward wide-arm cast and violet starburst/horizontal streak, first native white flash, back-to-front original NPC reveal under olive wash, actual red/pink foreground petals, then second native white flash restoring normal light. Exactly two full white-screen flashes, proven1033opcode14payload pair01ffffff0303/00ffffff0303. Magic has eight complete owned states, explicit whole detached spikes/dust, actual white-core centroids and512pxframes at native125percent, keeping its atlas4096pxwide. Source costume/effect shape/pivot/alpha differences remain in reports.",
            "lighting_layer": LIGHTING_BEHIND_ACTORS,
            "green_wash": "Source original NPC colors remain unchanged under the wash, so background0, green wash2, actors3 and foreground attack/petals4 are deliberate. Whole generated raw olive overlay has74percentcenter opacity, fitting its actual background wash, and is kept below every actor rather than obscuring them. Original source2919versus2925background regression prefers raw alpha multiplier1.052(clamped1), reducing mean absolute RGBerror.1147to.0704; raw generated ellipse/mottling differences remain explicit.",
            "children": "All five actual child identities and all16cohort gait states,80complete bodies, generated together in ONE native call. Explicit per-child/per-phase complete2D component IDs only; alpha>16separates all80bodies and distant low-alpha red residue stays unowned. Each native idle/walk atlas directly packs already-owned whole frames in S,N,W,E order, never source grid cuts or duplicated master NPC IDs. Only actual east/south gathering routes and the final green child's southward step are scripted. Green moves first, jacket boy second, other three follow; after the rescuer exits, four hold their gathered positions. Head/clothing/gait differences are explicit generated adaptations.",
            "petals": "All six whole petal families and their four tumble phases generated together,24complete silhouettes with explicit ownership, distant haze excluded. Fourteen actual source2920.5foreground pieces/part groups and source pixel bounds/centers are measured independently versus2919. Native instances reuse complete families at those source-derived positions/sizes, including clipped edge pieces. No generated layout supplies positions, no row/column/grid/gap slicing and no unverified native rose effect invented.",
            "music": "Silent original HCA/PCM in scene-8120407-music-source.json confirms Ruins400317with consistent2850.42cue(.436/.518/.646/.584windows);2898is truly constant/silent and rejected as a cue. Stop before the unknown voice, then existing Siren Tower400325starts after upper reveal,2918.914/2945.993/3000.977. Existing working sound banks remain unchanged, no playback or system-volume change.",
            "termination": "Rescuer leaves south while her final???line remains in the native window; source four children hold and green child moves south before their final praise. Sieghard's disbelief closes the scene, normal fade and op24/op67/op4/op92. No imported battle, recruitment or reward mechanic."}}
    if retained_binding:
        scene["native"]["bound_resources"] = retained_binding
    scene["status"] = "Native First Defeat authored with24complete pages, full upper/lower map, original named NPCs, source kneel/creature, five separately moving children, actual doorway/attack/two-flash/petal rescue and southward departure. Compilation/playback pending."
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == "8120407")
        latest["scenes"][index] = scene
        r.save_source(latest)


def save_authored_scene(scene, native, textures):
    """Merge only this owned scene after all out-of-lock authoring is complete."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    retained = scene.get("native", {}).get("bound_resources")
    if retained:
        native["bound_resources"] = retained
    scene["native"] = native
    scene["authored_textures"] = textures
    scene["authoring_progress"]["runtime"] = "Native source complete; root compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        latest = json.loads(r.SOURCE.read_text(encoding="utf8"))
        index = next(i for i, s in enumerate(latest["scenes"]) if s["mission_id"] == scene["mission_id"])
        latest["scenes"][index] = scene
        r.save_source(latest)


def native_secret_investigation(value):
    """Cannon circles the distracted noble, receives orders and regroups."""
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120501")
    if len(scene["dialogue"]) != 13:
        raise ValueError("Thirteen complete source pages required")
    bg = generated_asset("8120501-stair-landing-background.png",
        "build/release/beta/r55/scene-8120501-landing-generation.json", "KHX_fQmiFW4:3079.75-3193")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
    scene["animation_assets"] = {"rose_petal_4": copy.deepcopy(prior["animation_assets"]["rose_petal_4"])}
    asset = scene["animation_assets"]["rose_petal_4"]
    frames = r.generated_animation_frames(asset)
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [262, 465], "layer": 3},
              {"event_id": 200002, "npc_id": 100016500, "xy": [375, 403], "layer": 3}]
    # Complete tiny red pieces visible around the actual source ground.
    for index, center in enumerate([[186, 360], [191, 366], [197, 361], [203, 365], [209, 362], [216, 361], [220, 365]]):
        scale = 6
        xy = [round(center[0]*640/410-80*scale/100), round(center[1]*640/410-80*scale/100)]
        actor = graphic(200003+index, 30140+index, f"scene_8120501_petal_{index}.png",
            {"generated_frame": {"animation": "rose_petal_4", "index": 0}},
            hashlib.sha256(frames[0]).hexdigest(), xy, asset["frame_size"], layer=4)
        actor["image"]["event_fields"][-1] = scale
        actors.append(actor)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la318_dungeon_barren1.acb")
    script.face(200001, 0)
    script.face(200002, 0)
    script.say(0)
    script.move(200002, 262, 524, 2, vertical_first=True)
    script.face(200002, 2)
    script.say(1)
    for ident in range(200003, 200010):
        script.visible(ident, False)
    script.move(200001, 262, 287, 3, wait=False)
    script.move(200002, 175, 403, 2)
    script.face(200002, 0)
    script.face(200001, 1)
    script.say(2)
    script.face(200001, 0)
    script.say(3)
    script.move(200002, 176, 287, 2)
    script.face(200002, 3, wait=False)
    script.face(200001, 2)
    for index in (4, 5, 6):
        script.say(index)
    script.face(200001, 0)
    script.say(7)
    script.face(200001, 2)
    script.say(8)
    script.say(9)
    script.move(200001, 262, 317, 2)
    script.face(200001, 0)
    script.say(10)
    script.say(11)
    script.face(200001, 2)
    script.pause(20)
    script.move(200002, 176, 465, 2)
    script.face(200002, 1)
    script.face(200001, 0)
    script.pause(45)
    script.move(200001, 234, 348, 2, wait=False)
    script.move(200002, 290, 378, 2)
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.say(12)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 10, "start_position": [10, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete candlelit stair landing", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:3079.75-3193", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All thirteen complete source pages individually visually checked. Original first descriptive Maid label uses scene-local native teller with actual Cannon actor; Cannon's name is retained after Sieghard addresses her. Standard opcode8 windows and exact original named master records.",
            "scenery": "New whole640x684landing generated once from actual opening source. Continuous brick rear wall, side pillars, two candlelit tables, carpet, side balustrades and lower stairs. Native original source retained and whole logical aspect normalization explicitly reported. Minor texture/alignment differences are approved generated adaptation, not original archive pixels.",
            "camera": "scene-8120501-actor-camera-source.json has995-1368static architecture inliers, establishing fixed320,568throughout. No draft pan is added.",
            "movement": "Original Sieghard100010100and Cannon100016500whole58pxNPCs. Actual first Cannon right375,403to bottom262,524to left175,403then176,287circling route; Sieghard north262,287and later south262,317. After Understood she actually walks south176,465, faces north and waits, then the pair regroup234,348and290,378for the last line. Source3175/3178/3184/3187records the intermediate poses. These valid original costume template fits are retained, rather than dismissing the balustrade positions as background matches.",
            "petals": "Opening source shows seven tiny complete red bits around ground at actual source186-220,360-366. Reuse one already owned whole red petal frame at source-derived centers,6percent scale; no source-row cuts or new generation. They remain stationary during the opening two panels and clear when the actor leaves that location. Original ordinary front NPC loop supplies his hands; no unsupported special pose or plucking opcode invented.",
            "music": "Silent original PCM scene-8120501-music-source.json confirms unchanged400318Barren.977at3088,.996at3130,.909at3178. No playback or bank replacement.",
            "termination": "Actual final On...an investigation remains separate, both actors still visible. Normal fade and op24/op67/op4/op92, no unobserved full departure."}}
    scene["status"] = "Native Secret Investigation authored with13complete pages, original Cannon's circling/wait/regroup, source petals and fixed landing camera. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_investigation_report(value):
    """Report, boast, recorded rightward aside, question and final resolve."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120508")
    if len(scene["dialogue"]) != 11:
        raise ValueError("Eleven complete source pages required")
    bg = generated_asset("8120508-reception-right-reveal.png",
        "build/release/beta/r55/scene-8120508-reception-generation.json", "KHX_fQmiFW4:3707.875-3789")
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [176, 465], "layer": 3},
              {"event_id": 200002, "npc_id": 100016500, "xy": [348, 465], "layer": 3}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la318_dungeon_barren1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    for index in range(11):
        if index == 1:
            script.face(200001, 0)
        elif index == 6:
            script.face(200002, 0)
            script.camera(405, 568, 2)
        elif index == 7:
            script.camera(320, 568, 2)
            script.face(200001, 3, wait=False)
            script.face(200002, 2)
            script.add(70, script.actor(200001)+struct.pack(">4i", 6, 80, 0, 0), wait=True)
        elif index == 10:
            script.face(200001, 0)
        script.say(index)
    script.pause(45)
    native = {"format_version": 1033, "room_id": 12, "start_position": [12, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [13, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(13)],
        "objects": [{"name": "complete reception with right stair reveal", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 725, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:3707.875-3789", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All eleven complete source panels individually visually checked. Original English Cannon and Sieghard NPC master identities, standard native opcode8. No invented aside text or off-source response.",
            "background": "One new whole725x684right-extended hall generated from actual initial and right-reveal sources. The preceding left-extension does not cover this actual reveal and is not reused as a substitute. Whole original generation retained, complete-image X/Ylogical normalization documented, no cut/pasted rows or architecture pieces. Generated small alignment/contrast differences remain explicit.",
            "camera_coordinates": "scene-8120508-actor-camera-source.json preserves original SIFT observations. Its initial old114pxleft-extension origin is removed for this independent right-extension: actual camera320,568then405,568during Cannon's aside and return320,568. Source3750.625has94static inliers. Original actor top-lefts176,465and348,465follow the same origin shift, preserving source geometry.",
            "turns_reaction": "Original Sieghard faces east to listen, front for his boast, east for Hm, then front for resolve. Cannon faces west, front for the rightward aside, west after return. Source-used native70question icon6,80ticks,zero offset before Hm; pinned original source story-native-reaction-source.json proves emo_hatena/anime. No unsupported pose opcode or generated emote.",
            "music": "Existing unchanged400318Barren silently matches3753.840and3782.670, with consistent source cue3708.279at all three windows including3715.458. Source scene-8120508-music-source.json, no playback or bank replacement.",
            "termination": "Final resolve remains in place before normal fade and op24/op67/op4/op92. No unobserved full exit."}}
    scene["status"] = "Native Investigation Report authored with11complete pages, source rightward aside and return, original actors and native question. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_straightforward_question(value):
    """Four recorded witness setups on the canal, separated by actual fades."""
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120504")
    if len(scene["dialogue"]) != 19:
        raise ValueError("Nineteen complete source pages required")
    # Source3388.0has a capital personal pronoun, corrected from OCR lowercase l.
    scene["dialogue"][6]["text"] = "Just between us...I heard she's not even human."
    scene["dialogue"][6]["provenance"]["ocr_correction"] = "Actual3388.0panel visually confirms capital I, not OCR lowercase l."
    canal = next(s for s in value["scenes"] if s["mission_id"] == "8120206")
    ruffians = next(s for s in value["scenes"] if s["mission_id"] == "8120306")
    children = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
    for name in ("water", "accomplice", "local_merchant"):
        scene["animation_assets"][name] = copy.deepcopy(canal["animation_assets"][name])
    scene["animation_assets"]["vulgar"] = copy.deepcopy(ruffians["animation_assets"]["vulgar"])
    for name in ("pale_jacket_boy", "pigtail_girl", "green_child"):
        scene["animation_assets"][name] = copy.deepcopy(children["animation_assets"][name])
    assets = scene["animation_assets"]
    textures = [copy.deepcopy(a) for a in canal["authored_textures"] if "shop" not in a["name"]]
    objects = [copy.deepcopy(o) for o in canal["native"]["objects"] if o["name"] != "complete shop"]
    for obj in objects:
        obj["parts"][0]["translation"] = [0, 0]
    actors = [{"event_id": 200001, "npc_id": 100016500, "xy": [262, 465], "layer": 3}]
    water = assets["water"]
    water_frames = r.generated_animation_frames(water)
    strip = r.generated_animation_strip(water, [water_frames[i] for i in (0, 1, 2, 3)])
    actors.append(graphic(200002, 30150, "scene_8120504_water.png",
        {"generated_strip": {"animation": "water", "frame_indices": [0, 1, 2, 3], "direction_rows": 1}},
        hashlib.sha256(strip).hexdigest(), [-24, 121], water["frame_size"], layer=1,
        animation=[1, 4, water["frame_ticks"]]))

    def still(ident, name, frame, ground_source, scale=100, shown=True):
        asset = assets[name]
        data = r.generated_animation_frames(asset)[frame]
        pivot = asset["target_pivot"]
        ground = [ground_source[0]*640/410, ground_source[1]*640/410+59]
        xy = [round(ground[k]-pivot[k]*scale/100) for k in (0, 1)]
        actor = graphic(ident, 30150+ident-200000, f"scene_8120504_{name}.png",
            {"generated_frame": {"animation": name, "index": frame}},
            hashlib.sha256(data).hexdigest(), xy, asset["frame_size"], visible=shown)
        actor["image"]["event_fields"][-1] = scale
        actors.append(actor)

    still(200003, "town_a", 0, [205, 400], 95)
    still(200004, "accomplice", 0, [205, 400], 100, False)
    still(200005, "local_merchant", 0, [220, 400], 90, False)
    still(200006, "town_d", 0, [183, 406], 83, False)
    still(200007, "vulgar", 0, [205, 400], 98, False)
    still(200008, "old_man", 0, [55, 250], 90)
    still(200009, "pink_woman", 0, [92, 249], 77)
    still(200010, "pale_jacket_boy", 4, [330, 248], 93)
    still(200011, "pigtail_girl", 4, [369, 248], 87)
    still(200012, "green_child", 12, [37, 340], 95)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 627])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 0)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    switches = {2: ([200003], [200004]), 4: ([200004], [200005, 200006]), 8: ([200005, 200006], [200007])}
    for index in range(19):
        if index in switches:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            old, new = switches[index]
            for ident in old:
                script.visible(ident, False)
            for ident in new:
                script.visible(ident, True)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        script.say(index)
    script.pause(45)
    native = {"format_version": 1033, "room_id": 11, "start_position": [11, 5, 10],
        "camera_origin": [0, 0], "camera_target": [320, 627], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": objects, "actors": actors, "common_resource_ids": ["5111001"], **script.finish(),
        "provenance": {"source": "KHX_fQmiFW4:3332-3487.75", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All nineteen complete panels individually visually checked. Exact Townsfolk A-E source descriptive labels use local native tellers, Cannon retains actual100016500English NPC identity, standard opcode8. Capital I at3388.0corrected from OCR lowercase l using original visible panel.",
            "camera": "scene-8120504-actor-camera-source.json establishes fixed320,627with68-113static inliers, actual59nativeYshift versus earlier canal reference1397.431. Cannon's original source top-left262,465and front direction remain unchanged throughout.",
            "scenery": "Exact same complete previously approved640x979canal base, four whole animated water frames and transparent bank/bridge foreground, translated from previous two-area x1100to local0. Native layers0base,1water,2foreground,3actors preserve proven z order. Proven native85sunbeam and exact existing5111001Ver26common dependency are explicitly mounted, no invented confetti/effect name.",
            "witnesses": "A is the actual brown-haired turquoise-vest north-facing man, individually generated once as one complete idle body. B is the same source white/gray-vest mustard-trouser generic as earlier Accomplice, reusing its complete north idle. C is the same red-shirt blue-trouser generic as earlier Local Merchant, complete north idle at90percent. D is the source blond teal-dress north-facing woman, individually generated once as one complete idle body. E is the same blue-black-haired blue-vest generic as earlier Vulgar Ruffian, complete north idle. No NPC master is invented or duplicated. All reusable generated source differences remain explicit, new raw images/reports retained.",
            "fades": "Actual source3344.625-3345.375AtoB,3361.25-3362BtoC/Dpairand3398.125-3398.875C/DtoEare black fades. Native14black pairs change only visibility under black, without invented walking entrances/exits. C and D coexist through their four pages.",
            "ambient": "Five independently visible ambient actors remain in place: source upper-left hat/olive-coat older man and pink-dress woman, upper-right pale-jacket boy and pigtail girl, lower-left green/orange-haired child facing east. Older pair generated together in one call, exactly two complete silhouettes with explicit CCowners1and2. Children reuse previously owned source-matched complete South/South/East neutral frames. Source visible foot centers and relative body heights determine stated scales90,77,93,87,95percent. Tiny ambiguous brown/white fragment at lower screen edge has no verified body and is not fabricated into a new character.",
            "positions": "Actual source witness feet A/B/E205,400,C220,400,D183,406and ambient55,250;92,249;330,248;369,248;37,340mapped at640/410plus59Y. Graphic complete-alpha ground pivots preserve source baseline. Small generated head/clothing/shadow dimensions differ explicitly, source measurements rather than generated source composition determine positions.",
            "music": "Silent original PCM scene-8120504-music-source.json confirms unchanged400302Forest across six windows.724-.796with consistent3304.6start and later loop wrap. Existing working bank retained, no playback or volume changes.",
            "termination": "Final Cannon response holds actual scene actors before normal fade and op24/op67/op4/op92. No unobserved travel, reward or recruitment."}}
    scene["status"] = "Native A Straightforward Question authored with19complete pages, four actual witness setups/five tellers, three recorded black fades, five ambient people, original Cannon and animated canal. Compilation/playback pending."
    save_authored_scene(scene, native, textures)


def whole_loop_actor(scene, ident, atlas, animation, xy, *, shown=False, layer=3,
                     frame_indices=None, scale=100, rows=1):
    """Pack already-owned complete frames, with no source-image partitioning."""
    import recreate_story_scenes as r
    asset = scene["animation_assets"][animation]
    frames = r.generated_animation_frames(asset)
    selected = frames if frame_indices is None else [frames[i] for i in frame_indices]
    data = r.generated_animation_strip(asset, selected, direction_rows=rows)
    spec = {"animation": animation, "direction_rows": rows}
    if frame_indices is not None:
        spec["frame_indices"] = frame_indices
    actor = graphic(ident, atlas, f"scene_{scene['mission_id']}_{animation}.png",
        {"generated_strip": spec}, hashlib.sha256(data).hexdigest(), list(xy), asset["frame_size"],
        visible=shown, layer=layer, animation=[1, len(selected), asset["frame_ticks"]])
    actor["image"]["event_fields"][-1] = scale
    return actor


def facility_native(scene, room, actors, script, details):
    bg = generated_asset("8120601-facility-hall.png",
        "build/release/beta/r55/scene-8120601-facility-generation.json", "KHX_fQmiFW4:3849-4147.625")
    native = {"format_version": 1033, "room_id": room, "start_position": [room, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete source tan facility hall", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "scenery": "Identical confirmed tan facility location across these three scenes. One complete generated640x684backdrop from actual3854.415, native source retained with actual whole-image aspect normalization. Tile seams, two white diamond joints, inset warm strips, left bevel/upper wall and actual lower black voids preserved. Minor trim/boundary shifts explicit. No repeated search or replacement with unrelated hall.",
            "actors": "Original complete Sieghard100010100and Dark Fina100000310NPCs. Every source Fina caption uses that exact alias through standard local native teller, not original master Dark Fina. Individually generated whole shield-ready loop replaces only the genuinely unavailable held stance. Reused already-owned front kneel supplies the matching low front pose; no NPC master or pose opcode invented.",
            "camera": "Individual scene actor-camera-source reports preserve original full-frame NPC/SIFT observations. Fixed320,568; one-pixel registration jitter is not camera motion. High-error matches into upper wall for Sieghard's unavailable shield/kneel or Fina's final shine are explicitly rejected. Valid ordinary source top-lefts233,458and233,223establish correct body/ground, never those background false fits.",
            **details}}
    save_authored_scene(scene, native, [bg])


def native_sieghards_challenge(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120601")
    if len(scene["dialogue"]) != 5:
        raise ValueError("Five complete source panels required")
    injury = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
    scene["animation_assets"]["hurt_sieghard"] = copy.deepcopy(injury["animation_assets"]["hurt_sieghard"])
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [233, 458], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100000310, "xy": [233, 223], "layer": 3},
              whole_loop_actor(scene, 200003, 30170, "shield_ready", [226, 454]),
              whole_loop_actor(scene, 200004, 30171, "hurt_sieghard", [232, 467], scale=90),
              whole_loop_actor(scene, 200005, 30172, "arrival_dust", [195, 510], layer=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la304_dungeon_tower1.acb")
    script.face(200002, 1)
    script.say(0)
    script.visible(200004, True)
    script.visible(200005, True)
    script.pause(42)
    script.visible(200005, False)
    script.face(200002, 0)
    script.say(1)
    script.visible(200004, False)
    script.visible(200001, True)
    script.face(200001, 1)
    script.say(2)
    script.say(3)
    script.visible(200001, False)
    script.visible(200003, True)
    script.say(4)
    script.pause(30)
    scene["status"] = "Native Sieghard's Challenge authored with five complete pages, actual offscreen call and dust arrival, low front pose, Fina turn and final north shield-ready challenge. Compilation/playback pending."
    facility_native(scene, 13, actors, script, {
        "source": "KHX_fQmiFW4:3849-3894.125",
        "dialogue": "All five complete original panels individually visually checked. Source Fina alias retained, exact words and punctuation, normal opcode8. First call occurs while Sieghard is genuinely offscreen.",
        "entrance": "Actual3850-3854source has Fina alone, North/back. Sieghard appears at lower floor with short gray/brown dust3855.375-3856, holds the low front pose during Fina's question, then ordinary north-facing introduction. Same confirmed source front kneel as earlier rescue, reused complete owned loop at90percent to match the actual47source-pixelvisible height against its81native-pixelalpha height. Actual exported alpha bottom106at90percentplaces232,467for284,562source ground. Independent complete-body source difference retained in scene-8120601-0607-special-pivot-source.json. No unobserved continuous walk entrance substituted.",
        "dust": "All six whole cloud states generated together, explicit CCowners3,2,1,4,5,6. Actual source cloud center approximately190,365mapped295,570, complete frames200x120pivot100,60place195,510. Source initial compact lobe expands/widens/fades,42native ticks before hide. No baked character/UI, new bank or guessed native dust opcode.",
        "shield": "Actual3887onward low North/away-facing shield-ready stance is distinct from ordinary NPC. Four complete states generated together, complete silhouette ownership and actual alpha/ground pivots. Actual source body/shadow bottom359maps native560; exported complete alpha bottom106places226,454at source ground284,560. Source report scene-8120601-0607-special-pivot-source.json preserves whole main body plus detached shield details. Gold kite shield width and costume details differ explicitly.",
        "music": "Silent scene-8120601-music-source.json confirms existing400304Tower.976at3856and.530at3880with consistent cue3821.07. Working bank unchanged, no playback.",
        "termination": "Final grand-contest challenge holds the source shield pose before normal fade and op24/op67/op4/op92. No fabricated combat or reward inside this scene."})


def native_redrawing_boundaries(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120603")
    if len(scene["dialogue"]) != 8:
        raise ValueError("Eight full pages, excluding actually blank3964.125control")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8120601")
    scene["animation_assets"] = {"shield_ready": copy.deepcopy(prior["animation_assets"]["shield_ready"])}
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [233, 458], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100000310, "xy": [233, 223], "layer": 3},
              whole_loop_actor(scene, 200003, 30173, "shield_ready", [226, 454], shown=True)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la303_dungeon_cave1.acb")
    script.face(200002, 1)
    script.say(0)
    script.face(200002, 0)
    script.say(1)
    script.face(200002, 1)
    script.say(2)
    script.visible(200003, False)
    script.visible(200001, True)
    script.move(200001, 233, 281, 3)
    script.face(200001, 1)
    script.say(3)
    script.face(200002, 0)
    script.say(4)
    script.say(5)
    script.add(87)
    script.say(6)
    script.move(200001, 233, 458, 3)
    script.face(200001, 1)
    script.visible(200001, False)
    script.visible(200003, True)
    script.music("la303_dungeon_cave1.acb")
    script.say(7)
    script.pause(30)
    scene["status"] = "Native Redrawing Boundaries authored with eight complete pages, actual shield pose, original close north approach, Fina turns and backward return/reset. Compilation/playback pending."
    facility_native(scene, 14, actors, script, {
        "source": "KHX_fQmiFW4:3932.375-4008.625",
        "dialogue": "Eight complete original panels visually checked.3964.125is genuinely an empty control and excluded. Actual unusual source wording When I say we'll grand contest is retained without invented editorial repair. Exact Fina alias uses local native teller.",
        "correction_to_draft": "Draft downed/crouched recovery is refined by actual source: opening is the same north shield-ready held pose as preceding challenge, not prone/injured. After her See ya line he stands and approaches North from233,458to233,281. She turns back South for What can't be right. No unobserved Fina walk exit is added.",
        "positions": "Actual ordinary source3962.5shows beginning ascent233,442,3966-3997shows233,281. Source3999shows South-facing backward reset in progress233,365, then return233,458and shield-ready before4007.125. Original Fina's high-error occluded body when he stands close is retained at separately confirmed233,223instead of displaced to false upper-wall63,78.",
        "music": "Silent scene-8120603-music-source.json confirms unchanged400303Cave.799at3944,.445at3978,.946at3990with cue3932.9.3996/4000cross the stop/restart and correlate poorly;4004.646at bank3.2945establishes new cue4000.705. Native87before Okay, then same bank restart before renewed final challenge. No bank replacement or playback.",
        "termination": "Actual renewed final shield-ready grand-contest line, normal fade and op24/op67/op4/op92. No combat insertion or invented defeat sequence."})


def native_all_out_battle(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120605")
    if len(scene["dialogue"]) != 6:
        raise ValueError("Six complete source pages required")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8120601")
    scene["animation_assets"]["shield_ready"] = copy.deepcopy(prior["animation_assets"]["shield_ready"])
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [233, 458], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100000310, "xy": [233, 223], "layer": 3},
              whole_loop_actor(scene, 200003, 30174, "shield_ready", [226, 454], shown=True),
              whole_loop_actor(scene, 200004, 30175, "fina_ready", [220, 213], frame_indices=[0, 3])]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la303_dungeon_cave1.acb")
    script.face(200002, 1)
    script.say(0)
    script.visible(200003, False)
    script.visible(200001, True)
    script.face(200001, 1)
    for index in (1, 2, 3):
        script.say(index)
    script.face(200002, 0)
    script.say(4)
    script.visible(200002, False)
    script.visible(200004, True)
    script.music("la320_dungeon_fortress1.acb")
    script.pause(35)
    script.say(5)
    script.pause(30)
    scene["status"] = "Native All-out Battle authored with six complete pages, original Sieghard recovery and source Fina front-ready shimmer/music change. Compilation/playback pending."
    facility_native(scene, 15, actors, script, {
        "source": "KHX_fQmiFW4:4083.75-4147.625",
        "dialogue": "All six full original panels individually visually checked, including exact quoted sarcastic concession. Actual source caption Fina, existing actor100000310, standard native opcode8. No extra thought text invented.",
        "movement": "Source first panel has Sieghard in the same low north shield-ready pose; he stands at ordinary233,457/458for his objections. Fina initially faces north, turns front for Sigh, then holds the distinct pale white/silver ready shimmer for her final challenge. Fixed spacing and camera, no fabricated duel inside this conversation.",
        "ready_pose": "Four whole complete front-ready body states generated in one call from full source4139.96and enlarged actual4146.0detail. Source-match normal NPC under that shine becomes a false upper-wall63,78fit and is rejected. Original confirmed top-left233,223anchors actual ground284,329; complete generated target64,116places220,213. Only faint complete states0and3are packaged; two generated overly bright intermediate aura states remain unselected. White bodice/hair/costume/rim differences explicitly retained in report, no crop or invented color opcode.",
        "music": "Silent scene-8120605-music-source.json confirms unchanged400303Cave.784at4094/.673at4112, then400320Fortress.991at4138with source cue4136.937.400008is a prefetched resource with no matching story cue and is not played. Existing banks unchanged.",
        "termination": "Final Give it a shot then, rich boy remains standard dialogue before normal fade and op24/op67/op4/op92. Existing actual mission/duel linkage is preserved externally, no fabricated battle opcode, stats or rewards."})


def native_birth_of_rival(value):
    """Dejected return, shocked siblings, actual burst and rival celebration."""
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120607")
    if len(scene["dialogue"]) != 21:
        raise ValueError("Twenty-one complete panels after excluding partial S")
    for index, text in [(0, "..."), (3, "I...I..."), (10, "...No, wait.")]:
        scene["dialogue"][index]["text"] = text
        scene["dialogue"][index]["provenance"]["ocr_correction"] = "Actual complete panel individually visually checked. OCR omitted ellipsis/short stammer; source punctuation retained."
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8120407")
    confetti = next(s for s in value["scenes"] if s["mission_id"] == "8120401")
    scene["animation_assets"]["hurt_sieghard"] = copy.deepcopy(prior["animation_assets"]["hurt_sieghard"])
    for name, asset in confetti["animation_assets"].items():
        if name.startswith("confetti_"):
            scene["animation_assets"][name] = copy.deepcopy(asset)
    bg = generated_asset("8120607-lower-salon-background.png",
        "build/release/beta/r55/scene-8120607-salon-generation.json", "KHX_fQmiFW4:4230.375-4438")
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [261, 684], "layer": 3},
              {"event_id": 200002, "npc_id": 100016300, "xy": [233, -108], "layer": 3, "initial_visible": False},
              {"event_id": 200003, "npc_id": 100016400, "xy": [290, -108], "layer": 3, "initial_visible": False},
              {"event_id": 200004, "npc_id": 100016500, "xy": [404, -108], "layer": 3, "initial_visible": False},
              whole_loop_actor(scene, 200005, 30180, "hurt_sieghard", [269, 524], scale=78),
              whole_loop_actor(scene, 200006, 30181, "theobald_shock", [226, 209]),
              whole_loop_actor(scene, 200007, 30182, "dietlinde_shock", [298, 237], scale=76),
              whole_loop_actor(scene, 200008, 30183, "blue_burst", [-77, -41], layer=4, scale=155),
              whole_loop_actor(scene, 200009, 30184, "theobald_cheer", [236, 451], scale=88),
              whole_loop_actor(scene, 200010, 30185, "dietlinde_cheer", [298, 461], scale=80),
              whole_loop_actor(scene, 200011, 30186, "sieghard_cheer", [266, 515], scale=84)]
    # Actual individual paper centers from4429, no generated layout oracle.
    paper_centers = [[306, 10], [266, 38], [331, 73], [244, 117], [227, 126],
                     [262, 169], [403, 246], [337, 282], [134, 320], [23, 378]]
    paper_animations = ["pale_pink", "pale_pink", "confetti_5", "confetti_8", "pale_white",
                        "pale_cream", "confetti_8", "confetti_7", "confetti_8", "confetti_6"]
    for index, (center, animation) in enumerate(zip(paper_centers, paper_animations)):
        xy = [round(center[0]*640/410)-16, round(center[1]*640/410)-16]
        actors.append(whole_loop_actor(scene, 200012+index, 30187+index, animation, xy, layer=4, rows=4))
        actors[-1]["image"]["name"] = f"scene_8120607_paper_{index}.png"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la310_dungeon_bog1.acb")
    script.face(200001, 1)
    script.move(200001, 261, 510, 1)
    for index in range(21):
        if index == 1:
            for ident in (200002, 200003):
                script.visible(ident, True)
            script.move(200002, 233, 217, 2, wait=False)
            script.move(200003, 290, 217, 2)
            script.face(200002, 0, wait=False)
            script.face(200003, 0)
        elif index == 3:
            script.visible(200001, False)
            script.visible(200005, True)
        elif index == 4:
            script.visible(200004, True)
            script.move(200004, 404, 158, 2)
            script.face(200004, 0)
        elif index == 5:
            script.visible(200002, False)
            script.visible(200003, False)
            script.visible(200006, True)
            script.visible(200007, True)
        elif index == 6:
            script.move(200004, 404, 217, 2)
            script.face(200004, 0)
        elif index == 7:
            script.add(87)
            script.visible(200008, True)
            script.say(index, wait=False)
            script.pause(100)
            script.visible(200008, False)
            script.add(1)
            continue
        elif index == 11:
            script.visible(200007, False)
            script.visible(200003, True)
            script.face(200003, 2)
        elif index == 12:
            script.visible(200006, False)
            script.visible(200002, True)
            script.face(200002, 3)
        elif index == 14:
            script.face(200002, 0, wait=False)
            script.face(200003, 0)
        elif index == 16:
            script.visible(200005, False)
            script.visible(200001, True)
            script.face(200001, 1)
        elif index == 18:
            script.music("la204_town_metropolis.acb")
            script.move(200002, 233, 451, 2)
            script.face(200002, 0)
        elif index == 19:
            script.move(200004, 404, 740, 2, wait=False)
            script.move(200003, 290, 451, 2)
            script.face(200003, 0)
        script.say(index)
    script.visible(200004, False)
    for ident in (200001, 200002, 200003):
        script.visible(ident, False)
    for ident in (200009, 200010, 200011):
        script.visible(ident, True)
    for index, center in enumerate(paper_centers):
        ident = 200012+index
        script.visible(ident, True)
        script.move(ident, round(center[0]*640/410)-16, round(center[1]*640/410)+80, 1, wait=False)
    script.pause(120)
    native = {"format_version": 1033, "room_id": 16, "start_position": [16, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete lower-framed family salon", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:4230.375-4438", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Twenty-one complete original panels individually visually checked, excluding4410.75typing prefix S. Actual source ellipsis, I...I...and...No, wait.punctuation recovered from visible panels instead of empty/short OCR. Source Seig nickname and occassion spelling retained. Exact All shared teller uses local native string; four original named NPC masters, standard opcode8.",
            "scenery_camera": "Same family salon but actual lower view includes lower doorway pillars absent from previous generated upper salon. One whole640x684lower backdrop generated once from actual4255.29, native source/whole normalization report retained, no patch assembly or repeated Data dump check. Independent static registrations establish fixed320,568throughout, rejected actual final fade4434has zero matches and is not assigned guessed coordinates.",
            "entrances": "Source4235-4246Sieghard approaches from south, actual4240ordinary261,562then261,510. He alone holds the first ellipsis. Actual4249-4251Theobald/Dietlinde walk from north side-by-side at233/290to217Ybefore first response. Native offscreen start directly continues those observed paths outside exposed684pxfield. Cannon separately enters from north/right404to158Yfor her report and steps another59South before Complete, utter defeat. No initial four-person stand-in layout.",
            "dejection": "Actual4273-4379low front pose differs from ordinary full NPC, which falsely matches left wall0,123withRGB48and is rejected. Same owned complete earlier front kneel reused at78percent to source40pxvisible body height. Independent whole source body/background difference in scene-8120601-0607-special-pivot-source.json records main body184,346,33,40and detached foot201,384,6,5. Native actual shadow ground314,607and exported alpha bottom106place269,524. He stands back North before A rival.",
            "shock": "Theobald leftward lean and Dietlinde pooled-skirt seated shock are genuinely separate held source poses, not unobserved moves to select ordinary UVframes. Both characters/all four phases generated in ONE coherent two-sibling action call, exactly eight whole bodies. Explicit complete CCowners3,1,4,2and6,5,8,7. Actual source body extents167,140,29,62and201,158,36,46establish approximately97and72native-height bodies. Theobald100percentandDietlinde76percentalign actual visible bottoms315/318. Costume/face/leg/gown differences explicit. Dietlinde stands left-facing after No, wait, then Theobald stands right-facing, both turn front for brother.",
            "burst": "Original common-bank inspection has no proven matching central blue/violet crackling payload. Whole first eight-state generation was rejected for fused aura and baked white actor-like cores. One whole eight-state corrective call produces abstract plasma-only islands. Complete CCownership1,2,3,4,(8+9),5,7,6includes detached left bead9inits single state. Source white-core anchor around205,200maps320,312, complete frames512x456at155percentplace-77,-41; generated aura/beads/brightness differ explicitly. Native nonblocking normal All panel remains open while100tickeffect runs, then whole effect hides before the next line. No invented effect master/opcode, no source grid cuts.",
            "gathering": "Original ordinary templates confirm Theobald moves south233,451for Yes!, Dietlinde follows290,451before celebrate. Cannon's separate southbound exit begins alongside her approach, actual4412at404,329then clipped below view. Three siblings remain near source-confirmed common feet, no camera-follow pan or full group departure.",
            "celebration": "Actual4427-4431shows three sustained raised-arm poses after the final dialogue, distinct from shocked poses. All twelve whole bodies/four phases of this coherent three-sibling cheer generated together in ONE call. Explicit complete component owners per character, no source row/cell partitions. Source costume/face/arm/gown differences remain factual limitations. Complete earlier generated red,magenta,blue,greenpaper rotations reused. Existing approved atlas lacks pale pink/off-white/cream, so all three missing paper families/four phases/twelvewholepiecesgeneratedtogetherinONEsource-specificcall. Ten actual4429source-derived centers/colorsandindependentfallingnativeevents, no unverified confetti common effect or generated layout as placement oracle.",
            "music": "Silent scene-8120607-music-source.json confirms existing400310Bog.996at4248/.808at4290.4305effect tail is effectively silent,4332exactconstantrejectedand4340-4360RMS.0007withno cues; stop before Noooooo. Existing400204Metropolisstarts source4401.7,.876at4405/.627at4418/.984at4430, before Theobald's gathering. Existing working banks unchanged, no playback or volume change.",
            "termination": "Actual final raised-arm/paper celebration remains for120native ticks then normal fade/op24/op67/op4/op92. No fabricated victory reward, new battle or recruitment mechanic."}}
    scene["status"] = "Native Birth of a Rival authored with21complete pages, source entrances, low dejection, paired shocked poses, actual temporary burst, separate gathering/exit and final three-sibling raised-arm/confetti celebration. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_blessed_determination(value):
    """Facility discussion, isolated resolve and the actual family summons."""
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120701")
    if len(scene["dialogue"]) != 30:
        raise ValueError("Thirty complete source panels required")
    scene["dialogue"][24]["text"] = "I..."
    scene["dialogue"][24]["provenance"]["ocr_correction"] = "Actual4728.0panel visibly has I..., independently retained before the separate completed declaration."
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8120601")
    scene["animation_assets"]["shield_ready"] = copy.deepcopy(prior["animation_assets"]["shield_ready"])
    hall = generated_asset("8120601-facility-hall.png",
        "build/release/beta/r55/scene-8120601-facility-generation.json", "KHX_fQmiFW4:3849-4147.625,4508.625-4670")
    private = generated_asset("8120701-private-spotlight-background.png",
        "build/release/beta/r55/scene-8120701-spotlight-generation.json", "KHX_fQmiFW4:4680.5-4697.125")
    salon = generated_asset("8120607-lower-salon-background.png",
        "build/release/beta/r55/scene-8120607-salon-generation.json", "KHX_fQmiFW4:4230.375-4438,4706.875-4793")
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [233, 458], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100000310, "xy": [233, 223], "layer": 3},
              {"event_id": 200003, "npc_id": 100010100, "xy": [1162, 428], "layer": 3, "initial_visible": False},
              {"event_id": 200004, "npc_id": 100010100, "xy": [2061, 510], "layer": 3, "initial_visible": False},
              {"event_id": 200005, "npc_id": 100016300, "xy": [2033, -108], "layer": 3, "initial_visible": False},
              {"event_id": 200006, "npc_id": 100016400, "xy": [2090, -108], "layer": 3, "initial_visible": False},
              whole_loop_actor(scene, 200007, 30200, "shield_ready", [226, 454], shown=True),
              whole_loop_actor(scene, 200008, 30201, "declaration", [2066, 515], scale=84)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la302_dungeon_forest1.acb")
    script.face(200002, 1)
    for index in range(30):
        if index == 2:
            script.face(200002, 0)
        elif index == 3:
            script.visible(200007, False)
            script.visible(200001, True)
            script.face(200001, 1)
        elif index == 4:
            script.move(200002, 233, 281, 2)
            script.face(200002, 0)
        elif index == 5:
            script.face(200002, 1)
        elif index == 6:
            script.face(200002, 0)
        elif index == 8:
            script.face(200002, 1)
        elif index == 9:
            script.move(200001, 233, 428, 2)
            script.face(200001, 1)
        elif index == 11:
            script.move(200002, 233, 252, 2)
            script.face(200002, 1)
        elif index == 12:
            script.face(200002, 0)
        elif index == 16:
            script.face(200002, 1)
        elif index == 17:
            script.move(200002, 233, -116, 3)
            script.visible(200002, False)
            script.face(200001, 0)
        elif index == 18:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200001, False)
            script.visible(200003, True)
            script.face(200003, 0)
            script.camera(1220, 568)
            script.add(87)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 21:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200003, False)
            script.visible(200004, True)
            script.face(200004, 1)
            script.camera(2120, 568)
            script.music("la308_dungeon_way1.acb")
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 22:
            script.visible(200005, True)
            script.visible(200006, True)
            script.move(200005, 2033, 158, 2, wait=False)
            script.move(200006, 2090, 158, 2)
            script.face(200005, 0, wait=False)
            script.face(200006, 0)
        elif index == 24:
            script.face(200004, 0)
        elif index == 25:
            script.add(87)
            script.visible(200004, False)
            script.visible(200008, True)
        elif index == 26:
            script.visible(200008, False)
            script.visible(200004, True)
            script.face(200004, 1)
        elif index == 27:
            script.move(200005, 2033, 392, 2, wait=False)
            script.move(200006, 2090, 392, 2)
            script.face(200005, 0, wait=False)
            script.face(200006, 0)
        script.say(index)
    script.pause(45)
    objects = []
    for asset, x, name in [(hall, 0, "complete returned tan facility"), (private, 900, "complete isolated olive spotlight stage"),
                            (salon, 1800, "complete returned lower family salon")]:
        objects.append({"name": name, "texture": asset["sha256"], "provenance": asset["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [x, 0], "scale_percent": 100, "layer": 0}]})
    native = {"format_version": 1033, "room_id": 17, "start_position": [17, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [43, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(43)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:4508.625-4793", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All thirty complete English panels individually visually checked. Source Fina alias, original Sieghard/Theobald/Dietlinde names and original English masters retained. Separate I...panel precedes actual full announcement. Standard native opcode8, no invented surgery outcome speech or thoughts.",
            "locations": "Three separately confirmed actual settings are packaged side-by-side in ONE native room: facility at0, isolated private stage at900, lower salon at1800. Cameras320/1220/2120,568change only under real black transition fades, not a visible pan through unrelated locations. Existing complete source-matched facility and salon reused without new search/replacement. Distinct private source stage is newly generated once because older brown family spotlight does not match this olive-yellow black-void beam.",
            "facility": "scene-8120701-actor-area-source.json confirms original Fina233,223North, then South; actual South58step to281, North/South turn sequence, North29step to252and final North departure. Sieghard's first three pages are the actual same low Northshield-ready stance, whole approved loop at226,454, then original North233,458. His plea advances29North to428. Fina's departing body becomes false upper-wall62,78fit and is hidden after actual North exit, not left onscreen at that false match.",
            "reflection": "Original ordinary South Sieghard actually matches RGB17at local262,428for all three private pages. One complete opaque640x684black-void/soft muted olive beam background generated from4680.5with explicit provenance, no brown stand-in or missing hall behind. Actor remains original normal palette above background, no permanent color opcode.",
            "family": "First formal summons page has Sieghard alone at261,510. Original two siblings enter from north only after it, stop at233/290,158; full costume matches18-24RGB. He turns South for I..., then actual open-arm formal declaration pose replaces only that held special moment. Four whole source-specific low-open-hand states generated together in one call, distinct from previous high-Vcheer, complete2Downership. Source hand/hair/armor differences remain explicit. He returns original North before D-dear siblings. Both siblings advance234South to392for the actual midnight command, then hold until final fade.",
            "music": "Silent scene-8120701-music-source.json confirms unchanged400302Forest.994at4518/.991at4610, to stop under private transition;4685is actual constant/silent and rejected as cue. Existing400308Way.984at4718implies4699.774startwithsalon.4730crossesfade/stop,.263;4737and4760constant/silent,4743-4778no cue, so native87before the full soldier announcement. No assumption that resource list is cue order, no audio bytes replaced or playback.",
            "termination": "The final No questions, Sieghard. You will come. Is that clear? holds all three in original source arrangement before normal fade/op24/op67/op4/op92. No invented next-room travel, battle or rewards."}}
    scene["status"] = "Native Blessed Determination authored with30complete pages, actual facility turns/steps/exit, isolated reflection, two real transitions, source family entrance/open-arm declaration and stern approach. Compilation/playback pending."
    save_authored_scene(scene, native, [hall, private, salon])


def native_test_of_resolution(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120705")
    if len(scene["dialogue"]) != 15:
        raise ValueError("Fifteen complete original panels required")
    bg = generated_asset("8120705-complete-parlor-base.png",
        "build/release/beta/r55/scene-8120705-parlor-generation.json", "KHX_fQmiFW4:4959.125-5089.625,5294.125-5394.25")
    haze = generated_asset("8120705-warm-parlor-haze.png",
        "build/release/beta/r55/scene-8120705-haze-generation.json", "KHX_fQmiFW4:4992.125-5089.625")
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [261, 867], "layer": 3},
              {"event_id": 200002, "npc_id": 100016300, "xy": [233, 281], "layer": 3},
              {"event_id": 200003, "npc_id": 100016400, "xy": [290, 281], "layer": 3},
              whole_loop_actor(scene, 200004, 30210, "theobald_ready", [236, 281], scale=88),
              whole_loop_actor(scene, 200005, 30211, "dietlinde_ready", [293, 280], scale=88),
              graphic(200006, 30212, "scene_8120705_warm_haze.png", {"source": haze["path"]}, haze["sha256"],
                      [0, -75], [640, 1153], layer=2)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 1037])
    script.music("la310_dungeon_bog1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.say(0)
    script.move(200001, 261, 517, 2, wait=False)
    script.camera(320, 568, 3, wait=False)
    script.add(1)
    for index in range(1, 15):
        if index == 5:
            script.face(200002, 0)
        elif index == 8:
            script.face(200003, 0)
        elif index == 11:
            script.add(87)
            script.visible(200002, False)
            script.visible(200004, True)
        elif index == 12:
            script.visible(200003, False)
            script.visible(200005, True)
        elif index == 14:
            script.music("la320_dungeon_fortress1.acb")
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 18, "start_position": [18, 5, 17],
        "camera_origin": [0, 0], "camera_target": [320, 1037], "dimensions": [12, 30],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(12)],
        "objects": [{"name": "complete high-window parlor and lower entry corridor", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 1153], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:4959.125-5089.625", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All fifteen original complete English panels individually visually checked, actual original Sieghard100010100/Theobald100016300/Dietlinde100016400English names, standard native opcode8. No invented family-history paragraph or duel text.",
            "complete_room": "One complete640x1153parlor generated from actual lower/upper/night source views, normal-light base explicitly compensated for separate below-actor warm haze and later above-actor night wash. Native generated original retained, whole logical X/Ynormalization and actual ratio recorded. Window clipping/central panel/brightness and small furniture differences remain explicit, no invented original archive attribution.",
            "camera": "Generic initial three-inlier affine is rejected. scene-8120705-camera-lower-source.json retains twelve independent lower side-floor/stair feature displacements: median300.583sourcepixels, native469Y. Thus actual initial camera320,1037to320,568while Sieghard walks North, full source extent1153. Native30rows1740exceed1037+692.5=1729.5. No guessed shortened room or omitted entry corridor.",
            "entrance": "Original whole North Sieghard source4971.875normalizedcorrelation.864at167,255establishes native261,398plus469cameraoffset=261,867. He is alone in lower view for Brother? Sister?and walks350North to261,517as camera rises. Upper siblings already wait at233/290,281with backs facingNorth, initially outside lower camera. Subsequent ordinary templates15-22RGBsource confirm positions, no teleport or replacement pose used for entrance.",
            "turns": "Theobald remains facingNorththrough Let us continue discussion, turnsSouthbefore I oppose it. Dietlinde remainsNorthuntil I am against this as well, thenSouth. Actual original actor coordinates stay fixed on platform; source short ready-frame template shifts of1-2pixelsare not scripted as unobserved moves.",
            "readiness": "Theobald adopts actual raised-arm/small slim source-prop held stance before Are you now; Dietlinde follows before You refuse to change your mind. Both four-phase complete actions/eightwholebodiesgeneratedtogetherinONEspecificcall, explicit complete CCowners3,1,4,2and7,6,8,9. Whole generated poses88percentalign source ordinary feet385using actual exported alpha bottom118/119. No guessed weapon mechanic, master or pose opcode. Original ordinary NPCs retained for rest of scene.",
            "warm_light": "Source broad warm olive/beige haze changes scenery while original sprites retain normal colors. Complete generated640x1153wash layer2above base0and below original/custom actors3. Its measured peak535is translated-75to actual platform pool460, rather than tinting actors or accepting misplaced beam. Minor opacity/edge differences remain explicit.",
            "music": "Silent scene-8120705-music-source.json establishes unchanged400310Bog.974at4974/.709at5010/.647at5050/.922at5064.5069crossesstop,.283and5073isRMS.00077withnocue, supporting native87before Are you now.5084confirms actual400320Fortress.951, so it begins before the last Theobald challenge rather than being assumed from q4order. Existing working audio bytes retained, no playback.",
            "termination": "Final You will have to get past us first remains in standard window with actual ready figures before normal fade/op24/op67/op4/op92. Existing mission duel linkage remains external; no fabricated battle stats, results or rewards."}}
    scene["status"] = "Native Test of Resolution authored with15complete pages, full lower corridor/upward camera entrance, original sibling turns and separate source ready poses under warm below-actor haze. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_sieghards_departure(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120707")
    if len(scene["dialogue"]) != 11:
        raise ValueError("Eleven full panels excluding duplicated Yes, typing prefix")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "8120705")
    bg = copy.deepcopy(previous["authored_textures"][0])
    night = scene["animation_assets"]["night_wash"]
    frame = r.generated_animation_frames(night)[0]
    actors = [{"event_id": 200001, "npc_id": 100010100, "xy": [261, 517], "layer": 3},
              {"event_id": 200002, "npc_id": 100016300, "xy": [233, 281], "layer": 3},
              {"event_id": 200003, "npc_id": 100016400, "xy": [290, 281], "layer": 3},
              graphic(200004, 30213, "scene_8120707_night_wash.png", {"generated_frame": {"animation": "night_wash", "index": 0}},
                      hashlib.sha256(frame).hexdigest(), [-8, -8], night["frame_size"], layer=4),
              whole_loop_actor(scene, 200005, 30214, "siblings_toast", [244, 282], scale=80)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0)
    for index in range(11):
        if index == 3:
            script.move(200001, 261, 574, 2)
            script.face(200001, 0)
        elif index == 4:
            script.move(200001, 261, 740, 2)
            script.visible(200001, False)
            script.face(200002, 3)
        elif index == 5:
            script.face(200003, 2)
        elif index == 8:
            script.move(200002, 247, 281, 2, wait=False)
            script.move(200003, 276, 281, 2)
            script.face(200002, 3, wait=False)
            script.face(200003, 2)
            script.visible(200002, False)
            script.visible(200003, False)
            script.visible(200005, True)
        script.say(index)
    script.pause(60)
    native = {"format_version": 1033, "room_id": 19, "start_position": [19, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete returned high-window family parlor", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 1153], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:5294.125-5394.25", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Eleven complete original panels individually visually checked.5361.5Yes,is the typing prefix of complete5366.25Yes, with extraordinary beautyand excluded, not replayed as a duplicate utterance. Exact existing named English NPCs and standard opcode8.",
            "camera": "Actual static architecture registration946-466inliers fixes320,568throughout source including departure and final toast. Draft follow-down-and-return camera rejected; no unobserved pan added. Same complete already generated parlor base reused, no new search or replacement background.",
            "night": "Absolute-color source fits fail because actual original sprites are uniformly darkened. scene-8120707-night-actor-source.json proves whole native pose correlations.881/.892/.890at261,517;233,281;290,281, with opaque RGBmedians47-50percentoforiginal. Source-fitted black alpha least squares.5395/.5292/.5278gives ownership_alpha135. Full original NPCs retained unchanged under actual above-actor wash, no guessed ambient opcode.",
            "wash_ownership": "Two raw native imagegen attempts failed direct alpha and are retained as rejected direct textures. Corrective source contains one unambiguous complete connected black-ink veil against three white background openings. Exact optional maxRGB<80qualification selects that whole2Dinkobject, sets only qualified originally-nonsilent alpha to source-fitted135, and leaves white openings genuinely clear. Explicit qualified CCstatistics/nativehash in scene-8120707-night-wash-ownership-source.json. No hand-painted pixels, row/cell/grid/gap separation or original-PNG color edits. Entire source image X/Ynormalization aligns the actual source pane bottom278, covering all recorded684pxupper view plus100pxmargin; unrecorded lower-corridor lighting is explicitly not source-matched. Native frame656x800with8pxpaddingplaced-8,-8preserves full whole veil geometry.",
            "farewell": "Ordinary original Sieghard facesNorthfor victory acknowledgement, stepsSouthfrom517to574andfacesSouthforhis promise, then actually leavesSouthafter that complete page. Bounded whole original South-pose correlation.8985at167,368in scene-8120707-promise-pose-source.json proves the step and ordinary pose despite RGB57.96under darkness. Source camera stays fixed while he exits below field. Theobald then turnsEasttoDietlinde, sheWesttowardhim, preserving their separate proud reactions. No invented defeat injury or lingering stand-in.",
            "toast": "Both make small actual inward approaches, then whole paired toast replaces only their special shared held gesture. All four complete paired states/eightbodiesgeneratedtogetherinONEcall. Initial source with an extra Dietlinde hand rejected; one whole corrective call restores two arms/two hands each. Explicit whole ensemble CCowners1,2,12,13, no individual cuts. Native80percentand visible floor baseline386place244,282; cups larger and pair proportions denser than actual source remain explicit limitations. Same night wash above the pair preserves source lighting.",
            "music": "Silent original PCM scene-8120707-music-source.json confirms existing400303Cave.884at5323/.982at5345/.985at5368/.920at5383with proper loop wrap. No replacement audio bank, playback or volume changes.",
            "termination": "Actual final toast to Sieghard's future holds for60native ticks before normal fade/op24/op67/op4/op92. No invented rewards or later scene dialogue."}}
    scene["status"] = "Native Sieghard's Departure authored with11complete pages, unchanged original NPCs under source-fitted night wash, actual fixed-camera south exit, proud turns and coherent whole paired toast. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def original_armor_actor(ident, npc, xy, *, shown=True, uv=None, square=False):
    """Use the existing whole native PNG and reader-proven pixel UV offsets."""
    actor = {"event_id": ident, "npc_id": int(npc), "xy": list(xy), "layer": 3,
             "initial_visible": shown,
             "event_fields": [116 if square else 58, 116, 23, 52, 58, 58, 186]}
    if uv is not None:
        actor["npc_image_settings_hex"] = struct.pack(">hh7B", *uv, 0, 0, 0, 0, 3, int(shown), 0).hex()
    return actor


def inspect_missing_source_panels(mission):
    """Recover source text missed by automatic cinema-region classification."""
    import numpy as np
    import recreate_story_scenes as r
    from PIL import Image, ImageDraw
    from plan_story_scenes import Ocr
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    start, end = scene["source"]["window_seconds"]
    source = value["sources"][scene["source"]["recording"]]
    x, y, w, h = source["viewport"]
    command = [r.FFMPEG, "-v", "error", "-ss", str(start), "-t", str(end-start),
        "-i", str(r.recording(scene["source"]["recording"])), "-an", "-vf",
        f"fps=4,crop={w}:{h}:{x}:{y},scale=410:720", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
    process = subprocess.Popen(command, stdout=subprocess.PIPE)
    ocr = Ocr(mission+"-missed")
    previous = best = None
    best_count, best_time = 0, None
    pages = []
    def finish():
        nonlocal previous, best, best_count, best_time
        if best is not None:
            text = ocr.read(best[442:702])
            words = [" ".join(word["text"] for word in line["words"]) for line in text["lines"]]
            if len(words) >= 2:
                path = ROOT/f"Temporary/story-scene-planning/{mission}-recovered-{best_time}.png"
                Image.fromarray(best).save(path)
                pages.append({"seconds": best_time, "ocr_text": "\n".join(words),
                    "frame_png_path": path.relative_to(ROOT).as_posix(),
                    "frame_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        previous = best = None
        best_count, best_time = 0, None
    try:
        index = 0
        while True:
            raw = process.stdout.read(410*720*3)
            if not raw:
                break
            image = np.frombuffer(raw, np.uint8).reshape(720, 410, 3)
            white = np.min(image[450:702, 12:380], axis=2) > 145
            blue = image[450:702, 12:380]
            has_window = float(((blue[:, :, 2] > blue[:, :, 0]*1.5) & (blue[:, :, 2] > 30)).mean()) > .75
            count = int(white.sum())
            if count > 4 and has_window:
                retained = (white & previous).sum()/max(1, previous.sum()) if previous is not None else 1
                if retained < .65:
                    finish()
                if count >= best_count:
                    best, best_count, best_time = image.copy(), count, round(start+index/4, 3)
                previous = white.copy()
            else:
                finish()
            index += 1
        finish()
    finally:
        process.stdout.close()
        process.wait()
        ocr.close()
    evidence = {"source": scene["source"], "method": "Original muted frames only, established installed Windows OCR with explicit442..702dialogue region. Draft classification missed actual windows; every recovered panel still requires individual visual authoring. No original game text invented.", "pages": pages}
    (ROOT/f"build/release/beta/r55/scene-{mission}-recovered-panels.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")
    panel = Image.new("RGB", (1640, 298*((len(pages)+3)//4)), "#dddddd")
    draw = ImageDraw.Draw(panel)
    for index, page in enumerate(pages):
        x, y = index % 4*410, index//4*298
        panel.paste(Image.open(ROOT/page["frame_png_path"]).crop((0, 442, 410, 720)), (x, y+20))
        draw.text((x+4, y+2), f"{index} {page['seconds']}", fill="black")
    panel.save(ROOT/f"Temporary/story-scene-planning/{mission}-recovered-dialogue.png")
    print(json.dumps({"mission": mission, "source_panels": len(pages)}), flush=True)


def native_armor_of_veritas(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120801")
    if len(scene["dialogue"]) != 10:
        raise ValueError("Ten complete original armor panels required")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8120701")
    scene["animation_assets"]["declaration"] = copy.deepcopy(prior["animation_assets"]["declaration"])
    bg = generated_asset("8120801-complete-autumn-path.png",
        "build/release/beta/r55/scene-8120801-autumn-generation.json", "KHX_fQmiFW4:5481.625-5573")
    positions = [(100000800, [261, 287]), (100001600, [175, 139]),
                 (100001700, [317, 198]), (100001800, [61, 256]),
                 (100002000, [403, 109]), (100004200, [459, 169]),
                 (100004300, [233, 22])]
    actors = [original_armor_actor(200001+i, npc, xy, square=npc == 100001800)
              for i, (npc, xy) in enumerate(positions)]
    actors += [{"event_id": 200008, "npc_id": 100010100, "xy": [261, 549], "layer": 3},
               original_armor_actor(200009, 100001900, [261, 462], shown=False),
               whole_loop_actor(scene, 200010, 30220, "declaration", [266, 554], scale=84),
               whole_loop_actor(scene, 200011, 30221, "gold_transform", [-64, 4], scale=150, layer=4),
               whole_loop_actor(scene, 200012, 30222, "armored_ready", [259, 529], scale=105)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la101_event_initiate.acb")
    script.face(200008, 1)
    for index in range(10):
        if index == 3:
            script.camera(320, 685, 2)
            script.add(70, script.actor(200008)+struct.pack(">4i", 5, 80, 0, 0))
            script.pause(80)
            script.face(200008, 0)
            script.visible(200008, False)
            script.visible(200010, True)
            script.pause(70)
            script.visible(200010, False)
            script.visible(200011, True)
            script.pause(80)
            script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
            script.visible(200011, False)
            script.visible(200009, True)
            script.face(200009, 0)
            script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
        elif index == 4:
            script.face(200009, 1)
            script.camera(320, 568, 2)
        elif index == 6:
            script.move(200006, 403, 345, 2, vertical_first=True)
            script.face(200006, 2)
            script.face(200009, 3)
        elif index == 7:
            script.move(200004, 61, 373, 2)
            script.face(200004, 3)
            script.face(200009, 2)
        elif index == 8:
            script.face(200001, 0)
        elif index == 9:
            script.music("la007_battle_midboss.acb")
            script.visible(200009, False)
            script.visible(200012, True)
        script.say(index)
    script.pause(40)
    native = {"format_version": 1033, "room_id": 20, "start_position": [20, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete autumn transformation path", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 801], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:5481.625-5573", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Ten complete source panels, existing exact English named tellers. Armored Sieghard keeps existing Sieghard100010100 caption. Silent high winged purple/gray figure is source-matched Frost100004300, not Earth. No invented eighth ally or transformation speech.",
            "original_forms": "scene-8120801-original-armor-fit-source.json establishes all seven existing whole native PNGs with RGB16-21. First two native event shorts are58x116, Flame116x116, scale186; collision23,52,58,58retained. Native default four-phase timing remains unchanged. Whole original PNG source UV inspection is not artwork export or slicing.",
            "camera": "scene-8120801-camera-source.json proves actual75.07videoY static registration,117native south pan during armor inspection, then return568. Complete640x801background includes actual lower continuation, original native generation retained with explicit approved whole-image normalization.24blank native rows meet max(1385,685+692.5).",
            "transformation": "Actual human North ellipsis uses proven native icon5emo_tinmoku/anime through the existing global reaction-icon path, followed by source South low-open-arm stance reused from exact approved declaration action. Native goldcore/radialpayload was unavailable. Eight whole action states generated together in ONE source-specific call; full2Dcomponent ownership4,3,2,1,8,7,6,5at alpha32rejects only faint inter-object bridges. Measured whitecore source205,312plus117cameraoffset gives native320,604, matching normalized pivot256,400at150percent and XY-64,4. Generated halo opacity/radial geometry remains approximate. Known actual white op14pair reveals original Earth armor only after flash.",
            "formation": "Source original UV fit and actual recorded positions prove only Bolt459,169to403,345and Flame61,256to61,373approach. Dark remains261,287; other four remain fixed. Earth initially South, turnsNorthbefore return pan, Easttoward Bolt then Westtoward Flame. Compact final ready stance is newly generated only after ordinary original variants fail source fit, with explicit first-four whole-body ownership and source-ground651using measured export alpha bottom116. Generated shield/body proportions remain approximate.",
            "music": "Silent source PCM confirms existing400101Initiate through5555.953.400007Midboss.947at5570.947matches bank4.749, actualcue5565.251, so begins only before final Sieghard challenge. Working banks unchanged. No scene common bank is asserted for opcode70, whose existing global reaction-icon path is retained.",
            "termination": "Final challenge retains recorded cast and normal window, then native fade/op24/op67/op4/op92. Battle belongs to existing external mission linkage, no invented battle content."}}
    scene["status"] = "Native Armor of Veritas authored with all ten panels, seven original forms, source117camera pan, ellipsis, whole gold transformation/white flash and measured two-actor formation. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_beautiful_end(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8120809")
    if len(scene["dialogue"]) != 35:
        raise ValueError("Thirty-five complete original ending panels required")
    scene["dialogue"][12]["text"] = "Just the other day...I also underwent body modifications!"
    scene["dialogue"][12]["provenance"]["review"] = "Actual6145.75source panel individually inspected: capital I, not OCR lowercase l."
    scene["dialogue"][22]["text"] = "Finally..."
    scene["dialogue"][22]["provenance"]["review"] = "Actual6235.875source panel individually inspected: three periods, replacing invalid OCR encoding."
    first = next(s for s in value["scenes"] if s["mission_id"] == "8120101")
    declaration = next(s for s in value["scenes"] if s["mission_id"] == "8120701")
    scene["animation_assets"]["campfire"] = copy.deepcopy(first["animation_assets"]["campfire"])
    scene["animation_assets"]["declaration"] = copy.deepcopy(declaration["animation_assets"]["declaration"])
    gallery = generated_asset("8120809-complete-palace-gallery.png",
        "build/release/beta/r55/scene-8120809-gallery-generation.json", "KHX_fQmiFW4:6039.625-6219")
    camp = generated_asset("8120809-complete-camp-background.png",
        "build/release/beta/r55/scene-8120809-camp-generation.json", "KHX_fQmiFW4:6234.25-6343.625")
    actors = [{"event_id": 200001, "npc_id": 100000310, "xy": [375, 403], "layer": 3},
              original_armor_actor(200002, 100001900, [-108, 315]),
              original_armor_actor(200003, 100001900, [147, 315], shown=False, uv=[58, 580]),
              original_armor_actor(200004, 100001900, [89, 315], shown=False, uv=[0, 464], square=True),
              whole_loop_actor(scene, 200005, 30223, "gold_duel", [102, 319], scale=120),
              whole_loop_actor(scene, 200006, 30224, "blue_duel", [279, 140], scale=170),
              {"event_id": 200007, "npc_id": 100010100, "xy": [1261, 286], "layer": 3, "initial_visible": False},
              {"event_id": 200008, "npc_id": 100002300, "xy": [1348, 437], "layer": 3, "initial_visible": False},
              {"event_id": 200009, "npc_id": 100005500, "xy": [1317, 520], "layer": 3, "initial_visible": False},
              {"event_id": 200010, "npc_id": 100009900, "xy": [1204, 549], "layer": 3, "initial_visible": False},
              whole_loop_actor(scene, 200011, 30225, "seated_cid", [1166, 528], scale=59),
              {"event_id": 200012, "npc_id": 100010000, "xy": [1203, 804], "layer": 3, "initial_visible": False,
               "event_fields": [116, 116, 23, 52, 58, 58, 186]},
              whole_loop_actor(scene, 200013, 30226, "campfire", [1146, 122]),
              whole_loop_actor(scene, 200014, 30227, "declaration", [1266, 378], scale=84)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([433, 568])
    script.music("la101_event_initiate.acb")
    script.face(200001, 3)
    script.face(200002, 3)
    for index in range(35):
        if index == 1:
            script.move(200002, 147, 315, 2, wait=False)
            script.camera(320, 568, 2, wait=False)
            script.add(1)
            script.face(200002, 3)
            script.face(200001, 2)
        elif index == 5:
            script.face(200001, 0)
        elif index == 10:
            script.face(200001, 2)
        elif index == 12:
            script.visible(200002, False)
            script.visible(200003, True)
        elif index == 13:
            script.visible(200003, False)
            script.visible(200002, True)
            script.face(200002, 3)
        elif index == 14:
            script.visible(200002, False)
            script.visible(200004, True)
        elif index == 15:
            script.face(200001, 0)
        elif index == 16:
            script.visible(200004, False)
            script.visible(200002, True)
            script.face(200002, 3)
        elif index == 17:
            script.face(200001, 2)
        elif index == 20:
            script.say(index, wait=False)
            script.pause(45)
            script.visible(200001, False)
            script.visible(200002, False)
            script.visible(200005, True)
            script.visible(200006, True)
            script.pause(120)
            script.add(1)
            continue
        elif index == 21:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200005, False)
            script.visible(200006, False)
            for ident in (200007, 200008, 200009, 200010, 200011, 200013):
                script.visible(ident, True)
            script.face(200007, 0, wait=False)
            script.face(200008, 1, wait=False)
            script.face(200009, 3, wait=False)
            script.face(200010, 2)
            script.camera(1320, 568)
            script.music("la309_dungeon_volcano1.acb")
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 23:
            script.face(200008, 2)
            script.face(200010, 1)
        elif index == 24:
            script.face(200009, 1)
        elif index == 25:
            script.face(200009, 2)
        elif index == 26:
            script.move(200010, 1204, 490, 2)
            script.face(200010, 2)
        elif index == 27:
            script.camera(1320, 687, 2, wait=False)
            script.move(200009, 1317, 579, 2)
            script.face(200009, 2)
            script.face(200010, 0)
        elif index == 28:
            script.face(200008, 0)
            script.visible(200012, True)
            script.move(200012, 1203, 581, 2, wait=False)
            script.say(index)
            script.add(1)
            script.face(200012, 1)
            continue
        elif index == 31:
            script.face(200008, 1, wait=False)
            script.face(200009, 1, wait=False)
            script.face(200010, 1)
        elif index == 32:
            script.move(200007, 1261, 373, 2)
            script.face(200007, 0)
            script.visible(200007, False)
            script.visible(200014, True)
        elif index == 34:
            script.move(200009, 1261, 522, 3, vertical_first=True)
            script.face(200009, 1)
        script.say(index)
    script.pause(40)
    objects = []
    for asset, x, size, name in [(gallery, 0, [753, 684], "complete palace gallery"),
                                 (camp, 1000, [640, 803], "complete returned campfire clearing")]:
        objects.append({"name": name, "texture": asset["sha256"], "provenance": asset["provenance"],
            "parts": [{"rectangle": [0, 0, *size], "translation": [x, 0], "scale_percent": 100, "layer": 0}]})
    native = {"format_version": 1033, "room_id": 21, "start_position": [21, 7, 9],
        "camera_origin": [0, 0], "camera_target": [433, 568], "dimensions": [29, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(29)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": "KHX_fQmiFW4:6039.625-6344", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Thirty-five complete actual panels in standard native opcode8. Blank6064.875and Ah,typing-prefix6120.875/6121.125excluded. Complete6204supplies exact final period in Oh? Let's see if your words ring true. Source6145.75capital I and6235.875Finally...visually corrected from OCR, no invalid encoding retained. Actual Fina uses exact local native alias, all other English existing master names retained.",
            "gallery_camera": "Independent static source registration proves first camera433,568and113nativewest pan to320,568as offscreen armored Sieghard enters from west. Fina remains375,403, EastfirstthenWesttoward arriving armor, Southduring concerns and For Aldore, Westagainfor final response. Complete753x684gallery generated once from actual reference with real right continuation, not stretched source screenshot or unrelated palace.",
            "original_armor": "Pinned source-reader proof scene-812-original-uv-reader-source.json establishes page image shorts are pixel offsets added to frame animation/direction offsets. Original Earth wholePNG retained. Normal58x116at147,315facesEast. Source6145.75raised arms uses exact staticUV58,580withSouth0and58x116. Source6164.125whole wide sword is116x116UV0,464at89,315, RGB14/corr.902; the partial58x116match is explicitly rejected. Returns ordinaryEastat6176.25. No original frame exported/cropped, no guessed metadata timing or pose opcode.",
            "duel": "After final Fina Gladly actual6216-6219both remain stationary and power up simultaneously: Earth golddouble-ringtoheldaura, Fina smallreadybodyonvioletfloorwithtallblue/violetflames. All eight whole participant/aura states generated together in ONEspecificcall. Explicit complete2Downershipgroups include detached goldfragments, no gap/gridpartition. Measured floor/sourcebodypivots drive independent ensemble scales120/170; source armor/body size difference is compensated at native event scale, generated redboots/smoke-like flame/shape differences remain explicit. No invented Fina departure or unrecorded fullwhite flash.",
            "camp": "Actual black transition changes camera to separate camparea1000, base generated from actual6234.25and6318.375with original generation/provenance. Existing approved whole8framefire+smoke reused at1146,122, no unrelated fire or baked duplicate. Original Sieghard261,286South; Raegen348,437NorththenWest/South/North; Citra317,520EastthenNorth/West, Folka204,549WestthenNorth. Source Raegen normal-form RGB/correlation variability is retained as a limitation; valid original source master/defaultscale186kept rather than guessed alternate scale or asset.",
            "cid": "Source Cid is low seated atground200,589, not ordinary standing NPC. Four whole seated/listening/nodding bodies generated in one call, explicit CCowners1,3,4,2. Measured exported alpha top10/bottom103,59percentscale gives55nativebodyheight and foot589atXY166,528pluscamp1000. Existing Cid100009800teller preserved, no invented master.",
            "camp_camera_and_routes": "Static103-123inlier source registration proves119nativedownpan already by6279WakeIgnacio, not later draft cutoff. Camera1320,568to1320,687while Citra stepsSouth59to317,579and Folka turnsSouth. Prior FolkaNorth59to204,490source cryreaction retained. Ignacio is unseen below actualfieldedge803initially, no invented sleeping graphic. Original116x116body entersNorthfrom203,804to203,581duringHuh,matching actual6289corr.91/RGB16.4. Before retelling Sieghard stepsSouth87to261,373and adopts exact existing declaration wholeloop at266,378. Citra finally rushesNorth57thenWest56to261,522and facesNorth for source S-stop.24rows1392meet687+692.5.",
            "music": "Silent PCM confirms unchanged400101Initiate.991/.992/.705/.979through gallery. Actual400309Volcano cue6224.724matches6285bank60.276.988and6335.985loop42.997. Begin Volcano under camp blacktransition, preserve existing bank bytes and source fire. No audio playback or volume changes.",
            "termination": "Final Citra stop remains in standard native window with complete campcast/fire before normal native fade/op24/op67/op4/op92. No invented following story, rewards or battle."}}
    scene["status"] = "Native A Beautiful End authored with35complete pages, original armor normal/raisedarm/wholewideSwordUVs, simultaneous whole duel powerup, camp return, seated Cid, camera119, Ignacio entrance and retelling stop. Compilation/playback pending."
    save_authored_scene(scene, native, [gallery, camp])


def native_rite_of_prayer(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170101")
    if len(scene["dialogue"]) != 9:
        raise ValueError("Nine actual complete source opening panels required")
    bg = generated_asset("8170101-complete-night-shrine.png",
        "build/release/beta/r55/scene-8170101-shrine-generation.json", "rleruhFvrEE:11.49,82")
    title = generated_asset("8170101-event-title.png",
        "build/release/beta/r55/scene-8170101-title-source.json", "rleruhFvrEE:33")
    title["provenance"] = {"source": "rleruhFvrEE:33", "method": "Complete exact cyan title glyph two-dimensional ownership. Native op121 supplies existing gold line and dark banner. Original recording lettering retained, no generated text."}
    actors = [{"event_id": 200001, "npc_id": 100016800, "xy": [264, 345], "layer": 3},
              {"event_id": 200002, "npc_id": 100016600, "xy": [350, 881], "layer": 3},
              {"event_id": 200003, "npc_id": 100016710, "xy": [176, 881], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              whole_loop_actor(scene, 200004, 30230, "crowd", [98, 503], shown=True),
              whole_loop_actor(scene, 200005, 30231, "prayer_plume", [274, 194], layer=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la211_la2_a003_town_M.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.say(0)
    script.say(1)
    script.face(200001, 1)
    script.pause(30)
    script.face(200001, 0)
    script.say(2)
    script.window(False, force=True)
    script.add(121, r.native_string("event_title_817.png")+struct.pack(">i", 180), wait=True)
    script.visible(200005, True)
    script.pause(30)
    script.face(200001, 3)
    script.camera(320, 1043, 3)
    script.face(200003, 2)
    script.say(3)
    script.move(200003, 176, 1000, 2, wait=False)
    script.move(200002, 264, 881, 2)
    script.face(200002, 0)
    script.face(200003, 0)
    for index in range(4, 9):
        if index == 7:
            script.face(200003, 3)
        script.say(index)
    script.face(200003, 0)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 0, "start_position": [0, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 30],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(12)],
        "objects": [{"name": "complete nocturnal shrine clearing and south corridor", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 1600], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, "title_asset": {"path": title["path"], "name": "event_title_817.png", "sha256": title["sha256"], "provenance": title["provenance"]},
        **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1.5-84.75", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Opening draft frame list empty and count8is incomplete. All9actual complete panels recovered directly and individually visually checked at8,18,27,50,57,62,69,73,80. Source descriptive labels Shaman-Like Girl, Black Chocobo Knight, Artless Boy retain exact reveal timing through native local tellers; later exact Yubel/Ichor names use existing masters. No guessed speech or missing prayer sentence.",
            "actors": "Original Kihana100016800and Ichor100016600whole58px native sheets, original mounted Yubel100016710whole400x320sheet with actual metadata80:80and proven native80x80frame fields, collision23,52,58,58retained. Default4phase native movement timing unchanged. No invented mounted master or pose opcode. First Kihana front264,345fits sourceRGB34under blue night. Ichor source350,881NorththenWest86to264,881South. Mounted Yubel source176,881North/WestthenSouth119to176,1000, EastforComeonandSouthagain, actual low sourceRGB9-17.",
            "crowd": "Exactly fifteen source-distinct North/back villagers generated together as one static complete constellation after missing usable archive art. Explicit whole2Dcomponent owners1..15, original barebackground/foregroundnamedactors excluded. Source blonde foot111,95plus304cameraoffset maps173,623; measured raw ensemble foot201,229mapsnormalized75,120atXY98,503. Generated costumes/spacing/feet differ slightly and remain explicit, no invented generic NPC masters. All people retain original world positions through camera pan.",
            "title": "Draft horizontal golden ceremonial beam is incorrect. Source31-34is exact event title Maiden of the Crystalline Waters. Whole cyan lettering recovered with established complete glyph ownership, detached highlights/strokes retained, native op121provides original gold ornament and dark strip. No fake ritual beam or generated spelling.",
            "prayer": "Actual39-43narrow upright white/violet flame plume is separate ABOVE ordinary Kihana, who remains visible and turnsEast. Full8state source-specific animation generated together inONEcall with explicit complete component groups and detached mote ownership. Rawnativeunchanged, softer graywisps/fewer sparks explicit. Source plume foot~201,219maps314,342, normalized40,148atXY274,194, no actor replacement.",
            "camera_and_background": "Static source433inliersat30fixinitialcamera568. Source45-57and80independent33-35inliersyield304videoY=475native southpan, reaching1043. Repeating74flower fit-75is rejected as wrong correspondence, stable source actor coordinates confirm475. Initial1100background draft rejected as too short; one whole corrective call makes640x1600matching full lower source82extent475..1599. Nativeoriginals and actual X/Ynormalization retained, root/flower/pool proportion shifts explicit. Blank30rows1740meet1043+692.5, no truncated room or invented bottom void.",
            "music": "Silent original PCM scene-8170101-music-source.json identifies unchanged400211la211_la2_a003_town_M.acb.715at10/.712at35/.760at60, continuous proper bank time9.305/34.305/59.305. No bank replacement or audio playback.",
            "termination": "Actual final Ichor acceptance holds original two actors before normal native fade/op24/op67/op4/op92. No invented offscreen combat, departure route or rewards."}}
    scene["status"] = "Native Rite of Prayer authored with all9complete pages, original three named actors,15whole crowd, exact native title, white prayer plume and475southpan/full lower clearing. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_goddess_appears(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170107")
    if len(scene["dialogue"]) != 24:
        raise ValueError("All twenty-four actual complete source panels required")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8170101")
    scene["animation_assets"]["prayer_plume"] = copy.deepcopy(prior["animation_assets"]["prayer_plume"])
    bg = copy.deepcopy(prior["authored_textures"][0])
    east = generated_asset("8170107-complete-east-grove.png",
        "build/release/beta/r55/scene-8170107-east-grove-generation.json", "rleruhFvrEE:241-245")
    actors = [{"event_id": 200001, "npc_id": 100016800, "xy": [264, 345], "layer": 5},
              {"event_id": 200002, "npc_id": 100016600, "xy": [350, 880], "layer": 5},
              {"event_id": 200003, "npc_id": 100016710, "xy": [176, 881], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              {"event_id": 200004, "npc_id": 100016700, "xy": [176, 881], "layer": 3, "initial_visible": False},
              {"event_id": 200005, "npc_id": 100016720, "xy": [176, 881], "layer": 3, "initial_visible": False,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              {"event_id": 200006, "npc_id": 100009900, "xy": [867, 880], "layer": 5, "initial_visible": False},
              whole_loop_actor(scene, 200007, 30232, "focus_wash", [-8, -8], layer=4),
              whole_loop_actor(scene, 200008, 30233, "prayer_plume", [274, 194], shown=True, layer=4)]
    feet = [[173, 623], [460, 624], [345, 653], [287, 653], [140, 715],
            [401, 710], [231, 743], [492, 738], [570, 776], [173, 821],
            [518, 804], [460, 829], [258, 862], [373, 859], [201, 888]]
    for index, (x, y) in enumerate(feet):
        name = {2: "teal_walk", 3: "white_walk", 7: "boy_walk"}.get(index, "crowd_people")
        actor = whole_loop_actor(scene, 200020+index, 30240+index, name, [x-29, y-84],
            shown=True, frame_indices=[index] if name == "crowd_people" else None, rows=4)
        actor["image"]["name"] = f"scene_8170107_person_{index+1}.png"
        actors.append(actor)
    actors.append(whole_loop_actor(scene, 200040, 30260, "elder_front", [431, 745], rows=4))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la211_la2_a003_town_M.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.pause(25)
    script.face(200001, 3)
    script.visible(200008, False)
    script.face(200001, 0)
    for index in range(24):
        if index == 3:
            script.move(200022, feet[2][0]-29, feet[2][1]-84-58, 2)
        elif index == 4:
            script.music("la203_town_porttown.acb")
            script.move(200022, feet[2][0]-29, feet[2][1]-84, 2, wait=False)
            script.move(200023, feet[3][0]-29, feet[3][1]-84-58, 2)
        elif index == 5:
            script.move(200023, feet[3][0]-29, feet[3][1]-84, 2)
            script.visible(200007, True)
        elif index == 8:
            script.visible(200007, False)
            script.camera(320, 1042, 3, wait=False)
            script.visible(200003, False)
            script.visible(200004, True)
            script.visible(200005, True)
            script.move(200004, 262, 822, 2, wait=False)
            script.move(200005, 120, 939, 2)
            script.face(200004, 1)
            script.face(200005, 2)
            script.face(200002, 2)
        elif index == 9:
            script.face(200005, 1)
            script.face(200002, 3)
        elif index == 10:
            script.move(200002, 436, 880, 2)
            script.face(200002, 3)
        elif index == 11:
            script.visible(200007, True)
            script.visible(200006, True)
            script.camera(694, 1042, 3)
            script.face(200006, 0)
        elif index == 12:
            script.visible(200006, False)
            script.face(200002, 0)
            script.camera(320, 1042, 3)
            script.visible(200007, False)
            script.face(200004, 3)
        elif index == 14:
            script.move(200027, feet[7][0]-29, feet[7][1]-84-87, 2)
        elif index == 15:
            script.face(200002, 2)
        elif index == 16:
            script.visible(200031, False)
            script.visible(200040, True)
            script.move(200040, 431, 803, 2)
        elif index == 17:
            script.face(200002, 3)
        elif index == 18:
            script.move(200040, 431, 861, 2)
            script.face(200002, 1)
        elif index == 19:
            script.face(200004, 1)
        elif index == 20:
            script.camera(320, 568, 3)
            script.move(200027, feet[7][0]-29, feet[7][1]-84, 2, wait=False)
        elif index == 22:
            script.visible(200007, True)
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 1, "start_position": [1, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [18, 30],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(18)],
        "objects": [{"name": "unchanged complete accepted night shrine", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 1600], "translation": [0, 0], "scale_percent": 100, "layer": 0}]},
            {"name": "complete source-specific eastern night grove continuation", "texture": east["sha256"], "provenance": east["provenance"],
            "parts": [{"rectangle": [0, 0, 400, 1600], "translation": [640, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:163.5-331.25", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All24complete actual panels recovered by established WindowsOCRwith explicit442..702region because automatic draft had only4pages. Every panel individually visually checked, Huh...?and...Justnowellipsis fixed, unusual actual Praise your me retained. Native local tellers preserve Olde PopulaceandOld Olde Manwithout inventedNPCmaster. Existing Kihana/Ichor/YubelEnglishmasters retained. No invented goddess speech.",
            "setting": "Existing entire640x1600shrine artwork reused without replacement or repeated search. One complete400x1600eastern continuation generated from actual241-245camera, placed640,0; upper/lowerunseencontinuationandseam/detaildifferences explicit. Native18x30room fits camera694+320=1014and1042+692.5=1734.5, no shortened canvas or missing lower grove.",
            "ritual": "Starts actual final whiteplumeabove original KihanaNorth, herEastturn then ordinarySouthfacing ritecompletion. Exact existing8statewholeprayeranimation reused, no new ritualbeam or duplicate title. Original actor field and normaldefaultnativephase timings unchanged.",
            "crowd": "Fifteen complete source-specific villagers retained with individual native groundpositions. Whole2Dsilhouette owners1..15from existing singlecrowdgeneration, no rows/cells sliced. Source2has greenhatat231,743;blueboy492,738;pinkwoman401,710, so those exact constellation changes are retained instead of copying firstsceneXY. Three source-observed Northwalkingidentities plus elderSouthwalking/speaking were generated together as all16completebodiesinONEdeliberatecall. Explicit perbodyownership and footpivots. Four repeated direction rows prevent native route UV from reading outside texture; no invented directions. Northgait1/3legrepetition remains explicit. Teal and whiteshirtstepNorth58forseparatepraise thenreturn, blondboyNorth87whilelooking. ElderturnsSouthandadvances58twicebeforehisthreegoddesspages. Native local teller preserves exact Old Olde Man.",
            "dismount": "Actual source lower original fits: Ichor350,880West, onfootYubel262,822North, barechocobo120,939WestthenNorth. Original mounted100016710and bare100016720have actual80x80whole400x320PNGs and effective80:80metadata; eventfields80,80,23,52,58,58,186. Hide mounted, reveal exact two original forms and source displacement during actual downward camera; no guessed jump opcode or invented chocobomaster. False mounted matches after separation explicitly rejected. OnfootYubel laterEasttoIchor, thenNorthtoelder.",
            "apparition": "Ichor turnsEast, steps86Eastfrom350to436,880, then holds. Actual eastcamera shifts374native, confirmed by fixed original Ichor sourceX40=>native62and knownworld436, not the generic failed dark SIFTzero. SourceFolka native493,406plus374,474offsetgives867,880, matching original100009900SouthRGB23-24. Camera694,1042shows this ordinary original silent figure briefly; she vanishes before camera returns320,1042and YubelquestionsIchor. No substitute portrait, inventedfloat, deathanimation or dialogue. Lowinlier repetitive dark backgroundcorrespondences and absentactorfalsefits retained as rejected evidence.",
            "focus_lighting": "Original static upperbackground183.75to206.75sourceleast-squaresbrightness.357666over24512qualifiedpixelsimpliesblackalpha164. One complete edge-to-edge generatednearblackwashRGB0..2, full2Dcomponent1, source-qualifiedalpha164covers1040x1600at-8,-8withframe1056x1616. MainactorsKihana/Ichor/Folka5remainbrightabovewash4; crowd/Yubel/chocobo3andbackground0dim as actual focus moments. Windowbrightnesspreserved. Show only during Kihana boastpages5-7, Folka glimpse11and finalprivateKihana22-23. No unproved ambient/tintopcode, holes, sourceartrecolor or substitutednightparlorwash.",
            "camera": "Original static171-219sourcezerooffset271-915inliers. Actual lower228-29574-115inliersgives474/475nativeY, camera1042. East241-245falsezerooverrideexplainedbyfixedoriginalIchoranchor, prior239partial100and248partial37corroboratecontinuouspan. Returnuppercamera568alreadybefore304.25elderlastpraisepage, thenKihanaprivategoddessreaction. Onepixelphasejitter not authored as actor motion.",
            "music": "Silent PCM actual400211TownM.762at170, then400203Porttown.731at205/.650at225/.737at255/.742at290/.795at315. ActualPorttownstart193.802from bank11.197625at205, beginsbeforesecondcrowdpraisepage4.242crosseseffectandcorrelation.330isretainedweakerwindow, not a fakeMetropolischange.400204is prefetchonly, no playback observed. Existing working banks unchanged.",
            "termination": "All24native windows and actual final praise hold before normal fade/op24/op67/op4/op92. No invented followingtravel,rewardor missingconversation skip."}}
    scene["status"] = "Native A Goddess Appears authored with24complete panels, ritualclose, actual individual crowdapproaches, original dismount/chocobo, IchorEaststep/Folka glimpse and source focuslighting/cameras. Compilation/playback pending."
    save_authored_scene(scene, native, [bg, east])


def native_goddess_or_illusion(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170201")
    if len(scene["dialogue"]) != 18:
        raise ValueError("All eighteen complete source panels required")
    memory = next(s for s in value["scenes"] if s["mission_id"] == "8170107")
    scene["animation_assets"] = copy.deepcopy(memory["animation_assets"])
    bg = generated_asset("8170201-complete-sunny-fork.png",
        "build/release/beta/r55/scene-8170201-sunny-fork-generation.json", "rleruhFvrEE:348.415,455.375")
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [234, 436], "layer": 3},
              {"event_id": 200002, "npc_id": 100016700, "xy": [264, 236], "layer": 3, "initial_visible": False},
              {"event_id": 200003, "npc_id": 100016720, "xy": [292, 258], "layer": 3, "initial_visible": False,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              {"event_id": 200004, "npc_id": 100016710, "xy": [292, -148], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              {"event_id": 200005, "npc_id": 100009900, "xy": [665, 495], "layer": 3, "initial_visible": False},
              {"event_id": 200006, "npc_id": 100016600, "xy": [1436, 880], "layer": 5, "initial_visible": False},
              {"event_id": 200007, "npc_id": 100009900, "xy": [1867, 880], "layer": 5, "initial_visible": False},
              {"event_id": 200008, "npc_id": 100016700, "xy": [1262, 822], "layer": 3, "initial_visible": False},
              {"event_id": 200009, "npc_id": 100016720, "xy": [1120, 939], "layer": 3, "initial_visible": False,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              whole_loop_actor(scene, 200010, 30270, "focus_wash", [992, -8], layer=4)]
    memory_ids = [200006, 200007, 200008, 200009, 200010]
    for source in memory["native"]["actors"]:
        if 200020 <= source["event_id"] <= 200034:
            actor = copy.deepcopy(source)
            actor["xy"][0] += 1000
            actor["image"]["page_image_hex"] = actor["image"]["page_image_hex"][:-4]+"0000"
            actors.append(actor)
            memory_ids.append(actor["event_id"])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la302_dungeon_forest1.acb")
    sunbeam = bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701")
    script.add(85, sunbeam)
    script.face(200001, 0)
    script.face(200004, 0)
    script.move(200004, 292, 258, 3)
    script.visible(200004, False)
    script.visible(200003, True)
    script.face(200003, 0)
    script.visible(200002, True)
    script.face(200002, 2)
    script.move(200002, 264, 306, 4)
    script.face(200002, 0)
    for index in range(18):
        if index == 2:
            script.face(200001, 1)
        elif index == 8:
            script.face(200001, 0)
        elif index == 10:
            script.move(200002, 300, 217, 4, vertical_first=True)
            script.visible(200002, False)
            script.visible(200003, False)
            script.visible(200004, True)
            script.face(200004, 1)
            script.move(200004, 292, -148, 4)
            script.visible(200004, False)
        elif index == 13:
            script.add(111, struct.pack(">i", 1102))
            script.add(87)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200001, False)
            for ident in memory_ids:
                script.visible(ident, True)
            script.face(200006, 3, wait=False)
            script.face(200007, 0, wait=False)
            script.face(200008, 1, wait=False)
            script.face(200009, 1)
            script.camera(1694, 1042)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.pause(120)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            for ident in memory_ids:
                script.visible(ident, False)
            script.visible(200001, True)
            script.face(200001, 0)
            script.camera(320, 568)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.add(85, sunbeam)
        elif index == 16:
            script.face(200001, 3)
            script.visible(200005, True)
            script.face(200005, 0)
            script.camera(492, 568, 3)
        elif index == 17:
            script.music("la305_dungeon_grass1.acb")
            script.camera(320, 568, 3)
            script.add(70, script.actor(200001)+struct.pack(">4i", 1, 80, 0, 0))
            script.pause(45)
            script.move(200001, 292, 436, 2)
            script.face(200001, 3)
        script.say(index)
    script.move(200001, 850, 436, 3, wait=False)
    script.pause(15)
    script.add(111, struct.pack(">i", 1102))
    objects = [{"name": "complete sunny lakeside path", "texture": bg["sha256"], "provenance": bg["provenance"],
        "parts": [{"rectangle": [0, 0, 812, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}]
    for asset, x, width, name in [(memory["authored_textures"][0], 1000, 640, "unchanged remembered night shrine"),
                                 (memory["authored_textures"][1], 1640, 400, "unchanged remembered eastern grove")]:
        objects.append({"name": name, "texture": asset["sha256"], "provenance": asset["provenance"],
            "parts": [{"rectangle": [0, 0, width, 1600], "translation": [x, 0], "scale_percent": 100, "layer": 0}]})
    native = {"format_version": 1033, "room_id": 2, "start_position": [2, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [36, 30],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(36)],
        "objects": objects, "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:332.5-465.125", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All18complete original English panels individually visually checked, standard nativeopcode8, exact existing Ichor100016600/Yubel100016700Englishmasters. Complete final it!supplies OCRtruncation. Silent originalFolka never gets invented speech or early name reveal.",
            "scenery": "One complete source-specific812x684daylight backdrop generated from actual348.415and455.375measuredviews. Initialdraft mistakenlyused449.21beforepan; rejectedandwholecorrectivegenerationusesactualeastview. Rawgenerations/actualwholeX/Ynormalizationsretained. Smallrock~30pixelsleft/33highandshore~40highremainexplicitadaptationlimitations, notoriginalarchiveclaims. Exactactual172nativeeastpan requires812width, notdraft810. No inventedbridge,watermonsteror separatefakewateraction. Bounded sourcewater temporalRGB1.9-3.46isbelownearbychangingpath2.75-6.47, so no unsupportedindependentvortex/rippleactionadded.",
            "arrival_and_mounts": "Original80x80mountedYubel100016710andbarechocobo100016720wholePNGs/metadataretained, collision23,52,58,58/scale186. ActualSoutharrival334frame187,44=>292,69;335187,123=>292,192;336187,165=>292,258. MountedSouth292,-148to292,258, then originalforms separate. Actual336.25onfootWestframe170,151=>265,236,336.5South169,196=>264,306RGB27-29. Nativeverticaldisplacementto306representsobservedseparation, no inventedjumpopcode. Barebird292,258staysSouth. AfterYubel'sfinaladvice, source398onfoot192,139=>300,217abovebird, then398.5mountat292,258North,399movesNorth; source-matchedoriginalforms/positionsandNorthdeparturepreserved. Wrongmountedfitsontreesorbarebirdnotusedasidentity.",
            "ordinary_actors": "IchororiginalwholeNPC234,436Southinitial, NorthbeforequestionaboutKihana, SouthagainatAphantom. OriginalYubel264,306Souththroughconversation. OriginalFolka dayfigure665,495Southonlyrevealedbyactualeastcamera492,568, sourceRGB25.2. Ichorremains234,436whilecamera172east, thenreturn320andnativeicon1beforeactual58eaststep292,436andfinalrecognition. SubsequentEastdeparturebeginsafterlastwindow, no guessedpositionforanabsentfigure.",
            "memory": "Actualblackcut424to430recallsidenticalpriornightFolka glimpseat241-243. Entirealreadyacceptednightshrineandrightcontinuationreusedat1000/1640,15completecrowdfiguresandoriginalIchor/Yubel/chocobo/Folka/sourcealpha164focuswashretained. KnownworldmemoryIchor1436,880andFolka1867,880, camera1694,1042reproducetheactualstaticview. GenericSIFTwrongzeroagainstdaymaprejected. No duplicated memoryspeech or replacementgoddessportrait. BlackcutreturnbeforeIfshesagoddess, daycamera320,568, notpanthroughunrelatedlocations.",
            "native_light": "Actualsourceleaf-lightbrightnessvariesacrosspath/actors. Use exactalreadyproven85payloadmap_effect.ssbp/map_effect/sunbeam/anime,type1102withactualexistingcommon5111001Ver26mapEffectTUTObank. Pinnedoriginalhandlerproofconfirms111withsignedint1102clearsmatchingSSbp effecttype. Clearbeforememoryblackcut, recreateafterdayreturn, clearbeforecompletion; no daylightleakintonightmemory.1102isnotaresourcemasterand86isnotusedasdelete. Existingworkingbankmountedexplicitly, unchanged.",
            "camera_canvas": "Originalstaticdaycamera0offset1226-2083inliers, actual455.375east172native423inliers, return0at4581153inliers. Daycamera320/492,568, memory1694,1042. Native36x30canvas2088x1740contains2014maxvisibleXand1734.5knownportraitheightrequirement, blankallNonerowsonly.",
            "music": "Silent scene-8170201-music-source.jsonconfirms400302Forest.837at340,.786at405,.707at412,.671at418,.567at420.425/430/438/445/450areactualconstantzeroandcannotestablishcue,so native87beforememoryandkeepsilenceafterreturn.453/455weak.302/.356windowsnotacceptedascuestart.400305Grass.839at459and.842at460withbank3.21275/4.21275establishactual455.78725cuebeforeexclamation/finalrecognition. Workingbanksunchanged, noprefetch-orderassumptionorplayback.",
            "termination": "FinalcompleteWait...Thatwashertextretainsnativewindow, actualEastdeparturebeginsbeforeclosingfade, normalop24/op67/op4/op92. Noinventednextdialogue,rewardorbattle."}}
    scene["status"] = "Native Goddess or Illusion? authored with18complete panels, original arrival/dismount/remount, exact rememberednightcut, measured172eastFolka reveal, exclamation/58stepandnative light clearing. Compilation/playback pending."
    save_authored_scene(scene, native, [bg, *copy.deepcopy(memory["authored_textures"])])


def native_lost_but_found(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170206")
    if len(scene["dialogue"]) != 8:
        raise ValueError("Eight complete original coinpurse panels required")
    bg = generated_asset("8170206-complete-pebble-shore.png",
        "build/release/beta/r55/scene-8170206-pebble-shore-generation.json", "rleruhFvrEE:502.225,541.65")
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [264, 465], "layer": 3},
              whole_loop_actor(scene, 200002, 30280, "coin_purse", [295, 358], layer=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la305_dungeon_grass1.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001, 1)
    for index in range(8):
        if index == 1:
            script.move(200001, 264, 406, 2)
            script.face(200001, 1)
            script.add(70, script.actor(200001)+struct.pack(">4i", 6, 80, 0, 0))
        elif index == 2:
            script.visible(200002, True)
        elif index == 4:
            script.visible(200002, False)
            script.music("la302_dungeon_forest1.acb")
            script.move(200001, 264, 347, 2)
            script.face(200001, 1)
        elif index == 6:
            script.face(200001, 0)
        script.say(index)
    script.move(200001, 264, -108, 3, wait=False)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    native = {"format_version": 1033, "room_id": 3, "start_position": [3, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete pale and dark pebble lakeshore", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:496-547.875", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "Eight complete exact English source panels, original existing Ichor100016600name and standard nativeopcode8. Draft528.5phand528.625phanaretypingprefixesofcomplete531.875phantomsentence, excludedratherthanrepeated. ExactactualHa...hahahaha!retained, no inventeddiscoveryline.",
            "scenery": "Onecomplete640x684source-specificpebbledlakeshoregeneratedinONEcallfromactual502.225/541.65. Actualpalepebblecircleupperleft,darklargerpeninsulalowercenter,slatewaterleft,grassbank/pathrightpreservedapproximately. Nativeoriginal/wholeaspectnormalizationandbrightergrass/moredetailedstones/minorcontourdifferencesexplicit. No unrelated sunnyfork substituted for newshore.",
            "camera_and_actor": "OriginalstaticSIFT1487-4557inliersprovesfixed320,568throughout, not a draft apparentpan. Whole originalIchorfitsRGB24-40at264,465North, actualNorth59to406beforeWhat'sthis, anotherNorth59to347beforeWhatkindofgoddess. HoldsNorththroughphantomline, turnsSouthforownerthoughts, finalactualNorthdepartureafterdecision.547source264,244corroboratesdeparture. Nativeordinary58frame/defaultphase timing retained, no extra bumporunobservedcamera.",
            "purse": "Originalsource2Dbluecomponentrecordscene-8170206-purse-presence-source.json: absentabovehead496.5/499.25/503.5, actual511.25/516.25/519bluebody13x12at194,234, area109/106/103. This is the inspectionpropaboveIchor, not an inventedgroundobjectatthatposition. ShowonlybeforeA...coinpurse, holdthroughHa, hidebeforehisnextNorthstep. Onecompletecyan/royalbluepursewithtinygoldclasp generatedinONEstaticcall, explicit whole2DCC1, rawPNGunchanged. Native36framewithsourcepivot627,1012target18,26exports~20x19body, placed295,358toalignsourcebluebounds303,365. Prominentclasp/slightwidth/edgeartifactsremainexplicit, no gemstand-inorcoinreward.",
            "reactions_and_light": "Existingglobalnativequestionicon6aboveIchorafterfirstNorthinspectionstep. Actualleaflightvariationusesexactproven85map_effect.ssbp/map_effect/sunbeam/anime,type1102withrealcommon5111001Ver26bank. Verified111/int1102clearsitbeforecompletion. No inventedreactionmaster, ambientopcodeorBGMreset86.",
            "music": "Silent original PCM scene-8170206-music-source.json confirms400305Grass.512at500beforeinspection, transition515hasweakscores.255Forest/.127Grassandisnotusedascuestart.400302Forest.723at528/.825at540confirmsswitchafterlaugh/beforegoddesscoinpursereflection. Existingworkingbanksunchanged, nosoundplaybackorvolumechange.",
            "termination": "ActualfinalNorthdeparturebeginsaftercompleteowner-searchdecision, normalnativefade/op24/op67/op4/op92. Coinpurseisstoryprop, no inventedinventoryawardorcurrency."}}
    scene["status"] = "Native Lost But Found authored with8complete panels, original twoNorthsteps/question, source-visibleinspectionpurse, actualturn/Northexitandfixedcamera. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def owned_direction_actor(scene, ident, atlas, animation, indices, xy, *, shown=False, scale=100, layer=3):
    """Select whole owned poses in native South, North, West, East order."""
    import recreate_story_scenes as r
    asset = scene["animation_assets"][animation]
    directions = [[index] for index in indices]
    strip = r.generated_animation_strip(asset, direction_frame_indices=directions)
    actor = graphic(ident, atlas, f"scene_{scene['mission_id']}_{ident}.png",
        {"generated_strip": {"animation": animation, "direction_frame_indices": directions}},
        hashlib.sha256(strip).hexdigest(), list(xy), asset["frame_size"],
        visible=shown, layer=layer, animation=[1, 1, asset["frame_ticks"]])
    actor["image"]["event_fields"][-1] = scale
    return actor


def native_encounter_with_goddess(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170208")
    if len(scene["dialogue"]) != 25:
        raise ValueError("All twenty-five complete source panels required")
    grove = generated_asset("8170208-complete-forest-clearing.png",
        "build/release/beta/r55/scene-8170208-forest-generation.json", "rleruhFvrEE:561,567.75,635")
    village = generated_asset("8170208-complete-laundry-yard.png",
        "build/release/beta/r55/scene-8170208-laundry-generation.json", "rleruhFvrEE:694.5,710.375")
    actors = [{"event_id": 200001, "npc_id": 100009900, "xy": [523, 437], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100016600, "xy": [322, 1000], "layer": 3, "initial_visible": False},
              whole_loop_actor(scene, 200003, 30300, "folka_search", [536, 466], shown=True, scale=65),
              owned_direction_actor(scene, 200004, 30301, "villager_turns", [0, 1, 2, 3], [1291, 402]),
              owned_direction_actor(scene, 200005, 30302, "villager_turns", [4, 5, 6, 7], [1517, 900], scale=90)]
    sunbeam = bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([579, 568])
    script.music("la302_dungeon_forest1.acb")
    script.add(85, sunbeam)
    for index in range(25):
        if index == 1:
            script.visible(200003, False)
            script.visible(200001, True)
            script.face(200001, 0)
            script.camera(579, 687, 2, wait=False)
            script.move(200001, 523, 466, 2)
            script.face(200001, 2)
            script.camera(378, 687, 2, wait=False)
            script.move(200001, 322, 466, 2)
            script.face(200001, 2)
        elif index == 3:
            script.add(87)
            script.visible(200002, True)
            script.move(200002, 322, 692, 3)
            script.face(200002, 1)
            script.face(200001, 0)
        elif index == 4:
            script.move(200002, 322, 643, 2)
            script.face(200002, 1)
        elif index == 5:
            script.music("la201_town_village.acb")
            script.move(200002, 322, 584, 2)
            script.face(200002, 1)
        elif index == 6:
            script.move(200001, 322, 495, 2)
            script.face(200001, 0)
        elif index == 8:
            script.face(200002, 2)
        elif index == 10:
            script.face(200002, 1)
        elif index == 11:
            script.move(200002, 265, 495, 3, wait=False, vertical_first=True)
            script.camera(320, 687, 2, wait=False)
            script.move(200001, 177, 495, 2)
            script.face(200001, 2)
            script.face(200002, 2)
        elif index == 12:
            script.face(200001, 3)
        elif index == 16:
            script.move(200001, -108, 495, 3)
            script.visible(200001, False)
            script.face(200002, 2)
        elif index == 21:
            script.add(111, struct.pack(">i", 1102))
            script.add(87)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200002, False)
            script.visible(200004, True)
            script.face(200004, 1)
            script.camera(1320, 568)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.visible(200005, True)
            script.move(200005, 1517, 438, 3)
            script.face(200005, 2)
            script.face(200004, 3)
        elif index == 23:
            script.face(200004, 1, wait=False)
            script.face(200005, 1)
        elif index == 24:
            script.move(200004, 1291, 900, 4, wait=False)
            script.move(200005, 1286, 900, 4, wait=False)
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 4, "start_position": [4, 9, 9],
        "camera_origin": [0, 0], "camera_target": [579, 568], "dimensions": [29, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(29)],
        "objects": [{"name": "complete forest clearing with east and north search extent", "texture": grove["sha256"], "provenance": grove["provenance"],
            "parts": [{"rectangle": [0, 0, 899, 803], "translation": [0, 0], "scale_percent": 100, "layer": 0}]},
            {"name": "complete village laundry yard beside high river", "texture": village["sha256"], "provenance": village["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [1000, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:548-713.5", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All25complete original source panels individually visually checked. Exact Blue-Haired Womanlabel remains throughforestfarewellvia standardlocalnativeteller, no earlyFolkareveal. Yes?What is itandseparateU-umarebothactualcompletepages, not duplicateprefixes. Exact Olde Woman/Olde Manlocaltellers avoid inventedNPCmaster. Ichorusesexisting100016600Englishname, standardnativeopcode8.",
            "complete_locations": "Three actual groveviews registered to567.75: initial561offset201,-119with322inliers, ordinary0with3721, finalleftconversation-58,0with543-659. Whole899x803unionrequires sourceprojectionorigin58,119. Physicalnativecamera579,568initial, South119to579,687thenWest201to378,687, finalWest58to320,687. Onewholecompletegrovegeneratedfromallthreeactualviews, raw/wholeX/Ynormalizationandhighercanopies/earlierlefttrailexplicit. Separatecomplete640x684laundryyardgeneratedfromactual694.5/710.375, placed1000,0andonlyshownunderrealblackcut. Well/clothhigherandnarrowerwellareexplicitdeviations, no unrelatedharbor. Native29x24containsallcamerasandmax687+692.5=1379.5below1392.",
            "opening_search": "ActualFolkaNorth/backlowsearchpostureundertreeshadowdoesnotfitordinary100009900orEnglishverifiedFolkaRunning100009950wholePNGs. Boundednormcorrelation.347/.452andfalse679,164backgroundfitareexplicitlyrejected. Fourcomplete darksource-specificbentsearchbodiesgeneratedinONEcall, wholecomponentowners1,3,4,2; widergownandnear-identicalfirst/fourthphasesexplicit. OriginalsourcebluebodyCC1bounds190,304,27,38area584givesground~202,342=>native516,415beforeprojectionshift. OriginalNorthPNGopaquefoot53/29.333at1.86givesordinarygroundanchor~461,316; matchingNorthstependpoint465,318iswithinbody/shadowedgeuncertainty. Nativegeneratedalphafoot104at65percentandXY536,466alignprojected574,534. Swaptoordinary523,437, actualSouth29to523,466whilecameraSouth119, thenWest201to322,466withcameraWest201. Source565ordinary359,347RGB35.6and567.75ordinary264,347RGB30.7confirmendpoint/path; no guessedjumpopcode orfalseupperwallposition.",
            "approach_and_return": "ActualoriginalIchorentersNorthfrombelowfield, source578264,573=>projected322,692, advances49to322,643forcallinglady, then59to322,584forpurseoffer. OriginalFolkafacesSouthatprojected322,466andstepsSouth29to495forYyesIdid. Source594gownlowerpartisoccludedbyIchor'shead, causingfailedwhole-templateRGB; actual600normal376YRGB26.4provestheordinarySouthstep, no generatedexcitedstand-in. Actual590.25returnshowsnofloatingcoinpursegraphic, so no unobserveditemoverlayorinventorychange. IchorlooksWestforN-no, thenNorthforfarewell.",
            "farewell": "FolkaWest145to177,495asIchorNorth89andWest57to265,495, camerafollowsWest58to320. Originalsource629positions207,376and119,376withcamera-57arepreservedafteroriginshift. ShefacesWestforhisWait, turnsEastforYes?What is it, holdsforthreeawkwardpages, thenWestexitbeyond-108. IchorstaysWestthroughallfiveregretpanels, no inventednamequestionutteredoutloud.",
            "villagers": "ActualfirstyardmanNorthwashingalone, blondewomanarrivesNorthfrombelowrightandfacesWestby694.5, manEasttowardher. Eightcomplete source-specificturnbodies/twocitizensfouractualdirectionsgeneratedtogetherinONEcall, explicitownersman1,4,2,3/woman10,11,12,13. Whole directional atlas packingS,N,W,Ewithoneownedframeperdirection, no row/gridartseparation. Native58x116graphics/sourcegroundman320,506andwoman543,532alignedwithmeasuredexportground104at100/90percent. Staticperdirectiongaitandlargerfacialdetailsremainexplicit. BothturnNorthbeforeI-it'sdefinitelynotgood, thenactualSouthescapebeginsbeforelastoffscreenManriverwarning; womanmovesWesttowardcentralpassagebeforeSouth. NoinventedgenericmasterIDs.",
            "water_and_light": "Laundrysource694.5to712staticSIFT2434/561/740inliersprovesfixedcameraandunchangedvisiblebank. Overflowisreportedbutnoanimatedwalloffloodwatercrossesyard; calmhighbluewaterandactualedgepreserved, no fabricatedsurge/vortex. Forestonlyusesexactnative85map_effect/sunbeam/anime,type1102/realcommon5111001Ver26bank. Verified111/int1102clearsitbeforeyardblackcut, no daylightraysleftoveroncloudedvillage. No unprovedambientopcode.",
            "music": "SilentPCM confirms unchanged400302Forest.835at555/.721at570,575crossesstopwith.285and578hasnomusicmatch.580RMS.000002ispracticallysilent, so87beforeLapisnativepage3.585weak.187Villageisstartup/SEwindow,590.514/605.741/625.653/645.628/665.604confirm400201TownVillagebeforepurseofferpage5andthroughfarewell.695neithermusicmatches>.052and709isconstantzero, so87beforevillagecutandnobankinventedforlastyardlines. Workingbanksunchanged,noplayback.",
            "termination": "FinaloffscreenManwarningplaysinnormalwindowwhilebothactualfleeingvillagersleavetheyard, thennormalfade/op24/op67/op4/op92. No inventedvisiblefloodwave,rewardsorbattle."}}
    scene["status"] = "Native Encounter with the Goddess authored with25complete panels, whole openingsearch/sourcecamerapath, originalpurseexchange/intercept/farewell, actuallaundryyardturns/fleeingalarm. Compilation/playback pending."
    save_authored_scene(scene, native, [grove, village])


def native_fathomless_flood(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170301")
    if len(scene["dialogue"]) != 18:
        raise ValueError("All eighteen complete public/private panels required")
    bg = generated_asset("8170301-complete-veranda.png",
        "build/release/beta/r55/scene-8170301-veranda-generation.json", "rleruhFvrEE:718.375,786.875")
    scene["animation_assets"]["cloud_shadow"]["frame_ticks"] = 120
    positions = [[285, 594], [226, 639], [343, 645], [312, 711], [257, 770]]
    departures = ["cyan_depart", "blonde_depart", "red_depart", "orange_depart", "teal_depart"]
    actors = [{"event_id": 200001, "npc_id": 100016800, "xy": [264, 345], "layer": 3},
              whole_loop_actor(scene, 200002, 30310, "cloud_shadow", [0, 0], shown=True, scale=125, layer=4)]
    for index, xy in enumerate(positions):
        actor = whole_loop_actor(scene, 200010+index, 30320+index, "residents_north", xy,
            frame_indices=[index], shown=True, scale=110, rows=4)
        actor["image"]["name"] = f"scene_8170301_resident_{index+1}_north.png"
        actors.append(actor)
        actors.append(whole_loop_actor(scene, 200020+index, 30330+index,
            departures[index], xy, scale=110, rows=4))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 687])
    script.music("la317_dungeon_ruins1.acb")
    script.face(200001, 0)
    for index in range(18):
        if index == 8:
            script.move(200001, 264, 375, 2)
            script.face(200001, 0)
        elif index == 10:
            # The right house entrance is visible. Its interior remains hidden.
            script.move(200001, 436, 375, 3)
            script.move(200001, 436, 184, 3)
            script.visible(200001, False)
            for resident, xy in enumerate(positions):
                script.visible(200010+resident, False)
                script.visible(200020+resident, True)
                script.move(200020+resident, xy[0], 1000, 3, wait=False)
            script.camera(320, 568, 3)
            script.pause(30)
            script.move(200001, 436, 184, 3)
            script.visible(200001, True)
            script.move(200001, 436, 315, 3)
            script.face(200001, 3)
            script.pause(15)
            script.move(200001, 264, 315, 3)
            script.move(200001, 264, 345, 2)
            script.face(200001, 0)
        elif index == 11:
            script.move(200001, 148, 345, 3)
            script.face(200001, 2)
        elif index == 12:
            script.move(200001, 380, 345, 3, wait=False)
        elif index == 13:
            script.move(200001, 264, 345, 3)
            script.move(200001, 264, 315, 2)
            script.face(200001, 1)
        elif index == 14:
            script.face(200001, 0)
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 5, "start_position": [5, 5, 11],
        "camera_origin": [0, 0], "camera_target": [320, 687], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete raised timber veranda and village house", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 803], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:714.875-834", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All18complete actual English panels individually visually checked. Exact Olde Residentcollectivecaptionuseslocalnativeteller, namedKihana100016800usesexistingEnglishmaster, standardopcode8. ActualunusualThis is was not supposedtohappenretainedverbatim.823.875capitalIafterbut...correctedfromOCRlowercasel. No inventedvillagerspeechorpriestesspower.",
            "complete_house": "Onecomplete640x803house/veranda/water/backdropgeneratedinONEcallfrompublic718.375andprivate786.875. SourceprojectionoriginY119makespubliccamera320,687andprivate320,568, actual119nativeUPpan. Nativeoriginal/wholeaspectnormalizationandlowerladder/decklip/moresaturatedwood/roofexplicit. Broadmovingcloudshadowsomittedfrombaseandseparateabove-actorloopadded. All24nativecanvasrowsblankbeyondactualart,687+692.5=1379.5fits1392. No fake floodedinteriorornewbuilding.",
            "ordinary_priestess": "OriginalwholeKihana58x58NPC/defaultmotiontimingretainedthroughout. Publicoriginal264,226South=>projected264,345. ActualSouth30to256=>375beforeIIdidn'tsaysoon. GlobalRGBmatches46-49onroofat726/743arefalsebecausecloud-darkenedactor, boundedoriginalUV0,0normalizedcorrelations.7655/.7699proveunchanged169,145. Likewise823UV0,0corr.79565proves264,196notfalse403,-95. No fabricatedbow/poseorunobservedturntoforceaframe.",
            "residents": "Exactlyfivevisiblecitizens, source770/774, notsix: frontcyan/whitevestbrownhairedman,leftblondegreensirtwoman,rightblackhairredvestman,lowerorangedresswoman,bottomdarkhairedtealcoatman. ExistingmatchingwholeNorthidentities10/1/5/15/13reuseddirectlyfromsingleapprovedcrowdPNG, explicitcomplete2Downership. Individualnativegraphicsanchortheobservedheadconstellation, lowerbodypositionsbelowbluewindowremainadaptedratherthanclaimednativecoordinates. FiveSouthwalkingactions/all20completebodiesgeneratedtogetherinONEsource-specificcall. MeasuredwholebodypivotsalignNorth/Southswapsat110percent. Gaitrepeatsas2alternatingposesratherthan4distinctstates, body/headproportionsandhead-basedplacementuncertaintyexplicit. NativefourrepeateddirectionrowskeepSouthroutetexturelookupvalid. AllleaveSouthafterdismissal, nearer-bottomresidentsdisappearfirst, no extravisiblevillager.",
            "house_entry_and_camera": "Source770Kihanaisabsentfromdeck,778partiallyvisibleinsideactualrightdoor,782original436,196EastvalidRGB32.84,786back264,227South. PreserveEastdoorapproach, Northentry/hide, actualcrowddispersaland119UPpan, thenSouthdoorreturn/Eastturn, WesttocenterandSouth30tooriginal226. Visiblepathendpointsarefixedbysource; exacthiddeninteriorrouteanddoorocclusionareunavailable, sohideonlyinsidetheobserveddoorandretainwholehouse/noinventedinteriors. Doorapproachheightisfittedtothesourcegraystoop/characterfoot, notassertedrecoveredoriginalbytecode. Fourinlier831affine[-17062,-7707]isfinalfadeandexplicitlyrejected.",
            "private_pacing": "Source791.875original148,226West,795192,227Eastduringcrossing,798378,226Eastnear380endpoint,800328,226Westreturn,803264,197Northand806264,196North. NativeWest116, East232duringIcan'tanythingwindow, West116andNorth30to264,315projected, thenSouthturnforNoNoKihanaandremainingresolvepages. Allsourceoriginalsprites, no inventedjumporprivate-dialogueomission.",
            "cloud_ownership": "Firstwhole8statecloudgenerationwaslightgrayRGBmedian157andunusableasalphashadow,rejected. ONEwhole8statecorrectivecallstillfailsrequestedRGB0..8butretainsusablecompleteconnectednearblack/darkgrayink. Exactparent-supportedmaxRGB<80whole-objectqualificationalpha>20gives8completeCCs4,3,2,1,5,6,7,8. CanonicalRGBunchanged, lightouterpixelsdiscardedby2Downershipqualification, no row/cell/gappartitionorrecolor. Sourceactual735.75brightto726.875dark18734pixelsgivesrelativebrightness.673247. Canonicalinkalpha-squaredweightedRGB38.2596/37.9905/37.4414isaccountedforinsourceleast-squaresalpha.553032; qualifiedrawpeak252=>alpha_scale.559615. No inventedmultiplyblend. Whole512x640framescentered,125percentscaleat0,0putsshadowfieldcenter320,400overdeckandactor.8phase/120tickloopapproximates~16secondpassingcloudcycle; spatialdrift/lobegeometry/graycastareexplicitadaptationlimits. Strip4096x640containsall8wholeownedframes, no unboundedatlas.",
            "music": "Silent original PCM confirms unchanged400317la317_dungeon_ruins1.acb.785at720/.799at750/.801at780/.768at810withproperloopwrap. Samecuepublicandprivate, no inventedstoporreplacementworkingbank, no soundplaybackorvolumechange.",
            "termination": "FinalWithYubelandIchorofcourseholdsonoriginalSouthKihana, normalnativefade/op24/op67/op4/op92. Noinventednewpowers,battle,rewardsorunobservedexit."}}
    scene["status"] = "Native Fathomless Flood authored with18complete panels, fivewhole residentdepartures, actualhouseentry/return,119UPcamera, originalprivatepacingandsourcefitteddarkcloudloop. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def inlet_layers(scene):
    """Reuse the complete source-matched inlet and whole owned water states."""
    bg = generated_asset("8170306-complete-eroded-inlet.png",
        "build/release/beta/r55/scene-8170306-bank-generation.json", "rleruhFvrEE:921.25,939,1089.25")
    water = whole_loop_actor(scene, 200010, 30350, "inlet_water", [0, 0], shown=True, scale=125, layer=1)
    foreground = whole_loop_actor(scene, 200011, 30351, "inlet_foreground", [-8, -8], shown=True, layer=2)
    cloud = whole_loop_actor(scene, 200012, 30352, "cloud_shadow", [-90, 140], shown=True, scale=160, layer=4)
    obj = {"name": "complete eroded river inlet including upper boat and five wood fragments",
        "texture": bg["sha256"], "provenance": bg["provenance"],
        "parts": [{"rectangle": [0, 0, 640, 992], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}
    return bg, [water, foreground, cloud], obj


def native_suspicious_shadow(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170306")
    if len(scene["dialogue"]) != 5:
        raise ValueError("Five complete original inlet panels required")
    bg, layers, obj = inlet_layers(scene)
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [206, 993], "layer": 3},
              {"event_id": 200002, "npc_id": 100016800, "xy": [264, 1110], "layer": 3},
              {"event_id": 200003, "npc_id": 100016710, "xy": [320, 1052], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]}, *layers]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 864])
    script.music("la206_town_bord1.acb")
    for ident, xy in [(200001, [206, 761]), (200002, [264, 878]), (200003, [320, 820])]:
        script.move(ident, *xy, 3, wait=False)
    script.add(1)
    for ident in [200001, 200002, 200003]:
        script.face(ident, 1, wait=False)
    script.add(1)
    for index in range(5):
        if index == 2:
            script.add(87)
            script.face(200001, 3)
            script.move(200003, 320, 850, 2)
            script.face(200003, 1)
        elif index == 3:
            script.camera(320, 568, 3)
            script.pause(60)
            script.camera(320, 864, 3)
            script.face(200001, 1)
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 6, "start_position": [6, 5, 14],
        "camera_origin": [0, 0], "camera_target": [320, 864], "dimensions": [12, 27],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(27) for x in range(12)],
        "objects": [obj], "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:914-958", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All five complete original English panels individually source checked. Existing English Ichor100016600/Yubel100016700 tellers use normal opcode8. Yubel remains mounted100016710 throughout, no invented dismount.",
            "camera": "Source registration to921.25 gives939 upper reveal offsetY-296 with85 inliers,942 returns0. Complete source unionY-296..696 is640x992 with originY296. Native camera320,864 pans to320,568 only after H-hey, then back before A serpent. Upper shot shows a broken boat and five wood pieces, including partly clipped leftmost piece. No serpent body/head or avatar is visible; none fabricated. Blank27rows contain864+692.5=1556.5 below1566.",
            "actors": "Bounded original whole-PNG UV fits at actual map bottom442 establish Ichor206,465 North, Kihana264,582 North, mounted Yubel320,524 North. All Y receive296 origin. Actual Yubel South30 before H-hey reaches320,554 then North. UI-occluded whole original comparison gives normalized.875/.895/.879 atvideo205,355,87visiblemaprows; false whole-template hillside positions rejected. Original mounted80x80 native frame from effective metadata/PNG, collision rectangle unchanged. Default native animation timing retained, no guessed metadata loop length. Initial North entrance from below field ends at measured positions; exact hidden starting distance232 is adapted because source915 is offscreen,918 arrived.",
            "layering": "Complete opaque generated base layer0, eight whole water fields layer1, qualified full land/trees/boat/all five planks layer2, original actors3, passing cloud4. Proven native z12+3layer avoids base/water tie and puts bank over water. Raw foreground alpha253 is made opaque only through explicit whole-owner ownership_alpha255. All eight foreground CC owners belong to this one complete state; no row/grid/gap slicing. Eight connected water fields qualified alpha>127/ownership_alpha255 remove low-alpha bridges, no wood occurs in water source. Layer export/frame padding gives foreground656x1008 at-8,-8, preserving640x992 source geometry. Water512x560 at125percent is640x700; shore geometry, thin static border and ripple phase are explicit source-specific adaptations.",
            "weather": "Same source-observed passing dark cloud action reuses prior complete eight-state owned animation,160percent at-90,140 above actors. Shape/drift/relative shadow distribution approximate the new clearing; no permanent tint opcode invented. Canonical RGB retained, same measured ink-aware alpha qualification as8170301.",
            "music": "Silent PCM source920 Bord.826/928.666,931cross-stop.293.933,936,942,948 are constant zero and rejected as degenerate matching. Native87 before third page, reveal and final two pages silent.954 weak.113 crosses958 menu boundary and is not a scene cue. Existing working400206la206_town_bord1.acb unchanged; no playback.",
            "termination": "Final Olde question holds mounted Yubel and the two original companions in the actual lower inlet, normal fade/op24/op67/op4/op92, no battle/reward/new entity."}}
    scene["status"] = "Native A Suspicious Shadow authored with five complete panels, original mounted party, source-qualified upper inlet reveal, whole water/foreground layers and silent final section. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_opposing_views(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170308")
    if len(scene["dialogue"]) != 28:
        raise ValueError("Twenty-eight complete original panels required")
    # Source contact contains complete text where the initial OCR parser lost it.
    scene["dialogue"][1]["text"] = "(Here we go...!)"
    scene["dialogue"][5].update(display_name="???", text="You cannot.", native_teller=True, actor_npc_id="100009900")
    scene["dialogue"][27]["text"] = "I'm sorry, Kihana. I'm going with her"
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8170306")
    scene["animation_assets"] = copy.deepcopy(prior["animation_assets"])
    bg, layers, obj = inlet_layers(scene)
    house = generated_asset("8170301-complete-veranda.png",
        "build/release/beta/r55/scene-8170301-veranda-generation.json", "rleruhFvrEE:718.375,786.875,1139.75")
    top = generated_asset("8170308-veranda-top-extension.png",
        "build/release/beta/r55/scene-8170308-veranda-top-generation.json", "rleruhFvrEE:1139.75,1144.125")
    right = generated_asset("8170308-veranda-right-extension.png",
        "build/release/beta/r55/scene-8170308-veranda-right-generation.json", "rleruhFvrEE:1139.75,1144.125")
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [206, 584], "layer": 3},
              {"event_id": 200002, "npc_id": 100016800, "xy": [264, 730], "layer": 3},
              {"event_id": 200003, "npc_id": 100016710, "xy": [320, 613], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              {"event_id": 200004, "npc_id": 100009900, "xy": [264, 1096], "layer": 3, "visible": False},
              {"event_id": 200005, "npc_id": 100009900, "xy": [1435, 517], "layer": 3, "visible": False},
              {"event_id": 200006, "npc_id": 100016600, "xy": [1435, 399], "layer": 3, "visible": False},
              *layers,
              whole_loop_actor(scene, 200013, 30353, "cloud_shadow", [1000, 170], scale=125, layer=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 805])
    script.music("la206_town_bord1.acb")
    for ident, direction in [(200001, 3), (200002, 0), (200003, 2)]:
        script.face(ident, direction, wait=False)
    script.add(1)
    for index in range(28):
        if index == 2:
            script.face(200001, 0, wait=False)
            script.move(200002, 264, 701, 2)
            script.face(200002, 1, wait=False)
            script.face(200003, 0)
        elif index == 6:
            script.visible(200004, True)
            script.move(200004, 264, 879, 3, wait=False)
            script.face(200002, 0, wait=False)
            script.move(200001, 206, 612, 2, wait=False)
            script.camera(320, 876, 2)
            script.face(200004, 1)
        elif index == 7:
            script.face(200002, 1)
        elif index == 9:
            script.face(200002, 0)
        elif index == 12:
            script.face(200001, 3, wait=False)
            script.face(200002, 3)
        elif index == 14:
            script.face(200002, 0)
        elif index == 16:
            script.move(200001, 264, 790, 3, wait=False)
        elif index == 17:
            script.add(1)
            script.face(200001, 1)
        elif index == 26:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            for ident in [200001, 200002, 200003, 200004]:
                script.visible(ident, False)
            script.camera(1494, 568)
            script.music("la201_town_village.acb")
            script.face(200005, 1, wait=False)
            script.visible(200005, True)
            script.visible(200013, True)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 27:
            script.face(200006, 1, wait=False)
            script.visible(200006, True)
        script.say(index)
    script.pause(30)
    objects = [obj]
    for texture, name, rectangle, translation in [
            (house, "unchanged complete accepted veranda backdrop", [0, 0, 640, 803], [1000, 170]),
            (top, "complete newly visible upper house continuation", [0, 0, 640, 170], [1000, 0]),
            (right, "complete newly visible east house continuation", [0, 0, 174, 973], [1640, 0])]:
        objects.append({"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": rectangle, "translation": translation, "scale_percent": 100, "layer": 0}]})
    native = {"format_version": 1033, "room_id": 7, "start_position": [7, 5, 13],
        "camera_origin": [0, 0], "camera_target": [320, 805], "dimensions": [32, 28],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(28) for x in range(32)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:985-1146", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All28 complete original English panels individually visually checked in8170308-dialogue.png. Damaged OCR Here we/blank You cannot fields repaired from actual frame; source exact Here we go...!, ??? teller/You cannot., thathuge spacing, final her with no period retained. Kihana/Yubel/Ichor existing English masters. Woman remains ??? then Blue-Haired Woman via native local teller and existingFolka100009900 graphic, no premature name reveal. Offscreen first woman line before actual entrance; offscreen Kihana house speech remains inside house.",
            "inlet_layers": "Exact same source location, original complete640x992 inlet/whole eight water fields/whole foreground ensemble and actual passing cloud reused from8170306. Native layers base0/water1/foreground2/actors3/cloud4. All source graphics ownership and static boat/five fragments preserved; ripple geometry/cloud spatial phase remain explicitly adapted. No visible Leviathan body invented.",
            "camera": "Source registration989..1012 offsetY-59,1018..1130 offset+12 relative921.25,203-296inliers. Inlet origin296 gives805 initial,876 after actual71South pan revealing woman. Native max876+692.5=1568.5 needs28rows1624. House true blackcut1135, source1139/1142/1144 match oldveranda offset174,-289 with79/72/67inliers. Newhouse fullboundsX0..814,Y-289..684, origin0,289, areaX1000, camera1494,568. Four-inlier fade geometry is rejected.",
            "original_party": "Bounded whole original UV fits, map_bottom442, establish initial Ichor206,288East, Kihana264,434South, mountedYubel320,317West. KihanaNorth29 beforedeclaration; Ichor/MountSouthturn. Camera71South beforeIt'syou, IchorSouth28to316, KihanaSouth/North/Southturns atpages6/7/9. BeforeYubelpriestessdecreed bothIchor/KihanaEast, KihanaSouthbeforeThthat'sright. BeforeWait actualIchorEast58/South178 to264,494, NorthbeforeYubelchallenge, holdsblockingposition. CoordinatesallY+296, no invented dismount. Original mounted80x80 eventfields/defaultanimationtiming retained.",
            "woman_arrival": "First You cannot is offscreen below. OriginalFolka100009900 arrivesNorth264,583 as cameraSouth, remainsNorth through inlet exchange. Boundedcorrelation.75-.81 vs knownRunning9950.6 with wrongRGB rejects variant. North RGB43-76 is source environmental tree/cloudshade, originalPNG retained with shared source-specific cloud approximation, no invented actor tint opcode or generated stand-in. Hidden entrance startY800 is adapted outside source field; endpoint and actual North identity are source proven.",
            "house": "Accepted8170301whole640x803PNG reused unchanged at1000,170. Only newly visible640x170 top and174x973 east continuation separately generated as complete authoring objects from actual finalhouse view. Neither source nor generated art separated by measured grid/gap cuts. Whole normalization, imperfect arch/gable/timber join, shorterbench/narrowerwindows/lowdeckrecess explicitly recorded in generation reports. No visibleKihana actor, she speaks from inside. OriginalFolka1435,517North waits. OriginalIchor1435,399North revealedbeforelastline, actual1142/1144source435,110; absent/dooroccluded1139. No invented final walking departure.",
            "music": "Silent unchanged workingbank PCM confirms400206Bord.825at991/.828at1045/.846at1095, .533at1125/.335at1130 crossing transition. Additional originalcandidate comparison proves400201TownVillage.701at1135bank40.873/.597at1140bank45.873/.724at1143bank48.873, stable continuous offset. Village selected for actual blackhousecut, not false silence. All other bounded existing candidates remain <.15. No working audio bank replaced, no playback/volume change.",
            "termination": "Final apology holds two original North-facing actors at actual house entrance, Kihana remains offscreen inside; normal fade/op24/op67/op4/op92. No unobserved departure/battle/reward."}}
    scene["status"] = "Native Opposing Views authored with28 complete panels, mounted confrontation and woman entrance, actual intervention, house cut and offscreen Kihana exchange. Compilation/playback pending."
    save_authored_scene(scene, native, [bg, house, top, right])


def native_to_rampaging_serpent(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170401")
    if len(scene["dialogue"]) != 9:
        raise ValueError("Nine complete original house panels required")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8170301")
    scene["animation_assets"] = {"cloud_shadow": copy.deepcopy(prior["animation_assets"]["cloud_shadow"])}
    house = generated_asset("8170301-complete-veranda.png",
        "build/release/beta/r55/scene-8170301-veranda-generation.json", "rleruhFvrEE:718.375,786.875,1147.75-1190")
    top = generated_asset("8170308-veranda-top-extension.png",
        "build/release/beta/r55/scene-8170308-veranda-top-generation.json", "rleruhFvrEE:1139.75,1147.75-1190")
    right = generated_asset("8170308-veranda-right-extension.png",
        "build/release/beta/r55/scene-8170308-veranda-right-generation.json", "rleruhFvrEE:1139.75,1147.75-1190")
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [435, 399], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [435, 517], "layer": 3},
              whole_loop_actor(scene, 200003, 30355, "cloud_shadow", [0, 170], shown=True, scale=125, layer=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([494, 568])
    script.music("la201_town_village.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    for index in range(9):
        if index == 1:
            script.move(200001, 435, 457, 2)
            script.face(200001, 0)
        script.say(index)
    script.move(200001, 62, 457, 4, wait=False)
    script.move(200002, 62, 517, 4)
    script.pause(15)
    objects = []
    for texture, name, rectangle, translation in [
            (house, "unchanged complete accepted veranda", [0, 0, 640, 803], [0, 170]),
            (top, "unchanged complete upper house continuation", [0, 0, 640, 170], [0, 0]),
            (right, "unchanged complete east house continuation", [0, 0, 174, 973], [640, 0])]:
        objects.append({"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": rectangle, "translation": translation, "scale_percent": 100, "layer": 0}]})
    native = {"format_version": 1033, "room_id": 8, "start_position": [8, 8, 9],
        "camera_origin": [0, 0], "camera_target": [494, 568], "dimensions": [15, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(15)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1146-1194", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All nine complete English source panels individually visually checked. Original Blue-Haired Woman descriptive local teller retained on all three woman lines, existing English Ichor100016600. No early name reveal. Normal opcode8 dialogue.",
            "same_house": "Actual source is identical upper/east house view immediately after8170308, accepted whole veranda and complete top/east extensions reused unchanged. Native complete814x973 union, projection originY289 and camera494,568 preserve measured oldviewoffset174,-289. Exact PNG hashes remain same. Existing reported arch/gable/timber joins, short bench/narrow windows/lower deck recess remain explicit adaptation limits. Original source cloud action reused above both actors at same map coordinates; detailed cloud drift remains approximate. No new artwork search or generation for identical location.",
            "actors": "Original whole Ichor100016600 source1147.75South video167,255 gives native435,399, Folka100009900North167,331 gives435,517. Before Yep actual IchorSouth58 to435,457, source1153.5video167,292, holds throughlastline. Original default NPC motion retained; both actual58x58 native frames. Source1191/1192 lowcorrelation backgroundfits are rejected, not actor positions.",
            "departure": "Actual1188.875holds womanNorth/IchorSouth.1189.25/1189.5/1190 show BOTH walking West together, native rows457/517, no South exit. Preserve simultaneous West departure after R-right. NativeX62 is outside camera's174left edge including actor frame, adapted offscreen endpoint rather than invented source bytecode; original West gait/defaulttiming retained. No new camera move.",
            "music": "Silent PCM confirms unchanged400201la201_town_village.acb: .778at1148/.610at1165/.787at1180/.677at1188. Native cue continuous through house exchange/departure. Original working audio bytes unchanged, no playback.",
            "termination": "Original actors leave West together, normal fade/op24/op67/op4/op92. Blank24rows satisfy known1385portraitfloor. No invented battle/reward/extra companion."}}
    scene["status"] = "Native To the Rampaging Serpent authored with nine complete panels, original house exchange, source-matched step and simultaneous West departure. Compilation/playback pending."
    save_authored_scene(scene, native, [house, top, right])


def native_question(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170407")
    if len(scene["dialogue"]) != 13:
        raise ValueError("Thirteen complete original bridge panels required")
    bg = generated_asset("8170407-complete-forest-bridge.png",
        "build/release/beta/r55/scene-8170407-bridge-generation.json", "rleruhFvrEE:1244.875,1314.125")
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [320, -108], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [234, -50], "layer": 3},
              whole_loop_actor(scene, 200010, 30360, "stream_water", [-50, 428], shown=True, scale=144, layer=1),
              whole_loop_actor(scene, 200011, 30361, "bridge_foreground", [-8, -8], shown=True, layer=2)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la302_dungeon_forest1.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.move(200002, 234, 376, 4, wait=False)
    script.move(200001, 320, 376, 4)
    script.face(200001, 2, wait=False)
    script.face(200002, 3)
    for index in range(13):
        if index == 5:
            script.face(200001, 0, wait=False)
            script.move(200002, 234, 494, 3)
            script.face(200002, 0)
        elif index == 8:
            script.move(200002, 234, 376, 4)
            script.move(200002, 264, 376, 2)
            script.face(200002, 3, wait=False)
            script.face(200001, 2)
        elif index == 11:
            script.add(87)
            script.face(200001, 0, wait=False)
            script.move(200002, 264, 524, 3, wait=False)
            script.camera(320, 716, 3)
            script.face(200002, 0)
        elif index == 12:
            script.music("la312_dungeon_beach1.acb")
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    native = {"format_version": 1033, "room_id": 9, "start_position": [9, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 25],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(25) for x in range(12)],
        "objects": [{"name": "complete forest clearing, stream banks and southern wooden bridge", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 832], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1235.5-1318", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All13complete original English panels individually visually checked. Blue-Haired Woman local native teller remains throughactualFolka... name reveal, normalexistingEnglishIchor100016600 onlastFolka,huh. No prematurecaptionreplacement or inventedarmorchange, standardopcode8.",
            "complete_bridge": "One complete source-specific640x832 clearing/bridge generated from actual first and last registered views. Source static registration2604inliersinitial,300-335final gives95sourcepixels=148nativeSouth. FullviewY0..832 contains both, no separate cut or unrelated shore. Generated bridge is wider, foliage saturated and streambed texture exaggerated, explicitly recorded. Whole foreground native edit retains land/trees/rocks/lilypads/bridge but returns fauxalpha107..251. Actual water whiteRGB242..246 alpha120..144 vsground247..251 permits whole alpha>200 ownership. Explicit complete CC1mainland/bridge,2detachedleaf,3leftfoliage,4bottomrightvegetation all belong to this single foreground; ownership_alpha255 makesqualifiedpartsopaque, low-alpha water discarded. RawPNG unchanged, no row/cell/gap cuts. Whole656x848export at-8,-8 preserves full640x832 geometry; minor editedbridge/shoreline/foliage changes remain explicit.",
            "water": "Eight complete connected source-specific slate water fields generated inONEcall, no bridge/planks/rocks/people inwater. Exact alpha>127 qualifies eight separate full2Dfields, ownership_alpha255 keepswateropaque. Actual ratio2.02vsrequested1.63 is preserved by uniform scaling, whole512x320frames,144percent at-50,428 coverlowerstream behind land/bridge layer2. Approximate sourceflowphase/shape and narrowstaticborder remain explicit. Base0/water1/completeforeground2/actors3 follows pinned z12+3layer, no tie. No wave/vortex/monster invented.",
            "entrance": "Original Ichor100016600/Folka100009900whole58x58defaultNPCs. Source1237FolkaSouth150,116,1238IchorSouth205,156/FolkaSouth150,195,1239Folkaalready150,241/Ichor235. BothSouthenterfromNorth, Folka leads~58native, finish Ichor320,376West/Folka234,376East, source1240normalized.795/.890. Starting -108/-50 is adapted outside actual view; source endpoints/lead/directions and originalnativegait fixed.",
            "armor_exchange": "Before terribleliar page5 actualFolkaSouth118 to234,494 andIchorSouthturn.1273/1275/1281/1284/1285/1286originalUV0,0fits source150,317, Ichor205,241, normalized.81-.84, no guessed special pose. BeforeAhplease page8 sheNorth118, source1287UV116,58at150,249 in motion, thenEast30 to264,376 andfacesEast. IchorWest. Source1289.5/1304Folka169,241East/Ichor205,241West preserved.",
            "name_reveal": "After namequestion page10 actualFolkaSouth148 to264,524 ascameraSouth148to320,716. Original Ichor remains320,376, onlyturnsSouth.1305intermediate source205,188/Folka169,221,1306Ichor205,146/Folka169,238,1308/1314stable205,146/169,241 bothSouth prove actor/camera separation. WholeoriginalUVfits.82-.83. No inventedbackturnorarmoredgraphic. Max716+692.5=1408.5 requires25blanknativecanvasrows1450; no originalmapedited.",
            "light": "Actualdiagonalgreenwhitesunbeams use exactverifiednative85map_effect.ssbp/map_effect/sunbeam/anime TYPE1102, explicitlymountactual5111001Ver26commonbank. Proven111/int1102clearsbeforetermination, no globalambient/tintopcodeinvented.",
            "music": "Silent existingbankPCM proves400302Forest.684at1240/.683at1265/.708at1290/.783at1295/.709at1300;1303.416crossfadeand1306RMS.0072transitionrejectedasnewcueproof. Stop87beforeactualnamewalk.1312actual400312Beach.844bank2.002 provesstartabout1310, soBeachbeforelastIchorFolka,huh afterwomanname.1308.263weakpartialqueryisnotusedalone. Bothworkingbanksunchanged, no playback.",
            "termination": "BothoriginalactorsholdSouth atactualname-reveal camera, normalfade/op24/op67/op4/op92. No fabricatedarmor/battle/reward or additionalnameconversation."}}
    scene["status"] = "Native Question authored with13complete panels, original approach and armor-exchange pacing, source148South name reveal, whole bridge water/foreground layers and original sunbeam. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def promontory_actors(scene, after_battle=False):
    bg = generated_asset("8170506-complete-promontory.png",
        "build/release/beta/r55/scene-8170506-promontory-generation.json", "rleruhFvrEE:1439.054,1465.992,1501.128,1557.25-1659.5")
    actors = [{"event_id": 200001, "npc_id": 100016600,
               "xy": [320, 573] if after_battle else [320, 1000], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [264, 514] if after_battle else [264, 1000],
               "layer": 3, "visible": not after_battle},
              {"event_id": 200003, "npc_id": 100016800, "xy": [292 if after_battle else 320, 1000], "layer": 3, "visible": False},
              {"event_id": 200004, "npc_id": 100016710, "xy": [176, 1000], "layer": 3,
               "visible": False, "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              whole_loop_actor(scene, 200010, 30370, "river_water", [-28, -98], shown=True, scale=136, layer=1),
              whole_loop_actor(scene, 200011, 30371, "promontory_foreground", [-8, -8], shown=True, layer=2),
              whole_loop_actor(scene, 200012, 30372, "leviathan", [214, 205], shown=after_battle, scale=104, rows=4, layer=3),
              whole_loop_actor(scene, 200013, 30373, "folka_cast", [230, 418], shown=after_battle, scale=128, layer=3),
              whole_loop_actor(scene, 200014, 30374, "yubel_lash", [250, 574], layer=4),
              whole_loop_actor(scene, 200015, 30375, "radial_burst", [-10, 67], scale=129, layer=6)]
    obj = {"name": "complete grassy river promontory and surrounding blue-gray water", "texture": bg["sha256"], "provenance": bg["provenance"],
        "parts": [{"rectangle": [0, 0, 640, 762], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}
    return bg, actors, obj


PROMONTORY_PROVENANCE = {
    "complete_art": "Whole640x762promontorysource-specificgeneration, sourceoriginY78 for actual openingpan. SettledviewY78..762. Generatedtip391is41nativehigherthanmeasured432; rim texture/fern placement/greens remain adapted. Complete foreground native edit yields alpha253/254, wholealpha>16 selects CC1entirepeninsula plusCC2detachedplant. ownership_alpha255 restoresopaquequalifiedforeground, rawPNGunchanged, 8pxpadding gives656x778at-8,-8. Minorrightrockrim/plantcontourschangedinwholeedit, no source/grid/gapcuts.",
    "water": "Eight entire source-specific quietbluegraywaterfields generated togetherONEcall. NativePNGreturnsfauxcheckerboard/alpha179..249 everywhere, unusableatdefaultqualification. Whole maxRGB<200 andalpha>16 selects eight intact connected blue fields, area173191..173633 against~173692fullfield, outerbackgroundRGB~245excluded, ownership_alpha255. All canonicalRGB/rawbytesunchanged. Actual.688fieldaspectnarrowerthanrequested. Whole512x704frames,136percentat-28,-98 coverfull640x762underforegroundlayer2; tiny brightqualifiedholes revealbasewater. Ripplephase/color/geometryapproximate, no rectangularartcuts. Drawbase0/water1/foreground2/actors3 followsprovenz12+3layer.",
    "leviathan": "No effectiveEnglishNPCLeviathanmaster/provenexactfieldassetmapping. Actualsmallviolet/pinkfrontalserpentinehead/neck withsweptcrest/redcurlingwhiskers generated all8wholehoverstatesinONEcall. Completebodyowners5,3,2,1,16,17,20,19 plusunique nearbytinyislands from2Dsilhouetteenvelopes, no row/grid/gapcuts. All eightwhole192x192frames/content176x164, actualexportvisibleheight151at104percent/XY214,205 alignsactualsourceapproximate144..257,97..199 after78origin. Exportalphabottom175/176becomes387/388.04, notnominalframeheight. More detailedcrest/larger eyes andsubtle near-identicaltilts explicit. NativefourrepeateddirectionrowskeepSoutharrivallookupvalid, no inventedNPCmaster. 0508samefigure/actionverifiedanddirectlyreused.",
    "cast": "Actual1532/1535/1557Northstaffcastingpose absentfromwholeordinary9900sheet232x232. Fourcompletebody+cyan-hookstaff/glowstates generatedtogetherONEcall, owners4,2,1,3 plusunique nearbydetachedglints. Biggerglow/darkerhair andclothmovementadapted. Actual1532bluebody component182,286,35,54 area1082reaches340=>nativeground~609after78origin. Actualexport128x160/pivot64,148alphabottom147/148andbodyheight~66 at128percent/XY230,418putsvisiblefoot606.16/607.44 andbodyheight84.5matching54sourcepixels; bodycenter~312andstafftoleft. ActualordinaryNPCshadowfoot differs; custompose usesownrecordedground andmeasuredownedexport, notunrelatedfixedoffset. CanonicalRGBunchanged. NamecaptionstaysEnglishFolka9900 viaopcode8.",
    "light": "Recordedbluegrayriverhaspassingpalegreenwhite diagonal illumination. Existing original map_effect.ssbp/map_effect/sunbeam/anime exactnative85/type1102 reused for this visible light action, true5111001Ver26commondependency. Spatialbeamshape is original native effect, detailedmatchpendingplayback. Proven111/int1102 clearsafterlastline; no inventedambientopcode or changedaudioresource."}


def native_conversation_with_serpent(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170506")
    if len(scene["dialogue"]) != 19:
        raise ValueError("Nineteen complete original promontory panels required")
    bg, actors, obj = promontory_actors(scene)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la104_event_wrongness.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.camera(320, 646, 2, wait=False)
    script.move(200002, 264, 632, 3, wait=False)
    script.move(200001, 320, 660, 3)
    script.face(200001, 2, wait=False)
    script.face(200002, 1)
    for index in range(19):
        if index == 1:
            script.face(200002, 3)
        elif index == 4:
            script.face(200002, 1)
        elif index == 5:
            script.music("la301_dungeon_temple1.acb")
            script.move(200002, 264, 514, 3)
            script.face(200002, 1, wait=False)
            script.face(200001, 1)
        elif index == 10:
            script.add(87)
            script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
            script.move(200012, 214, 159, 0, wait=False)
            script.visible(200012, True)
            script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
            script.move(200012, 214, 205, 2)
            script.music("la304_dungeon_tower1.acb")
        elif index == 11:
            script.visible(200004, True)
            script.move(200004, 176, 603, 4)
            script.face(200004, 1, wait=False)
            script.face(200002, 0, wait=False)
            script.face(200001, 2)
            script.visible(200014, True)
        elif index == 12:
            script.visible(200014, False)
            script.move(200001, 378, 660, 2, wait=False)
            script.visible(200003, True)
            script.move(200003, 320, 660, 4)
            script.face(200003, 1, wait=False)
            script.face(200001, 2)
        elif index == 14:
            script.visible(200015, True)
            # Actual brief upward reaction and return precede the South flight.
            script.move(200003, 320, 630, 4, wait=False)
            script.face(200003, 1, wait=False)
            script.add(1)
            script.move(200003, 320, 660, 4, wait=False)
            script.face(200003, 1, wait=False)
            script.add(1)
            script.pause(15)
            script.visible(200015, False)
            script.move(200003, 320, 1000, 5, wait=False)
            script.move(200004, 176, 1000, 5, wait=False)
            script.face(200001, 1, wait=False)
            script.face(200002, 1)
        elif index == 15:
            script.add(1)
            script.visible(200003, False)
            script.visible(200004, False)
        elif index == 16:
            script.move(200001, 320, 660, 3)
            script.move(200001, 320, 573, 3)
            script.face(200001, 1)
        elif index == 17:
            script.visible(200002, False)
            script.visible(200013, True)
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    native = {"format_version": 1033, "room_id": 10, "start_position": [10, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [obj], "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1425-1542.12", "canvas_baseline": GENERATED_CANVAS_BASELINE, **PROMONTORY_PROVENANCE,
            "dialogue": "All19completeoriginalEnglishpanelsvisuallychecked. Folkanamealreadyrevealedinpriorchapter, existingEnglishmastersFolka9900/Ichor16600/Kihana16800/Yubel16700. Mountedgraphic16710doesnotreplacecaptionidentity. No inventedLeviathanspeechinthisscene, standardopcode8.",
            "camera_and_approach": "Static originalsource registration894initial/337..422laterinliersproves settledcameraunchanged1431..1539.1427onlyis78nativeUP; originY78 givesopeningcamera568thenactualDown78to646. IchorNortharrival320,660/Folka264,632, source1431video205,373/169,355, hiddenstart1000adapted. FolkaEasttowardIchorbeforeIwill speak, Northbeforeconfusion, thenNorth118to264,514beforeI am Folka, IchorNorth. Allordinaryposes original58x58defaulttiming. Blank24rows keepmax646+692.5=1338.5under1392.",
            "reveal": "Actual1491/1492/1494/1495waterempty,1496strongwhiteblueflash,1498figurehoveringhigherthen1499/1500settlesSouth~46native. Nativeknownwhite14pair andcustomwholefigureSouth46 preserveobservedreveal ratherthanshowmonsterfromfirstline. Preciseblueflashfalloff/hoverphase remainsadapted. KihanaNowYubeloffscreenbeforeherentrance.",
            "intervention": "MountedYubelNorthentersandstops176,603, original80x80frame/effectivewholePNG400x320, proveneventfields80,80/unchangedcollision/native186. Source1505UV320,80corr.82,1511.89. Actualthinbrassgraydoublelooplash nearNorth/eastofmount representedbyfourwholegeneratedstrokes inONEcall, explicitcompleteCCowners3,2,1,4/detachedphasepieces,64x48at250,574; phase strokeweight/timingadapted. FolkaSouthandIchorWest. KihanaNorthenters320,660beforecloseone, IchorEast58to378,660Westsource242,373. No dismount or inventedimpactexplosion.",
            "shock_and_flight": "Actual1517.75..1518.5finewhitefullscreenradialstreaks andbriefKihanaNorth/upthenbackreaction precedeEek1519andbothKihana/mountSouthflight, absent1520. Onecallfourcompleteburstensembles returnsfauxbackgroundalpha49..101; alpha>127 selectswhitecorelines only. ExplicitwholelineCCowners byuniqueinwardfocus/2Ddirection, nearestfocusmargin98.2+,closestcase54orientationcos1.0, proofscene-8170506-radial-whole-ownership.json. No row/grid/gap cuts. Frame512x560/pivot256,280at129percentXY-10,67centersactualscreen. Faintends/glow andexactphase geometryadapted. Kihanabrief30North/SouthreactionusesknownnativeXYmovewithNorthface; linearhop/shadowmotionapproximate, no unprovedjumpopcode. BothSouthto1000thenhidden; endpointoutsideoriginalviewadapted. IchorNorthturns, FolkaNorththenstaffcast, no extraattacks.",
            "rescue_call": "ActualIchorafterflightsource242,373North, thenbeforeGetawayreturnsWest58andNorth87to320,573, originalsource205,317norm.86. ActualFolka1532wholecastingactionreplacesordinaryatmatchingownmeasuredfoot, afterwhichalllasttwoappealpagesholdcast. No inventedstaffinventory/spellmechanics.",
            "music": "SilentPCM400104Wrongness.826at1430.400301Temple.740at1460bank2.560/.684at1490bank32.560, begin~1457.44afterconfusionpage4. Stopbeforewhite1496reveal,1500nocandidate>.055.400304Tower.670at1508bank5.539/.567at1518/.699at1525/.767at1535, start~1502.46beforeNowYubel. Existingworkingbanksunchanged, sourcecueorderfromactualPCMnotprefetchlist. No playback.",
            "termination": "LastPleasehearmeholdscastingFolka/IchorandactualLeviathan, normalfade/op24/op67/op4/op92. SeparatebattleUI/party/actionsnotinventedinsidefieldscript."}}
    scene["status"] = "Native Conversation with the Serpent authored with19completepanels, original approach/arrival/intervention/flight, actualLeviathanreveal andwholecast/lash/radialactions. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_calmed_water_god(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170508")
    if len(scene["dialogue"]) != 18:
        raise ValueError("Eighteen complete original postbattle panels required")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "8170506")
    scene["animation_assets"] = copy.deepcopy(prior["animation_assets"])
    bg, actors, obj = promontory_actors(scene, after_battle=True)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 646])
    script.add(87)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001, 1)
    for index in range(18):
        if index == 1:
            script.visible(200013, False)
            script.visible(200002, True)
            script.face(200002, 1, wait=False)
            script.visible(200003, True)
            script.visible(200004, True)
            script.move(200003, 292, 660, 4, wait=False)
            script.move(200004, 176, 603, 4)
            script.face(200003, 1, wait=False)
            script.face(200004, 1)
        elif index == 2:
            script.music("la303_dungeon_cave1.acb")
        elif index == 5:
            script.move(200002, 264, 455, 2)
            script.face(200002, 1)
        elif index == 15:
            script.move(200001, 320, 543, 2)
            script.face(200001, 1, wait=False)
            script.face(200002, 0)
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    native = {"format_version": 1033, "room_id": 11, "start_position": [11, 5, 11],
        "camera_origin": [0, 0], "camera_target": [320, 646], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [obj], "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1542.62-1662.25", "canvas_baseline": GENERATED_CANVAS_BASELINE, **PROMONTORY_PROVENANCE,
            "dialogue": "18actualcompleteoriginalEnglishpostbattlepanelsindividuallyvisuallychecked.1544.25candidateisbattleUI/partyHP, explicitlyexcludedratherthaninventing19thline. ExactLeviathanlocalnativeEnglishtelleronactualspeech, no fabricatedglobalNPCmaster. ExistingEnglishFolka9900/Ichor16600/Kihana16800normalopcode8. No extra battleactions/rewards inserted.",
            "initial_aftermath": "Samepromontory/figure/action verifiedoriginalscene. Source1557stillwholeFolkastaffcastandIchorNorth320,573, companionsnotreturned. Castingloop/Leviathan/water/completeforeground reusedfromprecedingexactlocation, no newgenerationforidenticalaction. BeforeCalmeddowncaststopsandordinaryFolka264,514Northreturns. KihanaNorthenters292,660, mountedYubel176,603North, originalsource1574Kihana187,373norm.856/mount113,336UV320,80norm.89. OutsideentryY1000adapted, positions/sourceidentitiesfixed. No invented unmount.",
            "appeal": "Beforepeopleofmylandpage5actualFolkaNorth59from264,514to264,455, source1587/1636/1647video169,241corr.836-.841 versusprior169,279. Bothothershold. BeforeIchorFolkaUm page15IchorNorth30to320,543, FolkaSouthturntowardhim; actual1653/1655source205,298Northnorm.867/.869 and169,241South.833. No camerapan, allstaticregistration315..394inliers. LastIchor...holdsbothfacingeachother, companionsNorth, figureabovewater.",
            "music": "1557RMS.01501matchesneitherplannedPorttown/Cave norpreviousTower/Temple/Wrongness>.0183, sourceSEaftermath;1564constantzeroRMS0rejectsasdegeneratecue. Native87initialpreservesactualsilence.1568querycrossesCavestartweak.183,1575Cave.689bank4.263and1595.691bank24.263,1620.790bank49.263,1640.705bank1.496loopwrap,1655.736bank16.496 prove400303la303_dungeon_cave1starts~1570.737beforeLeviathanOurbattlepage2. Planned400203Porttownnevermatches>.14, notplayed. Workingbanksunchanged, no playback.",
            "termination": "FinalFolkaIchor...holdsoriginalfrontFolka/NorthIchor, Kihana/mountNorthandactualLeviathan, normalfade/op24/op67/op4/op92. Originalnativeblank24rowbaselinepreserved, no unobserveddepartureornewmechanic."}}
    scene["status"] = "Native Calmed Water God authored with18completepostbattlepanels, actualcompanionsreturn, originalFolkaapproachandfinalturn, sharedsource-specificLeviathan/cast/riverart. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_doubt(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170607")
    if len(scene["dialogue"]) != 11:
        raise ValueError("Eleven complete original night panels required")
    bg = generated_asset("8170607-complete-riverside-path.png",
        "build/release/beta/r55/scene-8170607-riverside-generation.json", "rleruhFvrEE:1795.806,1838.01,1856.324")
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [206, -108], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [320, 436], "layer": 3},
              whole_loop_actor(scene, 200010, 30400, "river_water", [-28, -98], shown=True, scale=136, layer=1),
              whole_loop_actor(scene, 200011, 30401, "riverside_foreground", [-8, -8], shown=True, layer=2),
              whole_loop_actor(scene, 200012, 30402, "night_wash", [-8, -8], shown=True, layer=8)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la205_town_desertedmetropolis1.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200002, 0, wait=False)
    script.move(200001, 206, 406, 3)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    for index in range(11):
        if index == 1:
            script.face(200002, 0)
        elif index == 2:
            script.face(200001, 0)
        elif index == 4:
            script.face(200001, 3, wait=False)
            script.face(200002, 2)
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    native = {"format_version": 1033, "room_id": 13, "start_position": [13, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete riverside village path beneath source-fitted night illumination", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, "common_resource_ids": ["5111001"], **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1786.25-1865.88", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All11completeactualEnglishpanelsindividuallyvisuallychecked. ExistingEnglishIchor100016600/Folka100009900normalopcode8. Actualmeallwordspacing/sourcepunctuationretained, no inventednightdialogue/child/skyview. Childisonlymentioned, notvisible.",
            "riverside": "Onecomplete640x684source-specificriversidepathgeneratedfromactualfixedview. Fullnarrowleftbluegrayriver/irregulargrassbank, broadbrownpathfork, tinyupperbuildingbase/bench, clippedlowerleftredroof/chimney retained. No sky/stars/mooninventeddespitespeech. Underlyingmuteddaycolorsreconstructedfromdarksourceforonecommonruntimewash, explicitlynotclaimedoriginaldayart. Narrowerupperpath/morebenchsupports/extratoppostsanddaycoloruncertaintyrecorded. Wholeforegroundeditremovesriver, actual97.27%estimatedcontouroverlap/8.2RGBdifference, medianalpha252, completeCC1terrainandCC2detachedstone qualifiedalpha>16/RGB256/opacity255. Whole656x700sourcepivot320,342→328,350at-8,-8preservesplacement, no sourceartcuts/grid/gaps.",
            "water": "Samequietdiffusebluegrayripplingwateractionreusesexistingeightwholepromontorywaterfields, native512x704/136percentat-28,-98, onlyleftriverexposedbycompleteforegroundlayer2. Canonicalwatercolorunchangedbeforecommonnightwash. Rippletexture/phaseandcross-locationmatchareexplicitlyadapted, notclaimedoriginalnewmapasset. Base0/water1/foreground2/actors3, no equal-layerdrawtie.",
            "night": "SourcewholeoriginalNPCfitsandopaque coloredpixel leastsquares excludealphafringe/blackshadow. Actual1788..1858jointgain.45316818055 givesblackwashalpha.54683181945; perchannelgain.45774694/.45312660/.44976192/RMSE17.058sourcecodec/edge/lightingvariation. Source-specificneutralwashusesalreadyacceptedcomplete1040x1600nearblackRGB0..2PNGunchanged, ownership_alpha255/alpha_scale.54683, whole1056x1616at-8,-8layer8aboveoriginalactors/rays. No NPC recolor, unprovedambientopcode or dialoguewindowdarkening. Actualnightbackgroundandactorattenuationappliedtogetheronce. Fullreportscene-8170607-original-night-source.json, chromatic/texturevariationexplicit.",
            "actors": "OriginalIchorSouthentersfromNorth, source1790UV116,0at132,159corr.802, reaches132,260before1793EastUV0,174corr.832=>native206,406. StartY-108outsideoriginalviewadapted. OriginalFolkaSouthat205,279by1788=>native320,436, turnsWestbeforefirstline.1793/1797FolkaWestUV0,116corr.865; beforeOhnothingSouth,1801UV0,0. BeforebeautifulnightIchorSouth,1806/1813UV0,0corr.78/.827. BeforeDoyourememberbothturntowardeachotherIchorEast/FolkaWest,1824/1838/1858unchangedpositions/directions. Smallsource206vs205xcodecfitvariationnotanewmove. AllNPC58x58defaultoriginalgait/timing, no inventedholdinghands/exit.",
            "rays": "Actualnightleftbankhaspalegreenwhite diagonal movingrays. Existingverifiedoriginal85sunbeam/type1102withactual5111001Ver26commonbankreused, wash8attenuatesitslayer7alongwithworld. Detailedscenegraphdrawmatchpendingplayback, notclaimedtested. Proven111/int1102clearbeforecompletion.",
            "music": "Planned400317Ruinsnomatch>.081andisnotplayed. ActualsilentPCMcomparisonfinds400205la205_town_desertedmetropolis1.acb.840at1793bank7.206/.839at1815bank29.206/.679at1840bank54.206/.839at1860bank12.743loopwrap. ThiscuewasprefetchedbypriorQuietDays, notDoubtq4; actualPCMcontrolsselection. Allworkingbanksunchanged, no playback/volumechange.",
            "termination": "LastWithyouIchorandourchildholdsoriginaltwoactorsfacingeachotheratthefixednightcamera. Normalfade/op24/op67/op4/op92, source-generatedblank24rowsmeet1385nativeportraitfloor. No inventedsceneoutsideoriginalrecording."}}
    scene["status"] = "Native Doubt authored with11completepanels, originalNorthentrance/recordedturns, fixedriversideview, source-fittedcommonnightwashandactualDesertedMetropoliscue. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_quiet_days(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170601")
    if len(scene["dialogue"]) != 15:
        raise ValueError("Fifteen complete original village/family panels required")
    scene["animation_assets"]["cloud_shadow"] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "8170301")["animation_assets"]["cloud_shadow"])
    village = generated_asset("8170601-complete-south-village.png",
        "build/release/beta/r55/scene-8170601-south-village-generation.json", "rleruhFvrEE:1675.125,1687.375,1700.125")
    known = generated_asset("8170208-complete-laundry-yard.png",
        "build/release/beta/r55/scene-8170208-laundry-generation.json", "rleruhFvrEE:694.5,710.375,1675.125")
    family = generated_asset("8170601-complete-family-courtyard.png",
        "build/release/beta/r55/scene-8170601-family-generation.json", "rleruhFvrEE:1712.5,1742.375,1769.72")
    initial_feet = [[255, 974], [346, 863], [432, 623], [546, 678], [603, 863]]
    settled_feet = [[290, 1006], [346, 977], [402, 950], [489, 977], [517, 1042]]
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [377, 999], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [321, 940], "layer": 3},
              {"event_id": 200003, "npc_id": 100016800, "xy": [263, 1028], "layer": 3},
              {"event_id": 200004, "npc_id": 100016710, "xy": [321, 1089], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186]},
              {"event_id": 200005, "npc_id": 100016600, "xy": [1350, 436], "layer": 3, "visible": False},
              {"event_id": 200006, "npc_id": 100009900, "xy": [1206, 436], "layer": 3, "visible": False},
              whole_loop_actor(scene, 200007, 30440, "family_resident", [1431, 488], frame_indices=[4], rows=4),
              whole_loop_actor(scene, 200008, 30441, "family_resident", [1431, 850], frame_indices=[0, 1, 2, 3], rows=4),
              whole_loop_actor(scene, 200010, 30450, "cloud_shadow", [-32, 206], shown=True, scale=160, layer=4),
              whole_loop_actor(scene, 200011, 30451, "cloud_shadow", [940, -20], scale=160, layer=4)]
    actors[6]["image"]["name"] = "scene_8170601_family_resident_west.png"
    actors[7]["image"]["name"] = "scene_8170601_family_resident_north_walk.png"
    for person in range(5):
        for event, atlas, indices, feet, shown, role in [
                (200020+person, 30410+person, [person], initial_feet[person], True, "initial"),
                (200030+person, 30420+person, [5+person, 10+person], initial_feet[person], False, "approach"),
                (200040+person, 30430+person, [15+person], settled_feet[person], False, "settled")]:
            actor = whole_loop_actor(scene, event, atlas, "residents_approach", [feet[0]-29, feet[1]-104],
                frame_indices=indices, shown=shown, rows=4)
            actor["image"]["name"] = f"scene_8170601_resident_{person+1}_{role}.png"
            actors.append(actor)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([377, 1043])
    script.music("la203_town_porttown.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.camera(377, 924, 2)
    for index in range(15):
        if index == 2:
            for person, feet in enumerate(settled_feet):
                script.visible(200020+person, False)
                script.visible(200030+person, True)
                script.move(200030+person, feet[0]-29, feet[1]-104, 2, wait=False)
            script.face(200001, 1, wait=False)
            script.face(200002, 1, wait=False)
            script.camera(377, 1114, 2)
            script.add(1)
            for person in range(5):
                script.visible(200030+person, False)
                script.visible(200040+person, True)
        elif index == 3:
            script.face(200002, 2)
        elif index == 4:
            script.move(200003, 263, 1057, 2, wait=False)
            script.camera(320, 1114, 2)
            script.face(200003, 1)
        elif index == 5:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            for ident in [200001, 200002, 200003, 200004, 200010, *range(200040, 200045)]:
                script.visible(ident, False)
            script.camera(1320, 568)
            script.music("la201_town_village.acb")
            script.visible(200005, True)
            script.visible(200006, True)
            script.visible(200011, True)
            script.face(200005, 2, wait=False)
            script.face(200006, 3)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 7:
            script.move(200006, 892, 436, 3)
            script.move(200005, 1321, 436, 2)
            script.face(200005, 0, wait=False)
            script.camera(1377, 568, 2)
            script.visible(200006, False)
            script.visible(200008, True)
            script.move(200008, 1431, 488, 3)
            script.visible(200008, False)
            script.visible(200007, True)
        elif index == 8:
            script.face(200005, 3)
        elif index == 10:
            script.face(200005, 0)
        script.say(index)
    script.pause(30)
    objects = []
    for texture, name, rectangle, translation, layer in [
            (village, "complete south and west village continuation", [0, 0, 754, 1230], [0, 0], 0),
            (known, "unchanged accepted northern laundry yard in source-proven same village", [0, 0, 640, 684], [114, 0], 1),
            (family, "complete later family house and well courtyard", [0, 0, 697, 684], [1000, 0], 0)]:
        objects.append({"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": rectangle, "translation": translation, "scale_percent": 100, "layer": layer}]})
    native = {"format_version": 1033, "room_id": 12, "start_position": [12, 6, 17],
        "camera_origin": [0, 0], "camera_target": [377, 1043], "dimensions": [30, 32],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(32) for x in range(30)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1665-1784", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All15completeactualEnglishpanelsindividuallyvisuallychecked. ActualOldeResident/OldeResidentspluraldescriptiveEnglishtellersusescenelocalstandardopcode8strings, no inventedmasterIDs. ExistingEnglishFolka9900/Ichor16600/Kihana16800. Familytimejumpalreadyhaschildmentioned, butnochildvisible; noneinvented. OriginalIchorgraphicunchangedafteryears, exacteffectiveEnglishmaster.",
            "village_reuse": "Source-onlySIFT1675to694.5has130uniqueinliers affine-36.769,+227.927sourcepixels=>nativeoldyardoffset-57,+356. Knownaccepted640x684yardPNGkeptunchanged/visibleat114,0layer1abovecomplete754x1230newcontinuationbase0. NativeunionworldX-114..640/Y0..1230, sourceorigin114,0. Newsource-specificwholebackgroundgeneratedfromnewthreeviewswithallnativehistoriesretained. Initialhouse/fencemisalignmentencroachedrecordedfloor; whole-imagecorrectionsrestoreleftwall260/roof~268/fence~349vsacceptedouter362, remaining10/13pixelroof/stonecontourjoinuncertaintyexplicit. Finalrightroofsourcecoordinateis307,215in1687=>native536.22,881.61; earlier995Yestimatewaswrongandexplicitlycorrectedusingactualsourceformula. No artworkcut/grid/row/gapassembly, no originalacceptedPNGchanged. Actualfinalpositions/deviationsareinwholegenerationreport. Fifthwholeeditremoveswrongcrateatnative517,1042, nowgrassRGB69,108,14; widerfloorstillhasadjacentroof/barrelandfaintstripeartifacts. Actualrightroof~522,866vs536,882and13nativefencecontourjoinremainexplicitartlimits, notclaimedexact.",
            "village_camera": "Staticreference1675:1668affine+75.939source/294inliers=>cameraSouth119, soopening377,1043pansNorth119to377,924.1687/1692affineY+121.7source/135-170inliers=>cameraSouth190to377,1114.1700affineX-36.745/Y121.692/87inliers=>West57to320,1114. Realcameraandworldcoordinatespreserved. Source1675firstviewviewportunionX57..697,Y356..1040;1687X57..697,Y546..1230;1700X0..640,Y546..1230. Max1114+692.5=1806.5needs32nativeblankrows1856, familymaxX1377+320=1697fits30cells1740.",
            "heroes": "Originalwhole58x58NPCIchorpartialfirstsource205,411WestandFolka169,374South, UI-maskmapbottom442norm.60-.62/.80-.81. Final1687Ichor205,290North.86/Folka169,252North.809/Kihana132,309North.836. Nativefixed321,940Folka/377,999Ichor/263,1028Kihana. Mounted80x80Yubel16710Northat321,1089, sourceUI-occluded169,348UV320,80/RGB19.11,normalized.594; scalevariants1.5/1.6/1.7/2.0donotimproveproven1.86. ActualbodypartlyUI-covered/correlationweakerthanothers, direction/identity/sourcepixelplacementretainedwithoutinventedvariant. Source1700cameraWestmovesonscreenpositions37sourcepixelswhileactorsworldfixedexceptKihanaSouth29to1057thenNorth. Allnativecollisionvaluesunchanged.",
            "five_residents": "Exactlyfiveextras, notseven: whitevest/ochrepantsbrown-grayhairmanA, tealvest/orangesleevesbluepantsdarkhairmanB, redjacket/whiteinnerbluepantsblackhairedclean-shavenmanC, darkgraybobpurplegownwomanD, blondegreendresswomanE. Allfive/fourobservedstates20wholebodiesgeneratedtogetherONEcall, ONEwhole20bodycorrectionremovesincorrectbeard. Mainownersinitial2,1,3,4,5/walk8,6,7,10,9+13,11,12,15,14/settled18,16,17,19,20, allcomplete2Dbodies/detachedpartowners, no grid/gapcuts. Sourceinitial/finalfootpointsmanuallymeasuredwith~2sourcepixeluncertainty: A127,396→149,295/B185,325→185,276/C240,171→221,259/D313,206→277,276/E350,325→295,318, eachunderactualcameraoffset. Physicalfeetinitial255,974/346,863/432,623/546,678/603,863, final290,1006/346,977/402,950/489,977/517,1042. Whole58x116pivot29,104nativeframes, independentknownMOVEpathsandactualturns, repeatedfourdirectionrowsprotectUV. Bactualgaitalternates; C/D/ErepeatsimilarleadingfootandAturnsEast, source-specificapproximationexplicit. No inventedcheeringicons/jump.",
            "family_cut": "ActualblackcutafterKihanacomplaintrevealslaterhouseyard, separatecomplete697x684source-specificbackgroundat1000,0, no fabricatedwedding/childsprite. Source1712..1725cameraunchanged1829/463-550inliers,1730..1781actualEast57source36.74..36.84/343-396inliers. Native1320,568to1377,568. Wholeimageknownwell/laundry10pixelshigher/shallowerroof/narrowextraroof/redbloomsrecorded, nointernaljoin. FirstIchor1350,436West/Folka1206,436Eastsource224,279/132,279. AfterGoodluckFolkaWestexit, IchorWest29to1321,436andSouth, thenactualcameraEast57. Source1725Ichor205,279South/1730andlater169,279. No falseFolkabackgroundtemplateafterexit.",
            "resident_visit": "Sameactualclean-shavenredjacket/whiteinner/bluepantsmanCreturnsasfamilyOldeResident. NewcompleteNorthwalking4phase+WesttalkposegeneratedtogetherONEcall, explicitwholeowners2,3,1,4,5. Feetalternate/armswingnotfullyreversed; shape/pixelstyleadapted. Source1742standingfoot~258,379=>physical1460,592, whole58x116groundpivot29,104=>1431,488. Northentryfrom850outsideoriginalfieldadapted, stopandWesttowardIchor. BeforeHeyIchorEastsource1742UV0,174; beforeButevenSouthsource1756UV0,0andremainsthroughfinalRight. No inventedexit.",
            "clouds": "Actualpassingovercastcloudshade reuseswholeeightstateowned8170301loopaboveworld/actorslayer4. Broadcoverage160percentat-32,206forvillage/940,-20forfamily, precisecloudgeometry/driftphaseapproximate. SourcequalifieddarkRGB<80/ink-awareopacityunchanged. No sunbeamaddedtothisvillage/no inventedambientopcode.",
            "music": "Initialplanned400201/205/206/317donotmatch1673/1695. Actual400203Porttown.711bank8.141at1673/.703bank30.141at1695, nativecueinitial. Afterblackfamilycutactual400201Village.755at1713bank27.158/.742at1735/.748at1778bank27.743,1755cross-loop.334notdifferentcueproof. PlannedRuinsnevermatches, notplayed. Existingworkingbanksunchanged, no playback.",
            "termination": "FinalRight...holdsSouthIchorandWestresidentintheactualfamilyyard, normalfade/op24/op67/op4/op92. No inventedchildactor/wedding/reward/additionalconversation."}}
    scene["status"] = "Native Quiet Days authored with15completepanels, fivewholecoordinatedresidentapproaches, actualvillagepan/Kihanareaction, laterfamilyfarewellandresidentvisit. Compilation/playback pending."
    save_authored_scene(scene, native, [village, known, family])


def native_to_each_their_own(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170701")
    if len(scene["dialogue"]) != 19:
        raise ValueError("Nineteen complete original Kihana/Yubel panels required")
    scene["animation_assets"]["cloud_shadow"] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "8170301")["animation_assets"]["cloud_shadow"])
    veranda = generated_asset("8170301-complete-veranda.png",
        "build/release/beta/r55/scene-8170301-veranda-generation.json", "rleruhFvrEE:718.375,786.875,1875-1988.25")
    upper = generated_asset("8170308-veranda-top-extension.png",
        "build/release/beta/r55/scene-8170308-veranda-top-generation.json", "rleruhFvrEE:1139.75,1875-1988.25")
    actors = [{"event_id": 200001, "npc_id": 100016800, "xy": [264, 404], "layer": 3},
              {"event_id": 200002, "npc_id": 100016700, "xy": [264, 950], "layer": 3, "visible": False},
              whole_loop_actor(scene, 200010, 30460, "kihana_tantrum", [271, 403], frame_indices=[1, 0], scale=69, layer=3),
              whole_loop_actor(scene, 200011, 30461, "kihana_tantrum", [274, 400], frame_indices=[2], scale=69, layer=3),
              whole_loop_actor(scene, 200012, 30462, "kihana_tantrum", [273, 396], frame_indices=[3], scale=77, layer=3),
              whole_loop_actor(scene, 200013, 30463, "cloud_shadow", [0, 59], shown=True, scale=125, layer=4)]
    for actor, name in zip(actors[2:5], ["clenched", "west_collapse", "prone"]):
        actor["image"]["name"] = f"scene_8170701_kihana_{name}.png"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la206_town_bord1.acb")
    script.face(200001, 0)
    for index in range(19):
        if index == 2:
            script.visible(200001, False)
            script.visible(200010, True)
        elif index == 3:
            script.visible(200010, False)
            script.visible(200011, True)
            script.pause(30)
            script.visible(200011, False)
            script.visible(200012, True)
        elif index == 4:
            script.camera(320, 686, 2, wait=False)
            script.pause(30)
            script.visible(200012, False)
            script.visible(200001, True)
            script.face(200001, 0, wait=False)
            script.visible(200002, True)
            script.move(200002, 264, 700, 3)
            script.face(200002, 1)
        elif index == 6:
            script.face(200001, 2)
        elif index == 7:
            script.face(200001, 0)
        elif index == 12:
            script.move(200002, 264, 672, 2)
            script.face(200002, 1)
        elif index == 14:
            script.music("la317_dungeon_ruins1.acb")
        elif index == 17:
            script.move(200002, 264, 950, 4)
            script.visible(200002, False)
            script.move(200001, 264, 433, 2)
            script.face(200001, 0)
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 14, "start_position": [14, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "unchanged accepted complete veranda in later Kihana view", "texture": veranda["sha256"], "provenance": veranda["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 803], "translation": [0, 59], "scale_percent": 100, "layer": 0}]},
            {"name": "unchanged whole upper-house continuation at its original physical offset", "texture": upper["sha256"], "provenance": upper["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 170], "translation": [0, -111], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:1868.38-2008.62", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All19completeoriginalEnglishKihana/Yubelpanelsindividuallyvisuallychecked. ExistingEnglishmasterKihana16800/Yubel16700normalopcode8. CorrectactualplainYubel16700sourceform, no mounted16710substitute. No inventedresidents/proclamationcutawayoradditionaloutburst.",
            "same_veranda": "OriginalstaticSIFTto786.875gives1875..1898offsetY-59with153..182inliers,1906..1988offset+59with151..174inliers. Thisisidenticalacceptedveranda, nativeopeningcamera509andlater627beforeprojection. NeworiginY59givescamera568→686 andactual118Southpan, Kihana264,345→projected264,404. Accepted640x803PNGunchangedat0,59. Existingwhole640x170upperhouseextensionoriginalglobalY-289..-119placed0,-111, itslast59naturallyvisibleaboveknownveranda; entirePNGretained/noexportcroporgridcut/newgeneration. Existingupperarch/gable/timberjoinlimitsremainexplicit. Negativewholeobjectpositionisphysicalplacement, notartseparation. Max686+692.5=1378.5fits24blankrows1392.",
            "tantrum": "Source1890Southclenchedarms,1894secondclench,1896Westhunch,1898/1901compactpronehead/ribbonsrightareactualspecialstates. OrdinarywholeKihana4x4sheetcontainsnopronerow. FourcompletebodiesgeneratedtogetherONEcall, mainowners1,3,2,4plusuniquecompleteparts. Largerhead/ribbonsandexactphase/gestureinterpolationremainadapted. Actualsourcecoloredbodybounds1890[178,270,217,324],1894[178,268,217,324],West[184,268,208,322],prone1898[180,300,229,326],source1901proneY282..308duringpan. Bodycolorsegmentationdoesnotincludeallblackshadow/goldpixels, ±2sourcepixelgrounduncertaintyexplicit, reportscene-8170701-tantrum-source-body.json. Actualexportframebounds0[16,27,112,149],1[18,29,110,148],2[19,27,103,149],3[10,94,110,148]. Standingloopframes1,0at69percent/XY271,403givesbodyheight82..84nativevsactual54..56sourcepixelbody84..87native. Side69percent274,400, prone77percent273,396gives77x41.6nativevs49x26source76.5x40.6. Eachposeusesownrecordedbodygroundfit, no nominalframeheight/unrelatedanchor. OriginalNPCfirsttwolines, generatedclenchthird,West/pronebeforeHonestly, originalSouthswapduringactual118SouthpanbeforeYubelvoice. No unprovedpose/jumpopcode or fakeoriginalUVclaim.",
            "yubel": "OriginalplainYubel16700NorthwholeNPCat169,373source1906norm.794/.767/.781, mounted1671080framefitsonly.38-.42falsebackground. NativeNorthentrancefrom950to264,700duringSouthpan, out-of-sourcehiddenstartadapted. HeadvancesNorth28to672fortrueDemonquestion, source1960plain169,355norm.847vsprior373. LeavesSouthafterMyladynoworry, absentbeforeWwait. Nativeoutsideendpoint950adapted; originalnormal58x58gait/directions/timingretained.",
            "kihana_turns": "OriginalKihanaSouthmatches1875/1887norm.824/.819at169,259; afterpan169,184norm.69sameworld264,404. ActualWestturnforBbutIlikespirit, SouthforImean..., thenordinarySouththroughproclamation. BeforelastWaitmovesSouth29to264,433, source1982/1988original169,202norm.817/.818. No inventedfollowthroughpastladderorout-of-sourceexit.",
            "cloud": "Sameactualpassingverandacloudactionreusesentireeightownedstatesfrom8170301,125percentat0,59withsamephysicalsourceoffset. GeneratedinkRGB/qualification/opacityunchanged, precisecloudphase/positionapproximate. No inventedpermanentambientopcode/daylightbeams.",
            "music": "ActualPCM400206Bord.821at1874bank5.691/.819at1900bank31.691/.802at1930/.826at1950. Planned400304Tower/400310Bognomatch>.175andnotplayed.1960mixedtransitionRuins.407,1985Ruins.766bank21.559proves400317la317_dungeon_ruins1.acbforYubelproclamation/exit. CuechangebeforeWeCannotIgnorepage14, no unsupportedseek/startphaseinvented. Workingbanksunchanged, no playback.",
            "termination": "FinalNoWhatamIgonnadoholdsoriginalSouthKihanaattopofladderafterYubelSouthdeparture, normalfade/op24/op67/op4/op92. No inventedcrowdscene/rewardoradditionaldialogue."}}
    scene["status"] = "Native To Each Their Own authored with19completepanels, source-matchedspecialtantrum/collapse, originalonfootYubelentrance/advance/exit, actual118SouthpanandKihanafollowstep. Compilation/playback pending."
    save_authored_scene(scene, native, [veranda, upper])


def native_cold_rejection(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170705")
    if len(scene["dialogue"]) != 11:
        raise ValueError("Eleven recovered complete original forest panels required")
    bg = generated_asset("8170705-complete-luminous-forest.png",
        "build/release/beta/r55/scene-8170705-forest-generation.json", "rleruhFvrEE:2018.244,2035.235,2057.396,2074.386")
    feet = [[201, 421], [256, 392], [346, 421], [434, 457], [459, 510], [203, 534], [287, 627]]
    actors = [{"event_id": 200001, "npc_id": 100009900, "xy": [264, 406], "layer": 3},
              {"event_id": 200002, "npc_id": 100016700, "xy": [322, 495], "layer": 3},
              whole_loop_actor(scene, 200010, 30487, "ambient_field", [-10, -19], shown=True, scale=129, layer=4)]
    for person, ground in enumerate(feet):
        actor = whole_loop_actor(scene, 200020+person, 30480+person, "residents",
            [round(ground[0]-29*1.1), round(ground[1]-104*1.1)], frame_indices=[person], shown=True, scale=110, layer=3)
        actor["image"]["name"] = f"scene_8170705_resident_{person+1}.png"
        actors.append(actor)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la317_dungeon_ruins1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    for index in range(11):
        if index == 1:
            script.face(200001, 2)
        elif index == 2:
            script.face(200001, 3)
        elif index == 3:
            script.face(200001, 0)
        elif index == 4:
            script.face(200001, 3)
        elif index == 7:
            script.move(200002, 322, 465, 2)
            script.face(200002, 1)
        elif index == 8:
            script.add(87)
        elif index == 9:
            script.face(200001, 0)
        script.say(index)
    script.pause(30)
    native = {"format_version": 1033, "room_id": 15, "start_position": [15, 5, 9],
        "camera_origin": [0, 0], "camera_target": [320, 568], "dimensions": [12, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(12)],
        "objects": [{"name": "complete dark luminous violet forest clearing", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 640, 684], "translation": [0, 0], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "source": "rleruhFvrEE:2009.38-2083.25", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "recovered_dialogue": "Originalautomaticplanhad0classifieddialogueframes, notanemptyscene. EstablishedWindowsOCRwithknown442..702ROI/4fpsrecovers11completeactualpanels, allindividuallyvisuallychecked in8170705-recovered-dialogue.png andretainedcompletefullframes/hashes in scene-8170705-recovered-panels.json. Canonicaldialoguecontainsall11, globalinspectionrecordunchanged. SevenOldeResidentaccusationpanelsuseexactscenelocalnativeEnglishteller, Yubel/FolkaexistingEnglish16700/9900. No inventedproclamation/rejectionline or missingpageplaceholder.",
            "forest": "Actualsourceisviolet/blueglowingforest, notfamilyvillage. FailedfamilySIFT2inliermatchesareexplicitlyrejected. Onecompleteopaque640x684source-specificbackdropgenerateddirectlyafterknownnegativeData dumpartworkpass. Staticdarkpurplegnarledtrunks/cobaltcanopies/roots/blueferns/deepdarkNorthpath/purplefloor preserved, allpeople/UIandmovingmotes/wispsremoved. Moredefinedtrunks/roundercanopies/broaderdarkpath/strongercyanhighlights/finerpurplegroundtextureexplicit. Originalactorsremainbright, no unobservedglobalnightwash/daycolorreconstruction.",
            "seven_residents": "ExactlysevenoriginalextrasaroundFolka, plusoriginalplainYubel. Onecompletecoherentseven-residentgeneration, actualinwardheldstances, allfullbodies/canesownedwithCC3aquahairpinkcanewoman,1baldwhitebeardgreenrobeelder,2blondeburgundygownwoman,4graywhitevestochremanWest,5blackhairredvestbluepantsmanWest,6brownbluegownwomanEast,7graybobpurplegownwomanNorth. No inventedmasterIDs. Whole58x116frames/pivot29,104at110percent, sourcefootanchorsapprox129,270/164,251/222,270/278,293/294,327/130,342/184,402 maptoactualnativefeet201,421/256,392/346,421/434,457/459,510/203,534/287,627. Manualsourcefootuncertainty~2pixels, body/canethickness/headsize/longerredmanwhitesleevespixelstyleadapted. Allwhole2Dobjectsselectedbyactualidentity, no grid/row/gapcuts. Staticobservedheldstances, no inventedmarch/cheer/attack.",
            "ordinary_actors": "WholeoriginalFolka9900at169,260=>264,406matches.848-.904, Yubel16700at206,317=>322,495matches.888-.898. FolkaactualNorthfirstpage,Westnext,Eastthird,Southfourth,EastagainthroughTimehascome,SouthforIcannotanswer/finalleave. Tiny168/259vs169/260codecfitvariationisnotinventedmovement. BeforeLet'shearyouransweractualYubelNorth30to322,465, source206,298norm.877-.894. Alloriginal58x58normalgait/timing/collisionretained; no customarmor/facechangeorunobservedFolkaexit.",
            "ambient": "Parentconfirmsnoexactnativepayload; known1401mistdifferentandnotused. Entireeight-stateactualquiettealmote/palewispfieldgeneratedONEcall. NativeRGBAfaintcommonalpha1dropsbyalpha>16, 59completeconnectedmotes/wispsallassignedtoeightwhole2Dconstellations, explicitgroups/count7,7,7,7,6,11,7,7/CCstatsandfoci in scene-8170705-ambient-whole-ownership.json. Faint4pixelattachedfeathersretainedbyestablishedexporter. Complete512x560frames/targetpivot256,280/129percentat-10,-19centersthesourcefield. alpha_scale.65visualsourceattenuation,96ticksperphase(~12.8sloop). Sixmoteseachstate/largerellipticalwispthansourcethinstreaks/driftphaseandbrightnessspatialregistrationexplicitlyapproximate, notclaimedexactshaderorperfectloop. No opaquecheckerboard/backgroundwash or1401stand-in, no row/column/grid/gapcut. Layer4aboveresidents/sourceactorsleavesnativewindowbrightnessnormal.",
            "music": "Actualunchanged400317Ruins.795at2015bank24.132/.810at2035bank44.132/.465at2060bank69.132crossstop;2075constantzeroRMS0rejectsasdegeneratecue. Native87beforeTimehascomepage8preservesquietlastthreeFolkapanels. PlannedCastle316/event106nevermatchandnotplayed. No workingbankreplacement/playback.",
            "termination": "Actualfinalcomplete2080.63holdsonSouthFolkawithsevenresidentsandNorthYubel, normalfade/op24/op67/op4/op92. No fabricatedon-screenwalkaway/child/battle/reward;sourceonlyannouncesdeparture. Blank24rowsmeetknown1385portraitfloor, actualgameplayproofpending."}}
    scene["status"] = "Native Cold Rejection authored with11recoveredcompletepanels, exactoriginalFolka/Yubelturnsandadvance, sevensource-specificresidentsandwholeeightphaseambientforestfield. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_star_crossed_parting(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170707")
    if len(scene["dialogue"]) != 24:
        raise ValueError("Twenty-four complete original parting panels required")
    scene["dialogue"][7]["text"] = "I only said that because...I couldn't beat her at anything!"
    scene["dialogue"][7]["provenance"]["ocr_correction"] = "Visible capital I after ellipsis, actual2131.5panel."
    for name, source_mission in [("cloud_shadow", "8170301"), ("family_resident", "8170601")]:
        scene["animation_assets"][name] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == source_mission)["animation_assets"][name])
    textures = [generated_asset(filename, "build/release/beta/r55/"+report, source) for filename, report, source in [
        ("8170601-complete-family-courtyard.png", "scene-8170601-family-generation.json", "rleruhFvrEE:1712.5,1742.375,2090.125-2163.25"),
        ("8170707-family-upper-extension.png", "scene-8170707-upper-generation.json", "rleruhFvrEE:2090.125"),
        ("8170707-family-west-extension.png", "scene-8170707-west-generation.json", "rleruhFvrEE:2099.75,2145,2163.25"),
        ("8170707-complete-cliff-clearing.png", "scene-8170707-cliff-generation.json", "rleruhFvrEE:2182.75,2207.375")]]
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [579, 518], "layer": 3},
              {"event_id": 200002, "npc_id": 100016700, "xy": [292, 518], "layer": 3},
              {"event_id": 200003, "npc_id": 100016800, "xy": [176, 517], "layer": 3},
              {"event_id": 200004, "npc_id": 100016600, "xy": [1464, 900], "layer": 3, "visible": False},
              {"event_id": 200005, "npc_id": 100009900, "xy": [1464, 287], "layer": 3, "visible": False},
              whole_loop_actor(scene, 200010, 30490, "family_resident", [662, 542], frame_indices=[4], shown=True, rows=4),
              whole_loop_actor(scene, 200011, 30491, "cloud_shadow", [80, -20], shown=True, scale=160, layer=4),
              whole_loop_actor(scene, 200012, 30492, "kihana_kneeling", [199, 544], scale=51, layer=3),
              whole_loop_actor(scene, 200013, 30493, "folka_south_cast", [1454, 236], scale=96, layer=3)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([607, 568])
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 2)
    for index in range(24):
        if index == 1:
            script.move(200001, 579, 950, 4)
            script.visible(200001, False)
            script.camera(320, 568, 2)
            script.face(200002, 0)
        elif index == 2:
            script.face(200003, 3, wait=False)
            script.face(200002, 2)
        elif index == 4:
            script.music("la310_dungeon_bog1.acb")
        elif index == 10:
            script.visible(200003, False)
            script.visible(200012, True)
        elif index == 11:
            script.music("la316_dungeon_snowfield1.acb")
        elif index == 12:
            script.move(200002, 234, 518, 2)
            script.face(200002, 2)
        elif index == 14:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            for ident in [200002, 200010, 200011, 200012]:
                script.visible(ident, False)
            script.camera(1520, 568)
            script.visible(200004, True)
            script.visible(200005, True)
            script.face(200004, 1, wait=False)
            script.face(200005, 1)
            script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.move(200004, 1464, 524, 4)
            script.face(200004, 1)
        elif index == 15:
            script.move(200004, 1464, 495, 2)
            script.face(200004, 1)
        elif index == 18:
            script.music("la106_event_bonds.acb")
            script.visible(200005, False)
            script.visible(200013, True)
        elif index == 22:
            script.move(200004, 1464, 465, 2)
            script.face(200004, 1)
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    objects = []
    for texture, rectangle, xy, name in zip(textures,
            [[0, 0, 697, 684], [0, 0, 697, 261], [0, 0, 287, 945], [0, 0, 640, 684]],
            [[287, 261], [287, 0], [0, 0], [1200, 0]],
            ["unchanged accepted family house courtyard", "complete upper house continuation", "complete west path and tree continuation", "complete misty cliff clearing"]):
        objects.append({"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": rectangle, "translation": xy, "scale_percent": 100, "layer": 0}]})
    native = {"format_version": 1033, "room_id": 16, "start_position": [16, 10, 9],
        "camera_origin": [0, 0], "camera_target": [607, 568], "dimensions": [32, 24],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(24) for x in range(32)],
        "common_resource_ids": ["5111001"], "objects": objects, "actors": actors,
        **script.finish(), "provenance": {
            "source": "rleruhFvrEE:2084.62-2247.75", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All24completeactualEnglishpanelsindividuallyvisuallychecked. ExistingEnglishmastersIchor16600/Kihana16800/Yubel16700/Folka9900normalopcode8. Page7visiblecapitalIcorrectedfromOCRlowercasel. No added pleading/attack/battle lines.",
            "family_geometry": "SourceSIFTto1712.5family:2090nativeY-261/X0with259inliers;2099..2163nativeX-287/Y-261with79..115inliers. Wholeaccepted697x684familyPNGunchangedat287,261, complete697x261uppercap287,0and287x945westcontinuation0,0. Initialcamera607,568thenactualWest287to320,568. Newupperroofjoin22pixelsright/windowshigh, westroofjoin5pixels/roots/pathseamdiffer explicitly. Nativeunion984x945, separatecliffareaX1200.32x24blankcanvasmeets1385floorwithoutmovingart.",
            "ichor_exit": "Original58x58Ichor2090source187,332South.857,2091.25source187,342.863and2091.5source187,379.854proveSOUTHexit, notWest. World579,518to579,950adaptedoffscreenendpoint, actualWestpanonlyafterexit. Sameclean-shavenredresidentwholeWestposefromfamilyvisitheldat662,542toactualsourcefoot~258,414/world691,646, manual±2sourcepixels; naturallyoffscreenrightafterpan, no fabricatedexit.",
            "kihana_yubel": "WholeoriginalKihana113,331West.809=>176,517, plainYubel187,332South.862=>292,518. BeforethirdpageKihanaEast/YubelWest, no mountedform. Beforepage10actualSouth/frontkneeling, sourcecoloredbounds130,357..166,398/132,357..165,398. FourcompletekneelingbodiesONEgeneration, whole2Downers3,1,2,4andtinyownparts, no proneactionreuse. Actualexportalphabounds8..120/25..151,51percentat199,544gives~57x64nativeandground620..621vsrecorded~620. Largerhead/ribbon/hands/phasefitlimits explicit. YubelactualWest58to234,518beforeNoMatterWhat, source150,332. BothholdthroughOhYubel.",
            "cliff": "Newcomplete640x684source-specificclearingat1200,0, wholeimagegenerationfromactual2182.75/2207.375. Brightercanopy/largerflowers/saturatedgrass/prominenttuftsdiffer. ActualblackcutafterOhYubel, originalIchorNorthentrancefrombelowto1464,524;North29beforecomeBack,North30beforewhyto1464,465. OriginalFolkaNorth169,184.829=>1464,287throughHowFoolish/Folkaquestion. No prematureSouthturn. ActualfrontcaststartsIAmSeriouspage18.",
            "casting": "AllfourcompleteSouth/frontFolkabodiesandright-sidewaterstaffstatesgeneratedONEcall, ONEwhole-fourstateheight/forearmcorrectionretainedwithbothnativehistories. MainCC1/2/4/5, third'swholeglints3/6/8/10andtinyownparts explicit. Sourcepivots257,646/800,646/1344,646/1889,646, actualexport8..150vertical.96percentat1454,236pinsbodyfeet~1515,378, source202,242=>1515.3,377.8. Nativebodyheight~83vsactual~84/staff~135vs~134. Rawstaff/body1.624vs1.57/thickcurl/largerdroplets/gesturephaseadaptationexplicit. No inventedprojectile/armortransform/battleopcode.",
            "lighting": "Familyactualovercastcloudreusesentireeightowned8170301states160percentat80,-20layer4, exactphase/spatialgeometryapproximate. Cliffactualsunbeamsuseverifiedoriginal85/type1102/map_effectsunbeamresource5111001Ver26, explicitscenecommonmount, original111/1102clearbeforefinish. No other commondependency/ambientopcode invented.",
            "music": "SilentPCMactualTower400304.715at2089/transition.425at2105;Bog400310.800at2120/.762at2130/.731at2155;Snowfield400316.810at2180;Bonds400106.717at2225/.487sameoffset2238.2110lowRMStransitionand2200transitionnomatcharekeptasevidence, notsilenceproof. NativecuechangesbeforePriestessquestion/Kihanabringbackoffer/frontcast, actualbankstartphaseunreconstructed. Planned307/323/305falsematchesexcluded. Workingbanksunchanged/no playback.",
            "termination": "FinalSouthcastandNorthIchorholdafterteachyoualesson, originalsunbeamcategorycleared, standardfade/op24/op67/op4/op92. No inventedattackprojectile/battle/reward."}}
    scene["status"] = "Native Star-Crossed Parting authored with24completepanels, southwarddeparture/westpan, actualkneelingandYubelapproach, cliffcut/Northadvancesandfrontwaterstaffcast. Compilation/playback pending."
    save_authored_scene(scene, native, textures)


def native_passage_of_time(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170801")
    if len(scene["dialogue"]) != 39:
        raise ValueError("Thirty-nine original Passage of Time panels required")
    scene["dialogue"][6]["text"] = "Even still...I was happy that I could spend time with you, no matter how short."
    scene["dialogue"][6]["provenance"]["ocr_correction"] = "Visible capitalIafterellipsis in actual2300.125panel."
    scene.setdefault("animation_assets", {})["folka_south_cast"] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "8170707")["animation_assets"]["folka_south_cast"])
    textures = [generated_asset(filename, "build/release/beta/r55/"+report, source) for filename, report, source in [
        ("8170801-complete-cliff-continuation.png", "scene-8170801-cliff-continuation-generation.json", "rleruhFvrEE:2182.75,2339,2549.875,2556.625,2654.625,2735"),
        ("8170707-complete-cliff-clearing.png", "scene-8170707-cliff-generation.json", "rleruhFvrEE:2182.75,2260.375-2442.75"),
        ("8170801-complete-aquapolis-courtyard.png", "scene-8170801-aquapolis-generation.json", "rleruhFvrEE:2474.125,2500.25")]]
    actors = [{"event_id": 200001, "npc_id": 100016600, "xy": [293, 524], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [293, 376], "layer": 3, "visible": False},
              {"event_id": 200003, "npc_id": 100016700, "xy": [235, 732], "layer": 3},
              {"event_id": 200004, "npc_id": 100016800, "xy": [349, 761], "layer": 3},
              {"event_id": 200005, "npc_id": 100016720, "xy": [235, 827], "layer": 3,
               "event_fields": [80, 80, 23, 52, 58, 58, 186],
               "npc_image_settings_hex": struct.pack(">hh7B", 320, 80, 0, 0, 0, 0, 3, 1, 0).hex()},
              {"event_id": 200006, "npc_id": 100017000, "xy": [1464, 465], "layer": 3, "visible": False},
              {"event_id": 200007, "npc_id": 100016900, "xy": [1464, -180], "layer": 3, "visible": False},
              whole_loop_actor(scene, 200010, 30500, "folka_south_cast", [283, 325], shown=True, scale=96, layer=3)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([349, 657])
    script.music("la307_dungeon_castle1.acb")
    script.face(200001, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    for index in range(39):
        if index == 1:
            script.visible(200010, False)
            script.visible(200002, True)
            script.face(200002, 1)
        elif index == 4:
            script.music("la323_dungeon_desertedcastle1.acb")
        elif index == 6:
            script.face(200002, 0)
        elif index == 7:
            script.move(200002, 293, 435, 2)
            script.face(200002, 0)
        elif index == 10:
            script.move(200002, 293, 346, 3)
            script.face(200002, 0)
        elif index == 12:
            script.camera(349, 1042, 3)
            script.visible(200002, False)
        elif index == 13:
            script.camera(349, 805, 3)
        elif index == 14:
            script.move(200001, 293, 406, 3)
            script.face(200001, 1)
        elif index == 16:
            script.move(200004, 349, 731, 2)
            script.face(200004, 1)
        elif index == 17:
            script.move(200003, 235, 702, 2)
            script.face(200003, 1)
        elif index == 20:
            script.face(200001, 0)
        elif index == 23:
            script.move(200003, 235, 643, 2, wait=False)
        elif index == 24:
            script.add(1)
            script.face(200003, 1, wait=False)
            script.face(200001, 1)
        elif index == 26:
            script.face(200001, 0)
        elif index == 27:
            script.music("la305_dungeon_grass1.acb")
        elif index == 28:
            script.move(200004, 349, 701, 2)
            script.face(200004, 1)
        elif index == 30:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            for ident in [200001, 200003, 200004, 200005]:
                script.visible(ident, False)
            script.camera(1520, 568)
            script.music("la201_town_village.acb")
            script.visible(200006, True)
            script.face(200006, 0)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 31:
            script.visible(200007, True)
            script.move(200007, 1464, 347, 4, wait=False)
            script.pause(40)
            script.face(200006, 1)
            script.add(1)
            script.face(200007, 0)
        elif index == 34:
            script.move(200006, 1464, 435, 2)
            script.face(200006, 1)
        elif index == 36:
            script.move(200006, 1464, 673, 4, wait=False)
            script.camera(1520, 746, 3)
            script.add(1)
            script.face(200006, 0)
        elif index == 37:
            script.face(200006, 1)
        elif index == 38:
            script.move(200006, 1464, 1000, 4, wait=False)
            script.move(200007, 1464, 406, 2, wait=False)
            script.camera(1520, 568, 3)
            script.add(1)
            script.visible(200006, False)
            script.face(200007, 0)
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    objects = []
    for texture, rectangle, xy, layer, name in zip(textures,
            [[0, 0, 899, 1218], [0, 0, 640, 684], [0, 0, 640, 862]],
            [[0, 0], [29, 89], [1200, 0]], [0, 1, 0],
            ["complete physical cliff and branching lower path", "unchanged accepted original-view cliff painting", "complete golden Aquapolis courtyard and blue-roof buildings"]):
        objects.append({"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": rectangle, "translation": xy, "scale_percent": 100, "layer": layer}]})
    native = {"format_version": 1033, "room_id": 17, "start_position": [17, 6, 11],
        "camera_origin": [0, 0], "camera_target": [349, 657], "dimensions": [32, 30],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(32)],
        "common_resource_ids": ["5111001"], "objects": objects, "actors": actors, **script.finish(),
        "provenance": {
            "source": "rleruhFvrEE:2258-2515.88", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All39completeEnglishpanelsindividuallyvisuallyreviewed. OrdinaryEnglishmastersFolka9900/Ichor16600/Yubel16700/Kihana16800/Luluna17000/Father16900preserved. FirstcityGirl/ManrevealusesexactlocalBlue-HairedGirl/Blue-HairedMantellers, notprematurename. Page6visiblecapitalIcorrectedfromOCRl. Amulet/daughteronlydialogueatcliff, no visibleprop/childspriteinvented.",
            "cliff_geometry": "923..1006staticinliersprovefixedoriginalviewthroughfarewell. ActualcameraSouth385forKihanaWhereisFolka, thenNorth237tobaselineSouth148with431..543inliers. Newwhole899x1218unioncoversfuturecliffcameraextentsworldX-29..870/Y-89..1129, known640x684acceptedPNGunchangedaboveit29,89. Sourceorigin29,89:camera349,657→349,1042→349,805. Max1042+692.5=1734.5requires30blank58rows1740. Allsourceart/actorspositionskeepmeasuredorigin, no phoneproofclaimed. Wholemapgeneration/correctionhistoriesandremainingedge/path/rockdifferencesexplicitinreport.",
            "farewell": "SourceIchor169,279North.869=>world264,435/projected293,524, independentpostbattleinitialpositionnotcopiedfromprior465. ReusedwholeownedSouthcastfirstlineat283,32596percentpreservessamebodyground. BeforesecondFolkaoriginalNorth169,184.832=>293,376, SouthbeforeEvenStill, South59beforeGiveThisactual169,222.806, North89beforeGoodbyeactual169,165.799thenSouth. ThroughoffscreenYubelvoiceFolkastillSouth. DuringactualSouth385panFolkaleavesupperview; hiddenwhileoffscreenbeforereturncamera, no unobservedteleport/projectile/originalexitrouteinvented. Source2330..2344completecontactretained.",
            "companions": "OriginalplainYubel16700andKihana16800alreadybelowcamera, revealedbySouthpan, source2339North132,165.877/205,184.838maps235,732/349,761. SeparateBAREchocobo16720, notmountedYubel, exactoriginal80pxwholePNGUV320,80source132,226.878/RGB23.42=>235,827. LaterfullframefitclipsagainstUIand.50falsebackgroundexplicitlyrejected. HeldverifiedNorthframeusesreader-provenpixelUVand80,80,23,52,58,58,186fields, no guessedfive-columnmetadata/idlephaseorstand-inart. IchorNorth118to293,406beforehuman, KihanaNorth30to731beforeapology,YubelNorth30to702beforeourfault. IchorSouthbeforeNotYourFault, YubelNorth59concurrentIchorpage23thencompletebefore24, IchorNorthforchild/Southforaccept, KihanaNorth30to701beforepromise. No dialogue-onlychildspriteorunseenexit.",
            "city": "ActualtimejumpafterThankYou, newcomplete640x862Aquadgoldensandstonegateway/twoframedpavementsquares/topiariesandBLUECURVEDBUILDINGROOFS, notwaterpools. SourceSIFT31reference:30..35fixed408..2641inliers,36..37South178252..309inliers,38return0with548inliers. Wholegenerationplusonewholeposition/sail-signcorrectionretained;actualpavingtop389vs392/bottom588vs602, rooftops559..560vs585andarchitecturalredrawremainexplicit. No fakewateranimation/fountain. Localcityorigin1200,0camera1520,568→746→568.",
            "city_actors": "Lulunaoriginal169,298South.822=>1464,465thenNwithfatherarrival. Actual2470..2473contactshowsfatherentersSOUTHfromNORTHgatecenter, native1464,-180outsideendpointadapted→1464,347atpage31. FatherS.852-.860, LulunaN.874-.883. GirlNorth30beforeReally, thenSouth238to673beforelecture, cameraSouth178;Northreply, actualSouthdepartureafterreplywhilefatherSouth59to406andcameraNorth178. Girlhiddenwhenoutofview, finalfatherSouthalone. Allnormal58pxnativegait/collisionretained, no fabricatedextraelder/housevisit.",
            "music_light": "SilentPCMafterboundedoriginalworkingcuepoolidentifies400307Castle.802at2265bank43.683,400323DesertedCastle.768at2295/.761at2320/.694at2345/.743at2395;400305Grass.802at2440,400201Village.604at2470/.334cross-loop2500. NativeCastleinitial, DesertedCastlebeforeIRealize, GrassbeforeOfCourse, Villagecitycut. Planned201alonewasprefetch/notactualfirstcue. Original85sunbeam/type1102common5111001Ver26usedthroughsource-litsettings/111clearfinal, no guessedambientopcode/bankreplacement/playback.",
            "termination": "ActualfinalfatherSouthaloneafterLulunaleaves, normalfade/op24/op67/op4/op92. No insertedwedding/childactor/amuletgraphic/reward/battle."}}
    scene["status"] = "Native Passage of Time authored with39completepanels, originalfarewell/sourcecompanions/chocobo, measured385/148cliffcameraandlaterAquapolistimejump/fatherarrival/daughterdeparture. Compilation/playback pending."
    save_authored_scene(scene, native, textures)


def native_protector_of_aquapolis(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8170807")
    if len(scene["dialogue"]) != 31:
        raise ValueError("Thirty-one original final Priestess panels required")
    scene["dialogue"][10]["text"] = "Something you lost? Hee hee...I lost something here before, too."
    scene["dialogue"][10]["provenance"]["ocr_correction"] = "Actual2614.25panelshowscapitalIafterellipsis, notOCRlowercasel."
    textures = [generated_asset(filename, "build/release/beta/r55/"+report, source) for filename, report, source in [
        ("8170801-complete-cliff-continuation.png", "scene-8170801-cliff-continuation-generation.json", "rleruhFvrEE:2182.75,2549.875,2556.625,2654.625,2735"),
        ("8170707-complete-cliff-clearing.png", "scene-8170707-cliff-generation.json", "rleruhFvrEE:2182.75,2569.625-2740.5")]]
    actors = [{"event_id": 200001, "npc_id": 100017000, "xy": [523, 465], "layer": 3},
              {"event_id": 200002, "npc_id": 100009900, "xy": [264, 377], "layer": 3},
              {"event_id": 200003, "npc_id": 100016900, "xy": [206, 1300], "layer": 3, "visible": False}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([579, 598])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    for index in range(31):
        if index == 1:
            script.move(200001, 523, 940, 4, wait=False)
            script.camera(579, 1102, 3)
            script.add(1)
            script.face(200001, 3)
        elif index == 2:
            script.move(200001, 292, 940, 4, wait=False)
            script.camera(320, 1102, 3)
            script.add(1)
            script.face(200001, 0)
            script.pause(20)
            script.move(200001, 292, 584, 4, wait=False)
            script.camera(320, 598, 3)
            script.add(1)
            script.face(200001, 1)
        elif index == 3:
            script.music("la106_event_bonds.acb")
            script.move(200001, 264, 525, 2, vertical_first=True)
            script.face(200001, 1, wait=False)
            script.face(200002, 0)
        elif index == 14:
            script.face(200001, 0)
            script.add(70, script.actor(200002)+struct.pack(">4i", 1, 80, 0, 0))
        elif index == 16:
            script.music("la305_dungeon_grass1.acb")
            script.visible(200003, True)
            script.move(200003, 206, 791, 4, wait=False)
            script.move(200001, 264, 791, 4, wait=False)
            script.camera(320, 1072, 3)
            script.add(1)
            script.face(200003, 3, wait=False)
            script.face(200001, 2)
            script.visible(200002, False)
        elif index == 22:
            script.face(200003, 1, wait=False)
            script.face(200001, 1)
            script.camera(320, 805, 3)
        elif index == 23:
            script.move(200001, 264, 673, 3)
            script.face(200001, 3)
        elif index == 24:
            script.move(200003, 206, 673, 3)
            script.face(200003, 1, wait=False)
            script.face(200001, 2)
        elif index == 26:
            script.face(200003, 3)
        elif index == 29:
            script.move(200001, 264, 1250, 4)
            script.visible(200001, False)
            script.move(200003, 264, 673, 2)
            script.move(200003, 264, 495, 3, wait=False)
            script.camera(320, 568, 3)
            script.add(1)
            script.face(200003, 1)
        script.say(index)
    script.pause(30)
    script.add(111, struct.pack(">i", 1102))
    objects = []
    for texture, rectangle, xy, layer, name in zip(textures,
            [[0, 0, 899, 1218], [0, 0, 640, 684]], [[0, 0], [29, 89]], [0, 1],
            ["complete same-cliff north/east/south forest-path union", "unchanged accepted original-view cliff painting"]):
        objects.append({"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": rectangle, "translation": xy, "scale_percent": 100, "layer": layer}]})
    native = {"format_version": 1033, "room_id": 18, "start_position": [18, 10, 10],
        "camera_origin": [0, 0], "camera_target": [579, 598], "dimensions": [16, 31],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(31) for x in range(16)],
        "common_resource_ids": ["5111001"], "objects": objects, "actors": actors, **script.finish(),
        "provenance": {
            "source": "rleruhFvrEE:2542-2745.25", "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "dialogue": "All31completeactualEnglishpanelsindividuallyreviewed. ExactLuluna17000/Father16900Englishmasters, mother9900graphicretainsactualBlue-HairedWomanlocaltellerthroughentireconversation. No inventedname/reveal. FatherOCRLulunaisFatherpage29correctedtovisibleLuluna'sFather. Page10visiblecapitalIcorrectedfromOCRlusingactual2614.25panel. Amuletisdialogueonly, no visiblepropinvented.",
            "setting": "DespiteProtectorofAquapolistitle, actualentiresceneisforestcliff, nocourtyard. Identicalaccepted640x684cliffPNGat29,89unchanged, complete899x1218source-specificcontinuationunderitcoversnorth/east/southsourceviews. SourceunionworldX-29..870/Y-89..1129, upperoriginalarea+easttreeandlowerbranchingpath, allwholeimagegeneration/correctionhistory/edgeandrockdifferencesinreport. No artworkgrid/row/column/gapcuts.",
            "camera_proof": "scene-8170807-static-camera-source.jsonrecordsoriginalreference2182.75offsets:opening230,-59/281inliers,conversation-29,-59/406..579, fatherlower-29,415/93..132, return-29,148/353..464, last-29,-89/502..535. Direct2556referencefalsefit-2,-473/50inliersREJECTEDasrepeatedground. Independentlowerreference2654.625→2556has283inliers/translation258.31,29.69,2339→2556242inliers/229.73,59.16,2654→2339529inliers/28.75,-29.60; coherentactual2556offset230,445. Chainedproofretainedscene-8170807-camera-chain-source.json. Origin29,89givescamera579,598→579,1102→320,1102→320,598→320,1072→320,805→320,568. Max1102+692.5=1794.5requires31blank58rows1798, width899fits16cells928. No generatedartusedasgeometryoracle.",
            "girl_search": "OriginalLuluna169,279North.795opening=>523,465. South475withactualSouth504camerauntil169,260East.854=>523,940. Source2558..2568contactprovesWestwalkacrosslowerpath/frontpause, thenNorthwalkwhilecameraWest259/North504. NativeWest231thenNorth356to292,584matches187,355North.899beforeHuh. BeforeWowNorth59/West28to264,525matches169,317North.877-.880. No generatedsearchspriteorjump, ordinarysourcegait retained.",
            "mother": "OriginalFolka9900whole58pxNorth169,222.828=>264,377, turnsSouthbeforeWowandstaysSouth. Severalgesturephasesyield.65ratherthan.82butsameXY/row, no inventedposeopcode. FatheractualoffscreenLulunacallhasnativeREDexclamation1aboveFOLKA, source2635fullpanelverified. Exactknown70actor200002/icon1/80,0,0globalpath, no commondependencyclaimedforicon. LulunaturnsSouthatcall; Fatherstilloffscreen. MotherhiddenonlyaftercameraSouth474takesheroutofsourceview, laterlookfindsemptyledge; no visibleteleport/smoke/unobservedexitrouteinvented.",
            "family": "Beforepage16originalfatherentersNorthfrombelowat206,1300adaptedhiddenendpointto206,791whilegirlSouth266to264,791andcameraSouth474to1072. Actualsource132,184East.807-.905/169,184West.850-.857, normalmaster16900/17000. No fakespritefromabsentfather. BeforeThere'sWomanbothNorth/cameraNorth267to805, daughterNorth118to673andEastatGone, fatherNorth118to673. Actualpage24father132,279North.919, thenEastbeforeNoItsNothing. GirlWest. BeforelastfatherlinegirlactualSouthdeparture/outofview, fatherEast58thenNorth178withcameraNorth237, actualsource2731Eastthen2733North, last169,317North.904-.906=>264,495. No inventedjointSouthending ormotherreturn.",
            "lighting_music": "Actualdiagonalsunbeamactionusesoriginal85/type1102/map_effectsunbeamcommon5111001Ver26mount, clear111/1102final. OriginalNPCcolorsnormal, no inventednightwash. SilentPCMactualForest400302.628at2550, Bonds400106.695at2575/.718at2605, Grass400305.834at2645/.770at2680/.837at2735. NativeForestinitial/BondsbeforeWow/Grassfatherpan. Source2710cross-loop.300doesnotprovenewcue. Workingbanksunchanged/no playback.",
            "termination": "FatherNorthaloneonemptyclifflookoutforactuallasttwolines, standardfade/op24/op67/op4/op92. No daughterreturn/visibleFolkareappearance/reward/battle."}}
    scene["status"] = "Native Protector of Aquapolis authored with31completepanels, originalLuluna/Father/Folka, completecliffunion, actualsearch/pans/fathercall/exclamation/motherabsenceandfatheraloneending. Compilation/playback pending."
    save_authored_scene(scene, native, textures)


def extract_blacksmith_title():
    """Export exact source lettering by complete gold-glyph2D ownership."""
    import cv2
    import numpy as np
    from PIL import Image
    import recreate_story_scenes as r
    pixels = r.frame(r.recording("hoGuJY9k3Xg"), 112.5)
    gold = ((pixels[:, :, 0] > 140) & (pixels[:, :, 1] > 85)
            & (pixels[:, :, 2] < pixels[:, :, 0]*.65)
            & (pixels[:, :, 1] > pixels[:, :, 0]*.4))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(gold.astype(np.uint8))
    owners = list(range(41, 71))
    mask = cv2.dilate(np.isin(labels, owners).astype(np.uint8), np.ones((3, 3), np.uint8))
    yy, xx = np.nonzero(mask)
    bounds = [int(xx.min())-4, int(yy.min())-4, int(xx.max())+5, int(yy.max())+5]
    rgba = np.dstack([pixels, mask*255])
    x0, y0, x1, y1 = bounds
    whole = Image.fromarray(rgba[y0:y1, x0:x1])
    whole = whole.resize((round(whole.width*640/410), round(whole.height*640/410)), Image.Resampling.LANCZOS)
    path = ROOT/"data/events/art/8230101-event-title.png"
    whole.save(path)
    report = {"source": "hoGuJY9k3Xg:112.5", "method": "Established exact complete gold glyph2Downership,30explicitconnectedletter/highlightparts41..70. Native121providesactualgoldline/darkbanner, sourceornamentcomponents71..73excluded.3x3edgeexpansionandwholeownedboundswith4pxpadding, thennative640/410normalization. No grid/row/gappartition/generatedlettering.",
        "component_ids": owners, "component_stats": {str(i): stats[i].tolist() for i in owners},
        "source_bounds": bounds, "native_size": list(whole.size), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (ROOT/"build/release/beta/r55/scene-8230101-title-source.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")


def smithy_customer_actor(scene, ident, atlas, xy, *, shown=True, walking=False):
    import recreate_story_scenes as r
    if not walking:
        return owned_direction_actor(scene, ident, atlas, "customer", [0, 4, 8, 12], xy, shown=shown, scale=92)
    asset = scene["animation_assets"]["customer"]
    directions = [list(range(i, i+4)) for i in [0, 4, 8, 12]]
    packed = r.generated_animation_strip(asset, direction_frame_indices=directions)
    actor = graphic(ident, atlas, f"scene_{scene['mission_id']}_customer_walk.png",
        {"generated_strip": {"animation": "customer", "direction_frame_indices": directions}},
        hashlib.sha256(packed).hexdigest(), xy, asset["frame_size"], visible=shown,
        animation=[1, 4, asset["frame_ticks"]])
    actor["image"]["event_fields"][-1] = 92
    return actor


def smithy_native(scene, room, rows, camera, actors, script, details, title=None):
    bg = generated_asset("8230101-complete-smithy.png",
        "build/release/beta/r55/scene-8230101-smithy-generation.json", "hoGuJY9k3Xg:12.625,26.625,183.55")
    actors.append(whole_loop_actor(scene, 200090, 30509, "furnace_fire", [666, 164], shown=True, scale=84, layer=1))
    native = {"format_version": 1033, "room_id": room, "start_position": [room, round(camera[0]/58), round(camera[1]/58)],
        "camera_origin": [0, 0], "camera_target": camera, "dimensions": [17, rows],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(rows) for x in range(17)],
        "objects": [{"name": "entire original native smithy generation with all exterior margins retained", "texture": bg["sha256"], "provenance": bg["provenance"],
            "parts": [{"rectangle": [0, 0, 862, 1115], "translation": [92, 12], "scale_percent": 100, "layer": 0}]}],
        "actors": actors, **script.finish(), "provenance": {
            "canvas_baseline": GENERATED_CANVAS_BASELINE,
            "smithy": "One targeted Data dump --hidden --no-ignore lookupfoundno298231/823map. Firstnativewhole1149x1369generationselectedaftertwoinferioreditoutputs, all3raws/historiesretained. ENTIREfirstPNGnormalized862x1115andplaced92,12, allblackexteriormarginsretained, ZEROcrop/clipping/blackpointchange. OldfirstcroppednormalizationREJECTED. Knownlogicalroomorigin174,417keepsrecordedactors/camerasunchanged, foregroundwholeobjectright954fits17blank58columns986. Recordedblackvoidoutsideirregularroomisactualsource, notstand-infloor. Anvilfront9pxlow, counter27pxwiderleft/55right, portalupper15pxhigh/left21pxright, furnace20pxright/narrow31px/sackcount2-3remainexplicitgeneratedlimits. Sourceprovenance/generationreportcontainsaccepted_selection, no claimoforiginalarchivepixels.",
            "fire": "Entireeightstatewhitehot/yellow/orangefurnaceactiongeneratedONEcall, wholeCCowners3,1,2,4,5,6,8,7. Existingstretchnormalizationfitscompleteownedfiretoactualnarrowgeneratedopening, no rawedit/cut. Actualexportbounds9..119/Y9..83at84percent/native666,164matchesportal674..768/Y171..234, flamewidth~92nativeversusrecorded~125dueexplicitgeneratedfurnacenarrowness. Layer1abovebase0belowactors3. Brightness/phase/tongues/loopapproximate, no falseoriginaleffectpayload.",
            **details}}
    if title is not None:
        native["title_asset"] = title
    scene["status"] = "Individually authored native Blacksmith scene, complete original dialogue and source-specific room/actions. Compilation/playback pending."
    save_authored_scene(scene, native, [bg])


def native_usual_request(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8230101")
    if len(scene["dialogue"]) != 18:
        raise ValueError("Eighteen actual Usual Request panels required")
    actors = [{"event_id": 200001, "npc_id": 100010000, "xy": [236, 200], "layer": 3,
               "event_fields": [116, 116, 23, 52, 58, 58, 186]},
              smithy_customer_actor(scene, 200002, 30501, [450, 789], shown=False),
              smithy_customer_actor(scene, 200003, 30502, [450, 1100], walking=True),
              whole_loop_actor(scene, 200091, 30508, "exit_portal", [376, 841], scale=94, layer=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([494, 1104])
    script.add(87)
    script.face(200001, 0, wait=False)
    script.move(200003, 450, 789, 3)
    script.visible(200003, False)
    script.visible(200002, True)
    script.face(200002, 1)
    for index in range(18):
        if index == 1:
            script.face(200002, 3)
        elif index == 2:
            script.face(200002, 1)
        elif index == 3:
            script.camera(494, 985, 2, wait=False)
            script.move(200001, 236, 444, 4)
            script.music("la212_la2_a004_town_O.acb")
            script.move(200001, 379, 444, 4)
            script.move(200001, 379, 473, 3)
            script.face(200001, 0)
        elif index == 9:
            script.move(200001, -80, 473, 4)
            script.visible(200001, False)
        elif index == 10:
            script.face(200002, 2)
        elif index == 11:
            script.move(200001, -80, 740, 4)
            script.visible(200001, True)
            script.move(200001, 294, 740, 4)
            script.face(200001, 0)
        elif index == 12:
            script.face(200001, 3)
        script.say(index)
    script.window(False, force=True)
    script.move(200001, 379, 740, 4, wait=False)
    script.move(200002, 450, 759, 2)
    script.face(200002, 0)
    script.add(1)
    script.visible(200091, True)
    script.move(200001, 379, 990, 4)
    script.visible(200001, False)
    script.pause(20)
    title = {"path": "data/events/art/8230101-event-title.png", "name": "event_title_823.png",
        "sha256": hashlib.sha256((ROOT/"data/events/art/8230101-event-title.png").read_bytes()).hexdigest(),
        "provenance": {"source": "hoGuJY9k3Xg:112.5", "method": "Complete exact goldtitleglyph2Downership, native121goldornamentanddarkstrip, no generatedlettering.", "report": "build/release/beta/r55/scene-8230101-title-source.json"}}
    script.add(121, r.native_string("event_title_823.png")+struct.pack(">i", 180), wait=True)
    smithy_native(scene, 0, 31, [494, 1104], actors, script, {
        "source": "hoGuJY9k3Xg:1.75-115.75",
        "dialogue": "All18completeoriginalEnglishpanelsindividuallyreviewed. IgnacioexistingEnglish100010000master, exactAspiringSoldierlocalnativeTeller, no guessedglobalcustomerNPC. Welcomeoffscreenfirst, thenWaahreactionandquestionbeforeactualIgnacioreveal. Standardopcode8.",
        "camera": "Static179/178/212inliersproveopeningSouth119versus26.625reference, later240..1359inliersfixed. Worldorigin174,417projectsinitialcamera494,1104thenNorth119to494,985. Original116x116Ignacioactual21source40,10South.841and22source109,17East.812/23source131,36South.856proveNorthwestarrival/down/East/Southroute. Counterreference21..23SIFT238/1107/1142inliersgivesY0. Native236,200adaptedunseenstart→236,444→379,444→379,473. No fakejump/revealteleport.31blankrows1798cover1104+692.5.",
        "ignacio": "Originalfull464x464NPCPNGand116frame/native1.86preserved, collision23,52,58,58unchanged. Behindcounter131,36.864projects379,473. ActualWestoffscreenexitbeforeAllright/p10, belowcounterreentry77,207South.800thenEast.746-.752projects294,740. OffscreenWestendpoint-80andhiddenSouthjoinareexplicitunseenpathadaptation, visibleEastentryandfinalstandingpositionssource-matched. No walkingthroughcounterorfalseabsent.49templateposition.",
        "customer": "Onewhole16stateS/N/W/Esourcecustomerwalkgeneration, completeCCowners1,2,4,3/5..16, no originalgridcells. Native96x128completeframes, footpivot48,116,92percentat450,789putscoloredbodyheight~89native/feet494,898matchingactualsourcebody~56..58pixelsandfeet205,307±2sourcepixels. Youngerhead/goldenolivepants/repeatedstridephasesexplicit, exactoriginalgaitnotclaimed. Northentrancefrom1100adaptedoutsidefield, EastWaahthenNorth/WesttowardIgnacio. No armor/weaponinvented.",
        "exit": "Actual104source102,207East.711/104.25x122East.714then104.5source131,216South.679provesEast85thenSouthdeparturethroughportal. CustomeractuallyNorth30andSouthturnbeforeexit. NativeEastto379,740/South990thenhidebeyondportal, endpointadapted. Source104.5RGBcompositeagainst108backgroundfitsactoralpha.896aboveportalversus.488insideportal, supportslocalizedforegroundocclusion. EntirebluegrayforegroundportalONEgeneration/wholeCC1/alpha16normalized280x212,94percentat376,841layer4,alpha_scale.7. Modelupper/middleopacityandoutlinecolorremainapproximate, no unprovedactorfadeopcode/global14substitute. Portalonlyenabledaftercustomerstepsaboveit.",
        "title_music": "ActualBlacksmithoftheFlamegoldtitleafterexit112.5, exact30glyph/highlight2Dcomponents41..70with3x3edgeownership/wholebounds. Native121suppliesgoldline/darkbanner,180ticksstandard, no generatedtext/crop/gridpartition. Initial20PCMwindowcrosseslatecuestartandnomatches>.123, real212O.809at60bank37.425/.471at100loop11.572. Start212duringIgnacioreveal, initial87quiet, originalbankunchanged/no playback.",
        "termination": "SourcecustomerSouthaloneafterIgnacioexitandnativeeventtitle, normalfade/op24/op67/op4/op92. No miningscene/monster/rewardadded."}, title=title)


def native_desired_weapon(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8230106")
    if len(scene["dialogue"]) != 6:
        raise ValueError("Six actual forge panels required")
    scene["animation_assets"]["furnace_fire"] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "8230101")["animation_assets"]["furnace_fire"])
    actors = [{"event_id": 200001, "npc_id": 100010000, "xy": [493, 325], "layer": 3, "visible": False,
               "event_fields": [116, 116, 23, 52, 58, 58, 186]},
              whole_loop_actor(scene, 200010, 30510, "forging", [543, 340], shown=True, scale=91),
              whole_loop_actor(scene, 200011, 30511, "sword_presentation", [524, 300], scale=95),
              whole_loop_actor(scene, 200012, 30512, "forging_glint", [241, 261], scale=125, layer=4),
              whole_loop_actor(scene, 200013, 30513, "forging_glint", [255, 241], scale=125, layer=4)]
    actors[3]["image"]["name"] = "scene_8230106_strike_glint.png"
    actors[4]["image"]["name"] = "scene_8230106_presentation_glint.png"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320, 568])
    script.music("la212_la2_a004_town_O.acb")
    script.camera(552, 568, 1)
    script.pause(30)
    script.visible(200012, True)
    script.pause(48)
    script.visible(200012, False)
    script.pause(30)
    script.say(0)
    script.visible(200010, False)
    script.visible(200011, True)
    script.say(1)
    script.window(False, force=True)
    script.visible(200013, True)
    script.pause(48)
    script.visible(200013, False)
    script.visible(200011, False)
    script.visible(200001, True)
    script.face(200001, 2)
    for index in range(2, 6):
        if index == 4:
            script.face(200001, 0)
        script.say(index)
    script.pause(30)
    smithy_native(scene, 1, 24, [320, 568], actors, script, {
        "source": "hoGuJY9k3Xg:179.125-216",
        "dialogue": "All6actualEnglishforgepanelsindividuallyreviewed, existingEnglishIgnacio100010000/standard8. SourceAllRightprecedesIt'sFinished, actualfirststrikeglintoccursbeforeAllRight, secondglintonraisedweaponafterIt'sFinished. No inventedforgingdialogue.",
        "camera": "Sourceforge183.55tocounter26.625has26..36staticinliersX58/Y-417, exactsharedstonebench/counteridentityvisuallyconfirmed. Opening179.5..183.0to183.55has63/240/295/366/528/651/779/977inliersandX-227/-204/-174/-145/-116/-86/-57/-27,Y0. Wholemaporigin174,417givesactualopeningcamera320,568thenEast232to552,568. Nativecamera1usesrecorded~58nativepixel/snormalpan, actualruntimepacependingfinalQA. No inferredNorthpanfromthumbnailframing.24rows1392meetknownportraitfloor.",
        "forging": "Original116pxIgordinarysheetlacksactualhammer/verticalbladeaction. AllfourcompleteWestbody/hammer/bladeensemblesgeneratedONEcall, explicitwholeCCgroups2+ownparts/1+parts/11+parts/3+parts. Native128x192pivot64,180,91percentat543,340gives~151nativebodyheightandbodyground~505matchingoriginalWestcolored17..98at1.86/native493,325. Helmflame/armor/hammerhandswitch/impactfootshiftremainexplicit, actualbodygroundsource-fittedratherthannominalcanvas. SourceoriginalordinaryWest.861at197.75/.860at203.5restoredafterpresentation, South.875beforetestingandholdthrough215.5. No unobservedshopdeparture.",
        "presentation": "OnecompletefourSouthbody+upraisedswordgenerationandonewholefourstateblack/redchestarmor/bladeheightcorrection, allrawshistoriesretained. CorrectedwholeCC2/3/1/4, native160x224pivot80,212at95percent/524,300matchesoriginalSouthbodyheight~147andcoloredfeet~502. BladeextendsdiagonalUPRIGHTfromviewer'sLEFTraisedhand, otherarmdown. Actualtipcorrection~80right/40upversusrequested55/64, bladeheight/armorhorns/pixelstylelimitsremainexplicit. Sameactualactionreusableinnextsource-scene, no newNPCmaster.",
        "two_glints": "Dense179.5..198sourcecontactshowsactualfirstwhitegoldstrikeflash184.5andseparateraisedweaponflash192.0, notonlyonegenericfinishflash. Entire8statewhitehotcore/thinhorizontalpalegoldbeamactiongeneratedONEcall. Wholealpha16owners1/2/3/4+tiny5..8/9/10/11/12, sourcecorepivotsexplicit. Existingstretchnormalization512x144fitsactualwidebeam/smallcoreaspect, event125percentat241,261and255,241centers561,351/575,331source211,225/220,212plusforgeX58/origin174.8*6=48ticksperactualshortburstthenhide, no repeatingfireworks/nativepayloadguess. Beam/core/lastglintshapeandbrightnessphaseapproximate, originalPNGunchanged/no row/gapcut.",
        "music": "Silentoriginal400212O.778at184bank4.888/.856at205bank25.888, consistentactualscene179.112cue. Native212initial, workingbytespreserved/no playback. No unprovedSEfilenameinvented.",
        "termination": "Actual214.5/215/215.5ordinarySouthIgholdsnexttobenchthroughfade, no fabricatedexit/testbattle/reward. Standard24/67/4/92."})


def native_blacksmith_pride(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8230108")
    if len(scene["dialogue"]) != 23:
        raise ValueError("Twenty-three actual customer return panels required")
    for name, mission in [("customer", "8230101"), ("furnace_fire", "8230101"), ("sword_presentation", "8230106")]:
        scene.setdefault("animation_assets", {})[name] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == mission)["animation_assets"][name])
    actors = [{"event_id": 200001, "npc_id": 100010000, "xy": [294, 624], "layer": 3, "visible": False,
               "event_fields": [116, 116, 23, 52, 58, 58, 186]},
              smithy_customer_actor(scene, 200002, 30521, [450, 789]),
              whole_loop_actor(scene, 200010, 30522, "sword_presentation", [326, 600], shown=True, scale=95)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([494, 1104])
    script.music("la212_la2_a004_town_O.acb")
    script.face(200002, 1)
    for index in range(23):
        if index == 1:
            script.visible(200010, False)
            script.visible(200001, True)
            script.move(200001, 294, 711, 3)
            script.face(200001, 3, wait=False)
            script.face(200002, 2)
        elif index == 3:
            script.face(200001, 2)
        elif index == 5:
            script.face(200001, 3)
        elif index == 8:
            script.face(200001, 0)
        elif index == 9:
            script.face(200001, 3)
        elif index == 11:
            script.add(87)
        elif index == 14:
            script.move(200001, 322, 711, 2)
            script.face(200001, 3)
        elif index == 16:
            script.music("la315_dungeon_mountains1.acb")
        elif index == 17:
            script.move(200001, 350, 711, 2)
            script.face(200001, 3)
        elif index == 19:
            script.move(200001, 317, 711, 2, wait=False)
            script.move(200002, 493, 789, 3)
            script.add(1)
            script.face(200001, 3, wait=False)
            script.face(200002, 0)
        elif index == 20:
            script.face(200002, 2)
        script.say(index)
    script.pause(30)
    smithy_native(scene, 2, 31, [494, 1104], actors, script, {
        "source": "hoGuJY9k3Xg:250-387.75",
        "dialogue": "All23completeactualEnglishpanelsindividuallyreviewed. ExistingEnglishIgnacio100010000andactualAspiringSoldierlocalnativeTellerthroughend, standard8. No inventedweaponstats/monstercombat/handoverdialogue.",
        "camera": "Static159..198inliersprovefixedSouth119counterviewrelative26.625, native494,1104withsame174,417origin. Sourcefirstraisedbladebodyground~800beforeordinarySouth87to711event/top-left77,112.818-.854. No counterpanorfalse.63ordinarytemplatepositionforraisedweapon.31rows1798meet1104+692.5.",
        "presentation": "ExactsameactualSouthupraisedfinishedswordactionas0106, reusesentirecorrectedfourstatewholebodyloop,95percentat326,600pinsbodyground~802andcenter402matchingactual259.625coloredbootsandIgcenter146source. Firstgreetinghasraisedblade; thenoriginal116wholeNPCrestoredat294,624/South87to711beforecustomerreply. No exportedoriginalcellorinventedpropstat.",
        "turns_steps": "OriginalWestforGaveItTry/PurpleOnes, EastforOhRight, ordinarySouthloopforWahaha thenEastagain. Source308low.623phasefitisheldordinarySouthrowvariability, no guessedposeopcode/specialmaster. BeforeListenUpEast28to322,711, beforeDontHaveTimeEast28to350,711(source95/113versus77). SourceGahfull365.75customerSouthfoot~231,230vsprior~203,230, East43nativejolt; Ig110midrecoilthen92at370, West33to317,711. Movesrepresentactualjolt/retreat, sourcederivedpixelrounding/briefgaitphaseapproximate. CustomerWestagainforHaHaha. No hitspark/fightinganimationorunobserveddeparture.",
        "customer": "Samecompleteowned16statecustomeridentityasUsualRequest, originaltellerlocalstringnotglobalNPC.92percentinitial450,789andEast43to493,789, colors/head/gaitlimitsunchanged. Sourceactualfinaltwoactorsremainstandinginthecustomerarea, no draftsendcustomerawayexitinvented.",
        "music": "Actual400212O.766at260/.820at315;source340constantzeroRMS0rejectedascue, deliberate87beforeHowIsBeingBlacksmithWaste.400315Mountains.849at350bank4.773/.822at365bank19.773provesnewcuestartswithIgblacksmithvow, nativebeforepage16. Existingworkingbanksunchanged/no playback.",
        "termination": "BothactorsholdfacingeachotherafterYeahThatsTheSpirit, standard24/67/4/92. No unrecordedmining/combat/reward/customerexit."})


def native_invitation_visectrum(value):
    import copy
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8230201")
    if len(scene["dialogue"]) != 11:
        raise ValueError("Eleven actual Visectrum invitation panels required")
    scene["animation_assets"]["furnace_fire"] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "8230101")["animation_assets"]["furnace_fire"])
    actors = [{"event_id": 200001, "npc_id": 100010000, "xy": [379, 473], "layer": 3,
               "event_fields": [116, 116, 23, 52, 58, 58, 186]},
              owned_direction_actor(scene, 200002, 30530, "visitor", [2, 2, 0, 1], [393, 709], shown=True, scale=84)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([494, 926])
    script.music("la212_la2_a004_town_O.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 3)
    for index in range(11):
        if index == 6:
            script.add(87)
        elif index == 7:
            script.face(200002, 1)
        elif index == 9:
            script.move(200001, 379, -250, 4, wait=False)
        elif index == 10:
            script.add(1)
            script.visible(200001, False)
            script.music("la212_la2_a004_town_O.acb")
        script.say(index)
    script.pause(30)
    smithy_native(scene, 3, 28, [494, 926], actors, script, {
        "source": "hoGuJY9k3Xg:388.875-453.5",
        "dialogue": "All11completeactualEnglishpanelsindividuallyreviewed. ExistingEnglishIgnacio100010000andexactGossipingManlocalnativeTeller, no inventedNPCmaster/place/weaponvalues. Standard8.",
        "camera": "Source186..233staticinliersproveNorth59versus26.625counterview, native494,926with174,417origin;449low1pixeljitterisnotacameramove.28blankrows1624meet926+692.5. Sameentireacceptedshopimage/fireused, no alteredsharedmaproom.",
        "ignacio": "Original116wholePNG131,74South.863-.864projects379,473, normalallearlypanels. Actual442Northdeparturepaststonebench/449absent, nativeNorthfrom473to-250adaptedoutsideendpointwhileAllRightVisectrumline, thenhideafterwalk. No mistakenSouthdoorwayrouteorwholeactorfade. Sourcefalse449.465matchrejected.",
        "visitor": "ActualsmallvisitorstationaryEastprofilebelowcounterthenNorthforHuhandhold, samefoot~165,287both392.5/449, notanEastshift/Northapproach. FivecompleteWest/East/Northhold/twoNorthgaitstatesgeneratedONEcall, onewholefivebodycostumecorrectionreplaceswrongnavyvestwithsourcebrickredback/vestanddarkbluepants, rawhistoriesretained. Wholeownersaftercorrectionregisteredexplicitly, no gridcut. Native96x128pivot48,116at84percent/393,709pinsfeet433,806and~91nativebodyheight±2sourcepixels. OnlyheldEastindex1/Northindex2used, unusedSouthrowrepeatsNorthandunusedgaitnotusedtoinventmovement. Youngerface/armgait/color/outlineadaptationlimitsremainexplicit.",
        "music": "SilentPCM400212O.891at395, fades.446at423/.167at425then428/435exactzeroRMS0, valid87beforeImOff. Source442windowcrossesrestartandnomatch>.10,449original212.854provesrestartforfinalvisitorresponse. Native212initial/87beforepage6/restart212beforelastpage. Workingbanksunchanged/no playback.",
        "termination": "ActualfinalvisitorNorthaloneatcounterafterIgNorthdeparture, standard24/67/4/92. No recordedmarkettravel/rewardinvented."})
