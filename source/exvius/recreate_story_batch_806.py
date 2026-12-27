"""Individually authored native story scenes for Season 2 Story Event 806 (Lion of the Mysterious Woods, Part 1).

Covers the first 10 scenes (`8060101`, `8060107`, `8060201`, `8060206`, `8060208`,
`8060301`, `8060307`, `8060401`, `8060407`, `8060501`) on shared map `298201` using `room_id` 0..9.
Script master IDs and versions match surviving Exvius masters (`bundle_summary.json` `resource_versions`).
"""
import hashlib
import json

SCENE_FILES = {
    "8060101": ("398060101", "806010101", 7),
    "8060107": ("398060102", "806010102", 8),
    "8060201": ("398060201", "806020101", 6),
    "8060206": ("398060202", "806020102", 4),
    "8060208": ("398060203", "806020103", 4),
    "8060301": ("398060301", "806030101", 4),
    "8060307": ("398060302", "806030102", 5),
    "8060401": ("398060401", "806040101", 6),
    "8060407": ("398060402", "806040102", 1),
    "8060501": ("398060501", "806050101", 1),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100015700: [58, 116, 23, 52, 58, 116, 186],  # Elephim (58:116,16,4,0)
    100015800: [58, 116, 23, 52, 58, 116, 186],  # Leopold Lion (58:116,16,4,0)
    100015810: [58, 116, 23, 52, 58, 116, 186],  # Leopold Human (58:116,16,4,0)
    100016000: [58, 116, 23, 52, 58, 116, 186],  # Forelsket (58:116,16,4,0)
}


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "8060101":
        return native_the_lions_tale(value)
    if mission == "8060107":
        return native_the_beautiful_mage(value)
    if mission == "8060201":
        return native_the_lonely_sprite(value)
    if mission == "8060206":
        return native_spring_of_the_fairies(value)
    if mission == "8060208":
        return native_the_fairys_guidance(value)
    if mission == "8060301":
        return native_the_fairy_queen(value)
    if mission == "8060307":
        return native_problem_child(value)
    if mission == "8060401":
        return native_unlock_the_magic(value)
    if mission == "8060407":
        return native_polar_opposites(value)
    if mission == "8060501":
        return native_the_lost_elf(value)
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


PROVENANCE_REPORTS = {
    "data/events/art/8060101-house-interior.png": "build/release/beta/r56/scene-8060101-house-generated-art.json",
    "data/events/art/8060107-dark-forest-clearing.png": "build/release/beta/r56/scene-8060107-dark-forest-generated-art.json",
    "data/events/art/8060201-sunny-clearing.png": "build/release/beta/r56/scene-8060201-sunny-clearing-generated-art.json",
    "data/events/art/8060206-fairy-spring.png": "build/release/beta/r56/scene-8060206-fairy-spring-generated-art.json",
    "data/events/art/8060208-fairy-meadow.png": "build/release/beta/r56/scene-8060208-fairy-meadow-generated-art.json",
    "data/events/art/8060307-forest-trail.png": "build/release/beta/r56/scene-8060307-forest-trail-generated-art.json",
    "data/events/art/8060407-village-square.png": "build/release/beta/r56/scene-8060407-village-square-generated-art.json",
    "data/events/art/8060501-lush-woods.png": "build/release/beta/r56/scene-8060501-lush-woods-generated-art.json",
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
    parts = [
        {
            "rectangle": rect,
            "translation": translation,
            "scale_percent": 100,
            "layer": layer,
            "flip": 0,
        }
    ]
    if layer == 0 and rect == [0, 0, 640, 1136]:
        # Foreground canopy / lower wall occlusion strip at layer 4 so actors pass behind bottom framing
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


def _build_dialogue(lines, ids):
    return [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]) if name in ids and ids[name] is not None else None,
            "native_teller": True,
            "text": text,
        }
        for t, name, text in lines
    ]


def _commit(r, mission, fields):
    from plan_story_scenes import source_lock

    if "actors" in fields:
        seen = set()
        cleaned = []
        for a in fields["actors"]:
            if a is None:
                continue
            key = (a.get("name"), a.get("npc_id"))
            if key not in seen:
                seen.add(key)
                cleaned.append(a)
        fields["actors"] = cleaned

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_the_lions_tale(value):
    """Mother and Daughter in their wooden house starting the story of Mr. Lion (8060101, room 0)."""
    import recreate_story_scenes as r

    mission = "8060101"
    source = "wICf9BVZyr8:0.25-87.75"
    lines = [
        (8.500, "Daughter", "Mommy! It's time for a story! Tell me the story about Mr. Lion!"),
        (17.875, "Mother", "Again? Don't you want to listen to any other stories?"),
        (21.250, "Daughter", "Mr. Lion! Mr. Lion!"),
        (30.250, "Mother", "Okay, okay, fine. You really love this story, huh?"),
        (36.750, "Mother", "Now, where did we stop?"),
        (42.000, "Daughter", "Oh! At the part where the weird octopus was blocking the river!"),
        (49.000, "Daughter", "And then what happened next was..."),
        (54.750, "Mother", "Yes, that's the part. Don't say anymore! Let mommy take over from here."),
        (60.625, "Daughter", "Okay!"),
        (68.125, "Mother", "Are you ready? It's story time!"),
        (84.125, "Mother", "Now... Once upon a time, there lived a gallant swordsman..."),
    ]
    ids = {
        "Mother": 200101110,
        "Daughter": 200101500,
    }
    dialogue = _build_dialogue(lines, ids)

    house_tex = _tex(r, "data/events/art/8060101-house-interior.png", "scene_8060101_house.png", source)
    objects = [_obj("wooden house interior", house_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 200101110, [520, 420], False),  # Mother coming from stairs
        _npc(200002, 200101500, [378, 860], False),  # Daughter running up from bottom
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 626])
    script.music("la201_town_village.acb")
    script.pause(15)

    # Mother walks onto the red rug; Daughter runs up excitedly
    script.visible(200001, True)
    script.visible(200002, True)
    script.move(200001, 378, 540, 2, wait=False)
    script.move(200002, 378, 645, 3)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)

    # Daughter circles around Mother excitedly
    script.window(False, force=True)
    script.move(200002, 445, 610, 3)
    script.move(200002, 445, 540, 3)
    script.move(200002, 378, 645, 3)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(3)

    # Move up to the cushions on the red rug
    script.window(False, force=True)
    script.move(200002, 322, 620, 2, wait=False)
    script.move(200001, 434, 620, 2)
    script.face(200002, 0, wait=False)
    script.face(200001, 0)
    script.pause(10)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.say(6)
    script.face(200001, 2)
    script.say(7)
    script.face(200002, 3)
    script.say(8)
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.say(9)

    script.window(False, force=True)
    script.pause(20)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.window(True, force=True)
    script.say(10)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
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
            "dialogue": "All 11 verbatim English pages visually transcribed from wICf9BVZyr8:0.25-87.75.",
            "audio": "Verified PCM (0.837): la201_town_village.acb.",
            "map": "Shared 298201 room 0 (14x22) holding clean actor-free wooden house interior (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [house_tex],
        "native": native,
        "status": "Individually authored 11-page The Lion's Tale scene (8060101). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "11 verified English pages transcribed verbatim from wICf9BVZyr8:0.25-87.75.",
            "actors": "Mother (200101110), Daughter (200101500).",
            "audio": "la201_town_village.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_beautiful_mage(value):
    """Leopold meets the great mage Mediena in the dark forest and is turned into a frog (8060107, room 1)."""
    import recreate_story_scenes as r

    mission = "8060107"
    source = "wICf9BVZyr8:159.75-365.0"
    lines = [
        (174.750, "", "...and at the end of his long, long adventure, he reached the dark forest where the great mage Mediena dwelt."),
        (224.750, "", "There he met Mediena, the beautiful mage who could grant any wish."),
        (231.500, "Mediena", "What? Speak quickly, I'm busy."),
        (239.000, "Leopold", "Um... I'm a swordsman by the name of Leopold."),
        (244.750, "Leopold", "My master told me that if I asked you, you'd be able to help me become stronger."),
        (253.750, "Mediena", "Stronger... Hmm?"),
        (259.625, "Leopold", "Yes. Please!"),
        (264.750, "Mediena", "Hmph..."),
        (274.750, "Mediena", "...Hmm? Ahh... Okay..."),
        (281.500, "Leopold", "Um, excuse me...?"),
        (294.750, "Leopold", "Er, um... The truth is, my master is getting on in years, and he wants me to succeed him as the head of our school."),
        (307.250, "Mediena", "No, if I increase the power even further, the amount of mana required will also increase..."),
        (314.750, "Leopold", "Wait, are you listening?"),
        (322.500, "Leopold", "I wish to live up to his expectations, but the truth is...I'm nowhere near as talented with the sword."),
        (332.500, "Mediena", "...I see. The point is consecutive use. Blizzard is the base... If I compact everything further to a point..."),
        (336.500, "Leopold", "That's why I..."),
        (343.500, "Mediena", "Oh, for goodness sake, you're too noisy."),
        (350.500, "Leopold", "Wha...?"),
        (354.750, "Mediena", "This isn't going to get anywhere... Let's go back."),
    ]
    ids = {
        "Leopold": 100015810,
        "Mediena": 100012700,
    }
    dialogue = _build_dialogue(lines, ids)

    dark_tex = _tex(r, "data/events/art/8060107-dark-forest-clearing.png", "scene_8060107_dark.png", source)
    objects = [_obj("dark forest clearing", dark_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100012700, [378, 415], True),   # Mediena standing in purple clearing
        _npc(200002, 100015810, [378, 760], False),  # Leopold (Human) entering from south
        _npc(200003, 100015850, [378, 585], False),  # Leopold (Toad) after transformation
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la322_dungeon_ghostship1.acb")
    script.face(200001, 0)
    script.pause(15)

    # Narrator intro + Leopold walks up to Mediena
    script.window(True, force=True)
    script.say(0)
    script.window(False, force=True)
    script.visible(200002, True)
    script.move(200002, 378, 585, 2)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)

    # Mediena gets distracted by her ice magic research
    script.face(200001, 1)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)

    # Mediena turns back annoyed and casts Toad on Leopold
    script.face(200001, 0)
    script.say(16)
    script.window(False, force=True)
    script.pause(8)
    script.visible(200002, False)
    script.visible(200003, True)
    script.face(200003, 1)
    script.pause(10)
    script.window(True, force=True)
    script.say(17)
    script.say(18)

    # Mediena walks north and disappears; frog Leopold looks around bewildered
    script.window(False, force=True)
    script.move(200001, 378, 250, 2)
    script.visible(200001, False)
    script.pause(15)
    script.face(200003, 2)
    script.pause(8)
    script.face(200003, 3)
    script.pause(8)
    script.face(200003, 0)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 1,
        "start_position": [1, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 19 verbatim English pages visually transcribed from wICf9BVZyr8:159.75-365.0.",
            "audio": "Verified PCM (0.7502): la322_dungeon_ghostship1.acb.",
            "map": "Shared 298201 room 1 (14x22) holding dark forest clearing (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Mediena", 100012700, source),
            _actor_meta("Leopold", 100015810, source),
            _actor_meta("Leopold (Toad)", 100015850, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [dark_tex],
        "native": native,
        "status": "Individually authored 19-page The Beautiful Mage scene (8060107). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "19 verified English pages transcribed verbatim from wICf9BVZyr8:159.75-365.0.",
            "actors": "Mediena (100012700), Leopold Human (100015810, 58x116), Leopold Toad (100015850).",
            "audio": "la322_dungeon_ghostship1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_lonely_sprite(value):
    """Frog Leopold wanders into a sunny forest clearing and meets Mim looking for Timothy (8060201, room 2)."""
    import recreate_story_scenes as r

    mission = "8060201"
    source = "wICf9BVZyr8:365.0-506.0"
    lines = [
        (368.500, "Leopold", "...Croak."),
        (374.875, "Leopold", "Croak..."),
        (381.875, "Leopold", "Croak, croak..."),
        (392.125, "Leopold", "Croak..."),
        (403.500, "", "At his wit's end, all Leopold the frog could do was to keep croaking."),
        (406.000, "", "Just then..."),
        (417.000, "???", "Hmm? Where did that frog come from?"),
        (423.875, "???", "You look so cute with that little hat!"),
        (431.750, "Leopold", "Croak. (My name is Leopold. I'm a swordsman.)"),
        (438.500, "???", "Heehee, you're funny!"),
        (445.000, "???", "Oh yeah, do you know if a fairy passed through here?"),
        (450.000, "Leopold", "Croak. (I'm sorry, I haven't seen one.)"),
        (456.875, "???", "Aw, that's too bad..."),
        (464.000, "???", "Ohhh, just where did that Timothy frolic off to this time?"),
        (470.375, "???", "Timothy is really mischievous. He's always up to no good without me around."),
        (479.375, "???", "What if I never find him again for the rest of my life? Timothy, you idiot..."),
        (489.625, "Leopold", "Croak. (Don't cry. It's natural to feel uneasy when you're looking for someone by yourself.)"),
        (494.875, "Leopold", "Croak. (If you don't mind the company of a frog, I can look with you.)"),
        (500.875, "???", "Thanks. That would be a great help."),
        (509.000, "", "Even after being turned into a frog, kindhearted Leopold put his own plight aside..."),
    ]
    ids = {
        "Leopold": 100015850,
        "???": 100016200,
    }
    dialogue = _build_dialogue(lines, ids)

    dark_tex = _tex(r, "data/events/art/8060107-dark-forest-clearing.png", "scene_8060201_dark.png", source)
    sunny_tex = _tex(r, "data/events/art/8060201-sunny-clearing.png", "scene_8060201_sunny.png", source)
    objects = [
        _obj("dark forest clearing", dark_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("sunny forest clearing", sunny_tex, [0, 0, 640, 1136], [1044, 58]),
    ]
    actors = [
        _npc(200001, 100015850, [378, 585], True),    # Frog Leopold in dark clearing
        _npc(200002, 100015850, [1180, 585], False),  # Frog Leopold in sunny clearing
        _npc(200003, 100016200, [1620, 560], False),  # Mim (???) flying in from east
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 0)
    script.pause(15)
    script.window(True, force=True)
    script.say(0)

    # Fade to sunny clearing
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.camera(1364, 626, 0)
    script.visible(200001, False)
    script.visible(200002, True)
    script.face(200002, 3)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(10)

    # Frog Leopold hops around the clearing croaking
    script.move(200002, 1340, 585, 2)
    script.face(200002, 0)
    script.window(True, force=True)
    script.say(1)
    script.window(False, force=True)
    script.move(200002, 1410, 540, 2)
    script.face(200002, 2)
    script.window(True, force=True)
    script.say(2)
    script.window(False, force=True)
    script.move(200002, 1345, 580, 2)
    script.face(200002, 0)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)

    # Mim flies in from the east
    script.window(False, force=True)
    script.visible(200003, True)
    script.move(200003, 1430, 580, 3)
    script.face(200003, 2, wait=False)
    script.face(200002, 3)
    script.window(True, force=True)
    for idx in range(6, 19):
        script.say(idx)

    script.window(False, force=True)
    script.pause(10)
    script.window(True, force=True)
    script.say(19)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 2,
        "start_position": [2, 6, 10],
        "dimensions": [32, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 20 verbatim English pages visually transcribed from wICf9BVZyr8:365.0-506.0.",
            "audio": "Verified PCM (0.8029): la303_dungeon_cave1.acb.",
            "map": "Shared 298201 room 2 (32x22) holding dark clearing and sunny forest clearing (640x1136 each).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Leopold", 100015850, source),
            _actor_meta("Mim", 100016200, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [dark_tex, sunny_tex],
        "native": native,
        "status": "Individually authored 20-page The Lonely Sprite scene (8060201). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "20 verified English pages transcribed verbatim from wICf9BVZyr8:365.0-506.0.",
            "actors": "Leopold Toad (100015850), Mim (100016200).",
            "audio": "la303_dungeon_cave1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_spring_of_the_fairies(value):
    """Mim and frog Leopold meet the Water Spirit at the lake and rescue Timothy (8060206, room 3)."""
    import recreate_story_scenes as r

    mission = "8060206"
    source = "wICf9BVZyr8:630.0-820.0"
    lines = [
        (631.000, "", "Beside the lake was a water spirit splashing about."),
        (637.875, "Mim", "Hello, spirit! Hey, have you seen Timothy around?"),
        (642.000, "Water Spirit", "This Timothy you speak of... is he perhaps..."),
        (647.875, "Water Spirit", "A small, cheeky, and extremely noisy fairy?"),
        (655.375, "Mim", "Yes, that's him! That's the fairy we're looking for!"),
        (661.250, "Water Spirit", "I've seen him, all right. He's at the bottom of the lake, if you want him."),
        (666.000, "Mim", "What!? Wh-why is he there!?"),
        (676.375, "Water Spirit", "He just made me so mad, pulling all those pranks in my territory even after I warned him not to. So I sank him."),
        (681.125, "Water Spirit", "I gave him a bubble so he could breathe, but I don't know how long it'll last."),
        (690.500, "Water Spirit", "It's already been a day, and he hasn't reappeared yet. Can fairies even swim? Hehehe..."),
        (695.875, "Mim", "No... Timothy! What should I do?"),
        (700.125, "Leopold", "Croak! (I will go save him!)"),
        (709.750, "Tim", "Lucky me! I made it back!"),
        (713.500, "Mim", "Timothy! Are you all right?"),
        (720.000, "Tim", "Yeah, this strange frog helped me."),
        (728.875, "Leopold", "Croak croak. (I'm glad you're okay.)"),
        (732.250, "Tim", "It was my first time seeing the bottom of the lake, since I can't swim!"),
        (740.250, "Tim", "I wouldn't want to stay there forever, but it was kinda fun! Thanks, spirit!"),
        (746.125, "Water Spirit", "What? That was supposed to be punishment..."),
        (752.875, "Mim", "Timothy! You should go and apologize to the spirit!"),
        (758.375, "Mim", "And to the frog swordsman for saving you! And to me for making me worried you'd gotten lost!"),
        (762.625, "Tim", "Hehe, sorry, sorry!"),
        (770.875, "Tim", "But you were the one who got lost first, Mim. I found myself all alone before I even realized it!"),
        (776.500, "Mim", "That's because you're always going off by yourself without thinking!"),
        (781.875, "Mim", "But no matter how far you go, I'll always go look for you."),
        (788.000, "Mim", "Frog swordsman, thanks for finding Timothy with me!"),
        (791.375, "Mim", "To repay you, we'll take you to our queen!"),
        (797.875, "Mim", "I'm sure the queen will know of a way to break that spell on you!"),
        (803.750, "Leopold", "Croak. (Wow, really? Lead the way, then!)"),
        (812.250, "Water Spirit", "Come back soon, cheeky fairy. I'll sink you to the bottom of the lake again anytime you want."),
        (816.000, "Tim", "Sure! I'll come again!"),
        (824.500, "", "Leopold the frog was led away from the lake by the little fairies."),
    ]
    ids = {
        "Mim": 100016200,
        "Leopold": 100015850,
        "Tim": 100016100,
        "Water Spirit": None,
    }
    dialogue = _build_dialogue(lines, ids)

    spring_tex = _tex(r, "data/events/art/8060206-fairy-spring.png", "scene_8060206_spring.png", source)
    objects = [_obj("spring of the fairies", spring_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100016200, [335, 620], True),   # Mim on mossy shore
        _npc(200002, 100015850, [425, 635], True),   # Frog Leopold on mossy shore
        _npc(200003, 100016100, [390, 500], False),  # Tim rescued from the lake
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 12):
        script.say(idx)

    # Frog Leopold dives into the lake and rescues Timothy
    script.window(False, force=True)
    script.move(200002, 390, 500, 3)
    script.visible(200002, False)
    script.pause(25)
    script.visible(200003, True)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(12)
    script.say(13)

    # Timothy flies down to Mim; Frog Leopold hops back onto shore
    script.window(False, force=True)
    script.move(200003, 410, 620, 2)
    script.face(200003, 2, wait=False)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(14)
    script.window(False, force=True)
    script.visible(200002, True)
    script.move(200002, 410, 560, 2)
    script.face(200002, 0)
    script.window(True, force=True)
    for idx in range(15, 25):
        script.say(idx)

    # Mim turns to Leopold to offer taking him to their queen
    script.face(200001, 1, wait=False)
    script.face(200003, 1)
    for idx in range(25, 31):
        script.say(idx)

    # All three walk south away from the lake
    script.window(False, force=True)
    script.move(200001, 335, 860, 2, wait=False)
    script.move(200003, 410, 860, 2, wait=False)
    script.move(200002, 378, 840, 2)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, False)
    script.window(True, force=True)
    script.say(31)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 3,
        "start_position": [3, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 32 verbatim English pages visually transcribed from wICf9BVZyr8:630.0-820.0.",
            "audio": "Verified PCM (0.7959): la305_dungeon_grass1.acb.",
            "map": "Shared 298201 room 3 (14x22) holding Spring of the Fairies lake backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Mim", 100016200, source),
            _actor_meta("Leopold", 100015850, source),
            _actor_meta("Tim", 100016100, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [spring_tex],
        "native": native,
        "status": "Individually authored 32-page Spring of the Fairies scene (8060206). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "32 verified English pages transcribed verbatim from wICf9BVZyr8:630.0-820.0.",
            "actors": "Mim (100016200), Leopold Toad (100015850), Tim (100016100); Water Spirit integrated in lake backdrop.",
            "audio": "la305_dungeon_grass1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_fairys_guidance(value):
    """Mim and Timothy introduce frog Leopold to Fairy Queen Elephim (8060208, room 4)."""
    import recreate_story_scenes as r

    mission = "8060208"
    source = "wICf9BVZyr8:860.0-960.0"
    lines = [
        (870.500, "Elephim", "Hello, Mim. I see you've found Timothy."),
        (874.000, "Mim", "Yeah! And Leopold here helped me!"),
        (879.375, "Elephim", "Is that right? Well, thank you for helping, Leopold."),
        (886.500, "Elephim", "Your form... That's not your real form, is it?"),
        (889.000, "Leopold", "Croak. (Yes, you see...)"),
        (898.500, "", "Leopold the frog croaked about the tale of his transformation."),
        (907.625, "Elephim", "Oh dear! It was Mediena who did such a thing to you?"),
        (911.000, "Elephim", "Turning a visitor who had come from afar into a frog..."),
        (915.625, "Leopold", "Croak. (I may have been rude to her first, I think.)"),
        (921.000, "Elephim", "But how would you know that if she never told you?"),
        (927.375, "Elephim", "Oh, that Mediena! I'm always telling her to be nicer to others..."),
        (933.250, "Elephim", "Let me go with you to ask her to return you to your original form."),
        (939.000, "Elephim", "Mim, Timothy, take care of things while I'm gone."),
        (941.750, "Mim", "Okay!"),
        (948.250, "Tim", "You guys be careful too! Don't be tricked by bad people when you're out there!"),
        (951.125, "Tim", "Both of you can be a little dense, you know!"),
        (955.125, "Mim", "Stop it, Timothy!"),
    ]
    ids = {
        "Elephim": 100015700,
        "Mim": 100016200,
        "Tim": 100016100,
        "Leopold": 100015850,
    }
    dialogue = _build_dialogue(lines, ids)

    meadow_tex = _tex(r, "data/events/art/8060208-fairy-meadow.png", "scene_8060208_meadow.png", source)
    objects = [_obj("fairy queen meadow", meadow_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015700, [378, 175], True),  # Elephim descending from top of meadow
        _npc(200002, 100016100, [315, 515], True),  # Tim left
        _npc(200003, 100016200, [440, 515], True),  # Mim right
        _npc(200004, 100015850, [378, 565], True),  # Frog Leopold center
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la308_dungeon_way1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.pause(10)

    # Elephim glides south to greet them
    script.move(200001, 378, 365, 2)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Leopold hops forward slightly
    script.window(False, force=True)
    script.move(200004, 378, 515, 2)
    script.face(200004, 1)
    script.window(True, force=True)
    for idx in range(2, 14):
        script.say(idx)

    # Tim flies closer to Elephim to warn them
    script.window(False, force=True)
    script.move(200002, 315, 435, 2)
    script.face(200002, 3)
    script.window(True, force=True)
    script.say(14)
    script.say(15)
    script.face(200003, 2)
    script.say(16)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 4,
        "start_position": [4, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from wICf9BVZyr8:860.0-960.0.",
            "audio": "Verified PCM (0.8094): la308_dungeon_way1.acb.",
            "map": "Shared 298201 room 4 (14x22) holding Fairy Queen's meadow (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [meadow_tex],
        "native": native,
        "status": "Individually authored 17-page The Fairy's Guidance scene (8060208). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "17 verified English pages transcribed verbatim from wICf9BVZyr8:860.0-960.0.",
            "actors": "Elephim (100015700, 58x116), Mim (100016200), Tim (100016100), Leopold Toad (100015850).",
            "audio": "la308_dungeon_way1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_fairy_queen(value):
    """Elephim brings frog Leopold to Mediena's glade; apprentice Magna turns him into a lion instead (8060301, room 5)."""
    import recreate_story_scenes as r

    mission = "8060301"
    source = "wICf9BVZyr8:1045.0-1235.0"
    lines = [
        (1052.500, "Elephim", "Mediena! It is I, Elephim."),
        (1056.750, "Elephim", "I have come to speak with you about something."),
        (1065.500, "", "It was a young boy who appeared in response to the queen's call."),
        (1077.875, "Magna", "Please tell me what your business is with Master Mediena."),
        (1090.000, "Elephim", "Well, Mediena turned this person here into a frog. Can you break the spell she cast?"),
        (1096.875, "Magna", "Oh, dear... I'm sorry. My master can be rather fickle in her behavior sometimes."),
        (1101.500, "Magna", "I know that spell too, and how to break it, of course."),
        (1107.000, "Magna", "Don't worry. I'll restore you to your original form right now."),
        (1120.000, "", "Magna chanted a spell, and lo and behold!"),
        (1130.000, "", "...To a form that was anything but his original."),
        (1147.125, "Magna", "...Heheh."),
        (1150.000, "Magna", "Ahahaha!"),
        (1158.000, "Magna", "Master arrogantly refused to teach me, but..."),
        (1163.500, "Magna", "...I secretly looked at the tome and made it work! Am I genius or what?"),
        (1168.500, "Magna", "So, how'd you like that? It's better than being a frog, right?"),
        (1180.000, "Leopold", "Well... that's true, I guess. It seems like a strong body, too..."),
        (1187.250, "Magna", "Ahaha! I'm glad you liked it! See ya later, you walking carpet!"),
        (1190.000, "Elephim", "Hold it."),
        (1196.625, "Magna", "Wha... I-I can't move!?"),
        (1201.500, "Elephim", "You said you would restore him to his original form just now."),
        (1207.375, "Elephim", "I would hate to doubt you, but...surely you weren't lying?"),
        (1212.200, "Magna", "I-I was lying, of course! Why would I want to help him with anything?"),
        (1220.000, "Elephim", "I see... Mediena is one to watch, but her apprentice looks to be quite the problem child himself."),
        (1226.000, "Elephim", "But I'm sure you've done some soul-searching and are ready to turn him back to normal now, right?"),
        (1230.000, "Magna", "I-I don't know how!"),
        (1236.000, "Elephim", "Oh dear. Somehow I find that hard to believe."),
    ]
    ids = {
        "Elephim": 100015700,
        "Magna": 100015900,
        "Leopold": 100015800,
    }
    dialogue = _build_dialogue(lines, ids)

    dark_tex = _tex(r, "data/events/art/8060107-dark-forest-clearing.png", "scene_8060301_dark.png", source)
    objects = [_obj("dark forest clearing", dark_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015700, [330, 590], True),   # Elephim in dark clearing
        _npc(200002, 100015850, [420, 605], True),   # Frog Leopold
        _npc(200003, 100015900, [378, 280], False),  # Magna entering from north
        _npc(200004, 100015800, [420, 585], False),  # Lion Leopold after spell
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Magna walks into the clearing from the north
    script.window(False, force=True)
    script.visible(200003, True)
    script.move(200003, 378, 435, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    for idx in range(2, 8):
        script.say(idx)

    # Magna walks up to frog Leopold and transforms him into a lion!
    script.window(False, force=True)
    script.move(200003, 420, 510, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(8)
    script.window(False, force=True)
    script.pause(10)
    script.visible(200002, False)
    script.visible(200004, True)
    script.face(200004, 1)
    script.pause(10)
    script.window(True, force=True)
    script.say(9)

    # Magna steps back laughing
    script.window(False, force=True)
    script.move(200003, 420, 440, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    for idx in range(10, 17):
        script.say(idx)

    # Magna turns to leave; Elephim freezes him in place (music shifts to tense track)
    script.window(False, force=True)
    script.face(200003, 1)
    script.move(200003, 420, 395, 2)
    script.music("la319_dungeon_thunder_mountains1.acb")
    script.window(True, force=True)
    script.say(17)
    script.say(18)

    # Elephim floats up right beside Magna
    script.window(False, force=True)
    script.move(200001, 330, 395, 2)
    script.face(200001, 3, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    for idx in range(19, 26):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 5,
        "start_position": [5, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 26 verbatim English pages visually transcribed from wICf9BVZyr8:1045.0-1235.0.",
            "audio": "Verified PCM: la305_dungeon_grass1.acb (0.8442) -> la319_dungeon_thunder_mountains1.acb (0.7664).",
            "map": "Shared 298201 room 5 (14x22) holding dark forest clearing (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Elephim", 100015700, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Leopold (Toad)", 100015850, source),
            _actor_meta("Leopold", 100015800, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [dark_tex],
        "native": native,
        "status": "Individually authored 26-page The Fairy Queen scene (8060301). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "26 verified English pages transcribed verbatim from wICf9BVZyr8:1045.0-1235.0.",
            "actors": "Elephim (100015700, 58x116), Magna (100015900), Leopold Toad (100015850), Leopold Lion (100015800, 58x116).",
            "audio": "la305_dungeon_grass1.acb -> la319_dungeon_thunder_mountains1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_problem_child(value):
    """Mediena arrives, sends Magna and lion Leopold off to find a cure together (8060307, room 6)."""
    import recreate_story_scenes as r

    mission = "8060307"
    source = "wICf9BVZyr8:1238.0-1420.0"
    lines = [
        (1245.500, "Magna", "Ugh! I really don't know how! It was my first time casting the spell too! I don't know how to break it!"),
        (1250.500, "???", "Enough with the ruckus. What're you making so much noise about, Magna?"),
        (1253.000, "Mediena", "Ack!"),
        (1257.000, "Elephim", "Long time no see, Mediena."),
        (1263.000, "Mediena", "Yes, long time, Elephim... What do you want?"),
        (1267.875, "Magna", "M-master! This woman is bullying me!"),
        (1275.500, "Elephim", "That is hardly accurate. I was merely trying to teach him the importance of keeping promises."),
        (1280.500, "Mediena", "Well, that's great! He's quite the pain in the tush."),
        (1290.500, "Elephim", "Now then, apprentice. Please apologize to Leopold and revert him to his human form."),
        (1301.700, "Magna", "Master! You have to do something! I don't know how to break the spell!!"),
        (1310.500, "Mediena", "This lion morph spell can only be broken by its original caster."),
        (1315.500, "Magna", "B-but, the tome didn't mention anything about that..."),
        (1325.500, "Mediena", "The page with how to do that has gone missing. That's why I put it on the forbidden shelf. It's your fault for using it without permission."),
        (1333.000, "Mediena", "And you just had to go pick a fight with Elephim on top of that... Even your master can't save you now."),
        (1337.500, "Magna", "No! It was your fault for turning him into a frog in the first place!"),
        (1346.500, "Mediena", "My, my, now you're shifting the blame to me? You must be really bored to try to make an enemy of me as well."),
        (1353.000, "Magna", "Argh, okay, okay! I get it! I just have to find a way to cure him myself, right?"),
        (1357.875, "Magna", "I'll do it! I AM a genius mage after all!"),
        (1363.000, "Mediena", "Now, that sounds more like my apprentice."),
        (1368.000, "Mediena", "The spell to break it has to exist somewhere in this world. Good luck finding it!"),
        (1373.000, "Elephim", "An excellent choice! This time for sure, you must keep your promise."),
        (1380.500, "Elephim", "Go on, you two! May your journey to find the cure yield good results!"),
        (1394.750, "Magna", "Stop dawdling, lion-man!"),
        (1400.375, "Magna", "Let's hurry up and get this journey over and done with as quickly as possible."),
        (1407.375, "Leopold", "Wait... I'm still not used to this body yet. It feels so heavy."),
        (1413.375, "Magna", "You dullard... Whatever, just don't get in my way!"),
        (1423.000, "", "And thus, Leopold the lion and Magna the mage..."),
        (1433.000, "", "...Set off on their friendly journey together to look for a way to break the spell."),
    ]
    ids = {
        "Magna": 100015900,
        "???": 100012700,
        "Mediena": 100012700,
        "Elephim": 100015700,
        "Leopold": 100015800,
    }
    dialogue = _build_dialogue(lines, ids)

    dark_tex = _tex(r, "data/events/art/8060107-dark-forest-clearing.png", "scene_8060307_dark.png", source)
    trail_tex = _tex(r, "data/events/art/8060307-forest-trail.png", "scene_8060307_trail.png", source)
    objects = [
        _obj("dark forest clearing", dark_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("sunny forest trail", trail_tex, [0, 0, 640, 1136], [1044, 58]),
    ]
    actors = [
        _npc(200001, 100015700, [330, 395], True),    # Elephim in dark clearing
        _npc(200002, 100015900, [420, 395], True),    # Magna in dark clearing
        _npc(200003, 100015800, [420, 585], True),    # Lion Leopold in dark clearing
        _npc(200004, 100012700, [215, 395], False),   # Mediena entering from west
        _npc(200005, 100015900, [1450, 665], False),  # Magna on sunny forest trail
        _npc(200006, 100015800, [1270, 520], False),  # Lion Leopold trudging down trail
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 1)
    script.pause(10)

    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Mediena enters from the west
    script.window(False, force=True)
    script.visible(200004, True)
    script.move(200004, 245, 395, 2)
    script.face(200004, 3, wait=False)
    script.face(200001, 2)
    script.window(True, force=True)
    for idx in range(2, 8):
        script.say(idx)

    # Elephim floats above Magna
    script.window(False, force=True)
    script.move(200001, 420, 345, 2)
    script.face(200001, 0)
    script.window(True, force=True)
    for idx in range(8, 22):
        script.say(idx)

    # Transition to sunny forest trail
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.music("la102_event_gathering.acb")
    script.camera(1364, 626, 0)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200005, True)
    script.face(200005, 2)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(10)

    script.window(True, force=True)
    script.say(22)
    script.say(23)

    # Leopold trudges down the path to join Magna
    script.window(False, force=True)
    script.visible(200006, True)
    script.move(200006, 1280, 665, 2)
    script.face(200006, 3)
    script.window(True, force=True)
    script.say(24)
    script.say(25)

    # Both walk east off-screen
    script.window(False, force=True)
    script.move(200005, 1680, 665, 2, wait=False)
    script.move(200006, 1640, 665, 2)
    script.visible(200005, False)
    script.visible(200006, False)
    script.window(True, force=True)
    script.say(26)
    script.say(27)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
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
            "dialogue": "All 28 verbatim English pages visually transcribed from wICf9BVZyr8:1238.0-1433.0.",
            "audio": "Verified PCM: la305_dungeon_grass1.acb (0.8529) -> la102_event_gathering.acb (0.8409).",
            "map": "Shared 298201 room 6 (32x22) holding dark forest clearing and sunny forest trail (640x1136 each).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Elephim", 100015700, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Mediena", 100012700, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [dark_tex, trail_tex],
        "native": native,
        "status": "Individually authored 28-page Problem Child scene (8060307). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "28 verified English pages transcribed verbatim from wICf9BVZyr8:1238.0-1433.0.",
            "actors": "Elephim (100015700, 58x116), Magna (100015900), Leopold Lion (100015800, 58x116), Mediena (100012700).",
            "audio": "la305_dungeon_grass1.acb -> la102_event_gathering.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_unlock_the_magic(value):
    """Elephim and Mediena converse on the forest trail after sending Magna and Leopold off (8060401, room 7)."""
    import recreate_story_scenes as r

    mission = "8060401"
    source = "wICf9BVZyr8:1438.0-1558.0"
    lines = [
        (1439.000, "", "What could possibly go wrong?"),
        (1448.125, "Elephim", "Oh, I hope this works out..."),
        (1453.750, "Mediena", "Let's just wait and see. It's been a long time since something this interesting has happened."),
        (1461.125, "Elephim", "You shouldn't be so irresponsible. He is still your apprentice."),
        (1468.125, "Elephim", "And as for Leopold, why did you turn him into a frog in the first place?"),
        (1474.875, "Mediena", "He was going on and on about wanting his wish granted when I was busy."),
        (1478.375, "Mediena", "But after I was more or less done, he was already gone."),
        (1486.125, "Elephim", "My! It's not entirely your fault then."),
        (1490.875, "Elephim", "But next time, please explain what you are doing first, before turning people into frogs."),
        (1495.875, "Mediena", "I'll try, but I won't make any promises."),
        (1501.250, "Elephim", "You won't make any promises? Really?"),
        (1508.250, "Mediena", "No way. I'm not about to repeat the same mistake my apprentice made."),
        (1514.500, "Elephim", "Your apprentice sounds just like the old you."),
        (1520.875, "Mediena", "Yeah, let's not talk about the past. I've grown too, you know."),
        (1527.875, "Elephim", "Indeed. You are the only human in the world who keeps trying to challenge me."),
        (1536.625, "Mediena", "If you really feel that way, then fight me again already. I want to know how far I can go this time."),
        (1544.250, "Elephim", "No. There is no reason for me to fight you."),
        (1552.375, "Elephim", "Besides, I'm sorry, but I'm sure the outcome will be the same. I am the queen of fairies, after all."),
        (1557.000, "Mediena", "..."),
    ]
    ids = {
        "Elephim": 100015700,
        "Mediena": 100012700,
    }
    dialogue = _build_dialogue(lines, ids)

    trail_tex = _tex(r, "data/events/art/8060307-forest-trail.png", "scene_8060401_trail.png", source)
    objects = [_obj("sunny forest trail", trail_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015700, [130, 560], False),  # Elephim walking onto trail from west
        _npc(200002, 100012700, [110, 560], False),  # Mediena following from west
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.pause(10)

    script.window(True, force=True)
    script.say(0)
    script.window(False, force=True)

    # Elephim and Mediena walk onto the trail
    script.visible(200001, True)
    script.move(200001, 445, 580, 2, wait=False)
    script.pause(15)
    script.visible(200002, True)
    script.move(200002, 340, 560, 2)
    script.face(200001, 2, wait=False)
    script.face(200002, 3)

    script.window(True, force=True)
    for idx in range(1, 6):
        script.say(idx)
    script.face(200002, 0)
    for idx in range(6, 11):
        script.say(idx)
    script.face(200002, 3)
    for idx in range(11, 19):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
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
            "dialogue": "All 19 verbatim English pages visually transcribed from wICf9BVZyr8:1438.0-1558.0.",
            "audio": "Verified PCM (0.822): la302_dungeon_forest1.acb.",
            "map": "Shared 298201 room 7 (14x22) holding sunny forest trail (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [trail_tex],
        "native": native,
        "status": "Individually authored 19-page Unlock the Magic scene (8060401). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "19 verified English pages transcribed verbatim from wICf9BVZyr8:1438.0-1558.0.",
            "actors": "Elephim (100015700, 58x116), Mediena (100012700).",
            "audio": "la302_dungeon_forest1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_polar_opposites(value):
    """Leopold stops Magna from venting his magic on a village and they clash over their ideals (8060407, room 8)."""
    import recreate_story_scenes as r

    mission = "8060407"
    source = "wICf9BVZyr8:1676.0-1800.0"
    lines = [
        (1671.500, "", "Leopold the lion and Magna the mage visited many places,"),
        (1679.000, "", "but couldn't find a single clue about the cure they were seeking."),
        (1684.750, "Leopold", "We've come up dry here, too..."),
        (1691.625, "Magna", "We came all the way to the sticks because we heard there was a wise old man here..."),
        (1696.000, "Magna", "But he didn't know anything at all! That useless fellow!"),
        (1703.625, "Magna", "Who does he think I am? I'm the one set to surpass Mediena one day to become the world's greatest mage!"),
        (1712.750, "Leopold", "H-hey! What are you doing?"),
        (1719.000, "Magna", "Venting. This village didn't help me at all. It doesn't deserve to exist."),
        (1723.625, "Leopold", "You can't do that!"),
        (1730.000, "Magna", "Hey, watch it! I'll be scolded again if you get hit by another one of my spells!"),
        (1734.250, "Leopold", "Magna, you may be a powerful mage, but..."),
        (1743.375, "Leopold", "You should also be more respectful of the people around you! The day will come when you'll need help from another person, and..."),
        (1748.625, "Magna", "I don't need help from anyone. Or respect, for that matter."),
        (1752.000, "Magna", "People like you enjoy ingratiating yourself to those around you."),
        (1757.875, "Magna", "But that's also why you don't have any dreams of your own."),
        (1764.125, "Magna", '"Become stronger?" You really think you can grant a wish that\'s not for your own sake?'),
        (1772.750, "Leopold", "I...I'm sure I can! It definitely gives me more motivation than when I'm doing it only for myself!"),
        (1778.750, "Magna", "Are you serious? Even though you never got stronger in the end anyway?"),
        (1782.125, "Leopold", "That's..."),
        (1787.625, "Magna", "I'm different from you. I train and live only for myself."),
        (1794.375, "Magna", "Even this whole thing about curing you is something I'm doing for myself! Remember that!"),
    ]
    ids = {
        "Leopold": 100015800,
        "Magna": 100015900,
    }
    dialogue = _build_dialogue(lines, ids)

    village_tex = _tex(r, "data/events/art/8060407-village-square.png", "scene_8060407_village.png", source)
    objects = [_obj("village square", village_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015800, [320, 210], True),  # Lion Leopold walking south through village
        _npc(200002, 100015900, [420, 230], True),  # Magna walking south through village
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.pause(10)

    # Walk down into the village square
    script.move(200001, 320, 520, 2, wait=False)
    script.move(200002, 420, 535, 2)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.face(200001, 3)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)

    # Magna prepares a spell toward the cottages; Leopold steps in front of him!
    script.window(False, force=True)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(6)
    script.say(7)
    script.window(False, force=True)
    script.move(200001, 420, 465, 3)
    script.face(200001, 0)
    script.window(True, force=True)
    for idx in range(8, 19):
        script.say(idx)

    # Magna turns away south and walks off
    script.face(200002, 0)
    script.say(19)
    script.say(20)
    script.window(False, force=True)
    script.move(200002, 420, 890, 2)
    script.visible(200002, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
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
            "dialogue": "All 21 verbatim English pages visually transcribed from wICf9BVZyr8:1671.5-1800.0.",
            "audio": "Verified PCM (0.8801): la305_dungeon_grass1.acb.",
            "map": "Shared 298201 room 8 (14x22) holding village square (640x1136).",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [village_tex],
        "native": native,
        "status": "Individually authored 21-page Polar Opposites scene (8060407). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "21 verified English pages transcribed verbatim from wICf9BVZyr8:1671.5-1800.0.",
            "actors": "Leopold Lion (100015800, 58x116), Magna (100015900).",
            "audio": "la305_dungeon_grass1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_lost_elf(value):
    """Leopold and Magna enter a lush forest and encounter the elf chef Forelsket (8060501, room 9)."""
    import recreate_story_scenes as r

    mission = "8060501"
    source = "wICf9BVZyr8:1838.0-1980.0"
    lines = [
        (1841.500, "", "The lush green woods were teeming with life from all sorts of creatures."),
        (1848.375, "Leopold", "This forest feels different from the forest you were living in, Magna."),
        (1854.125, "Magna", "I personally prefer that one, though."),
        (1859.000, "Leopold", "Really? I think this one's better myself..."),
        (1864.750, "Leopold", "Wait, do you hear something?"),
        (1873.625, "Magna", "It's a forest. Of course you're gonna hear things. Just ignore it."),
        (1878.875, "Magna & Leopold", "Aaaahhh!?"),
        (1883.125, "Loner Elf", "Hello."),
        (1887.875, "Magna", "D-don't scare me like that! Who the heck are you?"),
        (1892.125, "Leopold", "Are you... Are you an elf?"),
        (1897.875, "Leopold", "This is amazing! First fairies, now I'm meeting elves!"),
        (1903.500, "Leopold", "This never would've happened in my hometown!"),
        (1906.875, "Magna", "A stray elf all alone by himself in a forest like this?"),
        (1911.625, "Magna", "Must be a good-for-nothing with a heavily flawed personality."),
        (1917.875, "Leopold", "Magna... Why are you always so negative?"),
        (1921.500, "Magna", "Why do you care?"),
        (1927.875, "Loner Elf", "My name is Forelsket. I'm a chef who lives in this forest, and I'm searching for ingredients."),
        (1934.500, "Forelsket", "A boy and a...talking lion? This is my first time seeing one."),
        (1943.000, "Forelsket", "However, did you know that lions aren't actually very tasty?"),
        (1948.625, "Leopold", "Err... Hahaha, that's...good news."),
        (1953.500, "Forelsket", "You two were headed in... this direction, weren't you?"),
        (1958.750, "Forelsket", "That's where I'm heading too, so let's go together."),
        (1965.250, "Leopold", "Oh, sure! That would be great. Safety in numbers, right?"),
        (1972.750, "Magna", "What? I don't want that..."),
    ]
    ids = {
        "Leopold": 100015800,
        "Magna": 100015900,
        "Magna & Leopold": 100015800,
        "Loner Elf": 100016000,
        "Forelsket": 100016000,
    }
    dialogue = _build_dialogue(lines, ids)

    woods_tex = _tex(r, "data/events/art/8060501-lush-woods.png", "scene_8060501_woods.png", source)
    objects = [_obj("lush green woods", woods_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015800, [315, 520], True),   # Lion Leopold in woods
        _npc(200002, 100015900, [430, 520], True),   # Magna in woods
        _npc(200003, 100016000, [378, 255], False),  # Forelsket appearing from north
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.say(1)
    script.say(2)
    script.say(3)

    # Leopold hears something; Forelsket steps out quietly from the north
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.say(4)
    script.window(False, force=True)
    script.visible(200003, True)
    script.move(200003, 378, 365, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(5)

    # Both turn around and jump back startled!
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.move(200001, 315, 620, 3, wait=False)
    script.move(200002, 430, 620, 3)
    script.music("la305_dungeon_grass1.acb")
    script.window(True, force=True)
    for idx in range(6, 12):
        script.say(idx)

    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    for idx in range(12, 16):
        script.say(idx)

    # Forelsket steps closer and introduces himself
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.say(16)
    script.window(False, force=True)
    script.move(200003, 378, 495, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    for idx in range(17, 24):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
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
            "dialogue": "All 24 verbatim English pages visually transcribed from wICf9BVZyr8:1838.0-1980.0.",
            "audio": "Verified PCM: la302_dungeon_forest1.acb (0.767) -> la305_dungeon_grass1.acb (0.797).",
            "map": "Shared 298201 room 9 (14x22) holding lush green woods backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Forelsket", 100016000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [woods_tex],
        "native": native,
        "status": "Individually authored 24-page The Lost Elf scene (8060501). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "24 verified English pages transcribed verbatim from wICf9BVZyr8:1838.0-1980.0.",
            "actors": "Leopold Lion (100015800, 58x116), Magna (100015900), Forelsket (100016000, 58x116).",
            "audio": "la302_dungeon_forest1.acb -> la305_dungeon_grass1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)
