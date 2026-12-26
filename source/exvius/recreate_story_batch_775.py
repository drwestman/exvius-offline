"""Individually authored native story scenes for Season 2 Story Event 775 (The Phantom Blueprint, Part 1).

Covers the first 9 scenes (`7750101`, `7750106`, `7750108`, `7750201`, `7750206`,
`7750208`, `7750301`, `7750307`, `7750401`) on shared map `297751` using `room_id` 0..8.
Script master IDs and versions match surviving Exvius masters (`bundle_summary.json` `resource_versions`).
"""
import copy
import hashlib
import json
import struct

SCENE_FILES = {
    "7750101": ("397750101", "775010101", 11),
    "7750106": ("397750103", "775010103", 11),
    "7750108": ("397750104", "775010104", 11),
    "7750201": ("397750201", "775020101", 10),
    "7750206": ("397750202", "775020102", 6),
    "7750208": ("397750203", "775020103", 9),
    "7750301": ("397750301", "775030101", 11),
    "7750307": ("397750302", "775030102", 11),
    "7750401": ("397750401", "775040101", 11),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100000710: [64, 64, 23, 52, 64, 64, 186],   # 2nd Jake (64:64,16,6,1)
    100004000: [58, 116, 23, 52, 58, 116, 186],  # Heltich (58:116,16,4,0)
}


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "7750101":
        return native_lids_memories(value)
    if mission == "7750106":
        return native_military_man(value)
    if mission == "7750108":
        return native_the_two_who_ran_away(value)
    if mission == "7750201":
        return native_the_famed_technician(value)
    if mission == "7750206":
        return native_the_devices_capabilities(value)
    if mission == "7750208":
        return native_heltichs_research(value)
    if mission == "7750301":
        return native_legion_of_gunsmiths(value)
    if mission == "7750307":
        return native_message_from_the_captain(value)
    if mission == "7750401":
        return native_unexpected_reunion(value)
    return False


def _npc(ident, master, xy, visible=False, **extra):
    out = {
        "event_id": ident,
        "npc_id": master,
        "xy": xy,
        "layer": 3,
        "initial_visible": visible,
    }
    if master in NPC_EVENT_FIELDS and "event_fields" not in extra:
        out["event_fields"] = list(NPC_EVENT_FIELDS[master])
    out.update(extra)
    return out


def _lid_actor(r, value, ident, xy, visible=False):
    """Reuse the verified 8280101 Lid sprite strip directly from season2-story-scenes.json."""
    lid = copy.deepcopy(
        next(s for s in value["scenes"] if s["mission_id"] == "8280101")["animation_assets"]["lid_walk"]
    )
    direction_indices = [list(range(i, i + 4)) for i in (0, 4, 8, 12)]
    raw_lid = r.generated_animation_strip(lid, direction_frame_indices=direction_indices)
    actor = {
        "event_id": ident,
        "event_kind": 0,
        "xy": xy,
        "layer": 3,
        "initial_visible": visible,
        "image": {
            "atlas_id": 30001,
            "name": "scene_8280101_lid_walk.png",
            "sha256": hashlib.sha256(raw_lid).hexdigest(),
            "generated_strip": {"animation": "lid_walk", "direction_frame_indices": direction_indices},
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 4, 12, 0, 3, 1, 0).hex(),
            "page_flags_hex": "00000000",
            "event_fields": [80, 120, 0, 0, 0, 0, 100],
        },
    }
    return lid, actor


def _actor_meta(name, master, source):
    if master is None:
        return None
    ident = str(master)
    return {
        "name": name,
        "npc_id": ident,
        "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source],
    }


PROVENANCE_REPORTS = {
    "data/events/art/7750101-dilmagia-overlook.png": "build/release/beta/r56/scene-7750101-overlook-generated-art.json",
    "data/events/art/7750101-ruins.png": "build/release/beta/r56/scene-7750101-ruins-generated-art.json",
    "data/events/art/7750106-cliffside-trail.png": "build/release/beta/r56/scene-7750106-cliffside-generated-art.json",
    "data/events/art/7750108-rocky-ridge.png": "build/release/beta/r56/scene-7750108-rocky-ridge-generated-art.json",
    "data/events/art/7750201-warship-factory.png": "build/release/beta/r56/scene-7750201-factory-generated-art.json",
    "data/events/art/7750206-forest-path.png": "build/release/beta/r56/scene-7750206-forest-path-generated-art.json",
    "data/events/art/7750208-stone-corridor.png": "build/release/beta/r56/scene-7750208-corridor-generated-art.json",
    "data/events/art/7750301-mine-railway.png": "build/release/beta/r56/scene-7750301-mine-railway-generated-art.json",
    "data/events/art/7750307-weapons-lab.png": "build/release/beta/r56/scene-7750307-weapons-lab-generated-art.json",
    "data/events/art/7750401-factory-entrance.png": "build/release/beta/r56/scene-7750401-factory-entrance-generated-art.json",
    "data/events/art/7750407-jail-cell-heltich.png": "build/release/beta/r56/scene-7750407-jail-heltich-generated-art.json",
    "data/events/art/7750501-jail-cell-ulrica.png": "build/release/beta/r56/scene-7750501-jail-ulrica-generated-art.json",
    "data/events/art/7750507-bridge.png": "build/release/beta/r56/scene-7750507-bridge-generated-art.json",
    "data/events/art/7750507-cargo-cage.png": "build/release/beta/r56/scene-7750507-cargo-cage-generated-art.json",
    "data/events/art/7750607-factory-cargo.png": "build/release/beta/r56/scene-7750607-factory-cargo-generated-art.json",
    "data/events/art/7750701-cliff-east.png": "build/release/beta/r56/scene-7750701-cliff-east-generated-art.json",
    "data/events/art/7750701-cliff-west.png": "build/release/beta/r56/scene-7750701-cliff-west-generated-art.json",
    "data/events/art/7750707-factory-walkway.png": "build/release/beta/r56/scene-7750707-factory-walkway-generated-art.json",
    "data/events/art/7750801-cliff-battle.png": "build/release/beta/r56/scene-7750801-cliff-battle-generated-art.json",
    "data/events/art/7750801-cliff-collapse.png": "build/release/beta/r56/scene-7750801-cliff-collapse-generated-art.json",
    "data/events/art/7750806-cliff-standoff.png": "build/release/beta/r56/scene-7750806-cliff-standoff-generated-art.json",
    "data/events/art/7750808-dilmagia-street.png": "build/release/beta/r56/scene-7750808-street-generated-art.json",
    "data/events/art/7750808-inn-room.png": "build/release/beta/r56/scene-7750808-inn-room-generated-art.json",
}


def _tex(r, path, name, source, approval_date="2026-12-21"):
    sha = hashlib.sha256((r.ROOT / path).read_bytes()).hexdigest()
    report = PROVENANCE_REPORTS.get(path)
    prov = {
        "source": "codex_cli_image_gen" if report else "approved_offline_adaptation",
        "approval_date": approval_date,
        "recording": source,
    }
    if report:
        prov["provenance_report"] = report
    return {
        "path": path,
        "sha256": sha,
        "name": name,
        "provenance": prov,
    }


def _obj(label, tex, rect, translation, layer=0):
    use_rect = [0, 0, 640, 1136] if tex["path"] in PROVENANCE_REPORTS else rect
    parts = [
        {
            "rectangle": use_rect,
            "translation": translation,
            "scale_percent": 100,
            "layer": layer,
            "flip": 0,
        }
    ]
    if layer == 0 and use_rect == [0, 0, 640, 1136]:
        parts.append(
            {
                "rectangle": [0, 960, 640, 176],
                "translation": [translation[0], translation[1] + 960],
                "scale_percent": 100,
                "layer": 4,
                "flip": 0,
            }
        )
    return {
        "name": label,
        "texture": tex["sha256"],
        "provenance": {"path": tex["path"], "sha256": tex["sha256"]},
        "parts": parts,
    }


_EXT_MAP_SPECS = {
    "7750101": ("221102", "data/client/files/common_lang/sd/map/21/Ver21_121010200.cpk", 1042, 21, 49),
    "7750206": ("221104", "data/client/files/common_lang/sd/map/21/Ver31_121010400.cpk", 1045, 31, 4),
    "7750208": ("221103", "data/client/files/common_lang/sd/map/21/Ver38_121010300.cpk", 1045, 38, 73),
    "7750301": ("221102", "data/client/files/common_lang/sd/map/21/Ver21_121010200.cpk", 1042, 21, 50),
}


def _commit(r, mission, fields):
    from plan_story_scenes import source_lock

    if "actors" in fields:
        fields["actors"] = [a for a in fields["actors"] if a is not None]

    if mission in _EXT_MAP_SPECS:
        rid, cpk_rel, fmt_ver, ver, room_id = _EXT_MAP_SPECS[mission]
        nat = fields["native"]
        nat["map_resource_id"] = rid
        nat["room_id"] = room_id
        nat["start_position"] = [room_id, nat["start_position"][1], nat["start_position"][2]]
        nat["existing_map_extension"] = {
            "resource_id": rid,
            "cpk": cpk_rel,
            "format_version": fmt_ver,
            "version": ver,
            "sha256": hashlib.sha256((r.ROOT / cpk_rel).read_bytes()).hexdigest(),
        }

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_lids_memories(value):
    """Jake & Lid in the ruins, then flashback to Heltich & Ulrica overlooking Dilmagia (7750101, room 0)."""
    import recreate_story_scenes as r

    mission = "7750101"
    source = "mXsLc51zqWc:29.125-180.125"
    lines = [
        (44.625, "Jake", "Nothing but ruins around here."),
        (49.750, "Jake", "I don't think anyone's here, but... Shall we take a look, Lid?"),
        (52.875, "Lid", "Yes, let's. Jake, you can start over here."),
        (56.000, "Jake", "Okay. Hello? Lassweeeeeell! Finaaaaaaaa!"),
        (74.125, "Lid", "All those spare parts scattered over there... Such amazing technology...but they've all gone to waste now."),
        (85.000, "Lid", "I guess that device from back then was of the same technology. The one we saw before meeting Rain..."),
        (91.625, "Lid", "Wow. It's been about three years since..."),
        (135.750, "Heltich", "Ulrica, Dilmagia should be coming into view."),
        (144.625, "Ulrica", "Ships crossing the skies endlessly... It really is the city of airships."),
        (148.875, "Ulrica", "Heltich...are we really going into the city?"),
        (155.750, "Heltich", "If we're able to control your power, that'll advance my research, too."),
        (160.500, "Heltich", "Those without potential will gain access to power. This technology will soon see the light of day."),
        (174.125, "Ulrica", "Your research, huh..."),
    ]
    ids = {
        "Jake": 100000710,
        "Lid": None,
        "Heltich": 100004000,
        "Ulrica": 100003900,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]) if ids[name] is not None else None,
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    ruins_tex = _tex(r, "data/events/art/7750101-ruins.png", "scene_7750101_ruins.png", source)
    overlook_tex = _tex(r, "data/events/art/7750101-dilmagia-overlook.png", "scene_7750101_overlook.png", source)
    objects = [
        _obj("ruins", ruins_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("dilmagia overlook", overlook_tex, [0, 0, 640, 1982], [1044, 58]),
    ]

    lid_asset, lid_actor = _lid_actor(r, value, 200002, [400, 140], False)
    actors = [
        _npc(200001, 100000710, [360, 140], False),     # Jake entering ruins from north
        lid_actor,                                       # Lid entering ruins from north
        _npc(200003, 100004000, [1320, 1740], False),   # Heltich on Dilmagia cliffside
        _npc(200004, 100003900, [1410, 1780], False),   # Ulrica on Dilmagia cliffside
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 626])
    script.music("la301_dungeon_temple1.acb")
    script.pause(15)

    # Jake and Lid walk south into the ruins
    script.visible(200001, True)
    script.visible(200002, True)
    script.move(200001, 355, 480, 2, wait=False)
    script.move(200002, 410, 410, 2)
    script.face(200001, 2, wait=False)
    script.face(200002, 0)
    script.window(True, force=True)
    script.say(0)
    script.face(200001, 1)
    script.say(1)
    script.say(2)
    script.face(200001, 0)
    script.say(3)

    # Jake runs south off-screen searching; Lid looks around and recalls three years ago
    script.window(False, force=True)
    script.move(200001, 355, 920, 3)
    script.visible(200001, False)
    script.move(200002, 385, 455, 2)
    script.face(200002, 0)
    script.pause(12)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.say(6)

    # Flashback transition to sky above Dilmagia, panning down to Heltich and Ulrica
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.music("la310_dungeon_bog1.acb")
    script.camera(1364, 626, 0)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(20)
    script.camera(1364, 1472, 1)
    script.visible(200003, True)
    script.visible(200004, True)
    script.move(200003, 1320, 1465, 2, wait=False)
    script.move(200004, 1410, 1510, 2)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200003, 0)
    script.say(10)
    script.say(11)

    # Heltich walks off west; Ulrica lingers then follows
    script.window(False, force=True)
    script.move(200003, 1060, 1465, 2)
    script.visible(200003, False)
    script.face(200004, 2)
    script.pause(12)
    script.window(True, force=True)
    script.say(12)
    script.window(False, force=True)
    script.move(200004, 1060, 1510, 2)
    script.visible(200004, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 0,
        "start_position": [0, 6, 10],
        "dimensions": [32, 38],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(38) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 13 verbatim English pages visually transcribed from mXsLc51zqWc:29.125-180.125.",
            "audio": "Verified PCM (1.0000): la301_dungeon_temple1.acb -> la310_dungeon_bog1.acb.",
            "map": "Shared 297751 room 0 (32x38) holding ruins (640x1136) and stitched Dilmagia overlook (640x1982).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [ruins_tex, overlook_tex],
        "animation_assets": {"lid_walk": lid_asset},
        "native": native,
        "status": "Individually authored 13-page Lid's Memories scene (7750101). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "13 verified English pages transcribed verbatim from mXsLc51zqWc:29.125-180.125.",
            "actors": "Jake (100000710), Lid (8280101 lid_walk), Heltich (100004000, 58x116), Ulrica (100003900).",
            "audio": "la301_dungeon_temple1.acb and la310_dungeon_bog1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_military_man(value):
    """Heltich and Ulrica encounter Killian of the Dirnado army on the cliffside trail (7750106, room 1)."""
    import recreate_story_scenes as r

    mission = "7750106"
    source = "mXsLc51zqWc:211.875-319.0"
    lines = [
        (230.750, "Heltich", "Ulrica, you can rest now. We're safe. There are no more enemies."),
        (238.500, "Ulrica", "...Heltich, are you okay? I didn't hurt you, did I?"),
        (251.875, "???", "Hello there. Who are you? And, what are you doing here?"),
        (261.750, "Heltich", "My name is Heltich. I'm a traveler. And you are...?"),
        (267.625, "???", "I am Killian of the Dirnado army. I'm patrolling the area while checking out our test weapons."),
        (276.875, "Killian", "I found a significant number of felled monsters nearby... Was that your doing?"),
        (281.500, "Heltich", "Yes. I have some facility with magic."),
        (287.625, "Killian", "Some of them were literally torn apart... Were you also responsible for that? That didn't look like the work of magic."),
        (292.375, "Heltich", "...This girl is an exceptional warrior."),
        (299.500, "Ulrica", "Wh-what? Don't point your weapon at me please."),
        (304.875, "Killian", "You don't look like you could harm a fly. Are you really a warrior?"),
        (308.250, "Heltich", "I'm sorry, but we're in a hurry. Let's go, Ulrica."),
        (314.875, "Ulrica", "Heltich! There are still monsters left!"),
    ]
    ids = {
        "Heltich": 100004000,
        "Ulrica": 100003900,
        "???": 100012200,
        "Killian": 100012200,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    trail_tex = _tex(r, "data/events/art/7750106-cliffside-trail.png", "scene_7750106_trail.png", source)
    objects = [_obj("cliffside trail", trail_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100004000, [330, 260], True),   # Heltich upper-left
        _npc(200002, 100003900, [415, 585], True),   # Ulrica lower-center
        _npc(200003, 100012200, [680, 420], False),  # Killian approaching from east
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.move(200001, 355, 390, 2)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Killian walks in from the east
    script.window(False, force=True)
    script.visible(200003, True)
    script.move(200003, 470, 420, 2)
    script.face(200003, 2, wait=False)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.face(200001, 0)
    script.say(8)
    script.face(200003, 0)
    script.say(9)
    script.say(10)

    # Heltich steps down toward Ulrica to leave; monsters interrupt
    script.window(False, force=True)
    script.move(200001, 355, 515, 2)
    script.face(200001, 3, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(11)
    script.music("la304_dungeon_tower1.acb")
    script.face(200002, 0)
    script.say(12)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 1,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 13 verbatim English pages visually transcribed from mXsLc51zqWc:211.875-319.0.",
            "audio": "Verified PCM (0.9860): la302_dungeon_forest1.acb (+ la304_dungeon_tower1.acb alert).",
            "map": "Shared 297751 room 1 (16x24) holding stitched cliffside trail (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Heltich", 100004000, source),
            _actor_meta("Ulrica", 100003900, source),
            _actor_meta("Killian", 100012200, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [trail_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 13-page Military Man scene (7750106). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "13 verified English pages transcribed verbatim from mXsLc51zqWc:211.875-319.0.",
            "actors": "Heltich (100004000, 58x116), Ulrica (100003900), Killian (100012200).",
            "audio": "la302_dungeon_forest1.acb verified from PCM; la304_dungeon_tower1.acb from resource_plan.",
        },
    }
    return _commit(r, mission, fields)


def native_the_two_who_ran_away(value):
    """Heltich and Ulrica flee before Killian arrives on the rocky ridge (7750108, room 2)."""
    import recreate_story_scenes as r

    mission = "7750108"
    source = "mXsLc51zqWc:340.375-421.0"
    lines = [
        (345.500, "Heltich", "Ulrica, it's safe now."),
        (365.375, "Ulrica", "I..."),
        (380.250, "Heltich", "Let's go. I don't feel like getting interrogated by that guy."),
        (392.781, "Ulrica", "Yeah."),
        (405.000, "Killian", "The monsters are gone, but so are those other two. There's something strange about that woman..."),
        (412.000, "Killian", "When they were fighting, it was almost like she was a completely different person."),
        (417.875, "Killian", "They must have headed toward town. Great... I've got a bad feeling something is about to happen."),
    ]
    ids = {
        "Heltich": 100004000,
        "Ulrica": 100003900,
        "Killian": 100012200,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    ridge_tex = _tex(r, "data/events/art/7750108-rocky-ridge.png", "scene_7750108_ridge.png", source)
    objects = [_obj("rocky ridge", ridge_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100004000, [420, 420], True),   # Heltich right
        _npc(200002, 100003900, [310, 465], True),   # Ulrica left
        _npc(200003, 100012200, [375, 110], False),  # Killian entering from north
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la301_dungeon_temple1.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 3)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)

    # Heltich and Ulrica hurry off east; Killian walks in from north
    script.window(False, force=True)
    script.move(200001, 680, 420, 3, wait=False)
    script.move(200002, 680, 465, 3)
    script.visible(200001, False)
    script.visible(200002, False)
    script.pause(12)
    script.visible(200003, True)
    script.move(200003, 375, 435, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.face(200003, 3)
    script.say(6)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 2,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 7 verbatim English pages visually transcribed from mXsLc51zqWc:340.375-421.0.",
            "audio": "Verified PCM (0.9912): la301_dungeon_temple1.acb.",
            "map": "Shared 297751 room 2 (16x24) holding stitched rocky ridge (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [ridge_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 7-page The Two Who Ran Away scene (7750108). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "7 verified English pages transcribed verbatim from mXsLc51zqWc:340.375-421.0.",
            "actors": "Heltich (100004000, 58x116), Ulrica (100003900), Killian (100012200).",
            "audio": "la301_dungeon_temple1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_famed_technician(value):
    """Heltich and Ulrica seek Evan's help at the warship factory; Lid drops by (7750201, room 3)."""
    import recreate_story_scenes as r

    mission = "7750201"
    source = "mXsLc51zqWc:427.5-517.25"
    lines = [
        (435.750, "Evan", "What? Why me?"),
        (441.375, "Heltich", "We've been in town the past few days and talked to quite a few people."),
        (450.000, "Heltich", "They all speak of a skilled technician who understands the true meaning of neutrality, and has respect for the peace of Dirnado."),
        (454.375, "Heltich", "The name on everybody's lips is...Evan. That's you, isn't it?"),
        (463.875, "Heltich", "You may have been used before, but you have the power to save lives."),
        (466.625, "Heltich", "You have an opportunity..."),
        (473.375, "Lid", "Evan. I finished the workshop's budget for next month."),
        (480.125, "Lid", "Hey, what's that you've got there?"),
        (484.750, "Evan", "It's nothing. If you don't need anything else, you can leave now, Lid."),
        (492.500, "Lid", "Excuse me, but that's not what I came for. I'm here to take some spare parts off your hands. A big warship factory like this is bound to have some lying around."),
        (504.625, "Lid", "A little workshop like mine for regular airships doesn't have a lot of extra cash lying around. I wouldn't have to make such a detailed budget report if that was the case."),
        (515.625, "Evan", "Sorry, but could we continue this conversation elsewhere? I've got something to take care of, so why don't we talk along the way?"),
    ]
    ids = {
        "Evan": 100002500,
        "Heltich": 100004000,
        "Ulrica": 100003900,
        "Lid": None,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]) if ids[name] is not None else None,
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    factory_tex = _tex(r, "data/events/art/7750201-warship-factory.png", "scene_7750201_factory.png", source)
    objects = [_obj("warship factory", factory_tex, [0, 0, 640, 1136], [58, 58])]

    lid_asset, lid_actor = _lid_actor(r, value, 200004, [370, 740], False)
    actors = [
        _npc(200001, 100002500, [295, 445], True),   # Evan left
        _npc(200002, 100003900, [355, 395], True),   # Ulrica center-back
        _npc(200003, 100004000, [415, 445], True),   # Heltich right
        lid_actor,                                    # Lid entering from south
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)

    # Lid walks in from the south
    script.window(False, force=True)
    script.visible(200004, True)
    script.move(200004, 370, 610, 3)
    script.face(200004, 1, wait=False)
    script.face(200001, 0, wait=False)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(6)

    # Lid steps left near the cargo cage
    script.window(False, force=True)
    script.move(200004, 195, 610, 2)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)

    # Lid exits west; Evan turns back to Heltich
    script.window(False, force=True)
    script.move(200004, 70, 610, 3)
    script.visible(200004, False)
    script.face(200001, 3, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(11)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 3,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from mXsLc51zqWc:427.5-517.25.",
            "audio": "Verified PCM: la303_dungeon_cave1.acb.",
            "map": "Shared 297751 room 3 (16x24) holding stitched warship factory (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [factory_tex],
        "animation_assets": {"lid_walk": lid_asset},
        "native": native,
        "status": "Individually authored 12-page The Famed Technician scene (7750201). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "12 verified English pages transcribed verbatim from mXsLc51zqWc:427.5-517.25.",
            "actors": "Evan (100002500), Heltich (100004000, 58x116), Ulrica (100003900), Lid (8280101 lid_walk).",
            "audio": "la303_dungeon_cave1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_devices_capabilities(value):
    """Evan, Heltich, and Ulrica discuss berserker awakenings and the device on the forest path (7750206, room 4)."""
    import recreate_story_scenes as r

    mission = "7750206"
    source = "mXsLc51zqWc:548.25-610.125"
    lines = [
        (555.875, "Evan", "Are you okay?"),
        (565.750, "Ulrica", "Yes, it's settled down for now... Heltich, Evan...I...I didn't hurt you, did I?"),
        (570.875, "Heltich", "No, we're both fine."),
        (576.750, "Ulrica", "That's good. I'm sorry, I don't remember anything I do during battle."),
        (583.625, "Heltich", "According to ancient texts, berserker awakenings come about because of an imbalance of magical power."),
        (590.250, "Heltich", "If they can be controlled, then we need not fear awakened powers anymore."),
        (595.750, "Evan", "And this device may lead us to that possibility."),
        (600.625, "Heltich", "If we figure out its design and how it draws magical power, it'll help my research greatly."),
        (606.250, "Heltich", "But I don't want you to force yourself. If you're uncomfortable with it, just say no..."),
    ]
    ids = {
        "Evan": 100002500,
        "Heltich": 100004000,
        "Ulrica": 100003900,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    forest_tex = _tex(r, "data/events/art/7750206-forest-path.png", "scene_7750206_forest.png", source)
    objects = [_obj("forest path", forest_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100002500, [260, 415], True),   # Evan left
        _npc(200002, 100004000, [405, 415], True),   # Heltich right
        _npc(200003, 100003900, [340, 565], True),   # Ulrica south on dirt path
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la206_town_bord1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1)
    script.pause(10)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.say(8)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 4,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 9 verbatim English pages visually transcribed from mXsLc51zqWc:548.25-610.125.",
            "audio": "Verified PCM (1.0000): la206_town_bord1.acb.",
            "map": "Shared 297751 room 4 (16x24) holding stitched forest path (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [forest_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 9-page The Device's Capabilities scene (7750206). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "9 verified English pages transcribed verbatim from mXsLc51zqWc:548.25-610.125.",
            "actors": "Evan (100002500), Heltich (100004000, 58x116), Ulrica (100003900).",
            "audio": "la206_town_bord1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_heltichs_research(value):
    """Heltich tells Evan about his Mysidia research while Ulrica rests in the stone corridor (7750208, room 5)."""
    import recreate_story_scenes as r

    mission = "7750208"
    source = "mXsLc51zqWc:623.875-699.875"
    lines = [
        (630.750, "Heltich", "The berserker awakening requires both physical and mental exertion."),
        (635.625, "Heltich", "The longer the battle, the greater the toll on her body."),
        (643.000, "Heltich", "Up until a few years ago, I was conducting research in Mysidia."),
        (646.000, "Evan", "To control magic?"),
        (652.625, "Heltich", "For the augmentation of natural abilities through the transfer of magical power. I carried out many experiments...on animals."),
        (658.500, "Heltich", "The transfers were successful. But their powers could not be controlled, and the animals turned into monsters."),
        (666.250, "Heltich", "Ulrica's power shows a similar tendency to what I observed in those animals."),
        (673.000, "Heltich", "If she can't control her power, she might suffer the same fate as those animals."),
        (681.750, "Evan", "...And you can't tell me where this device has been used or what purpose it serves."),
        (688.250, "Heltich", "That's right. But it draws out power and lets one use it at will. It's responsible for some part of that."),
        (698.250, "Evan", "I understand. I don't know how far I'll get, but I'll analyze this device for you."),
    ]
    ids = {
        "Heltich": 100004000,
        "Evan": 100002500,
        "Ulrica": 100003900,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    corridor_tex = _tex(r, "data/events/art/7750208-stone-corridor.png", "scene_7750208_corridor.png", source)
    objects = [_obj("stone corridor", corridor_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100002500, [315, 535], True),   # Evan left
        _npc(200002, 100004000, [425, 535], True),   # Heltich right
        _npc(200003, 100003900, [425, 620], True),   # Ulrica resting south of Heltich
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la310_dungeon_bog1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.face(200002, 2)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.face(200002, 0)
    script.say(6)
    script.say(7)
    script.face(200001, 0)
    script.say(8)
    script.face(200002, 2)
    script.say(9)
    script.face(200001, 3)
    script.say(10)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 5,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 11 verbatim English pages visually transcribed from mXsLc51zqWc:623.875-699.875.",
            "audio": "Verified PCM (1.0000): la310_dungeon_bog1.acb.",
            "map": "Shared 297751 room 5 (16x24) holding stitched stone corridor (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [corridor_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 11-page Heltich's Research scene (7750208). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "11 verified English pages transcribed verbatim from mXsLc51zqWc:623.875-699.875.",
            "actors": "Heltich (100004000, 58x116), Evan (100002500), Ulrica (100003900).",
            "audio": "la310_dungeon_bog1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_legion_of_gunsmiths(value):
    """Killian and his Dirnado soldiers test excavated relic weapons in the mine railway (7750301, room 6)."""
    import recreate_story_scenes as r

    mission = "7750301"
    source = "mXsLc51zqWc:712.25-782.375"
    lines = [
        (722.000, "Aloof Soldier", "Compared to the last iteration, we've incorporated many more excavated parts. Are we getting more power out of it?"),
        (725.500, "Killian", "Hmm...the output is higher than expected. Let me run some tests."),
        (730.000, "Soft-spoken Soldier", "Please be careful, commander."),
        (737.500, "Soft-spoken Soldier", "We still don't know the purpose or effects of most of the ancient relics we unearthed from the Wind Shrine and the Wicked Peaks."),
        (742.875, "Killian", "Hmph. You can say that again. Still, we can't let fear get the better of us either."),
        (747.000, "Killian", "Eventually, we'll be installing similar weapons on our warships."),
        (754.500, "Aloof Soldier", "With Grandshelt's air fleet and Zoldaad's army of magitek armors...we're surrounded by formidable armies."),
        (758.875, "Soft-spoken Soldier", "And yet, any talk of weapons or warship development here is often met with disapproval from the populace."),
        (765.625, "Killian", "Don't mind them. They don't have to approve. We aren't asking everyone in Dilmagia to bear arms."),
        (769.250, "Killian", "We wield weapons for those who won't."),
        (775.500, "Aloof Soldier", "I suppose that's why the army as well as our merry Legion of Gunsmiths exists..."),
        (778.500, "Killian", "Exactly. Let's head back to Dilmagia."),
    ]
    ids = {
        "Killian": 100012200,
        "Aloof Soldier": 200100160,
        "Soft-spoken Soldier": 200100160,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    mine_tex = _tex(r, "data/events/art/7750301-mine-railway.png", "scene_7750301_mine.png", source)
    objects = [_obj("mine railway", mine_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012200, [360, 520], True),   # Killian on the railway tracks
        _npc(200002, 200100160, [485, 390], True),   # Aloof Soldier upper-right
        _npc(200003, 200100160, [550, 610], True),   # Soft-spoken Soldier lower-right
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la315_dungeon_mountains1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2)
    script.move(200002, 485, 455, 2)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200002, 0, wait=False)
    script.face(200003, 1)
    script.say(10)
    script.face(200001, 2)
    script.say(11)

    # Killian and soldiers depart west along the tracks
    script.window(False, force=True)
    script.move(200001, 80, 520, 3, wait=False)
    script.move(200002, 340, 455, 2, wait=False)
    script.move(200003, 410, 610, 2)
    script.visible(200001, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 6,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from mXsLc51zqWc:712.25-782.375.",
            "audio": "Original resource_plan BGM: la315_dungeon_mountains1.acb (400315).",
            "map": "Shared 297751 room 6 (16x24) holding stitched mine railway (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [mine_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 12-page Legion of Gunsmiths scene (7750301). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "12 verified English pages transcribed verbatim from mXsLc51zqWc:712.25-782.375.",
            "actors": "Killian (100012200), Aloof Soldier (200100160), Soft-spoken Soldier (200100160).",
            "audio": "la315_dungeon_mountains1.acb (400315).",
        },
    }
    return _commit(r, mission, fields)


def native_message_from_the_captain(value):
    """Killian rejects a dangerous weapon design and receives Evan's message at the lab (7750307, room 7)."""
    import recreate_story_scenes as r

    mission = "7750307"
    source = "mXsLc51zqWc:812.375-879.875"
    lines = [
        (817.375, "Weapon Inventor", "So, you're saying it's too much for common soldiers to use?"),
        (821.500, "Killian", "It's too dangerous. Not much point if it ends up causing injuries on our own side. Go back to the original design for now."),
        (837.250, "Killian", "Something you need?"),
        (844.125, "Soldier", "Chief Engineer Evan left a message for you. He requested your presence at the warship factory as soon as you returned."),
        (847.250, "Killian", "I see. Did he leave anything else?"),
        (850.125, "Soldier", "Nothing, sir. Ah, actually...there was..."),
        (857.250, "Soldier", "I think it may be regarding a strange pair who recently showed up in Dilmagia. It seems they were looking for a skilled engineer."),
        (865.375, "Soldier", "A young mage accompanied by a beautiful girl. There's been talk of them lately."),
        (873.250, "Killian", "Perhaps I had better pay Evan a visit. For some reason...I have a bad feeling about this."),
    ]
    ids = {
        "Killian": 100012200,
        "Weapon Inventor": 200103200,
        "Soldier": 200100160,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    lab_tex = _tex(r, "data/events/art/7750307-weapons-lab.png", "scene_7750307_lab.png", source)
    objects = [_obj("weapons lab", lab_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012200, [285, 505], True),   # Killian left-center
        _npc(200002, 200103200, [395, 445], True),   # Weapon Inventor upper-right
        _npc(200003, 200103200, [370, 565], True),   # Lab Assistant lower-right
        _npc(200004, 200100160, [285, 290], False),  # Soldier entering from north
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la321_dungeon_machine1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Researchers step aside to the right; Soldier enters from north
    script.window(False, force=True)
    script.move(200002, 505, 445, 2, wait=False)
    script.move(200003, 455, 565, 2, wait=False)
    script.visible(200004, True)
    script.move(200004, 285, 395, 2)
    script.face(200004, 0, wait=False)
    script.face(200001, 1)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)

    # Killian walks off north-west to visit Evan
    script.window(False, force=True)
    script.move(200001, 215, 420, 3)
    script.move(200001, 215, 240, 3)
    script.visible(200001, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 7,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 9 verbatim English pages visually transcribed from mXsLc51zqWc:812.375-879.875.",
            "audio": "Original resource_plan BGM: la321_dungeon_machine1.acb (400321).",
            "map": "Shared 297751 room 7 (16x24) holding stitched weapons lab (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [lab_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 9-page Message from the Captain scene (7750307). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "9 verified English pages transcribed verbatim from mXsLc51zqWc:812.375-879.875.",
            "actors": "Killian (100012200), Weapon Inventor & Assistant (200103200), Soldier (200100160).",
            "audio": "la321_dungeon_machine1.acb (400321).",
        },
    }
    return _commit(r, mission, fields)


def native_unexpected_reunion(value):
    """Killian confronts Heltich and Ulrica in Evan's warship factory; they flee south (7750401, room 8)."""
    import recreate_story_scenes as r

    mission = "7750401"
    source = "mXsLc51zqWc:901.875-1055.62"
    lines = [
        (913.750, "Evan", "It's going to be incredibly difficult. Without any clues as to what this thing is, it's going to take some time to analyze it."),
        (923.750, "Evan", "If I had just a bit more information about it, I may be able to use Dirnado's weapons development technology to figure out a way to make it work."),
        (934.625, "Killian", "Hey there. Long time no see, Evan. And...you two. It seems we meet again."),
        (941.875, "Evan", "Killian, do you know these two?"),
        (950.000, "Killian", "We've met, but only briefly."),
        (958.250, "Heltich", "So, you are the one I am told is well-versed in the knowledge of the ancients."),
        (961.625, "Killian", "What exactly...were you three talking about?"),
        (972.250, "Evan", "Killian, what do you make of this thing's construction?"),
        (986.875, "Killian", "It looks like something excavated from a shrine. More than half of it uses technology I'm not familiar with. What is this? And, where did it come from?"),
        (998.000, "Heltich", "It was made in another country. I cannot say any more than that."),
        (1008.000, "Killian", "Oh...is that so? And, who exactly are you two? What brings you to Dilmagia?"),
        (1014.000, "Killian", "Answer me. I find the two of you to be rather suspicious."),
        (1022.750, "Evan", "Killian, wait! Lower your weapon!"),
        (1028.625, "Ulrica", "Are you...an enemy...?"),
        (1034.500, "Heltich", "Ulrica, calm down. He is not an enemy."),
        (1038.375, "Killian", "She looks like how she was before."),
        (1045.625, "Killian", "Move aside mage! I'm going to have to capture this one! I can't have her rampaging through town!"),
        (1050.250, "Heltich", "Ulrica! This way!"),
    ]
    ids = {
        "Evan": 100002500,
        "Heltich": 100004000,
        "Ulrica": 100003900,
        "Killian": 100012200,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]

    entrance_tex = _tex(r, "data/events/art/7750401-factory-entrance.png", "scene_7750401_entrance.png", source)
    objects = [_obj("factory entrance", entrance_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100002500, [330, 480], True),   # Evan near workbench
        _npc(200002, 100004000, [295, 625], True),   # Heltich south-left
        _npc(200003, 100003900, [375, 645], True),   # Ulrica south-right
        _npc(200004, 100012200, [440, 960], False),  # Killian entering from south doorway
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la321_dungeon_machine1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.window(True, force=True)
    script.say(0)
    script.face(200001, 1)
    script.say(1)

    # Killian walks in from the south doorway
    script.window(False, force=True)
    script.visible(200004, True)
    script.move(200004, 440, 495, 3)
    script.face(200004, 2, wait=False)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.face(200001, 0, wait=False)
    script.face(200004, 0)
    script.say(5)
    script.say(6)

    # Evan steps up to the workbench; Killian joins him to inspect the device
    script.window(False, force=True)
    script.move(200001, 250, 415, 2)
    script.face(200001, 1)
    script.window(True, force=True)
    script.say(7)
    script.window(False, force=True)
    script.move(200004, 340, 415, 2)
    script.face(200004, 2)
    script.window(True, force=True)
    script.say(8)
    script.say(9)

    # Killian steps south to confront Heltich & Ulrica; tension rises
    script.window(False, force=True)
    script.move(200004, 340, 505, 2)
    script.face(200004, 0)
    script.window(True, force=True)
    script.say(10)
    script.say(11)
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 0)
    script.say(12)
    script.say(13)
    script.face(200002, 3)
    script.say(14)
    script.say(15)
    script.say(16)
    script.face(200002, 0)
    script.say(17)

    # Heltich and Ulrica flee south through the factory doorway
    script.window(False, force=True)
    script.move(200002, 410, 990, 4, wait=False)
    script.move(200003, 455, 990, 4)
    script.visible(200002, False)
    script.visible(200003, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 8,
        "start_position": [0, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 18 verbatim English pages visually transcribed from mXsLc51zqWc:901.875-1055.62.",
            "audio": "Original resource_plan BGM: la321_dungeon_machine1.acb -> la304_dungeon_tower1.acb.",
            "map": "Shared 297751 room 8 (16x24) holding stitched factory entrance (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [entrance_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 18-page Unexpected Reunion scene (7750401). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "18 verified English pages transcribed verbatim from mXsLc51zqWc:901.875-1055.62.",
            "actors": "Evan (100002500), Heltich (100004000, 58x116), Ulrica (100003900), Killian (100012200).",
            "audio": "la321_dungeon_machine1.acb and la304_dungeon_tower1.acb (400321, 400304).",
        },
    }
    return _commit(r, mission, fields)
