"""Individually authored native story scenes for Season 2 Story Event 775 (The Phantom Blueprint, Part 2).

Covers the final 10 scenes:
- 7750407: An Idea of Power (297751 room 9, 20 pages)
- 7750501: Soaking in Doubt (297751 room 10, 6 pages)
- 7750507: Core of Suspicion (222103 room 18 via existing_map_extension, 12 pages)
- 7750601: The War-torn City (297751 room 11, 19 pages)
- 7750607: Equipment Lost (297751 room 12, 9 pages)
- 7750701: Understanding the Truth (297751 room 13, 10 pages)
- 7750707: Brother's Plans (297751 room 14, 9 pages)
- 7750801: The Limit of Power (297751 room 15, 15 pages)
- 7750806: Reinforcements (297751 room 16, 17 pages)
- 7750808: A Path to Be Taken (2-part: 222101 room 30 + 502101 room 11 via existing_map_extension, 25 pages)
"""
import copy
import hashlib
import json
import struct

SCENE_FILES = {
    "7750407": ("397750402", "775040102", 10),
    "7750501": ("397750501", "775050101", 10),
    "7750507": ("397750502", "775050102", 9),
    "7750601": ("397750601", "775060101", 12),
    "7750607": ("397750602", "775060102", 10),
    "7750701": ("397750701", "775070101", 12),
    "7750707": ("397750702", "775070102", 10),
    "7750801": ("397750801", "775080101", 10),
    "7750806": ("397750802", "775080102", 11),
    "7750808": ("397750803", "775080103", 10),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100000710: [64, 64, 23, 52, 64, 64, 186],   # 2nd Jake (64:64,16,6,1)
    100004000: [58, 116, 23, 52, 58, 116, 186],  # Heltich (58:116,16,4,0)
}

MAP_222103_CPK = "data/client/files/common_lang/sd/map/22/Ver24_122010200.cpk"
MAP_222101_CPK = "data/client/files/common_lang/sd/map/21/Ver61_121020100.cpk"
MAP_502101_CPK = "data/client/files/common_lang/sd/map2/02/Ver25_550210100.cpk"


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "7750407":
        return native_an_idea_of_power(value)
    if mission == "7750501":
        return native_soaking_in_doubt(value)
    if mission == "7750507":
        return native_core_of_suspicion(value)
    if mission == "7750601":
        return native_the_war_torn_city(value)
    if mission == "7750607":
        return native_equipment_lost(value)
    if mission == "7750701":
        return native_understanding_the_truth(value)
    if mission == "7750707":
        return native_brothers_plans(value)
    if mission == "7750801":
        return native_the_limit_of_power(value)
    if mission == "7750806":
        return native_reinforcements(value)
    if mission == "7750808":
        return native_a_path_to_be_taken(value)
    return False


def _npc(ident, master, xy, visible=False, **extra):
    """Build a native NPC actor without npc_image_settings_hex so default anim_flag=1 walks properly."""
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
        return {
            "name": name,
            "npc_id": None,
            "npc_asset": "scene_8280101_lid_walk.png",
            "provenance": ["season2-story-scenes.json:8280101:animation_assets.lid_walk", source],
        }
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


def _ext(r, resource_id, cpk_rel, format_version, version):
    return {
        "resource_id": resource_id,
        "cpk": cpk_rel,
        "format_version": format_version,
        "version": version,
        "sha256": hashlib.sha256((r.ROOT / cpk_rel).read_bytes()).hexdigest(),
    }


def _fade_out(script):
    script.add(14, bytes.fromhex("010000000303"), wait=True)


def _fade_in(script):
    script.add(14, bytes.fromhex("000000000303"), wait=True)


def _commit(r, mission, fields):
    from plan_story_scenes import source_lock

    if "actors" in fields:
        fields["actors"] = [a for a in fields["actors"] if a is not None and a.get("npc_id") is not None]

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_an_idea_of_power(value):
    """Killian interrogates Heltich through the prison cell bars (7750407, 297751 room 9)."""
    import recreate_story_scenes as r

    mission = "7750407"
    source = "mXsLc51zqWc:1078.25-1238.0"
    lines = [
        (1083.250, "Killian", "A berserker..."),
        (1092.750, "Heltich", "She's not a monster. She just has a hereditary trait that creates an imbalance of power within."),
        (1098.500, "Killian", "But when she's unable to control that power, she becomes a danger to everyone around her."),
        (1105.500, "Heltich", "That is why I am researching for a way to control it. If it's controllable, others may be able to wield that great power."),
        (1109.625, "Killian", "Why would something like that be necessary?"),
        (1115.375, "Heltich", "Is it any different than the weapons you people are developing?"),
        (1122.625, "Heltich", "I understand that the machine weapons of Dirnado were originally created so that the weak could protect themselves."),
        (1132.125, "Killian", "...Carrie's Gift, huh? I see that you've done your history research."),
        (1140.375, "Killian", "Then I trust you've also heard of the Tragedy of Medius."),
        (1148.500, "Killian", "He gave weapons to the powerless and was ultimately killed by the very guns he created."),
        (1152.625, "Heltich", "Is that not exactly what you are doing with the weapons you create here?"),
        (1162.000, "Killian", "On the contrary. Those incapable of controlling power should not be the ones to wield it."),
        (1165.375, "Killian", "Those who can will responsibly protect the ones who cannot. That is all there is to it."),
        (1178.500, "Heltich", "Oh really? So it is the job of people like you to protect the citizens of Dirnado?"),
        (1187.375, "Heltich", "If that is so, what would you tell the dead who lost their lives because you weren't around to protect them?"),
        (1194.250, "Killian", "Harnessing power that one cannot control only leads to more unfortunate deaths."),
        (1203.000, "Killian", "Power will only destroy those who cannot wield it. Just look at what happened today! How many people do you think you injured trying to escape!?"),
        (1213.250, "Heltich", "That only happened because you needlessly raised your weapon against us. Perhaps you are the one who cannot control your own power."),
        (1222.500, "Killian", "...I see trying to reason with you will get us nowhere."),
        (1231.875, "Killian", "We will dispose of your apparatus. You, along with Evan, shall be punished according to the law. We will speak again when that punishment has been decided."),
    ]
    ids = {
        "Heltich": 100004000,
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

    cell_tex = _tex(r, "data/events/art/7750407-jail-cell-heltich.png", "scene_7750407_jail_heltich.png", source)
    objects = [_obj("prison cell", cell_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100004000, [330, 265], True),   # Heltich inside cell
        _npc(200002, 100012200, [360, 565], True),   # Killian in corridor outside
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 626])
    script.music("la306_dungeon_sewer1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(12)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.face(200001, 3)
    script.say(3)
    script.say(4)
    script.face(200001, 0)
    script.say(5)
    script.say(6)
    script.say(7)

    # Killian paces left while citing the Tragedy of Medius
    script.window(False, force=True)
    script.move(200002, 265, 565, 2)
    script.face(200002, 2)
    script.window(True, force=True)
    script.say(8)
    script.say(9)
    script.say(10)
    script.face(200002, 1)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)

    # Killian steps up toward the bars in anger; Heltich steps right up to the bars
    script.window(False, force=True)
    script.move(200002, 265, 520, 3)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(16)
    script.window(False, force=True)
    script.move(200001, 265, 385, 3)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(17)
    script.say(18)

    # Killian steps back, delivers verdict, and walks away down the corridor
    script.window(False, force=True)
    script.move(200002, 265, 575, 2)
    script.face(200002, 0)
    script.window(True, force=True)
    script.say(19)
    script.window(False, force=True)
    script.move(200002, 70, 575, 3)
    script.visible(200002, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 9,
        "start_position": [9, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 20 verbatim English pages visually transcribed from mXsLc51zqWc:1078.25-1238.0.",
            "audio": "Original resource_plan BGM: la306_dungeon_sewer1.acb (400306).",
            "map": "Shared 297751 room 9 (16x24) holding stitched prison cell (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [cell_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 20-page An Idea of Power scene (7750407). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "20 verified English pages transcribed verbatim from mXsLc51zqWc:1078.25-1238.0.",
            "actors": "Heltich (100004000, 58x116), Killian (100012200).",
            "audio": "la306_dungeon_sewer1.acb (400306).",
        },
    }
    return _commit(r, mission, fields)


def native_soaking_in_doubt(value):
    """Ulrica apologizes to Evan from her prison cell and doubts herself (7750501, 297751 room 10)."""
    import recreate_story_scenes as r

    mission = "7750501"
    source = "mXsLc51zqWc:1244.5-1285.25"
    lines = [
        (1249.000, "Ulrica", "I always figured this would happen at some point. I owe you an apology."),
        (1255.875, "Ulrica", "I owe one to Heltich as well."),
        (1264.750, "Ulrica", "To tell you the truth, his research was never that important to me. I wouldn't have minded even if he didn't study my condition."),
        (1272.250, "Ulrica", "It's just that...I was happy that he needed me for more than my ability to fight. He was the first one to see me as more than that."),
        (1276.875, "Ulrica", "But...everything still ended up going wrong..."),
        (1282.125, "Ulrica", "Perhaps it would be better for everyone if they just stayed away from me."),
    ]
    ids = {
        "Ulrica": 100003900,
        "Evan": 100002500,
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

    cell_tex = _tex(r, "data/events/art/7750501-jail-cell-ulrica.png", "scene_7750501_jail_ulrica.png", source)
    objects = [_obj("ulrica prison cell", cell_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100003900, [365, 320], True),   # Ulrica inside cell
        _npc(200002, 100002500, [365, 565], True),   # Evan in corridor outside
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la205_town_desertedmetropolis1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(12)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.face(200001, 2)
    script.say(4)

    # Ulrica turns away and walks back toward the rear of her cell
    script.window(False, force=True)
    script.move(200001, 365, 225, 2)
    script.face(200001, 1)
    script.window(True, force=True)
    script.say(5)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 10,
        "start_position": [10, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 6 verbatim English pages visually transcribed from mXsLc51zqWc:1244.5-1285.25.",
            "audio": "Original resource_plan BGM: la205_town_desertedmetropolis1.acb (400205).",
            "map": "Shared 297751 room 10 (16x24) holding stitched Ulrica prison cell (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [cell_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 6-page Soaking in Doubt scene (7750501). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "6 verified English pages transcribed verbatim from mXsLc51zqWc:1244.5-1285.25.",
            "actors": "Ulrica (100003900), Evan (100002500).",
            "audio": "la205_town_desertedmetropolis1.acb (400205).",
        },
    }
    return _commit(r, mission, fields)


def native_core_of_suspicion(value):
    """Lid discovers Evan's blueprints at the cargo cage, then Dr. Lazarov ambushes Evan on the bridge (7750507, 222103 room 18)."""
    import recreate_story_scenes as r

    mission = "7750507"
    source = "mXsLc51zqWc:1292.25-1424.0"
    lines = [
        (1300.125, "Lid", "He's been pulling all-nighters a lot lately... Is this what he's been working on?"),
        (1315.375, "Evan", "Are you here for more parts!? Go in the back and get what you came for!"),
        (1321.500, "Lid", "Hold on Evan! What is that? I've never seen anything like it. And, those design specs..."),
        (1325.875, "Evan", "Lid, that is none of your business. Just forget you saw anything."),
        (1328.375, "Evan", "This...this isn't something you should get involved in."),
        (1369.000, "Dr. Lazarov", "You've done your research, I see. Hmm...yes, there's no doubt about it."),
        (1375.375, "Evan", "I knew this was one of your inventions."),
        (1381.625, "Evan", "It deprives human bodies of their normal functions and...is a pathway to many abilities some consider to be unnatural..."),
        (1390.125, "Evan", "A device that creates puppets, essentially. And you've used it on real people!?"),
        (1394.125, "Dr. Lazarov", "Evan, please. It's a complicated matter, so listen to what I have to say first."),
        (1412.375, "Dr. Lazarov", "Has it been used on real people, you ask? Come to think of it, I haven't tried it on anyone from Dirnado, yet."),
        (1419.500, "Dr. Lazarov", "Evan, what a fantastic opportunity. Soon you'll be helping me more than you ever expected."),
    ]
    ids = {
        "Lid": None,
        "Evan": 100002500,
        "Dr. Lazarov": 100002200,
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

    cage_tex = _tex(r, "data/events/art/7750507-cargo-cage.png", "scene_7750507_cage.png", source)
    bridge_tex = _tex(r, "data/events/art/7750507-bridge.png", "scene_7750507_bridge.png", source)
    objects = [
        _obj("cargo cage", cage_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("dilmagia bridge", bridge_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    lid_asset, lid_actor = _lid_actor(r, value, 200001, [355, 455], True)
    actors = [
        lid_actor,                                       # Lid inspecting cargo cage
        _npc(200002, 100002500, [440, 660], False),      # Evan entering from south-east
        _npc(200003, 100002500, [1255, 515], False),     # Evan on bridge facing Lazarov
        _npc(200004, 100002200, [1425, 515], False),     # Dr. Lazarov on bridge
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la104_event_wrongness.acb")
    script.face(200001, 2)
    script.pause(12)
    script.window(True, force=True)
    script.say(0)

    # Evan hurries in and confronts Lid by the cargo cage
    script.window(False, force=True)
    script.visible(200002, True)
    script.move(200002, 415, 505, 3)
    script.move(200002, 355, 505, 3)
    script.face(200002, 1, wait=False)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(1)

    # Evan steps back down; Lid presses him about the specs
    script.window(False, force=True)
    script.move(200002, 405, 610, 3)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)

    # Transition to Dilmagia bridge: Evan confronts Dr. Lazarov
    script.window(False, force=True)
    _fade_out(script)
    script.music("la317_dungeon_ruins1.acb")
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.face(200003, 3, wait=False)
    script.face(200004, 2)
    script.camera(1364, 626, 0)
    _fade_in(script)
    script.pause(12)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.say(7)

    # Evan steps toward Dr. Lazarov; Lazarov steps in and strikes him down
    script.window(False, force=True)
    script.move(200003, 1320, 515, 3)
    script.face(200003, 3)
    script.window(True, force=True)
    script.say(8)
    script.say(9)
    script.window(False, force=True)
    script.move(200004, 1365, 515, 3)
    script.pause(15)
    script.move(200003, 1365, 565, 4)
    script.face(200004, 0)
    script.pause(15)
    script.window(True, force=True)
    script.say(10)
    script.say(11)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "222103",
        "room_id": 18,
        "start_position": [18, 6, 10],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": objects,
        "existing_map_extension": _ext(r, "222103", MAP_222103_CPK, 1045, 24),
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from mXsLc51zqWc:1292.25-1424.0.",
            "audio": "Original resource_plan BGM: la104_event_wrongness.acb -> la317_dungeon_ruins1.acb.",
            "map": "222103 room 18 via existing_map_extension holding cargo cage and Dilmagia bridge (640x1136 each).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [cage_tex, bridge_tex],
        "animation_assets": {"lid_walk": lid_asset},
        "native": native,
        "status": "Individually authored 12-page Core of Suspicion scene (7750507). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "12 verified English pages transcribed verbatim from mXsLc51zqWc:1292.25-1424.0.",
            "actors": "Lid (8280101 lid_walk), Evan (100002500), Dr. Lazarov (100002200).",
            "audio": "la104_event_wrongness.acb and la317_dungeon_ruins1.acb (400104, 400317).",
        },
    }
    return _commit(r, mission, fields)


def native_the_war_torn_city(value):
    """Undead overrun Dilmagia; Killian releases Heltich to help stop the device (7750601, 297751 room 11)."""
    import recreate_story_scenes as r

    mission = "7750601"
    source = "mXsLc51zqWc:1455.5-1588.75"
    lines = [
        (1460.000, "Killian", "There are monsters in the city!?"),
        (1465.375, "Upset Soldier", "W-well, they're not monsters exactly... They're like people, but strictly speaking, they're not people..."),
        (1470.000, "Killian", "What are you saying, soldier!? Start making sense!"),
        (1478.750, "Upset Soldier", "Well, to put it simply...there are...dead people walking about!"),
        (1489.750, "Upset Soldier", "The weapons approved for use inside the city are having no effect on them...and we don't have the time to wait for an order authorizing more force!"),
        (1493.125, "Upset Soldier", "Sir! What in the world is causing this!?"),
        (1504.875, "Heltich", "I'll wager it's that device that's causing this. Didn't you say you were going to destroy it...?"),
        (1512.500, "Heltich", "You said you'd let us go, right? We'll do what you asked for now."),
        (1516.375, "Killian", "Thank you. Our machine weapons are too powerful to use safely within the city."),
        (1523.375, "Heltich", "Of course. With magic, I can limit the power. And, I'm the one who brought the device."),
        (1531.125, "Killian", "Is that device you gave to Evan really the cause of all this?"),
        (1537.625, "Heltich", "I can't say whether it's malfunctioning or if it was intentional, but there's no doubt that somebody used the device."),
        (1542.250, "Heltich", "If we don't stop it, things will only get worse. We should destroy it as quickly as possible."),
        (1548.500, "Killian", "Right. I'll go speak with Evan right away. Leave that to me."),
        (1558.750, "Heltich", "...And what about Ulrica?"),
        (1565.625, "Killian", "Unfortunately, she'll have to come from outside of town. Think we can manage to meet up there?"),
        (1573.750, "Heltich", "I see, just in case she awakens inside of town, right? I guess it can't be helped. Understood."),
        (1579.875, "Killian", "Once we get rid of these undead and make it outside of town, we'll be in the clear. However... We won't be able to return. Are you all set?"),
        (1584.125, "Heltich", "Yeah, I'm ready. Thanks for the help. I'll be seeing you later."),
    ]
    ids = {
        "Killian": 100012200,
        "Upset Soldier": 200100160,
        "Weapon Inventor": 200103200,
        "Heltich": 100004000,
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

    lab_tex = _tex(r, "data/events/art/7750307-weapons-lab.png", "scene_7750601_lab.png", source)
    cell_tex = _tex(r, "data/events/art/7750407-jail-cell-heltich.png", "scene_7750601_cell.png", source)
    objects = [
        _obj("weapons lab", lab_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("prison cell", cell_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100012200, [415, 455], True),      # Killian in weapons lab
        _npc(200002, 200100160, [245, 455], True),      # Upset Soldier reporting
        _npc(200003, 200103200, [465, 365], True),      # Researcher upper-right
        _npc(200004, 200103200, [265, 620], True),      # Researcher lower-left
        _npc(200005, 100004000, [1305, 385], False),    # Heltich inside prison cell
        _npc(200006, 100012200, [1325, 565], False),    # Killian in prison corridor
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la107_event_emergency.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 2, wait=False)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 305, 455, 3)
    script.face(200001, 2)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)

    # Killian rushes out of the lab to Heltich's prison cell
    script.window(False, force=True)
    script.move(200001, 305, 220, 4)
    script.visible(200001, False)
    _fade_out(script)
    script.music("la307_dungeon_castle1.acb")
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200005, True)
    script.visible(200006, True)
    script.face(200005, 0, wait=False)
    script.face(200006, 1)
    script.camera(1364, 626, 0)
    _fade_in(script)
    script.window(True, force=True)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)

    # Killian unlocks the cell door and Heltich steps out into the corridor
    script.window(False, force=True)
    script.move(200006, 1465, 565, 3)
    script.face(200006, 1)
    script.move(200005, 1465, 385, 2)
    script.move(200005, 1465, 505, 2)
    script.face(200005, 0)
    script.window(True, force=True)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)

    # Heltich heads west out of the prison corridor
    script.window(False, force=True)
    script.move(200005, 1120, 505, 3)
    script.visible(200005, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 11,
        "start_position": [11, 6, 10],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 19 verbatim English pages visually transcribed from mXsLc51zqWc:1455.5-1588.75.",
            "audio": "Original resource_plan BGM: la107_event_emergency.acb -> la307_dungeon_castle1.acb.",
            "map": "Shared 297751 room 11 (32x24) holding weapons lab and prison cell (640x1136 each).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [lab_tex, cell_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 19-page The War-torn City scene (7750601). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "19 verified English pages transcribed verbatim from mXsLc51zqWc:1455.5-1588.75.",
            "actors": "Killian (100012200), Upset Soldier (200100160), Weapon Inventors (200103200), Heltich (100004000, 58x116).",
            "audio": "la107_event_emergency.acb and la307_dungeon_castle1.acb (400107, 400307).",
        },
    }
    return _commit(r, mission, fields)


def native_equipment_lost(value):
    """Killian confronts brainwashed Evan at the empty cargo cage; Evan slips away (7750607, 297751 room 12)."""
    import recreate_story_scenes as r

    mission = "7750607"
    source = "mXsLc51zqWc:1607.5-1682.5"
    lines = [
        (1622.500, "Killian", "Evan! Where is the device!? The entire city is in a state of emergency!"),
        (1627.625, "Killian", "The mage who gave it to you told me that it's what's causing all this. What did you do?"),
        (1633.375, "Evan", "The ability to freely control a human body... Magnificent, wouldn't you say?"),
        (1637.875, "Killian", "Evan? Give me the device. Now."),
        (1642.500, "Killian", "What?"),
        (1652.000, "Evan", "You could learn a lot from this. If you could control them as soldiers, this country would become quite formidable."),
        (1656.250, "Killian", "That's enough Evan! This isn't a joke!"),
        (1660.625, "Evan", "You could have the ability to create magnificent weapons."),
        (1678.250, "Killian", "Damn it! Where did he put the device!?"),
    ]
    ids = {
        "Evan": 100002500,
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

    cargo_tex = _tex(r, "data/events/art/7750607-factory-cargo.png", "scene_7750607_cargo.png", source)
    objects = [_obj("factory cargo hall", cargo_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100002500, [385, 315], True),   # Evan standing by empty cargo cage
        _npc(200002, 100012200, [450, 740], False),  # Killian entering from south
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 1)
    script.pause(12)

    # Killian runs in from the south corridor
    script.visible(200002, True)
    script.move(200002, 450, 465, 3)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)

    # Evan turns south toward Killian with a cold stare
    script.face(200001, 0)
    script.say(5)
    script.window(False, force=True)
    script.move(200002, 450, 415, 3)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(6)
    script.say(7)

    # Evan walks away north off-screen; Killian checks the empty hall
    script.window(False, force=True)
    script.move(200001, 385, 110, 2)
    script.visible(200001, False)
    script.move(200002, 450, 520, 2)
    script.face(200002, 2)
    script.window(True, force=True)
    script.say(8)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 12,
        "start_position": [12, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 9 verbatim English pages visually transcribed from mXsLc51zqWc:1607.5-1682.5.",
            "audio": "Original resource_plan BGM: la304_dungeon_tower1.acb (400304).",
            "map": "Shared 297751 room 12 (16x24) holding stitched factory cargo hall (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [cargo_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 9-page Equipment Lost scene (7750607). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "9 verified English pages transcribed verbatim from mXsLc51zqWc:1607.5-1682.5.",
            "actors": "Evan (100002500), Killian (100012200).",
            "audio": "la304_dungeon_tower1.acb (400304).",
        },
    }
    return _commit(r, mission, fields)


def native_understanding_the_truth(value):
    """Heltich tells Ulrica he is giving up his research; undead emerge outside the city (7750701, 297751 room 13)."""
    import recreate_story_scenes as r

    mission = "7750701"
    source = "mXsLc51zqWc:1688.5-1766.38"
    lines = [
        (1693.250, "Heltich", "The undead have been taken care of. But now...my research is back to square one."),
        (1698.375, "Ulrica", "Heltich! I'm so glad you're all right!"),
        (1705.500, "Heltich", "Ulrica, I'm sorry for getting you into all of this."),
        (1713.750, "Heltich", "And, it wasn't just you. I exposed the people of Dirnado to danger while they were powerless to fight back."),
        (1717.500, "Ulrica", "Heltich?\nWhat's the matter?"),
        (1727.875, "Heltich", "I'm sorry, but I'm thinking about giving up on my research."),
        (1735.000, "Ulrica", "Does that mean...that you don't need me anymore?"),
        (1739.875, "Heltich", "I suppose so... If I discontinue my research, then there is nothing I can do for you."),
        (1745.875, "???", "Nnngh..."),
        (1764.625, "Heltich", "...Undead outside the city? Is somebody still using the device!?"),
    ]
    ids = {
        "Heltich": 100004000,
        "Ulrica": 100003900,
        "???": 200101000,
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

    west_tex = _tex(r, "data/events/art/7750701-cliff-west.png", "scene_7750701_cliff_west.png", source)
    east_tex = _tex(r, "data/events/art/7750701-cliff-east.png", "scene_7750701_cliff_east.png", source)
    objects = [
        _obj("cliff west", west_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("cliff east", east_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100004000, [345, 500], True),       # Heltich on west cliff
        _npc(200002, 100003900, [680, 500], False),      # Ulrica running in from east
        _npc(200003, 200101000, [1455, 610], True),      # Undead 1 on east cliff
        _npc(200004, 200101100, [1575, 620], True),      # Undead 2 on east cliff
        _npc(200005, 200101400, [1495, 720], True),      # Undead 3 on east cliff
        _npc(200006, 200101500, [1625, 665], True),      # Undead 4 on east cliff
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la310_dungeon_bog1.acb")
    script.face(200001, 2)
    script.pause(10)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Ulrica runs up to Heltich from the east
    script.window(False, force=True)
    script.visible(200002, True)
    script.move(200002, 445, 500, 3)
    script.face(200002, 2, wait=False)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)

    # Alert! Groan from the east; pan over to see undead shambling outside the city
    script.music("la107_event_emergency.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 3)
    script.say(8)
    script.window(False, force=True)
    _fade_out(script)
    script.camera(1364, 626, 0)
    script.face(200003, 2, wait=False)
    script.face(200004, 2, wait=False)
    script.face(200005, 2, wait=False)
    script.face(200006, 2)
    _fade_in(script)
    script.move(200003, 1395, 610, 1, wait=False)
    script.move(200004, 1515, 620, 1, wait=False)
    script.move(200005, 1435, 720, 1, wait=False)
    script.move(200006, 1565, 665, 1)
    script.pause(15)

    # Pan back to Heltich and Ulrica
    _fade_out(script)
    script.camera(378, 626, 0)
    _fade_in(script)
    script.window(True, force=True)
    script.say(9)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 13,
        "start_position": [13, 6, 10],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 10 verbatim English pages visually transcribed from mXsLc51zqWc:1688.5-1766.38.",
            "audio": "Original resource_plan BGM: la310_dungeon_bog1.acb -> la107_event_emergency.acb.",
            "map": "Shared 297751 room 13 (32x24) holding stitched west and east cliff plateaus (640x1136 each).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Heltich", 100004000, source),
            _actor_meta("Ulrica", 100003900, source),
            _actor_meta("Undead", 200101000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [west_tex, east_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 10-page Understanding the Truth scene (7750701). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "10 verified English pages transcribed verbatim from mXsLc51zqWc:1688.5-1766.38.",
            "actors": "Heltich (100004000, 58x116), Ulrica (100003900), Undead (200101000/200101100/200101400/200101500).",
            "audio": "la310_dungeon_bog1.acb and la107_event_emergency.acb (400310, 400107).",
        },
    }
    return _commit(r, mission, fields)


def native_brothers_plans(value):
    """Lid tells Killian about Evan's discarded magical-energy storage designs (7750707, 297751 room 14)."""
    import recreate_story_scenes as r

    mission = "7750707"
    source = "mXsLc51zqWc:1792.75-1860.75"
    lines = [
        (1799.625, "Lid", "I'm sorry. I don't know what happened to the device either."),
        (1804.250, "Killian", "I see... Sorry for making you come all the way out here, Lid."),
        (1813.250, "Lid", "Killian. Is that thing dangerous? Evan's been working on it non-stop lately."),
        (1824.625, "Lid", "I was curious, so I've been taking peeks at the device and his design specs whenever he wasn't around."),
        (1833.750, "Lid", "If that thing really is dangerous, then the specs probably have something we can use to fight back."),
        (1839.375, "Lid", "They looked like designs for a device that would store the excess magical energy people give off."),
        (1842.625, "Killian", "Did he finish making it!?"),
        (1849.375, "Lid", "No... He recently threw the plans away. He's been acting strange ever since."),
        (1856.750, "Killian", "I see... Well, for now, I have to find the device. The city is in trouble, Lid. Stay here, understand?"),
    ]
    ids = {
        "Lid": None,
        "Killian": 100012200,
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

    walkway_tex = _tex(r, "data/events/art/7750707-factory-walkway.png", "scene_7750707_walkway.png", source)
    objects = [_obj("factory walkway", walkway_tex, [0, 0, 640, 1136], [58, 58])]

    lid_asset, lid_actor = _lid_actor(r, value, 200001, [315, 480], True)
    actors = [
        lid_actor,                                    # Lid on left
        _npc(200002, 100012200, [430, 480], True),    # Killian on right
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la321_dungeon_machine1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.pause(10)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.face(200001, 0)
    script.say(3)
    script.say(4)
    script.face(200001, 3)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 14,
        "start_position": [14, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 9 verbatim English pages visually transcribed from mXsLc51zqWc:1792.75-1860.75.",
            "audio": "Original resource_plan BGM: la321_dungeon_machine1.acb (400321).",
            "map": "Shared 297751 room 14 (16x24) holding stitched factory walkway (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [walkway_tex],
        "animation_assets": {"lid_walk": lid_asset},
        "native": native,
        "status": "Individually authored 9-page Brother's Plans scene (7750707). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "9 verified English pages transcribed verbatim from mXsLc51zqWc:1792.75-1860.75.",
            "actors": "Lid (8280101 lid_walk), Killian (100012200).",
            "audio": "la321_dungeon_machine1.acb (400321).",
        },
    }
    return _commit(r, mission, fields)


def native_the_limit_of_power(value):
    """Dr. Lazarov mocks Heltich as the device fails; Ulrica collapses from exhaustion and begs Heltich to run (7750801, 297751 room 15)."""
    import recreate_story_scenes as r

    mission = "7750801"
    source = "mXsLc51zqWc:1865.25-1986.38"
    lines = [
        (1879.125, "Heltich", "They just keep coming... Somebody must still be using the device..."),
        (1884.125, "Heltich", "Ulrica's been fighting too long in her awakened state... She's not going to last much longer."),
        (1900.125, "Dr. Lazarov", "What's this? There are some who yet live? How unfortunate then, that my device has come to the end of its life."),
        (1908.250, "Dr. Lazarov", "This old model is lacking in durability, that is for sure. But, it has been some time since I had so many corpses for testing. This data will be quite useful."),
        (1919.250, "Dr. Lazarov", "Thank you for your assistance in my research. It's a shame we no longer see eye to eye, Heltich."),
        (1925.625, "Dr. Lazarov", "What? Planning to berate me for my methods again? You might want to worry about your own problems first."),
        (1930.375, "Dr. Lazarov", "Isn't that one a friend of yours?"),
        (1936.125, "Ulrica", "Must kill...enemies......"),
        (1939.500, "Dr. Lazarov", "You should hurry if you're going to save her! Now then, if you'll excuse me!"),
        (1948.750, "Heltich", "She must have used the rest of her power! Ulrica! Are you all right!? It's me!"),
        (1953.625, "Ulrica", "Heltich...I...can't feel my body anymore. Go... Save yourself..."),
        (1956.125, "Heltich", "What are you saying...?"),
        (1961.500, "Ulrica", "...Heltich... You've stayed with me for so long... I'm so...grateful..."),
        (1965.250, "Ulrica", "But if you're giving up your research, then you don't need me anymore..."),
        (1972.125, "Ulrica", "I...want you to live... So please, hurry..."),
    ]
    ids = {
        "Heltich": 100004000,
        "Dr. Lazarov": 100002200,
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

    battle_tex = _tex(r, "data/events/art/7750801-cliff-battle.png", "scene_7750801_battle.png", source)
    collapse_tex = _tex(r, "data/events/art/7750801-cliff-collapse.png", "scene_7750801_collapse.png", source)
    objects = [
        _obj("cliff battle", battle_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("cliff collapse", collapse_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100004000, [480, 480], True),       # Heltich on upper cliff
        _npc(200002, 100002200, [140, 480], False),      # Dr. Lazarov entering from west
        _npc(200003, 200101000, [440, 635], True),       # Undead south-left
        _npc(200004, 200101100, [540, 650], True),       # Undead south-right
        _npc(200005, 100003900, [1370, 575], False),     # Ulrica collapsed on western plateau
        _npc(200006, 100004000, [1200, 420], False),     # Heltich rushing to Ulrica
        _npc(200007, 200101000, [1545, 480], False),     # Surrounding undead east
        _npc(200008, 200101100, [1175, 515], False),     # Surrounding undead west
        _npc(200009, 200101400, [1585, 650], False),     # Surrounding undead south-east
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Dr. Lazarov walks in from the west
    script.window(False, force=True)
    script.visible(200002, True)
    script.move(200002, 260, 480, 2)
    script.face(200002, 3, wait=False)
    script.face(200001, 2)
    script.music("la321_dungeon_machine1.acb")
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.window(False, force=True)
    script.move(200001, 355, 480, 3)
    script.face(200001, 2)
    script.window(True, force=True)
    script.say(6)

    # Cut to Ulrica collapsed on the cliffside surrounded by undead
    script.window(False, force=True)
    _fade_out(script)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200005, True)
    script.visible(200007, True)
    script.visible(200009, True)
    script.face(200005, 0, wait=False)
    script.face(200007, 2, wait=False)
    script.face(200009, 2)
    script.camera(1364, 626, 0)
    _fade_in(script)
    script.window(True, force=True)
    script.say(7)
    script.say(8)

    # Heltich rushes in to shield Ulrica
    script.window(False, force=True)
    script.visible(200006, True)
    script.move(200006, 1370, 505, 4)
    script.face(200006, 0)
    script.window(True, force=True)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)

    # Undead close in around Heltich and Ulrica; Heltich stands his ground
    script.window(False, force=True)
    script.visible(200008, True)
    script.move(200008, 1265, 515, 1, wait=False)
    script.move(200007, 1485, 505, 1, wait=False)
    script.face(200006, 2)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 15,
        "start_position": [15, 6, 10],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 15 verbatim English pages visually transcribed from mXsLc51zqWc:1865.25-1986.38.",
            "audio": "Original resource_plan BGM: la304_dungeon_tower1.acb -> la321_dungeon_machine1.acb.",
            "map": "Shared 297751 room 15 (32x24) holding stitched cliff battle and cliff collapse (640x1136 each).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Heltich", 100004000, source),
            _actor_meta("Dr. Lazarov", 100002200, source),
            _actor_meta("Ulrica", 100003900, source),
            _actor_meta("Undead", 200101000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [battle_tex, collapse_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 15-page The Limit of Power scene (7750801). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "15 verified English pages transcribed verbatim from mXsLc51zqWc:1865.25-1986.38.",
            "actors": "Heltich (100004000, 58x116), Dr. Lazarov (100002200), Ulrica (100003900), Undead (200101000/200101100/200101400).",
            "audio": "la304_dungeon_tower1.acb and la321_dungeon_machine1.acb (400304, 400321).",
        },
    }
    return _commit(r, mission, fields)


def native_reinforcements(value):
    """Killian rescues Heltich and Ulrica with Lid's makeshift device, flashing back to Lid handing it over (7750806, 297751 room 16)."""
    import recreate_story_scenes as r

    mission = "7750806"
    source = "mXsLc51zqWc:1992.5-2114.0"
    lines = [
        (1996.250, "Heltich", "I'm not going to last much longer..."),
        (2002.000, "Killian", "Hey! Don't give up just yet! Reinforcements have arrived!"),
        (2010.625, "Killian", "Now, let's see how well this thing works!"),
        (2021.375, "Killian", "One-time use, huh? Oh well, it's good enough."),
        (2034.750, "Lid", "They looked like designs for a device that would store the excess magical energy people give off."),
        (2037.375, "Killian", "Did he finish making it!?"),
        (2042.750, "Lid", "No... He recently threw the plans away. He's been acting strange ever since."),
        (2049.500, "Killian", "I see... Well, for now, I have to find the device. The city is in trouble, Lid. Stay here, understand?"),
        (2053.500, "Lid", "Killian, wait! Here."),
        (2064.750, "Lid", "Like I said, I snuck a few peeks at the other device. I decided to try my own hand at making the one Evan was designing."),
        (2071.375, "Lid", "Mind you, it's nowhere near perfect. This is as far as I could get from memory."),
        (2075.500, "Lid", "I thought that maybe you could get it to work."),
        (2081.375, "Killian", "You made this from memory? And, with tech we don't understand? You're already more skilled than your brother..."),
        (2086.125, "Killian", "With a few tweaks, this may just work. Lend me a hand, will you?"),
        (2098.250, "Killian", "We'll just have to dirty our hands for the rest. Sorry, I couldn't find the device. Hold on until the real reinforcements get here..."),
        (2108.875, "Heltich", "They won't grow in number anymore. The device seems to be broken. I was just having trouble with the remaining undead..."),
        (2112.250, "Killian", "That's good news. Let's finish this then."),
    ]
    ids = {
        "Heltich": 100004000,
        "Ulrica": 100003900,
        "Killian": 100012200,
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

    cliff_tex = _tex(r, "data/events/art/7750806-cliff-standoff.png", "scene_7750806_cliff.png", source)
    walkway_tex = _tex(r, "data/events/art/7750707-factory-walkway.png", "scene_7750806_walkway.png", source)
    objects = [
        _obj("cliff standoff", cliff_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("factory walkway flashback", walkway_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    lid_asset, lid_actor = _lid_actor(r, value, 200009, [1305, 480], False)
    actors = [
        _npc(200001, 100004000, [420, 505], True),       # Heltich protecting Ulrica
        _npc(200002, 100003900, [450, 505], True),       # Ulrica beside Heltich
        _npc(200003, 100012200, [295, 160], False),      # Killian arriving from north
        _npc(200004, 200101000, [395, 315], True),       # Undead north
        _npc(200005, 200101100, [195, 515], True),       # Undead west
        _npc(200006, 200101400, [620, 515], True),       # Undead east
        _npc(200007, 200101500, [245, 650], True),       # Undead south-west
        _npc(200008, 200101000, [560, 650], True),       # Undead south-east
        lid_actor,                                       # Lid in walkway flashback
        _npc(200010, 100012200, [1425, 480], False),     # Killian in walkway flashback
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la107_event_emergency.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 3, wait=False)
    script.face(200006, 2, wait=False)
    script.face(200007, 1, wait=False)
    script.face(200008, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Killian rushes in between Heltich and the undead, activates Lid's device
    script.window(False, force=True)
    script.visible(200003, True)
    script.move(200003, 330, 470, 4)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(2)
    script.window(False, force=True)
    script.pause(18)
    script.window(True, force=True)
    script.say(3)

    # Flashback to Dilmagia factory walkway with Lid & Killian
    script.window(False, force=True)
    _fade_out(script)
    script.music("la321_dungeon_machine1.acb")
    script.visible(200009, True)
    script.visible(200010, True)
    script.face(200009, 3, wait=False)
    script.face(200010, 2)
    script.camera(1364, 626, 0)
    _fade_in(script)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)

    # Killian starts to turn away; Lid stops him and hands over her prototype
    script.face(200010, 3)
    script.say(8)
    script.face(200010, 2)
    script.window(False, force=True)
    script.move(200009, 1345, 480, 2)
    script.face(200009, 3)
    script.window(True, force=True)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)

    # Return to the cliff standoff for the final push
    script.window(False, force=True)
    _fade_out(script)
    script.music("la315_dungeon_mountains1.acb")
    script.visible(200009, False)
    script.visible(200010, False)
    script.camera(378, 626, 0)
    script.face(200003, 3, wait=False)
    script.face(200001, 2)
    _fade_in(script)
    script.window(True, force=True)
    script.say(14)
    script.say(15)
    script.say(16)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297751",
        "room_id": 16,
        "start_position": [16, 6, 10],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from mXsLc51zqWc:1992.5-2114.0.",
            "audio": "Original resource_plan BGM: la107_event_emergency.acb -> la321_dungeon_machine1.acb -> la315_dungeon_mountains1.acb.",
            "map": "Shared 297751 room 16 (32x24) holding stitched cliff standoff and factory walkway flashback (640x1136 each).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Heltich", 100004000, source),
            _actor_meta("Ulrica", 100003900, source),
            _actor_meta("Killian", 100012200, source),
            _actor_meta("Lid", None, source),
            _actor_meta("Undead", 200101000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [cliff_tex, walkway_tex],
        "animation_assets": {"lid_walk": lid_asset},
        "native": native,
        "status": "Individually authored 17-page Reinforcements scene (7750806). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "17 verified English pages transcribed verbatim from mXsLc51zqWc:1992.5-2114.0.",
            "actors": "Heltich (100004000, 58x116), Ulrica (100003900), Killian (100012200), Lid (8280101 lid_walk), Undead.",
            "audio": "la107_event_emergency.acb, la321_dungeon_machine1.acb, la315_dungeon_mountains1.acb.",
        },
    }
    return _commit(r, mission, fields)


def native_a_path_to_be_taken(value):
    """2-part epilogue: Part 1 (222101 room 30) Inn & Dilmagia street; Part 2 (502101 room 11) Lid in the ruins (7750808)."""
    import recreate_story_scenes as r

    mission = "7750808"
    source = "mXsLc51zqWc:2131.38-2405.12"
    lines = [
        # Part 1A: Inn bedroom (0..8)
        (2139.625, "Ulrica", "Heltich, why didn't you run when you had the chance?"),
        (2145.000, "Heltich", "I'm...not sure. I probably should have, huh?"),
        (2148.000, "Ulrica", "Yes, you should've."),
        (2152.250, "Ulrica", "Don't get me wrong, though. I'm glad you didn't."),
        (2159.875, "Ulrica", "Heltich, now that you've stopped your research...am I...still welcome to stay with you?"),
        (2165.000, "Heltich", "It is true that there is nothing for you to gain here."),
        (2170.000, "Ulrica", "That doesn't bother me. But won't it be a bother if I stay?"),
        (2174.000, "Heltich", "No, it wouldn't. Does that answer satisfy you?"),
        (2185.250, "Heltich", "Looks like she fell asleep."),
        # Part 1B: Dilmagia street outside inn (9..19)
        (2235.250, "Killian", "You can leave once things have settled down a bit. It looks like she could use a good rest anyway."),
        (2241.500, "Killian", "Looks like I was the one who was powerless this time."),
        (2250.125, "Killian", "If this whole thing has taught me anything, it's a renewed understanding of how dangerous uncontrollable power can be."),
        (2254.750, "Killian", "But at the same time, I can't ignore your claims either."),
        (2260.750, "Heltich", "I think I'm going to abandon my research."),
        (2267.750, "Heltich", "We must first have a better understanding of what power is. I myself will be my next target of study."),
        (2278.625, "Heltich", "Before looking into Ulrica's strength and ancient techniques, I believe we must re-evaluate magic itself."),
        (2290.250, "Killian", "Sometimes you've got to go back to square one. It's the same with weapons development. ...But I suppose you don't need to hear that."),
        (2297.750, "Heltich", "Let Evan and Lid know that I'm sorry for putting them in danger. And, that I appreciate their help."),
        (2319.000, "Killian", "Evan, huh? I feel like every time I talk to him, something goes wrong."),
        (2326.625, "Killian", "Well, I guess I'll just have to cross that bridge when it comes."),
        # Part 2: Ruins in the present (20..24)
        (2362.250, "Lid", "I wonder how Killian's doing. He looked out for me in my brother's stead, didn't he?"),
        (2368.375, "Lid", "He really did a lot for me. I wonder if he meets up with my brother sometimes."),
        (2382.500, "Lid", "If that device was in factory fresh condition, how amazing would that be?"),
        (2390.250, "Lid", "*Sigh* Looking at it...just makes me upset. At this point, am I any match for him at all?"),
        (2396.250, "Lid", "When I get back home, I have to tell my brother all about Paladia's technology."),
    ]
    ids = {
        "Ulrica": 100003900,
        "Heltich": 100004000,
        "Killian": 100012200,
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

    inn_tex = _tex(r, "data/events/art/7750808-inn-room.png", "scene_7750808_inn.png", source)
    street_tex = _tex(r, "data/events/art/7750808-dilmagia-street.png", "scene_7750808_street.png", source)
    ruins_tex = _tex(r, "data/events/art/7750101-ruins.png", "scene_7750808_ruins.png", source)

    part1_objects = [
        _obj("inn bedroom", inn_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("dilmagia street", street_tex, [0, 0, 640, 1136], [1044, 58]),
    ]
    part1_actors = [
        _npc(200001, 100004000, [395, 455], True),      # Heltich beside Ulrica's bed
        _npc(200002, 100004000, [1365, 345], False),    # Heltich stepping out of inn
        _npc(200003, 100012200, [1455, 520], False),    # Killian waiting on Dilmagia street
    ]

    part1 = r.SceneScript(cinema_continuous=True)
    part1.initialize([378, 626])
    part1.music("la106_event_bonds.acb")
    part1.face(200001, 2)
    part1.pause(12)
    part1.window(True, force=True)
    part1.say(0)
    part1.say(1)
    part1.say(2)
    part1.say(3)
    part1.say(4)
    part1.say(5)
    part1.say(6)
    part1.say(7)
    part1.pause(15)
    part1.say(8)

    # Heltich quietly leaves the inn room through the north doorway
    part1.window(False, force=True)
    part1.move(200001, 395, 165, 2)
    part1.visible(200001, False)
    _fade_out(part1)

    # Outside on the Dilmagia street: Heltich meets Killian
    part1.music("la201_town_village.acb")
    part1.visible(200002, True)
    part1.visible(200003, True)
    part1.face(200002, 0, wait=False)
    part1.face(200003, 2)
    part1.camera(1364, 626, 0)
    _fade_in(part1)
    part1.move(200002, 1345, 520, 2)
    part1.face(200002, 3)
    part1.window(True, force=True)
    part1.say(9)
    part1.say(10)
    part1.say(11)
    part1.say(12)
    part1.face(200002, 0)
    part1.say(13)
    part1.say(14)
    part1.face(200002, 3)
    part1.say(15)
    part1.say(16)
    part1.say(17)

    # Heltich departs west; Killian reflects on Evan then walks off
    part1.window(False, force=True)
    part1.move(200002, 1080, 520, 2)
    part1.visible(200002, False)
    part1.pause(12)
    part1.window(True, force=True)
    part1.say(18)
    part1.face(200003, 0)
    part1.say(19)
    part1.window(False, force=True)
    part1.move(200003, 1455, 860, 2)
    part1.visible(200003, False)
    part1.add(87)
    _fade_out(part1)
    part1.add(119, struct.pack(">4i", 1, 11, 6, 10))

    # Part 2: Present-day ruins (502101 room 11, 397750804 v9)
    lid_asset, lid_actor = _lid_actor(r, value, 200001, [405, 480], True)
    part2_objects = [_obj("ruins", ruins_tex, [0, 0, 640, 1136], [58, 58])]
    part2_actors = [lid_actor]

    part2 = r.SceneScript(cinema_continuous=True)
    part2.initialize([378, 626])
    part2.music("la318_dungeon_barren1.acb")
    part2.face(200001, 0)
    _fade_in(part2)
    part2.pause(12)
    part2.window(True, force=True)
    part2.say(20)
    part2.say(21)
    part2.face(200001, 2)
    part2.say(22)
    part2.face(200001, 0)
    part2.say(23)
    part2.say(24)

    # Lid walks off north-east to catch up with Jake
    part2.window(False, force=True)
    part2.move(200001, 525, 410, 3)
    part2.move(200001, 525, 160, 3)
    part2.visible(200001, False)
    part2.pause(15)

    part2_native = {
        "format_version": 1033,
        "script_binding": ["397750804", "775080104", 9],
        "map_resource_id": "502101",
        "room_id": 11,
        "start_position": [11, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": part2_objects,
        "existing_map_extension": _ext(r, "502101", MAP_502101_CPK, 1048, 25),
        "actors": part2_actors,
        **part2.finish(),
        "provenance": {
            "source": "mXsLc51zqWc:2356.38-2405.12",
            "audio": "Original resource_plan BGM: la318_dungeon_barren1.acb (400318).",
            "map": "502101 room 11 via existing_map_extension reusing verified 7750101 ruins backdrop.",
        },
    }

    native = {
        "format_version": 1033,
        "map_resource_id": "222101",
        "room_id": 30,
        "start_position": [30, 6, 10],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": part1_objects,
        "existing_map_extension": _ext(r, "222101", MAP_222101_CPK, 1046, 61),
        "actors": part1_actors,
        "commands": part1.commands,
        "label_command_indices": [],
        "handoff_command_index": len(part1.commands) - 1,
        "additional_event_parts": [part2_native],
        "provenance": {
            "source": source,
            "dialogue": "All 25 verbatim English pages visually transcribed from mXsLc51zqWc:2131.38-2405.12.",
            "audio": "Original resource_plan BGM: la106_event_bonds.acb -> la201_town_village.acb -> la318_dungeon_barren1.acb.",
            "map": "Part 1 uses 222101 room 30 (inn + Dilmagia street); Part 2 uses 502101 room 11 (ruins).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [inn_tex, street_tex, ruins_tex],
        "animation_assets": {"lid_walk": lid_asset},
        "native": native,
        "status": "Individually authored 2-part 25-page A Path to Be Taken scene (7750808). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "25 verified English pages transcribed verbatim from mXsLc51zqWc:2131.38-2405.12.",
            "actors": "Ulrica (100003900), Heltich (100004000, 58x116), Killian (100012200), Lid (8280101 lid_walk).",
            "audio": "la106_event_bonds.acb, la201_town_village.acb, la318_dungeon_barren1.acb (400106, 400201, 400318).",
        },
    }
    return _commit(r, mission, fields)
