"""Individually authored native story scenes for Season 2 Story Event 806 (Lion of the Mysterious Woods, Part 2).

Covers the final 10 scenes (`8060504`, `8060508`, `8060601`, `8060607`, `8060701`,
`8060707`, `8060801`, `8060803`, `8060805`, `8060807`) on shared map `298201` using `room_id` 10..19.
Script master IDs and versions match surviving Exvius masters (`bundle_summary.json` `resource_versions`).
"""
import hashlib
import json

SCENE_FILES = {
    "8060504": ("398060502", "806050102", 4),
    "8060508": ("398060503", "806050103", 3),
    "8060601": ("398060601", "806060101", 4),
    "8060607": ("398060602", "806060102", 4),
    "8060701": ("398060701", "806070101", 4),
    "8060707": ("398060702", "806070102", 5),
    "8060801": ("398060801", "806080101", 6),
    "8060803": ("398060802", "806080102", 5),
    "8060805": ("398060803", "806080103", 4),
    "8060807": ("398060804", "806080104", 6),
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
    if mission == "8060504":
        return native_desertion(value)
    if mission == "8060508":
        return native_lost_lion(value)
    if mission == "8060601":
        return native_novice_mages_resolution(value)
    if mission == "8060607":
        return native_mysterious_dish(value)
    if mission == "8060701":
        return native_a_time_of_need(value)
    if mission == "8060707":
        return native_the_bottomless_heart(value)
    if mission == "8060801":
        return native_broken_promise(value)
    if mission == "8060803":
        return native_the_strong_lion(value)
    if mission == "8060805":
        return native_less_in_numbers(value)
    if mission == "8060807":
        return native_tale_of_the_fairy(value)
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
    "data/events/art/8060508-fallen-log-clearing.png": "build/release/beta/r56/scene-8060508-fallen-log-generated-art.json",
    "data/events/art/8060607-forelsket-house-ext.png": "build/release/beta/r56/scene-8060607-house-ext-generated-art.json",
    "data/events/art/8060607-forelsket-house-int.png": "build/release/beta/r56/scene-8060607-house-int-generated-art.json",
    "data/events/art/8060707-autumn-forest-path.png": "build/release/beta/r56/scene-8060707-autumn-forest-generated-art.json",
    "data/events/art/8060807-forest-campsite.png": "build/release/beta/r56/scene-8060807-campsite-generated-art.json",
    "data/events/art/8060807-town-street.png": "build/release/beta/r56/scene-8060807-town-street-generated-art.json",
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


def _fade_out(script):
    script.add(14, bytes.fromhex("010000000303"), wait=True)


def _fade_in(script):
    script.add(14, bytes.fromhex("000000000303"), wait=True)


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

    fields.setdefault("authoring_progress", {
        "dialogue": "Verified English pages visually transcribed from wICf9BVZyr8.",
        "audio": "Verified from PCM .acb cross-correlation.",
    })
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_desertion(value):
    """Forelsket talks about cooking lion meat; Leopold and Magna make a break for it (8060504, room 10)."""
    import recreate_story_scenes as r

    mission = "8060504"
    source = "wICf9BVZyr8:2038.0-2134.0"
    lines = [
        (2048.875, "Forelsket", "Oh dear, what a terrible waste. This part of the arm is very delicious."),
        (2053.250, "Forelsket", "The other parts are said to be mostly inedible, but..."),
        (2059.375, "Forelsket", "Even if it initially seems that way, don't give up yet. Ingredients are like living beings."),
        (2064.750, "Forelsket", "Each has its own characteristics. Maybe only that particular entity is flawed. Maybe it's the way you cooked it, or maybe it's the time and season."),
        (2071.625, "Forelsket", "Ingredients are like living beings. Each has its own characteristics."),
        (2078.750, "Forelsket", "Maybe only that particular entity is flawed. Maybe it's the way you cooked it, or maybe it's the time and season."),
        (2085.250, "Forelsket", "To illustrate my point..."),
        (2091.625, "Forelsket", "Take, for example, that lion. I've only tried cooking lion meat once, so..."),
        (2105.125, "Leopold", "Y- you know, Magna..."),
        (2109.875, "Magna", "Wh-what is it?"),
        (2115.000, "Leopold", "I hate to suggest this, but... don't you think it might be better for us to go off without him?"),
        (2121.625, "Magna", "Agreed. Agreed, agreed, and agreed."),
        (2126.250, "Magna", "On my mark, okay? And don't fall behind! Ready..."),
    ]
    ids = {
        "Forelsket": 100016000,
        "Leopold": 100015800,
        "Magna": 100015900,
    }
    dialogue = _build_dialogue(lines, ids)

    woods_tex = _tex(r, "data/events/art/8060501-lush-woods.png", "scene_8060504_woods.png", source)
    objects = [_obj("lush forest trail", woods_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100016000, [378, 430], True),  # Forelsket
        _npc(200002, 100015800, [315, 610], True),  # Leopold Lion
        _npc(200003, 100015900, [440, 610], True),  # Magna
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la104_event_wrongness.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 8):
        script.say(idx)

    # Leopold and Magna back away slowly
    script.window(False, force=True)
    script.move(200002, 315, 680, 1, wait=False, auto_face=False)
    script.move(200003, 440, 680, 1, auto_face=False)
    script.window(True, force=True)
    for idx in range(8, 13):
        script.say(idx)

    # Both bolt south off-screen!
    script.window(False, force=True)
    script.face(200002, 0, wait=False)
    script.face(200003, 0)
    script.move(200002, 315, 960, 4, wait=False)
    script.move(200003, 440, 960, 4)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 10,
        "start_position": [10, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 13 verbatim English pages visually transcribed from wICf9BVZyr8:2038.0-2134.0.",
            "audio": "Verified PCM: la104_event_wrongness.acb (0.853).",
            "map": "Shared 298201 room 10 (14x22) holding lush forest trail backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Forelsket", 100016000, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [woods_tex],
        "native": native,
        "status": "Individually authored 13-page Desertion scene (8060504). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_lost_lion(value):
    """Forelsket catches up to exhausted Leopold and Magna; Leopold offers himself to protect Magna (8060508, room 11)."""
    import recreate_story_scenes as r

    mission = "8060508"
    source = "wICf9BVZyr8:2249.12-2360.0"
    lines = [
        (2256.500, "", "Finally, they had to stop running out of sheer exhaustion."),
        (2263.000, "Leopold", "It's no good... We can't get away from him..."),
        (2271.375, "Forelsket", "Whew, finally caught up. Aren't you two tired from running so much?"),
        (2274.000, "Magna", "Meep!"),
        (2281.500, "Forelsket", "This is amazing, little mage. There's a limitless amount of magic flowing out of your body."),
        (2286.375, "Forelsket", "Magic is great. Creatures with magical potential always taste good."),
        (2293.000, "Forelsket", "Recently, I've been thinking... could magic be, in its essence..."),
        (2299.125, "Forelsket", "...A flavor component that adds to taste?"),
        (2304.875, "Magna", "Uhh... No!! D-don't eat me!!"),
        (2313.000, "Leopold", "Forelsket!"),
        (2319.000, "Leopold", "Actually, I was turned into a lion because of Magna's magic!"),
        (2326.125, "Leopold", "I'm not a real lion, and I'm infused with magic all over! I-I think I may actually taste good!"),
        (2331.625, "Forelsket", "...By magic you say? Not a lion originally?"),
        (2337.750, "Forelsket", "I've never tried something like that before..."),
        (2346.000, "Forelsket", "Well, it wouldn't hurt to try. Okay, lion, come with me."),
        (2351.875, "Forelsket", "I need the proper cooking utensils from my house for this."),
    ]
    ids = {
        "Leopold": 100015800,
        "Magna": 100015900,
        "Forelsket": 100016000,
    }
    dialogue = _build_dialogue(lines, ids)

    clearing_tex = _tex(r, "data/events/art/8060508-fallen-log-clearing.png", "scene_8060508_clearing.png", source)
    objects = [_obj("fallen log forest clearing", clearing_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015800, [330, 500], True),   # Leopold Lion
        _npc(200002, 100015900, [410, 560], True),   # Magna
        _npc(200003, 100016000, [378, 180], False),  # Forelsket chasing from north
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la107_event_emergency.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 1)
    script.pause(15)

    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Forelsket catches up from the north
    script.window(False, force=True)
    script.visible(200003, True)
    script.move(200003, 378, 360, 3)
    script.face(200003, 0, wait=False)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.music("la104_event_wrongness.acb")
    script.window(True, force=True)
    for idx in range(2, 9):
        script.say(idx)

    # Leopold steps directly in front of Magna to shield him
    script.window(False, force=True)
    script.move(200001, 378, 495, 2)
    script.face(200001, 1)
    script.window(True, force=True)
    for idx in range(9, 16):
        script.say(idx)

    # Forelsket leads Leopold north, Leopold pauses to face Magna
    script.window(False, force=True)
    script.move(200003, 378, 160, 2, wait=False)
    script.move(200001, 378, 350, 2)
    script.visible(200003, False)
    script.face(200001, 0)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 11,
        "start_position": [11, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 16 verbatim English pages visually transcribed from wICf9BVZyr8:2249.12-2360.0.",
            "audio": "Verified PCM: la107_event_emergency.acb (0.765) -> la104_event_wrongness.acb (0.870).",
            "map": "Shared 298201 room 11 (14x22) holding fallen-log forest clearing backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Forelsket", 100016000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [clearing_tex],
        "native": native,
        "status": "Individually authored 16-page Lost Lion scene (8060508). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_novice_mages_resolution(value):
    """Leopold bids Magna farewell and follows Forelsket; Magna resolves to rescue him (8060601, room 12)."""
    import recreate_story_scenes as r

    mission = "8060601"
    source = "wICf9BVZyr8:2360.0-2420.0"
    lines = [
        (2362.500, "Leopold", "Magna, while I really do think you should fix your negative way of talking..."),
        (2368.875, "Leopold", "...I'm confident you can achieve your dream of becoming a great mage."),
        (2372.750, "Leopold", "Thanks for everything!"),
        (2386.875, "Magna", "...What was he going on about?"),
        (2391.875, "Magna", "I'll achieve my dream? Of course I will."),
        (2397.750, "Magna", "I'm going to become the greatest mage. I'm not some dreamless lout. I can't go dying here."),
        (2408.375, "Magna", "Why me!? Why do I have to go save a guy like that!?"),
        (2414.375, "Magna", "If I don't turn him back into a human, it'll be a stain on my career!"),
    ]
    ids = {
        "Leopold": 100015800,
        "Magna": 100015900,
        "Forelsket": 100016000,
    }
    dialogue = _build_dialogue(lines, ids)

    clearing_tex = _tex(r, "data/events/art/8060508-fallen-log-clearing.png", "scene_8060601_clearing.png", source)
    objects = [_obj("fallen log forest clearing", clearing_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015800, [378, 355], True),   # Leopold Lion facing Magna
        _npc(200002, 100015900, [378, 565], True),   # Magna facing north
        _npc(200003, 100016000, [378, 175], False),  # Forelsket waiting to north
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la317_dungeon_ruins1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.visible(200003, True)
    script.face(200003, 0)
    script.say(2)

    # Leopold turns north and walks away with Forelsket
    script.window(False, force=True)
    script.move(200003, 378, 120, 2, wait=False)
    script.move(200001, 378, 140, 2)
    script.visible(200003, False)
    script.visible(200001, False)
    script.pause(20)

    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.face(200002, 3)
    script.say(5)
    script.window(False, force=True)
    script.pause(15)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(6)
    script.say(7)

    # Magna dashes north after them!
    script.window(False, force=True)
    script.move(200002, 378, 150, 3)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 12,
        "start_position": [12, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 8 verbatim English pages visually transcribed from wICf9BVZyr8:2360.0-2420.0.",
            "audio": "Verified PCM: la317_dungeon_ruins1.acb (0.806).",
            "map": "Shared 298201 room 12 (14x22) holding fallen-log forest clearing backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Forelsket", 100016000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [clearing_tex],
        "native": native,
        "status": "Individually authored 8-page Novice Mage's Resolution scene (8060601). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_mysterious_dish(value):
    """Magna storms into Forelsket's forest cottage to find Leopold happily eating a banquet (8060607, room 13)."""
    import recreate_story_scenes as r

    mission = "8060607"
    source = "wICf9BVZyr8:2490.0-2615.0"
    lines = [
        (2497.000, "Magna", "A single house in the forest... This has to be that guy's house."),
        (2505.875, "Magna", "And something smells good..."),
        (2511.625, "Magna", "D-don't tell me...he's already been eaten up?"),
        (2516.750, "Magna", "H-here goes!"),
        (2527.875, "Magna", "Hey, you gluttonous degenerate of an elf! Don't you dare eat Leopold!"),
        (2535.375, "Leopold", "Magna! Oh, thank goodness! How did you manage to find this place?"),
        (2543.500, "Forelsket", "Welcome to my home. Your seat is over there. Eat up while the food's still hot."),
        (2549.875, "Leopold", "It's...really good!"),
        (2554.375, "Magna", "Wait."),
        (2560.750, "Magna", "Why the heck are you tucking in like nothing's happened after throwing out that final farewell!?"),
        (2568.500, "Leopold", "About that... Actually, we seem to have misunderstood Forelsket."),
        (2574.125, "Leopold", "He thought he knew of a dish that could break the spell and wanted to try it out on me, that's all."),
        (2582.250, "Forelsket", "Looks like it didn't work, though. I was so sure it would."),
        (2589.125, "Magna", "Break the spell with food? You obviously don't know much about magic..."),
        (2595.625, "Leopold", "But it really does feel different from normal food. It feels...magical, somehow."),
        (2607.625, "Forelsket", "Come on, the food is getting cold. It's been a while since I cooked for someone. I must've made too much."),
        (2610.125, "Forelsket", "You try some too, little mage."),
    ]
    ids = {
        "Magna": 100015900,
        "Leopold": 100015800,
        "Forelsket": 100016000,
    }
    dialogue = _build_dialogue(lines, ids)

    ext_tex = _tex(r, "data/events/art/8060607-forelsket-house-ext.png", "scene_8060607_ext.png", source)
    int_tex = _tex(r, "data/events/art/8060607-forelsket-house-int.png", "scene_8060607_int.png", source)
    # Two 640x1136 panels placed side-by-side: Exterior at x=58 (cam 378), Interior at x=754 (cam 1074)
    objects = [
        _obj("forelsket house exterior", ext_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("forelsket dining hall", int_tex, [0, 0, 640, 1136], [754, 58]),
    ]
    actors = [
        _npc(200001, 100015900, [378, 520], True),   # Magna outside cottage
        _npc(200002, 100015900, [1074, 580], False), # Magna inside dining hall
        _npc(200003, 100015800, [1135, 295], True),  # Leopold sitting at banquet table
        _npc(200004, 100016000, [1265, 520], False), # Forelsket entering dining hall
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la212_la2_a004_town_O.acb")
    script.face(200001, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.face(200001, 0)
    script.say(2)
    script.face(200001, 1)
    script.say(3)

    # Transition inside Forelsket's house
    script.window(False, force=True)
    script.move(200001, 378, 430, 3)
    _fade_out(script)
    script.visible(200001, False)
    script.visible(200002, True)
    script.face(200002, 1, wait=False)
    script.face(200003, 0)
    script.camera(1074, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    script.say(4)
    script.say(5)

    # Forelsket steps in from the right
    script.window(False, force=True)
    script.visible(200004, True)
    script.face(200004, 2)
    script.window(True, force=True)
    for idx in range(6, 17):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 13,
        "start_position": [13, 6, 10],
        "dimensions": [28, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(28)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from wICf9BVZyr8:2490.0-2615.0.",
            "audio": "Verified PCM: la212_la2_a004_town_O.acb (0.885).",
            "map": "Shared 298201 room 13 (28x22) holding cottage exterior + dining hall backdrops (640x1136 each).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Forelsket", 100016000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [ext_tex, int_tex],
        "native": native,
        "status": "Individually authored 17-page Mysterious Dish scene (8060607). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_a_time_of_need(value):
    """Magna tastes Forelsket's purple bavarois dish, recalls Leopold's advice, and asks for the recipe (8060701, room 14)."""
    import recreate_story_scenes as r

    mission = "8060701"
    source = "wICf9BVZyr8:2620.0-2767.0"
    lines = [
        (2629.625, "Magna", "Th-this is...!"),
        (2636.875, "Leopold", "It's good, isn't it? Oh, and this dish tastes great too!"),
        (2642.500, "Leopold", "It's my first time eating something like this. What's it called?"),
        (2656.875, "Forelsket", "I haven't decided yet. It's just something I made using the fresh purple bavarois found in this forest."),
        (2664.875, "Forelsket", "It's just something I made using the fresh purple bavarois found in this forest."),
        (2671.875, "Leopold", "Uhh... purple bavarois as in, that slimey and gooey monster?"),
        (2678.125, "Leopold", "I had no idea it tasted like this..."),
        (2689.000, "Magna", "Those dishes... They did belong to the realm of advanced magic."),
        (2694.250, "Magna", "His claim that it might break the spell may not have been a complete lie after all..."),
        (2700.375, "Magna", "Can anyone really reach such an advanced stage by self-study? And in a non-magical field at that?"),
        (2708.125, "Magna", "If I can find out what the ingredients are, and the cooking method..."),
        (2714.000, "Magna", "I might be able to complete the counterspell using my knowledge and magical energy."),
        (2727.375, "Leopold", "Magna, you may be a powerful mage, but..."),
        (2734.250, "Leopold", "You should also be more respectful of the people around you! The day will come when you'll need help from another person, and..."),
        (2743.125, "Magna", "Respect, huh?"),
        (2748.250, "Magna", "Dammit! Me? Respect that weird guy?"),
        (2762.500, "Magna", "Hey, I want to ask you something."),
    ]
    ids = {
        "Magna": 100015900,
        "Leopold": 100015800,
        "Forelsket": 100016000,
    }
    dialogue = _build_dialogue(lines, ids)

    int_tex = _tex(r, "data/events/art/8060607-forelsket-house-int.png", "scene_8060701_int.png", source)
    ext_tex = _tex(r, "data/events/art/8060607-forelsket-house-ext.png", "scene_8060701_ext.png", source)
    vil_tex = _tex(r, "data/events/art/8060407-village-square.png", "scene_8060701_village.png", source)
    # 3 panels side-by-side: Interior x=58 (cam 378), Exterior x=754 (cam 1074), Flashback Village x=1450 (cam 1770)
    objects = [
        _obj("forelsket dining hall", int_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("forelsket house exterior", ext_tex, [0, 0, 640, 1136], [754, 58]),
        _obj("village square flashback", vil_tex, [0, 0, 640, 1136], [1450, 58]),
    ]
    actors = [
        _npc(200001, 100015900, [315, 295], True),    # Magna at table
        _npc(200002, 100015800, [440, 295], True),    # Leopold at table
        _npc(200003, 100016000, [560, 520], True),    # Forelsket inside
        _npc(200004, 100015900, [1040, 520], False),  # Magna outside pondering
        _npc(200005, 100015800, [1770, 420], False),  # Flashback Leopold
        _npc(200006, 100015900, [1770, 540], False),  # Flashback Magna
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la206_town_bord1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 2)
    script.pause(12)

    script.window(True, force=True)
    for idx in range(0, 7):
        script.say(idx)

    # Cut to Magna outside Forelsket's house
    script.window(False, force=True)
    _fade_out(script)
    script.visible(200004, True)
    script.face(200004, 0)
    script.camera(1074, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    for idx in range(7, 12):
        script.say(idx)

    # Flashback to village square with Leopold
    script.window(False, force=True)
    _fade_out(script)
    script.visible(200005, True)
    script.visible(200006, True)
    script.face(200005, 0, wait=False)
    script.face(200006, 1)
    script.camera(1770, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    script.say(12)
    script.say(13)

    # Back to Magna outside
    script.window(False, force=True)
    _fade_out(script)
    script.face(200004, 1)
    script.camera(1074, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    script.say(14)
    script.say(15)

    # Magna marches back inside to ask Forelsket
    script.window(False, force=True)
    script.move(200004, 1040, 420, 2)
    _fade_out(script)
    script.visible(200001, True)
    script.visible(200002, False)
    script.move(200001, 290, 520, 0, wait=False)
    script.face(200001, 3, wait=False)
    script.face(200003, 2)
    script.camera(378, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    script.say(16)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 14,
        "start_position": [14, 6, 10],
        "dimensions": [42, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(42)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from wICf9BVZyr8:2620.0-2767.0.",
            "audio": "Verified PCM: la206_town_bord1.acb (0.838).",
            "map": "Shared 298201 room 14 (42x22) holding dining hall + cottage exterior + flashback village square.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Forelsket", 100016000, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [int_tex, ext_tex, vil_tex],
        "native": native,
        "status": "Individually authored 17-page A Time of Need scene (8060701). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_the_bottomless_heart(value):
    """Magna tests the counterspell on Leopold in the autumn woods; it fails, and Magna apologizes (8060707, room 15)."""
    import recreate_story_scenes as r

    mission = "8060707"
    source = "wICf9BVZyr8:2875.0-3008.0"
    lines = [
        (2878.000, "", "With the recipe as base, he finally completed the spell."),
        (2886.875, "Magna", "It's theoretically perfect. If I can just supplement the magic lacking in that dish with my own..."),
        (2891.125, "Magna", "Right! Let's do this!"),
        (2895.375, "Leopold", "I'm counting on you, Magna!"),
        (2912.000, "Leopold", "Well? Am I back to normal?"),
        (2919.250, "Magna", "...Nah. Still as lion as you'll ever be."),
        (2925.750, "Leopold", "So it didn't work... Something else must have gone wrong, huh?"),
        (2933.750, "Magna", "No, that's not it... This counterspell is too complex for me right now."),
        (2940.750, "Magna", "I'm still an amateur mage. I need to accumulate more training...before I can fully wield this spell."),
        (2947.625, "Magna", "Leopold, I'm sorry."),
        (2961.625, "Leopold", "Even if you can't do it now, you're going to become a great mage some day, right? I'll wait, so take your time!"),
        (2966.875, "Magna", "...Why aren't you more angry?"),
        (2973.625, "Magna", "How long do you think that's gonna take? You can't turn back into a human until then!"),
        (2981.250, "Leopold", "It was my fault for trying to solve my problem with magic in the first place, after all."),
        (2987.500, "Leopold", "I'm very grateful that you've done so much for me already."),
        (2991.375, "Magna", "Haha! You're such a nice guy."),
        (3007.000, "", "Magna finally apologized sincerely to Leopold, who accepted his apology, and they had a good laugh at the situation together."),
    ]
    ids = {
        "Magna": 100015900,
        "Leopold": 100015800,
    }
    dialogue = _build_dialogue(lines, ids)

    autumn_tex = _tex(r, "data/events/art/8060707-autumn-forest-path.png", "scene_8060707_autumn.png", source)
    objects = [_obj("autumn forest trail", autumn_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015800, [378, 435], True),  # Leopold Lion
        _npc(200002, 100015900, [378, 535], True),  # Magna
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    # Magna steps back to cast the spell
    script.window(False, force=True)
    script.move(200002, 378, 600, 2, auto_face=False)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(3)

    # Spell puff pause
    script.window(False, force=True)
    script.pause(24)
    script.music("la310_dungeon_bog1.acb")
    script.window(True, force=True)
    for idx in range(4, 10):
        script.say(idx)

    # Leopold steps closer warmly
    script.window(False, force=True)
    script.move(200001, 378, 505, 2)
    script.face(200001, 0)
    script.music("la305_dungeon_grass1.acb")
    script.window(True, force=True)
    for idx in range(10, 17):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 15,
        "start_position": [15, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from wICf9BVZyr8:2875.0-3008.0.",
            "audio": "Verified PCM: la302_dungeon_forest1.acb -> la310_dungeon_bog1.acb -> la305_dungeon_grass1.acb.",
            "map": "Shared 298201 room 15 (14x22) holding autumn forest trail backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [autumn_tex],
        "native": native,
        "status": "Individually authored 17-page The Bottomless Heart scene (8060707). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_broken_promise(value):
    """Elephim arrives, sees Leopold is still a lion, and unleashes her wrath for the broken promise (8060801, room 16)."""
    import recreate_story_scenes as r

    mission = "8060801"
    source = "wICf9BVZyr8:3015.0-3100.0"
    lines = [
        (3016.000, "", "But it's not happily-ever-after for this story yet..."),
        (3024.000, "Elephim", "Hello! Have we reached a happy ending yet?"),
        (3028.000, "Magna", "Ack! Elephim!"),
        (3035.125, "Elephim", "And that means Leopold has been restored to his human form, right?"),
        (3042.125, "Elephim", "Excellent work, you two! Well done."),
        (3050.375, "Elephim", "Come, Leopold. Show me your true face..."),
        (3059.625, "Elephim", "Hmm? Leopold is...still a lion?"),
        (3068.875, "Leopold", "I-it's all right! I'm okay with this."),
        (3074.625, "Magna", "I-I can't do it yet, but some day in the future..."),
        (3080.375, "Elephim", "You've broken your promise twice now..."),
        (3090.500, "Elephim", "That is absolutely...inexcusable!"),
    ]
    ids = {
        "Elephim": 100015700,
        "Leopold": 100015800,
        "Magna": 100015900,
    }
    dialogue = _build_dialogue(lines, ids)

    autumn_tex = _tex(r, "data/events/art/8060707-autumn-forest-path.png", "scene_8060801_autumn.png", source)
    objects = [_obj("autumn forest trail", autumn_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015800, [378, 505], True),   # Leopold Lion
        _npc(200002, 100015900, [378, 595], True),   # Magna
        _npc(200003, 100015700, [378, 175], False),  # Elephim descending from north
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Elephim floats down from north; Leopold & Magna turn north
    script.window(False, force=True)
    script.visible(200003, True)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.move(200003, 378, 360, 2)
    script.face(200003, 0)
    script.window(True, force=True)
    for idx in range(2, 9):
        script.say(idx)

    # Elephim's fury rises!
    script.music("la320_dungeon_fortress1.acb")
    script.say(9)
    script.say(10)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 16,
        "start_position": [16, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 11 verbatim English pages visually transcribed from wICf9BVZyr8:3015.0-3100.0.",
            "audio": "Verified PCM: la305_dungeon_grass1.acb (0.856) -> la320_dungeon_fortress1.acb (0.767).",
            "map": "Shared 298201 room 16 (14x22) holding autumn forest trail backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Elephim", 100015700, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [autumn_tex],
        "native": native,
        "status": "Individually authored 11-page Broken Promise scene (8060801). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_the_strong_lion(value):
    """Leopold steps in to shield Magna from Elephim and discovers his newfound strength (8060803, room 17)."""
    import recreate_story_scenes as r

    mission = "8060803"
    source = "wICf9BVZyr8:3135.0-3212.0"
    lines = [
        (3136.000, "Leopold", "Magna!"),
        (3141.875, "Elephim", "Oh my? Looks like you're better with your magic now than before the journey."),
        (3149.125, "Elephim", "The age-old adage about sending cute children out on adventures is really true!"),
        (3155.250, "Elephim", "I'll have to use a stronger spell to make sure you reflect on your mistake properly this time!"),
        (3160.000, "Magna", "Urgh...! I-I'm no match for her at all...!"),
        (3169.125, "Leopold", "Elephim, stop this, please! Magna hasn't broken his promise at all!"),
        (3174.875, "Leopold", "Sh-she's not listening!"),
        (3182.875, "Leopold", "Even though it's my problem... Even though I already said it's fine..."),
        (3189.000, "Leopold", "Will you just listen to me already!?"),
        (3196.250, "Leopold", "...Wh-what? Have I...become stronger?"),
        (3202.625, "Magna", "Save the pat on the back for later and get ready for battle!"),
        (3205.875, "Leopold", "Yeah! I'm fighting too!"),
    ]
    ids = {
        "Leopold": 100015800,
        "Elephim": 100015700,
        "Magna": 100015900,
    }
    dialogue = _build_dialogue(lines, ids)

    autumn_tex = _tex(r, "data/events/art/8060707-autumn-forest-path.png", "scene_8060803_autumn.png", source)
    objects = [_obj("autumn forest trail", autumn_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015700, [378, 345], True),  # Elephim powering up
        _npc(200002, 100015800, [305, 575], True),  # Leopold Lion
        _npc(200003, 100015900, [415, 595], True),  # Magna
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la320_dungeon_fortress1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 1)
    script.pause(12)

    script.window(True, force=True)
    for idx in range(0, 5):
        script.say(idx)

    # Leopold turns north and steps forward to confront Elephim
    script.window(False, force=True)
    script.move(200002, 340, 520, 2)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.say(7)

    # Leopold charges forward and deflects Elephim's spell!
    script.window(False, force=True)
    script.move(200002, 378, 490, 3)
    script.face(200002, 1)
    script.music("la315_dungeon_mountains1.acb")
    script.window(True, force=True)
    script.say(8)
    script.say(9)
    script.face(200002, 3, wait=False)
    script.face(200003, 2)
    script.say(10)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.say(11)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 17,
        "start_position": [17, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from wICf9BVZyr8:3135.0-3212.0.",
            "audio": "Verified PCM: la320_dungeon_fortress1.acb (0.801) -> la315_dungeon_mountains1.acb (0.856).",
            "map": "Shared 298201 room 17 (14x22) holding autumn forest trail backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Elephim", 100015700, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [autumn_tex],
        "native": native,
        "status": "Individually authored 12-page The Strong Lion scene (8060803). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_less_in_numbers(value):
    """Magna pushes back Elephim's assault until Mediena arrives to take over the duel (8060805, room 18)."""
    import recreate_story_scenes as r

    mission = "8060805"
    source = "wICf9BVZyr8:3230.0-3320.0"
    lines = [
        (3238.375, "Leopold", "Urk... This...is not good...!"),
        (3245.250, "Magna", "I...will become a great mage... My master said so... My master's rival even said so..."),
        (3250.625, "Magna", "This is not where I go down...!!"),
        (3261.375, "Mediena", "Looks like you're hanging in there."),
        (3266.375, "Magna", "Huh...!? Master...!"),
        (3273.000, "Mediena", "Magna, that was pretty good just now. You've gotten a lot stronger."),
        (3278.375, "Mediena", "And you, uh... Um..."),
        (3286.375, "Mediena", "Lion man, you did well too. Both of you, wonderful performance. At any rate..."),
        (3294.875, "Mediena", "Thank you for tenderizing Elephim for me."),
        (3296.875, "Leopold", "Tenderizing...?"),
        (3305.000, "Magna", "M-Master...you don't mean..."),
        (3312.000, "Mediena", "Leave the rest to me. I've always wanted to try this."),
    ]
    ids = {
        "Leopold": 100015800,
        "Magna": 100015900,
        "Mediena": 100012700,
        "Elephim": 100015700,
    }
    dialogue = _build_dialogue(lines, ids)

    autumn_tex = _tex(r, "data/events/art/8060707-autumn-forest-path.png", "scene_8060805_autumn.png", source)
    objects = [_obj("autumn forest trail", autumn_tex, [0, 0, 640, 1136], [58, 58])]
    actors = [
        _npc(200001, 100015700, [378, 345], True),   # Elephim
        _npc(200002, 100015800, [315, 585], True),   # Leopold Lion
        _npc(200003, 100015900, [440, 585], True),   # Magna
        _npc(200004, 100012700, [378, 720], False),  # Mediena arriving from south
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la320_dungeon_fortress1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)

    # Mediena walks in from the south between Leopold and Magna!
    script.window(False, force=True)
    script.pause(15)
    script.music("la319_dungeon_thunder_mountains1.acb")
    script.window(True, force=True)
    script.say(3)
    script.window(False, force=True)
    script.visible(200004, True)
    script.move(200004, 378, 585, 2)
    script.face(200004, 3, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.face(200004, 2)
    script.say(6)
    script.say(7)

    # Mediena steps forward toward Elephim
    script.window(False, force=True)
    script.move(200004, 378, 515, 2)
    script.face(200004, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.window(True, force=True)
    for idx in range(8, 12):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 18,
        "start_position": [18, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from wICf9BVZyr8:3230.0-3320.0.",
            "audio": "Verified PCM: la320_dungeon_fortress1.acb (0.787) -> la319_dungeon_thunder_mountains1.acb (0.803).",
            "map": "Shared 298201 room 18 (14x22) holding autumn forest trail backdrop (640x1136).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Elephim", 100015700, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Mediena", 100012700, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [autumn_tex],
        "native": native,
        "status": "Individually authored 12-page Less in Numbers scene (8060805). Ready for compilation.",
    }
    return _commit(r, mission, fields)


def native_tale_of_the_fairy(value):
    """Grand finale: Elephim vs Mediena, Leopold and Magna's farewell, town epilogue, and Mother & Daughter's bedtime (8060807, room 19)."""
    import recreate_story_scenes as r

    mission = "8060807"
    source = "wICf9BVZyr8:3390.0-3807.375"
    lines = [
        # Part 1: Elephim vs Mediena in the woods
        (3391.000, "", "With neither one refusing to surrender."),
        (3398.875, "Elephim", "Quite impressive, Mediena! You've managed to go toe-to-toe with me for so long!"),
        (3407.250, "Mediena", "A fairy born with natural talent would never understand, but... I've worked hard to get where I am."),
        (3414.375, "Elephim", "And despite all that work, you still haven't reached my level. That makes me so happy!"),
        (3418.000, "Mediena", "Then let's see how you like this!"),
        # Part 2: Campsite — Magna & Leopold farewell
        (3431.875, "Magna", "Jeez... How long do they plan on going at it...?"),
        (3440.085, "Leopold", "Amazing. There's no end in sight."),
        (3450.250, "Magna", "I finally understand. It'll be a hundred years or more before I'm anywhere close to that level. I've learned my lesson."),
        (3457.625, "Leopold", "But even then, you're still pretty amazing, Magna. And thanks to you..."),
        (3465.250, "Leopold", "I've gotten even stronger than I could've imagined! You made my dream come true!"),
        (3469.875, "Leopold", "It's all because your magic turned me into a lion."),
        (3476.625, "Magna", "What? What does that have to do with anything...?"),
        (3484.125, "Leopold", "I was able to become stronger, just like I wanted to. It's the path I chose. That's why I'm happy with the way I am."),
        (3491.250, "Leopold", "Hmm, my father will be horrified, but...if I explain myself, surely he'll understand."),
        (3497.750, "Leopold", "So don't worry about me, Magna. Keep up your training, and..."),
        (3504.000, "Leopold", "Well, I guess I don't need to tell you that."),
        (3510.250, "Magna", "Glad we're finally on the same page. I'll keep on training, no matter what anyone says."),
        (3515.625, "Magna", "And I'll find a way to cure you at the same time."),
        (3519.875, "Leopold", "That's my Magna!"),
        # Interlude narrations & Daughter/Mother
        (3533.625, "", "And thus, Leopold the lion and Magna the mage bid farewell..."),
        (3543.875, "", "With the promise of one day breaking the magic spell cast on Leopold."),
        (3549.125, "", "The end."),
        (3554.125, "Daughter", "So what happened to Mr. Lion after that?"),
        (3559.500, "Mother", "Huh? Just a little more and then it's bedtime, okay?"),
        # Part 3: Town Epilogue
        (3572.500, "", "When Leopold returned home, the villagers were shocked at his appearance."),
        (3598.500, "", "And...not even his father would believe that he was Leopold."),
        (3615.000, "", "But deep down, he was the same old Leopold."),
        (3625.000, "", "And before long, everyone had grown completely used to Leopold the lion."),
        (3635.000, "", "Every now and then, Magna the mage apprentice would show up in the village and try some new magic,"),
        (3666.000, "", "Despite that, he continued training under his master and would someday become a great mage."),
        (3670.500, "", "Probably."),
        (3682.000, "", "Sometimes Elephim the fairy queen would end up in the human village, trying to chase after Mediena."),
        (3705.000, "", "But Mediena was busy with magic research and training apprentices, so she had no time to play with Elephim."),
        (3719.000, "", "The fairy queen found herself spending more time with humans, which she liked so much."),
        (3728.500, "", "Elephim often told humans many wondrous tales..."),
        # Part 4: Mother & Daughter back in their house
        (3740.625, "Mother", "And this was one of those stories. The story of Leopold the lion man."),
        (3746.000, "Mother", "The end... Story time's over!"),
        (3752.625, "Daughter", "Wow, so Elephim told this story?"),
        (3759.875, "Daughter", "Hey, can I meet a fairy too? How about the mage Mediena?"),
        (3765.750, "Mother", "Hehe, who knows? I've never met them myself, but..."),
        (3772.125, "Mother", "Perhaps, someday, somewhere, you'll have the chance to meet them."),
        (3775.875, "Mother", "Well, it's time for bed now."),
        (3781.250, "Daughter", "Okaaay. Good night, mommy."),
        (3785.625, "Mother", "Good night."),
    ]
    ids = {
        "Elephim": 100015700,
        "Mediena": 100012700,
        "Magna": 100015900,
        "Leopold": 100015800,
        "Mother": 200101110,
        "Daughter": 200101500,
    }
    dialogue = _build_dialogue(lines, ids)

    woods_tex = _tex(r, "data/events/art/8060501-lush-woods.png", "scene_8060807_woods.png", source)
    camp_tex = _tex(r, "data/events/art/8060807-forest-campsite.png", "scene_8060807_camp.png", source)
    town_tex = _tex(r, "data/events/art/8060807-town-street.png", "scene_8060807_town.png", source)
    house_tex = _tex(r, "data/events/art/8060101-house-interior.png", "scene_8060807_house.png", source)
    # 4 panels side-by-side: Woods (58, cam 378), Camp (754, cam 1074), Town (1450, cam 1770), House (2146, cam 2466)
    objects = [
        _obj("daytime forest trail", woods_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("forest campsite", camp_tex, [0, 0, 640, 1136], [754, 58]),
        _obj("town street epilogue", town_tex, [0, 0, 640, 1136], [1450, 58]),
        _obj("wooden house interior", house_tex, [0, 0, 640, 1136], [2146, 58]),
    ]
    actors = [
        # Panel 1: Woods
        _npc(200001, 100015700, [378, 345], True),    # Elephim
        _npc(200002, 100012700, [378, 540], True),    # Mediena
        # Panel 2: Campsite
        _npc(200003, 100015800, [1030, 520], False),  # Leopold Lion
        _npc(200004, 100015900, [1095, 455], False),  # Magna
        # Panel 3: Town Epilogue
        _npc(200005, 100015800, [1770, 440], False),  # Leopold in town
        _npc(200006, 100015900, [1770, 570], False),  # Magna visiting town
        _npc(200007, 100012700, [1770, 320], False),  # Mediena in town
        _npc(200008, 100015700, [1640, 460], False),  # Elephim visiting town
        # Panel 4: House interior
        _npc(200009, 200101110, [2495, 430], False),  # Mother
        _npc(200010, 200101500, [2425, 430], False),  # Daughter
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la319_dungeon_thunder_mountains1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.pause(12)

    # Part 1: Elephim vs Mediena
    script.window(True, force=True)
    for idx in range(0, 5):
        script.say(idx)

    # Part 2: Campsite
    script.window(False, force=True)
    _fade_out(script)
    script.visible(200003, True)
    script.visible(200004, True)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.camera(1074, 626, speed=0)
    script.music("la302_dungeon_forest1.acb")
    _fade_in(script)

    script.window(True, force=True)
    for idx in range(5, 9):
        script.say(idx)
    script.face(200003, 3, wait=False)
    script.face(200004, 2)
    for idx in range(9, 17):
        script.say(idx)
    # Magna turns north to walk away
    script.window(False, force=True)
    script.move(200004, 1095, 385, 2)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(17)
    script.say(18)

    # Fade to black for narration & Mother/Daughter interruption
    script.window(False, force=True)
    _fade_out(script)
    script.window(True, force=True)
    for idx in range(19, 24):
        script.say(idx)

    # Part 3: Town Epilogue
    script.window(False, force=True)
    script.visible(200005, True)
    script.face(200005, 0)
    script.camera(1770, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    for idx in range(24, 28):
        script.say(idx)

    # Magna shows up in town
    script.window(False, force=True)
    script.visible(200006, True)
    script.face(200006, 1)
    script.window(True, force=True)
    script.say(28)

    # Mediena appears behind Leopold
    script.window(False, force=True)
    script.visible(200007, True)
    script.face(200007, 0, wait=False)
    script.face(200005, 1)
    script.window(True, force=True)
    script.say(29)
    script.say(30)

    # Elephim chases after Mediena and chats with villagers
    script.window(False, force=True)
    script.visible(200006, False)
    script.visible(200008, True)
    script.move(200008, 1715, 440, 2)
    script.face(200008, 3, wait=False)
    script.face(200005, 2)
    script.window(True, force=True)
    for idx in range(31, 35):
        script.say(idx)

    # Part 4: Mother & Daughter back in their wooden house
    script.window(False, force=True)
    _fade_out(script)
    script.visible(200009, True)
    script.visible(200010, True)
    script.face(200009, 2, wait=False)
    script.face(200010, 3)
    script.camera(2466, 626, speed=0)
    _fade_in(script)

    script.window(True, force=True)
    for idx in range(35, 44):
        script.say(idx)

    script.window(False, force=True)
    _fade_out(script)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298201",
        "room_id": 19,
        "start_position": [19, 6, 10],
        "dimensions": [56, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(56)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 44 verbatim English pages visually transcribed from wICf9BVZyr8:3390.0-3807.375.",
            "audio": "Verified PCM: la319_dungeon_thunder_mountains1.acb (0.760) -> la302_dungeon_forest1.acb (0.787).",
            "map": "Shared 298201 room 19 (56x22) holding daytime woods + campsite + town street + house interior.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Elephim", 100015700, source),
            _actor_meta("Mediena", 100012700, source),
            _actor_meta("Magna", 100015900, source),
            _actor_meta("Leopold", 100015800, source),
            _actor_meta("Mother", 200101110, source),
            _actor_meta("Daughter", 200101500, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [woods_tex, camp_tex, town_tex, house_tex],
        "native": native,
        "status": "Individually authored 44-page Tale of the Fairy finale scene (8060807). Ready for compilation.",
    }
    return _commit(r, mission, fields)
