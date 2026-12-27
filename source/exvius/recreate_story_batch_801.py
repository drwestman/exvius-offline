"""Season 2 Story Event: Piercing Light (8010305-8010601).

Individually authored native story scenes for Piercing Light:
- 8010305: Summoning Memories (251105 room 11, 27 pages)
- 8010307: The Scapegoat (251105 room 11, 21 pages)
- 8010401: The Old Man's Smile (298101 room 3, 31 pages)
- 8010407: Questions Unanswered (251105 room 11, 17 pages)
- 8010501: The Abducted (222101 room 29 + 298101 room 4, 15 pages)
- 8010507: Recurring Hatred (298101 room 5, 12 pages)
- 8010601: In Search of Raegan (298101 room 6, 14 pages)
"""
import hashlib
import json
import struct

SCENE_FILES = {
    "8010305": ("398100301", "810030101", 3),
    "8010307": ("398100302", "810030102", 2),
    "8010401": ("398100401", "810040101", 7),
    "8010407": ("398100402", "810040102", 7),
    "8010501": ("398100501", "810050101", 6),
    "8010507": ("398100503", "810050103", 4),
    "8010601": ("398100601", "810060101", 3),
}

STILL_NPC = {"npc_image_settings_hex": "0000000001041400030000"}

# Verified from data/mst_decoded/F_NPC_MST.ndjson 7DTnc2Lt
NPC_EVENT_FIELDS = {
    100000800: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Dark (58:116,16,6,0)
    100001800: [116, 116, 23, 52, 116, 116, 186],  # Veritas of the Flame (116:116,16,4,0)
    100001900: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Earth (58:116,16,4,0)
    100002000: [58, 116, 23, 52, 58, 116, 186],   # Veritas of the Light (58:116,16,4,0)
}

LIBRARY_CPK = "data/client/files/common_lang/sd/map/51/Ver37_151010500.cpk"
CATWALK_CPK = "data/client/files/common_lang/sd/map/21/Ver61_121020100.cpk"
WORKSHOP_ART = "data/events/art/8010201-repair-workshop-background.png"
CLEARING_ART = "data/events/art/8010507-barren-clearing-background.png"
SQUARE_ART = "data/events/art/8010601-grandshelt-square-background.png"


def _npc(ident, master, xy, visible=True, **extra):
    out = {
        "event_id": ident,
        "npc_id": master,
        "xy": xy,
        "layer": 3,
        "initial_visible": visible,
        **STILL_NPC,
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


def _lib_xy(x, y):
    """Project Qzr source coordinates into intact 251105 room 11 native pixels."""
    return [round(398.63980794 + x * 1.5902826784), round(197.24555649 + y * 1.61526183255)]


def _shop_xy(x, y):
    """Project Qzr source coordinates into 298101 repair workshop native pixels."""
    return [round(492 + (x - 4) * 640 / 403), round(160 + (y - 32) * 1111 / 688)]


def _commit(mission, fields):
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)


def scene_profile(mission):
    if mission in ("8010305", "8010307", "8010407"):
        return {"canvas_cells": [25, 40], "complete_background": True, "terrain_sources": []}
    if mission in ("8010401", "8010507", "8010601"):
        return {"canvas_cells": [20, 30], "complete_background": True, "terrain_sources": []}
    if mission == "8010501":
        return {"canvas_cells": [50, 38], "complete_background": True, "terrain_sources": []}
    return None


def native_summoning_memories(value):
    """8010305: Summoning Memories (251105 room 11, 27 pages)."""
    import recreate_story_scenes as r

    mission = "8010305"
    source = "QzrLl-d6Wpo:1895.125-2004.125"
    lines = [
        (1900.625, "Citra", "This."),
        (1907.625, "Citra", "This is a book about Hess' illusion magic...about visions."),
        (1911.250, "Citra", "A vision is a crystallized form of a person's feelings. And it doesn't matter if the one being summoned is dead or alive."),
        (1913.500, "Citra", "Does that mean..."),
        (1915.875, "Citra", "...I could call Darklord with this power?"),
        (1919.250, "Citra", "No, what am I thinking? It wouldn't be the real him... What would be the point in creating a fake?"),
        (1921.625, "Citra", "And yet, fake or not..."),
        (1924.625, "Citra", "I have no idea if this will even work. I'll just try it a bit...and see what happens."),
        (1931.125, "Citra", "Hmm...if I'm going to summon him...it should be the old Darklord, from before we came to Lapis."),
        (1933.500, "Citra", "The Darklord who was loyal to his comrades... The one who shared our every goal..."),
        (1940.875, "Citra", "I did it!"),
        (1943.750, "Citra", "D-Darklord!? It's me, Lightlord!"),
        (1948.375, "Citra", "Darklord...?"),
        (1950.125, "Veritas of the Dark", "..."),
        (1952.875, "Citra", "This was never going to work..."),
        (1955.750, "Citra", "No matter how much it resembles him, this vision is nothing but a soulless doll."),
        (1958.625, "Veritas of the Flame", "Is that...Darklord!?"),
        (1967.250, "Veritas of the Flame", "Back, are you!? Are you finally finished with that silly journey of yours?"),
        (1971.750, "Veritas of the Flame", "What's the matter? Speak up, man!"),
        (1975.250, "Citra", "Um, you see, this is..."),
        (1977.500, "Veritas of the Earth", "Heh. So that's how it is, huh? To arms, Flamelord."),
        (1984.125, "Veritas of the Earth", "The strength of our bond requires no words... Our blades shall speak for us... Isn't that so?"),
        (1987.250, "Veritas of the Flame", "Oh, that's what this was about? Well then, shall we?"),
        (1992.625, "Citra", "W-wait! Stop! He's..."),
        (1995.875, "Veritas of the Flame", "Lightlord, don't try and stop us now. Things are just starting to heat up!"),
        (1999.125, "Citra", "It moved...!?"),
        (2002.750, "Veritas of the Earth", "This will be one for the ages. Come, Darklord!"),
    ]
    ids = {
        "Citra": 100005500,
        "Veritas of the Dark": 100000800,
        "Veritas of the Flame": 100001800,
        "Veritas of the Earth": 100001900,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100005500, _lib_xy(90, 215), True),   # Citra browsing left desk
        _npc(200002, 100000800, _lib_xy(208, 285), False), # Summoned Veritas of the Dark
        _npc(200003, 100001800, _lib_xy(255, 560), False), # Veritas of the Flame entering from south
        _npc(200004, 100001900, _lib_xy(170, 560), False), # Veritas of the Earth entering from south
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 805])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.music("la310_dungeon_bog1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *_lib_xy(208, 225), 2)
    script.face(200001, 1)
    script.window(True, force=True)
    script.say(0)
    script.face(200001, 0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.say(7)

    # Citra steps south into open floor and summons Darklord vision
    script.window(False, force=True)
    script.move(200001, *_lib_xy(208, 360), 2)
    script.face(200001, 1)
    script.window(True, force=True)
    script.say(8)
    script.say(9)
    script.window(False, force=True)
    script.add(14, bytes.fromhex("01ffffff0301"), wait=True)
    script.face(200002, 0, wait=False)
    script.visible(200002, True)
    script.add(14, bytes.fromhex("00ffffff0302"), wait=True)
    script.add(70, script.actor(200001) + struct.pack(">4i", 1, 60, 0, 0))
    script.pause(20)
    script.window(True, force=True)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)

    # Flame & Earth enter from the southern archway
    script.face(200001, 0)
    script.say(16)
    script.window(False, force=True)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.visible(200003, True)
    script.visible(200004, True)
    script.camera(725, 920, 2, wait=False)
    script.move(200003, *_lib_xy(255, 425), 3, wait=False)
    script.move(200004, *_lib_xy(170, 425), 3)
    script.window(True, force=True)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)

    # Earth & Flame move to left side to face Darklord; Citra steps aside
    script.window(False, force=True)
    script.move(200004, *_lib_xy(125, 295), 3)
    script.face(200004, 3, wait=False)
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.window(True, force=True)
    script.say(21)
    script.say(22)
    script.window(False, force=True)
    script.move(200003, *_lib_xy(95, 285), 3, wait=False)
    script.move(200001, *_lib_xy(208, 370), 2)
    script.face(200003, 3, wait=False)
    script.face(200001, 2)
    script.window(True, force=True)
    script.say(23)
    script.say(24)
    script.face(200001, 1)
    script.say(25)
    script.say(26)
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
            "dialogue": "All 27 exact English pages visually transcribed from QzrLl-d6Wpo:1895.125-2004.125.",
            "audio": "Verified PCM (0.9976): la310_dungeon_bog1.acb.",
            "map": "Intact original 251105 room 11 (Ver37_151010500.cpk, 25x40, format 1046) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 27-page Summoning Memories (8010305). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "27 verified English pages transcribed verbatim from QzrLl-d6Wpo:1895.125-2004.125.",
            "background": "Intact original 251105 room 11.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_the_scapegoat(value):
    """8010307: The Scapegoat (251105 room 11, 21 pages)."""
    import recreate_story_scenes as r

    mission = "8010307"
    source = "QzrLl-d6Wpo:2122.375-2211.875"
    lines = [
        (2125.375, "Veritas of the Flame", "This battle has shown me all I need to know. I've no doubt that Darklord,"),
        (2131.375, "Veritas of the Flame", "...have certainly kept up with your training even after all these years!"),
        (2134.875, "Veritas of the Flame", "You haven't aged a day since the war. What a splendid fight."),
        (2137.250, "Citra", "It's true... He's just as he was back then..."),
        (2140.500, "Veritas of the Earth", "Darklord, it is certainly good to have you back."),
        (2143.750, "Veritas of the Earth", "You were always the one who brought us all together."),
        (2147.125, "Veritas of the Flame", "Agreed. We should inform Heavenlord and Waterlord of his return. Shall we bring them here?"),
        (2150.125, "Citra", "N-no! Not yet!"),
        (2154.375, "Citra", "D-Darklord is weary from his travels! We should...let him rest for today!"),
        (2156.625, "Veritas of the Flame", "L-Lightlord! What're you...!"),
        (2167.125, "Veritas of the Flame", "What...was that about?"),
        (2173.000, "Veritas of the Earth", "Pay it no mind. I'm sure she is simply elated about Darklord's return."),
        (2176.125, "Veritas of the Flame", "Perhaps you're right... I shall let it go for today."),
        (2180.250, "Citra", "Phew... They finally left."),
        (2183.750, "Citra", "I got through that somehow... But how do I explain this?"),
        (2187.250, "Citra", "I summoned a vision of Darklord because I missed him? I'd never be able to show my face again..."),
        (2191.125, "Citra", "This is not good. Everyone already thinks that Darklord has returned."),
        (2194.625, "Citra", "It's been years since I saw the real him. And I don't know if he'll ever come back..."),
        (2197.250, "Citra", "No...he will come back to us...I know he will."),
        (2202.250, "Citra", "Until then...this vision can serve in his place."),
        (2206.000, "Citra", "I'll just keep this one around...only until the real Darklord returns..."),
    ]
    ids = {
        "Veritas of the Flame": 100001800,
        "Veritas of the Earth": 100001900,
        "Citra": 100005500,
        "Veritas of the Dark": 100000800,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100000800, _lib_xy(175, 240), True),  # Veritas of the Dark (vision)
        _npc(200002, 100005500, _lib_xy(222, 260), True),  # Citra beside Darklord
        _npc(200003, 100001800, _lib_xy(165, 345), True),  # Veritas of the Flame
        _npc(200004, 100001900, _lib_xy(222, 355), True),  # Veritas of the Earth
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 825])
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 1, wait=False)
    script.music("la301_dungeon_temple1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.face(200002, 2)
    script.say(3)
    script.face(200002, 0)
    script.say(4)
    script.say(5)
    script.say(6)

    # Citra rushes forward to push Flame & Earth out into the lower hall
    script.move(200002, *_lib_xy(200, 315), 3)
    script.face(200002, 0)
    script.say(7)
    script.move(200002, *_lib_xy(200, 355), 3, wait=False)
    script.move(200003, *_lib_xy(165, 395), 3, wait=False)
    script.move(200004, *_lib_xy(222, 405), 3)
    script.say(8)
    script.say(9)
    script.window(False, force=True)
    script.move(200002, *_lib_xy(200, 425), 3, wait=False)
    script.move(200003, *_lib_xy(165, 470), 3, wait=False)
    script.move(200004, *_lib_xy(222, 470), 3)

    # Cut to archway corridor below (same 251105 room 11, further south)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200002, False)
    script.move(200003, *_lib_xy(175, 595), 10, wait=False)
    script.move(200004, *_lib_xy(235, 605), 10)
    script.face(200003, 0, wait=False)
    script.face(200004, 0, wait=False)
    script.camera(725, 1180)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(10)
    script.face(200004, 2)
    script.say(11)
    script.face(200003, 3)
    script.say(12)
    script.window(False, force=True)

    # Cut back to Citra alone with Darklord vision
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200003, False)
    script.visible(200004, False)
    script.move(200002, *_lib_xy(212, 345), 10)
    script.face(200002, 0, wait=False)
    script.visible(200002, True)
    script.camera(725, 825)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(13)
    script.move(200002, *_lib_xy(175, 345), 2)
    script.face(200002, 1)
    script.say(14)
    script.say(15)
    script.face(200002, 0)
    script.say(16)
    script.say(17)
    script.say(18)
    script.face(200002, 1)
    script.say(19)
    script.say(20)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "251105",
        "room_id": 11,
        "start_position": [11, 12, 14],
        "dimensions": [25, 40],
        "camera_origin": [399, 197],
        "camera_target": [725, 825],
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
            "dialogue": "All 21 exact English pages visually transcribed from QzrLl-d6Wpo:2122.375-2211.875.",
            "audio": "Verified PCM (0.9935): la301_dungeon_temple1.acb.",
            "map": "Intact original 251105 room 11 (Ver37_151010500.cpk, 25x40, format 1046) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 21-page The Scapegoat (8010307). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "21 verified English pages transcribed verbatim from QzrLl-d6Wpo:2122.375-2211.875.",
            "background": "Intact original 251105 room 11.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_old_mans_smile(value):
    """8010401: The Old Man's Smile (298101 room 3, 31 pages)."""
    import recreate_story_scenes as r

    mission = "8010401"
    source = "QzrLl-d6Wpo:2326.625-2442.5"
    lines = [
        (2331.750, "Macmedi", "What? Back again? You're a real worrywart, aren't you?"),
        (2334.500, "Citra", "Sh-shut it! It's because this gun is irreplaceable!"),
        (2336.500, "Citra", "Just run a check on it already!"),
        (2338.375, "Macmedi", "That so? Let me see."),
        (2348.625, "Lotti", "Sis? What's wrong? You look a little glum."),
        (2353.000, "Citra", "...Nothing's wrong. This is my resting facial expression."),
        (2356.625, "Lotti", "Don't try to fool me! I know everything about you! I know there's something wrong!"),
        (2361.500, "Citra", "Well...maybe a little. I'm trying to find a way to...get someone important back to me."),
        (2365.000, "Citra", "I've been thinking for a while, but it feels like nothing's ever going to work."),
        (2366.250, "Lotti", "Did you have a fight?"),
        (2370.375, "Citra", "Not sure if I'd call it that, since he never fights back, no matter what I do."),
        (2372.875, "Lotti", "That's terrible! I'm always here if you need someone to listen!"),
        (2377.125, "Citra", "Always is a strong word. You won't want to hear it all the time."),
        (2379.625, "Lotti", "Not true! I'll always listen to you if that's what you want!"),
        (2381.875, "Lotti", "I mean...it's not like I have a mom or dad."),
        (2386.375, "Lotti", "So I know how it feels when you can't have someone with you when you want them to."),
        (2388.625, "Citra", "Lotti..."),
        (2392.125, "Lotti", "But it's okay! I have Grandpa and you with me!"),
        (2396.500, "Citra", "Yeah. You're always by my side too. It's really encouraging, you know."),
        (2397.875, "Macmedi", "Heh..."),
        (2400.250, "Lotti", "Huh? Gramps just laughed! That's weird!"),
        (2405.500, "Macmedi", "It's nothing. You two looked so much like actual sisters just now I couldn't help myself."),
        (2408.500, "Lotti", "Really!? We're exactly like sisters!"),
        (2412.625, "Lotti", "Say, can I brag to everyone about my cool big sister?"),
        (2415.125, "Citra", "D-do what you want."),
        (2419.750, "Lotti", "Okay, sis, don't go around cheating on me now that we're officially siblings."),
        (2422.000, "Lotti", "Don't go having another younger sister behind my back!"),
        (2426.500, "Citra", "Ch-cheating!? Hang on... I already have an actual younger sister, though..."),
        (2428.875, "Lotti", "What!? So you were never serious about me to begin with!"),
        (2433.375, "Citra", "Where are you learning how to talk like that!?"),
        (2437.125, "Macmedi", "Probably from the lovers' quarrel some customers were having here the other day."),
    ]
    ids = {
        "Macmedi": 100015500,
        "Citra": 100005500,
        "Lotti": 100015600,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    shop_sha = hashlib.sha256((r.ROOT / WORKSHOP_ART).read_bytes()).hexdigest()
    textures = [
        {
            "path": WORKSHOP_ART,
            "name": "scene_8010401_workshop.png",
            "sha256": shop_sha,
            "provenance": {"source": "codex_cli_imagegen_8010201_workshop", "approval_date": "2026-12-16", "recording": source},
        }
    ]
    objects = [
        {
            "name": "repair workshop",
            "texture": shop_sha,
            "provenance": {"path": WORKSHOP_ART, "sha256": shop_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1111], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [0, 740, 640, 110], "translation": [492, 900], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]
    actors = [
        _npc(200001, 100005500, _shop_xy(224, 309), True),  # Citra below counter
        _npc(200002, 100015500, _shop_xy(224, 219), True),  # Macmedi behind counter
        _npc(200003, 100015600, _shop_xy(264, 250), True),  # Lotti beside counter
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 716])
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0, wait=False)
    script.music("la318_dungeon_barren1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)

    # Macmedi walks east to workbench; Lotti comes around counter to Citra
    script.window(False, force=True)
    script.move(200002, *_shop_xy(285, 201), 3)
    script.face(200002, 3, wait=False)
    script.move(200003, *_shop_xy(272, 250), 3)
    script.face(200003, 0)
    script.window(True, force=True)
    script.say(4)
    script.face(200001, 0)
    script.say(5)
    script.move(200003, *_shop_xy(282, 309), 3)
    script.face(200003, 2)
    script.music("la312_dungeon_beach1.acb")
    script.say(6)
    script.face(200001, 3)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200001, 0)
    script.say(10)
    script.say(11)
    script.face(200001, 3)
    script.say(12)
    script.say(13)
    script.face(200003, 0)
    script.say(14)
    script.say(15)
    script.say(16)
    script.face(200003, 2)
    script.say(17)
    script.say(18)
    script.say(19)
    script.face(200001, 1, wait=False)
    script.face(200003, 1)
    script.say(20)
    script.face(200002, 0)
    script.say(21)
    script.say(22)
    script.face(200003, 2, wait=False)
    script.face(200001, 3)
    script.say(23)
    script.say(24)
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)
    script.face(200003, 0)
    script.say(29)
    script.face(200001, 1)
    script.say(30)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298101",
        "room_id": 3,
        "start_position": [3, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 716],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 31 exact English pages visually transcribed from QzrLl-d6Wpo:2326.625-2442.5.",
            "audio": "Verified PCM: la318_dungeon_barren1.acb (0.9751) -> la312_dungeon_beach1.acb (0.9919).",
            "map": "Shared 298101 room 3 reusing verified 8010201 repair workshop backdrop.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 31-page The Old Man's Smile (8010401). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "31 verified English pages transcribed verbatim from QzrLl-d6Wpo:2326.625-2442.5.",
            "background": "298101 room 3 reusing 8010201 repair workshop backdrop.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_questions_unanswered(value):
    """8010407: Questions Unanswered (251105 room 11, 17 pages)."""
    import recreate_story_scenes as r

    mission = "8010407"
    source = "QzrLl-d6Wpo:2884.25-2954.125"
    lines = [
        (2893.875, "Citra", "Darklord! I'm back. Still nothing, huh."),
        (2898.875, "Citra", "I went to Macmedi's shop again.He does good work, as always. His skills are unmatched."),
        (2902.875, "Citra", "And that Lottie was doing well too. That girl...really wishes she was my little sister."),
        (2905.625, "Citra", "Every time I mention Sakura, she gets so jealous. Hehe, isn't she such a silly little girl?"),
        (2911.250, "Citra", "...Nothing today either."),
        (2914.375, "Citra", "I'd forgotten...you're nothing but a doll. You're not the real Darklord."),
        (2916.125, "Citra", "The real Darklord... Raegen most likely..."),
        (2918.875, "Citra", "What do you think, Darklord? What should I do?"),
        (2923.875, "Citra", "We all desired revenge. That desire was the only thing that gave us solace these 700 long years..."),
        (2926.250, "Citra", "At least...that's what I thought..."),
        (2929.625, "Citra", "But now Raegen has completey forgotten about revenge and is living a peaceful life."),
        (2931.250, "Citra", "Yet I..."),
        (2934.125, "Citra", "I...love him, even now."),
        (2938.750, "Citra", "I told the others our plan was to exact revenge... But in my heart of hearts..."),
        (2943.750, "Citra", "I want to shatter that happy, peaceful illusion of his... Is this jealousy?"),
        (2946.375, "Citra", "Either way, I should bring Raegen back, shouldn't I?"),
        (2950.500, "Citra", "Please...say something... anything..."),
    ]
    ids = {
        "Citra": 100005500,
        "Veritas of the Dark": 100000800,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    actors = [
        _npc(200001, 100005500, _lib_xy(205, 510), True),  # Citra walking up from south
        _npc(200002, 100000800, _lib_xy(115, 250), True),  # Silent Darklord vision by left desk
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([725, 805])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.music("la303_dungeon_cave1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *_lib_xy(205, 315), 2)
    script.window(True, force=True)
    script.say(0)
    script.move(200001, *_lib_xy(205, 285), 2)
    script.face(200001, 2)
    script.say(1)
    script.say(2)
    script.say(3)
    script.add(70, script.actor(200001) + struct.pack(">4i", 5, 70, 0, 0))
    script.pause(20)
    script.say(4)
    script.face(200001, 0)
    script.say(5)
    script.say(6)
    script.say(7)
    script.say(8)
    script.face(200001, 2)
    script.say(9)
    script.say(10)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.move(200001, *_lib_xy(155, 285), 2)
    script.face(200001, 2)
    script.say(16)
    script.pause(25)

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
            "dialogue": "All 17 exact English pages visually transcribed from QzrLl-d6Wpo:2884.25-2954.125.",
            "audio": "Verified PCM (0.9931): la303_dungeon_cave1.acb.",
            "map": "Intact original 251105 room 11 (Ver37_151010500.cpk, 25x40, format 1046) reused without modification.",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 17-page Questions Unanswered (8010407). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "17 verified English pages transcribed verbatim from QzrLl-d6Wpo:2884.25-2954.125.",
            "background": "Intact original 251105 room 11.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_the_abducted(value):
    """8010501: The Abducted (2-part: 222101 room 29 + 298101 room 4, 15 pages)."""
    import recreate_story_scenes as r
    from recreate_story_batch_b import original_canyon_room

    mission = "8010501"
    source = "QzrLl-d6Wpo:3118.125-3206.25"
    lines = [
        # Part 1: Catwalk (398100501 v6, 222101 room 29)
        (3131.500, "Citra", "...Well, it's not like my gun is acting up or anything today..."),
        (3137.375, "Citra", "Th-there's nothing strange about me being here! I'm a regular, after all."),
        (3140.125, "Citra", "Besides, she won't let it show, but..."),
        (3145.125, "Citra", "Lottie's always happy when I'm around. I've been a little too cold towards her."),
        (3148.125, "Citra", "Maybe it wouldn't hurt to play with her... once in a while, that is!"),
        # Part 2: Repair Workshop (398100502 v4, 298101 room 4)
        (3165.875, "Citra", "Macmedi? You there?"),
        (3171.875, "Citra", "Hello? Lotti? Are they both out on an errand?"),
        (3174.700, "???", "You wanna know where they are?"),
        (3182.500, "Shifty Man", "Then do as I say without fighting back this time, you...you freak!"),
        (3185.125, "Citra", "...You kidnapped them?"),
        (3193.500, "Shifty Man", "Do I gotta make it obvious? Yeah, I sure did! So shut up and just do as I tell you..."),
        (3195.250, "Citra", "Where..."),
        (3197.250, "Shifty Man", "What...the...!?"),
        (3201.750, "Citra", "Do I have to make it obvious? Where have you taken the two of them!?"),
        (3203.875, "Shifty Man", "Eeek!"),
    ]
    ids = {
        "Citra": 100005500,
        "Shifty Man": 200102710,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "native_teller": True,
            "text": text,
            **({"actor_npc_id": str(ids[name])} if name in ids else {"actor_npc_id": "200102710"}),
        }
        for t, name, text in lines
    ]

    # Part 1: Catwalk (exact same room 29 in 222101 as 8010107)
    original_catwalk = original_canyon_room(7, CATWALK_CPK, "222101")
    catwalk_terrain = original_catwalk["terrain"] + [
        {"xy": [x, y], "layers": [None] * 5} for y in range(36, 38) for x in range(50)
    ]
    part1_actors = [
        _npc(200001, 100005500, [1227, 1392], True),
    ]
    part1 = r.SceneScript(cinema_continuous=True)
    part1.initialize([1247, 1500])
    part1.face(200001, 3, wait=False)
    part1.music("la206_town_bord1.acb")
    part1.add(14, bytes.fromhex("000000000303"), wait=True)
    part1.pause(20)
    part1.window(True, force=True)
    part1.say(0)
    part1.add(70, part1.actor(200001) + struct.pack(">4i", 4, 60, 0, 0))
    part1.face(200001, 0)
    part1.say(1)
    part1.say(2)
    part1.say(3)
    part1.face(200001, 3)
    part1.say(4)
    part1.window(False, force=True)
    part1.add(87)
    part1.add(14, bytes.fromhex("010000000303"), wait=True)
    part1.add(119, struct.pack(">4i", 1, 4, 14, 10))

    # Part 2: Repair Workshop (298101 room 4)
    shop_sha = hashlib.sha256((r.ROOT / WORKSHOP_ART).read_bytes()).hexdigest()
    shop_tex = {
        "path": WORKSHOP_ART,
        "name": "scene_8010501_workshop.png",
        "sha256": shop_sha,
        "provenance": {"source": "codex_cli_imagegen_8010201_workshop", "approval_date": "2026-12-16", "recording": source},
    }
    shop_objects = [
        {
            "name": "repair workshop",
            "texture": shop_sha,
            "provenance": {"path": WORKSHOP_ART, "sha256": shop_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1111], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [0, 740, 640, 110], "translation": [492, 900], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]
    part2_actors = [
        _npc(200001, 100005500, _shop_xy(204, 415), True),   # Citra entering workshop
        _npc(200002, 200102710, _shop_xy(204, 515), False),  # Shifty Man blocking doorway
    ]
    part2 = r.SceneScript(cinema_continuous=True)
    part2.initialize([812, 860])
    part2.face(200001, 1, wait=False)
    part2.add(14, bytes.fromhex("000000000303"), wait=True)
    part2.window(True, force=True)
    part2.say(5)
    part2.camera(812, 716, 2)
    part2.say(6)
    part2.say(7)

    # Camera pans south to reveal Shifty Man blocking the exit behind Citra
    part2.window(False, force=True)
    part2.face(200002, 1, wait=False)
    part2.visible(200002, True)
    part2.camera(812, 880, 3)
    part2.music("la304_dungeon_tower1.acb")
    part2.move(200002, *_shop_xy(204, 465), 3)
    part2.face(200001, 0)
    part2.window(True, force=True)
    part2.say(8)
    part2.say(9)
    part2.move(200002, *_shop_xy(204, 415), 2, wait=False)
    part2.move(200001, *_shop_xy(204, 470), 2)
    part2.face(200002, 0, wait=False)
    part2.face(200001, 0)
    part2.say(10)
    part2.say(11)
    part2.say(12)
    part2.face(200001, 1)
    part2.say(13)
    part2.say(14)
    part2.pause(20)

    part2_native = {
        "format_version": 1033,
        "script_binding": ["398100502", "810050102", 4],
        "map_resource_id": "298101",
        "room_id": 4,
        "start_position": [4, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 860],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": shop_objects,
        "actors": part2_actors,
        **part2.finish(),
        "provenance": {
            "source": "QzrLl-d6Wpo:3163.0-3206.25",
            "audio": "Verified PCM (0.9946): la304_dungeon_tower1.acb.",
            "map": "Shared 298101 room 4 reusing verified 8010201 repair workshop backdrop.",
        },
    }

    native = {
        "format_version": 1033,
        "map_resource_id": "222101",
        "room_id": 29,
        "start_position": [29, 21, 24],
        "dimensions": [50, 38],
        "camera_origin": [921, 893],
        "camera_target": [1247, 1500],
        "terrain": catwalk_terrain,
        "objects": original_catwalk["objects"],
        "existing_map_extension": {
            "resource_id": "222101",
            "cpk": CATWALK_CPK,
            "format_version": 1046,
            "version": 61,
            "sha256": hashlib.sha256((r.ROOT / CATWALK_CPK).read_bytes()).hexdigest(),
        },
        "actors": part1_actors,
        "commands": part1.commands,
        "label_command_indices": [],
        "handoff_command_index": len(part1.commands) - 1,
        "additional_event_parts": [part2_native],
        "provenance": {
            "source": source,
            "dialogue": "All 15 exact English pages visually transcribed from QzrLl-d6Wpo:3118.125-3206.25.",
            "audio": "Verified PCM: la206_town_bord1.acb (0.9973) in part 1 -> la304_dungeon_tower1.acb (0.9946) in part 2.",
            "map": "Part 1 reuses 222101 room 29 (catwalk); Part 2 uses 298101 room 4 (repair workshop).",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": original_catwalk["authored_textures"] + [shop_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 2-part 15-page The Abducted (8010501). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "15 verified English pages transcribed verbatim from QzrLl-d6Wpo:3118.125-3206.25.",
            "background": "222101 room 29 (catwalk) + 298101 room 4 (repair workshop).",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_recurring_hatred(value):
    """8010507: Recurring Hatred (298101 room 5, 12 pages)."""
    import recreate_story_scenes as r

    mission = "8010507"
    source = "QzrLl-d6Wpo:3654.0-3716.375"
    lines = [
        (3665.850, "Citra", "Macmedi..."),
        (3673.625, "Citra", "...Lotti."),
        (3675.750, "Citra", "No..."),
        (3677.375, "Citra", "AAAAAAHHHH!!"),
        (3694.625, "Veritas of the Light", "There's nothing for me in Lapis."),
        (3696.875, "Veritas of the Light", "Nowhere to belong, no friends... nothing."),
        (3699.000, "Veritas of the Light", "Just an endless cycle of fear, scorn, and loss..."),
        (3702.500, "Veritas of the Light", "Why are we here in this godforsaken world!?"),
        (3704.875, "Veritas of the Light", "We must return!  We must return to Aldore!"),
        (3707.750, "Veritas of the Light", "We return and exact our vengeance against them... against Aldore, who cast us away to this world!"),
        (3710.000, "Veritas of the Light", "Otherwise, these past 700 years will have been for nothing."),
        (3714.000, "Veritas of the Light", "I'm done playing with dolls. I have to make Raegen see the truth of our plight."),
    ]
    ids = {
        "Citra": 100005500,
        "Veritas of the Light": 100002000,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    clear_sha = hashlib.sha256((r.ROOT / CLEARING_ART).read_bytes()).hexdigest()
    textures = [
        {
            "path": CLEARING_ART,
            "name": "scene_8010507_barren_clearing.png",
            "sha256": clear_sha,
            "provenance": {"source": "codex_cli_imagegen", "report": "build/release/beta/r56/scene-8010507-generated-art.json", "approval_date": "2026-12-21", "recording": source},
        }
    ]
    # Clean Codex CLI 640x1136 barren clearing + layer 4 dead-tree foreground canopy occlusion
    objects = [
        {
            "name": "barren clearing",
            "texture": clear_sha,
            "provenance": {"path": CLEARING_ART, "sha256": clear_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1136], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [0, 275, 165, 210], "translation": [492, 435], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]

    def cxy(nx, ny):
        return [492 + nx, 160 + ny]

    actors = [
        _npc(200001, 100005500, cxy(260, 820), True),   # Citra walking up from south
        _npc(200002, 100002000, cxy(295, 515), False),  # Veritas of the Light (post-transformation)
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 820])
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.music("la311_dungeon_ashes1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *cxy(220, 560), 2, wait=False)
    script.camera(812, 680, 2)
    script.window(True, force=True)
    script.say(0)

    # Citra notices Lotti on the right and steps over
    script.move(200001, *cxy(295, 515), 2)
    script.face(200001, 3)
    script.say(1)
    script.say(2)
    script.say(3)

    # Blinding white transformation flash: Citra -> Veritas of the Light
    script.window(False, force=True)
    script.add(14, bytes.fromhex("01ffffff0302"), wait=True)
    script.visible(200001, False)
    script.face(200002, 1, wait=False)
    script.visible(200002, True)
    script.camera(812, 540)
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.window(True, force=True)
    script.say(4)
    script.face(200002, 3)
    script.say(5)
    script.say(6)
    script.say(7)
    script.face(200002, 0)
    script.say(8)
    script.say(9)
    script.say(10)
    script.say(11)
    script.pause(25)

    native = {
        "format_version": 1033,
        "map_resource_id": "298101",
        "room_id": 5,
        "start_position": [5, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 820],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 12 exact English pages visually transcribed from QzrLl-d6Wpo:3654.0-3716.375.",
            "audio": "Verified PCM (0.9635): la311_dungeon_ashes1.acb.",
            "map": "Shared 298101 room 5 with stitched actor-free barren clearing backdrop (640x1004).",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 12-page Recurring Hatred (8010507). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "12 verified English pages transcribed verbatim from QzrLl-d6Wpo:3654.0-3716.375.",
            "background": "298101 room 5 with 8010507-barren-clearing-background.png.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_in_search_of_raegan(value):
    """8010601: In Search of Raegan (298101 room 6, 14 pages)."""
    import recreate_story_scenes as r

    mission = "8010601"
    source = "QzrLl-d6Wpo:3818.0-3879.0"
    lines = [
        (3827.875, "Veritas of the Light", "He's not home... Where could he be?"),
        (3833.250, "Veritas of the Light", "Hey, where's Raegen?"),
        (3836.375, "Passing Villager", "Sir Raegen of the Knights?"),
        (3840.625, "Passing Villager", "Never seen armor like that before. You a friend of his?"),
        (3844.000, "Passing Villager", "Or is this the Knights' new..."),
        (3848.125, "Passing Villager", "Hey, wait! Man, that one was in a hurry."),
        (3853.125, "Sophia", "What's wrong? Did something happen?"),
        (3855.250, "Passing Villager", "Oh, Sophia!"),
        (3857.750, "Passing Villager", "Nah, it's just... some fellow in strange armor was asking about Raegen."),
        (3861.000, "Passing Villager", "Rushed straight off after that. Busy with a mission or something, maybe?"),
        (3862.375, "Sophia", "Armor..."),
        (3867.250, "Passing Villager", "Oh, it's raining."),
        (3869.750, "Passing Villager", "Looks like it's gonna be a huge storm. You should head home quickly too, Sophia."),
        (3873.125, "Passing Villager", "I'm sure Sir Raegen will be back soon too, what with this downpour and all."),
    ]
    ids = {
        "Veritas of the Light": 100002000,
        "Passing Villager": 200101000,
        "Sophia": 100004400,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    sq_sha = hashlib.sha256((r.ROOT / SQUARE_ART).read_bytes()).hexdigest()
    textures = [
        {
            "path": SQUARE_ART,
            "name": "scene_8010601_grandshelt_square.png",
            "sha256": sq_sha,
            "provenance": {"source": "codex_cli_imagegen", "report": "build/release/beta/r56/scene-8010601-generated-art.json", "approval_date": "2026-12-21", "recording": source},
        }
    ]
    # Clean Codex CLI 640x1136 square (rain rendered live by native op 111) + layer 4 lamp/roof foreground occlusion
    objects = [
        {
            "name": "grandshelt town square",
            "texture": sq_sha,
            "provenance": {"path": SQUARE_ART, "sha256": sq_sha},
            "parts": [
                {"rectangle": [0, 0, 640, 1136], "translation": [492, 160], "scale_percent": 100, "layer": 0, "flip": 0},
                {"rectangle": [0, 815, 165, 321], "translation": [492, 975], "scale_percent": 100, "layer": 4, "flip": 0},
                {"rectangle": [475, 815, 165, 321], "translation": [967, 975], "scale_percent": 100, "layer": 4, "flip": 0},
            ],
        }
    ]

    def sxy(nx, ny):
        return [492 + nx, 160 + ny]

    actors = [
        _npc(200001, 100002000, sxy(490, 490), True),   # Veritas of the Light entering from east
        _npc(200002, 200101000, sxy(150, 490), False),  # Passing Villager approaching from west
        _npc(200003, 100004400, sxy(500, 520), False),  # Sophia approaching from east
    ]

    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, 660])
    script.window(False, force=True)
    script.face(200001, 2, wait=False)
    script.music("la307_dungeon_castle1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200001, *sxy(360, 490), 3)
    script.window(True, force=True)
    script.say(0)

    # Passing Villager walks in from the west
    script.window(False, force=True)
    script.face(200002, 3, wait=False)
    script.visible(200002, True)
    script.move(200002, *sxy(265, 515), 2)
    script.window(True, force=True)
    script.say(1)
    script.say(2)
    script.say(3)

    # Veritas of the Light abruptly turns South and rushes off
    script.face(200001, 0)
    script.move(200001, *sxy(360, 760), 4, wait=False)
    script.say(4)
    script.visible(200001, False)
    script.face(200002, 0)
    script.say(5)

    # Sophia walks in from the east
    script.window(False, force=True)
    script.face(200003, 2, wait=False)
    script.visible(200003, True)
    script.move(200003, *sxy(350, 520), 2)
    script.face(200002, 3)
    script.window(True, force=True)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200003, 0)
    script.say(10)
    script.face(200002, 1)
    script.add(111, struct.pack(">i", 1102))  # Native live rain begins ("Oh, it's raining.")
    script.say(11)
    script.face(200002, 3)
    script.say(12)
    script.say(13)

    # Passing Villager leaves south; Sophia remains standing alone in the square
    script.window(False, force=True)
    script.move(200002, *sxy(265, 780), 3)
    script.visible(200002, False)
    script.pause(25)

    native = {
        "format_version": 1033,
        "map_resource_id": "298101",
        "room_id": 6,
        "start_position": [6, 14, 10],
        "dimensions": [20, 30],
        "camera_origin": [492, 160],
        "camera_target": [812, 660],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(30) for x in range(20)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 14 exact English pages visually transcribed from QzrLl-d6Wpo:3818.0-3879.0.",
            "audio": "Verified PCM (0.9859): la307_dungeon_castle1.acb.",
            "map": "Shared 298101 room 6 with stitched actor-free Grandshelt town square backdrop (640x998).",
        },
    }
    fields = {
        "actors": [_actor_record(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 14-page In Search of Raegan (8010601). Ready for compilation and verification.",
        "authoring_progress": {
            "dialogue": "14 verified English pages transcribed verbatim from QzrLl-d6Wpo:3818.0-3879.0.",
            "background": "298101 room 6 with 8010601-grandshelt-square-background.png.",
            "runtime": "Ready to compile and bind.",
        },
    }
    _commit(mission, fields)
    return True


def native_scene(value, mission):
    handlers = {
        "8010305": native_summoning_memories,
        "8010307": native_the_scapegoat,
        "8010401": native_old_mans_smile,
        "8010407": native_questions_unanswered,
        "8010501": native_the_abducted,
        "8010507": native_recurring_hatred,
        "8010601": native_in_search_of_raegan,
    }
    fn = handlers.get(mission)
    return fn(value) if fn is not None else False
