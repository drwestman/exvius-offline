"""Season 2 Story Event: Piercing Light Part 2 (8010606-8010808).

Individually authored native story scenes for the final 7 scenes of Piercing Light:
- 8010606: An Unfortunate Reunion (298101 room 7, 9 pages)
- 8010608: Unforgivable Sin (298101 room 8, 5 pages)
- 8010701: Misgivings Between Friends (251105 room 11, 15 pages)
- 8010707: Return to Aldore (251105 room 9, 14 pages)
- 8010801: Failures (298101 room 9, 10 pages)
- 8010806: Fear of Betrayal (251105 room 11, 15 pages)
- 8010808: Vow to Avenge (251105 room 11, 26 pages)
"""
import hashlib
import json
import struct

SCENE_FILES = {
    "8010606": ("398100602", "810060102", 4),
    "8010608": ("398100603", "810060103", 3),
    "8010701": ("398100701", "810070101", 2),
    "8010707": ("398100702", "810070102", 1),
    "8010801": ("398100801", "810080101", 3),
    "8010806": ("398100802", "810080102", 3),
    "8010808": ("398100803", "810080103", 2),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100000800: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Dark (58:116,16,6,0)
    100001600: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Heavens (58:116,16,4,0)
    100001700: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Waters (58:116,16,4,0)
    100001800: [116, 116, 23, 52, 116, 116, 186],  # Veritas of the Flame (116:116,16,4,0)
    100001900: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Earth (58:116,16,4,0)
    100002000: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Light (58:116,16,4,0)
}

LIBRARY_CPK = "data/client/files/common_lang/sd/map/51/Ver37_151010500.cpk"
RAINY_ROAD_ART = "data/events/art/8010606-rainy-road-background.png"
CLIFF_OVERLOOK_ART = "data/events/art/8010801-cliff-overlook-background.png"


def _npc(ident, master, xy, visible=True, **extra):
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


def _actor_record(name, master):
    sid = str(master)
    return {
        "name": name,
        "npc_id": sid,
        "npc_asset": f"npc{sid}.png",
        "provenance": [
            f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={sid}",
            f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{sid}",
        ],
    }


def _lib11_xy(x, y):
    """Project Qzr source coordinates into intact 251105 room 11 (desk hall) native pixels."""
    return [round(398.63980794 + x * 1.5902826784), round(197.24555649 + y * 1.61526183255)]


def _lib11_upper_xy(x, y):
    """Project Qzr source coordinates into intact 251105 room 11 (upper alcove) native pixels."""
    return [round(398.5233162621736 + x * 1.5897798791124014), round(133.22634043436597 + y * 1.61528786683741)]


def _lib9_xy(x, y):
    """Project Qzr source coordinates into intact 251105 room 9 (book-piled alcove) native pixels."""
    return [round(398.9126737424937 + x * 1.590391515738184), round(81.5983492307437 + y * 1.6156946645882293)]


def _commit(mission, fields):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)


def scene_profile(mission):
    if mission in ("8010701", "8010707", "8010806", "8010808"):
        return {"canvas_cells": [25, 40], "complete_background": True, "terrain_sources": []}
    if mission in ("8010606", "8010608", "8010801"):
        return {"canvas_cells": [20, 30], "complete_background": True, "terrain_sources": []}
    return None


def native_an_unfortunate_reunion(value):
    """8010606: An Unfortunate Reunion (298101 room 7, 9 pages)."""
    import recreate_story_scenes as r

    mission = "8010606"
    source = "QzrLl-d6Wpo:4270.25-4351.5"
    lines = [
        (4275.250, "Citra", "Just what...have I done?"),
        (4293.250, "Citra", "What...am I doing here?"),
        (4308.000, "Citra", "That's right... Raegen."),
        (4310.875, "Citra", "I saw Raegen. We hadn't seen each other in a few hundred years."),
        (4323.875, "Citra", "What...have I done?"),
        (4326.500, "Monster's Voice", "Grr...grrrr..."),
        (4339.875, "Citra", "Raegen's wife, Sophia..."),
        (4344.375, "Citra", "I killed her."),
        (4349.625, "Citra", "Ahh... AAAAAAAAHHH!!"),
    ]
    ids = {
        "Citra": 100005500,
        "Veritas of the Light": 100002000,
        "Raegen": 100002300,
        "Sophia": 100004400,
        "Monster's Voice": 900101210,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    road_sha = hashlib.sha256((r.ROOT / RAINY_ROAD_ART).read_bytes()).hexdigest()
    textures = [
        {
            "path": RAINY_ROAD_ART,
            "name": "scene_8010606_rainy_road.png",
            "sha256": road_sha,
            "provenance": {"source": "codex_cli_imagegen", "report": "build/release/beta/r56/scene-8010606-generated-art.json", "approval_date": "2026-12-21", "recording": source},
        }
    ]
    # Clean Codex CLI 640x1136 cobbled road (live rain via op 111) + layer 4 tree canopy occlusion
    objects = [
        {
            "name": "rainy forest road",
            "texture": road_sha,
            "provenance": {"path": RAINY_ROAD_ART, "sha256": road_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1136], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [90, 920, 235, 216], "translation": [582, 1080], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]

    def rxy(nx, ny):
        return [492 + nx, 160 + ny]

    actors = [
        _npc(200001, 100005500, rxy(310, 390), True),   # Citra on cobbled road
        _npc(200002, 100002000, rxy(310, 445), False),  # Veritas of the Light (recollection)
        _npc(200003, 100002300, rxy(310, 260), False),  # Raegen (recollection)
        _npc(200004, 100004400, rxy(225, 360), False),  # Sophia (recollection)
        _npc(200005, 900101210, rxy(255, 295), False),  # Monster NW
        _npc(200006, 900101210, rxy(365, 295), False),  # Monster NE
        _npc(200007, 900101210, rxy(310, 520), False),  # Monster S
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 610])
    script.face(200001, 0, wait=False)
    script.add(111, struct.pack(">i", 1102))  # Native live rain
    script.music("la307_dungeon_castle1.acb")
    # Opening line on black screen before fade-in
    script.window(True, force=True)
    script.say(0)
    script.window(False, force=True)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(25)
    script.window(True, force=True)
    script.say(1)

    # First white-edged recollection: Raegen & Veritas of the Light
    script.window(False, force=True)
    script.add(14, bytes.fromhex("01ffffff0302"), wait=True)
    script.visible(200001, False)
    script.face(200002, 1, wait=False)
    script.face(200003, 0, wait=False)
    script.visible(200002, True)
    script.visible(200003, True)
    script.add(14, bytes.fromhex("00ffffff0302"), wait=True)
    script.pause(35)
    script.add(14, bytes.fromhex("01ffffff0302"), wait=True)
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200001, True)
    script.add(14, bytes.fromhex("00ffffff0302"), wait=True)
    script.window(True, force=True)
    script.say(2)
    script.say(3)

    # Second recollection: Raegen, Veritas of the Light, and fallen Sophia
    script.window(False, force=True)
    script.add(14, bytes.fromhex("01ffffff0302"), wait=True)
    script.visible(200001, False)
    script.face(200004, 3, wait=False)
    script.visible(200002, True)
    script.visible(200003, True)
    script.visible(200004, True)
    script.add(14, bytes.fromhex("00ffffff0302"), wait=True)
    script.pause(35)
    script.add(14, bytes.fromhex("01ffffff0302"), wait=True)
    script.visible(200002, False)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200001, True)
    script.add(14, bytes.fromhex("00ffffff0302"), wait=True)
    script.window(True, force=True)
    script.say(4)
    script.say(5)

    # Vision of Sophia fallen on the road with Veritas of the Light facing North
    script.window(False, force=True)
    script.add(14, bytes.fromhex("01ffffff0302"), wait=True)
    script.visible(200001, False)
    script.move(200004, *rxy(310, 325), 10)
    script.visible(200002, True)
    script.visible(200004, True)
    script.add(14, bytes.fromhex("00ffffff0302"), wait=True)
    script.window(True, force=True)
    script.say(6)

    # Fade to black for confession
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200002, False)
    script.visible(200004, False)
    script.window(True, force=True)
    script.say(7)

    # Return to road: Citra surrounded by 3 monsters
    script.window(False, force=True)
    script.visible(200001, True)
    script.face(200005, 0, wait=False)
    script.face(200006, 0, wait=False)
    script.face(200007, 1, wait=False)
    script.visible(200005, True)
    script.visible(200006, True)
    script.visible(200007, True)
    script.add(14, bytes.fromhex("000000000302"), wait=True)
    script.window(True, force=True)
    script.say(8)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298101",
        "room_id": 7,
        "start_position": [7, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 610],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 9 exact English pages visually transcribed from QzrLl-d6Wpo:4270.25-4351.5.",
            "audio": "Original mission audio resource 400307 (la307_dungeon_castle1.acb); source video mixes heavy rain SFX.",
            "map": "Shared 298101 room 7 with stitched actor-free rainy cobbled forest road backdrop (640x972).",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 9-page An Unfortunate Reunion (8010606). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "9 verified English pages transcribed verbatim from QzrLl-d6Wpo:4270.25-4351.5.",
            "background": "298101 room 7 with 8010606-rainy-road-background.png.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_unforgivable_sin(value):
    """8010608: Unforgivable Sin (298101 room 8, 5 pages)."""
    import recreate_story_scenes as r

    mission = "8010608"
    source = "QzrLl-d6Wpo:4464.0-4506.75"
    lines = [
        (4475.125, "Citra", "It wasn't...supposed to be like this."),
        (4479.875, "Citra", "What I've done...I can't undo..."),
        (4481.500, "Citra", "I'm trash... No different from those bandits..."),
        (4487.625, "Citra", "Selfishly taking what they want with no regard for others... I'm filth just like them..."),
        (4498.625, "Citra", "There's no forgiveness for me. Raegen will never forgive me..."),
    ]
    ids = {
        "Citra": 100005500,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    road_sha = hashlib.sha256((r.ROOT / RAINY_ROAD_ART).read_bytes()).hexdigest()
    textures = [
        {
            "path": RAINY_ROAD_ART,
            "name": "scene_8010608_rainy_road.png",
            "sha256": road_sha,
            "provenance": {"source": "codex_cli_imagegen", "report": "build/release/beta/r56/scene-8010606-generated-art.json", "approval_date": "2026-12-21", "recording": source},
        }
    ]
    objects = [
        {
            "name": "rainy forest road",
            "texture": road_sha,
            "provenance": {"path": RAINY_ROAD_ART, "sha256": road_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1136], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [90, 920, 235, 216], "translation": [582, 1080], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]

    def rxy(nx, ny):
        return [492 + nx, 160 + ny]

    actors = [
        _npc(200001, 100005500, rxy(315, 360), True),   # Citra on cobbled road
        _npc(200002, 900101210, rxy(315, 515), True),   # Remaining monster defeated at open
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 610])
    script.window(False, force=True)
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.add(111, struct.pack(">i", 1102))  # Native live rain
    script.music("la317_dungeon_ruins1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(20)
    # Monster vanishes after defeat; Citra steps forward alone
    script.add(14, bytes.fromhex("01ffffff0301"), wait=True)
    script.visible(200002, False)
    script.add(14, bytes.fromhex("00ffffff0301"), wait=True)
    script.move(200001, *rxy(315, 420), 2)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)

    # Fade into the dark storm as Citra turns away
    script.window(False, force=True)
    script.face(200001, 2)
    script.add(14, bytes.fromhex("010000000304"), wait=True)
    script.window(True, force=True)
    script.say(4)
    script.pause(25)

    native = {
        "format_version": 1033,
        "map_resource_id": "298101",
        "room_id": 8,
        "start_position": [8, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 610],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 5 exact English pages visually transcribed from QzrLl-d6Wpo:4464.0-4506.75.",
            "audio": "Original mission audio resource 400317 (la317_dungeon_ruins1.acb); source video mixes heavy rain SFX.",
            "map": "Shared 298101 room 8 reusing verified 8010606 rainy forest road backdrop (640x972).",
        },
    }
    fields = {
        "actors": [_actor_record("Citra", 100005500), _actor_record("Monster", 900101210)],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 5-page Unforgivable Sin (8010608). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "5 verified English pages transcribed verbatim from QzrLl-d6Wpo:4464.0-4506.75.",
            "background": "298101 room 8 reusing 8010606-rainy-road-background.png.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_misgivings_between_friends(value):
    """8010701: Misgivings Between Friends (251105 room 11, 15 pages)."""
    import recreate_story_scenes as r

    mission = "8010701"
    source = "QzrLl-d6Wpo:4624.875-4696.5"
    lines = [
        (4639.125, "Citra", "...Everything can all go to hell...even this fake here..."),
        (4644.250, "Citra", "Maybe I'll...get rid of you and go to hell myself..."),
        (4649.375, "Veritas of the Flame", "Hey, Lightlord and Darklord. There you are."),
        (4656.125, "Veritas of the Flame", "We've been looking for you two. We need to ask you something."),
        (4658.875, "Veritas of the Heavens", "Why is it that Darklord never speaks? Why does he do nothing but stand?"),
        (4662.625, "Veritas of the Earth", "He fights like the true Darklord, but everything else seems like a different person."),
        (4667.375, "Veritas of the Waters", "Lightlord, you know something, don't you? Enough of your games. We will have answers, now."),
        (4672.625, "Veritas of the Earth", "Hey now, coeurl got your tongue too? We said no more games."),
        (4676.000, "Citra", "Hahahah... Fine. You want to know why Darklord never speaks, is that it?"),
        (4678.250, "Citra", "I'll tell you. It's because..."),
        (4681.625, "Veritas of the Dark", "Perhaps I should explain that myself."),
        (4684.625, "Citra", "Huh...!?"),
        (4687.750, "Veritas of the Flame", "You old dog! So you can speak after all!"),
        (4690.375, "Veritas of the Earth", "It's been a long time since I've heard that voice."),
        (4695.250, "Veritas of the Dark", "I have something I wish to tell you all. Will you accompany me further inside the library?"),
    ]
    ids = {
        "Citra": 100005500,
        "Veritas of the Dark": 100000800,
        "Veritas of the Flame": 100001800,
        "Veritas of the Heavens": 100001600,
        "Veritas of the Earth": 100001900,
        "Veritas of the Waters": 100001700,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100005500, _lib11_xy(205, 515), True),   # Citra walking up from south
        _npc(200002, 100000800, _lib11_xy(115, 250), True),   # Veritas of the Dark by left desk
        _npc(200003, 100001800, _lib11_xy(205, 535), False),  # Veritas of the Flame
        _npc(200004, 100001600, _lib11_xy(150, 560), False),  # Veritas of the Heavens (left)
        _npc(200005, 100001700, _lib11_xy(205, 580), False),  # Veritas of the Waters (center)
        _npc(200006, 100001900, _lib11_xy(260, 560), False),  # Veritas of the Earth (right)
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 805])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.music("la205_town_desertedmetropolis1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *_lib11_xy(205, 325), 2)
    script.window(True, force=True)
    script.say(0)
    script.move(200001, *_lib11_xy(205, 275), 2)
    script.face(200001, 2)
    script.say(1)
    script.face(200001, 0)
    script.say(2)

    # Flame, Heavens, Waters, Earth enter from south archway
    script.window(False, force=True)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 1, wait=False)
    script.face(200006, 1, wait=False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.visible(200005, True)
    script.visible(200006, True)
    script.move(200003, *_lib11_xy(205, 345), 3, wait=False)
    script.move(200004, *_lib11_xy(150, 415), 3, wait=False)
    script.move(200005, *_lib11_xy(205, 425), 3, wait=False)
    script.move(200006, *_lib11_xy(260, 415), 3)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)

    # Veritas of the Dark finally speaks; Citra turns sharply West
    script.face(200001, 2)
    script.say(10)
    script.add(70, script.actor(200001) + struct.pack(">4i", 1, 60, 0, 0))
    script.say(11)
    script.say(12)
    script.move(200002, *_lib11_xy(160, 260), 2)
    script.face(200002, 0)
    script.say(13)
    script.say(14)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "251105",
        "room_id": 11,
        "start_position": [11, 12, 14],
        "dimensions": [25, 40],
        "camera_origin": [399, 197],
        "camera_target": [725, 805],
        "existing_map": {
            "resource_id": "251105",
            "cpk": LIBRARY_CPK,
            "format_version": 1046,
            "sha256": hashlib.sha256((r.ROOT / LIBRARY_CPK).read_bytes()).hexdigest(),
        },
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 15 exact English pages visually transcribed from QzrLl-d6Wpo:4624.875-4696.5.",
            "audio": "Verified PCM (0.9977): la205_town_desertedmetropolis1.acb.",
            "map": "Intact original 251105 room 11 (Ver37_151010500.cpk, 25x40, format 1046) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 15-page Misgivings Between Friends (8010701). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "15 verified English pages transcribed verbatim from QzrLl-d6Wpo:4624.875-4696.5.",
            "background": "Intact original 251105 room 11.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_return_to_aldore(value):
    """8010707: Return to Aldore (251105 room 9, 14 pages)."""
    import recreate_story_scenes as r

    mission = "8010707"
    source = "QzrLl-d6Wpo:5295.625-5350.875"
    lines = [
        (5304.125, "Veritas of the Dark", "Here we are."),
        (5307.875, "Veritas of the Waters", "What is all this? I see nothing but a mountain of books."),
        (5312.250, "Veritas of the Dark", "The books in this section...all contain information regarding teleportation magic."),
        (5315.750, "Veritas of the Dark", "I've been in here creating a plan to destroy the crystals and return home."),
        (5319.375, "Veritas of the Dark", "Once it begins, there is no turning back. And failure is not an option."),
        (5323.250, "Veritas of the Dark", "I wasn't sure whether I should discuss anything with you before I had a solid plan worked out."),
        (5326.000, "Veritas of the Dark", "Every time I saw you, I debated what to do. That...is why I never said anything."),
        (5329.750, "Veritas of the Dark", "If I caused you all any concern, I apologize."),
        (5333.125, "Veritas of the Flame", "Hah. That's all this was about? You sure can be strange sometimes."),
        (5336.250, "Veritas of the Heavens", "So the reason you are speaking now...is because your plan is complete?"),
        (5338.250, "Veritas of the Dark", "Yes, it is.And I would have you all hear it."),
        (5342.500, "Veritas of the Dark", "My plan to destroy all the crystals shackled to the world of Lapis..."),
        (5346.125, "Veritas of the Dark", "...so that we can return back to our homeland, Aldore."),
        (5347.750, "Veritas of the Flame", "Let us hear it!"),
    ]
    ids = {
        "Veritas of the Dark": 100000800,
        "Veritas of the Waters": 100001700,
        "Veritas of the Flame": 100001800,
        "Veritas of the Heavens": 100001600,
        "Veritas of the Earth": 100001900,
        "Citra": 100005500,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100000800, _lib9_xy(205, 565), True),   # Veritas of the Dark leading from south
        _npc(200002, 100005500, _lib9_xy(165, 625), False),  # Citra
        _npc(200003, 100001800, _lib9_xy(225, 615), False),  # Veritas of the Flame
        _npc(200004, 100001600, _lib9_xy(145, 665), False),  # Veritas of the Heavens
        _npc(200005, 100001700, _lib9_xy(205, 675), False),  # Veritas of the Waters
        _npc(200006, 100001900, _lib9_xy(260, 665), False),  # Veritas of the Earth
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 690])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.music("la310_dungeon_bog1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)

    # Darklord leads the other five Veritas up the stairs into the book-piled alcove
    script.move(200001, *_lib9_xy(205, 225), 3, wait=False)
    script.pause(15)
    for aid in (200002, 200003, 200004, 200005, 200006):
        script.face(aid, 1, wait=False)
        script.visible(aid, True)
    script.move(200002, *_lib9_xy(165, 305), 3, wait=False)
    script.move(200003, *_lib9_xy(225, 295), 3, wait=False)
    script.move(200004, *_lib9_xy(145, 355), 3, wait=False)
    script.move(200005, *_lib9_xy(205, 365), 3, wait=False)
    script.move(200006, *_lib9_xy(260, 355), 3)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    # Darklord turns South to face the assembled Veritas
    script.face(200001, 0)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "251105",
        "room_id": 9,
        "start_position": [9, 12, 14],
        "dimensions": [25, 40],
        "camera_origin": [399, 82],
        "camera_target": [725, 690],
        "existing_map": {
            "resource_id": "251105",
            "cpk": LIBRARY_CPK,
            "format_version": 1046,
            "sha256": hashlib.sha256((r.ROOT / LIBRARY_CPK).read_bytes()).hexdigest(),
        },
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 14 exact English pages visually transcribed from QzrLl-d6Wpo:5295.625-5350.875.",
            "audio": "Verified PCM (0.9977): la310_dungeon_bog1.acb.",
            "map": "Intact original 251105 room 9 (Ver37_151010500.cpk, 25x40, format 1046, 172 SIFT inliers) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 14-page Return to Aldore (8010707). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "14 verified English pages transcribed verbatim from QzrLl-d6Wpo:5295.625-5350.875.",
            "background": "Intact original 251105 room 9.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_failures(value):
    """8010801: Failures (298101 room 9, 10 pages)."""
    import recreate_story_scenes as r

    mission = "8010801"
    source = "QzrLl-d6Wpo:5436.75-5478.375"
    lines = [
        (5445.750, "Veritas of the Dark", "Lightlord! There you are."),
        (5447.500, "Veritas of the Light", "Why are you here!?"),
        (5452.000, "Veritas of the Dark", "I'm here to talk, since you've been avoiding me lately."),
        (5454.000, "Veritas of the Light", "Of course I'm avoiding you! Just what do you want from me!?"),
        (5457.750, "Veritas of the Light", "Nobody knows you're a vision. Everyone thinks you're the real thing."),
        (5463.125, "Veritas of the Light", "And now that the plan's underway, I can't get rid of you anymore either."),
        (5467.625, "Veritas of the Dark", "Indeed. And that's why I wanted to talk with you, the only person who knows what I really am."),
        (5471.125, "Veritas of the Light", "Well, I don't want to talk! Just looking at you reminds me of everything I've done."),
        (5473.750, "Veritas of the Light", "The more I look at you...the more I want to destroy you!"),
        (5475.875, "Veritas of the Dark", "Lightlord!!"),
    ]
    ids = {
        "Veritas of the Light": 100002000,
        "Veritas of the Dark": 100000800,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    cliff_sha = hashlib.sha256((r.ROOT / CLIFF_OVERLOOK_ART).read_bytes()).hexdigest()
    textures = [
        {
            "path": CLIFF_OVERLOOK_ART,
            "name": "scene_8010801_cliff_overlook.png",
            "sha256": cliff_sha,
            "provenance": {"source": "codex_cli_imagegen", "report": "build/release/beta/r56/scene-8010801-generated-art.json", "approval_date": "2026-12-21", "recording": source},
        }
    ]
    # Clean Codex CLI 640x1136 cliff overlook + layer 4 lower-right cliff tree canopy occlusion
    objects = [
        {
            "name": "cliff overlook",
            "texture": cliff_sha,
            "provenance": {"path": CLIFF_OVERLOOK_ART, "sha256": cliff_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1136], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [490, 770, 150, 366], "translation": [982, 930], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]

    def cxy(nx, ny):
        return [492 + nx, 160 + ny]

    actors = [
        _npc(200001, 100002000, cxy(375, 565), True),   # Veritas of the Light before the graves
        _npc(200002, 100000800, cxy(285, 790), False),  # Veritas of the Dark walking up trail
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 580])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.music("la206_town_bord1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(20)

    # Darklord walks up the dirt trail toward Lightlord
    script.face(200002, 1, wait=False)
    script.visible(200002, True)
    script.camera(812, 690, 2, wait=False)
    script.move(200002, *cxy(285, 650), 3)
    script.window(True, force=True)
    script.say(0)
    script.face(200001, 0)
    script.say(1)

    # Darklord steps up beside Lightlord; they face each other
    script.move(200002, *cxy(285, 565), 2)
    script.face(200002, 3, wait=False)
    script.face(200001, 2)
    script.say(2)
    script.say(3)
    script.face(200001, 0)
    script.say(4)

    # Lightlord walks south down the trail away from Darklord
    script.move(200001, *cxy(375, 700), 3, wait=False)
    script.face(200002, 0)
    script.say(5)
    script.say(6)
    script.face(200001, 1)
    script.say(7)
    script.face(200001, 0)
    script.say(8)

    # Lightlord flees south off the cliff overlook; Darklord calls after her
    script.window(False, force=True)
    script.move(200001, *cxy(375, 860), 4)
    script.visible(200001, False)
    script.window(True, force=True)
    script.say(9)
    script.window(False, force=True)
    script.move(200002, *cxy(285, 740), 3)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298101",
        "room_id": 9,
        "start_position": [9, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 580],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 10 exact English pages visually transcribed from QzrLl-d6Wpo:5436.75-5478.375.",
            "audio": "Verified PCM (0.9945): la206_town_bord1.acb.",
            "map": "Shared 298101 room 9 with stitched actor-free grassy cliff overlook backdrop (640x840).",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 10-page Failures (8010801). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "10 verified English pages transcribed verbatim from QzrLl-d6Wpo:5436.75-5478.375.",
            "background": "298101 room 9 with 8010801-cliff-overlook-background.png.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_fear_of_betrayal(value):
    """8010806: Fear of Betrayal (251105 room 11, 15 pages)."""
    import recreate_story_scenes as r

    mission = "8010806"
    source = "QzrLl-d6Wpo:5857.375-5918.5"
    lines = [
        (5863.000, "Veritas of the Light", "*Huff*... *Huff*..."),
        (5868.000, "Veritas of the Dark", "Will you...listen to what I have to say?"),
        (5871.375, "Veritas of the Light", "You don't need my permission! If you have something to say, say it!"),
        (5874.500, "Veritas of the Dark", "All right then, I will."),
        (5877.625, "Veritas of the Dark", "Ever since I awoke in this body, I felt something was wrong."),
        (5881.625, "Veritas of the Dark", "I possess my memories, but it was as if they were frozen...crystallized..."),
        (5885.000, "Veritas of the Dark", "And to reach them, I felt that I had to first observe."),
        (5889.000, "Veritas of the Dark", "From what you said to Flamelord and the others, and from what you told me, I slowly started to realize..."),
        (5893.500, "Veritas of the Dark", "I understand that I am only a vision, that we are on Lapis, and what you have all endured."),
        (5896.750, "Veritas of the Dark", "I now understand everything. That is why..."),
        (5899.375, "Veritas of the Light", "So you were lying to me..."),
        (5904.250, "Veritas of the Light", "The entire time! You were pretending to be a puppet...laughing at me behind my back!"),
        (5907.250, "Veritas of the Dark", "...No, that is not true. Believe me."),
        (5911.000, "Veritas of the Light", "Believe you!? Do you take me for a fool!? You may be a vision, but you're still Raegen..."),
        (5916.000, "Veritas of the Light", "How many times do you have to betray me to be satisfied!?"),
    ]
    ids = {
        "Veritas of the Light": 100002000,
        "Veritas of the Dark": 100000800,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100002000, _lib11_upper_xy(205, 450), True),   # Veritas of the Light climbing upper hall
        _npc(200002, 100000800, _lib11_upper_xy(205, 515), False),  # Veritas of the Dark following from south
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 740])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.music("la324_dungeon_temple2.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *_lib11_upper_xy(205, 295), 2)
    script.window(True, force=True)
    script.say(0)

    # Darklord walks up from the lower stairs behind Lightlord
    script.window(False, force=True)
    script.face(200002, 1, wait=False)
    script.visible(200002, True)
    script.move(200002, *_lib11_upper_xy(205, 395), 2)
    script.window(True, force=True)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)

    # Darklord walks around to stand beside Lightlord on the right
    script.move(200002, *_lib11_upper_xy(258, 295), 2)
    script.face(200002, 1)
    script.say(5)
    script.say(6)
    script.face(200002, 2)
    script.say(7)
    script.say(8)
    script.say(9)

    # Confrontation music kicks in as Lightlord snaps and turns East
    script.music("la320_dungeon_fortress1.acb")
    script.say(10)
    script.face(200001, 3)
    script.say(11)
    script.say(12)
    script.say(13)
    # Both step back into duel stances on the hexagonal floor
    script.move(200001, *_lib11_upper_xy(135, 295), 3, wait=False)
    script.move(200002, *_lib11_upper_xy(275, 295), 3)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.say(14)
    # Lightlord unleashes a blinding light blast into the duel
    script.window(False, force=True)
    script.add(14, bytes.fromhex("01ffffff0301"), wait=True)
    script.add(14, bytes.fromhex("00ffffff0301"), wait=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "251105",
        "room_id": 11,
        "start_position": [11, 12, 14],
        "dimensions": [25, 40],
        "camera_origin": [399, 133],
        "camera_target": [725, 740],
        "existing_map": {
            "resource_id": "251105",
            "cpk": LIBRARY_CPK,
            "format_version": 1046,
            "sha256": hashlib.sha256((r.ROOT / LIBRARY_CPK).read_bytes()).hexdigest(),
        },
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 15 exact English pages visually transcribed from QzrLl-d6Wpo:5857.375-5918.5.",
            "audio": "Verified PCM: la324_dungeon_temple2.acb (0.9872) -> la320_dungeon_fortress1.acb (0.9679).",
            "map": "Intact original 251105 room 11 upper alcove (Ver37_151010500.cpk, 25x40, format 1046, 171 SIFT inliers) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 15-page Fear of Betrayal (8010806). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "15 verified English pages transcribed verbatim from QzrLl-d6Wpo:5857.375-5918.5.",
            "background": "Intact original 251105 room 11 upper alcove.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_vow_to_avenge(value):
    """8010808: Vow to Avenge (251105 room 11, 26 pages)."""
    import recreate_story_scenes as r

    mission = "8010808"
    source = "QzrLl-d6Wpo:6070.25-6170.25"
    lines = [
        (6075.500, "Veritas of the Light", "Damn it all... Why...why can't I win!?"),
        (6079.125, "Veritas of the Light", "You're...you're not even the real Darklord!"),
        (6083.375, "Veritas of the Dark", "Lightlord, my feelings are one with yours."),
        (6087.125, "Veritas of the Dark", "I cannot forgive Aldore for what they did to the Sworn Eight. We will have our revenge."),
        (6092.125, "Veritas of the Light", "Everything you know was only what I've told you... Of course you would feel that way..."),
        (6097.375, "Veritas of the Dark", "No, this is my own decision. I'm sure my original once felt the same way."),
        (6100.625, "Veritas of the Dark", "Yet for some reason, he decided to give up on revenge..."),
        (6103.500, "Veritas of the Light", "That's because Raegen..."),
        (6106.500, "Veritas of the Dark", "No, don't tell me. I do not wish to know his reasons."),
        (6110.625, "Veritas of the Light", "Why not? You might decide to join the real Raegen's side if you knew why."),
        (6114.125, "Veritas of the Dark", "The only thing I know for certain...is all that you've suffered here."),
        (6118.250, "Veritas of the Dark", "And I wish to end that suffering. The reasons for my original's actions...don't matter to me."),
        (6120.875, "Veritas of the Dark", "Lightlord, I will not abandon you, I swear."),
        (6124.625, "Veritas of the Dark", "I promise you... Together with the Sworn Six, we will carry out our plan."),
        (6126.250, "Veritas of the Light", "B-but."),
        (6129.750, "Veritas of the Light", "We may end up having to fight the real Raegen at some point."),
        (6133.500, "Veritas of the Dark", "Then I welcome it."),
        (6136.375, "Veritas of the Light", "What!? Why!?"),
        (6141.500, "Veritas of the Dark", "The original abandoned the path of the avenger. I'd like to see if that did him any good."),
        (6144.875, "Veritas of the Dark", "If I defeat him, it will mean his path was the weaker one."),
        (6147.375, "Veritas of the Dark", "And when that happens... I will become the one and true Darklord."),
        (6149.500, "Veritas of the Light", "Darklord..."),
        (6155.125, "Veritas of the Dark", "Lightlord, thank you for summoning me here. I swear to you...together we shall exact revenge on those who have done us wrong."),
        (6160.250, "Veritas of the Dark", "What's wrong? Will you not join me?"),
        (6163.625, "Veritas of the Light", "Very well... I will...place my trust in you. You are truly...the Veritas of the Dark."),
        (6168.875, "Veritas of the Light", "At last we will have revenge!"),
    ]
    ids = {
        "Veritas of the Light": 100002000,
        "Veritas of the Dark": 100000800,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100002000, _lib11_upper_xy(115, 295), True),   # Veritas of the Light (left)
        _npc(200002, 100000800, _lib11_upper_xy(265, 295), True),   # Veritas of the Dark (right)
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 740])
    script.face(200001, 0, wait=False)
    script.face(200002, 2, wait=False)
    script.music("la311_dungeon_ashes1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)

    # Lightlord recovers and turns East to face Darklord
    script.face(200001, 3)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200002, 0)
    script.say(10)
    script.say(11)
    script.face(200002, 2)
    script.say(12)
    script.say(13)
    script.face(200001, 0)
    script.say(14)
    script.face(200001, 3)
    script.say(15)

    # Confrontation theme rises as Darklord welcomes fighting the original Raegen
    script.music("la103_event_confront.acb")
    script.say(16)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)
    script.say(22)

    # Darklord raises dark aura (purple flash); Lightlord pauses with thought bubble
    script.window(False, force=True)
    script.add(14, bytes.fromhex("015522880301"), wait=True)
    script.add(14, bytes.fromhex("005522880301"), wait=True)
    script.add(70, script.actor(200001) + struct.pack(">4i", 5, 70, 0, 0))
    script.pause(25)
    script.window(True, force=True)
    script.say(23)
    script.say(24)

    # Lightlord steps forward to join Darklord in their final vow
    script.move(200001, *_lib11_upper_xy(185, 295), 2)
    script.face(200001, 3)
    script.say(25)
    script.pause(25)

    native = {
        "format_version": 1033,
        "map_resource_id": "251105",
        "room_id": 11,
        "start_position": [11, 12, 14],
        "dimensions": [25, 40],
        "camera_origin": [399, 133],
        "camera_target": [725, 740],
        "existing_map": {
            "resource_id": "251105",
            "cpk": LIBRARY_CPK,
            "format_version": 1046,
            "sha256": hashlib.sha256((r.ROOT / LIBRARY_CPK).read_bytes()).hexdigest(),
        },
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 26 exact English pages visually transcribed from QzrLl-d6Wpo:6070.25-6170.25.",
            "audio": "Verified PCM: la311_dungeon_ashes1.acb (0.9693) -> la103_event_confront.acb (0.9439).",
            "map": "Intact original 251105 room 11 upper alcove (Ver37_151010500.cpk, 25x40, format 1046, 171 SIFT inliers) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 26-page Vow to Avenge (8010808). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "26 verified English pages transcribed verbatim from QzrLl-d6Wpo:6070.25-6170.25.",
            "background": "Intact original 251105 room 11 upper alcove.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_scene(value, mission):
    handlers = {
        "8010606": native_an_unfortunate_reunion,
        "8010608": native_unforgivable_sin,
        "8010701": native_misgivings_between_friends,
        "8010707": native_return_to_aldore,
        "8010801": native_failures,
        "8010806": native_fear_of_betrayal,
        "8010808": native_vow_to_avenge,
    }
    fn = handlers.get(mission)
    return fn(value) if fn is not None else False
