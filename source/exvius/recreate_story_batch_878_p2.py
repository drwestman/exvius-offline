"""Individually authored native story scenes for Season 2 Story Event 878 (Running Through Daybreak), Part 2.

Covers the final 9 scenes (`8780407`, `8780501`, `8780507`, `8780601`, `8780607`,
`8780701`, `8780707`, `8780805`, `8780807`) on shared map `298781` using `room_id` 8..16.
Script master IDs and versions match surviving Exvius masters (`bundle_summary.json` `resource_versions`).
"""
import hashlib
import json

SCENE_FILES = {
    "8780407": ("398780402", "878040102", 2),
    "8780501": ("398780501", "878050101", 2),
    "8780507": ("398780502", "878050102", 2),
    "8780601": ("398780601", "878060101", 2),
    "8780607": ("398780602", "878060102", 2),
    "8780701": ("398780701", "878070101", 2),
    "8780707": ("398780702", "878070102", 2),
    "8780805": ("398780801", "878080101", 2),
    "8780807": ("398780802", "878080102", 2),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt (64:64,16,6,1)
NPC_EVENT_FIELDS = {
    100000130: [64, 64, 23, 52, 64, 64, 186],  # King Rain
    100000410: [64, 64, 23, 52, 64, 64, 186],  # 2nd Nichol
    100000610: [64, 64, 23, 52, 64, 64, 186],  # 2nd Sakura
}


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "8780407":
        return native_mutual_understanding(value)
    if mission == "8780501":
        return native_the_hooded_man(value)
    if mission == "8780507":
        return native_a_liar_once_again(value)
    if mission == "8780601":
        return native_prisoners_gossip(value)
    if mission == "8780607":
        return native_a_plan_brought_to_light(value)
    if mission == "8780701":
        return native_coup_detat(value)
    if mission == "8780707":
        return native_return_of_the_partner(value)
    if mission == "8780805":
        return native_maisies_truth(value)
    if mission == "8780807":
        return native_the_kingdoms_new_power(value)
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
    ident = str(master)
    return {
        "name": name,
        "npc_id": ident,
        "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source],
    }


PROVENANCE_REPORTS = {
    "data/events/art/8780101-aldore-palace.png": "build/release/beta/r56/scene-8780101-palace-generated-art.json",
    "data/events/art/8780107-ambush-courtyard.png": "build/release/beta/r56/scene-8780107-courtyard-generated-art.json",
    "data/events/art/8780107-industrial-alley.png": "build/release/beta/r56/scene-8780107-alley-generated-art.json",
    "data/events/art/8780201-interrogation-hall.png": "build/release/beta/r56/scene-8780201-interrogation-generated-art.json",
    "data/events/art/8780201-prison-cell.png": "build/release/beta/r56/scene-8780201-prison-cell-generated-art.json",
    "data/events/art/8780301-dining-hall.png": "build/release/beta/r56/scene-8780301-dining-hall-generated-art.json",
    "data/events/art/8780301-prison-yard.png": "build/release/beta/r56/scene-8780301-prison-yard-generated-art.json",
    "data/events/art/8780305-escape-corridor.png": "build/release/beta/r56/scene-8780305-corridor-generated-art.json",
    "data/events/art/8780305-sewer-passage.png": "build/release/beta/r56/scene-8780305-sewer-generated-art.json",
    "data/events/art/8780307-prison-wall-ledge.png": "build/release/beta/r56/scene-8780307-wall-ledge-generated-art.json",
    "data/events/art/8780401-dawn-path.png": "build/release/beta/r56/scene-8780401-dawn-path-generated-art.json",
    "data/events/art/8780401-day-canyon.png": "build/release/beta/r56/scene-8780401-day-canyon-generated-art.json",
    "data/events/art/8780407-campfire-ruins.png": "build/release/beta/r56/scene-8780407-campfire-generated-art.json",
    "data/events/art/8780501-canal-walkway.png": "build/release/beta/r56/scene-8780501-canal-generated-art.json",
    "data/events/art/8780501-catwalk-alley.png": "build/release/beta/r56/scene-8780501-catwalk-generated-art.json",
    "data/events/art/8780507-lamppost-street.png": "build/release/beta/r56/scene-8780507-lamppost-generated-art.json",
    "data/events/art/8780507-mossy-alley.png": "build/release/beta/r56/scene-8780507-mossy-alley-generated-art.json",
    "data/events/art/8780601-camp-barracks.png": "build/release/beta/r56/scene-8780601-barracks-generated-art.json",
    "data/events/art/8780601-camp-gate.png": "build/release/beta/r56/scene-8780601-camp-gate-generated-art.json",
    "data/events/art/8780601-quarry-path.png": "build/release/beta/r56/scene-8780601-quarry-path-generated-art.json",
    "data/events/art/8780601-revolt-quarry.png": "build/release/beta/r56/scene-8780601-revolt-quarry-generated-art.json",
    "data/events/art/8780601-workyard.png": "build/release/beta/r56/scene-8780601-workyard-generated-art.json",
    "data/events/art/8780607-camp-overlook.png": "build/release/beta/r56/scene-8780607-overlook-generated-art.json",
    "data/events/art/8780701-warden-terrace.png": "build/release/beta/r56/scene-8780701-warden-terrace-generated-art.json",
    "data/events/art/8780707-camp-avenue.png": "build/release/beta/r56/scene-8780707-camp-avenue-generated-art.json",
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


def _commit(r, mission, fields):
    from plan_story_scenes import source_lock

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_mutual_understanding(value):
    """Diezell & Maisie open up beside a campfire in a ruined stone hideout (8780407)."""
    import recreate_story_scenes as r

    mission = "8780407"
    source = "N4cHnG0Cn0g:1450.75-1630.0"
    lines = [
        (1461.875, "Diezell", "Ugh. You can't go five minutes without lying, can you?"),
        (1466.125, "Maisie", "Sorry, it's a tough habit to shake."),
        (1471.375, "Maisie", "I'm more surprised about you. You don't lie at all, and you're so easy to fool."),
        (1474.125, "Maisie", "I feel like I have to come out and confess when I'm lying to you, just out of pity!"),
        (1480.125, "Diezell", "Then don't lie to me in the first place, dammit."),
        (1486.750, "Maisie", "Yeah... Easier said than done..."),
        (1488.500, "Diezell", "How so...?"),
        (1497.250, "Maisie", "Everything started with one big lie... The worst lie I ever told. My foster parent was from Hess, you see..."),
        (1504.000, "Maisie", "But they were beaten and taken away by Aldore soldiers who came one day..."),
        (1512.500, "Maisie", "The soldiers saw me nearby and asked if I was a relative. I watched as the person who raised me pretended they had no idea who I was."),
        (1520.000, "Maisie", "Even though I'd never seen them lie before, those cold, distant eyes were as convincing as the real thing."),
        (1527.875, "Maisie", "And then suddenly I was lying too, acting like I didn't know who they were."),
        (1537.625, "Maisie", "It's because of that lie that I'm still here today...and I've been lying my way ever since, covering up lies with more lies."),
        (1545.250, "Maisie", "Haha. Like I'd ever have a tragic backstory like that."),
        (1552.000, "Maisie", "Don't take me too seriously, okay? Even that story might have been a lie!"),
        (1560.875, "Diezell", "If you're just trying to be funny, then fine, tell all the little lies you want, but..."),
        (1565.375, "Diezell", "If you really want me to understand you, then I need you to be straight with me."),
        (1572.125, "Diezell", "I just can't read between the lines, so if you don't tell me, I'm just not gonna know if you're lying or not."),
        (1575.875, "Maisie", "I think I should be the one saying that to you."),
        (1579.125, "Diezell", "What?"),
        (1582.625, "Maisie", "You don't ever try to explain yourself! Because what? You think people just won't understand you anyway, right?"),
        (1588.000, "Diezell", "Well, I..."),
        (1593.250, "Maisie", "You don't need to say it. I think I can guess..."),
        (1597.500, "Maisie", "People judge you right away for your rough looks, so naturally you went all delinquent, right? Am I getting warm?"),
        (1605.500, "Diezell", "You've got some nerve, talking like you know me!"),
        (1609.375, "Maisie", "But see, if you're not going to tell me, then I have to fill in the gaps myself."),
        (1613.375, "Maisie", "So are you going to set the story straight or what?"),
        (1617.875, "Diezell", "Well... You weren't exactly wrong, but..."),
        (1623.250, "Maisie", "Ahahaha! You're easier to read than a picture book!"),
        (1625.500, "Diezell", "Go to hell!"),
    ]
    ids = {
        "Diezell": 100022000,
        "Maisie": 100022100,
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

    camp_tex = _tex(r, "data/events/art/8780407-campfire-ruins.png", "scene_8780407_campfire.png", source)
    objects = [
        _obj("campfire ruins", camp_tex, [0, 0, 640, 593], [58, 58]),
    ]

    # Campfire ruins at [58, 58], 640x593. Campfire around [285, 345].
    actors = [
        _npc(200001, 100022000, [355, 420], True),   # Diezell south-east of campfire
        _npc(200002, 100022100, [325, 275], True),   # Maisie north of campfire
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 355])
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.pause(15)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.move(200002, 235, 275, 2)
    script.face(200002, 2)
    script.say(5)
    script.say(6)

    # Prelude BGM enters as Maisie shares her foster parent story
    script.music("la329_la2_a010_event_Prelude.acb")
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.face(200002, 0)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)

    # Maisie walks over to the right side of the campfire, teasing Diezell
    script.window(False, force=True)
    script.move(200002, 375, 275, 2)
    script.face(200002, 0)
    script.window(True, force=True)
    script.say(22)
    script.say(23)
    script.say(24)
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)
    script.say(29)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 8,
        "start_position": [8, 6, 6],
        "dimensions": [14, 14],
        "camera_origin": [58, 58],
        "camera_target": [378, 355],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(14) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 30 verbatim English pages visually transcribed from N4cHnG0Cn0g:1450.75-1630.0.",
            "audio": "Verified PCM (0.9943): la329_la2_a010_event_Prelude.acb.",
            "map": "Shared 298781 room 8 (14x14) holding actor-free campfire ruins backdrop.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [camp_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 30-page Mutual Understanding scene (8780407). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "30 verified English pages transcribed verbatim from N4cHnG0Cn0g:1450.75-1630.0.",
            "background": "Cleaned actor-free campfire ruins backdrop in 298781 room 8.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_the_hooded_man(value):
    """Diezell mistakes a hooded King Rain for Maisie along the canal walkway (8780501)."""
    import recreate_story_scenes as r

    mission = "8780501"
    source = "N4cHnG0Cn0g:1630.62-1732.38"
    lines = [
        (1638.000, "Diezell", "Dammit, where is she now?"),
        (1641.000, "Diezell", "Every time she leaves my sight, it's like a bad omen."),
        (1648.500, "Diezell", "Wait... There! What the hell is she up to now?"),
        (1654.625, "Diezell", "Maisie!"),
        (1660.250, "Diezell", "Hey, don't ignore me! What are you wearing that again for? That's not funny!"),
        (1664.250, "Hooded Person", "Augh!"),
        (1670.250, "Blond Man", "You gave me one heck of a scare! Can I help you with something?"),
        (1676.375, "Diezell", "S-sorry... I thought you were someone else..."),
        (1679.625, "Maisie", "Diezell, what are you doing?"),
        (1686.875, "Diezell", "It's not what you think... This guy looked just like you when I first saw you... Same height and hood and everything, so..."),
        (1693.875, "Maisie", "Wow. Even I feel embarrassed for you. Wait... Isn't that guy...?"),
        (1699.000, "Diezell", "Wait, you know him?"),
        (1702.250, "Maisie", "Uh...nope!"),
        (1707.125, "Maisie", "If he's trying to hide his face and all, I thought he might be a fugitive like us."),
        (1712.625, "Diezell", "Like a wanted man would just be leisurely strolling around here."),
        (1716.375, "Blond Man", "Fugitive? \"Like us?\""),
        (1723.375, "Diezell", "Oh, don't mind her rambling! And don't mind us! Sorry about the mix up!"),
        (1730.250, "Rain", "Are those the two...?"),
    ]
    ids = {
        "Diezell": 100022000,
        "Maisie": 100022100,
        "Hooded Person": 100000900,
        "Blond Man": 100000140,
        "Rain": 100000140,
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

    catwalk_tex = _tex(r, "data/events/art/8780501-catwalk-alley.png", "scene_8780501_catwalk.png", source)
    canal_tex = _tex(r, "data/events/art/8780501-canal-walkway.png", "scene_8780501_canal.png", source)
    objects = [
        _obj("catwalk alley", catwalk_tex, [0, 0, 640, 766], [58, 58]),
        _obj("canal walkway", canal_tex, [0, 0, 727, 593], [812, 58]),
    ]

    # Venue 1: catwalk alley ([58, 58], 640x766)
    # Venue 2: canal walkway ([812, 58], 727x593, brick walkway y=395)
    actors = [
        # Venue 1
        _npc(200001, 100022000, [378, 520], True),     # Diezell searching catwalk
        # Venue 2
        _npc(200002, 100000900, [1180, 395], False),   # Hooded Person before hood pulled off
        _npc(200003, 100000140, [1180, 395], False),   # Cloaked Rain (Blond Man)
        _npc(200004, 100022000, [940, 395], False),    # Diezell running in from west
        _npc(200005, 100022100, [870, 395], False),    # Maisie walking in behind Diezell
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 490])
    script.music("la307_dungeon_castle1.acb")
    script.face(200001, 2, wait=False)
    script.pause(12)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 560, 520, 2)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(2)

    # Cut to canal walkway where Diezell spots the hooded figure
    script.window(False, force=True)
    script.visible(200001, False)
    script.face(200002, 3, wait=False)
    script.face(200004, 3, wait=False)
    script.visible(200002, True)
    script.visible(200004, True)
    script.camera(1140, 355)
    script.move(200004, 1100, 395, 4)
    script.window(True, force=True)
    script.say(3)
    script.say(4)

    # Diezell pulls the hood off -> reveals Cloaked Rain!
    script.window(False, force=True)
    script.move(200004, 1135, 395, 3)
    script.window(True, force=True)
    script.say(5)
    script.visible(200002, False)
    script.face(200003, 2, wait=False)
    script.visible(200003, True)
    script.music("la209_la2_a001_town_D.acb")
    script.say(6)
    script.move(200004, 1085, 395, 2)
    script.say(7)

    # Maisie walks up from west
    script.window(False, force=True)
    script.face(200005, 3, wait=False)
    script.visible(200005, True)
    script.move(200005, 1015, 395, 2)
    script.face(200004, 2)
    script.window(True, force=True)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.face(200004, 3)
    script.say(16)

    # Diezell drags Maisie away west; Rain watches them leave
    script.window(False, force=True)
    script.face(200004, 2, wait=False)
    script.face(200005, 2, wait=False)
    script.move(200005, 840, 395, 4, wait=False)
    script.move(200004, 840, 395, 4)
    script.visible(200004, False)
    script.visible(200005, False)
    script.pause(15)
    script.window(True, force=True)
    script.say(17)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 9,
        "start_position": [9, 6, 8],
        "dimensions": [28, 16],
        "camera_origin": [58, 58],
        "camera_target": [378, 490],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(16) for x in range(28)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 18 verbatim English pages visually transcribed from N4cHnG0Cn0g:1630.62-1732.38.",
            "audio": "Verified PCM: la307_dungeon_castle1.acb (0.9874) -> la209_la2_a001_town_D.acb (0.9875).",
            "map": "Shared 298781 room 9 (28x16) holding stitched catwalk alley and canal walkway.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
            _actor_meta("Hooded Person", 100000900, source),
            _actor_meta("Rain", 100000140, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [catwalk_tex, canal_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 18-page The Hooded Man scene (8780501). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "18 verified English pages transcribed verbatim from N4cHnG0Cn0g:1630.62-1732.38.",
            "background": "Stitched actor-free catwalk alley and canal walkway in 298781 room 9.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_a_liar_once_again(value):
    """Soldiers spot the pair in the mossy alley; Maisie slips away from Diezell in the lamppost street (8780507)."""
    import recreate_story_scenes as r

    mission = "8780507"
    source = "N4cHnG0Cn0g:1734.75-1861.88"
    lines = [
        (1740.625, "Diezell", "I screwed up, but you didn't have to go and drop the f-word like that either!"),
        (1744.625, "Diezell", "Uh, hello? Are you even listening!?"),
        (1750.250, "Maisie", "I was just thinking...that guy looked a lot like..."),
        (1756.875, "Aldore Soldier", "There they are! The fugitives! Over there!"),
        (1760.000, "Diezell", "Dammit! They found us!"),
        (1762.500, "Diezell", "Let's get out of here, Maisie!"),
        (1763.750, "Maisie", "R-right!"),
        (1815.875, "Diezell", "Maisie?"),
        (1823.875, "Diezell", "Hah... Did that little rat just pull a fast one on me again?"),
        (1826.875, "Diezell", "I'm such an idiot..."),
        (1833.250, "Aldore Soldier", "There! Get her!"),
        (1856.625, "Maisie", "Sorry, Diezell. I can't afford to let myself be captured. Not now."),
    ]
    ids = {
        "Diezell": 100022000,
        "Maisie": 100022100,
        "Aldore Soldier": 200100400,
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

    mossy_tex = _tex(r, "data/events/art/8780507-mossy-alley.png", "scene_8780507_mossy.png", source)
    street_tex = _tex(r, "data/events/art/8780507-lamppost-street.png", "scene_8780507_street.png", source)
    objects = [
        _obj("mossy alley", mossy_tex, [0, 0, 640, 593], [58, 58]),
        _obj("lamppost street", street_tex, [0, 0, 640, 1252], [812, 58]),
    ]

    # Venue 1: mossy alley ([58, 58], 640x593, center x=378)
    # Venue 2: lamppost street ([812, 58], 640x1252, center road x=1132)
    actors = [
        # Venue 1: Mossy alley
        _npc(200001, 100022000, [378, 330], True),     # Diezell
        _npc(200002, 100022100, [378, 435], True),     # Maisie
        _npc(200003, 200100400, [640, 380], False),    # Pursuing Soldier A
        _npc(200004, 200100400, [675, 420], False),    # Pursuing Soldier B
        # Venue 2: Lamppost street ("A Liar Once Again")
        _npc(200005, 100022000, [1132, 620], False),   # Diezell alone in street
        _npc(200006, 200100400, [1132, 920], False),   # Soldier center
        _npc(200007, 200100400, [1065, 900], False),   # Soldier left
        _npc(200008, 200100400, [1200, 900], False),   # Soldier right
        _npc(200009, 100000140, [1255, 620], False),   # Cloaked Rain watching from sidewalk
        _npc(200010, 100022100, [1132, 1120], False),  # Maisie running north down street
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 355])
    script.music("la209_la2_a001_town_D.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)

    # Aldore soldiers arrive from east
    script.window(False, force=True)
    script.music("la107_event_emergency.acb")
    for ident in (200003, 200004):
        script.face(ident, 2, wait=False)
        script.visible(ident, True)
    script.move(200003, 520, 380, 4, wait=False)
    script.move(200004, 555, 420, 4)
    script.face(200001, 3, wait=False)
    script.face(200002, 3)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)

    # Cut to dark lamppost street ("A Liar Once Again")
    script.window(False, force=True)
    for ident in (200001, 200002, 200003, 200004):
        script.visible(ident, False)
    script.music("la206_town_bord1.acb")
    script.face(200005, 1, wait=False)
    script.visible(200005, True)
    script.camera(1132, 620)
    script.move(200005, 1132, 540, 2)
    script.face(200005, 2)
    script.pause(10)
    script.face(200005, 3)
    script.window(True, force=True)
    script.say(7)
    script.face(200005, 0)
    script.say(8)
    script.say(9)

    # Soldiers arrive from south; Diezell bolts north; Cloaked Rain watches silently
    script.window(False, force=True)
    for ident in (200006, 200007, 200008):
        script.face(ident, 1, wait=False)
        script.visible(ident, True)
    script.move(200006, 1132, 740, 4, wait=False)
    script.move(200007, 1065, 720, 4, wait=False)
    script.move(200008, 1200, 720, 4)
    script.window(True, force=True)
    script.say(10)
    script.window(False, force=True)
    script.face(200005, 1, wait=False)
    script.move(200005, 1132, 160, 4, wait=False)
    script.move(200006, 1132, 160, 4, wait=False)
    script.move(200007, 1065, 160, 4, wait=False)
    script.move(200008, 1200, 160, 4)
    for ident in (200005, 200006, 200007, 200008):
        script.visible(ident, False)
    script.face(200009, 2, wait=False)
    script.visible(200009, True)
    script.pause(20)
    script.visible(200009, False)

    # Pan south to Maisie running up the street, pausing, then ducking into a side alley
    script.face(200010, 1, wait=False)
    script.visible(200010, True)
    script.camera(1132, 920, 3)
    script.move(200010, 1132, 860, 3)
    script.face(200010, 0)
    script.window(True, force=True)
    script.say(11)
    script.window(False, force=True)
    script.face(200010, 1)
    script.move(200010, 1132, 740, 4)
    script.face(200010, 3)
    script.move(200010, 1380, 740, 4)
    script.visible(200010, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 10,
        "start_position": [10, 6, 6],
        "dimensions": [28, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 355],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(28)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from N4cHnG0Cn0g:1734.75-1861.88.",
            "audio": "Verified PCM (0.9948): la206_town_bord1.acb (with la209_la2_a001_town_D.acb -> la107_event_emergency.acb pre-chase).",
            "map": "Shared 298781 room 10 (28x24) holding mossy alley and stitched lamppost street.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
            _actor_meta("Aldore Soldier", 200100400, source),
            _actor_meta("Rain", 100000140, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [mossy_tex, street_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 12-page A Liar Once Again scene (8780507). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "12 verified English pages transcribed verbatim from N4cHnG0Cn0g:1734.75-1861.88.",
            "background": "Cleaned mossy alley and stitched lamppost street in 298781 room 10.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_prisoners_gossip(value):
    """Diezell arrives at the Georl labor camp, clears her name, and rallies the prisoners to revolt (8780601)."""
    import recreate_story_scenes as r

    mission = "8780601"
    source = "N4cHnG0Cn0g:1865.25-2156.38"
    lines = [
        (1869.750, "Guard", "Looks like you didn't have enough time to reflect in prison."),
        (1874.625, "Guard", "But don't worry. This place was made for scum just like you."),
        (1878.625, "Guard", "Here you'll have all the time in the world to...straighten yourself out."),
        (1896.000, "Gossiping Prisoner", "So did you hear about the new inmate?"),
        (1900.000, "Conservative Prisoner", "Murdered a bunch of Aldore soldiers, right? Real violent one, her."),
        (1903.875, "Conservative Prisoner", "Yeah. Dunno if it's true, but I'm gonna keep my distance..."),
        (1917.375, "Grumbling Prisoner", "Man this is hard... Can't we even rest for a minute?"),
        (1923.625, "Grumbling Prisoner", "I really thought things would get better once that Gudon from the Orders was out of the picture..."),
        (1929.375, "Pessimistic Prisoner", "Doesn't matter. His second-in-command runs the show now. Nothing's changing around here anytime soon."),
        (1931.875, "Pessimistic Prisoner", "C'mon, keep moving. If they catch us chatting like this, we're done for."),
        (1947.250, "Troubled Prisoner", "So this is what it's like to live in the era of the new king? Doesn't feel any different from the emperor's dictatorship."),
        (1955.000, "Emaciated Prisoner", "This is just our lot in life, revolution or not. Doesn't matter if it's an emperor or a king in power."),
        (1961.875, "???", "What, you all got nothing better to talk about than some king you've never seen?"),
        (1965.250, "Emaciated Prisoner", "Wait, you're..."),
        (1969.375, "Troubled Prisoner", "That's her! The murderer everyone's talking about!"),
        (1976.625, "Diezell", "Oh right... I guess I should clear that up first."),
        (1983.750, "Diezell", "Look, I promise I won't bite, so just hear me out, okay?"),
        (2057.250, "Diezell", "Who's up for a revolt?"),
        (2062.625, "Disheveled Prisoner", "A coup? You know what they'll do to us if we fail, right?"),
        (2067.250, "Diezell", "Yeah, but look, they threw me in here on trumped up murder charges."),
        (2071.875, "Diezell", "And I'm sure everyone else in this place got some kind of raw deal too."),
        (2075.750, "Diezell", "So how about we turn that around?"),
        (2083.000, "Diezell", "I mean, it's a tall order to fill, but...I can't do it on my own."),
        (2089.000, "Diezell", "But if you're all with me...and you're serious about making it work..."),
        (2091.875, "Diezell", "Then what do you say?"),
        (2098.375, "Brawny Prisoner", "Sounds like a plan. Count us in!"),
        (2101.875, "Prisoners", "Huzzah!"),
        (2105.000, "Emaciated Prisoner", "I'm with you, Diezell!"),
        (2107.125, "Troubled Prisoner", "Me too!"),
        (2115.000, "Rookie Guard", "Hey! What's all the ruckus?"),
        (2119.000, "Rookie Guard", "Get back to your posts or you'll regret it!"),
        (2127.500, "Diezell", "Okay... Now we just gotta put it in motion."),
        (2133.250, "Diezell", "Haha. That went much better than I imagined. What's wrong with me today? I guess people actually do listen to me if I try."),
        (2140.625, "Diezell", "The old me would've been hopeless. I would've just rotted away in here..."),
        (2147.000, "Diezell", "Maybe that backstabber was good for something after all."),
        (2152.625, "Diezell", "Just the urge to give her one good knuckle sandwich makes me feel like I could do anything."),
    ]
    ids = {
        "Guard": 200100400,
        "Rookie Guard": 200100400,
        "Gossiping Prisoner": 200104800,
        "Conservative Prisoner": 200104810,
        "Grumbling Prisoner": 200104800,
        "Pessimistic Prisoner": 200104810,
        "Troubled Prisoner": 200104810,
        "Emaciated Prisoner": 200104820,
        "Disheveled Prisoner": 200104800,
        "Brawny Prisoner": 200104820,
        "Prisoners": 200104800,
        "???": 100022000,
        "Diezell": 100022000,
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

    gate_tex = _tex(r, "data/events/art/8780601-camp-gate.png", "scene_8780601_gate.png", source)
    barracks_tex = _tex(r, "data/events/art/8780601-camp-barracks.png", "scene_8780601_barracks.png", source)
    quarry_tex = _tex(r, "data/events/art/8780601-quarry-path.png", "scene_8780601_quarry.png", source)
    work_tex = _tex(r, "data/events/art/8780601-workyard.png", "scene_8780601_workyard.png", source)
    revolt_tex = _tex(r, "data/events/art/8780601-revolt-quarry.png", "scene_8780601_revolt.png", source)
    objects = [
        _obj("camp gate", gate_tex, [0, 0, 640, 974], [58, 58]),
        _obj("camp barracks", barracks_tex, [0, 0, 640, 593], [812, 58]),
        _obj("quarry path", quarry_tex, [0, 0, 640, 593], [1566, 58]),
        _obj("workyard", work_tex, [0, 0, 640, 593], [2320, 58]),
        _obj("revolt quarry", revolt_tex, [0, 0, 640, 593], [3074, 58]),
    ]

    # Venue 1: gate ([58, 58], center x=378)
    # Venue 2: barracks ([812, 58], center x=1132)
    # Venue 3: quarry path ([1566, 58], center x=1886)
    # Venue 4: workyard ([2320, 58], center x=2640)
    # Venue 5: revolt quarry ([3074, 58], center x=3394)
    actors = [
        # Venue 1: Camp gate
        _npc(200001, 100022000, [378, 500], True),
        _npc(200002, 200100400, [378, 360], True),
        _npc(200003, 200100400, [310, 500], True),
        _npc(200004, 200100400, [446, 500], True),
        # Venue 2: Barracks
        _npc(200005, 200104800, [1065, 480], False),
        _npc(200006, 200104810, [1330, 445], False),
        # Venue 3: Quarry path
        _npc(200007, 200104800, [1765, 395], False),
        _npc(200008, 200104810, [1880, 395], False),
        # Venue 4: Workyard
        _npc(200009, 100022000, [2640, 210], False),
        _npc(200010, 200104810, [2555, 395], False),
        _npc(200011, 200104820, [2640, 410], False),
        _npc(200012, 200104800, [2460, 350], False),
        # Venue 5: Revolt quarry
        _npc(200013, 100022000, [3360, 260], False),
        _npc(200014, 200104800, [3310, 365], False),
        _npc(200015, 200104810, [3410, 365], False),
        _npc(200016, 200104820, [3360, 420], False),
        _npc(200017, 200104800, [3510, 330], False),
        _npc(200018, 200100400, [3150, 420], False),   # Rookie Guard (Rain in disguise!)
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 490])
    script.music("la307_dungeon_castle1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)

    # Venue 2: Camp barracks ("Diezell's Growth")
    script.window(False, force=True)
    for ident in (200001, 200002, 200003, 200004):
        script.visible(ident, False)
    script.face(200005, 3, wait=False)
    script.face(200006, 2, wait=False)
    script.visible(200005, True)
    script.visible(200006, True)
    script.camera(1132, 355)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)

    # Venue 3: Quarry path
    script.window(False, force=True)
    script.visible(200005, False)
    script.visible(200006, False)
    script.face(200007, 3, wait=False)
    script.face(200008, 2, wait=False)
    script.visible(200007, True)
    script.visible(200008, True)
    script.camera(1886, 355)
    script.window(True, force=True)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)

    # Venue 4: Workyard — Diezell walks up and clears her name
    script.window(False, force=True)
    script.visible(200007, False)
    script.visible(200008, False)
    for ident, d in ((200010, 3), (200011, 2), (200012, 3)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(2640, 355)
    script.window(True, force=True)
    script.say(10)
    script.say(11)
    script.face(200009, 0, wait=False)
    script.visible(200009, True)
    script.move(200009, 2640, 260, 2)
    script.say(12)
    script.face(200010, 1, wait=False)
    script.face(200011, 1)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)

    # Venue 5: Revolt quarry ("A Plan Brought to Light")
    script.window(False, force=True)
    for ident in (200009, 200010, 200011, 200012):
        script.visible(ident, False)
    script.face(200013, 0, wait=False)
    for ident in (200014, 200015, 200016, 200017):
        script.face(ident, 1, wait=False)
        script.visible(ident, True)
    script.visible(200013, True)
    script.camera(3394, 355)
    script.window(True, force=True)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)
    script.say(22)
    script.say(23)
    script.say(24)
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)

    # Rookie Guard breaks up the huddle; prisoners scatter
    script.window(False, force=True)
    script.face(200018, 3, wait=False)
    script.visible(200018, True)
    script.move(200018, 3210, 420, 3)
    script.window(True, force=True)
    script.say(29)
    script.say(30)
    script.window(False, force=True)
    for ident in (200014, 200015, 200016, 200017):
        script.move(ident, 3660, 440, 4, wait=False)
    script.move(200018, 3100, 420, 3)
    for ident in (200014, 200015, 200016, 200017, 200018):
        script.visible(ident, False)
    script.move(200013, 3440, 430, 2)
    script.face(200013, 0)
    script.window(True, force=True)
    script.say(31)
    script.say(32)
    script.say(33)
    script.say(34)
    script.say(35)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 11,
        "start_position": [11, 6, 8],
        "dimensions": [68, 20],
        "camera_origin": [58, 58],
        "camera_target": [378, 490],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(20) for x in range(68)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 36 verbatim English pages visually transcribed from N4cHnG0Cn0g:1865.25-2156.38.",
            "audio": "Verified PCM (0.9921): la307_dungeon_castle1.acb.",
            "map": "Shared 298781 room 11 (68x20) holding 5 labor camp venues (gate, barracks, quarry path, workyard, revolt quarry).",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Guard", 200100400, source),
            _actor_meta("Prisoner A", 200104800, source),
            _actor_meta("Prisoner B", 200104810, source),
            _actor_meta("Prisoner C", 200104820, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [gate_tex, barracks_tex, quarry_tex, work_tex, revolt_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 36-page Prisoners' Gossip scene (8780601). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "36 verified English pages transcribed verbatim from N4cHnG0Cn0g:1865.25-2156.38.",
            "background": "5 cleaned actor-free labor camp backdrops in 298781 room 11.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_a_plan_brought_to_light(value):
    """Pompous Guard leaks the warden's murders to the Rookie Guard — who reveals himself as Rain (8780607)."""
    import recreate_story_scenes as r

    mission = "8780607"
    source = "N4cHnG0Cn0g:2161.75-2242.25"
    lines = [
        (2177.250, "Pompous Guard", "Hey, you... Huh? Are you new here? What was all that racket back there about?"),
        (2182.625, "Rookie Guard", "Sir, it was nothing to worry about. Just some idiots messing around."),
        (2186.500, "Rookie Guard", "More importantly, the warden just called."),
        (2189.375, "Pompous Guard", "What? I have to go right away."),
        (2198.875, "Pompous Guard", "Hmm... I'm wondering what he'll say..."),
        (2202.625, "Rookie Guard", "Why...? Is the warden scary or something?"),
        (2207.750, "Pompous Guard", "Didn't used to be, but now..."),
        (2214.750, "Pompous Guard", "Look, don't tell anyone I said this, but recently, some men who spoke out against the warden's ideas...were killed."),
        (2218.500, "Pompous Guard", "They say the culprit's already been caught, but..."),
        (2225.375, "Pompous Guard", "Just watch your back around here."),
        (2233.375, "Rookie Guard", "First, a revolt...and now murdered soldiers...?"),
        (2237.500, "Rain", "The plot thickens."),
    ]
    ids = {
        "Pompous Guard": 200100410,
        "Rookie Guard": 200100400,
        "Rain": 100000100,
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

    overlook_tex = _tex(r, "data/events/art/8780607-camp-overlook.png", "scene_8780607_overlook.png", source)
    objects = [
        _obj("camp overlook", overlook_tex, [0, 0, 673, 974], [58, 58]),
    ]

    # Overlook at [58, 58], 673x974. Cliff walkway y=380..440, upper ramp x=165.
    actors = [
        _npc(200001, 200100400, [430, 415], True),     # Rookie Guard (Rain in helmet)
        _npc(200002, 200100410, [345, 430], True),     # Pompous Guard
        _npc(200003, 100000100, [430, 415], False),    # Rain (helmet removed)
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([395, 420])
    script.music("la209_la2_a001_town_D.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)

    # Pompous Guard steps west toward the ramp, hesitates, and whispers the truth
    script.window(False, force=True)
    script.move(200002, 260, 430, 2)
    script.face(200002, 3)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)

    # Pompous Guard hurries north up the ramp; Rookie Guard removes helmet -> Rain!
    script.window(False, force=True)
    script.face(200002, 2)
    script.move(200002, 165, 430, 3)
    script.face(200002, 1)
    script.move(200002, 165, 90, 3)
    script.visible(200002, False)
    script.face(200001, 0)
    script.pause(15)
    script.window(True, force=True)
    script.say(10)
    script.visible(200001, False)
    script.face(200003, 0, wait=False)
    script.visible(200003, True)
    script.say(11)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 12,
        "start_position": [12, 7, 7],
        "dimensions": [16, 20],
        "camera_origin": [58, 58],
        "camera_target": [395, 420],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(20) for x in range(16)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 verbatim English pages visually transcribed from N4cHnG0Cn0g:2161.75-2242.25.",
            "audio": "Verified PCM (0.9876): la209_la2_a001_town_D.acb.",
            "map": "Shared 298781 room 12 (16x20) holding stitched actor-free camp overlook backdrop.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [overlook_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 12-page A Plan Brought to Light scene (8780607). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "12 verified English pages transcribed verbatim from N4cHnG0Cn0g:2161.75-2242.25.",
            "background": "Stitched actor-free camp overlook backdrop in 298781 room 12.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_coup_detat(value):
    """Prisoners launch their uprising across the labor camp and the Warden deploys the garrison (8780701)."""
    import recreate_story_scenes as r

    mission = "8780701"
    source = "N4cHnG0Cn0g:2243.88-2317.88"
    lines = [
        (2252.250, "Guard", "Hey, you! Why aren't you at your post? Get back to work!"),
        (2256.125, "Guard", "Wh-what are you doing!?"),
        (2271.875, "Diezell", "All right! Move your asses, people!"),
        (2300.875, "Warden", "What's all this!?"),
        (2305.250, "Guard", "Th-the prisoners...! They've started a revolt!"),
        (2308.880, "Warden", "Impossible...! They think they can get away with this!?"),
        (2313.750, "Warden", "Deploy the garrison! Show those dogs their place!"),
    ]
    ids = {
        "Guard": 200100400,
        "Diezell": 100022000,
        "Warden": 200100500,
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

    revolt_tex = _tex(r, "data/events/art/8780601-revolt-quarry.png", "scene_8780601_revolt.png", source)
    gate_tex = _tex(r, "data/events/art/8780601-camp-gate.png", "scene_8780601_gate.png", source)
    terrace_tex = _tex(r, "data/events/art/8780701-warden-terrace.png", "scene_8780701_terrace.png", source)
    objects = [
        _obj("revolt quarry", revolt_tex, [0, 0, 640, 593], [58, 58]),
        _obj("camp gate", gate_tex, [0, 0, 640, 974], [812, 58]),
        _obj("warden terrace", terrace_tex, [0, 0, 640, 593], [1566, 58]),
    ]

    # Venue 1: revolt quarry ([58, 58], center x=378)
    # Venue 2: camp gate ([812, 58], center x=1132)
    # Venue 3: warden terrace ([1566, 58], center x=1886)
    actors = [
        # Venue 1: Revolt quarry
        _npc(200001, 200100400, [345, 360], True),
        _npc(200002, 200104800, [460, 360], True),
        _npc(200003, 200104810, [140, 360], False),
        _npc(200004, 200104820, [185, 390], False),
        # Venue 2: Camp gate
        _npc(200005, 100022000, [1132, 260], False),
        _npc(200006, 200104800, [1040, 440], False),
        _npc(200007, 200104810, [1132, 440], False),
        _npc(200008, 200104820, [1224, 440], False),
        # Venue 3: Warden terrace
        _npc(200009, 200100500, [1950, 220], False),   # Warden
        _npc(200010, 200100400, [1845, 430], False),   # Guard A
        _npc(200011, 200100400, [1925, 430], False),   # Guard B
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 355])
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.window(True, force=True)
    script.say(0)

    # Prisoners rush in from the west and surround the guard
    script.window(False, force=True)
    script.music("la107_event_emergency.acb")
    for ident in (200003, 200004):
        script.face(ident, 3, wait=False)
        script.visible(ident, True)
    script.move(200003, 290, 360, 4, wait=False)
    script.move(200004, 345, 405, 4, wait=False)
    script.move(200002, 400, 360, 4)
    script.window(True, force=True)
    script.say(1)

    # Cut to Diezell leading the mob through the camp gate
    script.window(False, force=True)
    for ident in (200001, 200002, 200003, 200004):
        script.visible(ident, False)
    script.face(200005, 0, wait=False)
    script.visible(200005, True)
    for ident in (200006, 200007, 200008):
        script.face(ident, 1, wait=False)
        script.visible(ident, True)
    script.camera(1132, 355)
    script.window(True, force=True)
    script.say(2)

    # Mob charges north; cut to Warden terrace
    script.window(False, force=True)
    for ident in (200005, 200006, 200007, 200008):
        script.face(ident, 1, wait=False)
        script.move(ident, 1132, 120, 4, wait=False)
    script.pause(15)
    for ident in (200005, 200006, 200007, 200008):
        script.visible(ident, False)

    script.face(200009, 0, wait=False)
    script.face(200010, 1, wait=False)
    script.face(200011, 1, wait=False)
    script.visible(200009, True)
    script.visible(200010, True)
    script.visible(200011, True)
    script.camera(1886, 355)
    script.move(200009, 1886, 300, 3)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.window(False, force=True)
    script.face(200009, 0, wait=False)
    script.face(200010, 0, wait=False)
    script.face(200011, 0, wait=False)
    script.move(200010, 1845, 620, 4, wait=False)
    script.move(200011, 1925, 620, 4, wait=False)
    script.move(200009, 1886, 620, 4)
    for ident in (200009, 200010, 200011):
        script.visible(ident, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 13,
        "start_position": [13, 6, 6],
        "dimensions": [42, 20],
        "camera_origin": [58, 58],
        "camera_target": [378, 355],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(20) for x in range(42)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 7 verbatim English pages visually transcribed from N4cHnG0Cn0g:2243.88-2317.88.",
            "audio": "Verified PCM (0.9777): la107_event_emergency.acb.",
            "map": "Shared 298781 room 13 (42x20) reusing revolt quarry + camp gate and holding warden terrace.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Guard", 200100400, source),
            _actor_meta("Warden", 200100500, source),
            _actor_meta("Prisoner A", 200104800, source),
            _actor_meta("Prisoner B", 200104810, source),
            _actor_meta("Prisoner C", 200104820, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [revolt_tex, gate_tex, terrace_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 7-page Coup d'Etat scene (8780701). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "7 verified English pages transcribed verbatim from N4cHnG0Cn0g:2243.88-2317.88.",
            "background": "Reused revolt quarry + camp gate and actor-free warden terrace in 298781 room 13.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_return_of_the_partner(value):
    """Maisie arrives with King Rain and Royal Aldore Soldiers to turn the tide of the labor camp revolt (8780707)."""
    import recreate_story_scenes as r

    mission = "8780707"
    source = "N4cHnG0Cn0g:2321.62-2516.12"
    lines = [
        (2328.750, "Diezell", "Could go either way at this point, but those are good enough odds!"),
        (2332.375, "???", "That's enough!"),
        (2337.375, "Warden", "Finally! Reinforcements!"),
        (2342.875, "Warden", "I hope you enjoyed your little uprising while it lasted, you filth!"),
        (2346.625, "Prisoner", "No... Dammit...!"),
        (2352.500, "Maisie", "Ahoy there, Diezell! How's it going?"),
        (2357.500, "Diezell", "Maisie... I should've known! You couldn't even let me have this, could you?"),
        (2361.000, "Diezell", "How many damn times do you have to make me look so stupid!?"),
        (2365.750, "Maisie", "Aw, Diezell! You should know me better than that! I'm here to save you, dummy!"),
        (2369.375, "Diezell", "What...?"),
        (2377.375, "Maisie", "This dude here is Rain, king of Aldore! He's on our side!"),
        (2382.750, "Warden", "Wh-what!?"),
        (2387.375, "Rain", "All right, men! Time to free the prisoners!"),
        (2390.750, "Rain", "Warden, guards, we would appreciate your cooperation."),
        (2397.500, "Warden", "Wh-what? How dare you!? We stand here amidst MY labor camp! Not yours!"),
        (2405.125, "Warden", "This sacred place is dedicated to the emperor himself! That very same emperor gave me authority here! No king will replace that!"),
        (2409.500, "Warden", "All hail the Aldore emperor!"),
        (2413.750, "Guards", "Hurrah! All hail the Aldore emperor!"),
        (2420.125, "Royal Aldore Soldier", "The king's orders are to save the prisoners! Make sure no harm comes to them or the king!"),
        (2430.125, "Maisie", "Come on, Diezell! We've still got a revolt to finish!"),
        (2432.500, "Diezell", "Heh!"),
        (2434.625, "Diezell", "Then let's go to town on them!"),
        (2464.125, "Maisie", "That's that!"),
        (2467.500, "Diezell", "All right! Nice one!"),
        (2469.750, "Diezell", "Maisie, you really are the best..."),
        (2476.000, "Diezell", "At deserting me! Just disappearing without a word!? What the hell's your excuse this time!?"),
        (2480.500, "Maisie", "I guess you're still mad about that, huh?"),
        (2487.500, "Diezell", "Damn straight! I thought you were just running out on me, and then you bring the king here!?"),
        (2492.250, "Diezell", "What's the big idea!? I gonna beat you within an inch of your life depending on your answer!"),
        (2497.500, "Rain", "In that case, let me explain what happened."),
        (2503.250, "Diezell", "And you...! Why the hell do you look like that guy in the hood...?"),
        (2506.375, "Diezell", "Wait, so you're actually the king!?"),
        (2512.625, "Rain", "You gave me one hell of a scare last time. Truth is, I slipped out of the tower without telling anyone."),
    ]
    ids = {
        "Diezell": 100022000,
        "Maisie": 100022100,
        "???": 100000130,
        "Rain": 100000130,
        "Warden": 200100500,
        "Guards": 200100400,
        "Royal Aldore Soldier": 200100400,
        "Prisoner": 200104800,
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

    avenue_tex = _tex(r, "data/events/art/8780707-camp-avenue.png", "scene_8780707_avenue.png", source)
    objects = [
        _obj("camp avenue", avenue_tex, [0, 0, 640, 1302], [58, 58]),
    ]

    # Avenue at [58, 58], 640x1302, center road x=378.
    actors = [
        _npc(200001, 100022000, [378, 660], True),     # Diezell leading revolt
        _npc(200002, 200104800, [295, 690], True),     # Prisoner left
        _npc(200003, 200104810, [460, 690], True),     # Prisoner right
        _npc(200004, 200100500, [378, 430], True),     # Warden
        _npc(200005, 200100400, [295, 455], True),     # Camp Guard left
        _npc(200006, 200100400, [460, 455], True),     # Camp Guard right
        _npc(200007, 100022100, [378, 120], False),    # Maisie arriving from north
        _npc(200008, 100000130, [330, 120], False),    # King Rain arriving from north
        _npc(200009, 200100400, [250, 140], False),    # Royal Aldore Soldier left
        _npc(200010, 200100400, [440, 140], False),    # Royal Aldore Soldier right
        _npc(200011, 100000130, [378, 760], False),    # King Rain approaching from south post-battle
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 520])
    script.music("la107_event_emergency.acb")
    for ident in (200001, 200002, 200003):
        script.face(ident, 1, wait=False)
    for ident in (200004, 200005, 200006):
        script.face(ident, 0, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Reinforcements arrive from north; Warden rejoices until Maisie steps forward!
    script.window(False, force=True)
    script.camera(378, 390, 2)
    for ident in (200009, 200010):
        script.face(ident, 0, wait=False)
        script.visible(ident, True)
    script.move(200009, 250, 240, 3, wait=False)
    script.move(200010, 440, 240, 3)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.say(4)

    # Maisie steps out in front of the Royal Soldiers
    script.window(False, force=True)
    script.face(200007, 0, wait=False)
    script.visible(200007, True)
    script.move(200007, 378, 260, 3)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)

    # King Rain steps forward beside Maisie!
    script.window(False, force=True)
    script.face(200008, 0, wait=False)
    script.visible(200008, True)
    script.move(200008, 330, 235, 3)
    script.window(True, force=True)
    script.say(10)
    script.face(200004, 1)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)

    # Battle breaks out: soldiers & guards clash off-screen, Maisie runs down to Diezell
    script.window(False, force=True)
    for ident in (200004, 200005, 200006, 200008, 200009, 200010):
        script.visible(ident, False)
    script.move(200007, 420, 560, 4)
    script.camera(378, 620, 2)
    script.window(True, force=True)
    script.say(19)
    script.say(20)
    script.say(21)

    # Post-battle reunion (la102_event_gathering.acb)
    script.window(False, force=True)
    script.visible(200002, False)
    script.visible(200003, False)
    script.music("la102_event_gathering.acb")
    script.move(200001, 340, 410, 3, wait=False)
    script.move(200007, 420, 410, 3, wait=False)
    script.camera(378, 460, 2)
    script.face(200001, 3, wait=False)
    script.face(200007, 2)
    script.window(True, force=True)
    script.say(22)
    script.say(23)
    script.say(24)
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)

    # King Rain approaches from south to explain
    script.window(False, force=True)
    script.face(200011, 1, wait=False)
    script.visible(200011, True)
    script.move(200011, 378, 610, 2)
    script.face(200001, 0, wait=False)
    script.face(200007, 0)
    script.window(True, force=True)
    script.say(29)
    script.say(30)
    script.say(31)
    script.say(32)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 14,
        "start_position": [14, 6, 9],
        "dimensions": [14, 26],
        "camera_origin": [58, 58],
        "camera_target": [378, 520],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(26) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 33 verbatim English pages visually transcribed from N4cHnG0Cn0g:2321.62-2516.12.",
            "audio": "Verified PCM (0.9908): la102_event_gathering.acb (after la107_event_emergency.acb standoff).",
            "map": "Shared 298781 room 14 (14x26) holding stitched actor-free camp avenue backdrop.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
            _actor_meta("Rain", 100000130, source),
            _actor_meta("Warden", 200100500, source),
            _actor_meta("Royal Aldore Soldier", 200100400, source),
            _actor_meta("Prisoner A", 200104800, source),
            _actor_meta("Prisoner B", 200104810, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [avenue_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 33-page Return of the Partner scene (8780707). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "33 verified English pages transcribed verbatim from N4cHnG0Cn0g:2321.62-2516.12.",
            "background": "Stitched actor-free camp avenue backdrop in 298781 room 14.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_maisies_truth(value):
    """Flashback of Maisie begging King Rain to save Diezell, the Warden's last stand, and the prisoners' freedom (8780805)."""
    import recreate_story_scenes as r

    mission = "8780805"
    source = "N4cHnG0Cn0g:2517.0-2759.38"
    lines = [
        (2562.500, "Maisie", "Thank goodness! I thought you'd still be nearby."),
        (2566.000, "Rain", "You're that woman from before..."),
        (2571.125, "Rain", "What happened to the other one?"),
        (2574.875, "Maisie", "I need your help. You're the new king, right?"),
        (2580.750, "Maisie", "You don't have to hide it. I've seen you before."),
        (2585.000, "Rain", "Really? I didn't think my face was that well-known yet."),
        (2590.625, "Maisie", "Please! I need you to save Diezell!"),
        (2595.875, "Maisie", "She was framed for a crime she didn't even do...and then they threw her in a labor camp!"),
        (2611.000, "Maisie", "What? Don't look at me like that! You're making me blush!"),
        (2616.375, "Diezell", "This was your great idea!? Why the hell didn't you just tell me!?"),
        (2620.875, "Maisie", "Cause...y'know..."),
        (2628.000, "Maisie", "I'm hardly ever honest with you as it is. I didn't know what to do if you didn't believe me the one time I tried telling the truth."),
        (2632.000, "Diezell", "What the hell kind of excuse is that?"),
        (2636.250, "Diezell", "But...I'm not really one to talk either..."),
        (2641.875, "Rain", "This labor camp is why I'm here in the first place. I wanted to do something about the situation here."),
        (2646.500, "Rain", "And that's how we wound up supporting your revolt."),
        (2651.125, "Diezell", "All right. I get the whole picture now."),
        (2654.250, "Diezell", "Heh, for a king, you're pretty reckless."),
        (2658.750, "Rain", "I can't just sit around when there are people in need."),
        (2662.625, "Rain", "As a king, and as a knight of Grandshelt."),
        (2668.250, "Diezell", "Grandshelt?"),
        (2673.000, "Warden", "Hey...! This isn't over yet!"),
        (2678.500, "Maisie", "Whoa, seriously? You need to learn when to give up."),
        (2685.250, "Warden", "This is my stronghold...bestowed unto me by our emperor!"),
        (2688.800, "Warden", "And I won't let anyone take it from me!"),
        (2717.750, "Rain", "By my decree, all prisoners of this facility are hereby set free!"),
        (2721.750, "Prisoners", "Hooray! Freedom!"),
        (2725.625, "Prisoners", "At last, we can return to our homes and families!"),
        (2730.875, "Disheveled Prisoner", "I can't believe the king would come all this way to fight for us himself!"),
        (2736.000, "Brawny Prisoner", "Now there's the makings of a true king. A king of the people, for the people."),
        (2741.625, "Troubled Prisoner", "I can't believe we've been set free. I never thought I'd see the day..."),
        (2747.375, "Emaciated Prisoner", "Revolts are built on hope...and we have Diezell to thank for showing us that."),
    ]
    ids = {
        "Maisie": 100022100,
        "Diezell": 100022000,
        "Rain": 100000130,
        "Warden": 200100500,
        "Prisoners": 200104800,
        "Disheveled Prisoner": 200104800,
        "Brawny Prisoner": 200104820,
        "Troubled Prisoner": 200104810,
        "Emaciated Prisoner": 200104820,
    }
    dialogue = []
    for i, (t, name, text) in enumerate(lines):
        # Flashback lines 0..7 feature Cloaked Rain (100000140); present-day lines feature King Rain (100000130)
        actor_id = 100000140 if (name == "Rain" and i < 8) else ids[name]
        dialogue.append({
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(actor_id),
            "native_teller": True,
            "text": text,
        })

    street_tex = _tex(r, "data/events/art/8780507-lamppost-street.png", "scene_8780507_street.png", source)
    avenue_tex = _tex(r, "data/events/art/8780707-camp-avenue.png", "scene_8780707_avenue.png", source)
    objects = [
        _obj("lamppost street", street_tex, [0, 0, 640, 1252], [58, 58]),
        _obj("camp avenue", avenue_tex, [0, 0, 640, 1302], [812, 58]),
    ]

    # Venue 1: lamppost street flashback ([58, 58], center x=378)
    # Venue 2: camp avenue ([812, 58], center x=1132)
    actors = [
        # Venue 1: Flashback
        _npc(200001, 100000140, [300, 620], True),     # Cloaked Rain
        _npc(200002, 100022100, [440, 620], True),     # Maisie
        # Venue 2: Present camp avenue
        _npc(200003, 100022000, [1090, 410], False),   # Diezell
        _npc(200004, 100022100, [1175, 410], False),   # Maisie
        _npc(200005, 100000130, [1132, 600], False),   # King Rain
        _npc(200006, 200100500, [1132, 170], False),   # Warden (last stand)
        # Celebration crowd
        _npc(200007, 200104800, [1020, 740], False),
        _npc(200008, 200104810, [1132, 770], False),
        _npc(200009, 200104820, [1245, 740], False),
        _npc(200010, 200100400, [1050, 320], False),
        _npc(200011, 200100400, [1215, 320], False),
        _npc(200012, 100000130, [1132, 410], False),   # King Rain decreeing freedom
        _npc(200013, 100022000, [1030, 840], False),   # Diezell in celebration crowd
        _npc(200014, 100022100, [980, 900], False),    # Maisie in celebration crowd
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 620])
    script.music("la206_town_bord1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.move(200002, 375, 620, 3)
    script.say(6)
    script.say(7)

    # Return to present-day camp avenue
    script.window(False, force=True)
    script.visible(200001, False)
    script.visible(200002, False)
    script.music("la310_dungeon_bog1.acb")
    script.face(200003, 3, wait=False)
    script.face(200004, 2, wait=False)
    script.face(200005, 1, wait=False)
    for ident in (200003, 200004, 200005):
        script.visible(ident, True)
    script.camera(1132, 490)
    script.window(True, force=True)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.face(200003, 0, wait=False)
    script.face(200004, 0)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)
    script.face(200005, 0)
    script.say(19)
    script.face(200005, 1)
    script.say(20)

    # Warden staggers back up at north end of avenue
    script.window(False, force=True)
    script.face(200006, 0, wait=False)
    script.visible(200006, True)
    script.camera(1132, 340, 2)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(21)
    script.say(22)
    script.say(23)
    script.say(24)

    # After defeating the Warden: King Rain frees all prisoners!
    script.window(False, force=True)
    for ident in (200003, 200004, 200005, 200006):
        script.visible(ident, False)
    script.face(200012, 0, wait=False)
    script.visible(200012, True)
    script.face(200013, 1, wait=False)
    script.face(200014, 1, wait=False)
    script.visible(200013, True)
    script.visible(200014, True)
    for ident in (200007, 200008, 200009):
        script.face(ident, 1, wait=False)
        script.visible(ident, True)
    for ident in (200010, 200011):
        script.face(ident, 0, wait=False)
        script.visible(ident, True)
    script.camera(1132, 560)
    script.window(True, force=True)
    script.say(25)
    script.camera(1132, 740, 2)
    script.say(26)
    script.say(27)
    script.say(28)
    script.say(29)
    script.say(30)
    script.say(31)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 15,
        "start_position": [15, 6, 10],
        "dimensions": [28, 26],
        "camera_origin": [58, 58],
        "camera_target": [378, 620],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(26) for x in range(28)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 32 verbatim English pages visually transcribed from N4cHnG0Cn0g:2517.0-2759.38 (including re-extracted 2585.0s & 2688.8s frames).",
            "audio": "Verified PCM: la206_town_bord1.acb (0.9968) -> la310_dungeon_bog1.acb (0.9830).",
            "map": "Shared 298781 room 15 (28x26) reusing lamppost street flashback and camp avenue.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
            _actor_meta("Rain (Cloaked)", 100000140, source),
            _actor_meta("Rain", 100000130, source),
            _actor_meta("Warden", 200100500, source),
            _actor_meta("Royal Aldore Soldier", 200100400, source),
            _actor_meta("Prisoner A", 200104800, source),
            _actor_meta("Prisoner B", 200104810, source),
            _actor_meta("Prisoner C", 200104820, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [street_tex, avenue_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 32-page Maisie's Truth scene (8780805). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "32 verified English pages transcribed verbatim from N4cHnG0Cn0g:2517.0-2759.38.",
            "background": "Reused stitched lamppost street and camp avenue in 298781 room 15.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_the_kingdoms_new_power(value):
    """Sakura & Nichol scold King Rain, invite Diezell & Maisie to serve the throne, and the pair bicker in the hall (8780807)."""
    import recreate_story_scenes as r

    mission = "8780807"
    source = "N4cHnG0Cn0g:2763.75-3045.62"
    lines = [
        (2768.250, "Sakura", "RAAAIIIN!!!"),
        (2773.375, "Sakura", "Just what in the world were you thinking, sneaking off like that? You ought to be ashamed of yourself!"),
        (2778.625, "Sakura", "It's like nothing we've said has gotten through that thick skull of yours!"),
        (2782.500, "Rain", "I'm sorry! I really am!"),
        (2790.500, "Sakura", "Though, truth be told, I had my doubts that you would sit still..."),
        (2796.750, "Sakura", "And...though I hate to admit it, you did well freeing the labor camp."),
        (2799.500, "Rain", "Sakura..."),
        (2803.250, "Nichol", "Sakura, are you not being too soft on him?"),
        (2811.125, "Nichol", "Putting aside the success at the labor camp, tougher measures are needed to prevent our king from acting of his own accord."),
        (2813.750, "Rain", "N-Nichol..."),
        (2822.625, "Nichol", "You have our gratitude for taking care of Rain."),
        (2826.500, "Maisie", "Uh, I wouldn't go that far."),
        (2830.500, "Diezell", "Yeah, we didn't really do anything..."),
        (2836.250, "Nichol", "And on his recommendation, I would like to invite you two to work with us."),
        (2842.500, "Maisie", "Yeah, that's what we were told, but...you really mean it?"),
        (2846.750, "Diezell", "We were wanted criminals just a few days ago, y'know...?"),
        (2854.500, "Sakura", "Poppycock, all of it. And with such a staffing shortage here, we need all the help we can get!"),
        (2862.750, "Nichol", "As you are aware, we cannot take our eyes off our king for a second without him running off to be someone's knight in shining armor..."),
        (2869.000, "Nichol", "If the two of you could be our watchdogs and keep him from running off again, you would be doing us a great service."),
        (2874.250, "Sakura", "Worrying about him is more than we can bear on top of all our other duties."),
        (2880.125, "Diezell", "Seems like this all has been hard on you too."),
        (2889.375, "Rain", "Well, I don't know about watchdogs...but I'm not one to turn down the company of two lovely women."),
        (2895.250, "Rain", "I mean, on top of a staffing shortage, we have a serious gender imbalance on our hands!"),
        (2902.250, "Nichol", "Rain... Were it not for the crown, I would have great difficulty reminding myself you are king..."),
        (2910.625, "Sakura", "What would poor Lasswell think if he heard you? He was so proud of you for growing out of all that cavorting."),
        (2914.875, "Rain", "Haha! That's just who I am."),
        (2918.625, "Rain", "I mean, it's not like I never tried changing my ways."),
        (2926.000, "Rain", "But I feel more confident about being myself cause of the support of all these people I trust, like Sakura and Nichol."),
        (2929.125, "Rain", "Dawn has just risen on this new era."),
        (2934.625, "Rain", "And I don't want to be the sun, just rising above everyone else. I want to welcome the dawn together with my people."),
        (2938.500, "Rain", "And that means I need all the wisdom I can get to help everyone in my own way."),
        (2944.250, "Sakura", "Boy oh boy... For a king, you sure know how to work your people."),
        (2948.500, "Nichol", "Absolutely unbelievable. You must learn to rethink your methods."),
        (2962.625, "Diezell", "This new king...has a completely different aura from the emperor."),
        (2965.875, "Diezell", "And the fact that I'll be working directly under that same king hasn't really hit me yet."),
        (2972.125, "Maisie", "I've done a lot of things for money in my time, but this really is a first."),
        (2977.000, "Diezell", "Welcoming the dawn together, huh? Working for a king like that wouldn't be so bad."),
        (2984.625, "Maisie", "Such passion. But it suits you, Diezell."),
        (2987.875, "Diezell", "The hell's that supposed to mean? You making fun of me?"),
        (2994.000, "Maisie", "Not at all. This new you is way better. For real."),
        (2999.250, "Maisie", "So...it looks like we'll be partners-in-crime again."),
        (3003.500, "Diezell", "Heh. Just partners. No more crime."),
        (3011.750, "Diezell", "Come to think of it... Why did someone like you know what the king looked like?"),
        (3015.375, "Maisie", "It was all down to one well-paying job."),
        (3019.375, "Maisie", "I think it was around the time I was going to assassinate the emperor."),
        (3021.875, "Diezell", "Y-you did that kind of wet work!?"),
        (3026.625, "Maisie", "As if, dummy."),
        (3029.875, "Diezell", "Another lie!?"),
        (3035.750, "Maisie", "You really are a complete dimwit, aren't you Diezell? You're really starting to make me worried about you."),
        (3040.375, "Diezell", "Shut the hell up! I'm not the serial liar here!"),
    ]
    ids = {
        "Rain": 100000130,
        "Nichol": 100000410,
        "Sakura": 100000610,
        "Diezell": 100022000,
        "Maisie": 100022100,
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

    palace_tex = _tex(r, "data/events/art/8780101-aldore-palace.png", "scene_8780101_palace.png", source)
    objects = [
        _obj("aldore palace", palace_tex, [0, 0, 1002, 1133], [58, 58]),
    ]

    # Palace placed at [58, 58], 1002x1133. Throne at [559, 235], center corridor x=559.
    actors = [
        _npc(200001, 100000130, [559, 235], True),     # King Rain on throne
        _npc(200002, 100000410, [520, 520], True),     # Nichol
        _npc(200003, 100000610, [598, 520], True),     # Sakura
        _npc(200004, 100022000, [520, 820], True),     # Diezell in lower corridor
        _npc(200005, 100022100, [598, 820], True),     # Maisie in lower corridor
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([559, 410])
    script.music("la313_dungeon_firmground1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 1, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.move(200003, 598, 455, 3)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.move(200002, 520, 455, 2)
    script.say(7)
    script.say(8)
    script.say(9)

    # Nichol turns south to address Diezell & Maisie; camera pans down the hall
    script.window(False, force=True)
    script.face(200002, 0, wait=False)
    script.face(200003, 0, wait=False)
    script.move(200002, 520, 580, 2, wait=False)
    script.camera(559, 680, 2)
    script.window(True, force=True)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.move(200003, 598, 580, 2)
    script.say(16)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)

    # Pan back up to King Rain on the throne
    script.window(False, force=True)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.camera(559, 410, 2)
    script.window(True, force=True)
    script.say(21)
    script.say(22)
    script.say(23)
    script.say(24)

    # Prelude BGM enters as Rain speaks of welcoming the dawn together
    script.music("la329_la2_a010_event_Prelude.acb")
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)
    script.say(29)
    script.say(30)
    script.say(31)
    script.say(32)

    # Pan down to Diezell & Maisie in the corridor (la312_dungeon_beach1.acb)
    script.window(False, force=True)
    script.music("la312_dungeon_beach1.acb")
    script.camera(559, 820, 2)
    script.window(True, force=True)
    script.say(33)
    script.say(34)
    script.say(35)
    script.say(36)
    script.face(200005, 2)
    script.say(37)
    script.face(200004, 3)
    script.say(38)
    script.say(39)
    script.say(40)
    script.say(41)
    script.say(42)
    script.move(200005, 598, 770, 2)
    script.face(200005, 0)
    script.say(43)
    script.say(44)
    script.face(200004, 1)
    script.say(45)
    script.say(46)
    script.say(47)
    script.say(48)
    script.move(200004, 540, 770, 4)
    script.face(200004, 3, wait=False)
    script.face(200005, 2)
    script.say(49)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 16,
        "start_position": [16, 9, 7],
        "dimensions": [22, 24],
        "camera_origin": [58, 58],
        "camera_target": [559, 410],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(22)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 50 verbatim English pages visually transcribed from N4cHnG0Cn0g:2763.75-3045.62.",
            "audio": "Verified PCM: la313_dungeon_firmground1.acb (0.9854) -> la329_la2_a010_event_Prelude.acb (0.9949) -> la312_dungeon_beach1.acb (0.9968).",
            "map": "Shared 298781 room 16 (22x24) reusing stitched Aldore palace throne room & corridor.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [palace_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 50-page The Kingdom's New Power scene (8780807). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "50 verified English pages transcribed verbatim from N4cHnG0Cn0g:2763.75-3045.62.",
            "background": "Reused stitched actor-free Aldore palace backdrop in 298781 room 16.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)
