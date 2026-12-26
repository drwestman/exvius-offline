"""Season 2 Story Event: Blacksmith of the Flame Part 2 (8230507-8230806).

Individually authored native story scenes for map 298231 (rooms 11-18).
Rooms 0-3 in map 298231 are occupied by 8230101, 8230106, 8230108, and 8230201
in recreate_story_batch_c.py. Rooms 4-10 are occupied by 8230207-8230501 in
recreate_story_batch_823.py.
"""
import hashlib
import json

SCENE_FILES = {
    "8230507": ("398230502", "823050102", 8),
    "8230601": ("398230601", "823060101", 7),
    "8230607": ("398230602", "823060102", 7),
    "8230701": ("398230701", "823070101", 7),
    "8230703": ("398230702", "823070102", 8),
    "8230707": ("398230703", "823070103", 7),
    "8230801": ("398230801", "823080101", 8),
    "8230806": ("398230802", "823080102", 7),
}

IGNACIO_FIELDS = {"event_fields": [116, 116, 23, 52, 58, 58, 186]}


def scene_profile(mission):
    profiles = {
        "8230507": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230601": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230607": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230701": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230703": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230707": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230801": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
        "8230806": {"canvas_cells": [16, 28], "complete_background": True, "terrain_sources": []},
    }
    return profiles.get(mission)


def _original_actor(name, npc):
    return {
        "name": name,
        "npc_id": str(npc),
        "npc_asset": f"npc{npc}.png",
        "provenance": [
            f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={npc}",
            f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{npc}",
        ],
    }


def _npc(ident, master, xy, visible=False, **extra):
    out = {
        "event_id": ident,
        "npc_id": master,
        "xy": xy,
        "layer": 3,
        "initial_visible": visible,
    }
    if int(master) == 100010000:
        out.update(IGNACIO_FIELDS)
    out.update(extra)
    return out


PROVENANCE_REPORTS = {
    "data/events/art/8230507-colosseum-arena.png": "build/release/beta/r56/scene-8230507-colosseum-generated-art.json",
    "data/events/art/8230806-moonlit-cliff.png": "build/release/beta/r56/scene-8230806-moonlit-cliff-generated-art.json",
}


def _texture_entry(root, rel_path, name, source, date="2026-12-21"):
    sha = hashlib.sha256((root / rel_path).read_bytes()).hexdigest()
    report = PROVENANCE_REPORTS.get(rel_path)
    prov = {
        "source": "codex_cli_image_gen" if report else "approved_offline_adaptation",
        "approval_date": date,
        "recording": source,
    }
    if report:
        prov["provenance_report"] = report
    return sha, {
        "path": rel_path,
        "sha256": sha,
        "name": name,
        "provenance": prov,
    }


def _commit_scene(r, mission, fields):
    from plan_story_scenes import source_lock

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)


def native_blacksmiths_and_warriors(value):
    """Colosseum competition rules & crowd arrival (8230507, room 11)."""
    import recreate_story_scenes as r

    mission = "8230507"
    source = "hoGuJY9k3Xg:1629.75-1713.5"
    lines = [
        (1639.875, "Gawking Woman", "Hey, what's going on here?"),
        (1646.875, "Gawking Man", "I'm not really sure, but I heard it's a competition to see whether a robot or some katana is stronger."),
        (1652.125, "Gawking Woman", "Wow, looks interesting. Let's see who wins!"),
        (1660.625, "Suzume", "So, how exactly are we gonna decide this?"),
        (1667.0, "Wayhem", "I've prepared some monsters. We'll see who can consecutively take down the most within the time limit."),
        (1672.5, "Wayhem", "There's a great deal of variation in the monsters here, so it won't be easy."),
        (1679.625, "Wayhem", "Attack and defense will be important, of course, but damage output, stamina, and the application of knowledge..."),
        (1685.625, "Wayhem", "Together, they form the culmination of fighting prowess by which we will decide the victor."),
        (1693.25, "Ignacio", "I haven't got a clue what you're talking about."),
        (1700.5, "Suzume", "The long and short of it is kill some monsters, yeah? Enough talk, let's get this thing started."),
        (1705.875, "Wayhem", "And this is why it's so hard to promote synergy with these low-IQ types..."),
        (1710.125, "Wayhem", "Fine, then. Let's begin."),
    ]
    ids = {
        "Gawking Woman": 200101100,
        "Gawking Man": 200101000,
        "Suzume": 100017500,
        "Wayhem": 100017300,
        "Ignacio": 100010000,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100010000, [325, 1130], True),   # Ignacio on arena floor (South-West)
        _npc(200002, 100017500, [440, 1145], True),   # Suzume on arena floor (South-East)
        _npc(200003, 100017300, [394, 960], True),    # Wayhem facing South
        _npc(200004, 100017400, [455, 995], True),    # PNK-2 beside Wayhem
        _npc(200005, 200100400, [215, 670], True),    # Aldore Soldier 1 watching from chasm
        _npc(200006, 200100400, [330, 670], True),    # Aldore Soldier 2 watching from chasm
        _npc(200007, 200101100, [450, 390], True),    # Gawking Woman on stands
        _npc(200008, 200101000, [510, 390], True),    # Gawking Man on stands
        _npc(200009, 200101010, [160, 360], True),    # Spectator 1
        _npc(200010, 200101110, [215, 360], True),    # Spectator 2
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Dirs: 0=S, 1=N, 2=W, 3=E
    script.initialize([394, 960])
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.face(200007, 3, wait=False)
    script.face(200008, 2, wait=False)
    script.face(200009, 0, wait=False)
    script.face(200010, 0, wait=False)
    script.music("la317_dungeon_ruins1.acb")
    script.pause(20)
    # Pan North to spectator stands
    script.camera(394, 420, 3)
    script.say(0)
    script.say(1)
    script.face(200007, 0, wait=False)
    script.face(200008, 0, wait=False)
    script.say(2)
    script.window(False, force=True)
    # Pan South back to arena floor
    script.camera(394, 960, 3)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.face(200002, 2)
    script.say(9)
    script.say(10)
    script.say(11)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 11,
        "start_position": [11, 6, 16],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 960],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 exact English pages visually transcribed from hoGuJY9k3Xg:1629.75-1713.5.",
            "audio": "Verified PCM (0.8384): la317_dungeon_ruins1.acb.",
            "map": "Shared 298231 room 11 (16x28) using 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 12-page Of Blacksmiths and Warriors scene (8230507). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "12 verified English pages transcribed verbatim from hoGuJY9k3Xg:1629.75-1713.5.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 11.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_fight(value):
    """Wayhem deploys PNK-2 to begin the monster-slaying contest (8230601, room 12)."""
    import recreate_story_scenes as r

    mission = "8230601"
    source = "hoGuJY9k3Xg:1716.875-1729.5"
    lines = [
        (1723.25, "Wayhem", "PNK-2, I expect you to complete your tasks in a timely manner."),
        (1727.0, "PNK-2", "Request acknowledged!"),
    ]
    ids = {
        "Wayhem": 100017300,
        "PNK-2": 100017400,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100017300, [215, 960], True),    # Wayhem (West side)
        _npc(200002, 100017400, [265, 1015], True),   # PNK-2 beside Wayhem
        _npc(200003, 100010000, [560, 885], True),    # Ignacio (East side)
        _npc(200004, 100017500, [565, 1015], True),   # Suzume (East side)
        _npc(200005, 200100400, [215, 670], True),    # Aldore Soldier 1
        _npc(200006, 200100400, [330, 670], True),    # Aldore Soldier 2
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 960])
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.music("la317_dungeon_ruins1.acb")
    script.pause(15)
    script.say(0)
    script.face(200002, 1)
    script.pause(8)
    script.face(200002, 0)
    script.say(1)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 12,
        "start_position": [12, 6, 16],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 960],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 2 exact English pages visually transcribed from hoGuJY9k3Xg:1716.875-1729.5.",
            "audio": "Verified PCM (0.8095): la317_dungeon_ruins1.acb.",
            "map": "Shared 298231 room 12 (16x28) reusing 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 2-page Fight! scene (8230601). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "2 verified English pages transcribed verbatim from hoGuJY9k3Xg:1716.875-1729.5.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 12.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_true_power(value):
    """Crowd cheers Suzume; PNK-2 asks Wayhem why he isn't popular (8230607, room 13)."""
    import recreate_story_scenes as r

    mission = "8230607"
    source = "hoGuJY9k3Xg:1840.5-1923.875"
    lines = [
        (1845.375, "PNK-2", "Task complete!"),
        (1854.75, "Gawking Man", "Amazing! That swordswoman, she's taking 'em down one after the other!"),
        (1858.0, "Gawking Woman", "Wow! She's amazing!"),
        (1863.75, "Ignacio", "You're doing great, Suzume!"),
        (1869.5, "Suzume", "The greatest swordswoman, Suzume, and the greatest blacksmith, Ignacio."),
        (1874.875, "Suzume", "As if some machine could best us. This is true power!"),
        (1884.375, "PNK-2", "Wow! She's so popular! Even though we're doing the same thing!"),
        (1889.5, "PNK-2", "Master, are you not popular?"),
        (1897.25, "Wayhem", "Don't concern yourself. Popularity doesn't have anything to do with specs."),
        (1901.5, "Wayhem", "Fools often latch onto things that have nothing to do with real ability."),
        (1906.0, "Wayhem", "I honestly don't understand them one bit."),
        (1912.125, "PNK-2", "So master doesn't understand human reasoning well, either..."),
        (1916.125, "PNK-2", "You're just like me! Cheer up!"),
        (1919.875, "Wayhem", "Huh!? I don't need cheering up!"),
    ]
    ids = {
        "PNK-2": 100017400,
        "Gawking Man": 200101000,
        "Gawking Woman": 200101100,
        "Ignacio": 100010000,
        "Suzume": 100017500,
        "Wayhem": 100017300,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100017300, [215, 920], True),    # Wayhem (West side)
        _npc(200002, 100017400, [265, 1015], True),   # PNK-2 (West side)
        _npc(200003, 100010000, [560, 920], True),    # Ignacio (East side)
        _npc(200004, 100017500, [515, 1070], True),   # Suzume (East side)
        _npc(200005, 200101000, [510, 390], True),    # Gawking Man on stands
        _npc(200006, 200101100, [450, 390], True),    # Gawking Woman on stands
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 960])
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 2, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.music("la328_la2_a009_battle_la01_007.acb")
    script.say(0)
    script.say(1)
    script.face(200001, 3, wait=False)
    script.face(200002, 3, wait=False)
    script.say(2)
    script.say(3)
    script.say(4)
    script.face(200004, 0)
    script.say(5)
    script.face(200001, 3, wait=False)
    script.face(200002, 1, wait=False)
    script.say(6)
    script.face(200002, 0)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200001, 0)
    script.say(10)
    script.say(11)
    script.say(12)
    script.face(200001, 1)
    script.say(13)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 13,
        "start_position": [13, 6, 16],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 960],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 14 exact English pages visually transcribed from hoGuJY9k3Xg:1840.5-1923.875.",
            "audio": "Verified PCM (0.8579): la328_la2_a009_battle_la01_007.acb.",
            "map": "Shared 298231 room 13 (16x28) reusing 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 14-page True Power scene (8230607). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "14 verified English pages transcribed verbatim from hoGuJY9k3Xg:1840.5-1923.875.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 13.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_confrontation(value):
    """Suzume challenges PNK-2 to a one-on-one duel (8230701, room 14)."""
    import recreate_story_scenes as r

    mission = "8230701"
    source = "hoGuJY9k3Xg:1926.25-1985.25"
    lines = [
        (1934.125, "Suzume", "So? What're you gonna do, kid? We're not gonna settle anything like this."),
        (1938.875, "Suzume", "How about you let me and that piece of junk have a go at each other, one-on-one?"),
        (1945.25, "PNK-2", "Piece of junk? Name-calling isn't nice!"),
        (1950.375, "Suzume", "Name-calling? You both have me beat in that department."),
        (1955.875, "PNK-2", "PNK-2 doesn't name-call. PNK-2 is a robot!"),
        (1962.5, "Suzume", "No self-awareness, huh... That's gotta be the developer's fault."),
        (1970.375, "Wayhem", "One-on-one... It's a predictable idea, but I consent to your offer."),
        (1975.5, "Wayhem", "PNK-2! Activate maximum power...and eliminate the target!"),
        (1980.875, "PNK-2", "Request acknowledged!"),
    ]
    ids = {
        "Suzume": 100017500,
        "PNK-2": 100017400,
        "Wayhem": 100017300,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100017300, [394, 920], True),    # Wayhem facing South
        _npc(200002, 100017400, [450, 995], True),    # PNK-2 beside Wayhem
        _npc(200003, 100010000, [330, 1130], True),   # Ignacio facing North
        _npc(200004, 100017500, [450, 1145], True),   # Suzume facing North
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 1010])
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.music("la317_dungeon_ruins1.acb")
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 14,
        "start_position": [14, 6, 17],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 1010],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 9 exact English pages visually transcribed from hoGuJY9k3Xg:1926.25-1985.25.",
            "audio": "Verified PCM (0.8495): la317_dungeon_ruins1.acb.",
            "map": "Shared 298231 room 14 (16x28) reusing 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 9-page Confrontation scene (8230701). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "9 verified English pages transcribed verbatim from hoGuJY9k3Xg:1926.25-1985.25.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 14.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_unexpected(value):
    """Wayhem deploys mass-produced robots; they go berserk and Ignacio joins the fray (8230703, room 15)."""
    import recreate_story_scenes as r

    mission = "8230703"
    source = "hoGuJY9k3Xg:1986.125-2177.375"
    lines = [
        (1991.5, "PNK-2", "*Beep-bloop*"),
        (1996.875, "Ignacio", "How's that! We've won!"),
        (2002.5, "Ignacio", "Now do you understand? Blacksmithing is far from irrelevant!"),
        (2004.25, "Wayhem", "Give me a break."),
        (2011.125, "Wayhem", "It's regrettable that you think because of this one competition that my machine is inferior to your old-world weapons technology."),
        (2018.25, "Wayhem", "My driving concept is weapons of high quality at a low cost, which are mass producible!"),
        (2023.375, "Wayhem", "Its meritorious assets are entirely lost in a one-on-one battle!"),
        (2027.0, "Ignacio", "Just this once, can you speak normally? What exactly are you trying to say?"),
        (2034.875, "Wayhem", "Next, we will engage in a multi-... The next battle will be a battle of numbers!"),
        (2040.875, "Aldore Soldier 2", "I-is that gonna be okay? Didn't he say that simultaneous deployment was still in the experimental phase?"),
        (2046.375, "Aldore Soldier 1", "I'm not too sure, but if he's saying he's gonna do it, then it'll be fine."),
        (2057.125, "Wayhem", "It's just a question of practicality. True, I haven't tested simultaneous activation at this level, but..."),
        (2062.875, "Wayhem", "Genius developers don't shy away from drastic measures."),
        (2066.75, "Wayhem", "Activate!"),
        (2074.25, "Robots", "Standby."),
        (2078.625, "Wayhem", "Well, well. A success."),
        (2084.75, "Wayhem", "Amazing, isn't it? In seconds, one can have this many troops on standby."),
        (2091.625, "Wayhem", "Warriors? Physical weapons? In the end, these are all far from being cost-effective."),
        (2100.0, "Wayhem", "But my machines! They are perfectly identical in quality, and can be controlled simultaneously, even in these numbers..."),
        (2102.25, "Robots", "Error."),
        (2106.0, "Wayhem", "Huh?"),
        (2110.625, "Robots", "Bzzt. Bzzzzzzzzzzzz....!"),
        (2115.625, "Aldore Soldier 1", "Wh-what's going on?"),
        (2121.5, "Aldore Soldier 2", "I told you this was gonna happen! The robots are running wild!"),
        (2123.125, "Gawking Woman", "Eeeek!"),
        (2128.5, "Gawking Man", "R-run away!!!"),
        (2134.5, "Wayhem", "W-wait! I-I can't control them at all...!"),
        (2150.5, "Ignacio", "Hey, robots! I'll take you all on at once! Come at me!!"),
        (2157.375, "Wayhem", "Hold up, old-timer! You can't join in! The competition's not over yet...!"),
        (2166.25, "Ignacio", "Fool! This isn't the time to be worried about some damn competition! I'm holding you responsible if there are any casualties!"),
        (2171.75, "Ignacio", "Suzume! We're trashing every last one of these clunkers!"),
        (2174.375, "Suzume", "Gotcha!"),
    ]
    ids = {
        "PNK-2": 100017400,
        "Ignacio": 100010000,
        "Wayhem": 100017300,
        "Aldore Soldier 2": 200100400,
        "Aldore Soldier 1": 200100400,
        "Robots": 100017400,
        "Gawking Woman": 200101100,
        "Gawking Man": 200101000,
        "Suzume": 100017500,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100017300, [394, 920], True),    # Wayhem
        _npc(200002, 100017400, [394, 1040], True),   # PNK-2 (knocked back)
        _npc(200003, 100017500, [394, 1095], True),   # Suzume
        _npc(200004, 100010000, [330, 1200], True),   # Ignacio
        _npc(200005, 200100400, [215, 670], True),    # Aldore Soldier 1
        _npc(200006, 200100400, [330, 670], True),    # Aldore Soldier 2
        _npc(200007, 100017400, [180, 910], False),   # Mass-produced Robot 1
        _npc(200008, 100017400, [260, 880], False),   # Mass-produced Robot 2
        _npc(200009, 100017400, [260, 960], False),   # Mass-produced Robot 3
        _npc(200010, 100017400, [525, 880], False),   # Mass-produced Robot 4
        _npc(200011, 100017400, [525, 960], False),   # Mass-produced Robot 5
        _npc(200012, 100017400, [605, 910], False),   # Mass-produced Robot 6
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 1010])
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.music("la317_dungeon_ruins1.acb")
    script.say(0)
    script.move(200004, 330, 1130, 2)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    # Pan slightly North to show Aldore Soldiers reacting
    script.camera(394, 860, 2)
    script.say(9)
    script.face(200005, 3, wait=False)
    script.face(200006, 2, wait=False)
    script.say(10)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.camera(394, 1010, 2)
    script.face(200001, 2)
    script.say(11)
    script.face(200001, 0)
    script.say(12)
    script.say(13)
    # Mass-produced robots deploy around Wayhem
    for ident in (200007, 200008, 200009, 200010, 200011, 200012):
        script.face(ident, 0, wait=False)
        script.visible(ident, True)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)
    # Robots malfunction & go berserk
    script.add(87)
    script.say(19)
    script.camera(394, 880, 2)
    script.say(20)
    script.music("la107_event_emergency.acb")
    script.say(21)
    # Robots scatter/charge off into the arena
    for ident in (200007, 200008, 200009, 200010, 200011, 200012):
        script.visible(ident, False)
    script.face(200001, 1)
    script.say(22)
    script.say(23)
    script.say(24)
    script.say(25)
    script.say(26)
    # Ignacio steps up to face the rampaging robots
    script.camera(394, 1010, 2)
    script.move(200004, 260, 960, 3)
    script.face(200004, 0, wait=False)
    script.face(200001, 2, wait=False)
    script.say(27)
    script.face(200004, 3)
    script.say(28)
    script.say(29)
    script.face(200004, 0)
    script.say(30)
    script.say(31)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 15,
        "start_position": [15, 6, 17],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 1010],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 32 exact English pages visually transcribed from hoGuJY9k3Xg:1986.125-2177.375.",
            "audio": "Verified PCM (>0.77): la317_dungeon_ruins1.acb -> la107_event_emergency.acb.",
            "map": "Shared 298231 room 15 (16x28) reusing 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 32-page Unexpected scene (8230703). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "32 verified English pages transcribed verbatim from hoGuJY9k3Xg:1986.125-2177.375.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 15.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_purple_light(value):
    """Ignacio and Suzume smash the berserk robots while spectators cheer from the stands (8230707, room 16)."""
    import recreate_story_scenes as r

    mission = "8230707"
    source = "hoGuJY9k3Xg:2197.5-2233.75"
    lines = [
        (2209.875, "Gawking Man", "Th-those two are amazing! They're totally trashing those robots!"),
        (2217.75, "Gawking Woman", "Isn't that Ignacio guy supposed to be a blacksmith!? He's so strong!"),
        (2221.125, "Gawking Man", "Nice! Get 'em, Suzume!"),
        (2227.0, "Gawking Woman", "Ignacio! You've got this!"),
    ]
    ids = {
        "Gawking Man": 200101000,
        "Gawking Woman": 200101100,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100010000, [394, 1000], True),   # Ignacio smashing robots on arena floor
        _npc(200002, 100017500, [465, 920], True),    # Suzume dashing past
        _npc(200003, 100017400, [330, 1110], True),   # Berserk robot 1
        _npc(200004, 100017400, [450, 1110], True),   # Berserk robot 2
        _npc(200005, 200101100, [360, 390], True),    # Gawking Woman on stands
        _npc(200006, 200101000, [425, 420], True),    # Gawking Man on stands
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 1010])
    script.face(200001, 0, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.music("la328_la2_a009_battle_la01_007.acb")
    script.pause(20)
    script.visible(200003, False)
    script.visible(200004, False)
    script.move(200002, 540, 880, 3)
    # Pan North to spectator stands
    script.camera(394, 410, 3)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.window(False, force=True)
    script.move(200006, 425, 220, 3, wait=False)
    script.move(200005, 360, 220, 3)
    script.visible(200005, False)
    script.visible(200006, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 16,
        "start_position": [16, 6, 17],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 1010],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 4 exact English pages visually transcribed from hoGuJY9k3Xg:2197.5-2233.75.",
            "audio": "Verified PCM (0.8425): la328_la2_a009_battle_la01_007.acb.",
            "map": "Shared 298231 room 16 (16x28) reusing 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 4-page Purple Light scene (8230707). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "4 verified English pages transcribed verbatim from hoGuJY9k3Xg:2197.5-2233.75.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 16.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_contest(value):
    """Katana breaks, Ignacio saves PNK-2, Wayhem concedes data, Suzume claims the katana (8230801, room 17)."""
    import recreate_story_scenes as r

    mission = "8230801"
    source = "hoGuJY9k3Xg:2234.5-2491.75"
    lines = [
        (2242.75, "Wayhem", "U-uwaaaaaaaugh!"),
        (2253.625, "Suzume", "Tch... This is bad. The katana broke..."),
        (2259.5, "Suzume", "Ignacio! That's the only one left! Wreck it!"),
        (2264.0, "Wayhem", "W-wait! That's... Please don't break PNK-2!"),
        (2273.125, "Wayhem", "The other machines are mass-producible... But this one's AI growth is irreplicable!"),
        (2279.125, "Ignacio", "Ah! I don't understand your gibberish, but it's your partner, right?"),
        (2284.125, "Ignacio", "I'll hold it down till you get it under control, so hurry up!"),
        (2291.0, "Wayhem", "O-okay...! It shouldn't be a problem since you thinned out their ranks...!"),
        (2299.375, "PNK-2", "Beep... Bloop..."),
        (2308.375, "PNK-2", "...Reboot complete."),
        (2312.875, "Wayhem", "PNK-2, can you hear me?"),
        (2325.5, "PNK-2", "Of course! All systems clear! Did something happen, master?"),
        (2330.5, "Wayhem", "Ahh... I'm so glad you're alright..."),
        (2333.75, "Aldore Soldier 1", "Wayhem."),
        (2345.375, "Aldore Soldier 1", "You've really done it now... There's no way we could use something this unstable in our forces."),
        (2354.125, "Aldore Soldier 2", "Man... How are we supposed to report this mess to the higher ups...?"),
        (2369.0, "Ignacio", "Hey, hey, don't get all depressed. Turns out this robot's pretty strong."),
        (2376.0, "Ignacio", "And you're a bit of a brat when you open your mouth, but I can't deny you've got chops!"),
        (2379.5, "Wayhem", "Old-timer..."),
        (2386.625, "Wayhem", "Well, you aren't wrong."),
        (2392.0, "Wayhem", "Insanely strong guys like you and your friend are rare cases, if anything."),
        (2397.75, "Wayhem", "If I just fix the simultaneous control bug, it's essentially my victory. Thanks for giving me all this great data."),
        (2402.0, "PNK-2", "High quality feedback!"),
        (2408.0, "Wayhem", "Well then, nice work today, old-timers!"),
        (2424.25, "Suzume", "...I think cutting him down to size one more time wouldn't hurt."),
        (2430.75, "Ignacio", "Ha ha ha! He'll be fine! Ya gotta appreciate his stubbornness!"),
        (2436.125, "Ignacio", "Anyways, you tested my katana out for me. You've done plenty!"),
        (2442.25, "Ignacio", "Thanks again, Suzume. I'm grateful for all your help!"),
        (2448.0, "Suzume", "I don't need any more thanks. You've already given me enough."),
        (2453.25, "Ignacio", "Huh?"),
        (2458.625, "Suzume", "This katana. I'll be taking it as a reward."),
        (2464.25, "Ignacio", "That's fine, but...didn't it break on you just a second ago?"),
        (2469.5, "Suzume", "I've taken a liking to this blade. Broken or not, it's a good katana."),
        (2475.625, "Suzume", "Using it was like wielding lightning in a blade's form."),
        (2481.125, "Suzume", "It's your job to best this one. Do it, and the legend of that sword'll practically write itself."),
        (2488.0, "Ignacio", "Wa ha ha! A legendary katana, huh? I guess I've got no choice but to make one!"),
    ]
    ids = {
        "Wayhem": 100017300,
        "Suzume": 100017500,
        "Ignacio": 100010000,
        "PNK-2": 100017400,
        "Aldore Soldier 1": 200100400,
        "Aldore Soldier 2": 200100400,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    arena_path = "data/events/art/8230507-colosseum-arena.png"
    a_sha, a_tex = _texture_entry(r.ROOT, arena_path, "scene_8230507_colosseum_arena.png", source)

    actors = [
        _npc(200001, 100017300, [394, 930], True),    # Wayhem
        _npc(200002, 100017400, [394, 1060], True),   # PNK-2
        _npc(200003, 100017500, [394, 980], False),   # Suzume stepping in front of Wayhem
        _npc(200004, 100010000, [394, 1180], False),  # Ignacio stepping up
        _npc(200005, 200100400, [560, 1010], False),  # Aldore Soldier 1 entering from East
        _npc(200006, 200100400, [595, 1055], False),  # Aldore Soldier 2 entering from East
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 1010])
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.music("la328_la2_a009_battle_la01_007.acb")
    script.say(0)
    script.face(200003, 0, wait=False)
    script.face(200004, 1, wait=False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.say(1)
    script.say(2)
    # Wayhem rushes between Ignacio and PNK-2
    script.move(200001, 340, 1080, 3)
    script.face(200001, 0)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.face(200001, 1)
    script.say(7)
    # Quiet during PNK-2 reboot
    script.add(87)
    script.move(200002, 410, 1020, 2)
    script.face(200002, 0)
    script.say(8)
    script.say(9)
    script.face(200001, 0)
    script.say(10)
    script.say(11)
    script.say(12)
    # Aldore Soldiers walk in from East to dismiss Wayhem
    script.face(200005, 2, wait=False)
    script.face(200006, 2, wait=False)
    script.visible(200005, True)
    script.visible(200006, True)
    script.face(200001, 3, wait=False)
    script.face(200003, 3, wait=False)
    script.face(200004, 3, wait=False)
    script.say(13)
    script.say(14)
    script.say(15)
    script.window(False, force=True)
    script.move(200005, 720, 1010, 3, wait=False)
    script.move(200006, 720, 1055, 3)
    script.visible(200005, False)
    script.visible(200006, False)
    script.face(200004, 1)
    # Upbeat music returns as Ignacio cheers Wayhem up
    script.music("la203_town_porttown.acb")
    script.window(True, force=True)
    script.say(16)
    script.say(17)
    script.face(200001, 0)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)
    script.say(22)
    script.say(23)
    script.window(False, force=True)
    script.move(200001, 120, 1080, 3, wait=False)
    script.move(200002, 120, 1020, 3)
    script.visible(200001, False)
    script.visible(200002, False)
    script.face(200003, 2, wait=False)
    script.face(200004, 2)
    script.window(True, force=True)
    script.say(24)
    script.say(25)
    script.say(26)
    script.face(200004, 1)
    script.say(27)
    script.face(200003, 0)
    script.say(28)
    script.say(29)
    script.say(30)
    script.say(31)
    script.move(200003, 470, 960, 2)
    script.face(200003, 2, wait=False)
    script.face(200004, 3)
    script.say(32)
    script.say(33)
    script.say(34)
    script.face(200004, 0)
    script.say(35)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 17,
        "start_position": [17, 6, 17],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 1010],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "visectrum colosseum arena",
                "texture": a_sha,
                "provenance": {"path": arena_path, "sha256": a_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 36 exact English pages visually transcribed from hoGuJY9k3Xg:2234.5-2491.75.",
            "audio": "Verified PCM (>0.75): la328_la2_a009_battle_la01_007.acb -> quiet reboot -> la203_town_porttown.acb.",
            "map": "Shared 298231 room 17 (16x28) reusing 8230507-colosseum-arena.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [a_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 36-page Contest scene (8230801). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "36 verified English pages transcribed verbatim from hoGuJY9k3Xg:2234.5-2491.75.",
                "background": "Visectrum Colosseum Arena (8230507-colosseum-arena.png) in 298231 room 17.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_greatest_joy(value):
    """Moonlit mountain cliff spar with Lasswell & Purple Lightning (8230806, room 18)."""
    import recreate_story_scenes as r

    mission = "8230806"
    source = "hoGuJY9k3Xg:2493.75-2746.75"
    lines = [
        (2519.625, "Ignacio", "Hey, Laswell. Still at it, I see."),
        (2524.625, "Lasswell", "Hello, Ignacio. Did you need something?"),
        (2532.125, "Ignacio", "I've got some pent-up energy. Can't get to sleep... Would ya mind humoring an old man for a bit?"),
        (2536.25, "Lasswell", "You want to spar with me, then?"),
        (2541.375, "Ignacio", "Yeah. You...and Purple Lightning."),
        (2547.0, "Ignacio", "Things have changed since Lapis, right? Now we can fight without holding back."),
        (2551.375, "Lasswell", "Why not? I accept."),
        (2557.125, "Lasswell", "It's a challenge from the one-and-only creator of Purple Lightning, after all."),
        (2562.875, "Ignacio", "I'm glad you get it. All right, let's hurry and get started!"),
        (2679.375, "Ignacio", "Heheh..."),
        (2682.1, "Lasswell", "What's so funny?"),
        (2687.375, "Ignacio", "I get to fight a warrior who uses a powerful blade of my own crafting!"),
        (2690.375, "Ignacio", "There can be no greater pleasure!"),
        (2696.625, "Lasswell", "Hmph... That's just like you to say."),
        (2702.75, "Ignacio", "If I hadn't forged Purple Lightning, or if I wasn't a warrior..."),
        (2708.5, "Ignacio", "Without both of those things, I wouldn't be here to savor this moment."),
        (2713.5, "Ignacio", "I'm glad I chose to pursue both paths to their utmost extremes!"),
        (2736.875, "Ignacio", "...Suzume. It's just like you said."),
    ]
    ids = {
        "Ignacio": 100010000,
        "Lasswell": 100000200,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    cliff_path = "data/events/art/8230806-moonlit-cliff.png"
    c_sha, c_tex = _texture_entry(r.ROOT, cliff_path, "scene_8230806_moonlit_cliff.png", source)

    actors = [
        _npc(200001, 100000200, [394, 920], True),    # Lasswell training on cliff under full moon
        _npc(200002, 100010000, [394, 1260], True),   # Ignacio walking up from South
        _npc(200003, 100017500, [394, 860], False),   # Suzume memory vision behind Lasswell
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Open on full moon sky, then pan South down to the cliff
    script.initialize([394, 380])
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 0, wait=False)
    script.music("la329_la2_a010_event_Prelude.acb")
    script.pause(25)
    script.camera(394, 1020, 2)
    script.move(200002, 394, 1140, 2)
    script.say(0)
    script.say(1)
    script.add(87)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)

    # Fade out/in representing the spar clash with Purple Lightning
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.move(200001, 340, 1020, 4, wait=False)
    script.move(200002, 445, 1020, 4)
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.music("la328_la2_a009_battle_la01_007.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(9)
    script.say(10)
    # Leap back apart
    script.move(200001, 220, 1020, 4, wait=False)
    script.move(200002, 530, 1020, 4)
    script.say(11)
    script.say(12)
    # Return to center stance
    script.move(200001, 394, 930, 3, wait=False)
    script.move(200002, 394, 1110, 3)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    # Brief vision of Suzume smiling behind Lasswell
    script.window(False, force=True)
    script.visible(200003, True)
    script.pause(30)
    script.visible(200003, False)
    script.window(True, force=True)
    script.say(17)
    script.window(False, force=True)
    # Final pan up to the full moon
    script.camera(394, 380, 2)
    script.pause(30)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 18,
        "start_position": [18, 6, 17],
        "dimensions": [16, 28],
        "camera_origin": [58, 58],
        "camera_target": [394, 380],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(16)],
        "objects": [
            {
                "name": "moonlit mountain cliff",
                "texture": c_sha,
                "provenance": {"path": cliff_path, "sha256": c_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 18 exact English cutscene pages visually transcribed from hoGuJY9k3Xg:2493.75-2746.75.",
            "audio": "Verified PCM (>0.72): la329_la2_a010_event_Prelude.acb -> quiet challenge -> la328_la2_a009_battle_la01_007.acb.",
            "map": "Shared 298231 room 18 (16x28) using 8230806-moonlit-cliff.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [c_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 18-page The Greatest Joy finale scene (8230806). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "18 verified English cutscene pages transcribed verbatim from hoGuJY9k3Xg:2493.75-2746.75.",
                "background": "Moonlit Mountain Cliff (8230806-moonlit-cliff.png) in 298231 room 18.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_scene(value, mission):
    handlers = {
        "8230507": native_blacksmiths_and_warriors,
        "8230601": native_fight,
        "8230607": native_true_power,
        "8230701": native_confrontation,
        "8230703": native_unexpected,
        "8230707": native_purple_light,
        "8230801": native_contest,
        "8230806": native_greatest_joy,
    }
    fn = handlers.get(mission)
    return fn(value) if fn else False
