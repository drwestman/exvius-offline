"""Individually authored native story scenes for Season 2 Story Event 878 (Running Through Daybreak).

Covers the first 8 scenes (`8780101`, `8780107`, `8780201`, `8780207`, `8780301`, `8780305`, `8780307`, `8780401`)
on shared map `298781` using `room_id` 0..7.
Script master IDs and versions match surviving Exvius masters (`bundle_summary.json` `resource_versions`).
"""
import hashlib
import json

SCENE_FILES = {
    "8780101": ("398780101", "878010101", 2),
    "8780107": ("398780102", "878010102", 2),
    "8780201": ("398780201", "878020101", 2),
    "8780207": ("398780202", "878020102", 3),
    "8780301": ("398780301", "878030101", 2),
    "8780305": ("398780302", "878030102", 2),
    "8780307": ("398780303", "878030103", 2),
    "8780401": ("398780401", "878040101", 2),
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
    if mission == "8780101":
        return native_legacy_of_misfortunes(value)
    if mission == "8780107":
        return native_surrender(value)
    if mission == "8780201":
        return native_witness(value)
    if mission == "8780207":
        return native_destined_reunion(value)
    if mission == "8780301":
        return native_shady_invitation(value)
    if mission == "8780305":
        return native_secret_to_a_prison_break(value)
    if mission == "8780307":
        return native_the_best_result(value)
    if mission == "8780401":
        return native_partner(value)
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


def native_legacy_of_misfortunes(value):
    """Nichol & Sakura's reports, Aldore reforms, and King Rain on the throne (8780101)."""
    import recreate_story_scenes as r

    mission = "8780101"
    source = "N4cHnG0Cn0g:0.5-224.125"
    lines = [
        (5.750, "Aldore Special Forces", "Yes, sir! We'll start moving across all regions of Paladia right away."),
        (9.875, "Nichol", "Very good. This is sure to be a trying mission, but I have faith in you."),
        (14.500, "Aldore Special Forces", "You can count on us. We serve our nation and its people with pride."),
        (15.500, "Nichol", "Er..."),
        (19.625, "Aldore Special Forces", "Forgive me, sir. I spoke out of turn."),
        (30.125, "Aldore Messenger", "Nothing more to report."),
        (32.000, "Sakura", "Hmm..."),
        (36.750, "Aldore Messenger", "This failure is a result of our own incompetence. Forgive us."),
        (41.625, "Sakura", "No, you did just fine. I'm quite confident you did all that you could."),
        (47.625, "Sakura", "What you need now is a good, long rest. I'll think about our next step in the meantime."),
        (50.250, "Aldore Messenger", "Yes, ma'am."),
        (61.375, "Nichol", "All right, let us share our own reports."),
        (63.875, "Sakura", "Yes, let's."),
        (70.750, "Nichol", "Our time frame forced us to rush the military reforms I spoke with you about, but they are now being relayed across the land with due haste."),
        (78.625, "Nichol", "We can expect them to meet their fair share of backlash, perhaps some of it turbulent. I suspect it will take some time before we see widespread acceptance..."),
        (87.500, "Sakura", "Well, the emperor's dictatorship is all they've known for so long. Aldore wasn't built in a day, so we can't expect them to change their minds so quickly."),
        (93.250, "Sakura", "For now, we just need to show them that times are changing. One step at a time, as long as it takes."),
        (94.875, "Nichol", "Right. I agree."),
        (101.750, "Sakura", "Sure is giving me a headache, though. Things are starting to calm down compared to when we started, but boy oh boy..."),
        (108.500, "Sakura", "Between the Magistellus facility, Crystallis, and Georl..."),
        (112.375, "Sakura", "We're up to our necks in the empire's wicked legacy."),
        (119.500, "Nichol", "Indeed. I am grateful we have Gungan's support. Our diplomatic efforts would hardly have been the same without them."),
        (124.375, "Sakura", "I'll say. We'll need to pay King Yashka a visit once things settle down here."),
        (129.875, "Nichol", "And what of your side? You just received a report from Georl, if I understand correctly."),
        (133.750, "Sakura", "I did, about the forced labor camp situation. We expected a complete release of the prisoners by now, but..."),
        (138.625, "Sakura", "By the look of things, the guards aren't willing to free them."),
        (144.500, "Sakura", "The new Aldore simply doesn't mean anything to them. They only recognize the authority of the emperor."),
        (147.875, "Sakura", "I was hoping to have this settled quickly without any complications..."),
        (154.500, "Nichol", "We ought to avoid conflict given the current instability. As cold as it sounds, perhaps we will have to let this be for now."),
        (164.000, "Rain", "Well, how about I just go there myself then?"),
        (166.750, "Sakura", "Not a chance!"),
        (170.625, "Nichol", "Out of the question!"),
        (175.625, "Nichol", "Rain, did I not recently explain to you in detail what your new role entails?"),
        (182.625, "Sakura", "You are no longer a mere knight. At times like these, the king can hardly leave his throne just because he feels like it!"),
        (188.250, "Rain", "A-all right, all right... You don't have to get mad..."),
        (196.125, "Sakura", "Just bear with us, dear. We're rebuilding an entire world, and we need our king to play his part."),
        (200.000, "Rain", "Yeah... I get it."),
        (205.875, "Rain", "You already let me run off with Fina and Lasswell, I guess. So I'll play my part from here on out."),
        (216.500, "Rain", "(I get it, but...being stuck here like this... It's just unbearable.)"),
        (221.500, "Rain", "(Who knows how many people in Paladia are still suffering right now?)"),
    ]
    ids = {
        "Rain": 100000130,
        "Nichol": 100000410,
        "Sakura": 100000610,
        "Aldore Special Forces": 200100400,
        "Aldore Messenger": 200100400,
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

    # Palace placed at [58, 58], size 1002x1133.
    # Left walkway ~ x=140..360, center corridor ~ x=559, right walkway ~ x=760..980, throne ~ [559, 232]
    actors = [
        _npc(200001, 100000410, [340, 910], True),   # Nichol on left walkway
        _npc(200002, 200100400, [215, 895], True),   # Special Forces A
        _npc(200003, 200100400, [190, 935], True),   # Special Forces B
        _npc(200004, 100000610, [780, 910], True),   # Sakura on right walkway
        _npc(200005, 200100400, [905, 895], True),   # Messenger A
        _npc(200006, 200100400, [930, 935], True),   # Messenger B
        _npc(200007, 100000130, [559, 235], True),   # King Rain on throne
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([320, 820])
    script.music("la210_la2_a002_town_S.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 3, wait=False)
    script.face(200004, 3, wait=False)
    script.face(200005, 2, wait=False)
    script.face(200006, 2, wait=False)
    script.face(200007, 0, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)

    # Special forces depart south, camera pans across center corridor to Sakura on right walkway
    script.window(False, force=True)
    script.move(200002, 215, 1120, 3, wait=False)
    script.move(200003, 190, 1140, 3)
    script.visible(200002, False)
    script.visible(200003, False)
    script.camera(800, 820, 3)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)

    # Messengers depart south; Nichol & Sakura walk into the center corridor together
    script.window(False, force=True)
    script.move(200005, 905, 1120, 3, wait=False)
    script.move(200006, 930, 1140, 3)
    script.visible(200005, False)
    script.visible(200006, False)
    script.camera(559, 820, 3)
    script.move(200001, 520, 910, 2, wait=False)
    script.move(200004, 598, 910, 2)
    script.face(200001, 3, wait=False)
    script.face(200004, 2)
    script.window(True, force=True)
    script.say(11)
    script.say(12)

    # Walk north up the center corridor toward the throne stairs
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.move(200001, 520, 620, 2, wait=False)
    script.move(200004, 598, 620, 2, wait=False)
    script.camera(559, 640, 2)
    script.window(True, force=True)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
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

    # Pan up to reveal King Rain on the throne
    script.window(False, force=True)
    script.camera(559, 430, 2)
    script.window(True, force=True)
    script.say(29)
    script.move(200001, 520, 560, 3, wait=False)
    script.move(200004, 598, 560, 3)
    script.say(30)
    script.say(31)
    script.say(32)
    script.say(33)
    script.say(34)
    script.say(35)
    script.say(36)
    script.say(37)

    # Nichol & Sakura turn to address incoming soldiers below; Rain thinks privately on throne
    script.window(False, force=True)
    script.face(200001, 0, wait=False)
    script.face(200004, 0)
    script.pause(15)
    script.window(True, force=True)
    script.say(38)
    script.say(39)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 0,
        "start_position": [0, 5, 14],
        "dimensions": [22, 24],
        "camera_origin": [58, 58],
        "camera_target": [320, 820],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(22)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 40 verbatim English pages visually transcribed from N4cHnG0Cn0g:0.5-224.125.",
            "audio": "Verified PCM (0.9710): la210_la2_a002_town_S.acb.",
            "map": "Shared 298781 room 0 (22x24) holding stitched Aldore palace walkways and throne room.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [palace_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 40-page A Legacy of Misfortunes scene (8780101). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "40 verified English pages transcribed verbatim from N4cHnG0Cn0g:0.5-224.125.",
            "background": "Stitched actor-free Aldore palace walkways & throne backdrop in 298781 room 0.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_surrender(value):
    """Villager woman discovers Diezell in the alley, followed by the soldiers' ambush (8780107)."""
    import recreate_story_scenes as r

    mission = "8780107"
    source = "N4cHnG0Cn0g:237.875-348.375"
    lines = [
        (247.000, "Villager Woman", "Hey, I know you. You're from around here, right? I'm sure I know your name..."),
        (255.000, "Villager Woman", "Say...what are you doing over there?"),
        (259.500, "???", "*Gasp!*"),
        (264.500, "Villager Woman", "Th-that...that person's not... They're not dead, are they?"),
        (268.500, "???", "Hey. Don't make a ruckus... I..."),
        (272.000, "Villager Woman", "Aaah! Help! Someone!"),
        (273.375, "Villager Woman", "Murderer on the loose!"),
        (278.500, "Villager Woman", "Diezell's gone mad!"),
        (327.625, "Aldore Soldier", "Give it up! You've got nowhere to run!"),
        (333.625, "Diezell", "God...dammit!"),
        (339.000, "Diezell", "Agh...!"),
        (344.250, "Diezell", "But it wasn't...it wasn't me..."),
        (347.000, "Aldore Soldier", "Quiet!"),
    ]
    ids = {
        "Villager Woman": 200105100,
        "???": 100022000,
        "Diezell": 100022000,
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

    alley_tex = _tex(r, "data/events/art/8780107-industrial-alley.png", "scene_8780107_alley.png", source)
    ambush_tex = _tex(r, "data/events/art/8780107-ambush-courtyard.png", "scene_8780107_ambush.png", source)
    objects = [
        _obj("industrial alley", alley_tex, [0, 0, 640, 1402], [58, 58]),
        _obj("ambush courtyard", ambush_tex, [0, 0, 640, 1199], [812, 58]),
    ]

    # Venue 1 (alley at [58, 58], 640x1402, center x=378)
    # Venue 2 (ambush courtyard at [812, 58], 640x1199, center x=1132)
    actors = [
        _npc(200001, 200105100, [378, 1280], True),    # Villager Woman walking north
        _npc(200002, 100022000, [378, 390], True),     # Diezell in north alley
        # Venue 2: Surrender ambush
        _npc(200003, 100022000, [1132, 650], False),   # Diezell cornered
        _npc(200004, 200100400, [1060, 740], False),   # Soldier left
        _npc(200005, 200100400, [1204, 740], False),   # Soldier right
        _npc(200006, 200100400, [1132, 510], False),   # Soldier north
        _npc(200007, 200100400, [1132, 810], False),   # Soldier south
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 1080])
    script.music("la317_dungeon_ruins1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.move(200001, 378, 920, 2)
    script.window(True, force=True)
    script.say(0)

    # Woman walks further north toward the alley
    script.window(False, force=True)
    script.move(200001, 378, 620, 2, wait=False)
    script.camera(378, 620, 2)
    script.window(True, force=True)
    script.say(1)
    script.camera(378, 460, 2)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.face(200001, 0, wait=False)
    script.move(200001, 378, 1280, 4, wait=False)
    script.say(6)
    script.visible(200001, False)
    script.move(200002, 378, 490, 2)
    script.say(7)

    # Cut to Surrender ambush courtyard
    script.window(False, force=True)
    script.visible(200002, False)
    for ident, d in ((200003, 0), (200004, 1), (200005, 1), (200006, 0), (200007, 1)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(1132, 650)
    script.window(True, force=True)
    script.say(8)
    script.say(9)

    # Soldiers close in around Diezell
    script.window(False, force=True)
    script.move(200004, 1082, 665, 3, wait=False)
    script.move(200005, 1182, 665, 3, wait=False)
    script.move(200006, 1132, 580, 3, wait=False)
    script.move(200007, 1132, 725, 3)
    script.window(True, force=True)
    script.say(10)
    script.say(11)
    script.say(12)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 1,
        "start_position": [1, 6, 18],
        "dimensions": [28, 28],
        "camera_origin": [58, 58],
        "camera_target": [378, 1080],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(28)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 13 verbatim English pages visually transcribed from N4cHnG0Cn0g:237.875-348.375.",
            "audio": "Verified PCM (0.9219): la317_dungeon_ruins1.acb.",
            "map": "Shared 298781 room 1 (28x28) holding stitched industrial alley and ambush courtyard.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Villager Woman", 200105100, source),
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Aldore Soldier", 200100400, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [alley_tex, ambush_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 13-page Surrender scene (8780107). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "13 verified English pages transcribed verbatim from N4cHnG0Cn0g:237.875-348.375.",
            "background": "Stitched actor-free industrial alley and ambush courtyard in 298781 room 1.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_witness(value):
    """Aldore interrogation with the hooded witness, then Diezell locked in a dark prison cell (8780201)."""
    import recreate_story_scenes as r

    mission = "8780201"
    source = "N4cHnG0Cn0g:350.0-525.125"
    lines = [
        (359.250, "Aldore Soldier", "So, let me get this straight. You refuse to admit to any crime here?"),
        (364.125, "Diezell", "How many times do I gotta tell you? I didn't do it, all right?"),
        (369.750, "Aldore Soldier", "If it wasn't you, then why did you run?"),
        (376.375, "Diezell", "Like you pigs would listen to me."),
        (378.625, "Diezell", "And surprise, surprise. You didn't."),
        (384.375, "Aldore Soldier", "Hmph. Why should we?\nI can't think of any reason to trust you in the first place."),
        (391.375, "Aldore Soldier", "Attempting to flee, resisting arrest, obstructing of justice. Not to mention your bad reputation..."),
        (394.125, "Aldore Soldier", "We even have a witness."),
        (399.125, "Diezell", "That hysteric woman who screamed when she saw me? You call that a witness?"),
        (404.750, "Aldore Soldier", "Not at all. She only reported the crime."),
        (407.500, "Diezell", "What...?"),
        (417.625, "Young Aldore Soldier", "Excuse me, sir. The witness, as requested."),
        (424.000, "Young Aldore Soldier", "Well? Is this the person you saw?"),
        (430.250, "Hooded Person", "Yes, that's definitely her."),
        (434.125, "Hooded Person", "I was so terrified that I left the scene without saying a word..."),
        (439.375, "Hooded Person", "But I know what I saw. She's the one who did it. She killed that soldier."),
        (444.125, "Diezell", "What the hell!? That's not true!"),
        (448.875, "Aldore Soldier", "Thank you, citizen. It was brave of you to come forward."),
        (459.000, "Diezell", "Who the hell are you!? Get back here, you bastard! Show me your face!"),
        (467.625, "Aldore Soldier", "That's not how it works, I'm afraid. We keep such upstanding witnesses like her under protection from criminals like you."),
        (472.500, "Aldore Soldier", "So with that, the question of your innocence has been put to rest."),
        (478.500, "Aldore Soldier", "You are a callous murderer and an unrepentant liar, and you'll have plenty of time to reflect on it behind bars."),
        (512.375, "Diezell", "I've been set up..."),
        (517.875, "Diezell", "Witness, my ass..."),
        (522.625, "Diezell", "How the hell do you witness something that didn't happen?"),
    ]
    ids = {
        "Diezell": 100022000,
        "Aldore Soldier": 200100410,
        "Young Aldore Soldier": 200100400,
        "Hooded Person": 100000900,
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

    inter_tex = _tex(r, "data/events/art/8780201-interrogation-hall.png", "scene_8780201_interrogation.png", source)
    cell_tex = _tex(r, "data/events/art/8780201-prison-cell.png", "scene_8780201_cell.png", source)
    objects = [
        _obj("interrogation hall", inter_tex, [0, 0, 640, 720], [58, 58]),
        _obj("prison cell", cell_tex, [0, 0, 952, 971], [812, 58]),
    ]

    # Venue 1 (interrogation hall at [58, 58], 640x720, center x=378)
    # Venue 2 (prison cell at [812, 58], 952x971, cell center x=1288)
    actors = [
        _npc(200001, 100022000, [378, 250], True),     # Diezell behind table
        _npc(200002, 200100410, [378, 455], True),     # Interrogating Aldore Officer
        _npc(200003, 200100400, [160, 235], True),     # Guard left
        _npc(200004, 200100400, [595, 235], True),     # Guard right
        _npc(200005, 200100400, [120, 650], False),    # Young Aldore Soldier in lower corridor
        _npc(200006, 100000900, [120, 650], False),    # Hooded Person witness
        # Venue 2: Prison cell
        _npc(200007, 100022000, [1288, 430], False),   # Diezell in dark cell
        _npc(200008, 200100500, [1248, 860], False),   # Prison Guard A outside bars
        _npc(200009, 200100500, [1328, 860], False),   # Prison Guard B outside bars
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 360])
    script.music("la104_event_wrongness.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.move(200002, 378, 420, 2)
    script.say(2)
    script.say(3)
    script.say(4)
    script.move(200002, 430, 420, 2)
    script.face(200002, 1)
    script.say(5)
    script.move(200002, 326, 420, 2)
    script.face(200002, 1)
    script.say(6)
    script.say(7)
    script.say(8)
    script.move(200002, 378, 420, 2)
    script.face(200002, 1)
    script.say(9)
    script.say(10)

    # Pan down slightly to reveal lower observation corridor; Young Soldier brings Hooded Person
    script.window(False, force=True)
    script.camera(378, 440, 2)
    script.face(200005, 3, wait=False)
    script.face(200006, 3, wait=False)
    script.visible(200005, True)
    script.move(200005, 378, 650, 2, wait=False)
    script.visible(200006, True)
    script.move(200006, 330, 650, 2)
    script.face(200005, 1, wait=False)
    script.face(200006, 1)
    script.window(True, force=True)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)

    # Witness departs west; Diezell lunges around table and guards restrain her
    script.window(False, force=True)
    script.face(200006, 2, wait=False)
    script.face(200005, 2, wait=False)
    script.move(200006, 100, 650, 3, wait=False)
    script.move(200005, 100, 650, 3, wait=False)
    script.move(200001, 250, 440, 4)
    script.visible(200005, False)
    script.visible(200006, False)
    script.move(200003, 210, 440, 4, wait=False)
    script.move(200004, 290, 440, 4)
    script.window(True, force=True)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)

    # Cut to dark prison cell; guards walk away outside the bars
    script.window(False, force=True)
    for ident in (200001, 200002, 200003, 200004):
        script.visible(ident, False)
    script.music("la304_dungeon_tower1.acb")
    script.face(200007, 0, wait=False)
    script.face(200008, 3, wait=False)
    script.face(200009, 3, wait=False)
    script.visible(200007, True)
    script.visible(200008, True)
    script.visible(200009, True)
    script.camera(1288, 600)
    script.move(200008, 1620, 860, 2, wait=False)
    script.move(200009, 1680, 860, 2)
    script.visible(200008, False)
    script.visible(200009, False)
    script.camera(1288, 430, 2)
    script.window(True, force=True)
    script.say(22)
    script.face(200007, 2)
    script.say(23)
    script.face(200007, 0)
    script.say(24)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 2,
        "start_position": [2, 6, 6],
        "dimensions": [34, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 360],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(34)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 25 verbatim English pages visually transcribed from N4cHnG0Cn0g:350.0-525.125.",
            "audio": "Verified PCM: la104_event_wrongness.acb (0.9883) -> la304_dungeon_tower1.acb (0.9971).",
            "map": "Shared 298781 room 2 (34x22) holding stitched interrogation hall and prison cell.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [inter_tex, cell_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 25-page Witness scene (8780201). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "25 verified English pages transcribed verbatim from N4cHnG0Cn0g:350.0-525.125.",
            "background": "Stitched actor-free interrogation hall and dark prison cell in 298781 room 2.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_destined_reunion(value):
    """Maisie thrown into Diezell's prison cell and revealed as the false witness (8780207)."""
    import recreate_story_scenes as r

    mission = "8780207"
    source = "N4cHnG0Cn0g:594.125-792.0"
    lines = [
        (600.625, "Diezell", "So... I guess this is how it ends..."),
        (605.375, "Diezell", "Being left to rot in some hellhole prison, and for some murder I didn't even commit."),
        (609.875, "Diezell", "Hah. What the hell did I do to deserve this?"),
        (616.625, "???", "Hey buddy... Can I have a private cell at least?"),
        (621.375, "Aldore Prison Guard", "Shut up and keep walking if you know what's good for you."),
        (643.375, "Aldore Prison Guard", "Welcome to your new home. Be good to your roommate, now."),
        (653.875, "???", "Well that's easy for you to say! How am I supposed to sleep with someone else in my space?"),
        (658.000, "Aldore Prison Guard", "Shut it. You don't get to make the decisions here."),
        (667.250, "Aldore Prison Guard", "And Diezell, you'd better not start any trouble."),
        (677.375, "Diezell", "Tch, like hell I would..."),
        (681.625, "Smiling Woman", "No way... What are the odds?"),
        (685.500, "Diezell", "Of what? Stop staring at me like that."),
        (690.375, "Smiling Woman", "I can't believe it. I never dreamed I'd run into you again."),
        (696.250, "Diezell", "Did you hit your head or something? I don't remember seeing your dumbass grin anywhere before."),
        (704.500, "Smiling Woman", "Aw, come on, Diezell! You don't remember this voice? The one that got your life flipped turned upside down!"),
        (709.625, "Diezell", "What...do you mean?"),
        (719.375, "Smiling Woman", "\"Yes, that's definitely her.\" \"I know what I saw.\" \"She killed that soldier.\""),
        (724.375, "Smiling Woman", "Ta-da! All me!"),
        (730.875, "Diezell", "That testimony... And that voice...!"),
        (743.750, "Smiling Woman", "Hooray! So you do remember me?"),
        (748.000, "Diezell", "You rotten witch! You're the one who set me up!"),
        (752.875, "Maisie", "Name's Maisie! Nice to meet you face-to-face at last!"),
        (758.875, "Diezell", "Go to hell! I'll teach you to set me up!"),
        (768.625, "Maisie", "Whoa, take it easy! I got thrown in here just like you, remember?"),
        (777.125, "Diezell", "And? Why are you here then?"),
        (782.875, "Maisie", "I got framed too! Ironic. I could frame others, but I got framed myself."),
        (789.750, "Maisie", "So, now that we're here, why don't we find a way out together?"),
    ]
    ids = {
        "Diezell": 100022000,
        "???": 100022100,
        "Smiling Woman": 100022100,
        "Maisie": 100022100,
        "Aldore Prison Guard": 200100500,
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

    cell_tex = _tex(r, "data/events/art/8780201-prison-cell.png", "scene_8780201_cell.png", source)
    objects = [
        _obj("prison cell", cell_tex, [0, 0, 952, 971], [58, 58]),
    ]

    # Cell placed at [58, 58], 952x971. Cell center x=534, floor y=340..540, corridor y=870
    actors = [
        _npc(200001, 100022000, [340, 420], True),     # Diezell in cell
        _npc(200002, 100022100, [780, 870], False),    # Maisie marched in from east corridor
        _npc(200003, 200100500, [720, 870], False),    # Guard A
        _npc(200004, 200100500, [840, 870], False),    # Guard B
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([534, 430])
    script.music("la306_dungeon_sewer1.acb")
    script.face(200001, 0, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.move(200001, 410, 420, 2)
    script.face(200001, 0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)

    # Pan down to corridor; guards escort Maisie to the cell door
    script.window(False, force=True)
    script.camera(534, 720, 2)
    for ident in (200002, 200003, 200004):
        script.face(ident, 2, wait=False)
        script.visible(ident, True)
    script.move(200003, 495, 870, 2, wait=False)
    script.move(200002, 534, 870, 2, wait=False)
    script.move(200004, 575, 870, 2)
    script.face(200003, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200004, 1)
    script.music("la337_la3_n001_event_Comedy_001.acb")
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.say(7)

    # Maisie enters cell; guards warn Diezell and leave
    script.window(False, force=True)
    script.move(200002, 560, 450, 2)
    script.face(200002, 2)
    script.window(True, force=True)
    script.say(8)
    script.window(False, force=True)
    script.face(200003, 3, wait=False)
    script.face(200004, 3, wait=False)
    script.move(200003, 860, 870, 2, wait=False)
    script.move(200004, 900, 870, 2)
    script.visible(200003, False)
    script.visible(200004, False)
    script.camera(534, 430, 2)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(9)
    script.say(10)
    script.say(11)
    script.move(200002, 534, 360, 2)
    script.face(200002, 0)
    script.say(12)
    script.move(200001, 534, 470, 2)
    script.face(200001, 1)
    script.say(13)
    script.say(14)
    script.say(15)

    # Reveal: wrongness BGM kicks in!
    script.music("la104_event_wrongness.acb")
    script.say(16)
    script.say(17)
    script.say(18)
    script.say(19)
    script.move(200001, 534, 420, 3)
    script.say(20)
    script.say(21)
    script.say(22)

    # Maisie dodges south past Diezell
    script.window(False, force=True)
    script.move(200002, 534, 490, 4, wait=False)
    script.move(200001, 534, 360, 3)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.window(True, force=True)
    script.say(23)
    script.say(24)
    script.say(25)
    script.say(26)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 3,
        "start_position": [3, 9, 7],
        "dimensions": [22, 22],
        "camera_origin": [58, 58],
        "camera_target": [534, 430],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(22)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 27 verbatim English pages visually transcribed from N4cHnG0Cn0g:594.125-792.0.",
            "audio": "Verified PCM: la306_dungeon_sewer1.acb (0.9975) -> la337_la3_n001_event_Comedy_001.acb (0.9722) -> la104_event_wrongness.acb (0.9963).",
            "map": "Shared 298781 room 3 (22x22) reusing stitched prison cell backdrop.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
            _actor_meta("Aldore Prison Guard", 200100500, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [cell_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 27-page Destined Reunion scene (8780207). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "27 verified English pages transcribed verbatim from N4cHnG0Cn0g:594.125-792.0.",
            "background": "Reused stitched actor-free prison cell backdrop in 298781 room 3.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_shady_invitation(value):
    """Maisie keeps pitching a prison break to Diezell across the cell, exercise yard, and dining hall (8780301)."""
    import recreate_story_scenes as r

    mission = "8780301"
    source = "N4cHnG0Cn0g:794.0-916.875"
    lines = [
        (799.000, "Maisie", "So, now that we're here, why don't we find a way out together?"),
        (802.875, "Diezell", "Shove it."),
        (811.375, "Maisie", "Aw, why not? I mean, I know some people start to feel, you know, acclimatized after a while, but..."),
        (816.000, "Diezell", "Don't you dare look at me like I'm crazy!"),
        (821.750, "Diezell", "You're the crazy one if you think I'd work with someone who accused me of a crime I didn't even commit!"),
        (831.000, "Maisie", "Come on, I told you! I was tricked too!"),
        (835.875, "Maisie", "They said they would pay me! It was like, go to work, give false testimony, get paid, go home!"),
        (841.875, "Maisie", "But once I did what they wanted, bam! They lock me up with you. Some people, right?"),
        (848.500, "Diezell", "Look in the mirror. You're one of those \"some people\" yourself. Serves you right."),
        (863.625, "Maisie", "Okay, so I'll admit I feel a little guilty about helping them frame you and all that."),
        (866.875, "Maisie", "But that's why I said we should break out together!"),
        (870.625, "Diezell", "H-hey...! Not here, dumbass!"),
        (875.125, "Maisie", "Whoa, what're you panicking about? Suddenly you want to team up with me that bad?"),
        (881.125, "Diezell", "For crying out... No! Don't talk like you know me!"),
        (885.875, "Maisie", "I don't, but...I thought maybe we could start by clearing things up."),
        (893.000, "Maisie", "I just... It's not easy to make ends meet, y'know? I was desperate."),
        (897.375, "Diezell", "I swear, if this is another damn lie of yours..."),
        (903.875, "Maisie", "It's not...but I guess I deserve that. I can't help it now though. I'm kind of used to not being trusted."),
        (911.875, "Maisie", "Maybe it's just because I have this carefree look on my face all the time, but I always seem to give people the wrong idea. I was born this way though."),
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

    cell_tex = _tex(r, "data/events/art/8780201-prison-cell.png", "scene_8780201_cell.png", source)
    yard_tex = _tex(r, "data/events/art/8780301-prison-yard.png", "scene_8780301_yard.png", source)
    dining_tex = _tex(r, "data/events/art/8780301-dining-hall.png", "scene_8780301_dining.png", source)
    objects = [
        _obj("prison cell", cell_tex, [0, 0, 952, 971], [58, 58]),
        _obj("prison yard", yard_tex, [0, 0, 640, 593], [1102, 58]),
        _obj("dining hall", dining_tex, [0, 0, 640, 971], [1856, 58]),
    ]

    # Venue 1: cell ([58, 58], center [534, 430])
    # Venue 2: prison yard ([1102, 58], 640x593, center [1422, 355])
    # Venue 3: dining hall ([1856, 58], 640x971, center [2176, 355])
    actors = [
        # Venue 1: Cell
        _npc(200001, 100022000, [534, 360], True),
        _npc(200002, 100022100, [534, 480], True),
        # Venue 2: Prison yard
        _npc(200003, 100022100, [1495, 290], False),   # Maisie
        _npc(200004, 100022000, [1565, 290], False),   # Diezell
        _npc(200005, 200104800, [1240, 320], False),   # Prisoner A
        _npc(200006, 200104810, [1305, 320], False),   # Prisoner B
        # Venue 3: Dining hall
        _npc(200007, 100022000, [2150, 305], False),   # Diezell at table
        _npc(200008, 100022100, [2230, 305], False),   # Maisie at table
        _npc(200009, 200100500, [2176, 155], False),   # Guard watching from north
        _npc(200010, 200104820, [2020, 790], False),   # Prisoner at lower table
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([534, 430])
    script.music("la337_la3_n001_event_Comedy_001.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.move(200001, 534, 415, 3)
    script.say(3)
    script.say(4)

    # Cut to prison yard
    script.window(False, force=True)
    script.visible(200001, False)
    script.visible(200002, False)
    for ident, d in ((200003, 3), (200004, 2), (200005, 3), (200006, 2)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(1422, 355)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)

    # Cut to dining hall
    script.window(False, force=True)
    for ident in (200003, 200004, 200005, 200006):
        script.visible(ident, False)
    for ident, d in ((200007, 0), (200008, 0), (200009, 0), (200010, 0)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(2176, 355)
    script.window(True, force=True)
    script.say(9)
    script.say(10)
    script.face(200007, 3)
    script.say(11)
    script.face(200008, 2)
    script.say(12)
    script.say(13)
    script.face(200008, 0)
    script.say(14)
    script.say(15)
    script.face(200007, 3)
    script.say(16)
    script.say(17)
    script.say(18)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 4,
        "start_position": [4, 9, 7],
        "dimensions": [46, 22],
        "camera_origin": [58, 58],
        "camera_target": [534, 430],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(46)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 19 verbatim English pages visually transcribed from N4cHnG0Cn0g:794.0-916.875.",
            "audio": "Verified PCM (0.9976): la337_la3_n001_event_Comedy_001.acb.",
            "map": "Shared 298781 room 4 (46x22) holding prison cell, exercise yard, and dining hall.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
            _actor_meta("Prisoner A", 200104800, source),
            _actor_meta("Prisoner B", 200104810, source),
            _actor_meta("Prisoner C", 200104820, source),
            _actor_meta("Aldore Prison Guard", 200100500, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [cell_tex, yard_tex, dining_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 19-page Shady Invitation scene (8780301). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "19 verified English pages transcribed verbatim from N4cHnG0Cn0g:794.0-916.875.",
            "background": "Reused prison cell + stitched actor-free prison yard and dining hall in 298781 room 4.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_secret_to_a_prison_break(value):
    """Cell tunnel breakout agreement, sewer passage with Metis, and Maisie using Diezell as bait (8780305)."""
    import recreate_story_scenes as r

    mission = "8780305"
    source = "N4cHnG0Cn0g:919.625-1145.0"
    lines = [
        (922.625, "Maisie", "I know you have no reason to trust me, but just let me know if you change your mind, okay?"),
        (932.500, "Diezell", "Forget it. You want out? Find your own way."),
        (940.875, "Maisie", "And leave you behind? After putting you in here? That's not right."),
        (948.625, "Diezell", "Just how easy do you think it is to escape from here, anyway?"),
        (953.250, "Diezell", "If any dimwit could do it as easily as you say it, the whole prison would be empty by now."),
        (960.000, "Maisie", "Well none of them have ever had a friend like me!"),
        (966.000, "Diezell", "What?"),
        (976.250, "Maisie", "Phenomenal terrestrial powers! Itty bitty little tunnels! That's exactly the kind of thing I'm good at!"),
        (986.750, "Diezell", "Ugh... I'm going to regret this..."),
        (992.500, "Diezell", "But I guess it's either that or rot in here under false charges. You put me in here, you get me out."),
        (999.875, "Maisie", "Hooray! It's a deal!"),
        (1001.375, "Maisie", "Well then..."),
        (1014.500, "Maisie", "No time like the present! Let's blow this joint!"),
        (1019.125, "Diezell", "What? Now!? Are you crazy!?"),
        (1075.000, "Diezell", "Ugh...! I guess they were bound to have one of those in case of a breakout..."),
        (1077.250, "Diezell", "Any ideas, Maisie?"),
        (1088.125, "Diezell", "Hm...? The hell?"),
        (1092.875, "Diezell", "No...way... That little...!"),
        (1103.875, "Maisie", "Nothing like a muscle head to be the bait!"),
        (1110.500, "Maisie", "That's the secret to a successful breakout!"),
        (1125.000, "Diezell", "Double-crossing snake! She pulled a fast one on me!"),
        (1143.500, "Diezell", "I swear, I'm gonna knock her face in!"),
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

    cell_tex = _tex(r, "data/events/art/8780201-prison-cell.png", "scene_8780201_cell.png", source)
    sewer_tex = _tex(r, "data/events/art/8780305-sewer-passage.png", "scene_8780305_sewer.png", source)
    corr_tex = _tex(r, "data/events/art/8780305-escape-corridor.png", "scene_8780305_corridor.png", source)
    objects = [
        _obj("prison cell", cell_tex, [0, 0, 952, 971], [58, 58]),
        _obj("sewer passage", sewer_tex, [0, 0, 652, 1372], [1102, 58]),
        _obj("escape corridor", corr_tex, [0, 0, 640, 593], [1856, 58]),
    ]

    # Venue 1: cell ([58, 58], left bed x=170, right bed x=898, center x=534)
    # Venue 2: sewer passage ([1102, 58], 652x1372, center x=1428, Metis at top y=195)
    # Venue 3: horizontal escape corridor ([1856, 58], 640x593, center [2176, 355])
    actors = [
        # Venue 1: Cell
        _npc(200001, 100022000, [215, 340], True),     # Diezell by left bed
        _npc(200002, 100022100, [850, 340], True),     # Maisie by right bed
        # Venue 2: Sewer passage
        _npc(200003, 100022000, [1370, 860], False),   # Diezell facing Metis
        _npc(200004, 100022100, [1485, 920], False),   # Maisie slipping away
        # Venue 3: Horizontal escape corridor
        _npc(200005, 100022100, [2176, 355], False),   # Maisie gloating and running off east
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([690, 360])
    script.music("la306_dungeon_sewer1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.camera(378, 360, 2)
    script.say(1)
    script.camera(690, 360, 2)
    script.say(2)
    script.camera(378, 360, 2)
    script.say(3)
    script.say(4)
    script.camera(690, 360, 2)
    script.say(5)
    script.camera(378, 360, 2)
    script.say(6)
    script.camera(690, 360, 2)
    script.move(200002, 760, 350, 2)
    script.say(7)
    script.camera(378, 360, 2)
    script.say(8)

    # Diezell gets up and walks toward center
    script.window(False, force=True)
    script.move(200001, 410, 410, 2, wait=False)
    script.camera(534, 410, 2)
    script.window(True, force=True)
    script.say(9)
    script.move(200002, 650, 410, 2)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)

    # Cut to water-lined sewer passage facing Metis mechanical guard
    script.window(False, force=True)
    script.visible(200001, False)
    script.visible(200002, False)
    script.music("la107_event_emergency.acb")
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.camera(1428, 430)
    script.pause(20)
    script.camera(1428, 860, 2)
    script.window(True, force=True)
    script.say(14)
    script.say(15)

    # Maisie quietly runs off south/east out of sight
    script.window(False, force=True)
    script.face(200004, 0, wait=False)
    script.move(200004, 1485, 1340, 4)
    script.visible(200004, False)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(16)
    script.say(17)

    # Cut to horizontal escape corridor where Maisie gloats and sprints east
    script.window(False, force=True)
    script.face(200005, 0, wait=False)
    script.visible(200005, True)
    script.camera(2176, 355)
    script.window(True, force=True)
    script.say(18)
    script.face(200005, 3)
    script.say(19)
    script.window(False, force=True)
    script.move(200005, 2460, 355, 4)
    script.visible(200005, False)

    # Cut back to Diezell in the sewer passage; camera pans up to Metis
    script.camera(1428, 860)
    script.window(True, force=True)
    script.say(20)
    script.window(False, force=True)
    script.face(200003, 1)
    script.move(200003, 1428, 560, 3, wait=False)
    script.camera(1428, 430, 2)
    script.window(True, force=True)
    script.say(21)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 5,
        "start_position": [5, 12, 6],
        "dimensions": [46, 26],
        "camera_origin": [58, 58],
        "camera_target": [690, 360],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(26) for x in range(46)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 22 verbatim English pages visually transcribed from N4cHnG0Cn0g:919.625-1145.0.",
            "audio": "Verified PCM: la306_dungeon_sewer1.acb -> la107_event_emergency.acb (0.9936).",
            "map": "Shared 298781 room 5 (46x26) holding prison cell, sewer passage with Metis, and escape corridor.",
        },
    }
    fields = {
        "actors": [
            _actor_meta("Diezell", 100022000, source),
            _actor_meta("Maisie", 100022100, source),
        ],
        "dialogue": dialogue,
        "authored_textures": [cell_tex, sewer_tex, corr_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 22-page Secret to a Prison Break scene (8780305). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "22 verified English pages transcribed verbatim from N4cHnG0Cn0g:919.625-1145.0.",
            "background": "Reused prison cell + stitched sewer passage (with Metis) and escape corridor in 298781 room 5.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_the_best_result(value):
    """Diezell catches up to Maisie on the rocky ledge above the prison wall while guards search below (8780307)."""
    import recreate_story_scenes as r

    mission = "8780307"
    source = "N4cHnG0Cn0g:1146.12-1254.25"
    lines = [
        (1163.875, "Diezell", "Maisie!!!"),
        (1171.000, "Maisie", "Oh, you made it! Never doubted you for a second!"),
        (1174.875, "Diezell", "Shut your mouth! How dare you use me as bait!?"),
        (1180.000, "Maisie", "Bait? No, no! You've got it all wrong!"),
        (1185.500, "Maisie", "And after all the trouble I went through to make sure the road was clear for you while you took care of the scary robot..."),
        (1189.500, "Maisie", "Accusing me of using you as bait is a little over the line, don't you think?"),
        (1192.000, "Diezell", "So you mean...you weren't using me?"),
        (1194.375, "Maisie", "No, I was."),
        (1200.125, "Maisie", "Hahahaha! You're so easy to fool, you know that? How have you survived up until now?"),
        (1206.625, "Maisie", "Oh, I guess that's how you ended up here on false charges, isn't it?"),
        (1212.000, "Maisie", "Ah, whatever! We both got out okay, right? That's the best we could've hoped for!"),
        (1216.500, "Diezell", "You.... I'll kill you!"),
        (1228.500, "Aldore Soldier", "You hear that? It came from over here!"),
        (1232.500, "Aldore Soldier", "Search the area! They can't have gotten far yet!"),
        (1242.125, "Maisie", "Now look what you did, motormouth!"),
        (1245.500, "Diezell", "Why is it my fault!?"),
        (1250.625, "Maisie", "Come on, let's go. We can still slip out of here."),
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

    ledge_tex = _tex(r, "data/events/art/8780307-prison-wall-ledge.png", "scene_8780307_ledge.png", source)
    objects = [
        _obj("prison wall ledge", ledge_tex, [0, 0, 640, 1439], [58, 58]),
    ]

    # Ledge placed at [58, 58], 640x1439.
    # Upper rocky ledge: y=260..410, x=378. Lower prison yard below tall wall: y=1260..1360
    actors = [
        _npc(200001, 100022100, [378, 330], True),     # Maisie whistling on ledge
        _npc(200002, 100022000, [660, 330], False),    # Diezell storming in from east
        _npc(200003, 200100400, [378, 1280], False),   # Soldier A below wall
        _npc(200004, 200100400, [260, 1320], False),   # Soldier B below wall
        _npc(200005, 200100400, [480, 1320], False),   # Soldier C below wall
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 350])
    script.music("la337_la3_n001_event_Comedy_001.acb")
    script.face(200001, 0, wait=False)
    script.pause(15)
    script.face(200001, 3)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Diezell storms up to Maisie
    script.window(False, force=True)
    script.face(200002, 2, wait=False)
    script.visible(200002, True)
    script.move(200002, 435, 330, 4)
    script.window(True, force=True)
    script.say(2)
    script.move(200001, 330, 330, 3)
    script.say(3)
    script.move(200001, 378, 285, 2, wait=False)
    script.move(200002, 378, 365, 2)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.move(200002, 378, 335, 4)
    script.say(11)

    # Maisie jumps back north; pan down tall prison wall to pursuing Aldore soldiers
    script.window(False, force=True)
    script.move(200001, 378, 225, 4)
    for ident, d in ((200003, 0), (200004, 3), (200005, 2)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(378, 1180, 3)
    script.window(True, force=True)
    script.say(12)
    script.move(200004, 340, 1300, 3, wait=False)
    script.move(200005, 420, 1300, 3)
    script.say(13)

    # Pan back up to ledge; Maisie & Diezell slip away east
    script.window(False, force=True)
    script.camera(378, 350, 3)
    script.window(True, force=True)
    script.say(14)
    script.say(15)
    script.move(200001, 378, 305, 2)
    script.say(16)
    script.window(False, force=True)
    script.face(200001, 3, wait=False)
    script.face(200002, 3, wait=False)
    script.move(200001, 680, 330, 4, wait=False)
    script.move(200002, 680, 365, 4)
    script.visible(200001, False)
    script.visible(200002, False)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 6,
        "start_position": [6, 6, 6],
        "dimensions": [14, 28],
        "camera_origin": [58, 58],
        "camera_target": [378, 350],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from N4cHnG0Cn0g:1146.12-1254.25.",
            "audio": "Verified PCM (0.9587): la337_la3_n001_event_Comedy_001.acb.",
            "map": "Shared 298781 room 6 (14x28) holding stitched rocky ledge above prison wall and lower yard.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [ledge_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 17-page The Best Result scene (8780307). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "17 verified English pages transcribed verbatim from N4cHnG0Cn0g:1146.12-1254.25.",
            "background": "Stitched actor-free prison wall ledge and lower yard in 298781 room 6.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_partner(value):
    """Diezell & Maisie escape into the dawn canyon and argue over going separate ways (8780401)."""
    import recreate_story_scenes as r

    mission = "8780401"
    source = "N4cHnG0Cn0g:1257.62-1450.38"
    lines = [
        (1265.125, "Diezell", "*Huff... huff...*"),
        (1273.500, "Maisie", "Ahahaha! We got away! Nice going, partner!"),
        (1277.000, "Diezell", "Hahaha! I know, right!? I can't believe it!"),
        (1285.500, "Diezell", "Wait, who the hell are you calling partner!?"),
        (1289.375, "Diezell", "Time for you to cough up the truth about that stunt you pulled back th-!"),
        (1290.625, "Diezell", "*Cough* Ack!"),
        (1296.000, "Maisie", "Tsk tsk. Shouldn't get so worked up after all that running!"),
        (1304.125, "Maisie", "We can fight about this later, can't we? I mean, we're free now!"),
        (1312.375, "Diezell", "...Don't try and change the subject!"),
        (1332.000, "Maisie", "Right, then. What now?"),
        (1336.125, "Diezell", "Whatever you want. Just don't follow me."),
        (1342.125, "Maisie", "Aw, come on! Don't be so cold!"),
        (1349.875, "Maisie", "It's gonna be hard finding the real culprit or getting revenge all by yourself. Anything could happen. Let me help!"),
        (1355.000, "Diezell", "I'm not doing either."),
        (1357.375, "Maisie", "You're not?"),
        (1362.625, "Diezell", "I'm done with all this. I just need to get far away from here."),
        (1367.000, "Diezell", "I don't even care about what happened anymore. It's my fault for being so stupid."),
        (1371.250, "Diezell", "And my chances are probably better alone too, so...bye. See ya never."),
        (1376.125, "Maisie", "Okay, but wait..."),
        (1381.375, "Diezell", "Get lost!"),
        (1395.125, "Maisie", "But that's the way we came from. You planning on heading back to prison so soon?"),
        (1402.875, "Maisie", "Are you sure you know your left from your right...? Why don't I show you the way?"),
        (1411.250, "Maisie", "You know you can count on me, right, partner?"),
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

    dawn_tex = _tex(r, "data/events/art/8780401-dawn-path.png", "scene_8780401_dawn.png", source)
    day_tex = _tex(r, "data/events/art/8780401-day-canyon.png", "scene_8780401_day.png", source)
    objects = [
        _obj("dawn path", dawn_tex, [0, 0, 640, 971], [58, 58]),
        _obj("day canyon", day_tex, [0, 0, 640, 1424], [812, 58]),
    ]

    # Venue 1: dawn path ([58, 58], 640x971, center x=378)
    # Venue 2: daylight branching canyon ([812, 58], 640x1424, center x=1132)
    actors = [
        # Venue 1: Dawn path
        _npc(200001, 100022000, [320, 760], True),     # Diezell running up from south
        _npc(200002, 100022100, [420, 820], True),     # Maisie following
        # Venue 2: Day canyon
        _npc(200003, 100022000, [1100, 320], False),   # Diezell on ridge
        _npc(200004, 100022100, [1170, 320], False),   # Maisie on ridge
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 540])
    script.music("la206_town_bord1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.move(200001, 330, 360, 4, wait=False)
    script.move(200002, 426, 360, 4, wait=False)
    script.camera(378, 360, 3)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.move(200001, 360, 360, 3)
    script.say(3)
    script.say(4)
    script.face(200001, 0)
    script.say(5)
    script.move(200002, 426, 260, 2)
    script.face(200002, 0)
    script.say(6)
    script.face(200001, 1)
    script.say(7)
    script.move(200002, 426, 120, 3, wait=False)
    script.say(8)

    # Cut to daylight canyon ("Partner")
    script.window(False, force=True)
    script.visible(200001, False)
    script.visible(200002, False)
    script.face(200003, 3, wait=False)
    script.face(200004, 2, wait=False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.camera(1132, 340)
    script.window(True, force=True)
    script.say(9)
    script.face(200003, 0)
    script.say(10)

    # Diezell starts walking south; Maisie follows behind her
    script.window(False, force=True)
    script.move(200003, 1132, 560, 2, wait=False)
    script.move(200004, 1132, 480, 2, wait=False)
    script.camera(1132, 520, 2)
    script.window(True, force=True)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.move(200004, 1175, 560, 2)
    script.face(200004, 2)
    script.say(17)

    # Diezell keeps marching south down the canyon path
    script.window(False, force=True)
    script.move(200003, 1132, 860, 2, wait=False)
    script.move(200004, 1150, 720, 2, wait=False)
    script.camera(1132, 820, 2)
    script.window(True, force=True)
    script.say(18)
    script.say(19)

    # Diezell walks all the way to the south cliff path while Maisie stays north calling out
    script.window(False, force=True)
    script.move(200003, 1110, 1260, 3, wait=False)
    script.camera(1132, 1080, 3)
    script.face(200004, 0)
    script.window(True, force=True)
    script.say(20)
    script.say(21)
    script.say(22)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298781",
        "room_id": 7,
        "start_position": [7, 6, 9],
        "dimensions": [28, 28],
        "camera_origin": [58, 58],
        "camera_target": [378, 540],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(28) for x in range(28)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 23 verbatim English pages visually transcribed from N4cHnG0Cn0g:1257.62-1450.38.",
            "audio": "Verified PCM (1.0000): la206_town_bord1.acb.",
            "map": "Shared 298781 room 7 (28x28) holding stitched dawn path and daylight branching canyon.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [dawn_tex, day_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 23-page Partner scene (8780401). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "23 verified English pages transcribed verbatim from N4cHnG0Cn0g:1257.62-1450.38.",
            "background": "Stitched actor-free dawn path and daylight canyon in 298781 room 7.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)
