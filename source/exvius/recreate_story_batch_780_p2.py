"""Individually authored native story scenes for Season 2 Story Event 780 (Where Destinies Intersect, Part 2).

Covers the final 10 scenes:
- 7800408: Way to Dragon Village (297801 room 10, 4 pages)
- 7800501: Where Destinies Intersect - III (297801 room 11, 31 pages)
- 7800507: Mysterious Ruins - Inside (297801 room 12, 21 pages)
- 7800601: The Girl's Explanation (297801 room 13, 20 pages)
- 7800607: Hate Matters Not (297801 room 14, 22 pages)
- 7800701: Friends and Trust (297801 room 15, 35 pages)
- 7800706: An Unwelcome Encounter (297801 room 16, 5 pages)
- 7800708: You won't...right? (297801 room 17, 14 pages)
- 7800801: Wishing for a Reunion (297801 room 18, 36 pages)
- 7800807: Where Destinies Intersect - After (3-part: 297801 room 19 + 502201 room 18 + 504501 room 24, 2 pages)

Script master IDs and versions match surviving Exvius masters (`F_RESOURCE_MAP_VERSION_MST_LOCALIZE.ndjson`).
"""
import hashlib
import json
import struct

SCENE_FILES = {
    "7800408": ("397800403", "780040103", 9),
    "7800501": ("397800501", "780050101", 12),
    "7800507": ("397800502", "780050102", 9),
    "7800601": ("397800601", "780060101", 7),
    "7800607": ("397800602", "780060102", 7),
    "7800701": ("397800701", "780070101", 8),
    "7800706": ("397800702", "780070102", 7),
    "7800708": ("397800703", "780070103", 9),
    "7800801": ("397800801", "780080101", 11),
    "7800807": ("397800802", "780080102", 8),
}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100000410: [64, 64, 23, 52, 64, 64, 186],  # 2nd Nichol (64:64,16,6,1)
    100000610: [64, 64, 23, 52, 64, 64, 186],  # 2nd Sakura (64:64,16,6,1)
    100000710: [64, 64, 23, 52, 64, 64, 186],  # 2nd Jake (64:64,16,6,1)
}

MAP_502201_CPK = "data/client/files/common_lang/sd/map2/02/Ver28_550220100.cpk"
MAP_504501_CPK = "data/client/files/common_lang/sd/map2/04/Ver46_550450100.cpk"

FADE_OUT = bytes.fromhex("010000000303")
FADE_IN = bytes.fromhex("000000000303")


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "7800408":
        return native_way_to_dragon_village(value)
    if mission == "7800501":
        return native_where_destinies_intersect_3(value)
    if mission == "7800507":
        return native_mysterious_ruins_inside(value)
    if mission == "7800601":
        return native_the_girls_explanation(value)
    if mission == "7800607":
        return native_hate_matters_not(value)
    if mission == "7800701":
        return native_friends_and_trust(value)
    if mission == "7800706":
        return native_an_unwelcome_encounter(value)
    if mission == "7800708":
        return native_you_wont_right(value)
    if mission == "7800801":
        return native_wishing_for_a_reunion(value)
    if mission == "7800807":
        return native_where_destinies_intersect_after(value)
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


def _ext(r, resource_id, cpk_rel, format_version, version):
    return {
        "resource_id": resource_id,
        "cpk": cpk_rel,
        "format_version": format_version,
        "version": version,
        "sha256": hashlib.sha256((r.ROOT / cpk_rel).read_bytes()).hexdigest(),
    }


def _dialogue(lines, ids):
    return [
        {
            "evidence_seconds": t,
            "display_name": name,
            "actor_npc_id": str(ids[name]) if ids[name] is not None else None,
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
        fields["actors"] = [a for a in fields["actors"] if a is not None and a.get("npc_id") is not None]

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_way_to_dragon_village(value):
    """Charie finds a real dragonscale flower and joyfully leads Elbis and Nichol to Dragon's Village (7800408, room 10)."""
    import recreate_story_scenes as r

    mission = "7800408"
    source = "McR0XKEeMjs:976.125-1006.875"
    lines = [
        (982.000, "Charie", "There! I found one! Elbis! Nichol! Thank you so much for your help!"),
        (990.500, "Charie", "Now it's my turn to return the favor! Come with me! Dragon's Village is this way!"),
        (994.500, "Elbis", "Hahah! She certainly looks happy. Her smile is infectious."),
        (1001.500, "Nichol", "It certainly is. It must be more than her dancing that gives others strength."),
    ]
    ids = {
        "Charie": 100008700,
        "Elbis": 100012400,
        "Nichol": 100000410,
    }
    dialogue = _dialogue(lines, ids)

    shore_tex = _tex(r, "data/events/art/7800408-dragonscale-shore.png", "scene_7800408_dragonscale_shore.png", source)
    objects = [_obj("dragonscale shore", shore_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100008700, [485, 515], True),  # Charie
        _npc(200002, 100012400, [545, 605], True),  # Elbis
        _npc(200003, 100000410, [605, 520], True),  # Nichol (64x64)
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 626])
    script.music("la312_dungeon_beach1.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2)
    script.pause(12)

    script.window(True, force=True)
    script.say(0)
    # Charie runs over to pick the flower, then dashes south toward Dragon's Village
    script.window(False, force=True)
    script.move(200001, 355, 535, 2)
    script.pause(15)
    script.move(200001, 440, 625, 3)
    script.face(200001, 3, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2)
    script.window(True, force=True)
    script.say(1)
    script.window(False, force=True)
    script.move(200001, 440, 960, 3)
    script.visible(200001, False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(2)
    script.say(3)
    script.window(False, force=True)
    script.move(200002, 545, 960, 2, wait=False)
    script.move(200003, 605, 960, 2)
    script.visible(200002, False)
    script.visible(200003, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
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
            "dialogue": "All 4 verbatim English pages visually transcribed from McR0XKEeMjs:976.125-1006.875.",
            "audio": "Verified PCM (0.9974): la312_dungeon_beach1.acb.",
            "map": "Shared 297801 room 10 (14x22) holding dragonscale waterfall shore (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [shore_tex],
        "native": native,
        "status": "Individually authored 4-page Way to Dragon Village scene (7800408). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "4 verified English pages transcribed verbatim from McR0XKEeMjs:976.125-1006.875.",
            "actors": "Charie (100008700), Elbis (100012400), Nichol (100000410, 64x64).",
            "audio": "la312_dungeon_beach1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_where_destinies_intersect_3(value):
    """Elbis, Nichol, and Charie reunite with Lexa, Merald, Duke, and Olif in Dragon's Village and plan to visit the eastern ruins (7800501, room 11)."""
    import recreate_story_scenes as r

    mission = "7800501"
    source = "McR0XKEeMjs:1006.875-1175.75"
    lines = [
        (1012.625, "Olif", "I have inquired about your friend, but it does not appear as though anyone has sighted a man fitting such a description in town."),
        (1018.375, "Duke", "Charie has not returned either. If she just went to the waters, she should have been back by now..."),
        (1022.250, "Merald", "Lexa, we don't have the luxury of waiting around for Elbis."),
        (1029.375, "Lexa", "I know. But, Elbis is not one to break his promises. I think we should wait a little longer."),
        (1036.875, "Charie", "I'm back! And, I got me a dragonscale flower!"),
        (1041.500, "Duke", "Charie! I'm so relieved you're safe! We were worried. Who are they...? I do not recognize them."),
        (1046.750, "Charie", "They're Elbis and Nichol! They helped me find the flower."),
        (1050.500, "Lexa", "Elbis, you're late. We were getting sick of waiting."),
        (1057.250, "Elbis", "Sorry, Sis. A lot happened today. I'm here now though. Call it even?"),
        (1061.500, "Merald", "Now that we're all here, perhaps we should get down to business."),
        (1068.000, "Lexa", "Merald's right. There are a good number of people here to speak with. Would you mind answering a question?"),
        (1077.250, "Lexa", "The three of us are looking for some ruins with a big door that has a round piece of slate in it. Does that sound familiar to any of you?"),
        (1083.750, "Olif", "A door with a round piece of slate? That sounds like the ruins that lie to the east of the village."),
        (1088.125, "Olif", "I've heard reports that there is nothing inside though."),
        (1093.000, "Lexa", "That's fine. Even if there were treasure inside, we didn't come for that."),
        (1095.375, "Olif", "You're looking for ruins, but you don't care about treasure? Why...?"),
        (1100.125, "Merald", "I'm afraid that we are not allowed to say any more than that."),
        (1103.875, "Charie", "Oh, I remember! Those are the ruins that Mystea was so interested in! I think I remember the way!"),
        (1111.000, "Elbis", "Really!? That's great!"),
        (1115.750, "Duke", "Wait.\nIf you're going, I can take you. Charie, you stay here in the village."),
        (1125.250, "Charie", "No. Everybody gets really nervous whenever you leave the village, Duke. Besides, I still owe Elbis for helping me find the flower! I'll go!"),
        (1127.000, "Duke", "Urgh..."),
        (1131.125, "Elbis", "Nichol, how about you?"),
        (1135.000, "Nichol", "Well, I would like to know more about the area."),
        (1139.000, "Nichol", "Allow me to travel with you until you've completed your objective here."),
        (1145.250, "Elbis", "Great! Having Nichol with us will greatly increase our power... no, We'll be as strong as a thousand men!"),
        (1149.375, "Duke", "Lexa...Merald... Please keep Charie safe."),
        (1153.125, "Lexa", "Don't worry Duke. We take our responsibilities very seriously. If it comes down to it, I will protect her with my life."),
        (1160.375, "Merald", "I take my orders from Lexa. If she says that she will protect Charie, then rest assured I will do the same."),
        (1166.375, "Duke", "We've only just met, but after fighting side by side, I feel that I can trust you with this."),
        (1173.250, "Charie", "That settles it then! Just let me put the dragonscale flower away and we can be on our way!"),
    ]
    ids = {
        "Olif": 100008600,
        "Duke": 100008400,
        "Merald": 100012500,
        "Lexa": 100012300,
        "Charie": 100008700,
        "Elbis": 100012400,
        "Nichol": 100000410,
    }
    dialogue = _dialogue(lines, ids)

    house_tex = _tex(r, "data/events/art/7800301-house.png", "scene_7800301_house.png", source)
    objects = [_obj("dragon village house", house_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100008400, [345, 315], True),    # Duke
        _npc(200002, 100008600, [420, 315], True),    # Olif
        _npc(200003, 100012300, [345, 395], True),    # Lexa
        _npc(200004, 100012500, [420, 395], True),    # Merald
        _npc(200005, 100008700, [385, 760], False),   # Charie
        _npc(200006, 100000410, [335, 780], False),   # Nichol (64x64)
        _npc(200007, 100012400, [435, 780], False),   # Elbis
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 4):
        script.say(idx)

    # Charie, Nichol, and Elbis enter from the south doorway
    script.window(False, force=True)
    script.visible(200005, True)
    script.visible(200006, True)
    script.visible(200007, True)
    script.move(200005, 385, 560, 2, wait=False)
    script.move(200006, 335, 595, 2, wait=False)
    script.move(200007, 435, 575, 2)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 1, wait=False)
    script.face(200006, 1, wait=False)
    script.face(200007, 1)
    script.window(True, force=True)
    for idx in range(4, 10):
        script.say(idx)

    # Lexa turns back to Olif and Duke to ask about the ruins
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    for idx in range(10, 22):
        script.say(idx)

    # Elbis turns to Nichol; Duke entrusts Charie to Lexa and Merald
    script.face(200007, 2, wait=False)
    script.face(200006, 3)
    for idx in range(22, 26):
        script.say(idx)
    script.face(200007, 1, wait=False)
    script.face(200006, 1)
    for idx in range(26, 31):
        script.say(idx)

    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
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
            "dialogue": "All 31 verbatim English pages visually transcribed from McR0XKEeMjs:1006.875-1175.75.",
            "audio": "Verified PCM (0.9926): la303_dungeon_cave1.acb.",
            "map": "Shared 297801 room 11 (14x22) reusing Dragon's Village house (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [house_tex],
        "native": native,
        "status": "Individually authored 31-page Where Destinies Intersect - III scene (7800501). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "31 verified English pages transcribed verbatim from McR0XKEeMjs:1006.875-1175.75.",
            "actors": "Olif (100008600), Duke (100008400), Merald (100012500), Lexa (100012300), Charie (100008700), Elbis (100012400), Nichol (100000410, 64x64).",
            "audio": "la303_dungeon_cave1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_mysterious_ruins_inside(value):
    """The group reaches the eastern ruins, enters the inner chamber, and Lexa deciphers the ancient wall inscriptions (7800507, room 12)."""
    import recreate_story_scenes as r

    mission = "7800507"
    source = "McR0XKEeMjs:1175.75-1315.625"
    lines = [
        (1185.500, "Merald", "So...these are the ruins Olif mentioned?"),
        (1188.875, "Elbis", "Lexa, look at the construction."),
        (1191.875, "Lexa", "It looks exactly the same..."),
        (1196.875, "Lexa", "Deciphering all those old documents was worth it after all. I have no doubt about it. This place holds the clues to opening the door under the mansion!"),
        (1206.750, "Nichol", "These ruins are certainly interesting. Judging from the solid construction of this doorway, this place was probably made to protect something important."),
        (1213.875, "Lexa", "You have a keen eye. Getting in or out is very difficult. The only thing that can protect you in there is yourself."),
        (1221.625, "Lexa", "The monsters inside will most likely be even more powerful than the ones on our way here. Nichol, Charie, you two should stay here."),
        (1228.125, "Charie", "No way! I'm going with you! It may be dangerous, but I promise I won't slow you down!"),
        (1234.000, "Nichol", "I will accompany you as well. I've come this far. There isn't much point in stopping here."),
        (1241.500, "Lexa", "Bumps and bruises may be the least of your worries in there...but that isn't going to dissuade you, is it?"),
        (1244.000, "Lexa", "Don't say I didn't warn you."),
        (1246.250, "Charie", "Right!"),
        # Inner chamber
        (1256.500, "Elbis", "What's this?"),
        (1261.500, "Merald", "It's just like Olif said. There doesn't seem to be anything here..."),
        (1267.625, "Charie", "Lexa is just staring at that wall... What do you think she's doing?"),
        (1270.750, "Nichol", "Perhaps she is looking for something important.. Let's keep watch for her."),
        (1275.750, "Lexa", "There! There are tiny inscriptions carved all over the walls."),
        (1279.375, "Lexa", "It's...written in an ancient language."),
        (1282.625, "Elbis", "That's tiny... Nice find."),
        (1296.000, "Merald", "And, so quickly, too... You made that look easy."),
        (1310.750, "Lexa", "Okay... I can understand everything that's written here. Elbis, Merald, listen closely."),
    ]
    ids = {
        "Merald": 100012500,
        "Elbis": 100012400,
        "Lexa": 100012300,
        "Nichol": 100000410,
        "Charie": 100008700,
    }
    dialogue = _dialogue(lines, ids)

    ent_tex = _tex(r, "data/events/art/7800507-ruins-entrance.png", "scene_7800507_ruins_entrance.png", source)
    ch_tex = _tex(r, "data/events/art/7800507-ruins-chamber.png", "scene_7800507_ruins_chamber.png", source)
    objects = [
        _obj("ruins entrance", ent_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("ruins chamber", ch_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100012300, [378, 860], True),   # Lexa
        _npc(200002, 100012400, [320, 900], True),   # Elbis
        _npc(200003, 100012500, [436, 900], True),   # Merald
        _npc(200004, 100008700, [325, 960], True),   # Charie
        _npc(200005, 100000410, [430, 960], True),   # Nichol (64x64)
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la310_dungeon_bog1.acb")
    script.pause(12)

    # Party walks north to the ruins doorway
    script.move(200001, 378, 390, 2, wait=False)
    script.move(200002, 315, 440, 2, wait=False)
    script.move(200003, 440, 440, 2, wait=False)
    script.move(200004, 315, 595, 2, wait=False)
    script.move(200005, 435, 595, 2)
    for eid in (200001, 200002, 200003, 200004):
        script.face(eid, 1, wait=False)
    script.face(200005, 1)

    script.window(True, force=True)
    for idx in range(0, 6):
        script.say(idx)
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0)
    for idx in range(6, 12):
        script.say(idx)

    # Everyone enters the ruins -> fade to inner chamber
    script.window(False, force=True)
    script.add(14, FADE_OUT, wait=True)
    script.move(200001, 1364, 325, 0, wait=False)
    script.move(200003, 1330, 410, 0, wait=False)
    script.move(200002, 1405, 410, 0, wait=False)
    script.move(200005, 1320, 635, 0, wait=False)
    script.move(200004, 1405, 635, 0)
    for eid in (200001, 200002, 200003, 200004):
        script.face(eid, 1, wait=False)
    script.face(200005, 1)
    script.camera(1364, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.pause(12)

    script.window(True, force=True)
    for idx in range(12, 20):
        script.say(idx)

    # Lexa walks along the upper wall reading inscriptions, then returns to center
    script.window(False, force=True)
    script.move(200001, 1465, 325, 2)
    script.pause(10)
    script.move(200001, 1364, 325, 2)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(20)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 12,
        "start_position": [12, 6, 10],
        "dimensions": [32, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 21 verbatim English pages visually transcribed from McR0XKEeMjs:1175.75-1315.625.",
            "audio": "Verified PCM (0.9974): la310_dungeon_bog1.acb.",
            "map": "Shared 297801 room 12 (32x22) holding ruins entrance (640x1136) and inner chamber (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [ent_tex, ch_tex],
        "native": native,
        "status": "Individually authored 21-page Mysterious Ruins - Inside scene (7800507). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "21 verified English pages transcribed verbatim from McR0XKEeMjs:1175.75-1315.625.",
            "actors": "Merald (100012500), Elbis (100012400), Lexa (100012300), Nichol (100000410, 64x64), Charie (100008700).",
            "audio": "la310_dungeon_bog1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_the_girls_explanation(value):
    """Lexa explains the key slates; a guardian monster appears and seals the exit, forcing a battle and Elbis holding the door (7800601, room 13)."""
    import recreate_story_scenes as r

    mission = "7800601"
    source = "McR0XKEeMjs:1315.625-1409.125"
    lines = [
        (1321.625, "Elbis", "There are slates used as keys to open the doors to the lower levels..."),
        (1323.750, "Merald", "And, the door to each level requires a different key..."),
        (1326.625, "Elbis", "Lexa, this is amazing! This is like, the discovery of the century or something!"),
        (1329.250, "Lexa", "Quiet! Keep your voices down!"),
        (1333.125, "Elbis", "Sorry... I'm just so excited! I mean, look! I can't stop shaking!"),
        (1335.750, "Merald", "We've never been able to get through a single door before, and here we just discovered how to do it! Even my heart is racing from the excitement!"),
        (1338.500, "Lexa", "This place appears to have been built by some of the people who constructed our ruins after they relocated here to Georl."),
        (1341.000, "Lexa", "But...we can look into that later. We must return to report what we have learned as soon as possible!"),
        (1350.500, "???", "You who possess the blood of outsiders. The treasure here was not meant for your hands. You thieves shall not leave this place alive."),
        (1354.500, "Nichol", "What...? This monster must be guarding the ruins!"),
        (1361.375, "Charie", "Look! The entrance! It's closing!"),
        (1363.500, "Elbis", "It can't be!"),
        (1368.250, "Merald", "This is bad! We need to get out of here right now!"),
        (1370.625, "???", "You shall not escape! You shall rot here amid despair!"),
        (1373.750, "Elbis", "Looks like we'll have to take care of this thing if we want to get out of here alive!"),
        (1376.750, "Merald", "Urk! What about the door!?"),
        (1378.750, "Lexa", "Forget the door!"),
        (1388.375, "???", "Foolish thieves! You shall regret your folly as I tear you to pieces!"),
        # Post-battle
        (1397.875, "Charie", "We did it! We defeated the monster!"),
        (1402.375, "Elbis", "No time to celebrate! I'll hold the door! Everybody, run!"),
    ]
    ids = {
        "Elbis": 100012400,
        "Merald": 100012500,
        "Lexa": 100012300,
        "Nichol": 100000410,
        "Charie": 100008700,
        "???": None,
    }
    dialogue = _dialogue(lines, ids)

    ch_tex = _tex(r, "data/events/art/7800507-ruins-chamber.png", "scene_7800507_ruins_chamber.png", source)
    guard_tex = _tex(r, "data/events/art/7800601-ruins-guardian.png", "scene_7800601_ruins_guardian.png", source)
    objects = [
        _obj("ruins chamber", ch_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("ruins guardian chamber", guard_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100012300, [378, 325], True),   # Lexa
        _npc(200002, 100012500, [340, 410], True),   # Merald
        _npc(200003, 100012400, [415, 410], True),   # Elbis
        _npc(200004, 100000410, [335, 635], True),   # Nichol (64x64)
        _npc(200005, 100008700, [420, 635], True),   # Charie
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.face(200005, 1)
    script.pause(12)

    script.window(True, force=True)
    for idx in range(0, 8):
        script.say(idx)

    # Guardian monster materializes on the magic circle; music turns tense
    script.window(False, force=True)
    script.music("la320_dungeon_fortress1.acb")
    script.move(200001, 1364, 325, 0, wait=False)
    script.move(200002, 1326, 410, 0, wait=False)
    script.move(200003, 1401, 410, 0, wait=False)
    script.move(200004, 1321, 635, 0, wait=False)
    script.move(200005, 1406, 635, 0)
    script.camera(1364, 626, 0)
    script.pause(12)
    script.window(True, force=True)
    for idx in range(8, 12):
        script.say(idx)

    # Party rushes down to the south row facing the guardian
    script.window(False, force=True)
    script.move(200002, 1250, 635, 3, wait=False)
    script.move(200004, 1310, 635, 3, wait=False)
    script.move(200005, 1370, 635, 3, wait=False)
    script.move(200001, 1430, 635, 3, wait=False)
    script.move(200003, 1485, 635, 3)
    for eid in (200001, 200002, 200003, 200004):
        script.face(eid, 1, wait=False)
    script.face(200005, 1)
    script.window(True, force=True)
    for idx in range(12, 18):
        script.say(idx)

    # Battle fade out / fade in -> guardian defeated, back to clean chamber
    script.window(False, force=True)
    script.add(14, FADE_OUT, wait=True)
    script.move(200002, 285, 610, 0, wait=False)
    script.move(200004, 330, 645, 0, wait=False)
    script.move(200003, 378, 600, 0, wait=False)
    script.move(200005, 425, 645, 0, wait=False)
    script.move(200001, 460, 605, 0)
    script.camera(378, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.pause(10)
    script.window(True, force=True)
    script.say(18)
    script.window(False, force=True)
    script.move(200003, 378, 705, 3)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(19)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 13,
        "start_position": [13, 6, 10],
        "dimensions": [32, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 20 verbatim English pages visually transcribed from McR0XKEeMjs:1315.625-1409.125.",
            "audio": "Verified PCM (0.9920 / 0.8053): la303_dungeon_cave1.acb -> la320_dungeon_fortress1.acb.",
            "map": "Shared 297801 room 13 (32x22) holding inner chamber (640x1136) and guardian chamber (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [ch_tex, guard_tex],
        "native": native,
        "status": "Individually authored 20-page The Girl's Explanation scene (7800601). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "20 verified English pages transcribed verbatim from McR0XKEeMjs:1315.625-1409.125.",
            "actors": "Elbis (100012400), Merald (100012500), Lexa (100012300), Nichol (100000410, 64x64), Charie (100008700).",
            "audio": "la303_dungeon_cave1.acb -> la320_dungeon_fortress1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_hate_matters_not(value):
    """Elbis holds up the heavy closing stone door while Lexa refuses to abandon him and Nichol devises a rescue plan (7800607, room 14)."""
    import recreate_story_scenes as r

    mission = "7800607"
    source = "McR0XKEeMjs:1409.125-1517.5"
    lines = [
        (1414.125, "Lexa", "Elbis! We're clear! Come on!"),
        (1419.000, "Elbis", "Sorry... I don't think I can..."),
        (1422.000, "Lexa", "What!? Hurry!"),
        (1429.750, "Elbis", "The door is too heavy. It's taking everything I have to hold it up. If I let up even a little, I'll be flatter than a pancake."),
        (1433.500, "Lexa", "S-stop joking around! Hurry up and get out of there!"),
        (1440.875, "Lexa", "Why now!? You always find ridiculous ways to get out of hopeless situations! This is too cliche a way for you to die!"),
        (1445.875, "Elbis", "It's true that I'm usually pretty amazing doing that, but this was the only thing I could come up with this time."),
        (1450.500, "Elbis", "Heh... Not even a strength boost from a dancer or wind magic are going to help this time. I don't see any way out of this one..."),
        (1455.750, "Lexa", "No... This...can't be happening..."),
        (1461.625, "Elbis", "It's all right. If you try to help me, the Madam will end up losing two valuable pieces in her plans."),
        (1465.125, "Elbis", "Rookie...you get me, don't you?"),
        (1471.625, "Merald", "Yes...I do. Elbis, your death here today shall not only save us, but will further the Madam's goals."),
        (1474.500, "Elbis", "That's enough for me. I knew you'd understand."),
        (1478.750, "Elbis", "Now go! When you finally do find her treasure, I'll be watching from the other side!"),
        (1481.625, "Merald", "Lexa, we must go..."),
        (1487.625, "Lexa", "No... I can't return to the Madam like this. We have to save Elbis."),
        (1492.125, "Merald", "Are you going to let his sacrifice be in vain!? Staying here to witness his final moments is inhumane!"),
        (1495.625, "Lexa", "I couldn't care less about his sacrifice or being inhumane!"),
        (1500.875, "Lexa", "You can hate me if you want! But, it doesn't matter if it's Elbis or you! I will not abandon a friend, no matter what!"),
        (1504.125, "Merald", "B-but Lexa...! You must realize that there's nothing we can do!"),
        (1508.000, "Nichol", "Actually, I might have a plan."),
        (1513.250, "Nichol", "But, there's no time to waste. We must act now."),
    ]
    ids = {
        "Lexa": 100012300,
        "Elbis": 100012400,
        "Merald": 100012500,
        "Nichol": 100000410,
        "Charie": 100008700,
    }
    dialogue = _dialogue(lines, ids)

    door_tex = _tex(r, "data/events/art/7800607-ruins-door.png", "scene_7800607_ruins_door.png", source)
    objects = [_obj("ruins closing door", door_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012400, [378, 340], True),   # Elbis holding up the stone door
        _npc(200002, 100000410, [175, 470], True),   # Nichol (64x64)
        _npc(200003, 100012500, [225, 570], True),   # Merald
        _npc(200004, 100012300, [378, 595], True),   # Lexa
        _npc(200005, 100008700, [520, 580], True),   # Charie
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la106_event_bonds.acb")
    script.face(200001, 0, wait=False)
    for eid in (200002, 200003, 200004):
        script.face(eid, 1, wait=False)
    script.face(200005, 1)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 14):
        script.say(idx)

    # Merald steps toward Lexa urging her to leave; Lexa stands firm
    script.window(False, force=True)
    script.move(200003, 335, 595, 2)
    script.face(200003, 3, wait=False)
    script.face(200004, 2)
    script.window(True, force=True)
    for idx in range(14, 20):
        script.say(idx)

    # Nichol steps forward with a plan and runs up beside Elbis
    script.window(False, force=True)
    script.move(200002, 310, 505, 2)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1)
    script.window(True, force=True)
    script.say(20)
    script.window(False, force=True)
    script.move(200002, 310, 355, 3)
    script.face(200002, 3)
    script.window(True, force=True)
    script.say(21)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 14,
        "start_position": [14, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 22 verbatim English pages visually transcribed from McR0XKEeMjs:1409.125-1517.5.",
            "audio": "Verified PCM (0.9972): la106_event_bonds.acb.",
            "map": "Shared 297801 room 14 (14x22) holding ruins closing stone door (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [door_tex],
        "native": native,
        "status": "Individually authored 22-page Hate Matters Not scene (7800607). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "22 verified English pages transcribed verbatim from McR0XKEeMjs:1409.125-1517.5.",
            "actors": "Lexa (100012300), Elbis (100012400), Merald (100012500), Nichol (100000410, 64x64), Charie (100008700).",
            "audio": "la106_event_bonds.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_friends_and_trust(value):
    """Outside the ruins, Elbis recaps Nichol's daring door-rescue plan in flashback, then Lexa comforts Merald (7800701, room 15)."""
    import recreate_story_scenes as r

    mission = "7800701"
    source = "McR0XKEeMjs:1517.5-1713.25"
    lines = [
        (1522.500, "Elbis", "Phew! Fresh air has never tasted so good! I guess I can thank my near-death experience for that."),
        (1529.625, "Lexa", "Nichol, you sure surprised me back there. That was certainly a risky plan you came up with."),
        (1533.750, "Charie", "It was great! I didn't know tacticians could come up with such great plans in tight spots like that!"),
        (1537.500, "Nichol", "It was only luck. I could not have accomplished it without everybody's help."),
        (1541.750, "Elbis", "That was more than luck! Who comes up with a crazy plan like that!?"),
        # Flashback at the ruins door
        (1554.625, "Elbis", "So let me get this straight. Lexa uses her wind magic to give the rookie's legs a speed boost..."),
        (1566.500, "Elbis", "Charie uses her dancing to power up the rookie and Nichol's bodies to their absolute limits."),
        (1576.125, "Elbis", "Nichol helps me hold up the door, while the rookie jumps back inside and then sprints out, pushing me from behind."),
        (1585.500, "Elbis", "Nichol holds the door until we're clear, Lexa and the others pull us out, and with that, Elbis has left the building..."),
        (1592.875, "Elbis", "Even I'm not sure I would've come up with something that risky."),
        # Back outside in the forest clearing
        (1603.000, "Lexa", "One wrong step and you would have been the one crushed."),
        (1607.250, "Lexa", "Even with Charie's extra power boost, you are quite brave to do such a thing."),
        (1611.750, "Nichol", "I know what it feels like wanting to protect a friend at all costs. I'm simply glad I could be of help."),
        (1618.875, "Nichol", "I'm thinner and more agile than Elbis, so I calculated that I had a better chance of slipping through after letting go of the door."),
        (1622.375, "Nichol", "But as I said, it would not have worked without everybody doing their part."),
        (1627.625, "Elbis", "Oh you sly dog! Hero of the day! I owe you my life! Thank you!"),
        (1632.875, "Charie", "I thought it was just a dangerous gamble! But, it looks like our tactician took every little detail into account!"),
        # Elbis, Nichol, Charie head ahead; Lexa and Merald talk
        (1640.500, "Lexa", "Merald? Is something wrong?"),
        (1643.125, "Merald", "Was I...mistaken back there...?"),
        (1644.875, "Lexa", "Merald..."),
        (1650.250, "Merald", "I had judged Elbis to be beyond saving... But Lexa...you and Nichol proved me wrong."),
        (1654.375, "Merald", "I've become a cold, heartless beast who's more worried about results, haven't I?"),
        (1658.000, "Lexa", "What are you talking about!? If you hadn't been there, we wouldn't have been able to save him, you know!"),
        (1665.500, "Lexa", "Merald, you did what only you could have done. Isn't that enough?"),
        (1668.500, "Merald", "But..."),
        (1673.375, "Lexa", "Stop dwelling on it! If you're ever in the wrong again, I'll make sure to let you know!"),
        (1676.750, "Lexa", "In return, I expect you to do the same for me. That's what friends are for, right?"),
        (1679.000, "Merald", "Lexa..."),
        (1684.750, "Lexa", "I know! When we get back, I'll help you paint your nails a new color! Then you can kiss the old Merald goodbye!"),
        (1689.375, "Lexa", "So, stop fretting already! We need you to cover our backs!"),
        (1691.125, "Merald", "You're...too kind..."),
        (1694.500, "Merald", "You remind me of...the Madam..."),
        (1699.000, "Lexa", "What...? Hahaha... There's no way I could ever compare to the Madam."),
        (1702.500, "Lexa", "Well, it's nice to know you can still crack a joke! Let's hurry and catch up with the others!"),
        (1708.875, "Merald", "I think I finally understand why the Madam chose you to head the stewards."),
    ]
    ids = {
        "Elbis": 100012400,
        "Lexa": 100012300,
        "Charie": 100008700,
        "Nichol": 100000410,
        "Merald": 100012500,
    }
    dialogue = _dialogue(lines, ids)

    exit_tex = _tex(r, "data/events/art/7800701-forest-exit.png", "scene_7800701_forest_exit.png", source)
    door_tex = _tex(r, "data/events/art/7800607-ruins-door.png", "scene_7800607_ruins_door.png", source)
    objects = [
        _obj("forest clearing exit", exit_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("ruins door flashback", door_tex, [0, 0, 640, 1136], [1044, 58]),
    ]

    actors = [
        _npc(200001, 100012400, [485, 515], True),   # Elbis
        _npc(200002, 100012300, [315, 550], True),   # Lexa
        _npc(200003, 100008700, [395, 435], True),   # Charie
        _npc(200004, 100000410, [395, 515], True),   # Nichol (64x64)
        _npc(200005, 100012500, [215, 515], True),   # Merald
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la203_town_porttown.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 3)
    script.pause(15)

    script.window(True, force=True)
    for idx in range(0, 5):
        script.say(idx)

    # Flashback cut to the ruins door rescue!
    script.window(False, force=True)
    script.add(14, FADE_OUT, wait=True)
    script.music("la301_dungeon_temple1.acb")
    script.move(200001, 1364, 340, 0, wait=False)
    script.move(200004, 1445, 430, 0, wait=False)
    script.move(200003, 1375, 450, 0, wait=False)
    script.move(200005, 1300, 495, 0, wait=False)
    script.move(200002, 1215, 495, 0)
    script.camera(1364, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.window(True, force=True)
    script.say(5)
    script.say(6)
    # Nichol runs up to help hold door; Merald sprints out pushing Elbis
    script.window(False, force=True)
    script.move(200004, 1425, 345, 3, wait=False)
    script.move(200005, 1364, 365, 3)
    script.window(True, force=True)
    script.say(7)
    script.window(False, force=True)
    script.move(200001, 1364, 540, 3, wait=False)
    script.move(200005, 1364, 485, 3)
    script.window(True, force=True)
    script.say(8)
    script.window(False, force=True)
    script.move(200004, 1425, 535, 3)
    script.window(True, force=True)
    script.say(9)

    # Return to the forest clearing outside the ruins
    script.window(False, force=True)
    script.add(14, FADE_OUT, wait=True)
    script.music("la203_town_porttown.acb")
    script.move(200001, 485, 515, 0, wait=False)
    script.move(200002, 315, 550, 0, wait=False)
    script.move(200003, 395, 435, 0, wait=False)
    script.move(200004, 395, 515, 0, wait=False)
    script.move(200005, 215, 515, 0)
    script.face(200001, 2, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 3)
    script.camera(378, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.window(True, force=True)
    for idx in range(10, 17):
        script.say(idx)

    # Elbis, Nichol, and Charie walk east off-screen; Lexa stays back with Merald
    script.window(False, force=True)
    script.move(200001, 690, 515, 2, wait=False)
    script.move(200003, 690, 435, 2, wait=False)
    script.move(200004, 690, 515, 2)
    script.visible(200001, False)
    script.visible(200003, False)
    script.visible(200004, False)
    script.music("la106_event_bonds.acb")
    script.move(200002, 305, 515, 2)
    script.face(200002, 2, wait=False)
    script.face(200005, 3)
    script.window(True, force=True)
    for idx in range(17, 34):
        script.say(idx)

    # Lexa runs east; Merald reflects softly before following
    script.window(False, force=True)
    script.move(200002, 690, 515, 3)
    script.visible(200002, False)
    script.pause(10)
    script.window(True, force=True)
    script.say(34)
    script.window(False, force=True)
    script.move(200005, 690, 515, 2)
    script.visible(200005, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 15,
        "start_position": [15, 6, 10],
        "dimensions": [32, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 35 verbatim English pages visually transcribed from McR0XKEeMjs:1517.5-1713.25.",
            "audio": "Verified PCM (0.9965 / 0.9901 / 0.9941): la203_town_porttown.acb -> la301_dungeon_temple1.acb -> la203_town_porttown.acb -> la106_event_bonds.acb.",
            "map": "Shared 297801 room 15 (32x22) holding forest exit clearing (640x1136) and ruins door flashback (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [exit_tex, door_tex],
        "native": native,
        "status": "Individually authored 35-page Friends and Trust scene (7800701). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "35 verified English pages transcribed verbatim from McR0XKEeMjs:1517.5-1713.25.",
            "actors": "Elbis (100012400), Lexa (100012300), Charie (100008700), Nichol (100000410, 64x64), Merald (100012500).",
            "audio": "la203_town_porttown.acb, la301_dungeon_temple1.acb, la106_event_bonds.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_an_unwelcome_encounter(value):
    """Two elite Aldore soldiers spot the party along the forest trail and attack (7800706, room 16)."""
    import recreate_story_scenes as r

    mission = "7800706"
    source = "McR0XKEeMjs:1713.25-1742.625"
    lines = [
        (1718.625, "Perceptive Aldore Soldier", "You there! What are you doing here!?"),
        (1723.625, "Lexa", "Aldore soldiers... Looks like we got sloppy after surviving the ruins..."),
        (1729.500, "Elbis", "Well, we've been found out. Nothing to do now but to take care of these guys before they call for backup."),
        (1734.250, "Merald", "I'll take care of Lexa! Give them hell!"),
        (1738.875, "Arrogant Aldore Soldier", "Fools! We are elites! Do you really think you can win!?"),
    ]
    ids = {
        "Perceptive Aldore Soldier": 200100400,
        "Arrogant Aldore Soldier": 200100400,
        "Lexa": 100012300,
        "Elbis": 100012400,
        "Merald": 100012500,
        "Nichol": 100000410,
        "Charie": 100008700,
    }
    dialogue = _dialogue(lines, ids)

    path_tex = _tex(r, "data/events/art/7800706-forest-path.png", "scene_7800706_forest_path.png", source)
    objects = [_obj("forest trail", path_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 200100400, [320, 325], True),   # Perceptive Aldore Soldier
        _npc(200002, 200100400, [430, 325], True),   # Arrogant Aldore Soldier
        _npc(200003, 100012400, [410, 760], True),   # Elbis
        _npc(200004, 100012500, [260, 815], True),   # Merald
        _npc(200005, 100012300, [320, 830], True),   # Lexa
        _npc(200006, 100008700, [378, 880], True),   # Charie
        _npc(200007, 100000410, [470, 855], True),   # Nichol (64x64)
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la108_event_army.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.pause(10)

    # Party walks north into the soldiers' sight
    script.move(200003, 410, 520, 2, wait=False)
    script.move(200004, 260, 560, 2, wait=False)
    script.move(200005, 320, 610, 2, wait=False)
    script.move(200006, 378, 645, 2, wait=False)
    script.move(200007, 470, 600, 2)
    for eid in (200003, 200004, 200005, 200006):
        script.face(eid, 1, wait=False)
    script.face(200007, 1)

    script.window(True, force=True)
    for idx in range(0, 5):
        script.say(idx)
    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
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
            "dialogue": "All 5 verbatim English pages visually transcribed from McR0XKEeMjs:1713.25-1742.625.",
            "audio": "Verified PCM (0.9990): la108_event_army.acb.",
            "map": "Shared 297801 room 16 (14x22) holding mossy forest trail (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [path_tex],
        "native": native,
        "status": "Individually authored 5-page An Unwelcome Encounter scene (7800706). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "5 verified English pages transcribed verbatim from McR0XKEeMjs:1713.25-1742.625.",
            "actors": "Aldore Soldiers (200100400), Lexa (100012300), Elbis (100012400), Merald (100012500), Nichol (100000410, 64x64), Charie (100008700).",
            "audio": "la108_event_army.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_you_wont_right(value):
    """After defeating the soldiers, Elbis takes their Aldore uniforms and gives them to Nichol as a parting gift (7800708, room 17)."""
    import recreate_story_scenes as r

    mission = "7800708"
    source = "McR0XKEeMjs:1742.625-1824.75"
    lines = [
        (1748.250, "Lexa", "Oops... I think today left me with too much adrenaline. I hope...we didn't go too far..."),
        (1752.480, "Elbis", "Don't sweat it! They're out cold now, and I doubt they'll remember our faces after that pounding."),
        (1761.250, "Merald", "If you're that worried, why don't we just take their things? That way they won't be able to do anything until they've reported back to their unit."),
        (1763.625, "Lexa", "Great idea! Elbis, do it!"),
        (1766.250, "Elbis", "Right!"),
        (1771.125, "Charie", "Sh-should we really be doing this...?"),
        (1781.250, "Lexa", "Perfect! That should buy us some time."),
        (1787.000, "Elbis", "These Aldore soldier uniforms may come in handy. Nichol, you should hold on to them."),
        (1788.875, "Nichol", "Me?"),
        (1793.875, "Elbis", "You never know what might happen on your search for your friend. You could end up having to infiltrate one of their bases!"),
        (1798.750, "Lexa", "I don't think Nichol is the kind of person to do something that stupid. ...Or is he?"),
        (1805.500, "Lexa", "I suppose this is just Elbis's way of saying thank you. So, why don't you take them? You can always throw them away later if you don't need them."),
        (1811.750, "Nichol", "All right. Thank you Elbis. Perhaps I will find a use for these one day."),
        (1816.625, "Elbis", "That's the spirit! What do you say we get outta here before more of these guys show up!?"),
    ]
    ids = {
        "Lexa": 100012300,
        "Elbis": 100012400,
        "Merald": 100012500,
        "Charie": 100008700,
        "Nichol": 100000410,
        "Defeated Aldore Soldier": 200100400,
    }
    dialogue = _dialogue(lines, ids)

    path_tex = _tex(r, "data/events/art/7800706-forest-path.png", "scene_7800706_forest_path.png", source)
    objects = [_obj("forest trail", path_tex, [0, 0, 640, 1136], [58, 58])]

    actors = [
        _npc(200001, 100012400, [395, 500], True),   # Elbis
        _npc(200002, 100012500, [260, 560], True),   # Merald
        _npc(200003, 100012300, [325, 610], True),   # Lexa
        _npc(200004, 100008700, [420, 655], True),   # Charie
        _npc(200005, 100000410, [475, 595], True),   # Nichol (64x64)
        _npc(200006, 200100400, [320, 345], True),   # Defeated Soldier 1
        _npc(200007, 200100400, [430, 345], True),   # Defeated Soldier 2
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    for eid in (200001, 200002, 200003, 200004):
        script.face(eid, 1, wait=False)
    script.face(200005, 1)
    script.pause(12)

    script.window(True, force=True)
    for idx in range(0, 6):
        script.say(idx)

    # Elbis steps up to strip the uniforms (fade blink) and returns to hand them to Nichol
    script.window(False, force=True)
    script.move(200001, 378, 395, 3)
    script.add(14, FADE_OUT, wait=True)
    script.visible(200006, False)
    script.visible(200007, False)
    script.move(200001, 395, 500, 0)
    script.face(200001, 0)
    script.add(14, FADE_IN, wait=True)
    script.window(True, force=True)
    for idx in range(6, 12):
        script.say(idx)

    # Elbis walks over to Nichol and hands over the uniforms
    script.window(False, force=True)
    script.move(200001, 475, 535, 2)
    script.face(200001, 0, wait=False)
    script.face(200005, 1)
    script.window(True, force=True)
    script.say(12)
    script.say(13)

    # Everyone hurries north off-screen
    script.window(False, force=True)
    script.move(200001, 430, 100, 3, wait=False)
    script.move(200002, 310, 100, 3, wait=False)
    script.move(200003, 355, 100, 3, wait=False)
    script.move(200005, 455, 100, 3, wait=False)
    script.move(200004, 410, 100, 3)
    for eid in (200001, 200002, 200003, 200004, 200005):
        script.visible(eid, False)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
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
            "dialogue": "All 14 verbatim English pages visually transcribed from McR0XKEeMjs:1742.625-1824.75.",
            "audio": "Verified PCM (0.9951): la302_dungeon_forest1.acb.",
            "map": "Shared 297801 room 17 (14x22) reusing mossy forest trail (640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [path_tex],
        "native": native,
        "status": "Individually authored 14-page You won't...right? scene (7800708). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "14 verified English pages transcribed verbatim from McR0XKEeMjs:1742.625-1824.75.",
            "actors": "Lexa (100012300), Elbis (100012400), Merald (100012500), Charie (100008700), Nichol (100000410, 64x64), Aldore Soldiers (200100400).",
            "audio": "la302_dungeon_forest1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_wishing_for_a_reunion(value):
    """The party parts ways at the mountain fork; Galas departs for the labor camp; Lexa's trio lures away the Aldore squad and heads home to Madam's Manor (7800801, room 18)."""
    import recreate_story_scenes as r

    mission = "7800801"
    source = "McR0XKEeMjs:1824.75-2056.375"
    lines = [
        # Mountain fork farewell (0..11)
        (1834.500, "Merald", "Well, Dragon's Village is that way, right? This is where we part ways."),
        (1838.625, "Lexa", "Don't you think we should see Charie safely home first?"),
        (1843.750, "Nichol", "If it's out of your way, please don't trouble yourselves. I'll see that she gets back."),
        (1846.625, "Lexa", "Are you sure?"),
        (1850.625, "Charie", "You have something important to do, right? Don't worry about me! Just make sure you come and visit some time!"),
        (1858.875, "Lexa", "Sorry for being in such a hurry. Next time, we'll chat over some tea."),
        (1864.875, "Elbis", "Charie, Nichol, thanks again for the help. Next time we meet, let's go on another exciting adventure!"),
        (1869.750, "Merald", "I look forward to the day we meet again."),
        (1875.125, "Nichol", "As do I. Take care of yourselves."),
        (1881.750, "Charie", "Goodbye everyone!"),
        # Galas and Aldore soldiers arrive at the fork (10..17)
        (1904.125, "Galas", "You! Are you sure those suspicious characters came this way!?"),
        (1909.875, "Frightened Aldore Soldier", "Y-yes, sir. We believe so. However, the scouts sent to track them have not reported in yet..."),
        (1911.625, "Aldore Messenger", "Sir Galas!"),
        (1914.500, "Galas", "What is it!?"),
        (1919.750, "Aldore Messenger", "We just received report that the group believed to be from Lapis is headed toward the labor camp!"),
        (1925.625, "Galas", "The labor camp!? Heheheh... Excellent! Things are about to get interesting!"),
        (1934.250, "Galas", "I'm going to the labor camp! You lot deal with those scums! Show no mercy!"),
        (1938.500, "Aldore Soldiers", "Yes sir!"),
        (1948.000, "Aldore Commander", "All right men! We'll start our search this way!"),
        # Cliff ledge decoy (19..26)
        (1955.000, "Lexa", "Hey, you goons!"),
        (1958.875, "Elbis", "Way to go! You got the jump on me before I could get the jump on them!"),
        (1963.500, "Merald", "*Sigh* There's never a dull moment when I'm around you two."),
        (1969.000, "Lexa", "Where do you think you're going, you dumb bucketheads!? We're right here!"),
        (1974.750, "Lexa", "Elbis! Merald! We're going to draw their attention to make sure Nichol and Charie get back safely!"),
        (1977.375, "Elbis", "Roger that!"),
        (1978.875, "Merald", "Understood!"),
        (1983.500, "Aldore Commander", "After them! Don't let them escape!"),
        # Grassy coast epilogue (27..35)
        (2004.500, "Elbis", "Well, that was certainly disappointing. Was that all of them? I've barely broken a sweat!"),
        (2009.500, "Merald", "Maybe the only ones we really need to worry about are the Orders. The rest of the soldiers are probably just fodder."),
        (2016.375, "Merald", "But, we can ponder about that later. Lexa, I knew you'd want to make sure those two were safe."),
        (2029.750, "Elbis", "That's Lexa for you! Just another reason why I respect her so much. She's young, but she's got it where it counts!"),
        (2032.625, "Lexa", "Oh, stop it. You're going to make me blush."),
        (2037.250, "Lexa", "I'm just repaying the debt we owe those two for their help. Now we can finally go report our findings."),
        (2043.125, "Elbis", "They certainly were good people. I hope we see them again someday."),
        (2045.625, "Lexa", "I'm sure we can once our goals have been realized."),
        (2049.750, "Merald", "We should return to the mansion. The Madam will be waiting for us."),
    ]
    ids = {
        "Merald": 100012500,
        "Lexa": 100012300,
        "Nichol": 100000410,
        "Charie": 100008700,
        "Elbis": 100012400,
        "Galas": 100007900,
        "Frightened Aldore Soldier": 200100400,
        "Aldore Messenger": 200100400,
        "Aldore Soldiers": 200100400,
        "Aldore Commander": 200100400,
    }
    dialogue = _dialogue(lines, ids)

    fork_tex = _tex(r, "data/events/art/7800801-mountain-fork.png", "scene_7800801_mountain_fork.png", source)
    ledge_tex = _tex(r, "data/events/art/7800801-cliff-ledge.png", "scene_7800801_cliff_ledge.png", source)
    coast_tex = _tex(r, "data/events/art/7800801-grassy-coast.png", "scene_7800801_grassy_coast.png", source)
    objects = [
        _obj("mountain fork", fork_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("cliff ledge", ledge_tex, [0, 0, 640, 1136], [1044, 58]),
        _obj("grassy coast", coast_tex, [0, 0, 640, 1136], [2030, 58]),
    ]

    actors = [
        _npc(200001, 100012300, [345, 760], True),    # Lexa
        _npc(200002, 100012400, [295, 815], True),    # Elbis
        _npc(200003, 100012500, [325, 875], True),    # Merald
        _npc(200004, 100000410, [440, 815], True),    # Nichol (64x64)
        _npc(200005, 100008700, [465, 890], True),    # Charie
        _npc(200006, 100007900, [395, 450], False),   # Galas
        _npc(200007, 200100400, [305, 515], False),   # Aldore Commander / Soldier 1
        _npc(200008, 200100400, [275, 575], False),   # Soldier 2
        _npc(200009, 200100400, [340, 575], False),   # Soldier 3
        _npc(200010, 200100400, [475, 520], False),   # Soldier 4
        _npc(200011, 200100400, [445, 575], False),   # Soldier 5
        _npc(200012, 200100400, [395, 780], False),   # Aldore Messenger
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la308_dungeon_way1.acb")
    script.pause(12)

    # Party walks up to the mountain fork
    script.move(200001, 345, 470, 2, wait=False)
    script.move(200002, 295, 525, 2, wait=False)
    script.move(200003, 325, 590, 2, wait=False)
    script.move(200004, 435, 505, 2, wait=False)
    script.move(200005, 465, 580, 2)
    script.face(200001, 3, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 3, wait=False)
    script.face(200004, 2, wait=False)
    script.face(200005, 2)
    script.window(True, force=True)
    for idx in range(0, 10):
        script.say(idx)

    # Nichol & Charie head east; Lexa, Elbis, Merald head west
    script.window(False, force=True)
    script.move(200004, 690, 505, 2, wait=False)
    script.move(200005, 690, 580, 2, wait=False)
    script.move(200001, 90, 470, 2, wait=False)
    script.move(200002, 90, 525, 2, wait=False)
    script.move(200003, 90, 590, 2)
    for eid in (200001, 200002, 200003, 200004, 200005):
        script.visible(eid, False)

    # Galas and his Aldore soldiers march into the fork
    script.add(14, FADE_OUT, wait=True)
    script.music("la320_dungeon_fortress1.acb")
    for eid in (200006, 200007, 200008, 200009, 200010, 200011):
        script.visible(eid, True)
    script.face(200006, 0, wait=False)
    for eid in (200007, 200008, 200009, 200010):
        script.face(eid, 1, wait=False)
    script.face(200011, 1)
    script.add(14, FADE_IN, wait=True)
    script.window(True, force=True)
    script.say(10)
    script.say(11)

    # Aldore Messenger runs up from the south
    script.window(False, force=True)
    script.visible(200012, True)
    script.move(200012, 395, 585, 3)
    script.face(200012, 1)
    script.window(True, force=True)
    for idx in range(12, 18):
        script.say(idx)

    # Galas leaves south toward the labor camp; Commander rallies troops
    script.window(False, force=True)
    script.move(200006, 395, 920, 3)
    script.visible(200006, False)
    script.window(True, force=True)
    script.say(18)

    # Cut to cliff ledge where Lexa, Elbis, and Merald taunt the soldiers!
    script.window(False, force=True)
    script.music("la315_dungeon_mountains1.acb")
    script.move(200001, 1345, 540, 0, wait=False)
    script.move(200002, 1280, 565, 0, wait=False)
    script.move(200003, 1235, 490, 0)
    script.visible(200001, True)
    script.visible(200002, True)
    script.visible(200003, True)
    script.face(200001, 3, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 3)
    script.camera(1364, 626, 0)
    script.window(True, force=True)
    for idx in range(19, 26):
        script.say(idx)

    # Trio runs west off the cliff ledge; Commander gives chase
    script.window(False, force=True)
    script.move(200001, 1045, 540, 3, wait=False)
    script.move(200002, 1045, 565, 3, wait=False)
    script.move(200003, 1045, 490, 3)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, False)
    script.window(True, force=True)
    script.say(26)

    # Fade to grassy coast overlooking the sea after beating the squad
    script.window(False, force=True)
    script.add(14, FADE_OUT, wait=True)
    script.music("la308_dungeon_way1.acb")
    for eid in (200007, 200008, 200009, 200010, 200011, 200012):
        script.visible(eid, False)
    script.move(200001, 2350, 445, 0, wait=False)
    script.move(200003, 2270, 545, 0, wait=False)
    script.move(200002, 2395, 525, 0)
    script.visible(200001, True)
    script.visible(200002, True)
    script.visible(200003, True)
    script.face(200001, 0, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 3)
    script.camera(2350, 626, 0)
    script.add(14, FADE_IN, wait=True)
    script.pause(12)
    script.window(True, force=True)
    for idx in range(27, 36):
        script.say(idx)

    script.window(False, force=True)
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 18,
        "start_position": [18, 6, 10],
        "dimensions": [48, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(48)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 36 verbatim English pages visually transcribed from McR0XKEeMjs:1824.75-2056.375.",
            "audio": "Verified PCM (0.9989 / 0.9961 / 0.9697): la308_dungeon_way1.acb -> la320_dungeon_fortress1.acb -> la315_dungeon_mountains1.acb -> la308_dungeon_way1.acb.",
            "map": "Shared 297801 room 18 (48x22) holding mountain fork, cliff ledge, and grassy coast (3x 640x1136).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [fork_tex, ledge_tex, coast_tex],
        "native": native,
        "status": "Individually authored 36-page Wishing for a Reunion scene (7800801). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "36 verified English pages transcribed verbatim from McR0XKEeMjs:1824.75-2056.375.",
            "actors": "Merald (100012500), Lexa (100012300), Nichol (100000410, 64x64), Charie (100008700), Elbis (100012400), Galas (100007900), Aldore Soldiers (200100400).",
            "audio": "la308_dungeon_way1.acb, la320_dungeon_fortress1.acb, la315_dungeon_mountains1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)


def native_where_destinies_intersect_after(value):
    """3-part epilogue: Part 1 (297801 room 19) Nichol arrives at Labor Camp; Part 2 (502201 room 18) Charie dances in Dragon's Village; Part 3 (504501 room 24) Lexa's trio returns to Madam's Manor (7800807)."""
    import recreate_story_scenes as r

    mission = "7800807"
    source = "McR0XKEeMjs:2056.375-2138.325"
    lines = [
        (2116.750, "Lexa", "I'm back! Call the Madam! And gather the other stewards!"),
        (2120.125, "Lexa", "I've returned with wonderful news for the Madam about how to get to the treasure in the ruins!"),
    ]
    ids = {
        "Nichol": 100000410,
        "Sakura": 100000610,
        "Lasswell": 100000210,
        "Charie": 100008700,
        "Duke": 100008400,
        "Lexa": 100012300,
        "Elbis": 100012400,
        "Merald": 100012500,
    }
    dialogue = _dialogue(lines, ids)

    camp_tex = _tex(r, "data/events/art/7800807-labor-camp.png", "scene_7800807_labor_camp.png", source)
    sq_tex = _tex(r, "data/events/art/7800807-dragon-village-square.png", "scene_7800807_dragon_village_square.png", source)
    manor_tex = _tex(r, "data/events/art/7800807-madam-manor.png", "scene_7800807_madam_manor.png", source)

    # Part 1: Labor Camp (297801 room 19, 397800802 v8)
    part1_objects = [_obj("labor camp", camp_tex, [0, 0, 640, 1136], [58, 58])]
    part1_actors = [
        _npc(200001, 100000410, [145, 760], True),   # Nichol (64x64)
        _npc(200002, 100000610, [485, 595], True),   # Sakura (64x64)
        _npc(200003, 100000210, [450, 420], True),   # Lasswell
    ]
    part1 = r.SceneScript(cinema_continuous=True)
    part1.initialize([378, 626])
    part1.music("la308_dungeon_way1.acb")
    part1.face(200002, 2, wait=False)
    part1.face(200003, 0)
    part1.pause(12)
    # Nichol walks up through the labor camp to reunite with Sakura and Lasswell
    part1.move(200001, 405, 620, 2)
    part1.face(200001, 3, wait=False)
    part1.face(200002, 2)
    part1.pause(25)
    part1.face(200001, 1)
    part1.pause(25)
    part1.add(87)
    part1.add(14, FADE_OUT, wait=True)
    part1.add(119, struct.pack(">4i", 1, 18, 6, 10))

    # Part 2: Dragon's Village Square (502201 room 18 via existing_map_extension, 397800803 v4)
    part2_objects = [_obj("dragon village square", sq_tex, [0, 0, 640, 1136], [58, 58])]
    part2_actors = [
        _npc(200001, 100008700, [450, 650], True),   # Charie dancing in the plaza
        _npc(200002, 100008400, [130, 645], True),   # Duke watching warmly
    ]
    part2 = r.SceneScript(cinema_continuous=True)
    part2.initialize([378, 626])
    part2.music("la308_dungeon_way1.acb")
    part2.face(200002, 3, wait=False)
    part2.face(200001, 0)
    part2.add(14, FADE_IN, wait=True)
    part2.pause(15)
    # Charie dances across the square in front of the cheering villagers
    part2.move(200001, 390, 650, 2)
    part2.face(200001, 0)
    part2.pause(15)
    part2.move(200001, 495, 650, 2)
    part2.face(200001, 0)
    part2.pause(20)
    part2.add(87)
    part2.add(14, FADE_OUT, wait=True)
    part2.add(119, struct.pack(">4i", 2, 24, 6, 10))

    part2_native = {
        "format_version": 1033,
        "script_binding": ["397800803", "780080103", 4],
        "map_resource_id": "502201",
        "room_id": 18,
        "start_position": [18, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": part2_objects,
        "existing_map_extension": _ext(r, "502201", MAP_502201_CPK, 1048, 28),
        "actors": part2_actors,
        "commands": part2.commands,
        "label_command_indices": [],
        "handoff_command_index": len(part2.commands) - 1,
        "provenance": {
            "source": "McR0XKEeMjs:2081.375-2101.375",
            "audio": "Verified PCM (0.9995): la308_dungeon_way1.acb.",
            "map": "502201 room 18 via existing_map_extension (rooms 0..16 original, 17 used by 7500301).",
        },
    }

    # Part 3: Madam's Manor Grand Hall (504501 room 24 via existing_map_extension, 397800804 v6)
    part3_objects = [_obj("madam manor hall", manor_tex, [0, 0, 640, 1136], [58, 58])]
    part3_actors = [
        _npc(200001, 100012300, [378, 760], True),   # Lexa
        _npc(200002, 100012400, [330, 795], True),   # Elbis
        _npc(200003, 100012500, [425, 795], True),   # Merald
    ]
    part3 = r.SceneScript(cinema_continuous=True)
    part3.initialize([378, 626])
    part3.music("la308_dungeon_way1.acb")
    part3.add(14, FADE_IN, wait=True)
    part3.pause(10)
    # Lexa, Elbis, and Merald stride into Madam's Manor hall to deliver their news
    part3.move(200001, 378, 610, 2, wait=False)
    part3.move(200002, 330, 665, 2, wait=False)
    part3.move(200003, 425, 665, 2)
    part3.face(200001, 1, wait=False)
    part3.face(200002, 1, wait=False)
    part3.face(200003, 1)
    part3.window(True, force=True)
    part3.say(0)
    part3.say(1)
    part3.window(False, force=True)
    part3.pause(20)

    part3_native = {
        "format_version": 1033,
        "script_binding": ["397800804", "780080104", 6],
        "map_resource_id": "504501",
        "room_id": 24,
        "start_position": [24, 6, 10],
        "dimensions": [16, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(16)],
        "objects": part3_objects,
        "existing_map_extension": _ext(r, "504501", MAP_504501_CPK, 1048, 46),
        "actors": part3_actors,
        **part3.finish(),
        "provenance": {
            "source": "McR0XKEeMjs:2109.642-2138.325",
            "audio": "Verified PCM (1.0000): la308_dungeon_way1.acb.",
            "map": "504501 room 24 via existing_map_extension (rooms 0..23 original).",
        },
    }

    native = {
        "format_version": 1033,
        "map_resource_id": "297801",
        "room_id": 19,
        "start_position": [19, 6, 10],
        "dimensions": [14, 22],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(22) for x in range(14)],
        "objects": part1_objects,
        "actors": part1_actors,
        "commands": part1.commands,
        "label_command_indices": [],
        "handoff_command_index": len(part1.commands) - 1,
        "additional_event_parts": [part2_native, part3_native],
        "provenance": {
            "source": source,
            "dialogue": "All 2 verbatim English pages visually transcribed from McR0XKEeMjs:2056.375-2138.325.",
            "audio": "Verified PCM (0.9995 / 1.0000): la308_dungeon_way1.acb across all 3 parts.",
            "map": "Part 1 uses 297801 room 19 (labor camp); Part 2 uses 502201 room 18 (Dragon's Village square); Part 3 uses 504501 room 24 (Madam's Manor).",
        },
    }
    fields = {
        "actors": _actors_list(ids, source),
        "dialogue": dialogue,
        "authored_textures": [camp_tex, sq_tex, manor_tex],
        "native": native,
        "status": "Individually authored 3-part 2-page Where Destinies Intersect - After scene (7800807). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "2 verified English pages transcribed verbatim from McR0XKEeMjs:2056.375-2138.325.",
            "actors": "Nichol (100000410, 64x64), Sakura (100000610, 64x64), Lasswell (100000210), Charie (100008700), Duke (100008400), Lexa (100012300), Elbis (100012400), Merald (100012500).",
            "audio": "la308_dungeon_way1.acb verified from PCM.",
        },
    }
    return _commit(r, mission, fields)
