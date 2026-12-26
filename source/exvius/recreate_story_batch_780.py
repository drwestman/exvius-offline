"""Individually authored native story scenes for Season 2 Story Event 780 (Where Destinies Intersect, Part 1).

Covers the first 10 scenes (`7800101`, `7800105`, `7800108`, `7800201`, `7800206`,
`7800208`, `7800301`, `7800307`, `7800401`, `7800405`) on shared map `297801` using `room_id` 0..9.
Script master IDs and versions match surviving Exvius masters (`F_RESOURCE_MAP_VERSION_MST_LOCALIZE.ndjson`).
"""
import hashlib
import json

SCENE_FILES = {
    "7800101": ("397800101", "780010101", 13),
    "7800105": ("397800102", "780010102", 6),
    "7800108": ("397800103", "780010103", 10),
    "7800201": ("397800201", "780020101", 7),
    "7800206": ("397800202", "780020102", 9),
    "7800208": ("397800203", "780020103", 8),
    "7800301": ("397800301", "780030101", 8),
    "7800307": ("397800302", "780030102", 8),
    "7800401": ("397800401", "780040101", 9),
    "7800405": ("397800402", "780040102", 8),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100000410: [64, 64, 23, 52, 64, 64, 186],  # 2nd Nichol (64:64,16,6,1)
}

FADE_OUT = bytes.fromhex("010000000303")
FADE_IN = bytes.fromhex("000000000303")


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "7800101":
        return native_pursue_the_mystery(value)
    if mission == "7800105":
        return native_catch_me_if_you_can(value)
    if mission == "7800108":
        return native_the_unwithering_man(value)
    if mission == "7800201":
        return native_where_destinies_intersect_1(value)
    if mission == "7800206":
        return native_you_are_quite_absurd(value)
    if mission == "7800208":
        return native_knockout_girl(value)
    if mission == "7800301":
        return native_dragonscale_flower(value)
    if mission == "7800307":
        return native_where_destinies_intersect_2(value)
    if mission == "7800401":
        return native_mysterious_but_able(value)
    if mission == "7800405":
        return native_decisions_and_knowledge(value)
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


def _tex(r, path, name, source, approval_date="2026-12-20"):
    sha = hashlib.sha256((r.ROOT / path).read_bytes()).hexdigest()
    return {
        "path": path,
        "sha256": sha,
        "name": name,
        "provenance": {
            "source": "approved_offline_adaptation",
            "approval_date": approval_date,
            "recording": source,
        },
    }


def _obj(label, tex, rect, translation):
    return {
        "name": label,
        "texture": tex["sha256"],
        "provenance": {"path": tex["path"], "sha256": tex["sha256"]},
        "parts": [
            {
                "rectangle": rect,
                "translation": translation,
                "scale_percent": 100,
                "layer": 0,
                "flip": 0,
            }
        ],
    }


def _dialogue(lines, ids):
    return [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]),
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]


def _actors_list(ids, source):
    seen = set()
    out = []
    for name, master in ids.items():
        if master is None or master in seen:
            continue
        seen.add(master)
        out.append(_actor_meta(name, master, source))
    return out


def _commit(r, mission, fields):
    from plan_story_scenes import source_lock

    if "actors" in fields:
        fields["actors"] = [a for a in fields["actors"] if a is not None]

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_pursue_the_mystery(value):
    """Merald, Elbis, and Lexa arrive in Georl and clash with Aldore soldiers (7800101, room 0)."""
    import recreate_story_scenes as r

    mission = "7800101"
    source = "McR0XKEeMjs:0.0-164.5"
    lines = [
        (9.125, "???", "So, this is Georl...the continent just beyond Aldore Tower."),
        (16.500, "???", "Is this your first time here, rookie? No matter how many times I see it, this place reminds me of Crystallis... Dull and gloomy."),
        (21.000, "???", "Merald, Elbis, we're not here to enjoy the sights."),
        (27.000, "Elbis", "I know that, Sis. We're here to look into some ruins that resemble the place Madam built her mansion upon, yes?"),
        (34.000, "Merald", "If we can learn anything here, it may help the Madam get into the ruins there. That was your reasoning, right Lexa?"),
        (40.125, "Lexa", "That it was. There should be a place nearby called Dragon's Village that's been here a long time. We'll start our recon there."),
        (46.625, "Lexa", "Oh, and just to be safe, we should refrain from talking about the Madam while we're here. We never know who could be listening in."),
        (52.375, "Elbis", "Recon... I hate this part of the job. Just hearing the word makes me sick to my stomach. Excuse me while I go throw up."),
        (57.750, "Merald", "Elbis...isn't taking this very seriously."),
        (62.250, "Lexa", "You still haven't seen how reckless he can be. The two of us will just have to be extra careful in his place."),
        (66.750, "Merald", "We need to make sure we don't draw any unneeded attention from Aldore soldiers or the Orders. The Ma... Our benefactor wouldn't be pleased if we did."),
        (71.125, "Lexa", "No, she would not... Watch your back and try to keep a low profile. I'll make sure Elbis knows."),
        (73.625, "Elbis", "Hey Sis! Rookie!"),
        (77.750, "Lexa", "Good, you're back. Uh... Who...are these guys?"),
        (83.000, "Elbis", "Oh, we just met in the bushes over there. We're already fast friends, aren't we fellas?"),
        (88.000, "Cunning Aldore Soldier", "I thought you might not be alone. Looks like we were right to come with you."),
        (92.500, "Fake Aldore Soldier", "We are soldiers of Aldore. Thanks for bringing us here."),
        (96.875, "Elbis", "Oh?"),
        (99.000, "Merald", "Aldore soldiers..."),
        (105.250, "Lexa", "You idiot! We were just talking about how we needed to avoid these guys, and here you are bringing them straight to us!"),
        (108.875, "Elbis", "I see... And here I thought we were best buds. Looks like we can have some fun, then."),
        (118.125, "Elbis", "You guys are familiar with the area, right? We're kinda new here. Could you tell us a little about it before we knock your teeth in?"),
        (120.500, "Cunning Aldore Soldier", "Why you!"),
        (121.500, "Fake Aldore Soldier", "Get them!"),
        (131.250, "Lexa", "*Sigh* So much for keeping a low profile..."),
        (134.625, "Elbis", "Hey, don't blame yourself!"),
        (139.000, "Lexa", "You're the one to blame here! You big, dumb oaf!"),
        (144.000, "Merald", "This isn't the time to argue. I'm sure more soldiers will be here any minute. We need to get away from here."),
        (148.375, "Lexa", "You're right, we need to get moving. Elbis, Merald, let's go."),
    ]
    ids = {
        "???": 100012500,
        "Merald": 100012500,
        "Elbis": 100012400,
        "Lexa": 100012300,
        "Cunning Aldore Soldier": 200100400,
        "Fake Aldore Soldier": 200100400,
    }
    dialogue = _dialogue(lines, ids)
    dialogue[1]["actor_npc_id"] = "100012400"
    dialogue[2]["actor_npc_id"] = "100012300"

    path_tex = _tex(r, "data/events/art/7800101-georl-path.png", "scene_7800101_georl_path.png", source)
    objects = [_obj("georl path", path_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012500, [320, 900], False),  # Merald
        _npc(200002, 100012400, [378, 860], False),  # Elbis
        _npc(200003, 100012300, [436, 900], False),  # Lexa
        _npc(200004, 200100400, [330, 140], False),  # Cunning Aldore Soldier
        _npc(200005, 200100400, [440, 140], False),  # Fake Aldore Soldier
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.pause(15)

    # Trio walks north into the Georl cliff path
    script.visible(200001, True)
    script.visible(200002, True)
    script.visible(200003, True)
    script.move(200001, 320, 560, 2, wait=False)
    script.move(200002, 378, 520, 2, wait=False)
    script.move(200003, 436, 560, 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    for idx in range(0, 8):
        script.say(idx)

    # Elbis wanders off north
    script.window(False, force=True)
    script.move(200002, 378, 120, 2)
    script.visible(200002, False)
    script.face(200001, 3, wait=False)
    script.face(200003, 2)
    script.pause(10)
    script.window(True, force=True)
    for idx in range(8, 13):
        script.say(idx)

    # Elbis returns from north with two Aldore soldiers
    script.window(False, force=True)
    script.visible(200002, True)
    script.visible(200004, True)
    script.visible(200005, True)
    script.move(200002, 378, 360, 2, wait=False)
    script.move(200004, 315, 310, 2, wait=False)
    script.move(200005, 445, 310, 2)
    script.face(200001, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 0)
    script.window(True, force=True)
    for idx in range(13, 17):
        script.say(idx)

    # Soldiers reveal themselves and surround Elbis; music turns tense
    script.window(False, force=True)
    script.music("la304_dungeon_tower1.acb")
    script.move(200004, 378, 450, 3, wait=False)
    script.move(200005, 430, 360, 3)
    script.face(200004, 0, wait=False)
    script.face(200005, 2, wait=False)
    script.face(200002, 3)
    script.window(True, force=True)
    for idx in range(17, 24):
        script.say(idx)

    # Skirmish fade out / fade in; soldiers defeated, BGM resumes
    script.window(False, force=True)
    script.add(14, FADE_OUT, wait=True)
    script.music("la302_dungeon_forest1.acb")
    script.visible(200004, False)
    script.visible(200005, False)
    script.move(200002, 405, 420, 0, wait=False)
    script.move(200003, 385, 505, 0, wait=False)
    script.move(200001, 325, 560, 0)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200001, 1)
    script.add(14, FADE_IN, wait=True)
    script.pause(12)
    script.window(True, force=True)
    for idx in range(24, 29):
        script.say(idx)

    # Trio runs south off-screen
    script.window(False, force=True)
    script.move(200001, 325, 960, 3, wait=False)
    script.move(200003, 385, 960, 3, wait=False)
    script.move(200002, 405, 960, 3)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 0,
        "start_position": [0, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 29 verbatim English pages visually transcribed from McR0XKEeMjs:0.0-164.5.",
            "audio": "Verified PCM (0.9985 / 0.9943): la302_dungeon_forest1.acb -> la304_dungeon_tower1.acb -> la302_dungeon_forest1.acb.",
            "map": "Shared 297801 room 0 (14x22) holding Georl cliff path (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [path_tex],
        "native": native,
        "status": "Individually authored 29-page Pursue the Mystery scene (7800101). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "29 verified English pages transcribed verbatim from McR0XKEeMjs:0.0-164.5.",
            "actors": "Merald (100012500), Elbis (100012400), Lexa (100012300), Aldore Soldiers (200100400).",
            "audio": "la302_dungeon_forest1.acb and la304_dungeon_tower1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_catch_me_if_you_can(value):
    """Trio splits up at the Georl crossroads; Elbis leads pursuers to a cliff edge and jumps (7800105, room 1)."""
    import recreate_story_scenes as r

    mission = "7800105"
    source = "McR0XKEeMjs:164.5-285.125"
    lines = [
        (169.375, "Elbis", "We're not going to lose them like this. We should split up."),
        (173.375, "Elbis", "We'll meet at Dragon's Village. Rookie, take care of Lexa until then."),
        (177.250, "Merald", "Understood. Come on, Lexa, let's go."),
        (181.000, "Lexa", "Guess there's no point in arguing... But Elbis, I forbid you to die."),
        (186.875, "Elbis", "A bunch of pushovers aren't going to kill me. After all, the Madam herself has acknowledged my skills."),
        (196.250, "Pursuing Aldore Soldier", "There they are! After them!"),
        (201.000, "Elbis", "I'm not through yet! These muscles of mine can keep going all day, all night!"),
        (205.000, "Elbis", "If you think you can take me down, then show me what you've got!"),
        (210.625, "Pursuing Aldore Soldier", "They're getting away! Go! After them!"),
        (234.500, "Pursuing Aldore Soldier", "Heheheh. Your power caught us off guard, but this is as far as you go."),
        (238.625, "Average Aldore Soldier", "Tell us where the other two went, and we'll make this as painless as possible."),
        (243.000, "Elbis", "Do you...actually think you have me cornered?"),
        (245.250, "Pursuing Aldore Soldier", "What?"),
        (249.500, "Elbis", "Just because you have me backed up against a cliff..."),
        (256.625, "Elbis", "...Doesn't mean...I'm out of options!!!"),
        (260.125, "Pursuing Aldore Soldier", "He jumped! Is he insane!"),
        (265.625, "Average Aldore Soldier", "No way... Just looking down from this height makes my knees shake... And, he didn't even hesitate..."),
        (270.000, "Average Aldore Soldier", "Wh-what should we do? Should we search down below?"),
        (274.500, "Pursuing Aldore Soldier", "No. There's no point. There's no way he survived that..."),
    ]
    ids = {
        "Elbis": 100012400,
        "Merald": 100012500,
        "Lexa": 100012300,
        "Pursuing Aldore Soldier": 200100400,
        "Average Aldore Soldier": 200100400,
    }
    dialogue = _dialogue(lines, ids)

    cross_tex = _tex(r, "data/events/art/7800105-crossroads.png", "scene_7800105_crossroads.png", source)
    cliff_tex = _tex(r, "data/events/art/7800105-cliff-edge.png", "scene_7800105_cliff_edge.png", source)
    objects = [
        _obj("georl crossroads", cross_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("georl cliff edge", cliff_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100012400, [140, 440], False),  # Elbis
        _npc(200002, 100012500, [120, 490], False),  # Merald
        _npc(200003, 100012300, [160, 490], False),  # Lexa
        _npc(200004, 200100400, [100, 430], False),  # Pursuing Aldore Soldier 1
        _npc(200005, 200100400, [100, 490], False),  # Average Aldore Soldier 2
        _npc(200006, 200100400, [100, 380], False),  # Aldore Soldier 3
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.pause(15)

    # Trio runs in from west to crossroads
    script.visible(200001, True)
    script.visible(200002, True)
    script.visible(200003, True)
    script.move(200001, 410, 435, 3, wait=False)
    script.move(200002, 330, 480, 3, wait=False)
    script.move(200003, 390, 495, 3)
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.window(True, force=True)
    for idx in range(0, 5):
        script.say(idx)

    # Merald and Lexa run south; 3 soldiers rush in from west
    script.window(False, force=True)
    script.move(200002, 330, 960, 3, wait=False)
    script.move(200003, 390, 960, 3)
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200004, True)
    script.visible(200005, True)
    script.visible(200006, True)
    script.move(200004, 245, 450, 3, wait=False)
    script.move(200005, 190, 495, 3, wait=False)
    script.move(200006, 190, 405, 3)
    script.face(200001, 2, wait=False)
    script.face(200004, 3, wait=False)
    script.face(200005, 3, wait=False)
    script.face(200006, 3)
    script.window(True, force=True)
    for idx in range(5, 8):
        script.say(idx)

    # Elbis sprints east off-screen; soldiers give chase
    script.window(False, force=True)
    script.move(200001, 690, 435, 3)
    script.visible(200001, False)
    script.window(True, force=True)
    script.say(8)
    script.window(False, force=True)
    script.move(200004, 690, 450, 3, wait=False)
    script.move(200005, 690, 495, 3, wait=False)
    script.move(200006, 690, 405, 3)

    # Transition to cliff edge overlooking ravine
    script.add(14, FADE_OUT, wait=True)
    script.move(200001, 1364, 520, 0, wait=False)
    script.move(200004, 1364, 340, 0, wait=False)
    script.move(200005, 1300, 365, 0, wait=False)
    script.move(200006, 1428, 365, 0)
    script.visible(200001, True)
    script.face(200001, 1, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 0)
    script.camera(1364, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.pause(15)
    script.window(True, force=True)
    for idx in range(9, 15):
        script.say(idx)

    # Elbis jumps backward off the cliff!
    script.window(False, force=True)
    script.move(200001, 1364, 760, 3)
    script.visible(200001, False)
    script.move(200004, 1364, 420, 2, wait=False)
    script.move(200005, 1310, 445, 2, wait=False)
    script.move(200006, 1420, 445, 2)
    script.window(True, force=True)
    for idx in range(15, 19):
        script.say(idx)

    # Soldiers walk north off-screen
    script.window(False, force=True)
    script.move(200004, 1364, 120, 2, wait=False)
    script.move(200005, 1310, 120, 2, wait=False)
    script.move(200006, 1420, 120, 2)
    script.visible(200004, False)
    script.visible(200005, False)
    script.visible(200006, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 1,
        "start_position": [1, 6, 10],
        "dimensions": [32, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 19 verbatim English pages visually transcribed from McR0XKEeMjs:164.5-285.125.",
            "audio": "Verified from F_MISSION_MST/F_RESOURCE_MAP_MST (400302): la302_dungeon_forest1.acb.",
            "map": "Shared 297801 room 1 (32x22) holding crossroads (640x1136) and cliff edge (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [cross_tex, cliff_tex],
        "native": native,
        "status": "Individually authored 19-page Catch me if you can scene (7800105). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "19 verified English pages transcribed verbatim from McR0XKEeMjs:164.5-285.125.",
            "actors": "Elbis (100012400), Merald (100012500), Lexa (100012300), Aldore Soldiers (200100400).",
            "audio": "la302_dungeon_forest1.acb (resource 400302).",
        },
    }
    return _commit(r, mission, fields)


def native_the_unwithering_man(value):
    """Elbis plunges down the sheer cliff wall toward the river below (7800108, room 2)."""
    import recreate_story_scenes as r

    mission = "7800108"
    source = "McR0XKEeMjs:285.125-315.0"
    lines = [
        (291.250, "Elbis", "Yellow-bellied Aldore soldiers! There's no way a bunch of cowards like you could ever catch me!"),
        (298.500, "Elbis", "You're the ones who told me there was a river at the bottom! I just had to trick you into thinking you could corner me there!"),
        (304.125, "Elbis", "Now I just need to prepare my body for the impact! GERONIMOOOO!!!"),
    ]
    ids = {"Elbis": 100012400}
    dialogue = _dialogue(lines, ids)

    wall_tex = _tex(r, "data/events/art/7800108-cliff-wall.png", "scene_7800108_cliff_wall.png", source)
    objects = [_obj("cliff wall", wall_tex, [0, 0, 640, 1920], [58, 58])]
    actors = [_npc(200001, 100012400, [378, 420], True)]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la315_dungeon_mountains1.acb")
    script.face(200001, 0)
    script.pause(12)

    # Elbis falls down the cliff wall as the camera follows
    script.window(True, force=True)
    script.say(0)
    script.window(False, force=True)
    script.move(200001, 378, 920, 3, wait=False)
    script.camera(378, 1040, 2)
    script.window(True, force=True)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 378, 1380, 3, wait=False)
    script.camera(378, 1410, 2)
    script.window(True, force=True)
    script.say(2)
    script.window(False, force=True)
    script.move(200001, 378, 1920, 3)
    script.visible(200001, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 2,
        "start_position": [2, 6, 10],
        "dimensions": [14, 36],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(36) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 3 verbatim English pages visually transcribed from McR0XKEeMjs:285.125-315.0.",
            "audio": "Verified PCM (0.9705): la315_dungeon_mountains1.acb.",
            "map": "Shared 297801 room 2 (14x36) holding sheer cliff wall (640x1920).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [wall_tex],
        "native": native,
        "status": "Individually authored 3-page The Unwithering Man scene (7800108). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "3 verified English pages transcribed verbatim from McR0XKEeMjs:285.125-315.0.",
            "actors": "Elbis (100012400).",
            "audio": "la315_dungeon_mountains1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_where_destinies_intersect_1(value):
    """Lexa and Merald spy Galas and Aldore soldiers in the forest, then meet Duke (7800201, room 3)."""
    import recreate_story_scenes as r

    mission = "7800201"
    source = "McR0XKEeMjs:315.0-406.375"
    lines = [
        (321.750, "Lexa", "Wait... We should hold here for now. Look."),
        (323.950, "Merald", "You're right. Let's see if we can get a closer look."),
        (335.500, "???", "Damn it! That bastard! How dare he make a fool out of me! If I ever see him again, he's dead!"),
        (339.000, "???", "Well!? Has anyone found them yet!?"),
        (343.375, "Frightened Aldore Soldier", "Galas, sir! My apologies! We...lost sight of them..."),
        (348.625, "Galas", "Fools! Maybe I should use the lot of you as practice for when I find them!"),
        (353.375, "Frightened Aldore Soldier", "N-no! Please! Have mercy, sir! We shall find them right away!"),
        (359.750, "Lexa", "That man is most likely a member of the Orders. We should avoid fighting them."),
        (363.875, "Merald", "True, but if we go back the way we came, we risk being surrounded."),
        (370.125, "Lexa", "Looks like we'll have to blaze a trail to get over this mountain... Without knowing exactly where Dragon's Village is, I'm fresh out of better ideas..."),
        (373.750, "???", "Those men are Aldore soldiers."),
        (377.875, "Lexa", "Wha-!? You scared me half to death! Who are you?"),
        (382.750, "???", "I am Duke the dragoon. I lead a small resistance against their kind in a nearby town."),
        (389.250, "Lexa", "Then we have no reason to fight. I'm Lexa. This is Merald. Perhaps we can help one another."),
        (395.875, "Duke", "If you're looking for a means to get away from here, allow me to help. Follow me, but try not to make too much noise."),
    ]
    ids = {
        "Lexa": 100012300,
        "Merald": 100012500,
        "???": 100007900,
        "Galas": 100007900,
        "Frightened Aldore Soldier": 200100400,
        "Duke": 100008400,
    }
    dialogue = _dialogue(lines, ids)
    dialogue[10]["actor_npc_id"] = "100008400"
    dialogue[12]["actor_npc_id"] = "100008400"

    forest_tex = _tex(r, "data/events/art/7800201-forest-clearing.png", "scene_7800201_forest_clearing.png", source)
    objects = [_obj("forest clearing", forest_tex, [0, 0, 640, 1257], [58, 58])]

    actors = [
        _npc(200001, 100012300, [345, 1180], True),   # Lexa (south clearing)
        _npc(200002, 100012500, [425, 1210], True),   # Merald (south clearing)
        _npc(200003, 100007900, [378, 250], True),    # Galas (north clearing)
        _npc(200004, 200100400, [378, 330], True),    # Lead Frightened Soldier
        _npc(200005, 200100400, [290, 385], True),    # Soldier 2
        _npc(200006, 200100400, [348, 385], True),    # Soldier 3
        _npc(200007, 200100400, [408, 385], True),    # Soldier 4
        _npc(200008, 200100400, [466, 385], True),    # Soldier 5
        _npc(200009, 100008400, [240, 1220], False),  # Duke
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 1100])
    script.music("la302_dungeon_forest1.acb")
    script.face(200003, 0, wait=False)
    for eid in (200004, 200005, 200006, 200007, 200008):
        script.face(eid, 1, wait=False)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.pause(15)

    # Lexa and Merald crouch near the ridge and spot Galas
    script.move(200001, 355, 1110, 2, wait=False)
    script.move(200002, 415, 1140, 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Camera pans north to Galas berating his soldiers
    script.window(False, force=True)
    script.camera(378, 430, 1)
    script.pause(10)
    script.window(True, force=True)
    for idx in range(2, 7):
        script.say(idx)

    # Camera pans back south to Lexa and Merald
    script.window(False, force=True)
    script.camera(378, 1100, 1)
    script.pause(10)
    script.window(True, force=True)
    for idx in range(7, 10):
        script.say(idx)

    # Duke appears beside them
    script.window(False, force=True)
    script.visible(200009, True)
    script.move(200009, 285, 1120, 2)
    script.face(200009, 3, wait=False)
    script.face(200001, 2, wait=False)
    script.face(200002, 2)
    script.window(True, force=True)
    for idx in range(10, 15):
        script.say(idx)

    # Duke leads them southwest off-screen
    script.window(False, force=True)
    script.move(200009, 140, 1260, 2, wait=False)
    script.move(200001, 180, 1260, 2, wait=False)
    script.move(200002, 220, 1260, 2)
    script.visible(200009, False)
    script.visible(200001, False)
    script.visible(200002, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 3,
        "start_position": [3, 6, 18],
        "dimensions": [14, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 1100],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 15 verbatim English pages visually transcribed from McR0XKEeMjs:315.0-406.375.",
            "audio": "Verified PCM (0.9974): la302_dungeon_forest1.acb.",
            "map": "Shared 297801 room 3 (14x24) holding stitched vertical forest clearing (640x1257).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [forest_tex],
        "native": native,
        "status": "Individually authored 15-page Where Destinies Intersect - I scene (7800201). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "15 verified English pages transcribed verbatim from McR0XKEeMjs:315.0-406.375.",
            "actors": "Lexa (100012300), Merald (100012500), Galas (100007900), Aldore Soldiers (200100400), Duke (100008400).",
            "audio": "la302_dungeon_forest1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_you_are_quite_absurd(value):
    """Duke, Lexa, and Merald spot soldiers harassing villagers and plan to topple a giant tree (7800206, room 4)."""
    import recreate_story_scenes as r

    mission = "7800206"
    source = "McR0XKEeMjs:406.375-535.625"
    lines = [
        (413.875, "Lexa", "Looks like we've lost them for good. Thank you Duke. We're in your debt."),
        (419.625, "Duke", "No thanks necessary. May I ask you something? You haven't by any chance seen a young dancer, have you?"),
        (423.875, "Merald", "A young dancer? I'm afraid we have not. Is that why you were in the woods, sir dragoon?"),
        (430.500, "Duke", "Yes. She's not safe out here by herself. Searching blindly isn't getting me anywhere, however. Perhaps I should just wait for her to return to the village..."),
        (434.500, "Lexa", "Village? You wouldn't happen to be from Dragon's Village, would you?"),
        (437.000, "Duke", "I would. Why do you ask?"),
        (440.500, "???", "Leave us alone! Get outta here!"),
        (442.625, "Duke", "Hm...?"),
        (447.875, "Pompous Aldore Soldier", "You insolent brat! I have a gun here, you know!?"),
        (452.500, "Brave Youth", "What about it!? I'm not afraid of you!"),
        (456.750, "Youth's Grandmother", "H-hush! Please, sir! He's only a child! I beg you for forgiveness!"),
        (459.750, "Unpleasant Aldore Soldier", "Hm... What shall we do with these two?"),
        (465.500, "Lexa", "Those bastards..."),
        (469.500, "Merald", "Lexa, we shouldn't get involved... They may be some of the soldiers we saw with that Galas fellow earlier."),
        (473.625, "Merald", "We have to focus on what we came here for. Now isn't the time to be helping every person we see in trouble."),
        (477.750, "Lexa", "I know that, Merald. But, we can't just leave them alone like that."),
        (481.500, "Merald", "Oh well, I tried. So...what are we gonna do?"),
        (487.250, "Lexa", "Look over there. See that big tree up above the soldiers?"),
        (491.125, "Merald", "Yes. Wait... Don't tell me..."),
        (495.875, "Lexa", "You got it. If we knock that tree over, we can help the boy and his mother without having to expose ourselves."),
        (506.500, "Merald", "Lexa...I thought you said Elbis was the reckless one. I'm not sure you have room to talk."),
        (511.000, "Lexa", "You can do it, right? You've got such a splendid axe after all."),
        (514.875, "Merald", "It'll take some time to focus enough energy to cut down a tree that size. While I'm concentrating, you'll have to keep an eye out for monsters."),
        (519.000, "Lexa", "Oh, Merald! I knew I could count on you!"),
        (523.250, "Duke", "Allow me to lend a hand. We just need to buy enough time for her to prepare her attack, correct?"),
        (526.750, "Lexa", "That's right. Can I count on your assistance?"),
        (528.625, "Duke", "Of course."),
        (531.750, "Lexa", "Great! All right then, let's do this!"),
    ]
    ids = {
        "Lexa": 100012300,
        "Duke": 100008400,
        "Merald": 100012500,
        "???": 200105410,
        "Brave Youth": 200105410,
        "Youth's Grandmother": 200105700,
        "Pompous Aldore Soldier": 200100400,
        "Unpleasant Aldore Soldier": 200100400,
    }
    dialogue = _dialogue(lines, ids)

    east_tex = _tex(r, "data/events/art/7800206-east-clearing.png", "scene_7800206_east_clearing.png", source)
    west_tex = _tex(r, "data/events/art/7800206-west-path.png", "scene_7800206_west_path.png", source)
    tree_tex = _tex(r, "data/events/art/7800206-big-tree.png", "scene_7800206_big_tree.png", source)
    objects = [
        _obj("east clearing", east_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("west path", west_tex, [0, 0, 640, 1136], [1044, 58]),
        _obj("big tree", tree_tex, [0, 0, 640, 1136], [2030, 58]),
    ]

    actors = [
        _npc(200001, 100008400, [315, 495], True),    # Duke
        _npc(200002, 100012300, [445, 470], True),    # Lexa
        _npc(200003, 100012500, [395, 590], True),    # Merald
        _npc(200004, 200100400, [1345, 370], True),   # Pompous Aldore Soldier
        _npc(200005, 200100400, [1425, 325], True),   # Unpleasant Aldore Soldier
        _npc(200006, 200105410, [1345, 515], True),   # Brave Youth
        _npc(200007, 200105700, [1395, 555], True),   # Youth's Grandmother
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 1, wait=False)
    script.face(200007, 1)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 8):
        script.say(idx)

    # Pan to west path where Aldore soldiers threaten boy & grandmother
    script.window(False, force=True)
    script.music("la304_dungeon_tower1.acb")
    script.camera(1364, 626, 0)
    script.pause(12)
    script.window(True, force=True)
    for idx in range(8, 12):
        script.say(idx)

    # Pan back to Duke, Lexa, Merald
    script.window(False, force=True)
    script.camera(378, 626, 0)
    script.pause(10)
    script.window(True, force=True)
    for idx in range(12, 17):
        script.say(idx)

    # Pan to giant tree above the soldiers
    script.window(False, force=True)
    script.camera(2350, 626, 0)
    script.pause(10)
    script.window(True, force=True)
    script.say(17)
    script.say(18)

    # Pan back to trio to plan the cut
    script.window(False, force=True)
    script.camera(378, 626, 0)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200001, 3)
    script.pause(10)
    script.window(True, force=True)
    for idx in range(19, 28):
        script.say(idx)

    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 4,
        "start_position": [4, 6, 10],
        "dimensions": [48, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(48)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 28 verbatim English pages visually transcribed from McR0XKEeMjs:406.375-535.625.",
            "audio": "Verified PCM (0.9963): la302_dungeon_forest1.acb -> la304_dungeon_tower1.acb.",
            "map": "Shared 297801 room 4 (48x22) holding east clearing, west path, and big tree (3x 640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [east_tex, west_tex, tree_tex],
        "native": native,
        "status": "Individually authored 28-page You Are Quite Absurd scene (7800206). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "28 verified English pages transcribed verbatim from McR0XKEeMjs:406.375-535.625.",
            "actors": "Duke (100008400), Lexa (100012300), Merald (100012500), Aldore Soldiers (200100400), Brave Youth (200105410), Youth's Grandmother (200105700).",
            "audio": "la302_dungeon_forest1.acb -> la304_dungeon_tower1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_knockout_girl(value):
    """Fallen tree blocks the Aldore soldiers; Duke leads Lexa, Merald, and villagers toward Dragon's Village (7800208, room 5)."""
    import recreate_story_scenes as r

    mission = "7800208"
    source = "McR0XKEeMjs:535.625-611.625"
    lines = [
        (539.750, "Pompous Aldore Soldier", "Wh-what the!? Where did this tree come from!?"),
        (543.125, "Unpleasant Aldore Soldier", "Damn... Lucky peasants. Forget this, let's go."),
        (548.500, "Duke", "Are you two all right?"),
        (551.875, "Brave Youth", "Thank you! You're the one who saved us, right!?"),
        (555.500, "Duke", "Yes, but it's these two you need to thank."),
        (557.875, "Youth's Grandmother", "Thank you so much. I...I don't know how to repay you..."),
        (561.750, "Merald", "Don't thank me, ma'am. I was just following orders."),
        (565.250, "Lexa", "Oh, come now. Give yourself some credit."),
        (571.750, "Merald", "Rescue aside, we have important matters to discuss. Sir dragoon, we are looking for Dragon's Village."),
        (574.000, "Merald", "Would it be possible for you to take us there?"),
        (579.500, "Duke", "You just helped scare off some Aldore soldiers. I can't very well turn you down now."),
        (584.625, "Lexa", "What about the dancer you were looking for?"),
        (589.750, "Duke", "I'd like to make sure these two are safe first. Besides...there's a chance that Charie has already returned to the village during my absence."),
        (592.125, "Duke", "Please, follow me."),
    ]
    ids = {
        "Pompous Aldore Soldier": 200100400,
        "Unpleasant Aldore Soldier": 200100400,
        "Duke": 100008400,
        "Brave Youth": 200105410,
        "Youth's Grandmother": 200105700,
        "Merald": 100012500,
        "Lexa": 100012300,
    }
    dialogue = _dialogue(lines, ids)

    tree_tex = _tex(r, "data/events/art/7800208-fallen-tree.png", "scene_7800208_fallen_tree.png", source)
    objects = [_obj("fallen tree path", tree_tex, [0, 0, 640, 982], [58, 58])]

    actors = [
        _npc(200001, 200100400, [320, 290], True),    # Pompous Aldore Soldier
        _npc(200002, 200100400, [425, 290], True),    # Unpleasant Aldore Soldier
        _npc(200003, 200105410, [335, 680], True),    # Brave Youth
        _npc(200004, 200105700, [385, 705], True),    # Youth's Grandmother
        _npc(200005, 100008400, [295, 980], False),   # Duke
        _npc(200006, 100012500, [378, 995], False),   # Merald
        _npc(200007, 100012300, [455, 980], False),   # Lexa
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 360])
    script.music("la304_dungeon_tower1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.pause(15)

    # Soldiers react to fallen tree and retreat north
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 320, 90, 3, wait=False)
    script.move(200002, 425, 90, 3)
    script.visible(200001, False)
    script.visible(200002, False)

    # Pan south past the fallen trunk; Duke, Merald, and Lexa arrive
    script.music("la302_dungeon_forest1.acb")
    script.camera(378, 760, 1)
    script.visible(200005, True)
    script.visible(200006, True)
    script.visible(200007, True)
    script.move(200005, 295, 800, 2, wait=False)
    script.move(200006, 378, 845, 2, wait=False)
    script.move(200007, 455, 815, 2)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 1, wait=False)
    script.face(200006, 1, wait=False)
    script.face(200007, 1)
    script.window(True, force=True)
    for idx in range(2, 14):
        script.say(idx)

    # Everyone heads south toward Dragon's Village
    script.window(False, force=True)
    script.move(200005, 295, 1020, 2, wait=False)
    script.move(200006, 378, 1020, 2, wait=False)
    script.move(200007, 455, 1020, 2, wait=False)
    script.move(200003, 335, 1020, 2, wait=False)
    script.move(200004, 385, 1020, 2)
    for eid in (200003, 200004, 200005, 200006, 200007):
        script.visible(eid, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 5,
        "start_position": [5, 6, 6],
        "dimensions": [14, 20],
        "camera_origin": [58, 58],
        "camera_target": [378, 360],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(20) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 14 verbatim English pages visually transcribed from McR0XKEeMjs:535.625-611.625.",
            "audio": "Verified PCM (0.9945): la304_dungeon_tower1.acb -> la302_dungeon_forest1.acb.",
            "map": "Shared 297801 room 5 (14x20) holding stitched fallen-tree forest path (640x982).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [tree_tex],
        "native": native,
        "status": "Individually authored 14-page Knockout Girl scene (7800208). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "14 verified English pages transcribed verbatim from McR0XKEeMjs:535.625-611.625.",
            "actors": "Aldore Soldiers (200100400), Brave Youth (200105410), Youth's Grandmother (200105700), Duke (100008400), Merald (100012500), Lexa (100012300).",
            "audio": "la304_dungeon_tower1.acb -> la302_dungeon_forest1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_dragonscale_flower(value):
    """Charie leaves Dragon's Village to pick dragonscale flowers, encounters Elbis by the river, faints, and Nichol arrives (7800301, room 6)."""
    import recreate_story_scenes as r

    mission = "7800301"
    source = "McR0XKEeMjs:611.625-730.5"
    lines = [
        (614.250, "Olif", "Are you really going to look for the dragonscale flower?"),
        (619.000, "Charie", "Of course! I like to always have a few in the event somebody gets sick. They are well-known for alleviating high fevers."),
        (623.000, "Olif", "Still, I am worried about you going out on your own..."),
        (626.750, "Charie", "Olif, I really need to do this! Please! You, Duke...and even Mystea all go above and beyond your roles."),
        (630.125, "Charie", "All I do is practice my dancing every day... I want to do more to help the village!"),
        (633.750, "Charie", "I promise to only use the safe paths. Don't worry, Olif! It won't be as dangerous as you think!"),
        (637.250, "Olif", "Well...it seems you have given this a lot of thought. I suppose it will be all right..."),
        (640.125, "Charie", "Thank you, Olif!"),
        (644.125, "Charie", "I promise there's nothing to worry about! Everybody knows that monsters never appear near the water where the flower blooms!"),
        (647.875, "Charie", "I'll be back before you know it!"),
        (652.875, "Olif", "Be careful of monsters along the way! And, don't go following after any strangers you meet out there!"),
        (655.250, "Charie", "Okay!"),
        (666.625, "Charie", "That was farther than I thought!"),
        (671.000, "Charie", "Let's see... The flowers are supposed to bloom near the water's edge."),
        (673.875, "???", "GERONIMOOOO!!!"),
        (679.250, "Charie", "Wh-what was that!? Did...a person just fall from the sky!?"),
        (687.875, "Elbis", "All right! Not a scratch on me! And, from that height as well! These muscles of mine are even tougher than I thought!"),
        (696.625, "Elbis", "That was nothing compared to one of the Madam's punches. I suppose I also had the water to soften the fall though."),
        (699.500, "Elbis", "Hm?"),
        (706.125, "Elbis", "Well, hello there miss. I seem to have gotten a little lost. Might you be able to point me in the direction of the nearest village?"),
        (709.750, "Charie", "A-AHHH!!! A naked man!!!"),
        (713.000, "Elbis", "Miss? Miss! Are you all right!?"),
        (714.875, "???", "Stop right there!"),
        (721.250, "???", "What are you doing to that poor girl!?"),
        (723.750, "Elbis", "Hm...? And, who might you be?"),
    ]
    ids = {
        "Olif": 100008600,
        "Charie": 100008700,
        "???": 100012400,
        "Elbis": 100012400,
        "Nichol": 100000410,
    }
    dialogue = _dialogue(lines, ids)
    dialogue[22]["actor_npc_id"] = "100000410"
    dialogue[23]["actor_npc_id"] = "100000410"

    house_tex = _tex(r, "data/events/art/7800301-house.png", "scene_7800301_house.png", source)
    river_tex = _tex(r, "data/events/art/7800301-riverbank.png", "scene_7800301_riverbank.png", source)
    objects = [
        _obj("dragon village house", house_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("waterfall riverbank", river_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100008600, [378, 435], True),     # Olif (house)
        _npc(200002, 100008700, [378, 540], True),     # Charie (house -> riverbank)
        _npc(200003, 100012400, [1455, 510], False),   # Elbis (riverbank)
        _npc(200004, 100000410, [1364, 780], False),   # Nichol (riverbank, 64x64!)
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la308_dungeon_way1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(15)

    # Olif and Charie talk inside Dragon's Village house
    script.window(True, force=True)
    for idx in range(0, 9):
        script.say(idx)
    script.window(False, force=True)
    script.move(200002, 378, 650, 2)
    script.face(200002, 1)
    script.window(True, force=True)
    for idx in range(9, 12):
        script.say(idx)
    script.window(False, force=True)
    script.move(200002, 260, 680, 2)
    script.visible(200002, False)

    # Transition to waterfall riverbank
    script.add(14, FADE_OUT, wait=True)
    script.move(200002, 1320, 520, 0)
    script.visible(200002, True)
    script.face(200002, 0)
    script.camera(1364, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.pause(12)
    script.window(True, force=True)
    script.say(12)
    script.say(13)
    script.face(200002, 1)
    script.say(14)
    script.say(15)

    # Elbis climbs onto the riverbank
    script.window(False, force=True)
    script.visible(200003, True)
    script.face(200003, 0, wait=False)
    script.face(200002, 3)
    script.pause(10)
    script.window(True, force=True)
    script.say(16)
    script.say(17)
    script.face(200003, 2)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)

    # Elbis approaches fainted Charie; Nichol steps in from south
    script.window(False, force=True)
    script.move(200003, 1390, 520, 2)
    script.window(True, force=True)
    script.say(22)
    script.window(False, force=True)
    script.visible(200004, True)
    script.move(200004, 1364, 640, 2)
    script.face(200004, 1, wait=False)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(23)
    script.say(24)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 6,
        "start_position": [6, 6, 10],
        "dimensions": [32, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 25 verbatim English pages visually transcribed from McR0XKEeMjs:611.625-730.5.",
            "audio": "Verified PCM (0.9995): la308_dungeon_way1.acb.",
            "map": "Shared 297801 room 6 (32x22) holding Dragon's Village house (640x1136) and riverbank (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [house_tex, river_tex],
        "native": native,
        "status": "Individually authored 25-page Dragonscale Flower scene (7800301). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "25 verified English pages transcribed verbatim from McR0XKEeMjs:611.625-730.5.",
            "actors": "Olif (100008600), Charie (100008700), Elbis (100012400), Nichol (100000410, 64x64).",
            "audio": "la308_dungeon_way1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_where_destinies_intersect_2(value):
    """Elbis, Nichol, and Charie clear up the misunderstanding and decide to travel together (7800307, room 7)."""
    import recreate_story_scenes as r

    mission = "7800307"
    source = "McR0XKEeMjs:730.5-881.75"
    lines = [
        (735.875, "Elbis", "You...aren't an Aldore soldier, are you? And, don't bother trying to lie. It won't go well for you if you do."),
        (740.500, "???", "No, I can assure you I am not an Aldore soldier."),
        (744.000, "Elbis", "Oh, you're not? Then we have no reason to fight."),
        (749.750, "???", "Do you always believe others so easily? That aside... Were you trying to attack that girl?"),
        (754.875, "Elbis", "Of course I wasn't. I was just trying to escape from a group of soldiers and jumped from the cliff up there. And, now I'm here."),
        (760.875, "???", "You jumped...from the cliff? Wha... No, never mind. Why aren't you wearing a shirt?"),
        (769.750, "Elbis", "The rapids looked pretty rough from up there. I figured it'd be easier to swim this way. Besides, I didn't want to tear my steward uniform."),
        (775.000, "???", "That's all a bit much to take your word for. Still...strangely enough, you seem trustworthy."),
        (779.250, "Elbis", "I'm sure that the little miss here can clear everything up as soon as she wakes up."),
        (784.250, "???", "If you still have your shirt, perhaps you should put it on to avoid any more misunderstandings."),
        (787.750, "Elbis", "Maybe you're right. We wouldn't want this one passing out again. Good call."),
        (797.750, "Charie", "Wha...? What happened...? Who...are you?"),
        (802.625, "???", "My name is Nichol. I heard a scream and came to investigate. That's when I found..."),
        (805.250, "Elbis", "Elbis., little miss. Would you mind explaining my innocence to Nichol here?"),
        (808.875, "Charie", "Your innocence?"),
        (815.375, "Nichol", "Would you please explain what you're doing out here, and why I found a half-naked man standing over your unconscious body?"),
        (821.500, "Charie", "Oh, well...my name is Charie. I was looking for dragonscale flowers when a man dropped from the sky. He was...naked!"),
        (827.375, "Elbis", "It appears that I startled you. Allow me to make amends by assisting you in your search for these flowers."),
        (830.000, "Charie", "Really!? Thank you! Everyone in Dragon's Village will be so happy!"),
        (839.500, "Elbis", "Dragon's Village!? It must be my lucky day! When we're finished looking for flowers, would you mind showing me the way to your village!?"),
        (843.500, "Charie", "Of course! And, I'm sorry for fainting like that. I'm so embarrassed."),
        (848.375, "Elbis", "Don't worry about it! A girl your age is better off holding on to her innocence!"),
        (853.750, "Nichol", "I think I'm beginning to understand the situation. It appears I was mistaken.I apologize for doubting you, Elbis."),
        (858.375, "Elbis", "Don't sweat it! Hey Nichol, why don't you come with us? It's your choice, of course."),
        (863.750, "Elbis", "I respect a man who can admit when he was wrong. And, that noggin of yours may come in handy. What do you say?"),
        (868.625, "Nichol", "Well...it's better than wandering aimlessly. And, if there's a village nearby, it'll help me get my bearings. If you'll have me along, I'd be glad join you."),
        (877.125, "Elbis", "It's settled then! Having comrades to share your adventures with is the best, isn't it!? This is going to be blast!"),
    ]
    ids = {
        "Elbis": 100012400,
        "???": 100000410,
        "Nichol": 100000410,
        "Charie": 100008700,
    }
    dialogue = _dialogue(lines, ids)

    river_tex = _tex(r, "data/events/art/7800301-riverbank.png", "scene_7800301_riverbank.png", source)
    objects = [_obj("waterfall riverbank", river_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012400, [405, 515], True),    # Elbis
        _npc(200002, 100000410, [378, 635], True),    # Nichol (64x64)
        _npc(200003, 100008700, [330, 520], True),    # Charie
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la308_dungeon_way1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 3)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 11):
        script.say(idx)

    # Elbis steps back to put his uniform on; Charie wakes up
    script.window(False, force=True)
    script.move(200001, 455, 480, 2)
    script.pause(15)
    script.move(200001, 415, 505, 2)
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 3)
    script.window(True, force=True)
    for idx in range(11, 27):
        script.say(idx)

    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 7,
        "start_position": [7, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 27 verbatim English pages visually transcribed from McR0XKEeMjs:730.5-881.75.",
            "audio": "Verified from F_MISSION_MST/F_RESOURCE_MAP_MST (400308): la308_dungeon_way1.acb.",
            "map": "Shared 297801 room 7 (14x22) reusing waterfall riverbank (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [river_tex],
        "native": native,
        "status": "Individually authored 27-page Where Destinies Intersect - II scene (7800307). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "27 verified English pages transcribed verbatim from McR0XKEeMjs:730.5-881.75.",
            "actors": "Elbis (100012400), Nichol (100000410, 64x64), Charie (100008700).",
            "audio": "la308_dungeon_way1.acb (resource 400308).",
        },
    }
    return _commit(r, mission, fields)


def native_mysterious_but_able(value):
    """Charie approaches a dragonscale flower that turns out to be a giant flora monster (7800401, room 8)."""
    import recreate_story_scenes as r

    mission = "7800401"
    source = "McR0XKEeMjs:881.75-933.375"
    lines = [
        (884.125, "Nichol", "Hm...? Is that flower..."),
        (888.500, "Charie", "Yes, that's it! A dragonscale flower!"),
        (891.000, "Nichol", "Charie! Don't touch it!"),
        (892.750, "Charie", "What?"),
        (896.375, "Charie", "AHH!!!"),
        (904.000, "Elbis", "How dare you! This monster was just pretending to be a flower!? Charie! Hold on! We're coming!"),
        (913.625, "Nichol", "(That looks like a dangerous subspecies of flora from Lapis! In which case...)"),
        (917.625, "Nichol", "Elbis! Watch out for the vines! They're poisonous!"),
        (920.375, "Nichol", "Attack it after it sprays its poison!"),
        (928.750, "Elbis", "Right! Dodge the gunk, then feed it my sword! Even I can remember that!"),
    ]
    ids = {
        "Nichol": 100000410,
        "Charie": 100008700,
        "Elbis": 100012400,
    }
    dialogue = _dialogue(lines, ids)

    shore_tex = _tex(r, "data/events/art/7800401-flower-shore.png", "scene_7800401_flower_shore.png", source)
    objects = [_obj("waterfall flower shore", shore_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100000410, [410, 610], True),   # Nichol (64x64)
        _npc(200002, 100008700, [495, 550], True),   # Charie
        _npc(200003, 100012400, [520, 640], True),   # Elbis
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 1)
    script.pause(15)

    script.window(True, force=True)
    script.say(0)
    # Charie runs excitedly toward the purple flower near the water's edge
    script.window(False, force=True)
    script.move(200002, 415, 420, 2)
    script.face(200002, 2)
    script.window(True, force=True)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 410, 500, 3)
    script.face(200001, 1)
    script.window(True, force=True)
    script.say(2)
    script.face(200002, 0)
    script.say(3)
    script.say(4)

    # Elbis and Nichol take battle stances facing the monster
    script.window(False, force=True)
    script.move(200002, 420, 330, 3, wait=False)
    script.move(200003, 355, 575, 3, wait=False)
    script.move(200001, 430, 600, 3)
    script.face(200003, 1, wait=False)
    script.face(200001, 1)
    script.window(True, force=True)
    for idx in range(5, 10):
        script.say(idx)

    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 8,
        "start_position": [8, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 10 verbatim English pages visually transcribed from McR0XKEeMjs:881.75-933.375.",
            "audio": "Verified PCM (0.9942): la305_dungeon_grass1.acb.",
            "map": "Shared 297801 room 8 (14x22) holding waterfall flower shore (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [shore_tex],
        "native": native,
        "status": "Individually authored 10-page Mysterious, But Able scene (7800401). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "10 verified English pages transcribed verbatim from McR0XKEeMjs:881.75-933.375.",
            "actors": "Nichol (100000410, 64x64), Charie (100008700), Elbis (100012400).",
            "audio": "la305_dungeon_grass1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_decisions_and_knowledge(value):
    """After defeating the flora monster, Charie thanks Elbis and Nichol and they resume their search (7800405, room 9)."""
    import recreate_story_scenes as r

    mission = "7800405"
    source = "McR0XKEeMjs:933.375-976.125"
    lines = [
        (943.625, "Elbis", "Tactician indeed. Thanks to your combat advice, that was even easier than I thought it would be."),
        (951.000, "Nichol", "I'm familiar with a similar monster. That's the only reason I knew its weakness. You did all the heavy work."),
        (956.750, "Charie", "Thank you! You two saved me..."),
        (967.625, "Elbis", "I don't sense any other monsters lurking around. Looks like that was the last of 'em. Now, let's find that flower of yours."),
        (972.625, "Charie", "Okay!"),
    ]
    ids = {
        "Elbis": 100012400,
        "Nichol": 100000410,
        "Charie": 100008700,
    }
    dialogue = _dialogue(lines, ids)

    shore_tex = _tex(r, "data/events/art/7800401-flower-shore.png", "scene_7800401_flower_shore.png", source)
    objects = [_obj("waterfall flower shore", shore_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012400, [355, 575], True),   # Elbis
        _npc(200002, 100000410, [430, 600], True),   # Nichol (64x64)
        _npc(200003, 100008700, [420, 325], True),   # Charie
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 0)
    script.pause(15)

    script.window(True, force=True)
    script.say(0)
    script.say(1)
    # Charie runs down to thank Elbis and Nichol
    script.window(False, force=True)
    script.move(200003, 395, 495, 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 9,
        "start_position": [9, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 5 verbatim English pages visually transcribed from McR0XKEeMjs:933.375-976.125.",
            "audio": "Verified PCM (0.9995): la305_dungeon_grass1.acb.",
            "map": "Shared 297801 room 9 (14x22) reusing waterfall flower shore (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [shore_tex],
        "native": native,
        "status": "Individually authored 5-page Decisions and Knowledge scene (7800405). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "5 verified English pages transcribed verbatim from McR0XKEeMjs:933.375-976.125.",
            "actors": "Elbis (100012400), Nichol (100000410, 64x64), Charie (100008700).",
            "audio": "la305_dungeon_grass1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)
