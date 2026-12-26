"""Inspect the supplied reference recordings for individual native scene plans.

Sources stay in Video Recordings/Story Event References. The one editable scene
source is data/events/season2-story-scenes.json. Temporary decoded frames are
reused, never exported as sprite assets, and no Android input is performed.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from contextlib import contextmanager
import msvcrt

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools/vendor/python"), str(ROOT/"source/exvius")]
import cv2
import numpy as np
from PIL import Image
from PIL import ImageDraw

SOURCE = ROOT/"data/events/season2-story-scenes.json"
VIDEOS = ROOT/"Video Recordings/Story Event References"
TEMP = ROOT/"Temporary/story-scene-planning"
FFMPEG = "C:/Program Files/FFmpeg/bin/ffmpeg.exe"
FFPROBE = "C:/Program Files/FFmpeg/bin/ffprobe.exe"


def save(value):
    SOURCE.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


@contextmanager
def source_lock():
    TEMP.mkdir(parents=True, exist_ok=True)
    with (TEMP/"source.lock").open("a+b") as lock:
        if lock.tell() == 0:
            lock.write(b"\0"); lock.flush()
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def inventory():
    value = json.loads(SOURCE.read_bytes())
    videos = {re.search(r"\[([^]]+)\]$", p.stem)[1]: p for p in VIDEOS.glob("*.mkv")}
    existing = {s["mission_id"]: s for s in value["scenes"]}
    rows = []
    event, video = None, None
    for line in (ROOT/"missing scene.md").read_text(encoding="utf8").splitlines():
        if line.startswith("## "):
            event, video = line[3:], None
        if line.startswith("[Watch on YouTube]"):
            video = re.search(r"v=([\w-]+)", line)[1]
        if not video or not line.startswith("| "):
            continue
        fields = [s.strip() for s in line.strip("|").split("|")]
        if len(fields) != 4 or not re.fullmatch(r"`\d+`", fields[2]):
            continue
        chapter, dungeon = re.fullmatch(r"(.*) `(\d+)`", fields[0]).groups()
        title, mission = re.fullmatch(r"(.*) `(\d+)`", fields[1]).groups()
        phase = fields[2].strip("`")
        scripts = re.findall(r"`(\d+)`", fields[3])
        if mission in existing:
            scene = existing[mission]
        else:
            scene = {"event": event, "chapter": chapter, "title": title, "mission_id": mission,
                     "phase_id": phase, "script_resource_ids": scripts, "source": {"recording": video},
                     "status": "Awaiting individual recording inspection. No runtime content added."}
        assert scene["event"] == event and scene["phase_id"] == phase
        scene["dungeon_id"] = dungeon
        rows.append(scene)
    assert len(rows) == len({s["mission_id"] for s in rows}) == 299
    master = {r["qo3PECw6"]: r for r in map(json.loads, (ROOT/"data/mst_decoded/F_MISSION_MST.ndjson").read_text(encoding="utf8").splitlines())}
    for scene in rows:
        row = master[scene["mission_id"]]
        scene["original_resource_ids"] = row["q4f9IdMs"].split(",")
    for video in dict.fromkeys(s["source"]["recording"] for s in rows):
        path = videos[video]
        metadata = json.loads(subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "v:0",
                  "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)]))
        stream = metadata["streams"][0]
        record = value["sources"].setdefault(video, {})
        record.update(url="https://www.youtube.com/watch?v="+video, file=path.relative_to(ROOT).as_posix(),
                      sha256=hashlib.sha256(path.read_bytes()).hexdigest(), duration_seconds=float(metadata["format"]["duration"]),
                      frame_size=[stream["width"], stream["height"]], frame_rate=stream["r_frame_rate"],
                      inspection="Frames only. No audio playback or soundtrack claim.")
    value["scenes"] = rows
    value["planning"] = {"scope": "All 299 original listed scenes, including the first recreated scene; finish planning before further recreation.",
                         "required_per_scene": ["source interval", "ordered dialogue evidence", "observed actors and staging",
                                                "movement and gestures", "camera and transitions", "effects and title",
                                                "verified asset matches or explicit gaps", "native entry and exit sequence"],
                         "inspected": 1, "remaining": 298}
    save(value)
    print(json.dumps({"scenes": len(rows), "recordings": len(value["sources"])}), flush=True)


class Ocr:
    def __init__(self, label):
        TEMP.mkdir(parents=True, exist_ok=True)
        self.frame = TEMP/(label+"-ocr.png")
        self.process = subprocess.Popen(["powershell.exe", "-NoProfile", "-File", str(ROOT/"source/exvius/story_scene_ocr.ps1")],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf8")

    def read(self, rgb):
        # Video text is often only 10 to 16 pixels tall. Upscale the reference
        # image for the installed recognizer; the original file is untouched.
        # BitmapDecoder can retain a read handle until its COM object is
        # collected. Remove this owned disposable path before reusing its name.
        self.frame.unlink(missing_ok=True)
        Image.fromarray(rgb).resize((rgb.shape[1]*2, rgb.shape[0]*2), Image.Resampling.LANCZOS).save(self.frame)
        self.process.stdin.write(str(self.frame)+"\n"); self.process.stdin.flush()
        raw = self.process.stdout.readline()
        if not raw:
            raise RuntimeError("Reference OCR stopped")
        result = json.loads(raw)
        if "error" in result:
            raise RuntimeError(result["error"])
        for line in result["lines"]:
            for word in line["words"]:
                for key in ("x", "y", "width", "height"):
                    word[key] /= 2
        return result

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=15)
        self.frame.unlink(missing_ok=True)


def crop_for(source):
    width, height = source["frame_size"]
    if width/height < .8:
        return [0, 0, width, height]
    # The standard recording has a centred portrait viewport. A source with
    # a different layout must supply its observed crop before inspection.
    crop_width = round(height*410/720)
    return [(width-crop_width)//2, 0, crop_width, height]


def assets():
    sys.path.insert(0, str(ROOT/"tools/release"))
    from scan_release import Install, resource_paths
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
    rows = {r["Nnb20keZ"]: r for r in map(json.loads, (ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())}
    install = Install(json.loads((ROOT/"build/release/beta/r55/data/latest.json").read_bytes()))
    catalog, uses = {}, {}
    try:
        for scene in value["scenes"]:
            for ident in scene["original_resource_ids"]:
                uses.setdefault(ident, []).append(scene["mission_id"])
                if ident in catalog:
                    continue
                row = rows.get(ident)
                evidence = {"master_id": ident, "source": "data/mst_decoded/F_MISSION_MST.ndjson:q4f9IdMs"}
                if row:
                    paths = sorted({path for folder in resource_paths(row)
                                    for path in install.by_dir_name.get((folder, row["pJ56sAEo"]), ())})
                    evidence.update(kind={"200": "map", "300": "event_script", "400": "audio"}.get(row["dX0SkK3j"], row["dX0SkK3j"]),
                                    catalog_row=row, packaged_paths=paths,
                                    package_owners={path: install.files[path][0] for path in paths})
                    evidence["availability"] = ("Recreated first-scene resource. Original remains missing." if "Recorded scene recreation" in row.get("provenance", "")
                                                else "Present in the current ordered pack set." if paths else "Catalogued, but no matching packaged file found.")
                else:
                    evidence.update(kind="event_script" if ident in scene["script_resource_ids"] else "missing_map_reference",
                                    availability="Original resource and master binding absent. Recreate from the matched recording; retain this Exvius ID.")
                catalog[ident] = evidence
    finally:
        for archive in install.zips.values():
            archive.close()
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
        value["resource_evidence"] = catalog
        for scene in value["scenes"]:
            scene["resource_plan"] = {
                "maps": [ident for ident in scene["original_resource_ids"] if catalog[ident]["kind"] in ("map", "missing_map_reference")],
                "scripts": scene["script_resource_ids"],
                "audio": [ident for ident in scene["original_resource_ids"] if catalog[ident]["kind"] == "audio"],
                "shared_map_consumers": {ident: uses[ident] for ident in scene["original_resource_ids"] if catalog[ident]["kind"] in ("map", "missing_map_reference")},
                "asset_rule": "Reuse original complete atlases and working audio banks. Extend shared maps without removing existing rooms. Do not replace a missing asset with a stand-in."}
        save(value)
    print(json.dumps({"resource_ids": len(catalog), "maps": sum(c["kind"] in ("map", "missing_map_reference") for c in catalog.values())}), flush=True)


def contact(video, indices):
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
    source = value["sources"][video]
    window = max(source["inspection_windows"], key=lambda w: w["end"]-w["start"])
    cuts = window["black_intervals"]
    scenes = [s for s in value["scenes"] if s["source"]["recording"] == video]
    mapped = source.get("scene_index")
    if not mapped and len(cuts) != len(scenes)+1:
        raise ValueError("Review scene boundaries before making per-scene contacts")
    width, height, columns = 240, 420, 4
    canvas = Image.new("RGB", (width*columns, (height+35)*len(indices)), "#161616")
    draw = ImageDraw.Draw(canvas)
    crop = source.get("viewport", crop_for(source))
    x, y, w, h = crop
    for row, index in enumerate(indices):
        if mapped:
            a, b = mapped[index]["window_seconds"]
        else:
            a, b = cuts[index][1], cuts[index+1][0]
        for col, part in enumerate((.12, .35, .65, .88)):
            seconds = a+(b-a)*part
            raw = subprocess.check_output([FFMPEG, "-v", "error", "-threads", "2", "-ss", str(seconds), "-i", str(ROOT/source["file"]),
                    "-frames:v", "1", "-an", "-vf", f"crop={w}:{h}:{x}:{y},scale={width}:{height}",
                    "-f", "image2pipe", "-vcodec", "png", "pipe:1"])
            image = Image.open(io.BytesIO(raw))
            xx, yy = col*width, row*(height+35)
            canvas.paste(image, (xx, yy+35))
            draw.text((xx+3, yy+3), scenes[index]["mission_id"]+" @ "+str(round(seconds, 3)), fill="white")
            draw.text((xx+3, yy+17), scenes[index]["title"][:33], fill="white")
    TEMP.mkdir(parents=True, exist_ok=True)
    output = TEMP/(video+"-scenes-"+"-".join(str(i+1) for i in indices)+".jpg")
    canvas.save(output, quality=92)
    print(str(output), flush=True)


def record_plans(video, rows):
    """Save individually reviewed storyboards against the reviewed scene index."""
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
        source = value["sources"][video]
        scenes = [s for s in value["scenes"] if s["source"]["recording"] == video]
        assert len(rows) == len(scenes) == len(source["scene_index"])
        window = max(source["inspection_windows"], key=lambda w: w["end"]-w["start"])
        pages = sorted(window["stable_text_frames"]+window.get("unconfirmed_control_frames", []), key=lambda x: x["seconds"])
        base = value["scenes"][1]["plan"]
        for scene, index, row in zip(scenes, source["scene_index"], rows):
            a, b = index["window_seconds"]
            setting, cast, actions, camera, effects, assets = row
            plan = {k: base[k] for k in ("status", "boundary_precision_seconds", "dialogue_authoring", "native_plan", "acceptance")}
            plan.update(source_interval_seconds=[a, b], setting=setting, observed_cast=cast,
                        storyboard=[{"order": i+1, "action": action} for i, action in enumerate(actions)],
                        camera_plan=camera, effect_plan=effects, asset_plan=assets,
                        reference_frame_seconds=[round(a+(b-a)*f, 3) for f in (.12, .35, .65, .88)],
                        dialogue_frame_seconds=[p["seconds"] for p in pages if a <= p["seconds"] < b])
            scene["plan"] = plan
        value["planning"].update(inspected=sum("plan" in s for s in value["scenes"]),
                                 remaining=sum("plan" not in s for s in value["scenes"]))
        save(value)
    print(json.dumps(value["planning"]), flush=True)


def frame_contact(video, seconds, label, columns=5):
    """Inspect explicit source moments, including internal cuts and short effects."""
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
    source = value["sources"][video]
    x, y, w, h = source.get("viewport", crop_for(source))
    width, height = 200, 352
    canvas = Image.new("RGB", (width*columns, (height+25)*((len(seconds)+columns-1)//columns)), "#161616")
    draw = ImageDraw.Draw(canvas)
    for index, moment in enumerate(seconds):
        raw = subprocess.check_output([FFMPEG, "-v", "error", "-threads", "2", "-ss", str(moment), "-i", str(ROOT/source["file"]),
                "-frames:v", "1", "-an", "-vf", f"crop={w}:{h}:{x}:{y},scale={width}:{height}",
                "-f", "image2pipe", "-vcodec", "png", "pipe:1"])
        xx, yy = index%columns*width, index//columns*(height+25)
        canvas.paste(Image.open(io.BytesIO(raw)), (xx, yy+25))
        draw.text((xx+3, yy+3), f"{index}: {moment:.3f}s", fill="white")
    output = TEMP/(video+"-"+label+".jpg")
    canvas.save(output, quality=92)
    print(str(output), flush=True)


def boundaries(video):
    """Read fades inside the game view, excluding recorder/status overlays."""
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
    source = value["sources"][video]
    x, y, w, h = source.get("viewport", crop_for(source))
    core = [x+round(w*.1), y+round(h*.12), round(w*.8), round(h*.81)]
    xx, yy, ww, hh = core
    result = subprocess.run([FFMPEG, "-hide_banner", "-threads", "2", "-i", str(ROOT/source["file"]), "-an",
                  "-vf", f"fps=8,crop={ww}:{hh}:{xx}:{yy},blackdetect=d=0.125:pic_th=0.97:pix_th=0.10",
                  "-f", "null", "NUL"], capture_output=True, text=True, check=True)
    found = [[float(a), float(b)] for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", result.stderr)]
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
        value["sources"][video]["interior_black_intervals"] = found
        value["sources"][video]["interior_black_method"] = {"crop": core, "sample_fps": 8, "minimum_seconds": .125,
                  "interpretation": "Candidate fades only. Black narration and internal room changes require individual scene review."}
        save(value)
    print(json.dumps({"video": video, "candidate_fades": found}), flush=True)


def write_plan_index():
    """Update only this task's plan section in the existing missing-scene file."""
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
    planned = [s for s in value["scenes"] if "plan" in s]
    def stamp(seconds):
        hours = int(seconds//3600); minutes = int(seconds//60) % 60
        return f"{hours:02d}:{minutes:02d}:{seconds % 60:06.3f}"
    lines = ["<!-- scene-plans:start -->", "## Video recreation plans", "",
             f"**{len(planned)} of 299 individual video storyboards reviewed. {299-len(planned)} remain.** "
             "These are authoring plans. Runtime completion and Android verification are separate. "
             "The editable source and ordered dialogue-frame evidence are in "
             "[season2-story-scenes.json](data/events/season2-story-scenes.json).", "",
             "Use the original native map/event reader and normal native dialogue UI. Retain Exvius IDs, "
             "match each initial room and camera before revealing it, and preserve existing rooms when extending shared maps. "
             "OCR is a draft aid: verify each listed source page before placing its text in the game. "
             "An unresolved asset match is work to resolve, never permission to insert a substitute. "
             "Existing audio references are recorded without an audible-playback claim. "
             "Every authored scene must finish through normal native completion and later pass the phone checks.", ""]
    lines += ["Source intervals are review windows, not recovered original event-command timestamps. "
              "Internal memories, silent sequences and room transfers stay in their listed stage. "
              "Where a recording interleaves battles, menus or loading, those frames must not become scenery or dialogue. "
              "Resolve any scene-owned battle callback and its original data before implementing it.", "",
              "For each scene, finish the asset matches and exact frame-based dialogue transcription, author its listed actions "
              "with the native reader, then compare the entry, every dialogue page, movements, effects and final fade. "
              "Phone acceptance also requires one normal clear, return, persisted completion after restart and next-stage access. "
              "Planning completion does not satisfy those runtime checks.", "",
              "| Event plan | Scenes |", "|---|---:|"]
    for event in dict.fromkeys(s["event"] for s in planned):
        heading = event+" plans"
        anchor = re.sub(r"[^\w\s-]", "", heading.lower()).replace(" ", "-")
        lines.append(f"| [{event}](#{anchor}) | {sum(s['event'] == event for s in planned)} |")
    lines.append("")
    previous = None
    for scene in planned:
        if scene["event"] != previous:
            previous = scene["event"]
            lines += ["### "+previous+" plans", ""]
        plan = scene["plan"]; video = scene["source"]["recording"]
        a, b = plan["source_interval_seconds"]
        lines += ["#### "+scene["title"]+" ("+scene["mission_id"]+")", "",
                  f"Source: [{stamp(a)} to {stamp(b)}](https://www.youtube.com/watch?v={video}&t={int(a)}s). "
                  f"Chapter: {scene['chapter']}. Phase: `{scene['phase_id']}`. "
                  f"Map references: {', '.join('`'+i+'`' for i in scene['resource_plan']['maps'])}. "
                  f"Script references: {', '.join('`'+i+'`' for i in scene['script_resource_ids'])}.", "",
                  "Setting: "+plan["setting"], "", "Cast: "+", ".join(plan["observed_cast"])+".", ""]
        lines += [f"{beat['order']}. {beat['action']}" for beat in plan["storyboard"]]
        extracted_count = len(plan["dialogue_frame_seconds"])
        reviewed_count = plan.get("recovered_dialogue_frame_count", extracted_count)
        frame_note = (f" The regenerated extraction currently indexes {extracted_count} candidates; "
                      "reconcile these with the retained review before transcribing this scene. "
                      if reviewed_count != extracted_count else " ")
        lines += ["", "Camera: "+plan["camera_plan"], "", "Effects: "+" ".join(plan["effect_plan"]), "",
                  "Assets and authoring: "+plan["asset_plan"], "",
                  f"Dialogue: {reviewed_count} ordered reference frames in the retained review."+frame_note+
                  "Resolve punctuation, any partial OCR and name reveals against those frames. "
                  "Visual checkpoints: "+", ".join(stamp(t) for t in plan["reference_frame_seconds"])+".", ""]
        for part in plan.get("script_parts", []):
            aa, bb = part["source_seconds"]
            lines += [f"Script part `{part['script_resource_id']}`: {stamp(aa)} to {stamp(bb)}. "+part["setting"], ""]
    lines.append("<!-- scene-plans:end -->")
    path = ROOT/"missing scene.md"
    text = path.read_text(encoding="utf8")
    begin, finish = "<!-- scene-plans:start -->", "<!-- scene-plans:end -->"
    section = "\n".join(lines)+"\n"
    if begin in text:
        left, rest = text.split(begin, 1)
        _, right = rest.split(finish, 1)
        text = left+section+right.lstrip("\n")
    else:
        text = text.rstrip()+"\n\n"+section
    path.write_text(text, encoding="utf8")
    print(f"Updated existing scene index with {len(planned)} individual storyboards.", flush=True)


def dialogue_region(rgb, allow_obscured_pause=True, skip_only_source=False):
    """Locate this recording's native cinema window and its pause control."""
    height, width = rgb.shape[:2]
    top = rgb[5:85, max(0, width-85):width-4]
    bright = (np.min(top, axis=2) > 190).astype(np.uint8)
    count, _, boxes, _ = cv2.connectedComponentsWithStats(bright)
    bars = [(x, y, w, h) for x, y, w, h, area in boxes[1:]
            if 2 <= w <= 15 and 9 <= h <= 38 and area/(w*h) > .82]
    pause = any(abs(a[1]-b[1]) <= 3 and abs(a[3]-b[3]) <= 3 and 3 < abs(a[0]-b[0]) < 30
                for i, a in enumerate(bars) for b in bars[i+1:])
    image = rgb[:, 10:-10].astype(np.int16)
    blue = (image[:, :, 2] > 35) & (image[:, :, 2] > image[:, :, 0]*1.8) & (image[:, :, 2] > image[:, :, 1]*1.35)
    skip = (blue[5:80, :min(110, width//3)].mean() > .2 and
            (skip_only_source or blue[10:65, min(110, width//3):max(111, width-90)].mean() < .3))
    if not pause and not (allow_obscured_pause and skip):
        return None
    # Text temporarily interrupts the blue row. Close those small gaps so
    # the blank space beneath the last line cannot become a false panel top.
    row_mask = (blue.mean(axis=1) > .6).astype(np.uint8)
    row_mask = cv2.morphologyEx(row_mask[:, None], cv2.MORPH_CLOSE, np.ones((25, 1), np.uint8))[:, 0]
    rows = np.flatnonzero(row_mask)
    groups = np.split(rows, np.flatnonzero(np.diff(rows) != 1)+1)
    panels = [g for g in groups if len(g) >= height*.16 and g[0] > height*.4]
    if panels:
        panel = max(panels, key=len)
        return int(panel[0]), min(height-18, int(panel[-1])+1)
    # Some original scenes deliberately show white narration over black.
    # Keep that observed text as its own frame evidence, without substituting
    # an invented dialogue-window or speaker treatment.
    narration = rgb[round(height*.62):height-18, 12:-12]
    if np.mean(np.max(narration, axis=2) < 30) > .9:
        return round(height*.62), height-18
    return None


def scan(video, start=0, end=None, region_override=None):
    cv2.setNumThreads(1)
    with source_lock():
        value = json.loads(SOURCE.read_bytes())
    source = value["sources"][video]
    crop = source.get("viewport", crop_for(source))
    end = min(end if end is not None else source["duration_seconds"], source["duration_seconds"])
    x, y, width, height = crop
    output_h = 720
    output_w = round(width*output_h/height)
    sample_fps = 8
    command = [FFMPEG, "-v", "error", "-threads", "2", "-ss", str(start), "-t", str(end-start), "-i", str(ROOT/source["file"]),
               "-an", "-vf", f"fps={sample_fps},crop={width}:{height}:{x}:{y},scale={output_w}:{output_h}",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
    process = subprocess.Popen(command, stdout=subprocess.PIPE)
    recognizer = Ocr(video)
    pages, unconfirmed, black, transitions, runs = [], [], [], [], []
    cinema_start = None
    previous_rgb, page_rgb, page_white, black_start = None, None, None, None
    page_start, page_time, page_region = None, None, None
    page_best, page_best_count, page_best_time, page_best_region = None, 0, None, None
    i = 0
    begun = time.monotonic()
    def commit(observed_end, complete):
        with source_lock():
            value = json.loads(SOURCE.read_bytes())
            record = value["sources"][video]
            record["viewport"] = crop
            record["inspection_windows"] = [w for w in record.get("inspection_windows", []) if w["start"] < start or w["end"] > end]
            record["inspection_windows"].append({"start": start, "end": end, "observed_until": observed_end,
                             "complete": complete, "sample_fps": sample_fps,
                             "stable_text_frames": pages, "black_intervals": black, "visual_transitions": transitions,
                             "cinematic_control_runs": runs, "unconfirmed_control_frames": unconfirmed,
                             "dialogue_region_override": region_override,
                             "method": "Original recording, frames only, installed Windows OCR; no inferred dialogue or scene boundaries."})
            save(value)
    def finish_page():
        nonlocal page_rgb, page_white, page_start, page_time, page_region
        nonlocal page_best, page_best_count, page_best_time, page_best_region
        if page_rgb is None:
            return
        a, b = page_best_region
        # Keep map artwork out of text recognition. At high resolution its
        # diagonals can cause the recognizer to rotate the whole text model.
        ocr = recognizer.read(page_best[a:b])
        for line in ocr["lines"]:
            for word in line["words"]:
                word["y"] += a
        control = recognizer.read(page_best[:100, :min(115, output_w)])
        top_words = [word["text"].upper() for line in control["lines"] for word in line["words"]]
        native_skip = any(re.fullmatch(r"SK[IL1]P", word) for word in top_words)
        lines = []
        for line in ocr["lines"]:
            words = [w for w in line["words"] if page_best_region[0] <= w["y"] < page_best_region[1]]
            if words:
                lines.append({"text": " ".join(w["text"] for w in words), "y": min(w["y"] for w in words)})
        text = "\n".join(l["text"] for l in lines)
        destination = pages if native_skip else unconfirmed
        if text and (not destination or text != destination[-1]["ocr_text"]):
            destination.append({"seconds": page_best_time, "window_seconds": [page_start, page_time], "ocr_text": text,
                          "lines": lines, "dialogue_region": page_best_region, "frame_sha256": hashlib.sha256(page_best.tobytes()).hexdigest(),
                          "native_skip_confirmed": native_skip,
                          "review": "Machine read of the most complete observed page frame, before text fades. Resolve spelling and punctuation against this source frame before native authoring."})
        page_rgb = page_white = None
        page_start = page_time = None
        page_best, page_best_count, page_best_time, page_best_region = None, 0, None, None
    try:
        while True:
            raw = process.stdout.read(output_w*output_h*3)
            if not raw:
                break
            if len(raw) != output_w*output_h*3:
                raise RuntimeError("Incomplete video frame")
            rgb = np.frombuffer(raw, np.uint8).reshape(output_h, output_w, 3)
            seconds = start+i/sample_fps; i += 1
            dark = float(np.mean(np.max(rgb, axis=2) < 22))
            if dark > .985:
                if black_start is None:
                    black_start = seconds
            elif black_start is not None:
                black.append([black_start, seconds]); black_start = None
            region = region_override or dialogue_region(rgb, skip_only_source="cinema_detection" in source)
            if region is not None and cinema_start is None:
                cinema_start = seconds
            elif region is None and cinema_start is not None:
                runs.append([cinema_start, seconds]); cinema_start = None
            white = np.zeros((output_h, output_w-42), bool)
            if region:
                a, b = region
                white[a+26:b] = np.min(rgb[a+26:b, 12:-30], axis=2) > 145
            if region and white.sum() > 80:
                retained = (white & page_white).sum()/max(1, page_white.sum()) if page_white is not None else 1
                if page_rgb is not None and retained < .65:
                    finish_page()
                if page_rgb is None:
                    page_start = seconds
                page_rgb, page_white, page_time, page_region = rgb.copy(), white.copy(), seconds, region
                if white.sum() >= page_best_count:
                    page_best, page_best_count, page_best_time, page_best_region = rgb.copy(), int(white.sum()), seconds, region
            else:
                finish_page()
            if previous_rgb is not None:
                delta = float(np.abs(cv2.resize(rgb[:460], (100, 100)).astype(np.float32)-previous_rgb).mean())
                if delta > 18:
                    transitions.append({"seconds": seconds, "mean_rgb_change": round(delta, 2), "dialogue_window": region is not None})
            previous_rgb = cv2.resize(rgb[:460], (100, 100)).astype(np.float32)
            if i % (120*sample_fps) == 0:
                commit(seconds, False)
                print(video, round(seconds, 1), "seconds;", len(pages), "stable text frames;", round(time.monotonic()-begun, 1), "processing seconds", flush=True)
        process.wait(timeout=15)
        if process.returncode:
            raise RuntimeError("Reference decoder failed")
        if black_start is not None:
            black.append([black_start, end])
        finish_page()
        if cinema_start is not None:
            runs.append([cinema_start, end])
        commit(end, True)
        print(json.dumps({"video": video, "pages": len(pages), "black_intervals": black}), flush=True)
    finally:
        recognizer.close()
        if process.poll() is None:
            process.terminate(); process.wait(timeout=10)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("inventory", "assets", "scan", "contact", "boundaries", "index"))
    p.add_argument("--video")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float)
    p.add_argument("--scenes", help="One-based comma-separated scene numbers for an internal reference contact")
    args = p.parse_args()
    if args.action == "inventory":
        inventory()
    elif args.action == "assets":
        assets()
    elif args.action == "contact":
        contact(args.video, [int(s)-1 for s in args.scenes.split(",")])
    elif args.action == "boundaries":
        boundaries(args.video)
    elif args.action == "index":
        write_plan_index()
    else:
        scan(args.video, args.start, args.end)
