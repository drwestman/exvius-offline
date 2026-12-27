"""Season 2 Story Event: Blacksmith of the Flame (8230207-8230501).

Individually authored native story scenes for map 298231 (rooms 4-10).
Rooms 0-3 in map 298231 are already occupied by 8230101, 8230106, 8230108, and 8230201
in recreate_story_batch_c.py.
"""
import hashlib
import json
import struct

SCENE_FILES = {
    "8230207": ("398230202", "823020102", 7),
    "8230301": ("398230301", "823030101", 8),
    "8230306": ("398230302", "823030102", 7),
    "8230308": ("398230303", "823030103", 7),
    "8230401": ("398230401", "823040101", 8),
    "8230405": ("398230402", "823040102", 8),
    "8230501": ("398230501", "823050101", 7),
}

STILL_NPC = {"npc_image_settings_hex": "0000000001041400030000"}
IGNACIO_FIELDS = {"event_fields": [116, 116, 23, 52, 58, 58, 186]}


def scene_profile(mission):
    profiles = {
        "8230207": {"canvas_cells": [30, 16], "complete_background": True, "terrain_sources": []},
        "8230301": {"canvas_cells": [30, 16], "complete_background": True, "terrain_sources": []},
        "8230306": {"canvas_cells": [64, 24], "complete_background": True, "terrain_sources": []},
        "8230308": {"canvas_cells": [16, 16], "complete_background": True, "terrain_sources": []},
        "8230401": {"canvas_cells": [16, 16], "complete_background": True, "terrain_sources": []},
        "8230405": {"canvas_cells": [16, 24], "complete_background": True, "terrain_sources": []},
        "8230501": {"canvas_cells": [16, 24], "complete_background": True, "terrain_sources": []},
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
        **STILL_NPC,
    }
    if int(master) == 100010000:
        out.update(IGNACIO_FIELDS)
    out.update(extra)
    return out


PROVENANCE_REPORTS = {
    "data/events/art/8230306-volcano-slope.png": "build/release/beta/r56/scene-8230306-volcano-slope-generated-art.json",
    "data/events/art/8230306-snow-forest.png": "build/release/beta/r56/scene-8230306-snow-forest-generated-art.json",
    "data/events/art/8230306-dark-cliff.png": "build/release/beta/r56/scene-8230306-dark-cliff-generated-art.json",
    "data/events/art/8230308-visectrum-backstreet.png": "build/release/beta/r56/scene-8230308-backstreet-generated-art.json",
    "data/events/art/8230405-ruins-plateau.png": "build/release/beta/r56/scene-8230405-ruins-plateau-generated-art.json",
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


def native_warrior_weapon_robo(value):
    """Visectrum Market arrival & Wayhem/PNK-2 challenge (8230207, room 4)."""
    import recreate_story_scenes as r

    mission = "8230207"
    source = "hoGuJY9k3Xg:499.375-799.5"
    lines = [
        (507.0, "Ignacio", "Here I am... Visectrum!"),
        (517.25, "Ignacio", "Man..."),
        (523.625, "Ignacio", "Everybody here really does look crazy strong. This town's amazing."),
        (528.625, "Ignacio", "All right! Guess I'll get right to it!"),
        (539.25, "???", "This here is the strongest warrior around—a perfect machine. It's called PNK-2!"),
        (544.625, "PNK-2", "Hello. I am PNK-2."),
        (549.5, "Ignacio", "Huh? What in the world is that...?"),
        (553.0, "Aldore Soldier 1", "This thing? A perfect machine?"),
        (559.625, "Aldore Soldier 1", "Wayhem... This robot doesn't look all that great to me."),
        (563.625, "Aldore Soldier 2", "Yeah, it's got a stupid face."),
        (570.25, "Wayhem", "Its appearance was not a critical component. Generally speaking, specs are what matter."),
        (574.375, "Aldore Soldier 1", "Critical component...?"),
        (578.75, "Aldore Soldier 2", "You could just say priority, you know..."),
        (585.0, "Wayhem", "High quality at a low cost, and mass-producible. These are the needs of the next generation."),
        (590.375, "Wayhem", "My creation, the PNK-2, superbly fulfills all those requirements!"),
        (593.5, "PNK-2", "Yo! I'm legit!"),
        (600.0, "Wayhem", '"Blacksmiths are a smi-thing of the past!" Not a bad slogan, eh?'),
        (604.375, "Ignacio", "What'd you say...?"),
        (608.625, "Aldore Soldier 1", "I don't really get it, but sounds cool."),
        (614.375, "Aldore Soldier 2", "Should you really be saying that right in the middle of a smithing town like this?"),
        (621.125, "Wayhem", "Banging around a hammer just to produce a piece of shoddy work... That's all irrelevant now."),
        (627.375, "Wayhem", "I've concluded that with me around, all the other shops in this region have been rendered useless."),
        (633.375, "Ignacio", "Hey, you! Sounds like you're spouting a whole lotta bull over there!"),
        (637.25, "Aldore Soldier 2", "I told you you'd make someone angry!"),
        (644.0, "Wayhem", "I'm just speaking the truth. You're only mad because I've hit the nail on the head."),
        (646.25, "Ignacio", "What'd you say!?"),
        (650.0, "PNK-2", "Say no to violence!"),
        (655.375, "Ignacio", "H-huh? This thing's pretty cute..."),
        (661.875, "PNK-2", "Your anger doesn't stop me from being a highly efficient machine."),
        (666.125, "PNK-2", "It only makes you look even more stuck in the past!"),
        (672.25, "Ignacio", "...Never mind, this one's annoying too!"),
        (680.375, "Ignacio", "Listen up.\nI don't care how amazing your robot is. I won't let you get away with trash-talking a blacksmith's honor."),
        (686.375, "Ignacio", "A blacksmith pours his soul into a weapon. That spirit makes a warrior stronger than you could ever imagine!"),
        (694.875, "Wayhem", "Uh, where's your source for that information? Clients aren't impressed by baseless claims and superstitions."),
        (700.625, "PNK-2", "That's right, that's right! They aren't nice to robots either!"),
        (704.875, "Ignacio", "Source? Client?"),
        (710.0, "Ignacio", "Ahh! I ain't got a clue what you're talking about!"),
        (718.375, "Ignacio", "Forget about that. I challenge you to a competition! Let's see if you still think I'm a thing of the past after seeing one of my swords in action!"),
        (724.25, "Wayhem", "A competition...? This old-timer's sword versus my PNK-2?"),
        (732.125, "Wayhem", "Why not? Let's do it. I consent to your challenge."),
        (739.0, "Wayhem", "It'll be a wonderful chance to school a bunch of backwater buffoons like yourselves."),
        (743.0, "Aldore Soldier 2", "Is he...\nbadmouthing us, too?"),
        (749.375, "Wayhem", "Well then, soldiers of Aldore. I'll send you an invitation, and I look forward to your attendance."),
        (754.375, "Wayhem", "We'll decide then and there whether my PNK-2 is suitable for military use."),
        (760.0, "Aldore Soldier 1", "I still don't get it, but sure, let's do that."),
        (766.375, "Wayhem", "You as well, old-timer. Make sure to pour your 'soul' into making a weapon for the day of the competition."),
        (772.75, "Wayhem", "Otherwise, you won't make me look good when I beat you."),
        (776.0, "PNK-2", "Yo! Weak sauce!"),
        (779.125, "Wayhem", "With that, I bid you adieu."),
        (797.125, "Ignacio", "Ugh! What's with that guy!?"),
    ]
    ids = {
        "Ignacio": 100010000,
        "???": 100017300,
        "Wayhem": 100017300,
        "PNK-2": 100017400,
        "Aldore Soldier 1": 200100400,
        "Aldore Soldier 2": 200100400,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    # Backdrop: 8230207-complete-visectrum-market.png is 1493x702, placed at [58, 58].
    # Right side (x~1280) is Ignacio's arrival; center crossroad (x~940); left plaza (x~290) is Wayhem/PNK-2.
    market_path = "data/events/art/8230207-complete-visectrum-market.png"
    m_sha, m_tex = _texture_entry(r.ROOT, market_path, "scene_8230207_visectrum_market.png", source)

    actors = [
        _npc(200001, 100010000, [1420, 465], True),   # Ignacio arriving from East
        _npc(200002, 100017300, [265, 290], True),    # Wayhem in West plaza
        _npc(200003, 100017400, [335, 345], True),    # PNK-2 beside Wayhem
        _npc(200004, 200100400, [220, 410], True),    # Aldore Soldier 1
        _npc(200005, 200100400, [335, 410], True),    # Aldore Soldier 2
        _npc(200006, 200101000, [1200, 310], True),   # Market townsman 1
        _npc(200007, 200101100, [1320, 310], True),   # Market townsperson 2
        _npc(200008, 200101010, [360, 620], True),    # Onlooker 1
        _npc(200009, 200101110, [420, 620], True),    # Onlooker 2
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Dirs: 0=S, 1=N, 2=W, 3=E
    script.initialize([1220, 440])
    script.face(200001, 2, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 1, wait=False)
    script.face(200006, 0, wait=False)
    script.face(200007, 0, wait=False)
    script.face(200008, 1, wait=False)
    script.face(200009, 1, wait=False)
    script.music("la209_la2_a001_town_D.acb")
    script.move(200001, 1260, 465, 2)
    script.say(0)
    script.window(False, force=True)
    script.camera(960, 440, 2, wait=False)
    script.move(200001, 960, 465, 2)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(1)
    script.say(2)
    script.face(200001, 2)
    script.say(3)
    script.window(False, force=True)
    script.camera(310, 440, 3, wait=False)
    script.move(200001, 150, 500, 3)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.music("la203_town_porttown.acb")
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)
    script.window(False, force=True)
    script.move(200001, 275, 455, 3)
    script.face(200001, 1)
    script.face(200004, 3, wait=False)
    script.face(200005, 2, wait=False)
    script.window(True, force=True)
    script.say(22)
    script.move(200004, 185, 410, 2, wait=False)
    script.move(200005, 370, 410, 2)
    script.say(23)
    script.say(24)
    script.say(25)
    script.move(200003, 335, 425, 3)
    script.face(200003, 2)
    script.say(26)
    script.face(200001, 3)
    script.say(27)
    script.say(28)
    script.say(29)
    script.face(200001, 1)
    script.say(30)
    script.say(31)
    script.say(32)
    script.say(33)
    script.say(34)
    script.say(35)
    script.say(36)
    script.say(37)
    script.say(38)
    script.say(39)
    script.say(40)
    script.say(41)
    script.face(200002, 2)
    script.say(42)
    script.say(43)
    script.say(44)
    script.face(200002, 0)
    script.say(45)
    script.say(46)
    script.say(47)
    script.say(48)
    script.window(False, force=True)
    script.move(200002, 620, 445, 3, wait=False)
    script.move(200003, 660, 445, 3, wait=False)
    script.move(200004, -40, 410, 2, wait=False)
    script.move(200005, -40, 430, 2)
    for ident in (200002, 200003, 200004, 200005):
        script.visible(ident, False)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(49)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 4,
        "start_position": [4, 21, 7],
        "dimensions": [30, 16],
        "camera_origin": [58, 58],
        "camera_target": [1220, 440],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(16) for x in range(30)],
        "objects": [
            {
                "name": "visectrum market street",
                "texture": m_sha,
                "provenance": {"path": market_path, "sha256": m_sha},
                "parts": [{"rectangle": [0, 0, 1493, 702], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 50 exact English pages visually transcribed from hoGuJY9k3Xg:499.375-799.5.",
            "audio": "Verified PCM (>0.79): la209_la2_a001_town_D.acb -> la203_town_porttown.acb.",
            "map": "Shared 298231 room 4 (30x16) using 8230207-complete-visectrum-market.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [m_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 50-page Visectrum Market scene (8230207). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "50 verified English pages transcribed verbatim from hoGuJY9k3Xg:499.375-799.5.",
                "background": "Visectrum Market (8230207-complete-visectrum-market.png) in 298231 room 4.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_zealous_challenge(value):
    """Ignacio decides to forge a katana in Visectrum plaza (8230301, room 5)."""
    import recreate_story_scenes as r

    mission = "8230301"
    source = "hoGuJY9k3Xg:802.5-872.5"
    lines = [
        (808.625, "Ignacio", "There's no way I'm gonna let myself lose to a brat like that!"),
        (814.875, "Ignacio", "Looks like I'll have to give it everything I've got to make the greatest weapon there ever was!"),
        (820.75, "Ignacio", "Hold up. I haven't gotten an order from anyone yet, so..."),
        (825.25, "Ignacio", "I can make anything I want!"),
        (834.25, "Ignacio", "It's been nothing but swords lately... Time to put my back into it and make something new!"),
        (837.875, "Ignacio", "So, what to make..."),
        (843.0, "Ignacio", "Something strong, which I haven't made too often. ...This is tougher than I thought."),
        (852.625, "Ignacio", "Of course! I'll make a katana!"),
        (858.625, "Ignacio", "When I was a novice, they seemed too tough, so I rarely attempted one, but..."),
        (864.125, "Ignacio", "As I am now, I should be able to make something awesome!"),
        (868.75, "Ignacio", "Aaughh! I'm fired up now!"),
    ]
    ids = {"Ignacio": 100010000}
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    market_path = "data/events/art/8230207-complete-visectrum-market.png"
    m_sha, m_tex = _texture_entry(r.ROOT, market_path, "scene_8230207_visectrum_market.png", source)

    actors = [
        _npc(200001, 100010000, [275, 455], True),    # Ignacio alone in West plaza
        _npc(200002, 200101010, [360, 620], True),    # Onlooker 1
        _npc(200003, 200101110, [420, 620], True),    # Onlooker 2
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([310, 440])
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.music("la317_dungeon_ruins1.acb")
    script.say(0)
    script.say(1)
    script.face(200001, 2)
    script.say(2)
    script.face(200001, 0)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.music("la315_dungeon_mountains1.acb")
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.window(False, force=True)
    script.move(200001, 700, 455, 4)
    script.visible(200001, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 5,
        "start_position": [5, 5, 7],
        "dimensions": [30, 16],
        "camera_origin": [58, 58],
        "camera_target": [310, 440],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(16) for x in range(30)],
        "objects": [
            {
                "name": "visectrum market street",
                "texture": m_sha,
                "provenance": {"path": market_path, "sha256": m_sha},
                "parts": [{"rectangle": [0, 0, 1493, 702], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 11 exact English pages visually transcribed from hoGuJY9k3Xg:802.5-872.5.",
            "audio": "Verified PCM (>0.79): la317_dungeon_ruins1.acb -> la315_dungeon_mountains1.acb.",
            "map": "Shared 298231 room 5 (30x16) reusing 8230207-complete-visectrum-market.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [m_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 11-page Zealous Challenge scene (8230301). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "11 verified English pages transcribed verbatim from hoGuJY9k3Xg:802.5-872.5.",
                "background": "Visectrum Market (8230207-complete-visectrum-market.png) in 298231 room 5.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_unyielding_heart(value):
    """Katana forging montage: smithy, volcano, snow forest, dark cliff, completion (8230306, room 6)."""
    import recreate_story_scenes as r

    mission = "8230306"
    source = "hoGuJY9k3Xg:891.5-1068.625"
    lines = [
        (900.625, "Ignacio", "How's this!?"),
        (908.25, "Ignacio", "No good! I need even stronger steel!"),
        (922.125, "Ignacio", "Aaaaaauuugh!"),
        (941.25, "Ignacio", "Gah! Augh!"),
        (946.375, "Ignacio", "Aaaaaauuugh!"),
        (1001.875, "Ignacio", "Aaaahhhhhhh!"),
        (1012.875, "Ignacio", "At last..."),
        (1019.0, "Ignacio", "It's finished!!!"),
        (1023.75, "Ignacio", "All right! Now I've just gotta..."),
        (1032.375, "Ignacio", "Huh? Wait a second. Why did I make this katana, again?"),
        (1040.625, "Ignacio", "Oh, that's right! I've gotta beat that youngster's robot!"),
        (1047.625, "Ignacio", "...Hmm? If that's the case..."),
        (1052.625, "Ignacio", "Can't exactly have a competition if I don't have somebody who'll use this thing..."),
        (1062.0, "Ignacio", "Okay! Time to go searching!"),
    ]
    ids = {"Ignacio": 100010000}
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    smithy_path = "data/events/art/8230101-complete-smithy.png"
    volc_path = "data/events/art/8230306-volcano-slope.png"
    snow_path = "data/events/art/8230306-snow-forest.png"
    cliff_path = "data/events/art/8230306-dark-cliff.png"
    sm_sha, sm_tex = _texture_entry(r.ROOT, smithy_path, "scene_8230101_smithy.png", source)
    vo_sha, vo_tex = _texture_entry(r.ROOT, volc_path, "scene_8230306_volcano_slope.png", source)
    sn_sha, sn_tex = _texture_entry(r.ROOT, snow_path, "scene_8230306_snow_forest.png", source)
    cl_sha, cl_tex = _texture_entry(r.ROOT, cliff_path, "scene_8230306_dark_cliff.png", source)

    # Four horizontal zones inside room 6 (64x24):
    # Zone 1: Smithy at x=58, y=58 (862x1115)
    # Zone 2: Volcano at x=1160, y=58 (672x649)
    # Zone 3: Snow Forest at x=2030, y=58 (672x649)
    # Zone 4: Dark Cliff at x=2900, y=58 (672x649)
    actors = [
        _npc(200001, 100010000, [485, 360], True),    # Ignacio in Smithy
        _npc(200002, 100010000, [1496, 360], False),  # Ignacio on Volcano
        _npc(200003, 100010000, [2366, 360], False),  # Ignacio in Snow Forest
        _npc(200004, 100010000, [3236, 340], False),  # Ignacio climbing Dark Cliff
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Smithy initial katana attempt
    script.initialize([552, 568])
    script.add(87)
    script.face(200001, 2, wait=False)
    script.pause(20)
    script.move(200001, 560, 360, 2)
    script.face(200001, 0)
    script.say(0)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 560, 620, 4)
    script.visible(200001, False)

    # Venue 2: Volcano steel hunt
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.camera(1496, 382)
    script.music("la315_dungeon_mountains1.acb")
    script.face(200002, 1, wait=False)
    script.visible(200002, True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200002, 1496, 220, 3)
    script.window(True, force=True)
    script.say(2)
    script.window(False, force=True)

    # Venue 3: Snow Forest trek
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200002, False)
    script.camera(2366, 382)
    script.face(200003, 3, wait=False)
    script.visible(200003, True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200003, 2560, 360, 3)
    script.visible(200003, False)

    # Venue 4: Dark Cliff climb (native live rain)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.add(111, struct.pack(">i", 1102))
    script.camera(3236, 382)
    script.face(200004, 1, wait=False)
    script.visible(200004, True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200004, 3236, 270, 2)
    script.window(True, force=True)
    script.say(3)
    script.move(200004, 3236, 420, 3)
    script.say(4)
    script.window(False, force=True)

    # Return to Smithy: final forging & realization
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.add(111, struct.pack(">i", 0))
    script.visible(200004, False)
    script.add(87)
    script.camera(552, 568)
    script.move(200001, 485, 360, 4)
    script.face(200001, 2, wait=False)
    script.visible(200001, True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.move(200001, 560, 360, 2)
    script.face(200001, 0)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.window(False, force=True)
    script.move(200001, 560, 680, 4)
    script.visible(200001, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 6,
        "start_position": [6, 9, 9],
        "dimensions": [64, 24],
        "camera_origin": [58, 58],
        "camera_target": [552, 568],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(64)],
        "objects": [
            {
                "name": "ignacio smithy",
                "texture": sm_sha,
                "provenance": {"path": smithy_path, "sha256": sm_sha},
                "parts": [{"rectangle": [0, 0, 862, 1115], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}],
            },
            {
                "name": "volcano slope",
                "texture": vo_sha,
                "provenance": {"path": volc_path, "sha256": vo_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [1160, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [1160, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            },
            {
                "name": "snow forest",
                "texture": sn_sha,
                "provenance": {"path": snow_path, "sha256": sn_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [2030, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [2030, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            },
            {
                "name": "dark rocky cliff",
                "texture": cl_sha,
                "provenance": {"path": cliff_path, "sha256": cl_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [2900, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [2900, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            },
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 14 exact English pages visually transcribed from hoGuJY9k3Xg:891.5-1068.625.",
            "audio": "Verified PCM (>0.80): quiet forge -> la315_dungeon_mountains1.acb (steel hunt) -> quiet forge completion.",
            "map": "Shared 298231 room 6 (64x24) holding Smithy, Volcano Slope, Snow Forest, and Dark Cliff.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [sm_tex, vo_tex, sn_tex, cl_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 14-page Unyielding Heart montage scene (8230306). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "14 verified English pages transcribed verbatim from hoGuJY9k3Xg:891.5-1068.625.",
                "background": "Smithy + Volcano Slope + Snow Forest + Dark Cliff in 298231 room 6.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_new_problem(value):
    """Ignacio approaches Suzume in Visectrum backstreet and is turned down (8230308, room 7)."""
    import recreate_story_scenes as r

    mission = "8230308"
    source = "hoGuJY9k3Xg:1077.25-1130.75"
    lines = [
        (1087.125, "Ignacio", "Hey! You! You can use a katana, right?"),
        (1093.125, "???", "What if I can?"),
        (1101.125, "Ignacio", "I'm Ignacio, a blacksmith. I have a big competition coming up, and my pride as a blacksmith is on the line."),
        (1105.0, "Ignacio", "I'm looking for a warrior who'll wield my katana in this competition."),
        (1113.125, "Ignacio", "You look perfect for the job! How 'bout it? Can I count on your help?"),
        (1118.25, "???", "Not interested. I'm happy with the blade I've got."),
        (1122.0, "???", "Find somebody else."),
        (1127.25, "Ignacio", "Damn it—no good, huh..."),
    ]
    ids = {
        "Ignacio": 100010000,
        "???": 100017500,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    street_path = "data/events/art/8230308-visectrum-backstreet.png"
    s_sha, s_tex = _texture_entry(r.ROOT, street_path, "scene_8230308_visectrum_backstreet.png", source)

    actors = [
        _npc(200001, 100010000, [340, 120], True),   # Ignacio walking South
        _npc(200002, 100017500, [410, 415], True),   # Suzume walking North
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 382])
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.music("la302_dungeon_forest1.acb")
    script.move(200001, 350, 260, 2)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.face(200001, 3)
    script.say(7)
    script.window(False, force=True)
    script.move(200002, 410, 80, 2)
    script.visible(200002, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 7,
        "start_position": [7, 6, 6],
        "dimensions": [16, 16],
        "camera_origin": [58, 58],
        "camera_target": [394, 382],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(16) for x in range(16)],
        "objects": [
            {
                "name": "visectrum backstreet",
                "texture": s_sha,
                "provenance": {"path": street_path, "sha256": s_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 8 exact English pages visually transcribed from hoGuJY9k3Xg:1077.25-1130.75.",
            "audio": "Verified PCM (0.8377): la302_dungeon_forest1.acb.",
            "map": "Shared 298231 room 7 (16x16) using 8230308-visectrum-backstreet.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [s_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 8-page A New Problem scene (8230308). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "8 verified English pages transcribed verbatim from hoGuJY9k3Xg:1077.25-1130.75.",
                "background": "Visectrum Backstreet (8230308-visectrum-backstreet.png) in 298231 room 7.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_scoundrel_woman(value):
    """Hoodlums ambush Suzume; Wayhem insults her; Suzume takes Ignacio's katana (8230401, room 8)."""
    import recreate_story_scenes as r

    mission = "8230401"
    source = "hoGuJY9k3Xg:1131.5-1366.0"
    lines = [
        (1140.25, "Glaring Hoodlum", "So you're the woman they call Suzume the Tempest"),
        (1145.0, "Sneering Hoodlum", "Seems you've been struttin' around here acting like you're stronger than everybody else."),
        (1151.125, "Glaring Hoodlum", "Can't have you doing that without fighting me first, ya see."),
        (1158.375, "Glaring Hoodlum", "Draw your blade. If you really think you're the strongest, then let your sword do the talking."),
        (1164.25, "Suzume", "...Hmph. Bring it on."),
        (1173.0, "Suzume", "Anyone who wants a piece, come at me. I'll take you all on at once!"),
        (1220.75, "Suzume", "All talk, huh? Try me again any time."),
        (1229.75, "Ignacio", "You're amazing! That swordsmanship is the real deal."),
        (1235.0, "Suzume", "Oh yeah? Thanks."),
        (1239.75, "Ignacio", "I've decided! You'll be the one to wield my katana in the competition!"),
        (1245.75, "Suzume", "Don't decide for me, old man. My skills ain't for show."),
        (1252.0, "Suzume", "Besides, you look like a blacksmith, but... You ain't half bad yourself, are you?"),
        (1259.75, "Suzume", "Don't try to hide it. If that's the case, why don't you..."),
        (1263.625, "Wayhem", "What's this? Fancy running into you here, old-timer."),
        (1270.875, "PNK-2", "Having a hard time?"),
        (1278.875, "Wayhem", "There isn't much time until our competition, you know. Do you really have the time to be messing around?"),
        (1281.875, "Ignacio", "Who's messing around!?"),
        (1288.875, "Wayhem", "By the way, surely... Surely that's not who you've picked to go up against PNK-2, is it?"),
        (1296.875, "Wayhem", "No, of course she's not! You might have a chance if you pick a swordsman of some skill, so..."),
        (1302.75, "Wayhem", "I can't imagine you'd throw away your only shot on some lowlife thug like this."),
        (1305.875, "PNK-2", "No chance!"),
        (1309.25, "Suzume", "...What...?"),
        (1313.875, "Wayhem", "Unlike you, I have work to attend to, so... I'll be off."),
        (1325.125, "Ignacio", "As annoying as ever!"),
        (1336.875, "Suzume", "...Hey, blacksmith. That competition you mentioned... It's with that thing, yeah?"),
        (1344.125, "Ignacio", "Y-yeah. That's right. Sorry about all that..."),
        (1346.875, "Suzume", "Let me borrow your katana."),
        (1351.625, "Ignacio", "My katana? Does that mean...!?"),
        (1361.25, "Suzume", "I'm gonna show that brat what it means to mess with Suzume the Tempest!"),
    ]
    ids = {
        "Glaring Hoodlum": 200107400,
        "Sneering Hoodlum": 200107200,
        "Suzume": 100017500,
        "Ignacio": 100010000,
        "Wayhem": 100017300,
        "PNK-2": 100017400,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    street_path = "data/events/art/8230308-visectrum-backstreet.png"
    s_sha, s_tex = _texture_entry(r.ROOT, street_path, "scene_8230308_visectrum_backstreet.png", source)

    actors = [
        _npc(200001, 100017500, [365, 620], True),    # Suzume walking North
        _npc(200002, 200107400, [365, 540], False),   # Glaring Hoodlum (South)
        _npc(200003, 200107200, [295, 220], False),   # Sneering Hoodlum (North-West)
        _npc(200004, 200102720, [445, 220], False),   # Hoodlum 3 (North-East)
        _npc(200005, 200102720, [285, 450], False),   # Hoodlum 4 (South-West)
        _npc(200006, 200102720, [455, 450], False),   # Hoodlum 5 (South-East)
        _npc(200007, 100010000, [320, 620], False),   # Ignacio entering from South
        _npc(200008, 100017300, [375, 620], False),   # Wayhem entering from South
        _npc(200009, 100017400, [450, 620], False),   # PNK-2 entering from South
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 382])
    script.add(87)
    script.face(200001, 1, wait=False)
    script.move(200001, 365, 340, 2)
    for ident, d in ((200002, 1), (200003, 0), (200004, 0), (200005, 3), (200006, 2)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)

    # Aftermath of hoodlum rout (fade out/in representing battle defeat)
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in (200002, 200003, 200004, 200005, 200006):
        script.visible(ident, False)
    script.face(200001, 0, wait=False)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.music("la317_dungeon_ruins1.acb")
    script.window(True, force=True)
    script.say(6)

    # Ignacio enters from South
    script.face(200007, 1, wait=False)
    script.visible(200007, True)
    script.move(200007, 320, 440, 3)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)

    # Wayhem and PNK-2 interrupt from South
    script.music("la203_town_porttown.acb")
    script.face(200008, 1, wait=False)
    script.face(200009, 1, wait=False)
    script.visible(200008, True)
    script.visible(200009, True)
    script.move(200008, 375, 555, 2, wait=False)
    script.move(200009, 450, 535, 2)
    script.face(200007, 0)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.face(200008, 0)
    script.say(18)
    script.face(200008, 1)
    script.say(19)
    script.say(20)
    script.say(21)
    script.face(200008, 0)
    script.say(22)
    script.window(False, force=True)
    script.add(87)
    script.move(200008, 375, 680, 2, wait=False)
    script.move(200009, 450, 680, 2)
    script.visible(200008, False)
    script.visible(200009, False)
    script.window(True, force=True)
    script.say(23)
    script.face(200007, 1)
    script.say(24)
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 8,
        "start_position": [8, 6, 6],
        "dimensions": [16, 16],
        "camera_origin": [58, 58],
        "camera_target": [394, 382],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(16) for x in range(16)],
        "objects": [
            {
                "name": "visectrum backstreet",
                "texture": s_sha,
                "provenance": {"path": street_path, "sha256": s_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 29 exact English pages visually transcribed from hoGuJY9k3Xg:1131.5-1366.0.",
            "audio": "Verified PCM (>0.76): quiet ambush -> la317_dungeon_ruins1.acb -> la203_town_porttown.acb -> quiet aftermath.",
            "map": "Shared 298231 room 8 (16x16) reusing 8230308-visectrum-backstreet.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [s_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 29-page A Scoundrel of a Woman scene (8230401). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "29 verified English pages transcribed verbatim from hoGuJY9k3Xg:1131.5-1366.0.",
                "background": "Visectrum Backstreet (8230308-visectrum-backstreet.png) in 298231 room 8.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_fate(value):
    """Suzume tests and critiques Ignacio's katana on the ruins plateau (8230405, room 9)."""
    import recreate_story_scenes as r

    mission = "8230405"
    source = "hoGuJY9k3Xg:1372.25-1502.125"
    lines = [
        (1380.0, "Suzume", "This is your masterwork? Don't make me laugh."),
        (1384.375, "Suzume", "Even my blunt knife is better than this."),
        (1387.625, "Ignacio", "What!?"),
        (1394.125, "Suzume", "You might be good at making swords, but... It looks like you're still an amateur when it comes to katanas."),
        (1404.5, "Suzume", "If you want me to take out that bigmouth, show me a real masterpiece. One that'd make even the gods gasp in awe."),
        (1406.875, "Ignacio", "You tell it straight..."),
        (1412.125, "Ignacio", "Ha ha ha, I'm counting on you to see this through, then!"),
        (1418.375, "Ignacio", "I'll make you a katana the likes of which you've never seen!"),
    ]
    ids = {
        "Suzume": 100017500,
        "Ignacio": 100010000,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    plateau_path = "data/events/art/8230405-ruins-plateau.png"
    p_sha, p_tex = _texture_entry(r.ROOT, plateau_path, "scene_8230405_ruins_plateau.png", source)

    actors = [
        _npc(200001, 100017500, [340, 320], True),   # Suzume on ruins plateau
        _npc(200002, 100010000, [500, 210], True),   # Ignacio to North-East
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 480])
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.music("la317_dungeon_ruins1.acb")
    script.say(0)
    script.say(1)
    script.move(200002, 490, 320, 3)
    script.face(200002, 2)
    script.say(2)
    script.say(3)
    script.move(200001, 385, 320, 2)
    script.face(200001, 3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.face(200002, 0)
    script.say(7)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 9,
        "start_position": [9, 6, 8],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [394, 480],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": [
            {
                "name": "cracked earth ruins plateau",
                "texture": p_sha,
                "provenance": {"path": plateau_path, "sha256": p_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 8 exact English pages visually transcribed from hoGuJY9k3Xg:1372.25-1502.125.",
            "audio": "Verified PCM (0.8271): la317_dungeon_ruins1.acb.",
            "map": "Shared 298231 room 9 (16x24) using 8230405-ruins-plateau.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [p_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 8-page Fate scene (8230405). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "8 verified English pages transcribed verbatim from hoGuJY9k3Xg:1372.25-1502.125.",
                "background": "Cracked-Earth Ruins Plateau (8230405-ruins-plateau.png) in 298231 room 9.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_forging_greatest_sword(value):
    """Ignacio and Suzume spar; Ignacio shares his past; Suzume approves the katana (8230501, room 10)."""
    import recreate_story_scenes as r

    mission = "8230501"
    source = "hoGuJY9k3Xg:1502.375-1629.5"
    lines = [
        (1505.125, "Ignacio", "Heheh..."),
        (1510.25, "Suzume", "What's so funny?"),
        (1516.25, "Ignacio", "This is great... Who knew fighting with someone as strong as you'd be so fun!"),
        (1523.25, "Suzume", "What, you didn't know? Guess you've just been unlucky up till now."),
        (1527.125, "Suzume", "But seriously, you're not just some common blacksmith, are you?"),
        (1533.25, "Suzume", "It looks like you've spent more time swinging swords than making them."),
        (1539.25, "Ignacio", "I fought as a soldier of Aldore once... But that's all in the past now."),
        (1545.0, "Suzume", "A former soldier, huh? It's too bad you became a blacksmith."),
        (1551.125, "Ignacio", "Hey, don't say it like that. I'm proud of my work as a blacksmith."),
        (1557.25, "Ignacio", "I'm a blacksmith. I chose this path in memory of a lost friend."),
        (1562.25, "Ignacio", "That's why...I'll never go back to being a warrior."),
        (1570.125, "Suzume", "I don't know what you're being so fussy about..."),
        (1579.25, "Suzume", "If being a blacksmith is so important to you, you should aim to be the best blacksmith, and the best warrior there ever was."),
        (1583.25, "Suzume", "Who said you can't do both?"),
        (1592.0, "Ignacio", "A blacksmith and a warrior..."),
        (1596.25, "Suzume", "Well, it's your life, not mine. That's all I'll say."),
        (1606.25, "Suzume", "...Wait. There's something I forgot to tell you."),
        (1613.125, "Suzume", "This katana... It ain't bad."),
        (1615.25, "Ignacio", "You serious!?"),
        (1621.25, "Suzume", "I don't lie. It's got Suzume the Tempest's seal of approval."),
    ]
    ids = {
        "Ignacio": 100010000,
        "Suzume": 100017500,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    plateau_path = "data/events/art/8230405-ruins-plateau.png"
    p_sha, p_tex = _texture_entry(r.ROOT, plateau_path, "scene_8230405_ruins_plateau.png", source)

    actors = [
        _npc(200001, 100010000, [440, 315], True),   # Ignacio facing West at start of clash
        _npc(200002, 100017500, [320, 315], True),   # Suzume facing East
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([394, 480])
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.music("la328_la2_a009_battle_la01_007.acb")
    script.say(0)
    script.say(1)
    script.move(200002, 230, 315, 3, wait=False)
    script.move(200001, 470, 315, 2)
    script.say(2)
    script.move(200002, 394, 155, 3, wait=False)
    script.move(200001, 394, 385, 3)
    script.face(200002, 0, wait=False)
    script.face(200001, 1)
    script.say(3)
    script.say(4)
    script.say(5)
    script.add(87)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200001, 0)
    script.say(10)
    script.music("la308_dungeon_way1.acb")
    script.say(11)
    script.move(200002, 394, 210, 2)
    script.say(12)
    script.say(13)
    script.face(200001, 1)
    script.say(14)
    script.say(15)
    script.move(200002, 394, 140, 2)
    script.face(200002, 0)
    script.face(200001, 2)
    script.say(16)
    script.face(200001, 1)
    script.say(17)
    script.say(18)
    script.say(19)
    script.window(False, force=True)
    script.move(200002, 394, -40, 3)
    script.visible(200002, False)
    script.face(200001, 0)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298231",
        "room_id": 10,
        "start_position": [10, 6, 8],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [394, 480],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": [
            {
                "name": "cracked earth ruins plateau",
                "texture": p_sha,
                "provenance": {"path": plateau_path, "sha256": p_sha},
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}, {"rectangle": [0, 960, 640, 176], "translation": [58, 1018], "scale_percent": 100, "layer": 4, "flip": 0}],
            }
        ],
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 20 exact English pages visually transcribed from hoGuJY9k3Xg:1502.375-1629.5.",
            "audio": "Verified PCM (>0.78): la328_la2_a009_battle_la01_007.acb -> quiet confession -> la308_dungeon_way1.acb.",
            "map": "Shared 298231 room 10 (16x24) reusing 8230405-ruins-plateau.png.",
        },
    }
    _commit_scene(
        r,
        mission,
        {
            "actors": [_original_actor(name, master) for name, master in ids.items()],
            "dialogue": dialogue,
            "authored_textures": [p_tex],
            "animation_assets": {},
            "native": native,
            "status": "Individually authored 20-page Forging the Greatest Sword scene (8230501). Ready for compilation.",
            "authoring_progress": {
                "dialogue": "20 verified English pages transcribed verbatim from hoGuJY9k3Xg:1502.375-1629.5.",
                "background": "Cracked-Earth Ruins Plateau (8230405-ruins-plateau.png) in 298231 room 10.",
                "runtime": "Authored, pending compile and bind.",
            },
        },
    )
    return True


def native_scene(value, mission):
    handlers = {
        "8230207": native_warrior_weapon_robo,
        "8230301": native_zealous_challenge,
        "8230306": native_unyielding_heart,
        "8230308": native_new_problem,
        "8230401": native_scoundrel_woman,
        "8230405": native_fate,
        "8230501": native_forging_greatest_sword,
    }
    fn = handlers.get(mission)
    return fn(value) if fn else False
