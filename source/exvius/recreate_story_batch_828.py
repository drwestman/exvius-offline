"""Individually authored native story scenes for Season 2 Story Event 828 (Taking to the Skies).

Covers the 7 remaining scenes (`8280601`, `8280607`, `8280701`, `8280707`, `8280801`, `8280804`, `8280807`)
on shared map `298281` using `room_id` 11..17.
Script master IDs and versions match surviving Exvius masters (`bundle_summary.json` `resource_versions`).
"""
import copy
import hashlib
import json
import struct

SCENE_FILES = {
    "8280601": ("398280601", "828060101", 4),
    "8280607": ("398280602", "828060102", 4),
    "8280701": ("398280701", "828070101", 4),
    "8280707": ("398280702", "828070102", 4),
    "8280801": ("398280801", "828080101", 4),
    "8280804": ("398280802", "828080102", 4),
    "8280807": ("398280803", "828080103", 4),
}

STILL_NPC = {"npc_image_settings_hex": "0000000001041400030000"}
VERITAS_HEAVENS_FIELDS = {"event_fields": [58, 116, 23, 52, 58, 116, 186]}


def scene_profile(mission):
    if mission in SCENE_FILES:
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "8280601":
        return native_unforgettable_dream(value)
    if mission == "8280607":
        return native_burning_heart(value)
    if mission == "8280701":
        return native_assault(value)
    if mission == "8280707":
        return native_persuasion(value)
    if mission == "8280801":
        return native_airship_of_dreams(value)
    if mission == "8280804":
        return native_our_dreams(value)
    if mission == "8280807":
        return native_inherited_dreams(value)
    return False


def _npc(ident, master, xy, visible=False, **extra):
    return {
        "event_id": ident,
        "npc_id": master,
        "xy": xy,
        "layer": 3,
        "initial_visible": visible,
        **STILL_NPC,
        **extra,
    }


def _actor_meta(name, master, source):
    ident = str(master)
    return {
        "name": name,
        "npc_id": ident,
        "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source],
    }


def _tex(r, path, name, source, approval_date="2026-12-21", provenance_report=None):
    sha = hashlib.sha256((r.ROOT / path).read_bytes()).hexdigest()
    prov = {
        "source": "codex_cli_image_gen" if provenance_report else "approved_offline_adaptation",
        "approval_date": approval_date,
        "recording": source,
    }
    if provenance_report:
        prov["provenance_report"] = provenance_report
    return {
        "path": path,
        "sha256": sha,
        "name": name,
        "provenance": prov,
    }


def _obj(label, tex, rect, translation, layer=0):
    return {
        "name": label,
        "texture": tex["sha256"],
        "provenance": {"path": tex["path"], "sha256": tex["sha256"]},
        "parts": [
            {
                "rectangle": rect,
                "translation": translation,
                "scale_percent": 100,
                "layer": layer,
                "flip": 0,
            }
        ],
    }


def _commit(r, mission, fields):
    from plan_story_scenes import source_lock

    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def _xy(ox, oy, x, y, sx=1.561, sy=1.5778):
    return [round(ox + x * sx), round(oy + y * sy)]


def native_unforgettable_dream(value):
    """Falma's plea, dwarven commentary, Melete's encouragement, and Cid starting Falma's training (8280601)."""
    import recreate_story_scenes as r

    mission = "8280601"
    source = "js6WPdixCmk:3496.875-3665.625"
    lines = [
        (3501.750, "Falma", "Please, I'm begging you! Let me be the airship's pilot!"),
        (3507.875, "Dwarf A", "She hasn't left yet, huh? Still tryin' to plead her case, lali?"),
        (3513.375, "Dwarf B", "It's not like anyone's clamorin' to be the pilot, so why don't we just let her do it, lali?"),
        (3526.625, "Dwarf C", "It's just the general bein' stubborn again..."),
        (3530.125, "Falma", "Pleeeeease..."),
        (3537.250, "Cid", "Falma, right?"),
        (3540.500, "Falma", "Aren't you...the person who's always with the dwarves?"),
        (3543.375, "Cid", "I'm Cid, and I'm building the airship with them."),
        (3546.500, "Falma", "Oh wow! So you're part of the airship project!"),
        (3550.750, "Falma", "I guess it would've been easier to convince them to let me join if I had more technical expertise, huh?"),
        (3553.875, "Cid", "Why are you so obsessed with the airship?"),
        (3557.250, "Cid", "You've never even seen one before."),
        (3559.500, "Falma", "...Ever since I was little, it was my dream to fly in the sky one day."),
        (3565.750, "Falma", "But I didn't know how, so I tried experimenting with all sorts of methods myself."),
        (3570.875, "Falma", "I made wings like a bird... I chanted a spell that I saw in a picture book to make me fly, maybe a thousand times..."),
        (3575.000, "Cid", "Sounds like something a child would do all right. Quite endearing, in fact."),
        (3581.625, "Falma", "Umm... Actually I did all of that recently, though..."),
        (3583.625, "Cid", "Recently!?"),
        (3588.875, "Falma", "Also, everything I tried ended in failure, and I think I've broken every bone in my body at least once now..."),
        (3594.125, "Falma", "Before I knew it, everyone had labeled me a danger to the whole town..."),
        (3597.750, "Cid", "I...see. Well, I guess they're not exactly wrong, in a sense..."),
        (3603.125, "Falma", "Yeah, the ridiculing's never stopped since... They just don't understand why I'd hold on to a dream that, in their opinion, will never happen..."),
        (3606.750, "Falma", "Th-that's why! That's why I'm so happy now! Because the dwarves are genuinely trying to fly!"),
        (3609.375, "Falma", "My dream is no longer just a dream anymore!"),
        (3612.500, "Falma", "That's why I can't give up now! Not when I'm so close to my goal!"),
        (3615.625, "Melete", "I think that's fine."),
        (3617.625, "Falma", "Whoa! Wh-wh-who are you!?"),
        (3621.875, "Melete", "Melete, the ally of every dreamer in the world. That is all you need to know."),
        (3623.875, "Falma", "...Th-thank you."),
        (3628.125, "Falma", "*Sniff...* I-I'm so sorry, I can't stop crying..."),
        (3630.125, "Melete", "Don't cry."),
        (3633.625, "Falma", "*Sniff!* B-but, it's the first time anyone's ever said something so nice to me..."),
        (3638.750, "Cid", "(She may be a little unconventional, but her heart has always been with the sky...)"),
        (3642.375, "Cid", "(Just like how my heart has always been with Paladia all these centuries...)"),
        (3646.250, "Cid", "I understand. I'll help you."),
        (3648.125, "Falma", "What? R-really?"),
        (3651.125, "Cid", "But...to convince that obstinate dwarf, and to become a pilot..."),
        (3655.625, "Cid", "...there are a lot of things you'll have to do first, and it's not going to be a walk in the park. Still up for it?"),
        (3659.000, "Falma", "I-I'll make the most of this chance! I'll do anything if it means I get to fly!"),
        (3661.625, "Cid", "Hmm... Then your training starts now."),
        (3664.250, "Falma", "Th-Thank you... Thank you so much!"),
    ]
    ids = {
        "Falma": 100017800,
        "Cid": 100009800,
        "Melete": 100017600,
        "Nagflar": 100017700,
        "Dwarf A": 200103400,
        "Dwarf B": 200103400,
        "Dwarf C": 200103400,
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

    forge_tex = _tex(r, "data/events/art/8280507-forge-hall.png", "scene_8280507_forge.png", source, "2026-12-15")
    hall_tex = _tex(r, "data/events/art/8280301-hall-background.png", "scene_8280301_hall.png", source, "2026-12-15")
    objects = [
        _obj("forge entrance", forge_tex, [0, 0, 640, 1385], [58, 58]),
        _obj("upper forge hall", hall_tex, [0, 0, 806, 1444], [986, 58]),
    ]

    # Venue 1 (forge entrance at ox=58, oy=58; camera center [378, 866])
    # Venue 2 (upper forge hall at ox=986, oy=58; camera center [1389, 800])
    actors = [
        # Venue 1: Forge entrance
        _npc(200001, 100017800, [378, 660], True),    # Falma pleading North
        _npc(200002, 100009800, [378, 220], False),   # Cid walking down from North
        _npc(200003, 100017600, [416, 860], False),   # Melete entering from South
        # Venue 2: Upper forge hall (three dwarves + Nagflar on upper ledge)
        _npc(200004, 200103400, [1110, 560], False),  # Dwarf A
        _npc(200005, 200103400, [1205, 590], False),  # Dwarf B
        _npc(200006, 200103400, [1240, 520], False),  # Dwarf C
        _npc(200007, 100017700, [1540, 540], False),  # Nagflar walking off North
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Directions: 0=South, 1=North, 2=West, 3=East
    script.initialize([378, 866])
    script.music("la307_dungeon_castle1.acb")
    script.face(200001, 1, wait=False)
    script.move(200001, 378, 590, 2)
    script.window(True, force=True)
    script.say(0)

    # Cut to upper forge hall where three dwarves watch Nagflar stomp away
    script.window(False, force=True)
    for ident, d in ((200004, 3), (200005, 1), (200006, 2), (200007, 1)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(1306, 760)
    script.window(True, force=True)
    script.say(1)
    script.say(2)
    script.window(False, force=True)
    script.camera(1480, 740, 2)
    script.move(200007, 1540, 380, 2)
    script.visible(200007, False)
    script.camera(1306, 760, 2)
    script.window(True, force=True)
    script.say(3)

    # Return to forge entrance: Falma pleads, Cid approaches from North
    script.window(False, force=True)
    for ident in (200004, 200005, 200006):
        script.visible(ident, False)
    script.camera(378, 866)
    script.window(True, force=True)
    script.say(4)
    script.face(200001, 0)
    script.pause(15)
    script.face(200002, 0, wait=False)
    script.visible(200002, True)
    script.move(200002, 378, 430, 2)
    script.say(5)
    script.face(200001, 1)
    script.say(6)
    script.say(7)
    script.say(8)
    script.face(200001, 2)
    script.say(9)
    script.say(10)
    script.say(11)
    script.face(200001, 0)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.face(200001, 1)
    script.say(16)
    script.say(17)
    script.say(18)
    script.face(200001, 2)
    script.say(19)
    script.say(20)
    script.say(21)
    script.face(200001, 1)
    script.say(22)
    script.say(23)
    # Melete walks up behind Falma
    script.face(200003, 1, wait=False)
    script.visible(200003, True)
    script.move(200003, 416, 685, 2, wait=False)
    script.say(24)
    script.say(25)
    script.face(200001, 0)
    script.say(26)
    script.say(27)
    script.say(28)
    script.face(200001, 2)
    script.say(29)
    script.say(30)
    script.say(31)
    script.say(32)
    script.say(33)
    script.face(200001, 1)
    script.say(34)
    script.say(35)
    script.say(36)
    script.say(37)
    script.say(38)
    script.say(39)
    script.say(40)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 11,
        "start_position": [11, 6, 15],
        "dimensions": [36, 32],
        "camera_origin": [58, 298],
        "camera_target": [378, 866],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(32) for x in range(36)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 41 verbatim English pages visually transcribed from js6WPdixCmk:3496.875-3665.625.",
            "audio": "Verified PCM (0.9968): la307_dungeon_castle1.acb.",
            "map": "Shared 298281 room 11 (36x32) holding reused 8280507 forge entrance and 8280301 upper forge hall.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [forge_tex, hall_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 41-page An Unforgettable Dream scene (8280601). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "41 verified English pages transcribed verbatim from js6WPdixCmk:3496.875-3665.625.",
            "background": "Reused 8280507 forge entrance and 8280301 upper forge hall in 298281 room 11.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_burning_heart(value):
    """Cid presenting Falma to Nagflar, dwarven roll call, and Melete's 'The Night Before Flight' painting (8280607)."""
    import recreate_story_scenes as r

    mission = "8280607"
    source = "js6WPdixCmk:4088.125-4225.75"
    lines = [
        (4099.625, "Cid", "Nagflar, do you have a minute?"),
        (4108.375, "Nagflar", "What is it, lali?"),
        (4111.625, "Cid", "This is Falma, and I've been responsible for training her."),
        (4114.625, "Falma", "I-I've never worked so hard in my whole life!"),
        (4118.500, "Dwarf A", "That I can vouch for, lali!"),
        (4121.375, "Dwarf B", "Actually, yeh should've seen everythin' she did too, general."),
        (4123.125, "Nagflar", "Hmph!"),
        (4126.875, "Cid", "Falma only lacks real flying experience."),
        (4131.250, "Cid", "And that goes for everyone here as well. After all, this is your first airship project."),
        (4136.125, "Cid", "Since everyone's on the same level, I don't see why we can't let her be the pilot for our airship."),
        (4140.250, "Dwarf C", "I'm fine with anyone as long as it's not the general!"),
        (4142.750, "Nagflar", "Hey!"),
        (4147.200, "Falma", "I-I can do odd jobs too! You'd be hard-pressed to find anyone more motivated than me! I-I'm also in the peak of health!"),
        (4150.625, "Falma", "And... And..."),
        (4153.125, "Falma", "Being able to fly...has always been my dream!"),
        (4159.000, "Nagflar", "Your dream, eh?"),
        (4162.500, "Nagflar", "Heh... So yer heart's in the same place as us..."),
        (4165.875, "Nagflar", "...Very well! I'll allow it, lali!"),
        (4167.500, "Falma", "Y-you mean...!?"),
        (4173.625, "Nagflar", "Roll call!"),
        (4176.875, "Nagflar", "All dwarves led by me!"),
        (4181.375, "Dwarves", "Lali-ho!"),
        (4183.375, "Nagflar", "Pilot Falma!"),
        (4187.250, "Falma", "Pr-present!"),
        (4189.875, "Nagflar", "Painter of Legends, Melete!"),
        (4192.500, "Melete", "Please don't mind me."),
        (4197.000, "Nagflar", "And...the Father of Airships...Cid!"),
        (4202.000, "Cid", "Hmph... That's a dramatic title."),
        (4205.500, "Nagflar", "Everyone's here, then. All that's left now is to put the finishin' touches on our airship, lali!"),
        (4208.000, "All", "Lali-ho!!!"),
    ]
    ids = {
        "Cid": 100009800,
        "Nagflar": 100017700,
        "Falma": 100017800,
        "Melete": 100017600,
        "Dwarf A": 200103400,
        "Dwarf B": 200103400,
        "Dwarf C": 200103400,
        "Dwarves": 200103400,
        "All": 200103400,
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

    hall_tex = _tex(r, "data/events/art/8280301-hall-background.png", "scene_8280301_hall.png", source, "2026-12-15")
    forge_tex = _tex(r, "data/events/art/8280507-forge-hall.png", "scene_8280507_forge.png", source, "2026-12-15")
    paint_tex = _tex(r, "data/events/art/8280607-painting-night-before-flight.png", "scene_8280607_painting.png", source)
    objects = [
        _obj("upper forge hall", hall_tex, [0, 0, 806, 1444], [58, 58]),
        _obj("roll call forge hall", forge_tex, [0, 0, 640, 1385], [1044, 58]),
        _obj("painting the night before flight", paint_tex, [0, 0, 640, 1136], [1972, 58]),
    ]

    actors = [
        # Venue 1: Upper forge hall (top archway & stone tables, camera [378, 560])
        _npc(200001, 100017700, [252, 310], True),    # Nagflar inspecting table
        _npc(200002, 100009800, [344, 490], False),   # Cid approaching
        _npc(200003, 100017800, [404, 520], False),   # Falma beside Cid
        _npc(200004, 200103400, [560, 460], False),   # Dwarf A
        _npc(200005, 200103400, [620, 410], False),   # Dwarf B
        _npc(200006, 200103400, [600, 525], False),   # Dwarf C
        # Venue 2: Roll call in forge hall (camera [1364, 626])
        _npc(200007, 100017700, [1364, 305], False),  # Nagflar top center
        _npc(200008, 100009800, [1170, 415], False),  # Cid left
        _npc(200009, 100017800, [1364, 445], False),  # Falma center
        _npc(200010, 100017600, [1558, 385], False),  # Melete right
        _npc(200011, 200103400, [1285, 585], False),  # Roll-call dwarf 1
        _npc(200012, 200103400, [1364, 560], False),  # Roll-call dwarf 2
        _npc(200013, 200103400, [1443, 585], False),  # Roll-call dwarf 3
        _npc(200014, 200103400, [1325, 645], False),  # Roll-call dwarf 4
        _npc(200015, 200103400, [1403, 645], False),  # Roll-call dwarf 5
        # Venue 3: Melete admiring her painting (camera [2292, 626])
        _npc(200016, 100017600, [2292, 965], False),  # Melete below plaque
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Upper forge hall
    script.initialize([378, 560])
    script.music("la309_dungeon_volcano1.acb")
    script.face(200001, 2, wait=False)
    script.pause(15)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.visible(200002, True)
    script.visible(200003, True)
    script.move(200002, 344, 410, 2, wait=False)
    script.move(200003, 404, 440, 2)
    script.window(True, force=True)
    script.say(0)
    script.face(200001, 0)
    script.move(200001, 374, 330, 2)
    script.say(1)
    script.say(2)
    script.face(200004, 2, wait=False)
    script.face(200005, 2, wait=False)
    script.face(200006, 2, wait=False)
    for ident in (200004, 200005, 200006):
        script.visible(ident, True)
    script.say(3)
    script.say(4)
    script.say(5)
    script.face(200001, 1)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.say(10)
    script.face(200001, 0)
    script.say(11)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)

    # Venue 2: Roll call
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in range(200001, 200007):
        script.visible(ident, False)
    for ident, d in (
        (200007, 0), (200008, 3), (200009, 1), (200010, 2),
        (200011, 1), (200012, 1), (200013, 1), (200014, 1), (200015, 1),
    ):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(1364, 626)
    script.music("la308_dungeon_way1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    for idx in range(19, 30):
        script.say(idx)
    script.window(False, force=True)
    script.pause(20)

    # Venue 3: Melete's painting "The Night Before Flight"
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in range(200007, 200016):
        script.visible(ident, False)
    script.face(200016, 1, wait=False)
    script.visible(200016, True)
    script.camera(2292, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(90)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 12,
        "start_position": [12, 6, 10],
        "dimensions": [48, 32],
        "camera_origin": [58, 58],
        "camera_target": [378, 560],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(32) for x in range(48)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 30 verbatim English pages visually transcribed from js6WPdixCmk:4088.125-4225.75.",
            "audio": "Verified PCM (>0.97): la309_dungeon_volcano1.acb, la308_dungeon_way1.acb.",
            "map": "Shared 298281 room 12 (48x32) holding upper forge hall, roll-call hall, and 'The Night Before Flight' painting.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [hall_tex, forge_tex, paint_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 30-page Burning Heart scene (8280607). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "30 verified English pages transcribed verbatim from js6WPdixCmk:4088.125-4225.75.",
            "background": "Upper forge hall, roll-call hall, and 'The Night Before Flight' painting in 298281 room 12.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_assault(value):
    """Nagflar watching construction, urgent warning from dwarven messenger, and armed mob arriving (8280701)."""
    import recreate_story_scenes as r

    mission = "8280701"
    source = "js6WPdixCmk:4347.0-4409.25"
    lines = [
        (4352.625, "Dwarf", "Aren't yeh goin' to take the lead for that, General Nagflar?"),
        (4355.000, "Nagflar", "I've left Cid in charge of everythin' that needs to be done now, lali."),
        (4358.750, "Nagflar", "I'm the leader, lali! And leaders don't sweat the small stuff!"),
        (4362.125, "Dwarf", "Then why are yeh watchin' 'im like a hawk over there, lali?"),
        (4366.500, "Nagflar", "How am I gonna build the next airship if I don't listen to his instructions carefully now!?"),
        (4370.375, "Nagflar", "Just leave me alone and get back to yer work already!"),
        (4372.375, "Dwarf", "Y-yes, sir!"),
        (4375.625, "Dwarven Messenger", "Bad news, sir! Bad news!"),
        (4379.125, "Nagflar", "Quiet!"),
        (4382.000, "Dwarven Messenger", "B-but you're even louder than me, lali!"),
        (4387.375, "Cid", "What's wrong? Is there trouble?"),
        (4388.875, "Dwarven Messenger", "O-oh yeah!"),
        (4391.500, "Dwarven Messenger", "Some humans with deadly-looking weapons are..."),
        (4395.250, "Dwarven Messenger", "...comin' here to destroy our airship, lali!"),
        (4397.000, "All", "What!?"),
        (4403.125, "Human Guide", "The dwarves live over there!"),
    ]
    ids = {
        "Dwarf": 200103400,
        "Nagflar": 100017700,
        "Dwarven Messenger": 200103400,
        "Cid": 100009800,
        "Falma": 100017800,
        "Melete": 100017600,
        "All": 100017700,
        "Human Guide": 200101010,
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

    dock_tex = _tex(r, "data/events/art/8280401-construction-dock.png", "scene_8280401_dock.png", source, "2026-12-15")
    forge_tex = _tex(r, "data/events/art/8280507-forge-hall.png", "scene_8280507_forge.png", source, "2026-12-15")
    objects = [
        _obj("construction dock walkway", dock_tex, [0, 0, 640, 1539], [58, 58]),
        _obj("forge entrance", forge_tex, [0, 0, 640, 1385], [1044, 58]),
    ]

    actors = [
        # Venue 1: Construction dock walkway (camera [378, 1280])
        _npc(200001, 100017700, [378, 1265], True),    # Nagflar facing North
        _npc(200002, 200103400, [190, 1310], False),   # Dwarf approaching from West
        _npc(200003, 200103400, [620, 1265], False),   # Dwarven Messenger running from East
        _npc(200004, 100009800, [260, 1300], False),   # Cid rushing in from West
        _npc(200005, 100017800, [215, 1365], False),   # Falma
        _npc(200006, 100017600, [155, 1325], False),   # Melete
        _npc(200007, 200103400, [560, 1350], False),   # Extra dwarf 1
        _npc(200008, 200103400, [525, 1390], False),   # Extra dwarf 2
        # Venue 2: Forge entrance (armed human mob rushing North, camera [1364, 866])
        _npc(200009, 200101010, [1364, 535], False),   # Human Guide (lead man)
        _npc(200010, 200101020, [1268, 625], False),   # Villager man left
        _npc(200011, 200101030, [1460, 640], False),   # Villager man right
        _npc(200012, 200101040, [1305, 735], False),   # Villager man lower-left
        _npc(200013, 200101110, [1425, 755], False),   # Villager woman lower-right
        _npc(200014, 200101120, [1268, 825], False),   # Villager woman rear
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Construction dock walkway
    script.initialize([378, 1280])
    script.music("la308_dungeon_way1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 3, wait=False)
    script.visible(200002, True)
    script.move(200002, 238, 1310, 2)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.face(200001, 0)
    script.say(2)
    script.say(3)
    script.face(200001, 2)
    script.say(4)
    script.say(5)
    script.face(200002, 2)
    script.move(200002, 60, 1310, 3, wait=False)
    script.say(6)
    script.visible(200002, False)
    script.face(200001, 1)
    script.say(7)
    script.face(200003, 2, wait=False)
    script.visible(200003, True)
    script.move(200003, 515, 1265, 3)
    script.face(200001, 0)
    script.say(8)
    script.say(9)
    # Cid, Falma, Melete, and two dwarves rush in
    for ident, d in ((200004, 3), (200005, 3), (200006, 3), (200007, 2), (200008, 2)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.face(200001, 2)
    script.say(10)
    script.face(200001, 3)
    script.say(11)
    script.say(12)
    script.say(13)
    script.music("la107_event_emergency.acb")
    script.say(14)

    # Venue 2: Armed human mob entering the forge entrance
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in (200001, 200003, 200004, 200005, 200006, 200007, 200008):
        script.visible(ident, False)
    for ident in range(200009, 200015):
        script.face(ident, 1, wait=False)
        script.visible(ident, True)
    script.camera(1364, 866)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(15)
    script.window(False, force=True)
    for ident, tx in ((200009, 1364), (200010, 1268), (200011, 1460), (200012, 1305), (200013, 1425), (200014, 1268)):
        script.move(ident, tx, 220, 3, wait=(ident == 200014))
    script.pause(15)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 13,
        "start_position": [13, 6, 22],
        "dimensions": [32, 32],
        "camera_origin": [58, 712],
        "camera_target": [378, 1280],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(32) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 16 verbatim English pages visually transcribed from js6WPdixCmk:4347.0-4409.25.",
            "audio": "Verified PCM (>0.94): la308_dungeon_way1.acb, la107_event_emergency.acb.",
            "map": "Shared 298281 room 13 (32x32) holding reused 8280401 construction dock and 8280507 forge entrance.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [dock_tex, forge_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 16-page Assault scene (8280701). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "16 verified English pages transcribed verbatim from js6WPdixCmk:4347.0-4409.25.",
            "background": "Reused 8280401 construction dock and 8280507 forge entrance in 298281 room 13.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_persuasion(value):
    """Standing off the suspicious townsfolk in the bridge corridor and inviting them to watch (8280707)."""
    import recreate_story_scenes as r

    mission = "8280707"
    source = "js6WPdixCmk:4961.625-5028.625"
    lines = [
        (4974.000, "Nagflar", "Don't try to stop us! Don't yeh guys understand the appeal of flyin' at all!?"),
        (4975.550, "Accusatory Man", "Ha! You can't fool us that easily!"),
        (4979.125, "Distrustful Woman", "It's gotta be a dangerously powerful weapon, since you're trying so hard to protect it from us!"),
        (4982.125, "Melete", "You're all wrong. This airship..."),
        (4983.375, "Falma", "...is not..."),
        (4984.750, "Cid", "...a weapon!"),
        (4989.375, "Nagflar", "LALI-HO!!!"),
        (4993.125, "Accusatory Man", "Then...then what is it!?"),
        (4995.500, "Cid", "This airship is a vehicle."),
        (4998.875, "Cid", "We're going to use it...to fly in the sky."),
        (5000.125, "Shocked Man", "Fly!?"),
        (5003.125, "Fascinated Man", "This huge, clunky thing can fly? What kind of spell did you use for that?"),
        (5005.750, "Cid", "I can explain how it works if you like."),
        (5012.125, "Nagflar", "Cid! Stop tryin' to run the show when I'm right here, lali!"),
        (5015.875, "Nagflar", "Fine! Yeh can all stay and watch!"),
        (5018.200, "Cid", "You just have to look like you're in charge, huh?"),
        (5023.000, "Nagflar", "Just so yeh know we ain't tryin' to monopolize anythin' here, yeh humans are welcome to watch us work!"),
    ]
    ids = {
        "Nagflar": 100017700,
        "Cid": 100009800,
        "Melete": 100017600,
        "Falma": 100017800,
        "Dwarf": 200103400,
        "Accusatory Man": 200101010,
        "Distrustful Woman": 200101110,
        "Shocked Man": 200101030,
        "Fascinated Man": 200101020,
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

    dock_tex = _tex(r, "data/events/art/8280401-construction-dock.png", "scene_8280401_dock.png", source, "2026-12-15")
    corridor_tex = _tex(r, "data/events/art/8280401-furnace-floor.png", "scene_8280401_furnace.png", source, "2026-12-15")
    objects = [
        _obj("construction dock", dock_tex, [0, 0, 640, 1539], [58, 58]),
        _obj("narrow stone bridge corridor", corridor_tex, [0, 0, 640, 1385], [1044, 58]),
    ]

    # Venue 2: Narrow stone bridge corridor (ox=1044, oy=58, camera [1364, 1080])
    actors = [
        # Upper defending line (facing South)
        _npc(200001, 200103400, [1220, 745], False),  # Dwarf guard left
        _npc(200002, 200103400, [1508, 745], False),  # Dwarf guard right
        _npc(200003, 100017600, [1295, 815], False),  # Melete
        _npc(200004, 100017800, [1435, 815], False),  # Falma
        _npc(200005, 100009800, [1305, 920], False),  # Cid
        _npc(200006, 100017700, [1425, 920], False),  # Nagflar
        # Lower townsfolk crowd (facing North)
        _npc(200007, 200101010, [1364, 1030], False), # Accusatory Man (center)
        _npc(200008, 200101030, [1270, 1090], False), # Shocked Man (left)
        _npc(200009, 200101020, [1458, 1070], False), # Fascinated Man (right)
        _npc(200010, 200101110, [1315, 1150], False), # Distrustful Woman
        _npc(200011, 200101040, [1425, 1165], False), # Townsman rear-right
        _npc(200012, 200101120, [1385, 1235], False), # Townswoman rear
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Brief establishing shot on the airship dock, then cut to standoff in the corridor
    script.initialize([378, 626])
    script.music("la309_dungeon_volcano1.acb")
    script.pause(35)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in range(200001, 200007):
        script.face(ident, 0, wait=False)
        script.visible(ident, True)
    for ident in range(200007, 200013):
        script.face(ident, 1, wait=False)
        script.visible(ident, True)
    script.camera(1364, 1080)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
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
    # Nagflar stomps over in front of Cid and invites everyone in
    script.face(200005, 3)
    script.face(200006, 2)
    script.say(13)
    script.face(200006, 0)
    script.move(200006, 1364, 965, 2)
    script.say(14)
    script.face(200005, 0)
    script.say(15)
    script.face(200006, 1)
    script.move(200006, 1364, 830, 2)
    script.say(16)
    script.window(False, force=True)
    script.move(200006, 1364, 650, 2, wait=False)
    script.move(200003, 1295, 650, 2, wait=False)
    script.move(200004, 1435, 650, 2)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 14,
        "start_position": [14, 6, 11],
        "dimensions": [32, 32],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(32) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 17 verbatim English pages visually transcribed from js6WPdixCmk:4961.625-5028.625.",
            "audio": "Verified PCM (0.9943): la309_dungeon_volcano1.acb.",
            "map": "Shared 298281 room 14 (32x32) holding reused 8280401 construction dock and 8280401 narrow bridge corridor.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [dock_tex, corridor_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 17-page Persuasion scene (8280707). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "17 verified English pages transcribed verbatim from js6WPdixCmk:4961.625-5028.625.",
            "background": "Reused 8280401 construction dock and narrow bridge corridor in 298281 room 14.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_airship_of_dreams(value):
    """Completed airship deck pre-flight banter, bridge lift-off, and sudden storm monster attack (8280801)."""
    import recreate_story_scenes as r

    mission = "8280801"
    source = "js6WPdixCmk:5108.5-5230.875"
    lines = [
        (5113.750, "Nagflar", "Our airship is finally complete..."),
        (5117.375, "Nagflar", "N-n-now...we'll just have to make it fly!"),
        (5123.125, "Cid", "No need to be so nervous. You guys are dwarves, and an airship built by dwarves will take flight for sure. I guarantee it."),
        (5127.625, "Nagflar", "D-d-don't be ridiculous! I ain't nervous at all, not even a sin'le bit!"),
        (5132.875, "Nagflar", "'Sides! Whaddya mean, \"yeh guys\", eh!? We all built this airship together, lali!"),
        (5137.875, "Cid", "You're right. You're absolutely right. This is OUR airship."),
        (5142.250, "Nagflar", "Falma! Time for yeh to do yer job! You'd better be ready, lali!"),
        (5145.625, "Nagflar", "I won't let yeh off if yeh chicken out now 'cause of yer nerves!"),
        (5147.750, "Falma", "Don't worry! I'm ready to fly!"),
        (5153.125, "Cid", "Falma's a lot more composed in comparison."),
        (5159.375, "Falma", "Because I've been ready to fly. Each and every day of my life has prepared me for this moment!"),
        (5163.750, "Nagflar", "Well said, lali! What're we waitin' for then!?"),
        (5171.625, "Nagflar", "Lift off!"),
        (5181.375, "Nagflar", "Whoa... Whoooa!"),
        (5186.875, "Nagflar", "What the... What's happenin'!?"),
        (5190.625, "Dwarf", "I-I don't know! The airship's spinnin' 'round in circles, lali!"),
        (5192.625, "Nagflar", "Falma! What's the situation!?"),
        (5196.750, "Falma", "W-we're caught in the middle of a sudden storm! But there was no sign of this at all just a few seconds ago!"),
        (5200.000, "Cid", "A sudden storm? There has to be a cause."),
        (5203.625, "Cid", "That's...! There's a monster in the midst of the storm! Watch out, it's coming for us!"),
        (5207.125, "Nagflar", "Immediately after we took to the sky... What an eventful day, eh?"),
        (5210.000, "Nagflar", "But we've already come so far... No bad weather or divine force can stop us from fulfillin' our dream now, lali!"),
        (5218.000, "Cid", "Falma! We'll defend the airship. In the meantime, try to keep the elevation as high as possible!"),
        (5220.250, "Cid", "Take the helm!"),
        (5223.375, "Falma", "Got it!"),
        (5227.000, "Falma", "I don't care what the sky throws at me... I'm going to fly and that's final!"),
    ]
    ids = {
        "Nagflar": 100017700,
        "Cid": 100009800,
        "Falma": 100017800,
        "Dwarf": 200103400,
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

    deck_tex = _tex(
        r,
        "data/events/art/8280801-airship-deck.png",
        "scene_8280801_deck.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280801-deck-generated-art.json",
    )
    bridge_tex = _tex(
        r,
        "data/events/art/8280801-airship-bridge.png",
        "scene_8280801_bridge.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280801-bridge-generated-art.json",
    )
    objects = [
        _obj("completed airship deck", deck_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("deck foreground bow rail", deck_tex, [0, 960, 640, 176], [58, 1018], layer=4),
        _obj("airship bridge interior", bridge_tex, [0, 0, 640, 1136], [1044, 58]),
        _obj("bridge foreground console rail", bridge_tex, [0, 960, 640, 176], [1044, 1018], layer=4),
    ]

    actors = [
        # Venue 1: Airship wooden deck (ox=58, oy=58, camera [378, 626])
        _npc(200001, 100017700, [470, 505], True),    # Nagflar right
        _npc(200002, 100009800, [295, 505], True),    # Cid left
        _npc(200003, 100017800, [405, 385], True),    # Falma center-north
        _npc(200004, 200103400, [340, 185], True),    # Crew dwarf 1
        _npc(200005, 200103400, [440, 245], True),    # Crew dwarf 2
        _npc(200006, 200103400, [295, 305], True),    # Crew dwarf 3
        _npc(200007, 200103400, [195, 455], True),    # Crew dwarf 4
        _npc(200008, 200103400, [145, 550], True),    # Crew dwarf 5
        # Venue 2: Airship bridge (ox=1044, oy=58, camera [1364, 626])
        _npc(200009, 100017700, [1364, 375], False),  # Nagflar center
        _npc(200010, 100009800, [1465, 345], False),  # Cid right
        _npc(200011, 100017800, [1364, 595], False),  # Falma at helm
        _npc(200012, 200103400, [1265, 345], False),  # Bridge dwarf upper-left
        _npc(200013, 200103400, [1240, 565], False),  # Bridge dwarf lower-left
        _npc(200014, 200103400, [1488, 565], False),  # Bridge dwarf lower-right
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Airship deck
    script.initialize([378, 626])
    script.music("la204_town_metropolis.acb")
    for ident, d in (
        (200001, 2), (200002, 3), (200003, 0),
        (200004, 0), (200005, 0), (200006, 0), (200007, 3), (200008, 3),
    ):
        script.face(ident, d, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.face(200001, 0)
    script.say(1)
    script.say(2)
    script.face(200001, 2)
    script.say(3)
    script.face(200001, 0)
    script.say(4)
    script.say(5)
    script.face(200001, 1)
    script.say(6)
    script.say(7)
    script.say(8)
    script.say(9)
    script.move(200003, 405, 600, 2)
    script.face(200001, 0)
    script.face(200002, 0)
    script.say(10)
    script.face(200003, 1)
    script.say(11)

    # Venue 2: Airship bridge lift-off and sudden storm
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in range(200001, 200009):
        script.visible(ident, False)
    for ident, d in (
        (200009, 0), (200010, 0), (200011, 0),
        (200012, 0), (200013, 0), (200014, 0),
    ):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(1364, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(12)
    script.add(87, struct.pack(">BBH", 2, 12, 30), wait=False)
    script.pause(20)
    script.say(13)
    script.say(14)
    script.face(200009, 2)
    script.face(200012, 3)
    script.say(15)
    script.face(200009, 0)
    script.say(16)
    script.music("la107_event_emergency.acb")
    script.face(200011, 1)
    script.say(17)
    script.move(200010, 1425, 495, 2)
    script.face(200010, 0)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)
    script.face(200010, 2)
    script.face(200011, 3)
    script.say(22)
    script.say(23)
    script.say(24)
    script.face(200011, 0)
    script.say(25)
    script.window(False, force=True)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 15,
        "start_position": [15, 6, 11],
        "dimensions": [32, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(32)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 26 verbatim English pages visually transcribed from js6WPdixCmk:5108.5-5230.875.",
            "audio": "Verified PCM (>0.96): la204_town_metropolis.acb, la107_event_emergency.acb.",
            "map": "Shared 298281 room 15 (32x24) holding stitched airship wooden deck and airship bridge interior.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [deck_tex, bridge_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 26-page Airship of Dreams scene (8280801). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "26 verified English pages transcribed verbatim from js6WPdixCmk:5108.5-5230.875.",
            "background": "Actor-free stitched airship deck and bridge interior in 298281 room 15.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_our_dreams(value):
    """Nagflar rallying the bridge, Cid spotting the storm's cause from the rail, and Veritas of the Heavens taking flight (8280804)."""
    import recreate_story_scenes as r

    mission = "8280804"
    source = "js6WPdixCmk:5460.0-5501.125"
    lines = [
        (5468.625, "Nagflar", "Defend the airship to the death!"),
        (5470.125, "Dwarves", "Lali-ho!"),
        (5477.000, "Cid", "(That's...!)"),
        (5479.125, "Cid", "(I've found the cause of the storm!)"),
        (5493.625, "Veritas of the Heavens", "Their dream..."),
        (5495.000, "Veritas of the Heavens", "...No."),
        (5498.375, "Veritas of the Heavens", "OUR airship dream won't be destroyed by the likes of you!"),
    ]
    ids = {
        "Nagflar": 100017700,
        "Dwarves": 200103400,
        "Falma": 100017800,
        "Cid": 100009800,
        "Veritas of the Heavens": 100001600,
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

    bridge_tex = _tex(
        r,
        "data/events/art/8280801-airship-bridge.png",
        "scene_8280801_bridge.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280801-bridge-generated-art.json",
    )
    rail_tex = _tex(
        r,
        "data/events/art/8280804-airship-railing-sky.png",
        "scene_8280804_railing.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280804-railing-generated-art.json",
    )
    sky_tex = _tex(
        r,
        "data/events/art/8280804-sky-clouds.png",
        "scene_8280804_sky.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280804-sky-generated-art.json",
    )
    storm_tex = _tex(
        r,
        "data/events/art/8280804-wind-storm.png",
        "scene_8280804_storm.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280804-storm-generated-art.json",
    )
    objects = [
        _obj("airship bridge interior", bridge_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("bridge foreground console rail", bridge_tex, [0, 960, 640, 176], [58, 1018], layer=4),
        _obj("airship side railing overlooking clouds", rail_tex, [0, 0, 640, 1136], [1044, 58]),
        _obj("side railing foreground parapet", rail_tex, [0, 440, 640, 96], [1044, 498], layer=4),
        _obj("open sky and clouds", sky_tex, [0, 0, 640, 1136], [2030, 58]),
        _obj("green wind storm", storm_tex, [0, 0, 640, 1136], [3016, 58]),
    ]

    actors = [
        # Venue 1: Bridge (camera [378, 626])
        _npc(200001, 100017700, [378, 375], True),                                 # Nagflar
        _npc(200002, 100017800, [378, 595], True),                                 # Falma at helm
        _npc(200003, 200103400, [255, 565], True),                                 # Bridge dwarf left
        _npc(200004, 200103400, [500, 565], True),                                 # Bridge dwarf right
        _npc(200005, 200103400, [225, 420], True),                                 # Bridge dwarf mid-left
        _npc(200006, 200103400, [480, 260], True),                                 # Bridge dwarf upper-right
        # Venue 2: Airship railing overlooking clouds (camera [1364, 626])
        _npc(200007, 100009800, [1364, 305], False),                               # Cid spotting the storm
        # Venue 3: Open sky (camera [2350, 626]) — Cid leaping into sky
        _npc(200008, 100009800, [2350, 565], False),                               # Cid mid-air
        # Venue 4: Green wind storm (camera [3336, 626]) — Veritas of the Heavens (58x116 tall sprite!)
        _npc(200009, 100001600, [3336, 540], False, **VERITAS_HEAVENS_FIELDS),     # Veritas of the Heavens
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Bridge defense rally (no verified BGM in bundle_summary.json — storm ambience only)
    script.initialize([378, 626])
    for ident, d in ((200001, 0), (200002, 0), (200003, 0), (200004, 0), (200005, 3), (200006, 0)):
        script.face(ident, d, wait=False)
    script.pause(20)
    script.window(True, force=True)
    script.say(0)
    script.say(1)

    # Venue 2: Cid at the side railing spotting the storm
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in range(200001, 200007):
        script.visible(ident, False)
    script.face(200007, 0, wait=False)
    script.visible(200007, True)
    script.camera(1364, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200007, 1364, 390, 2)
    script.window(True, force=True)
    script.say(2)
    script.say(3)

    # Venue 3: Cid leaping into the clouds
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200007, False)
    script.face(200008, 0, wait=False)
    script.visible(200008, True)
    script.camera(2350, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(35)

    # Venue 4: Veritas of the Heavens in the green wind storm
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200008, False)
    script.face(200009, 0, wait=False)
    script.visible(200009, True)
    script.camera(3336, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(4)
    script.say(5)
    script.say(6)
    script.window(False, force=True)
    script.pause(25)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 16,
        "start_position": [16, 6, 11],
        "dimensions": [64, 24],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(24) for x in range(64)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 7 verbatim English pages visually transcribed from js6WPdixCmk:5460.0-5501.125.",
            "audio": "No BGM matched in bundle_summary.json (storm ambience only).",
            "map": "Shared 298281 room 16 (64x24) holding bridge, side railing, open sky, and green wind storm.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [bridge_tex, rail_tex, sky_tex, storm_tex],
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 7-page Our Dreams scene (8280804). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "7 verified English pages transcribed verbatim from js6WPdixCmk:5460.0-5501.125.",
            "background": "Bridge, airship railing, open sky, and green wind storm in 298281 room 16.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)


def native_inherited_dreams(value):
    """Maiden flight celebration, Veritas of the Heavens departing, Melete at the cliff, and Lid & Evan in the gallery (8280807)."""
    import recreate_story_scenes as r

    mission = "8280807"
    source = "js6WPdixCmk:5738.625-5878.625"
    lines = [
        (5742.500, "Dwarf", "The wind..."),
        (5744.000, "Dwarf", "It stopped..."),
        (5746.125, "Nagflar", "Ohhh..."),
        (5749.000, "Nagflar", "We're...We're flyin'!!!"),
        (5752.000, "Dwarf", "It's out of this world, lali!! We really are flyin'!"),
        (5755.625, "Nagflar", "I always knew from the start that we could fly if we only tried hard enough!"),
        (5757.375, "Falma", "Yeaaaah! We did it, guys!"),
        (5758.750, "Nagflar", "We sure did!"),
        (5760.750, "Falma", "Woooooh!"),
        (5765.250, "Nagflar", "Cid! Are yeh seein' this!? We did it! We're flyin'!"),
        (5768.375, "Nagflar", "...Cid? Where'd he go?"),
        (5798.000, "Evan", "\"He Who Soars the Heavens\"... That's the title given to the portrait of the first Cid."),
        (5802.000, "Evan", "The artist's name was Melete, but there are very few records about her..."),
        (5805.875, "Evan", "Still, it's thanks to the paintings she left behind that we have plenty of tales about Cid to learn from."),
        (5808.125, "Evan", "The precious information we can glean from her paintings hold even more importance than their artistic value."),
        (5812.750, "Evan", "...Or so I read in a book recently."),
        (5817.000, "Lid", "I knew you had to be spouting lines from a book! They sounded too logical to be from you!"),
        (5821.000, "Evan", "I'm studying because you refuse to, Lid. You should thank me for my hard work."),
        (5824.375, "Lid", "Whoopee! What a wonderful older brother I have!"),
        (5831.250, "Lid", "But really, the first Cid's painting is my favorite out of everything here!"),
        (5837.250, "Evan", "Are you sure you're not just a hopeless fangirl, Lid?"),
        (5841.750, "Lid", "You can't be serious, Evan! Don't you understand the excellence of this painting?"),
        (5845.875, "Lid", "Every time I look at it, I find myself brimming with resolve to inherit his name!"),
        (5849.875, "Evan", "Yeah, I know the feeling. I have the same goal too."),
        (5854.000, "Evan", "Sorry to rain on your parade, Lid, but I'm closer to Cid than you'll ever be."),
        (5856.850, "Evan", "I have the upper hand in both age and ability, after all."),
        (5859.500, "Lid", "Nuh-uh! Just wait and see!"),
        (5866.375, "Lid", "But I don't blame you for being so flustered, since when I become the next Cid, you'll have to wait a pretty long time for your turn!"),
        (5868.000, "Evan", "So it's a contest, then?"),
        (5870.750, "Lid", "Yup! One that I won't be losing!"),
        (5875.000, "Lid", "Cid, just you wait and see. One day, we'll both be..."),
    ]
    ids = {
        "Dwarf": 200103400,
        "Nagflar": 100017700,
        "Falma": 100017800,
        "Veritas of the Heavens": 100001600,
        "Melete": 100017600,
        "Evan": 100002500,
    }
    dialogue = [
        {
            "evidence_seconds": t,
            "display_name": name,
            "native_teller": True,
            "text": text,
            **({"actor_npc_id": str(ids[name])} if name in ids else {}),
        }
        for t, name, text in lines
    ]

    fdeck_tex = _tex(
        r,
        "data/events/art/8280807-flying-deck.png",
        "scene_8280807_flying_deck.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280807-deck-generated-art.json",
    )
    sky_tex = _tex(
        r,
        "data/events/art/8280804-sky-clouds.png",
        "scene_8280804_sky.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280804-sky-generated-art.json",
    )
    cliff_tex = _tex(
        r,
        "data/events/art/8280807-cliff-easel.png",
        "scene_8280807_cliff.png",
        source,
        provenance_report="build/release/beta/r56/scene-8280807-cliff-generated-art.json",
    )
    gallery_tex = _tex(r, "data/events/art/8280101-gallery-background.png", "scene_8280101_gallery.png", source, "2026-12-15")
    objects = [
        _obj("flying airship deck", fdeck_tex, [0, 0, 640, 1136], [58, 58]),
        _obj("flying deck foreground lower edge", fdeck_tex, [0, 990, 640, 146], [58, 1048], layer=4),
        _obj("open sky and clouds", sky_tex, [0, 0, 640, 1136], [1044, 58]),
        _obj("green cliff overlook with easel", cliff_tex, [0, 0, 640, 1136], [2030, 58]),
        _obj("cliff foreground foliage", cliff_tex, [0, 880, 640, 256], [2030, 938], layer=4),
        _obj("cid portrait gallery", gallery_tex, [0, 0, 1856, 1740], [3016, 58]),
    ]

    # Reuse the verified 8280101 Lid sprite strip directly from season2-story-scenes.json (anim_flag=0)
    lid = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "8280101")["animation_assets"]["lid_walk"])
    direction_indices = [list(range(i, i + 4)) for i in (0, 4, 8, 12)]
    raw_lid = r.generated_animation_strip(lid, direction_frame_indices=direction_indices)
    lid_actor = {
        "event_id": 200010,
        "event_kind": 0,
        "xy": [3568, 745],
        "layer": 3,
        "initial_visible": False,
        "image": {
            "atlas_id": 30001,
            "name": "scene_8280101_lid_walk.png",
            "sha256": hashlib.sha256(raw_lid).hexdigest(),
            "generated_strip": {"animation": "lid_walk", "direction_frame_indices": direction_indices},
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 4, 12, 0, 3, 1, 0).hex(),
            "page_flags_hex": "00000000",
            "event_fields": [80, 120, 0, 0, 0, 0, 100],
        },
    }

    actors = [
        # Venue 1: Flying airship deck (ox=58, oy=58, camera [378, 626])
        _npc(200001, 100017700, [378, 610], True),                                 # Nagflar center
        _npc(200002, 200103400, [225, 610], True),                                 # Dwarf left
        _npc(200003, 200103400, [530, 610], True),                                 # Dwarf right
        _npc(200004, 100017800, [440, 505], False),                                # Falma joining at rail
        # Venue 2: Open sky (camera [1364, 626]) — Veritas of the Heavens soaring
        _npc(200005, 100001600, [1364, 565], False, **VERITAS_HEAVENS_FIELDS),     # Veritas of the Heavens
        # Venue 3: Green cliff overlook (camera [2350, 626]) — Melete painting
        _npc(200006, 100017600, [2385, 555], False),                               # Melete at easel
        # Venue 4: Portrait gallery (ox=3016, oy=58; Cid's portrait is centered around x=3515, camera [3515, 760])
        _npc(200007, 100002500, [3460, 745], False),                               # Evan standing before Cid's portrait
        lid_actor,                                                                  # Lid beside Evan
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Flying airship deck
    script.initialize([378, 626])
    script.music("la105_event_grandnavigation.acb")
    for ident in (200001, 200002, 200003):
        script.face(ident, 1, wait=False)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.move(200001, 378, 505, 2)
    script.say(3)
    script.say(4)
    script.face(200001, 0)
    script.say(5)
    script.face(200004, 2, wait=False)
    script.visible(200004, True)
    script.face(200001, 3)
    script.say(6)
    script.say(7)
    script.face(200004, 0)
    script.say(8)
    script.face(200001, 2)
    script.say(9)
    script.face(200001, 0)
    script.say(10)

    # Venue 2: Veritas of the Heavens watching from the clouds
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in (200001, 200002, 200003, 200004):
        script.visible(ident, False)
    script.face(200005, 0, wait=False)
    script.visible(200005, True)
    script.camera(1364, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(45)

    # Venue 3: Melete painting on the green cliff overlook
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200005, False)
    script.face(200006, 0, wait=False)
    script.visible(200006, True)
    script.camera(2350, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(35)
    script.face(200006, 1)
    script.pause(30)

    # Venue 4: Portrait gallery — Evan and Lid before Cid's portrait
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200006, False)
    script.face(200007, 1, wait=False)
    script.face(200010, 1, wait=False)
    script.visible(200007, True)
    script.visible(200010, True)
    script.camera(3515, 760)
    script.music("la201_town_village.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(11)
    script.say(12)
    script.face(200010, 2)
    script.say(13)
    script.face(200007, 3)
    script.say(14)
    script.say(15)
    script.say(16)
    script.say(17)
    script.say(18)
    script.face(200010, 1)
    script.move(200010, 3568, 700, 2)
    script.say(19)
    script.face(200007, 1)
    script.say(20)
    script.face(200010, 0)
    script.say(21)
    script.say(22)
    script.move(200007, 3460, 700, 2)
    script.say(23)
    script.face(200007, 3)
    script.face(200010, 2)
    script.say(24)
    script.say(25)
    script.say(26)
    script.say(27)
    script.say(28)
    script.say(29)
    script.face(200007, 1)
    script.face(200010, 1)
    script.say(30)
    script.window(False, force=True)
    script.pause(30)

    native = {
        "format_version": 1033,
        "map_resource_id": "298281",
        "room_id": 17,
        "start_position": [17, 6, 11],
        "dimensions": [86, 32],
        "camera_origin": [58, 58],
        "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(32) for x in range(86)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 31 verbatim English pages visually transcribed from js6WPdixCmk:5738.625-5878.625.",
            "audio": "Verified PCM (>0.96): la105_event_grandnavigation.acb, la201_town_village.acb.",
            "map": "Shared 298281 room 17 (86x32) holding flying deck, open sky, cliff easel, and reused 8280101 portrait gallery.",
        },
    }
    fields = {
        "actors": [_actor_meta(name, master, source) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": [fdeck_tex, sky_tex, cliff_tex, gallery_tex],
        "animation_assets": {"lid_walk": lid},
        "native": native,
        "status": "Individually authored 31-page Inherited Dreams finale (8280807). Ready for compilation.",
        "authoring_progress": {
            "dialogue": "31 verified English pages transcribed verbatim from js6WPdixCmk:5738.625-5878.625.",
            "background": "Flying deck, open sky, cliff easel, and reused 8280101 portrait gallery in 298281 room 17.",
            "runtime": "Native scene authored; compilation and playback pending.",
        },
    }
    return _commit(r, mission, fields)
