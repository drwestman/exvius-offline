"""Individual recorded story scenes for Domain, Hyoh, Citra and Leopold."""
from pathlib import Path
import hashlib
import io
import json
import math
import subprocess
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/vendor/python"), str(ROOT / "source/exvius")]
from PIL import Image, ImageDraw
import cv2
import numpy as np

VIDEOS = ("1x7O4LM1lUY", "8pQHmqu6Lxo", "QzrLl-d6Wpo", "wICf9BVZyr8")
SCENE_FILES = {"7910101": ("397910101", "791010101", 3),
               "7910107": ("397910102", "791010102", 3),
               "7910201": ("397910201", "791020101", 4),
               "7910206": ("397910202", "791020102", 4),
               "7910208": ("397910203", "791020103", 5),
               "7910301": ("397910301", "791030101", 3),
               "7910306": ("397910302", "791030102", 3),
               "7910308": ("397910303", "791030103", 3),
               "7910401": ("397910401", "791040101", 3),
               "7910406": ("397910402", "791040102", 3),
               "7910408": ("397910403", "791040103", 3),
               "7910501": ("397910501", "791050101", 5),
               "7910506": ("397910502", "791050102", 3),
               "7910508": ("397910503", "791050103", 3),
               "7910601": ("397910601", "791060101", 3),
               "7910603": ("397910602", "791060102", 3),
               "7910608": ("397910603", "791060103", 3),
               "7910701": ("397910701", "791070101", 5),
               "7910707": ("397910702", "791070102", 4),
               "7910801": ("397910801", "791080101", 6),
               "7910806": ("397910802", "791080102", 6),
               "7910808": ("397910803", "791080103", 5),
               "7960101": ("397960101", "796010101", 3),
               "7960105": ("397960102", "796010102", 3),
               "7960201": ("397960201", "796020101", 5),
               "7960206": ("397960202", "796020102", 3),
               "7960208": ("397960203", "796020103", 4),
               "7960301": ("397960301", "796030101", 1),
               "7960306": ("397960302", "796030102", 4),
               "7960308": ("397960303", "796030103", 3),
               "7960401": ("397960401", "796040101", 5),
               "7960407": ("397960402", "796040102", 5),
               "7960501": ("397960501", "796050101", 3),
               "7960507": ("397960502", "796050102", 4),
               "7960601": ("397960601", "796060101", 5),
               "7960606": ("397960602", "796060102", 3),
               "7960608": ("397960603", "796060103", 3),
               "7960701": ("397960701", "796070101", 3),
               "7960707": ("397960702", "796070102", 1),
               "7960801": ("397960801", "796080101", 7),
               "7960806": ("397960802", "796080102", 3),
               "7960808": ("397960803", "796080103", 5),
               "8010101": ("398100101", "810010101", 1),
               "8010107": ("398100102", "810010102", 3),
               "8010201": ("398100201", "810020101", 7),
               "8010206": ("398100202", "810020102", 4),
               "8010208": ("398100203", "810020103", 3)}
TEMP = ROOT / "Temporary/story-scene-planning"


def scene_profile(mission):
    if mission == "7910101":
        return {"complete_background": True, "terrain_sources": [], "canvas_cells": [20, 24]}
    if mission in ("7910107", "7910308", "7910506", "7910701", "7910707", "7910801"):
        return {"terrain_sources": [], "canvas_cells": [44, 24]}
    if mission in ("7910201", "7910206", "7910208", "7910306", "7910401", "7910406", "7910408", "7910501", "7910601"):
        return {"terrain_sources": [], "canvas_cells": [20, 24]}
    if mission == "7910603":
        return {"terrain_sources": [], "canvas_cells": [20, 29]}
    if mission == "7910806":
        return {"terrain_sources": [], "canvas_cells": [20, 33]}
    if mission == "7910808":
        return {"terrain_sources": [], "canvas_cells": [30, 54]}
    if mission == "7960201":
        return {"terrain_sources": [], "canvas_cells": [20, 26]}
    if mission == "7960206":
        return {"terrain_sources": [], "canvas_cells": [20, 30]}
    if mission == "7960208":
        return {"terrain_sources": [], "canvas_cells": [20, 24]}
    if mission in ("7960306", "7960308", "7960401"):
        return {"terrain_sources": [], "canvas_cells": [20, 24]}
    if mission == "7960407":
        return {"terrain_sources": [], "canvas_cells": [22, 24]}
    if mission == "7960501":
        return {"terrain_sources": [], "canvas_cells": [20, 41]}
    if mission == "7960507":
        return {"terrain_sources": [], "canvas_cells": [45, 24]}
    if mission == "7960601":
        return {"terrain_sources": [], "canvas_cells": [20, 28]}
    if mission == "7960606":
        return {"terrain_sources": [], "canvas_cells": [44, 28]}
    if mission == "7960608":
        return {"terrain_sources": [], "canvas_cells": [20, 28]}
    if mission == "7960701":
        return {"terrain_sources": ["data/client/files/common_lang/sd/map2/04/Ver14_550410200.cpk"], "canvas_cells": [13, 26]}
    if mission == "7960707":
        return {"terrain_sources": []}
    if mission == "7960801":
        return {"terrain_sources": ["data/client/files/common_lang/sd/map2/04/Ver14_550410200.cpk"], "canvas_cells": [13, 25]}
    if mission == "7960806":
        return {"terrain_sources": ["data/client/files/common_lang/sd/map2/04/Ver14_550410300.cpk"], "canvas_cells": [16, 32]}
    if mission == "7960808":
        return {"terrain_sources": ["data/client/files/common_lang/sd/map2/05/Ver11_550510600.cpk"], "canvas_cells": [13, 36]}
    if mission == "8010101":
        return {"terrain_sources": []}
    if mission == "8010107":
        return {"terrain_sources": ["data/client/files/common_lang/sd/map/21/Ver61_121020100.cpk"], "canvas_cells": [50, 38]}
    if mission == "8010201":
        return {"terrain_sources": [], "canvas_cells": [20, 30]}
    if mission in ("8010206", "8010208"):
        return {"terrain_sources": [], "canvas_cells": [20, 27]}
    if mission == "7910608":
        return {"terrain_sources": [], "canvas_cells": [20, 25]}
    if mission == "7910301":
        return {"terrain_sources": [], "canvas_cells": [28, 30]}
    if mission == "7910508":
        return {"terrain_sources": [], "canvas_cells": [32, 27]}
    return None


def native_scene(value, mission):
    if mission == "7910101":
        native_night_offensive(value)
        return True
    if mission == "7910107":
        native_fate_intruders(value)
        return True
    if mission == "7910201":
        native_day_soldier(value)
        return True
    if mission == "7910206":
        native_eradication_duty(value)
        return True
    if mission == "7910208":
        native_unreasonable_command(value)
        return True
    if mission == "7910301":
        native_cabin_mountains(value)
        return True
    if mission == "7910306":
        native_touch_go(value)
        return True
    if mission == "7910308":
        native_evacuation(value)
        return True
    if mission == "7910401":
        native_girl_coeurl(value)
        return True
    if mission == "7910406":
        native_battle_domain(value)
        return True
    if mission == "7910408":
        native_living_together(value)
        return True
    if mission == "7910501":
        native_desired_domain(value)
        return True
    if mission == "7910506":
        native_ryuka_indecision(value)
        return True
    if mission == "7910508":
        native_stubborn_resolve(value)
        return True
    if mission == "7910601":
        native_piece_advice(value)
        return True
    if mission == "7910603":
        native_will_leader(value)
        return True
    if mission == "7910608":
        native_captured(value)
        return True
    if mission == "7910701":
        native_attack_coeurl_rider(value)
        return True
    if mission == "7910707":
        native_getting_business(value)
        return True
    if mission == "7910801":
        native_girl_mercenary(value)
        return True
    if mission == "7910806":
        native_nalu_est_weapon(value)
        return True
    if mission == "7910808":
        native_where_belong(value)
        return True
    if mission == "7960101":
        native_hyoh_delta_star(value)
        return True
    if mission == "7960105":
        native_test_faith(value)
        return True
    if mission == "7960201":
        native_shatal_soldier(value)
        return True
    if mission == "7960206":
        native_kind_hearted_soldier(value)
        return True
    if mission == "7960208":
        native_elite_officer(value)
        return True
    if mission == "7960301":
        native_emergency_responsibility(value)
        return True
    if mission == "7960306":
        native_assault_hideout(value)
        return True
    if mission == "7960308":
        native_magnificent_retreat(value)
        return True
    if mission == "7960401":
        native_feelings_deep_down(value)
        return True
    if mission == "7960407":
        native_warning(value)
        return True
    if mission == "7960501":
        native_suspect(value)
        return True
    if mission == "7960507":
        native_stalemate(value)
        return True
    if mission == "7960601":
        native_calm_swordsman(value)
        return True
    if mission == "7960606":
        native_trap_set(value)
        return True
    if mission == "7960608":
        native_true_culprit(value)
        return True
    if mission == "7960701":
        native_strength_bear(value)
        return True
    if mission == "7960707":
        native_end_betrayer(value)
        return True
    if mission == "7960801":
        native_painful_hesitation(value)
        return True
    if mission == "7960806":
        native_choice_resolution(value)
        return True
    if mission == "7960808":
        native_their_path_ahead(value)
        return True
    if mission == "8010101":
        native_falling_apart(value)
        return True
    if mission == "8010107":
        native_citra_agony(value)
        return True
    if mission == "8010201":
        native_resourceful_repairman(value)
        return True
    if mission == "8010206":
        native_who_lies_in_wait(value)
        return True
    if mission == "8010208":
        native_irredeemable(value)
        return True
    return False


def source_frame(value, scene, seconds):
    source = value["sources"][scene["source"]["recording"]]
    x, y, width, height = source["viewport"]
    body = subprocess.check_output([
        "C:/Program Files/FFmpeg/bin/ffmpeg.exe", "-v", "error", "-threads", "2",
        "-ss", str(seconds), "-i", str(ROOT / source["file"]), "-an",
        "-frames:v", "1", "-vf", f"crop={width}:{height}:{x}:{y},scale=-1:720",
        "-f", "image2pipe", "-vcodec", "png", "pipe:1"])
    return Image.open(io.BytesIO(body)).convert("RGB")


def original_npc_measure(image, npc, cell=58, scale_percent=186, world_height=473, projection_scale=None):
    """Read source pose/position from a whole unchanged native NPC sheet."""
    import recreate_story_scenes as r
    sheet = r.native_npc_sheet(npc)
    observed = np.array(image)[:world_height]
    best = None
    cell_width, cell_height = (cell, cell) if isinstance(cell, int) else cell
    sx, sy = projection_scale or (632/410, 632/410)
    for pose in range(16):
        x, y = pose % 4*cell_width, pose//4*cell_height
        original = sheet[y:y+cell_height, x:x+cell_width]
        graphic = cv2.resize(original, None, fx=(scale_percent/100)/sx, fy=(scale_percent/100)/sy)
        owner = (graphic[:, :, 3] > 230).astype(np.uint8)*255
        score = cv2.matchTemplate(observed, graphic[:, :, :3], cv2.TM_SQDIFF, mask=owner)
        _, _, (left, top), _ = cv2.minMaxLoc(score)
        height, width = graphic.shape[:2]
        error = float(np.abs(observed[top:top+height, left:left+width].astype(np.float32)-graphic[:, :, :3])[owner > 0].mean())
        found = (error, pose, left, top)
        if best is None or found < best:
            best = found
    return {"npc_id": npc, "frame_size": cell, "scale_percent": scale_percent, "rgb_error": best[0], "pose": best[1], "video_xy": list(best[2:])}


def review_scene(mission):
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    if scene["source"]["recording"] not in VIDEOS:
        raise ValueError("Scene outside batch B")
    TEMP.mkdir(parents=True, exist_ok=True)
    references = scene["plan"]["reference_frame_seconds"]
    frames = [source_frame(value, scene, t) for t in references]
    width = frames[0].width
    sheet = Image.new("RGB", (width * len(frames), 744), "#202020")
    draw = ImageDraw.Draw(sheet)
    for i, (t, frame) in enumerate(zip(references, frames)):
        sheet.paste(frame, (i * width, 24))
        draw.text((i * width + 4, 4), f"{mission} {t}s", fill="white")
    motion = TEMP / f"scene-{mission}-motion-source.jpg"
    sheet.save(motion, quality=94)
    source = value["sources"][scene["source"]["recording"]]
    wanted = scene["plan"]["dialogue_frame_seconds"]
    indexed = {p["seconds"]: p for w in source["inspection_windows"] for p in
               [*w["stable_text_frames"], *w.get("unconfirmed_control_frames", [])]}
    pages = [indexed.get(t, {"seconds": t}) for t in wanted]
    panels = []
    for page in pages:
        frame = source_frame(value, scene, page["seconds"])
        if "dialogue_region" not in page:
            from plan_story_scenes import dialogue_region
            region = dialogue_region(np.array(frame), skip_only_source=True)
            if not region:
                raise ValueError(f"Source page{page['seconds']} requires direct panel identification")
            page["dialogue_region"] = region
        top, bottom = page["dialogue_region"]
        panels.append(frame.crop((0, max(0, top-6), frame.width, min(720, bottom+4))))
    panel_h = max((p.height for p in panels), default=240) + 24
    columns = 3
    dialogue = Image.new("RGB", (width*columns, ((len(panels)+columns-1)//columns)*panel_h), "#202020")
    draw = ImageDraw.Draw(dialogue)
    for i, (page, panel) in enumerate(zip(pages, panels)):
        x, y = (i%columns)*width, (i//columns)*panel_h
        dialogue.paste(panel, (x, y+24))
        draw.text((x+4, y+4), f"{i}: {page['seconds']}s", fill="white")
    target = TEMP / f"scene-{mission}-dialogue-source.jpg"
    dialogue.save(target, quality=95)
    print(json.dumps({"motion": str(motion), "dialogue": str(target), "pages": len(pages)}, ensure_ascii=False))


def recover_night_soldier_pose(seconds, name):
    """Recover one whole figure against its later vacated ground."""
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910101")
    image = np.array(source_frame(value, scene, seconds))
    background = np.array(source_frame(value, scene, 91.5))
    mask = np.zeros(image.shape[:2], np.uint8)
    delta = np.max(np.abs(image.astype(np.int16)-background.astype(np.int16)), axis=2)
    mask[338:400, 140:220] = (delta[338:400, 140:220] > 17) * 255
    count, labels, boxes, centers = cv2.connectedComponentsWithStats(mask)
    owner = np.zeros(mask.shape, np.uint8)
    for ident in range(1, count):
        x, y, w, h, area = boxes[ident]
        if area >= 3:
            owner[labels == ident] = 255
    owner = cv2.dilate(owner, np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(owner)
    if len(xs) < 150:
        raise ValueError("Complete soldier silhouette unresolved")
    bounds = [int(xs.min())-3, int(ys.min())-3, int(xs.max())+4, int(ys.max())+4]
    rgba = Image.fromarray(np.dstack((image, owner))).crop(tuple(bounds))
    size = [round(x*632/410) for x in rgba.size]
    rgba = rgba.resize(size, Image.Resampling.LANCZOS)
    path = ROOT / f"data/events/art/7910101-soldier-{name}.png"
    rgba.save(path)
    evidence = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "source_seconds": seconds, "background_seconds": 91.5, "bounds_video": bounds, "native_size": size,
                "provenance": "Original recording 1x7O4LM1lUY. Entire soldier, shadow and adjacent detached pixels selected by two-dimensional difference ownership against the later vacated ground. No atlas or frame partition."}
    print(json.dumps(evidence))
    return evidence


def recover_domain_title():
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910101")
    image = np.array(source_frame(value, scene, 97.55))
    red, green, blue = [image[:, :, c].astype(np.int16) for c in range(3)]
    candidate = ((red > 60) & (red-green > 12) & (blue > 30)).astype(np.uint8)
    count, labels, boxes, centers = cv2.connectedComponentsWithStats(candidate)
    owner = np.zeros(candidate.shape, np.uint8)
    for ident in range(1, count):
        x, y, w, h, area = boxes[ident]
        cx, cy = centers[ident]
        if 20 < cx < 390 and 361 < cy < 400 and w < 380 and h < 44:
            owner[labels == ident] = 255
    owner = cv2.dilate(owner, np.ones((3, 3), np.uint8))
    yy, xx = np.nonzero(owner)
    if len(xx) < 1800:
        raise ValueError("Complete Domain for Two title unresolved")
    bounds = [int(xx.min())-3, int(yy.min())-3, int(xx.max())+4, int(yy.max())+4]
    alpha = np.clip((blue.astype(np.float32)-12)/100, 0, 1) * (owner/255)
    image = Image.fromarray(np.dstack((image, np.round(alpha*255).astype(np.uint8)))).crop(tuple(bounds))
    image = image.resize(tuple(round(n*632/410) for n in image.size), Image.Resampling.LANCZOS)
    path = ROOT / "data/events/art/7910101-domain-title.png"
    image.save(path)
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bounds_video": bounds, "native_size": list(image.size),
            "provenance": "Original recording 1x7O4LM1lUY at97.55s. Complete Domain for Two lettering and detached glyph highlights selected by two-dimensional ownership. Native op121 supplies its original gold ornament and background."}


def recover_owned_figure(scene, seconds, background_seconds, region, name, *, color_register=False, horizontal=False, delta_threshold=10, dilate=True):
    import recreate_story_scenes as r
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    source = np.array(source_frame(value, scene, seconds))
    background = np.array(source_frame(value, scene, background_seconds))
    if color_register:
        registered = background.astype(np.float32)
        for c in range(3):
            a = registered[200:450, 270:340, c].ravel()
            b = source[200:450, 270:340, c].ravel().astype(np.float32)
            keep = np.ones(a.shape, bool)
            for _ in range(4):
                slope, offset = np.linalg.lstsq(np.column_stack((a[keep], np.ones(keep.sum()))), b[keep], rcond=None)[0]
                residual = np.abs(b-(a*slope+offset))
                keep = residual < max(3, np.percentile(residual, 75))
            registered[:, :, c] = registered[:, :, c]*slope+offset
        background = np.clip(registered, 0, 255).astype(np.uint8)
    delta = np.max(np.abs(source.astype(np.int16)-background.astype(np.int16)), axis=2)
    x0, y0, x1, y1 = region
    mask = np.zeros(delta.shape, np.uint8)
    mask[y0:y1, x0:x1] = (delta[y0:y1, x0:x1] > delta_threshold)*255
    count, labels, boxes, _ = cv2.connectedComponentsWithStats(mask)
    owned = np.zeros(mask.shape, np.uint8)
    eligible = [ident for ident in range(1, count) if boxes[ident][4] >= 3
                and (not horizontal or boxes[ident][2] > boxes[ident][3]*1.6)]
    if not eligible:
        raise ValueError("No complete object silhouette found")
    main = max(eligible, key=lambda ident: boxes[ident][4])
    owned[labels == main] = 255
    neighbourhood = cv2.dilate(owned, np.ones((9, 9), np.uint8))
    for ident in range(1, count):
        if 3 <= boxes[ident][4] <= boxes[main][4] * .1 and np.any(neighbourhood[labels == ident]):
            owned[labels == ident] = 255
    if dilate:
        owned = cv2.dilate(owned, np.ones((3, 3), np.uint8))
    if name == "anger-emote":
        red, green, blue = [source[:, :, c].astype(np.float32) for c in range(3)]
        owned[(blue > red*1.2) & (blue > green*1.05) & (blue > 35)] = 0
    yy, xx = np.nonzero(owned)
    if len(xx) < 100:
        raise ValueError("Whole source figure unresolved")
    bounds = [int(xx.min())-3, int(yy.min())-3, int(xx.max())+4, int(yy.max())+4]
    image = Image.fromarray(np.dstack((source, owned))).crop(bounds)
    image = image.resize(tuple(round(n*632/410) for n in image.size), Image.Resampling.LANCZOS)
    path = ROOT / f"data/events/art/{scene['mission_id']}-{name}.png"
    image.save(path)
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bounds_video": bounds, "native_size": list(image.size), "source_seconds": seconds,
            "background_seconds": background_seconds, "color_registered_background": color_register,
            "delta_threshold": delta_threshold, "dilated_ownership": dilate,
            "provenance": f"Original recording{scene['source']['recording']}. Entire main figure, shadow and nearby detached pixels owned by two-dimensional difference against vacated ground. Nearby separate actors excluded by component ownership. No row, column, cell, grid or gap partition."}


def recover_cave_eyes(scene, value):
    """Retain the complete two pairs of eyes from each observed video frame."""
    times = [474, 474.125, 474.25, 474.375]
    images = [np.array(source_frame(value, scene, t)) for t in times]
    owners = []
    for source in images:
        red, green, blue = [source[:, :, c].astype(np.int16) for c in range(3)]
        candidate = (red > 30) & (red > green*1.8) & (red > blue*1.7)
        mask = np.zeros(red.shape, np.uint8)
        mask[75:160, 170:240] = candidate[75:160, 170:240]*255
        owners.append(cv2.dilate(mask, np.ones((3, 3), np.uint8)))
    yy, xx = np.nonzero(np.maximum.reduce(owners))
    if len(xx) < 40:
        raise ValueError("Whole cave-eye effect unresolved")
    bounds = [int(xx.min())-3, int(yy.min())-3, int(xx.max())+4, int(yy.max())+4]
    size = [round((bounds[2]-bounds[0])*632/410), round((bounds[3]-bounds[1])*632/410)]
    frames = []
    for source, owner in zip(images, owners):
        alpha = np.clip(np.max(source, axis=2).astype(np.float32)/150, 0, 1)*owner
        frame = Image.fromarray(np.dstack((source, np.round(alpha).astype(np.uint8)))).crop(bounds)
        frames.append(frame.resize(size, Image.Resampling.LANCZOS))
    strip = Image.new("RGBA", (size[0]*len(frames), size[1]))
    for i, frame in enumerate(frames):
        strip.alpha_composite(frame, (i*size[0], 0))
    path = ROOT / "data/events/art/7910107-cave-eyes-animation.png"
    strip.save(path)
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bounds_video": bounds, "native_size": size, "source_seconds": times,
            "provenance": "Original recording1x7O4LM1lUY, four successive full paired-eye effects at8fps. Each complete two-pair glow is recovered from its own video frame by red-light silhouette ownership, then assembled without dividing artwork. Native eight-tick interval approximates the observed7.5-tick sampling interval."}


def native_night_offensive(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910101")
    background_path = ROOT / "data/events/art/7910101-night-canyon-background.png"
    background = Image.open(background_path)
    if background.size != (632, 1073):
        raise ValueError("Generated night canyon is not ready")
    prone = recover_night_soldier_pose(75.7, "prone")
    crouched = recover_night_soldier_pose(82.312, "crouched")
    title = recover_domain_title()
    provenance = "approved_offline_adaptation2026-12-15. Complete blue night canyon generated through Codex CLI native image_gen.imagegen from retained recording1x7O4LM1lUY:91.5 after the required Data dump search. Generated artwork, not recovered original pixels. Tool report build/release/beta/r55/scene-7910101-generated-art.json."
    texture = {"path": background_path.relative_to(ROOT).as_posix(), "name": "scene_7910101_canyon.png",
               "sha256": hashlib.sha256(background_path.read_bytes()).hexdigest(), "provenance": provenance}
    origin, scale = [492, 37], 632/410
    def xy(x, y):
        return [round(origin[0]+x*scale), round(origin[1]+(y-24)*scale)]
    def graphic(eid, evidence, name, visible):
        w, h = evidence["native_size"]
        return {"event_id": eid, "event_kind": 0, "xy": xy(*evidence["bounds_video"][:2]),
                "image": {"atlas_id": 30000+eid-200000, "name": name,
                          "source": evidence["path"], "sha256": evidence["sha256"],
                          "provenance": evidence["provenance"], "event_fields": [w, h, 0, 0, 0, 0, 100],
                          "page_image_hex": "000000000000000003"+("01" if visible else "00")+"00",
                          "page_flags_hex": "00000000"}}
    actors = [{"event_id": 200001, "npc_id": 200100400, "xy": xy(49, 327)},
              {"event_id": 200002, "npc_id": 200100400, "xy": xy(149, 327), "initial_visible": False},
              graphic(200003, prone, "scene_7910101_soldier_prone.png", True),
              graphic(200004, crouched, "scene_7910101_soldier_crouched.png", False),
              graphic(200005, title, "event_title_791.png", False)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music("la322_dungeon_ghostship1.acb")
    script.face(200001, 3, wait=False)
    script.move(200001, *xy(296, 272), 4)
    script.face(200001, 2)
    for index in range(6):
        if index == 1:
            script.visible(200003, False)
            script.visible(200004, True)
        elif index == 2:
            script.face(200001, 3)
        elif index == 3:
            script.move(200001, *xy(460, 272), 4)
            script.visible(200001, False)
        elif index == 5:
            script.visible(200004, False)
            script.visible(200002, True)
            script.face(200002, 2)
        script.say(index)
    script.face(200002, 3)
    script.move(200002, *xy(460, 327), 4)
    script.visible(200002, False)
    script.window(False, force=True)
    script.add(121, r.native_string("event_title_791.png")+struct.pack(">i", 180), wait=True)
    key = texture["sha256"]
    scene["authored_textures"] = [texture]
    scene["backdrop"] = {"texture_name": texture["name"], "bounds_native": [492, 37, 1124, 1110], "provenance": provenance}
    scene["dialogue"] = [
        {"display_name": "Impatient Aldore Soldier", "actor_npc_id": "200100400", "text": "Get up! It's coming!", "source_seconds": 76.875},
        {"display_name": "Timid Aldore Soldier", "actor_npc_id": "200100400", "text": "W-wait! Don't leave me behind!", "source_seconds": 79.375},
        {"display_name": "Impatient Aldore Soldier", "actor_npc_id": "200100400", "text": "It's every man for himself! Run for your lives!", "source_seconds": 81.5},
        {"display_name": "Timid Aldore Soldier", "actor_npc_id": "200100400", "text": "(Damn it! I've got...to keep moving!)", "source_seconds": 84.375},
        {"display_name": "Timid Aldore Soldier", "actor_npc_id": "200100400", "text": "(O-or else...I'll be killed...)", "source_seconds": 87.5},
        {"display_name": "Timid Aldore Soldier", "actor_npc_id": "200100400", "text": "(...by that coeurl rider!)", "source_seconds": 90.125}]
    for line in scene["dialogue"]:
        line["native_teller"] = True
    scene["actors"] = [{"name": "Aldore Soldier", "npc_id": "200100400", "npc_asset": "npc200100400.png",
                        "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT=200100400",
                                       "data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_200100400"]}]
    scene["native"] = {"format_version": 1033, "room_id": 0, "start_position": [0, 13, 9],
                       "camera_origin": origin, "camera_target": [812, 605], "dimensions": [20, 22],
                       "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(20)],
                       "objects": [{"name": "complete night canyon", "texture": key, "provenance": provenance,
                                    "parts": [{"rectangle": [0, 0, 632, 1073], "translation": origin, "scale_percent": 100, "layer": 1}]}],
                       "actors": actors, **script.finish(),
                       "provenance": {"source": "1x7O4LM1lUY:72.25-101.0", "dialogue": "Six complete English pages visually transcribed from the retained dialogue sheet. Impatient and Timid labels remain distinct event tellers sharing the existing Aldore soldier master ID.",
                                      "staging": "Initial soldier approach from the left, complete prone-to-crouched-to-standing timid soldier poses, first soldier's rightward flight followed by the timid soldier, fixed canyon camera and original event title lettering. No coeurl rider is shown in this scene.",
                                      "source_evidence": ["Temporary/story-scene-planning/scene-7910101-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910101-motions-detail.jpg"],
                                      "pose_sources": [prone, crouched], "title_source": title,
                                      "camera": "Source phone status strip excluded. Complete generated backdrop normalized to632x1073, native projection632/410 with fixed camera812,605. No recovered tile-grid claim.",
                                      "music": "Source cue unconfirmed. Existing prefetch-derived400322 la322_dungeon_ghostship1.acb retained, working bytes unchanged. Full preserved-bank PCM scan has no reliable match; no low-score replacement. Evidence build/release/beta/r55/scene-batch-b-audio-full-bank-source.json.",
                                      "termination": "Standard native op24/op67/op4/op92 normal completion."}}
    scene["authoring_progress"] = {"runtime": "Individual native scene authored. Compilation, cumulative staging, headless and phone playback pending."}
    scene["status"] = "Native Night Offensive authored with six original English pages, complete recorded soldier poses, separate flights and original event title. Compilation and playback pending."
    fields = ("authored_textures", "backdrop", "dialogue", "actors", "native", "authoring_progress", "status")
    fit_native_canvas(scene["native"])
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == scene["mission_id"])
        target.update({field: scene[field] for field in fields})
        r.save_source(current)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(scene["dialogue"]), "commands": len(script.commands), "ready_to_compile": True}))


def native_fate_intruders(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910107")
    textures = []
    for suffix, size in [("dark-passage", (632, 1073)), ("observer-ridge", (632, 692))]:
        path = ROOT / f"data/events/art/7910107-{suffix}-background.png"
        if Image.open(path).size != size:
            raise ValueError("Both original compositions require their complete generated backdrop")
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": f"scene_7910107_{suffix}.png",
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "provenance": f"approved_offline_adaptation2026-12-15. Codex CLI native image_gen.imagegen from recording1x7O4LM1lUY, individual{suffix} composition. Required Data dump search complete. See build/release/beta/r55/scene-7910107-{suffix}-art.json. Generated artwork, not recovered archive pixels."})
    crouched = recover_owned_figure(scene, 467.495, 462.75, [165, 337, 235, 418], "soldier-crouched", color_register=True)
    thrown = recover_owned_figure(scene, 488, 467.495, [165, 270, 242, 340], "soldier-thrown", horizontal=True)
    eyes = recover_cave_eyes(scene, value)
    archive, members = r.native_npc_archive()
    est_bytes = archive.file_bytes(members["npc100014310.png"])
    est_path = ROOT / "data/events/art/7910107-original-est-sheet.png"
    est_path.write_bytes(est_bytes)
    scale = 632/410
    def xy(x, y, ox=492):
        return [round(ox+x*scale), round(37+(y-24)*scale)]
    def graphic(eid, evidence, name, visible=False, animation=None):
        w, h = evidence["native_size"]
        settings = struct.pack(">hh7B", 0, 0, *(animation or [0, 0, 0]), 0, 3, int(visible), 0).hex()
        return {"event_id": eid, "event_kind": 0, "xy": xy(*evidence["bounds_video"][:2]),
                "image": {"atlas_id": 30000+eid-200000, "name": name, "source": evidence["path"],
                          "sha256": evidence["sha256"], "provenance": evidence["provenance"],
                          "event_fields": [w, h, 0, 0, 0, 0, 100], "page_image_hex": settings,
                          "page_flags_hex": "00000000"}}
    actors = [{"event_id": 200001, "npc_id": 200100400, "xy": xy(166, 247)},
              {"event_id": 200002, "npc_id": 200100400, "xy": xy(167, 165), "initial_visible": False},
              {"event_id": 200003, "npc_id": 100014400, "xy": xy(167, 322, 1800), "initial_visible": False},
              graphic(200004, crouched, "scene_7910107_crouched.png"),
              graphic(200005, thrown, "scene_7910107_thrown.png"),
              graphic(200006, thrown, "scene_7910107_timid_fallen.png"),
              graphic(200007, eyes, "scene_7910107_eyes.png", animation=[1, 4, 8]),
              {"event_id": 200008, "event_kind": 0, "xy": xy(162, 160),
               "image": {"atlas_id": 30008, "name": "scene_7910107_est.png", "source": est_path.relative_to(ROOT).as_posix(),
                         "sha256": hashlib.sha256(est_bytes).hexdigest(),
                         "provenance": "Unchanged full original npc100014310.png from data/client/files/common_lang/sd/npc/Ver65_npc1_common.cpk. Existing Exvius Est master100014310;116px source frames at original100-percent scale.",
                         "event_fields": [116, 116, 0, 0, 0, 0, 100], "page_image_hex": "0000000001041400030000", "page_flags_hex": "00000000"}}]
    actors[5]["xy"] = xy(173, 347)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music("la322_dungeon_ghostship1.acb")
    script.face(200001, 0)
    script.move(200001, *xy(167, 345), 1)
    script.visible(200001, False)
    script.visible(200004, True)
    for index in range(11):
        if index == 3:
            script.visible(200004, False)
            script.visible(200001, True)
            script.face(200001, 1)
            script.visible(200007, True)
        elif index == 4:
            script.visible(200007, False)
            script.visible(200002, True)
            script.face(200002, 0)
            script.move(200002, *xy(167, 205), 1)
        elif index == 6:
            script.visible(200002, False)
            script.move(200005, *xy(173, 215), 0)
            script.visible(200005, True)
            script.move(200005, *xy(173, 287), 4)
        elif index == 7:
            script.move(200001, *xy(167, 365), 1)
        elif index == 9:
            script.visible(200001, False)
            script.visible(200006, True)
            script.visible(200005, False)
            script.visible(200008, True)
            script.move(200008, *xy(162, 207), 1)
            script.pause(40)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200006, False)
            script.visible(200008, False)
            script.visible(200003, True)
            script.camera(2120, 605)
            script.face(200003, 1)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        script.say(index)
    pages = [
        ("Timid Aldore Soldier", "*Huff...* *Huff...*", 465.25),
        ("Timid Aldore Soldier", "I made it...", 467.375),
        ("Timid Aldore Soldier", "Looks like I got separated from the others... Where am I?", 470.875),
        ("Timid Aldore Soldier", "Who's there!? Show yourself!", 476.875),
        ("Timid Aldore Soldier", "O- oh... It's just you. Don't scare me like that.", 483.625),
        ("Timid Aldore Soldier", "Are you alone? Where are the others? Did they get away?", 486.375),
        ("Timid Aldore Soldier", "Ahh!", 488.25),
        ("Timid Aldore Soldier", "S-stay back! Don't come any closer!", 494.875),
        ("Timid Aldore Soldier", "Aaaaaaaargh!!", 496.25),
        ("???", "Oh dear. Aldore soldiers are just too weak. And...", 505.125),
        ("???", "Those two are just too strong. Heh heh heh.", 507.75)]
    scene["dialogue"] = [{"display_name": speaker, "actor_npc_id": "100014400" if speaker == "???" else "200100400",
                          "native_teller": True, "text": text, "source_seconds": seconds} for speaker, text, seconds in pages]
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
                       for name, ident in [("Aldore Soldier", "200100400"), ("Shinju", "100014400"), ("Est", "100014310")]]
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "room_id": 1, "start_position": [1, 13, 9],
                       "camera_origin": [492, 37], "camera_target": [812, 605], "dimensions": [44, 22],
                       "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(44)],
                       "objects": [{"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
                                    "parts": [{"rectangle": [0, 0, 632, height], "translation": [x, 37], "scale_percent": 100, "layer": 1}]}
                                   for name, texture, x, height in [("complete dark passage", textures[0], 492, 1073),
                                                                  ("complete observer ridge", textures[1], 1800, 692)]],
                       "actors": actors, **script.finish(),
                       "provenance": {"source": "1x7O4LM1lUY:461.75-509.625", "dialogue": "Eleven original English pages transcribed visually from retained dialogue sheet; Shinju remains unidentified as???.",
                                      "cast_correction": "Direct original NPC-sheet comparison identifies the final pink-haired observer as Shinju100014400. The draft plan's Nalu assignment is not used. The coeurl is the unridden Est100014310.",
                                      "staging": "Soldier's downward approach, crouch and rise, paired cave eyes, second soldier's appearance and thrown full-body graphic, timid soldier's retreat/fall, Est's cave emergence, black cut to observer ridge. Intermediate motion uses native movement between observed positions and is not claimed as recovered bytecode.",
                                      "source_evidence": ["Temporary/story-scene-planning/scene-7910107-motion-detail.jpg", "Temporary/story-scene-planning/scene-7910107-dialogue-source.jpg"],
                                      "figures": [crouched, thrown], "eyes": eyes,
                                      "fade": "Pinned original MapScriptData::doScript case0x0e: first byte0 constructs MapEffectFade, nonzero constructs MapEffectFadeOut; following bytes are RGB, speed and effect type. Original reverse operands000000000303 and established010000000303. Actor/camera cut performed under opaque black.",
                                      "music": "Source cue unconfirmed. Existing prefetch-derived400322 la322_dungeon_ghostship1.acb retained, working bytes unchanged. Full preserved-bank PCM scan has no reliable match; no low-score replacement. Evidence build/release/beta/r55/scene-batch-b-audio-full-bank-source.json.",
                                      "termination": "Standard native op24/op67/op4/op92 normal completion."}}
    scene["authoring_progress"] = {"runtime": "Individual native scene authored. Compilation, cumulative staging, headless and phone playback pending."}
    scene["status"] = "Native Fate of the Intruders authored with eleven original English pages, two distinct backdrops, source-owned soldier/eye artwork, original Est/Shinju graphics and internal fade. Compilation and playback pending."
    fit_native_canvas(scene["native"])
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == scene["mission_id"])
        target.update({field: scene[field] for field in ("actors", "authored_textures", "dialogue", "native", "authoring_progress", "status")})
        r.save_source(current)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(pages), "commands": len(script.commands), "ready_to_compile": True}))


def native_day_soldier(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910201")
    path = ROOT / "data/events/art/7910201-dining-room-background.png"
    image = Image.open(path).convert("RGBA")
    if image.size != (632, 692):
        raise ValueError("The complete dining room is required")
    provenance = "approved_offline_adaptation2026-12-15. Complete garrison dining room generated with Codex CLI native image_gen.imagegen from recording1x7O4LM1lUY:676.4 after the targeted Data dump search. Full prompt/native source/observations in build/release/beta/r55/scene-7910201-dining-room-art.json. Generated artwork, not recovered archive pixels."
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910201_dining.png",
               "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": provenance}
    # One complete table, including bevel, breakfast and shadow, owns this mask.
    # Its independent silhouette is used only to reproduce the recorded depth.
    contour = [(194, 321), (431, 321), (449, 339), (452, 442), (453, 463),
               (447, 484), (192, 487), (178, 472), (176, 440), (177, 339)]
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).polygon(contour, fill=255)
    owned = image.copy()
    owned.putalpha(mask)
    bounds = mask.getbbox()
    bounds = (bounds[0]-2, bounds[1]-2, bounds[2]+2, bounds[3]+2)
    table = owned.crop(bounds)
    table_path = ROOT / "data/events/art/7910201-complete-table.png"
    table.save(table_path)
    table_texture = {"path": table_path.relative_to(ROOT).as_posix(), "name": "scene_7910201_table.png",
                     "sha256": hashlib.sha256(table_path.read_bytes()).hexdigest(),
                     "provenance": provenance+" One complete table, plate, bevel and attached shadow selected by its individually traced two-dimensional silhouette. Own-object bounds with2px padding only. No row/grid/gap separation."}
    scale = 632/410
    def xy(x, y):
        return [round(492+x*scale), round(37+(y-24)*scale)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200001, 0)
    for index in range(16):
        if index == 4:
            script.visible(200003, True)
            script.face(200003, 3, wait=False)
            script.move(200003, *xy(222, 345), 2, wait=False)
            script.pause(60)
            script.visible(200002, True)
            script.face(200002, 3, wait=False)
            script.move(200002, *xy(131, 345), 2)
            script.move(200003, *xy(222, 305), 1, wait=False)
            script.move(200002, *xy(131, 305), 1)
            script.face(200002, 1, wait=False)
            script.face(200003, 1)
        elif index == 14:
            script.move(200002, *xy(131, 345), 2, wait=False)
            script.move(200003, *xy(222, 345), 2)
            script.move(200002, *xy(-70, 345), 2, wait=False)
            script.pause(30)
            script.move(200003, *xy(-70, 345), 2)
            script.visible(200002, False)
            script.visible(200003, False)
        script.say(index)
    pages = [
        ("Ryuka", "...Same breakfast as yesterday.", 669.625),
        ("Ryuka", "A dried out lump that looks like it belongs on the floor of a chocobo stable and...", 674.375),
        ("Ryuka", "Reheated tea that may as well be piss.", 677.625),
        ("Ryuka", "I can't believe they think people can work on junk like this...", 681.5),
        ("Unremarkable Aldore Soldier", "Hey, merc. You're on patrol today as usual.", 690.5),
        ("Ryuka", "The only job this squad has is keeping the garrison safe.", 695.0),
        ("Ryuka", "So if I'm doing it for you, then what are you all doing exactly?", 698.875),
        ("Unremarkable Aldore Soldier", "We soldiers are busy, you know? Whenever the boss thinks of some new way to score points with the top brass, we have to play along.", 700.5),
        ("Lethargic Aldore Soldier", "And then we have to listen to his complaints, lectures, all that small talk.", 706.875),
        ("Ryuka", "So what you're saying is...you've got nothing to do at all.", 709.875),
        ("Lethargic Aldore Soldier", "Think about it. Our tiny squad assigned to this huge facility. It's obvious, right?", 711.625),
        ("Unremarkable Aldore Soldier", "We've been dumped here to be forgotten about, and nothing we do will change that. I wonder if the boss realizes that.", 718.0),
        ("Lethargic Aldore Soldier", "By hiring mercenaries to put out good results for us? Of course he doesn't.", 721.75),
        ("Lethargic Aldore Soldier", "And there you have it. Just do what you're paid for. We do what we do for our boss.", 728.625),
        ("Ryuka", "I knew it. It must be the food. It's killing the morale here.", 736.5),
        ("Ryuka", "*Sigh* Well, time for work...", 738.5)]
    scene["dialogue"] = [{"display_name": speaker, "actor_npc_id": "100014500" if speaker == "Ryuka" else "200100400",
                          "native_teller": speaker != "Ryuka", "text": text, "source_seconds": seconds} for speaker, text, seconds in pages]
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
                       for name, ident in [("Ryuka", "100014500"), ("Aldore Soldier", "200100400")]]
    scene["authored_textures"] = [texture, table_texture]
    scene["native"] = {"format_version": 1033, "room_id": 2, "start_position": [2, 13, 9],
                       "camera_origin": [492, 37], "camera_target": [812, 605], "dimensions": [20, 22],
                       "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(20)],
                       "objects": [{"name": "complete dining room", "texture": texture["sha256"], "provenance": provenance,
                                    "parts": [{"rectangle": [0, 0, 632, 692], "translation": [492, 37], "scale_percent": 100, "layer": 1}]},
                                   {"name": "complete foreground table", "texture": table_texture["sha256"], "provenance": table_texture["provenance"],
                                    "parts": [{"rectangle": [0, 0, *table.size], "translation": [492+bounds[0], 37+bounds[1]], "scale_percent": 100, "layer": 3}]}],
                       "actors": [{"event_id": 200001, "npc_id": 100014500, "xy": xy(167, 195), "layer": 2},
                                  {"event_id": 200002, "npc_id": 200100400, "xy": xy(-70, 345), "layer": 4, "initial_visible": False},
                                  {"event_id": 200003, "npc_id": 200100400, "xy": xy(-40, 345), "layer": 4, "initial_visible": False}],
                       **script.finish(),
                       "provenance": {"source": "1x7O4LM1lUY:667.625-740.75", "dialogue": "Sixteen complete original English pages. The first partial OCR page was resolved against669.625s, which clearly includes yesterday and its final period. Descriptive soldier labels use native tellers; Ryuka uses existing English master name.",
                                      "actor_positions": "Original-sheet alpha template positions at693.219s: Ryuka167,195 (upper40px to exclude the table occlusion); soldiers131,305 and222,305. Native projection632/410 with source phone status strip excluded.",
                                      "depth": "The complete foreground table occludes Ryuka's lower body as recorded. The two soldiers remain in front of its near edge on native layer4; Ryuka is behind it on layer2.",
                                      "staging": "Two soldiers enter separately from the left, approach the table, then step back and leave left with a short stagger. Ryuka remains at his breakfast through the closing sigh, as observed in the source. Routes between observed positions are authored, not recovered bytecode.",
                                      "source_evidence": ["Temporary/story-scene-planning/scene-7910201-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910201-reveal-detail.jpg", "Temporary/story-scene-planning/scene-7910201-motion-detail.jpg"],
                                      "music": "Unchanged existing Exvius audio binding: "+music,
                                      "termination": "Standard native op24/op67/op4/op92 normal completion."}}
    scene["authoring_progress"] = {"runtime": "Individual native scene authored. Compilation, cumulative staging, headless and phone playback pending."}
    scene["status"] = "Native A Day in the Life of a Soldier authored with sixteen complete English pages, original actors, table depth and separate entrances/exits. Compilation and playback pending."
    fit_native_canvas(scene["native"])
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == scene["mission_id"])
        target.update({field: scene[field] for field in ("actors", "authored_textures", "dialogue", "native", "authoring_progress", "status")})
        r.save_source(current)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(pages), "commands": len(script.commands), "ready_to_compile": True}))


def native_eradication_duty(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910206")
    path = ROOT / "data/events/art/7910206-cross-corridor-background.png"
    if Image.open(path).size != (632, 1073):
        raise ValueError("The full cross corridor is required")
    provenance = "approved_offline_adaptation2026-12-15. Complete cross-shaped corridor and surrounding black void generated through Codex CLI native image_gen.imagegen from recording1x7O4LM1lUY:1117 after the required Data dump search. Tool/source/prompt evidence build/release/beta/r55/scene-7910206-cross-corridor-art.json. Generated artwork, not recovered archive pixels."
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910206_cross_corridor.png",
               "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": provenance}
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200001, 1)
    script.move(200001, *xy(167, 268), 2)
    for index in range(11):
        if index == 1:
            script.face(200001, 2)
        elif index == 2:
            script.visible(200002, True)
            script.face(200002, 1, wait=False)
            script.move(200002, *xy(167, 341), 3)
            script.face(200001, 0)
        elif index == 9:
            script.face(200002, 0)
            script.move(200002, *xy(167, 600), 4)
            script.visible(200002, False)
            script.move(200001, *xy(167, 286), 1)
        script.say(index)
    script.move(200001, *xy(167, 500), 2, wait=False)
    script.pause(100)
    pages = [
        ("Ryuka", "...That's as much as my pay will cover.", 1125.875),
        ("Ryuka", "Guess I'll head back to my room and take a nap.", 1129.125),
        ("Artless Aldore Soldier", "Hey, mercenary! Great timing!", 1133.75),
        ("Artless Aldore Soldier", "We can't deal with the monsters coming in from over there. Can you help?", 1137.0),
        ("Ryuka", "*Sigh* Give me a break. You can't even handle something like that?", 1142.75),
        ("Ryuka", "What are you all, a bunch of freshly-hatched chocobo chicks?", 1146.625),
        ("Artless Aldore Soldier", "Come on, don't say that. Next time I get something tastier than rations, I'll give you some.", 1152.75),
        ("Ryuka", "Fine...", 1155.125),
        ("Artless Aldore Soldier", "Alright! Come on, it's this way. Follow me!", 1160.75),
        ("Ryuka", "If these guys are chocobo chicks, then that makes me...", 1166.0),
        ("Ryuka", "...the sheep dog on the farm working for table scraps.", 1169.625)]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": "100014500" if name == "Ryuka" else "200100400",
                          "native_teller": name != "Ryuka", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
                       for name, ident in [("Ryuka", "100014500"), ("Aldore Soldier", "200100400")]]
    scene["authored_textures"] = [texture]
    scene["native"] = {"format_version": 1033, "room_id": 3, "start_position": [3, 13, 9],
                       "camera_origin": [492, 37], "camera_target": [812, 605], "dimensions": [20, 22],
                       "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(20)],
                       "objects": [{"name": "complete cross corridor and void", "texture": texture["sha256"], "provenance": provenance,
                                    "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}],
                       "actors": [{"event_id": 200001, "npc_id": 100014500, "xy": xy(167, 720)},
                                  {"event_id": 200002, "npc_id": 200100400, "xy": xy(167, 600), "initial_visible": False}],
                       **script.finish(),
                       "provenance": {"source": "1x7O4LM1lUY:1113.5-1172.5", "dialogue": "Eleven original English pages visually transcribed from the retained source sheet. The exact source spells sheep dog as two words and retains freshly-hatched.",
                                      "actor_positions": "Original common-sheet alpha matching: Ryuka167,474 at1117;167,268 at1120.58,1134.15 and1151.85;167,286 at1165.42;167,354 at1171. Soldier167,341 at1134.15 and1151.85. Errors17-22RGB. Projection632/410, phone status strip excluded.",
                                      "staging": "Ryuka walks north from below into the junction, turns left, then faces the approaching southern soldier. The soldier leaves south after the promise; Ryuka steps toward the lower branch and follows after the closing comparison. Camera remains fixed. Routes between observed positions are authored native moves, not recovered original commands.",
                                      "source_evidence": ["Temporary/story-scene-planning/scene-7910206-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910206-motion-detail.jpg"],
                                      "music": "Unchanged existing Exvius audio binding: "+music,
                                      "termination": "Standard native op24/op67/op4/op92 normal completion."}}
    scene["authoring_progress"] = {"runtime": "Individual native scene authored. Compilation, cumulative staging, headless and phone playback pending."}
    scene["status"] = "Native Eradication Duty authored with eleven original English pages, exact corridor footprint, original actors and source movement sequence. Compilation and playback pending."
    fit_native_canvas(scene["native"])
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == scene["mission_id"])
        target.update({field: scene[field] for field in ("actors", "authored_textures", "dialogue", "native", "authoring_progress", "status")})
        r.save_source(current)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(pages), "commands": len(script.commands), "ready_to_compile": True}))


def native_unreasonable_command(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910208")
    path = ROOT / "data/events/art/7910208-command-office-background.png"
    if Image.open(path).size != (632, 692):
        raise ValueError("The complete original office composition is required")
    provenance = "approved_offline_adaptation2026-12-15. Complete office generated through Codex CLI native image_gen.imagegen from recording1x7O4LM1lUY:1312.435 after the required Data dump search. Original source/prompt/tool report build/release/beta/r55/scene-7910208-command-office-art.json. Generated artwork, not original archive pixels."
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910208_office.png",
               "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": provenance}
    anger = recover_owned_figure(scene, 1379, 1310.875, [178, 215, 226, 256], "anger-emote")
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200002, 2)
    script.move(200002, *xy(112, 198), 1)
    script.move(200002, *xy(237, 198), 1)
    script.move(200002, *xy(112, 198), 1, wait=False)
    script.visible(200001, True)
    script.face(200001, 1, wait=False)
    script.move(200001, *xy(167, 309), 2, wait=False)
    script.pause(180)
    for index in range(23):
        if index == 1:
            script.move(200002, *xy(167, 235), 1)
            script.face(200002, 0)
        elif index == 4:
            script.face(200002, 1)
        elif index == 6:
            script.move(200002, *xy(167, 198), 1, wait=False)
        elif index == 8:
            script.face(200002, 0)
        elif index == 11:
            script.move(200002, *xy(167, 217), 1)
            script.face(200002, 0)
        elif index == 13:
            script.face(200002, 1)
        elif index == 15:
            script.move(200002, *xy(167, 235), 1)
            script.face(200002, 0)
        elif index == 18:
            script.move(200002, *xy(167, 254), 2, wait=False)
            script.move(200001, *xy(167, 327), 2)
            script.face(200001, 1)
            script.visible(200003, True)
            script.pause(80)
            script.visible(200003, False)
            script.move(200002, *xy(167, 217), 1)
            script.face(200002, 1)
        elif index == 20:
            script.face(200002, 0)
        elif index == 21:
            script.move(200002, *xy(167, 290), 2)
            script.face(200002, 0)
        script.say(index)
    script.face(200001, 0)
    script.move(200001, *xy(167, 600), 2, wait=False)
    script.pause(90)
    pages = [
        ("Ryuka", "You called?", 1310.875),
        ("Division Commander", "Finally! You're late!", 1314.5),
        ("Ryuka", "I don't know what's going on, but I expect better treatment from all of you.", 1318.25),
        ("Ryuka", "Your Aldore soldiers don't work at all, and I get worn out from picking up all the slack.", 1324.0),
        ("Division Commander", "Hmph. At least we agree that my men are useless.", 1328.0),
        ("Division Commander", "They're getting thrashed by a wild coeurl rider for crying out loud!", 1332.125),
        ("Division Commander", "Such a thing was unheard of in my former squad! This group is such an embarrassment!", 1334.125),
        ("Ryuka", "A wild coeurl rider?", 1338.375),
        ("Division Commander", "That's right. Some crazy woman riding a coeurl who lives near Quicksand Valley.", 1340.375),
        ("Division Commander", "She attacks anyone who gets too close to her territory. It's been a real pain.", 1344.5),
        ("Ryuka", "Well, ain't that a bummer.", 1348.625),
        ("Division Commander", "She will not stand in our way for long, for all of Paladia belongs to Aldore!", 1353.125),
        ("Division Commander", "Living here without permission, even attacking Aldore troops... It is completely unacceptable!", 1357.25),
        ("Division Commander", "But those opportunists at Crystallis HQ just tell me to ignore her.", 1359.0),
        ("Ryuka", "Then why don't you? Doing what your bosses say is the easiest way to get promoted, right?", 1363.375),
        ("Division Commander", "Don't be daft! This is exactly what I need! If my squad exterminates that woman...", 1369.25),
        ("Division Commander", "We'll finally be removed from this absurd assignment, and I'll be back on track to climb the ranks!!", 1373.375),
        ("Ryuka", "Haha. But the truth is, things aren't going so well, right?", 1376.875),
        ("Division Commander", "Urgh! They most certainly are not! My men come back, battered within an inch of their lives...", 1385.875),
        ("Division Commander", 'And everyone gives the same excuse: "She\'s monstrously strong." What an idiotic thing to report!', 1388.25),
        ("Division Commander", "Reports like that remind me why I hired you.", 1393.0),
        ("Division Commander", "Ryuka! Your orders are to kill the coeurl rider! My men are yours to use as you see fit!", 1398.375),
        ("Ryuka", "I don't need anyone slowing me down. I'll work alone.", 1401.5)]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": "100014500" if name == "Ryuka" else "200100500",
                          "native_teller": name != "Ryuka", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
                       for name, ident in [("Ryuka", "100014500"), ("Guard", "200100500")]]
    scene["authored_textures"] = [texture]
    w, h = anger["native_size"]
    scene["native"] = {"format_version": 1033, "room_id": 4, "start_position": [4, 13, 9],
                       "camera_origin": [492, 37], "camera_target": [812, 605], "dimensions": [20, 22],
                       "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(20)],
                       "objects": [{"name": "complete commander's office", "texture": texture["sha256"], "provenance": provenance,
                                    "parts": [{"rectangle": [0, 0, 632, 692], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}],
                       "actors": [{"event_id": 200001, "npc_id": 100014500, "xy": xy(167, 720), "initial_visible": False},
                                  {"event_id": 200002, "npc_id": 200100500, "xy": xy(256, 198)},
                                  {"event_id": 200003, "event_kind": 0, "xy": xy(*anger["bounds_video"][:2]),
                                   "image": {"atlas_id": 30003, "name": "scene_7910208_anger.png", "source": anger["path"],
                                             "sha256": anger["sha256"], "provenance": anger["provenance"],
                                             "event_fields": [w, h, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}}],
                       **script.finish(),
                       "provenance": {"source": "1x7O4LM1lUY:1299.625-1406.375", "dialogue": "Twenty-three English pages transcribed from all planned source timestamps. Partial page9 completed from1344.5s. No page was dropped because the current stable OCR index omitted this entire office interval.",
                                      "cast": "The original blue cap/uniform matches existing Guard200100500, not the helmeted Aldore Officer200100410. The source's Division Commander name is retained as a local native teller.",
                                      "actor_positions": "All recorded positions, directions and original-sheet error scores are retained in build/release/beta/r55/scene-7910208-actor-source.json. Pacing uses the observed left112/right237/center167 positions and vertical198,217,235,254,290 positions. Ryuka enters to309, retreats to327 and leaves south.",
                                      "staging": "Opening officer pacing, Ryuka's entry during his first line, officer's approach and turns, angry approach and source-owned anger bubble, retreat, renewed approach and Ryuka's departure. Intermediate paths are authored native moves, not recovered commands. The source camera stays fixed.",
                                      "anger": anger,
                                      "source_evidence": ["Temporary/story-scene-planning/scene-7910208-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910208-motion-detail.jpg"],
                                      "music": "Unchanged existing Exvius audio binding: "+music,
                                      "termination": "Standard native op24/op67/op4/op92 normal completion."}}
    scene["authoring_progress"] = {"runtime": "Individual native scene authored. Compilation, cumulative staging, headless and phone playback pending."}
    scene["status"] = "Native An Unreasonable Command authored with twenty-three complete English pages, original blue-uniformed commander/Ryuka, source pacing and anger effect. Compilation and playback pending."
    fit_native_canvas(scene["native"])
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == scene["mission_id"])
        target.update({field: scene[field] for field in ("actors", "authored_textures", "dialogue", "native", "authoring_progress", "status")})
        r.save_source(current)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(pages), "commands": len(script.commands), "ready_to_compile": True}))


def fit_native_canvas(native):
    """Retain measured event centers at the proven authored portrait baselines."""
    if "existing_map" in native or "existing_map_extension" in native:
        return False
    camera_y = max(struct.unpack(">BhhBB", bytes.fromhex(command["payload_hex"]))[2]
                   for command in native["commands"] if command["op"] == 6
                   and len(bytes.fromhex(command["payload_hex"])) == 7
                   and bytes.fromhex(command["payload_hex"])[0] == 0)
    width, old_height = native["dimensions"]
    height = max(old_height, math.ceil(max(1385, camera_y+692.5)/58))
    native["terrain"].extend({"xy": [x, y], "layers": [None]*5}
                             for y in range(old_height, height) for x in range(width))
    native["dimensions"][1] = height
    native["provenance"]["canvas_baselines"] = {
        "reference": [640, 1136], "authored_portrait_type33": [640, 1385],
        "camera_max_y": camera_y, "minimum_canvas_rows": height,
        "rule": "ceil(max(1385, maximum absolute cameraY+692.5)/58), preserving any already larger room",
        "source": "custom-engine/src/edits/display_geometry.h:169. Original MapDrawManager initialize/eventScrlLayer/updateLayer path and existing display.cpp updateContentRect. Blank rows only; actual-device framing pending."}
    return height != old_height


def set_native_npc_frame_dimensions(native):
    """Apply the pinned original reader's explicit frame rectangle fields."""
    dimensions = {100014310: [116, 116], 100014320: [116, 116], 100007400: [58, 116],
                  100001600: [58, 116], 100001700: [58, 116], 100001800: [116, 116],
                  100001900: [58, 116], 100002000: [58, 116]}
    affected = {}
    for actor in native["actors"]:
        size = dimensions.get(actor.get("npc_id"))
        if size is None or "image" in actor:
            continue
        fields = list(actor.get("event_fields", [58, 58, 23, 52, 58, 58, 186]))
        actor["event_fields"] = [*size, *fields[2:]]
        affected[str(actor["event_id"])] = {"npc_id": str(actor["npc_id"]), "frame_size": size}
    if affected:
        native["provenance"]["npc_frame_dimensions"] = {
            "source": "Pinned original reader proof build/release/beta/r55/scene-755-large-npc-frame-correction.json, supplied by root. MapEventData first two shorts feed MapObjCommon setSize and native drawObject textureRect/update UV stride. NPC getTexture supplies filename and does not override frame size.",
            "original_art": "Complete original npc100014310.png and npc100014320.png are464x464 with native116x116 frames; npc100007400.png is232x464 with native58x116 frames. Existing master IDs/sheets unchanged.",
            "actors": affected, "preserved": "Only first two event_fields changed. Existing anchor, collision, scale, direction and timing fields preserved."}


def commit_scene(scene, script, *, room, dimensions, objects, native_actors, actors, textures, dialogue, provenance, status, camera_target=None, camera_origin=None, terrain=None, start_position=None):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    for line in dialogue:
        if line.get("display_name") == "Hyoh" and line.get("actor_npc_id") == "100006800":
            line["native_teller"] = True
    scene["actors"], scene["authored_textures"], scene["dialogue"] = actors, textures, dialogue
    scene["native"] = {"format_version": 1033, "room_id": room, "start_position": start_position or [room, 13, 9],
                       "camera_origin": camera_origin or [492, 37], "camera_target": camera_target or [812, 605], "dimensions": dimensions,
                       "terrain": terrain if terrain is not None else [{"xy": [x, y], "layers": [None]*5} for y in range(dimensions[1]) for x in range(dimensions[0])],
                       "objects": objects, "actors": native_actors, **script.finish(), "provenance": provenance}
    set_native_npc_frame_dimensions(scene["native"])
    fit_native_canvas(scene["native"])
    scene.setdefault("authoring_progress", {})["runtime"] = "Individual native scene authored. Compilation, cumulative staging, headless and phone playback pending."
    scene["status"] = status+" Compilation and playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == scene["mission_id"])
        fields = ("actors", "authored_textures", "dialogue", "native", "authoring_progress", "status")
        if "animation_assets" in scene:
            fields += ("animation_assets",)
        target.update({field: scene[field] for field in fields})
        r.save_source(current)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(dialogue), "commands": len(script.commands), "ready_to_compile": True}))


def touch_animation_assets():
    """Own each whole generated figure once and retain all motion frames."""
    import recreate_story_scenes as r
    mounted_path = ROOT / "data/events/art/7910306-mounted-ready-animation.png"
    source = np.array(Image.open(mounted_path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((source[:, :, 3] > 32).astype(np.uint8))
    mounted = {"path": mounted_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(mounted_path.read_bytes()).hexdigest(),
               "alpha_threshold": 32, "frame_count": 8, "frame_component_groups": [[i] for i in range(1, 9)],
               "components": {str(i): stats[i].tolist() for i in range(1, 9)}, "frame_size": [190, 190],
               "source_pivots": [[226, 373], [668, 375], [1112, 375], [1554, 376], [226, 812], [669, 812], [1112, 810], [1554, 812]],
               "target_pivot": [84, 144], "normalization": "uniform", "frame_ticks": 10,
               "ownership": "Eight complete connected mounted figures selected by reviewed2D alpha-component identity in motion order. Whole riders, mounts, spears, whiskers and connected shadows retained; nearby detached pixels belong through the established2D ownership exporter. No row/column/grid/gap partition. Foot/shadow pivots keep the recorded planted stance while the weapon changes bounds.",
               "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "1x7O4LM1lUY:1918.8-1923",
                              "generation": "Entire eight-frame draw, settle and four-frame held loop generated in one Codex CLI native image_gen.imagegen call.",
                              "generation_report": "build/release/beta/r55/scene-7910306-mounted-ready-generation.json",
                              "limitations": "Generated video-reference adaptation. Hind feet naturally overlap in this front view; minor silhouette/detail differences remain. Not original archive pixels."}}
    frames = r.generated_animation_frames(mounted)
    mounted["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    mounted["native_held_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(mounted, frames[4:8])).hexdigest()
    mist_path = ROOT / "data/events/art/7910306-canyon-mist-animation.png"
    mist_image = np.array(Image.open(mist_path).convert("RGBA"))
    _, _, mist_stats, centers = cv2.connectedComponentsWithStats((mist_image[:, :, 3] > 1).astype(np.uint8))
    candidates = [i for i in range(1, len(mist_stats)) if mist_stats[i, 4] > 10000]
    if len(candidates) != 4:
        raise ValueError("Each complete mist patch needs unambiguous two-dimensional ownership")
    # Component identity and visual motion order, without artwork partitions.
    first = min(candidates, key=lambda i: np.linalg.norm(centers[i]-[380, 260]))
    second = min(candidates, key=lambda i: np.linalg.norm(centers[i]-[1140, 260]))
    third = min(candidates, key=lambda i: np.linalg.norm(centers[i]-[380, 770]))
    fourth = min(candidates, key=lambda i: np.linalg.norm(centers[i]-[1140, 770]))
    selected = [first, second, third, fourth]
    if len(set(selected)) != 4:
        raise ValueError("Ambiguous complete mist ownership")
    mist = {"path": mist_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(mist_path.read_bytes()).hexdigest(),
            "alpha_threshold": 1, "alpha_scale": .22, "frame_count": 4,
            "frame_component_groups": [[i] for i in selected], "components": {str(i): mist_stats[i].tolist() for i in selected},
            "frame_size": [240, 160], "content_size": [220, 110], "alignment": "center", "normalization": "uniform", "frame_ticks": 30,
            "ownership": "Four whole connected mist bodies owned by their reviewed2D alpha components and explicit motion identities. Distant alpha-1 generation speckle is unowned background; complete soft bodies retain their native nearby halo. No row/column/grid/gap slicing.",
            "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "1x7O4LM1lUY:1934.65-1944.655",
                           "generation": "All four drifting patches generated in one Codex CLI native image_gen.imagegen call.",
                           "generation_report": "build/release/beta/r55/scene-7910306-canyon-mist-generation.json",
                           "opacity": "Raw generated source is preserved. Its overly opaque core is normalized after2D ownership with explicit alpha_scale0.22, yielding roughly20-percent peak opacity to match the faint source overlay.",
                           "limitations": "Generated atmospheric adaptation, not recovered archive pixels or exact original timing."}}
    mist_frames = r.generated_animation_frames(mist)
    mist["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in mist_frames]
    mist["native_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(mist, mist_frames)).hexdigest()
    return {"mounted_ready": mounted, "canyon_mist": mist}


def recorded_pecciotta_ready(value, scene):
    """Own both complete source blades over his unchanged original NPC body."""
    background = np.array(source_frame(value, scene, 1911.595))
    registered = cv2.warpAffine(background, np.array([[1, 0, 0], [0, 1, -55]], np.float32),
                                (background.shape[1], background.shape[0]))
    times = [1943.625, 1943.75, 1943.875, 1944.0]
    frames, evidence = [], []
    for seconds in times:
        source = np.array(source_frame(value, scene, seconds))
        difference = np.max(np.abs(source.astype(np.int16)-registered.astype(np.int16)), axis=2)
        red, green, blue = [source[:, :, c].astype(np.float32) for c in range(3)]
        binary = np.zeros(difference.shape, np.uint8)
        blue_blades = (blue > red*1.1) & (blue > green*1.05) & (blue > 50)
        binary[300:384, 204:280] = blue_blades[300:384, 204:280]*255
        _, labels, stats, centers = cv2.connectedComponentsWithStats(binary)
        candidates = [i for i in range(1, len(stats)) if stats[i, 4] >= 20]
        if len(candidates) != 2:
            raise ValueError("Both whole blue crescent blades must be identifiable")
        owned = np.isin(labels, candidates).astype(np.uint8)*255
        support = cv2.dilate(owned, np.ones((9, 9), np.uint8))
        # Cool silver rim and dark blue outline belong to each complete blade.
        # Brown terrain and the unchanged NPC body are outside their ownership.
        owned = ((support > 0) & (difference > 8) & (blue >= red*.8) & (blue >= green*.85)).astype(np.uint8)*255
        yy, xx = np.nonzero(owned)
        bounds = [int(xx.min())-3, int(yy.min())-3, int(xx.max())+4, int(yy.max())+4]
        figure = Image.fromarray(np.dstack((source, owned))).crop(bounds)
        figure = figure.resize(tuple(round(n*632/410) for n in figure.size), Image.Resampling.LANCZOS)
        frame = Image.new("RGBA", (108, 132))
        frame.alpha_composite(figure, (round((bounds[0]-202)*632/410), round((bounds[1]-305)*632/410)))
        frames.append(frame)
        evidence.append({"source_seconds": seconds, "blade_components": {str(i): stats[i].tolist() for i in candidates}, "whole_bounds_video": bounds})
    strip = Image.new("RGBA", (108*4, 132))
    for index, frame in enumerate(frames):
        strip.alpha_composite(frame, (108*index, 0))
    path = ROOT / "data/events/art/7910306-pecciotta-ready-original.png"
    strip.save(path)
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "frame_size": [108, 132], "frame_ticks": 8, "frame_count": 4, "source_frames": evidence,
            "provenance": "Original recording1x7O4LM1lUY. Both complete blue crescent blades, their cool silver rims and dark blue outlines selected by two-dimensional color/difference ownership against the earlier vacated ground at1911.595 registered by the observed55px camera shift. Pecciotta's body remains his unchanged original NPC sheet. Four source frames assembled only after complete object ownership. No row/column/grid/gap partition or invented weapon artwork.125ms source sampling maps to eight native ticks."}


def native_cabin_mountains(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910301")
    image_path = ROOT / "data/events/art/7910301-mansion-lobby-background.png"
    rail_path = ROOT / "data/events/art/7910301-complete-upper-railing.png"
    door_path = ROOT / "data/events/art/7910301-open-door.png"
    if Image.open(image_path).size != (832, 1124) or Image.open(door_path).size != (112, 158):
        raise ValueError("Complete mansion and source-specific open door are required")
    if Image.open(door_path).convert("RGBA").getpixel((56, 79))[3] != 255:
        raise ValueError("The observed black doorway interior must be opaque")
    base_provenance = "approved_offline_adaptation2026-12-15. Codex CLI native image_gen.imagegen edit of the registered whole-frame guide from recording1x7O4LM1lUY:1514.48,1536.963,1566.287,1588.77. Measured source offsets0,0/0,108/55,279/129,279. Required Data dump search complete. Full tool/prompt/source report build/release/beta/r55/scene-7910301-mansion-lobby-art.json. Generated reconstruction, not original pixels; approximately4px clock displacement is documented. The earlier misplaced candidate was rejected."
    textures = [{"path": image_path.relative_to(ROOT).as_posix(), "name": "scene_7910301_mansion.png",
                 "sha256": hashlib.sha256(image_path.read_bytes()).hexdigest(), "provenance": base_provenance},
                {"path": rail_path.relative_to(ROOT).as_posix(), "name": "scene_7910301_upper_rail.png",
                 "sha256": hashlib.sha256(rail_path.read_bytes()).hexdigest(),
                 "provenance": base_provenance+" Complete upper balustrade with right return, posts, carved spindles and lower plinth selected by connected two-dimensional wood ownership plus its individually traced lower plinth silhouette. Safe own-object bounds355,233,634,544. No row/grid/gap slicing."}]
    sweat = recover_owned_figure(scene, 1588.77, 1586.25, [160, 220, 210, 269], "sweat-emote")
    ellipsis = recover_owned_figure(scene, 1574, 1575, [218, 220, 270, 271], "ellipsis-emote")
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    def graphic(eid, evidence, name, camera_offset):
        width, height = evidence["native_size"]
        x, y = evidence["bounds_video"][:2]
        return {"event_id": eid, "event_kind": 0, "xy": xy(x+camera_offset[0], y+camera_offset[1]),
                "image": {"atlas_id": 30000+eid-200000, "name": name, "source": evidence["path"], "sha256": evidence["sha256"],
                          "provenance": evidence["provenance"], "event_fields": [width, height, 0, 0, 0, 0, 100],
                          "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}}
    native_actors = [{"event_id": 200001, "npc_id": 100014400, "xy": xy(281, 157)},
                     {"event_id": 200002, "npc_id": 100014600, "xy": xy(281, 217)},
                     {"event_id": 200003, "npc_id": 200107000, "xy": xy(281, 474)},
                     {"event_id": 200004, "npc_id": 200107100, "xy": xy(318, 657)},
                     graphic(200005, ellipsis, "scene_7910301_ellipsis.png", [55, 279]),
                     graphic(200006, sweat, "scene_7910301_sweat.png", [129, 279]),
                     {"event_id": 200007, "event_kind": 0, "xy": [928, 171],
                      "image": {"atlas_id": 30007, "name": "scene_7910301_open_door.png", "source": door_path.relative_to(ROOT).as_posix(),
                                "sha256": hashlib.sha256(door_path.read_bytes()).hexdigest(),
                                "provenance": "approved_offline_adaptation2026-12-15. One complete generated open frame/arch/threshold/shadow from this mansion's closed generated door and original1503.5 open state. Opaque black interior. Tool/source report build/release/beta/r55/scene-7910301-open-door-art.json. Native visibility toggle, no invented swing.",
                                "event_fields": [112, 158, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000010100", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200003, 1, wait=False)
    script.face(200004, 3, wait=False)
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.move(200002, *xy(281, 254), 1, wait=False)
    script.move(200001, *xy(281, 217), 1)
    script.face(200001, 1)
    script.visible(200007, False)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    for index in range(22):
        if index == 1:
            script.face(200001, 2)
        elif index == 3:
            script.move(200002, *xy(226, 254), 2)
            script.move(200002, *xy(226, 291), 2)
            script.move(200002, *xy(171, 291), 2)
            script.move(200002, *xy(171, 327), 2)
            script.move(200002, *xy(61, 327), 2)
            script.move(200002, *xy(61, 364), 2, wait=False)
            script.move(200001, *xy(226, 217), 2)
            script.move(200001, *xy(226, 254), 2, wait=False)
            script.camera(812, 718, 2)
        elif index == 4:
            script.move(200001, *xy(171, 254), 2)
            script.move(200001, *xy(171, 290), 2)
            script.move(200001, *xy(61, 290), 2)
            script.move(200001, *xy(61, 327), 2)
            script.face(200001, 0, wait=False)
            script.face(200002, 1)
        elif index == 7:
            script.move(200002, *xy(61, 510), 2)
            script.move(200002, *xy(106, 510), 2)
            script.move(200002, *xy(106, 548), 2, wait=False)
            script.move(200001, *xy(61, 435), 2, wait=False)
            script.camera(812, 952, 2)
        elif index == 8:
            script.move(200002, *xy(263, 548), 2, wait=False)
            script.move(200001, *xy(61, 510), 2)
            script.move(200001, *xy(106, 510), 2)
            script.move(200001, *xy(106, 548), 2)
            script.move(200001, *xy(208, 548), 2, wait=False)
            script.camera(897, 1036, 2)
            script.face(200001, 3, wait=False)
            script.face(200002, 2)
        elif index == 10:
            script.face(200001, 1)
        elif index == 11:
            script.face(200001, 3)
        elif index == 13:
            script.face(200002, 0)
        elif index == 15:
            script.face(200002, 2)
        elif index == 16:
            script.face(200001, 0)
        elif index == 17:
            script.face(200003, 3, wait=False)
            script.move(200003, *xy(465, 474), 2, wait=False)
            script.face(200004, 0, wait=False)
            script.move(200004, *xy(318, 780), 2, wait=False)
            script.visible(200005, True)
            script.pause(80)
            script.visible(200005, False)
            script.move(200002, *xy(238, 548), 1)
            script.face(200002, 2)
            script.face(200001, 3)
        elif index == 19:
            script.move(200002, *xy(337, 548), 2, wait=False)
            script.camera(1011, 1036, 2)
            script.face(200001, 3)
        elif index == 20:
            script.move(200001, *xy(282, 548), 2)
            script.face(200001, 3)
            script.face(200002, 2)
        elif index == 21:
            script.move(200002, *xy(465, 613), 2, wait=False)
            script.visible(200006, True)
            script.face(200001, 0)
        script.say(index)
    script.visible(200006, False)
    script.move(200001, *xy(465, 613), 2, wait=False)
    script.pause(110)
    pages = [
        ("Shinju", "Wasn't that amazing? The Aldore soldiers were all scattered and wiped out in the blink of an eye.", 1509.5),
        ("Shinju", "What a fascinating creature! I'd love to try riding it someday.", 1512.625),
        ("Pecciotta", "Hm... That coeurl rider went a little overboard, don't you think?", 1516.25),
        ("Shinju", "Huh? Why do you say that? She's beating up on Aldore, you know?", 1522.375),
        ("Pecciotta", "Try using your head for once. This part of Crystallis is quite remote.", 1528.5),
        ("Pecciotta", "There are some important facilities that are well-guarded, but the other deployed units are nothing but fodder.", 1531.125),
        ("Pecciotta", "If that coeurl rider keeps causing trouble, they might actually send someone with some skill.", 1535.125),
        ("Shinju", "Hm... I don't get it. Break it down for me.", 1540.125),
        ("Pecciotta", "Anything that draws too much attention to this area is bad news for the manor and the Madam.", 1551.25),
        ("Shinju", "Ah, ha!", 1553.75),
        ("Shinju", "So that means...those two are bad for the Madam.", 1555.875),
        ("Shinju", "How about we take care of them ourselves?", 1557.25),
        ("Shinju", "There's no way those Aldore wimps would stand a chance.", 1559.0),
        ("Pecciotta", "You're right. It's on us to remove any and all obstacles in the Madam's way.", 1562.25),
        ("Shinju", "Awesome. I knew you'd be on board, Pecciotta!", 1566.25),
        ("Shinju", "The other Soiree members are kinda...meh.", 1568.5),
        ("Shinju", "Compared to them, you're not just a good boy...you're the best boy!", 1571.625),
        ("Pecciotta", "Shinju, I have a very short temper. I'll allow it this time because we are friends, but...", 1577.25),
        ("Pecciotta", "There will not be a second time. Remember that well.", 1580.0),
        ("Shinju", "Huh? Did I say something wrong?", 1583.0),
        ("Pecciotta", "I will explain as we walk. Let's start with the history of the beastmen.", 1586.25),
        ("Shinju", "Come on, really? Sounds like it's gonna take ages...", 1590.875)]
    actor_refs = [("Shinju", "100014400"), ("Pecciotta", "100014600"), ("General Steward", "200107000"), ("Office Worker", "200107100")]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in actor_refs]
    dialogue = [{"display_name": name, "actor_npc_id": "100014400" if name == "Shinju" else "100014600", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    rail_size = Image.open(rail_path).size
    objects = [{"name": "complete connected mansion", "texture": textures[0]["sha256"], "provenance": base_provenance,
                "parts": [{"rectangle": [0, 0, 832, 1124], "translation": [492, 37], "scale_percent": 100, "layer": 1}]},
               {"name": "complete foreground upper balustrade", "texture": textures[1]["sha256"], "provenance": textures[1]["provenance"],
                "parts": [{"rectangle": [0, 0, *rail_size], "translation": [847, 270], "scale_percent": 100, "layer": 3}]}]
    provenance = {"source": "1x7O4LM1lUY:1502.75-1600.5", "dialogue": "Twenty-two original English pages transcribed from the retained source sheet, preserving Soiree, Madam, the ellipses and the name Pecciotta.",
                  "scenery": base_provenance, "camera": "Whole source images registered with SIFT/RANSAC. Initial0,0; first stair hold0,73; lower stair0,225; clock lobby55,279; final right pan129,279. Corresponding native targets812,605 /812,718 /812,952 /897,1036 /1011,1036. No recovered tile-grid claim.",
                  "actors": "All22 source measurements, directions, feature inliers and original-sheet RGB errors retained in build/release/beta/r55/scene-7910301-actor-source.json. Stair routes connect the observed poses in the native axis-ordered movement format, not claimed as original bytecode.",
                  "depth": "The complete balustrade and right return retain rail/body depth and transparent spaces between the individually owned spindles. Lower plinth and attached posts are included, not trimmed off.",
                  "door": "Actual source1503.5-1504.5 is fully open;1505 is closed after Shinju turns north. Native opcode12 toggles one complete generated open-door graphic over the closed backdrop. No unobserved swing animation.",
                  "effects": {"Pecciotta_ellipsis": ellipsis, "Shinju_sweat": sweat, "Shinju_gesture": "Existing north/south/right-facing common-sheet poses retained, including the source turns and excited arm poses. No invented effect artwork."},
                  "staff": "Original General Steward200107000 at world281,474, north-facing at clock, turns and walks right after the best-boy remark (observed source1573 at302,195, camera55,279). Original maid graphic200107100 at world318,657, leaves below the dialogue edge in the same interval.",
                  "source_evidence": ["Temporary/story-scene-planning/scene-7910301-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910301-opening-source.jpg", "Temporary/story-scene-planning/scene-7910301-door-motion.jpg", "Temporary/story-scene-planning/scene-7910301-staff-exits.jpg"],
                  "music": "Unchanged existing Exvius audio binding: "+music, "termination": "Standard native op24/op67/op4/op92 normal completion."}
    commit_scene(scene, script, room=5, dimensions=[28, 26], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Cabin Beyond the Mountains authored with22 original English pages, full connected mansion and pans, source-specific door states, stair/rail depth, original cast/staff and recorded emotes.")


def native_touch_go(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910306")
    path = ROOT / "data/events/art/7910306-rock-ravine-background.png"
    if Image.open(path).size != (632, 1073):
        raise ValueError("The complete original ravine composition is required")
    provenance_art = "approved_offline_adaptation2026-12-15. Complete rocky ravine generated in one Codex CLI native image_gen.imagegen call from recording1x7O4LM1lUY:1911.595 after the required Data dump search. Full prompt/tool/source report build/release/beta/r55/scene-7910306-rock-ravine-art.json. Generated reconstruction, not original pixels; minor rock/pool contour differences remain."
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910306_ravine.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": provenance_art}
    animations = touch_animation_assets()
    blades = recorded_pecciotta_ready(value, scene)
    scene["animation_assets"] = animations
    mounted = animations["mounted_ready"]
    mist = animations["canyon_mist"]
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    sheet = r.native_npc_sheet("100014320")[:116, :116]
    yy, xx = np.nonzero(sheet[:, :, 3] > 40)
    body_pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    original_anchor = xy(164, 231)
    mounted_xy = [round(original_anchor[0]+body_pivot[0]*1.86-84), round(original_anchor[1]+body_pivot[1]*1.86-144)]
    native_actors = [{"event_id": 200001, "npc_id": 100014400, "xy": xy(153, 543)},
                     {"event_id": 200002, "npc_id": 100014600, "xy": xy(202, 452)},
                     {"event_id": 200003, "npc_id": 100014320, "xy": xy(146, 212)}]
    for index in range(4):
        native_actors.append({"event_id": 200004+index, "event_kind": 0, "xy": mounted_xy,
            "image": {"atlas_id": 30004+index, "name": f"scene_7910306_mounted_draw_{index}.png",
                      "generated_frame": {"animation": "mounted_ready", "index": index}, "sha256": mounted["native_frame_sha256"][index],
                      "event_fields": [190, 190, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}})
    native_actors += [
        {"event_id": 200008, "event_kind": 0, "xy": mounted_xy,
         "image": {"atlas_id": 30008, "name": "scene_7910306_mounted_hold.png",
                   "generated_strip": {"animation": "mounted_ready", "frame_indices": [4, 5, 6, 7]}, "sha256": mounted["native_held_strip_sha256"],
                   "event_fields": [190, 190, 0, 0, 0, 0, 100], "page_image_hex": "0000000001040c00030000", "page_flags_hex": "00000000"}},
        {"event_id": 200009, "event_kind": 0, "xy": xy(202, 323),
         "image": {"atlas_id": 30009, "name": "scene_7910306_pecciotta_blades.png", "source": blades["path"], "sha256": blades["sha256"],
                   "provenance": blades["provenance"], "event_fields": [108, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000001040800030000", "page_flags_hex": "00000000"}},
        {"event_id": 200010, "event_kind": 0, "xy": [1000, 110],
         "image": {"atlas_id": 30010, "name": "scene_7910306_mist.png", "generated_strip": {"animation": "canyon_mist"}, "sha256": mist["native_strip_sha256"],
                   "event_fields": [240, 160, 0, 0, 0, 0, 100], "page_image_hex": "0000000001041e00050000", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200003, 0, wait=False)
    script.move(200002, *xy(202, 360), 2, wait=False)
    script.move(200001, *xy(153, 360), 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    for index in range(10):
        if index == 1:
            script.face(200002, 2)
        elif index == 2:
            script.move(200002, *xy(202, 323), 2, wait=False)
            script.move(200003, *xy(164, 231), 2)
            script.face(200002, 1)
        elif index == 3:
            script.visible(200003, False)
            script.visible(200009, True)
            script.move(200002, *xy(202, 419), 4, wait=False)
            script.move(200009, *xy(202, 419), 4, wait=False)
            script.camera(812, 690, 2, wait=False)
            script.face(200001, 0, wait=False)
            for frame in range(4):
                script.visible(200004+frame, True)
                script.pause(10)
                script.visible(200004+frame, False)
            script.visible(200008, True)
            script.face(200002, 1)
        elif index == 6:
            script.move(200002, *xy(202, 360), 2, wait=False)
            script.move(200009, *xy(202, 360), 2)
            script.face(200002, 1, wait=False)
            script.face(200001, 1)
            script.visible(200010, True)
        elif index == 9:
            script.face(200001, 3)
        script.say(index)
    script.pause(60)
    pages = [
        ("Shinju", "Pecciotta! Here they are!", 1915.125),
        ("Pecciotta", "They finally decided to show up, huh?", 1917.375),
        ("Pecciotta", "Hey there, lady. We're...", 1920.0),
        ("Pecciotta", "...What a rude one. Won't even let me say hello.", 1926.25),
        ("Shinju", "If we have to fight anyway, saying hello's kinda pointless, no?", 1929.25),
        ("Shinju", "I highly doubt she can even talk.", 1931.375),
        ("Pecciotta", "Whether she can talk or not, she certainly doesn't seem to be in the mood to listen.", 1933.625),
        ("Pecciotta", "Too bad. Looks like fighting is the only way.", 1936.0),
        ("Pecciotta", "But if she's as strong as you say, Shinju, we'll at least have a fun battle.", 1940.75),
        ("Shinju", "Of course it'll be fun. When have I ever been wrong!?", 1944.375)]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Shinju", "100014400"), ("Pecciotta", "100014600"), ("Nalu & Est", "100014320")]]
    dialogue = [{"display_name": name, "actor_npc_id": "100014400" if name == "Shinju" else "100014600", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    objects = [{"name": "complete rock ravine and pools", "texture": texture["sha256"], "provenance": provenance_art,
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:1906.375-1949.875", "dialogue": "Ten complete original English pages transcribed from the retained source sheet. Nalu remains silent; no invented response or altered speaker label.",
                  "scenery": provenance_art,
                  "actor_positions": "Original-source measurements in build/release/beta/r55/scene-7910306-actor-source.json. Initial clear-frame Shinju153,543 and Pecciotta202,452 approach153,360 and202,360. Pecciotta advances to323, recoils to world419 during the mounted action, then returns360. Nalu/Est advances from146,212 to164,231. Source camera moves55px south, native target812,690.",
                  "mounted_scale": "Existing NPC master100014320 explicitly specifies116x116 source frames. The actual original figure matches this scene at186-percent with RGB error16.18, compared with35.54 at100-percent. Native image pivots for generated complete figures use the unchanged original sprite's own alpha feet/body center: "+str(body_pivot),
                  "mounted_action": "Eight motion frames in one generation. All normalized via complete2D ownership. Frames0-3 play once, followed only by held frames4-7; the draw is never restarted by the held loop. No individual frame generation or slicing.",
                  "Pecciotta_weapons": blades,
                  "mist": "The source's upper-right haze is a separate four-frame generated mist overlay, normalized after whole2D ownership with alpha_scale0.22. The raw overly opaque source and its factual report remain preserved. It is revealed with the later confrontation and is not baked into terrain.",
                  "movement": "Original NPC sheets remain for Shinju and Pecciotta, with complete original blue blade silhouettes attached in source coordinates. Intermediate movement between observed poses is authored native action, not claimed recovered original bytecode.",
                  "source_evidence": ["Temporary/story-scene-planning/scene-7910306-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910306-mounted-action-reference.jpg", "Temporary/story-scene-planning/scene-7910306-pecciotta-ready-reference.png"],
                  "music": "Unchanged existing Exvius audio binding: "+music, "termination": "Established final fade and normal op24/op67/op4/op92 completion. No invented battle wave or extra combat."}
    commit_scene(scene, script, room=6, dimensions=[20, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance,
                 status="Native Touch and Go authored with ten original English pages, rocky pools, mounted draw/held animation, original dual blades, source approaches/recoil and faint drifting mist.")


def native_evacuation(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910308")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "7910306")
    textures = []
    for suffix in ("retreat-ravine", "daylight-bend"):
        path = ROOT / f"data/events/art/7910308-{suffix}-background.png"
        if Image.open(path).size != (632, 1073):
            raise ValueError("Both full source-specific retreat locations are required")
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": f"scene_7910308_{suffix}.png",
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "provenance": f"approved_offline_adaptation2026-12-15. Individual{suffix} scenery generated in one Codex CLI native image_gen.imagegen call from recording1x7O4LM1lUY. Required Data dump search complete. Actual tool/source/prompt report build/release/beta/r55/scene-7910308-{suffix}-art.json. Generated reconstruction, not original archive pixels."})
    scene["animation_assets"] = previous["animation_assets"]
    mounted = scene["animation_assets"]["mounted_ready"]
    mist = scene["animation_assets"]["canyon_mist"]
    blades = previous["native"]["provenance"]["Pecciotta_weapons"]
    def xy(x, y, origin=492):
        return [round(origin+x*632/410), round(37+(y-24)*632/410)]
    source_sheet = r.native_npc_sheet("100014320")[:116, :116]
    yy, xx = np.nonzero(source_sheet[:, :, 3] > 40)
    pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    anchor = xy(148, 186)
    mounted_xy = [round(anchor[0]+pivot[0]*1.86-84), round(anchor[1]+pivot[1]*1.86-144)]
    native_actors = [
        {"event_id": 200001, "npc_id": 100014400, "xy": xy(149, 305)},
        {"event_id": 200002, "npc_id": 100014600, "xy": xy(204, 288)},
        {"event_id": 200003, "event_kind": 0, "xy": mounted_xy,
         "image": {"atlas_id": 30003, "name": "scene_7910308_mounted_upper_left.png", "generated_frame": {"animation": "mounted_ready", "index": 1},
                   "sha256": mounted["native_frame_sha256"][1], "event_fields": [190, 190, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030100", "page_flags_hex": "00000000"}},
        {"event_id": 200004, "npc_id": 100014320, "xy": xy(148, 176), "initial_visible": False},
        {"event_id": 200005, "event_kind": 0, "xy": xy(204, 288),
         "image": {"atlas_id": 30005, "name": "scene_7910308_pecciotta_blades.png", "source": blades["path"], "sha256": blades["sha256"],
                   "provenance": blades["provenance"], "event_fields": [108, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000001040800030100", "page_flags_hex": "00000000"}}]
    for eid, origin in [(200006, [1000, 110]), (200007, [350, 650])]:
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": origin,
            "image": {"atlas_id": 30000+eid-200000, "name": f"scene_7910308_mist_{eid}.png", "generated_strip": {"animation": "canyon_mist"},
                      "sha256": mist["native_strip_sha256"], "event_fields": [240, 160, 0, 0, 0, 0, 100], "page_image_hex": "0000000001041e00050100", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200001, 1, wait=False)
    script.move(200002, *xy(204, 305), 1, wait=False)
    script.move(200005, *xy(204, 305), 1)
    script.face(200002, 1)
    script.move(200006, 650, 110, 1, wait=False)
    script.move(200007, 700, 650, 1, wait=False)
    script.say(0)
    script.say(1)
    script.visible(200005, False)
    script.face(200002, 2, wait=False)
    script.face(200001, 3)
    script.window(False, force=True)
    script.pause(80)
    script.face(200001, 0)
    script.pause(40)
    script.move(200002, *xy(204, 720), 8, wait=False)
    script.pause(20)
    script.move(200001, *xy(149, 720), 8, wait=False)
    script.pause(100)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200004, True)
    script.face(200004, 0)
    script.pause(40)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200004, False)
    script.visible(200006, False)
    script.visible(200007, False)
    script.move(200002, *xy(186, 120, 1800), 0)
    script.move(200001, *xy(167, 60, 1800), 0)
    script.visible(200001, True)
    script.visible(200002, True)
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.camera(2120, 605)
    script.window(True)
    script.music("la205_town_desertedmetropolis1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200002, *xy(186, 305, 1800), 2, wait=False)
    script.pause(40)
    script.move(200001, *xy(167, 250, 1800), 2, wait=False)
    script.pause(128)
    for index in range(2, 12):
        if index == 3:
            script.face(200001, 0, wait=False)
            script.face(200002, 1)
        elif index == 5:
            script.move(200002, *xy(167, 286, 1800), 1, vertical_first=True)
            script.face(200002, 1)
        elif index == 9:
            script.face(200001, 3)
        elif index == 10:
            script.move(200001, *xy(204, 250, 1800), 1)
            script.face(200001, 3, wait=False)
            script.face(200002, 0)
        elif index == 11:
            script.face(200001, 0)
        script.say(index)
    script.move(200002, *xy(167, 620, 1800), 2, wait=False)
    script.pause(20)
    script.move(200001, *xy(204, 620, 1800), 2, wait=False)
    script.pause(110)
    pages = [
        ("Pecciotta", "They're even tougher than I expected. We'll retreat for now.", 2074.375),
        ("Shinju", "What!?", 2076.5),
        ("Shinju", "Why!? I'm just getting started!", 2095.625),
        ("Pecciotta", "You have a bad habit of rushing into things, you know. Try using your head first and analyze your opponent's strength thoroughly.", 2099.75),
        ("Shinju", "I did! And my head says that if we try really hard, we can win.", 2102.625),
        ("Pecciotta", "That could hardly be considered a thorough analysis.", 2105.25),
        ("Pecciotta", "The Morze's Soiree and everyone in it belongs to the Madam. Your life isn't yours to throw away.", 2111.0),
        ("Shinju", "I guess you're right. If I die, I can't become the Madam.", 2113.875),
        ("Pecciotta", "What do you mean by that? Are you saying you aspire to be like her?", 2117.375),
        ("Shinju", "Of course not...", 2118.75),
        ("Pecciotta", "Is that so? Well then, you'd better start with the rules of the Soiree.", 2125.375),
        ("Pecciotta", "Otherwise, all you can do is dream of becoming the Madam.", 2128.125)]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Shinju", "100014400"), ("Pecciotta", "100014600"), ("Nalu & Est", "100014320")]]
    dialogue = [{"display_name": name, "actor_npc_id": "100014400" if name == "Shinju" else "100014600", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    objects = [{"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [origin, 37], "scale_percent": 100, "layer": 1}]}
               for name, texture, origin in [("complete retreat ravine", textures[0], 492), ("complete daylight bend", textures[1], 1800)]]
    provenance = {"source": "1x7O4LM1lUY:2068.25-2133.375", "dialogue": "Twelve original English pages transcribed from the retained source sheet. Morze's Soiree, Madam and the repeated Why!?/What!? punctuation retained.",
                  "actors": "Exact original common NPC assets. Recorded clear-frame coordinates/facing changes and untrusted high-error candidates are retained in build/release/beta/r55/scene-7910308-actor-source.json. Only the visible clear-frame positions are used.",
                  "first_location": "Shinju149,305 and Pecciotta204,305 face the mounted rider. Pecciotta turns toward Shinju; the framing opens and they flee south separately. The rider returns to the unarmed common NPC pose after their departure, as observed by2085.",
                  "mounted_art": "The already authored complete upper-left spear pose (owned mounted_ready frame1) matches the source's aftermath hold and is reused statically. No repeated draw, invented swing, new animation generation or original-pixel claim. Later original NPC uses the existing100014320 master.",
                  "second_location": "Opaque black cut to the separate daylight cave bend. Pecciotta leads out of the cave to186,305; Shinju follows to167,250. Pecciotta moves to167,286, Shinju turns and steps right to204,250, then both leave south.",
                  "camera": "Two separate source-specific locations, fixed native targets812,605 and2120,605, under the reader-proven internal fade operands. No scrolling through the unobserved space between them.",
                  "effects": "The existing complete faint mist cycle and source-owned Pecciotta blades are reused only in the first source location. Blades close with the retreat; atmospheric overlays stop under the black cut. Intermediate paths/timing are authored from observed movement, not original recovered bytecode.",
                  "source_evidence": ["Temporary/story-scene-planning/scene-7910308-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910308-retreat-reference.jpg"],
                  "music": "Silent PCM confirms400303 ravine then400205 after the black cut, scores0.915/0.997/0.994 and progressing offsets. Existing banks preserved. Evidence build/release/beta/r55/scene-batch-b-audio-source.json.", "termination": "Standard native final fade and normal op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=7, dimensions=[44, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Evacuation authored with twelve original English pages, separate ravine/daylight bend, retreat and return to normal rider pose, original cast and source argument/departures.")


def native_girl_coeurl(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910401")
    art_path = ROOT / "data/events/art/7910401-home-alcove-background.png"
    texture = {"path": art_path.relative_to(ROOT).as_posix(), "name": "scene_7910401_home_alcove.png",
               "sha256": hashlib.sha256(art_path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-15. One Codex CLI native image_gen.imagegen call from the retained source home-alcove views, after the required Data dump check. Full report build/release/beta/r55/scene-7910401-home-alcove-art.json. Generated scenery, not original archive pixels."}
    path = ROOT / "data/events/art/7910401-nalu-waking-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    order = [3, 2, 1, 6, 5, 4]
    animation = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": 6, "frame_component_groups": [[i] for i in order],
                 "components": {str(i): stats[i].tolist() for i in order}, "frame_size": [132, 132],
                 "content_size": [112, 100], "bottom_padding": 12, "normalization": "uniform", "frame_ticks": 10,
                 "ownership": "Six complete independently connected2D silhouettes, identified visually as prone, half-sit, sit, crouch, rise and stand. Complete bodies and clothing retained, near alpha halos owned by the established exporter. No row/column/grid/gap partitions.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "1x7O4LM1lUY:2239.875-2253.125",
                                "generation": "Entire six-pose waking action generated in one Codex CLI native image_gen.imagegen call.",
                                "generation_report": "build/release/beta/r55/scene-7910401-nalu-waking-generation.json",
                                "limitations": "Generated adaptation of the observed waking action. Intermediate poses are authored, not recovered original frames. An attempted video extraction retaining mat pixels was rejected before integration."}}
    frames = r.generated_animation_frames(animation)
    animation["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    scene["animation_assets"] = {"nalu_waking": animation}
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    original = r.native_npc_sheet("100014300")[174:232, :58]
    yy, xx = np.nonzero(original[:, :, 3] > 40)
    pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    anchor = xy(149, 231)
    waking_xy = [round(anchor[0]+pivot[0]*1.86-66), round(anchor[1]+pivot[1]*1.86-120)]
    native_actors = [{"event_id": 200001, "npc_id": 100014300, "xy": anchor, "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100014310, "xy": xy(177, 194)}]
    for index, offset in enumerate([-10, -8, -6, -4, -2, 0]):
        native_actors.append({"event_id": 200003+index, "event_kind": 0, "xy": [waking_xy[0], waking_xy[1]+offset],
            "image": {"atlas_id": 30003+index, "name": f"scene_7910401_waking_{index}.png",
                      "generated_frame": {"animation": "nalu_waking", "index": index}, "sha256": animation["native_frame_sha256"][index],
                      "event_fields": [132, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030100" if index == 0 else "0000000000000000030000",
                      "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200002, 2)
    script.window(False, force=True)
    script.pause(120)
    script.window(True)
    script.say(0)
    script.move(200002, *xy(166, 194), 1)
    script.face(200002, 2)
    script.say(1, wait=False)
    for index in range(1, 6):
        script.visible(200002+index, False)
        script.visible(200003+index, True)
        script.pause(10)
    script.visible(200008, False)
    script.face(200001, 3)
    script.visible(200001, True)
    script.add(1)
    script.say(2)
    script.say(3)
    script.move(200001, *xy(149, 305), 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 0)
    script.say(4)
    script.face(200001, 0, wait=False)
    script.move(200001, *xy(149, 600), 2, wait=False)
    script.move(200002, *xy(166, 500), 2, wait=False)
    script.pause(130)
    pages = [("Nalu", "Mmm...", 2243.0),
             ("Nalu", "Okay, I'm awake... Good morning, Est.", 2248.75),
             ("Est", "Mew... Meow.", 2250.875),
             ("Nalu", "Mew... Mew.", 2253.625),
             ("Nalu", "All right, let's go. As always, it's time to patrol our territory.", 2259.5)]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Nalu", "100014300"), ("Est", "100014310")]]
    dialogue = [{"display_name": name, "actor_npc_id": "100014310" if name == "Est" else "100014300", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    objects = [{"name": "complete secluded home alcove", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:2236.875-2261.875",
                  "dialogue": "Five source English pages. The initially partial first-page M is resolved to Mmm... in the2243.0 reveal frame, not guessed.",
                  "home": texture["provenance"], "waking": animation["provenance"],
                  "positions": "Original clear-frame measurements in build/release/beta/r55/scene-7910401-actor-source.json. Est177,194 walks left to166,194. Nalu's final original right-facing pose149,231 moves south to149,305, turns north to Est, then both leave south. Original Est116 frame matches186-percent at RGB error14.06. Native scale preserves that source size.",
                  "alignment": "All generated complete poses share one uniform scale. Final standing feet/body center align with original Nalu right-facing alpha pivot "+str(pivot)+" at149,231. Small source-ground rise offsets preserve the observed prone-to-standing floor relationship. The fixed camera and whole alcove remain unchanged throughout.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910401-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910401-first-page-reveal.jpg", "Temporary/story-scene-planning/scene-7910401-waking-reference.jpg"],
                  "music": "Unchanged existing Exvius audio binding: "+music,
                  "termination": "Standard native dialogue and normal final fade/op24/op67/op4/op92 completion. No guessed battle or rewards."}
    commit_scene(scene, script, room=8, dimensions=[20, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance,
                 status="Native The Girl and the Coeurl authored with five verified pages, secluded home, complete six-pose waking action, original Est/Nalu and departure.")


def native_battle_domain(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910406")
    art_path = ROOT / "data/events/art/7910406-sand-basin-background.png"
    texture = {"path": art_path.relative_to(ROOT).as_posix(), "name": "scene_7910406_sand_basin.png",
               "sha256": hashlib.sha256(art_path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-16. Single Codex CLI native image_gen.imagegen call from the actual diagonal basin reference after the required Data dump lookup. Factual tool/source/prompt report build/release/beta/r55/scene-7910406-sand-basin-art.json. Generated reconstruction, not original archive pixels."}
    path = ROOT / "data/events/art/7910406-mounted-back-ready-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    order = [2, 1, 4, 3, 6, 5]
    animation = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": 6, "frame_component_groups": [[i] for i in order],
                 "components": {str(i): stats[i].tolist() for i in order}, "frame_size": [190, 190],
                 "source_pivots": [[192, 508], [542, 508], [893, 508], [1245, 508], [1595, 508], [1961, 508]],
                 "target_pivot": [84, 144], "normalization": "uniform", "frame_ticks": 10,
                 "ownership": "All six complete2D rider/mount/weapon silhouettes selected by reviewed component identities in action order, including complete attached whiskers and tails. Near detached pixels and soft alpha edges assigned by the existing whole2D exporter. No row/column/grid/gap partitions.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:2614.5-2617",
                                "generation": "One native image_gen.imagegen call for the entire six-frame rear-facing spear draw and subtle held cycle.",
                                "generation_report": "build/release/beta/r55/scene-7910406-mounted-back-ready-generation.json",
                                "limitations": "Generated source adaptation. Front legs naturally overlap behind the body in the rear view; spear is a little taller and the raw source contains alpha edge artifacts, retained in the report. Not original archive pixels."}}
    frames = r.generated_animation_frames(animation)
    animation["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    animation["native_held_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(animation, frames[3:6])).hexdigest()
    scene["animation_assets"] = {"mounted_back_ready": animation}
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    original = r.native_npc_sheet("100014320")[116:232, :116]
    yy, xx = np.nonzero(original[:, :, 3] > 40)
    pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    anchor = xy(146, 267)
    ready_xy = [round(anchor[0]+pivot[0]*1.86-84), round(anchor[1]+pivot[1]*1.86-144)]
    native_actors = [{"event_id": 200001, "npc_id": 100014320, "xy": xy(146, 285)}]
    formation = [[36, 47], [256, 47], [73, 84], [146, 123], [220, 84]]
    for index, (x, y) in enumerate(formation):
        native_actors.append({"event_id": 200002+index, "npc_id": 100014310, "xy": xy(x, y-220)})
    for index in range(4):
        native_actors.append({"event_id": 200007+index, "event_kind": 0, "xy": ready_xy,
            "image": {"atlas_id": 30007+index, "name": f"scene_7910406_rear_draw_{index}.png",
                      "generated_frame": {"animation": "mounted_back_ready", "index": index}, "sha256": animation["native_frame_sha256"][index],
                      "event_fields": [190, 190, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}})
    native_actors.append({"event_id": 200011, "event_kind": 0, "xy": ready_xy,
        "image": {"atlas_id": 30011, "name": "scene_7910406_rear_spear_hold.png",
                  "generated_strip": {"animation": "mounted_back_ready", "frame_indices": [3, 4, 5]}, "sha256": animation["native_held_strip_sha256"],
                  "event_fields": [190, 190, 0, 0, 0, 0, 100], "page_image_hex": "0000000001030c00030000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200001, 1)
    script.window(False, force=True)
    script.pause(100)
    for index, (x, y) in enumerate(formation):
        script.face(200002+index, 0, wait=False)
        script.move(200002+index, *xy(x, y), 2, wait=False)
    script.pause(120)
    script.window(True)
    for index in range(8):
        if index == 2:
            script.move(200001, *xy(146, 267), 2)
        elif index == 3:
            script.face(200001, 0)
        elif index == 5:
            script.face(200001, 1)
        elif index == 6:
            script.visible(200001, False)
            for frame in range(4):
                script.visible(200007+frame, True)
                script.pause(10)
                script.visible(200007+frame, False)
            script.visible(200011, True)
        script.say(index)
    script.pause(60)
    pages = [("Nalu", "A leap of coeurls!", 2597.125), ("Coeurl", "Grrrr...", 2602.5),
             ("Est", "Grrr!", 2604.125), ("Nalu", "Est, it's all right. I'm right here with you.", 2607.75),
             ("Nalu", "Mew... Mew.", 2610.625), ("Est", "*Purr* Meow.", 2613.125),
             ("Nalu", "Our home... Let's fight to protect it.", 2615.0),
             ("Nalu", "We'll send them running with their tails between their legs!", 2619.375)]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Nalu", "100014300"), ("Est", "100014310"), ("Nalu & Est", "100014320")]]
    dialogue = [{"display_name": name, "actor_npc_id": "100014300" if name == "Nalu" else "100014310", "native_teller": name == "Coeurl", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    objects = [{"name": "complete diagonal sand basin", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:2588.25-2620.875", "dialogue": "Eight complete original English pages, with the source's Coeurl descriptive label kept as a local native teller. Est's Grrr! and *Purr* Meow. remain exact.",
                  "formation": "Five source opponents directly match the unchanged original Est sheet100014310, south-facing pose0 at186-percent, RGB14.3-14.4. Their measured source anchors are36,47;256,47;73,84;146,123;220,84. They enter from north as one formation. No new NPC master is invented.",
                  "rider": "Original100014320 north-facing pose4 anchors146,285 before confrontation and146,267 after Est steps forward. Nalu/Est turns south during the reassurance, back north afterwards, then draws the upper-right spear. Measurements and rejected high-error candidates retained in build/release/beta/r55/scene-7910406-actor-source.json.",
                  "action": animation["provenance"], "alignment": "Rear original alpha pivot "+str(pivot)+" aligns all six complete normalized poses. Frames0-3 draw once; only3-5 loop for the held pose. Native intermediate timings follow observed action, not the recorder's dialogue-advance delay.",
                  "scenery": texture["provenance"], "evidence": ["Temporary/story-scene-planning/scene-7910406-dialogue-source.jpg", "Temporary/story-scene-planning/7910406-action-reference.jpg", "Temporary/story-scene-planning/7910406-back-ready-reference.jpg"],
                  "music": "Unchanged existing Exvius audio binding: "+music, "termination": "Standard native dialogue and final fade/op24/op67/op4/op92 completion. The following actual battle remains its existing separate mission behavior; no invented battle statistics."}
    commit_scene(scene, script, room=9, dimensions=[20, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance,
                 status="Native Battle for the Domain authored with eight verified pages, original five-coeurl formation, original rider turns/advance and one-call complete rear-facing spear readiness.")


def native_living_together(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910408")
    home = next(s for s in value["scenes"] if s["mission_id"] == "7910401")["authored_textures"][0]
    vignette_path = ROOT / "data/events/art/7910408-memory-vignette.png"
    vignette = {"path": vignette_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(vignette_path.read_bytes()).hexdigest(),
                "provenance": "approved_offline_adaptation2026-12-16. Single Codex CLI native image_gen.imagegen call for the complete soft white peripheral memory effect. Actual tool, source, alpha normalization and prompt in build/release/beta/r55/scene-7910408-memory-vignette-art.json. Source-specific generated adaptation with a fully clear center, not original game bytes."}
    animations = {}
    specifications = [
        ("child_walk", "child-nalu-walk", [2, 1, 3, 4, 5], [80, 92], [42, 70], 8, "Four north-facing walking poses and one south-facing still child pose. The source child uses short red hair, green top, teal skirt and blue boots, distinct from adult Nalu. No child NPC master was invented.", "child-nalu"),
        ("nalu_sit", "nalu-sitting", [1, 2, 3, 4], [132, 132], [104, 99], 10, "Four coherent adult front-facing standing-to-cross-legged sitting poses, generated together from the unchanged common Nalu identity and recorded seated pose.", "nalu-sitting"),
        ("est_rest", "est-resting", [1, 3, 4, 5], [132, 132], [102, 95], 10, "Four coherent front-facing standing-to-resting coeurl poses, generated together from the unchanged common Est identity. Final folded forelegs match the observed compact rest.", "est-resting")]
    for key, suffix, order, frame_size, content_size, ticks, description, report in specifications:
        path = ROOT / f"data/events/art/7910408-{suffix}-animation.png"
        a = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((a[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": len(order), "frame_component_groups": [[i] for i in order],
                 "components": {str(i): stats[i].tolist() for i in order}, "frame_size": frame_size, "content_size": content_size,
                 "bottom_padding": 12, "normalization": "uniform", "frame_ticks": ticks,
                 "ownership": "Reviewed complete2D silhouettes identified individually in motion order. Full limbs/clothes/tails and nearby detached belonging pixels retained by the established exporter. No row/column/grid/gap cuts. "+description,
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:2749.875-2802.25",
                                "generation": "One native image_gen.imagegen call for this entire distinct animation, including every motion frame.",
                                "generation_report": f"build/release/beta/r55/scene-7910408-{report}-generation.json",
                                "limitations": "Generated adaptation, not recovered original archive frames. Exact minor clothing, shadow and silhouette differences recorded in the generation report."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        if key == "child_walk":
            asset["native_walk_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames[:4])).hexdigest()
        animations[key] = asset
    fire_path = ROOT / "data/events/art/7910408-campfire-animation.png"
    fire_rgba = np.array(Image.open(fire_path).convert("RGBA"))
    _, _, stats, centers = cv2.connectedComponentsWithStats((fire_rgba[:, :, 3] > 8).astype(np.uint8))
    fire_order = sorted([i for i in range(1, len(stats)) if stats[i, 4] > 5000], key=lambda i: centers[i][0])
    if len(fire_order) != 4:
        raise ValueError("The four complete corrected fire bodies require unambiguous2D ownership")
    fire = {"path": fire_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(fire_path.read_bytes()).hexdigest(),
            "alpha_threshold": 8, "frame_count": 4, "frame_component_groups": [[i] for i in fire_order],
            "components": {str(i): stats[i].tolist() for i in fire_order}, "frame_size": [112, 100], "content_size": [90, 70],
            "bottom_padding": 12, "normalization": "uniform", "frame_ticks": 8,
            "ownership": "Four complete connected fire/wood/glow bodies, identified as left-high, center-high, right-high and settling phases. Nearby detached sparks assigned by complete2D ownership. No row/column/grid/gap partitions.",
            "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:2750.75-2764.375",
                           "generation": "All four motion frames generated together in one call. The full four-frame source was corrected together in one further native image edit after the original white halo was rejected.",
                           "generation_report": "build/release/beta/r55/scene-7910408-campfire-correction.json",
                           "rejected_source_report": "build/release/beta/r55/scene-7910408-campfire-generation.json",
                           "limitations": "Generated fire adaptation; original raw source and correction retained, no original archive-pixel claim."}}
    fire_frames = r.generated_animation_frames(fire)
    fire["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in fire_frames]
    fire["native_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(fire, fire_frames)).hexdigest()
    animations["campfire"] = fire
    scene["animation_assets"] = animations
    food = {"path": "data/events/art/7910408-food-plate-original.png", "sha256": "9f5c32e0a65928f32f4c4151639779caa106f390154c51c9997b8f541f9b1fd6",
            "bounds_video": [240, 304, 275, 327], "native_size": [54, 35],
            "provenance": "Original recording1x7O4LM1lUY:2752.875. The whole closed pale plate rim owns its interior fish/food by its complete2D contour hull, excluding mat outside the object. Native632/410 normalization. No row/column/grid/gap artwork cuts."}
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    def frame_origin(npc, cell, anchor, frame_size, bottom_padding=12):
        a = r.native_npc_sheet(npc)[:cell, :cell]
        yy, xx = np.nonzero(a[:, :, 3] > 40)
        pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
        return [round(anchor[0]+pivot[0]*1.86-frame_size[0]/2), round(anchor[1]+pivot[1]*1.86-(frame_size[1]-bottom_padding))]
    sit_xy = frame_origin("100014300", 58, xy(168, 268), [132, 132])
    rest_xy = frame_origin("100014310", 116, xy(185, 194), [132, 132])
    native_actors = [{"event_id": 200001, "npc_id": 100014300, "xy": xy(186, 268)},
                     {"event_id": 200002, "npc_id": 100014310, "xy": xy(185, 194)}]
    def image_actor(eid, name, position, size, visible=False, layer=3, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, layer, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    image_actor(200003, "scene_7910408_food_right.png", xy(*food["bounds_video"][:2]), food["native_size"], True,
                source=food["path"], sha256=food["sha256"], provenance=food["provenance"])
    image_actor(200004, "scene_7910408_food_left.png", xy(203, 329), food["native_size"],
                source=food["path"], sha256=food["sha256"], provenance=food["provenance"])
    for key, first, position in [("nalu_sit", 200005, sit_xy), ("est_rest", 200009, rest_xy)]:
        for index in range(4):
            asset = animations[key]
            image_actor(first+index, f"scene_7910408_{key}_{index}.png", position, asset["frame_size"],
                        generated_frame={"animation": key, "index": index}, sha256=asset["native_frame_sha256"][index])
    child_bottom = xy(220, 331)
    child_xy = [child_bottom[0]-40, child_bottom[1]-80]
    entry_bottom = xy(220, 500)
    image_actor(200013, "scene_7910408_child_north_walk.png", [entry_bottom[0]-40, entry_bottom[1]-80], [80, 92],
                generated_strip={"animation": "child_walk", "frame_indices": [0, 1, 2, 3]}, sha256=animations["child_walk"]["native_walk_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040800030000"
    image_actor(200014, "scene_7910408_child_south.png", child_xy, [80, 92],
                generated_frame={"animation": "child_walk", "index": 4}, sha256=animations["child_walk"]["native_frame_sha256"][4])
    fire_bottom = xy(224, 399)
    image_actor(200015, "scene_7910408_fire_loop.png", [fire_bottom[0]-56, fire_bottom[1]-88], [112, 100], True,
                generated_strip={"animation": "campfire"}, sha256=fire["native_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040800030100"
    image_actor(200016, "scene_7910408_white_memory_edge.png", [492, 37], [632, 1073], layer=5,
                source=vignette["path"], sha256=vignette["sha256"], provenance=vignette["provenance"])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"]["400310"]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200001, 3, wait=False)
    script.face(200002, 0)
    script.window(False, force=True)
    script.pause(60)
    script.window(True)
    script.say(0)
    script.move(200001, *xy(168, 268), 1)
    script.face(200001, 0)
    script.visible(200004, True)
    script.visible(200001, False)
    script.visible(200002, False)
    for index in range(4):
        if index:
            script.visible(200004+index, False)
            script.visible(200008+index, False)
        script.visible(200005+index, True)
        script.visible(200009+index, True)
        script.pause(10)
    script.say(1)
    script.say(2)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    for eid in [200003, 200004, 200008, 200012, 200015]:
        script.visible(eid, False)
    script.visible(200016, True)
    script.window(False, force=True)
    script.music("la205_town_desertedmetropolis1.acb")
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.pause(60)
    script.visible(200013, True)
    script.move(200013, *child_xy, 2)
    script.visible(200013, False)
    script.visible(200014, True)
    script.pause(30)
    script.window(True)
    for index in range(3, 7):
        script.say(index)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.visible(200014, False)
    script.visible(200016, False)
    for eid in [200008, 200012, 200015]:
        script.visible(eid, True)
    script.music(music)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.say(7)
    script.say(8)
    script.visible(200008, False)
    script.move(200001, *xy(168, 268), 0)
    script.face(200001, 3)
    script.visible(200001, True)
    script.say(9)
    script.move(200001, *xy(195, 268), 1)
    script.move(200001, *xy(195, 323), 1, wait=False)
    script.pause(85)
    pages = [("Here's today's meal. Let's eat, together.", 2752.875),
             ("We were together yesterday, the day before, and...we've just always been together.", 2760.375),
             ("We'll be together tomorrow, and the day after...always.", 2764.375),
             ("I didn't have anywhere else to go but here... I was just a kid all on her own...", 2775.625),
             ("And you were no different, Est. You were too weak to protect yourself.", 2779.125),
             ("Chased out of your home by someone stronger...", 2781.875),
             ("We'd be chased out...we'd run away...over and over again.", 2784.875),
             ("As long as we're together, we won't be chased out ever again. We won't lose to anyone ever again.", 2790.75),
             ("We'll protect our home, forever, and ever.", 2795.875), ("...Good night, Est.", 2798.375)]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Nalu", "100014300"), ("Est", "100014310")]]
    dialogue = [{"display_name": "Nalu", "actor_npc_id": "100014300", "text": text, "source_seconds": seconds} for text, seconds in pages]
    objects = [{"name": "complete original home-alcove composition", "texture": home["sha256"], "provenance": home["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:2749.875-2802.25", "dialogue": "Ten complete original Nalu English pages. The earlier recovered_dialogue_frame_count11 was reconciled against all ten planned timestamps, raw source pages and the full2fps source contact. No extra Est or eleventh page is invented.",
                  "home": "Exact same physical home and unchanged camera as7910401, reusing that complete source-specific backdrop directly.",
                  "present": "Original Nalu186,268 facing right and Est185,194 south verified with RGB12.10/15.86. Nalu shifts left to168,268 and sits with the second plate, while Est folds into rest. Seated/rest poses generated individually as complete four-frame actions. Plates disappear during the white recollection cut and remain absent on return, as observed.",
                  "memory": "Reader-proven opcode14 RGB operands use opaque white hold to replace the fireside figures with the complete soft white boundary. Empty home appears first; source-specific child walks north from the lower entrance to source foot220,331, then faces south through the four memory pages. No child Exvius NPC ID allocated or guessed.",
                  "ending": "After the last page, Nalu is already standing facing Est, then steps east to195,268 and south to195,323 toward the fire. This is what the retained final frames show. No unobserved lying/sleeping animation added; Est retains the observed folded rest.",
                  "positions": "Clear original matches and rejected high-error resting-state matches retained in build/release/beta/r55/scene-7910408-actor-source.json. Generated figures align their uniform feet pivots to unchanged original frame alpha bounds.",
                  "food": food, "vignette": vignette, "animation_sources": {key: asset["provenance"] for key, asset in animations.items()},
                  "music": "Silent PCM confirms400310 meal,400205 memory and restarted400310 return, scores0.972-0.985 with progressing offsets. Existing bank bytes preserved. Evidence build/release/beta/r55/scene-batch-b-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910408-all-dialogue-contact.jpg", "Temporary/story-scene-planning/7910408-present-reference.jpg", "Temporary/story-scene-planning/7910408-memory-reference.jpg"],
                  "termination": "Standard native dialogue and final fade/op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=10, dimensions=[20, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[home], dialogue=dialogue, provenance=provenance,
                 status="Native Living Together authored with ten verified pages, reused home, two original food plates, complete sitting/rest/fire actions and soft-edged child recollection, returning to the observed fireside ending.")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7910408")
        target["plan"]["recovered_dialogue_frame_count"] = 10
        target["plan"]["storyboard"][-1]["action"] = "Return to the present, retain Est's folded resting pose, and have Nalu stand and walk toward the fire after wishing Est good night."
        target["plan"]["effect_plan"] = ["Memory vignette, fire animation, sitting down and Est folding into rest."]
        r.save_source(current)


def native_desired_domain(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910501")
    path = ROOT / "data/events/art/7910501-dining-room-background.png"
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910501_dining_room.png",
               "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-16. The established complete7910201 dining-room design was supplied as identity reference together with this scene's actual current framing/meal state. Single Codex CLI native image_gen.imagegen call after the required Data dump check. Full source/tool/prompt report build/release/beta/r55/scene-7910501-dining-room-art.json. Generated adaptation, not original archive pixels. Earlier scene's accepted artwork unchanged."}
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    native_actors = [{"event_id": 200001, "npc_id": 100014500, "xy": xy(167, 254)},
                     {"event_id": 200002, "npc_id": 200100400, "xy": xy(39, 383)},
                     {"event_id": 200003, "npc_id": 200100400, "xy": xy(435, 137)}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200001, 1, wait=False)
    script.move(200002, *xy(39, -100), 2, wait=False)
    script.move(200003, *xy(39, 137), 2, wait=False)
    script.pause(90)
    script.say(0)
    script.move(200003, *xy(39, -100), 2, wait=False)
    script.say(1)
    script.move(200001, *xy(167, 272), 1)
    script.face(200001, 0)
    script.say(2)
    script.say(3)
    script.add(87)
    script.say(4)
    script.move(200001, *xy(39, 272), 2)
    script.move(200001, *xy(39, -100), 2, wait=False)
    script.pause(150)
    pages = [("Today's mission is...earning brownie points for the boss.", 2906.625),
             ('"Vanquish the coeurl rider." Right...', 2909.5),
             ("I have nothing against her. A job's a job. Just gotta do my job.", 2913.375),
             ("Beggars can't be choosers. And I chose to quit the vigilante life.", 2917.125),
             ("Even when you live true to your beliefs...the world doesn't change a single bit.", 2923.5)]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Ryuka", "100014500"), ("Aldore Soldier", "200100400")]]
    dialogue = [{"display_name": "Ryuka", "actor_npc_id": "100014500", "text": text, "source_seconds": seconds} for text, seconds in pages]
    objects = [{"name": "complete dining room with current meal state", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 692], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:2901.375-2930.5", "dialogue": "Five complete original English Ryuka pages, preserving the quoted assignment, ellipses and brownie points wording.",
                  "scenery": texture["provenance"], "meal_state": "This source has a central plate, amber glass beside it, a second small glass at the upper table edge and two meals on the lower table. The earlier breakfast backdrop alone had a different crop and missing lower plates; this specific whole image follows the new source state.",
                  "actors": "Exact original100014500 and200100400 common assets. Clear Ryuka anchors167,254 north,167,272 south,62,272 west and39,147 north during exit. First soldier39,126 north. Second soldier pose9 at176,137 has RGB12.7455 on a complete source ROI; the earlier clipped-ROI high errors are rejected, and the original verified NPC is used directly.",
                  "movement": "A soldier comes north through the left aisle, while a second crosses the upper aisle from right to left and follows north. Ryuka steps back from his meal, turns south for his admission and leaves west then north. Native intermediate paths/timing are authored between observed positions, not recovered original bytecode.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910501-dialogue-source.jpg", "Temporary/story-scene-planning/scene-7910501-motion-source.jpg", "build/release/beta/r55/scene-7910501-actor-source.json"],
                  "music": "Silent PCM confirms400310 initially, fading before the final reflection and effectively silent by2922s. Native op87 precedes the final page. Constant/degenerate comparisons are rejected. Existing bank preserved. Evidence build/release/beta/r55/scene-batch-b-audio-stop-loop-source.json.",
                  "termination": "Standard native dialogue and final fade/op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=11, dimensions=[20, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance,
                 status="Native To the Desired Domain authored with five exact pages, dining-room meal state, original passing soldiers and Ryuka's turn/departure.")


def native_ryuka_indecision(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910506")
    textures = []
    for suffix in ["ravine", "metal-room"]:
        path = ROOT / f"data/events/art/7910506-{suffix}-background.png"
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": f"scene_7910506_{suffix}.png",
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "provenance": f"approved_offline_adaptation2026-12-16. This individual complete{suffix} background generated in one Codex CLI native image_gen.imagegen call from the actual retained source after the required Data dump lookup. Actual source/tool/prompt/limitations report build/release/beta/r55/scene-7910506-{suffix}-art.json. Generated reconstruction, not original archive pixels."})
    animations = {"mounted_back_ready": next(s for s in value["scenes"] if s["mission_id"] == "7910406")["animation_assets"]["mounted_back_ready"],
                  "canyon_mist": next(s for s in value["scenes"] if s["mission_id"] == "7910306")["animation_assets"]["canyon_mist"]}
    for key, suffix, order, size, content, report in [
        ("companion", "unnamed-companion", [1, 2, 3, 4, 5, 6], [132, 132], [100, 100], "companion"),
        ("ryuka_ready", "ryuka-ready", [4, 5, 6, 1, 2, 3], [156, 156], [124, 104], "ryuka-ready")]:
        path = ROOT / f"data/events/art/7910506-{suffix}-animation.png"
        rgba = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": 6, "frame_component_groups": [[i] for i in order],
                 "components": {str(i): stats[i].tolist() for i in order}, "frame_size": size, "content_size": content,
                 "bottom_padding": 12, "normalization": "uniform", "frame_ticks": 10,
                 "ownership": "All six individually reviewed complete2D figure silhouettes, with full limbs, clothing, weapons where present, associated shadows and nearby belonging pixels. Explicit motion identities, no row/column/grid/gap partitions.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:3296.25-3385",
                                "generation": "Entire distinct six-pose action generated in one Codex CLI native image_gen.imagegen call.",
                                "generation_report": f"build/release/beta/r55/scene-7910506-{report}-generation.json",
                                "limitations": "Source-specific generated adaptation, not original archive pixels. Companion stride arm swing does not fully alternate. Ryuka's raw figure is larger, with softer edges, normalized uniformly to original NPC body height."}}
        if key == "ryuka_ready":
            asset.update({"source_pivots": [[198, 510], [520, 510], [848, 510], [1198, 510], [1579, 510], [1959, 510]], "target_pivot": [68, 112]})
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        if key == "companion":
            asset["native_walk_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames[:4])).hexdigest()
        else:
            asset["native_held_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames[3:6])).hexdigest()
        animations[key] = asset
    scene["animation_assets"] = animations
    vignette_path = ROOT / "data/events/art/7910506-memory-vignette.png"
    vignette = {"path": vignette_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(vignette_path.read_bytes()).hexdigest(),
                "provenance": "Whole-image632x692 runtime normalization of the accepted complete7910408-memory-vignette.png, preserving all four connected white edges and clear center without slicing. Original generated native source/prompt report build/release/beta/r55/scene-7910408-memory-vignette-art.json. This scene's memory stays in native cinema framing, so the complete effect is fitted to its observed449px world height."}
    def xy(x, y, origin=492):
        return [round(origin+x*632/410), round(37+(y-24)*632/410)]
    original = r.native_npc_sheet("100014320")[116:232, :116]
    yy, xx = np.nonzero(original[:, :, 3] > 40)
    pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    rider_anchor = xy(130, 267)
    rider_xy = [round(rider_anchor[0]+pivot[0]*1.86-84), round(rider_anchor[1]+pivot[1]*1.86-144)]
    ryuka_anchor = xy(167, 195)
    ryuka_xy = [round(ryuka_anchor[0]+29*1.86-68), round(ryuka_anchor[1]+56*1.86-112)]
    native_actors = [{"event_id": 200001, "npc_id": 100014500, "xy": xy(167, -60)},
                     {"event_id": 200002, "npc_id": 100014320, "xy": xy(130, 304)}]
    def image_actor(eid, name, position, size, visible=False, layer=3, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, layer, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    mounted = animations["mounted_back_ready"]
    for index in range(4):
        image_actor(200003+index, f"scene_7910506_mounted_draw_{index}.png", rider_xy, [190, 190],
                    generated_frame={"animation": "mounted_back_ready", "index": index}, sha256=mounted["native_frame_sha256"][index])
    image_actor(200007, "scene_7910506_mounted_hold.png", rider_xy, [190, 190],
                generated_strip={"animation": "mounted_back_ready", "frame_indices": [3, 4, 5]}, sha256=mounted["native_held_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001030c00030000"
    companion = animations["companion"]
    companion_start = xy(250, 296, 1800)
    companion_end = xy(200, 296, 1800)
    companion_start = [companion_start[0]-66, companion_start[1]-120]
    companion_end = [companion_end[0]-66, companion_end[1]-120]
    image_actor(200008, "scene_7910506_companion_left.png", companion_start, [132, 132],
                generated_frame={"animation": "companion", "index": 0}, sha256=companion["native_frame_sha256"][0])
    image_actor(200009, "scene_7910506_companion_walk.png", companion_start, [132, 132],
                generated_strip={"animation": "companion", "frame_indices": [0, 1, 2, 3]}, sha256=companion["native_walk_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040800030000"
    image_actor(200010, "scene_7910506_companion_south.png", companion_end, [132, 132],
                generated_frame={"animation": "companion", "index": 5}, sha256=companion["native_frame_sha256"][5])
    image_actor(200011, "scene_7910506_memory_edge.png", [1800, 37], [632, 692], layer=5,
                source=vignette["path"], sha256=vignette["sha256"], provenance=vignette["provenance"])
    mist = animations["canyon_mist"]
    for eid, position in [(200012, [300, 330]), (200013, [680, 370])]:
        image_actor(eid, f"scene_7910506_mist_{eid}.png", position, [240, 160], True, layer=5,
                    generated_strip={"animation": "canyon_mist"}, sha256=mist["native_strip_sha256"])
        native_actors[-1]["image"]["event_fields"][-1] = 180
        native_actors[-1]["image"]["page_image_hex"] = "0000000001041e00050100"
    ready = animations["ryuka_ready"]
    for index in range(4):
        image_actor(200014+index, f"scene_7910506_ryuka_draw_{index}.png", ryuka_xy, [156, 156],
                    generated_frame={"animation": "ryuka_ready", "index": index}, sha256=ready["native_frame_sha256"][index])
    image_actor(200018, "scene_7910506_ryuka_hold.png", ryuka_xy, [156, 156],
                generated_strip={"animation": "ryuka_ready", "frame_indices": [3, 4, 5]}, sha256=ready["native_held_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001030c00030000"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200002, 1)
    script.window(False, force=True)
    script.move(200012, 1200, 330, 1, wait=False)
    script.move(200013, 200, 370, 1, wait=False)
    script.move(200001, *xy(167, 158), 2)
    script.window(True)
    script.say(0)
    script.move(200001, *xy(167, 268), 2)
    script.say(1)
    script.move(200002, *xy(130, 267), 4, wait=False)
    script.move(200001, *xy(167, 231), 4)
    script.visible(200002, False)
    for index in range(4):
        script.visible(200003+index, True)
        script.pause(10)
        script.visible(200003+index, False)
    script.visible(200007, True)
    for index in range(2, 9):
        script.say(index)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    for eid in [200007, 200012, 200013]:
        script.visible(eid, False)
    script.move(200001, *xy(112, 231, 1800), 0)
    script.face(200001, 3)
    script.visible(200008, True)
    script.visible(200011, True)
    script.camera(2120, 605)
    script.music("la205_town_desertedmetropolis1.acb")
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    for index in range(9, 15):
        if index == 12:
            script.face(200001, 0)
        elif index == 13:
            script.visible(200008, False)
            script.visible(200009, True)
            script.move(200009, *companion_end, 1)
        elif index == 14:
            script.face(200001, 3)
        script.say(index)
    script.visible(200009, False)
    script.visible(200010, True)
    script.move(200001, *xy(112, 500, 1800), 2, wait=False)
    script.pause(110)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.visible(200010, False)
    script.visible(200011, False)
    script.move(200001, *xy(167, 195), 0)
    script.face(200001, 0)
    script.visible(200007, True)
    for eid, position, destination in [(200012, [300, 330], [1200, 330]), (200013, [680, 370], [200, 370])]:
        script.move(eid, *position, 0)
        script.visible(eid, True)
        script.move(eid, *destination, 1, wait=False)
    script.camera(812, 605)
    script.music(music)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.say(15)
    script.say(16)
    script.visible(200001, False)
    for index in range(4):
        script.visible(200014+index, True)
        script.pause(10)
        script.visible(200014+index, False)
    script.visible(200018, True)
    script.say(17)
    script.move(200007, rider_xy[0], rider_xy[1]-round(37*632/410), 4)
    script.say(18)
    script.pause(60)
    pages = [("Ryuka", "So you're that coeurl rider causing an uproar around here?", 3308.625),
             ("Ryuka", "A monstrously strong...girl?", 3313.75), ("Est", "Grrr!", 3316.125),
             ("Ryuka", "Okay... Looks like they weren't kidding.", 3318.75),
             ("Ryuka", "You may be strong, but what beef do you have with Aldore?", 3321.75),
             ("Nalu", "We're protecting our territory. That's all.", 3324.5),
             ("Ryuka", "Whoa... You can talk...", 3326.5),
             ("Nalu", "This is the only home we know, and we won't let anyone take it from us.", 3330.875),
             ("Nalu", "We'll drive out whoever we have to. As long as we're here, we're going to fight!", 3335.375),
             ("???", "You're quitting? What's the meaning of this, Ryuka?", 3340.5),
             ("???", "We started being vigilantes so that we could stand up to Aldore's injustices, didn't we!?", 3345.25),
             ("???", "Why quit now? I know we can do this!", 3348.125),
             ("Ryuka", "...I'm tired of it all. I mean, it's just the two of us against the entire world...", 3351.625),
             ("Ryuka", "We do what we can, but has that changed anything? We can keep talking about ideals like justice, but nothing will change the impossible.", 3359.0),
             ("Ryuka", "So I'm out. I'll make do with my lot in this rotten world and get by somehow.", 3364.25),
             ("Ryuka", "(Damn it. Why did I remember that now of all times?)", 3371.25),
             ("Ryuka", "Sorry, but I'm just doing my job. If you need someone to blame, I know an overambitious maniac in the garrison.", 3377.375),
             ("Nalu", "Est, we'll drive him out with his tail between his legs too!", 3381.375), ("Est", "Grrrrrr!", 3382.875)]
    ids = {"Ryuka": "100014500", "Nalu": "100014300", "Est": "100014310"}
    dialogue = [{"display_name": name, "native_teller": True, "text": text, "source_seconds": seconds} if name == "???" else
                {"display_name": name, "actor_npc_id": ids[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Ryuka", "100014500"), ("Nalu", "100014300"), ("Est", "100014310"), ("Nalu & Est", "100014320")]]
    objects = [{"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, height], "translation": [origin, 37], "scale_percent": 100, "layer": 1}]}
               for name, texture, origin, height in [("complete rocky ravine", textures[0], 492, 1073), ("complete industrial memory room", textures[1], 1800, 692)]]
    provenance = {"source": "1x7O4LM1lUY:3296.25-3385", "dialogue": "Nineteen complete source English pages. Three companion pages retain the original unrevealed ??? native teller, with no invented master identity. Original Est growls Grrr! and Grrrrrr! visually match the recorded page and its indexed OCR.",
                  "ravine": "Original Ryuka approaches from north to167,158, advances167,268, recoils to167,231 when the rider steps from130,304 to130,267 and draws the upper-right spear. The existing complete rear-ready action from7910406 is reused, with unchanged original normal NPC before it.",
                  "memory": "Opaque white cut relocates to native target2120,605. Ryuka112,231 faces the blue companion at source foot250,296. The companion steps left to200,296. Ryuka turns away, then right during his final response, leaves south while the companion faces after him. Reuses the complete soft white edge fitted to the observed cinema world height.",
                  "return": "The original camera returns under white hold. Clear source3374.35 places Ryuka167,195, north of his earlier231 position; the rider remains130,267. These source positions are preserved rather than blindly restoring the earlier pair. Ryuka draws the observed yellow sword before Nalu's last warning. Est steps37source pixels north during the final growl.",
                  "assets": "Each new distinct companion and Ryuka-ready animation was generated wholly in one call. Original common NPCs, whole rear-mounted action and faint complete drifting mist are reused directly. Native motion timings between observed poses are authored, not recovered original commands.",
                  "vignette": vignette, "animation_sources": {key: asset["provenance"] for key, asset in animations.items()},
                  "positions": "Original clear-frame measurements and rejected high-error ready/white-overlay fits retained in build/release/beta/r55/scene-7910506-actor-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910506-dialogue-source.jpg", "Temporary/story-scene-planning/7910506-memory-action-reference.jpg", "Temporary/story-scene-planning/7910506-return-reference.jpg"],
                  "music": "Silent PCM confirms400304 ravine,400205 memory and restarted400304 return, scores0.984-0.998 with progressing offsets. Existing bank bytes preserved. Evidence build/release/beta/r55/scene-batch-b-audio-source.json.",
                  "termination": "Standard native dialogue, final fade and normal op24/op67/op4/op92 completion, with following combat unchanged."}
    commit_scene(scene, script, room=12, dimensions=[44, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Ryuka's Indecision authored with nineteen exact pages, complete ravine/memory room, unrevealed companion walk/turn, white cuts, source threats and full yellow-sword readiness.")


def native_stubborn_resolve(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910508")
    path = ROOT / "data/events/art/7910508-connected-ravine-background.png"
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910508_connected_ravine.png",
               "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-16. Single Codex CLI native image_gen.imagegen call from the registered complete video-view guide. The continuous whole1199x938 terrain preserves both confrontation and observer camera positions. Actual tool/source/prompt/limitations report build/release/beta/r55/scene-7910508-connected-ravine-art.json. Generated adaptation, not original archive pixels."}
    path = ROOT / "data/events/art/7910508-ryuka-exhausted-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    order = [6, 4, 5, 3, 2, 1]
    exhausted = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": 6, "frame_component_groups": [[i] for i in order],
                 "components": {str(i): stats[i].tolist() for i in order}, "frame_size": [132, 132],
                 "source_pivots": [[200, 523], [558, 523], [914, 523], [1266, 523], [1622, 523], [1978, 523]],
                 "target_pivot": [66, 112], "normalization": "uniform", "frame_ticks": 15,
                 "ownership": "Six complete2D figures, reviewed in panting/pant-up/pant-down/rising/almost-upright/standing order. Whole clothing, limbs and near belonging alpha retained by the established exporter; distant raw alpha noise is unowned. No row/column/grid/gap partitions.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:3519.375-3551.181",
                                "generation": "All six exhaustion and recovery frames generated in one Codex CLI native image_gen.imagegen call.",
                                "generation_report": "build/release/beta/r55/scene-7910508-ryuka-exhausted-generation.json",
                                "limitations": "Generated adaptation, not original frames. Proportion differences, slight raw foot drift and low-alpha halos documented. Complete figures use explicit planted-foot pivots and one uniform scale."}}
    frames = r.generated_animation_frames(exhausted)
    exhausted["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    exhausted["native_pant_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(exhausted, frames[:3])).hexdigest()
    mist = next(s for s in value["scenes"] if s["mission_id"] == "7910306")["animation_assets"]["canyon_mist"]
    emote_path = ROOT / "data/events/art/7910508-ellipsis-original-animation.png"
    emote_rgba = np.array(Image.open(emote_path).convert("RGBA"))
    _, _, emote_stats, _ = cv2.connectedComponentsWithStats((emote_rgba[:, :, 3] > 32).astype(np.uint8))
    emote_groups = sorted([i for i in range(1, len(emote_stats)) if emote_stats[i, 4] > 400], key=lambda i: emote_stats[i, 0])
    if len(emote_groups) != 4:
        raise ValueError("Every whole original balloon state is required")
    emote = {"path": emote_path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(emote_path.read_bytes()).hexdigest(),
             "alpha_threshold": 32, "frame_count": 4, "frame_component_groups": [[i] for i in emote_groups],
             "components": {str(i): emote_stats[i].tolist() for i in emote_groups}, "frame_size": [49, 48],
             "content_size": [43, 42], "alignment": "center", "normalization": "uniform", "frame_ticks": 30,
             "ownership": "Four separately source-owned complete closed balloon silhouettes, including their original enclosed black dots, retained in source order. No row/column/grid/gap partitions.",
             "provenance": {"source": "Original recording1x7O4LM1lUY:3603,3603.5,3604,3604.5",
                            "method": "The whole white balloon owns its enclosed dots through its complete2D closed contour. Individually recovered bodies assembled without slicing, preserving blank, one-dot, two-dot and three-dot source states.",
                            "source_report": "build/release/beta/r55/scene-7910508-ellipsis-source.json"}}
    emote_frames = r.generated_animation_frames(emote)
    emote["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in emote_frames]
    scene["animation_assets"] = {"ryuka_exhausted": exhausted, "canyon_mist": mist, "observer_ellipsis": emote}
    def xy(x, y, observer=False):
        x += 368 if observer else 0
        y += 0 if observer else 159
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    anchor = xy(167, 176)
    exhausted_xy = [round(anchor[0]+29*1.86-66), round(anchor[1]+56*1.86-112)]
    native_actors = [{"event_id": 200001, "npc_id": 100014500, "xy": anchor, "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100014320, "xy": xy(130, 304)},
                     {"event_id": 200003, "npc_id": 100014400, "xy": xy(112, 169, True)},
                     {"event_id": 200004, "npc_id": 100014600, "xy": xy(186, 169, True)}]
    def image_actor(eid, name, position, size, visible=False, layer=3, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, layer, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    image_actor(200005, "scene_7910508_panting.png", exhausted_xy, [132, 132], True,
                generated_strip={"animation": "ryuka_exhausted", "frame_indices": [0, 1, 2]}, sha256=exhausted["native_pant_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001030f00030100"
    for index in range(3, 6):
        image_actor(200003+index, f"scene_7910508_recover_{index}.png", exhausted_xy, [132, 132],
                    generated_frame={"animation": "ryuka_exhausted", "index": index}, sha256=exhausted["native_frame_sha256"][index])
    for eid, position, visible in [(200009, xy(-160, 210), True), (200010, xy(150, 235), True), (200015, xy(-100, 220, True), False)]:
        image_actor(eid, f"scene_7910508_mist_{eid}.png", position, [240, 160], visible, layer=5,
                    generated_strip={"animation": "canyon_mist"}, sha256=mist["native_strip_sha256"])
        native_actors[-1]["image"]["event_fields"][-1] = 125
        native_actors[-1]["image"]["page_image_hex"] = struct.pack(">hh7B", 0, 0, 1, 4, 30, 0, 5, int(visible), 0).hex()
    for index in range(4):
        image_actor(200011+index, f"scene_7910508_ellipsis_{index}.png", xy(204, 151, True), [49, 48],
                    generated_frame={"animation": "observer_ellipsis", "index": index}, sha256=emote["native_frame_sha256"][index])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 850])
    music = value["resource_evidence"][scene["resource_plan"]["audio"][0]]["catalog_row"]["pJ56sAEo"]
    script.music(music)
    script.face(200002, 1, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 2)
    script.move(200009, *xy(450, 210), 1, wait=False)
    script.move(200010, *xy(-160, 235), 1, wait=False)
    for index in range(15):
        if index == 8:
            script.visible(200005, False)
            for frame in range(3):
                script.visible(200006+frame, True)
                script.pause(15)
                script.visible(200006+frame, False)
            script.visible(200001, True)
            script.face(200001, 0)
        elif index == 13:
            script.move(200001, *xy(167, 250), 1)
            script.face(200001, 0)
        elif index == 14:
            script.move(200001, *xy(167, -100), 2)
            script.visible(200001, False)
            script.face(200002, 0)
        script.say(index)
    script.camera(1379, 850, 2)
    script.visible(200009, False)
    script.visible(200010, False)
    script.visible(200015, True)
    script.move(200015, *xy(380, 220, True), 1, wait=False)
    script.camera(1379, 605, 2)
    for index in range(15, 22):
        if index == 18:
            script.face(200003, 3)
        elif index == 19:
            for frame in range(4):
                script.visible(200011+frame, True)
                script.pause(30)
                script.visible(200011+frame, False)
        elif index == 21:
            script.face(200003, 0, wait=False)
            script.face(200004, 0)
        script.say(index)
    script.pause(60)
    pages = [("Ryuka", "D-damn... they're strong!", 3519.375),
             ("Ryuka", "(There's no getting through their defenses. Their teamwork is unbreakable!)", 3523.375),
             ("Nalu", "Why did you come here? Just to be beaten?", 3526.375), ("Ryuka", "Why...? Why else?", 3528.375),
             ("Ryuka", "I'm...just doing my job. Doing what I was asked to do.", 3532.625),
             ("Nalu", "Someone asks you to stop us, and you just do it?", 3534.375),
             ("Ryuka", "It's not like I'm doing this because I want to!", 3538.625),
             ("Ryuka", "If you hadn't attacked Aldore...I wouldn't even have to be here!", 3542.625),
             ("Ryuka", "Why don't you just get out of here? You can drive me off, but that won't change a thing.", 3546.625),
             ("Ryuka", "They'll just keep sending more guys like me after you.", 3549.25),
             ("Ryuka", "Even with all your power, with just the two of you, your luck'll run out someday!", 3553.5),
             ("Nalu", "No matter how many times we have to fight, we will never give up our home.", 3557.25),
             ("Nalu", "We will fight back until we die. We will live here until we die. Our fates are one and the same.", 3563.375),
             ("Ryuka", "...I won't be back. Sorry for bothering you.", 3570.875),
             ("Nalu", "I... saw it too, Est. That man was full of sadness.", 3578.125),
             ("Pecciotta", "What's wrong? You're not going?", 3591.875),
             ("Pecciotta", "You've been wanting to stick it to that overgrown cat, right?", 3597.125),
             ("Shinju", "Uh huh. I wanted to, but...", 3598.875),
             ("Shinju", "Now I dunno... I'm wondering if we should.", 3601.75),
             ("Pecciotta", "It's a little late for that, don't you think? They're going to cause issues for the Madam.", 3608.25),
             ("Shinju", "You're right. We should take them out... Hmmmm...", 3610.875),
             ("Pecciotta", "*Sigh* Let's try this again some other time.", 3613.625)]
    ids = {"Ryuka": "100014500", "Nalu": "100014300", "Shinju": "100014400", "Pecciotta": "100014600"}
    dialogue = [{"display_name": name, "actor_npc_id": ids[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Ryuka", "100014500"), ("Nalu", "100014300"), ("Nalu & Est", "100014320"), ("Shinju", "100014400"), ("Pecciotta", "100014600")]]
    objects = [{"name": "complete connected confrontation and observer ravine", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 1199, 938], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:3516.75-3615.125", "dialogue": "Twenty-two complete original English pages, preserving the parenthetical thought, source luck'll and four-m Hmmmm... in the final Shinju response.",
                  "camera": "Sequential actual-source feature registration gives east366.75 and north158.60 source pixels. Whole410-width viewport normalization rounds to east368,north159. Camera targets812,850 then1379,850 then1379,605 preserve the observed continuous east-then-north move, never a cut or separate room. Registered source union778x608 normalized1199x938; first view offset0,159, observer view368,0. Direct initial-to-late repeated-rock aliases were rejected. Evidence build/release/beta/r55/scene-7910508-camera-source.json.",
                  "terrain": texture["provenance"]+" Unobserved upper-left area stays opaque black outside both source view paths. No invented room or traversable shortcut.",
                  "confrontation": "Exhausted Ryuka keeps his planted source floor at the original standing167,176 anchor. Complete pant frames0-2 loop; recovery3-5 play once before the later warning. Original Ryuka then moves south167,250 to say goodbye and leaves north; original mounted130,304 turns south as Nalu reflects.",
                  "observers": "Original Shinju112,169 and Pecciotta186,169 in the final viewport, south and left respectively. Source RGB errors14.096/11.949. Shinju turns right toward Pecciotta, returns south at the closing sigh; Pecciotta also turns south. They remain at the observed side passage after the final line.",
                  "emote": emote["provenance"], "effects": "Existing complete faint drifting mist reused with source-specific placement; original four-state Pecciotta pondering balloon runs once between Shinju's doubt and Pecciotta's response, never loops an invented new emote.",
                  "exhaustion": exhausted["provenance"], "positions": "Clear original matches retained in build/release/beta/r55/scene-7910508-actor-source.json. New source geometry uses r.frame's verified410x720 viewport.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910508-dialogue-source.jpg", "Temporary/story-scene-planning/7910508-camera-reference.jpg", "Temporary/story-scene-planning/7910508-registered-ravine-guide.png", "Temporary/story-scene-planning/7910508-emote-reference.jpg"],
                  "music": "Unchanged existing Exvius audio binding: "+music, "termination": "Standard native dialogue and final fade/op24/op67/op4/op92 completion."}
    provenance["canvas_baselines"] = {"reference": [640, 1136], "authored_portrait_type33": [640, 1385], "camera_max_y": 850, "minimum_canvas_rows": 27,
                                      "source": "custom-engine/src/edits/display_geometry.h:169 and original MapDrawManager updateLayer/eventScrlLayer path. Blank rows only; actual-device framing pending."}
    commit_scene(scene, script, room=13, dimensions=[32, 27], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance, camera_target=[812, 850],
                 status="Native Stubborn Resolve authored with twenty-two exact pages, whole connected ravine, full exhaustion/recovery, original rider/observers, continuous registered camera pan and original four-state pondering balloon.")


def native_piece_advice(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910601")
    textures = []
    for suffix, name in [("connected-office-background", "scene_7910601_office.png"), ("complete-desk", "scene_7910601_foreground_desk.png")]:
        path = ROOT / f"data/events/art/7910601-{suffix}.png"
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "provenance": "approved_offline_adaptation2026-12-16. One native image_gen.imagegen call reconstructed the complete connected office from the actual registered source views and the established earlier office identity. Actual tool/source/prompt report build/release/beta/r55/scene-7910601-connected-office-art.json. The foreground desk retains the complete body, shadow, books, bottles, glass and attached lamp through an individually traced2D silhouette with safe own-object padding. No row/column/grid/gap partitions. Earlier accepted office unchanged."})
    path = ROOT / "data/events/art/7910601-commander-anger-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    groups = [[6], [5], [3, 7], [1, 8], [4], [2]]
    selected = [i for group in groups for i in group]
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
             "alpha_threshold": 32, "frame_count": 6, "frame_component_groups": groups,
             "components": {str(i): stats[i].tolist() for i in selected}, "frame_size": [140, 132],
             "source_pivots": [[228, 531], [582, 531], [920, 531], [1259, 531], [1605, 531], [1952, 531]],
             "target_pivot": [68, 108], "normalization": "uniform", "frame_ticks": 15,
             "ownership": "Six complete commander figures in crouch/crouch-bob/takeoff/peak/landing/left-standing order. Jump figures explicitly own their independently connected ground shadows as component groups[3,7] and[1,8]. Full cap, fists, boots and shadows retained. No row/column/grid/gap partitions.",
             "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:3747.25-3753.5",
                            "generation": "Entire six-pose angry crouch and single-hop action generated in one Codex CLI native image_gen.imagegen call.",
                            "generation_report": "build/release/beta/r55/scene-7910601-commander-anger-generation.json",
                            "limitations": "Generated adaptation, not original archive pixels. Minor identity differences, nearly identical first crouches and raw residual edge alpha documented. Whole ownership excludes distant edge noise; shared floor pivots retain actual airborne gaps."}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    scene["animation_assets"] = {"commander_anger": asset}
    def xy(x, y, lower=False):
        return [round(492+x*632/410), round(37+(y-24+(55 if lower else 0))*632/410)]
    original = r.native_npc_sheet("200100500")[:58, :58]
    yy, xx = np.nonzero(original[:, :, 3] > 40)
    pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    def anger_origin(x, y):
        anchor = xy(x, y, True)
        return [round(anchor[0]+pivot[0]*1.86-68), round(anchor[1]+pivot[1]*1.86-108)]
    native_actors = [{"event_id": 200001, "npc_id": 100014500, "xy": xy(167, 600), "layer": 4},
                     {"event_id": 200002, "npc_id": 200100500, "xy": xy(167, 125), "layer": 2},
                     {"event_id": 200003, "npc_id": 200100400, "xy": xy(167, 235), "layer": 4}]
    for index, position in enumerate([(223, 290), (223, 290), (223, 290), (214, 299), (204, 309), (204, 309)]):
        native_actors.append({"event_id": 200004+index, "event_kind": 0, "xy": anger_origin(*position),
            "image": {"atlas_id": 30004+index, "name": f"scene_7910601_anger_{index}.png",
                      "generated_frame": {"animation": "commander_anger", "index": index}, "sha256": asset["native_frame_sha256"][index],
                      "event_fields": [140, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000040000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music("la321_dungeon_machine1.acb")
    script.face(200002, 0, wait=False)
    script.face(200003, 1)
    script.pause(120)
    script.move(200001, *xy(167, 290, True), 2, wait=False)
    script.move(200002, *xy(315, 125), 4)
    script.move(200003, *xy(131, 235), 2)
    script.move(200003, *xy(131, 217, True), 2, wait=False)
    script.move(200002, *xy(315, 290, True), 4, wait=False)
    script.camera(812, 690, 2, wait=False)
    script.pause(40)
    script.say(0)
    script.move(200002, *xy(204, 290, True), 2)
    script.face(200002, 2, wait=False)
    script.face(200001, 3)
    for index in range(1, 12):
        if index == 2:
            script.move(200002, *xy(223, 290, True), 1)
            script.face(200002, 2)
        elif index == 3:
            script.move(200001, *xy(167, 309, True), 1)
            script.face(200001, 0)
        elif index == 4:
            script.face(200001, 3)
        elif index == 5:
            script.visible(200002, False)
            script.visible(200004, True)
            script.pause(15)
            script.visible(200004, False)
            script.visible(200005, True)
        elif index == 6:
            script.move(200001, *xy(158, 309, True), 1, wait=False)
            script.say(6, wait=False)
            script.visible(200005, False)
            for frame in range(2, 5):
                script.visible(200004+frame, True)
                script.pause(15)
                script.visible(200004+frame, False)
            script.visible(200009, True)
            script.pause(15)
            script.visible(200009, False)
            script.move(200002, *xy(204, 309, True), 0)
            script.face(200002, 2)
            script.visible(200002, True)
            script.face(200001, 3)
            script.add(1)
            continue
        elif index == 9:
            script.move(200002, *xy(204, 272, True), 1)
            script.face(200002, 2, wait=False)
            script.face(200001, 1)
        elif index == 10:
            script.move(200002, *xy(167, 217, True), 2)
            script.face(200002, 2, wait=False)
            script.face(200003, 3)
        script.say(index)
    script.pause(60)
    pages = [("Division Commander", "You're back! I take it that means you won?", 3730.625),
             ("Ryuka", "Nope. It's impossible. I give up.", 3734.5),
             ("Division Commander", "I-I don't believe it... Even you can't defeat her!?", 3737.875),
             ("Ryuka", "I'm sorry, but she's just too strong. She's more than this unit could ever handle.", 3741.75),
             ("Ryuka", "The bigwig at your headquarters was right. Just leave her in peace.", 3745.25),
             ("Division Commander", "So it's come to this... Leaving her in peace...", 3747.25),
             ("Division Commander", "Over my dead body!", 3752.125),
             ("Division Commander", "I've already told headquarters that I have something incredible to report!", 3756.0),
             ("Ryuka", "Why would you jump the gun like that?", 3758.25),
             ("Division Commander", "Damn it! Enough of you! Get out of my sight! You there... soldier!", 3762.375),
             ("Aldore Soldier", "M-me, sir?", 3767.125),
             ("Division Commander", "Tell everyone to fall in! We're going hunting for coeurl riders!", 3771.0)]
    ids = {"Ryuka": "100014500", "Division Commander": "200100500", "Aldore Soldier": "200100400"}
    dialogue = [{"display_name": name, "actor_npc_id": ids[name], "native_teller": name == "Division Commander", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Ryuka", "100014500"), ("Guard", "200100500"), ("Aldore Soldier", "200100400")]]
    objects = [{"name": "complete office with downward camera extent", "texture": textures[0]["sha256"], "provenance": textures[0]["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 779], "translation": [492, 37], "scale_percent": 100, "layer": 1}]},
               {"name": "complete desk and attached lamp foreground", "texture": textures[1]["sha256"], "provenance": textures[1]["provenance"],
                "parts": [{"rectangle": [0, 0, 336, 196], "translation": [639, 168], "scale_percent": 100, "layer": 3}]}]
    provenance = {"source": "1x7O4LM1lUY:3724-3775", "dialogue": "Twelve complete original English pages. Partial first samples were resolved with3734.5 (Nope. It's impossible. I give up.) and3752.125 (Over my dead body!). No guessed completion. Division Commander remains a source-local teller, while using the exact blue Guard graphic200100500.",
                  "opening": "The source commander begins behind the desk at167,125. Upper26px template matching resolves the desk-occluded original pose0, RGB19.515; rejected full-body fits are not used. Soldier is already in the room at167,235 facing north, not an invented messenger entrance. Ryuka arrives from the south; commander rounds the right end of the desk to315,290 in the lower viewport.",
                  "camera": "Actual source affine registration fits down54.77 source pixels with394 inliers. Native view shift uses rounded55 pixels, target812,605 to812,690. Whole guide used56px overlap with about1px residual, reflected in the factual art report's minor2-3px alignment differences. Whole background covers the required floor through both views. No black strip or row-copy extension.",
                  "desk": "One complete individually owned2D desk silhouette includes every tabletop prop, its complete attached lamp and lower bevel/shadow. Commander uses layer2 behind its layer3 foreground initially; Ryuka and soldier use layer4 in front. No partial character crops or unobserved alternate graphic.",
                  "staging": "Commander approaches204,290, steps back223,290, crouches at the observed angry pause and makes one hop while exclaiming. Complete airborne bodies explicitly retain detached shadows. He lands toward204,309 as Ryuka shifts158,309, then moves204,272 and167,217 to hail the soldier. The soldier turns right, Ryuka looks north. All three remain as seen at the final source frame; no unobserved departure.",
                  "animation": asset["provenance"], "positions": "Source clear-frame measurements and the occluded-head fit retained in build/release/beta/r55/scene-7910601-actor-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910601-dialogue-source.jpg", "Temporary/story-scene-planning/7910601-opening-reference.jpg", "Temporary/story-scene-planning/7910601-page-reveals.jpg", "Temporary/story-scene-planning/7910601-commander-motion-reference.jpg"],
                  "music": "Silent PCM confirms existing400321 la321_dungeon_machine1.acb across3730.9,3747,3763.1 with scores0.991/0.989/0.994 and progressing bank offsets6.7566/22.8566/38.9566. Evidence build/release/beta/r55/scene-batch-b-audio-source.json. Original working bank unchanged.",
                  "termination": "Standard native dialogue, final fade and normal op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=14, dimensions=[20, 22], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native A Piece of Advice authored with twelve complete verified pages, original three actors, desk occlusion and downward opening camera, complete angry squat/hop, final squad orders and source-confirmed music.")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7910601")
        target["plan"]["camera_plan"] = "Preserve the desk foreground and short downward scroll as Ryuka arrives from the south."
        target["plan"]["effect_plan"] = ["Commander rounds the desk, crouches and hops once, confronts Ryuka and hails the soldier already stationed in the room."]
        r.save_source(current)


def native_will_leader(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910603")
    path = ROOT / "data/events/art/7910603-connected-sand-background.png"
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910603_connected_sand.png",
               "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-16. One Codex CLI native image_gen.imagegen call from the registered whole source world and lower camera view. Complete upper rocky approach, black cave mouth and diagonal sand basin, no baked living/fallen actors. Actual tool/source/prompt report build/release/beta/r55/scene-7910603-connected-sand-art.json. Generated adaptation, not original archive pixels."}
    path = ROOT / "data/events/art/7910603-fallen-soldier-poses.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    fallen = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "alpha_threshold": 32, "frame_count": 2, "frame_component_groups": [[1], [2]],
              "components": {str(i): stats[i].tolist() for i in [1, 2]}, "frame_size": [116, 60], "content_size": [106, 44],
              "alignment": "center", "normalization": "uniform", "frame_ticks": 30,
              "ownership": "Two complete individually reviewed2D collapsed soldier bodies, head-left and head-right, including all limbs/helmet and their tiny associated shadow. Whole silhouettes only, no row/column/grid/gap cuts.",
              "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:3891.135,3931",
                             "generation": "The two observed opposite orientations of the same static fallen-soldier design generated together in one Codex CLI native image_gen.imagegen call.",
                             "generation_report": "build/release/beta/r55/scene-7910603-fallen-soldier-generation.json",
                             "limitations": "Generated source adaptation. The earlier night capture does not match the daylight pose/palette and stays unchanged. Minor shading differences and distant raw alpha noise documented; complete2D ownership excludes unowned noise."}}
    fallen_frames = r.generated_animation_frames(fallen)
    fallen["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in fallen_frames]
    mounted = next(s for s in value["scenes"] if s["mission_id"] == "7910306")["animation_assets"]["mounted_ready"]
    scene["animation_assets"] = {"fallen_soldier": fallen, "mounted_ready": mounted}
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    formation = [(57, 382), (278, 382), (131, 400), (204, 400), (75, 419), (259, 419), (39, 455), (296, 455)]
    native_actors = [{"event_id": 200001, "npc_id": 100014320, "xy": xy(136, 106)}]
    for index, position in enumerate(formation):
        native_actors.append({"event_id": 200002+index, "npc_id": 200100400, "xy": xy(*position)})
    native_actors += [{"event_id": 200010, "npc_id": 200100400, "xy": xy(112, 474)},
                      {"event_id": 200011, "npc_id": 200100400, "xy": xy(223, 474)},
                      {"event_id": 200012, "npc_id": 200100500, "xy": xy(167, 602)}]
    def image_actor(eid, name, position, size, visible=False, layer=3, scale=100, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, scale],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, layer, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    for index, (pose, position) in enumerate([(0, (116, 118)), (1, (232, 154)), (0, (116, 228)), (1, (208, 296))]):
        image_actor(200013+index, f"scene_7910603_fallen_{index}.png", xy(*position), [116, 60], True,
                    generated_frame={"animation": "fallen_soldier", "index": pose}, sha256=fallen["native_frame_sha256"][pose])
    sweat = next(a["image"] for a in next(s for s in value["scenes"] if s["mission_id"] == "7910301")["native"]["actors"]
                 if a.get("image", {}).get("name") == "scene_7910301_sweat.png")
    for eid, position in [(200017, (132, 440)), (200018, (243, 440))]:
        image_actor(eid, f"scene_7910603_sweat_{eid}.png", xy(*position), [62, 57], True, scale=65,
                    source=sweat["source"], sha256=sweat["sha256"], provenance=sweat["provenance"]+" Same original white/blue sweat balloon reused whole at65-percent to match this source's26px visible size.")
    sheet = r.native_npc_sheet("100014320")[:116, :116]
    yy, xx = np.nonzero(sheet[:, :, 3] > 40)
    pivot = [(int(xx.min())+int(xx.max())+1)/2, int(yy.max())+1]
    rider_anchor = xy(136, 216)
    ready_xy = [round(rider_anchor[0]+pivot[0]*1.86-84), round(rider_anchor[1]+pivot[1]*1.86-144)]
    for index in range(4):
        image_actor(200019+index, f"scene_7910603_mounted_draw_{index}.png", ready_xy, [190, 190],
                    generated_frame={"animation": "mounted_ready", "index": index}, sha256=mounted["native_frame_sha256"][index])
    image_actor(200023, "scene_7910603_mounted_hold.png", ready_xy, [190, 190],
                generated_strip={"animation": "mounted_ready", "frame_indices": [4, 5, 6, 7]}, sha256=mounted["native_held_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040c00030000"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 0, wait=False)
    for eid in range(200002, 200013):
        script.face(eid, 1, wait=False)
    script.window(False, force=True)
    script.pause(100)
    script.window(True)
    script.move(200010, *xy(113, 584), 2, wait=False)
    script.move(200011, *xy(223, 584), 2, wait=False)
    script.visible(200017, False)
    script.visible(200018, False)
    script.camera(812, 944, 2)
    script.face(200010, 3, wait=False)
    script.face(200011, 2)
    for index in range(7):
        if index == 4:
            script.move(200012, *xy(167, 565), 1)
            script.face(200012, 0)
            for soldier, (x, _) in enumerate(formation):
                script.face(200002+soldier, 3 if x < 167 else 2, wait=False)
        elif index == 6:
            script.face(200012, 1)
        script.say(index)
    script.camera(812, 605, 2)
    script.move(200001, *xy(136, 216), 2)
    script.face(200001, 0)
    script.say(7)
    script.window(False, force=True)
    script.visible(200001, False)
    for index in range(4):
        script.visible(200019+index, True)
        script.pause(10)
        script.visible(200019+index, False)
    script.visible(200023, True)
    script.pause(90)
    pages = [("Unremarkable Aldore Soldier", "Th-this is madness, sir! How exactly are we going to beat that monster!?", 3896.375),
             ("Division Commander", "Weaklings like you need to think outside of the box, understand!?", 3899.625),
             ("Division Commander", "You'll form three teams! One team will shoot at her from a distance...", 3904.25),
             ("Division Commander", "The other two will take turns wearing her out in direct combat!", 3908.125),
             ("Lethargic Aldore Soldier", "Isn't that a little underhanded? Sure, she's much stronger, but she fights fairly...", 3915.125),
             ("Division Commander", "Shut up, shut up, shut up! Just get me results! I don't care what it takes!", 3917.5),
             ("Division Commander", "Just shut up and do as you're told!", 3921.75),
             ("Nalu", "No matter how many soldiers there are, it doesn't matter. We'll destroy every last one of them!", 3929.25)]
    dialogue = [{"display_name": name, "actor_npc_id": "100014300" if name == "Nalu" else "200100500" if name == "Division Commander" else "200100400",
                 "native_teller": name != "Nalu", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Nalu", "100014300"), ("Nalu & Est", "100014320"), ("Guard", "200100500"), ("Aldore Soldier", "200100400")]]
    objects = [{"name": "complete connected upper rock approach and sand basin", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:3885.375-3933.375", "dialogue": "Eight complete original pages. Descriptive Unremarkable/Lethargic Aldore Soldier and Division Commander labels use native local tellers. Nalu uses existing master100014300. No battle rates, teams or combat statistics are invented from the spoken strategy.",
                  "formation": "Ten living original200100400 soldiers, all individually placed. Upper eight fixed source anchors57,382;278,382;131,400;204,400;75,419;259,419;39,455;296,455. Front two initially112,474 and223,474 march south110px to113,584 and223,584 during the lower camera move. Initial pose4/source RGB8.1-14.4; lower-view flank poses12/8. All ten face/turn changes follow actual source matches in scene-7910603-actor-source.json.",
                  "commander": "Exact original blue Guard200100500 at167,602, initially north-facing. He steps north37px to167,565 and turns south when soldiers question the plan, then back north for the final command.",
                  "rider": "Original Nalu/Est100014320 front/south-facing at136,106, RGB15.15. After camera returns she advances110px to136,216, RGB12.39, then opens framing and draws the observed upper-left spear. Reuses the already authored whole eight-frame front-ready action from7910306: draw0-3 once, held4-7 only. No repeated draw loop.",
                  "fallen": "Four separate static collapsed soldiers, two head-left and two head-right. All bodies/helmets/limbs remain whole. Generated pair preserves observed daylight outfit. Approximate template placement errors28-30 are not original identity proof; whole source review corrects the fourth body's vertical placement from the rejected280 proposal to296. Evidence scene-7910603-fallen-position-source.json and7910603-fallen-alignment-source.png.",
                  "camera": "Full initial world opens, then native target812,944 follows the measured220.24px source downward shift (rounded220). It returns to812,605 before the final rider line. The full410x696 source union covers both views without extra terrain, repeated screen pieces or cuts. Actual registration scene-7910603-camera-source.json.",
                  "sweat": "The two initial original white/blue worry balloons reuse the accepted complete source emote. They disappear as the front two soldiers approach their commander, matching the source. Whole graphic scale65-percent matches the smaller observed projection.",
                  "scenery": texture["provenance"], "evidence": ["Temporary/story-scene-planning/scene-7910603-dialogue-source.jpg", "Temporary/story-scene-planning/7910603-camera-reference.jpg", "Temporary/story-scene-planning/7910603-final-rider-reference.jpg"],
                  "music": "Silent PCM confirms existing400304 la304_dungeon_tower1.acb at3891.825/3906.875/3921.925, scores0.990/0.977/0.981 and progressing bank29.15/44.20/59.25s. Evidence build/release/beta/r55/scene-7910603-7910608-audio-source.json. Original working bank unchanged.",
                  "termination": "Standard native dialogue, final fade and normal op24/op67/op4/op92 completion. Existing following battle unchanged."}
    provenance["canvas_baselines"] = {"reference": [640, 1136], "authored_portrait_type33": [640, 1385], "camera_max_y": 944, "minimum_canvas_rows": 29,
                                      "source": "custom-engine/src/edits/display_geometry.h:169 and original MapDrawManager updateLayer/eventScrlLayer path. Blank rows only; actual-device framing pending."}
    commit_scene(scene, script, room=15, dimensions=[20, 29], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance,
                 status="Native Will of the Leader authored with eight exact pages, ten original soldiers and commander, four complete fallen bodies, formation movements/turns, full camera descent/return and mounted readiness.")


def native_captured(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910608")
    texture = dict(next(s for s in value["scenes"] if s["mission_id"] == "7910603")["authored_textures"][0])
    texture["provenance"] += " Direct reuse for Captured: source background registration proves the same complete world, initial camera73.3 source pixels below the later view, not a new location."
    animations = {}
    for name, filename, count, size, extra in [
        ("nalu_captured", "7910608-nalu-captured-pose.png", 1, [96, 96], {"content_size": [58, 70], "alignment": "center"}),
        ("est_injured", "7910608-est-injured-animation.png", 6, [190, 94],
         {"source_pivots": [[550, 243], [550, 477], [550, 716], [550, 952], [550, 1191], [550, 1431]], "target_pivot": [116, 72]})]:
        path = ROOT/"data/events/art"/filename
        rgba = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": count, "frame_component_groups": [[i] for i in range(1, count+1)],
                 "components": {str(i): stats[i].tolist() for i in range(1, count+1)}, "frame_size": size,
                 "normalization": "uniform", "frame_ticks": 12, **extra,
                 "ownership": "Complete reviewed two-dimensional figure identity and all associated nearby detached detail. No row/column/grid/gap partition; distant generated alpha haze remains unowned.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:4395.56,4422.625,4440.5",
                                "generation": "One deliberate Codex CLI native image_gen.imagegen call for this whole design. All six Est motion frames generated together in that one call; Nalu is one complete static collapsed pose.",
                                "generation_report": "build/release/beta/r55/scene-7910608-"+("nalu-captured-generation.json" if count == 1 else "est-injured-generation.json"),
                                "limitations": "Generated source adaptation, not original archive pixels. Est raw distant amber haze excluded by whole silhouette ownership; minor drawn-detail differences remain. No restraints, blood or added injury marks."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        if count == 6:
            asset["native_breath_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames[:2])).hexdigest()
        animations[name] = asset
    scene["animation_assets"] = animations
    def xy(x, y):
        return [round(492+x*632/410), round(37+(y-24)*632/410)]
    def initial(x, y):
        return xy(x, y+73)
    def centered(x, y, pivot, first=True):
        position = initial(x, y) if first else xy(x, y)
        return [position[0]-pivot[0], position[1]-pivot[1]]
    native_actors = [{"event_id": 200001, "npc_id": 200100500, "xy": initial(167, 345)}]
    def graphic(eid, name, position, size, visible=False, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, 3, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    graphic(200002, "scene_7910608_nalu_captured.png", centered(202, 253, [48, 48]), [96, 96], True,
            generated_frame={"animation": "nalu_captured", "index": 0}, sha256=animations["nalu_captured"]["native_frame_sha256"][0])
    est_position = centered(216, 165, [116, 72])
    graphic(200003, "scene_7910608_est_breathing.png", est_position, [190, 94], True,
            generated_strip={"animation": "est_injured", "frame_indices": [0, 1]}, sha256=animations["est_injured"]["native_breath_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001021400030100"
    soldiers = [(77, 235), (260, 235), (57, 345), (278, 345), (94, 382), (241, 382), (131, 400), (204, 400)]
    native_actors += [{"event_id": 200004+index, "npc_id": 200100400, "xy": initial(*position)} for index, position in enumerate(soldiers)]
    native_actors += [{"event_id": 200012, "npc_id": 100014500, "xy": xy(167, 473)},
                      {"event_id": 200013, "npc_id": 100014600, "xy": xy(131, 473)},
                      {"event_id": 200014, "npc_id": 100014400, "xy": xy(204, 473)}]
    emotes = [{"path": "data/events/art/7910608-commander-exclamation-original.png", "sha256": "69511f86ea72db2925aee4256ed05b970c2e0778036dc16fd78eefc7e798d35e", "native_size": [49, 51],
               "provenance": "Original recording1x7O4LM1lUY:4395.56. Complete closed white balloon and enclosed original red exclamation mark, owned by its two-dimensional outer contour, no row/column/grid/gap partition. Source report scene-7910608-emote-source.json."},
              {"path": "data/events/art/7910608-commander-note-original.png", "sha256": "914306246af70a6c15b5af19718265bba819c86c016176d133f3ea2e140cd12d", "native_size": [46, 42],
               "provenance": "Original recording1x7O4LM1lUY:4403.125. Complete closed white balloon and enclosed original red musical note, owned by its two-dimensional outer contour, no row/column/grid/gap partition. Source report scene-7910608-note-source.json."}]
    for eid, name, emote, position in [(200015, "commander_exclamation", emotes[0], (201, 325)),
                                      (200020, "commander_note", emotes[1], (201, 290)),
                                      (200021, "soldier_exclamation", emotes[0], (165, 143))]:
        size = emote["native_size"]
        graphic(eid, "scene_7910608_"+name+".png", centered(*position, [round(size[0]/2), round(size[1]/2)]), size,
                source=emote["path"], sha256=emote["sha256"], provenance=emote["provenance"])
    for index in range(2, 6):
        graphic(200014+index, f"scene_7910608_est_action_{index}.png", est_position, [190, 94],
                generated_frame={"animation": "est_injured", "index": index}, sha256=animations["est_injured"]["native_frame_sha256"][index])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 718])
    script.music(value["resource_evidence"]["400311"]["catalog_row"]["pJ56sAEo"])
    for eid in range(200012, 200015):
        script.visible(eid, False)
    script.face(200001, 1, wait=False)
    script.face(200004, 3, wait=False)
    script.face(200005, 2, wait=False)
    for eid in range(200006, 200012):
        script.face(eid, 1, wait=False)
    for page in range(3):
        script.say(page)
    script.visible(200015, True)
    script.pause(30)
    script.visible(200015, False)
    script.say(3)
    script.move(200001, *initial(167, 309), 2)
    script.face(200001, 0)
    script.say(4)
    script.visible(200020, True)
    script.say(5)
    script.visible(200020, False)
    script.move(200001, *initial(-90, 309), 2, wait=False)
    for eid in range(200006, 200010):
        script.move(eid, *initial(-90, soldiers[eid-200004][1]), 2, wait=False)
        script.pause(18)
    script.move(200004, *initial(183, 326), 2, wait=False, vertical_first=False)
    script.move(200005, *initial(222, 326), 2, wait=False, vertical_first=False)
    script.move(200002, *centered(202, 326, [48, 48]), 2)
    script.move(200004, *initial(-90, 326), 2, wait=False)
    script.move(200005, *initial(-51, 326), 2, wait=False)
    script.move(200002, *centered(-71, 326, [48, 48]), 2)
    for eid in [200001, 200002, *range(200004, 200010)]:
        script.visible(eid, False)
    script.move(200010, *initial(131, 260), 2)
    script.say(6)
    script.move(200010, *initial(132, 162), 2)
    script.face(200010, 3)
    script.say(7)
    script.visible(200003, False)
    for eid in [200016, 200017]:
        script.visible(eid, True)
        script.pause(12)
        script.visible(eid, False)
    script.visible(200017, True)
    script.visible(200021, True)
    script.say(8)
    script.move(200010, *initial(131, 254), 5)
    script.face(200010, 1)
    script.visible(200021, False)
    script.say(9)
    script.move(200011, *initial(204, 290), 2)
    script.say(10)
    script.face(200011, 2)
    script.say(11)
    script.move(200010, *initial(-90, 254), 2, wait=False)
    script.move(200011, *initial(-90, 290), 2)
    script.visible(200010, False)
    script.visible(200011, False)
    script.visible(200017, False)
    for eid in [200018, 200019]:
        script.visible(eid, True)
        script.pause(12)
        script.visible(eid, False)
    script.visible(200003, True)
    script.camera(812, 605, 2)
    script.say(12)
    script.say(13)
    script.visible(200012, True)
    script.move(200012, *xy(167, 364), 2)
    script.face(200012, 1)
    script.say(14)
    script.say(15)
    script.move(200012, *xy(167, 254), 2)
    script.face(200012, 0)
    script.music(value["resource_evidence"]["400318"]["catalog_row"]["pJ56sAEo"])
    script.visible(200013, True)
    script.visible(200014, True)
    script.move(200013, *xy(131, 327), 2, wait=False)
    script.move(200014, *xy(204, 364), 2)
    script.face(200013, 1, wait=False)
    script.face(200014, 1)
    for page in range(16, 19):
        script.say(page)
    pages = [("Division Commander", "Hah... Stubborn thing!", 4389.25),
             ("Artless Aldore Soldier", "What should we do? Kill them?", 4391.25),
             ("Division Commander", "Do you even need to ask? Of course you kill them!", 4394.625),
             ("Division Commander", "No! Wait! Wait, wait, wait...", 4397.875),
             ("Division Commander", "The girl will be our prisoner! Take her back to the garrison...alive!", 4400.25),
             ("Division Commander", "I need proof of what I did, after all! Now men, we march!", 4403.125),
             ("Lethargic Aldore Soldier", "Hey, what should we do about the coeurl?", 4417.5),
             ("Lethargic Aldore Soldier", "It might go on a rampage again... We should just kill it now...", 4421.125),
             ("Est", "Grr!!", 4422.625), ("Lethargic Aldore Soldier", "Wah!", 4424.125),
             ("Unremarkable Aldore Soldier", "Forget about it! The boss got what he wanted, so let's get the hell out of here.", 4426.5),
             ("Unremarkable Aldore Soldier", "Besides, it's just that girl's pet, right? It won't last long by itself.", 4430.625),
             ("Est", "Mew... Meooow.", 4440.5), ("Est", "Meow...meow...", 4444.875),
             ("Ryuka", "See. I told you, didn't I?", 4449.25),
             ("Ryuka", "Even if you keep on fighting...the two of you can't change anything...", 4454.75),
             ("Pecciotta", "Good day, feline. You look like you're running out of lives.", 4462.5),
             ("Ryuka", "Who are you two?", 4464.25),
             ("Pecciotta", "I can't tell you that, but...we want to make a deal with you.", 4467.625)]
    named = {"Est": "100014310", "Ryuka": "100014500", "Pecciotta": "100014600"}
    dialogue = [{"display_name": name, "actor_npc_id": named.get(name, "200100500" if name == "Division Commander" else "200100400"),
                 "native_teller": name not in named, "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Nalu", "100014300"), ("Est", "100014310"), ("Guard", "200100500"), ("Aldore Soldier", "200100400"),
                                  ("Ryuka", "100014500"), ("Pecciotta", "100014600"), ("Shinju", "100014400")]]
    objects = [{"name": "same complete connected rocky sand basin", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1073], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:4385.375-4470.25", "dialogue": "Nineteen exact original pages, source partial page14 resolved at4449.25. Descriptive soldier and Division Commander labels use native local tellers, existing named masters unchanged.",
                  "movement": "Eight original soldiers plus original blue commander. Two escorts converge on the complete face-down Nalu, take her south then west; commander and four soldiers leave west in stagger. Remaining soldier131,400 approaches131,260 then132,162, faces east, recoils to131,254 after Est growls. Other soldier204,400 approaches204,290, turns west and leads their departure. Actual source actor templates and RGB errors retained in scene-7910608-actor-source.json, including rejection of earlier incomplete ROIs.",
                  "camera": "Same full Will of the Leader background reused directly. Registration proves initial scenery shift-73.3 source pixels and final0; authored native camera812,718 returns812,605. Source art and actor coordinates remain in that one world. scene-7910608-camera-source.json.",
                  "est": "One complete six-frame side-lying weak Est action. First two frames form a subtle resting/breathing loop, frames2-3 raise head for the growl,4-5 lower it, then rest resumes. Whole drawn whiskers and tail retained; no fabricated damage or combat mechanics.",
                  "emotes": "Complete original red exclamation and musical-note white balloons recovered from4395.56 and4403.125 by their closed outer contour. The original exclamation is also reused over the recoiling soldier as observed. scene-7910608-emote-source.json and scene-7910608-note-source.json.",
                  "music": "Silent PCM confirms400311 initially:4394/4402/4423/4444s scores0.953/0.955/0.941/0.885 with progressing offsets8.42/16.42/37.42/58.42s.400318 begins with Pecciotta/Shinju entry after page15:4458/4464s0.937/0.981 at0.87/6.87s. Existing banks preserved. scene-7910608-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910608-dialogue-source.jpg", "Temporary/story-scene-planning/7910608-action-reference.jpg"],
                  "termination": "Native op8 dialogue and normal op24/op67/op4/op92 completion after the deal, no new combat or capture mechanics."}
    commit_scene(scene, script, room=16, dimensions=[20, 25], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance, camera_target=[812, 718],
                 status="Native Captured authored with19 exact pages, original escort/commander movement, whole captured Nalu pose, six-frame weak Est action, original emotes, camera rise and two confirmed music cues.")


def native_attack_coeurl_rider(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910701")
    textures = []
    for suffix, report in [("high-office", "office"), ("sand-battlefield", "battlefield")]:
        path = ROOT/f"data/events/art/7910701-{suffix}-background.png"
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": f"scene_7910701_{suffix}.png",
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "provenance": f"approved_offline_adaptation2026-12-16. One source-specific Codex CLI native image_gen.imagegen call for this complete opaque632x692 location after the completed Data dump lookup. Whole image normalization, no scenery partitions. Actual source/prompt/tool/defects report build/release/beta/r55/scene-7910701-{report}-generation.json. Generated adaptation, not archive-original pixels."})
    def owned(name, filename, groups, size, report, **extra):
        path = ROOT/"data/events/art"/filename
        rgba = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": len(groups), "frame_component_groups": groups,
                 "components": {str(i): stats[i].tolist() for group in groups for i in group}, "frame_size": size,
                 "normalization": "uniform", "frame_ticks": 8, **extra,
                 "ownership": "Each complete two-dimensional figure/effect silhouette owns its associated nearby detached detail. No row/column/grid/gap partition. Distant generated alpha haze is not part of a figure.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:4647.5-4661",
                                "generation": "Entire requested motion, every frame together in one Codex CLI native image_gen.imagegen call for this action.",
                                "generation_report": "build/release/beta/r55/"+report,
                                "limitations": "Generated source adaptation. Minor drawing differences retained honestly in actual generation report; not original archive pixels."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        return asset, frames
    mounted, mounted_frames = owned("shinju_riding", "7910701-shinju-est-run-animation.png", [[2], [1], [4], [3], [7], [6], [10], [9]], [190, 132], "scene-7910701-shinju-run-generation.json",
                                    source_pivots=[[250, 330], [750, 342], [250, 696], [750, 672], [250, 1063], [750, 1081], [250, 1436], [750, 1402]], target_pivot=[95, 110])
    mounted["native_left_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(mounted, mounted_frames[:4])).hexdigest()
    mounted["native_right_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(mounted, mounted_frames[4:])).hexdigest()
    mounted["provenance"]["limitations"] += " The source's pale twin tails overlap in generated side view and read as a high ponytail. Full original identity sheets used; all eight complete bodies/tails/whiskers retained. Raw faint haze excluded by ownership."
    rifle, rifle_frames = owned("rifle_guard", "7910701-rifle-guard-animation.png", [[i] for i in range(1, 9)], [128, 104], "scene-7910701-rifle-generation.json",
                                source_pivots=[[158, 511], [408, 511], [656, 511], [904, 511], [1216, 511], [1490, 511], [1766, 511], [2046, 511]], target_pivot=[78, 88])
    rifle["native_aim_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(rifle, rifle_frames[4:])).hexdigest()
    rifle["provenance"]["limitations"] += " Front rifles remain indistinct as in the small source stance, generated breathing/recoil differences are minimal. Original named soldier master/teller retained, no new NPC record."
    impact, impact_frames = owned("yellow_hit", "7910701-yellow-hit-animation.png", [[3], [1], [2], [4]], [96, 96], "scene-7910701-impact-generation.json", content_size=[80, 80], alignment="center")
    fallen = next(s for s in value["scenes"] if s["mission_id"] == "7910603")["animation_assets"]["fallen_soldier"]
    scene["animation_assets"] = {"shinju_riding": mounted, "rifle_guard": rifle, "yellow_hit": impact, "fallen_soldier": fallen}
    def xy(x, y, outside=False):
        return [round((1800 if outside else 492)+x*632/410), round(37+(y-24)*632/410)]
    def anchored(x, y, pivot, outside=True):
        position = xy(x, y, outside)
        return [position[0]-pivot[0], position[1]-pivot[1]]
    native_actors = [{"event_id": 200001, "npc_id": 200100500, "xy": xy(107, 235)},
                     {"event_id": 200002, "npc_id": 200100400, "xy": xy(167, 473)}]
    def graphic(eid, name, position, size, visible=False, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, 3, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    for eid, position in [(200003, (110, 261)), (200004, (184, 224)), (200005, (293, 261))]:
        graphic(eid, f"scene_7910701_guard_{eid}.png", anchored(*position, [78, 88]), [128, 104], True,
                generated_frame={"animation": "rifle_guard", "index": 0}, sha256=rifle["native_frame_sha256"][0])
    for eid, position in [(200006, (137, 335)), (200007, (174, 406)), (200008, (248, 369))]:
        graphic(eid, f"scene_7910701_rifle_{eid}.png", anchored(*position, [78, 88]), [128, 104], True,
                generated_strip={"animation": "rifle_guard", "frame_indices": [4, 5, 6, 7]}, sha256=rifle["native_aim_strip_sha256"])
        native_actors[-1]["image"]["page_image_hex"] = "0000000001040800030100"
    for eid, index, position in [(200009, 0, (163, 300)), (200010, 0, (110, 407)), (200011, 1, (277, 391))]:
        graphic(eid, f"scene_7910701_fallen_{eid}.png", anchored(*position, [58, 30]), [116, 60],
                generated_frame={"animation": "fallen_soldier", "index": index}, sha256=fallen["native_frame_sha256"][index])
    for eid, direction, indices in [(200012, "right", [4, 5, 6, 7]), (200013, "left", [0, 1, 2, 3])]:
        graphic(eid, f"scene_7910701_shinju_run_{direction}.png", anchored(-100, 335, [95, 110]), [190, 132],
                generated_strip={"animation": "shinju_riding", "frame_indices": indices}, sha256=mounted[f"native_{direction}_strip_sha256"])
        native_actors[-1]["image"]["page_image_hex"] = "0000000001040600030000"
    for eid, position in [(200014, (75, 204)), (200015, (149, 167)), (200016, (259, 204))]:
        native_actors.append({"event_id": eid, "npc_id": 200100400, "xy": xy(*position, True)})
    for index in range(4):
        graphic(200017+index, f"scene_7910701_hit_{index}.png", anchored(100, 289, [48, 48]), [96, 96],
                generated_frame={"animation": "yellow_hit", "index": index}, sha256=impact["native_frame_sha256"][index])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400321"]["catalog_row"]["pJ56sAEo"])
    for eid in [200002, 200014, 200015, 200016]:
        script.visible(eid, False)
    script.face(200001, 2)
    script.say(0)
    script.move(200001, *xy(157, 235), 2)
    script.face(200001, 3)
    script.say(1)
    script.move(200001, *xy(167, 235), 2)
    script.face(200001, 0)
    script.say(2)
    script.face(200001, 1)
    for page in range(3, 10):
        script.say(page)
    script.visible(200002, True)
    script.move(200002, *xy(167, 382), 3)
    script.face(200002, 1)
    script.say(10)
    script.face(200001, 0)
    script.say(11)
    script.face(200001, 1)
    script.say(12)
    script.move(200001, *xy(167, 217), 2)
    script.face(200001, 0)
    script.say(13)
    script.say(14)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200001, False)
    script.visible(200002, False)
    script.camera(2120, 605)
    script.music(value["resource_evidence"]["400320"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.say(15)
    def charge(eid, start, hit, end, soldier, fallen_eid, pause_before=0):
        if pause_before:
            script.pause(pause_before)
        script.move(eid, *anchored(*start, [95, 110]), 0)
        script.visible(eid, True)
        script.move(eid, *anchored(*hit, [95, 110]), 8)
        for index in range(4):
            script.move(200017+index, *anchored(hit[0]-25, hit[1]-30, [48, 48]), 0)
            script.visible(200017+index, True)
            script.pause(3)
            script.visible(200017+index, False)
        script.visible(soldier, False)
        script.visible(fallen_eid, True)
        script.move(eid, *anchored(*end, [95, 110]), 8)
        script.visible(eid, False)
    charge(200012, (-80, 335), (160, 335), (490, 335), 200006, 200009)
    script.say(16)
    charge(200013, (490, 435), (130, 435), (-80, 435), 200007, 200010, 30)
    charge(200012, (-80, 408), (277, 408), (490, 408), 200008, 200011, 30)
    for graphic_id, npc_id in [(200003, 200014), (200004, 200015), (200005, 200016)]:
        script.visible(graphic_id, False)
        script.visible(npc_id, True)
        script.face(npc_id, 1, wait=False)
        x = {200014: 75, 200015: 149, 200016: 259}[npc_id]
        script.move(npc_id, *xy(x, -100, True), 4, wait=False)
        script.pause(45)
    script.pause(60)
    pages = [("Division Commander", "Every day, I asked myself the same question.", 4575.875),
             ("Division Commander", "What more can I do for the glory of our empire and its army?", 4578.625),
             ("Headquarters", '"...Spare us the theatrics. If you have something to say, speak plainly."', 4582.125),
             ("Division Commander", "Ahem... Very well then!", 4586.625),
             ("Division Commander", "That scourge of Crystallis, who has vexed us all with her brazen disregard for the law of the land...", 4591.625),
             ("Division Commander", "That coeurl rider has been apprehended alive, by my unit!", 4596.875),
             ("Division Commander", "With her capture, the land which rightfully belongs to our empire can now be used for the development of new facilities.", 4601.875),
             ("Division Commander", "Furthermore, I propose we extract information about coeurl taming from her!", 4605.75),
             ("Division Commander", "We can expect increased effectiveness from our army's coeurl rider unit!", 4608.75),
             ("Division Commander", "Two chocobos with one stone! We are on the verge of greatness. We are this close to...", 4612.875),
             ("Aldore Soldier", "Reporting! The coeurl rider is attacking this garrison!!", 4617.75),
             ("Division Commander", "Soldier!! I'm in the middle of an extremely important report and... Wait...wh-what did you just say!?", 4626.75),
             ("Headquarters", '"What is the meaning of this? You said the coeurl rider had been apprehended, didn\'t you?"', 4630.25),
             ("Division Commander", "No...um...perhaps there's been a misunderstanding... You...explain your report!", 4637.375),
             ("Aldore Soldier", "W-what? I'm just reporting the facts!", 4640),
             ("Aldore Soldier", "Aaaah! Th-the coeurl rider is here! Fire! Open fire!", 4650),
             ("Shinju", "Wooo! Get em, lil' coeurl! Tear the Aldore soldiers to shreds!", 4654.375)]
    dialogue = []
    for name, text, seconds in pages:
        line = {"display_name": name, "text": text, "source_seconds": seconds}
        if name != "Headquarters":
            line["actor_npc_id"] = "100014400" if name == "Shinju" else "200100500" if name == "Division Commander" else "200100400"
        if name in ("Headquarters", "Division Commander"):
            line["native_teller"] = True
        dialogue.append(line)
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Guard", "200100500"), ("Aldore Soldier", "200100400"), ("Shinju", "100014400"), ("Est", "100014310")]]
    objects = [{"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 692], "translation": [origin, 37], "scale_percent": 100, "layer": 1}]}
               for texture, name, origin in zip(textures, ["whole high office and active communication display", "whole attacked sand battlefield"], [492, 1800])]
    provenance = {"source": "1x7O4LM1lUY:4570.75-4662.375", "dialogue": "Seventeen exact pages. Remote Headquarters is a source-owned local teller without invented NPC master and retains its quoted speech. Shinju is the visible mounted rider, not riderless Est; earlier storyboard inference corrected by whole source inspection.",
                  "office": "Original blue commander107,235 left, moves to157,235 right and167,235 south, then north toward wall display for boasting. Soldier enters from south to167,382. Commander turns south at contradiction, north at Headquarters, steps north18 to167,217 then south as he demands the report. Clear original template errors12-23 retained in scene-7910701-actor-source.json.",
                  "battlefield": "Three upper standing guards and three lower aimed rifle guards. Original unarmed400 and officer410 sheets lack the observed left-aiming weapon action; after completed allowed Data dump check the source-specific whole eight-frame guard design was generated once. No archive/master IDs changed. Original400 backs reused for the upper guards' final northward escape; source4661 center pose7 at149,31 matches RGB12.78.",
                  "charges": "Mounted Shinju and Est cross left-to-right at first lower rifle guard, right-to-left at the second, then left-to-right at the third. Corresponding rifle bodies become complete source-specific fallen poses in that order. Initial source whole-figure feet anchors110,261;184,224;293,261;137,335;174,406;248,369. Fallen centers163,300;110,407;277,391. Mounted path source7910701-mounted-path-source.jpg records the three passes and final staggered escape.",
                  "effects": "Brief circular white/lemon-yellow hit flash observed4648.5, all four growth/fade frames generated together once and played once per charge. No unobserved muzzle flash, debris or combat values. Fallen original generated complete day soldier poses reused directly, no new death animation.",
                  "music": "Silent PCM confirms preserved400321 la321_dungeon_machine1.acb in office:4583.744/4614.062 scores0.996/0.996 offsets31.356/61.674.400320 la320_dungeon_fortress1.acb begins under black transfer:4644.381 score0.908 offset1.267. No bank bytes changed. scene-7910701-audio-source.json.",
                  "camera": "Office and battlefield are separate complete source locations at492,37 and1800,37. Native camera812,605 transfers to2120,605 under an opaque black hold with source actor changes, then source-proven fade-in. Shared map room17 preserves all other rooms. Blank height follows640x1385 authored baseline, actual-device framing pending.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910701-dialogue-source.jpg", "Temporary/story-scene-planning/7910701-action-source.jpg", "Temporary/story-scene-planning/7910701-mounted-path-source.jpg"],
                  "termination": "Standard native op8 dialogue, final black fade and normal op24/op67/op4/op92 completion. Following original battle unchanged."}
    commit_scene(scene, script, room=17, dimensions=[44, 24], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Attack of the Coeurl Rider authored with17 exact pages, office communication/report, complete black location transfer, three mounted Shinju/Est charges, rifle guards and hit/fall states, original final escape and confirmed music.")


def native_getting_business(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910707")
    textures = []
    for filename, suffix, report in [("7910707-garrison-gate-background.png", "gate", "gate"), ("7910707-memory-sand-background.png", "memory_sand", "memory")]:
        path = ROOT/"data/events/art"/filename
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": f"scene_7910707_{suffix}.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "provenance": f"approved_offline_adaptation2026-12-16. One deliberate Codex CLI native image_gen.imagegen call for this complete source-specific632x692 location after completed Data dump check. Entire canvas normalization, no scenery cuts. Actual tool/native source/prompt/defects build/release/beta/r55/scene-7910707-{report}-generation.json. Generated reconstruction, not original archive pixels."})
    fallen = next(s for s in value["scenes"] if s["mission_id"] == "7910603")["animation_assets"]["fallen_soldier"]
    scene["animation_assets"] = {"fallen_soldier": fallen}
    def xy(x, y, memory=False):
        return [round((1800 if memory else 492)+x*632/410), round(37+(y-24)*632/410)]
    native_actors = [{"event_id": 200001, "npc_id": 100014600, "xy": xy(167, 308)},
                     {"event_id": 200002, "npc_id": 200100400, "xy": xy(167, 90)},
                     {"event_id": 200003, "npc_id": 100014500, "xy": xy(131, 254, True)},
                     {"event_id": 200004, "npc_id": 100014600, "xy": xy(204, 253, True)},
                     {"event_id": 200005, "npc_id": 100014400, "xy": xy(167, -100, True)}]
    def graphic(eid, name, position, size, visible=False, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, 3, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    ellipsis = next(a["image"] for a in next(s for s in value["scenes"] if s["mission_id"] == "7910301")["native"]["actors"] if a.get("image", {}).get("name") == "scene_7910301_ellipsis.png")
    graphic(200006, "scene_7910707_ryuka_ellipsis.png", xy(145, 225, True), [62, 45],
            source=ellipsis["source"], sha256=ellipsis["sha256"], provenance=ellipsis["provenance"]+" Direct reuse of the whole original white three-dot balloon for Ryuka's observed pre-bargain silence.")
    graphic(200007, "scene_7910707_launched_soldier.png", xy(178, 270), [72, 113],
            source="data/events/art/7910707-launched-soldier.png", sha256="81167463cd7fd30e943389c75fd654c3c326af8efb1ebd7bd4cfffcea18772f2",
            provenance="Original recording1x7O4LM1lUY:5310.375, complete front-facing soldier and owned shadow recovered against vacated5331.25 ground by whole2D temporal ownership. This static complete original graphic retains the observed south-facing pose while he is launched north; no new motion or NPC master invented. Source report build/release/beta/r55/scene-7910707-launched-source.json. Earlier back-facing and motion-blurred samples rejected before integration.")
    for eid, pose, (x, y) in [(200008, 0, (148, 175)), (200009, 1, (297, 210)), (200010, 0, (329, 320)), (200011, 0, (110, 463))]:
        position = xy(x, y)
        graphic(eid, f"scene_7910707_fallen_{eid}.png", [position[0]-58, position[1]-30], [116, 60], True,
                generated_frame={"animation": "fallen_soldier", "index": pose}, sha256=fallen["native_frame_sha256"][pose])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400315"]["catalog_row"]["pJ56sAEo"])
    script.visible(200002, False)
    script.visible(200005, False)
    script.face(200001, 1)
    script.say(0)
    script.say(1)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.visible(200001, False)
    script.camera(2120, 605)
    script.music(value["resource_evidence"]["400318"]["catalog_row"]["pJ56sAEo"])
    script.face(200003, 3, wait=False)
    script.face(200004, 2)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.visible(200006, True)
    script.pause(60)
    script.visible(200006, False)
    for page in range(2, 14):
        if page == 7:
            script.visible(200005, True)
            script.move(200005, *xy(167, 180, True), 3)
            script.face(200005, 0, wait=False)
            script.face(200003, 1, wait=False)
            script.face(200004, 1)
        elif page == 10:
            script.face(200003, 3, wait=False)
            script.face(200004, 2)
        script.say(page)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    for eid in [200003, 200004, 200005]:
        script.visible(eid, False)
    script.visible(200001, True)
    script.camera(812, 605)
    script.music(value["resource_evidence"]["400315"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.say(14)
    script.add(87)
    script.visible(200002, True)
    script.move(200002, *xy(167, 162), 2)
    script.face(200002, 0)
    script.say(15)
    script.say(16)
    script.move(200002, *xy(167, 272), 3)
    script.face(200002, 0)
    script.music(value["resource_evidence"]["400309"]["catalog_row"]["pJ56sAEo"])
    script.say(17)
    script.say(18)
    script.say(19)
    script.move(200001, *xy(167, 290), 6)
    script.face(200001, 1)
    script.visible(200002, False)
    script.visible(200007, True)
    script.move(200007, *xy(178, -100), 12, wait=False)
    script.say(20)
    script.visible(200007, False)
    script.say(21)
    pages = [("Pecciotta", "Shinju's having a blast, isn't she?", 5223.625),
             ("Pecciotta", "Just this once...I will suffer this indignity. Just this once.", 5226.875),
             ("Pecciotta", "...And those are our terms. Any questions?", 5250.75),
             ("Ryuka", "So we work together to rescue that coeurl rider?", 5253.25),
             ("Ryuka", "Wait a minute. What kind of deal is this?", 5255.875),
             ("Ryuka", "What's in it for either of us? I'll be going against my employer...", 5259.5),
             ("Ryuka", "And from what you just told me, you guys don't want Aldore to know that you even exist. Am I wrong?", 5264.25),
             ("Shinju", "I've thought it through, very, very carefully.", 5267.75),
             ("Shinju", "At first, I was set on killing anyone who got in the way of the Madam's ambitions, but then that means I can't be the next Madam...", 5274.125),
             ("Shinju", "But I can't turn a blind eye on the coeurl rider just because it doesn't benefit me. That's not what the Madam would do at all.", 5278.875),
             ("Ryuka", "...The who?", 5280.5),
             ("Pecciotta", "Don't mind her. What Shinju is saying is that we're doing it for our beliefs, even if we get nothing out of it.", 5286.375),
             ("Ryuka", "Beliefs, huh...?", 5288.5),
             ("Pecciotta", "So, what about you? I figured you might want to help that girl...but maybe I was wrong,", 5293.125),
             ("Pecciotta", "*Sigh* I've become too lax since meeting the Madam.", 5302.625),
             ("Aldore Soldier", "Hey! Y-you're...!", 5310.375),
             ("Pecciotta", "Oh, looks like I've been spotted.", 5312.375),
             ("Dog-loving Aldore Soldier", "Oh my god! What a cute little puppy!!", 5317.5),
             ("Dog-loving Aldore Soldier", "Hey there, little fella! It's really dangerous here right now, so you should leave before you get hurt!", 5321),
             ("Dog-loving Aldore Soldier", "Hmm, it doesn't understand. C'mere boy!", 5325.75),
             ("Dog-loving Aldore Soldier", "Gaaaah!!", 5327.875),
             ("Pecciotta", "...Now then, time for me to go shake things up too.", 5331.25)]
    named = {"Pecciotta": "100014600", "Ryuka": "100014500", "Shinju": "100014400"}
    dialogue = [{"display_name": name, "actor_npc_id": named.get(name, "200100400"), "native_teller": name == "Dog-loving Aldore Soldier", "text": text, "source_seconds": seconds}
                for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Pecciotta", "100014600"), ("Ryuka", "100014500"), ("Shinju", "100014400"), ("Aldore Soldier", "200100400")]]
    objects = [{"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 692], "translation": [origin, 37], "scale_percent": 100, "layer": 1}]}
               for texture, name, origin in zip(textures, ["complete closed garrison gate and sand approach", "complete white-edged recalled sand ridge"], [492, 1800])]
    provenance = {"source": "1x7O4LM1lUY:5216.125-5333.75", "dialogue": "Twenty-two complete original pages. Partial page3 resolved at5253.25: So we work together to rescue that coeurl rider? Original final comma in Pecciotta's wrong, preserved. Dog-loving Aldore Soldier uses native local descriptive teller, named masters unchanged.",
                  "memory": "Starts at present gate with Pecciotta167,308 north, enters bright white hold after his indignity line, switches to complete sand memory. Ryuka131,254 east and Pecciotta204,253 west, source RGB16.03/15.21. Whole original three-dot balloon precedes terms. Shinju enters from north to167,180 south for her explanation, source RGB14.96, both listeners turn north then return east/west as Pecciotta explains. White hold returns to original gate before his sigh.",
                  "guard": "Original400 enters from gate at167,90 to167,162 south for Hey! Y-you're...!, then approaches167,272 south as he mistakes normal Pecciotta for a puppy. Pecciotta remains original600 throughout, no dog transformation or invented dog master. After C'mere boy! he moves north18 to167,290; guard is launched north offscreen in his south-facing pose while Gaaaah!! displays. Whole source-owned static front graphic preserves that observed facing, no unobserved attack burst or added fallen body.",
                  "fallen": "Four complete static bodies in source gate placement, direct whole day-pose reuse from7910603. Closed gate artwork stays closed as recorded; no invented door animation or state mechanics.",
                  "music": "Silent source PCM:400315 initially5219/5225 scores0.971/0.846 progressing2.64/8.64;400318 memory5243/5260/5280 scores0.937/0.974/0.980 progressing12.77/29.77/49.77; restarted315 on white return5300 score0.935 at1.49. It fades before guard's Hey!,5305-5310 are only low-RMS source sound (no bank match).309 starts for puppy remark:5316/5321/5329 scores0.945/0.990/0.988 at0.12/5.12/13.12. Reports scene-7910707-audio-cues-source.json and scene-7910707-audio-transitions-source.json. Existing banks unchanged.",
                  "camera": "Two separate complete locations at492,37 and1800,37. Native812,605 ->2120,605 ->812,605 transfers only during source white holds. Generated memory backdrop owns the observed all-edge white vignette; actors remain in its clear center. Blank native height24 follows documented640x1385 authored portrait baseline; actual-device framing pending.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910707-dialogue-source.jpg", "Temporary/story-scene-planning/7910707-action-source.jpg", "Temporary/story-scene-planning/7910707-partial-and-attack-source.jpg", "build/release/beta/r55/scene-7910707-actor-source.json"],
                  "termination": "Standard native dialogue and normal final fade/op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=18, dimensions=[44, 24], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Getting to Business authored with22 exact pages, present gate and white-edged bargain memory, all original entrances/turns, descriptive puppy teller, complete northward guard launch and four confirmed cue states.")


def native_girl_mercenary(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910801")
    office = dict(next(s for s in value["scenes"] if s["mission_id"] == "7910701")["authored_textures"][0])
    office["provenance"] += " Direct whole reuse for this same office/display camera, recording5490.625-5527.5."
    path = ROOT/"data/events/art/7910801-escape-corridor-background.png"
    corridor = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910801_escape_corridor.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "provenance": "approved_offline_adaptation2026-12-16. Complete source-specific632x692 white industrial junction with original surrounding black void generated in one Codex CLI native image_gen.imagegen call after the completed Data dump lookup. Whole-canvas normalization, no tile/screen partitions. Actual tool/source/prompt/defects report build/release/beta/r55/scene-7910801-corridor-generation.json. Not original archive pixels."}
    path = ROOT/"data/events/art/7910801-fainted-commander.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    fainted = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "alpha_threshold": 32, "frame_count": 1, "frame_component_groups": [[1]], "components": {"1": stats[1].tolist()},
               "frame_size": [144, 80], "content_size": [128, 44], "alignment": "center", "normalization": "uniform", "frame_ticks": 30,
               "ownership": "One complete two-dimensional collapsed blue commander, all cap/head/arms/boots and attached shadow owned together with safe padding. No row/column/grid/gap partition.",
               "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:5523.25",
                              "generation": "One native image_gen.imagegen call through Codex CLI for the single observed static collapsed pose, original200100500 sheet supplied for identity.",
                              "generation_report": "build/release/beta/r55/scene-7910801-fainted-generation.json", "limitations": "Generated source adaptation. Minor edge softness and detail differences remain, no invented death/injury or fall animation."}}
    fainted["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in r.generated_animation_frames(fainted)]
    scene["animation_assets"] = {"fainted_commander": fainted}
    def xy(x, y, corridor=False):
        return [round((1800 if corridor else 492)+x*632/410), round(37+(y-24)*632/410)]
    position = xy(216, 300)
    native_actors = [{"event_id": 200001, "npc_id": 200100500, "xy": xy(167, 235)},
                     {"event_id": 200002, "npc_id": 200100400, "xy": xy(167, 473)},
                     {"event_id": 200003, "event_kind": 0, "xy": [position[0]-72, position[1]-40],
                      "image": {"atlas_id": 30003, "name": "scene_7910801_commander_fainted.png", "generated_frame": {"animation": "fainted_commander", "index": 0},
                                "sha256": fainted["native_frame_sha256"][0], "event_fields": [144, 80, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}},
                     {"event_id": 200004, "npc_id": 100014500, "xy": xy(198, 112, True)},
                     {"event_id": 200005, "npc_id": 100014300, "xy": xy(167, 52, True)}]
    for eid, x, y in [(200006, -190, 272), (200007, -249, 309), (200008, -324, 345)]:
        native_actors.append({"event_id": eid, "npc_id": 200100400, "xy": xy(x, y, True)})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400321"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 0)
    script.move(200002, *xy(167, 382), 3)
    script.face(200002, 1)
    script.say(0)
    script.say(1)
    script.face(200001, 1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.move(200001, *xy(167, 253), 1)
    script.face(200001, 1)
    script.say(5)
    script.say(6)
    script.say(7)
    script.visible(200001, False)
    script.visible(200003, True)
    script.say(8)
    script.move(200002, *xy(167, 570), 3)
    script.visible(200002, False)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200003, False)
    script.camera(2120, 605)
    script.face(200004, 0, wait=False)
    script.face(200005, 0)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    for eid, y in [(200006, 272), (200007, 309), (200008, 345)]:
        script.move(eid, *xy(490, y, True), 6, wait=False)
    script.pause(100)
    script.move(200004, *xy(198, 135, True), 1)
    script.face(200004, 0)
    script.say(9)
    for eid in [200006, 200007, 200008]:
        script.visible(eid, False)
    script.move(200004, *xy(198, 143, True), 1)
    script.face(200004, 0)
    script.say(10)
    script.say(11)
    script.face(200004, 1)
    script.say(12)
    script.move(200004, *xy(198, 326, True), 4, wait=False)
    script.pause(30)
    script.move(200005, *xy(167, 326, True), 4, wait=False)
    script.pause(50)
    script.move(200004, *xy(-100, 326, True), 4, wait=False)
    script.pause(35)
    script.move(200005, *xy(-100, 326, True), 4)
    script.visible(200004, False)
    script.visible(200005, False)
    pages = [("Aldore Soldier", "Another report, sir! The holding cell is empty! The coeurl rider is gone!", 5490.625),
             ("Division Commander", "H-how can that be!? It's absolutely impossible to break out from the inside!", 5494.25),
             ("Headquarters", '"...We have a clear understanding of the situation now. Your report is clearly falsified."', 5498.5),
             ("Division Commander", "What!? Why would I do such a thing!?", 5501),
             ("Headquarters", '"Not only is the coeurl rider very much at large, but your bungled attempt has incited her to attack this facility."', 5505.5),
             ("Division Commander", "Th-th-th-that's not true!", 5507.875),
             ("Headquarters", '"Yes it is. Your unnecessary actions are the cause of all this! Get things under control, immediately!"', 5514.375),
             ("Headquarters", '"Mark my words: if you do not take care of this, you will be discharged!!!"', 5518.375),
             ("Division Commander", "D- discharged...", 5523.25),
             ("Ryuka", "There they go...", 5539),
             ("Ryuka", "(Those two weirdos and the coeurl are distracting the soldiers.)", 5543.875),
             ("Ryuka", "(And my job is to help the girl escape.)", 5545.625),
             ("Ryuka", "Your name's Nalu, right? The exit's this way. Hurry.", 5548.25)]
    dialogue = []
    for name, text, seconds in pages:
        line = {"display_name": name, "text": text, "source_seconds": seconds}
        if name != "Headquarters":
            line["actor_npc_id"] = "100014500" if name == "Ryuka" else "200100400" if name == "Aldore Soldier" else "200100500"
        if name in ("Headquarters", "Division Commander"):
            line["native_teller"] = True
        dialogue.append(line)
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Guard", "200100500"), ("Aldore Soldier", "200100400"), ("Ryuka", "100014500"), ("Nalu", "100014300")]]
    objects = [{"name": name, "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 692], "translation": [origin, 37], "scale_percent": 100, "layer": 1}]}
               for texture, name, origin in [(office, "same complete active-screen office", 492), (corridor, "complete white junction with surrounding black void", 1800)]]
    provenance = {"source": "1x7O4LM1lUY:5484.75-5558", "dialogue": "Thirteen exact English pages, quoted Headquarters speech preserved as source local teller without fabricated actor ID. Commander native local teller, named Ryuka original500, Nalu original300 dismounted and silent. Original parenthetical thoughts and spaced D- discharged... retained.",
                  "office": "Same whole7910701 high office/display reused directly. Original blue commander167,235 south, original400 report enters167,382 north (source RGB15.49/13.57). Commander turns north toward screen, steps south18 to167,253, faints horizontally after discharge warning (static complete generated pose, cap left/boots right). Reporting soldier leaves south after D- discharged. No invented injury/death or new fall animation.",
                  "corridor": "Three original400 soldiers cross left-to-right in staggered diagonal lanes272/309/345; source5535 clear poses12/14/15 at182,272;48,345;123,309 with RGB15.68/17.38/22.66. Ryuka198,112 south waits for their departure, steps to198,135 for There they go,198,143 for thoughts, turns north to Nalu167,52 south for Hurry. Source template errors13.39-18.85 retained in scene-7910801-actor-source.json. Ryuka leads south to198,326 then west offscreen, Nalu follows south to167,326 then west. Fixed source camera throughout junction, no invented path or route choice.",
                  "music": "Existing400321 continues across black location transfer without restart. Silent PCM5494.988/5518.875/5542.762 scores0.995 each, bank26.89/50.77/10.66; final wraps the native bank's existing loop, not a new cue. Evidence scene-7910801-audio-source.json, bank bytes preserved.",
                  "camera": "Separate complete office and corridor art at492,37 and1800,37.812,605 ->2120,605 under opaque original black hold, actor changes then proven fade-in. Blank24-row room follows documented640x1385 authored portrait baseline, actual-device framing pending.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910801-dialogue-source.jpg", "Temporary/story-scene-planning/7910801-action-source.jpg", "build/release/beta/r55/scene-7910801-actor-source.json"],
                  "termination": "Native op8 dialogue, original escape completes then final fade and normal op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=19, dimensions=[44, 24], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[office, corridor], dialogue=dialogue, provenance=provenance,
                 status="Native The Girl and the Mercenary authored with13 exact pages, original command report and fainted commander, three crossing soldiers and dismounted Nalu/Ryuka corridor escape, continuous confirmed music.")


def native_nalu_est_weapon(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910806")
    path = ROOT/"data/events/art/7910806-connected-garrison-corridor.png"
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910806_connected_garrison.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-16. One whole632x1258 garrison corridor/bay artwork generated in one Codex CLI native image_gen.imagegen call from registered actual source views after completed Data dump negative evidence. No actor baked in, no divided map panels. Source/prompt/tool/defects build/release/beta/r55/scene-7910806-corridor-generation.json. Generated adaptation, not archive-original pixels."}
    path = ROOT/"data/events/art/7910806-twin-cannon-weapon.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    weapon = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "alpha_threshold": 32, "frame_count": 1, "frame_component_groups": [[1]], "components": {"1": stats[1].tolist()},
              "frame_size": [160, 160], "content_size": [144, 144], "normalization": "uniform", "alignment": "center", "frame_ticks": 30,
              "ownership": "Complete source-specific twin-cannon mechanical actor, all top tubes, armored housings, side hardware, central foot and attached shadow owned as one2D silhouette. No row/column/grid/gap partitions.",
              "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:6065.5",
                             "generation": "One complete static mechanical actor generated in one Codex CLI native image_gen.imagegen call from actual source. No unobserved firing/idle animation or fabricated mechanical NPC master.",
                             "generation_report": "build/release/beta/r55/scene-7910806-weapon-generation.json", "limitations": "Generated reconstruction, minor silhouette/panel differences and stray raw edge alpha documented. Whole2D ownership excludes distant noise. Actual Division Commander retains known master/local teller."}}
    weapon["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in r.generated_animation_frames(weapon)]
    scene["animation_assets"] = {"twin_cannon_weapon": weapon}
    def xy(x, y, offset=0):
        return [round(492+x*632/410), round(37+(y-24+offset)*632/410)]
    native_actors = [{"event_id": 200001, "npc_id": 100014300, "xy": xy(149, 228, 367)},
                     {"event_id": 200002, "npc_id": 100014500, "xy": xy(186, 264, 367)},
                     {"event_id": 200003, "npc_id": 100014310, "xy": xy(148, 153, 294)},
                     {"event_id": 200004, "npc_id": 100014400, "xy": xy(217, 44, 294)},
                     {"event_id": 200005, "npc_id": 100014600, "xy": xy(131, -100, 294)},
                     {"event_id": 200006, "npc_id": 100014320, "xy": xy(148, 153, 294)}]
    position = xy(200, 195)
    native_actors.append({"event_id": 200007, "event_kind": 0, "xy": [position[0]-80, position[1]-80],
        "image": {"atlas_id": 30007, "name": "scene_7910806_twin_cannon_weapon.png", "generated_frame": {"animation": "twin_cannon_weapon", "index": 0},
                  "sha256": weapon["native_frame_sha256"][0], "event_fields": [160, 160, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030100", "page_flags_hex": "00000000"}})
    position = xy(183, 210, 367)
    native_actors.append({"event_id": 200008, "event_kind": 0, "xy": [position[0]-24, position[1]-25],
        "image": {"atlas_id": 30008, "name": "scene_7910806_nalu_exclamation.png", "source": "data/events/art/7910608-commander-exclamation-original.png",
                  "sha256": "69511f86ea72db2925aee4256ed05b970c2e0778036dc16fd78eefc7e798d35e",
                  "provenance": "Original complete red exclamation/white balloon from1x7O4LM1lUY:4395.56 reused whole for the same observed Nalu alert at6011. Whole2D outer contour ownership, no glyph separation or artwork partitions.",
                  "event_fields": [49, 51, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030100", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 1171])
    script.music(value["resource_evidence"]["400317"]["catalog_row"]["pJ56sAEo"])
    for eid in [200003, 200004, 200005, 200006]:
        script.visible(eid, False)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0)
    script.pause(30)
    script.visible(200008, False)
    script.say(0)
    script.move(200001, *xy(149, 250), 8, wait=False)
    script.say(1)
    script.pause(40)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.move(200001, *xy(167, 380, 294), 0)
    script.move(200002, *xy(186, 400, 294), 0)
    script.visible(200003, True)
    script.visible(200004, True)
    script.camera(812, 1058)
    script.music(value["resource_evidence"]["400305"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *xy(167, 264, 294), 4, wait=False)
    script.move(200002, *xy(186, 319, 294), 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.say(2)
    script.move(200004, *xy(217, 154, 294), 3, wait=False)
    for page in range(3, 9):
        script.say(page)
    script.visible(200005, True)
    script.move(200005, *xy(131, 154, 294), 3)
    script.face(200005, 0)
    script.say(9)
    script.face(200004, 2, wait=False)
    script.face(200005, 3)
    script.say(10)
    script.say(11)
    script.add(87)
    script.say(12)
    for eid in [200003, 200004, 200005]:
        script.face(eid, 1, wait=False)
    script.music(value["resource_evidence"]["400107"]["catalog_row"]["pJ56sAEo"])
    script.camera(812, 605, 2)
    script.say(13)
    script.say(14)
    script.camera(812, 1057, 2)
    script.say(15)
    script.move(200001, *xy(167, 539), 1, wait=False)
    script.move(200002, *xy(186, 594), 1)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.say(16)
    script.say(17)
    script.move(200001, *xy(167, 447), 4)
    script.visible(200001, False)
    script.visible(200003, False)
    script.visible(200006, True)
    script.face(200006, 1)
    script.music(value["resource_evidence"]["400328"]["catalog_row"]["pJ56sAEo"])
    script.say(18)
    script.move(200006, *xy(148, 251), 3, wait=False)
    script.camera(812, 756, 3)
    pages = [("Nalu", "I can smell Est!", 6014.25), ("Ryuka", "H-hey!", 6016.625), ("Nalu", "Est!", 6024.625),
             ("Est", "Meow... Meow!", 6028.375), ("Nalu", "Mew... Mew!", 6030.25),
             ("Ryuka", "Mew...? What does that mean?", 6033.375),
             ("Shinju", "I've been wondering that too, but I guess it's their own secret code.", 6036.375),
             ("Ryuka", "Code?", 6038.125), ("Shinju", 'Yeah, you know, to convey things like... "I\'m here!" or "I got your back!"', 6041.625),
             ("Pecciotta", "Well, it looks like our plan worked.", 6045.125),
             ("Shinju", "Pecciotta, where did you go? I was gonna let you ride the coeurl for a bit, but I couldn't find you.", 6049.625),
             ("Pecciotta", "Sadly, I'm too old to get excited about such childish horseplay.", 6052.625),
             ("Division Commander", "Coeurl rider! Show yourself!!", 6056.125),
             ("Division Commander", "I was one of headquarters' finest soldiers! And I shall defeat you, personally!!", 6065.5),
             ("Division Commander", "Feel my wrath!!!", 6070.75),
             ("Shinju", "What's his problem? Is he just stupid?", 6077.875),
             ("Ryuka", "He is, but... either way, we have to get past him to get out of here.", 6083.5),
             ("Nalu", "It's okay. We will take the lead.", 6086.125),
             ("Nalu", "We'll never lose another battle. Est and I will win, together!", 6089.625)]
    ids = {"Nalu": "100014300", "Est": "100014310", "Ryuka": "100014500", "Shinju": "100014400", "Pecciotta": "100014600", "Division Commander": "200100500"}
    dialogue = [{"display_name": name, "actor_npc_id": ids[name], "native_teller": name == "Division Commander", "text": text, "source_seconds": seconds}
                for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Nalu", "100014300"), ("Est", "100014310"), ("Nalu & Est", "100014320"), ("Ryuka", "100014500"), ("Shinju", "100014400"), ("Pecciotta", "100014600"), ("Guard", "200100500")]]
    objects = [{"name": "complete registered garrison corridor and weapon bay", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 632, 1258], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:6007.375-6095.625", "dialogue": "Nineteen exact original English pages. Named masters retained. Division Commander speaks through exact descriptive native teller bound to his known200100500 identity, no invented weapon master or unrelated battle graphic.",
                  "opening_cut": "Nalu149,228 and Ryuka186,264 north in opening view, original template RGB10.83/12.20. Complete original red! balloon precedes smell line. Nalu runs north offscreen (source6015.5 y193,6016 y83), H-hey! then a real black cut at6020. Under black actors relocate to the reunion approach. The two opening/reunion backdrops have a73px repeated-corridor visual registration, not proof of continuous physical travel; no unobserved walking connection is asserted. Source6022 Nalu167,331 then6023 y264 confirms her new northward approach after cut.",
                  "reunion": "Original dismounted Nalu167,264 north, Est148,153 south using116px native sheet, Shinju217,154 south and Ryuka186,319 north in source reunion view. Clear original source errors12.29-16.38. Shinju steps down from the upper corridor while Nalu greets Est. Pecciotta enters north to131,154, then faces east toward west-facing Shinju for their exchange. All turn north on the commander's challenge. All originals use direct canonical NPC art.",
                  "camera": "Registered reunion-to-weapon continuous upward pan294source pixels from18+75+72+75+54 adjacent fits, return293 (one-pixel projection rounding), then final upward advance195. Scenery RGB0.0018-4.23 over shared2D pixels with actor corridor excluded. Initial73 registration's-257 repeated330px tile alias explicitly rejected using complete branch topology/larger40874-pixel overlap. Source union410x816 ->632x1258. Native opening812,1171, reunion812,1058, weapon812,605, return812,1057, advance812,756. Detailed alternatives and accepted offsets scene-7910806-camera-source.json. Actual-device framing pending; blank33-row canvas follows max1171+692.5 at documented1385 baseline.",
                  "weapon": weapon["provenance"], "mount": "After return Nalu and Ryuka step north18source pixels; original Est turns north. Nalu approaches Est, dismounted figures hide and exact original combined100014320 appears north at148,153 source, template RGB14.23. No generated mounting animation. After final vow the mounted pair advances north196source pixels while camera follows195, leaving Pecciotta/Shinju at junction and Ryuka behind. No new combat values or mechanics.",
                  "music": "Silent PCM confirms317 opening6009/6013 scores0.989/0.996 at1.41/5.41;305 reunion6025/6036/6049 scores0.985/0.977/0.968 progressing3.38/14.38/27.38; fade after Pecciotta's final reply.107 weapon reveal6065/6078.137 scores0.810/0.969 at6.78/19.92, then328 final mounted vow6092 score0.962 at3.98. Mixed transition queries explicitly not accepted. Source reports scene-7910806-audio-source.json and scene-7910806-audio-cues-source.json. All existing working bank bytes preserved.",
                  "evidence": ["Temporary/story-scene-planning/scene-7910806-dialogue-source.jpg", "Temporary/story-scene-planning/7910806-action-source.jpg", "Temporary/story-scene-planning/7910806-registered-world-guide.png", "build/release/beta/r55/scene-7910806-actor-source.json"],
                  "termination": "Native op8 dialogue, northward challenge approach, final fade and normal op24/op67/op4/op92 completion; existing following battle unchanged."}
    commit_scene(scene, script, room=20, dimensions=[20, 33], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance, camera_target=[812, 1171],
                 status="Native Nalu, Est, and the Giant Weapon authored with19 exact pages, original reunion cast and black approach cut, full connected reveal/return, complete blue weapon, original mounted northward advance and confirmed four music cues.")


def native_where_belong(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7910808")
    path = ROOT/"data/events/art/7910808-connected-farewell-ridge.png"
    texture = {"path": path.relative_to(ROOT).as_posix(), "name": "scene_7910808_connected_farewell_ridge.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "provenance": "approved_offline_adaptation2026-12-16. One complete connected1199x2482 ridge/trail artwork generated in one Codex CLI native image_gen.imagegen call from the778x1610 source registered whole world guide after completed Data dump negative evidence. Whole-canvas projection, unobserved upper/lower-left footprint stays black, no separate scenery tiles or panels. Actual native source/tool/prompt/terrain differences in build/release/beta/r55/scene-7910808-ridge-generation.json. Generated adaptation, not archive-original or exact landmark pixels."}
    def owned(filename, groups, size, report, **extra):
        path = ROOT/"data/events/art"/filename
        rgba = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "alpha_threshold": 32, "frame_count": len(groups), "frame_component_groups": groups,
                 "components": {str(i): stats[i].tolist() for group in groups for i in group}, "frame_size": size,
                 "normalization": "uniform", "frame_ticks": 12, **extra,
                 "ownership": "Complete reviewed2D character silhouettes and all associated nearby detached detail. No row/column/grid/gap partition; distant raw alpha haze unowned.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "1x7O4LM1lUY:6452.625-6474",
                                "generation_report": "build/release/beta/r55/"+report,
                                "limitations": "Generated source adaptation, minor pose/identity/shading differences retained in generation report; not original archive pixels."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        return asset, frames
    shinju, shinju_frames = owned("7910808-shinju-cry-pet-animation.png", [[1], [4], [2], [3], [5], [6], [8], [7]], [140, 132], "scene-7910808-shinju-generation.json",
                                  source_pivots=[[235, 434], [590, 433], [940, 433], [1298, 433], [227, 927], [583, 927], [935, 927], [1290, 927]], target_pivot=[68, 108])
    shinju["provenance"]["generation"] = "Two complete whole-animation calls total, never individual frames. Initial entire8pose candidate rejected because crying stayed too upright. Final entire eight-frame crying/surprise/petting action regenerated together in ONE native image_gen.imagegen call through Codex CLI, original identity and actual source closeups supplied. Both native sources/prompts/history retained in report."
    shinju["provenance"]["limitations"] += " Final sobs are deeper than the75-percent prompt target, actual55-61-percent upright silhouette height. Fixed floor pivots preserve that drawn bend rather than resizing individual poses; head/costume remain same scale."
    shinju["native_cry_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(shinju, shinju_frames[:4])).hexdigest()
    shinju["native_pet_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(shinju, shinju_frames[5:8])).hexdigest()
    pecciotta, _ = owned("7910808-pecciotta-bowed-pose.png", [[1]], [140, 132], "scene-7910808-pecciotta-generation.json", content_size=[62, 72], bottom_padding=24)
    pecciotta["provenance"]["generation"] = "One source-specific complete static bowed consoling pose generated in one Codex CLI native image_gen.imagegen call, original600 identity sheet supplied. No invented dog form or new animation."
    scene["animation_assets"] = {"shinju_cry_pet": shinju, "pecciotta_bowed": pecciotta}
    def xy(x, y, view="main"):
        offset_x, offset_y = {"main": (368, 592), "west": (0, 592), "tail": (368, 1161), "final": (368, 555), "world": (0, 0)}[view]
        return [round(492+(x+offset_x)*632/410), round(37+(y-24+offset_y)*632/410)]
    def anchored(x, y, pivot, view="tail"):
        position = xy(x, y, view)
        return [position[0]-pivot[0], position[1]-pivot[1]]
    native_actors = [{"event_id": 200001, "npc_id": 100014500, "xy": xy(94, 272)},
                     {"event_id": 200002, "npc_id": 100014300, "xy": xy(167, 235)},
                     {"event_id": 200003, "npc_id": 100014600, "xy": xy(149, 345)},
                     {"event_id": 200004, "npc_id": 100014400, "xy": xy(204, 327)},
                     {"event_id": 200005, "npc_id": 100014310, "xy": xy(185, 161)},
                     {"event_id": 200006, "npc_id": 100014320, "xy": xy(185, 234, "final")}]
    def graphic(eid, name, position, size, layer=2, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, layer, 0, 0).hex(), "page_flags_hex": "00000000", **image}})
    graphic(200007, "scene_7910808_shinju_cry.png", anchored(238, 370, [68, 108]), [140, 132],
            generated_strip={"animation": "shinju_cry_pet", "frame_indices": [0, 1, 2, 3]}, sha256=shinju["native_cry_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040c00020000"
    graphic(200008, "scene_7910808_pecciotta_bowed.png", anchored(183, 406, [70, 108]), [140, 132],
            generated_frame={"animation": "pecciotta_bowed", "index": 0}, sha256=pecciotta["native_frame_sha256"][0])
    graphic(200009, "scene_7910808_shinju_surprise.png", anchored(238, 370, [68, 108]), [140, 132],
            generated_frame={"animation": "shinju_cry_pet", "index": 4}, sha256=shinju["native_frame_sha256"][4])
    graphic(200010, "scene_7910808_shinju_petting.png", anchored(238, 370, [68, 108]), [140, 132],
            generated_strip={"animation": "shinju_cry_pet", "frame_indices": [5, 6, 7]}, sha256=shinju["native_pet_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001030c00020000"
    graphic(200011, "scene_7910808_shinju_exclamation.png", anchored(238, 312, [24, 25]), [49, 51], layer=3,
            source="data/events/art/7910608-commander-exclamation-original.png", sha256="69511f86ea72db2925aee4256ed05b970c2e0778036dc16fd78eefc7e798d35e",
            provenance="Complete original white/red exclamation balloon from1x7O4LM1lUY:4395.56 reused whole for source Shinju's tail-offer surprise6466. No separate glyph or grid/row/column/gap partition.")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([1379, 1518])
    script.music(value["resource_evidence"]["400305"]["catalog_row"]["pJ56sAEo"])
    script.visible(200006, False)
    script.face(200001, 3, wait=False)
    for eid in [200002, 200003, 200004, 200005]:
        script.face(eid, 2, wait=False)
    for page in range(20):
        if page == 3:
            script.face(200001, 0)
        elif page == 6:
            script.face(200002, 0)
        elif page == 7:
            script.face(200001, 3, wait=False)
            script.face(200002, 2)
        elif page == 13:
            script.face(200001, 0)
        elif page == 15:
            script.face(200002, 0, wait=False)
            script.face(200003, 1, wait=False)
            script.face(200004, 1, wait=False)
            script.face(200005, 0)
        elif page == 18:
            script.face(200001, 3, wait=False)
            script.face(200002, 2)
            script.face(200005, 2)
        script.say(page)
    script.move(200001, *xy(167, 272, "west"), 2, wait=False)
    script.camera(812, 1518, 2)
    script.face(200001, 3)
    for page in range(20, 24):
        if page == 22:
            script.face(200001, 0)
        script.say(page)
    script.camera(1379, 1518, 2)
    script.visible(200001, False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 0)
    for page in range(24, 35):
        if page == 31:
            script.face(200003, 0)
            script.say(page)
            script.move(200003, *xy(149, 345, "tail"), 4, wait=False)
            continue
        if page == 32:
            script.face(200004, 0)
        elif page == 34:
            script.move(200005, *xy(185, 198), 1)
            script.face(200005, 0)
        script.say(page)
    script.move(200004, *xy(204, 304, "tail"), 4, wait=False)
    script.camera(1379, 2395, 6)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200007, True)
    script.visible(200008, True)
    for page in range(35, 40):
        if page == 39:
            script.visible(200008, False)
            script.visible(200003, True)
            script.move(200003, *xy(204, 345, "tail"), 2)
            script.face(200003, 0)
        script.say(page)
    script.visible(200007, False)
    script.visible(200009, True)
    script.visible(200011, True)
    script.pause(30)
    script.visible(200011, False)
    script.say(40)
    script.say(41)
    script.visible(200009, False)
    script.visible(200010, True)
    script.move(200010, *anchored(238, 392, [68, 108]), 1)
    script.pause(90)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200003, False)
    script.visible(200010, False)
    script.camera(1379, 1461)
    script.face(200002, 0, wait=False)
    script.face(200005, 0)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.say(42)
    script.face(200002, 3)
    script.say(43)
    script.say(44)
    script.face(200005, 2)
    script.say(45)
    script.move(200002, *xy(204, 272, "final"), 2)
    script.visible(200002, False)
    script.visible(200005, False)
    script.visible(200006, True)
    script.face(200006, 2)
    script.move(200006, *xy(130, 234, "final"), 4)
    script.face(200006, 1)
    script.move(200006, *xy(498, -200, "world"), 6, wait=False)
    script.camera(1379, 605, 3)
    script.visible(200006, False)
    ids = {"Ryuka": "100014500", "Nalu": "100014300", "Pecciotta": "100014600", "Shinju": "100014400", "Est": "100014310", "Nalu & Est": "100014320"}
    dialogue = [{"display_name": name, "actor_npc_id": ids[name], "text": text, "source_seconds": seconds} for name, text, seconds in where_belong_pages()]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in ids.items()]
    objects = [{"name": "complete registered farewell ridge and west/south/north trails", "texture": texture["sha256"], "provenance": texture["provenance"],
                "parts": [{"rectangle": [0, 0, 1199, 2482], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "1x7O4LM1lUY:6298.375-6502.25", "dialogue": "Forty-six exact original pages, each individually read. Partial What's a deal? completed at6324.375 before the panel clears6324.5. Source simultaneous Nalu & Est teller uses exact existing EnglishMST_NPC_NAME_100014320, not a fabricated name or master. All normal native op8 pages.",
                  "original_cast": "Original Ryu94,272 east; Nalu167,235 left; Pecciotta149,345 left; Shinju204,327 left; Est185,161 left using native116px sheet. Initial clear RGB10.15-14.19, Est turn confirmations6339/6355/6370/6401 RGB11.30-12.73. Exact recorded face changes during deal and invitation. Est turns front then steps south37 for joint farewell, returns to left before mounting. Independent/native combined320 states proven by actual source6493/6498 RGB12.70/13.49.",
                  "west_reflection": "After Nalu remembers their deal, Ryuka walks west295source pixels to the new viewport167,272. Camera pans west367.86source pixels from adjacent30.515+72.211+73.668+74.907+116.559 matches (inliers329-697), no vertical move. Ryuka faces east then south during four reflection pages; camera returns east367.90 to remaining four, then his offscreen actor hides without inventing an unseen route.",
                  "tail_conversation": "Pecciotta leaves south after So long, Shinju follows after joint Meow/Mew. Continuous camera south568.96source pixels from159.424+224.197+185.336 with284-446source inliers. Original16frame sheets plus bounded scale fit do not reproduce Shinju's deep crying and bent reaching, so whole eight-frame action generated. Pecciotta's lowered consoling state is a separate complete static source-specific pose. At tail offer originalPecciotta returns, walks east55to204,345 south (source6466 RGB13.08); whole red! surprise balloon appears over Shinju, followed by subtle complete-body reaching/petting loop. No invented dog form, heart/tear effects or new NPC masters.",
                  "return_and_home": "A real dark fade/cut returns from tail pair to Nalu/Est, not the rejected4-inlier zero-scale source fit6474->6476. Direct6313->6481 has444inliers and delta0.012,36.538, giving final main camera37source pixels north. Nalu remains same world167,827, Est world185,789 after earlier south step. Last invitation/permission exchange, left-facing original mount320 appears, moves west55to130 centerline, turns north and leaves through the observed northern rock trail. Camera follows the measured final555.20source-pixel northward path until the pair is offscreen, no new exploration mechanic.",
                  "camera": "Full registered source world778x1610 ->1199x2482. Camera main1379,1518; Ryuka812,1518; tail1379,2395; final main1379,1461; northern exit1379,605. Source SIFT ratio0.7/RANSAC1.5px chain and exact accepted coordinates in scene-7910808-camera-source.json. Native30x54 room fits max2395+692.5 and1379+320 at documented640x1385 authored baseline, reference640x1136 retained. Actual-device framing pending. Unobserved upper/lower-left areas stay black outside all recorded camera paths.",
                  "music": "Mission prefetch105 is not the actual recorded cue. Silent full canonical bank comparison confirms preserved400305 la305_dungeon_grass1.acb throughout6328.206/6397.812/6467.419, scores0.997/0.990/0.969 at progressing native loop offsets29.50/32.60/35.70. No restart at west/south pans or final cut; bank bytes unchanged. Evidence scene-7910808-audio-cues-source.json.",
                  "generated_pose_history": shinju["provenance"], "evidence": ["Temporary/story-scene-planning/7910808-dialogue-part0.jpg", "Temporary/story-scene-planning/7910808-dialogue-part1.jpg", "Temporary/story-scene-planning/7910808-dialogue-part2.jpg", "Temporary/story-scene-planning/7910808-page6-complete-source.jpg", "Temporary/story-scene-planning/7910808-action-source.jpg", "build/release/beta/r55/scene-7910808-actor-source.json"],
                  "termination": "Mounted homeward departure finishes, normal final fade and native op24/op67/op4/op92 completion. No guessed rewards or altered battle/content values."}
    commit_scene(scene, script, room=21, dimensions=[30, 54], objects=objects, native_actors=native_actors,
                 actors=actors, textures=[texture], dialogue=dialogue, provenance=provenance, camera_target=[1379, 1518],
                 status="Native Where We Belong authored with46 exact pages, full farewell/reflection/tail camera paths, original cast turns and exits, complete emotional action, final original mounted departure and confirmed continuous music.")


def where_belong_pages():
    """The forty-six individually read original farewell pages."""
    return [("Ryuka", "All right, we're in the clear. Nalu, I take it you know the way home from here?", 6307.375),
            ("Nalu", "Yes, I do.", 6308.875),
            ("Ryuka", "Then this is as far as I'll take you. I have a lot of cleaning up to do back at the garrison.", 6313),
            ("Ryuka", "In particular, I'll have to ensure that the incident report to headquarters makes no mention of certain people in black.", 6317.5),
            ("Ryuka", "That was part of the deal, after all.", 6318.875),
            ("Pecciotta", "Yes, so it was. We're counting on you.", 6322.625),
            ("Nalu", "...What's a deal?", 6324.375),
            ("Ryuka", "Ah, a deal is where...hm. I'll just make one with you, as an example.", 6329.625),
            ("Ryuka", "I'll do my best to convince the Aldore army to stay away from your territory.", 6332.5),
            ("Ryuka", "And in return, you won't drive me off your territory if I happen to pass by.", 6336.375),
            ("Ryuka", "If you're happy with that, then we have a deal.", 6339.125),
            ("Nalu", "...Okay. You won't be driven off. We have a deal.", 6342.375),
            ("Nalu", "But you all helped me escape. I still have to pay you back.", 6343.75),
            ("Ryuka", "Don't worry about it. That was part of my deal with these two.", 6349.875),
            ("Ryuka", "We wanted to help you. That's all there is to it.", 6352.375),
            ("Pecciotta", "Hey, don't smooth things over so quickly. We used to be her enemies, you know.", 6355.875),
            ("Shinju", "I wouldn't mind a token of appreciation, actually. Just saying.", 6360.125),
            ("Ryuka", "Please don't complicate things.", 6363.75),
            ("Ryuka", "Anyway, I have to get back to my job. With any luck, we'll cross paths again.", 6367.5),
            ("Nalu", "I won't forget you... or our deal.", 6370.125),
            ("Ryuka", "And for the report...smudging the details here and there shouldn't be too hard. The boss's credibility is shot after all.", 6377.875),
            ("Ryuka", "I might even get put in charge of this unit. Maybe I can start changing the Aldore army from the inside...", 6380.875),
            ("Ryuka", "But I doubt it'll make up for the time I turned my back on everything.", 6386.125),
            ("Ryuka", "In any case, change should start with the rations. That's truly an evil that should not exist in this world.", 6393.875),
            ("Pecciotta", "Hey, how'd you like to come with us?", 6401.375),
            ("Pecciotta", "Our boss is the most amazing woman you'll ever meet. I'm sure she'd be more than happy to welcome you both.", 6404.875),
            ("Shinju", "Yeah, that's a great idea. Then you won't have to worry about being chased out, ever again!", 6406.875),
            ("Nalu", "...We will live here. Nothing can change our feelings on that.", 6412.875),
            ("Nalu", "And those clothes look very hard to move around in.", 6425.375),
            ("Shinju", "What the heck? How dare you make fun of our clothes!", 6427.875),
            ("Pecciotta", "*Sigh* Oh well. If you don't see how cool our clothes are, there's no point asking you to join.", 6431.625),
            ("Pecciotta", "So long. Have a good time with your kitty.", 6434),
            ("Shinju", "Hmph. No more invitations for you.", 6437.875),
            ("Nalu", "I appreciate the invitation. Farewell.", 6442.5),
            ("Nalu & Est", "Meow... Mew.", 6444.625),
            ("Shinju", "...Mew... Mew.", 6452.625),
            ("Pecciotta", "Hey, Shinju. Don't cry.", 6454.625),
            ("Shinju", "But...", 6456.375),
            ("Shinju", "I can't believe she said no. She should have just come with us!", 6461.125),
            ("Pecciotta", "...Here. Instead of that overgrown cat, how about my delightfully cute tail?", 6465.375),
            ("Shinju", "Huh? I can touch it?", 6469.125),
            ("Pecciotta", "Just this once.", 6471.5),
            ("Nalu", "There are more people who have permission to enter our territory now, huh?", 6481.375),
            ("Nalu", "Makes you feel warm inside, doesn't it?", 6483.75),
            ("Est", "*Purr*", 6485.375),
            ("Nalu", "Yes...let's go back... to our home.", 6488.125)]


def native_hyoh_delta_star(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960101")
    original = "data/client/files/common_lang/sd/map2/05/Ver11_550510600.cpk"
    path = ROOT/"data/events/art/7960101-hyoh-red-blade-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    groups = [[2], [3], [4], [1], [6], [5], [8], [9]]
    blade = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
             "alpha_threshold": 32, "frame_count": 8, "frame_component_groups": groups,
             "components": {str(i): stats[i].tolist() for group in groups for i in group}, "frame_size": [140, 132],
             "source_pivots": [[212, 438], [578, 438], [944, 438], [1314, 439], [207, 918], [574, 918], [941, 918], [1316, 918]],
             "target_pivot": [68, 108], "normalization": "uniform", "frame_ticks": 10,
             "ownership": "All eight complete Hyoh bodies, full red-white blades/glow, cape, boots and attached shadow selected by reviewed2D component identity. Nearby detached detail belongs through complete ownership, distant haze is unowned. No row/column/grid/gap partition.",
             "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:95-101",
                            "generation": "Entire eight-frame south-facing sword draw and four-frame held guard loop generated together in ONE Codex CLI native image_gen.imagegen call after one targeted Data dump lookup found no usable action. Existing normal6800 and running6850 whole original sheets inspected directly; neither contains the observed red-blade pose.",
                            "generation_report": "build/release/beta/r55/scene-7960101-hyoh-generation.json",
                            "limitations": "Generated adaptation, not archive-original pixels. Armor proportions and blade/flame silhouette differ locally from source; residual raw haze excluded by ownership. Shared planted foot pivots preserve original body's floor, draw never repeats in held loop."}}
    frames = r.generated_animation_frames(blade)
    blade["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    blade["native_held_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(blade, frames[4:8])).hexdigest()
    scene["animation_assets"] = {"hyoh_blade": blade}
    native_actors = [{"event_id": 200001, "npc_id": 100006800, "xy": [320, 1500], "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100007400, "xy": [320, 1100], "initial_visible": False}]
    position = [round(320+29*1.86-68), round(580+56*1.86-108)]
    for index in range(4):
        native_actors.append({"event_id": 200003+index, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30003+index, "name": f"scene_7960101_hyoh_draw_{index}.png", "generated_frame": {"animation": "hyoh_blade", "index": index},
                      "sha256": blade["native_frame_sha256"][index], "event_fields": [140, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000020000", "page_flags_hex": "00000000"}})
    native_actors.append({"event_id": 200007, "event_kind": 0, "xy": position,
        "image": {"atlas_id": 30007, "name": "scene_7960101_hyoh_held_blade.png", "generated_strip": {"animation": "hyoh_blade", "frame_indices": [4, 5, 6, 7]},
                  "sha256": blade["native_held_strip_sha256"], "event_fields": [140, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000001040a00020000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([372, 910])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400307"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(60)
    script.add(121, r.native_string("event_title_796.png")+struct.pack(">i", 180), wait=True)
    script.visible(200001, True)
    script.move(200001, 320, 650, 2)
    script.face(200001, 1)
    script.window(True)
    script.say(0, wait=False)
    script.move(200001, 320, 580, 1, wait=False)
    script.camera(372, 620, 2)
    script.say(1)
    script.say(2)
    script.say(3)
    script.music(value["resource_evidence"]["400108"]["catalog_row"]["pJ56sAEo"])
    script.visible(200002, True)
    script.move(200002, 320, 640, 2, wait=False)
    script.camera(372, 736, 2)
    script.face(200002, 1)
    for page in range(4, 13):
        script.say(page)
    script.camera(372, 910, 2)
    script.face(200001, 0)
    script.visible(200001, False)
    for index in range(4):
        script.visible(200003+index, True)
        script.pause(10)
        script.visible(200003+index, False)
    script.visible(200007, True)
    script.pause(90)
    pages = [("Hyoh", "My emperor...you called for me?", 22),
             ("Emperor of Aldore", "Ah, there you are. Hyoh of the Delta Star.", 28.875),
             ("Emperor of Aldore", "I have called you and only you. It is a mission worthy of Delta Star.", 35.125),
             ("???", "My emperor...a moment, please. This mission should not be given to that man.", 44.25),
             ("???", "For the rank of Delta Star...will be mine from this day on.", 49.375),
             ("Emperor of Aldore", "Nazuu of the Kappa Star. You understand the meaning of what you say, I trust?", 57.625),
             ("Nazuu of the Kappa Star", "Of course. Allow me to show you that only I am worthy of Delta Star.", 64),
             ("Emperor of Aldore", "To challenge Delta Star at your rank requires great resolve, Nazuu.", 69.75),
             ("Emperor of Aldore", "For all your ambition, you've yet to challenge any of the higher Stars here...", 75.5),
             ("Emperor of Aldore", "In fact, I was convinced that your claws and fangs were just for show.", 81),
             ("Nazuu of the Kappa Star", "You misunderstand me, my emperor.", 85.125),
             ("Nazuu of the Kappa Star", "Hyoh! Steel yourself! I will be taking the rank of Delta Star from you this day.", 91.125),
             ("Hyoh", "...", 95)]
    dialogue = []
    for name, text, seconds in pages:
        line = {"display_name": name, "text": text, "source_seconds": seconds}
        if name == "Hyoh":
            line.update(actor_npc_id="100006800", native_teller=True)
        elif name == "Nazuu of the Kappa Star":
            line["actor_npc_id"] = "100007400"
        else:
            line["native_teller"] = True
        dialogue.append(line)
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Hyoh of the Delta Star", "100006800"), ("Nazuu of the Kappa Star", "100007400")]]
    title = {"path": "data/events/art/7960101-heartlessness-title-original.png", "name": "event_title_796.png",
             "sha256": "61aeb068bc7df322fcc74184d4dccd7627081159200756858dfde3d5612cd764",
             "provenance": "Original recording8pQHmqu6Lxo:5.5. Entire The Color of Heartlessness lettering and detached glyph highlights owned together in2D, native op121 supplies original gold ornament/background. Alpha unpremultiplied to preserve source glyph color. Earlier incomplete strict-chroma5s sample rejected before integration. No row/column/grid/gap artwork partitions. Source report scene-7960101-title-source.json."}
    native = {"format_version": 1033, "room_id": 2, "start_position": [2, 6, 16], "camera_origin": [52, 342], "camera_target": [372, 910], "dimensions": [13, 34],
              "existing_map": {"resource_id": "505106", "cpk": original, "format_version": 1046, "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
              "title_asset": title, "actors": native_actors, **script.finish(),
              "provenance": {"source": "8pQHmqu6Lxo:0.125-102.125",
                             "map": "Intact original505106 room2,13x34, format1046. Actual original188-object palace/carpet/columns/curtain native map preserved byte-for-byte, no generated background and no original-room canvas edits. Source35.125 registration54/97matches affine1.5651,1.4969, translation52.06,51.55. Opening12/17 originY342.17/342.20 (36/33inliers), challenge49.375 origin168.39 (71inliers), final100 origin342.77 (26inliers). Exact original CPK and room projections retained in scene-7960101-map-source.json and scene-7960101-camera-source.json.",
                             "dialogue": "Thirteen complete source pages, not the earlier planned12. Final Hyoh ... is observed95s and restored. Exact Hyoh label differs from canonical Hyoh of the Delta Star, so local native teller preserves source. Nazuu stays ??? for two pages until emperor names him, then canonical existing100007400 English teller. Emperor is an offscreen exact local teller, no guessed emperor master/pose instantiated.",
                             "movement": "Original Hyoh6800 walks north from below full opening viewport to the formal approach. Source12-16 whole720px NPC fitting establishes170,508 ->170,266 northward walk; source17 is170,206, then settled source22/35 170,354 while camera rises. Canonical missionMxLF fixed actor starts around320,1095; authored whole walk continues to320,580. First greeting overlaps the last slow approach and camera372,910 ->372,620. Nazuu enters from below after his unknown challenge, original tall58x116 sheet, actor320,640 north; camera moves down116 to372,736. After final ellipsis camera returns down174 to372,910 and Hyoh turns south for blade readiness.",
                             "original_sheets": "Nazuu's original232x464 sheet uses rectangular58x116 frames, not58px square subdivisions. Complete original native asset retained. Source49.375/64/85.125 native pose4 RGB13.49/13.54/13.50 proves existing claw stance; no generated Nazuu or fake NPC ID. Hyoh original58x58 north-facing source RGB15.95-18.26. Anisotropic source-to-map projection fitting retained separately; normal Native NPC path preserved.",
                             "title": title["provenance"], "blade": blade["provenance"],
                             "music": "Silent PCM confirms existing400307 la307_dungeon_castle1.acb initially14.675s score0.991 offset14.37.400108 la108_event_army.acb starts between first unknown challenge and visible Nazuu arrival,48.625/82.575 scores0.979/0.987 at3.27/37.14. Existing working banks unchanged. scene-7960101-audio-source.json.",
                             "termination": "Original red-blade draw0-3 plays once, held4-7 loops separately, final source fade and normal native op24/op67/op4/op92 completion. No invented duel stats or altered following mission."}}
    set_native_npc_frame_dimensions(native)
    scene["actors"], scene["dialogue"], scene["native"] = actors, dialogue, native
    scene["status"] = "Native Hyoh of the Delta Star authored against intact original palace room2 with13 exact pages, original full title and formal approach, original Nazuu challenge, complete red-blade action and confirmed music. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Individual original-map native scene authored; serialized compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960101")
        for field in ["actors", "dialogue", "native", "animation_assets", "status", "authoring_progress"]:
            target[field] = scene[field]
        target["plan"]["recovered_dialogue_frame_count"] = 13
        target["plan"]["dialogue_frame_seconds"] = [page[2] for page in pages]
        r.save_source(current)
    print(json.dumps({"mission": "7960101", "pages": 13, "existing_map": "505106", "room": 2, "commands": len(script.commands), "ready_to_compile": True}))


def native_test_faith(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960105")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "7960101")
    blade = previous["animation_assets"]["hyoh_blade"]
    scene["animation_assets"] = {"hyoh_blade": blade}
    original = "data/client/files/common_lang/sd/map2/05/Ver11_550510600.cpk"
    native_actors = [{"event_id": 200001, "npc_id": 100006800, "xy": [320, 580], "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100007400, "xy": [320, 725], "initial_visible": False},
                     {"event_id": 200003, "event_kind": 0, "xy": [306, 576],
                      "image": {"atlas_id": 30003, "name": "scene_7960105_hyoh_held_blade.png", "generated_strip": {"animation": "hyoh_blade", "frame_indices": [4, 5, 6, 7]},
                                "sha256": blade["native_held_strip_sha256"], "event_fields": [140, 132, 0, 0, 0, 0, 100], "page_image_hex": "0000000001040a00020100", "page_flags_hex": "00000000"}},
                     {"event_id": 200004, "event_kind": 0, "xy": [327, 839],
                      "image": {"atlas_id": 30004, "name": "scene_7960105_nazuu_defeated.png", "source": "data/events/art/7960105-nazuu-defeated-original.png",
                                "sha256": "2a5f42d43da7870eb782a3ed8a74c187c910c64ed88d56561a62b8f3564457b8",
                                "provenance": "Original recording8pQHmqu6Lxo:114.625. Complete bent defeated Nazuu, helmet, limbs, curled tail and shadow owned together through2D temporal difference against vacated129.375 carpet. Measured original-map1.565x1.497 source projection gives native89x105 and position327,839. No row/column/grid/gap partition or normal walking-pose substitute. Source report build/release/beta/r55/scene-7960105-defeated-source.json.",
                                "event_fields": [89, 105, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000020100", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([372, 910])
    script.music(value["resource_evidence"]["400307"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.say(0)
    script.visible(200003, False)
    script.visible(200001, True)
    script.face(200001, 0)
    script.say(1)
    script.say(2)
    script.visible(200004, False)
    script.visible(200002, True)
    script.face(200002, 1)
    script.say(3)
    script.face(200002, 0)
    script.move(200002, 320, 1200, 3)
    script.visible(200002, False)
    script.face(200001, 1)
    script.camera(372, 620, 2)
    for page in range(4, 10):
        script.say(page)
    pages = [("Nazuu of the Kappa Star", "Gah! This can't be!", 108.375),
             ("Emperor of Aldore", "The battle is decided. You are to remain Kappa Star, while Hyoh is the true Delta Star. I trust you have no objections.", 114.625),
             ("Nazuu of the Kappa Star", "Grk... No...", 120.875),
             ("Nazuu of the Kappa Star", "For now, at least. Consider the rank on loan, Hyoh.", 127.125),
             ("Emperor of Aldore", "Quite the amusing display.", 136),
             ("Emperor of Aldore", "Hyoh, your strength knows no bounds. Beyond Delta Star even, no doubt.", 142),
             ("Emperor of Aldore", "But there are those like Nazuu who remain unconvinced.", 147.625),
             ("Emperor of Aldore", "It goes without saying that you do not have my complete trust either.", 153.125),
             ("Hyoh", "Spare me the pleasantries. What do I need to do?", 158.375),
             ("Emperor of Aldore", "Heh heh... Patience, Hyoh. You will show me your loyalty to Aldore.", 166.125)]
    dialogue = []
    for name, text, seconds in pages:
        line = {"display_name": name, "text": text, "source_seconds": seconds}
        if name == "Nazuu of the Kappa Star":
            line["actor_npc_id"] = "100007400"
        else:
            line["native_teller"] = True
            if name == "Hyoh":
                line["actor_npc_id"] = "100006800"
        dialogue.append(line)
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Hyoh of the Delta Star", "100006800"), ("Nazuu of the Kappa Star", "100007400")]]
    native = {"format_version": 1033, "room_id": 2, "start_position": [2, 6, 16], "camera_origin": [52, 342], "camera_target": [372, 910], "dimensions": [13, 34],
              "existing_map": {"resource_id": "505106", "cpk": original, "format_version": 1046, "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
              "actors": native_actors, **script.finish(),
              "provenance": {"source": "8pQHmqu6Lxo:102.125-170", "map": "Same intact505106 original13x34 room2 and complete palace/carpet/column/curtain layers as7960101. Original CPK bytes and native room geometry unchanged, no canvas padding. Source opening matches preceding final camera origin52,342; after Nazuu leaves, same upper approach origin52,52. Original registration evidence scene-7960101-map-source.json and scene-7960101-camera-source.json.",
                             "dialogue": "Ten exact original English pages. Nazuu canonical existing100007400 English teller, source Hyoh local label with known100006800 identity. Emperor remains an exact offscreen source local teller without guessed emperor master or visible actor.",
                             "defeated_nazuu": "The observed bent defeated state is not his normal walking pose. Whole source-owned original body at114.625 recovered against vacated129.375 carpet, including helmet, curled tail, limbs and shadow. Original pixels, not a generated substitute or nearest normal pose. It remains through Grk... No..., then original58x116 standing Nazuu320,725 north appears for his rank-on-loan retort; source127.125 pose4 RGB12.02. He turns south, exits toward lower carpet and hides after leaving the field. Source departure film7960105-defeat-departure-source.jpg.",
                             "hyoh": "Reuses complete held4-7 red-blade state from previous scene for opening Gah! This can't be!, as source108.375 still shows sword. Then blade state hides and original100006800 south-facing320,580 returns, source114.625/120.875/127.125 RGB17.94/18.08/18.03. No invented stowing animation. After Nazuu leaves he turns north and camera rises290native pixels to372,620; source136/142/158.375 original pose4 RGB15.12/14.74/14.76. Remains before offscreen emperor through loyalty warning.",
                             "music": "Existing400307 la307_dungeon_castle1.acb restarts under scene opening. Silent PCM111.556/133.562/155.569 scores0.621/0.841/0.762 with consistent progressing offsets9.28/31.27/53.16. Original working bank unchanged. scene-7960105-audio-source.json.",
                             "evidence": ["Temporary/story-scene-planning/scene-7960105-dialogue-source.jpg", "Temporary/story-scene-planning/7960105-defeat-departure-source.jpg", "build/release/beta/r55/scene-7960105-defeated-source.json", "build/release/beta/r55/scene-7960105-actor-source.json"],
                             "termination": "Normal original dialogue/camera sequence and native final fade/op24/op67/op4/op92 completion, no invented combat or rewards."}}
    set_native_npc_frame_dimensions(native)
    scene.update(actors=actors, dialogue=dialogue, native=native,
                 status="Native A Test of Faith authored against intact original palace room2 with10 exact pages, original complete defeated Nazuu, source recovery/departure, Hyoh blade-state return and upper approach. Compilation and playback pending.")
    scene.setdefault("authoring_progress", {})["runtime"] = "Individual original-map native scene authored; serialized compilation/staging and cumulative headless/phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960105")
        for field in ["actors", "dialogue", "native", "animation_assets", "status", "authoring_progress"]:
            target[field] = scene[field]
        r.save_source(current)
    print(json.dumps({"mission": "7960105", "pages": 10, "existing_map": "505106", "room": 2, "commands": len(script.commands), "ready_to_compile": True}))


def native_shatal_soldier(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960201")
    textures = []
    for filename, name, provenance in [
        ("7960201-industrial-facility-background.png", "scene_7960201_facility.png",
         "approved_offline_adaptation2026-12-16. Complete connected640x837 facility generated in one Codex CLI native image_gen.imagegen call from registered whole source views after missing297961 map-family Data dump negative evidence. No separate map panels or tile slices. Actual tool/native source/prompt/defects in build/release/beta/r55/scene-7960201-facility-generation.json. Generated adaptation, not original archive pixels."),
        ("7960201-left-wall-foreground.png", "scene_7960201_left_wall.png",
         "Direct complete2D ownership of the visible connected left pillar/AC box/grille/hazard frame/lower stepped corner assembly from the same whole generated facility. Outer polygon retains every attached prop and shadow, safe4px own padding, source viewport boundary retained. No row/column/grid/gap partition or redesign. Native187x845 at488,33, layer4 restores observed leftward departure occlusion. Source/hash/polygon in build/release/beta/r55/scene-7960201-foreground-source.json.")]:
        path = ROOT/"data/events/art"/filename
        textures.append({"path": path.relative_to(ROOT).as_posix(), "name": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": provenance})
    def xy(x, y, lower=False):
        return [round(492+x*640/410), round(37+(y+(116 if lower else 0))*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(152, 213)},
                     {"event_id": 200002, "npc_id": 200100410, "xy": xy(170, 135)},
                     {"event_id": 200003, "npc_id": 200100400, "xy": xy(115, 135)},
                     {"event_id": 200004, "npc_id": 200100400, "xy": xy(226, 135)},
                     {"event_id": 200005, "npc_id": 200100400, "xy": xy(189, 213)},
                     {"event_id": 200006, "npc_id": 200100400, "xy": xy(133, 252)},
                     {"event_id": 200007, "npc_id": 200100400, "xy": xy(208, 252)},
                     {"event_id": 200008, "npc_id": 200100400, "xy": xy(170, 443), "initial_visible": False},
                     {"event_id": 200009, "event_kind": 0, "xy": [723, 477],
                      "image": {"atlas_id": 30009, "name": "scene_7960201_shatal_promise.png", "source": "data/events/art/7960201-shatal-promise-original.png",
                                "sha256": "e0c9996ded664d4cbfdfaafdc173e69ec99f50563f6cc7fd0b470377558486ce",
                                "provenance": "Original recording8pQHmqu6Lxo:252.125, complete Shatal bent promise/appeasing gesture with arms, raised curled ponytail, both boots and own shadow. Full2D difference against256 after Shatal moved left while colleague remains stationary, so colleague is correctly background. Earlier277.375 vacated-all sample included a sliver of colleague and was rejected before integration. Held pose is static249-253, no unobserved animation. Native95x103 at723,477. Source report scene-7960201-promise-source.json. No row/column/grid/gap artwork partition.",
                                "event_fields": [95, 103, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000020000", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400321"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 1, wait=False)
    for eid in [200002, 200003, 200004]:
        script.face(eid, 0, wait=False)
    for eid in [200005, 200006, 200007]:
        script.face(eid, 1, wait=False)
    script.say(0)
    script.visible(200008, True)
    script.move(200008, *xy(170, 329), 3)
    script.face(200008, 0, wait=False)
    for eid in [200001, 200005, 200006, 200007]:
        script.face(eid, 0, wait=False)
    script.say(1)
    script.move(200003, *xy(-90, 135), 3, wait=False)
    script.pause(20)
    script.move(200006, *xy(-90, 252), 3, wait=False)
    for eid in [200001, 200005, 200007, 200008]:
        script.face(eid, 2, wait=False)
    script.say(2)
    script.pause(45)
    script.visible(200003, False)
    script.visible(200006, False)
    for eid in [200001, 200005, 200007, 200008]:
        script.face(eid, 1, wait=False)
    script.say(3)
    script.say(4)
    for eid, x in [(200008, 170), (200007, 208), (200001, 152), (200005, 189)]:
        script.move(eid, *xy(x, 540), 3, wait=False)
        script.pause(15)
    script.pause(120)
    for eid in [200001, 200005, 200007, 200008]:
        script.visible(eid, False)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200002, False)
    script.visible(200004, False)
    script.move(200001, *xy(152, -80, True), 0)
    script.move(200005, *xy(189, -80, True), 0)
    script.camera(812, 779)
    script.visible(200001, True)
    script.visible(200005, True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *xy(152, 174, True), 3, wait=False)
    script.move(200005, *xy(189, 174, True), 3)
    script.face(200001, 3, wait=False)
    script.face(200005, 2)
    for page in range(5, 10):
        script.say(page)
    script.visible(200001, False)
    script.visible(200009, True)
    script.say(10)
    script.visible(200009, False)
    script.visible(200001, True)
    script.move(200001, *xy(78, 174, True), 3)
    script.face(200001, 3)
    script.say(11)
    script.face(200005, 0)
    script.move(200005, *xy(189, 500, True), 3, wait=False)
    script.face(200001, 0)
    script.pause(70)
    script.visible(200005, False)
    script.say(12)
    script.say(13)
    pages = [("Aldore Leader", "The intruders escaped to this area. Search every corner.", 173.875),
             ("Aldore Soldier", "Here's one.", 183.875),
             ("Aldore Soldier", "Found another one here. Exterminating now.", 192.25),
             ("Aldore Leader", "It doesn't add up. There should be one more. They must be hiding.", 199.875),
             ("Aldore Leader", "We only need the bare minimum to keep watch here. The rest of you, go search.", 206.375),
             ("Shatal", "Can't we just let that last one go? They might not even be here anymore.", 221.75),
             ("Shatal", "The facility they broke into isn't even that important, anyway...", 226.5),
             ("Shatal", "Who knows, maybe they were just doing a test of courage?", 232.5),
             ("Shatal", "Killing someone for something like that is a bit much, isn't it? If it were me, I'd come back to haunt all of you.", 239.625),
             ("Aldore Soldier", "What nonsense. Shut up and search.", 244.875),
             ("Shatal", "Okay, okay. Enough with the scary face. I'll look hard, promise.", 252.125),
             ("Shatal", "All right, I'll take this area. It faces where the sun rises...it should be very well-lit.", 263.125),
             ("Shatal", "Good grief, I gave you a perfectly good setup! Is it really that hard to riff?", 268.25),
             ("Shatal", '\"That\'s the west!\" \"The sky\'s overcast!\" You could\'ve gone with any of those!', 277.375)]
    dialogue = [{"display_name": name, "actor_npc_id": "100015300" if name == "Shatal" else "200100410" if name == "Aldore Leader" else "200100400",
                 "native_teller": name == "Aldore Leader", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Shatal", "100015300"), ("Aldore Soldier", "200100400"), ("Aldore Officer", "200100410")]]
    objects = [{"name": "complete industrial facility and lower guard floor", "texture": textures[0]["sha256"], "provenance": textures[0]["provenance"],
                "parts": [{"rectangle": [0, 0, 640, 837], "translation": [492, 37], "scale_percent": 100, "layer": 1}]},
               {"name": "whole connected left wall foreground assembly", "texture": textures[1]["sha256"], "provenance": textures[1]["provenance"],
                "parts": [{"rectangle": [0, 0, 187, 845], "translation": [488, 33], "scale_percent": 100, "layer": 4}]}]
    provenance = {"source": "8pQHmqu6Lxo:170-279", "dialogue": "Fourteen exact original English pages, retaining source quoted last-line retorts. Aldore Leader uses exact local native teller with known original officer410, soldiers canonical400 and Shatal canonical15300. No invented visible intruder identity, extermination effect or battle mechanic.",
                  "initial_cast": "Seven initial figures: original Shatal152,213 north; officer170,135 south; soldiers115,135 and226,135 south;189,213,133,252,208,252 north. Actual original sheet fits RGB13.90-20.30. The southern eighth soldier is ABSENT at173.875, then enters to170,329 and faces south by183.875 (RGB18.14), turns left at192.25 (RGB18.05), north at206.375 (RGB16.17). All earlier failed bottom-family fits are explicitly rejected as empty-floor observations, not IDs or extra actors. Original silhouettes and source direction changes preserved.",
                  "search": "After first report the upper-left and lower-left soldiers depart west, complete layer4 left wall/AC/grille assembly occludes their passage. Remaining lower group watches south, left, then north for leader's count/order. After last order the four lower participants depart south in stagger, leaving only leader and upper-right soldier briefly, matching211source. Search/extermination speech does not authorize an unseen enemy sprite, kill animation or game values.",
                  "cut_and_lower_guard": "A real internal black cut follows squad dispersal. Under opaque black remaining upper actors hide; Shatal and original189 colleague relocate to enter the lower view from north and walk to152,174/189,174 facing east/west. They do not follow a fabricated continuous unseen route. Scenery itself registers as delta-0.049,-116.395 with119/296SIFT inliers and near-unit scale, same visible facility composition at source offset116. Native camera812,605 ->812,779 only during cut; lower view holds through final quips.",
                  "promise": "Shatal's curly raised-ponytail bent gesture at249-253 is not a normal walking pose. Whole original source static body recovered252.125 against256 when Shatal left but colleague stayed, preserving all hair/arms/boots and shadow without neighbouring-body contamination. Normal Shatal returns and steps west74 to78,174, source263.125 RGB18.56. Colleague stays189,174 left (RGB14.14), then leaves south; Shatal turns south (277.375 RGB17.37) for final two dry retorts. No generated gesture or invented animation.",
                  "projection": "This recording has0px status-bar margin. Original505106 room registration establishes native horizontal scaleabout1.565 and vertical1.497; root confirmed preserving that recording-specific pixel aspect. Whole source410x559 ->native640x837, xy492+x*640/410,37+y*1.497, lower adds116source. Generated room0 of original missing297961 group,20x26 blank canvas fits maxcamera779+692.5 at documented640x1385 authored baseline, reference640x1136 retained. Actual Android framing pending; no engine changes.",
                  "music": "Existing400321 la321_dungeon_machine1.acb throughout, no restart under cut. Silent PCM185.6/222/258.4 scores0.840/0.980/0.777 with consistent native-loop offsets15.45/51.75/24.11. Existing working bank unchanged. scene-7960201-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7960201-dialogue-source.jpg", "Temporary/story-scene-planning/7960201-action-source.jpg", "Temporary/story-scene-planning/7960201-shatal-gesture-reference.jpg", "build/release/beta/r55/scene-7960201-actor-source.json", "build/release/beta/r55/scene-7960201-promise-source.json"],
                  "termination": "Normal original dialogue, final fade and native op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=0, dimensions=[20, 26], objects=objects, native_actors=native_actors,
                 actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Shatal, the Soldier authored with14 exact pages, seven initial plus one arriving original squad actors, source dispersal and black lower-guard cut, complete original gesture, proper foreground occlusion and confirmed music.")
    from plan_story_scenes import source_lock
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960201")
        target["plan"]["observed_cast"] = ["Shatal", "Aldore Leader", "Aldore Soldiers"]
        target["plan"]["storyboard"][0]["action"] = "Seven initial squad figures receive search orders; an eighth soldier enters from south, then two searchers leave west. No separate visible intruder identity is confirmed."
        target["plan"]["effect_plan"] = ["Squad turns and dispersal, black cut to lower guard conversation, Shatal's complete held original appeasing gesture."]
        r.save_source(current)


def native_kind_hearted_soldier(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960206")
    path = ROOT/"data/events/art/7960206-pipe-corridor-background.png"
    backdrop_provenance = "approved_offline_adaptation, user-authorized2026-12-16. Complete missing297961 pipe corridor generated in one Codex CLI native imagegen call from recording8pQHmqu6Lxo:282/290/298 after established negative Data dump family check. Whole410x992 source union, native640x1485. No row/column/grid/gap separation. Report build/release/beta/r55/scene-7960206-generated-background.json. Landmark spacing and small rivets differ slightly from source, not archive-original pixels."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960206_pipe_corridor.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": backdrop_provenance}]
    intruder = ROOT/"data/events/art/7960206-intruder-south.png"
    intruder_provenance = "approved_offline_adaptation, user-authorized2026-12-16. Complete source-specific stationary gray-haired cyan-clad intruder generated once through Codex CLI native imagegen from8pQHmqu6Lxo:310.875. The one bounded original rebel-family check found200101050/200107400 visually unusable, RGB errors31.07/30.04 at wrong locations, so neither NPC ID is assigned. Whole RGBA figure, hair, hands, boots and shadow retained. No slicing or unobserved animation. Native90x118 canvas at140percent gives recorded body size approximately48x87. Shadow slightly lighter/sharper. Report build/release/beta/r55/scene-7960206-generated-intruder.json."
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(189, 965)},
                     {"event_id": 200002, "event_kind": 0, "xy": [768, 267], "initial_visible": True,
                      "image": {"atlas_id": 30002, "name": "scene_7960206_intruder.png", "source": intruder.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(intruder.read_bytes()).hexdigest(), "provenance": intruder_provenance,
                                "event_fields": [90, 118, 0, 0, 0, 0, 140], "page_image_hex": "0000000000000000020100", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 1011])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400304"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 1, wait=False)
    script.move(200001, *xy(189, 614), 3)
    script.move(200001, *xy(189, 368), 3, wait=False)
    script.camera(812, 605, 3)
    script.add(1)
    script.face(200001, 1)
    script.window(True)
    for page in range(11):
        script.say(page)
    pages = [("Shatal", "Aah!? Uh...let me guess. You're the intruder everyone's looking for right now.", 301.75),
             ("Intruder", "D-don't come any closer!!", 306),
             ("Shatal", "I won't, trust me! Look, just calm down.", 310.875),
             ("Shatal", "I don't want to fight either, you know. If you surrender quietly, I won't hurt you.", 318.125),
             ("Shatal", "That's a promise. I swear to the gods, the Twelve, Faram, whoever you want. How about it?", 325.625),
             ("Intruder", "Won't hurt me? Yeah, right!", 334.125),
             ("Intruder", "I know what the Aldore army does to people! The rest of my friends are already dead, right?", 342.25),
             ("Intruder", "You take the last man standing...then what? You extract information? Force me to slave away for you?", 350.375),
             ("Intruder", "Or interrogate me for your twisted sense of fun!?", 356.125),
             ("Shatal", "Um, sorry to burst your bubble, but I don't really get down like that...", 361.75),
             ("Intruder", "Shut up! You won't have your way. I'll take you down with me!", 368.5)]
    dialogue = [{"display_name": name, **({"actor_npc_id": "100015300"} if name == "Shatal" else {"native_teller": True}), "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": "Shatal", "npc_id": "100015300", "npc_asset": "npc100015300.png", "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT=100015300", "data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_100015300"]}]
    objects = [{"name": "complete northern bay, pipe passage and southern landing", "texture": textures[0]["sha256"], "provenance": backdrop_provenance,
                "parts": [{"rectangle": [0, 0, 640, 1485], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:279-371.125", "dialogue": "Eleven exact recorded English pages. The planning count15 was stale; all11 source text pages are individually read and retained. Intruder is an exact scene-local native teller with no invented NPC master.",
                  "camera": "Original SIFT chain282->286 near0px,286->290 +49.52px,290->294 +221.97px,294->310 near0px, inliers897/673/432/1231/722. Northern-view origin0; southern initial offset271.5; intermediate222. Whole connected background preserves source pixel aspect640/410 horizontally,1.497 vertically and0px status margin. Native camera812,1011 ->812,605 while Shatal proceeds north. Initial full world then original dialogue framing. No internal black cut.",
                  "actors": "Original Shatal100015300 walks north from below the source viewport, at286 top-left189,342, at290189,146 during northward camera travel, then294 onward189,368. Original pose4 fits RGB14.67-17.65, except earlier282 failed empty/offscreen match38.87 explicitly rejected. Intruder stays south-facing throughout conversation; no attack movement or battle is visible before final fade, so none is invented.",
                  "art": backdrop_provenance, "intruder": intruder_provenance,
                  "music": "Existing400304 la304_dungeon_tower1.acb starts on entry, unchanged bank. Silent PCM292.069/322.562/353.056 matches0.853/0.531/0.939 at12.86/43.35/73.72s, consistent progression. Report scene-7960206-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/7960206-action-source.jpg", "Temporary/story-scene-planning/scene-7960206-dialogue-source.jpg", "build/release/beta/r55/scene-7960206-intruder-candidates.json"],
                  "termination": "Normal native op8 dialogue, final fade and op24/op67/op4/op92 completion. Actual Android framing pending."}
    commit_scene(scene, script, room=1, dimensions=[20, 30], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Kind-hearted Soldier authored with11 exact pages, registered whole scrolling passage, original northward Shatal and source-specific stationary intruder, confirmed tower music.", camera_target=[812, 1011])


def native_elite_officer(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960208")
    path = ROOT/"data/events/art/7960208-aldore-office-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Whole bright Aldore office generated in one Codex CLI native imagegen call from recording8pQHmqu6Lxo:376.5/416.25/423.625, after established negative Data dump check for missing297961 family. Complete window, books, red flowerpot, white tiled floor and paper-covered desk retained. Whole410x443 normalized640x663, no artwork partitions. Report build/release/beta/r55/scene-7960208-generated-office.json. Small landmark/rim/detail deviations remain, not archive-original pixels."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960208_office.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    gesture = ROOT/"data/events/art/7960208-shatal-final-gesture-original.png"
    gesture_source = "Original source8pQHmqu6Lxo:551, complete front-facing hands-raised Shatal gesture with complete hair, arms, legs and shadow. Whole2D temporal ownership against416.25 empty office, all near detached parts retained and own4px safe bounds. Native76x115 at742,497, source pixel aspect640/410 horizontally and1.497 vertically, no row/column/grid/gap slicing. Background SIFT registration nearidentity,322inliers. Report build/release/beta/r55/scene-7960208-final-gesture-source.json."
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015400, "xy": xy(319, 310)},
                     {"event_id": 200002, "npc_id": 200100410, "xy": xy(189, 310)},
                     {"event_id": 200003, "npc_id": 100015300, "xy": xy(-90, 310), "initial_visible": False},
                     {"event_id": 200004, "event_kind": 0, "xy": [742, 497],
                      "image": {"atlas_id": 30004, "name": "scene_7960208_shatal_gesture.png", "source": gesture.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(gesture.read_bytes()).hexdigest(), "provenance": gesture_source,
                                "event_fields": [76, 115, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000020000", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400303"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 2, wait=False)
    script.face(200002, 3)
    for page in range(5):
        script.say(page)
    script.move(200002, *xy(-90, 310), 3)
    script.visible(200002, False)
    script.say(5)
    script.visible(200003, True)
    script.move(200003, *xy(152, 310), 3)
    script.face(200003, 3)
    for page in range(6, 22):
        script.say(page)
    script.face(200003, 1)
    script.say(22)
    script.say(23)
    script.visible(200003, False)
    script.visible(200004, True)
    script.say(24)
    script.say(25)
    pages = [("Domino", "I've read the report. Crystallis is desperately short on soldiers, isn't it?", 376.5),
             ("Domino", "However, there will be no changes for now. At the very least, the necessary facilities have enough manpower, correct?", 385),
             ("Domino", "On the contrary, there's too much security right now. I'd like to redeploy some units, truth be told.", 393.75),
             ("Domino", "The last remnants of Hess seem to have given up on rescuing the Mother of Hess.", 399.875),
             ("Domino", "In any case, I'll consider your request. But don't expect too much.", 406),
             ("Domino", "Phew...", 416.25),
             ("Shatal", "Hey there. You're a busy bee, as always.", 423.625),
             ("Shatal", "Getting a promotion isn't all fun and games, is it?", 428.125),
             ("Domino", "...Oh, Shatal. I've already been informed about you.", 434.125),
             ("Domino", "You let another enemy escape, was it?", 438.875),
             ("Shatal", "I didn't let him escape... He was just stronger than me. He got away, that's all.", 445.625),
             ("Shatal", "He was way beyond my level. Sorry I wasn't good enough.", 454.25),
             ("Domino", "If he really was beyond your level, you'd either be fired...or dead. And yet here you are.", 460.625),
             ("Domino", "I'm well aware of not only your skill but your personality as well. Feeling pity again, right?", 468.875),
             ("Domino", "In the past, I covered for you because I was there too, but...", 474.75),
             ("Domino", "Things are different now, so get your act together, all right?", 480.75),
             ("Shatal", "Yeah, because you got promoted. Unlike me, you put out results.", 486.875),
             ("Domino", "Yes. We stand in different positions now, and any screw-ups by my men are marks against me.", 494.25),
             ("Shatal", "I'm sorry, I really am. I really do feel bad, even if I may not look it.", 503.5),
             ("Shatal", "I feel like I'm always making your job harder.", 508.5),
             ("Domino", "*Sigh* I'll try to put in a good word for you in the report. Just...make sure it doesn't happen again.", 516.75),
             ("Domino", "You're not cut out to be a soldier if you're always trying to be nice to your enemies.", 523.5),
             ("Shatal", "Yeah, I kinda figured. Probably shouldn't have enlisted.", 529.875),
             ("Shatal", "I honestly thought it would be an easy job. Just do as I'm told and reap all those benefits, you know?", 538.875),
             ("Shatal", "Man, if there was some job where you only needed to talk nonsense all day, I'd be all over it in a heartbeat.", 546.875),
             ("Domino", "...You would.", 551)]
    dialogue = [{"display_name": name, "actor_npc_id": "100015400" if name == "Domino" else "100015300", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Domino", "100015400"), ("Shatal", "100015300"), ("Aldore Officer", "200100410")]]
    objects = [{"name": "complete bright Aldore office with intact paper-covered desk", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 640, 663], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:371.125-553", "dialogue": "Twenty-six exact source English pages, canonical Exvius Domino/Shatal labels. No offscreen respondent or extra dialogue invented.",
                  "actors": "Original Domino100015400 at319,310 left, RGB18.20-18.68; officer200100410 at189,310 right, RGB18.75-19.05. Officer departs west after fifth page, before Domino Phew. Shatal enters from west and stops152,310 right, RGB18.57, remains for discussion, turns north at529.875 (RGB15.63), then uses complete original south-facing final raised-hands gesture for final two pages. Failed Shatal fits before entrance and failed officer fits after departure are explicitly rejected, not actor identities.",
                  "camera": "Fixed812,605, recording-specific0px status margin and horizontal640/410, vertical1.497 aspect. Blank20x24 native canvas covers documented640x1385 authored baseline,640x1136 reference; actual-device framing pending.",
                  "art": art_source, "gesture": gesture_source,
                  "music": "Existing400303 la303_dungeon_cave1.acb throughout. Silent PCM397.656/459.562/521.469 matches0.670/0.963/0.977, native loop offsets26.05/20.07/14.18 with consistent67.78second loop. Existing working bank unchanged. scene-7960208-audio-source.json.",
                  "resource_version": "data/mst_decoded/F_RESOURCE_MAP_VERSION_MST_LOCALIZE.ndjson:Nnb20keZ=397960203, OzT5lSz3=4 and950Qpfly=4. Exact existing Exvius resource and version preserved.",
                  "evidence": ["Temporary/story-scene-planning/7960208-action-source.jpg", "Temporary/story-scene-planning/scene-7960208-dialogue-source.jpg", "build/release/beta/r55/scene-7960208-actor-source.json"],
                  "termination": "Standard native op8 dialogue and normal final fade/op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=2, dimensions=[20, 24], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Elite Officer authored with26 exact pages, original Domino, officer and Shatal, source office entrances and turns, complete original final gesture, confirmed looping cave music.")


def native_emergency_responsibility(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960301")
    original = "data/client/files/common_lang/sd/map2/01/Ver19_550110100.cpk"
    def xy(x, y):
        return [round(168+x*640/410), round(841+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 291)},
                     {"event_id": 200002, "npc_id": 100015400, "xy": xy(170, -70)}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([488, 1409])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400301"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 0, wait=False)
    script.move(200002, *xy(170, 136), 3)
    script.face(200002, 0, wait=False)
    script.face(200001, 1)
    script.window(True)
    script.say(0)
    script.say(1)
    script.move(200002, *xy(171, 226), 3)
    script.face(200002, 0)
    for page in range(2, 11):
        script.say(page)
    pages = [("Domino", "We're heading to Georl. Make sure you're ready.", 560.75),
             ("Shatal", "What? Have things finally boiled over into a revolt at the forced labor camp?", 565.75),
             ("Domino", "No, but we've located the hideout of the Children of Hess.", 573.375),
             ("Shatal", "The Children of Hess? Where're their parents?", 578.875),
             ("Domino", "That's just what the survivors of Hess call themselves. Naturally, they oppose Aldore.", 585.5),
             ("Shatal", "I get the feeling this mission isn't going to be all sugar and rainbows.", 590.375),
             ("Domino", "Have we ever had one of those? Our orders this time are to destroy their hideout.", 597.5),
             ("Domino", "This is the biggest job we've had in some time. I'll be deploying too.", 604.375),
             ("Shatal", "I'm not exactly raring to go, but if you're coming along, then things should work out. The mission's already a guaranteed success.", 613.875),
             ("Shatal", "Maybe I should have them start preparing the victory banquet now. What was your favorite food again?", 620.75),
             ("Domino", "*Sigh* Could you at least try to take this seriously?", 628.875)]
    dialogue = [{"display_name": name, "actor_npc_id": "100015400" if name == "Domino" else "100015300", "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Domino", "100015400"), ("Shatal", "100015300")]]
    native = {"format_version": 1033, "room_id": 0, "start_position": [0, 8, 22], "camera_origin": [168, 841], "camera_target": [488, 1409], "dimensions": [17, 36],
              "existing_map": {"resource_id": "501101", "cpk": original, "format_version": 1046, "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
              "actors": native_actors, **script.finish(),
              "provenance": {"source": "8pQHmqu6Lxo:553-631", "dialogue": "Eleven exact source English pages, canonical original Domino/Shatal names. No invented banquet action or unrecorded departure.",
                             "map": "Intact original501101 room0,17x36,421objects, all original atlas/layers preserved. Source560.75 SIFT32/62inliers gives origin167.96,840.76 and scales1.56754,1.49698. Full-world555.5 comparison42/75inliers gives167.27,839.74. Room2 also contains matching repeated hall33/67inliers, but room0 consistently strongest. This is a selected intact original matching hall, not an assertion of recovered original event entry. No map byte or original room edits.",
                             "camera": "Fixed488,1409, source registered top-left168,841 plus reference halfwindow320,568. Original map height2088 means this target may clamp by13.5px at documented1385 logical-height baseline; original geometry remains protected. Reference640x1136 and authored baseline640x1385 recorded without claiming measured device dimensions. Actual Android framing pending.",
                             "actors": "Shatal original100015300 initially south at170,291, as source553.5-556.5; Domino original100015400 enters from north to170,136, then Shatal turns north before first line. After his revolt question Domino approaches to171,226 south, source573.375 onward. Original RGB17.66-17.75 Shatal north,20.34-21.04 Domino south. Both remain facing through final page, no extra reaction turn inferred from text.",
                             "music": "Existing400301 la301_dungeon_temple1.acb throughout. Silent PCM563.95/589.5/615.05 matches0.889/0.932/0.634 at10.77/36.32/61.83seconds, consistent progression. Working bank unchanged. Report scene-7960301-audio-source.json.",
                             "resource_version": "F_RESOURCE_MAP_VERSION_MST_LOCALIZE:Nnb20keZ397960301, OzT5lSz3=1 and950Qpfly=1. Preserved original Exvius ID and exact local version.",
                             "evidence": ["Temporary/story-scene-planning/7960301-opening-source.jpg", "Temporary/story-scene-planning/scene-7960301-dialogue-source.jpg", "build/release/beta/r55/scene-7960301-original-room-source.json", "build/release/beta/r55/scene-7960301-original-full-world-source.json"],
                             "termination": "Standard original dialogue and final fade/op24/op67/op4/op92 completion."}}
    scene.update(actors=actors, dialogue=dialogue, native=native,
                 status="Native Emergency Responsibility authored with11 exact pages against intact original industrial hall, source Domino entrance and approach, original Shatal turn and confirmed temple music. Compilation and playback pending.")
    scene.setdefault("authoring_progress", {})["runtime"] = "Individual original-map scene authored; serialized compilation/staging, cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960301")
        for field in ["actors", "dialogue", "native", "status", "authoring_progress"]:
            target[field] = scene[field]
        r.save_source(current)
    print(json.dumps({"mission": "7960301", "pages": 11, "existing_map": "501101", "room": 0, "ready_to_compile": True}))


def hideout_arrival_assets():
    import recreate_story_scenes as r
    specifications = [
        ("rifle_search", "rifle-search-walk", [[3], [4], [1], [2], [7], [8], [5], [6]], [128, 124],
         [[250, 354], [680, 353], [1112, 353], [1552, 353], [220, 797], [660, 797], [1100, 797], [1540, 797]], [64, 108], "rifle-walk"),
        ("slender_arrival", "slender-arrival", [[1], [2], [3], [4], [7], [8], [6], [5]], [128, 124],
         [[221, 384], [664, 383], [1108, 386], [1550, 390], [221, 828], [665, 829], [1109, 829], [1552, 830]], [64, 108], "slender"),
        ("sharp_entrance", "sharp-eyed-entrance", [[1, 9], [2, 10], [8], [3], [4], [7], [5], [6]], [128, 318],
         [[148, 666], [417, 666], [680, 666], [951, 666], [1222, 666], [1493, 666], [1762, 666], [2033, 666]], [64, 302], "sharp-eyed")]
    result = {}
    for name, suffix, groups, size, pivots, target, report in specifications:
        path = ROOT/f"data/events/art/7960306-{suffix}-animation.png"
        rgba = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "alpha_threshold": 32,
                 "frame_count": 8, "frame_component_groups": groups, "components": {str(i): stats[i].tolist() for group in groups for i in group},
                 "frame_size": size, "source_pivots": pivots, "target_pivot": target, "normalization": "uniform", "frame_ticks": 8,
                 "ownership": "Eight complete figures owned by explicitly reviewed2D connected-component identities and associated parts, including long rifle tips and every detached ground shadow. Red first two bodies and distant shadows are explicitly grouped as complete owned frames. Own safe bounds and common ground pivots, no row/column/grid/gap partitions.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:638-674",
                                "generation": "Entire eight-frame motion generated together in one Codex CLI native imagegen call for this action. Sharp-eyed final complete action replaces a wholly rejected earlier eight-frame call with insufficient fall height; both native sources retained in report history, never individual-frame generation.",
                                "generation_report": f"build/release/beta/r55/scene-7960306-{report}-generation.json",
                                "limitations": "Video-reference adaptation, not archive-original pixels. Rifle opposite strides and stock/hand details are subtle. Slender foot alternation/baselines differ slightly; explicit source pivots normalize stance. Final red fall measures2.14/1.03body-height, matching observed high drop; raw generation body size is normalized uniformly."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        asset["native_first_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames[:4], 4)).hexdigest()
        asset["native_second_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames[4:], 4)).hexdigest()
        result[name] = asset
    return result


def native_assault_hideout(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960306")
    scene["animation_assets"] = hideout_arrival_assets()
    animations = scene["animation_assets"]
    path = ROOT/"data/events/art/7960306-ruined-hideout-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Whole ruined hideout generated through Codex CLI native imagegen after established missing297961 family negative Data dump check, source636/640/674.5. Complete upper cracked-tile chamber, gold-topped pillars, wrecked right table and separate narrow lower entrance with true black map void retained. Whole640x1078 image, no room/row/cell slicing. Canonical PNG is the unmasked whole native generation; erroneous prompt floor trimming was rejected before integration. Actual source full-width black band412-440, generated edgeabout407 remains small landmark deviation. Report scene-7960306-generated-hideout.json."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960306_hideout.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015400, "xy": xy(170, 585)},
                     {"event_id": 200002, "npc_id": 100015300, "xy": xy(208, 600)},
                     {"event_id": 200003, "npc_id": 200100400, "xy": xy(148, 658)},
                     {"event_id": 200004, "npc_id": 200100400, "xy": xy(186, 688)}]
    def graphic(eid, name, position, size, visible=False, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, 3, int(visible), 0).hex(), "page_flags_hex": "00000000", **image}})
    def anchored(x, y, pivot):
        return [coordinate-offset for coordinate, offset in zip(xy(x, y), pivot)]
    rifle = animations["rifle_search"]
    for eid, index, point in [(200005, 0, (145, 360)), (200006, 4, (299, 320))]:
        graphic(eid, f"scene_7960306_guard_hold_{eid}.png", anchored(*point, [64, 108]), [128, 124],
                generated_frame={"animation": "rifle_search", "index": index}, sha256=rifle["native_frame_sha256"][index])
    for eid, indices, point, half in [(200007, [0, 1, 2, 3], (145, 360), "first"), (200008, [4, 5, 6, 7], (299, 320), "second")]:
        graphic(eid, f"scene_7960306_guard_walk_{eid}.png", anchored(*point, [64, 108]), [128, 124],
                generated_strip={"animation": "rifle_search", "frame_indices": indices, "direction_rows": 4}, sha256=rifle[f"native_{half}_strip_sha256"])
        native_actors[-1]["image"]["page_image_hex"] = "0000000001040800030000"
    slender = animations["slender_arrival"]
    graphic(200009, "scene_7960306_slender_walk.png", anchored(241, -80, [64, 108]), [128, 124],
            generated_strip={"animation": "slender_arrival", "frame_indices": [0, 1, 2, 3], "direction_rows": 4}, sha256=slender["native_first_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040800030000"
    graphic(200010, "scene_7960306_slender_hold.png", anchored(241, 202, [64, 108]), [128, 124],
            generated_strip={"animation": "slender_arrival", "frame_indices": [4, 5, 6, 7], "direction_rows": 4}, sha256=slender["native_second_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001041000030000"
    sharp = animations["sharp_entrance"]
    for index in range(4):
        graphic(200011+index, f"scene_7960306_sharp_drop_{index}.png", anchored(204, 202, [64, 302]), [128, 318],
                generated_frame={"animation": "sharp_entrance", "index": index}, sha256=sharp["native_frame_sha256"][index])
    graphic(200015, "scene_7960306_sharp_hold.png", anchored(204, 202, [64, 302]), [128, 318],
            generated_strip={"animation": "sharp_entrance", "frame_indices": [4, 5, 6, 7], "direction_rows": 4}, sha256=sharp["native_second_strip_sha256"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001041000030000"
    figures = json.loads((ROOT/"build/release/beta/r55/scene-7960306-source-figures.json").read_text(encoding="utf8"))["figures"]
    for eid, key in [(200016, "domino-ready"), (200017, "shatal-ready")]:
        source = ROOT/f"data/events/art/7960306-{key}-original.png"
        info = figures[key]
        graphic(eid, f"scene_7960306_{key}.png", info["xy"], info["size"], source=source.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                provenance=f"Original recording8pQHmqu6Lxo:707.25 complete {key} body, weapon, hair/cloak, limbs and shadow, recovered by whole2D temporal ownership against634.5 empty chamber. Safe own bounds, original source aspect640/410 and1.497. Unrelated floor speckle excluded. No row/column/grid/gap partition. Source report scene-7960306-source-figures.json.")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400304"]["catalog_row"]["pJ56sAEo"])
    script.say(0)
    script.window(False, force=True)
    script.move(200001, *xy(133, 155), 4, wait=False)
    script.move(200002, *xy(245, 174), 4, wait=False)
    script.move(200003, *xy(111, 295), 4, wait=False)
    script.move(200004, *xy(267, 256), 4)
    script.add(1)
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200005, True)
    script.visible(200006, True)
    script.pause(30)
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.pause(30)
    script.face(200001, 0)
    script.window(True)
    script.say(1)
    script.say(2)
    script.visible(200005, False)
    script.visible(200006, False)
    script.visible(200007, True)
    script.visible(200008, True)
    script.move(200007, *anchored(-90, 360, [64, 108]), 3, wait=False)
    script.move(200008, *anchored(510, 320, [64, 108]), 3)
    script.visible(200007, False)
    script.visible(200008, False)
    script.say(3)
    script.move(200001, *xy(134, 233), 3, wait=False)
    script.move(200002, *xy(245, 252), 3)
    script.face(200001, 2, wait=False)
    script.face(200002, 2)
    script.say(4)
    script.visible(200009, True)
    script.move(200009, *anchored(241, 202, [64, 108]), 5)
    script.visible(200009, False)
    script.visible(200010, True)
    for index in range(4):
        script.visible(200011+index, True)
        script.pause(8)
        script.visible(200011+index, False)
    script.visible(200015, True)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    for page in range(5, 10):
        script.say(page)
    script.visible(200001, False)
    script.visible(200016, True)
    script.move(200002, *xy(245, 271), 3)
    script.visible(200002, False)
    script.visible(200017, True)
    script.say(10)
    pages = [("Domino", "Charge!", 634.5), ("Domino", "Strange... It's empty.", 649.375),
             ("Domino", "Keep an eye out and don't let anything get away.", 656),
             ("Aldore Soldier", "Contact! It's an ambush... Gah!", 663.875),
             ("Domino", "An ambush!? How? They knew we were coming!?", 670.5),
             ("Sharp-eyed Man", "We'll take you guys on.", 674.5),
             ("Shatal", "Whoa! Two cool-looking dudes just appeared! We're totally looking like the bad guys right now, aren't we?", 684.625),
             ("Slender Man", "...I didn't know Aldore kept jesters in their ranks.", 689.75),
             ("Sharp-eyed Man", "You ARE the bad guys. Our allies have already fled, and we're here to buy them some time.", 696.375),
             ("Domino", "Shatal! Prepare for battle!", 703.375), ("Shatal", "You don't have to tell me twice!", 707.25)]
    identities = {"Domino": "100015400", "Shatal": "100015300", "Aldore Soldier": "200100400"}
    dialogue = [{"display_name": name, **({"actor_npc_id": identities[name]} if name in identities else {"native_teller": True}), "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "complete ruined upper chamber and separate lower entry corridor", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 640, 1078], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:631-709", "dialogue": "Eleven exact source English pages. Sharp-eyed Man and Slender Man retain exact source scene-local tellers, no invented or unrelated NPC master.",
                  "map": art_source, "camera": "Fixed camera812,605, SIFT source636->674.5 nearidentity279/309inliers. No vertical camera shift.0px status margin, native horizontal640/410 and vertical1.497 source aspect. Native20x24 blank canvas preserves documented640x1385 baseline and640x1136 reference. Actual device framing pending.",
                  "charge_and_search": "Domino orders Charge while party is still below dialogue. Full world reveals original Domino/Shatal and two original soldiers entering from narrow lower corridor through source black-void route into main chamber. Normal original north-walking figures transition to source-specific rifle stances at search points. Domino133,155 and Shatal245,174, source original fits RGB17.89-22.48; Domino turns left/right/front while Shatal turns toward her. Guards disperse west/east after keep-watch order and disappear; offscreen Contact/Gah dialogue has no invented kill VFX or bodies.",
                  "ambush": "After offscreen ambush report, Domino/Shatal retreat south78sourcepx to134,233/245,252, face left for surprise. Slender man comes from north; red-hooded man drops from above, source671.5 first body feet about140sourcepx above ground, lands672. Native entire generated fall has fixed owned ground shadows, explicit first four poses then held loop. Both heroes turn north after landing.",
                  "weapons": "Following battle order Domino changes to complete source707.25 armed stance, and Shatal steps19sourcepx south then shows complete source707.25 large red blade stance. Exact original held body/weapon pixels recovered against empty634.5, no invented sword, battle stats or combat waves. Complete source poses replace the normal NPCs via native12 visibility.",
                  "fallback": "One targeted Data dump filename check for Sharp-eyed/Slender source figures returned no usable asset; no widened identity hunt. Direct source extractions of rebels and rifle guards were rejected before integration for clipped/overlapping shadows or incomplete hands/gun ownership. Generated complete actions instead, every requested frame in one call per action. Red high-drop action wholly regenerated once after first complete strip's insufficient elevation, no per-frame calls.",
                  "music": "Existing400304 la304_dungeon_tower1.acb throughout. Silent PCM641.95/667.5/693.05 matches0.900/0.938/0.993 at10.78/36.33/61.86s. Existing working bank bytes unchanged. scene-7960306-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/7960306-action-source.jpg", "Temporary/story-scene-planning/7960306-reveal-source.jpg", "Temporary/story-scene-planning/scene-7960306-dialogue-source.jpg", "build/release/beta/r55/scene-7960306-source-figures.json"],
                  "termination": "Normal op8 dialogue, final fade/op24/op67/op4/op92, no fabricated combat mechanics."}
    commit_scene(scene, script, room=3, dimensions=[20, 24], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Assault on the Hideout authored with11 exact pages, original squad charge/search, complete rifle motion and two source-specific rebel entrances, original held weapon poses and confirmed tower music.")


def hideout_retreat_assets():
    import recreate_story_scenes as r
    result = {}
    for name, suffix, groups, pivots in [
        ("sharp_exchange", "sharp-eyed-exchange-retreat", [[2], [1], [4], [3], [8], [6], [7], [9], [12], [11], [10], [13]],
         [[176, 365], [477, 365], [779, 367], [1082, 367], [177, 767], [477, 767], [779, 767], [1081, 767], [176, 1179], [476, 1177], [779, 1178], [1080, 1179]]),
        ("slender_exchange", "slender-standoff-escape", [[3], [1], [2], [4], [9], [7], [8], [10], [12], [11], [13], [14]],
         [[189, 367], [481, 367], [776, 367], [1066, 367], [189, 764], [481, 764], [776, 764], [1066, 764], [189, 1162], [481, 1162], [776, 1162], [1066, 1162]])]:
        path = ROOT/f"data/events/art/7960308-{suffix}-animation.png"
        rgba = np.array(Image.open(path).convert("RGBA"))
        _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "alpha_threshold": 32,
                 "frame_count": 12, "frame_component_groups": groups, "components": {str(i): stats[i].tolist() for group in groups for i in group},
                 "frame_size": [128, 128], "source_pivots": pivots, "target_pivot": [64, 112], "normalization": "uniform", "frame_ticks": 8,
                 "ownership": "All twelve complete figures selected by reviewed two-dimensional alpha-component identity, including dagger/blue weapon, hood/scarf, coat tails, limbs and complete shadows. Explicit common ground pivots preserve stance. No row/column/grid/gap partition.",
                 "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:709-759",
                                "generation": "Every frame of this exact ready, north-facing standoff and escape motion generated together in one Codex CLI native imagegen call, after the established one negative Data dump figure check. No frame calls or unrelated rebel master.",
                                "generation_report": "build/release/beta/r55/scene-7960308-"+("sharp-eyed" if name == "sharp_exchange" else "slender")+"-generation.json",
                                "limitations": "Generated adaptation. Opposite leading legs are indistinct in some escape frames. Gold dagger/blue weapon and complete source clothing retained, minor drawing details differ."}}
        frames = r.generated_animation_frames(asset)
        asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
        for key, indices in [("ready", range(4)), ("north", range(4, 8)), ("escape", range(8, 12))]:
            asset[f"native_{key}_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, [frames[i] for i in indices], 4)).hexdigest()
        result[name] = asset
    for name, filename in [("shatal_original_blade", "7960306-shatal-ready-original.png"), ("domino_original_armed", "7960306-domino-ready-original.png"), ("domino_original_hurt", "7960308-domino-hurt-original.png")]:
        path = ROOT/"data/events/art"/filename
        image = Image.open(path).convert("RGBA")
        encoded = r.generated_animation_strip({"frame_size": list(image.size)}, [path.read_bytes()], 4)
        packed = ROOT/f"data/events/art/7960308-{name.replace('_', '-')}-directional-original.png"
        packed.write_bytes(encoded)
        asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "frame_count": 1, "frame_size": list(image.size), "native_source": packed.relative_to(ROOT).as_posix(),
                 "native_strip_sha256": hashlib.sha256(encoded).hexdigest(),
                 "ownership": "One complete already source-owned original body/weapon/shadow, packed directly without any resizing, recropping or new padding. Four exact whole copies in native direction format compensate pinned original UV direction. This is native format packing, never artwork separation or invented motion poses.",
                 "provenance": {"source": "original_recording", "recording": "8pQHmqu6Lxo:707.25" if "hurt" not in name else "8pQHmqu6Lxo:756.875",
                                "source_report": "build/release/beta/r55/scene-7960306-source-figures.json" if "hurt" not in name else "build/release/beta/r55/scene-7960308-domino-hurt-source.json",
                                "normalization": "Exact whole source-owned PNG pixels packed directly with proven native strip writer, without normalization or changed alpha. Four equal direction rows preserve held source orientation while moving."}}
        result[name] = asset
    return result


def native_magnificent_retreat(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960308")
    scene["animation_assets"] = hideout_retreat_assets()
    animations = scene["animation_assets"]
    previous = next(s for s in value["scenes"] if s["mission_id"] == "7960306")
    textures = previous["authored_textures"]
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    def anchored(x, y):
        return [xy(x, y)[0]-64, xy(x, y)[1]-112]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 243), "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100015400, "xy": xy(226, 330), "initial_visible": False}]
    def graphic(eid, key, part, point, visible=False):
        asset = animations[key]
        if part == "original":
            source = {"source": asset["native_source"], "provenance": asset["provenance"]}
            digest = asset["native_strip_sha256"]
            position = point
            pattern = 1
        else:
            indices = {"ready": [0, 1, 2, 3], "north": [4, 5, 6, 7], "escape": [8, 9, 10, 11]}[part]
            spec = {"animation": key, "frame_indices": indices, "direction_rows": 4}
            source = {"generated_strip": spec}
            digest = asset[f"native_{part}_strip_sha256"]
            position = anchored(*point)
            pattern = 4
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": f"scene_7960308_{key}_{part}_{eid}.png", **source, "sha256": digest,
                      "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100], "page_image_hex": struct.pack(">hh7B", 0, 0, 1, pattern, 8 if part == "escape" else 16, 0, 3, int(visible), 0).hex(), "page_flags_hex": "00000000"}})
    graphic(200003, "shatal_original_blade", "original", [773, 483], True)
    graphic(200004, "domino_original_armed", "original", [860, 537], True)
    graphic(200005, "sharp_exchange", "ready", (201, 295), True)
    graphic(200006, "slender_exchange", "ready", (260, 283), True)
    graphic(200007, "sharp_exchange", "north", (163, 303))
    graphic(200008, "slender_exchange", "north", (208, 303))
    graphic(200009, "sharp_exchange", "escape", (163, 303))
    graphic(200010, "slender_exchange", "escape", (208, 303))
    graphic(200011, "domino_original_hurt", "original", [717, 521])
    native_actors.append({"event_id": 200012, "event_kind": 0, "xy": [xy(202, 153)[0]-24, xy(202, 153)[1]-51],
        "image": {"atlas_id": 30012, "name": "scene_7960308_sharp_exclamation.png", "source": "data/events/art/7910608-commander-exclamation-original.png", "sha256": "69511f86ea72db2925aee4256ed05b970c2e0778036dc16fd78eefc7e798d35e",
                  "provenance": "Original closed red-exclamation/white balloon source1x7O4LM1lUY:4395.56, whole2D outer contour, reused whole for source Sharp-eyed Man alert738. No glyph/row/column/grid/gap separation.",
                  "event_fields": [49, 51, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400317"]["catalog_row"]["pJ56sAEo"])
    script.say(0)
    script.say(1)
    script.window(False, force=True)
    script.move(200005, *anchored(201, 181), 5, wait=False)
    script.move(200003, 773, 366, 5)
    script.pause(8)
    script.visible(200003, False)
    script.visible(200001, True)
    script.move(200001, *xy(170, 166), 3)
    script.move(200003, 775, 263, 0)
    script.visible(200001, False)
    script.visible(200003, True)
    script.move(200006, *anchored(260, 321), 3)
    script.window(True)
    script.say(2)
    script.window(False, force=True)
    script.move(200006, *anchored(226, 222), 4)
    script.visible(200012, True)
    script.pause(22)
    script.visible(200012, False)
    script.move(200005, *anchored(163, 303), 5, wait=False)
    script.move(200006, *anchored(208, 303), 5)
    script.visible(200005, False)
    script.visible(200006, False)
    script.visible(200007, True)
    script.visible(200008, True)
    script.visible(200003, False)
    script.visible(200001, True)
    script.face(200001, 0)
    script.window(True)
    script.say(3)
    script.say(4)
    script.window(False, force=True)
    script.visible(200007, False)
    script.visible(200008, False)
    script.visible(200009, True)
    script.visible(200010, True)
    script.visible(200004, False)
    script.visible(200002, True)
    script.move(200002, *xy(132, 305), 4, wait=False)
    script.move(200009, *anchored(185, 378), 4, wait=False)
    script.move(200010, *anchored(144, 328), 4)
    script.visible(200002, False)
    script.visible(200011, True)
    script.move(200011, 603, 500, 6, wait=False)
    script.move(200009, *anchored(170, 520), 5, wait=False)
    script.move(200010, *anchored(133, 520), 5)
    script.visible(200009, False)
    script.visible(200010, False)
    script.window(True)
    script.say(5)
    script.visible(200011, False)
    script.move(200002, *xy(59, 291), 0)
    script.visible(200002, True)
    script.face(200002, 3, wait=False)
    script.face(200001, 2)
    script.say(6)
    script.window(False, force=True)
    script.move(200002, *xy(59, 550), 4)
    script.visible(200002, False)
    script.face(200001, 0)
    pages = [("Sharp-eyed Man", "Ugh! For a jester, he packs a pretty hard punch.", 715.125),
             ("Shatal", "Gee, thanks! Can't misbehave today, 'cause the boss is watching!", 722),
             ("Slender Man", "I see. So you're the one...", 732),
             ("Sharp-eyed Man", "Well, I think that's enough time bought. Time to say goodbye.", 746.75),
             ("Domino", "No! Stop right there!", 750.25), ("Domino", "Guh...", 756.875),
             ("Domino", "I'm going after them! Shatal, take care of the injured!", 764.375)]
    identities = {"Domino": "100015400", "Shatal": "100015300"}
    dialogue = [{"display_name": name, **({"actor_npc_id": identities[name]} if name in identities else {"native_teller": True}), "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "same complete ruined hideout chamber and lower entrance", "texture": textures[0]["sha256"], "provenance": textures[0]["provenance"],
                "parts": [{"rectangle": [0, 0, 640, 1078], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:709-769.25", "dialogue": "Seven exact original English pages, canonical Domino/Shatal, source-local Sharp-eyed Man and Slender Man without invented master IDs.",
                  "map": "Whole accepted source-specific hideout backdrop reused directly from7960306, same fixed812,605 camera, source aspect640/410 horizontally and1.497 vertically,0px status bar. Original room details/black void remain;20x24 blank canvas covers documented1385 baseline, actual-device framing pending.",
                  "initial_poses": "Whole original source707.25 Shatal red-blade and Domino armed figures reused directly. Actual matching in715.125/722 source puts Shatal figure180,298 (RGB12.39) and Domino236,334 (RGB10.10-10.16). Red/yellow-dagger and silver/green-scarf/blue-weapon rebels use complete source-specific generated ready loops; not unrelated canonical NPCs.",
                  "exchange": "Source724.5 Shatal blade figure180,220 (RGB13.58), normal original north-walk725.5 at170,243 and726 at170,206 (RGB18.16/18.74), then complete blade figure181,151 at726.75/732 (RGB16.16/15.71). Red man withdraws north, Shatal pursues; slender man gives ground then advances near his right. Original red! balloon appears over hood at738. Both rebels move below Shatal and turn north for standoff; original Shatal south at170,166 RGB19.31-19.67. The apparent pink arc is his continuously held large red blade; close source724.25-727 establishes no separate slash particle, so none added.",
                  "retreat": "After goodbye/Stop, both rebels turn and escape SOUTH toward lower entry, not invented north exit. Red keeps observed west-facing side gait; silver man faces south with weapon. Domino drops special armed pose and follows with original NPC:752.5 cell193,330 left RGB19.35,753130,314 north RGB18.52,753.5/754132,305 north RGB21.42/21.39. Quick knockback displaces her left73/source and up14/source to59,291; complete original kneel756.875 at603,500 native replaces her. Source knees/hair/hands/shadow recovered unambiguously against empty634.5. Rebels continue south and hide before Guh. No invented damage, hit effect or battle wave.",
                  "departure": "After Guh Domino stands as original at59,291 right (762/764.375 RGB19.18/17.31), Shatal turns west, final care-for-injured line; Domino exits south, Shatal turns south and stays. Source767 original Domino absent, failed fit43.02 explicitly rejected.",
                  "moving_graphics": "Every moving whole original held/kneeling graphic has four native direction rows containing exact whole copies of its source-owned original PNG. Proven strip writer packs raw source bytes directly without recropping, resizing, added padding or changed alpha. This compensates pinned UV direction behavior while preserving source orientation and exact native positions. Generated12-pose actions each created in one native call, whole2D ownership and exact hashes, no per-frame generation.",
                  "music": "Existing400317 la317_dungeon_ruins1.acb starts on entry. Silent PCM717.288/736.625/755.962 matches0.903/0.900/0.989 with progressing8.19/27.51/46.85seconds. Working banks unchanged. Report scene-7960308-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7960308-dialogue-source.jpg", "Temporary/story-scene-planning/7960308-action-source.jpg", "Temporary/story-scene-planning/7960308-exchange-source.jpg", "build/release/beta/r55/scene-7960308-actor-source.json", "build/release/beta/r55/scene-7960308-weapon-position-source.json", "build/release/beta/r55/scene-7960308-domino-hurt-source.json"],
                  "termination": "Normal native op8 dialogue, final fade and op24/op67/op4/op92 completion, source-only choreography."}
    commit_scene(scene, script, room=4, dimensions=[20, 24], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Magnificent Retreat authored with7 exact pages, source blade-state exchange, complete rebel ready/north/escape actions, original kneeling Domino and south pursuit, confirmed ruins music.")


def native_feelings_deep_down(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960401")
    textures = next(s for s in value["scenes"] if s["mission_id"] == "7960306")["authored_textures"]
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 213)},
                     {"event_id": 200002, "npc_id": 100015400, "xy": xy(170, 570)}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400303"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 0, wait=False)
    script.move(200002, *xy(170, 291), 3)
    script.face(200002, 1)
    script.window(True)
    script.say(0)
    script.move(200001, *xy(170, 233), 3)
    script.face(200001, 0)
    script.say(1)
    script.face(200001, 1)
    for page in range(2, 5):
        script.say(page)
    script.face(200001, 0)
    for page in range(5, 8):
        script.say(page)
    script.face(200002, 0)
    script.say(8)
    script.face(200002, 1)
    for page in range(9, 15):
        script.say(page)
    pages = [("Domino", "No... I lost them. This operation yielded nothing at all.", 782.125),
             ("Shatal", "Domino? I've given first aid to the other soldiers and sent them back.", 790.125),
             ("Shatal", "Man, those guys were really tough, weren't they?", 795.25),
             ("Domino", "Shatal.", 799.625), ("Shatal", "Yes, ma'am...", 802.625),
             ("Domino", "Don't think I didn't notice what you did just now. You had the upper hand. Why did you stop attacking?", 810.5),
             ("Shatal", "You know better than anyone I always get cold feet at the last moment.", 818),
             ("Shatal", "Made a fool of myself even though we hadn't worked together for such a long time. Don't hold back in the report, okay?", 826),
             ("Domino", "And? You really think I'll accept that explanation? We will talk more about this later.", 833.875),
             ("Domino", "For now, we have to try and salvage the operation as best as we can.", 840.25),
             ("Shatal", "Salvage? How?", 844.75),
             ("Domino", "By scouring though this hideout. They ran away in a hurry. I'm sure they must've left some important information behind.", 852.75),
             ("Domino", "Activity logs, name lists... things like that.", 858.875),
             ("Shatal", "Roger that! I'll be able to repair your faith in me if we find stuff like that, right?", 864.5),
             ("Domino", '..."Restore."', 869.25)]
    identities = {"Domino": "100015400", "Shatal": "100015300"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "same complete ruined hideout with squad and rebels absent", "texture": textures[0]["sha256"], "provenance": textures[0]["provenance"],
                "parts": [{"rectangle": [0, 0, 640, 1078], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:769.25-871.25", "dialogue": "Fifteen exact source English pages, including original though in By scouring though and quoted final Restore. No automatic grammar correction, fabricated search dialogue or unseen soldiers.",
                  "opening": "Source plan's return-Shatal description was incorrect. Shatal is ALREADY present at170,213 south at771/773, RGB20.59-21.65; Domino absent early, failed43.24/42.56 matches rejected. Domino enters from SOUTH, stops170,291 north by775 (RGB17.73), stays there through scene. Original complete hideout background reused directly, no art generation or new asset search.",
                  "turns": "After Domino's failed-pursuit line Shatal steps south20sourcepx to170,233 for first-aid report (RGB20.31). He turns NORTH for tough-guys quip and Yes ma'am, source795/799/802 RGB17.88-18.56, then SOUTH again before stop-attacking question810 (RGB20.21). Domino turns SOUTH only for And? explanation833.875 (RGB20.89), then NORTH for For now840 (RGB16.05), remaining opposite through final quote. No new departure or search action occurs before fade.",
                  "camera": "Fixed812,605, source-specific0px bar, horizontal640/410 and vertical1.497 source aspect. Same accepted whole640x1078 hideout,20x24 blank native room at documented1385 baseline and1136reference. Actual-device framing pending.",
                  "music": "Existing400303 la303_dungeon_cave1.acb confirmed by silent PCM783.8/817.75/851.7 scores0.945/0.977/0.963 at44.86/11.00/44.47s, consistent native67.78s loop. Source enters mid-loop; use standard native music cue without invented seek operation. Working bank unchanged. scene-7960401-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/7960401-action-source.jpg", "Temporary/story-scene-planning/scene-7960401-dialogue-source.jpg", "build/release/beta/r55/scene-7960401-actor-source.json"],
                  "termination": "Standard op8 dialogue and normal fade/op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=5, dimensions=[20, 24], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Feelings Deep Down authored with15 exact pages, original Shatal already waiting and Domino returning south-to-north, measured turns and reused hideout, confirmed cave music.")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960401")
        target["plan"]["storyboard"][0]["action"] = "Shatal already waits south-facing in the chamber; Domino returns from the south and stops facing north below him."
        target["plan"]["storyboard"][1]["action"] = "Shatal steps south20source pixels to report the soldiers' first aid, then turns north for his tough-guys quip before facing Domino again."
        r.save_source(current)


def native_warning(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960407")
    path = ROOT/"data/events/art/7960407-search-room-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Complete ruined search room generated in one Codex CLI native imagegen call from source878 right-view,935.125 left-view and1034.5 full left-view, after established missing297961 family negative Data dump lookup. Registered whole484x720 union, right camera origin74 and left0; whole native756x1078 with original640/410 horizontal and1.497 vertical source aspect. Intact shelves, stairs, gold column, bench, white clue paper, wreckage, irregular lower floor and real black void. No row/column/grid/gap separation or scene panels. Report scene-7960407-generated-room.json records approximate small landmark deviations, not archive-original pixels."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960407_search_room.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    def xy(x, y, right=False):
        return [round(492+(x+(74 if right else 0))*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 334, True)},
                     {"event_id": 200002, "npc_id": 100015400, "xy": xy(115, 140, True)},
                     {"event_id": 200003, "npc_id": 100006800, "xy": xy(-90, 295), "initial_visible": False}]
    for eid, suffix, position, size, source in [
        (200004, "domino-inspection", [948, 303], [69, 82], "Original source887.875 complete kneeling/searching Domino with hair, hands, boots and shadow, whole2D temporal ownership against vacated904.375 floor. Original loose white floor paper is unchanged and excluded. Native69x82 at948,303, safe own bounds, no row/column/grid/gap partition. Source report scene-7960407-inspection-source.json."),
        (200005, "shatal-startled", [951, 540], [97, 106], "Original source924.75 complete startled Shatal, raised curled ponytail, lifted arms, bent legs, boots and shadow, against953 same left camera after he moved west37px. Nearby normal Shatal at245,334 remains outside owned main figure. Native97x106 at951,540, whole2D own safe bounds, no row/column/grid/gap partition. Source report scene-7960407-startled-source.json.")]:
        graphic = ROOT/f"data/events/art/7960407-{suffix}-original.png"
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": f"scene_7960407_{suffix}.png", "source": graphic.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(graphic.read_bytes()).hexdigest(), "provenance": source,
                      "event_fields": [*size, 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([928, 605])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400206"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.pause(120)
    script.move(200002, *xy(152, 140, True), 2)
    script.face(200002, 1)
    script.pause(120)
    script.move(200002, *xy(207, 176, True), 2)
    script.visible(200002, False)
    script.visible(200004, True)
    script.pause(180)
    script.window(True)
    script.say(0)
    script.say(1)
    script.visible(200004, False)
    script.visible(200002, True)
    script.move(200002, *xy(189, 275, True), 3)
    script.face(200002, 0)
    for page in range(2, 6):
        script.say(page)
    script.music(value["resource_evidence"]["400307"]["catalog_row"]["pJ56sAEo"])
    script.visible(200003, True)
    script.camera(812, 605, 3, wait=False)
    script.move(200003, *xy(133, 295), 3)
    script.face(200003, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.move(200001, *xy(282, 334), 4)
    script.visible(200001, False)
    script.visible(200005, True)
    script.say(6)
    script.say(7)
    script.visible(200005, False)
    script.visible(200001, True)
    script.face(200001, 1)
    script.say(8)
    script.move(200001, *xy(245, 334), 3)
    script.face(200001, 2)
    for page in range(9, 13):
        script.say(page)
    script.face(200003, 2)
    script.move(200003, *xy(22, 295), 3, wait=False)
    script.say(13)
    script.move(200003, *xy(-90, 295), 3)
    script.visible(200003, False)
    script.camera(928, 605, 3)
    script.say(14)
    script.say(15)
    script.face(200001, 1)
    script.say(16)
    script.move(200002, *xy(171, 275, True), 2)
    script.face(200002, 0)
    for page in range(17, 22):
        script.say(page)
    script.move(200002, *xy(171, 295, True), 3)
    script.face(200002, 2, wait=False)
    script.face(200001, 2, wait=False)
    script.camera(812, 605, 3, wait=False)
    script.move(200002, *xy(171, 295), 3, wait=False)
    script.say(22)
    script.move(200002, *xy(-90, 295), 3)
    script.visible(200002, False)
    script.window(False, force=True)
    script.pause(30)
    pages = [("Domino", "This is...hmm... better than nothing, I guess.", 887.875),
             ("Shatal", "That bad? Shame.", 891.875),
             ("Domino", "We've come up dry, I'm afraid. Absolutely nothing at all.", 897.5),
             ("Shatal", "I mean, they were in hiding after all. Pretty sure they were ready to move out at the drop of a hat.", 904.375),
             ("Shatal", "They pulled it off perfectly though. How did they know we were coming? I was sure the plan was perfect.", 913.625),
             ("???", "It's because there's a Hess spy among this unit.", 918.875),
             ("Shatal", "What... Wh-who're you? And what Hess spy!?", 924.75),
             ("Domino", "You're the Delta Star!", 929.5),
             ("Shatal", "Huh, Delta Star? The one who took over the position just recently?", 935.125),
             ("Shatal", "I think his name was Hyoh or something? What's a high-ranking Star like him doing here?", 940.75),
             ("Domino", "You said there's a spy? Are you here to catch them?", 946.5),
             ("Hyoh", "The command comes directly from the emperor. My orders are to kill the spy on sight.", 953),
             ("Hyoh", "If you suspect it is someone close to you, capture them before I find out who they are.", 959.25),
             ("Hyoh", "You won't be able to say your goodbyes otherwise.", 964.5),
             ("Shatal", "Phew... Scary guy!", 972.125),
             ("Shatal", "The Orders are completely out of our league. I swear he almost crushed me with his presence alone!", 979.875),
             ("Shatal", "What's wrong, Domino? He spooked you too?", 989.125),
             ("Domino", "Tell me if I'm wrong, but... you're not the spy he was talking about, are you?", 995.625),
             ("Shatal", "Huh? Me?", 999.75),
             ("Shatal", "Oh, you! You seriously think I'm the one?", 1006.75),
             ("Domino", "Of course I don't want to think that...", 1013.625),
             ("Domino", "But your penchant for going soft on the enemy makes it seem that way. Watch yourself, all right?", 1020.375),
             ("Domino", "This is my advice to you... as a friend.", 1025.5)]
    identities = {"Domino": "100015400", "Shatal": "100015300", "Hyoh": "100006800", "???": "100006800"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], **({"native_teller": True} if name in ("???", "Hyoh") else {}), "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]}
              for name, ident in [("Domino", "100015400"), ("Shatal", "100015300"), ("Hyoh of the Delta Star", "100006800")]]
    objects = [{"name": "complete connected ruined search room, shelves, stairs and clue paper", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 756, 1078], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:871.25-1036.125", "dialogue": "Twenty-three exact original English pages, source ??? then local Hyoh name reveal at his first named page. Known original Hyoh100006800 retained, no guessed replacement identity. Orders capitalization retained.",
                  "map": art_source,
                  "camera": "Source SIFT878->924.75 translation+73.955px (108/206),924.75->935 near0 (298/318),935->972 translation-74.107 (134/224),972->1025 translation+74.035 (149/245), negligible vertical/scale terms. Whole484x720 union. Native initial/right928,605, left812,605 for Hyoh; returns right after departure, then left following Domino final exit.22x24 blank canvas fits known640x1385 authored baseline and640x1136 reference; actual-device framing pending.",
                  "inspection": "Original Domino starts at right-view115,140 north, searches along bookcase to152,140 (source878 RGB15.92), approaches loose paper and holds complete original kneeling inspection pose through first two pages. Original white paper remains in floor, no invented pickup. She stands/moves to189,275 south before dry-report page (897/904 RGB19.42/18.25). Shatal original170,334 north remains waiting, RGB17.58-19.30. Native intro pauses reflect observed silent search action, not recorder dialogue dwell.",
                  "entrance_and_recoil": "Unknown first line is offscreen, no Hyoh sprite shown before it. Castle cue begins on physical entrance after unknown speech. Hyoh comes from LEFT stairs to left-view133,295 east (RGB16.13-17.27), camera pans left. Domino turns west at263,275, Shatal recoils EAST38 to282,334 into complete original startled side pose924/929. Its curled ponytail/raised arms/legs/shadow are source-owned, not a normal NPC substitute. Shatal returns normal north for Delta-Star question935 (RGB16.51), then moves west37 to245,334 and faces west for his name guess940 (RGB20.91).",
                  "departure_and_advice": "After two named threat pages Hyoh walks WEST while final goodbye line plays, source964 left22,295 (RGB17.74), then leaves. Camera returns right, Shatal faces west through Phew/Orders, north for spooked-you. Domino shifts west18 and faces south for spy suspicion. Last friend line accompanies her south20 then WEST departure, camera left follows74px; Shatal faces west and stays. Original final1030/1034 Domino absent, failed45.99 matches rejected. No extra reactions, combat or spy identity invented.",
                  "column_order": "Bounded actual departure closeups960.5/961/961.5/962 prove original Hyoh draws IN FRONT of the column base while crossing, original full-sheet RGB17.66-19.12. No invented foreground column occlusion. Evidence7960407-column-ownership-closeup.jpg.",
                  "music": "Existing400206 la206_town_bord1.acb initially (895.231 score0.975 bank23.86), switches to400307 la307_dungeon_castle1.acb around919.43 on entrance after ??? line. New windows919.8/922.4 scores0.952/0.970 at0.37/2.97s establish transition. Query916.2 spans cue boundary and is not treated as a clean cue match. Castle continues through threat and after exit,951.188/1007.144/1030 scores0.953/0.942/0.961 with native loop progression. Existing working banks unchanged. Reports scene-7960407-audio-source.json and scene-7960407-audio-transition-source.json.",
                  "evidence": ["Temporary/story-scene-planning/7960407-action-source.jpg", "Temporary/story-scene-planning/scene-7960407-dialogue-source.jpg", "Temporary/story-scene-planning/7960407-column-ownership-closeup.jpg", "build/release/beta/r55/scene-7960407-camera-source.json", "build/release/beta/r55/scene-7960407-actor-source.json", "build/release/beta/r55/scene-7960407-inspection-source.json", "build/release/beta/r55/scene-7960407-startled-source.json"],
                  "termination": "Standard native dialogue, full-world final hold after Domino exits, normal final fade/op24/op67/op4/op92 completion."}
    commit_scene(scene, script, room=6, dimensions=[22, 24], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Warning authored with23 exact pages, registered three74px pans, whole search-room artwork, original inspection/startled poses and Hyoh entrance/departure, source-confirmed town-to-castle cue.", camera_target=[928, 605])


def suspect_sparks_asset():
    import recreate_story_scenes as r
    path = ROOT/"data/events/art/7960501-white-shove-sparks-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 1).astype(np.uint8))
    groups = [[1, 13, 22, 28, 39], [3, 12, 20, 29, 42], [4, 17, 21, 32, 40], [6, 16, 24, 31, 41]]
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "alpha_threshold": 1,
             "frame_count": 4, "frame_component_groups": groups, "components": {str(i): stats[i].tolist() for group in groups for i in group},
             "frame_size": [160, 128], "content_size": [136, 104], "normalization": "uniform", "alignment": "center", "frame_ticks": 3,
             "ownership": "Four complete sparse five-fleck constellations, owned by reviewed2D component identities and associated tiny nearby halo fragments. Every detached point belongs to its full constellation. No row/column/grid/gap partition. Complete whole effect normalizes to about128x104 with3-5px points, matching source2-3px glints across85x70source area.",
             "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:1083.5",
                            "generation": "All four motion phases generated together in one native Codex CLI imagegen call. Earlier whole four-frame generation had oversized points and was rejected before integration, then entire action regenerated once. Both native sources retained, no individual frame calls.",
                            "generation_report": "build/release/beta/r55/scene-7960501-white-sparks-generation.json",
                            "source_geometry": "Actual bright source components near178.8,202.6;235.3,206.7;152.7,254.3;158,257.5;237.3,271.7. Frame1083.5 camera origin370, effect bounding center195,607 in wholeworld. Floor diamond207,319 is excluded from effect identity.",
                            "limitations": "Generated source adaptation. Final fade is grayer/more opaque than actual pale alpha fade; retained honestly, brief3tick phases. Not archive-original pixels."}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    return asset


def native_suspect(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960501")
    path = ROOT/"data/events/art/7960501-aldore-cross-corridors-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Complete connected white Aldore northern corridor, first crossing, south branch and lower crossing generated after established missing297961 family negative Data dump lookup. Final third whole-map call uses a registered complete original-camera guide, preserves source geometry closely; first two whole calls rejected, all sources/history retained. Whole410x1138 ->640x1704, no row/column/grid/gap partitions, trims, splices or regional scaling. Actual source comparison corrects an earlier mistaken lower-wall-inset target: floor starts at source370 in695-origin view, native1594, final1593; first diamond at source255.719 in270-origin view, native787, final782. Residual first-floor4px, side-void7px, corridor-left5px deviations. Source actors/camera unchanged. Reports scene-7960501-generated-corridors.json and scene-7960501-geometry-interpretation-source.json."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960501_cross_corridors.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    sparks = suspect_sparks_asset()
    scene["animation_assets"] = {"white_shove": sparks}
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    guards = [(200002, "north-left", 145, 313, 0), (200003, "north-right", 208, 332, 0),
              (200004, "west-upper", 96, 390, 3), (200005, "west-middle", 59, 448, 3), (200006, "west-lower", 96, 507, 3),
              (200007, "east-upper", 282, 410, 2), (200008, "east-middle", 319, 468, 2), (200009, "east-lower", 245, 526, 2),
              (200010, "south", 170, 603, 1)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 40)}]
    for eid, name, x, y, direction in guards:
        start = [x, 245 if eid == 200002 else 264] if eid in (200002, 200003) else [-90, y] if name.startswith("west") else [510, y] if name.startswith("east") else [170, 750]
        native_actors.append({"event_id": eid, "npc_id": 200100400, "xy": xy(*start), "initial_visible": False})
    def graphic(eid, name, position, size, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000", **image}})
    poses = json.loads((ROOT/"build/release/beta/r55/scene-7960501-original-poses-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key, camera in [(200011, "prone-soldier", 386), (200012, "shatal-crouch", 386), (200013, "soldier-recovering", 463), (200014, "soldier-accusing", 463)]:
        info = poses[key]
        file = ROOT/f"data/events/art/7960501-{key}-original.png"
        graphic(eid, f"scene_7960501_{key}.png", info[f"native_xy_at_camera{camera}"], info["size"],
                source=file.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                provenance=f"Original recording8pQHmqu6Lxo:{info['source_seconds']}, complete {key} body, all limbs/hair/helmet and own shadow, whole2D temporal ownership against vacated registered original floor. Unrelated grout excluded, own safe bounds. No row/column/grid/gap separation. Exact source pose/clean time/translation/hash in scene-7960501-original-poses-source.json. The guard recovers and accuses, not a permanent dead soldier.")
    graphic(200015, "scene_7960501_shatal_alert.png", [xy(196, 466)[0]-24, xy(196, 466)[1]-25], [49, 51],
            source="data/events/art/7910608-commander-exclamation-original.png", sha256="69511f86ea72db2925aee4256ed05b970c2e0778036dc16fd78eefc7e798d35e",
            provenance="Complete original closed red!/white balloon from1x7O4LM1lUY:4395.56 reused whole for Shatal's source1044 encirclement alert. Source white interior centroid196.1,196.7 at270 camera origin; no glyph or row/column/grid/gap separation.")
    for index in range(4):
        point = xy(195, 607)
        graphic(200016+index, f"scene_7960501_white_flecks_{index}.png", [point[0]-80, point[1]-64], [160, 128],
                generated_frame={"animation": "white_shove", "index": index}, sha256=sparks["native_frame_sha256"][index])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.add(87)
    script.face(200001, 0)
    script.pause(30)
    script.camera(812, 696, 1, wait=False)
    script.move(200001, *xy(170, 138), 2)
    script.camera(812, 936, 2, wait=False)
    script.move(200001, *xy(170, 298), 2)
    for eid, name, x, y, direction in guards:
        script.visible(eid, True)
        script.move(eid, *xy(x, y), 4, wait=False)
    script.camera(812, 1009, 2, wait=False)
    script.move(200001, *xy(170, 487), 2)
    for eid, name, x, y, direction in guards:
        script.face(eid, direction, wait=False)
    script.visible(200015, True)
    script.music(value["resource_evidence"]["400304"]["catalog_row"]["pJ56sAEo"])
    script.pause(45)
    script.visible(200015, False)
    script.face(200001, 1)
    script.say(0)
    script.say(1)
    script.move(200010, *xy(170, 584), 3)
    script.face(200001, 0)
    for page in range(2, 5):
        script.say(page)
    for eid, name, x, y, direction in guards:
        target = [x, y+20] if name.startswith("north") else [x+19, y] if name.startswith("west") else [x-19, y] if name.startswith("east") else [170, 565]
        script.move(eid, *xy(*target), 3, wait=False)
    script.add(1)
    script.say(5)
    script.say(6)
    script.camera(812, 1183, 4, wait=False)
    script.move(200001, *xy(170, 700), 5, wait=False)
    script.move(200010, *xy(133, 599), 6, wait=False)
    script.pause(20)
    for index in range(4):
        script.visible(200016+index, True)
        script.pause(3)
        script.visible(200016+index, False)
    script.visible(200010, False)
    script.visible(200011, True)
    for eid in range(200002, 200010):
        script.face(eid, 0, wait=False)
    script.add(1)
    script.visible(200001, False)
    script.visible(200012, True)
    script.pause(15)
    script.visible(200012, False)
    script.visible(200001, True)
    script.face(200001, 0)
    script.pause(15)
    script.face(200001, 1)
    script.say(7)
    script.camera(812, 1298, 3, wait=False)
    script.move(200001, *xy(170, 710), 2)
    script.face(200001, 1)
    script.visible(200011, False)
    script.visible(200013, True)
    script.say(8)
    script.visible(200013, False)
    script.visible(200014, True)
    script.say(9)
    script.visible(200014, False)
    script.move(200010, *xy(133, 608), 0)
    script.visible(200010, True)
    script.face(200010, 0, wait=False)
    script.move(200001, *xy(170, 1220), 6, wait=False)
    script.move(200006, *xy(170, 1240), 5, wait=False)
    script.move(200009, *xy(208, 1240), 5, wait=False)
    script.camera(812, 1645, 5)
    script.pause(30)
    script.move(200010, *xy(133, 744), 3)
    script.visible(200001, False)
    script.say(10)
    script.move(200010, *xy(189, 974), 4)
    script.move(200010, *xy(189, 1240), 5)
    script.visible(200010, False)
    script.visible(200006, False)
    script.visible(200009, False)
    script.pause(30)
    pages = [("Shatal", "Huh? What?", 1049.625),
             ("Shatal", "A surprise? For me? But it's not my birthday today...", 1055.25),
             ("Aldore Soldier", "Soldier Shatal. You are being detained on suspicion of being a spy.", 1060.75),
             ("Aldore Soldier", "Several eyewitnesses have reported your odd behavior. We're going to have to detain you.", 1067.375),
             ("Shatal", "M-me!? A spy!? This is a mistake!", 1072.375),
             ("Shatal", "Whoa, whoa, whoa! Calm down, guys! I'm sure we can work something out...", 1079.25),
             ("Aldore Soldier", "Detain him!", 1082.125), ("Shatal", "Hold up!", 1088.75),
             ("Shatal", "Umm... What...?", 1094.625),
             ("Aldore Soldier", "He attacked us! I knew it! No doubt he's the spy! Get him!", 1100.375),
             ("Shatal", "Oh, come on!", 1104.125)]
    identities = {"Shatal": "100015300", "Aldore Soldier": "200100400"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "complete connected northern hall, encirclement crossing and southern escape corridor", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 640, 1704], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:1036.125-1110", "dialogue": "Eleven exact original English pages, canonical Shatal/Soldier tellers. Separate nine soldier events, no merged group actor or invented spy evidence/battle rules.",
                  "map": art_source,
                  "camera": "All original camera observations in one410x1138 world. Source initial fade->1038 moves south61;1038->1040 south160;1040->1044 south49; detain->1084 south116;1088->1094 south77;1101->1103 south232. Accusation origin270, first escape386, recovery463, final695. Repeated soldiers and tiles produced false zero SIFT matches, explicitly rejected; masked neutral floor/wall edge correlation resolves shifts with0.85-0.99 overlap. Native cameras605,696,936,1009,1183,1298,1645, all x812.20x41 blank native canvas covers max1645+692.5 at documented1385 baseline,1136reference; actual Android framing pending.",
                  "guard_formation": "Nine original400 soldiers, six on side arms, two north and one south. Accusation-view cells145,43 and208,62 south;96,120/59,178/96,237 east;282,140/319,198/245,256 west;170,333 north. Shatal170,217, north for first two pages then south for accusation. Original400 front fits16.76/17.84 versus41020.32/20.62;400 southguard333->314->295 fits17.83/16.48/16.93, original matching canonical Soldier master retained throughout. Small east-facing alternate410 fit differences are not used to invent an officer in this soldier-only group. North pair closes20south, sides close19inward, south closes19twice before Detain.",
                  "shove": "Shatal runs SOUTH through lower guard after Detain, camera follows116sourcepx. Lower guard shifts left37 and southward as contact occurs, sparse original white flecks are generated as one complete four-frame action after one negative Data dump lookup. Actual source particle bounds152..237,202..272 at370 camera origin give effect center195,607 in wholeworld. Prone original body1084 appears at695,988 native. Shatal's brief complete original crouch at753,1110 then normal south stance and north Hold up. No red blade, battle damage, kill or reward invented.",
                  "recovery": "The plan's permanent prone interpretation is wrong. Source1094 shows guard kneeling/getting up, source1100 standing with arms folded/raised accusing Shatal. Both COMPLETE original bodies are source-owned against vacated1083.25 background registered-113px, hashes and bounds retained. No rifle is visible in that pose and none is added. Original guard is restored for southward pursuit after his line, not left dead. Shatal advances10sourcepx during additional77px camera follow and turns north toward recovering guard.",
                  "pursuit": "After accusation Shatal exits SOUTH beyond visible lower hub before final Oh come on! page. Two closest side guards follow first; recovered guard remains visible at source1104 cell133,49 south (RGB18.64) then1106 cell189,279 south-walk (RGB20.62), source1108 absent. Other five survivors remain above the camera, no unobserved extra pursuit route asserted. Final camera holds lower hub while pursuers leave. Source original NPC walk sheets reused whole, no invented masters or costume sheets.",
                  "music": "Opening is SILENT:1036.5 query RMS1.65e-7,1038.5 exact zero, constant queries rejected. Standard native op87 stops prior BGM. Existing400304 la304_dungeon_tower1.acb begins at encirclement/red! about1044.07;1046.456/1070.562/1094.669 scores0.945/0.979/0.951 at2.39/26.49/50.18s, with source script progression.1043.8 straddling onset is not a clean match. Working banks unchanged. Reports scene-7960501-intro-audio-source.json and scene-7960501-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/7960501-action-source.jpg", "Temporary/story-scene-planning/7960501-shove-closeup-source.jpg", "Temporary/story-scene-planning/7960501-registered-complete-map-guide.png", "build/release/beta/r55/scene-7960501-camera-geometry-source.json", "build/release/beta/r55/scene-7960501-final-pan-source.json", "build/release/beta/r55/scene-7960501-guard-source.json", "build/release/beta/r55/scene-7960501-south-guard-source.json", "build/release/beta/r55/scene-7960501-guard-recovery-source.json", "build/release/beta/r55/scene-7960501-visible-pursuers-source.json", "build/release/beta/r55/scene-7960501-original-poses-source.json"],
                  "termination": "Native blank dialogue framing stays through camera/entrance motion as source. Standard op8 dialogue, final fade/op24/op67/op4/op92, no combat shortcut."}
    commit_scene(scene, script, room=7, dimensions=[20, 41], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Suspect authored with11 exact pages, nine individual original soldiers and silent approach, source encirclement cue, complete original prone/crouch/recovery/accusation poses, south escape through registered connected corridors.")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960501")
        target["plan"]["storyboard"][2]["action"] = "Shatal shoves the lower guard aside while escaping south; the guard recovers from prone to kneeling and accusing, then pursues."
        r.save_source(current)


def native_stalemate(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960507")
    office = ROOT/"data/events/art/7960507-stalemate-office-background.png"
    memory = ROOT/"data/events/art/7960407-search-room-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Complete closed-door white office generated through Codex CLI native imagegen from registered595x720 observed-world guide, normalized intact929x1078. Second whole generation corrects first guide's omitted visible lower entry floor, desk bases/vents and full narrow southern exit. Native first-generation/history retained as rejected, not integrated. Camera origins1116[0,0]FULL720,1122[0,45],1138[88,45],1145andlater[185,45]world443. Unobserved lower-right outside every source viewport remains black, not invented room geometry. Missing297961 family negative Data dump evidence reused without repeat search. No row/column/grid/gap separation, regional scaling, trim or splice. Scene-7960507-generated-office.json retains native source, prompt, hash and minor regularized detail/smoother shading, lower-right black boundary6pxleft/2pxup residual."
    memory_source = "Reuse accepted complete7960407 Warning search-room background for the actual one-page source1157-1161 memory. Same whole756x1078 original adaptation, shifted1308nativepx to separate environment under source-white hold. No new generated room or invented flashback scene."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": proof}
                for path, name, proof in [(office, "scene_7960507_office.png", art_source), (memory, "scene_7960507_warning_memory.png", memory_source)]]
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    def mx(x, y):
        return [round(1800+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(171, 242)},
                     {"event_id": 200002, "npc_id": 100006800, "xy": xy(430, 320)},
                     {"event_id": 200003, "npc_id": 100015300, "xy": mx(245, 334), "initial_visible": False},
                     {"event_id": 200004, "npc_id": 100015400, "xy": mx(263, 275), "initial_visible": False},
                     {"event_id": 200005, "npc_id": 100006800, "xy": mx(133, 295), "initial_visible": False}]
    poses = json.loads((ROOT/"build/release/beta/r55/scene-7960507-original-poses-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key in [(200006, "shatal-fear"), (200007, "shatal-cowering"), (200008, "shatal-kneeling"), (200009, "question"), (200010, "shatal-thinking")]:
        info = poses[key]
        path = ROOT/f"data/events/art/7960507-{key}-original.png"
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": info["native_xy"],
            "image": {"atlas_id": 30000+eid-200000, "name": f"scene_7960507_{key}.png", "source": path.relative_to(ROOT).as_posix(),
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "provenance": f"Original recording8pQHmqu6Lxo:{info['source_seconds']}, complete source-owned {key}. Vacated registered original background{info['clean_seconds']}, translation{info['clean_translation']}; original colors and full body/hair/arms/boots/shadow retained. Question balloon includes complete closed contour and original white interior. Whole2D ownership and safe own bounds, no row/column/grid/gap partition. Native whole-object aspect640/410,1.497. Exact hashes/bounds/ownership in scene-7960507-original-poses-source.json.",
                      "event_fields": [*info["size"], 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400317"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 0, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2, wait=False)
    script.face(200004, 2, wait=False)
    script.face(200005, 3)
    script.camera(812, 672, 2, wait=False)
    script.move(200001, *xy(170, 320), 2)
    script.window(True)
    script.say(0)
    script.say(1)
    script.visible(200001, False)
    script.visible(200010, True)
    script.say(2)
    script.add(87)
    script.visible(200010, False)
    script.visible(200001, True)
    script.camera(949, 672, 2, wait=False)
    script.move(200001, *xy(285, 320), 2)
    script.face(200001, 3)
    script.say(3)
    script.camera(1101, 672, 2, wait=False)
    script.move(200001, *xy(402, 320), 2)
    script.face(200001, 3)
    script.say(4)
    script.music(value["resource_evidence"]["400304"]["catalog_row"]["pJ56sAEo"])
    script.visible(200001, False)
    script.visible(200006, True)
    script.say(5)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.visible(200006, False)
    script.visible(200002, False)
    for eid in (200003, 200004, 200005):
        script.visible(eid, True)
    script.camera(2120, 605)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.say(6)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    for eid in (200003, 200004, 200005):
        script.visible(eid, False)
    script.visible(200006, True)
    script.visible(200002, True)
    script.camera(1101, 672)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.say(7)
    script.say(8)
    script.visible(200006, False)
    script.visible(200007, True)
    for page in (9, 10, 11):
        script.say(page)
    script.face(200002, 0)
    script.say(12)
    script.move(200002, *xy(430, 369), 2)
    script.add(87)
    script.move(200002, *xy(430, 540), 2)
    script.visible(200002, False)
    script.pause(90)
    script.visible(200009, True)
    script.pause(90)
    script.visible(200009, False)
    script.visible(200007, False)
    script.visible(200008, True)
    script.say(13)
    pages = [("Shatal", "Managed to shake them off somehow, but... I think I'm in deep trouble this time.", 1122),
             ("Shatal", "Maybe I should've just let them catch me and then talked my way out...", 1125.75),
             ("Shatal", "...Nah. I know how this army works. I would've been thrown in front of the firing squad without a fair trial.", 1134.375),
             ("Shatal", "Anyway, for now, I need to make sure no one finds me...", 1138.125),
             ("Shatal", "Ouch! Sorry about that. Excuse me...", 1145.25),
             ("Shatal", "Wait... Yikes! A-aren't you...Hyoh of the Delta Star!?", 1152),
             ("Hyoh", "The emperor's command was to kill on sight.", 1160.25),
             ("Shatal", "I'm done for...", 1168), ("Hyoh", "Hey, you.", 1170.875),
             ("Shatal", "Aaahh! I have a last wish! After I die, do not, I repeat, do not let anyone look under my bed!", 1177.25),
             ("Hyoh", "Quiet. Do you really want to die so badly?", 1182.25), ("Shatal", "Of course not!!", 1185),
             ("Hyoh", "Then shut your trap and follow me. You'll be caught before long if you stay here.", 1191.875),
             ("Shatal", "Wait... So I-I'm alive?", 1212.625)]
    identities = {"Shatal": "100015300", "Hyoh": "100006800", "Domino": "100015400"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "complete closed-door bookcase office", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 929, 1078], "translation": [492, 37], "scale_percent": 100, "layer": 1}]},
               {"name": "complete reused Warning memory room", "texture": textures[1]["sha256"], "provenance": memory_source,
                "parts": [{"rectangle": [0, 0, 756, 1078], "translation": [1800, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:1110-1216, actual office begins about1115;1110.5/1113 are preceding corridor stage-completion carryover, not a second office or duplicated new scene.",
                  "dialogue": "Fourteen exact original English pages, original canonical Shatal and Hyoh master tellers. Domino is visibly present only in actual memory, original canonical sheet retained.",
                  "map": art_source, "memory": memory_source,
                  "camera": "Source registration:1116origin0,0;1122origin0,45;1138origin88,45;1145andlater185,45. Original source pixel aspect retained x640/410,y1.497 with0pxbar, native origin492,37. Cameras812605->812672->949672->1101672, flashback2120605 and return1101672. Complete environments separate within45x24 blank native canvas, source art and actors unchanged. Known640x1136reference/640x1385authored portrait baseline covered; actual Android framing pending.",
                  "poses": "Opening original South stance walks down78sourcepx. Two pages normal, then complete original folded-arm thinking pose for firing-squad reflection. Shatal walks EAST with camera first88then97sourcepx, pauses before bumping stationary West-facing Hyoh. After apology, original fear/appeasing pose recoils West, held through recognition and return from memory. All special bodies recovered directly from complete original temporal silhouettes, not generated characters. Thinking uses vacated1138 registered+88x, fear uses1145samecamera, cower/kneel use vacated1138registered-97x. Earlier1152clean overlaps left of cower and was rejected;1116thinkingclean has wall-line residual, rejected. No unrelated architecture retained in final whole body ownership.",
                  "flashback": "Source1154-1156 WHITE fade into actual Warning location, one kill-on-sight page1160.25 with Hyoh133295East, Domino263275West, Shatal245334West in old left view. Source1162-1164 WHITE return to office. Pinned native op14 whiteout/whitein waitTrue, all actor/camera changes under opaque white holds. Music400304 continues through memory, no invented extra cue restart.",
                  "cower": "Source1171fear ->1171.25alreadycurledprone is a direct original pose change. No Hyoh strike, red blade, damage, battle or invented fall animation. Original complete cowering body before bed-wish page, original Hyoh turnsSouth before follow line and walks SOUTH between desks, never opens or enters closed north door. Shatal remains curled while Hyoh leaves, whole original question balloon1206, then complete original kneeling body1212.625 for alive page. No premature standing or permanent prone ending.",
                  "music": "Silent PCM confirms existing400317 opening1117score0.973offset6.61 and1125.15score0.964offset14.76. It fades to zero before contact:1140/1142/1144exactzero, so standard op87 precedes eastward approach. Existing400304 starts about1148.4after apology:1149score0.730offset0.61,1153.890offset4.61,1165.962offset16.59,1174.971offset25.57.1185/1191queries progressively affected by late fade, then1198/1200/1204/1208/1210/1212/1214zero.1202/1206isolated nonmusic reaction sounds have no bank match in bounded56candidate scan, not a new guessed BGM. Native op87 during Hyoh departure. Reports scene-7960507-audio-source.json, transitions-audio-source.json, late-cue-audio-source.json, audio-levels-source.json. Existing working banks untouched.",
                  "evidence": ["Temporary/story-scene-planning/7960507-action-source.jpg", "Temporary/story-scene-planning/7960507-memory-transition-source.jpg", "Temporary/story-scene-planning/7960507-cower-transition-source.jpg", "Temporary/story-scene-planning/7960507-registered-complete-office-guide.png", "build/release/beta/r55/scene-7960507-camera-source.json", "build/release/beta/r55/scene-7960507-camera-wall-source.json", "build/release/beta/r55/scene-7960507-actor-source.json", "build/release/beta/r55/scene-7960507-original-poses-source.json"],
                  "termination": "Standard native op8 pages and normal op24/op67/op4/op92 completion. No tests or playback pass claimed."}
    commit_scene(scene, script, room=8, dimensions=[45, 24], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Stalemate authored with14 exact pages, original thinking/fear/cower/kneeling/question poses, two source silent pauses, eastward contact, actual white Warning flashback and south Hyoh exit.")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960507")
        target["plan"]["storyboard"] = [{"order": 1, "action": "Shatal walks down, pauses normal then folded-arm thinking, walks east with two camera pans and bumps stationary Hyoh."},
            {"order": 2, "action": "Shatal recoils into fear pose. White flashback shows original Warning location with Domino, Hyoh and Shatal for kill-on-sight page, then white return."},
            {"order": 3, "action": "Shatal cowers without an attack. Hyoh turns and exits south between desks. Whole question balloon, then Shatal kneels for alive reaction. Closed north door stays closed."}]
        target["plan"]["camera_plan"] = "Down45sourcepx, east88then97px, white cut to Warning left-view and return; hold office after Hyoh's south exit."
        target["plan"]["effect_plan"] = ["Actual white memory transitions and original whole question balloon. Direct source pose change, no physical knockdown or unobserved swing."]
        r.save_source(current)


def native_calm_swordsman(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960601")
    path = ROOT/"data/events/art/7960601-calm-forest-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Complete forest route generated in ONE Codex CLI native imagegen call from registered410x637 original guide,1222.875origin0,0 and1275.125origin0,194. Missing297961 family established negative Data dump lookup reused. Whole640x954 normalization at x640/410,y1.497, no crop/splice/regional scaling or row/column/grid/gap separation. Complete upper-left canopy/trunks/roots/log/rocks and giant right tree canopy/trunk/ground shadow retained. No generated figures. Minor terrain detail differences/narrow dark edge strips in scene-7960601-generated-forest.json; not exact archive pixels."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960601_forest.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(341, 180), "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100006800, "xy": xy(263, 148)}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.music(value["resource_evidence"]["400322"]["catalog_row"]["pJ56sAEo"])
    script.move(200002, *xy(263, 188), 2)
    script.visible(200001, True)
    script.move(200001, *xy(341, 217), 2, wait=False)
    script.move(200002, *xy(199, 198), 2)
    script.move(200001, *xy(226, 217), 2, wait=False)
    script.move(200002, *xy(115, 237), 2)
    script.face(200001, 2, wait=False)
    script.face(200002, 3)
    script.window(True)
    for page in range(5):
        script.say(page)
    script.move(200001, *xy(189, 217), 2)
    script.face(200001, 2)
    script.say(5)
    script.music(value["resource_evidence"]["400308"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 0)
    script.say(6)
    script.say(7)
    script.face(200001, 1, wait=False)
    script.face(200002, 0)
    script.say(8)
    script.move(200002, *xy(115, 565), 3)
    script.face(200001, 2)
    script.say(9)
    script.music(value["resource_evidence"]["400302"]["catalog_row"]["pJ56sAEo"])
    script.camera(812, 895, 3, wait=False)
    script.move(200001, *xy(115, 411), 3)
    script.face(200001, 0)
    script.say(10)
    script.move(200002, *xy(115, 730), 3)
    script.visible(200002, False)
    script.say(11)
    script.move(200001, *xy(115, 450), 2)
    script.face(200001, 0)
    script.say(12)
    script.say(13)
    script.move(200001, *xy(115, 750), 4)
    script.visible(200001, False)
    pages = [("Shatal", "Excuse me, Mr. Hyoh of the Delta Star, but...", 1222.875),
             ("Shatal", "Weren't you all like...", 1227.625),
             ("Shatal", '\"I\'m gonna kill the spy!\" or whatever?', 1232.25),
             ("Shatal", "Why would you help me? Everyone thinks I'm the spy.", 1236.25),
             ("Hyoh", "The one I'm going to kill is the real spy, not you.", 1240.375),
             ("Shatal", "S-so that means...you don't suspect me?", 1245.75),
             ("Shatal", "I'm so touched!", 1253.125),
             ("Shatal", "Oh man! I had no idea how good it feels to be trusted by another person!", 1259.125),
             ("Shatal", "I think I'm gonna cry... *Sniff!* Uh-oh, my nose is starting to run.", 1266.375),
             ("Shatal", "Do you have a handkerchief?", 1270.875),
             ("Shatal", "Hey, wait up! Where are you going?", 1275.125),
             ("Hyoh", "To where the real spy is, like I just said.", 1280.5),
             ("Shatal", "Huh? You already know who it is?", 1283.125),
             ("Shatal", "Wait for me! I'm coming too!", 1286.875)]
    identities = {"Shatal": "100015300", "Hyoh": "100006800"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "complete forest route with full southern tree", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 640, 954], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:1216-1292", "dialogue": "Fourteen exact original English pages, canonical master tellers, source quoted threat and literal *Sniff!* retained.", "map": art_source,
                  "motion": "Only complete original100015300/100006800 normal16-pose NPC sheets. Source1216.5Hyoh263148South,1217at263188,1218at199198West, final115237East. Shatal first recorded faded body341180, then1218at310217West, final226217West. First five pages hold. Shatal stepsWest37to189217 for suspicion question, turnsSouth for touched/trusted, North for cry while Hyoh turnsSouth, West for handkerchief. Original NPC fitting12.9-20.8RGB on clear frames, no generated emotional figures or invented handkerchief item.",
                  "departure": "Hyoh walks SOUTH before handkerchief page, source1268stillvisible low then1269absent beneath dialogue viewport. After page, camera pans SOUTH194sourcepx with Shatal followingWest74andSouth194 to115411 wholeworld, while Hyoh115565 appears near bottom (source1273/1275view cell115371). Hyoh continuesSouth offscreen before his reply1280.5, correctly spoken offscreen through canonical teller. Shatal advancesSouth39to115450 for final questions, holds, then followsSouth and disappears. Not a northern exit or leader-follow camera after he disappears.",
                  "camera": "Static first view, source1272dy-156.53,1273andlaterdy-194, actual final full pan194, no horizontal displacement. Strong SIFT75/131 and93/159inliers versus first view; full camera proof scene-7960601-camera-source.json. Native cameras812605->812895 with source art/actors fixed.20x28 blank native canvas covers895+692.5 and1385floor; known640x1136reference/640x1385portrait baseline, actual Android framing pending. Direct full1218original frame proves blank blue cinema window is already present from entry, so cinema remains ON throughout. Earlier force-off inference from cropped controls was incorrect and removed. First accepted640x954 whole forest restored exactly; unnecessary second generation's inferred bottom83px is rejected, history retained, never integrated.",
                  "music": "Existing400322 beginning1220score0.544offset3.84 and1235.876offset18.84. Existing400308 starts about1249.95 on touched reaction:1251.5score.924offset1.55,1252.938offset2.06,1265.790offset15.03. Existing400302 starts about1271.8on chase:1273.895offset1.21,1276.35.890offset4.56,1285.921offset13.19. All three prefetched banks actually confirmed with progressing source offsets. No bank replacement, invented seek or generic single forest cue. Evidence scene-7960601-audio-source.json and cues-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7960601-dialogue-source.jpg", "Temporary/story-scene-planning/7960601-action-source.jpg", "Temporary/story-scene-planning/7960601-path-source.jpg", "build/release/beta/r55/scene-7960601-actor-source.json", "build/release/beta/r55/scene-7960601-entry-exit-source.json"],
                  "termination": "Original cinema/dialogue framing and normal native op8/op24/op67/op4/op92 completion; no gameplay or playback tests claimed."}
    commit_scene(scene, script, room=9, dimensions=[20, 28], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Calm Swordsman authored with14 exact pages, complete original NPC walks/turns, three PCM-confirmed cues, south camera chase and offscreen Hyoh reply.")


def culprit_cavern_asset():
    import recreate_story_scenes as r
    path = ROOT/"data/events/art/7960608-scrolling-cavern-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, centers = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    selected = sorted([i for i in range(1, len(stats)) if stats[i, 4] > 100000], key=lambda i: centers[i, 0])
    if len(selected) != 4:
        raise ValueError("The entire cavern motion needs four complete independently owned fields")
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
             "alpha_threshold": 32, "ownership_rgb_max": 256, "ownership_alpha": 255,
             "frame_count": 4, "frame_component_groups": [[i] for i in selected],
             "components": {str(i): stats[i].tolist() for i in selected},
             "frame_size": [720, 1520], "content_size": [720, 1520], "alignment": "center", "normalization": "stretch", "frame_ticks": 8,
             "ownership": "Four COMPLETE connected cavern-wall paintings, reviewed2D component identity/centroids in phase order. Entire original fields with nearby detached alpha detail, no row/column/grid/gap cuts. Raw partial alpha is explicitly normalized to original source opaque wall via supported ownership_alpha255 after2D selection, never altering the canonical source. Whole-field native dimensions/padding cover the viewport despite several-pixel raw extent variations; source actors/platform remain independently fixed.",
             "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:1461.875-1653",
                            "generation": "All four complete UPWARD wall phases generated together in ONE native Codex CLI imagegen call. Two earlier whole-action calls with incorrectly inferred DOWN direction retained rejected, never integrated. Direct source1470->1470.125/1470.25correlations.994408/.994342prove upward-27/-54sourcepx, about216px/sec. Opaque original wall supplies opacity proof. Existing complete2D exporter normalizes bounds/opacity, canonical source untouched.",
                            "generation_report": "build/release/beta/r55/scene-7960608-generated-cavern-animation.json",
                            "timing": "Raw upward marks move18-37px/phase, meanabout25. Native whole-field scale1520/838 yieldsabout45px/phase.8ticks approximates original216sourcepx/sec*1.497=323nativepx/sec. Source direction/speed measured, raw unequal steps remain;100sourcepxartisticcycle is not asserted as original texture period.",
                            "limitations": "Generated approximate blurred wall, not archive-original fields. Unequal cloud increments and fourth-to-first reset may remain visible. This does not animate or displace the separate original-source-registered elevator foreground. No gameplay tests/playback pass claimed."}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    asset["native_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames)).hexdigest()
    return asset


def native_trap_set(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960606")
    specifications = [("7960606-sunlit-approach-background.png", "scene_7960606_approach.png", [640, 1403], [492, 37],
                       "approved_offline_adaptation, user-authorized2026-12-16. Complete sunlit forest approach generated ONE Codex CLI native imagegen call from original registered410x937 guide,1300.375clearing at0,0 and1295FULL720entry at0,217. Whole640x1403 normalization x640/410,y1.497, lower winding path/canopies/roots/rocks intact. Established missing297961 negative Data dump evidence reused. Minor terrain-texture/detail differences and thin dark side margins recorded scene-7960606-generated-approach.json. No row/column/grid/gap separation, trimming/splicing/regional scaling."),
                      ("7960606-rocky-shaft-background.png", "scene_7960606_shaft.png", [640, 1078], [1800, 37],
                       "approved_offline_adaptation, user-authorized2026-12-16. Complete stationary copper runged shaft, black void, jagged rocky shelf and lower teal forest generated ONE separate Codex CLI native imagegen call from original1420FULL720control view,1455empty shelf restoration detail. Whole640x1078 normalization. No invented elevator platform or shaft motion: same-camera source1420/1423/1445/1455correlations prove the scenery stays fixed. Family negative Data dump evidence reused, minor rock/foliage texture differences in scene-7960606-generated-shaft.json. No row/column/grid/gap separation.")]
    textures, objects = [], []
    for file, name, size, origin, proof in specifications:
        path = ROOT/"data/events/art"/file
        texture = {"path": path.relative_to(ROOT).as_posix(), "name": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": proof}
        textures.append(texture)
        objects.append({"name": name, "texture": texture["sha256"], "provenance": proof,
                        "parts": [{"rectangle": [0, 0, *size], "translation": origin, "scale_percent": 100, "layer": 1}]})
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    def sx(x, y):
        return [round(1800+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 608)},
                     {"event_id": 200002, "npc_id": 100006800, "xy": xy(208, 453)},
                     {"event_id": 200003, "npc_id": 100015300, "xy": sx(152, 353), "initial_visible": False},
                     {"event_id": 200004, "npc_id": 100006800, "xy": sx(189, 295), "initial_visible": False}]
    # Signed original page UVY cancels the North row to hold the source South pose.
    airborne = struct.pack(">hhBBBBBBB", 0, -58, 0, 1, 0, 0, 2, 0, 0).hex()
    for eid, npc, position in [(200005, 100015300, sx(152, 334)), (200006, 100006800, sx(152, 295))]:
        native_actors.append({"event_id": eid, "npc_id": npc, "xy": position, "initial_visible": False,
                              "npc_image_settings_hex": airborne})
    poses = json.loads((ROOT/"build/release/beta/r55/scene-7960606-shaded-poses-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key, offset in [(200010, "shatal-north-shade", 0), (200011, "shatal-north-shade", 59),
                             (200012, "shatal-east-shade", 0), (200013, "shatal-folded-shade", 0),
                             (200014, "shatal-north-shade", -58), (200015, "hyoh-north-shade", 0), (200016, "hyoh-west-shade", 0)]:
        info = poses[key]
        path = ROOT/f"data/events/art/7960606-{key}-original.png"
        position = [info["native_xy"][0], info["native_xy"][1]+round(offset*1.497)]
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": f"scene_7960606_{eid}_{key}.png", "source": path.relative_to(ROOT).as_posix(),
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "provenance": f"Original recording8pQHmqu6Lxo:{info['source_seconds']} complete {key} against same-camera vacated1415floor. Complete body/hair/arms/boots and own shadow retained, source forest-shaded colors unchanged, no guessed shader or artificial tint. Whole2D silhouette own safe bounds, whole normalization x640/410,y1.497. Native duplicate translated{offset}sourcepx vertically only where original source actor moves. No row/column/grid/gap separation. Scene-7960606-shaded-poses-source.json.",
                      "event_fields": [*info["size"], 0, 0, 0, 0, 100], "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 930])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400206"]["catalog_row"]["pJ56sAEo"])
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    for eid in (200005, 200006):
        script.face(eid, 1, wait=False)
    script.camera(812, 605, 2, wait=False)
    script.move(200001, *xy(170, 294), 2, wait=False)
    script.move(200002, *xy(208, 217), 2)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200010, True)
    script.visible(200015, True)
    script.window(True)
    for page in range(7):
        script.say(page)
    script.visible(200010, False)
    script.move(200001, *xy(170, 294), 0)
    script.visible(200001, True)
    script.move(200001, *xy(170, 353), 2)
    script.visible(200001, False)
    script.visible(200011, True)
    script.visible(200015, False)
    script.visible(200016, True)
    script.say(7)
    script.visible(200016, False)
    script.visible(200015, True)
    script.say(8)
    script.say(9)
    script.visible(200011, False)
    script.move(200001, *xy(170, 353), 0)
    script.visible(200001, True)
    script.move(200001, *xy(170, 236), 2)
    script.visible(200001, False)
    script.visible(200012, True)
    for page in range(10, 17):
        script.say(page)
    script.visible(200012, False)
    script.visible(200013, True)
    script.visible(200015, False)
    script.visible(200016, True)
    script.say(17)
    script.say(18)
    script.visible(200016, False)
    script.move(200002, *xy(208, 217), 0)
    script.visible(200002, True)
    script.move(200002, *xy(208, -100), 2)
    script.visible(200002, False)
    script.visible(200013, False)
    script.visible(200014, True)
    script.say(19)
    script.say(20)
    script.visible(200014, False)
    script.move(200001, *xy(170, 236), 0)
    script.visible(200001, True)
    script.move(200001, *xy(96, 236), 2)
    script.move(200001, *xy(96, -100), 2)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200001, False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.camera(2120, 605)
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400313"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(90)
    script.window(True)
    script.say(21)
    script.say(22)
    script.move(200003, *sx(152, 334), 2)
    for page in (23, 24, 25):
        script.say(page)
    script.move(200004, *sx(152, 295), 2)
    script.face(200004, 0)
    script.say(26)
    script.visible(200004, False)
    script.visible(200006, True)
    script.move(200006, *sx(152, -100), 6)
    script.visible(200006, False)
    script.add(87)
    script.face(200003, 0)
    script.pause(30)
    script.visible(200003, False)
    script.visible(200005, True)
    script.move(200005, *sx(152, -100), 6)
    script.visible(200005, False)
    script.say(27)
    pages = [("Hyoh", "The spy should be just ahead.", 1300.375),
             ("Shatal", "Just ahead... that's the huge elevator that takes us to Crystallis.", 1305),
             ("Shatal", "The spy is affiliated with Crystallis?", 1310.375),
             ("Hyoh", "The spy's target is the elevator.", 1314),
             ("Shatal", "Sorry, I don't follow. Explain like I'm five?", 1321.375),
             ("Hyoh", "There's handover data for Crystallis missions stored in the elevator's starter device.", 1329.5),
             ("Hyoh", "It's supposed to be top-secret info, but I've deliberately leaked out an extraction pass for it.", 1335.375),
             ("Shatal", "What!? That's not good!", 1340.375),
             ("Hyoh", "The pass is a one-time use. It's fine as long as I don't let the spy out of my grip.", 1346.625),
             ("Shatal", "Do you always sound so...bloodthirsty?", 1351.375),
             ("Shatal", "I get it now though. Any unauthorized person trying to extract the data has to be the spy, right?", 1358),
             ("Shatal", "But how can you be so sure the spy will fall for this?", 1362.5),
             ("Hyoh", "Because the Children of Hess want to rescue the Mother of Hess.", 1367.5),
             ("Hyoh", "They should be desperate for the Runferia Castle layout plans contained in this top-secret data.", 1373.25),
             ("Shatal", "Right. That ol' granny's being imprisoned somewhere in there.", 1378.5),
             ("Shatal", "The talk among the troops is that she's probably been abandoned though, since no one's tried to rescue her for a long time.", 1385.875),
             ("Hyoh", "That's the work of the spy as well. They want us to think that way.", 1391.375),
             ("Shatal", "I see...  Pretty clever.", 1395.125),
             ("Shatal", "But this time, that spy's the one letting their guard down.", 1401.5),
             ("Shatal", "Just you wait! I'll be the one to expose your wicked deeds and prove my innocence!", 1406.375),
             ("Shatal", "Hmm? Did he go ahead without me again?", 1413.5),
             ("Shatal", "The elevator's moving...", 1423.125),
             ("Hyoh", "The spy must have moved it to prevent interruptions. Looks like the spy is still here.", 1429.375),
             ("Shatal", "What's the plan? This elevator takes a bit of time to make a round trip.", 1436),
             ("Shatal", "If the spy gets away, we won't have any proof to incriminate them, right?", 1441.375),
             ("Hyoh", "Then we'll just have to give chase now.", 1445.625),
             ("Shatal", "What...", 1448.375),
             ("Shatal", "Wh"+"a"*5+"t!?", 1453.875)]
    identities = {"Shatal": "100015300", "Hyoh": "100006800"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    provenance = {"source": "8pQHmqu6Lxo:1292-1461.875", "dialogue": "Twenty-eight exact original English pages, original canonical Hyoh/Shatal tellers, original one-time pass/information plot only, no new actual reward or elevator mechanic. Last exclamation has five a letters, directly enlarged original1453.875source panel retained.",
                  "scenery": [spec[4] for spec in specifications],
                  "camera": "Two source environments. Forest initial1292.5/1295camera originy217 relative upper clearing1300.375, source affine dy-217.165 and51/118inliers, no horizontal shift. Native812930->812605while pair walks NORTH. Full1295source720 proves cinema-off entry and complete lower route, guide410x937. Forest holds fixed thereafter343/375to348/377inliers. True BLACK cut at1417-1419 to shaft native2120605, first1420full720 control view before dialogue, stationary shaft scenery485/495and286/316inliers from1423to1420/1455. Canvas44x28 covers930+692.5 andknown1385baseline,640x1136reference; actual Android framing pending. No original existing room altered.",
                  "forest": "Hyoh208453andShatal170608 wholeworld at initial lower path, both walkNorth to208217/170294. Source Shatal retreatSouth59to170353 before What?!, then approachNorth117to170236 for I get it, turnsEast, later original folded arms South I see, thenNorth challenge after Hyoh leavesNorth. Whole original forest-shaded North/East/folded Shatal and North/West Hyoh source figures recovered directly against vacated1415samecamera floor, not generated characters or guessed tint/shader. Complete hair/body/arms/boots/shadows, source PNG color unchanged. Normal original sheets used for observed walks. HyohNorth->WestforWhat?!->Northforpass->WestIsee->Northdeparture, Shatal followsWest74thenNorth, source1415/1416path proof. Files scene-7960606-shaded-poses-source.json and vacated-clearing-source.jpg.",
                  "shaft": "Initial original Hyoh189295North andShatal152353North, hero advancesNorth19to152334 before questions. Cylinder/rungs are entirely static; no visible moving platform or invented elevator animation. After chase reply Hyoh walksWEST37to152295 (1445.875cell176295/1446.125cell163295), facesSouth behind Shatal for What..., then launchesNORTH. Shatal turnsSouth, launchesNORTH while retaining original South-facing frame, visible1451.375cell152283RGB16.07 and1451.5cell152237RGB17.47, absent1452. Final Whaaaaat!? is offscreen after both leave.",
                  "launch_reader": "Parent-confirmed pinned original page reader: signed first two shorts are pixel UV offsets, applied after native direction-row stride. Dedicated original NPC duplicate UVY=-58, pattern1, North direction gives effectiveY=-58+58=0, retaining original South row0 while known opcode7 movesNorth. Duplicates initially hidden, North set before revealing, never use another direction. Original master100006800/100015300 and whole canonical NPC sheets unchanged. No new opcode, engine patch, fabricated jump helper or generated walking frames. Original proof scene-812-original-uv-reader-source.json, page getters1fc7e54/e64, checkPage1fc5740..5784, update1fc88dc..8934.",
                  "music": "Existing400206forest confirmed1316.731score.971offset24.64 and1374.438.971offset10.32(loop). Prefetch list omits actual shaftcue: bounded56existingbank silent PCM scan confirms400313at1419score.900offset.86,1424.949offset5.86,1435.812offset16.86,1446fadeaffected.418offset27.86. Startsabout1418.14underblacklocationcut.1455no music match; standard op87 after Hyoh launches. Working banks unchanged, no new bank/replacement/guessed resource. scene-7960606-audio-source.json andshaft-audio-source.json.",
                  "evidence": ["Temporary/story-scene-planning/scene-7960606-dialogue-source.jpg", "Temporary/story-scene-planning/7960606-action-source.jpg", "Temporary/story-scene-planning/7960606-exact-leap-source.jpg", "Temporary/story-scene-planning/7960606-last-page-source.png", "build/release/beta/r55/scene-7960606-camera-source.json", "build/release/beta/r55/scene-7960606-actor-source.json", "build/release/beta/r55/scene-7960606-leap-source.json"],
                  "termination": "Normal native cinema/op8 dialogue and op24/op67/op4/op92 completion, no specialbattle shortcut. No runtime/headless/playback pass claimed."}
    commit_scene(scene, script, room=10, dimensions=[44, 28], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native Trap is Set authored with28 exact pages, source full forest entry/Northpan, original shaded bodies, black shaft cut, fixed-South Northward launches and two confirmed music cues.")


def native_true_culprit(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960608")
    foreground = ROOT/"data/events/art/7960608-elevator-foreground.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Complete observed elevator foreground/platform, guardrails, grating/ribs, central copper cylinder/rungs and green-screen console generated ONE native Codex CLI imagegen call from registered410x915 union:1465world443origin0,1488world443origin117,1651FULL720origin195. Foreground retains source geometry, transparent outside metal; moving cave separate. Native640x1370 whole normalization x640/410,y1.497, no row/column/grid/gap separation, trim/splice/regional scaling. Missing297961 family negative Data dump evidence reused. Minor right-edge inset/colorfringe in scene-7960608-generated-elevator.json, not original archive pixels."
    textures = [{"path": foreground.relative_to(ROOT).as_posix(), "name": "scene_7960608_elevator.png", "sha256": hashlib.sha256(foreground.read_bytes()).hexdigest(), "provenance": art_source}]
    wall = culprit_cavern_asset()
    blade = next(s for s in value["scenes"] if s["mission_id"] == "7960101")["animation_assets"]["hyoh_blade"]
    scene["animation_assets"] = {"cavern_upward": wall, "hyoh_blade": blade}
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(189, 315), "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100006800, "xy": xy(420, 276), "initial_visible": False},
                     {"event_id": 200003, "npc_id": 100015400, "xy": xy(245, 470)}]
    def graphic(eid, name, position, size, page="0000000000000000010000", **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": page, "page_flags_hex": "00000000", **image}})
    poses = json.loads((ROOT/"build/release/beta/r55/scene-7960608-original-poses-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key in [(200004, "shatal-prone"), (200005, "shatal-kneeling")]:
        info = poses[key]
        path = ROOT/f"data/events/art/7960608-{key}-original.png"
        graphic(eid, f"scene_7960608_{key}.png", info["native_xy"], info["size"], source=path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                provenance=f"Original recording8pQHmqu6Lxo:{info['source_seconds']} COMPLETE {key}, hair/face/body/folded legs or whole boots/shadow. Original colors, own2D silhouette against vacated1592.375fixed metal after precise platform-only subpixel registration. Moving wall/repeating cylinder produce false zero affine and are excluded, actual194px shift proven by51/53and44/48fixed-platform matches. Rejected1575clean retained nearby blade/rust branches, never integrated. Whole x640/410,y1.497, safe own bounds, no row/column/grid/gap separation. Scene-7960608-original-poses-source.json.")
    graphic(200006, "scene_7960608_alert.png", [xy(217, 286)[0]-24, xy(217, 286)[1]-25], [49, 51],
            source="data/events/art/7910608-commander-exclamation-original.png", sha256="69511f86ea72db2925aee4256ed05b970c2e0778036dc16fd78eefc7e798d35e",
            provenance="Complete original closed red!/white balloon reused whole for source1483-1486Shatal alert, source-owned original1x7O4LM1lUY:4395.56. No glyph/frame separation.")
    confusion = json.loads((ROOT/"build/release/beta/r55/scene-7960608-confusion-balloon-source.json").read_text(encoding="utf8"))
    graphic(200007, "scene_7960608_confusion.png", confusion["native_xy"], confusion["frame_size"], page="0000000001040800010000",
            source="data/events/art/7960608-confusion-balloon-original-strip.png", sha256=confusion["sha256"], provenance=confusion["ownership"])
    graphic(200008, "scene_7960608_cavern_motion.png", [452, -13], [720, 1520], page="0000000001040800000100",
            generated_strip={"animation": "cavern_upward"}, sha256=wall["native_strip_sha256"], provenance=wall["ownership"])
    anchor = xy(245, 334)
    blade_xy = [round(anchor[0]+29*1.86-68), round(anchor[1]+56*1.86-108)]
    for index in range(4):
        graphic(200009+index, f"scene_7960608_hyoh_draw_{index}.png", blade_xy, [140, 132], page="0000000000000000020000",
                generated_frame={"animation": "hyoh_blade", "index": index}, sha256=blade["native_frame_sha256"][index])
    graphic(200013, "scene_7960608_hyoh_held.png", blade_xy, [140, 132], page="0000000001040a00020000",
            generated_strip={"animation": "hyoh_blade", "frame_indices": [4, 5, 6, 7]}, sha256=blade["native_held_strip_sha256"],
            provenance="Same observed South-facing Hyoh red-white blade draw/held guard as7960101, complete existing eight-frame generated action reused whole, four drawframes then held4-7 only. Source1572-1578redweapon before Shatal interposes; no normal6850redblade assumption.")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.add(87)
    script.face(200001, 0, wait=False)
    script.face(200003, 1)
    script.visible(200004, True)
    script.say(0)
    script.say(1)
    script.visible(200004, False)
    script.visible(200005, True)
    script.say(2)
    script.visible(200005, False)
    script.visible(200001, True)
    script.camera(812, 780, 2)
    script.music(value["resource_evidence"]["400317"]["catalog_row"]["pJ56sAEo"])
    script.visible(200006, True)
    script.pause(40)
    script.say(3)
    script.visible(200006, False)
    script.move(200001, *xy(189, 295), 3)
    script.face(200001, 0)
    script.say(4)
    script.visible(200002, True)
    script.move(200002, *xy(245, 276), 2)
    script.face(200001, 3, wait=False)
    script.face(200002, 0)
    script.say(5)
    script.window(False, force=True)
    script.pause(90)
    script.window(True)
    script.say(6)
    script.face(200001, 0)
    script.visible(200007, True)
    script.pause(32)
    script.visible(200007, False)
    script.say(7)
    script.say(8)
    script.move(200001, *xy(189, 334), 2)
    script.face(200001, 0)
    for page in range(9, 14):
        script.say(page)
    script.move(200002, *xy(245, 334), 2)
    script.face(200002, 0)
    script.visible(200002, False)
    for index in range(4):
        script.visible(200009+index, True)
        script.pause(8)
        script.visible(200009+index, False)
    script.visible(200013, True)
    script.move(200001, *xy(226, 373), 3)
    script.face(200001, 1)
    script.say(14)
    script.say(15)
    script.say(16)
    script.visible(200013, False)
    script.visible(200002, True)
    script.face(200002, 0)
    script.camera(812, 897, 2, wait=False)
    script.move(200001, *xy(226, 412), 2)
    script.face(200001, 0)
    for page in range(17, 23):
        script.say(page)
    script.move(200001, *xy(226, 373), 2)
    script.face(200001, 0)
    script.say(23)
    script.say(24)
    script.move(200003, *xy(245, 820), 3, wait=False)
    script.move(200002, *xy(245, 820), 3, wait=False)
    script.move(200001, *xy(189, 373), 2)
    script.face(200001, 0)
    script.pause(120)
    script.visible(200003, False)
    script.visible(200002, False)
    script.say(25)
    script.window(False, force=True)
    script.pause(60)
    pages = [("Shatal", "...", 1465),
             ("Shatal", "I...I was so sure I was a goner...like for the second time in recent memory.", 1473.875),
             ("Shatal", "No, wait! I can't die yet! Not until I see who the spy is...!", 1479.5),
             ("Domino", "Shatal? What are you doing here...?", 1488.25), ("Shatal", "D-Domino!", 1490),
             ("Hyoh", "We're here to kill the Hess spy who has infiltrated Aldore. By that, I mean you.", 1502),
             ("Domino", "...", 1510),
             ("Shatal", "Domino, this has to be a mistake, right?", 1516.25),
             ("Shatal", "Like, you know? You're actually here on a top-secret mission or something? I'm sure you get them all the time at your rank!", 1526.5),
             ("Shatal", "Oh yeah! I was mistaken for a spy earlier too, and they were chasing me everywhere, trying to kill me!", 1537.5),
             ("Shatal", "Hahaha! What a disaster for us both, huh?", 1541.5),
             ("Hyoh", "I know you don't have a top-secret mission.", 1545),
             ("Hyoh", "Did you get any information that might help you rescue the Mother of Hess? Even if you did, this is as far as you'll go with it.", 1557.375),
             ("Hyoh", "You'll be dead before you can manage to bring that precious information back.", 1562.625),
             ("Shatal", "Hold up! Domino hasn't even said anything yet! This is all a misunderstanding, just give her a chance to talk...", 1575.5),
             ("Domino", "I've...", 1580.625), ("Shatal", "Huh? What's that, Domino?", 1585.875),
             ("Domino", "I've never been able to stomach that hypocritical, wishy-washy attitude of yours.", 1592.375),
             ("Shatal", "D-Domino...?", 1595.625),
             ("Domino", "What did you think you could achieve by sparing your enemies?", 1602.625),
             ("Domino", "You'd get a feel-good moment, but that's about it. You do nothing to change the harsh reality.", 1611.625),
             ("Domino", "I've had to leave some of my allies in the lurch in order to get this high up... for the greater good.", 1619),
             ("Domino", "For Hess to win with so few people, we needed someone in my current position.", 1626.625),
             ("Shatal", "So...you really are...", 1630.375),
             ("Domino", "Yes. I am the traitor. What will you do to me? Spare me the way you always spare your enemies?", 1639),
             ("Shatal", "Domino...", 1649.25)]
    identities = {"Shatal": "100015300", "Hyoh": "100006800", "Domino": "100015400"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "complete fixed elevator platform and cylinder", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 640, 1370], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:1461.875-1653", "dialogue": "Twenty-six exact English pages. Plan missed initial Shatal...1465 and Domino...1510, both recovered. Source1500.75is partially typed; full Hyoh accusation and final period proven1502enlarged panel. Canonical original master tellers.",
                  "foreground": art_source,
                  "wall": wall["provenance"],
                  "camera": "Initial1465-1479blue cinema window is already present, remainsON. Registered fixed elevator dy+116.1..117.1 in early view relative1488, then dy-77.3..-77.7in1592..1651. Source origins0,117,195, no horizontal shift. Native812605->812780->812897. Actual full-world interval1505afterHyoh accusation and final1651afterShatalDomino show complete lower platform/cylinder/cave; native cinema-off only there. Whole observed915sourcepxunion, native640x1370foreground. Blank20x28roomcovers897+692.5 andknown1385baseline;640x1136reference, actual Android framing pending.",
                  "opening": "Complete original prone1473.875, initial...andgonerpage; kneeling1479.5NoWait; then original South stance189315 and camera pansSouth117 revealing Domino245470North. Whole original alert balloon, hero stepsNORTH20to189295D-Domino. Hyoh entersfromRIGHT, source1496cell273159West->1498cell245159South, wholeworldy276. Shatal turnsEast toward accusation, genuine full-world pause, Domino...page, four-phase complete original blue confusion balloon1513.625..1514thenSouthmistake. All original source bodies/balloon temporal ownership against stationary metal only, moving background excluded. No invented prone item/battle.",
                  "interpose": "ShatalSouth39to189334forOhyeah/Hahaha. HyohSouth58to245334, source South red-white blade draws using existing complete7960101whole8frameasset, first4drawframes thenheld4-7loop. Shatal movesEAST37andSOUTH39to226373North, physically between Hyoh andDomino forHoldup. AfterI've/Huh, blade hides to original normalSouth6800, camera followsSouth78whileShatalSouth39to226412South; original triangular conversation preserved. No unobserved sword strike or inflicted damage.",
                  "ending": "Shatal recoilsNORTH39to226373SouthforSo...youreallyare. Domino declarestraitor then exitsSOUTH, Hyoh followsSOUTH, hero stepsWEST37to189373Southandholds finalDomino...beforecinema-off view and standard fade. Original15.7-20.1RGB normal poses support sourcewalk/facing, no invented masters.",
                  "music": "Intro1465/1474contains mechanical/air ambience, no BGM match among56existingbanks(top.062); actual ambience cue remains UNCONFIRMED, no guessed sound effect/BGM/bank replacement. Native op87 stopsprior music, does not claimsilentsource. Confirmed existing400317begins1482.6withDomino reveal:1484score.972offset1.41,1489.794.805offset7.2,1496.844offset13.3;later1554.938.804offset3.26,1560.762offset8.32,1620.081.738offset68.16,1643.729offset16.22reflectpreservednativebankloop. Reportsscene-7960608-audio-source.json,cues-audio-source.json,intro-bank-audio-source.json. Working banks unchanged, no ambiguous313prefetchcueassertion.",
                  "evidence": ["Temporary/story-scene-planning/7960608-action-source.jpg", "Temporary/story-scene-planning/7960608-hyoh-full-page-source.jpg", "Temporary/story-scene-planning/7960608-completed-hyoh-line-source.png", "Temporary/story-scene-planning/7960608-bubble-motion-source.jpg", "build/release/beta/r55/scene-7960608-camera-source.json", "build/release/beta/r55/scene-7960608-actor-source.json", "build/release/beta/r55/scene-7960608-original-poses-source.json", "build/release/beta/r55/scene-7960608-confusion-balloon-source.json", "build/release/beta/r55/scene-7960608-wall-motion-source.json"],
                  "termination": "Normal native op8/op24/op67/op4/op92, no shortcuts or engine changes. Compilation/cumulative runtime/playback pending, animation approximate steps/loopclosure and ambiencecue explicitly pending."}
    commit_scene(scene, script, room=11, dimensions=[20, 28], objects=objects, native_actors=native_actors, actors=actors, textures=textures, dialogue=dialogue, provenance=provenance,
                 status="Native True Culprit authored with26 exact pages, original prone/kneel/confusion, two source camera pans, independent upward cave wall, fixed elevator, red-blade interposition and traitor departure.")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960608")
        target["plan"]["recovered_dialogue_frame_count"] = 26
        target["plan"]["dialogue_frame_seconds"] = [seconds for _, _, seconds in pages]
        target["plan"]["camera_plan"] = "Fixed elevator group, source cameraSouth117then78; independently UPWARD cave wall about216sourcepx/sec, not inferred downward motion. Full-world pauses1505and1651."
        target["plan"]["effect_plan"] = ["Complete original red alert, four-phase confusion balloon and source red-blade draw/hold, Shatal interposes without a strike.", "Whole four-frame generated upward cavern motion behind separate fixed platform, approximate cloud increments/loop closure explicit."]
        r.save_source(current)


def original_canyon_room(room_id=0, relative="data/client/files/common_lang/sd/map2/04/Ver14_550410200.cpk", resource_id="504102"):
    """Import exact visible planes/objects from the now-verified original room."""
    import recreate_story_scenes as r
    archive, members = r.package(relative)
    raw = archive.file_bytes(members["map.bin"])
    version, names, rooms, _ = r.original_map_reader()(raw)
    room = next(room for room in rooms if room[0] == room_id)
    _, _, width, height, _, layers, start, _ = room
    textures = {ident: hashlib.sha256(archive.file_bytes(members[name])).hexdigest() for ident, name in names.items()}
    common_textures = []
    if resource_id in ("504103", "505106", "222101", "251105"):
        common_path = "data/client/files/common_lang/sd/common/Ver94_map_common_tutorial.cpk"
        common, common_members = r.package(common_path)
        rows = [line.split(",") for line in common.file_bytes(common_members["common_image.txt"]).decode("cp932").splitlines()]
        common_name = next(row[1] for row in rows if row[0] == "10000")
        raw_basic = common.file_bytes(common_members[common_name])
        basic_path = ROOT/"data/events/art/7960806-map-obj-basic-original.png"
        basic_path.write_bytes(raw_basic)
        textures[10000] = hashlib.sha256(raw_basic).hexdigest()
        common_textures.append({"path": basic_path.relative_to(ROOT).as_posix(), "name": common_name, "sha256": textures[10000],
            "provenance": f"Exact complete original {common_path}:{common_name}, ID10000 explicitly bound by common_image.txt first row. Pinned MapDrawManager::initCommonData1fa9544..9664 binds common group and parses ID/name texture mapping; no invented atlas or artwork partition."})
    planes = [[tuple(entry) for entry in struct.iter_unpack(">hh", plane)] if plane else [(-1, -1)]*(width*height) for plane in layers]
    ordered = [planes[-1], *planes[:-1]]
    terrain = [{"xy": [index % width, index//width],
                "layers": [[textures[atlas], uv] if atlas in textures and uv >= 0 else None for atlas, uv in [plane[index] for plane in ordered]]}
               for index in range(width*height)]
    cells, offset = width*height, start+15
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
    objects = []
    for index in range(count):
        x, y, w, h, hit, display = struct.unpack_from(">iihhBB", raw, offset)
        offset += 14
        if display:
            tex, u, v, setting, pattern, interval, layer, flip, percent = struct.unpack_from(">hhhBBBBBh", raw, offset)
            offset += 13
            objects.append({"name": f"original{resource_id}room{room_id}object{index}", **({"texture": textures[tex]} if tex in textures else {"unbound_texture_id": tex}),
                "provenance": f"Exact original {relative}:map.bin room{room_id} object{index}, complete unchanged atlas texture/UV/position/scale/layer/flip/animation metadata, native reader not artwork separation.",
                "parts": [{"rectangle": [u, v, w, h], "translation": [x-u*percent/100, y-v*percent/100],
                           "scale_percent": percent, "layer": layer, "flip": flip, "animation": [setting, pattern, interval]}]})
        if hit:
            offset += 8
    header = struct.unpack_from(">5i", raw)
    return {"dimensions": [width, height], "terrain": terrain, "objects": objects,
            "start_xy": list(header[3:5]), "source": relative, "format_version": version,
            "map_bin_sha256": hashlib.sha256(raw).hexdigest(), "texture_names": names,
            "texture_hashes": textures, "object_count": len(objects), "authored_textures": common_textures}


def strength_bear_assets():
    import recreate_story_scenes as r
    path = ROOT/"data/events/art/7960701-hyoh-west-blade-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, centers = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    bodies = [i for i in range(1, len(stats)) if stats[i, 4] > 5000]
    references = [[200, 300], [540, 300], [905, 300], [1267, 300], [190, 810], [548, 810], [910, 810], [1267, 810]]
    selected = [min(bodies, key=lambda i: np.linalg.norm(centers[i]-point)) for point in references]
    if len(bodies) != 8 or len(set(selected)) != 8:
        raise ValueError("Eight entire westward readiness figures require unambiguous2D ownership")
    blade = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "alpha_threshold": 32,
             "frame_count": 8, "frame_component_groups": [[i] for i in selected], "components": {str(i): stats[i].tolist() for i in selected},
             "frame_size": [180, 150], "source_pivots": [[203, 425], [541, 425], [906, 425], [1267, 425], [190, 930], [548, 930], [910, 930], [1267, 930]],
             "target_pivot": [120, 112], "normalization": "uniform", "frame_ticks": 10,
             "ownership": "Eight COMPLETE west-facing Hyoh bodies, full helmets/capes/hands/boots/blades/glow/ground shadows, explicit reviewed2D component identities and common foot pivots, nearby detached glow retained by existing exporter. No row/column/grid/gap separation. First4draw then held4-7, no attack action.",
             "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:1692-1695",
                            "generation": "Entire WEST draw/held8frameaction generated in ONE Codex CLI native imagegen call. Existing negative original Hyoh artwork evidence reused; previously generated South orientation is not substituted. One deliberate source-specific prompt, all motion phases together.",
                            "generation_report": "build/release/beta/r55/scene-7960701-generated-west-blade.json", "limitations": "Generated adaptation, not original pixels. Frame2blade shorter while appearing, held armor/cape/blade details vary slightly; source fixed stance/angle and planted feet retained, no invented strike."}}
    frames = r.generated_animation_frames(blade)
    blade["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    blade["native_held_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(blade, frames[4:8])).hexdigest()
    path = ROOT/"data/events/art/7960701-domino-crouch.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, _, stats, _ = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    ident = max(range(1, len(stats)), key=lambda i: stats[i, 4])
    domino = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "alpha_threshold": 32,
              "frame_count": 1, "frame_component_groups": [[ident]], "components": {str(ident): stats[ident].tolist()},
              "frame_size": [100, 100], "source_pivots": [[650, 915]], "target_pivot": [50, 72], "normalization": "uniform",
              "ownership": "One COMPLETE low crouching Domino, all long teal hair/face/arms/folded knees/boots/contact shadow, whole connected2D silhouette plus nearby detail, own safe bounds. Whole foot normalization, no row/column/grid/gap separation.",
              "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:1653-1695",
                             "generation": "One static original-specific low crouch generated in ONE native Codex CLI imagegen call immediately after one targeted Data dump *1000154*check found no usable pose. Canonical15400normalwhole sheet lacks kneeling. No breathing/attack/wound animation invented.",
                             "generation_report": "build/release/beta/r55/scene-7960701-generated-domino.json", "limitations": "Generated adaptation. Body is slightly more upright than original low crouch; whole source-scale approximately66nativepxhigh and head/feet placement preserve scene. No blood/bandages/dropped equipment added."}}
    domino["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in r.generated_animation_frames(domino)]
    return {"hyoh_west_blade": blade, "domino_crouch": domino}


def native_strength_bear(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960701")
    path = ROOT/"data/events/art/7960701-canyon-floor-background.png"
    art_source = "approved_offline_adaptation,user-authorized2026-12-16. Whole pale canyon path/parallel diagonal sand ripples/sunlit center/shaded ends/rock outcrops generated ONE Codex CLI native imagegen call from original1654FULL720and1694upper443same static camera, after existing missing297961family negative Data dump evidence. Native640x1078 intact normalization x640/410,y1.497, no row/column/grid/gap separation, trim/splice/regional scaling. Minor ridge/texture deviations retained in scene-7960701-generated-canyon.json, not archive-original pixels."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_7960701_canyon.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    assets = strength_bear_assets()
    scene["animation_assets"] = {"hyoh_west_blade": assets["hyoh_west_blade"]}
    def xy(x, y):
        return [round(492+x*640/410), round(37+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 580)},
                     {"event_id": 200002, "npc_id": 100006800, "xy": xy(263, 237)}]
    def graphic(eid, name, position, size, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, 100],
                      "page_image_hex": "0000000000000000020000", "page_flags_hex": "00000000", **image}})
    domino = json.loads((ROOT/"build/release/beta/r55/scene-7960707-original-figures-source.json").read_text(encoding="utf8"))["figures"]["domino-crouch"]
    domino_path = ROOT/"data/events/art/7960707-domino-crouch-original.png"
    domino_position = xy(*domino["source_bounds"][:2])
    graphic(200003, "scene_7960701_domino_crouch_original.png", domino_position, domino["size"],
            source=domino_path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(domino_path.read_bytes()).hexdigest(),
            provenance="Original complete Domino lowcrouch source1703 against vacated1730same canyon, all tealhair/face/arms/foldedknees/boots/shadow, sourcebounds123256171312. Actual same costume/posture/location as prior1653-1695. Whole2Downership and sourcepixelaspect, no partitions. Replaces previously generated upright adaptation now that complete originalpose is known; previous generation/history retained, not integrated.")
    foot = xy(263, 237)
    position = [round(foot[0]+29*1.86-120), round(foot[1]+56*1.86-112)]
    for index in range(4):
        graphic(200004+index, f"scene_7960701_hyoh_west_draw_{index}.png", position, [180, 150],
                generated_frame={"animation": "hyoh_west_blade", "index": index}, sha256=assets["hyoh_west_blade"]["native_frame_sha256"][index])
    graphic(200008, "scene_7960701_hyoh_west_held.png", position, [180, 150],
            generated_strip={"animation": "hyoh_west_blade", "frame_indices": [4, 5, 6, 7]}, sha256=assets["hyoh_west_blade"]["native_held_strip_sha256"], provenance=assets["hyoh_west_blade"]["ownership"])
    native_actors[-1]["image"]["page_image_hex"] = "0000000001040a00020000"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 605])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400320"]["catalog_row"]["pJ56sAEo"])
    script.visible(200003, True)
    script.face(200002, 2, wait=False)
    script.move(200001, *xy(170, 353), 3)
    script.face(200001, 1)
    script.window(True)
    script.say(0)
    script.say(1)
    script.move(200001, *xy(170, 371), 2)
    script.face(200001, 1)
    script.say(2)
    script.move(200001, *xy(133, 314), 2)
    script.face(200001, 1)
    script.say(3)
    script.say(4)
    script.say(5)
    script.add(87)
    script.say(6)
    script.visible(200002, False)
    for index in range(4):
        script.visible(200004+index, True)
        script.pause(8)
        script.visible(200004+index, False)
    script.visible(200008, True)
    script.say(7)
    script.pause(30)
    pages = [("Shatal", "Domino!", 1656), ("Domino", "What...are you doing here?", 1661.125),
             ("Shatal", "Well, you see...", 1664.5),
             ("Shatal", "I thought you two might be tired of fighting and ready to listen to me!", 1671),
             ("Domino", "*Sigh* Enough of this. Just get on with it already.", 1677.125),
             ("Domino", "I've lost. I couldn't destroy Aldore. I hope you all burn in hell...", 1685.375),
             ("Domino", "At least this way... I no longer have to lie to my friends.", 1690.875),
             ("Shatal", "Domino!", 1694)]
    identities = {"Shatal": "100015300", "Hyoh": "100006800", "Domino": "100015400"}
    dialogue = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    actors = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    objects = [{"name": "complete sunlit diagonal canyon floor", "texture": textures[0]["sha256"], "provenance": art_source,
                "parts": [{"rectangle": [0, 0, 640, 1078], "translation": [492, 37], "scale_percent": 100, "layer": 1}]}]
    provenance = {"source": "8pQHmqu6Lxo:1653-1700.25", "dialogue": "Eight exact original English pages and canonical15400/15300tellers; original literal *Sigh* and finalfriendsconfession retained. Hyoh visible but has no dialogue in this scene.",
                  "map": art_source,
                  "camera": "STATIC original camera. Original1654to1656/1661/1664/1677/1685/1694matches230-340inliers, all dx/dywithin.08px. Full initial1653/1654shows lower rock/path and Shatal entering from below, native cinemaOFFuntilfirstpage. Then original blue window stays through blank/finalhold, no invented closing full-world view. Native812605,20x24blankcanvascoversknown1385baseline and1136reference; actual Android framing pending.",
                  "position": "Original ShatalNorthwalkfrombelow,1654cell170454RGB22.83,1656cell170353RGB20.68. RemainsNorthfirsttwo, stepsSouth18to170371forWell...RGB24.81, approachesWest37andNorth57to133314NorthforIthought...andremainingpagesRGB18.13/17.88. Original Hyoh263237Westthroughlast normalposeRGB16.84-20.43. Canonical whole normal NPC sheets untouched. Generated Domino lowkneel/tealhair/contactshadowfoot147306, originaltealhairregion137262size21x24centroid146.63,271.50 fixes placement. No unrelated master or standing portrait substituted.",
                  "artwork": "Domino persistent lowcrouch initially generated after one negativeDataDump*1000154*check because1653-1695has no vacated footprint. Later original same pose1703against vacated1730same canyon is fully known, so COMPLETE original75x84source-owned body now replaces generated adaptation. Originalsourcebounds123256171312, all tealhair/face/arms/foldedknees/boots/shadow, sourcepixelcolors/proportion unchanged. Previousgeneratedpose/historyretainednotintegrated. FinalHyohbladeisWESTorientation, cannot reuseSouthaction; whole8frameWestdraw/heldgeneratedonce, source positions/footpivots retained. Entirecomplete2Downershipforboth, no row/column/grid/gap separation. No blood/bandages/attackvictim pose or deathanimation invented.",
                  "ending": "After lastfriendsconfession Hyohreadiesleft/upredwhiteblade, fourdrawframesandheld4-7looponly. ShatalcriesDomino!whileNorthat133314. Source1695bladeheld,1696hardBLACKwithbothbodiesstillpresentbeforecut. No visible strike, impact, corpse, disappearance or extra deathline shown, noneadded. Standardnativefade/completion.",
                  "music": "Existing400320actualopening1653.2,1659.338score.880offset6.14,1674.125.832offset20.91,1678.948offset24.78,1682.936offset28.78,1686fadeaffected.602offset32.78. Fadesafterlostpage:1688RMS.004388,1689RMS3.28e-7,1690exactzero. Standardop87beforelastfriendsconfession.1691-1694sword/reactioneffectsnonBGM, no317prefetchcueinvented. Reports scene-7960701-audio-source.json,outro-audio-source.json,audio-levels-source.json. Workingbanksunchanged.",
                  "evidence": ["Temporary/story-scene-planning/scene-7960701-dialogue-source.jpg", "Temporary/story-scene-planning/7960701-action-source.jpg", "build/release/beta/r55/scene-7960701-camera-source.json", "build/release/beta/r55/scene-7960701-actor-source.json"],
                  "termination": "Normal native op8andop24/op67/op4/op92, no battle shortcut or engine edits. Compilation/cumulative runtime/playback pending."}
    original = original_canyon_room()
    dx, dy = -440, 189
    for actor in native_actors:
        actor["xy"] = [actor["xy"][0]+dx, actor["xy"][1]+dy]
    actor_prefix = len(r.SceneScript.actor(0))
    for command in script.commands:
        raw = bytearray.fromhex(command["payload_hex"])
        if command["op"] == 6 and raw[0] == 0:
            x, y = struct.unpack_from(">hh", raw, 1)
            struct.pack_into(">hh", raw, 1, x+dx, y+dy)
        elif command["op"] == 7 and raw[actor_prefix+1] == 0:
            x, y = struct.unpack_from(">hh", raw, actor_prefix+2)
            struct.pack_into(">hh", raw, actor_prefix+2, x+dx, y+dy)
        command["payload_hex"] = raw.hex()
    provenance["map"] = {"source": original["source"], "original_room": 0, "original_format": original["format_version"],
        "map_bin_sha256": original["map_bin_sha256"], "texture_names": original["texture_names"], "texture_hashes": original["texture_hashes"],
        "method": "Now-known original504102room0 visual terrain planes and all30objects, complete unchanged atlas PNGs and source UV/position/layer/scale/flip/animation fields imported directly into authoritative297961room12. Original504102bytes/room untouched. Native fixed-event map writer reused, no engine changes, no artwork slicing. Generated canyon is superseded, source/history retained, not integrated.",
        "registration": "Original room matched source1716.375with204/279inliers, originapproximately52,226. Exact same static canyon source1654to1694verified by230-340inliers. All actor/absolute op6/op7 coordinates rebased by(-440,+189)from492,37to52,226; source relative motion/facing/timing/dialogue unchanged. Camera372794, source original13x26height1508covers794+692.5. Original sized-map header has unspecified[-1,-1]start sentinel, so fixed-event hidden-party start derives from measured first actor native317,1094floorcell5,18; no claimed original authored start."}
    provenance["camera"] += " Original-room correction rebases native coordinates only:372794, actual13x26room, source-relative composition unchanged. No blank padding needed."
    commit_scene(scene, script, room=12, dimensions=original["dimensions"], objects=original["objects"], native_actors=native_actors, actors=actors, textures=[], dialogue=dialogue, provenance=provenance,
                 camera_target=[372, 794], camera_origin=[52, 226], terrain=original["terrain"], start_position=[12, native_actors[0]["xy"][0]//58, native_actors[0]["xy"][1]//58],
                 status="Native Strength to Bear authored with8 exact pages, original room terrain/30objects, original approach/recoil, complete Domino lowcrouch, sourceWestblade readiness and blackcutbeforestrike, confirmed320thenmusicstop.")


def betrayal_radial_asset():
    import recreate_story_scenes as r
    path = ROOT/"data/events/art/7960707-white-interception-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, labels, stats, centers = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 1).astype(np.uint8))
    pivots = np.array([[245, 405], [685, 405], [1155, 405], [1650, 405]], dtype=float)
    main = [165, 52, 2]
    groups = [[ident] for ident in main]+[[]]
    for ident in range(1, len(stats)):
        if ident in main or stats[ident, 4] < 3:
            continue
        distances = np.linalg.norm(pivots-centers[ident], axis=1)
        index = int(np.argmin(distances))
        lower, upper = [(45, 115), (90, 220), (130, 285), (130, 285)][index]
        if lower < distances[index] < upper:
            groups[index].append(ident)
    if any(not group for group in groups):
        raise ValueError("All four entire radial phases need complete2D ownership")
    selected = [ident for group in groups for ident in group]
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "alpha_threshold": 1,
             "frame_count": 4, "frame_component_groups": groups, "components": {str(i): stats[i].tolist() for i in selected},
             "frame_size": [1000, 1000], "source_pivots": pivots.tolist(), "target_pivot": [500, 500], "normalization": "uniform", "frame_ticks": 10,
             "ownership": "Complete expanding circular wave phases owned in2D by reviewed whole-ring components and every nearby detached ray/arc around its own known circle center/radius. Final broken arcs belong together though disconnected. No row/column/grid/gap partitions. Tiny distant alpha noise and residual center speckle are unowned background. Raw canonical unchanged; actual RGBA composite verifies thin hoops/fine spokes/clear centers, rawRGB-under-alpha viewer is not the visible effect.",
             "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "8pQHmqu6Lxo:1710.7-1713",
                            "generation": "Entire four-phase hollow white interception burst generated together in ONE Codex CLI native imagegen call. Second whole-action generation replaces first clipped/merged circles, prior native history retained rejected. One negative Data dump Shatal lookup before immediate generation. No per-frame generation/edits.",
                            "generation_report": "build/release/beta/r55/scene-7960707-generated-radial.json",
                            "limitations": "Generated adaptation. Ray density/spacing differ locally, faint final arcs thinner than source. Actual alpha-composite image source proves thin rims and transparent centers despite broad-looking rawRGB at alpha1. Native85percent whole effect scale yields roughly850pxactive field from1000pxframe. No gameplay/playback pass claimed."}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    return asset


def native_end_betrayer(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960707")
    original = "data/client/files/common_lang/sd/map2/04/Ver14_550410200.cpk"
    radial = betrayal_radial_asset()
    blade = next(s for s in value["scenes"] if s["mission_id"] == "7960701")["animation_assets"]["hyoh_west_blade"]
    scene["animation_assets"] = {"white_radial": radial, "hyoh_west_blade": blade}
    def xy(x, y):
        return [round(52+x*640/410), round(226+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(170, 237), "initial_visible": False},
                     {"event_id": 200002, "npc_id": 100006800, "xy": xy(263, 237), "initial_visible": False},
                     {"event_id": 200003, "npc_id": 100015400, "xy": xy(115, 237), "initial_visible": False},
                     {"event_id": 200009, "npc_id": 100006800, "xy": xy(207, 237), "initial_visible": False,
                      "npc_image_settings_hex": struct.pack(">hhBBBBBBB", 0, -58, 0, 1, 0, 0, 2, 0, 0).hex()}]
    def graphic(eid, name, position, size, page="0000000000000000030000", scale=100, **image):
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position,
            "image": {"atlas_id": 30000+eid-200000, "name": name, "event_fields": [*size, 0, 0, 0, 0, scale],
                      "page_image_hex": page, "page_flags_hex": "00000000", **image}})
    figures = json.loads((ROOT/"build/release/beta/r55/scene-7960707-original-figures-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key in [(200004, "contact"), (200005, "domino-crouch"), (200006, "shatal-shield"), (200007, "support-held")]:
        info = figures[key]
        path = ROOT/f"data/events/art/7960707-{key}-original.png"
        graphic(eid, f"scene_7960707_{key}.png", info["native_xy"], info["size"], source=path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                provenance=f"Original recording8pQHmqu6Lxo:{info['source_seconds']}, complete source-owned {key}, exact original colors and full bodies/hair/shield/blade/limbs/shadows retained against static same-camera vacated1730floor, complete2D silhouette own safe bounds, native640/410,1.497aspect. Contact uses explicit2D foreground color ownership to reject unrelated sand branches, not rectangular art cuts. Paired support is one local whole source figure, no fabricated combined master. Scene-7960707-original-figures-source.json.")
    run = json.loads((ROOT/"build/release/beta/r55/scene-7960707-original-support-run-source.json").read_text(encoding="utf8"))
    graphic(200008, "scene_7960707_supported_run.png", run["frames"][0]["native_xy"], run["frame_size"], page="0000000001040800030000",
            source="data/events/art/7960707-support-run-original-strip.png", sha256=run["sha256"], provenance=run["ownership"])
    center = xy(190, 270)
    for index in range(4):
        graphic(200010+index, f"scene_7960707_white_radial_{index}.png", [center[0]-425, center[1]-425], [1000, 1000], scale=85,
                page="0000000000000000040000", generated_frame={"animation": "white_radial", "index": index}, sha256=radial["native_frame_sha256"][index])
    anchor = xy(263, 237)
    blade_xy = [round(anchor[0]+29*1.86-120), round(anchor[1]+56*1.86-112)]
    for index in range(4):
        graphic(200014+index, f"scene_7960707_hyoh_west_draw_{index}.png", blade_xy, [180, 150], page="0000000000000000020000",
                generated_frame={"animation": "hyoh_west_blade", "index": index}, sha256=blade["native_frame_sha256"][index])
    graphic(200018, "scene_7960707_hyoh_west_held.png", blade_xy, [180, 150], page="0000000001040a00020000",
            generated_strip={"animation": "hyoh_west_blade", "frame_indices": [4, 5, 6, 7]}, sha256=blade["native_held_strip_sha256"])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([372, 794])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400319"]["catalog_row"]["pJ56sAEo"])
    script.face(200009, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.visible(200004, True)
    script.visible(200005, True)
    script.pause(60)
    script.window(True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.visible(200004, False)
    script.visible(200006, True)
    script.visible(200009, True)
    script.move(200009, *xy(263, 237), 5)
    script.visible(200009, False)
    script.visible(200002, True)
    script.face(200002, 2)
    script.say(3, wait=False)
    for index, ticks in [(0, 10), (1, 10), (2, 12), (3, 20)]:
        script.visible(200010+index, True)
        script.pause(ticks)
        script.visible(200010+index, False)
    script.add(1)
    script.visible(200002, False)
    for index in range(4):
        script.visible(200014+index, True)
        script.pause(8)
        script.visible(200014+index, False)
    script.visible(200018, True)
    script.visible(200006, False)
    script.visible(200001, True)
    script.move(200001, *xy(133, 256), 2)
    script.face(200001, 1)
    script.visible(200005, False)
    script.visible(200003, True)
    script.face(200003, 0)
    script.pause(20)
    script.visible(200001, False)
    script.visible(200003, False)
    script.visible(200007, True)
    script.say(4)
    script.visible(200007, False)
    script.visible(200008, True)
    script.move(200008, run["frames"][0]["native_xy"][0], 1100, 6)
    script.visible(200008, False)
    script.visible(200018, False)
    script.visible(200002, True)
    script.face(200002, 0)
    script.say(5)
    script.say(6)
    script.window(False, force=True)
    script.face(200002, 2)
    script.pause(60)
    pages = [("Shatal", "Urg...!", 1703), ("Domino", "Shatal!?", 1705.375), ("Shatal", "HYAH!", 1708),
             ("Shatal", "Y- y- you may be Delta Star...", 1716.375),
             ("Shatal", "But I'm still better at running away! Domino! Let's go!", 1720.75),
             ("Domino", "Shatal, what are you doing!?", 1723), ("Shatal", "No talking! Just run!", 1726.875)]
    identities = {"Shatal": "100015300", "Hyoh": "100006800", "Domino": "100015400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    scene["authored_textures"] = []
    scene["native"] = {"format_version": 1033, "room_id": 0, "start_position": [0, 5, 10], "camera_origin": [52, 226], "camera_target": [372, 794], "dimensions": [13, 26],
        "existing_map": {"resource_id": "504102", "cpk": original, "format_version": 1045, "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
        "actors": native_actors, **script.finish(), "provenance": {
            "source": "8pQHmqu6Lxo:1700.25-1733", "map": "Intact original504102room0,13x26format1045,30objects, whole original atlases. Source1716.375matches204/279native room features, affine1.56796/1.49475origin51.46/226.56, roundednativeorigin52,226camera372794. Original CPK byte-for-byte preserved; no original room or canvas edits. Source whole-map start header unspecified[-1,-1], hidden-party fixed-event starts measured intercept floor5,10. Known1385baseline fits794+692.5within1508roomheight;1136reference, actual Android framing pending.",
            "camera": "STATIC same camera throughout, source1730fullcontrol vs1703/1708/1716/1721/1722/1723/1727nearidentity308-367inliers. Opening full-world alreadycontact, thennormalbluecinema fromUrgthroughoffscreenescapevoices. Finalfull-world revealslowerroute without zoom/pan. Plan'swidenmeanscinema-off, and escapeactuallySOUTH, notLEFT.",
            "dialogue": "Seven exact original English pages and canonical native tellers, final two voices offscreenafterbothleave. SourceY- y- youspaces/hyphenspreserved, no invented death/rescuelines.",
            "contact": "Source1700.5alreadyshowsShatalshieldinterceptingHyohpinkblade, no visible within-scene dashinvented. Complete original two-person contact composite1703, original crouchedDomino, all bodies/whole shield/blade/hair/capes/limbs/shadows retained with explicit2D ownership. AfterHYAHrestore complete originalshieldheld1716andnativeHyohWestpose at207237knocksbackEAST56to263237. Original6800special duplicate signedUVY=-58 plusEASTrow174 givesWESTrow116, pattern1; Eastsetwhilehiddenandnootherdirectionused. Pinnedpage UVreader proof scene-812-original-uv-reader-source.json; no newopcode/enginepatch/master.",
            "impact": radial["provenance"],
            "support": "AfterburstHyohreadiessamewholeWestbladeactionfrom7960701. Shatalstowsshieldandapproaches133256, Domino'soriginal15400Southstandingbrieflyrestored, then COMPLETE source-owned joined support-held1721.5. Four COMPLETE original supported pairSouthrunphases1721.5/.625/.75/.875againstvacated1730floor, no manufacturedcombinedNPCIDorindependentordinarywalk. Hair/faces/arms/bodies/boots/shadowsretained, head/armrelativeposeandsharedfootpivotpreserved. Whole-frame sourceaspectthenstandardnativefourpattern/fourdirectionpacking, no row/column/grid/gap separation. PairleavesSOUTHbelowdialoguewhileHyohholds, thenHyohstowsbladetooriginalSouth6800duringoffscreenvoices, turnsWestbeforefinalfullcanyonhold.",
            "music": "Prefetch400320isnotactualsceneBGM. Bounded56existingbank silentPCM comparisonconfirms400319la319_dungeon_thunder_mountains1.acb:1703score.828offset2.41,1715.773offset14.41,1727.562offset26.41, stableonset1700.59. No guessed320cue orsoundbankreplacement. Scene-7960707-cues-audio-source.json.",
            "evidence": ["Temporary/story-scene-planning/7960707-action-source.jpg", "Temporary/story-scene-planning/7960707-contact-owned-preview.png", "Temporary/story-scene-planning/7960707-radial-alpha-preview.png", "build/release/beta/r55/scene-7960707-original-room-source.json", "build/release/beta/r55/scene-7960707-camera-source.json", "build/release/beta/r55/scene-7960707-original-figures-source.json", "build/release/beta/r55/scene-7960707-original-support-run-source.json"],
            "termination": "Standard native op8/op24/op67/op4/op92, original map/canonical masters preserved. No combat shortcut, engine edits, compilation/playback/tests claimed."}}
    scene["status"] = "Native End of Betrayer authored with7 exact pages, intact originalcanyon, complete originalshield/contact/supportfigures, radialinterceptionandSouthsupportedescape. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native original-map scene authored, serialized integration/cumulativeheadless/phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960707")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        target["plan"]["storyboard"][0]["action"] = "Scene opens with Shatal already shielding Domino against Hyoh's blade; after HYAHHyoh is pushed east."
        target["plan"]["storyboard"][2]["action"] = "Original joined supported pair escapes SOUTH below dialogue, Hyoh remains and finalcinema-offrevealslowercanyon."
        r.save_source(current)
    print(json.dumps({"mission": "7960707", "pages": 7, "commands": len(script.commands), "existing_map": "504102", "ready_to_compile": True}))


def native_painful_hesitation(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960801")
    original = original_canyon_room(1)
    def xy(x, y):
        return [round(52+x*640/410), round(139+y*1.497)]
    native_actors = [
        {"event_id": 200001, "npc_id": 100015300, "xy": xy(152, 277)},
        {"event_id": 200002, "npc_id": 100015400, "xy": xy(189, 219)},
        {"event_id": 200003, "npc_id": 100006800, "xy": xy(170, -90), "initial_visible": False}]
    figures = json.loads((ROOT/"build/release/beta/r55/scene-7960801-original-combat-figures-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key in [(200004, "shatal-folded"), (200005, "shatal-combat"), (200006, "domino-combat"), (200007, "hyoh-combat")]:
        info = figures[key]
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": info["native_xy"], "image": {
            "atlas_id": 30000+eid-200000, "name": f"scene_7960801_{key}.png", "event_fields": [*info["size"], 0, 0, 0, 0, 100],
            "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000",
            "source": f"data/events/art/7960801-{key}-original.png", "sha256": info["sha256"],
            "provenance": f"Original8pQHmqu6Lxo:{info['source_seconds']}, complete original {key} body with all owned head/hair/arms/blade/shield/staff/boots/shadow against registered differently occupied same-camera room1. Complete2D ownership, detached head and neck owned together with folded body, no row/column/grid/gap separation. Native aspect x640/410,y1.497. build/release/beta/r55/scene-7960801-original-combat-figures-source.json."}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([372, 707])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400310"]["catalog_row"]["pJ56sAEo"])
    script.move(200001, *xy(152, 295), 3, wait=False)
    script.move(200002, *xy(189, 256), 3)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.pause(25)
    script.move(200002, *xy(189, 295), 2)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.window(True)
    script.say(0)
    script.face(200001, 1)
    script.say(1)
    script.say(2)
    script.move(200001, *xy(152, 256), 2)
    script.face(200002, 1)
    for page in (3, 4, 5):
        script.say(page)
    script.move(200001, *xy(152, 295), 2)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.say(6)
    script.say(7)
    script.music(value["resource_evidence"]["400302"]["catalog_row"]["pJ56sAEo"])
    script.visible(200001, False)
    script.visible(200004, True)
    script.say(8)
    script.say(9)
    script.visible(200004, False)
    script.visible(200001, True)
    script.face(200001, 3)
    script.say(10)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.say(11)
    script.add(87)
    script.say(12)
    script.move(200001, *xy(152, 256), 2)
    script.say(13)
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400320"]["catalog_row"]["pJ56sAEo"])
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200005, True)
    script.visible(200006, True)
    script.face(200003, 0)
    script.visible(200003, True)
    script.move(200003, *xy(170, 140), 3)
    script.visible(200003, False)
    script.visible(200007, True)
    script.pause(60)
    pages = [
        ("Domino", "I don't think we're far enough away yet. We're not out of the woods yet...", 1743.625),
        ("Shatal", "I know. Still, we need to rest...", 1749),
        ("Domino", "...All right.", 1753.375),
        ("Shatal", "Domino... You were right. I'm just a hypocrite sitting on the fence.", 1761),
        ("Shatal", "All I did was worry and not make any decisions.", 1765.625),
        ("Shatal", "It must've been infuriating to watch since you were putting your life on the line as a spy.", 1771.125),
        ("Shatal", "This time though, I've made my choice. I don't want you to die. I'll put my life on the line to prevent that from happening", 1781.875),
        ("Domino", "Shatal...", 1786),
        ("Shatal", "Though, I suppose a beautiful woman like yourself was probably expecting more of a shining knight in armor.", 1796.625),
        ("Domino", "You know, if you're going to act all serious, at least see it through to the end.", 1803.5),
        ("Shatal", "Sorry, no can do. I've got this serious disorder... I can't play it straight for more than a minute a year. Doctor's orders.", 1813.375),
        ("Domino", "Heh. What kind of doctor is that?", 1818.625),
        ("Domino", "You still have all the minutes from the rest of your remaining years.  Why not use them now?", 1828.625),
        ("Shatal", "I'll do what I can. But you gotta take care of me if anything happens.", 1835.125)]
    identities = {"Shatal": "100015300", "Domino": "100015400", "Hyoh": "100006800"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    scene["authored_textures"] = []
    scene["animation_assets"] = {}
    terrain = original["terrain"] + [{"xy": [x, y], "layers": [None]*5} for y in range(22, 25) for x in range(13)]
    scene["native"] = {"format_version": 1033, "map_resource_id": "504102", "room_id": 2, "start_position": [2, 5, 9],
        "camera_origin": [52, 139], "camera_target": [372, 707], "dimensions": [13, 25], "terrain": terrain, "objects": original["objects"],
        "existing_map_extension": {"resource_id": "504102", "cpk": original["source"], "format_version": 1045, "version": 14,
            "sha256": hashlib.sha256((ROOT/original["source"]).read_bytes()).hexdigest()},
        "actors": native_actors, **script.finish(), "provenance": {
            "source": "8pQHmqu6Lxo:1733-1843",
            "map": "Source original504102room1,217/309native features, x1.5664/y1.49558origin51.7356/139.228, rounded52,139camera372707. Exact original thirteen-by-twenty-two terrain cells and whole original atlases, no source object present. User-authorized original-map extension adds room2 with only three blank terrain rows,13x25, preserving every original room/member. 707+692.5=1399.5 requires25rows at known640x1385portrait baseline;640x1136reference; actual-device framing pending. No original room1 edit or art/actor movement.",
            "camera": "Static source1734.5-1841 nearidentity274-418inliers. Initialfull720world walk, ordinarybluecinema for fourteenpages, closingfull-world arrival. No invented camera tracking.",
            "dialogue": "Fourteen exact original English pages, source complete1783.5has no finalperiod after happening, preserved. Source1828.625two spaces afteryears retained. Canonical original Shatal/Domino native tellers; Hyoh has no dialogue here.",
            "actors": "Original15300Shatal/15400Domino Southwalk together then separate, stop at152295/189295, turnWest/East. ShatalNorth39 for seriousadmission, returnsSouth39tofaceDomino, sourcefoldedarmsSouthduringjoke, originalEast fordoctorline, bothNorth before remainingyears, ShatalNorth39forlastbargain. Complete original foldedbody/hair/neck owned together from1796.625 against1761floor.",
            "ending": "Source1836-1842closing coda was absent from the old plan. After finalpagefull-worldreturns, HyohentersfromNorthandstops sourcecell170140South, then originalcompleteheldpinkbladebody. BothShatalNEredblade+largeshield andDominoNorthblackstaffready. Three complete originalsource figures from1841against1734.5 differentlyoccupiedfloor, all weapons/hair/boots/shadowsretained; no fabricated attack or battle shortcut.",
            "music": "SilentPCM confirms310opening1733.10:1740.824offset6.90,1750.94216.90,1780.94446.90. Cue302starts1790.8:1794.8863.22,1800.9829.20,1814.97323.20,1822.25.44131.45. Source1824nearzero,1825-1828zero,1830-1834zero, nativeop87before remainingyears. Closing320starts1835.78,1839.8233.22. Prefetch319isnotactualcue, allworkingbankbytespreserved.",
            "evidence": ["Temporary/story-scene-planning/7960801-action-source.jpg", "Temporary/story-scene-planning/7960801-complete-line-ending-source.jpg", "build/release/beta/r55/scene-7960801-original-room-source.json", "build/release/beta/r55/scene-7960801-camera-source.json", "build/release/beta/r55/scene-7960801-actor-source.json", "build/release/beta/r55/scene-7960801-original-combat-figures-source.json", "build/release/beta/r55/scene-7960801-transitions-audio-source.json", "build/release/beta/r55/scene-7960801-closing-cue-bank-source.json", "build/release/beta/r55/scene-7960801-closing-audio-levels-source.json"],
            "termination": "Standard native op8/op24/op67/op4/op92. No engine changes, bank replacement, compilation or tests claimed."}}
    scene["status"] = "Native Painful Hesitation authored with14exactpages, originalcanyon extension, originalfolded/combatfigures and closingHyoharrival. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration, cumulativeheadless/phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960801")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        target["plan"]["storyboard"].append({"source_seconds": [1836, 1842], "action": "Full-world closing coda: Hyoh approaches fromNorth, allthree ready originalweapons, then blackfade."})
        r.save_source(current)
    print(json.dumps({"mission": "7960801", "pages": 14, "commands": len(script.commands), "original_map_extension": "504102", "new_room": 2, "ready_to_compile": True}))


def native_choice_resolution(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960806")
    def xy(x, y):
        return [round(52+x*640/410), round(214+y*1.497)]
    native_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": xy(263, 400)},
                     {"event_id": 200002, "npc_id": 100015400, "xy": xy(226, 348)},
                     {"event_id": 200003, "npc_id": 100006800, "xy": xy(170, 183), "initial_visible": False}]
    figures = json.loads((ROOT/"build/release/beta/r55/scene-7960806-original-figures-source.json").read_text(encoding="utf8"))["figures"]
    names = [(200004, "shatal-exhausted"), (200005, "domino-crouch"), (200006, "shatal-kneel"), (200007, "shatal-folded"),
             (200008, "domino-prone"), (200009, "shatal-prone"), (200010, "hyoh-held"),
             (200011, "hyoh-draw-0"), (200012, "hyoh-draw-1"), (200013, "hyoh-draw-2"), (200014, "hyoh-draw-3"),
             (200015, "domino-crouch")]
    for eid, key in names:
        info = figures[key]
        position = list(info["native_xy"])
        if eid == 200015:
            position[1] -= round(58*1.497)
        native_actors.append({"event_id": eid, "event_kind": 0, "xy": position, "image": {
            "atlas_id": 30000+eid-200000, "name": f"scene_7960806_{key}_{eid}.png", "event_fields": [*info["size"], 0, 0, 0, 0, 100],
            "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000", "source": f"data/events/art/7960806-{key}-original.png", "sha256": info["sha256"],
            "provenance": f"Exact complete original8pQHmqu6Lxo:{info['source_seconds']} {key}, temporal2D silhouette against vacated1844floor. Entire head/hair/limbs/boots/weapon/contactshadow retained, own safe object bounds and sourceaspect x640/410,y1.497, no row/column/grid/gap artwork separation. Original crouch duplicate offsetonly58sourcepixelsNorth for same observed collapse state. Source report scene-7960806-original-figures-source.json."}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([372, 782])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400303"]["catalog_row"]["pJ56sAEo"])
    script.move(200001, *xy(263, 237), 6, wait=False)
    script.move(200002, *xy(115, 314), 6)
    script.move(200001, *xy(208, 237), 6)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200004, True)
    script.visible(200005, True)
    script.window(True)
    script.say(0)
    script.say(1)
    script.music(value["resource_evidence"]["400201"]["catalog_row"]["pJ56sAEo"])
    script.visible(200004, False)
    script.visible(200001, True)
    script.move(200001, *xy(208, 275), 2)
    script.face(200001, 2)
    script.say(2)
    script.visible(200005, False)
    script.visible(200002, True)
    script.face(200002, 3)
    script.say(3)
    script.say(4)
    script.say(5)
    script.move(200002, *xy(115, 256), 2)
    script.say(6)
    script.face(200002, 1)
    script.say(7)
    script.visible(200001, False)
    script.visible(200006, True)
    script.say(8)
    script.visible(200006, False)
    script.visible(200001, True)
    script.move(200001, *xy(226, 275), 2)
    script.face(200001, 2)
    script.say(9)
    script.say(10)
    script.say(11)
    script.move(200001, *xy(208, 237), 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 3)
    for page in (12, 13, 14):
        script.say(page)
    script.face(200001, 2)
    for page in (15, 16, 17, 18):
        script.say(page)
    script.visible(200001, False)
    script.visible(200007, True)
    script.say(19)
    script.say(20)
    script.visible(200007, False)
    script.visible(200001, True)
    script.face(200001, 0)
    script.add(87)
    script.say(21)
    script.visible(200002, False)
    script.visible(200015, True)
    script.pause(15)
    script.visible(200015, False)
    script.visible(200008, True)
    script.face(200001, 2)
    script.say(22)
    script.add(14, bytes.fromhex("01ff00000303"), wait=True)
    script.visible(200003, True)
    script.face(200003, 1)
    script.pause(45)
    script.add(14, bytes.fromhex("00ff00000303"), wait=True)
    script.move(200003, *xy(170, 159), 3)
    script.visible(200003, False)
    for index in range(4):
        script.visible(200011+index, True)
        script.pause(7)
        script.visible(200011+index, False)
    script.visible(200010, True)
    script.visible(200001, False)
    script.visible(200004, True)
    script.pause(15)
    script.visible(200004, False)
    script.visible(200009, True)
    script.say(23)
    script.say(24)
    script.visible(200010, False)
    script.visible(200003, True)
    script.face(200003, 1)
    script.window(False, force=True)
    script.camera(372, 710, 2)
    script.pause(60)
    pages = [
        ("Shatal", "*Huff huff* Is he still behind us?", 1851),
        ("Domino", "*Huff*... I...don't think so. I don't see any sign of him.", 1857.375),
        ("Shatal", "We did it! We actually did it! We got the heck outta there!", 1865.625),
        ("Domino", "Seems that way. Feels too good to be true.", 1872),
        ("Domino", "Chatal...I owe you an apology.", 1879.125),
        ("Shatal", "For what? For deceiving me this entire time? Or for what you said to me back there?", 1885.875),
        ("Domino", "...Both.", 1890.625),
        ("Domino", "And for one other thing. Worst case scenario, I planned to frame you and set you up to look like the spy.", 1898.625),
        ("Shatal", "Wow, ouch. That's pretty low.", 1904.625),
        ("Shatal", "Oh well, it doesn't matter any more. As long as you apologize for all the abuse you've put me through!", 1912.375),
        ("Domino", "Very well. ...I'm sorry.", 1916.125),
        ("Shatal", "Apology accepted.", 1922.25),
        ("Shatal", "*Sigh* Now what? I'm a wanted man.", 1928),
        ("Domino", "You really didn't think things through. What am I going to do with you?", 1934.125),
        ("Domino", "...If you'd like, you're welcome to come with me.", 1939),
        ("Shatal", "Come with you? To where...? The Children of Hess?", 1945),
        ("Domino", "Yes. With the intel I gathered, there's new hope for rescuing the Mother of Hess. Things are going to get busy, and an extra pair of hands would be welcome.", 1955.75),
        ("Domino", "Of course, I won't force you to do anything you against your beliefs. It's just that you have nowhere else to go, so...", 1962.875),
        ("Shatal", "Now that you mention it... That handsome guy at the hideout told me...", 1973.5),
        ("Shatal", "\"We'd welcome anybody willing to let our comrades go.\"", 1979),
        ("Domino", "Did he really say that to you? That's Ishil for you...", 1985),
        ("Domino", "So...what will you do? Will you...", 1991.25),
        ("Shatal", "Huh...?", 1993.25),
        ("Shatal", "Ngh... Agh..", 1998.25),
        ("Hyoh", "...", 2003)]
    identities = {"Shatal": "100015300", "Domino": "100015400", "Hyoh": "100006800"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds, **({"native_teller": True} if name == "Hyoh" else {})} for name, text, seconds in pages]
    scene["authored_textures"], scene["animation_assets"] = [], {}
    extension = next(s for s in value["scenes"] if s["mission_id"] == "7960801")["native"]["existing_map_extension"]
    original = original_canyon_room(0, "data/client/files/common_lang/sd/map2/04/Ver14_550410300.cpk", "504103")
    scene["authored_textures"] = original["authored_textures"]
    dx, dy = 29, 70
    for actor in native_actors:
        actor["xy"] = [actor["xy"][0]+dx, actor["xy"][1]+dy]
    actor_prefix = len(r.SceneScript.actor(0))
    for command in script.commands:
        raw = bytearray.fromhex(command["payload_hex"])
        if command["op"] == 6 and raw[0] == 0:
            x, y = struct.unpack_from(">hh", raw, 1)
            struct.pack_into(">hh", raw, 1, x+dx, y+dy)
        elif command["op"] == 7 and raw[actor_prefix+1] == 0:
            x, y = struct.unpack_from(">hh", raw, actor_prefix+2)
            struct.pack_into(">hh", raw, actor_prefix+2, x+dx, y+dy)
        command["payload_hex"] = raw.hex()
    scene["native"] = {"format_version": 1033, "map_resource_id": "504102", "room_id": 3, "start_position": [3, 8, 15],
        "camera_origin": [81, 284], "camera_target": [401, 852], "dimensions": original["dimensions"],
        "existing_map_extension": extension, "terrain": original["terrain"], "objects": original["objects"],
        "actors": native_actors, **script.finish(), "provenance": {
            "source": "8pQHmqu6Lxo:1843-2010.875", "map": {"source": original["source"], "original_room": 0, "map_bin_sha256": original["map_bin_sha256"], "texture_hashes": original["texture_hashes"],
                "provenance": "Original blue ledge504103room0 is revealed by next source scene's original required resource. It matches0806source1844with118/157inliers, x1.56562/y1.49693origin81.056/283.811. Parent expressly authorized whole original visual terrain and all188objects imported into existing assigned504102newroom3, preserving original504102rooms0/1and0801room2. Whole original atlas PNGs and nativeUV/position/layer/scale/flip/animation fields, no source atlas edits, no artwork separation. Generated background superseded and not integrated, report retained as provenance history."},
            "camera": "Source initial1844fullworld, regularbluewindowfromhuffpage to Hyoh..., finalfullworldcamera pansNorth48sourcepixels. Original initial401852, final401780, original16x32room covers known640x1385baseline and640x1136reference; actualAndroidframingpending. All authored actor/absoluteop6/op7 coordinates rebased(+29,+70)from52,214to81,284, source-relative placement/actions/dialogue/timingunchanged. Eventwriter1033remainsindependentofmap1045, rawintegercamera speed2retained.",
            "dialogue": "Twenty-five exact original English pages including missedHyoh...at2003. Source printedChatal...Ioweyou, youagainstyourbeliefs and finalNgh... Agh..punctuationpreserved, no correctedguessedwording. Hyohshortlocalteller explicitlynative_tellerTrue, canonical6800identitykept.",
            "opening": "OriginalShatalcell263400Northruns to263237thenWest208237; originalDomino226348goesNorth/Westto115314. Bothwholecrouched/exhaustedsource1851poses, ShatalstandsmovesSouth38to208275Westforcelebration, DominooriginalEaststandsforFeels. DominosstepsNorth58to115256thenNorthforconfession. Shatalbrieforiginalkneel1904thenstand/West18to226275, afteracceptanceNorth38/West18to208237North, thenWestforChildrenandfoldedSouthforquotation.",
            "collapse": "Source1992DominochangeskneelthenproneBEFOREShatalHuh, wholeoriginalsamecrouchtranslatedNorth58sourcepixels thencompleteoriginalprone. Source1994.5redfade/opaqueREDhold1994.75-1995.75, nativeprovenop14RGBff0000fadeout/in, no newopcode. UnderredHyohbecomespresent170183North, movesNorth24to159afterredclears, sourcefourCOMPLETEoriginalreadinessposes1996.375/.5/.625/.75againstvacated1844floor, thenwholeoriginalheldblade. ShataloriginallowkneelthenwholepronebeforeNghpage, bothremain. Hyoh...thenoriginalNorthstowbeforefinalNorthcamerapan. Noinventedlongentrance, attackeffectorunseenrescue.",
            "ownership": "Everyfigurewhole2Dtemporaldeltaobjectagainst1844vacatedfootprint, completehead/hair/body/arms/boots/blade/shadow andsafehalo. OriginalRGBAprivatealphacompositeconfirmswholefigure; rawtransparentRGBisnotownership. ExistingnormalNPCsheetnativeUVsamplingnotartseparation. No row/column/grid/gap frame cuts, no combinedmaster.",
            "music": "Prefetch302/310/320doesnotmatchactualscene. Opening303cave confirmed1846score.755bank2.89and1850.7686.85, stableonset1843.1; fades1854RMS.00159and1858RMS6.53e-6. Source201village starts1859.3afterfirsttwohuffpages,1863score.877offset3.76,1910.98350.66,1950.97626.19afterloop,1970.97445.64. Source1988fades,1990RMS1.38e-8, standardop87beforeSo...question. No matched closingBGM among56existingbanks, preserveactualsilence/effectswithoutguessedcue orbankreplacement. Openingcueanalysis scene-7960806-opening-cues-audio-source.json; actualmusicandlevelsreportsretained.",
            "evidence": ["Temporary/story-scene-planning/scene-7960806-dialogue-source.jpg", "Temporary/story-scene-planning/7960806-action-source.jpg", "Temporary/story-scene-planning/7960806-detailed-action-source.jpg", "Temporary/story-scene-planning/7960806-attack-source.jpg", "build/release/beta/r55/scene-7960806-actor-source.json", "build/release/beta/r55/scene-7960806-original-figures-source.json", "build/release/beta/r55/scene-7960806-generated-background.json", "build/release/beta/r55/scene-7960806-cues-audio-source.json", "build/release/beta/r55/scene-7960806-transition-audio-source.json", "build/release/beta/r55/scene-7960806-audio-levels-source.json"],
            "termination": "Nativeop8andnormalop24/op67/op4/op92, noenginechanges, noaudio-bankreplacement, compilation/testsnotclaimed."}}
    scene["status"] = "Native Choice of Resolution authored with25exactpages, fullblueledge, individualturns/recovery, originalcollapse/redcut/HyohreadinessandfinalNorthpan. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration, cumulativeheadless/phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960806")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        target["plan"]["observed_cast"] = ["Domino", "Shatal", "Hyoh"]
        ending = {"source_seconds": [1992, 2006], "action": "Domino falls first, Shatal says Huh, opaque red cut reveals Hyoh behind them; original north blade readiness, Shatal falls, Hyoh says ..., then stows his blade before the camera pans north."}
        target["plan"]["storyboard"] = [beat for beat in target["plan"]["storyboard"] if beat.get("source_seconds") != [1992, 2006]]+[ending]
        r.save_source(current)
    print(json.dumps({"mission": "7960806", "pages": 25, "commands": len(script.commands), "original_map_extension": "504102", "new_room": 3, "ready_to_compile": True}))


def native_their_path_ahead(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7960808")
    palace_path = "data/client/files/common_lang/sd/map2/05/Ver11_550510600.cpk"
    night_path = "data/client/files/common_lang/sd/map2/04/Ver14_550410300.cpk"
    original = original_canyon_room(2, palace_path, "505106")
    terrain = [{"xy": [cell["xy"][0], cell["xy"][1]+2], "layers": cell["layers"]} for cell in original["terrain"]]
    terrain += [{"xy": [x, y], "layers": [None]*5} for y in range(2) for x in range(13)]
    objects = json.loads(json.dumps(original["objects"]))
    for obj in objects:
        for part in obj["parts"]:
            part["translation"][1] += 116
    extension = {"resource_id": "505106", "cpk": palace_path, "format_version": 1046, "version": 11,
                 "sha256": hashlib.sha256((ROOT/palace_path).read_bytes()).hexdigest()}
    def palace_xy(x, y):
        return [round(52+x*640/410), round(168+y*1.497)]
    def night_xy(x, y):
        return [round(81+x*640/410), round(284+y*1.497)]
    opening_actors = [{"event_id": 200001, "npc_id": 100007400, "xy": palace_xy(135, 301)},
                      {"event_id": 200002, "npc_id": 100006800, "xy": palace_xy(208, 353)}]
    opening = r.SceneScript(cinema_continuous=True)
    opening.initialize([372, 823])
    opening.music(value["resource_evidence"]["400307"]["catalog_row"]["pJ56sAEo"])
    opening.face(200001, 1, wait=False)
    opening.face(200002, 1, wait=False)
    opening.camera(372, 736, 2)
    opening.say(0)
    opening.say(1)
    opening.say(2)
    opening.move(200001, *palace_xy(135, 650), 3)
    opening.visible(200001, False)
    opening.add(119, struct.pack(">4i", 1, 4, 6, 12))
    middle_actors = [{"event_id": 200002, "npc_id": 100006800, "xy": palace_xy(208, 353)}]
    middle = r.SceneScript(cinema_continuous=True)
    middle.initialize([372, 736])
    middle.face(200002, 1)
    for index in (3, 4, 5):
        middle.say(index)
    middle.move(200002, round(52+208*640/410), round(458+295*1.497)+116, 3, wait=False)
    middle.camera(372, 1142, 3)
    middle.face(200002, 0)
    middle.say(6)
    middle.say(7)
    middle.add(14, bytes.fromhex("010000000303"), wait=True)
    middle.add(87)
    middle.add(119, struct.pack(">4i", 2, 0, 6, 10))
    night_actors = [{"event_id": 200001, "npc_id": 100015300, "xy": night_xy(208, 237), "initial_visible": False},
                    {"event_id": 200002, "npc_id": 100015400, "xy": night_xy(115, 256), "initial_visible": False}]
    figures = json.loads((ROOT/"build/release/beta/r55/scene-7960806-original-figures-source.json").read_text(encoding="utf8"))["figures"]
    for eid, key in [(200003, "shatal-prone"), (200004, "domino-prone"), (200005, "shatal-exhausted"), (200006, "domino-crouch")]:
        info = figures[key]
        position = [info["native_xy"][0]+29, info["native_xy"][1]+70]
        if eid == 200006:
            position[1] -= round(58*1.497)
        night_actors.append({"event_id": eid, "event_kind": 0, "xy": position, "image": {
            "atlas_id": 30000+eid-200000, "name": f"scene_7960808_{key}.png", "source": f"data/events/art/7960806-{key}-original.png",
            "sha256": info["sha256"], "event_fields": [*info["size"], 0, 0, 0, 0, 100],
            "page_image_hex": "0000000000000000030000", "page_flags_hex": "00000000",
            "provenance": "Complete original same-blue-ledge figure already recovered for7960806 against vacated1844floor. Entire head/hair/body/limbs/boots/shadow, exact source colors and native aspect, reused directly. Source physical floor unchanged, uniform registration+29,+70; original Domino crouch translated North58sourcepixels to observed recovery position. No generated pose, master substitution or row/column/grid/gap separation."}})
    balloon = json.loads((ROOT/"build/release/beta/r55/scene-7960808-original-balloon-source.json").read_text(encoding="utf8"))
    night_actors.append({"event_id": 200007, "event_kind": 0, "xy": balloon["native_xy"], "image": {
        "atlas_id": 30007, "name": "scene_7960808_original_music_note.png", "source": balloon["native_strip"], "sha256": balloon["native_sha256"],
        "event_fields": [76, 76, 0, 0, 0, 0, 100], "page_image_hex": "0000000001040800030000", "page_flags_hex": "00000000",
        "provenance": balloon["ownership"]+" "+balloon["packing"]}})
    ending = r.SceneScript(cinema_continuous=True)
    ending.initialize([401, 745])
    ending.visible(200003, True)
    ending.visible(200004, True)
    ending.add(87)
    ending.add(14, bytes.fromhex("000000000303"), wait=True)
    ending.camera(401, 852, 2)
    for index in (8, 9, 10, 11):
        ending.say(index)
    ending.music(value["resource_evidence"]["400201"]["catalog_row"]["pJ56sAEo"])
    ending.visible(200004, False)
    ending.visible(200006, True)
    ending.pause(20)
    ending.visible(200003, False)
    ending.visible(200005, True)
    for index in range(12, 19):
        ending.say(index)
    ending.visible(200005, False)
    ending.visible(200006, False)
    ending.visible(200001, True)
    ending.visible(200002, True)
    ending.face(200002, 3)
    ending.move(200001, *night_xy(171, 256), 2)
    ending.face(200001, 2)
    ending.say(19)
    ending.say(20)
    ending.visible(200007, True)
    ending.say(21)
    ending.window(False, force=True)
    ending.pause(45)
    ending.visible(200007, False)
    ending.camera(401, 780, 2)
    ending.pause(60)
    pages = [
        ("Nazuu of the Kappa Star", "Reporting, my lord. The spy and her accomplice are dead...by the hand of Hyoh.", 2020),
        ("Emperor of Aldore", "You did well to monitor Hyoh. You may stand down now.", 2025.375),
        ("Nazuu of the Kappa Star", "...", 2028),
        ("Emperor of Aldore", "You've accomplished your mission, Hyoh.", 2040.125),
        ("Emperor of Aldore", "I have high expectations of you. Do not disappoint me.", 2046.375),
        ("Hyoh", "My emperor.", 2050.875),
        ("Hyoh", "More...", 2061),
        ("Hyoh", "I need to become even more heartless...", 2066),
        ("Domino", "Chatal... Are you still there?", 2085.375),
        ("Shatal", "I'm not sure... I see a rainbow-colored river like something out of a dream... You think this is the afterlife?", 2097.5),
        ("Shatal", "But I...don't have any gil to pay the toll... You think you could cover me?", 2106.125),
        ("Domino", "...If you can still joke around, there's nothing to worry about...", 2112.625),
        ("Shatal", "But...why aren't we dead?", 2117.375),
        ("Domino", "I don't know... Somehow...I don't think we'd be here if Hyoh truly wanted us dead.", 2126),
        ("Shatal", "So...does that mean Hyoh really is a good guy?", 2131.75),
        ("Domino", "I...don't know that, either.", 2137.5),
        ("Shatal", "Ugh! Come on people!", 2142.625),
        ("Shatal", "Why does everybody have to be so complicated? Lying or acting all contradictory...", 2150),
        ("Domino", "Sorry...", 2152.5),
        ("Shatal", "Keep it simple and clean. And Domino... About your offer. Take me with you.", 2163.25),
        ("Shatal", "I'm crazy about you. How's that for simple?", 2167.875),
        ("Domino", "...A little too simple and clean. But it's hard to let it go.", 2174.25)]
    identities = {"Nazuu of the Kappa Star": "100007400", "Hyoh": "100006800", "Shatal": "100015300", "Domino": "100015400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    scene["dialogue"] = [{"display_name": name, "text": text, "source_seconds": seconds,
        **({"actor_npc_id": identities[name]} if name in identities else {}),
        **({"native_teller": True} if name in ("Hyoh", "Emperor of Aldore") else {})} for name, text, seconds in pages]
    scene["authored_textures"], scene["animation_assets"] = original["authored_textures"], {}
    palace_common = {"format_version": 1033, "map_resource_id": "505106", "room_id": 4, "start_position": [4, 6, 12],
        "camera_origin": [52, 168], "camera_target": [372, 736], "dimensions": [13, 36], "terrain": terrain, "objects": objects,
        "existing_map_extension": extension}
    middle_native = {**palace_common, "script_binding": ["397960804", "796080104", 3], "actors": middle_actors,
        "commands": middle.commands, "label_command_indices": [], "handoff_command_index": len(middle.commands)-1,
        "provenance": {"source": "8pQHmqu6Lxo:2033-2077", "continuity": "Same exact appended palace room4 after Nazuu leaves, no source black transition between palace reports. Hyoh remains original North6800; Emperor offscreen exact local teller. Source2053-2057 Hyoh walksSouth214sourcepixels while camera pansSouth406nativepixels, then originalSouthpose for two vow pages. Actual black after heartless line before original night transfer. Preserve original script397960804v3; event writer1033 raw integer speeds independent of map1046. BGM307 continues without restart from first part; stop only at actual black."}}
    night_native = {"format_version": 1033, "script_binding": ["397960805", "796080105", 5], "map_resource_id": "504103", "room_id": 0,
        "start_position": [0, 6, 10], "camera_origin": [81, 284], "camera_target": [401, 745], "dimensions": [16, 32],
        "existing_map": {"resource_id": "504103", "cpk": night_path, "format_version": 1045,
            "sha256": hashlib.sha256((ROOT/night_path).read_bytes()).hexdigest()}, "actors": night_actors, **ending.finish(),
        "provenance": {"source": "8pQHmqu6Lxo:2077-2180.041", "map": "Intact original504103room0,16x32format1045, all original members and188objects untouched. Source2159.741matches144/223features, origin81,284;2078origin177camera745then2085origin284camera852;2178origin212camera780. No map-art fallback or original room edit. All targets fit known640x1385baseline and640x1136reference, actual-device framing pending.",
            "recovery": "Source actual prone originalpair persists through joking aboutgil andafterlife. Domino recoversfirst2114to whole originalcrouch, Shatal follows2115to complete lowcrouch, before whyaren'twedead. Bothremaincrouched untilafterDominoSorry2152.5. BothoriginalnormalNPCsstand; ShatalSouth19/West37to171256facesWestatDomino115256Eastforconfession. No invented resurrection or walkoff.",
            "balloon": "Four complete original white/redmusicnote bubble phases2174.75/.875/2175/.125 against same-camera2163ownedin2D, full circle/note/pointer and sourceposition. Nativefourpattern8tickstrip ofalreadyownedwholeframes, no row/grid/gap separation. Appearsaftercrazyconfession, persistswhilefinalDomino reply and brief full-worldhold, disappearsbeforeNorth48sourcepixelcamerapan.",
            "music": "Initial night has no matched303/308prefetchcue. Nativeop87stops307atrealblack; no inventedreplacementbank. Actual201village starts2113.25afterjoke:2114score.657offset.77,2118.9874.75,2120.9756.75,2125.76511.75,2150.94236.67,2170.71656.65. Existingbanksunchanged.",
            "termination": "Only this final original397960805v5part uses standardop24/op67/op4/op92completion; all22pages remain originalnativeop8, no scene shortcut or engine changes."}}
    scene["native"] = {**palace_common, "camera_origin": [52, 255], "camera_target": [372, 823], "actors": opening_actors,
        "commands": opening.commands, "label_command_indices": [], "handoff_command_index": len(opening.commands)-1,
        "additional_event_parts": [middle_native, night_native], "provenance": {
            "source": "8pQHmqu6Lxo:2010.875-2180.041", "dialogue": "Twenty-two exact original English pages, including omittedNazuu...at2028. Emperor remains source-owned offscreenlocalteller, no guessedmaster. SourceChatalspelling and all originalellipses/punctuationpreserved. Hyohshortlocalteller explicitlynative_tellerTrue, canonical6800identitykept.",
            "palace": "Original505106room2 all exact terrain and188objects cloned into NEWroom4 with two blank top rows, entire terrain/object/actor/cameraY+116. Originalmap0/1/2/3preserved. Nativeclone13x36, known640x1385baseline needs camera620+116=736above692.5lowerbound; first707+116=823, later1026+116=1142; source640x1136reference and actualphoneframingpending. Whole original atlas PNGs and nativeUV/scale/layer/flip/animation fields, no guessed backing or engine edits. Eventheader1033independentoforiginalmap1046.",
            "cast": "OriginalNazuu100007400explicit58x116frame with preservedcollision/display/timing; source2014Northpose5cell135301error22.40. OriginalHyoh6800Northcell208353error16.31/14.00; NazuuSouthdeparture afterownellipsis, Hyohstaysforreport. No visible emperor is added.",
            "parts": "Preserve all three authoritative Exvius script masters:397960803v5palaceNazuu report/departure,397960804v3continuousHyohreport/vow,397960805v5night. The first two use one byte-identical appended palace room4; final uses intact original504103room0. Firstprogress handoff has no invented blackfade; secondfollowsactualblack. Only finalpartcompletesnormally.",
            "music": "Actual307castle throughoutpalace:2016.981bank5.04,2024.80713.04,2065.96952.88, continuouslyadvancingfrom2010.96. No restartatfirstsame-map boundary. Stopatactualblack2070+, actual201night cue2113.25afterjoke, allworkingbanksunchanged.",
            "evidence": ["Temporary/story-scene-planning/scene-7960808-dialogue-source.jpg", "Temporary/story-scene-planning/7960808-action-source.jpg", "Temporary/story-scene-planning/7960808-recovery-source.jpg", "build/release/beta/r55/scene-7960808-original-rooms-source.json", "build/release/beta/r55/scene-7960808-night-camera-source.json", "build/release/beta/r55/scene-7960808-actor-source.json", "build/release/beta/r55/scene-7960808-original-balloon-source.json", "build/release/beta/r55/scene-7960808-audio-source.json", "build/release/beta/r55/scene-7960808-night-transition-audio-source.json", "build/release/beta/r55/scene-7960808-report-continuity-source.json"],
            "termination": "Standard native dialogue andfinalcompletion; no bank replacement, engine change, compilation or tests claimed."}}
    for native in (scene["native"], middle_native):
        set_native_npc_frame_dimensions(native)
    scene["status"] = "Native Their Path Ahead authored with22exactpages, three originalscriptparts, preservedpalaceroomclone, Nazuu departure, Hyoh vow and originalnightrecovery/confession. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Three-part native scene ready for serialized integration, cumulativeheadless/phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "7960808")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        r.save_source(current)
    print(json.dumps({"mission": "7960808", "pages": 22, "commands": [len(part.commands) for part in (opening, middle, ending)], "original_script_parts": 3, "ready_to_compile": True}))


def native_falling_apart(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8010101")
    original = "data/client/files/common_lang/sd/map/51/Ver37_151010500.cpk"
    def xy(x, y):
        return [round(398.63980794+x*1.5902826784), round(197.24555649+y*1.61526183255)]
    identities = {"Veritas of the Light": "100002000", "Veritas of the Flame": "100001800",
                  "Veritas of the Heavens": "100001600", "Veritas of the Waters": "100001700", "Veritas of the Earth": "100001900"}
    native_actors = [
        {"event_id": 200001, "npc_id": 100002000, "xy": xy(151, 129), "initial_visible": False},
        {"event_id": 200002, "npc_id": 100001800, "xy": xy(132, 720), "initial_visible": False},
        {"event_id": 200003, "npc_id": 100001600, "xy": xy(132, 756), "initial_visible": False},
        {"event_id": 200004, "npc_id": 100001700, "xy": xy(199, 756), "initial_visible": False},
        {"event_id": 200005, "npc_id": 100001900, "xy": xy(169, 792), "initial_visible": False},
        {"event_id": 200006, "npc_id": 100002000, "xy": xy(41, 129), "initial_visible": False,
         "npc_image_settings_hex": struct.pack(">hhBBBBBBB", 0, -232, 1, 4, 20, 0, 2, 0, 0).hex()}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 805])
    script.window(False, force=True)
    script.music(value["resource_evidence"]["400303"]["catalog_row"]["pJ56sAEo"])
    script.face(200006, 3, wait=False)
    script.visible(200006, True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(120)
    script.add(121, r.native_string("event_title_801.png")+struct.pack(">i", 180))
    for ident, position in [(200002, (132, 237)), (200003, (132, 273)), (200004, (199, 273)), (200005, (169, 309))]:
        script.visible(ident, True)
        script.move(ident, *xy(*position), 4, wait=False)
    script.move(200006, *xy(151, 129), 2)
    script.visible(200006, False)
    script.visible(200001, True)
    for ident in range(200001, 200006):
        script.face(ident, 1, wait=False)
    script.add(1)
    script.window(True)
    script.say(0)
    script.face(200001, 0)
    for index in (1, 2, 3, 4):
        script.say(index)
    script.face(200005, 0)
    script.say(5)
    script.face(200005, 1, wait=False)
    for ident in (200002, 200003, 200004):
        script.face(ident, 0, wait=False)
    script.add(1)
    for index in range(6, 14):
        script.say(index)
    script.face(200005, 0)
    script.say(14)
    script.say(15)
    script.move(200001, *xy(151, 147), 2)
    script.face(200001, 0, wait=False)
    for ident in (200002, 200003, 200004, 200005):
        script.face(ident, 1, wait=False)
    script.add(1)
    script.say(16)
    script.say(17)
    script.say(18)
    script.face(200001, 1)
    script.say(19)
    script.face(200001, 0)
    script.say(20)
    script.face(200004, 0, wait=False)
    script.face(200002, 0)
    script.say(21)
    script.face(200003, 3)
    script.say(22)
    script.face(200001, 1)
    script.pause(60)
    pages = [
        ("Veritas of the Flame", "You've been burning the midnight oil, Lightlord. The gate, again?", 66.125),
        ("Veritas of the Light", "Flamelord. Fellow Veritas...", 70),
        ("Veritas of the Light", "This is nothing. What we truly require is a thorough investigation of the gate.", 75.375),
        ("Veritas of the Light", "Only five years remain until the day of reckoning. Then we shall have our revenge on Aldore.", 80.25),
        ("Veritas of the Heavens", "Seven hundred years... It's been an excruciating wait.", 83.875),
        ("Veritas of the Earth", "Yet we still have another five years.", 86.125),
        ("Veritas of the Earth", "Say, what do you all think of this?", 90.375),
        ("Veritas of the Earth", "As a warm up, how about we go on a grand tour of destruction across Lapis!?", 95.625),
        ("Veritas of the Waters", "Oh my... Not a bad idea, even for you Earthlord. I quite like the sound of it.  Allow me to join.", 100.5),
        ("Veritas of the Waters", "The people on Lapis were nothing more than helpless, whimpering fools before we gave them the means to build cities and countries...", 107.375),
        ("Veritas of the Waters", "And yet, you all still remember what those brazen ingrates did, don't you?", 111.125),
        ("Veritas of the Waters", "Before we depart, I believe we're due a little recompensation.", 114.25),
        ("Veritas of the Heavens", "You mean that war some hundreds of years ago? How long do you mean to hold a grudge over something as trivial as that?", 119.375),
        ("Veritas of the Flame", "Heavenlord is right. We need not concern ourselves with those insects.", 125),
        ("Veritas of the Earth", "Come on, we all deserve to have a little fun! I didn't realize 700 years and no play could turn Jack into such a dull boy.", 132.625),
        ("Veritas of the Flame", "Perhaps you need a reminder about our true objective?", 134.625),
        ("Veritas of the Light", "Enough of this bickering. Fighting amongst ourselves will get us nowhere. We must be united if our wish is to come to fruition.", 140.375),
        ("Veritas of the Heavens", "You speak of unity? Perhaps it is Darklord and Boltlord you should be lecturing.", 145),
        ("Veritas of the Waters", "Right, Lightlord... How long do those two mean to wander about Lapis?", 150.375),
        ("Veritas of the Light", "Darklord...  Boltlord...", 153.125),
        ("Veritas of the Light", "Th-they will join with us soon. Fear not.", 156.375),
        ("Veritas of the Waters", "Oh? I wonder about that. Perhaps they now live as one with the people of Lapis.", 161.125),
        ("Veritas of the Heavens", "I refuse to believe that. I will not tolerate such folderol.", 164.375)]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": identities[name], "text": text, "source_seconds": seconds} for name, text, seconds in pages]
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    title = json.loads((ROOT/"build/release/beta/r55/scene-8010101-title-source.json").read_text(encoding="utf8"))
    scene["authored_textures"], scene["animation_assets"] = [], {}
    scene["native"] = {"format_version": 1033, "map_resource_id": "251105", "room_id": 11, "start_position": [11, 12, 14],
        "camera_origin": [399, 197], "camera_target": [725, 805], "dimensions": [25, 40],
        "existing_map": {"resource_id": "251105", "cpk": original, "format_version": 1046, "sha256": hashlib.sha256((ROOT/original).read_bytes()).hexdigest()},
        "title_asset": {"path": "data/events/art/8010101-piercing-light-title-original.png", "name": "event_title_801.png", "sha256": title["sha256"], "provenance": title["ownership"]},
        "actors": native_actors, **script.finish(), "provenance": {
            "source": "QzrLl-d6Wpo:52.25-167.625",
            "binding": "Mission8010101 and authoritative script398100101 remain unchanged. Exact local resource version1 survives; original filename/binding is absent. Parent-authorized reconstructed native event/SPR6 filename810010101 follows the authoritative script's810 family, not an invented mission renumbering or archive master substitution.",
            "map": "Intact original251105 Ver37_151010500.cpk room11, 25x40, format1046 and all137 original objects/member bytes preserved. Source92.631 registration165/235 inliers proves this library, with sx1.5902826784/sy1.61526183255 and source origin398.6398,197.2456. No generated room or atlas replacement.",
            "camera": "STATIC source camera throughout. One measured normalized game-content rectangle[4,32,407,720] excludes this recording's actual iOS status strip and narrow side borders. Source color boundaries and separate registration axes give content-center native camera725805. Native actor projection uses original registration directly, not Domain/Hyoh margins. Measured source geometry is not actual Android geometry. Intact25x40 room independently covers known640x1385 authored portrait baseline and640x1136 reference; actual device framing remains pending.",
            "cast": "All five exact original armored forms: Heavens1600, Waters1700, Flame1800, Earth1900 and Light2000, canonical Exvius masters and English names retained. Source fits9.25-18.9 RGB error. Authoritative F_NPC_MST7DTnc2Lt declares58x116 for four and116x116 for Flame, matching whole original sheet geometry and source. Set only native frame-size shorts, preserve collision/display186 and normal timing/direction defaults.",
            "opening": "Full original world and title before blue dialogue. Light starts North at source41129 and moves East to151129 while still facing the bookshelves. Complete original2000 duplicate uses signed UVY-232, East direction row348 gives original North row116; setEast while hidden, use no other direction while compensated, then restore normalNorth master. This is the pinned original signed-pixel page UV contract, no new opcode or generated pose. Other four walk North in the recorded formation from below the full source view to Flame132237, Heavens132273, Waters199273 and Earth169309. Entry starting points below the viewport are authored route extents, not claimed recovered bytecode.",
            "title": title["ownership"],
            "dialogue": "Twenty-three exact original English pages. Preserve warm up, Lapis!?, source double spacing before Allow and Boltlord, all 700-years wording and folderol. Original canonical native tellers, no guessed short names or missing replies.",
            "actions": "Light turnsSouth for her reply. Earth turnsSouth for anotherfiveyears, thenNorth while Flame/Heavens/Waters turnSouth to him. EarthSouth for littlefun; Light stepsSouth18 sourcepixels and the other four turnNorth for her objection. LightNorth for Darklord/Boltlord, South to reassure them; Waters andFlameSouth for her doubt, HeavensEast for finalrefusal. Finally LightNorth tobookshelves. All five remain in the actual166.5 closing tableau; the old plan's proposed dispersal is not shown and is not added.",
            "music": "Existing400303 la303_dungeon_cave1.acb is source-confirmed throughout:54 score.992 offset1.68,68 .98615.68,110 .98557.68,150 .98629.91 afterloop,162 .98541.91. Stable onset52.32. No bank replacement or guessed extra cue.",
            "evidence": ["Temporary/story-scene-planning/8010101-initial-source.jpg", "Temporary/story-scene-planning/scene-8010101-dialogue-source.jpg", "build/release/beta/r55/scene-8010101-content-geometry-source.json", "build/release/beta/r55/scene-8010101-action-actors-source.json", "build/release/beta/r55/scene-8010101-title-source.json", "build/release/beta/r55/scene-8010101-audio-source.json"],
            "termination": "Normal native op8 dialogue and op24/op67/op4/op92 completion. No engine edit, compilation, playback or tests claimed."}}
    set_native_npc_frame_dimensions(scene["native"])
    scene["status"] = "Native Falling Apart at the Seams authored with23 exact pages, original library/five Veritas forms, complete original title, North-facing shelf motion and recorded dispute/turns. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration; cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "8010101")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        target["plan"]["storyboard"][2]["action"] = "Preserve the actual direction changes and Light's short South step. All five remain at the final hold; no departure is shown."
        r.save_source(current)
    print(json.dumps({"mission": "8010101", "pages": 23, "commands": len(script.commands), "original_map": "251105", "ready_to_compile": True}))


def native_citra_agony(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8010107")
    relative = "data/client/files/common_lang/sd/map/21/Ver61_121020100.cpk"
    original = original_canyon_room(7, relative, "222101")
    actor = {"event_id": 200001, "npc_id": 100005500, "xy": [1227, 1392]}
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([1247, 1500])
    script.face(200001, 2)
    script.music(value["resource_evidence"]["400106"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(30)
    script.say(0)
    script.say(1)
    script.face(200001, 1)
    script.say(2)
    script.say(3)
    script.face(200001, 2)
    script.say(4)
    script.say(5)
    script.say(6)
    script.move(200001, 1227, 1247, 2, wait=False)
    script.camera(1247, 1355, 2)
    script.face(200001, 1)
    script.say(7)
    script.face(200001, 2)
    script.say(8)
    script.say(9)
    script.pause(45)
    pages = [
        ("700 years since we came to Lapis... A lot has happened in these seven long centuries.", 567),
        ("At one point, we even tried to help the people of this world.", 570.5),
        ("Hah. What fools we were. Our bodies are incapable of aging or dying. The common man could not hope to comprehend us, much less coexist with us.", 581.125),
        ("The people of Lapis came to distrust us, spurn us, and finally, they tried to eliminate us.", 586.625),
        ("After the wars that followed... we wandered, never staying in one place for too long...", 594.25),
        ("We must return to Paladia... to reclaim our true home and the time we've lost.", 600.125),
        ("We must, and yet...the Sworn Eight are all scattered...", 605.625),
        ("Darklord, we need you. Your charisma naturally drew everyone to you.", 613.625),
        ("Seeing your face would be enough. Having you at our...", 618.875),
        ("...at my side... would be enough for me.", 623.125)]
    scene["actors"] = [{"name": "Citra", "npc_id": "100005500", "npc_asset": "npc100005500.png",
        "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT=100005500", "data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_100005500"]}]
    scene["dialogue"] = [{"display_name": "Citra", "actor_npc_id": "100005500", "text": text, "source_seconds": seconds} for text, seconds in pages]
    scene["authored_textures"], scene["animation_assets"] = original["authored_textures"], {}
    terrain = original["terrain"] + [{"xy": [x, y], "layers": [None]*5} for y in range(36, 38) for x in range(50)]
    scene["native"] = {"format_version": 1033, "map_resource_id": "222101", "room_id": 29, "start_position": [29, 21, 24],
        "camera_origin": [921, 893], "camera_target": [1247, 1500], "dimensions": [50, 38], "terrain": terrain, "objects": original["objects"],
        "existing_map_extension": {"resource_id": "222101", "cpk": relative, "format_version": 1046, "version": 61,
            "sha256": hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()}, "actors": [actor], **script.finish(),
        "provenance": {
            "source": "QzrLl-d6Wpo:560.125-625.625",
            "binding": "Preserve mission8010107 and authoritative Exvius script398100102, exact local version3. Original filename/binding absent, reconstructed810010102 follows the parent-approved authoritative810 resource family. No mission renumbering or archive master substitution.",
            "map": {"source": relative, "original_room": 7, "visually_matching_room": 28, "map_bin_sha256": original["map_bin_sha256"],
                "texture_hashes": original["texture_hashes"], "provenance": "Original rooms7/28 have matching50x36 visual terrain and283 source objects; their original name/event records differ and remain untouched. Existing room7 supplies this exact matching visual clone into parent-reserved NEWroom29. Original IDs4..28 all preserved. Append only two blank bottom rows, native50x38. Whole original atlas PNGs and exact original UV, position, layer, flip, scale and animation setting/pattern/interval fields are retained. No generated scenery, map replacement or object omission."},
            "portrait": "Known640x1385 authored portrait baseline requires initial1500+692.5=2192.5px bottom extent. Original36rows=2088 would clamp; only newclone adds2blankrows to2204, preserving every source art/actor/camera coordinate.640x1136 reference is recorded separately, actual Android framing pending. Original rooms remain byte-for-byte unchanged.",
            "camera": "Use the one measured Qzr game-content rectangle[4,32,407,720], not Domain or Hyoh projection. Source583.05 original registration sx1.5875968/sy1.614921 origin920.9664,892.8461 with33/65inliers gives content-center camera12471500. Source617.765 has20/44inliers origin920.6238,748.5021 and content-center12471355. Rounded actor sourcecell193309 maps12271392 initially and12271247 finally. Original Citra movesNorth145nativepx while camera tracksNorth145, no horizontal travel.",
            "actor": "Exact original civilian Citra100005500, whole232x232 sheet, normal58px frame and original186display/default timing. Source stationaryWestpose10 at562/567/592/605/617; Northposes6at580and612, movingNorth5at609. Measured RGB errors21-29 include moving original mist. No armored Lightlord substitution, generated hair/body or invented pose.",
            "action": "Scene opens with Citra already standingWest on the catwalk and bluecinema present, including its initial blank hold. No unobserved entrance is added. TurnsNorth for Hah and the people's rejection, West for the wars/return/scattered pages. After scattered she movesNorth with the camera, remainsNorth for Darklord, turnsWest for the face/my-side confession. She remainsstandingWest through the closing fade, no final departure or extra walking added.",
            "machinery": "All283 original map objects and their complete atlas PNGs retain source animation metadata, so original rotating fans, cloud/mist layers, suspended chains and chest remain the native scenery. No replacement animation, independent generated fan action or engine edits.",
            "dialogue": "Ten exact complete original English pages. The planned570frame ended before punctuation; original570.5/571/571.5 proves final world. and is retained. Source our... then ...at my side... remains two pages, original ellipses and700years/SwornEight wording retained. Canonical English Citra teller.",
            "music": "Working400106 la106_event_bonds.acb confirmed563score.986offset3.16,580.99020.16,602.98642.16,620.98260.16, stable onset559.84. Existing bank bytes preserved, no guessed cue.",
            "evidence": ["Temporary/story-scene-planning/8010107-action-source.jpg", "Temporary/story-scene-planning/scene-8010107-dialogue-source.jpg", "Temporary/story-scene-planning/8010107-complete-help-line-source.jpg", "build/release/beta/r55/scene-8010107-original-room-source.json", "build/release/beta/r55/scene-8010107-final-camera-source.json", "build/release/beta/r55/scene-8010107-actor-source.json", "build/release/beta/r55/scene-8010107-audio-source.json"],
            "termination": "Normal native op8 dialogue and op24/op67/op4/op92 completion. Event header1033 keeps established integer camera/movement operands independently of map1046. No engine edit, compilation, playback or tests claimed."}}
    scene["status"] = "Native Citra's Agony authored with10 complete English pages, original catwalk/civilian sprite, preserved machinery and recorded North tracking/private confession. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration; cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "8010107")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        target["plan"]["storyboard"][0]["action"] = "Citra is already standing West at the opening; later she moves North while the camera tracks."
        target["plan"]["storyboard"][2]["action"] = "After the North walk she turns West for the final confession and remains standing through the fade."
        r.save_source(current)
    print(json.dumps({"mission": "8010107", "pages": 10, "commands": len(script.commands), "original_map_extension": "222101", "new_room": 29, "ready_to_compile": True}))


def shifty_man_walk_asset():
    import recreate_story_scenes as r
    path = ROOT/"data/events/art/8010201-shifty-man-walk-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, labels, stats, centers = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 32).astype(np.uint8))
    bodies = [i for i in range(1, len(stats)) if stats[i, 4] > 5000]
    references = [[232, 162], [492, 158], [758, 157], [1026, 158],
                  [232, 452], [494, 447], [758, 446], [1023, 447],
                  [231, 738], [495, 749], [756, 734], [1022, 746],
                  [234, 1030], [496, 1041], [756, 1029], [1026, 1041]]
    selected = [min(bodies, key=lambda i: np.linalg.norm(centers[i]-point)) for point in references]
    if len(bodies) != 16 or len(set(selected)) != 16:
        raise ValueError("All sixteen complete visitor figures need unambiguous2D ownership")
    pivots = []
    for index, ident in enumerate(selected):
        ys, xs = np.nonzero((labels == ident) & (rgba[:, :, 3] > 240))
        if not len(xs):
            raise ValueError("An original generated figure lost its opaque boots")
        pivots.append([[232, 493, 757, 1025][index % 4], int(ys.max())])
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "alpha_threshold": 32, "frame_count": 16, "frame_component_groups": [[i] for i in selected],
        "components": {str(i): stats[i].tolist() for i in selected}, "frame_size": [100, 130],
        "source_pivots": pivots, "target_pivot": [50, 100], "normalization": "uniform", "frame_ticks": 8,
        "ownership": "Sixteen COMPLETE individual visitor silhouettes, including all hair/hands/boots and nearby dark contact shadows. Reviewed2D component identity plus opaque boot ground pivots, one common normalization, no row/column/grid/gap artwork separation. South0-3,North4-7,West8-11,East12-15 are explicit semantic action order; native four-direction packing consumes already owned whole frames.",
        "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "QzrLl-d6Wpo:856.5-920.875",
            "generation": "Each full16-frame four-direction walking action was generated in ONE Codex CLI native imagegen call. First whole action rejected for repeated leading legs; second whole action corrected gait but had pale floor discs; final whole action preserves alternating limbs and uses small dark contact shadows. No individual frame calls or master-then-frame workflow.",
            "lookup": "One targeted Data dump --hidden --no-ignore lookup of *2001010* and *Shifty* returned seven unique generic male sheets200101000..060 in npc1.cpk; direct complete native pose views showed different outfits. No further search. Source-owned whole-body attempts retained inseparable mesh/rug fragments and were rejected, not integrated. No unverified NPC master created.",
            "generation_report": "build/release/beta/r55/scene-8010201-generated-shifty-walk.json",
            "limitations": "Generated adaptation, not original pixels. Hair/eyes and clothing details differ slightly; some profile neutral poses naturally overlap far limbs and shadow edges are firmer than source. Whole corrected alternating gait and exact source costume colors are retained."}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    directions = [list(range(start, start+4)) for start in (0, 4, 8, 12)]
    asset["native_directional_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames, direction_frame_indices=directions)).hexdigest()
    return asset


def native_resourceful_repairman(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8010201")
    path = ROOT/"data/events/art/8010201-repair-workshop-background.png"
    art_provenance = "approved_offline_adaptation, user-authorized2026-12-16. Missing298101 family: one Data dump --hidden --no-ignore lookup *298101*/*810020100* found no usable room. Complete observed repair shop generated in ONE Codex CLI native imagegen call from original740.5 full opening,762.275 upper detail and908.1 south camera. Whole game-content bounds x4..407,y32..720 normalized640x1111. Actual rug, railing, short stairs and black below the room retained. Papers/notices and small parts vary, mesh is coarser, decorative trim stronger and stair base slightly higher, explicitly reported. Not original archive pixels, no regional art splicing."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_8010201_workshop.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_provenance}]
    def xy(x, y):
        return [round(492+(x-4)*640/403), round(160+(y-32)*1111/688)]
    def foot(x, y):
        point = xy(x, y)
        return [point[0]-52, point[1]-96]
    scene["animation_assets"] = {}
    visitor_provenance = {"source": "data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT200102710, npc200102710.png",
        "confirmation": "Next scene's authoritative English Thief Boss record resolved this original whole sheet. Retained workshop frames863/889.25/897.125/905.375/917.375 fit the exact North/South poses at RGB12.1-15.2, matching the full costume and gait. No further artwork search. Original sprite replaces the superseded generated visitor, preserving exact local Shifty Man teller.",
        "evidence": "build/release/beta/r55/scene-8010201-original-visitor-confirmed.json"}
    native_actors = [{"event_id": 200001, "npc_id": 100005500, "xy": xy(224, 309)},
                     {"event_id": 200002, "npc_id": 100015500, "xy": xy(285, 201)},
                     {"event_id": 200003, "npc_id": 100015600, "xy": xy(27, 93), "initial_visible": False}]
    def graphic(eid, name, point, *, generated_frame=None, walking=False):
        native_actors.append({"event_id": eid, "npc_id": 200102710, "xy": point, "initial_visible": False,
            "provenance": visitor_provenance})
    graphic(200004, "scene_8010201_visitor_arrival.png", foot(201, 700), walking=True)
    graphic(200005, "scene_8010201_visitor_north.png", foot(275, 421), generated_frame=4)
    graphic(200006, "scene_8010201_visitor_west.png", foot(275, 421), generated_frame=8)
    graphic(200007, "scene_8010201_visitor_south.png", foot(275, 421), generated_frame=0)
    graphic(200008, "scene_8010201_visitor_departure.png", foot(275, 421), walking=True)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 716])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.face(200002, 3)
    script.face(200005, 1, wait=False)
    script.face(200006, 2, wait=False)
    script.face(200007, 0)
    script.music(value["resource_evidence"]["400318"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(45)
    script.window(True)
    for index in range(9):
        script.say(index)
    script.visible(200003, True)
    script.move(200003, *xy(27, 129), 3)
    script.face(200003, 0)
    script.say(9)
    script.music(value["resource_evidence"]["400312"]["catalog_row"]["pJ56sAEo"])
    script.move(200003, *xy(100, 165), 4)
    script.move(200003, *xy(100, 219), 4)
    script.move(200003, *xy(282, 219), 4)
    script.move(200003, *xy(282, 309), 4)
    script.face(200003, 2, wait=False)
    script.face(200001, 3)
    for index in (10, 11, 12, 13):
        script.say(index)
    script.face(200003, 0)
    script.say(14)
    script.move(200003, *xy(264, 309), 2)
    script.face(200003, 0)
    script.add(70, script.actor(200003)+struct.pack(">4i", 2, 80, 0, 0))
    script.say(15)
    script.face(200003, 2)
    script.say(16)
    script.say(17)
    script.move(200003, *xy(264, 363), 2)
    script.face(200003, 2, wait=False)
    script.face(200001, 0)
    script.say(18)
    script.say(19)
    script.face(200003, 1)
    script.say(20)
    script.move(200003, *xy(282, 363), 4)
    script.move(200003, *xy(282, 219), 4)
    script.move(200003, *xy(100, 219), 4)
    script.move(200003, *xy(100, 165), 4)
    script.move(200003, *xy(27, 165), 4)
    script.move(200003, *xy(27, 93), 4)
    script.visible(200003, False)
    script.face(200001, 1)
    script.say(21)
    script.say(22)
    script.music(value["resource_evidence"]["400318"]["catalog_row"]["pJ56sAEo"])
    script.move(200001, *xy(114, 309), 2)
    script.face(200001, 1)
    script.say(23)
    script.say(24)
    script.face(200001, 3)
    script.camera(812, 1006, 4)
    script.visible(200004, True)
    script.move(200004, *foot(201, 533), 4)
    script.move(200004, *foot(275, 533), 4)
    script.move(200004, *foot(275, 421), 4, wait=False)
    script.camera(812, 803, 4)
    script.visible(200004, False)
    script.visible(200005, True)
    script.say(25)
    script.say(26)
    script.say(27)
    script.visible(200005, False)
    script.visible(200006, True)
    script.say(28)
    script.move(200001, *xy(224, 309), 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 0)
    script.say(29)
    script.move(200002, *xy(224, 201), 2)
    script.move(200002, *xy(224, 237), 2)
    script.face(200002, 0)
    script.visible(200006, False)
    script.visible(200005, True)
    script.say(30)
    script.say(31)
    script.move(200001, *xy(224, 650), 4, wait=False)
    script.camera(812, 861, 2)
    script.add(1)
    script.visible(200001, False)
    script.visible(200005, False)
    script.visible(200007, True)
    script.say(32)
    script.say(33)
    script.visible(200007, False)
    script.visible(200005, True)
    script.say(34)
    script.add(70, script.actor(200005)+struct.pack(">4i", 5, 80, 0, 0))
    script.say(35)
    script.say(36)
    script.say(37)
    script.say(38)
    script.visible(200005, False)
    script.visible(200008, True)
    script.move(200008, *foot(219, 421), 3)
    script.move(200008, *foot(219, 700), 4, wait=False)
    script.camera(812, 1006, 4)
    script.add(1)
    script.visible(200008, False)
    script.camera(812, 803, 3)
    script.say(39)
    script.pause(30)
    pages = [
        ("Citra", "Well? Have you figured out the problem?", 744.375),
        ("Macmedi", "...Yes. It should be no problem to fix.", 747.125),
        ("Macmedi", "But I've gotta say...the design is as bizarre as usual.", 752.375),
        ("Macmedi", "...Where did you get it?", 754),
        ("Citra", "Don't bother prodding. You're living in this remote region alone with your grandchild. Seems you have a past that doesn't want to be dug up either.", 755.5),
        ("Macmedi", "I didn't ask because I wanted to know more about you...", 762.125),
        ("Macmedi", "It's already fixed. I just need to run a minor checkup. Give me a minute.", 766.625),
        ("Citra", "(He's impressive, figuring out all that specialized Paladia tech in such a short time.)", 772),
        ("Citra", "(His skill is wasted as an inhabitant of Lapis. He's quite the eccentric one, though.)", 776.625),
        ("Lotti", "Oh! Citra! You're here!", 781.875),
        ("Lotti", "Asking grandpa Macmedi to fix your gun again? You've come to the right place, my big sis!", 792.125),
        ("Citra", "I'm not your sister. Don't get so familiar with me.", 796),
        ("Lotti", "Do you have some time? Come play with me! You always go home so soon.", 798.25),
        ("Citra", "I have no time to play with you.", 800.375),
        ("Lotti", "Oh, okay...", 801.375),
        ("Citra", "Oh... Lotti, have you grown again?", 805.5),
        ("Lotti", "You can tell? I'm a growing girl after all!", 810.375),
        ("Lotti", "My sleeves are a little too long right now, but I'll grow into them soon enough!", 814.125),
        ("Lotti", "Darn it! If I'd known my big sis was coming, I would've dressed up a little more...", 818.875),
        ("Citra", "Cut it out with the sister thing already...", 821.5),
        ("Lotti", "I'll go change!", 822.25),
        ("Macmedi", "She's always jumping for joy when you're around. Like a little hurricane.", 837.625),
        ("Citra", "...I agree.", 839.625),
        ("Citra", "(Sakura used to cling to me like that, too.)", 846.125),
        ("Citra", "(It was annoying sometimes, but...that was exactly why I couldn't leave her alone.)", 850.375),
        ("Shifty Man", "Hello? I heard there was a super good gunsmith around these parts.", 863),
        ("Macmedi", "...I'm the gunsmith. I don't know about super good, though.", 866.875),
        ("Shifty Man", "You? An amazingly old gunsmith, hiding in a rundown shack like this, huh?", 872),
        ("Shifty Man", "Hmm?<br>Well, well. Is that beauty over there a customer too?", 877.25),
        ("Citra", "Macmedi, I'm off. That's enough work for today. I'll be back.", 883.375),
        ("Shifty Man", "That gun...", 889.25),
        ("Macmedi", "Thanks for the business.", 891.125),
        ("Shifty Man", "Hey, pops! That thing just now looked like a gauntlet, but it's gun too!?", 897.125),
        ("Shifty Man", "I've never seen anything like that! Did you make that? Make one for me too!", 903.125),
        ("Macmedi", "I know nothing. It belongs to her.", 905.375),
        ("Shifty Man", "Huh. Fancy that...", 907.375),
        ("Macmedi", "Why are you just standing there? Do you have business for me or not?", 912.25),
        ("Shifty Man", "Right! Sorry, old timer. I wanted you to fix a gun, but looks like I forgot to bring it with me.", 915.875),
        ("Shifty Man", "I'll come back another day.", 917.375),
        ("Macmedi", "Shady fellow, that one. Don't ever come back.", 928.875)]
    identities = {"Citra": "100005500", "Macmedi": "100015500", "Lotti": "100015600"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in identities.items()]
    scene["actors"].append({"name": "Shifty Man", "npc_id": "200102710", "npc_asset": "npc200102710.png", "provenance": visitor_provenance})
    scene["dialogue"] = [{"display_name": name, "text": text, "source_seconds": seconds,
        **({"actor_npc_id": identities[name]} if name in identities else {"native_teller": True})} for name, text, seconds in pages]
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298101", "room_id": 0, "start_position": [0, 14, 10],
        "camera_origin": [492, 160], "camera_target": [812, 716], "dimensions": [20, 30],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(20)],
        "objects": [{"name": "complete original-view repair workshop recreation", "texture": textures[0]["sha256"], "provenance": art_provenance,
            "parts": [{"rectangle": [0, 0, 640, 1111], "translation": [492, 160], "scale_percent": 100, "layer": 1}]}],
        "actors": native_actors, **script.finish(), "provenance": {
            "source": "QzrLl-d6Wpo:739.25-931.125", "scenery": art_provenance,
            "binding": "Preserve mission8010201, original missing map298101 and script398100201 version7. Reconstructed810020101 event filename and first-consumer810020100 map filename follow the authoritative810 family, no renumbered mission/master or archive ID substitution.",
            "camera": "Source SIFT to full opening has293-651 inliers at stable stops. Offsets in sourcepixels:0 through852,179.4 at856 for entrance,53.8 by860,89.7 by897,179.4 at920-923 for departure,53.8 by926 for final line. Exact Qzr game-content[4,32,407,720] projects640x1111 into native background492160. Camera812716->8121006->812803->812861->8121006->812803, source choreography preserved. Blank20x30 canvas covers max1006+692.5=1698.5 at known640x1385baseline;640x1136reference and actual-device framing pending.",
            "cast": "Original Citra5500, Macmedi15500 and Lotti15600 whole sheets and native English tellers. Source RGB13-21 confirms their normal poses. Citra startsNorth below counter; Macmedi remainsEast checking the blue bench object through most conversation. Positively matched original200102710 supplies every visitor figure and gait with the exact source-owned local teller Shifty Man.",
            "lotti": "Original Lotti comesSouth from back-left stairs27129, then around the actual mesh/counter opening via100165,100219,282219,282309, facesWest toCitra. After rejection she stepsWest18to264309South; source-native musicnote type2 whileCitra asks about growing. She stepsSouth54to264363West toshowlongsleeves, then reverses route:East18,North144,West182,North54,West73,Northbackstairs. Source827.25/827.5/827.75 directly confirms West alongy165 and828.25North27136; hidden only after entering backstairs. CitraSouth whilewatchingherleave, thenNorth again.",
            "citra": "After agreeing, CitraWest110to114309 thenNorth for both literal parenthesizedSakura thoughts. TurnsEast asvisitorarrives. ReturnsEast110to224309andNorth for farewell; MacmediWest61thenSouth36to224237South for business exchange, original gauntlet already belongs toCitra's whole sprite. Citra leavesSouth afterThanks; no invented isolatedgun pickup/repairanimation or droppedweapon. Blue static bench object remains part of source scenery and is not asserted to be the returned gauntlet.",
            "visitor": "Observed original route: Northfromfrontstairs nearx201 tofooty533, Eastto275, thenNorthtofoot421; camera first exposes doorway then returnsNorth. North duringgreeting, WesttoCitraforbeauty, NorthThatgun, SouthHeypops, NorthbeforeMacmedireply/ellipsis/finalapology. Source-owned directional comparisons confirm North905/917RGB10vsSouth27. On exit he goesWesttox219 thenSouththroughfrontstairs; camera followsSouth, thenreturnsNorthforMacmedi's final line. Route points hidden belowblue are authored extents only, not claimed original bytecode.",
            "visitor_art": visitor_provenance,
            "effects": "Original native opcode70 type2 musicnote andtype5ellipsis,80defaultticks, no guessed enum. Pinned imgCreate1fc2948..2970 selects Rect(0,(id-1)*64,64,64); original emotion_icon.png row2isnote/row5ellipsis, loadedbyinitCommonData1fa9780..9798. Whole original common asset and runtimeUV path preserved, no image-grid separation or replacement engine effect. Proof story-native-music-note-balloon-source.json.",
            "dialogue": "All40 original complete English pages. Citra's thoughts retain parentheses and visible name. Exact local Shifty Man capitalization, source it's gun too!? grammar, original Hmm? line break encoded with native br markup and every ellipsis retained. No guessedgunstats/rewards or extra reply.",
            "music": "Opening318 already active in source:745score.927bank32.31,770.94957.31. Lotti312starts782.34:783.989.66,805.98922.66. Return318starts840afterIagree:855.98315.00,865.67825.00,900.97659.99,928.99515.99afterloop. Script cues follow actual conversation boundaries, not prefetch order. Existing banks unchanged and no recorder-dialogue dwell timing copied.",
            "evidence": ["Temporary/story-scene-planning/8010201-action-actors-source.jpg", "Temporary/story-scene-planning/8010201-dialogue-source-part1.jpg", "Temporary/story-scene-planning/8010201-dialogue-source-part2.jpg", "build/release/beta/r55/scene-8010201-camera-source.json", "build/release/beta/r55/scene-8010201-actors-source.json", "build/release/beta/r55/scene-8010201-lotti-route-source.json", "build/release/beta/r55/scene-8010201-visitor-directions-source.json", "build/release/beta/r55/scene-8010201-generated-workshop.json", "build/release/beta/r55/scene-8010201-generated-shifty-walk.json", "build/release/beta/r55/scene-8010201-audio-source.json"],
            "termination": "Standard native op8 and normalop24/op67/op4/op92 completion. No engine change, working bank replacement, compilation, playback or tests claimed."}}
    scene["status"] = "Native The Resourceful Repairman authored with40 exact pages, complete workshop, four verified original actors including the recovered visitor, native balloons and all entrance/departure camera movements. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration; cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "8010201")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        r.save_source(current)
    print(json.dumps({"mission": "8010201", "pages": 40, "commands": len(script.commands), "map": "298101", "room": 0, "ready_to_compile": True}))


def citra_white_aura_asset():
    import recreate_story_scenes as r
    path = ROOT/"data/events/art/8010206-citra-white-aura-animation.png"
    rgba = np.array(Image.open(path).convert("RGBA"))
    _, labels, stats, centers = cv2.connectedComponentsWithStats((rgba[:, :, 3] > 8).astype(np.uint8))
    bodies = [i for i in range(1, len(stats)) if stats[i, 4] > 10000]
    if len(bodies) != 4:
        raise ValueError("The four complete aura phases must remain independent")
    references = [[303, 362], [890, 409], [374, 904], [930, 955]]
    selected = [min(bodies, key=lambda i: np.linalg.norm(centers[i]-point)) for point in references]
    if len(set(selected)) != 4:
        raise ValueError("Aura phase identity is ambiguous")
    main = np.isin(labels, selected)
    distance, nearest = cv2.distanceTransformWithLabels((~main).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP)
    owner_lookup = {}
    groups = [[ident] for ident in selected]
    for index, ident in enumerate(selected):
        yy, xx = np.nonzero(labels == ident)
        owner_lookup[int(nearest[yy[0], xx[0]])] = index
    for ident in range(1, len(stats)):
        if ident in selected or stats[ident, 4] < 3:
            continue
        mask = labels == ident
        owners = {owner_lookup.get(int(owner)) for owner in nearest[mask]}
        if len(owners) == 1 and None not in owners and float(distance[mask].max()) <= 160:
            groups[next(iter(owners))].append(ident)
    asset = {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "alpha_threshold": 8, "alpha_scale": .6, "frame_count": 4, "frame_component_groups": groups,
        "components": {str(i): stats[i].tolist() for group in groups for i in group},
        "frame_size": [140, 160], "source_pivots": [[312, 486], [894, 542], [375, 1055], [936, 1086]],
        "target_pivot": [70, 130], "normalization": "uniform", "frame_ticks": 8,
        "ownership": "Four complete independent two-dimensional aura silhouettes. Each includes its own low foot glow, both rising wisps, detached source-owned particles and soft edge alpha. Detached complete components are associated only through unambiguous nearest-body two-dimensional ownership, never rows, columns, grids or gaps. Alpha below8 outside owned soft edges is generated background haze; no cross-frame haze retained.",
        "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-16", "recording": "QzrLl-d6Wpo:1307.5-1309",
            "generation": "All FOUR stationary charge-loop phases generated in ONE Codex CLI native imagegen call. No character painted into the effect and no separate frame calls.",
            "lookup": "One Data dump --hidden --no-ignore aura/charge filename lookup. Returned deffuse_aura001/006/011/013 are unrelated component/material textures, not the complete observed aura or its motion contract. Whole review only, no atlas slicing or extended search.",
            "opacity": "Raw canonical source and hash preserved. The generated dense low veil is normalized to60percent alpha after complete ownership, keeping original Citra visible as in the pale source overlay. Visual adaptation rather than exact original material values.",
            "limitations": "Source-specific recreation, not original effect pixels. Four phases approximate the observed continuous wisps; particle placement and curls differ. Native whole-frame looping, actual Android appearance pending.",
            "report": "build/release/beta/r55/scene-8010206-generated-white-aura.json"}}
    frames = r.generated_animation_frames(asset)
    asset["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    asset["native_strip_sha256"] = hashlib.sha256(r.generated_animation_strip(asset, frames)).hexdigest()
    return asset


def native_who_lies_in_wait(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8010206")
    path = ROOT/"data/events/art/8010206-pale-woodland-background.png"
    art_source = "approved_offline_adaptation, user-authorized2026-12-16. Reuse established negative298101 Data dump evidence without repeating its search. One complete pale clearing generated from retained unoccupied1248.5 and north-pan1300 views. Stable1300.5/1307.5 SIFT proves final71.8px pan, whole source unionx4..407,y-39.8..450 normalized640x791 using separate640/403 and1111/688 native source axes. All figures/interface removed. Right tree base is slightly left/higher, branches differ, cliff/rocks more prominent and ground warmer, explicitly reported. No invented lower terrain beyond observed union."
    textures = [{"path": path.relative_to(ROOT).as_posix(), "name": "scene_8010206_woodland.png", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": art_source}]
    def xy(x, y):
        return [round(492+(x-4)*640/403), round(160+(y+39.8)*1111/688)]
    aura = citra_white_aura_asset()
    scene["animation_assets"] = {"white_charge": aura}
    native_actors = [
        {"event_id": 200001, "npc_id": 100005500, "xy": xy(407, 241), "initial_visible": False},
        {"event_id": 200002, "npc_id": 200102700, "xy": xy(-40, 205), "initial_visible": False},
        {"event_id": 200003, "npc_id": 200102700, "xy": xy(-40, 276), "initial_visible": False},
        {"event_id": 200004, "npc_id": 200102700, "xy": xy(407, 240), "initial_visible": False},
        {"event_id": 200005, "npc_id": 200102710, "xy": xy(407, 294), "initial_visible": False}]
    citra_end = xy(169, 241)
    citra_end[1] -= 116
    native_actors.append({"event_id": 200006, "event_kind": 0, "xy": [citra_end[0]+54-70, citra_end[1]+98-130], "layer": 4,
        "image": {"atlas_id": 30006, "name": "scene_8010206_citra_charge.png", "event_fields": [140, 160, 0, 0, 0, 0, 100],
            "generated_strip": {"animation": "white_charge"}, "sha256": aura["native_strip_sha256"],
            "page_image_hex": "0000000001040800030000", "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 832])
    script.music(value["resource_evidence"]["400206"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.visible(200001, True)
    script.move(200001, *xy(169, 241), 3)
    script.face(200001, 2)
    script.visible(200002, True)
    script.move(200002, *xy(77, 205), 3, wait=False)
    script.add(70, script.actor(200001)+struct.pack(">4i", 1, 80, 0, 0))
    script.pause(20)
    script.visible(200003, True)
    script.move(200003, *xy(41, 276), 3, wait=False)
    script.visible(200004, True)
    script.move(200004, *xy(297, 240), 3, wait=False)
    script.visible(200005, True)
    script.move(200005, *xy(260, 294), 3, wait=False)
    script.add(1)
    script.face(200002, 3, wait=False)
    script.face(200003, 3, wait=False)
    script.face(200004, 2, wait=False)
    script.face(200005, 2, wait=False)
    script.face(200001, 3)
    script.say(0)
    script.say(1)
    script.move(200005, *xy(151, 276), 2)
    script.face(200005, 2)
    script.say(2)
    script.say(3)
    script.face(200002, 0)
    script.say(4)
    script.say(5)
    script.face(200005, 1)
    script.say(6)
    script.say(7)
    script.face(200005, 3)
    script.say(8)
    script.add(87)
    script.face(200001, 1)
    script.say(9, wait=False)
    script.move(200001, *citra_end, 2, wait=False)
    script.camera(812, 716, 2, wait=False)
    for eid in (200002, 200003, 200004, 200005):
        script.face(eid, 1, wait=False)
    script.add(1)
    script.say(10, wait=False)
    script.visible(200006, True)
    script.add(1)
    script.pause(30)
    pages = [
        ("Citra", "...", 1256),
        ("Shifty Man", "Hey there, sweetie. It must be fate, meeting again like this.", 1259.75),
        ("Shifty Man", "You really ought to be more careful, walking around all by your lovely self with that strange gun...", 1263.625),
        ("Shifty Man", "Even the most upstanding of citizens would be tempted, ya know?", 1267.375),
        ("Thief", "I mean, it IS an unusual gun, but is it really that valuable?", 1273.75),
        ("Shifty Man", "It's only worth what someone's willing to pay, and those fanatics in Dirnado would definitely pay a pretty gil for this!", 1278.875),
        ("Shifty Man", "Besides, she'll fetch a high price on the market with those looks.", 1284.125),
        ("Shifty Man", "So there you have it. Be a good girl and don't make us hurt you or the gun, all right?", 1288.625),
        ("Shifty Man", "No answer? What's the matter? You have any idea what's going to happen to you?", 1294.8),
        ("Citra", "Here's what's going to happen. A few pieces of trash rationalizing their depravity away by shifting the fault to others...", 1302.625),
        ("Citra", "...are about to be exterminated.", 1307.5)]
    identities = {"Citra": "100005500", "Thief": "200102700"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{ident}"]} for name, ident in {**identities, "Shifty Man": "200102710"}.items()]
    scene["dialogue"] = [{"display_name": name, "text": text, "source_seconds": seconds,
        **({"actor_npc_id": identities[name]} if name in identities else {"native_teller": True})} for name, text, seconds in pages]
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298101", "room_id": 1, "start_position": [1, 14, 10],
        "camera_origin": [492, 160], "camera_target": [812, 832], "dimensions": [20, 27],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(27) for x in range(20)],
        "objects": [{"name": "complete pale woodland clearing", "texture": textures[0]["sha256"], "provenance": art_source,
            "parts": [{"rectangle": [0, 0, 640, 791], "translation": [492, 160], "scale_percent": 100, "layer": 1}]}],
        "actors": native_actors, **script.finish(), "provenance": {
            "source": "QzrLl-d6Wpo:1247-1309.875", "scenery": art_source,
            "binding": "Preserve mission8010206, missing map298101 and script398100202 version4. Reconstructed event810020102 follows the authoritative810 family, no master or mission renumbering. Shared missing map room1 follows workshop room0.",
            "dialogue": "All ELEVEN complete source English pages, including missed Citra silent ellipsis at1256, source uppercase IS and complete final question recovered1294.8. Source local Shifty Man name retained despite positively identified original Thief Boss artwork; standard native op8, no invented spoken line.",
            "cast": "Verified original Citra100005500, Thief200102700 and orange-haired leader200102710 whole sheets. Original poses confirm West/East/North gait and exact costumes. Three separate green thieves, no generated NPC replacement. Recorded whole pose fits are source-registration evidence, not runtime QA.",
            "entrance": "Blue cinema on from first frame. Citra enters fromRIGHT walkingWest to original cell169241. Northwestern thief approaches fromLEFT, original exclamation balloon type1 overCitra. Southwestern thief entersLEFT next; right thief and orange-haired leader enterfromRIGHT. All surroundCitra before her silent page; she turnsEast. Original map-common emotion_icon first64px row and pinned ID-1 runtime path prove native type1, no enum guess or artwork slicing.",
            "leader": "Leader startscell260294West, after greeting closesWest109/North18 to151276, remainingWest for admonition. Northwest thief turnsSouth for its own unusual-gun question. LeaderNorth for market-value lines, EastforfinalNoanswer. Source-recorded cell/pose registration retained.",
            "ending": "After final threat question music stops. Citra turnsNorth and walks exactly116nativepx while camera812832->812716 followsNorth by116, preserving measured71.8sourcepx stable pan. Allfourmen turnNorthwatchingher. Source final faint white charge aura appears around stationaryNorthCitra as she announces extermination; complete four-phase whole effect, no invented gunshot, impact, combat values or extra visible attack. Standardblackfade whileauraactive, normalcompletion.",
            "camera": "Source stable final1300.5/1307.5 affine translation71.783/71.859px at164/166inliers, first1300wasmoving66.215px and is not the stable target. Qzr game-contentcenter205.5,376 projectscamera812832;116nativeNorth ends812716. Blank20x27rows1566 covers largest832+692.5=1524.5 at known640x1385baseline, reference640x1136. Actual-device framing pending, no claim of measuredphonegeometry.",
            "music": "Existing400206 la206_town_bord1 opening1248score.991bank.87,1255.9977.87,1260.99612.87,1275.99727.87. Fadesnear1295, stopsbeforefinalwarning. Closing1298/1303 silent correlation across56existing banks found no clean newtrack (1303best.083); prefetch400320 not treated as a cue. No replacement or unconfirmed newmusiccall.",
            "aura": aura["provenance"],
            "evidence": ["Temporary/story-scene-planning/scene-8010206-dialogue-source.jpg", "Temporary/story-scene-planning/8010206-actions-source.jpg", "Temporary/story-scene-planning/8010206-entrance-ending-source.jpg", "build/release/beta/r55/scene-8010206-original-actors-source.json", "build/release/beta/r55/scene-8010206-camera-source.json", "build/release/beta/r55/scene-8010206-generated-woodland.json", "build/release/beta/r55/scene-8010206-generated-white-aura.json", "build/release/beta/r55/scene-8010206-audio-source.json", "build/release/beta/r55/scene-8010206-closing-audio-source.json"],
            "termination": "Standard native op8 and normal op24/op67/op4/op92 completion. No engine changes, bank replacements, compilation, playback or tests claimed."}}
    scene["status"] = "Native Who Lies in Wait authored with11 exact pages, three thieves, original leader and Citra, complete clearing, encirclement and final northward charge. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration; cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "8010206")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        r.save_source(current)
    print(json.dumps({"mission": "8010206", "pages": len(pages), "commands": len(script.commands), "map": "298101", "room": 1, "ready_to_compile": True}))


def native_irredeemable(value):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8010208")
    previous = next(s for s in value["scenes"] if s["mission_id"] == "8010206")
    backdrop = previous["authored_textures"][0]
    textures = [{**backdrop, "name": "scene_8010208_woodland.png", "provenance": "Reuse complete source-specific8010206 woodland at identical world coordinates. Source1415/1434 SIFT confirms same exact clearing with final camera movingSouth116native. " + backdrop["provenance"]}]
    prone = json.loads((ROOT/"build/release/beta/r55/scene-8010208-original-prone-source.json").read_text(encoding="utf8"))
    for key, info in prone["assets"].items():
        textures.append({"path": info["path"], "name": f"scene_8010208_{key}_original_special.png", "sha256": info["sha256"],
            "provenance": {"source": info["source"], "source_sha256": info["source_sha256"], "method": "Byte-identical complete original special sheet imported unchanged. First58x58 native original UV displays the complete prone figure. No image extraction, grid/row/column/gap separation or generated replacement. Known underlying master is200102700 for green thief or200102710 for orange-haired leader; no new master allocated."}})
    def xy(x, y):
        return [round(492+(x-4)*640/403), round(160+(y+39.8)*1111/688)]
    objects = [{"name": "complete pale woodland clearing", "texture": backdrop["sha256"], "provenance": textures[0]["provenance"],
        "parts": [{"rectangle": [0, 0, 640, 791], "translation": [492, 160], "scale_percent": 100, "layer": 1}]}]
    for body in prone["measurements"]:
        position = xy(*body["video_xy"])
        position[1] -= 116
        objects.append({"name": "original prone "+body["name"], "texture": prone["assets"][body["asset"]]["sha256"],
            "provenance": {"source": prone["assets"][body["asset"]]["source"], "source_seconds": 1419.125,
                "rgb_error": body["rgb_error"], "native_uv": [0, 0, 58, 58], "reflection": "Existing proven native map-object flip1 for southwest thief only; whole original sheet unchanged."},
            "parts": [{"rectangle": [0, 0, 58, 58], "translation": position, "scale_percent": 186, "layer": 3, "flip": body["flip"]}]})
    citra = xy(169, 241)
    citra[1] -= 116
    aura = previous["animation_assets"]["white_charge"]
    scene["animation_assets"] = {"white_charge": aura}
    native_actors = [{"event_id": 200001, "npc_id": 100005500, "xy": citra},
        {"event_id": 200002, "event_kind": 0, "xy": [citra[0]+54-70, citra[1]+98-130], "layer": 4,
            "image": {"atlas_id": 30002, "name": "scene_8010208_residual_charge.png", "event_fields": [140, 160, 0, 0, 0, 0, 100],
                "generated_strip": {"animation": "white_charge"}, "sha256": aura["native_strip_sha256"],
                "page_image_hex": "0000000001040800030000", "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 716])
    script.face(200001, 0)
    script.visible(200002, True)
    script.music(value["resource_evidence"]["400317"]["catalog_row"]["pJ56sAEo"])
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(30)
    script.visible(200002, False)
    script.say(0)
    script.say(1)
    script.say(2, wait=False)
    script.move(200001, citra[0], citra[1]+116, 2)
    script.face(200001, 0)
    script.add(1)
    script.say(3)
    script.camera(812, 832, 2)
    script.say(4)
    script.face(200001, 1)
    script.say(5)
    script.move(200001, xy(-60, 241)[0], citra[1]+116, 3)
    script.visible(200001, False)
    script.pause(20)
    pages = [("Citra", "Trash and utter filth. The humans of Lapis are truly idiots beyond salvation.", 1419.125),
        ("Shifty Man", "E-eek!! H-how are you so strong!?", 1422.625),
        ("Citra", "What's the matter? I don't have a single scratch yet. Surely I can still fetch a high price on the market?", 1428.125),
        ("Shifty Man", "Y-you...freak!!", 1431.375),
        ("Citra", "Hmph. Is that the best you can come up with?", 1437.25),
        ("Citra", "Pathetic. I can't even bring myself to waste any more energy.", 1441.625)]
    scene["actors"] = [{"name": "Citra", "npc_id": "100005500", "npc_asset": "npc100005500.png",
        "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT100005500", "data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_100005500"]}]
    scene["dialogue"] = [{"display_name": name, "text": text, "source_seconds": seconds,
        **({"actor_npc_id": "100005500"} if name == "Citra" else {"native_teller": True})} for name, text, seconds in pages]
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298101", "room_id": 2, "start_position": [2, 14, 10],
        "camera_origin": [492, 160], "camera_target": [812, 716], "dimensions": [20, 27],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(27) for x in range(20)],
        "objects": objects, "actors": native_actors, **script.finish(), "provenance": {
            "source": "QzrLl-d6Wpo:1413.625-1446.375", "scenery": textures[0]["provenance"],
            "binding": "Preserve mission8010208, missing map298101 and script398100203 version3. Reconstructed810020103 filename follows authoritative810 family. New local room2 follows source workshop0/ambush1, no master ID renumbering.",
            "dialogue": "All SIX complete exact English pages, original E-eek!! H-how and Y-you...freak!! punctuation. Shifty Man remains the exact native local teller; no incorrectly exposed Thief Boss name and no invented response from the other fallen men.",
            "prone_art": "Single targeted Data dump *2001027* family lookup found usable original npc200102701.png and npc200102711.png. Whole byte-identical sheets imported. Their first58x58 original native UVs give all four observed complete prone bodies. Three green thieves retain underlying200102700 identity, orange-haired leader retains200102710. Native object flip1 mirrors southwest figure. Original masked pose RGB12.86/16.07/13.67/15.56, positions measured in source1419.125. No regenerated body, standing sprite rotated into a corpse or altered master record.",
            "initial": "Camera812716 matches the prior clearing's final source view. CitraSouth at prior Northwalk endpoint, four men already down. Brief residual pale charge veil visible during initial fade, same whole source-specific aura asset, hidden before first dialogue. No invented battle action in aftermath.",
            "movement": "After leader's first frightened reply, Citra walksSouth116native while taunting during page2. Source1425halfway,1431atworldend, camera still unchanged. After Y-you...freak!!, camera followsSouth116 to812832 before Hmph, confirmed stable source translation-71.77px at200inliers. She turnsNorth for Pathetic, then walksLEFT through screen edge, source1443/1444/1445, all four bodies remain grounded and visible through final black fade. No final body disappearance or added motion.",
            "canvas": "Same source art and coordinates as ambush. Blank20x27rows1566 covers largestcamera832+692.5=1524.5 at known authored640x1385baseline, alongside640x1136reference. This is not a measured phone dimension; actual Android framing pending.",
            "music": "Original working400317 la317_dungeon_ruins1 throughout, four silent source comparisons1415.990bank1.29,1425.98211.29,1435.98021.29,1442.96628.29. Actual onset1413.71. Bank bytes preserved.",
            "evidence": ["Temporary/story-scene-planning/scene-8010208-dialogue-source.jpg", "Temporary/story-scene-planning/8010208-actions-source.jpg", "Temporary/story-scene-planning/8010208-returned-original-specials.png", "build/release/beta/r55/scene-8010208-original-prone-source.json", "build/release/beta/r55/scene-8010208-camera-citra-source.json", "build/release/beta/r55/scene-8010208-audio-source.json"],
            "termination": "Standard native op8 dialogue and normal op24/op67/op4/op92 completion. No engine changes, bank replacements, compilation, playback or tests claimed."}}
    scene["status"] = "Native The Irredeemable authored with6 exact pages, original four prone bodies, Citra taunt/movement and delayed camera follow. Compilation and playback pending."
    scene.setdefault("authoring_progress", {})["runtime"] = "Native scene ready for serialized integration; cumulative headless and phone playback pending."
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        target = next(s for s in current["scenes"] if s["mission_id"] == "8010208")
        for field in ("actors", "dialogue", "authored_textures", "animation_assets", "native", "status", "authoring_progress"):
            target[field] = scene[field]
        r.save_source(current)
    print(json.dumps({"mission": "8010208", "pages": 6, "commands": len(script.commands), "map": "298101", "room": 2, "ready_to_compile": True}))


def apply_confirmed_audio():
    """Merge only source-confirmed native music instructions and their indices."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    facts = {
        "7910308": "Silent PCM confirms400303 in the ravine (2073s score0.915), then400205 after the black location cut (2097/2119s scores0.997/0.994, progressing offsets7.45/29.45s). Existing banks unchanged. Evidence build/release/beta/r55/scene-batch-b-audio-source.json.",
        "7910408": "Silent PCM confirms400310 for the meal (2754/2760s scores0.972/0.973),400205 in the white memory (2774/2780s0.984/0.985), and a restarted400310 on return (2793s0.980 at bank4.78s). All existing banks preserved. Evidence build/release/beta/r55/scene-batch-b-audio-source.json.",
        "7910501": "Silent PCM confirms400310 initially (2904.994/2913.438s0.989/0.988). Music fades before the final reflection:2918-2921 remains the same progressing bank,2922s RMS5.22e-8,2925-2927 exact zeroPCM. Native op87 precedes the final page. Silent/constant comparisons are rejected, not counted as1.0 matches. Existing bank unchanged. Evidence build/release/beta/r55/scene-batch-b-audio-stop-loop-source.json.",
        "7910506": "Silent PCM confirms400304 ravine (3308/3323s0.986/0.984),400205 memory (3344/3355s0.997/0.998), then restarted400304 after white return (3373/3379s0.996/0.997). Cue changes occur under the observed white holds. All existing banks preserved. Evidence build/release/beta/r55/scene-batch-b-audio-source.json."}
    changed = []
    with source_lock():
        value = json.loads(r.SOURCE.read_text(encoding="utf8"))
        for mission, fact in facts.items():
            scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
            native, modified = scene["native"], False
            commands = native["commands"]
            def insert(index, command):
                nonlocal modified
                commands.insert(index, command)
                native["label_command_indices"] = [label+int(label >= index) for label in native["label_command_indices"]]
                if native["exit_branch_command_index"] >= index:
                    native["exit_branch_command_index"] += 1
                modified = True
            if mission == "7910408":
                first = next(command for command in commands if command["op"] == 15)
                payload = r.native_string("la310_dungeon_bog1.acb").hex()
                if first["payload_hex"] != payload:
                    first["payload_hex"] = payload
                    modified = True
            if mission == "7910501":
                page = next(index for index, command in enumerate(commands) if command["op"] == 8
                            and command["payload_hex"] == struct.pack(">i", 210005).hex())
                if commands[page-1]["op"] != 87:
                    insert(page, r.native_command(87))
            else:
                color = "000000000303" if mission == "7910308" else "00ffffff0303"
                cue_names = {"7910308": ["la205_town_desertedmetropolis1.acb"],
                             "7910408": ["la205_town_desertedmetropolis1.acb", "la310_dungeon_bog1.acb"],
                             "7910506": ["la205_town_desertedmetropolis1.acb", "la304_dungeon_tower1.acb"]}[mission]
                points = [index for index, command in enumerate(commands) if command["op"] == 14 and command["payload_hex"] == color]
                if len(points) != len(cue_names):
                    raise ValueError("A confirmed cue transition no longer matches its exact source cut")
                for index, name in reversed(list(zip(points, cue_names))):
                    command = r.native_command(15, r.native_string(name))
                    if commands[index-1] != command:
                        insert(index, command)
            native["provenance"]["music"] = fact
            scene["authoring_progress"]["audio"] = "Source PCM confirmed. Script-only music cue correction pending serialized restaging." if modified else "Source PCM music instructions already present."
            if modified:
                changed.append(mission)
        r.save_source(value)
    print(json.dumps({"music_only_scene_changes": changed, "working_banks_changed": False}))


def audio_source_report(missions=None, all_candidates=False, report_name="scene-batch-b-audio-source.json"):
    """Compare source PCM silently with preserved existing candidate banks."""
    import recreate_story_scenes as r
    from cricodecs import acb, hca
    value = json.loads(r.SOURCE.read_text(encoding="utf8"))
    scenes = [s for s in value["scenes"] if s.get("native") and s["mission_id"] in SCENE_FILES]
    scenes += [s for s in value["scenes"] if s["mission_id"] == "7910601" and s not in scenes]
    if missions:
        scenes = [s for s in value["scenes"] if s["mission_id"] in missions and s["source"]["recording"] in VIDEOS]
    resources = {rid: evidence["catalog_row"] for rid, evidence in value["resource_evidence"].items()
                 if evidence.get("kind") == "audio" and "catalog_row" in evidence}
    if all_candidates == "banks":
        resources = {row["Nnb20keZ"]: row for row in map(json.loads,
            (ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
            if row.get("dX0SkK3j") == "400" and row.get("3LHdc6Qa") == "sound/bgm"}
    ids = {"400106", "400107"}
    for scene in scenes:
        ids.update(scene["resource_plan"]["audio"])
    if all_candidates:
        ids = set(resources)
    explicit = {"7910408": [2754, 2760, 2774, 2780, 2793],
                "7910506": [3308, 3323, 3344, 3355, 3373, 3379], "7910308": [2073, 2097, 2119],
                "7910608": [4394, 4402, 4423, 4444, 4458, 4464],
                "7910707": [5219, 5225, 5243, 5260, 5280, 5300, 5305, 5308, 5310, 5312, 5314, 5316, 5321, 5329],
                "7910806": [6009, 6013, 6025, 6036, 6053, 6058, 6065, 6088, 6092],
                "7960407": [916.2, 919.8, 922.4, 1030]}
    queries, recordings = [], {}
    for scene in scenes:
        video = scene["source"]["recording"]
        if video not in recordings:
            recordings[video] = r.recording(video)
        lo, hi = scene["source"]["window_seconds"]
        times = explicit.get(scene["mission_id"], [round(lo+(hi-lo-5)*fraction, 3) for fraction in [.15, .5, .85]])
        for seconds in times:
            raw = subprocess.run([r.FFMPEG, "-v", "error", "-ss", str(seconds), "-i", str(recordings[video]),
                "-vn", "-t", "5", "-ar", "8000", "-ac", "1", "-f", "f32le", "pipe:1"],
                capture_output=True, check=True).stdout
            pcm = np.frombuffer(raw, dtype="<f4").copy()
            if len(pcm) < 30000 or np.std(pcm) < 1e-5:
                print("REJECT_QUERY", scene["mission_id"], seconds, flush=True)
                continue
            queries.append({"mission": scene["mission_id"], "seconds": seconds, "pcm": pcm, "top": [],
                            "sha256": hashlib.sha256(raw).hexdigest(), "rms": float(np.sqrt(np.mean(pcm*pcm)))})
    folder = ROOT/"data/memorial/external/files/assetpacks/on_demand_asset5/199/199/assets"
    report = {"method": "Silent in-memory HCA decode, FFmpeg8kHz mono float32, cv2.TM_CCOEFF_NORMED. No playback or sound-bank writes. First pass tests all authored scene prefetch candidates plus source-confirmed400106/400107. A prefetch list does not establish an actual cue. Constant/silent PCM and degenerate1.0 rejected.",
              "queries": [], "banks": []}
    for rid in sorted(ids):
        row = resources.get(rid)
        bank = folder/row["pJ56sAEo"] if row else None
        if bank is None or not bank.exists():
            report["banks"].append({"id": rid, "error": "Bank absent at established working path"})
            continue
        try:
            wav = hca.load(acb.load(str(bank)).waveform_bytes(0)).decode()
            raw = subprocess.run([r.FFMPEG, "-v", "error", "-i", "pipe:0", "-ar", "8000", "-ac", "1", "-f", "f32le", "pipe:1"],
                                 input=wav, capture_output=True, check=True).stdout
            pcm = np.frombuffer(raw, dtype="<f4").copy()
            if np.std(pcm) < 1e-6:
                raise ValueError("Silent or constant bank")
            report["banks"].append({"id": rid, "file": bank.relative_to(ROOT).as_posix(), "seconds": len(pcm)/8000,
                                    "sha256": hashlib.sha256(bank.read_bytes()).hexdigest()})
            for query in queries:
                if len(pcm) < len(query["pcm"]):
                    continue
                score = cv2.matchTemplate(pcm.reshape(1, -1), query["pcm"].reshape(1, -1), cv2.TM_CCOEFF_NORMED)
                _, maximum, _, location = cv2.minMaxLoc(score)
                if maximum >= .999999:
                    continue
                query["top"].append({"id": rid, "file": bank.name, "score": maximum,
                    "bank_seconds": location[0]/8000, "bank_length_seconds": len(pcm)/8000})
                query["top"] = sorted(query["top"], key=lambda match: match["score"], reverse=True)[:5]
            print("BANK", rid, bank.name, round(len(pcm)/8000, 2), flush=True)
        except Exception as exc:
            report["banks"].append({"id": rid, "file": str(bank), "error": str(exc)})
            print("BANK_ERROR", rid, str(exc), flush=True)
        report["queries"] = [{key: val for key, val in query.items() if key != "pcm"} for query in queries]
        (ROOT/"build/release/beta/r55"/report_name).write_text(json.dumps(report, indent=2), encoding="utf8")
    print("DONE", len(queries), len(ids), flush=True)
    for query in queries:
        print(query["mission"], query["seconds"], [(match["id"], round(match["score"], 3), round(match["bank_seconds"], 2)) for match in query["top"][:2]], flush=True)


if __name__ == "__main__":
    review_scene(sys.argv[1])
