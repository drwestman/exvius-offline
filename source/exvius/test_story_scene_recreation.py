"""Source and packaged-reader checks for Trembling Seal, with separate phone proof.

01 Scope: recreate mission 7500101 from WWQ4jXAcRpM, then play and persist it.
02 Source: op_mission_entry/data/end; GL9 loadMapData/loadAppendData and doScript.
03 Case: Title -> Home -> Vortex -> Story Events -> Season 2 -> Fate of the
   Dragoon -> Unsettling Omen -> Trembling Seal -> native map. Read all eighteen
   pages, observe both actors and the title/camera departure, require native
   settlement and return, cold restart and verify clear once, reopen the chapter
   and select the next stage without departing into its unrelated battle.
04 Content: existing mission 7500101, phase 7006001, map 297501, event 397500101,
   NPCs 100008400 and 100008700; original forest BGM 400302. No combat rows.
05 Entry: first event chapter; preserve event/master switches, no result fixture.
06 Resources: zero energy, tickets, currency and inventory slots for this scene.
07 Party: native fixed scene actors; preserve the owned roster and all decks.
08 Actions: eighteen exact English pages; no Skip or battle AUTO; native exit.
09 Fixture: only existing beta QA slot 008, identity and unrelated fields stable.
10 Headless: old resources absent, candidate reader/labels/assets and handler
   request/settlement/reload. This cannot certify Cocos rendering or playback.
11 Build: cumulative unpublished r55 data only, unchanged signed 9145 engine/APK.
12 Installation: complete ordered manifest, all winning device hashes and APK.
13 Readiness: bound physical serial, focus, socket, state and live input controls.
14 Execution: existing Python plan and real Android input, each input gated.
15 Exceptions: stop and preserve the failing input/state, improve the regression.
16 Proof: actual phone trace, all pages, final visual state, settlement and reload.
17 Close: save QA results, disable driver/recording, no publication or version bump.

Batch recreation case, requested December 15:
01 Scope: all 299 listed Season 2 scenes, all 313 original script references,
   all shared map consumers, current unpublished Beta 0.2.11 / 9145 / r55.
02 Source: the same native entry/data/end handlers and GL9 map/event readers.
03 Case: for each original mission, load its own phase and every required
   script part, retain the ordered English pages, actors, movement, camera,
   effects and source audio; finish normally, return, reload and re-enter.
04-09 Content/fixture: retain every Exvius mission and phase ID, use the
   verified original asset and English master bindings, remove only completed
   scene skips, preserve fixed-actor mode, all owned parties and unrelated
   state. Resolve distinct entry requirements from the actual native handler.
10 Headless: first demonstrate absent baseline resources; require all 299
   implementations, all effective packaged references, real reader command
   boundaries and labels, normal dialogue UI/tellers, original whole artwork,
   each phase's native handler, clear once, reload and re-entry. Compare
   transcripts with the separately retained source-frame evidence and pinned
   transcriptions. Do not accept generated candidate values as the oracle.
11 Build: retain cumulative r55 inputs and the approved existing version;
   rebuild the required engine/APK/data candidate through the established path.
12-15 Android: deferred. No device input in this implementation/headless phase.
16 Proof: run the reviewed batch executable and final private change-proof
   checker only after every scene is implemented. Keep rendering unverified
   until the later phone case. A handler pass cannot certify Cocos playback.
17 Close: update missing scene.md with actual results, then notify the user
   that the complete matching candidate is ready for the phone test.
"""
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/p) for p in ("source/exvius", "tools/vendor/python", "tools/release", "custom-engine/tools/replay")]
from cricodecs import cpk
from native_master_index import build_index_plain
from test_quest_chain_repairs import parse_map, native
from scan_release import Install

MAP = "native/common_lang/sd/map/SPR6/Ver11_750010100.cpk"
EVENT = "native/common_lang/sd/event/SPR6/Ver7_750010101.cpk"
MASTER = "native/mst/Ver265_B7LnP2TH.dat"
INDEX = "native/mst/B7LnP2TH.i"
DECODED = "static/mst_decoded/F_RESOURCE_MAP_MST.ndjson"
RULE = "assets/rules/event_encounters.json"
MEMBERS = [MAP, EVENT, MASTER, INDEX, DECODED, RULE]
SOURCE = ROOT/"data/events/season2-story-scenes.json"
PHONE = ROOT/"build/phone/last/scene-7500101-result.json"
TEXT_HASH = "4458b4eb1ca75dd54f45c6005607dc1041223c39afee70728165e3d6af87afff"
SOURCE_DIALOGUE_HASHES = {
    "7500101": TEXT_HASH,
    "7500106": "0118f3b5cad8ddbcea18fd355601165004ac8daf43bb19d7cf0f690dfd67943e",
    "7500108": "a3cd59beb8fbe1bc11ac8f31dbc78ea60a781c2d8b20e649985a079aca41e249",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(value, message):
    if not value:
        raise AssertionError(message)


def members(blob):
    archive = cpk.load(blob)
    return {entry.full_path: archive.file_bytes(i) for i, entry in enumerate(archive.file_infos())}


def terrain_metrics(map_members):
    """Compare packaged terrain with visible ground in the source recording.

    Occluded cells cannot certify a visual match. Retain the exposed corners
    of partly hidden cells, which reproduced the first Android square seams.
    """
    import cv2
    import numpy as np
    from PIL import Image
    import recreate_story_scenes as builder
    evidence = json.loads(builder.REPORT.read_bytes())
    pixels, weights, _ = builder.background_mosaic(builder.recording(), builder.refined_grid(evidence))
    _, atlas, blocks, _ = builder.original_map_reader()(map_members["map.bin"])
    room, _, width, height, _, layers, _, _ = blocks[0]
    layers = [layers[4], *layers[:4]]
    textures = {ident: np.array(Image.open(io.BytesIO(map_members[name])).convert("RGBA")) for ident, name in atlas.items()}
    canvas = np.zeros((height*58, width*58, 3), np.float32)
    for plane in layers:
        if not plane:
            continue
        for cell, (ident, index) in enumerate(struct.iter_unpack(">hh", plane)):
            if ident not in textures or index < 0:
                continue
            im = textures[ident]; columns = im.shape[1]//58
            x, y = index % columns*58, index//columns*58
            tile = im[y:y+58, x:x+58].astype(np.float32)
            alpha = tile[:, :, 3:4]/255
            x, y = cell % width*58, cell//width*58
            canvas[y:y+58, x:x+58] = tile[:, :, :3]*alpha+canvas[y:y+58, x:x+58]*(1-alpha)
    scene = json.loads(SOURCE.read_bytes())["scenes"][0]
    original, _ = builder.terrain_sources()
    occluded = np.zeros(weights.shape, np.uint8)
    for obj in scene["native"]["objects"]:
        im = original[obj["texture"]]["rgba"]
        for part in obj["parts"]:
            x, y, w, h = part["rectangle"]
            owner = np.zeros(im.shape[:2], np.uint8)
            owner[y:y+h, x:x+w] = im[y:y+h, x:x+w, 3]
            scale = part["scale_percent"]/100
            matrix = np.array([[scale, 0, part["translation"][0]], [0, scale, part["translation"][1]]])
            occluded = np.maximum(occluded, cv2.warpAffine(owner, matrix, (weights.shape[1], weights.shape[0])))
    valid = (weights > .5) & (cv2.dilate(occluded, np.ones((7, 7), np.uint8)) == 0)
    errors = []
    for y in range(14, 18):
        for x in range(3, 17):
            keep = valid[y*58:(y+1)*58, x*58:(x+1)*58]
            if keep.sum() >= 50:
                diff = np.abs(canvas[y*58:(y+1)*58, x*58:(x+1)*58]-pixels[y*58:(y+1)*58, x*58:(x+1)*58])
                errors.append(float(diff[keep].mean()))
    return {"observed_floor_cells": len(errors), "floor_rgb_mae_p90": float(np.percentile(errors, 90)),
            "floor_rgb_mae_max": max(errors), "method": "Packaged native layers versus registered source video; visible corners retained."}


def scene_payload(old, new, game):
    source = json.loads(SOURCE.read_bytes())
    scene, = [s for s in source["scenes"] if "native" in s]
    need(scene["mission_id"] == "7500101" and scene["phase_id"] == "7006001", "Exvius scene identity")
    need(sha(json.dumps([[r["display_name"], r["text"]] for r in scene["dialogue"]], ensure_ascii=False).encode())
         == TEXT_HASH, "Changed observed dialogue")
    need(len(scene["dialogue"]) == 18, "Complete observed dialogue")
    previous_decoded = {r["Nnb20keZ"]: r for r in old.table("F_RESOURCE_MAP_MST")}
    previous = {r["Nnb20keZ"]: r for r in map(json.loads, old.read(MASTER).splitlines())}
    need(not {"297501", "397500101"} & previous.keys() and MAP not in old.files and EVENT not in old.files,
         "Baseline must reproduce the missing scene resources")
    rows = [json.loads(line) for line in new.read(MASTER).splitlines()]
    resource = {r["Nnb20keZ"]: r for r in rows}
    need(len(rows) == len(resource), "Resource ID collision")
    need(all(resource.get(k) == v for k, v in previous.items()), "Changed an existing resource")
    need(set(resource)-set(previous) == {"297501", "397500101"}, "Unexpected resource additions")
    for ident, kind, folder, filename in [("297501", "200", "map/SPR6", "750010100.cpk"),
                                          ("397500101", "300", "event/SPR6", "750010101.cpk")]:
        row = resource[ident]
        need([row[k] for k in ("dX0SkK3j", "3LHdc6Qa", "pJ56sAEo")] == [kind, folder, filename], "Wrong resource binding")
        need("WWQ4jXAcRpM" in row["provenance"], "Missing recorded source")
    need(new.read(INDEX) == build_index_plain("F_RESOURCE_MAP_MST", new.read(MASTER), 265), "Native seekable index")
    decoded = {r["Nnb20keZ"]: r for r in new.table("F_RESOURCE_MAP_MST")}
    need(all(decoded.get(k) == v for k, v in previous_decoded.items())
         and set(decoded)-set(previous_decoded) == {"297501", "397500101"}, "Changed another engine resource")
    need(all(decoded[k] == resource[k] for k in ("297501", "397500101")), "Client/engine resource mismatch")
    missions = {r["qo3PECw6"]: r for r in new.table("F_MISSION_MST")}
    before = {r["qo3PECw6"]: r for r in old.table("F_MISSION_MST")}
    need(missions == before, "Changed a mission definition")
    need(missions["7500101"]["q4f9IdMs"] == "297501,397500101,400302", "Original mission resources")
    rules = json.loads(game.read(RULE))["missions"]
    need("7500101" not in rules, "The restored scene is still skipped")
    map_members, event_members = members(new.read(MAP)), members(new.read(EVENT))
    terrain = terrain_metrics(map_members)
    need(terrain["observed_floor_cells"] >= 30 and terrain["floor_rgb_mae_p90"] < 25
         and terrain["floor_rgb_mae_max"] < 40, "Recorded floor differs in exposed cell corners: "+str(terrain))
    version, base = parse_map(map_members["map.bin"], True)
    script_version, append = parse_map(event_members["750010101_event.bin"], False)
    need(version == script_version == 1033 and set(base) == set(append) == {0}, "Native room/version")
    need((base[0]["width"], base[0]["height"]) == (20, 22), "Recorded map bounds")
    need(not any(base[0]["collision"]) and not any(base[0]["plane"]) and not any(append[0]["plane"]), "Nonbattle scene planes")
    events = {r["id"]: r for r in append[0]["events"]}
    need(set(events) == {200000, 200001, 200002}, "Native actor/event ownership")
    actor_ids = {200001: 100008400, 200002: 100008700}
    for ident, npc in actor_ids.items():
        raw = events[ident]["raw"]
        need(raw[28] == 1 and struct.unpack_from(">i", raw, 29)[0] == npc, "Wrong NPC page")
        need("npc"+str(npc)+".png" in event_members, "Missing original NPC sprite")
    autorun = events[200000]
    need(autorun["raw"][28:33] == bytes.fromhex("0000040000"), "Story autorun flags")
    page, = autorun["pages"]
    commands = page["commands"]
    need([c["op"] for c in commands[-7:]] == [24, 1, 67, 1, 4, 1, 92], "Native story termination")
    need(commands[-7]["payload_hex"] == "00010123716a0100" and commands[-5]["payload_hex"] == "01", "Story exit mode")
    reader = native.Reader(autorun["raw"], 33)
    need(reader.byte() == 0 and reader.byte() == 2, "No added autorun conditions")
    labels = [reader.short(), reader.short()]
    length = reader.integer()
    script = reader.take(length)
    need(labels == [length-3, length] and script[labels[0]:] == bytes([92, 0, 0]), "Exit label offsets")
    need(reader.pos == len(autorun["raw"]), "Complete script byte coverage")
    messages = [struct.unpack(">i", bytes.fromhex(c["payload_hex"]))[0] for c in commands if c["op"] == 8]
    need(messages == list(range(210001, 210019)), "Exact dialogue order")
    lines = event_members["750010101_event_text_sg.txt"].decode("utf8").splitlines()
    # Android exposed the hidden cinema window and the wrong teller namespace.
    # These checks fail on the first phone candidate before another attempt.
    before_first = commands[:next(i for i, c in enumerate(commands) if c["op"] == 8)]
    cinema = [c for c in before_first if c["op"] == 103]
    need(cinema[-1]["payload_hex"] == "01", "Normal native dialogue window is hidden")
    initial_faces = [c["payload_hex"] for c in before_first if c["op"] == 11]
    need(initial_faces == ["0100030d4102", "0100030d4201"], "Duke must face left and Charie up in their original sheets")
    for i, (line, expected) in enumerate(zip(lines, scene["dialogue"], strict=True)):
        columns = line.split("^")
        tag = "<name=300013>" if expected["display_name"] == "???" else f'<name_npc={expected["actor_npc_id"]}>'
        text = f'{tag}<br>{expected["text"]}<keywait>'
        need(columns == [str(210001+i)]+[text]*8, "Incorrect packaged English dialogue")
    for c in commands:
        payload = bytes.fromhex(c["payload_hex"])
        if c["op"] in (7, 11, 12):
            need(len(payload) == {7: 15, 11: 6, 12: 6}[c["op"]], "Native actor operand width")
            need(payload[0] in (0, 1) and (payload[0] == 0 or struct.unpack_from(">i", payload, 1)[0] in actor_ids), "Unbound native actor")
        elif c["op"] == 6:
            need(len(payload) == 7, "Native camera operands")
    need(sum(c["op"] == 121 for c in commands) == 1 and "event_title_750.png" in event_members, "Native event title")
    original = members((ROOT/"data/client/files/common_lang/sd/map/11/Ver27_111010200.cpk").read_bytes())
    for name, body in map_members.items():
        if name.endswith(".png"):
            need(original[name] == body, "Changed original forest artwork")
    actors = members((ROOT/"data/client/files/common_lang/sd/npc/Ver65_npc1_common.cpk").read_bytes())
    for npc in actor_ids.values():
        name = f"npc{npc}.png"
        need(event_members[name] == actors[name], "Changed original actor artwork")
    return {"baseline": "Both required native resources absent", "native_version": version,
            "dialogue_pages": len(messages), "actors": actor_ids, "label_offsets": labels, "terrain": terrain,
            "members": {name: sha(new.read(name)) for name in MEMBERS if name != RULE}}


def handler_replay():
    from test_quest_switches import run, LOAD
    seed = json.loads((ROOT/"data/state/testsave.json").read_bytes())
    def request(op, key, mission="7500101"):
        return {"reply_id": op, "body": {key: [{"6uIYE15X": mission}]}}
    actions = [request("29JRaDbd", "uWL9R23w"), request("jnw49dUq", "uWL9R23w"),
               request("x5Unqg2d", "09HRWXDf")]
    need("7500101" not in seed["progress"]["cleared_missions"], "Uncleared scene fixture")
    saved, replies = run(seed, actions, "trembling-seal")
    load = replies[1]
    need(len(load["an6TB4WS"]) == 1 and load["an6TB4WS"][0]["gou39JeI"] == "1"
         and load["an6TB4WS"][0]["6uIYE15X"] == "7006001", "Actual native scene phase")
    resources = load["1IfDqR4n"]
    need(any("750010100" in r["pJ56sAEo"] for r in resources)
         and any("750010101" in r["pJ56sAEo"] for r in resources), "Native handler dropped a required resource")
    need(saved["progress"]["cleared_missions"].count("7500101") == 1, "Native clear not saved")
    again, repeated = run(saved, LOAD+[request("jnw49dUq", "uWL9R23w"), request("jnw49dUq", "uWL9R23w", "7500102")], "trembling-seal-restart")
    need(again["progress"]["cleared_missions"].count("7500101") == 1, "Restart duplicates completion")
    need(repeated[-2]["an6TB4WS"] == load["an6TB4WS"], "Re-entry changed phase")
    need(sum(r["gou39JeI"] == "2" for r in repeated[-1]["an6TB4WS"]) == 2, "Changed the next battle")
    return {"native_handler": "start, resource load, settlement, restart, re-entry and next-stage load",
            "playback_limit": "Cocos execution and actual rendering require the physical Android case."}


def proof(ctx, *, phone):
    facts = scene_payload(ctx.old, ctx.new, ctx.game)
    facts["handler"] = handler_replay()
    if phone:
        result = json.loads(PHONE.read_bytes())
        need(result["passed"] is True and result["serial"] == "Z5CMCYMRTO8TCMNB"
             and result["package"] == "com.exvius.vision.elvlin" and result["slot"] == 8, "Actual physical Android case")
        need(result["manifest_sha256"] == ctx.digest and result["apk_sha256"] == ctx.app["sha256"], "Stale Android inputs")
        need(result["dialogue_pages"] == 18 and all(result[key] is True for key in
             ("native_completion", "restart_persistence", "next_stage_open", "visual_match", "normal_dialogue_ui", "speaker_names_verified", "recording_closed", "driver_disabled")), "Incomplete Android proof")
        facts["phone"] = result
    print(json.dumps(facts, ensure_ascii=True), flush=True)
    return facts


def source_proof(ctx):
    return proof(ctx, phone=False)


def playback_proof(ctx):
    return proof(ctx, phone=True)


if __name__ == "__main__":
    from contextlib import ExitStack
    from check_change_proof import Candidate
    with ExitStack() as stack:
        ctx = Candidate(ROOT/"build/release/beta/r55", stack)
        source_proof(ctx)
