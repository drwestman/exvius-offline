"""Individually authored native story scenes, batch A.

Script master IDs and versions come from the surviving Exvius masters.
Missing filename bindings follow the established SPR6 recreation convention.
Artwork provenance lives with each canonical scene record.
"""
import hashlib
import json
import struct

SCENE_FILES = {
    "7550101": ("397550101", "755010101", 8),
    "7550107": ("397550102", "755010201", 9),
    "7550201": ("397550201", "755020101", 10),
    "7550206": ("397550202", "755020201", 9),
    "7550208": ("397550203", "755020301", 6),
    "7550301": ("397550301", "755030101", 9),
    "7550307": ("397550302", "755030201", 9),
    "7550401": ("397550401", "755040101", 11),
    "7550407": ("397550402", "755040201", 6),
    "7550501": ("397550501", "755050101", 7),
    "7550507": ("397550502", "755050201", 10),
    "7550601": ("397550601", "755060101", 8),
    "7550606": ("397550602", "755060201", 6),
    "7550608": ("397550603", "755060301", 6),
    "7550701": ("397550701", "755070101", 11),
    "7550707": ("397550702", "755070201", 12),
    "7550801": ("397550801", "755080101", 7),
    "7550806": ("397550802", "755080201", 6),
    "7550808": ("397550803", "755080301", 11),
    "7550901": ("397550901", "755090101", 12),
    "7550907": ("397550902", "755090201", 7),
    "7551001": ("397551001", "755100101", 10),
    "7551007": ("397551002", "755100201", 10),
    "7700101": ("397700101", "770010101", 5),
    "7700107": ("397700103", "770010301", 10),
    "7700201": ("397700201", "770020101", 9),
    "7700204": ("397700202", "770020201", 10),
    "7700208": ("397700203", "770020301", 6),
    "7700301": ("397700301", "770030101", 10),
    "7700304": ("397700302", "770030201", 10),
    "7700308": ("397700303", "770030301", 11),
    "7700401": ("397700401", "770040101", 11),
    "7700405": ("397700402", "770040201", 11),
    "7700408": ("397700403", "770040301", 10),
    "7700501": ("397700501", "770050101", 11),
    "7700504": ("397700502", "770050201", 10),
    "7700508": ("397700503", "770050301", 10),
    "7700601": ("397700601", "770060101", 10),
    "7700607": ("397700602", "770060201", 10),
    "7700608": ("397700603", "770060301", 10),
    "7700701": ("397700701", "770070101", 9),
    "7700707": ("397700704", "770070401", 11),
    "7700801": ("397700801", "770080101", 10),
    "7700807": ("397700802", "770080201", 14),
    "7750101": ("397750101", "775010101", 11),
    "7750106": ("397750103", "775010301", 11),
    "7750108": ("397750104", "775010401", 11),
    "7750201": ("397750201", "775020101", 10),
    "7750206": ("397750202", "775020201", 6),
    "7750208": ("397750203", "775020301", 9),
    "7750301": ("397750301", "775030101", 11),
    "7750307": ("397750302", "775030201", 11),
    "7750401": ("397750401", "775040101", 11),
    "7750407": ("397750402", "775040201", 10),
    "7750501": ("397750501", "775050101", 10),
    "7750507": ("397750502", "775050201", 9),
    "7750601": ("397750601", "775060101", 12),
    "7750607": ("397750602", "775060201", 10),
    "7750701": ("397750701", "775070101", 12),
    "7750707": ("397750702", "775070201", 10),
    "7750801": ("397750801", "775080101", 10),
    "7750806": ("397750802", "775080201", 11),
    "7750808": ("397750803", "775080301", 10),
    "7800101": ("397800101", "780010101", 13),
    "7800105": ("397800102", "780010201", 6),
    "7800108": ("397800103", "780010301", 10),
    "7800201": ("397800201", "780020101", 7),
    "7800206": ("397800202", "780020201", 9),
    "7800208": ("397800203", "780020301", 8),
    "7800301": ("397800301", "780030101", 8),
    "7800307": ("397800302", "780030201", 8),
    "7800401": ("397800401", "780040101", 9),
    "7800405": ("397800402", "780040201", 8),
    "7800408": ("397800403", "780040301", 9),
    "7800501": ("397800501", "780050101", 12),
    "7800507": ("397800502", "780050201", 9),
    "7800601": ("397800601", "780060101", 7),
    "7800607": ("397800602", "780060201", 7),
    "7800701": ("397800701", "780070101", 8),
    "7800706": ("397800702", "780070201", 7),
    "7800708": ("397800703", "780070301", 9),
    "7800801": ("397800801", "780080101", 11),
    "7800807": ("397800802", "780080201", 8),
}


def scene_profile(mission):
    if mission == "7550101":
        return {"complete_background": True, "canvas_cells": [22, 40],
                "frames": [23.375, 93.125, 153.875], "reference_seconds": 23.375,
                "dialogue_top": 463, "actor_bounds": [],
                "tracked_npcs": ["100009000", "100009100"]}
    if mission == "7550107":
        return {"canvas_cells": [36, 24], "terrain_sources": []}
    if mission == "7550201":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550206":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550208":
        return {"canvas_cells": [22, 29], "complete_background": True, "terrain_sources": []}
    if mission == "7550301":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550307":
        return {"canvas_cells": [22, 26], "complete_background": True, "terrain_sources": []}
    if mission == "7550401":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550407":
        return {"canvas_cells": [22, 26], "complete_background": True, "terrain_sources": []}
    if mission == "7550501":
        return {"canvas_cells": [29, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550507":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550601":
        return {"canvas_cells": [36, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550606":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550608":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550701":
        return {"canvas_cells": [44, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550707":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550801":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550806":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550808":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7550901":
        return {"canvas_cells": [22, 28], "complete_background": True, "terrain_sources": []}
    if mission == "7550907":
        return {"canvas_cells": [34, 26], "complete_background": True, "terrain_sources": []}
    if mission == "7551001":
        return {"canvas_cells": [22, 28], "complete_background": True, "terrain_sources": []}
    if mission == "7551007":
        return {"canvas_cells": [22, 28], "complete_background": True, "terrain_sources": []}
    if mission == "7700101":
        return {"canvas_cells": [33, 43], "complete_background": True, "terrain_sources": []}
    if mission == "7700107":
        return {"canvas_cells": [33, 43], "complete_background": True, "terrain_sources": []}
    if mission == "7700201":
        return {"canvas_cells": [71, 66], "complete_background": True, "terrain_sources": []}
    if mission == "7700204":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700208":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700301":
        return {"canvas_cells": [22, 27], "complete_background": True, "terrain_sources": []}
    if mission == "7700304":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700308":
        return {"canvas_cells": [32, 25], "complete_background": True, "terrain_sources": []}
    if mission == "7700401":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700405":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700408":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700501":
        return {"canvas_cells": [22, 25], "complete_background": True, "terrain_sources": []}
    if mission == "7700504":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700508":
        return {"canvas_cells": [38, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700601":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700607":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700608":
        return {"canvas_cells": [22, 24], "complete_background": True, "terrain_sources": []}
    if mission == "7700701":
        return {"canvas_cells": [33, 43], "complete_background": True, "terrain_sources": []}
    if mission == "7700707":
        return {"canvas_cells": [33, 43], "complete_background": True, "terrain_sources": []}
    if mission == "7700801":
        return {"canvas_cells": [31, 36], "complete_background": True, "terrain_sources": []}
    if mission == "7700807":
        return {"canvas_cells": [48, 36], "complete_background": True, "terrain_sources": []}
    return None


def native_scene(value, mission):
    if mission == "7550101":
        return native_origin_of_stealth(value)
    if mission == "7550107":
        return native_ninja_into_darkness(value)
    if mission == "7550201":
        return native_warriors_lineage(value)
    if mission == "7550206":
        return native_unsettling_meeting(value)
    if mission == "7550208":
        return native_you_are_not_bad(value)
    if mission == "7550301":
        return native_memories_of_mother(value)
    if mission == "7550307":
        return native_ruins_of_darkness(value)
    if mission == "7550401":
        return native_surprise_attack(value)
    if mission == "7550407":
        return native_surrender(value)
    if mission == "7550501":
        return native_looking_back(value)
    if mission == "7550507":
        return native_failing_ones_heart(value)
    if mission == "7550601":
        return native_eager_wishes(value)
    if mission == "7550606":
        return native_thinking_of_mother(value)
    if mission == "7550608":
        return native_warriors_morality(value)
    if mission == "7550701":
        return native_modern_day_stealth(value)
    if mission == "7550707":
        return native_time_for_the_ninja(value)
    if mission == "7550801":
        return native_for_our_ancestors(value)
    if mission == "7550806":
        return native_state_of_ninjutsu(value)
    if mission == "7550808":
        return native_after_months_and_years(value)
    if mission == "7550901":
        return native_the_secret(value)
    if mission == "7550907":
        return native_sad_side_of_lineage(value)
    if mission == "7551001":
        return native_truth_of_the_past(value)
    if mission == "7551007":
        return native_beyond_dreams(value)
    if mission == "7700101":
        return native_day_of_the_coronation(value)
    if mission == "7700107":
        return native_the_sly_aristocrat(value)
    if mission == "7700201":
        return native_captain_of_the_guard(value)
    if mission == "7700204":
        return native_the_go_getter_assassin(value)
    if mission == "7700208":
        return native_the_nameless_village(value)
    if mission == "7700301":
        return native_ore_hunter(value)
    if mission == "7700304":
        return native_cavern_depths(value)
    if mission == "7700308":
        return native_locked_off_path(value)
    if mission == "7700401":
        return native_fleeting_discomfort(value)
    if mission == "7700405":
        return native_targeted_village(value)
    if mission == "7700408":
        return native_rescue_for_shera(value)
    if mission == "7700501":
        return native_disbelieving_amelia(value)
    if mission == "7700504":
        return native_ozettas_sensation(value)
    if mission == "7700508":
        return native_escape(value)
    if mission == "7700601":
        return native_soaked_in_doubt(value)
    if mission == "7700607":
        return native_meetup(value)
    if mission == "7700608":
        return native_the_night_before(value)
    if mission == "7700801":
        return native_proceed_and_support(value)
    if mission == "7700807":
        return native_behind_brother(value)
    return False

def _original_actor(name, npc):
    actor = {"name": name, "npc_id": str(npc), "npc_asset": f"npc{npc}.png",
            "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={npc}",
                           f"data/text_decoded/F_TEXT_NPC_NAME.ndjson:MST_NPC_NAME_{npc}"]}
    if str(npc) in ("100009610", "100009620"):
        actor["native_sprite_frames"] = {"width": 80, "height": 80, "sheet_dimensions": [400, 640], "columns": 5,
            "reader_evidence": "build/release/beta/r55/scene-755-large-npc-frame-correction.json",
            "preserved": "Original NPC master, full sheet, collision fields, display scale and existing animation pattern/timing."}
    return actor


def native_origin_of_stealth(value):
    """Roof, two native ninja, source-owned poses, scroll and mountain finale."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550101"
    sx, sy = 1.515, 1.315
    x_origin, y_origin = 492, 58 + 717.7 * sy
    def xy(x, y, camera_shift=0):
        return [round(x_origin+x*sx), round(y_origin+(y-camera_shift)*sy)]
    path = r.ROOT/"data/events/art/7550101-rooftop-background.png"
    generation_report = "build/release/beta/r55/scene-7550101-generated-art.json"
    generation = json.loads((r.ROOT/generation_report).read_text(encoding="utf8"))
    if generation["status"] != "complete_camera_coverage_composite_inspected":
        raise ValueError("The complete rooftop and mountain source is not ready")
    texture_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
                  "recording": "-XvYbAP2kU4:0.375-169.875",
                  "generation": "Codex CLI native image_gen.imagegen, complete static background; registered original reference restores lower camera coverage.",
                  "generation_report": generation_report,
                  "limitations": "Generated mountain contours and architectural details differ from the source; recorded lower facade is softer. No claim of recovered original artwork."}
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7550101-poses.json").read_text())
    title = json.loads((r.ROOT/"build/release/beta/r55/scene-7550101-title-source.json").read_text())
    for asset in [*assets, title]:
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("A source-owned complete graphic changed")
    actor_rows = [_original_actor("Yuri", 100009000), _original_actor("Ohga", 100009100),
                  _original_actor("Ayaka", 100005300)]
    lines = [
        (9.0, 100005300, "???", "Hey, Yuri! Are you goofing off again!? Stop hiding and come out!"),
        (23.375, 100009000, "Yuri", "Hmph. Ninja training in this day and age? Who has the motivation for outdated stuff like that?"),
        (38.375, 100009100, "???", "The one and only ninja in this country, fooling around on the streets... What a wonderful name you're making for yourself."),
        (46.25, 100009000, "Yuri", "That's priceless, coming from I-regularly-run-away-from-home Ohga, himself!"),
        (53.5, 100009100, "Ohga", "'Course! That's why they call me the feudal weirdo."),
        (56.5, 100009000, "Yuri", "More like a delinquent."),
        (61.25, 100009100, "Ohga", "Why don't you speak for yourself, huh?"),
        (66.5, 100009100, "Ohga", "Anyway! What're we doing today? Wanna go grab some grub?"),
        (76.625, 100009000, "Yuri", "Actually, I was rummaging through the storeroom the other day and came across this really crazy scroll..."),
        (87.375, 100009100, "Ohga", "Let me see... \"The Art of Summoning\"... ? \"Dark Ninja, Miyuki\"?"),
        (93.125, 100009000, "Yuri", "I heard this Miyuki person was a really strong ninja!"),
        (102.0, 100009100, "Ohga", "So if you use that \"summoning\" skill, you'll be able to meet her?"),
        (107.125, 100009000, "Yuri", "Exactly. And so I was thinking..."),
        (111.125, 100009100, "Ohga", "... Scheming, you mean."),
        (119.625, 100009000, "Yuri", "...Why should I work so hard to become a ninja? I'll just make this Miyuki person fight on my behalf!"),
        (126.5, 100009100, "Ohga", "Can you, though? You've not been doing any training at all."),
        (133.5, 100009000, "Yuri", "Oh, don't you worry. After all, I'm a genius!"),
        (138.5, 100009000, "Yuri", "Apparently, the bamboo grove is the best place to use this skill."),
        (145.5, 100009000, "Yuri", "And that means we're gonna hang out at the bamboo grove today!"),
        (153.875, 100009100, "Ohga", "Oh well. Guess I'll just tag along.")]
    dialogue = [{"evidence_seconds": t, "actor_npc_id": str(npc), "display_name": name, "text": text}
                for t, npc, name, text in lines]
    native_actors = [{"event_id": 200001, "npc_id": 100009000, "xy": xy(130, 229, 130.46)},
                     {"event_id": 200002, "npc_id": 100009100, "xy": xy(204, -82, 130.46)}]
    graphics = {}
    for index, asset in enumerate(assets):
        ident = 200003+index
        shift = 0 if asset["name"] == "lying-yuri" else 130.46
        coords = xy(asset["bounds_source"][0], asset["bounds_source"][1], shift)
        native_actors.append({"event_id": ident, "event_kind": 0, "xy": coords,
            "image": {"atlas_id": 30003+index, "name": "scene_7550101_"+asset["name"]+".png",
                      "source": asset["path"], "sha256": asset["sha256"],
                      "event_fields": [*asset["dimensions"], 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(),
                      "page_flags_hex": "00000000"}})
        graphics[asset["name"]] = ident
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([812, round(y_origin+568)])
    script.music("la214_la2_a006_town_F.acb")
    script.visible(200001, False)
    script.visible(200002, False)
    for ident in graphics.values():
        script.visible(ident, ident == graphics["lying-yuri"])
    script.say(0)
    script.say(1)
    script.camera(812, round(y_origin-130.46*sy+568), 4, wait=False)
    script.visible(200002, True)
    script.face(200002, 0)
    script.move(200002, *xy(204, 229, 130.46), 4)
    script.face(200002, 2)
    for index in range(2, 8):
        script.say(index)
    script.visible(graphics["lying-yuri"], False)
    script.visible(200001, True)
    script.face(200001, 3)
    script.move(200001, *xy(130, 121, 130.46), 2)
    script.move(200001, *xy(167, 99, 130.46), 4)
    script.face(200001, 0)
    script.visible(200001, False)
    script.visible(graphics["sitting-yuri"], True)
    script.visible(graphics["falling-scroll"], True)
    script.say(8)
    script.face(200002, 3)
    script.move(200002, *xy(204, 142, 130.46), 3)
    script.visible(graphics["falling-scroll"], False)
    script.visible(graphics["yellow-scroll"], True)
    script.visible(200002, False)
    script.visible(graphics["reading-ohga"], True)
    script.say(9)
    script.visible(graphics["sitting-yuri"], False)
    script.visible(200001, True)
    script.say(10)
    script.visible(graphics["reading-ohga"], False)
    script.visible(200002, True)
    script.face(200002, 3)
    script.say(11)
    for index in range(12, 19):
        if index in (12, 16):
            script.face(200001, 0)
        elif index in (13, 15):
            script.face(200002, 2)
        script.say(index)
    script.face(200001, 3)
    script.move(200001, *xy(167, -430, 130.46), 12, wait=False)
    script.pause(48)
    script.visible(200001, False)
    script.visible(graphics["yellow-scroll"], False)
    script.say(19)
    script.window(False, force=True)
    # This is source-matched vertical displacement using the verified native
    # move reader. It does not claim a separate native jump-height opcode.
    script.face(200002, 3)
    script.camera(812, 626, 6, wait=False)
    script.move(200002, *xy(204, -36, 717.7), 8, wait=False)
    script.pause(144)
    script.visible(200002, False)
    script.add(121, r.native_string("event_title_755.png")+struct.pack(">i", 180), wait=True)
    width, height = 22, 40
    bounds = [492, 58, 1132, 1778]
    objects = [{"name": "complete rooftop, mountain and sky backdrop", "texture": texture_hash,
                "provenance": provenance,
                "parts": [{"rectangle": [0, 0, 640, 1720], "translation": [492, 58],
                           "scale_percent": 100, "layer": 1}]}]
    projection = {"origin_native": [x_origin, y_origin], "native_grid": [[sx, 0, 0], [sy, 0, 0]],
                  "canvas_cells": [width, height], "reference_seconds": 23.375,
                  "translations_to_frame_128": [[23.375, 0, 0], [93.125, 0, -130.46], [161, 0, -717.7]],
                  "source_viewport": [1080, 1440], "normalized_viewport": [410, 720],
                  "measured_source_native_viewport_height": 946.8,
                  "method": "Original Ohga pose4 fit sets independent native coordinate scales1.515 and1.315. SIFT registration sets conversation and finale camera displacements. Standard native camera target retains the proven320,568 offset."}
    native = {"format_version": 1033, "room_id": 0, "start_position": [0, 14, 27],
              "camera_origin": [x_origin, y_origin], "camera_target": [812, round(y_origin+568)],
              "dimensions": [width, height], "terrain": [{"xy": [x, y], "layers": [None]*5}
                for y in range(height) for x in range(width)], "objects": objects,
              "actors": native_actors, **script.finish(),
              "title_asset": {"path": title["path"], "name": "event_title_755.png", "sha256": title["sha256"],
                              "provenance": {"source": "-XvYbAP2kU4:165", "method": title["method"]}},
              "provenance": {"source": "-XvYbAP2kU4:0.375-169.875", "scenery": provenance,
                  "dialogue": "20 complete English panels manually checked against retained source contact. Preserve the two opening ??? labels and later name reveal.",
                  "actors": "Original complete Yuri and Ohga sheets. Source-owned lying Yuri, seated Yuri and reading Ohga preserve special poses, with complete shadows and adjacent alpha pixels. False template fits on roof texture are retained as diagnostic evidence and not used as positions.",
                  "staging": "Ayaka calls from offscreen. Camera reveals Ohga's north entrance. Yuri rises and hops onto the roof, sits, drops the scroll, and rises again while Ohga crouches to read it. Yuri leaves first. Ohga then ascends with the final mountain/sky pan and native title.",
                  "timing": "Authored motion speeds preserve observed ordering; the displacement reader is not represented as recovered jump bytecode. Dialogue dwell times do not become movement durations.",
                  "music": "Existing resource400214, la214_la2_a006_town_F.acb, untouched working bank.",
                  "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion. No engine edits."}}
    fields = {"actors": actor_rows, "dialogue": dialogue, "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(),
                  "name": "scene_7550101_background.png", "sha256": texture_hash, "provenance": provenance}],
              "backdrop": {"texture_name": "scene_7550101_background.png", "bounds_native": bounds, "provenance": provenance},
              "native": native,
              "status": "Individually authored native rooftop scene with20 source-checked English panels, original NPCs, complete source poses, scroll, camera coverage and title. Compilation, staging, headless and phone playback pending.",
              "authoring_progress": {"dialogue": "20 complete original English panels checked.",
                   "background": "Complete generated rooftop and mountain/sky source, with recorded lower coverage. Provenance and limits retained.",
                   "poses": "Five exact complete foreground objects extracted with2D ownership, no sheet slicing.",
                   "runtime": "Native source authored. Root compiler/stager and completed-set playback pending."}}
    report = {"scene": mission, "source": "-XvYbAP2kU4", "background_source": {"bounds_native": bounds,
              "projection": projection, "report": generation_report},
              "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                               recorded_background_texture=texture_hash),
              "authoring": {"dialogue_pages": len(dialogue), "native_commands": len(script.commands),
                            "source_pose_report": "build/release/beta/r55/scene-7550101-poses.json",
                            "actor_report": "build/release/beta/r55/scene-7550101-actor-source.json"}}
    r.work_report(mission).write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True


def native_modern_day_stealth(value):
    """Historical river bridge, modern return and the original ghost's measured fade."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550701"
    lines = [
        (2107.0, "Hayate", "...We have gone far enough. We should safe here."),
        (2111.5, "Kaede", "Yes... I do agree."),
        (2121.0, "Hayate", "I... intend to comply with my mother's last wish to impart my ninja skills to the next generation."),
        (2126.5, "Hayate", "Lady Kaede, please make your way to a safe place..."),
        (2133.5, "Kaede", "No... Please allow me to stay by your side."),
        (2140.125, "Kaede", "Not as a mistress you must serve, but as someone... who wishes to watch over and protect you."),
        (2154.0, "Yuri", "And... I'm a descendant of the child that was born to Hayate and Kaede...?"),
        (2166.5, "Miyuki", "...I see shadows of them in you. Shadows of my mistress...and brother..."),
        (2175.75, "Miyuki", "You are...connected to my clan. So, please..."),
        (2181.75, "Ohga", "Whoa, she's disappearing!"),
        (2189.5, "Yuri", "Oh no! The summoning gave out..."),
        (2194.75, "Ohga", "See? You do lack training, that's why!"),
        (2207.125, "Ohga", "...Though, that was more intense than I expected. I mean, I've heard stories about samurai and ninjas almost dying out because of a past civil war, but..."),
        (2218.0, "Yuri", "I won't accept this. An excellent ninja like that doesn't deserve to be sad forever!"),
        (2223.875, "Yuri", "I'll summon her again and let Miyuki meet her family!"),
        (2230.0, "Yuri", 'I\'ll make them say "Thank you" and "Sorry" to each other properly!'),
        (2236.125, "Ohga", "With your current ability, you've got your hands full just summoning Miyuki, though"),
        (2246.0, "Yuri", "Ugh... I'll do something about it! Do you have any ideas?"),
        (2255.5, "Ohga", "Why're you asking me!?"),
        (2261.5, "Ohga", "I don't know... how about using crystals like the other countries do?"),
        (2277.5, "Ohga", "I've heard that crystals are packed with the feelings and memories of people, and they have the ability to generate apparitions... or something."),
        (2283.75, "Yuri", "Very good! Let's go get our hands on a crystal or two, then!"),
        (2294.0, "Ohga", 'Whoa now, are you serious? If you steal in Pharm, you\'ll be caught before you can even say "got it!"'),
        (2301.875, "Yuri", "Hee hee... Don't worry. I've got a plan!")]
    ids = {"Hayate": 100009400, "Kaede": 100009600, "Yuri": 100009000, "Ohga": 100009100, "Miyuki": 100009200}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    pan = 111.4118
    def bridge(x, y, initial=False):
        return [round(58+(x+(pan if initial else 0))*1.515), round(58+y*1.315)]
    def bamboo(x, y):
        return [round(1116+(330.02+x)*1.515), round(58+y*1.315)]
    textures, objects = [], []
    for label, relative, size, origin, report in [
        ("river_bridge", "data/events/art/7550701-river-bridge-background.png", [808, 1136], [58, 58], "build/release/beta/r55/scene-7550701-bridge-generated-art.json"),
        ("bamboo", "data/events/art/7550107-bamboo-background.png", [1140, 1136], [1116, 58], "build/release/beta/r55/scene-7550107-bamboo-generated-art.json")]:
        path = r.ROOT/relative
        json.loads((r.ROOT/report).read_text(encoding="utf8"))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "-XvYbAP2kU4:2095-2304.625",
            "generation_report": report, "camera": "Bridge pans111.4118source pixels west,0Y,61landmark inliers. Bamboo matches the prior290.875venue with1098inliers and remains fixed through2303with1113inliers.",
            "coverage": "Bridge initial full source621x947 at native x169 and later source621x609 atx0, plus explicit unobserved margins. Bamboo uses the whole accepted1140x1136panorama at the original330.02source-pixel camera offset.",
            "limitations": "Generated terrain/removal fills and river-light normalization remain explicit adaptations. Separate factual reports retain actual calls, margin corrections and texture differences. Native viewing pending."}
        textures.append({"path": relative, "name": f"scene_7550701_{label}.png", "sha256": digest, "provenance": provenance})
        objects.append({"name": "complete "+label+" venue", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, *size], "translation": origin, "scale_percent": 100, "layer": 1}]})
    ghost = json.loads((r.ROOT/"build/release/beta/r55/scene-7550107-ghost-source.json").read_text(encoding="utf8"))
    if hashlib.sha256((r.ROOT/ghost["path"]).read_bytes()).hexdigest() != ghost["sha256"]:
        raise ValueError("The original whole apparition changed")
    actors = [{"event_id": 200001, "npc_id": 100009400, "xy": bridge(212, 294, True)},
        {"event_id": 200002, "npc_id": 100009600, "xy": bridge(249, 251, True)},
        {"event_id": 200003, "npc_id": 100009620, "xy": bridge(286, 251, True), "event_fields": [80, 80, 23, 52, 58, 58, 186]},
        {"event_id": 200004, "npc_id": 100009000, "xy": bamboo(185, 176)},
        {"event_id": 200005, "npc_id": 100009100, "xy": bamboo(167, 241)},
        {"event_id": 200006, "event_kind": 0, "xy": bamboo(*ghost["bounds_source"][:2]),
         "image": {"atlas_id": 30006, "name": "scene_7550701_summoned_miyuki.png", "source": ghost["path"], "sha256": ghost["sha256"],
            "event_fields": [*ghost["dimensions"], 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}}]
    fade = json.loads((r.ROOT/"build/release/beta/r55/scene-7550701-fade-ownership.json").read_text(encoding="utf8"))
    frames = r.generated_animation_frames(fade)
    if [hashlib.sha256(f).hexdigest() for f in frames] != fade["native_frame_sha256"]:
        raise ValueError("The complete source apparition fade changed")
    origin = bamboo(*ghost["bounds_source"][:2])
    shift = [a-b for a, b in zip(fade["original_ground_pivot"], fade["target_pivot"])]
    for i in range(8):
        actors.append({"event_id": 200020+i, "event_kind": 0, "xy": [origin[0]+shift[0], origin[1]+shift[1]],
            "image": {"atlas_id": 30020+i, "name": f"scene_7550701_fade_{i}.png", "generated_frame": {"animation": "miyuki_fade", "index": i},
                "sha256": fade["native_frame_sha256"][i], "event_fields": [*fade["frame_size"], 0, 0, 0, 0, 100],
                "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([round(378+pan*1.515), 626])
    script.window(False, force=True)
    script.add(87)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.visible(200004, False)
    script.visible(200005, False)
    for ident in (200001, 200002, 200003):
        script.face(ident, 2, wait=False)
    script.move(200003, *bridge(241, 251, True), 2, wait=False)
    script.move(200002, *bridge(204, 251, True), 2, wait=False)
    script.move(200001, *bridge(130, 294, True), 2)
    script.face(200001, 1)
    script.window(True)
    for index in range(6):
        if index == 2:
            script.music("la305_dungeon_grass1.acb")
        elif index == 4:
            script.face(200001, 2)
            script.camera(378, 626, 1, wait=False)
            script.move(200001, *bridge(130, 294), 1)
            script.move(200002, *bridge(241, 251), 1)
        elif index == 5:
            script.face(200001, 1)
        script.say(index)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.add(111, struct.pack(">i", 1102))
    for ident in (200001, 200002, 200003):
        script.visible(ident, False)
    for ident in (200004, 200005, 200006):
        script.visible(ident, True)
    script.camera(1936, 626)
    script.face(200004, 1, wait=False)
    script.face(200005, 1)
    script.music("la104_event_wrongness.acb")
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    for index in range(6, 9):
        script.say(index)
    script.say(9, wait=False)
    script.visible(200006, False)
    for i in range(8):
        if i:
            script.visible(200019+i, False)
        script.visible(200020+i, True)
        script.pause(15)
    script.visible(200027, False)
    script.add(1)
    script.music("la305_dungeon_grass1.acb")
    script.face(200004, 0, wait=False)
    script.face(200005, 3)
    for index in range(10, 24):
        if index == 21:
            script.face(200004, 3)
            script.move(200004, *bamboo(185, 198), 1)
        elif index == 23:
            script.face(200004, 0)
        script.say(index)
    width, height = 44, 24
    native = {"format_version": 1033, "room_id": 10, "start_position": [10, 9, 10], "dimensions": [width, height],
        "camera_origin": [round(58+pan*1.515), 58], "camera_target": [round(378+pan*1.515), 626], "map_resource_id": "297551", "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:2095-2304.625", "dialogue": "24 checked original English panels. Raw1080px source verifies original missing be in We should safe here and no terminal punctuation after though; preserve source wording instead of silently editing it. Miyuki's two present-day pages are visible in the actual footage and restored despite omission from the earlier observed_cast plan.",
            "cast": "Original Hayate400, Kaede600 on foot, separate Chocobo620, Yuri000 and Ohga100. Kaede/bird never become a rider here. Original80x80/five-column bird, unchanged186scale/collision/animation settings. Initial walking bird is partly occluded by Kaede, so bounded original full-pose11 fit286,251(34.77error) replaces false unrestricted bridge/water matches; later still pose241,251 confirms its trailing37px baseline.",
            "bridge": "Initial observed2100westward entry to2107stops: Hayate212,294->130,294, Kaede249,251->204,251, bird286,251->241,251. Later native camera pans111.4118source pixels west as Hayate takes that same westward distance; Kaede follows74.4118source pixels and the bird stays by the shore. Original NPC scale and source landing positions retained.",
            "modern": "1098-inlier actual comparison to prior290.875bamboo allows whole accepted panorama reuse at its330.02source-pixel offset. Yuri185,176 and Ohga167,241 face the original source ghost, then turn toward each other once she disappears. Yuri's measured22px southward backward step and north-facing response precede her final south-facing plan.",
            "fade": "One complete8-frame native imagegen call, followed by explicitly authorized exact whole-source RGB integration when generated opacity failed. Entire original ghost identity, hair/ribbon/boots and pixel scale remain. Source-alpha decay2177.4-2179.5 sampled into8phases over120native ticks, all complete2D component groups owned, no row/grid/gap cuts and no guessed actor-opacity opcode.",
            "effect": "Original5111001sunbeam/anime only in the historical field. Pinned opcode111dispatch1fcc33c reads oneint and calls MapEffectList.stopSSbpEffec;1fd5be8filters category11and matching type1102 before setEnable(false). Explicit111/1102stops it under white before unlit modern bamboo. Opcode86is resetFieldBgm and is not used for effect removal.",
            "music": "Silent original-bank PCM: opening2108quiet, grass305at2138correlation0.815/start2112.825625 before future-generation speech; wrongness104at2155correlation0.809/start2149.33275 for modern apparition; grass305at2208/2284correlation0.834/0.798 with cue restart2186.32625 after disappearance and normal looping. Source evidence scene-7550701-music-source.json, no playback or bank edits.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion; no engine changes."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [("Hayate", 100009400), ("Kaede", 100009600),
        ("Chocobo (Kaede)", 100009620), ("Yuri", 100009000), ("Ohga", 100009100), ("Miyuki", 100009200)]],
        "authored_textures": textures, "backdrop": {"texture_name": "scene_7550701_river_bridge.png", "bounds_native": [58, 58, 866, 1194], "provenance": textures[0]["provenance"]},
        "animation_assets": {"miyuki_fade": fade}, "native": native,
        "status": "Individually authored native Modern Day Stealth with24 checked English panels, measured river-bridge entry/westward pan, historical-to-modern return, original whole ghost and measured8-phase fade, complete source cast and source music cues. Root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "All24 complete source-checked English panels, source typos/punctuation preserved.", "background": "Complete river bridge panorama and registered whole prior bamboo venue.",
            "motion": "Original walking entries, quiet westward camera, following Kaede, original ghost decay and Yuri's measured turn/backstep.", "runtime": "Native source ready for root compilation/staging. No test/playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "reference_seconds": 2133.5, "translations_to_frame_128": [[2107, pan, 0], [2133.5, 0, 0]], "modern_background_origin": [1116, 58], "modern_camera_offset": [330.02, 0]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 866, 1194], "projection": projection, "generation_report": "build/release/beta/r55/scene-7550701-bridge-generated-art.json"},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_textures=[t["sha256"] for t in textures]),
        "camera_evidence": "build/release/beta/r55/scene-7550701-camera-source.json", "actor_evidence": "build/release/beta/r55/scene-7550701-actor-source.json",
        "fade_evidence": ["build/release/beta/r55/scene-7550701-fade-generated.json", "build/release/beta/r55/scene-7550701-apparition-alpha-source.json"],
        "music_evidence": "build/release/beta/r55/scene-7550701-music-source.json", "dialogue_native_evidence": ["Temporary/story-scene-planning/7550701-dialogue-native-2107.png", "Temporary/story-scene-planning/7550701-dialogue-native-2236.125.png"],
        "dialogue_pages": 24, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True


def native_warriors_morality(value):
    """Both original event resources, source family farewell and actual black narration."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550608"
    path = r.ROOT/"data/events/art/7550608-desert-farewell-background.png"
    report_path = "build/release/beta/r55/scene-7550608-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    extension = dict(next(s for s in value["scenes"] if s["mission_id"] == "7550407")["native"]["existing_map_extension"])
    fallen_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7550608-fallen-source.json").read_text(encoding="utf8"))
    fallen = fallen_report["original_asset"]
    if hashlib.sha256((r.ROOT/fallen["path"]).read_bytes()).hexdigest() != fallen["sha256"]:
        raise ValueError("The complete source-owned fallen Miyuki changed")
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:1919-2055", "generation_report": report_path,
        "coverage": "Full2053 closed-window source world covers621x947 native pixels.19px right/189px lower are generated continuation. Source bottom grass peninsula/sand bend and low cliff are retained, rather than earlier unrecorded geography.",
        "camera": "550 masked terrain/landmark inliers prove fixed1925.5-2053 camera. Same venue as7550606 but camera is94.484px farther NORTH,278inliers; this scene uses its actual full view.",
        "light": "Neutral diffuse landscape under original common5111001 sunbeam/anime, keeping fixed cactus/rock/cliff shading.",
        "limitations": "Generated removal fills/margins and light normalization can differ in texture, with factual defects retained in the art report. Actual native/phone viewing pending."}
    lines = [
        (1925.5, "Hayate", "Miyuki!"),
        (1931.125, "Kaede", "Hayate. I'm sorry, but Miyuki is already..."),
        (1934.5, "Hayate", "Oh..."),
        (1941.875, "Chizuru", "My incompetence...has cost the lives of my daughter and husband..."),
        (1949.375, "Hayate", "It wasn't your fault, mother! It was mine! If only I hadn't shunned Miyuki to begin with...!"),
        (1957.25, "Chizuru", "Lady Kaede. I am a samurai, and we samurai have our way of taking responsibility."),
        (1962.875, "Kaede", "I had a faint idea you might say that... Are you certain your resolve will not waver..."),
        (1972.25, "Chizuru", "... Absolutely certain, for this entire episode was the result of my unworthiness as a parent."),
        (1980.125, "Chizuru", "In order to take responsibility for my daughter's betrayal, I shall end my own life in ritual suicide."),
        (1989.0, "Hayate", "What!? You can't... What will I do if I lose you too, Mother!?"),
        (1996.375, "Chizuru", "Have you no shame, Hayate! Are you not going to grant your mother her final request?"),
        (2003.125, "Chizuru", "Hayate. You are the last successor to the way of the ninja."),
        (2015.625, "Chizuru", "Hone your skills and devote yourself to nurturing the future generation. That will serve as a proper memorial for our family."),
        (2019.125, "Hayate", "No... But, I..."),
        (2024.625, "Chizuru", "If you understand what that means, assist in my execution with the sword I have trained you with."),
        (2034.625, "Kaede", "That is...too cruel!"),
        (2043.625, "Chizuru", "It's not as though I can ask Lady Kaede to do the deed instead now, can I? Come, Hayate, steel yourself!"),
        (2048.25, "Hayate", "Gah... Mother..."),
        (2071.0, "Hayate", "(Right there and then, mother committed ritual suicide, and I delivered the final blow.)"),
        (2077.75, "Hayate", "(In the end... I lost everything...)"),
        (2089.0, "Hayate", "(After that, we lost the battle as well, and I escaped to a small village with only Lady Kaede.)")]
    ids = {"Hayate": 100009400, "Kaede": 100009600, "Chizuru": 100009300}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    actors = [{"event_id": 200001, "npc_id": 100009400, "xy": xy(111, 258)},
        {"event_id": 200002, "npc_id": 100009600, "xy": xy(167, 193)},
        {"event_id": 200003, "npc_id": 100009300, "xy": xy(241, 237)},
        {"event_id": 200004, "npc_id": 100009620, "xy": xy(166, 106), "event_fields": [80, 80, 23, 52, 58, 58, 186]},
        {"event_id": 200005, "event_kind": 0, "xy": xy(*fallen_report["matched_source_xy"]),
         "image": {"atlas_id": 30005, "name": "scene_7550608_fallen_miyuki.png", "source": fallen["path"], "sha256": fallen["sha256"],
            "event_fields": [*fallen["dimensions"], 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.add(87)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.visible(200005, True)
    script.face(200001, 1, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2, wait=False)
    script.face(200004, 0)
    for index in range(18):
        if index == 3:
            script.face(200002, 1)
        elif index == 4:
            script.move(200001, *xy(148, 280), 1, vertical_first=True)
        elif index == 9:
            script.move(200001, *xy(167, 280), 1)
        elif index == 10:
            script.move(200003, *xy(204, 280), 1, vertical_first=True)
            script.face(200003, 2, wait=False)
            script.face(200002, 0)
        elif index == 11:
            script.music("la106_event_bonds.acb")
        elif index == 15:
            script.move(200002, *xy(204, 193), 1)
            script.face(200002, 0)
        script.say(index)
    script.window(False, force=True)
    script.pause(120)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.add(87)
    script.add(119, struct.pack(">4i", 1, 9, 6, 10))
    narration = r.SceneScript(cinema_continuous=True)
    narration.initialize([378, 626])
    narration.add(87)
    for index in range(18, 21):
        narration.say(index)
    width, height = 22, 24
    black = {"format_version": 1033, "script_binding": ["397550604", "755060401", r.resource_versions()["397550604"]],
        "map_resource_id": "297551", "room_id": 9, "start_position": [9, 6, 10], "dimensions": [width, height],
        "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": [], "actors": [],
        **narration.finish(), "provenance": {"source": "-XvYbAP2kU4:2056-2094.75",
            "presentation": "Exact source black world with normal Hayate narration window and three complete parenthesized English pages. No visible characters, terrain, ritual, fall or strike is present in these source frames.",
            "script": "Retain second authoritative Exvius script397550604, exact surviving version10 and explicit authored SPR6 binding755060401. This is a real continued scene part, not an unused resource.",
            "music": "Source2072/2087 is quiet low-level noise without a music-bank match. Native op87 stops prior BGM; no invented replacement cue. Original bank bytes preserved.",
            "completion": "Only this final original-script part uses the standard op24/op67/op4/op92 completion after narration."}}
    objects = [{"name": "complete recorded desert family farewell", "texture": digest, "provenance": provenance,
        "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 29, "start_position": [29, 6, 10], "dimensions": [width, height],
        "camera_origin": [58, 58], "camera_target": [378, 626], "map_resource_id": "271108", "existing_map_extension": extension,
        "common_resource_ids": ["5111001"], "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, "commands": script.commands, "label_command_indices": [],
        "handoff_command_index": len(script.commands)-1, "additional_event_parts": [black],
        "provenance": {"source": "-XvYbAP2kU4:1919-2094.75", "dialogue": "21 complete original English pages;18 at the farewell and three parenthesized Hayate narration pages on black.",
            "map": "Extend authoritative271108 with only room29, identical original-base metadata to already authored27/28. Second original event continues in legitimate black297551 room9. Original bindings/member/room bytes preserved.",
            "cast": "Original Hayate400, Kaede600, Chizuru300 and separate Chocobo620. Existing whole source fallen Miyuki from7550501 matches this footage at9.305RGBerror/source175,286, preserving the exact complete owned body and its alpha without inventing a new death pose.",
            "movement": "Source registered original actor fits8-26RGBerror. Hayate approaches first111,258 to148,280, then167,280. Chizuru moves241,237 to204,280 to address him. Kaede turns between them and steps east167,193 to204,193 for her objection. Both women remain standing through the last closed-window2053view.",
            "camera": provenance["camera"], "scenery": provenance,
            "ritual": "Dense actual2053/2056/2059/2063frames supersede the written plan's proposed visible action. Family is still standing at2053, followed by black. Ritual and final blow occur solely in the original narration; no invented ritual animation, Chizuru fall, weapon spectacle or body is added.",
            "music": "Silent original-PCM correlation: la106_event_bonds0.69263 at2015/offset13.017625 and0.70848 at2052/offset50.017625 give source cue start2001.982375, before the last-successor line11. Opening1932 and black2072/2087 have no matching cue. Start with original op87stop, play matched bonds atline11, stop at black handoff. No bank changes or system playback.",
            "handoff": "Original op119 progress1,room9,x6,y10 enters the existing explicit271108/397550603 then297551/397550604 phase contract. Only second part completes; preserve both authoritative script masters and versions."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [("Hayate", 100009400), ("Kaede", 100009600),
        ("Chizuru", 100009300), ("Chocobo (Kaede)", 100009620), ("Miyuki", 100009200)]],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550608_desert_farewell.png", "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550608_desert_farewell.png", "bounds_native": [58, 58, 698, 1194], "provenance": provenance}, "native": native,
        "status": "Individually authored native The Warrior's Morality with21 checked English pages, both original script resources, exact standing farewell/fallen Miyuki, source cue entrance and actual black narration. Root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "All21 complete source-checked English pages, including all three narrated aftermath pages.",
            "background": "Full-source family clearing and genuine source black narration, original actor positions retained.",
            "parts": "603room29 hands off through original119 to604room9; only narration completes.",
            "runtime": "Both native parts ready for root compilation/staging. No test/playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "reference_seconds": 1925.5, "translations_to_frame_128": [[1925.5, 0, 0], [2053, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection, "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest),
        "existing_map_extension": extension, "event_parts": [{"script": "397550603", "map": "271108", "room": 29}, {"script": "397550604", "version": 10, "map": "297551", "room": 9}],
        "camera_evidence": "build/release/beta/r55/scene-7550608-camera-source.json", "actor_evidence": "build/release/beta/r55/scene-7550608-actor-source.json",
        "fallen_evidence": "build/release/beta/r55/scene-7550608-fallen-source.json", "music_evidence": "build/release/beta/r55/scene-7550608-music-source.json",
        "ritual_boundary_evidence": "Temporary/story-scene-planning/-XvYbAP2kU4-warrior-morality.jpg", "dialogue_pages": 21, "commands": [len(script.commands), len(narration.commands)]}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True


def native_thinking_of_mother(value):
    """The grass/sand confrontation, original separate bird and recovering ninja."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550606"
    path = r.ROOT/"data/events/art/7550606-grass-sand-background.png"
    report_path = "build/release/beta/r55/scene-7550606-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    extension = dict(next(s for s in value["scenes"] if s["mission_id"] == "7550407")["native"]["existing_map_extension"])
    if extension["resource_id"] != "271108":
        raise ValueError("Thinking of Mother must preserve the identical271108 extension base")
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:1810.75-1886.125", "generation_report": report_path,
        "coverage": "621x609 actual recorded native world;19px right and527px lower generated continuation. Native source per-axis scale1.515x/1.315y preserves original actor scale.",
        "source_map": "Original271108 remains bound. Full-object room23 candidate only matches a shared boulder while the surrounding terrain is absent; room22 has different cactus/cliff/border geometry. Both full-render candidates rejected before direct generation, with no further artwork search.",
        "light": "Neutral diffuse grass/sand base under original common5111001 sunbeam/anime. The actual source cliff, cactus, rock and irregular grass/sand boundaries stay registered.",
        "limitations": "Factual art report records lower, right and former control-area texture joins. Generated art/effect adaptation and actual native playback remain distinct."}
    lines = [
        (1821.125, "Miyuki", "Bro....ther... I was being... controlled... by this woman..."),
        (1829.25, "Hayate", "Stop! Don't talk anymore! You can't afford to lose more blood!"),
        (1832.875, "Otogiri", "Hmph... What a farce."),
        (1841.625, "Otogiri", "You were abandoned by your family, and I kindly took you in. Yet you wish to repay me with evil...?"),
        (1846.0, "Miyuki", "I... was... never... abandoned... !"),
        (1852.125, "Miyuki", "My mother, father, and brother... all of them cared deeply for me!"),
        (1858.375, "Miyuki", "I won't... fall prey to your hypnosis anymore!"),
        (1867.125, "Otogiri", "The poison should be coursing through your entire body by now... What a tough little one you are."),
        (1877.25, "Otogiri", "It's not... over yet! Ninjas of the ancient past... lend me your strength... !"),
        (1881.75, "Hayate", "Miyuki! I'll do the fighting!")]
    ids = {"Miyuki": 100009200, "Hayate": 100009400, "Otogiri": 100009700}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    actors = [{"event_id": 200001, "npc_id": 100009400, "xy": xy(167, 142)},
        {"event_id": 200002, "npc_id": 100009600, "xy": xy(111, 98)},
        {"event_id": 200003, "npc_id": 100009620, "xy": xy(129, 33), "event_fields": [80, 80, 23, 52, 58, 58, 186]},
        {"event_id": 200004, "npc_id": 100009300, "xy": xy(223, 83)},
        {"event_id": 200005, "npc_id": 100009700, "xy": xy(167, 359)}]
    poses = json.loads((r.ROOT/"build/release/beta/r55/scene-7550606-poses-source.json").read_text(encoding="utf8"))
    graphics = {}
    for i, asset in enumerate(poses):
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("A complete source confrontation pose changed")
        ident = 200006+i
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy(*asset["bounds_source"][:2]),
            "image": {"atlas_id": 30006+i, "name": "scene_7550606_"+asset["name"]+".png", "source": asset["path"], "sha256": asset["sha256"],
                "event_fields": [*asset["dimensions"], 0, 0, 0, 0, 100],
                "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}})
        graphics[asset["name"]] = ident
    animation = json.loads((r.ROOT/"build/release/beta/r55/scene-7550606-invocation-ownership.json").read_text(encoding="utf8"))
    frames = r.generated_animation_frames(animation)
    if hashlib.sha256(r.generated_animation_strip(animation, frames)).hexdigest() != animation["native_strip_sha256"]:
        raise ValueError("Complete invocation animation ownership changed")
    ground = xy(201, 435)
    actors.append({"event_id": 200010, "event_kind": 0, "xy": [ground[0]-66, ground[1]-150],
        "image": {"atlas_id": 30010, "name": "scene_7550606_invocation.png", "generated_strip": {"animation": "otogiri_invocation"},
            "sha256": animation["native_strip_sha256"], "event_fields": [132, 180, 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 1, 8, 9, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}})
    bank = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines()) if row["Nnb20keZ"] == "400311")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music(bank)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    for ident in range(200001, 200005):
        script.face(ident, 0, wait=False)
    script.face(200005, 3)
    script.visible(graphics["kneeling-miyuki"], True)
    for index in range(9):
        if index == 1:
            script.move(200001, *xy(167, 164), 1)
        elif index == 6:
            script.visible(graphics["kneeling-miyuki"], False)
            script.visible(graphics["fighting-miyuki"], True)
        script.say(index)
    script.visible(200010, True)
    script.pause(60)
    script.move(200001, *xy(198, 251), 2, vertical_first=True)
    script.say(9)
    script.visible(200001, False)
    script.visible(graphics["hayate-protecting"], True)
    script.pause(120)
    width, height = 22, 24
    objects = [{"name": "complete grassy desert edge", "texture": digest, "provenance": provenance,
        "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 28, "start_position": [28, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "map_resource_id": "271108", "existing_map_extension": extension, "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1810.75-1886.125", "dialogue": "All10 complete original English panels checked, retaining the broken brother call, poison threat and full invocation line.",
            "map": "Append only authored room28 using exactly the same authoritative271108 original-map extension metadata as7550407 room27. Original map binding, prior rooms and members remain preserved.",
            "cast": "Kaede600 is ON FOOT beside a separate Chocobo620. The original bird fit error31.97 versus mounted610 error49.34 rejects the rider interpretation; later Kaede600 source fit14.43 confirms her own standing body. Chizuru300 upper-right and Hayate400 center retain original sheets; original Otogiri700 faces north with her box.",
            "poses": "Exact complete2D source lowered Miyuki, fighting Miyuki and Hayate protective stance. Ordinary200/210 fits on terrain at wrong coordinates are rejected, never substituted for the true special poses. Full white hair, weapons, hands and both boots retained. One unrelated detached olive ground fleck removed through2D component ownership.",
            "action": "Hayate advances22 source pixels south to stop his sister talking. Miyuki stands in the same ground location to reject hypnosis. After Otogiri's appeal, her actual purple invocation begins, Hayate moves south/east to198,251, declares he will fight, then assumes the exact source protecting stance while aura continues through fade.",
            "effect": "Original common5111001 sunbeam/anime. All8 white-violet invocation flame/mist phases generated together in one native call. Complete2D alpha>4 body ownership retains each meaningful flame/mist object and excludes remote barely visible generated haze.9ticks matches0.15second reference sampling; independent original cycle period is not established and the ongoing repeat is explicitly adapted.",
            "scenery": provenance, "music": "Exact original400311 bank filename, working bytes untouched. No audible playback claim.",
            "termination": "Standard opcode8 dialogue and op24/op67/op4/op92 completion, no engine changes."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [("Miyuki", 100009200), ("Hayate", 100009400),
        ("Kaede", 100009600), ("Chocobo (Kaede)", 100009620), ("Chizuru", 100009300), ("Otogiri", 100009700)]],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550606_grass_sand.png", "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550606_grass_sand.png", "bounds_native": [58, 58, 698, 1194], "provenance": provenance},
        "animation_assets": {"otogiri_invocation": animation}, "native": native,
        "status": "Individually authored native Thinking of Mother with10 checked English pages, original separate Kaede/bird and family cast, exact lowered/fighting/protective poses, complete grass/sand/cactus scenery and8-frame invocation. Intact271108 room28 extension, root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "All10 complete checked English panels.", "background": "Source-aligned grassy desert edge with all cacti/cliff/stone/border geometry and explicit generated margins.",
            "poses": "Three full source special states, not poorly matching ordinary frames.", "effects": "Original native sunbeam and single-call complete8-phase invocation adaptation.",
            "runtime": "Native source ready for root compilation/staging. No test/playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "reference_seconds": 1821.125, "translations_to_frame_128": [[1821.125, 0, 0], [1884, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection, "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest), "existing_map_extension": extension,
        "map_evidence": "build/release/beta/r55/scene-7550606-map-source.json", "actor_evidence": ["build/release/beta/r55/scene-7550606-initial-actor-source.json", "build/release/beta/r55/scene-7550606-actor-source.json"],
        "poses_evidence": "build/release/beta/r55/scene-7550606-poses-source.json", "invocation_evidence": ["build/release/beta/r55/scene-7550606-invocation-generated.json", "build/release/beta/r55/scene-7550606-invocation-motion.json"],
        "dialogue_pages": 10, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True


def native_eager_wishes(value):
    """Mounted counsel at the bamboo gate and the actual final bedside cut."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550601"
    lines = [
        (1653.75, "Kaede", "...How is Miyuki doing?"),
        (1658.75, "Hayate", "She is teetering between life and death, with no signs of returning to life."),
        (1667.125, "Hayate", "My younger sister has always bested me, since she was born. She has never even...fallen ill before."),
        (1675.125, "Hayate", "To think, the first time I have to care for my infirm sister would be in such circumstances..."),
        (1683.375, "Kaede", "Rather than lament about what has happened, you should face reality."),
        (1690.0, "Kaede", "My salve-makers have done research on the poison that brainwashed Miyuki."),
        (1697.5, "Kaede", "It most probably belongs to a clan of spies employed by my enemies."),
        (1700.875, "Hayate", "Then, if Mother is still alive, she must have been taken by that clan?"),
        (1708.125, "Kaede", "Whatever the case, your foes are also my enemies."),
        (1715.625, "Kaede", "I must arrange to meet them to negotiate a truce over their sudden assault the other day."),
        (1725.5, "Hayate", "...Please, take me with you. Now that Miyuki is out of commission, that duty falls on me."),
        (1732.375, "Kaede", "Of course. I intend to work you to the bone."),
        (1743.875, "Miyuki", "Mo... ther... Bro... ther...? Urgh...")]
    ids = {"Kaede": 100009600, "Hayate": 100009400, "Miyuki": 100009200}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    textures, objects = [], []
    for label, relative, origin, evidence in [
        ("bamboo_gate", "data/events/art/7550601-bamboo-gate-background.png", [58, 58], "build/release/beta/r55/scene-7550601-generated-art.json"),
        ("house", "data/events/art/7550507-house-veranda-background.png", [1334, 58], "build/release/beta/r55/scene-7550507-generated-art.json")]:
        path = r.ROOT/relative
        json.loads((r.ROOT/evidence).read_text(encoding="utf8"))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
            "recording": "-XvYbAP2kU4:1646.875-1748.625", "generation_report": evidence,
            "coverage": "621x609 native source world,19px right/527px lower generated continuation. Source UI/panel excluded.",
            "camera": "Outdoor1653.75 to1732.375 registers866 inliers with zero displacement. Final1743.875 house matches earlier1615.125 house with891 inliers and zero displacement, allowing exact accepted venue/bed reuse.",
            "limitations": "Generated removal fills and lower margin can differ in texture. Complete native runtime and phone outcome pending."}
        textures.append({"path": relative, "name": f"scene_7550601_{label}.png", "sha256": digest, "provenance": provenance})
        objects.append({"name": "complete "+label+" venue", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1136], "translation": origin, "scale_percent": 100, "layer": 1}]})
    def xy(x, y, house=False):
        return [round((1334 if house else 58)+x*1.515), round(58+y*1.315)]
    bed = json.loads((r.ROOT/"build/release/beta/r55/scene-7550507-bed-source.json").read_text(encoding="utf8"))
    if hashlib.sha256((r.ROOT/bed["path"]).read_bytes()).hexdigest() != bed["sha256"]:
        raise ValueError("The retained resting Miyuki/futon changed")
    actors = [{"event_id": 200001, "npc_id": 100009400, "xy": xy(208, 277)},
        {"event_id": 200002, "npc_id": 100009610, "xy": xy(124, 251), "event_fields": [80, 80, 23, 52, 58, 58, 186]},
        {"event_id": 200003, "event_kind": 0, "xy": xy(*bed["bounds_source"][:2], True),
         "image": {"atlas_id": 30003, "name": "scene_7550601_resting_miyuki_futon.png", "source": bed["path"], "sha256": bed["sha256"],
            "event_fields": [*bed["dimensions"], 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}}]
    bank = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines()) if row["Nnb20keZ"] == "400106")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music(bank)
    script.visible(200003, True)
    script.face(200001, 2, wait=False)
    script.face(200002, 1)
    for index in range(12):
        if index == 3:
            script.face(200001, 0)
            script.move(200001, *xy(208, 342), 1)
            script.face(200002, 0)
        elif index == 5:
            script.move(200002, *xy(123, 316), 1)
            script.face(200002, 1, wait=False)
            script.face(200001, 2)
        script.say(index)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200001, False)
    script.visible(200002, False)
    script.camera(1654, 626)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.say(12)
    width, height = 36, 24
    native = {"format_version": 1033, "room_id": 8, "start_position": [8, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height], "map_resource_id": "297551",
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1646.875-1748.625", "dialogue": "13 complete original English panels, including the actual visible bedside call at the ending cut, not a blank/dark stand-in.",
            "actors": "Original whole Hayate400 and mounted Rider Kaede610. Kaede's dialogue resolves authoritative English NPC600 name Kaede, not the separate610 label Rider Kaede. Native80x80 full-sheet frames use the verified five-column original sheets; original186percent graphic scale and58px collision fields remain.",
            "movement": "Source measured initial Hayate208,277 and rider124,251; Hayate moves65px south to208,342 and faces front, Kaede turns front, then follows65px south to123,316 and faces him again. Both remain through final outdoor line.",
            "camera": "Each venue has a fixed source camera. Black transition switches from outdoor gate to the proven identical earlier house, with no invented cross-map camera travel.",
            "bedside": "Actual final1743.875 footage shows the same bright bedroom, futon/resting Miyuki and cushion, while Hayate is absent. Whole background and exact complete2D bed/girl are reused from7550507 after891-inlier scene registration.",
            "music": "Exact original400106/la106_event_bonds.acb filename; working bank untouched and no audible playback claim.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion; no engine changes."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [("Hayate", 100009400), ("Kaede", 100009600), ("Rider Kaede", 100009610), ("Miyuki", 100009200)]],
        "authored_textures": textures, "backdrop": {"texture_name": "scene_7550601_bamboo_gate.png", "bounds_native": [58, 58, 698, 1194], "provenance": textures[0]["provenance"]}, "native": native,
        "status": "Individually authored native Eager Wishes with13 checked English pages, complete original rider, source southward movements and final actual Miyuki bedside cut with exact reused futon. Root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "All13 complete source-checked English panels.", "background": "Source-aligned bamboo gate plus registered reuse of exact accepted house venue.",
            "actors": "Original full rider/man sheets and exact resting bed/girl.", "runtime": "Native source ready for root compilation/staging. No test/playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "reference_seconds": 1653.75, "translations_to_frame_128": [[1653.75, 0, 0], [1732.375, 0, 0]], "bedside_native_origin": [1334, 58]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection, "generation_report": "build/release/beta/r55/scene-7550601-generated-art.json"},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_textures=[t["sha256"] for t in textures]),
        "camera_evidence": "build/release/beta/r55/scene-7550601-camera-source.json", "actor_evidence": "build/release/beta/r55/scene-7550601-actor-source.json",
        "bed_evidence": "build/release/beta/r55/scene-7550507-bed-source.json", "dialogue_pages": 13, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True


def native_failing_ones_heart(value):
    """The actual fixed house view, intact resting futon and Hayate's veranda grief."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550507"
    path = r.ROOT/"data/events/art/7550507-house-veranda-background.png"
    report_path = "build/release/beta/r55/scene-7550507-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    bed = json.loads((r.ROOT/"build/release/beta/r55/scene-7550507-bed-source.json").read_text(encoding="utf8"))
    if hashlib.sha256((r.ROOT/bed["path"]).read_bytes()).hexdigest() != bed["sha256"]:
        raise ValueError("The complete recorded resting futon changed")
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:1607.625-1646.5", "generation_report": report_path,
        "coverage": "Actual410x463 world occupies621x609 native pixels. The19px right and527px lower area is generated continuation, not claimed recovered scenery. Source panel pixels are excluded.",
        "camera": "889 masked actual interior/terrain feature inliers register1615.125 to1642.25 with effectively zero displacement. The earlier written follow-camera plan is superseded by the retained video.",
        "objects": "Recorded complete2D resting Miyuki/futon is a separate exact source foreground, not generated or baked into the backdrop. Tatami floor behind it is reconstructed.",
        "limitations": "Generated lower courtyard and removal fills can differ in texture. Final native render and phone outcome remain pending."}
    lines = [
        (1615.125, "...Father has... passed away. Killed...by Miyuki's rampage."),
        (1620.125, "Mother's whereabouts are still unknown."),
        (1625.875, "Miyuki is unconscious... Nobody knows if she will even pull through..."),
        (1632.125, "A father and his daughter slaying each other...is simply unheard of."),
        (1642.25, "What... What am I to do? What should I do now...? ...Just what can I do?")]
    dialogue = [{"evidence_seconds": t, "display_name": "Hayate", "actor_npc_id": "100009400", "text": text}
                for t, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    actors = [{"event_id": 200001, "npc_id": 100009400, "xy": xy(185, 142)},
        {"event_id": 200002, "event_kind": 0, "xy": xy(*bed["bounds_source"][:2]),
         "image": {"atlas_id": 30002, "name": "scene_7550507_resting_miyuki_futon.png",
            "source": bed["path"], "sha256": bed["sha256"],
            "event_fields": [*bed["dimensions"], 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(),
            "page_flags_hex": "00000000"}}]
    bank = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
        if row["Nnb20keZ"] == "400106")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music(bank)
    script.visible(200002, True)
    script.face(200001, 2)
    script.pause(120)
    for index in range(4):
        script.say(index)
    script.face(200001, 0)
    script.move(200001, *xy(185, 210), 1)
    script.say(4)
    width, height = 22, 24
    objects = [{"name": "complete timber bedroom, veranda and courtyard", "texture": digest, "provenance": provenance,
        "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 7, "start_position": [7, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "map_resource_id": "297551", "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1607.625-1646.5", "dialogue": "All five complete original English pages checked against source; no extra waking or spoken Miyuki line.",
            "camera": provenance["camera"], "scenery": provenance,
            "motion": "Original Hayate whole sheet, west-facing beside the futon at185,142. Actual source walks68px south onto veranda at185,210 and faces the front for his helpless final questions. Camera remains fixed. The resting bed/girl stays in place.",
            "bed": "Exact source whole futon, blanket and exposed resting Miyuki head. Complete2D ownership retains all visible parts and3px padding, not a sliced bed or invented hidden body.",
            "music": "Silent source PCM resolves actual400106/la106_event_bonds.acb, despite mission prefetch-list304/323. Four source1609/1616/1630/1640windows correlate0.7184/0.7688/0.7379/0.7415 at offsets1.623/8.623/22.623/32.623, establishing continuous cue start1607.377. The304/323 candidates failed0.05-0.08 and were rejected. Native music uses the matched bonds bank from scene start. Original bank bytes unchanged, no system playback or phone audibility claim. Evidence scene-7550507-music-source.json.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion. No engine changes."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor("Hayate", 100009400), _original_actor("Miyuki", 100009200)],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550507_house_veranda.png", "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550507_house_veranda.png", "bounds_native": [58, 58, 698, 1194], "provenance": provenance}, "native": native,
        "status": "Individually authored native Failing One's Heart with five checked English pages, exact whole resting Miyuki/futon, original Hayate, fixed source camera and southward veranda move. Root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "Five complete source-checked English panels.", "background": "Complete source-aligned house/courtyard; generated viewport margins explicitly recorded.",
            "objects": "Exact complete2D resting futon/girl enabled natively.", "runtime": "Native source ready for root compilation/staging. No test/playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "reference_seconds": 1615.125, "translations_to_frame_128": [[1615.125, 0, 0], [1642.25, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection, "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest),
        "camera_evidence": "build/release/beta/r55/scene-7550507-camera-source.json", "actor_evidence": "build/release/beta/r55/scene-7550507-actor-source.json",
        "bed_evidence": "build/release/beta/r55/scene-7550507-bed-source.json", "music_evidence": "build/release/beta/r55/scene-7550507-music-source.json",
        "dialogue_pages": 5, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True


def native_looking_back(value):
    """The complete eastward reveal, Shadowbind, strike and father/son aftermath."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550501"
    path = r.ROOT/"data/events/art/7550501-cliff-clearing-background.png"
    from PIL import Image
    if Image.open(path).size != (1485, 1136):
        raise ValueError("Looking Back requires the complete lateral terrain reveal")
    art_report = "build/release/beta/r55/scene-7550501-generated-art.json"
    json.loads((r.ROOT/art_report).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    animation = json.loads((r.ROOT/"build/release/beta/r55/scene-7550501-burst-ownership.json").read_text(encoding="utf8"))
    frames = r.generated_animation_frames(animation)
    animation["native_frame_sha256"] = [hashlib.sha256(frame).hexdigest() for frame in frames]
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:1472.5-1594.5", "generation_report": art_report,
        "coverage": "Complete1485x1136 panorama. Initial/middle source world is621x609 native pixels at measured eastward positions; final source world is621x947. Remaining lower and19px right viewport margins are generated continuation. No blue panel is claimed as recorded terrain.",
        "camera": "Masked adjacent terrain registration1533.25-1537:557.3252 source pixels EAST, effectively zero Y shift. Earlier cross-venue identity registration based on fixed UI was rejected.",
        "light": "Neutral diffuse terrain underneath original common5111001 sunbeam/anime. Source cliff, tree, rock and route landmarks preserved through whole-source integration.",
        "limitations": "The factual generation report records lower texture transition and pale spire fringe. Generated terrain and effects are adaptations. Actual runtime/phone outcome remains pending."}
    lines = [
        (1487.125, "Jiraiya", "Just a little more! Corner her using shadowbind!"),
        (1489.875, "Hayate", "Yes, Father! I will back you up!"),
        (1495.375, "???", "Hehehe... are you sure?"),
        (1506.375, "???", "If Miyuki makes it back alive, your precious father's going to ignore you all over again."),
        (1513.375, "Hayate", "Nothing of that sort will happen! My father has admitted his mistake!"),
        (1517.75, "???", "Anyone can say anything."),
        (1522.875, "Jiraiya", "What's wrong, Hayate? I cannot hold her...by myself!"),
        (1530.0, "Hayate", "I... I... I'm... Aaaaahhh!!"),
        (1544.875, "Miyuki", "Aaaghhh! Every last one of you... Disappear!!"),
        (1564.25, "Hayate", "M-Miyuki!? Father!?"),
        (1569.75, "Miyuki", "Urgh... Ughhh..."),
        (1575.625, "Hayate", "Miyuki's still breathing... Father!?"),
        (1587.375, "Jiraiya", "Ha...yate... Miyu...ki... I'm so...sorry."),
        (1590.5, "Hayate", "Father!? Father!!")]
    ids = {"Hayate": 100009400, "Jiraiya": 100009500, "Miyuki": 100009200, "???": 100009700}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    pan = 557.3252
    def xy(x, y, destination=False):
        return [round(58+(x+(pan if destination else 0))*1.515), round(58+y*1.315)]
    actors = [
        {"event_id": 200001, "npc_id": 100009400, "xy": xy(111, 294)},
        {"event_id": 200002, "npc_id": 100009500, "xy": xy(223, 207)},
        {"event_id": 200003, "npc_id": 100009700, "xy": xy(-120, 251)},
        {"event_id": 200004, "npc_id": 100009210, "xy": xy(260, 251, True)}]
    graphics = {}
    poses = json.loads((r.ROOT/"build/release/beta/r55/scene-7550501-poses-source.json").read_text(encoding="utf8"))
    for i, asset in enumerate(poses):
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("A complete Looking Back source pose changed")
        ident = 200005+i
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy(*asset["bounds_source"][:2], True),
            "image": {"atlas_id": 30005+i, "name": "scene_7550501_"+asset["name"]+".png",
                "source": asset["path"], "sha256": asset["sha256"],
                "event_fields": [*asset["dimensions"], 0, 0, 0, 0, 100],
                "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(),
                "page_flags_hex": "00000000"}})
        graphics[asset["name"]] = ident
    shadow_path = r.ROOT/"data/events/art/7550501-shadowbind.png"
    shadow_digest = hashlib.sha256(shadow_path.read_bytes()).hexdigest()
    shadow_size = list(Image.open(shadow_path).size)
    actors.append({"event_id": 200020, "event_kind": 0, "xy": xy(164, 277, True),
        "image": {"atlas_id": 30020, "name": "scene_7550501_shadowbind.png",
            "source": shadow_path.relative_to(r.ROOT).as_posix(), "sha256": shadow_digest,
            "event_fields": [*shadow_size, 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 1, 0, 0).hex(),
            "page_flags_hex": "00000000"}})
    burst_center = xy(297, 321, True)
    for i in range(8):
        actors.append({"event_id": 200030+i, "event_kind": 0,
            "xy": [burst_center[0]-320, burst_center[1]-320],
            "image": {"atlas_id": 30030+i, "name": f"scene_7550501_burst_{i}.png",
                "generated_frame": {"animation": "miyuki_burst", "index": i},
                "sha256": animation["native_frame_sha256"][i],
                "event_fields": [640, 640, 0, 0, 0, 0, 100],
                "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 7, 0, 0).hex(),
                "page_flags_hex": "00000000"}})
    bank = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
        if row["Nnb20keZ"] == "400304")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music(bank)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001, 1, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 1, wait=False)
    script.face(200004, 0)
    script.say(0)
    script.say(1)
    script.move(200001, *xy(297, 294), 2, wait=False)
    script.face(200002, 1)
    script.move(200002, *xy(148, 207, True), 4)
    script.visible(200002, False)
    script.visible(graphics["jiraiya-shadowbind"], True)
    script.face(200001, 2)
    script.say(2)
    script.move(200003, *xy(74, 251), 2)
    for index in range(3, 8):
        if index == 7:
            script.face(200001, 0)
        script.say(index)
    script.face(200001, 1)
    script.move(200001, *xy(74, 251, True), 4, wait=False, vertical_first=True)
    script.camera(round(378+pan*1.515), 626, 6)
    script.pause(24)
    script.visible(200001, False)
    script.visible(graphics["hayate-shadowbind"], True)
    script.visible(200020, True)
    script.say(8)
    script.window(False, force=True)
    script.pause(120)
    for i in range(8):
        if i:
            script.visible(200029+i, False)
        if i == 4:
            # Original six-byte reader: out,R,G,B,speed,layer. No blink substitute.
            script.add(14, bytes.fromhex("01ffffff0303"))
        script.visible(200030+i, True)
        script.pause(12)
    script.visible(200037, False)
    script.add(1)
    script.add(87)
    for ident in [200003, 200004, 200020, graphics["jiraiya-shadowbind"], graphics["hayate-shadowbind"]]:
        script.visible(ident, False)
    script.visible(graphics["fallen-jiraiya"], True)
    script.visible(graphics["fallen-miyuki"], True)
    script.move(200001, *xy(37, 251, True), 0)
    script.face(200001, 3)
    script.visible(200001, True)
    # The original fade waits40 full-opacity ticks. Source has about194 full-white ticks.
    script.pause(154)
    script.add(14, bytes.fromhex("00ffffff0203"), wait=True)
    script.window(True)
    script.say(9)
    script.face(200001, 1)
    script.move(200001, *xy(223, 251, True), 2)
    script.say(10)
    script.face(200001, 3)
    script.say(11)
    script.move(200001, *xy(111, 179, True), 2, vertical_first=True)
    script.visible(200001, False)
    script.visible(graphics["fallen-jiraiya"], False)
    script.visible(graphics["hayate-tending-jiraiya"], True)
    script.say(12, wait=False)
    script.pause(60)
    script.music("la323_dungeon_desertedcastle1.acb")
    script.add(1)
    script.say(13)
    script.window(False, force=True)
    script.pause(120)
    width, height = 29, 24
    objects = [{"name": "complete continuous two-clearing panorama", "texture": digest, "provenance": provenance,
        "parts": [{"rectangle": [0, 0, 1485, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 6, "start_position": [6, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "map_resource_id": "297551", "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1472.5-1594.5",
            "dialogue": "14 complete checked original English panels. Preserve three mystery Otogiri labels, Hayate's hesitant reply, interrupted plea and father's final broken words.",
            "camera": provenance["camera"], "scenery": provenance,
            "actors": "Original whole Hayate400, Jiraiya500, Otogiri700 and controlled Miyuki210 sheets. Source exact complete2D attack stances, fallen father/girl and joined kneeling son/father pose. Poor ordinary-sheet final fits are rejected, never claimed as the kneeling state.",
            "action": "Jiraiya advances east offscreen while Hayate hesitates. Otogiri enters west and tempts him. The native camera reveals the complete intervening tree/spires and bound Miyuki as Hayate rejoins his father. Original measured per-axis positions stay fixed in world geometry.",
            "effects": "Native original common5111001 sunbeam/anime. Separate generated static black tapered Shadowbind matches the held source footprint; no invented loop period. The complete8-frame blue-black contraction, white/violet strike and expanding ring are one-call-per-whole-animation generated adaptation with complete2D ownership, followed by original native white fade/hold/return. Full-white source plateau1550.633-1553.867 is approximately194 native60Hz ticks, including the standard40-tick fade hold. Opcode14 fifth byte is speed and sixth layer, proved by pinned1fca3b4-1fca4ac reader. No op18 blink substitute.",
            "aftermath": "White hides source-confirmed knockback and collapsed pose change. Hayate first approaches Miyuki, turns toward his father, then kneels over him. Preserve both overlapping visible father/son bodies as one complete foreground ownership group instead of inventing hidden boundaries. They remain in place during the final closed-window hold and fade.",
            "music": "Silent source PCM proves tower400304 at1488.125/1531 with0.715/0.767correlation, digital silence after white1558/1565, then desertedcastle400323 at1589/1592 with0.779/0.644 and exact cue start1588.405. Native uses tower initially, stops once white is opaque, then starts desertedcastle one second into father's final page. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working banks untouched; no system playback or phone audibility claim.",
            "termination": "Standard opcode8 dialogue and op24/op67/op4/op92 completion; no engine change."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [
        ("Hayate", 100009400), ("Jiraiya", 100009500), ("Miyuki", 100009200),
        ("Controlled Miyuki", 100009210), ("Otogiri", 100009700)]],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550501_cliff_panorama.png",
                               "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550501_cliff_panorama.png", "bounds_native": [58, 58, 1543, 1194], "provenance": provenance},
        "animation_assets": {"miyuki_burst": animation}, "native": native,
        "status": "Individually authored native Looking Back:14 checked English pages, complete eastward two-clearing reveal, original ninja, source attack/fallen/kneeling poses, Shadowbind, full strike and sustained whiteout. Root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "14 source-checked English panels and three mystery labels.",
            "background": "Complete1485x1136 lateral panorama with measured557.3252px eastward source reveal.",
            "motion": "Source actor advance, hesitation, rejoining, white-hidden collapse and kneeling final grief.",
            "effects": "Original native sunbeam bank, adapted complete ground shadow and8-frame strike, native sustained white transition.",
            "runtime": "Native source ready for root compilation/staging. No test/playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58],
        "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 1487.125,
        "translations_to_frame_128": [[1487.125, 0, 0], [1537, pan, 0], [1592.5, pan, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 1543, 1194], "projection": projection, "generation_report": art_report},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest),
        "camera_evidence": "build/release/beta/r55/scene-7550501-pan-source.json",
        "rejected_camera_evidence": "build/release/beta/r55/scene-7550501-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550501-actor-source.json",
        "poses_evidence": "build/release/beta/r55/scene-7550501-poses-source.json",
        "shadow_evidence": "build/release/beta/r55/scene-7550501-shadowbind-generated.json",
        "burst_evidence": "build/release/beta/r55/scene-7550501-burst-generated.json",
        "whiteout_evidence": "build/release/beta/r55/scene-7550501-flash-curve.json",
        "dialogue_pages": 14, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_ninja_into_darkness(value):
    """Modern bamboo summoning and the complete native family flashback."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550107"
    scene_source = next(s for s in value["scenes"] if s["mission_id"] == mission)
    source = value["sources"]["-XvYbAP2kU4"]
    window = max(source["inspection_windows"], key=lambda w: w["end"]-w["start"])
    candidates = {p["seconds"]: p for p in window["stable_text_frames"]+window.get("unconfirmed_control_frames", [])}
    # Each of these27 panels was read in the actual retained source contact.
    # Preserve the three source ??? names; correct the one-dot OCR loss.
    names = ["Ohga", "Yuri", "Yuri", "Ohga", "???", "Yuri", "Miyuki", "Yuri", "Miyuki", "Ohga",
             "???", "Jiraiya", "Miyuki", "Hayate", "Chizuru", "Chizuru", "???", "Jiraiya", "Kaede",
             "Kaede", "Hayate", "Kaede", "Hayate", "Kaede", "Jiraiya", "Hayate", "Miyuki"]
    ids = {"Ohga": 100009100, "Yuri": 100009000, "Miyuki": 100009200, "Jiraiya": 100009500,
           "Hayate": 100009400, "Chizuru": 100009300, "Kaede": 100009600}
    unknown = {4: "Miyuki", 10: "Jiraiya", 16: "Kaede"}
    dialogue = []
    for i, t in enumerate(scene_source["plan"]["dialogue_frame_seconds"]):
        page = candidates[t]
        text_lines = [line["text"] for line in page["lines"]]
        if text_lines[0] in ids:
            text_lines.pop(0)
        text = " ".join(text_lines)
        if i == 13:
            text = "...Miyuki again."
        elif i == 6:
            text = "My sin shall not disappear...as long as I am being imprisoned...by this dark power..."
        name = names[i]
        dialogue.append({"evidence_seconds": t, "display_name": name,
                         "actor_npc_id": str(ids[unknown.get(i, name)]), "text": text})
    sx, sy = 1.515, 1.315
    def bamboo(x, y, final=True):
        return [round(58+(330.02 if final else 0)*sx+x*sx), round(58+y*sy)]
    def courtyard(x, y):
        return [round(1334+x*sx), round(58+y*sy)]
    texture_assets, objects = [], []
    for label, bounds, size in [("bamboo", [58, 58, 1198, 1194], [1140, 1136]),
                                 ("courtyard", [1334, 58, 1974, 1194], [640, 1136])]:
        path = r.ROOT/f"data/events/art/{mission}-{label}-background.png"
        report = f"build/release/beta/r55/scene-{mission}-{label}-generated-art.json"
        evidence = json.loads((r.ROOT/report).read_text(encoding="utf8"))
        provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
            "recording": "-XvYbAP2kU4:171.75-410.125", "generation_report": report,
            "source_coverage": "Bamboo source173-178 establishes330.02px eastward camera coverage. Courtyard302.375,350,409 establishes its fixed camera.",
            "limitations": "Generated fine contours, shrine and fork placement differ from the source. The lower189 native pixels continue source terrain for native field of view and are explicitly generated, not recovered evidence."}
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        texture_assets.append({"path": path.relative_to(r.ROOT).as_posix(), "name": f"scene_{mission}_{label}.png",
                               "sha256": digest, "provenance": provenance})
        objects.append({"name": f"complete {label} background", "texture": digest, "provenance": provenance,
                        "parts": [{"rectangle": [0, 0, *size], "translation": bounds[:2],
                                   "scale_percent": 100, "layer": 1}]})
    ghost = json.loads((r.ROOT/"build/release/beta/r55/scene-7550107-ghost-source.json").read_text())
    if hashlib.sha256((r.ROOT/ghost["path"]).read_bytes()).hexdigest() != ghost["sha256"]:
        raise ValueError("The complete source apparition changed")
    native_actors = [
        {"event_id": 200001, "npc_id": 100009000, "xy": bamboo(186, 198, False)},
        {"event_id": 200002, "npc_id": 100009100, "xy": bamboo(130, 198, False)},
        {"event_id": 200003, "event_kind": 0, "xy": bamboo(*ghost["bounds_source"][:2]),
         "image": {"atlas_id": 30003, "name": "scene_7550107_summoned_miyuki.png",
                   "source": ghost["path"], "sha256": ghost["sha256"],
                   "event_fields": [*ghost["dimensions"], 0, 0, 0, 0, 100],
                   "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(),
                   "page_flags_hex": "00000000"}},
        {"event_id": 200004, "npc_id": 100009200, "xy": courtyard(111, 186)},
        {"event_id": 200005, "npc_id": 100009500, "xy": courtyard(111, 55)},
        {"event_id": 200006, "npc_id": 100009400, "xy": courtyard(260, 186)},
        {"event_id": 200007, "npc_id": 100009300, "xy": courtyard(260, 99)},
        {"event_id": 200008, "npc_id": 100009610, "xy": courtyard(420, 316),
         "event_fields": [80, 80, 23, 52, 58, 58, 186]}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la305_dungeon_grass1.acb")
    for actor in native_actors[2:]:
        script.visible(actor["event_id"], False)
    script.face(200001, 1, wait=False)
    script.face(200002, 1)
    script.camera(878, 626, 2, wait=False)
    script.move(200001, *bamboo(167, 176), 2, wait=False)
    script.move(200002, *bamboo(167, 241), 2)
    script.face(200001, 0, wait=False)
    script.face(200002, 3)
    script.say(0)
    script.say(1)
    script.face(200001, 1)
    script.move(200001, *bamboo(185, 176), 2)
    script.say(2)
    script.visible(200003, True)
    script.move(200002, *bamboo(148, 241), 4)
    script.face(200002, 1)
    for index in range(3, 10):
        if index == 4:
            script.music("la104_event_wrongness.acb")
        script.say(index)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    for ident in (200001, 200002, 200003):
        script.visible(ident, False)
    for ident in (200004, 200005, 200006, 200007):
        script.visible(ident, True)
    script.camera(1654, 626)
    script.face(200004, 3, wait=False)
    script.face(200005, 0, wait=False)
    script.face(200006, 2, wait=False)
    script.face(200007, 2)
    script.music("la302_dungeon_forest1.acb")
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    for index in range(10, 16):
        if index == 13:
            script.move(200006, *courtyard(260, 142), 2)
            script.face(200006, 3)
        elif index == 14:
            script.face(200007, 0)
            script.face(200006, 3)
        script.say(index)
    script.visible(200008, True)
    script.face(200008, 2)
    script.move(200008, *courtyard(160, 316), 3)
    script.face(200008, 3)
    for ident, pos in [(200005, (130, 120)), (200007, (223, 120)),
                        (200004, (130, 229)), (200006, (223, 229))]:
        script.move(ident, *courtyard(*pos), 2, wait=False)
        script.face(ident, 0, wait=False)
    script.pause(50)
    for index in range(16, 24):
        script.say(index)
    script.face(200008, 1)
    script.move(200008, *courtyard(430, 316), 3)
    script.visible(200008, False)
    script.say(24)
    script.move(200006, *courtyard(223, 251), 2)
    script.face(200006, 0)
    script.say(25)
    script.face(200004, 1)
    script.say(26)
    script.face(200004, 0)
    script.move(200004, *courtyard(130, 550), 3)
    actors = [_original_actor(name, npc) for name, npc in [("Yuri", 100009000), ("Ohga", 100009100),
        ("Miyuki", 100009200), ("Chizuru", 100009300), ("Hayate", 100009400),
        ("Jiraiya", 100009500), ("Kaede", 100009600), ("Rider Kaede", 100009610)]]
    width, height = 36, 24
    native = {"format_version": 1033, "room_id": 1, "start_position": [1, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": native_actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:171.75-410.125",
            "dialogue": "All27 complete English source panels checked in the retained contact, including the missing SKIP OCR page and the three ??? name reveals. The OCR one-dot Hayate lead-in was restored to the source ellipsis.",
            "camera": "Sequential source173-178 registrations establish330.02px eastward pan, not the false repeated-bamboo whole-frame alignment. Native camera speed2 follows the party to the fork. The courtyard background remains fixed through all family dialogue.",
            "actors": "Original full Yuri, Ohga, family and mounted Kaede sheets. The exact pale Miyuki apparition is a complete2D source-owned object, avoiding an invented tint. Rider Kaede uses her original100x80 graphic cells; the legacy native pivot and scale remain unchanged.",
            "staging": "Modern party walks east past the stone shrine. Yuri reads the scroll, Miyuki appears, and Ohga steps aside. The white transition changes to the family courtyard. Hayate steps north, mounted Kaede enters from the east, the family arranges before her, Kaede leaves east, and Miyuki exits south after declining more shared training.",
            "music": "Silent PCM proves initial grass400305 at187.5correlation0.820, wrongness400104 during the summoned voice225/245/270correlations0.767/0.855/0.748 with cue start221.219625, and forest400302 throughout courtyard310/320/350/402.625 with0.739/0.829/0.737/0.741. Native three-cue staging follows these source transitions, not mission-prefetch order. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working banks unchanged; no phone audibility claim.",
            "termination": "Standard native dialogue op8 and original op24/op67/op4/op92 completion. No engine changes."}}
    fields = {"dialogue": dialogue, "actors": actors, "authored_textures": texture_assets, "native": native,
        "status": "Individually authored native bamboo summoning and courtyard flashback with27 source-checked English panels, original family sheets and mounted Kaede, complete backgrounds and pale apparition. Compilation, staging, headless and Android pending.",
        "authoring_progress": {"dialogue": "27 complete panels checked against actual source contact.",
            "background": "Two deliberately generated complete scene assets, with source geometry and generated continuation limits.",
            "actors": "Original whole NPC sheets and exact source-owned apparition.",
            "runtime": "Native source ready for root compilation and staging. No test run or playback pass."}}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "geometry": {"canvas_cells": [width, height], "origin_native": [58, 58],
                     "observed_cells": native["terrain"], "objects": objects},
        "source_camera": "build/release/beta/r55/scene-7550107-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550107-actor-source.json",
        "apparition_evidence": "build/release/beta/r55/scene-7550107-ghost-source.json",
        "dialogue_pages": 27, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_warriors_lineage(value):
    """Miyuki's private resolve, offscreen plea and source alarm turn."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550201"
    path = r.ROOT/"data/events/art/7550201-forest-stream-background.png"
    report_path = "build/release/beta/r55/scene-7550201-generated-art.json"
    art_report = json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:411.75-462.25", "generation_report": report_path,
        "source_bounds": [0, 0, 410, 463],
        "limitations": "Generated contour and texture differences remain. The observed forest occupies the top609 native pixels; the lower region continues terrain beyond recorded dialogue coverage and shows elongated foliage/ground detail. Source geometry is approximate, not recovered original map bytes."}
    lines = [
        (413.75, "Miyuki", "Brother..."),
        (421.25, "Miyuki", "Brother... He is actually a serious-minded person. He's only feeling edgy because he's impatient to progress."),
        (426.0, "Miyuki", "I'm confident... He will come to understand me one day, too."),
        (430.5, "Miyuki", "For the sake of Lady Kaede, who must shoulder the weight of this country by herself..."),
        (435.5, "Miyuki", "...I am willing to endure anything. I must become better."),
        (441.25, "Miyuki", "Besides, my brother and Lady Kaede are very close to each other..."),
        (447.375, "Miyuki", "For my father, mother, and mistress, I am willing to play any role, no matter how rotten."),
        (451.875, "???", "H-help..."),
        (460.625, "Miyuki", "What's that!? Oh no! The monsters are going to tear that person apart!")]
    dialogue = [{"evidence_seconds": t, "display_name": name,
                 "actor_npc_id": "100009700" if name == "???" else "100009200", "text": text}
                for t, name, text in lines]
    actor_xy = [317, 359]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 0)
    for index in range(len(dialogue)):
        if index == 7:
            script.add(87)
            script.face(200001, 2)
        elif index == 8:
            script.music("la107_event_emergency.acb")
        script.say(index)
    width, height = 22, 24
    objects = [{"name": "complete forest stream clearing", "texture": digest, "provenance": provenance,
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58],
                           "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 2, "start_position": [2, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": [{"event_id": 200001, "npc_id": 100009200, "xy": actor_xy}],
        **script.finish(), "provenance": {"source": "-XvYbAP2kU4:411.75-462.25",
            "dialogue": "Nine source-checked complete pages. The413.75 Brother... opening was absent from the earlier OCR plan and is restored from the actual retained source frame.",
            "actors": "Original full Miyuki NPC100009200. Her pose0 remains fixed at normalized171,229 through reflection, then pose8 faces the offscreen plea. Source fitting RGB errors12.16,10.52,10.04. Otogiri and monsters remain offscreen in the footage and are not fabricated as visible actors.",
            "camera": "Fixed observed forest camera through the final line. No imagined endangered-traveller reveal or pan is added.",
            "scenery": provenance, "music": "Silent PCM proves forest400302 at414.75/436.5correlation0.659/0.823, digital silence during452help, then emergency400107 at459.625/462correlation0.795/0.778 with cue start456.012375. Native stops forest for the plea and starts emergency on the following alarm. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working banks unchanged; no phone audibility claim.",
            "termination": "Standard native dialogue op8 and op24/op67/op4/op92 completion; no engine edits."}}
    fields = {"actors": [_original_actor("Miyuki", 100009200), _original_actor("Otogiri", 100009700)],
        "dialogue": dialogue, "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(),
            "name": "scene_7550201_forest_stream.png", "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550201_forest_stream.png", "bounds_native": [58, 58, 698, 1194],
                     "provenance": provenance}, "native": native,
        "status": "Individually authored native forest reflection with9 source-checked English pages, original Miyuki actor and offscreen call. Source-aware generated background has documented continuation limits. Compilation, staging, headless and Android pending.",
        "authoring_progress": {"dialogue": "Nine original pages, including opening omitted by OCR plan.",
            "background": "One generated full backdrop; native source/report and observed/generated coverage remain explicit.",
            "runtime": "Native source authored, no tests or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58],
                  "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 421.25,
                  "translations_to_frame_128": [[421.25, 0, 0], [460.625, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection,
                              "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=digest),
        "actor_evidence": "build/release/beta/r55/scene-7550201-actor-source.json",
        "opening_evidence": "Temporary/story-scene-planning/7550201-opening.png",
        "dialogue_pages": 9, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def refresh_authored_camera_margins():
    """Commit the four authorized19px whole-background camera extensions."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    updates = {
        "7550101": {"scene_7550101_background.png": ("data/events/art/7550101-rooftop-background.png", 640)},
        "7550107": {"scene_7550107_bamboo.png": ("data/events/art/7550107-bamboo-background.png", 1140),
                    "scene_7550107_courtyard.png": ("data/events/art/7550107-courtyard-background.png", 640)},
        "7550201": {"scene_7550201_forest_stream.png": ("data/events/art/7550201-forest-stream-background.png", 640)}}
    prepared = {mission: {name: (path, width, hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest())
                         for name, (path, width) in names.items()}
                for mission, names in updates.items()}
    replacements = {}
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        for mission, names in prepared.items():
            scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
            changes = {}
            for asset in scene["authored_textures"]:
                if asset["name"] not in names:
                    continue
                path, width, digest = names[asset["name"]]
                old = asset["sha256"]
                changes[old] = (digest, width)
                asset["sha256"] = digest
                asset["provenance"]["camera_margin"] = "19px right/east extension beyond recorded viewport, generated through an individual authorized CLI image edit. The complete original interior pixel hash is unchanged; exact edit evidence remains in the same generation report."
            for obj in scene["native"]["objects"]:
                if obj["texture"] in changes:
                    digest, width = changes[obj["texture"]]
                    obj["texture"] = digest
                    obj["parts"][0]["rectangle"][2] = width
                    obj["provenance"]["camera_margin"] = "19px generated right fringe beyond recorded coverage. Whole original interior unchanged."
            if "backdrop" in scene:
                scene["backdrop"]["bounds_native"][2] = scene["backdrop"]["bounds_native"][0] + next(iter(names.values()))[1]
                scene["backdrop"]["provenance"]["camera_margin"] = "19px right fringe, preserving every old interior pixel."
            scene["authoring_progress"]["runtime"] = "Native source authored.19px camera margin source corrected, root shared-map compilation and staging pending. No playback pass."
            replacements[mission] = changes
        r.save_source(current)
    for mission, changes in replacements.items():
        path = r.work_report(mission)
        report = json.loads(path.read_text(encoding="utf8"))
        for obj in report["geometry"]["objects"]:
            if obj["texture"] in changes:
                digest, width = changes[obj["texture"]]
                obj["texture"] = digest
                obj["parts"][0]["rectangle"][2] = width
                obj["provenance"]["camera_margin"] = "19px generated right fringe. Original complete interior unchanged."
        key = report["geometry"].get("recorded_background_texture")
        if key in changes:
            report["geometry"]["recorded_background_texture"] = changes[key][0]
        if "background_source" in report:
            report["background_source"]["bounds_native"][2] = report["background_source"]["bounds_native"][0] + next(iter(changes.values()))[1]
        report["camera_margin"] = "19px right coverage corrected with whole-image native image edit and unchanged original interior pixel hashes. Native render and phone outcome pending."
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    return list(replacements)

def native_unsettling_meeting(value):
    """Otogiri's salve conversation, original box and full source collapse poses."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550206"
    path = r.ROOT/"data/events/art/7550206-salve-clearing-background.png"
    report_path = "build/release/beta/r55/scene-7550206-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:525.5-677.0", "generation_report": report_path,
        "source_bounds": [0, 0, 410, 463],
        "native_source_bounds": [0, 0, 621, 609],
        "camera_margin": "19px right and lower527px are explicitly generated same-terrain field-of-view continuation beyond the retained dialogue viewport.",
        "limitations": "Generated texture and contour approximations are documented in the factual art report, not represented as recovered original map artwork."}
    lines = [
        (531.875, "???", "Thanks for saving me. My name's Otogiri, traveling salve-maker."),
        (537.75, "Miyuki", "I was merely showing hospitality, as someone serving in a warrior's house."),
        (548.375, "Otogiri", "Heheh! You're rather rigid for your age. Here, I'll treat your wounds for you as repayment."),
        (549.75, "Miyuki", "I appreciate it."),
        (558.0, "Otogiri", "But, those moves just now... You're a ninja, right?"),
        (565.25, "Otogiri", "I've actually gone through a bit of ninja training myself in the past, but I just didn't have the talent for it."),
        (571.625, "Otogiri", "I'm so envious."),
        (577.25, "Miyuki", "This talent you speak of... it can hurt other people sometimes..."),
        (580.0, "Otogiri", "...What do you mean?"),
        (585.0, "Miyuki", "No...just a family matter. Sorry, I should not be saying this to a traveler."),
        (597.0, "Otogiri", "Some things are better said to a traveler who's here today and gone tomorrow, don't you think? Come on, you can tell me anything!"),
        (609.5, "Miyuki", "My father... He favors me and has gifted me with the family heirloom...but that has made my brother hostile toward me."),
        (620.625, "Otogiri", "I see... But it's not like you did anything wrong."),
        (625.375, "Otogiri", "I mean, think about it! All you did was have some talent."),
        (634.0, "Otogiri", "It's your father's fault for being biased, it's your brother's fault for hating you over something like that."),
        (641.25, "Miyuki", "My father and brother are both good people at heart. However..."),
        (647.125, "Miyuki", "Ugh!?"),
        (654.875, "Miyuki", "My body... is growing numb... What... is this..."),
        (660.5, "Otogiri", "Heheheh... Looks like the salve's effect is kicking in."),
        (668.625, "Miyuki", "Wh-what... did you do... Stop..."),
        (673.875, "Otogiri", "Good night, my sweet, young ninja.")]
    dialogue = [{"evidence_seconds": t, "display_name": name,
                 "actor_npc_id": "100009200" if name == "Miyuki" else "100009700", "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    actors = [{"event_id": 200001, "npc_id": 100009200, "xy": xy(207, 202)},
              {"event_id": 200002, "npc_id": 100009700, "xy": xy(133, 202)}]
    poses = json.loads((r.ROOT/"build/release/beta/r55/scene-7550206-poses.json").read_text())
    for i, pose in enumerate(poses):
        if hashlib.sha256((r.ROOT/pose["path"]).read_bytes()).hexdigest() != pose["sha256"]:
            raise ValueError("A whole Miyuki source pose changed")
        actors.append({"event_id": 200003+i, "event_kind": 0, "xy": xy(*pose["bounds_source"][:2]),
            "image": {"atlas_id": 30003+i, "name": "scene_7550206_"+pose["name"]+".png",
                      "source": pose["path"], "sha256": pose["sha256"],
                      "event_fields": [*pose["dimensions"], 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(),
                      "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 1)
    script.visible(200003, False)
    script.visible(200004, False)
    for index in range(len(dialogue)):
        if index == 4:
            script.move(200002, *xy(201, 224), 2)
            script.face(200002, 3)
            script.face(200001, 0)
        elif index == 10:
            script.move(200002, *xy(170, 202), 2)
            script.face(200002, 1)
            script.face(200001, 2)
        elif index == 12:
            script.move(200002, *xy(207, 180), 2)
            script.face(200002, 0)
            script.face(200001, 0)
        elif index == 16:
            script.add(87)
            script.visible(200001, False)
            script.visible(200003, True)
            script.move(200002, *xy(207, 158), 1)
        elif index == 17:
            script.music("la104_event_wrongness.acb")
        elif index == 19:
            script.visible(200003, False)
            script.visible(200004, True)
        elif index == 20:
            script.add(87)
        script.say(index)
    width, height = 22, 24
    objects = [{"name": "complete salve clearing", "texture": digest, "provenance": provenance,
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58],
                           "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 3, "start_position": [3, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:525.5-677.0",
            "dialogue": "21 complete English panels checked individually. Preserve Otogiri's opening??? identity and her later revealed name. Correct OCR line-order loss in the final numbness and salve-effect pages from the actual source panels.",
            "actors": "Complete original Miyuki and Otogiri NPC sheets. Otogiri's box is part of the original sheet's north-facing artwork and is never replaced by a prop. Kneeling and fallen Miyuki poses are exact source-colour complete2D foreground objects, including the blue boot's detached pixels, not grid slices.",
            "staging": "Both face each other after the rescue. Otogiri steps below Miyuki and faces north to apply salve, moves west for the family disclosure, then moves behind her. Miyuki kneels as numbness starts and collapses before Stop... while Otogiri remains north of her for Good night.",
            "effects": "The footage shows bodily collapse and actor motion, with no visible invented hypnosis rays, particles or extra magic overlay. The source-owned poses carry the observed effect.",
            "camera": "Fixed original recorded forest camera. No invented pan or rescue combat is inserted.",
            "music": "Silent PCM confirms forest400302 at532.875/600/620/635 with0.696/0.605/0.832/0.618, digital silence645, wrongness400104 at650/658/666 with0.777/0.850/0.765 and silence674. Stop forest as numbness begins, play actual wrongness after the first gasp and stop for Good night. Emergency400107 from the old inference is rejected. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Original banks unchanged; no phone audibility claim.",
            "scenery": provenance, "termination": "Native opcode8 dialogue, normal op24/op67/op4/op92 completion; no engine changes."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor("Miyuki", 100009200), _original_actor("Otogiri", 100009700)],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550206_salve_clearing.png",
                               "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550206_salve_clearing.png", "bounds_native": [58, 58, 698, 1194],
                     "provenance": provenance}, "native": native,
        "status": "Individually authored native salve encounter with21 checked English pages, original box-bearing Otogiri sheet, complete source kneeling/fallen poses and fixed-camera forest. Compilation, staging, headless and Android pending.",
        "authoring_progress": {"dialogue": "21 source-checked full English panels with identity reveal.",
            "background": "One complete source-guided640x1136 background; field-of-view continuation explicitly generated.",
            "poses": "Two complete2D source-owned Miyuki objects, no frame slicing.",
            "runtime": "Native source ready for root compilation and staging. No test run or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58],
                  "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 531.875,
                  "translations_to_frame_128": [[531.875, 0, 0], [673.875, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection, "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=digest),
        "source_actors": "build/release/beta/r55/scene-7550206-actor-source.json",
        "source_poses": "build/release/beta/r55/scene-7550206-poses.json",
        "dialogue_pages": 21, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_you_are_not_bad(value):
    """Family courtyard, source camera pans and Kaede walking beside her bird."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550208"
    path = r.ROOT/"data/events/art/7550208-temple-courtyard-background.png"
    report_path = "build/release/beta/r55/scene-7550208-generated-art.json"
    art = json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:677.5-837.0", "generation_report": report_path,
        "source_bounds": [0, 0, 410, 720], "native_source_bounds": [0, 0, 621, 947],
        "camera_margin": "19px right and189px bottom explicitly generated outside the retained opening world viewport.",
        "limitations": "Source-guided integration preserves recorded original pillar/stair positions. Generated removals and continuation are explicitly distinguished from original source pixels in the artwork report."}
    lines = [
        (687.625, "Chizuru", "Miyuki... She has been out the whole day and has not returned yet."),
        (692.375, "Jiraiya", "It's just a day or two, nothing to be worried about."),
        (697.75, "Jiraiya", "Why, when I was her age, I would leave home for a few months at a time on training expeditions!"),
        (707.375, "Chizuru", "That girl is still a fledgling. And even the strongest warriors can meet with accidents."),
        (715.375, "Chizuru", "She has been focusing so much on physical techniques that her mental growth has been stunted... You should know that."),
        (725.25, "Jiraiya", "The heart can always be trained after she grows up. On the other hand, some techniques can only be learned when she's still young."),
        (735.625, "Jiraiya", "Her talent is astounding, even if you take into account my inherited ninja blood. She must be trained while she's still young."),
        (743.625, "Chizuru", "...What about Hayate? What will you do with him?"),
        (749.25, "Chizuru", "Ever since you bestowed our heirloom sword, \"Sakurafubuki\" to Miyuki..."),
        (755.625, "Chizuru", "...I can tell from his blade he has been getting gloomier by the day."),
        (763.375, "Jiraiya", "... Chizuru. If samurai who hold their heads high are the sun, ninja are the shadows."),
        (773.25, "Jiraiya", "When light vanishes from our hearts, there's something to be gained from that too. Hayate will be fine as he is."),
        (781.0, "Kaede", "There you all are. Is Chizuru worried about Miyuki?"),
        (786.5, "Jiraiya", "It is nothing you should be concerned about, Princess. We live to obey your orders."),
        (796.125, "Kaede", "Hehe... In that case, Jiraiya, Hayate was looking for you. He would like your company in his training."),
        (804.5, "Kaede", "Will you go to him, for me?"),
        (806.25, "Jiraiya", "As you wish..."),
        (818.5, "Kaede", "As for you, Chizuru, I suddenly feel like going out for a walk."),
        (823.875, "Kaede", "As your mistress, I would like to request an escort."),
        (832.375, "Kaede", "I would like to go... let me see... Yes, in the direction Miyuki last went off in.")]
    ids = {"Chizuru": 100009300, "Jiraiya": 100009500, "Kaede": 100009600}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    def xy(x, y, camera=0):
        return [round(58+x*1.515), round(58+(y+camera)*1.315)]
    actors = [
        {"event_id": 200001, "npc_id": 100009300, "xy": xy(167, 403)},
        {"event_id": 200002, "npc_id": 100009500, "xy": xy(185, 316)},
        {"event_id": 200003, "npc_id": 100009600, "xy": xy(167, 640, 174)},
        {"event_id": 200004, "npc_id": 100009620, "xy": xy(129, 638, 174),
         "event_fields": [80, 80, 23, 52, 58, 58, 186]}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la307_dungeon_castle1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.visible(200003, False)
    script.visible(200004, False)
    script.camera(378, 855, 2)
    for index in range(len(dialogue)):
        if index == 5:
            script.move(200002, *xy(241, 229, 174), 2, vertical_first=True)
            script.face(200002, 2)
        elif index == 10:
            script.move(200002, *xy(278, 229, 174), 2)
            script.face(200002, 0)
        elif index == 12:
            script.visible(200003, True)
            script.visible(200004, True)
            script.face(200003, 3, wait=False)
            script.face(200004, 3)
            script.move(200004, *xy(129, 314, 174), 3, wait=False)
            script.move(200003, *xy(167, 316, 174), 3)
        elif index == 16:
            script.say(index)
            script.face(200002, 3)
            script.move(200002, *xy(278, -150, 174), 2)
            script.visible(200002, False)
            continue
        elif index == 17:
            script.camera(378, 969, 2)
        elif index == 19:
            script.face(200003, 0)
        script.say(index)
    width, height = 22, 29
    objects = [{"name": "complete temple courtyard and descending stair", "texture": digest,
                "provenance": provenance, "parts": [{"rectangle": [0, 0, 640, 1136],
                "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 4, "start_position": [4, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:677.5-837.0",
            "dialogue": "20 complete original English panels checked against retained source contact. Preserve Sakurafubuki spelling and the source ellipses lost in several OCR drafts.",
            "actors": "Original full Chizuru, Jiraiya, Kaede and Chocobo (Kaede) sheets. Source781 shows Kaede walking beside the bird as separate bodies/feet, not mounted. Actual independent fits: Kaede pose4 at167,316 error5.92; bird pose4 at129,314 error11.19. A poor Rider Kaede fit is retained as rejected evidence, not used for source staging. Hayate is mentioned but not visually present.",
            "camera": "Original source679.5 is opening origin. SIFT1267 inliers establish174.00px southward opening pan;1025 inliers establish260.99px total southward displacement at832.375. Native targets626,855,969 follow the measured1.315 vertical scale.",
            "staging": "Chizuru and Jiraiya remain at fixed world positions through opening pan. Jiraiya approaches her level, steps east while discussing shadows, and leaves north after As you wish. Kaede and her chocobo enter from the southern stair as separate original actors. The final southward pan retains their positions; they remain onscreen through the final fade instead of invented departures.",
            "music": "Silent PCM proves continuous castle400307 at688.625/764.375/831.375 with0.839/0.760/0.631correlation and normal loop wraps. Remove inferred forest/wrongness changes. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working bank unchanged; no phone audibility claim.",
            "scenery": provenance, "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion. No engine edits."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [
                    ("Chizuru", 100009300), ("Jiraiya", 100009500), ("Kaede", 100009600), ("Chocobo (Kaede)", 100009620)]],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550208_temple_courtyard.png",
                               "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550208_temple_courtyard.png", "bounds_native": [58, 58, 698, 1194],
                     "provenance": provenance}, "native": native,
        "status": "Individually authored native family courtyard scene with20 source-checked English panels, original Kaede walking beside her bird, measured camera pans and Jiraiya's departure. Compilation, staging, headless and Android pending.",
        "authoring_progress": {"dialogue": "20 complete source-checked English panels.",
            "background": "Source-guided complete temple backdrop with explicit generated camera margins.",
            "actors": "Four original whole sheets, separate Kaede and chocobo, no invented Hayate actor.",
            "runtime": "Native source ready for root compilation and staging. No test or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58],
        "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 679.5,
        "translations_to_frame_128": [[679.5, 0, 0], [687.625, 0, 174.00], [832.375, 0, 260.99]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection,
                              "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=digest),
        "camera_evidence": "build/release/beta/r55/scene-7550208-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550208-actor-source.json",
        "dialogue_pages": 20, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_memories_of_mother(value):
    """Sakurafubuki discovery, controlled Miyuki and Chizuru's wound."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550301"
    original = "data/client/files/common_lang/sd/map/71/Ver25_171020200.cpk"
    path = r.ROOT/"data/events/art/7550301-sword-path-background.png"
    report_path = "build/release/beta/r55/scene-7550301-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:901.75-1051.5", "generation_report": report_path,
        "source_bounds": [0, 0, 457.402, 463], "native_source_bounds": [0, 0, 693, 609],
        "camera_margin": "19px east and527px bottom are explicitly generated same-terrain continuation.",
        "original_map": "Intact271202 remains authoritative and unchanged. Local/archived171020200 map.bin hashes match, but the original-room registration established no usable source room. Add only a new authored room29 to the original package, preserving every prior room/member and binding.",
        "limitations": "Generated removals and margin textures differ from source. Source-guide integration preserves observed tree/path/stream alignment; a slight lower-right foliage texture transition remains."}
    lines = [
        (914.125, "Chizuru", "Is that... Sakurafubuki!?"),
        (926.5, "Kaede", "The heirloom sword that was given to Miyuki? Why would it be here?"),
        (930.875, "Chizuru", "Could... something have happened to Miyuki...?"),
        (939.125, "Miyuki", "No... Nothing has happened at all, Mother."),
        (949.25, "Chizuru", "...Miyuki. What seems to be the matter? You look rather pale."),
        (959.875, "Chizuru", "Ugh!? Wha... This wound..."),
        (966.0, "Miyuki", "...Father and brother will die foolishly in battle, without even knowing of your assassination."),
        (973.0, "Chizuru", "...M-Miyuki... Those eyes... Someone is..."),
        (978.5, "Chizuru", "Lady Kaede... Please, run... Get away from here..."),
        (984.625, "Miyuki", "Silence, weak-willed woman! So afraid of your husband, you couldn't do anything!"),
        (989.125, "Kaede", "Chizuru!"),
        (995.375, "Chizuru", "Go, please... as the Lady, you must..."),
        (1002.375, "Kaede", "Guh... I will absolutely return to rescue you! Let's go, chocobo!"),
        (1018.25, "Otogiri", "This poisonous weed works wonderfully on chocobo feet. A slow-release poisonous disease."),
        (1024.875, "Chizuru", "Are you...a spy from a foreign land...?"),
        (1030.0, "Miyuki", "You can still talk after being cut by that poisoned blade?"),
        (1038.375, "Otogiri", "No, no, Miyuki, don't kill her. There's still use for her yet."),
        (1048.375, "Miyuki", "All right... Otogiri. We'll take her with us.")]
    ids = {"Chizuru": 100009300, "Kaede": 100009600, "Miyuki": 100009200, "Otogiri": 100009700}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    actors = [
        {"event_id": 200001, "npc_id": 100009300, "xy": xy(305+47.402, 273)},
        {"event_id": 200002, "npc_id": 100009210, "xy": xy(204, -82)},
        {"event_id": 200003, "npc_id": 100009610, "xy": xy(356+47.402, 229),
         "event_fields": [80, 80, 23, 52, 58, 58, 186]},
        {"event_id": 200004, "npc_id": 100009700, "xy": xy(500, 316)}]
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7550301-objects-source.json").read_text())
    graphics = {}
    for i, asset in enumerate(assets):
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("A whole source sword or wounded pose changed")
        ident = 200005+i
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy(*asset["bounds_source"][:2]),
            "image": {"atlas_id": 30005+i, "name": "scene_7550301_"+asset["name"]+".png",
                      "source": asset["path"], "sha256": asset["sha256"],
                      "event_fields": [*asset["dimensions"], 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(),
                      "page_flags_hex": "00000000"}})
        graphics[asset["name"]] = ident
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([450, 626])
    music_filename = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
        if row["Nnb20keZ"] == "400306")
    script.music(music_filename)
    script.visible(200002, False)
    script.visible(200004, False)
    script.visible(graphics["wounded-chizuru"], False)
    script.visible(graphics["sakurafubuki"], True)
    script.face(200001, 2, wait=False)
    script.face(200003, 2)
    script.camera(378, 626, 1, wait=False)
    script.move(200001, *xy(130, 273), 2, wait=False)
    script.move(200003, *xy(255, 229), 2, wait=False)
    script.say(0)
    script.face(200001, 3, wait=False)
    script.face(200003, 3)
    script.say(1)
    script.say(2)
    script.add(87)
    # The barely visible upper-opening shape was not established as a full
    # source actor. Use only the verified normal approach, no invented ghost.
    script.visible(200002, True)
    script.face(200002, 0)
    script.say(3, wait=False)
    script.move(200002, *xy(204, 273), 2)
    script.face(200002, 2)
    script.move(200001, *xy(167, 273), 2)
    script.face(200001, 1)
    script.say(4)
    script.music("la304_dungeon_tower1.acb")
    script.move(200001, *xy(130, 273), 6, wait=False)
    script.move(200003, *xy(274, 229), 4)
    script.face(200003, 2)
    script.visible(200001, False)
    script.visible(graphics["wounded-chizuru"], True)
    for index in range(5, 13):
        script.say(index)
    script.face(200003, 1)
    script.move(200003, *xy(530, 229), 5)
    script.visible(200003, False)
    script.visible(200004, True)
    script.face(200004, 2)
    script.move(200004, *xy(222, 316), 3)
    script.move(200002, *xy(185, 273), 2)
    script.face(200002, 2)
    script.say(13)
    script.say(14)
    script.move(200002, *xy(167, 273), 2)
    script.face(200002, 2)
    script.say(15)
    script.move(200004, *xy(185, 316), 2)
    script.face(200004, 3)
    script.say(16)
    script.add(87)
    script.say(17)
    width, height = 22, 24
    objects = [{"name": "complete sword path forest", "texture": digest, "provenance": provenance,
                "parts": [{"rectangle": [0, 0, 712, 1136], "translation": [58, 58],
                           "scale_percent": 100, "layer": 1}]}]
    extension = {"resource_id": "271202", "cpk": original, "format_version": 1045,
                 "version": 25, "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()}
    native = {"format_version": 1033, "room_id": 29, "start_position": [29, 7, 10],
        "camera_origin": [130, 58], "camera_target": [450, 626], "dimensions": [width, height],
        "existing_map_extension": extension, "map_resource_id": "271202",
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:901.75-1051.5",
            "dialogue": "18 complete original English panels checked in retained source contact, including corrected OCR line order and ellipses. The controlled actor uses original NPC100009210 but her dialogue retains the recorded Miyuki English name via100009200.",
            "map": "Preserve authoritative271202 and its original map/71 Ver25 binding. Original room set1,3,4,7,8,10-28 contains no29. Add authored room29 only, retaining all original header, room, member, object and exploration-event bytes. Original map.bin SHA7972db1ba93788783b05798c9e5ec668307af7e69de0d05161a41d999417688f; full CPK hash pinned in existing_map_extension.",
            "camera": "134 original source-feature inliers establish47.402px westward camera reveal from914.125 to939.125. Viewport margin covers the whole quiet camera movement. The rest is a fixed recorded camera.",
            "actors": "Original whole Chizuru, controlled Miyuki, rider Kaede and Otogiri sheets. Partial rider914.125 is fitted over only its actual visible intersection at the right viewport edge: pose8,356,229, RGB error11.61. Later full rider pose4 fits255,229 at7.42. Failed full-rider edge fits and the unproven faint-shape interpretation are retained as rejected evidence, not substituted as actors.",
            "objects": "Actual complete source Sakurafubuki sword and wounded Chizuru pose are isolated by2D foreground ownership, including Chizuru's dark head/pony and all sword hilt parts. No measured grid/frame separation or invented prop.",
            "staging": "Chizuru and mounted Kaede approach the sword during the opening camera reveal. Miyuki answers from the northern approach, descends, and Chizuru steps east to meet her. Chizuru is driven west and kneels after the cut. Kaede recoils then leaves east. Otogiri enters from the southeast; Miyuki and Otogiri close in during the final threats. The wounded woman remains visible through the final fade, as in source, rather than an invented carrying animation.",
            "scenery": provenance, "music": "Silent PCM proves sewer400306 at915.125correlation0.706, digital silence944as Miyuki enters, then tower400304 at954/960/985.625/1005/1015/1025/1035 with0.827/0.726/0.780/0.771/0.784/0.688/0.811 and cue start952.048625, followed by silence1047.375. Native stops sewer for her entrance, starts tower for the stabbing and stops before the final line. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Bank bytes unchanged; no phone audibility claim.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion. No custom-engine edits."}}
    actors_meta = [_original_actor(name, npc) for name, npc in [("Chizuru", 100009300), ("Kaede", 100009600),
        ("Rider Kaede", 100009610), ("Miyuki", 100009200), ("Brainwashed Miyuki", 100009210), ("Otogiri", 100009700)]]
    fields = {"dialogue": dialogue, "actors": actors_meta,
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550301_sword_path.png",
                               "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550301_sword_path.png", "bounds_native": [58, 58, 770, 1194],
                     "provenance": provenance}, "native": native,
        "status": "Individually authored native sword-discovery scene with18 checked English panels, original controlled actor and rider, source-owned sword/wounded pose and explicit intact-map room extension. Root compilation, staging, headless and Android pending.",
        "authoring_progress": {"dialogue": "18 original English panels checked.",
            "background": "Source-aligned complete712x1136 scene with explicit source/generation coverage.",
            "map": "Room29 extension preserves original271202 binding and every original room/member.",
            "runtime": "Native source ready for root compilation/staging. No test or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [130, 58],
        "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 914.125,
        "translations_to_frame_128": [[914.125, 47.402, 0], [939.125, 0, 0], [1048.375, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 770, 1194], "projection": projection, "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=digest),
        "existing_map_extension": extension,
        "map_search_evidence": "build/release/beta/r55/scene-7550301-map-source.json",
        "camera_evidence": "build/release/beta/r55/scene-7550301-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550301-actor-source.json",
        "object_evidence": "build/release/beta/r55/scene-7550301-objects-source.json",
        "dialogue_pages": 18, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_ruins_of_darkness(value):
    """Original matched villagers report the border attack in the known courtyard."""
    import copy
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550307"
    base = next(s for s in value["scenes"] if s["mission_id"] == "7550208")
    asset = copy.deepcopy(base["authored_textures"][0])
    if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
        raise ValueError("The accepted shared temple background changed")
    asset["provenance"]["reuse_evidence"] = "Source1060.625 registers to original679.5 temple world with907 SIFT inliers,130.4915px southward source displacement and unchanged scale. Same complete canonical source asset, no duplicate generation or artwork copy."
    provenance = asset["provenance"]
    lines = [
        (1060.625, "Child", "Lady Kaede, it's terrible! The fortress at the border is being attacked by a swarm of monsters..."),
        (1069.5, "Woman", "All men who can do battle have gone to fight them under Lord Jiraiya and Lord Hayate's command."),
        (1074.875, "Kaede", "Oh no! There is something I absolutely must tell Jiraiya and Hayate..."),
        (1083.5, "Jiraiya", "You seem flustered. Is something the matter?"),
        (1090.5, "Kaede", "Jiraiya! Thank goodness! With your speed, you should be able to catch up with them..."),
        (1097.5, "Kaede", "Chizuru and Miyuki are in grave danger! You have to go help them quickly..."),
        (1103.5, "Jiraiya", "I...cannot. Not even if you ordered me to, Lady Kaede."),
        (1110.25, "Jiraiya", "The situation is much worse than you think, Princess."),
        (1117.25, "Jiraiya", "Our foes are making use of monsters to damage us without losing any of their own soldiers."),
        (1126.5, "Kaede", "So I'm needed to boost morale and put a stop to this madness... is that what you're trying to say?"),
        (1137.5, "Kaede", "Chizuru and Miyuki may be important to you, but the lives of many soldiers and citizens are at stake here."),
        (1145.375, "Kaede", "...It would seem I have little choice but to head for the border."),
        (1149.125, "Jiraiya", "A wise decision."),
        (1156.375, "Jiraiya", "...My wife and daughter can overcome whatever they are facing. I'm confident of it.")]
    ids = {"Child": 200101550, "Woman": 200101160, "Kaede": 100009600, "Jiraiya": 100009500}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]),
                 "native_teller": name in ("Child", "Woman"), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+(y+130.4915)*1.315)]
    actors = [
        {"event_id": 200001, "npc_id": 100009610, "xy": xy(154, 331),
         "event_fields": [80, 80, 23, 52, 58, 58, 186]},
        {"event_id": 200002, "npc_id": 100009500, "xy": xy(167, -120)},
        {"event_id": 200003, "npc_id": 200101350, "xy": xy(93, 251)},
        {"event_id": 200004, "npc_id": 200101160, "xy": xy(148, 208)},
        {"event_id": 200005, "npc_id": 200101550, "xy": xy(223, 229)}]
    resources = {row["Nnb20keZ"]: row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
        if row["Nnb20keZ"] == "400307"}
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 798])
    script.music(resources["400307"])
    script.face(200001, 3)
    script.visible(200002, False)
    for ident in (200003, 200004, 200005):
        script.face(ident, 0, wait=False)
    for index in range(len(dialogue)):
        if index == 3:
            script.move(200003, *xy(55, 251), 2, wait=False)
            script.face(200003, 1, wait=False)
            script.move(200004, *xy(111, 208), 2, wait=False)
            script.face(200004, 1, wait=False)
            script.move(200005, *xy(260, 229), 2, wait=False)
            script.face(200005, 2, wait=False)
            script.visible(200002, True)
            script.face(200002, 0)
            script.move(200002, *xy(167, 185), 4)
        script.say(index)
    script.face(200002, 3)
    script.pause(20)
    width, height = 22, 26
    objects = [{"name": "same complete temple courtyard", "texture": asset["sha256"], "provenance": provenance,
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58],
                           "scale_percent": 100, "layer": 1}]}]
    native = {"format_version": 1033, "room_id": 5, "start_position": [5, 6, 13],
        "camera_origin": [58, 230], "camera_target": [378, 798], "dimensions": [width, height],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1053.625-1161.5",
            "dialogue": "14 complete source-checked English panels. Source labels Child/Woman use local tellers, preserving the recording rather than exposing Girl (Pharm) or Woman (Pharm). Correct source I...cannot and final ellipsis from the OCR draft.",
            "actors": "Original full Lady (Pharm)200101350, Woman (Pharm)200101160, Girl (Pharm)200101550, Jiraiya and rider Kaede. Direct16-pose fits establish resident positions93,251;148,208;223,229 with RGB errors14.61,8.81,14.44. Rider Kaede pose4 at154,331 fits9.81; the poor standalone Kaede match is rejected. Hayate is mentioned but absent from this source frame.",
            "staging": "The three residents face the mounted princess. They spread left/right and turn toward Jiraiya's northern entrance, preserving all actual visible people and opening a lane. Jiraiya stops at167,185 to address Kaede. After the final confidence line he turns north in place; the1159.5 source fit185/186 confirms no departure before fade.",
            "camera": "Fixed130.4915px southward offset from the accepted temple world.907 terrain correspondences confirm identical architecture, vegetation, path and stairs.",
            "scenery": provenance,
            "music": "Silent PCM proves continuous castle400307 at1061.625/1111.25/1155.375 with0.834/0.830/0.843 and normal loop wraps. The inferred sewer/tower changes are rejected. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working bank untouched; no phone audibility claim.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion. No engine edits."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [
            ("Kaede", 100009600), ("Rider Kaede", 100009610), ("Jiraiya", 100009500),
            ("Lady (Pharm)", 200101350), ("Woman (Pharm)", 200101160), ("Girl (Pharm)", 200101550)]],
        "authored_textures": [asset],
        "backdrop": {"texture_name": asset["name"], "bounds_native": [58, 58, 698, 1194], "provenance": provenance},
        "native": native,
        "status": "Individually authored native border-attack report with14 checked English pages, exact matched original villagers and mounted Kaede, Jiraiya's entrance and source-registered shared courtyard. Compilation, staging, headless and Android pending.",
        "authoring_progress": {"dialogue": "14 complete source-checked panels with native Child/Woman teller labels.",
            "background": "Accepted complete temple asset reused after907-inlier source registration, no duplicate art.",
            "actors": "Five native actors, every villager matched to an original complete sheet; no invented Hayate.",
            "runtime": "Native source ready for root compilation/staging. No test or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 230],
        "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 1060.625,
        "translations_to_frame_128": [[1060.625, 0, 130.4915]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection,
            "source_scene": "7550208", "source_asset": asset["path"]},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=asset["sha256"]),
        "camera_evidence": "build/release/beta/r55/scene-7550307-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550307-actor-source.json",
        "villager_evidence": "build/release/beta/r55/scene-7550307-villager-source.json",
        "dialogue_pages": 14, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_surprise_attack(value):
    """Fortress discussion, sick bird, real examining pose and separate ninja exits."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550401"
    original = "data/client/files/common_lang/sd/map/71/Ver25_171020200.cpk"
    path = r.ROOT/"data/events/art/7550401-fortress-hall-background.png"
    report_path = "build/release/beta/r55/scene-7550401-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:1163.875-1280.875", "generation_report": report_path,
        "source_bounds": [0, 0, 410, 463], "native_source_bounds": [0, 0, 621, 609],
        "framing": "Preserve the narrow original painted wall/floor band within surrounding black void. Black outside the hall is the recorded framing, not invented floor continuation.",
        "camera_margin": "Only19px right inside the hall strip is generated coverage beyond original width.",
        "limitations": "Original source geometry retained through whole-source integration. Generated actor-removal floor patches and edge texture differ locally from source; exact observations remain in the art report."}
    lines = [
        (1171.125, "Kaede", "Looks like...we managed to survive this somehow. All thanks to both of your hard work..."),
        (1177.25, "Kaede", "However, Miyuki and Chizuru have fallen into the hands of the enemy."),
        (1182.0, "Kaede", "And Miyuki stabbed Chizuru while under somebody's control."),
        (1186.375, "Hayate", "...She betrayed us!"),
        (1192.875, "Kaede", "No, something wasn't right. Even though Chizuru's injury wasn't that deep, she was paralyzed."),
        (1201.625, "Jiraiya", "Then...it must have been poison. But I have yet to teach her how to handle a poisoned blade."),
        (1209.75, "Jiraiya", "It is reasonable to conclude that someone must have been pulling the strings from the shadows."),
        (1213.5, "Hayate", "Even so, how could she hurt her very own mother!?"),
        (1220.125, "Kaede", "Hayate, you need to calm down and think about how to rescue them..."),
        (1227.625, "Kaede", "...Eh? The chocobo...?"),
        (1236.875, "Jiraiya", "...Oh dear. The chocobo's feet have been infected by a virus."),
        (1240.375, "Kaede", "What...but when!?"),
        (1245.5, "Jiraiya", "...That is something we will need to investigate."),
        (1250.875, "Jiraiya", "Princess, please reinforce the city's defenses. We should go, Hayate."),
        (1254.0, "Hayate", "Y-yes, Father!"),
        (1267.625, "Kaede", "...My domain, and my subjects... They're slowly being eaten away..."),
        (1272.625, "Kaede", "Yet I cannot do battle properly without my chocobo..."),
        (1275.75, "Kaede", "...Please, come back quickly.")]
    ids = {"Kaede": 100009600, "Jiraiya": 100009500, "Hayate": 100009400}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    actors = [
        {"event_id": 200001, "npc_id": 100009400, "xy": xy(111, 251)},
        {"event_id": 200002, "npc_id": 100009500, "xy": xy(130, 294)},
        {"event_id": 200003, "npc_id": 100009600, "xy": xy(250, 294)},
        {"event_id": 200004, "npc_id": 100009620, "xy": xy(250, 207),
         "event_fields": [80, 80, 23, 52, 58, 58, 186]}]
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7550401-objects-source.json").read_text())
    graphics = {}
    for i, asset in enumerate(assets):
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("A full source hall object changed")
        ident = 200005+i
        layer = 1 if asset["name"] == "yellow-arched-field" else 3
        actors.append({"event_id": ident, "event_kind": 0, "xy": xy(*asset["bounds_source"][:2]),
            "image": {"atlas_id": 30005+i, "name": "scene_7550401_"+asset["name"]+".png",
                      "source": asset["path"], "sha256": asset["sha256"],
                      "event_fields": [*asset["dimensions"], 0, 0, 0, 0, 100],
                      "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, layer, 0, 0).hex(),
                      "page_flags_hex": "00000000"}})
        graphics[asset["name"]] = ident
    bank = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
        if row["Nnb20keZ"] == "400108")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music(bank)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 2, wait=False)
    script.face(200004, 2)
    script.visible(graphics["yellow-arched-field"], True)
    script.visible(graphics["sick-chocobo"], False)
    script.visible(graphics["jiraiya-examining"], False)
    for index in range(15):
        if index == 3:
            script.move(200001, *xy(148, 251), 2)
            script.face(200001, 1)
        elif index == 7:
            script.face(200001, 0)
        elif index == 9:
            script.face(200003, 3)
            script.visible(200004, False)
            script.visible(graphics["sick-chocobo"], True)
        elif index == 10:
            script.move(200002, *xy(204, 251), 2)
            script.face(200002, 1)
            script.visible(200002, False)
            script.visible(graphics["jiraiya-examining"], True)
        elif index == 12:
            script.visible(graphics["jiraiya-examining"], False)
            script.visible(200002, True)
            script.face(200002, 2, wait=False)
            script.face(200001, 1)
        script.say(index)
    script.face(200002, 3)
    script.move(200002, *xy(204, -100), 2, wait=False)
    script.face(200001, 1)
    script.move(200001, *xy(185, 251), 2)
    script.face(200001, 3)
    script.move(200001, *xy(185, -100), 2)
    script.visible(200001, False)
    script.visible(200002, False)
    script.face(200003, 3)
    script.move(200003, *xy(194, 229), 2, vertical_first=True)
    script.face(200003, 1)
    for index in range(15, 18):
        script.say(index)
    width, height = 22, 24
    objects = [{"name": "complete narrow fortress hall and recorded black surround", "texture": digest,
                "provenance": provenance, "parts": [{"rectangle": [0, 0, 640, 1136],
                "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    extension = {"resource_id": "271202", "cpk": original, "format_version": 1045,
                 "version": 25, "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()}
    native = {"format_version": 1033, "room_id": 30, "start_position": [30, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "existing_map_extension": extension, "map_resource_id": "271202",
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1163.875-1280.875",
            "dialogue": "18 complete original English panels checked against retained source contact, including source ellipses and the final complete My domain... sentence beyond its early partial page.",
            "map": "Append only room30 to the exact same original271202/Ver25 CPK extension contract as room29. Original rooms and member bytes remain unchanged. Both measured-scale and automatic-scale room candidates were absent; no existing room or master binding is guessed/replaced.",
            "actors": "Original whole Hayate, Jiraiya, Kaede and Chocobo (Kaede) sheets. Initial source fits confirm Kaede is on foot, separate from the bird. Hayate's source move111,251 to148,251 and his later front-facing outburst are retained. Jiraiya's high-error1236 ordinary-pose fit is rejected; the actual complete examining pose is recovered from source instead.",
            "objects": "Full source yellow arched field, complete sitting sick chocobo, and full kneeling Jiraiya are independently owned2D silhouettes. Source field is placed behind characters. Native visibility explicitly enables it and switches the bird/examining poses at their observed beats. No row/grid/gap slicing.",
            "field_motion": "A180-frame source1268-1274 sample has mean consecutive RGB difference0.2108 with many exact repeats and no established consistent phase cycle. The wavy-looking yellow texture is retained as one source field; no invented animation phases or cycling claim.",
            "staging": "Hayate advances while denouncing Miyuki, then faces front for his angry question. The bird sits down; Jiraiya approaches and kneels to inspect its feet, then stands. Departure contact1255-1267 shows Jiraiya rising north through the arch first, followed separately by Hayate after an eastward step. Kaede then walks north and west to the sick bird and looks east for her final worry. Motion uses the verified native position reader, not an invented jump-height opcode.",
            "camera": "One fixed source camera with black above and below the narrow painted hall strip.",
            "scenery": provenance, "music": "Silent PCM proves original army400108 at1172.125/1228.625/1274.75 with0.791/0.768/0.736 and normal loop wraps. Reject inferred castle cue. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working bank unchanged; no phone audibility claim.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion; no engine changes."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor(name, npc) for name, npc in [
            ("Hayate", 100009400), ("Jiraiya", 100009500), ("Kaede", 100009600), ("Chocobo (Kaede)", 100009620)]],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550401_fortress_hall.png",
                               "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550401_fortress_hall.png", "bounds_native": [58, 58, 698, 1194],
                     "provenance": provenance}, "native": native,
        "status": "Individually authored native fortress scene with18 source-checked English panels, exact yellow field/sick bird/examining poses, original separate Kaede and bird, and distinct ninja departures. Intact-map room30 extension, root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "18 complete source-checked English panels.",
            "background": "One complete source-aligned hall clean plate with recorded black surround.",
            "objects": "Three exact complete source objects, no invented yellow animation or missing examining pose.",
            "map": "Room30 extension preserves original271202 and all prior rooms/members.",
            "runtime": "Native source ready for root compilation/staging. No test or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58],
        "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 1171.125,
        "translations_to_frame_128": [[1171.125, 0, 0], [1272.625, 0, 0]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection,
                              "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=digest),
        "existing_map_extension": extension,
        "map_evidence": ["build/release/beta/r55/scene-7550401-map-source.json", "build/release/beta/r55/scene-7550401-map-source-auto.json"],
        "actor_evidence": "build/release/beta/r55/scene-7550401-actor-source.json",
        "objects_evidence": "build/release/beta/r55/scene-7550401-objects-source.json",
        "departure_evidence": "Temporary/story-scene-planning/-XvYbAP2kU4-surprise-attack-departures.jpg",
        "yellow_field_motion": "build/release/beta/r55/scene-7550401-yellow-field-motion.json",
        "dialogue_pages": 18, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_surrender(value):
    """Father and son in pale woodland, with original animated native sunbeam."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550407"
    original = "data/client/files/common_lang/sd/map/71/Ver21_171010800.cpk"
    path = r.ROOT/"data/events/art/7550407-pale-woodland-background.png"
    report_path = "build/release/beta/r55/scene-7550407-generated-art.json"
    json.loads((r.ROOT/report_path).read_text(encoding="utf8"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:1283.625-1407.375", "generation_report": report_path,
        "source_bounds": [0, 0, 410, 565.014], "native_source_bounds": [0, 0, 621, 743],
        "coverage": "The initial guide includes a dialogue panel below its actual463px world. Later102.014px southward views reveal additional ground, making the actual source union621x743 native pixels.19px right and lower393px are generated continuation, not a claimed947px observed world.",
        "light": "Neutral diffuse background removes recorded transient bright patches before the exact existing native sunbeam overlay is added. Static tree/rock shading remains.",
        "limitations": "Neutralizing moving source lighting and generated lower terrain introduce texture/colour differences, recorded in the factual art report. Native overlay/render outcome awaits the completed-set test."}
    lines = [
        (1289.25, "Jiraiya", "...We will make a base here today."),
        (1292.75, "Hayate", "Yes... As you command, Father."),
        (1301.75, "Hayate", "(How many days has it been since we started searching...)"),
        (1307.625, "Hayate", "(Father has grown increasingly silent. He must be worried about Miyuki.)"),
        (1314.0, "Hayate", "(But... If Miyuki truly ran away and betrayed us... the reason she did that must be...)"),
        (1324.125, "Jiraiya", "Hayate... There is something... I must apologize to you for."),
        (1326.375, "Hayate", "What?"),
        (1334.5, "Jiraiya", "It is most probably the work of enemy agents that Miyuki kidnapped her mother and caused us to disperse our military strength."),
        (1340.25, "Jiraiya", "They must have... exploited the darkness within her heart."),
        (1347.125, "Hayate", "The darkness...within Miyuki's heart..."),
        (1350.875, "Hayate", "If so, this is something I must bear full responsibility for..."),
        (1361.0, "Jiraiya", "I knew... that you were terribly jealous of Miyuki..."),
        (1365.875, "Jiraiya", "...I was so eager to quickly impart my skills to both of you that I neglected to train your hearts."),
        (1371.125, "Jiraiya", "All of this happened because I have failed as a father."),
        (1376.875, "Jiraiya", "For that, I sincerely apologize."),
        (1383.625, "Hayate", "No, it is I who ought to be sorry for disrupting our family's harmony with my jealousy."),
        (1394.0, "Hayate", "When I see Miyuki again, I will apologize to her, from the bottom of my heart."),
        (1400.875, "Jiraiya", "I see. Well then...let us search a little more.")]
    ids = {"Hayate": 100009400, "Jiraiya": 100009500}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    bank = next(row["pJ56sAEo"] for row in map(json.loads,
        (r.ROOT/"data/mst_decoded/F_RESOURCE_MAP_MST.ndjson").read_text(encoding="utf8").splitlines())
        if row["Nnb20keZ"] == "400205")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music(bank)
    # Exact original room63/event1 sunbeam command, in the1033 reader format.
    #1102 is the effect TYPE, not a resource master.5111001 mounts its bank.
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001, 0, wait=False)
    script.face(200002, 0)
    script.move(200001, *xy(148, 114), 2)
    for index in range(18):
        if index == 5:
            script.camera(378, 760, 2, wait=False)
            script.move(200002, *xy(223, 288), 2, wait=False)
            script.move(200001, *xy(148, 287), 2)
            script.face(200001, 1, wait=False)
            script.face(200002, 2)
        elif index == 11:
            script.face(200002, 1)
            script.move(200002, *xy(297, 287), 2)
        elif index == 13:
            script.face(200002, 2)
            script.move(200002, *xy(223, 287), 2)
        script.say(index)
    script.face(200002, 1)
    script.move(200002, *xy(500, 287), 2, wait=False)
    script.pause(30)
    script.face(200001, 1)
    script.move(200001, *xy(500, 287), 2, wait=False)
    script.pause(60)
    width, height = 22, 26
    objects = [{"name": "complete neutral pale woodland base", "texture": digest, "provenance": provenance,
                "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58],
                           "scale_percent": 100, "layer": 1}]}]
    extension = {"resource_id": "271108", "cpk": original, "format_version": 1045,
                 "version": 21, "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()}
    native = {"format_version": 1033, "room_id": 27, "start_position": [27, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height],
        "existing_map_extension": extension, "map_resource_id": "271108", "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": [
            {"event_id": 200001, "npc_id": 100009400, "xy": xy(148, 37)},
            {"event_id": 200002, "npc_id": 100009500, "xy": xy(223, 157)}], **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:1283.625-1407.375",
            "dialogue": "18 complete source-checked original English panels; preserve Hayate's three parenthesized thoughts, exact repentance exchange and corrected OCR line order for I must apologize to you for.",
            "map": "Original271108 Ver21/171010800 remains bound. Local and archived map.bin SHA46d7a7030cba4f64b61d07b85b25bd327fe4b07accf29cf4c216a010d8f21e20 match. Original room set0,1,3,4,5,8,9,10,11,14,16,18,20,22,23,24,25,26 lacks27. Append only authored room27; preserve every original room/member and binding.",
            "actors": "Original complete Hayate/Jiraiya sheets. Hayate's initial southward approach37 to114 and later287 is source registered, not a teleport. The two move south to face one another, Jiraiya paces74 source pixels east during his admission and returns west to apologize. Higher colour errors under changing sunbeams are retained, not treated as evidence of different actors.",
            "camera": "Source first1285.625/1289.25 registers102.014px north of1324.125 with327/401 inliers. Native camera moves south134.15px once at the conversation relocation; later views retain the same camera, including both eastward departures.",
            "exit": "Actual1404.5-1407 departure contact shows Jiraiya leaving east first and Hayate following about30 native ticks later while the camera remains fixed. The final fade overlaps their ongoing walk; no invented extra turn or camera follow is added.",
            "effect": "Exact original common resource5111001: data/mst_decoded/F_RESOURCE_MST.ndjson9ZCEWn0z=5111001, mapEffect/mapEffect1_common_tutorial.cpk, F_RESOURCE_VERSION_MST_LOCALIZE version26. Existing full map_effect.ssbp sunbeam/anime and supporting PNGs are mounted explicitly through common_resource_ids. Opcode85 payload is the pinned original111010200 room63 event1 command already used by7500307.1102 is MapEffectSsbp effect TYPE(getType+b4), never an Exvius master.1033 payload omits only the>=1041 trailing mode byte. No generated light animation or engine change.",
            "scenery": provenance, "music": "Silent PCM proves desertedmetropolis400205 at1290.25/1348.125/1399.875 with0.829/0.747/0.682 and normal loop wraps. Reject inferred army cue. Evidence build/release/beta/r55/scene-755-authored-music-source.json. Working bank retained; no phone audibility claim.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion."}}
    fields = {"dialogue": dialogue, "actors": [_original_actor("Hayate", 100009400), _original_actor("Jiraiya", 100009500)],
        "authored_textures": [{"path": path.relative_to(r.ROOT).as_posix(), "name": "scene_7550407_pale_woodland.png",
                               "sha256": digest, "provenance": provenance}],
        "backdrop": {"texture_name": "scene_7550407_pale_woodland.png", "bounds_native": [58, 58, 698, 1194],
                     "provenance": provenance}, "native": native,
        "status": "Individually authored native woodland reconciliation with18 checked English pages, original sunbeam bank5111001 and two original ninja, source camera relocation and staggered eastward departure. Intact-map room27 extension; root compilation/staging and later playback pending.",
        "authoring_progress": {"dialogue": "18 complete checked panels including all parenthesized thoughts.",
            "background": "One neutral source-aligned woodland base; actual source coverage and generated margins explicit.",
            "effects": "Exact original native sunbeam/anime mounted from authoritative common5111001.",
            "runtime": "Native source ready for root compilation/staging. No test or playback pass."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58],
        "native_grid": [[1.515, 0, 0], [1.315, 0, 0]], "reference_seconds": 1285.625,
        "translations_to_frame_128": [[1285.625, 0, 0], [1324.125, 0, 102.014], [1394, 0, 102.014]]}
    r.work_report(mission).write_text(json.dumps({"scene": mission,
        "background_source": {"bounds_native": [58, 58, 698, 1194], "projection": projection, "generation_report": report_path},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects,
                         recorded_background_texture=digest),
        "existing_map_extension": extension, "common_resources": ["5111001"],
        "map_evidence": "build/release/beta/r55/scene-7550407-map-source.json",
        "camera_evidence": "build/release/beta/r55/scene-7550407-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550407-actor-source.json",
        "departure_evidence": "Temporary/story-scene-planning/-XvYbAP2kU4-surrender-departure.jpg",
        "dialogue_pages": 18, "commands": len(script.commands)}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_time_for_the_ninja(value):
    """Two crew departures, Yuri's cargo-lane approach and one smoke passage."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550707"
    lines = [
        (2318.0, "Crewman", "At the next port, we'll unload the mobility crystal."),
        (2325.75, "Crewman", "Ah, the box in storage room 3? It'll be good to get rid of all that weight."),
        (2337.375, "Yuri", "Heh heh... I heard that. Storage room 3, eh?"),
        (2345.125, "Yuri", "It's easy to escape notice when you just steal the occasional item from trading ships that call at many ports."),
        (2352.125, "Yuri", "All right... Let's do this! Wallslip!")]
    dialogue = [{"evidence_seconds": t, "display_name": name,
        "actor_npc_id": str(200102200 if name == "Crewman" else 100009000),
        "native_teller": name == "Crewman", "text": text} for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    original = "data/client/files/common_lang/sd/map/13/Ver46_113020100.cpk"
    extension = {"resource_id": "213201", "cpk": original, "format_version": 1045,
        "version": 46, "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()}
    source_map = json.loads((r.ROOT/"build/release/beta/r55/scene-7550707-map-source.json").read_text(encoding="utf8"))
    if source_map["candidates"][0]["room"] != 7:
        raise ValueError("The source ship registration changed")
    textures, objects = [], []
    bg = "data/events/art/7550707-ship-deck-background.png"
    bg_hash = hashlib.sha256((r.ROOT/bg).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7550707-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "-XvYbAP2kU4:2318-2355.25", "generation_report": generation,
        "original_gap": "Original room 7 has 90 timber/rail inliers but its stair cells reference atlas 20022, absent from the header and members, and its sea uses atlas 0. One targeted Data dump search found no complete usable package. Neither black area is represented as recovered source terrain.",
        "coverage": "The first 609 native pixels correspond to recorded world terrain above source dialogue y463 at measured scales 1.515/1.315. The 19-pixel right margin and lower continuation through 1385 pixels are adapted terrain. No source dialogue pane is treated as scenery.",
        "limitations": "One native generation produced the complete scene. The factual report retains its landmark fitting and reflected final lower texture. Generated plank grain, rail and water differ from source. No independent sea animation loop is claimed."}
    textures.append({"path": bg, "name": "scene_7550707_deck.png", "sha256": bg_hash, "provenance": scenery})
    objects.append({"name": "complete ship deck, stair, cargo lane and sea", "texture": bg_hash,
        "provenance": scenery, "parts": [{"rectangle": [0, 0, 640, 1385], "translation": [58, 58], "scale_percent": 100, "layer": 1}]})
    atlas = "data/events/art/7550707-original-ship-atlas.png"
    atlas_hash = hashlib.sha256((r.ROOT/atlas).read_bytes()).hexdigest()
    original_art = {"source": original+":mapchip_0023_001.png", "original_object": "room 7, object at [1276,1102], full 58x174 UV object [928,348]. Whole original PNG retained, no artwork partition.",
        "placement": "Measured source cargo stack at [229,188]. Foreground ownership preserves Yuri's recorded partial concealment while she walks north behind it."}
    textures.append({"path": atlas, "name": "scene_7550707_original_ship_atlas.png", "sha256": atlas_hash, "provenance": original_art})
    cargo = xy(229, 188)
    objects.append({"name": "original complete foreground cargo stack", "texture": atlas_hash,
        "provenance": original_art, "parts": [{"rectangle": [928, 348, 58, 174], "translation": [cargo[0]-928, cargo[1]-348], "scale_percent": 100, "layer": 4}]})
    smoke = json.loads((r.ROOT/"build/release/beta/r55/scene-7550707-smoke-ownership.json").read_text(encoding="utf8"))
    if hashlib.sha256((r.ROOT/smoke["path"]).read_bytes()).hexdigest() != smoke["sha256"]:
        raise ValueError("The complete smoke animation source changed")
    ground = xy(239, 252)
    actors = [
        {"event_id": 200001, "npc_id": 200102200, "xy": xy(111, 185), "layer": 3},
        {"event_id": 200002, "npc_id": 200102200, "xy": xy(148, 55), "layer": 3},
        {"event_id": 200003, "npc_id": 100009000, "xy": xy(227, 490), "layer": 3, "initial_visible": False},
        {"event_id": 200004, "event_kind": 0, "xy": [ground[0]-64, ground[1]-178],
         "image": {"atlas_id": 30004, "name": "scene_7550707_wallslip.png", "generated_strip": {"animation": "wallslip_smoke"},
            "sha256": smoke["native_strip_sha256"], "event_fields": [128, 192, 0, 0, 0, 0, 100],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 1, 8, 6, 0, 5, 0, 0).hex(), "page_flags_hex": "00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la105_event_grandnavigation.acb")
    script.face(200001, 3)
    script.face(200002, 0)
    script.face(200003, 3)
    script.say(0)
    script.say(1)
    script.window(False, wait=True, force=True)
    script.face(200001, 0)
    script.move(200001, *xy(111, 520), 3, wait=False)
    script.face(200002, 2)
    script.move(200002, *xy(111, 55), 2)
    script.face(200002, 0)
    script.move(200002, *xy(111, 520), 3)
    script.visible(200001, False)
    script.visible(200002, False)
    script.visible(200003, True)
    script.move(200003, *xy(227, 143), 3, vertical_first=True)
    script.face(200003, 2)
    script.move(200003, *xy(208, 143), 2)
    script.window(True)
    script.say(2)
    script.say(3)
    script.say(4)
    script.window(False, wait=True, force=True)
    script.visible(200004, True)
    script.pause(12)
    script.visible(200003, False)
    script.pause(36)
    script.visible(200004, False)
    script.pause(45)
    width, height = 22, 24
    native = {"format_version": 1033, "map_resource_id": "213201", "existing_map_extension": extension,
        "room_id": 23, "start_position": [23, 6, 10], "dimensions": [width, height],
        "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:2309.25-2357.375",
            "map": "Preserve authoritative 213201 and its original map/13 Ver46 binding. Append absent room 23 only. Original rooms 2-9 and 11-22, headers, member bytes and exploration events remain untouched. Generated fallback explicitly fills the missing original stair/sea atlas gap.",
            "dialogue": "Five complete English source panels. Recorded Crewman uses a scene-local teller; original Exvius Sailor 200102200 and Yuri 100009000 remain unchanged.",
            "actors": "Complete original sheets sampled through native UVs, not exported cells. Two sailor matches have 9.21/9.23 RGB error at source [111,185] and [148,55]. Both leave south, upper sailor first moves west to the stair lane. Yuri enters north through the cargo lane, is partially concealed by the original complete crate object and turns west at [208,143], match error 9.33. See actor-source and movement-contact evidence.",
            "effect": "One deliberate native generation supplies all eight complete smoke phases. Whole2D component ownership retains each plume and detached wisps, fixed ground registration and six-tick phases. Hide Yuri under the growing smoke and dissolve once, without claiming a proven opacity or Wallslip opcode or invented sound effect.",
            "camera": "Fixed ship composition. Original room registration supplies landmark evidence, measured original NPC scale remains 1.515/1.315. Authored blank canvas is 24 cells high to retain the full 1385-pixel portrait map window under the cinema panel.",
            "music": "Preserved Grand Navigation resource 400105, la105_event_grandnavigation.acb. Silent source 2316/2339/2350 correlations 0.757/0.818/0.749, offsets 4.123625/27.123625/38.123625, cue start 2311.876375. Bank bytes unchanged. See scene-7550707-music-source.json.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 normal completion. No engine edits."}}
    fields = {"actors": [_original_actor("Crewman", 200102200), _original_actor("Yuri", 100009000)],
        "dialogue": dialogue, "authored_textures": textures, "animation_assets": {"wallslip_smoke": smoke},
        "backdrop": {"texture_name": "scene_7550707_deck.png", "bounds_native": [58, 58, 698, 1443], "provenance": scenery},
        "native": native, "status": "Individually authored ship scene with five English pages, two original crew departures, Yuri's concealed approach and complete smoke passage. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "Five complete source-checked English pages.", "background": "Explicit missing-atlas fallback and retained original foreground cargo object.",
            "poses": "Original complete sailor/Yuri sheets and one generated eight-phase smoke animation with whole2D ownership.", "runtime": "Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "source_viewport": [1080, 1440], "normalized_viewport": [410, 720], "reference_seconds": 2355.25,
        "measured_source_native_viewport_height": 946.8, "source_world_coverage_native": [621, 609],
        "unrecorded_continuation": "19 pixels right and 776 pixels below the recorded world, including the full native portrait margin. Blue dialogue panel excluded."}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58, 58, 698, 1443], "projection": projection, "generation_report": generation},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=bg_hash),
        "existing_map_extension": extension, "original_map_evidence": "build/release/beta/r55/scene-7550707-map-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7550707-actor-source.json", "movement_evidence": "Temporary/story-scene-planning/7550707-movement-contact.jpg",
        "effect_evidence": ["build/release/beta/r55/scene-7550707-smoke-generated.json", "build/release/beta/r55/scene-7550707-smoke-ownership.json"],
        "music_evidence": "build/release/beta/r55/scene-7550707-music-source.json", "dialogue_pages": 5, "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_for_our_ancestors(value):
    """Held crystal, summoning speech and the recorded two armed ready stances."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550801"
    lines = [
        (2370.875, "Ohga", "I can't believe you really got a crystal."),
        (2379.5, "Ohga", "If you only channeled half of that drive and energy into your training, you'd be an impressive ninja..."),
        (2386.625, "Yuri", "Who cares! I have other things I want to do!"),
        (2394.5, "Yuri", "Okay, I'm going to summon Miyuki and the rest of her family now... *Mumble* *mumble*"),
        (2405.5, "Ohga", "Uh-oh, this isn't good. Monsters are being drawn by the energy going into the summoning!"),
        (2413.5, "Yuri", "Can't they sense the importance of what's going on here!? I'll just blast them all away!")]
    ids = {"Yuri": 100009000, "Ohga": 100009100}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text} for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    path = "data/events/art/7550801-bamboo-path-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7550801-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "-XvYbAP2kU4:2369-2417",
        "generation_report": generation, "coverage": "One targeted Data dump search found no usable original 297551 scene. Complete 640x1385 background follows the actual full world frame: 621x947 native source coverage, plus 19 pixels right and 438 pixels lower adapted terrain. Actors, UI and baked light shafts removed. Original native sunbeam supplies the moving light.",
        "limitations": "Generated soil, grove contours and pond rim differ from the recorded terrain. The factual report retains its nonuniform terrain landmark fitting, not a claim of recovered original pixels. NPCs and their source scale are not stretched."}
    textures = [{"path": path, "name": "scene_7550801_bamboo_path.png", "sha256": digest, "provenance": scenery}]
    objects = [{"name": "complete bamboo path, pond and flanking groves", "texture": digest, "provenance": scenery,
        "parts": [{"rectangle": [0, 0, 640, 1385], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7550801-ready-ownership.json").read_text(encoding="utf8"))
    assets["held_crystal_pose"] = json.loads((r.ROOT/"build/release/beta/r55/scene-7550801-held-crystal-ownership.json").read_text(encoding="utf8"))
    actors = [{"event_id": 200001, "npc_id": 100009000, "xy": xy(130, 207), "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100009100, "xy": xy(204, 251), "layer": 3}]
    def graphic(ident, name, pivot, animated):
        asset = assets[name]
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("A complete source-referenced pose animation changed")
        ground = xy(*pivot)
        spec = {"generated_strip": {"animation": name}} if animated else {"generated_frame": {"animation": name, "index": 0}}
        actors.append({"event_id": ident, "event_kind": 0,
            "xy": [ground[0]-asset["target_pivot"][0], ground[1]-asset["target_pivot"][1]],
            "image": {"atlas_id": 30000+ident-200000, "name": f"scene_7550801_{name}.png", **spec,
                "sha256": asset["native_strip_sha256"] if animated else asset["native_frame_sha256"][0],
                "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100],
                "page_image_hex": struct.pack(">hh7B", 0, 0, int(animated), 4 if animated else 1, 12 if animated else 0, 0, 3, 0, 0).hex(),
                "page_flags_hex": "00000000"}})
    graphic(200003, "held_crystal_pose", [163, 278], False)
    graphic(200004, "yuri_ready", [164, 281], True)
    graphic(200005, "ohga_ready", [238, 327], True)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la324_dungeon_temple2.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200002, 2)
    script.visible(200003, True)
    script.say(0)
    script.say(1)
    script.visible(200003, False)
    script.visible(200001, True)
    script.face(200001, 1)
    script.say(2)
    script.face(200001, 0)
    script.say(3)
    script.add(87)
    script.face(200002, 0)
    script.say(4, wait=False)
    script.pause(54)
    script.music("la304_dungeon_tower1.acb")
    script.add(1)
    script.visible(200001, False)
    script.visible(200004, True)
    script.say(5)
    script.window(False, wait=True, force=True)
    script.visible(200002, False)
    script.visible(200005, True)
    script.pause(90)
    width, height = 22, 24
    native = {"format_version": 1033, "map_resource_id": "297551", "room_id": 11, "start_position": [11, 6, 10],
        "dimensions": [width, height], "camera_origin": [58, 58], "camera_target": [378, 626], "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects,
        "actors": actors, **script.finish(),
        "provenance": {"source": "-XvYbAP2kU4:2367.25-2418.25",
            "dialogue": "Six complete English source panels, including the exact capitalized *Mumble* and lowercase *mumble*. Original Yuri and Ohga English NPC master names retained.",
            "actors": "Opening Yuri visibly holds a small gray faceted crystal in both hands. Her original sheet does not contain this action, so a single source-matched generated complete pose supplies it. The crystal disappears from view when she turns to Ohga. Ordinary Yuri/Ohga retain original complete walking sheets, measured positions [130,207] and [204,251], and native display scale. No separate floor crystal or visible monster sprite is invented.",
            "readiness": "Yuri turns into her armed stance before the last page, Ohga after it closes. Each different four-phase ready loop was made in one deliberate native generation call with its complete weapons, hair, body, feet and shadow. Uniform whole-silhouette scaling gives about 88-90 native head-to-ground pixels with measured ground pivots. Source reference spacing supplies twelve-tick frames; exact original independent loop period remains unproven. Generated head/weapon details remain explicit adaptations.",
            "camera": "Fixed composition. Masked 2369-to-2416 registration has 470 inliers and effectively zero displacement. Unmasked UI-only false identity fits to earlier bamboo shots are rejected; the newer camera's actual grove and pond are fully authored from its own frame.",
            "light": "Original common bank 5111001, Ver26_mapEffect1_common_tutorial.cpk, complete map_effect.ssbp sunbeam/anime. Proven original op85 payload, no baked beams or generated replacement light.",
            "music": "Original preserved temple2 resource 400324 at opening: source 2370/2384 correlations 0.834/0.821, offsets 3.210625/17.210625. Stop for the quiet transition. Tower1 resource 400304 begins around 2400.8855 during Ohga's threat page: source 2406/2412 correlations 0.727/0.704, offsets 5.1145/11.1145. Both banks unchanged. See scene-7550801-music-source.json.",
            "termination": "Standard native opcode8 dialogue and normal op24/op67/op4/op92 completion, no invented battle wave or engine change."}}
    fields = {"actors": [_original_actor("Yuri", 100009000), _original_actor("Ohga", 100009100)], "dialogue": dialogue,
        "authored_textures": textures, "animation_assets": assets, "backdrop": {"texture_name": "scene_7550801_bamboo_path.png", "bounds_native": [58, 58, 698, 1443], "provenance": scenery},
        "native": native, "status": "Individually authored six-page bamboo scene with held crystal, original actors, native sunbeam and both complete armed ready loops. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "Six complete source-checked English pages.", "background": "Complete generated current bamboo path and pond with explicit source/margin limits.",
            "poses": "Complete held-crystal pose and one generation per complete four-phase armed action, whole2D ownership only.", "runtime": "Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "source_viewport": [1080, 1440], "normalized_viewport": [410, 720], "reference_seconds": 2369,
        "measured_source_native_viewport_height": 946.8, "source_world_coverage_native": [621, 947]}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58, 58, 698, 1443], "projection": projection, "generation_report": generation},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest),
        "actor_evidence": "build/release/beta/r55/scene-7550801-actor-source.json", "camera_evidence": "build/release/beta/r55/scene-7550801-camera-source.json",
        "pose_evidence": ["build/release/beta/r55/scene-7550801-ready-ownership.json", "build/release/beta/r55/scene-7550801-held-crystal-ownership.json"],
        "music_evidence": "build/release/beta/r55/scene-7550801-music-source.json", "dialogue_pages": 6, "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_state_of_ninjutsu(value):
    """Post-fight conversation and staggered southward readying in the same glade."""
    import copy
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550806"
    lines = [
        (2448.375, "Ohga", "Nah, that may be a little hard to do. The crystal's attracting even monsters we've never seen before."),
        (2462.5, "Ohga", "Why're we trying to poke our noses into the affairs of these ancient people, anyway? We should run. It's not like anyone's gonna get mad at us."),
        (2467.25, "Yuri", "Bah! You know very well I'm not running anywhere."),
        (2475.125, "Ohga", "...Yeah, 'cos we've been hanging out since we were kids."),
        (2481.5, "Ohga", "Somehow, our lives seem hopelessly entwined. I'll stay with you until you finish what you want to do!"),
        (2485.25, "Yuri", "Heh heh heh... Let's do this!")]
    ids = {"Yuri": 100009000, "Ohga": 100009100}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text} for t, name, text in lines]
    origin = [86, 115]
    def xy(x, y):
        return [round(origin[0]+x*1.515), round(origin[1]+y*1.315)]
    base = next(s for s in value["scenes"] if s["mission_id"] == "7550801")
    path = "data/events/art/7550806-bamboo-path-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7550806-background-margin-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "-XvYbAP2kU4:2440-2491", "generation_report": generation,
        "reuse": "Accepted complete7550801 bamboo-path interior retained pixel for pixel. One native image edit adds only 32 pixels on its right for the 18.63-source-pixel east camera offset. No interior landmark, actor or texture scale change.",
        "coverage": "Whole672x1385 background at58,58. Current source origin is86,115, source shifts18.63east/43.54south. Original640x1385interior remains the approved source-based adaptation; added32pixel right margin is generated continuation beyond its coverage.",
        "limits": "Original generated grove/pond/soil deviations and lower continuation remain explicit. No independent water or crystal animation is claimed. Native original sunbeam supplies light."}
    textures = [{"path": path, "name": "scene_7550806_bamboo_path.png", "sha256": digest, "provenance": scenery}]
    objects = [{"name": "same complete bamboo path with native camera margin", "texture": digest, "provenance": scenery,
        "parts": [{"rectangle": [0, 0, 672, 1385], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    assets = {name: copy.deepcopy(base["animation_assets"][name]) for name in ("yuri_ready", "ohga_ready")}
    actors = [{"event_id": 200001, "npc_id": 100009000, "xy": xy(204, 229), "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100009100, "xy": xy(130, 251), "layer": 3, "initial_visible": False}]
    for ident, name, pivot in [(200003, "yuri_ready", [239, 303]), (200004, "ohga_ready", [164, 327]),
                               (200005, "yuri_ready", [239, 468]), (200006, "ohga_ready", [164, 444])]:
        asset = assets[name]
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("An accepted complete armed-ready source changed")
        ground = xy(*pivot)
        actors.append({"event_id": ident, "event_kind": 0, "xy": [ground[0]-52, ground[1]-96],
            "image": {"atlas_id": 30000+ident-200000, "name": f"scene_7550806_{name}_{ident}.png", "generated_strip": {"animation": name},
                "sha256": asset["native_strip_sha256"], "event_fields": [104, 112, 0, 0, 0, 0, 100],
                "page_image_hex": struct.pack(">hh7B", 0, 0, 1, 4, 12, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([406, 683])
    script.music("la320_dungeon_fortress1.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.visible(200003, True)
    script.visible(200004, True)
    script.pause(60)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200001, True)
    script.visible(200002, True)
    script.face(200001, 0)
    script.face(200002, 0)
    script.pause(30)
    script.face(200001, 2)
    script.face(200002, 1)
    script.say(0)
    script.say(1)
    script.face(200001, 0)
    script.say(2)
    script.say(3)
    script.say(4)
    script.face(200001, 2)
    script.say(5)
    script.window(False, wait=True, force=True)
    script.face(200001, 0)
    script.move(200001, *xy(204, 407), 3, wait=False)
    script.pause(72)
    script.face(200002, 0)
    script.move(200002, *xy(130, 373), 3, wait=False)
    script.pause(12)
    script.visible(200001, False)
    script.visible(200005, True)
    script.pause(42)
    script.visible(200002, False)
    script.visible(200006, True)
    script.pause(60)
    width, height = 22, 24
    native = {"format_version": 1033, "map_resource_id": "297551", "room_id": 12, "start_position": [12, 7, 11],
        "camera_origin": origin, "camera_target": [406, 683], "dimensions": [width, height], "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors,
        **script.finish(), "provenance": {"source": "-XvYbAP2kU4:2439-2492.5",
            "boundary": "Source2421-2438 is recorded battle UI, not story dialogue. The actual native cinematic resumes around2439 with both characters armed, then standing and turning toward each other before the first Nah page. All six complete story pages are retained; no battle screen or player party is copied into the story.",
            "dialogue": "Six complete English source panels, source spelling/wording retained, original Yuri and Ohga English NPC master names.",
            "actors": "Original complete NPC sheets at sourceYuri[204,229],Ohga[130,251]. After two Ohga pages Yuri faces front to refuse running, then turns west again for the final agreement. The unbounded front-pose texture match on unrelated dirt is rejected; source-bounded front match retains the unchanged actor position under moving sunbeams.",
            "movement": "Yuri leads south, source2488.5[204,314],2489[204,379],arrivingnear[204,407]; Ohga follows after about1.2seconds, source2489.5[130,307],ending[130,373]. Native speed3matches about130sourcepixels/second at measured1.315Yscale. Their ready graphics use actual final ground pivots[239,468]and[164,444], with separately retained full bodies/weapons/shadows. Dialogue dwell time is not used as movement duration.",
            "readiness": "Same accepted whole four-phase Yuri/Ohga actions from7550801, no new generation or slicing. Initial post-fight armed stance returns to ordinary sheets; both ready again after their staggered southward paths. Distinct ready graphics retain source-specific ground placement rather than stretching sprites.",
            "camera": "Masked world landmarks register to2369with193inliers, translation18.62X/43.50Y, and2416with244inliers,18.63X/43.57Y. Fixed current camera through2490has454inliers, effectivelyzero displacement. Origin86,115is the rounded measured projection, target406,683uses the established320,568offset. Only32new background edge pixels are generated.",
            "light": "Original common5111001 sunbeam/anime with the verified native op85 payload. No new crystal effect, ground prop or visible monster is invented.",
            "music": "Original preserved Fortress1 resource400320, la320_dungeon_fortress1.acb. Source2440/2448/2465/2482correlations0.719/0.774/0.737/0.744, offsets1.633125/9.633125/26.633/43.633125, continuous cue start2438.366875. Bank bytes unchanged. See scene-7550806-music-source.json.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 normal completion. No engine edits or added battle wave."}}
    fields = {"actors": [_original_actor("Yuri", 100009000), _original_actor("Ohga", 100009100)], "dialogue": dialogue,
        "authored_textures": textures, "animation_assets": assets, "backdrop": {"texture_name": "scene_7550806_bamboo_path.png", "bounds_native": [58, 58, 730, 1443], "provenance": scenery},
        "native": native, "status": "Individually authored six-page post-fight bamboo scene, source camera offset, original actor turns, staggered southward paths and both armed-ready loops. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "Six complete original English pages, cinematic starts after battle UI.", "background": "Accepted complete bamboo interior retained, only newly exposed right margin generated.",
            "poses": "Original walking sheets plus accepted whole armed-ready loops reused directly.", "runtime": "Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells": [width, height], "origin_native": origin, "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "source_viewport": [1080, 1440], "normalized_viewport": [410, 720], "reference_seconds": 2448.375, "measured_source_native_viewport_height": 946.8,
        "translation_to_7550801_source": [18.63, 43.54], "camera_evidence": "build/release/beta/r55/scene-7550806-camera-source.json"}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58, 58, 730, 1443], "projection": projection, "generation_report": generation},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest),
        "actor_evidence": "build/release/beta/r55/scene-7550806-actor-source.json", "boundary_evidence": "Temporary/story-scene-planning/7550806-boundary-contact.jpg",
        "music_evidence": "build/release/beta/r55/scene-7550806-music-source.json", "dialogue_pages": 6, "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_after_months_and_years(value):
    """The original family ensemble, two measured fades and modern reflections."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550808"
    lines = [
        (2550.5, "Yuri", "*Huff*... *Wheeze*... I did it... I summoned...them all..."),
        (2557.875, "Miyuki", "Father, Mother... ...Brother."),
        (2565.5, "Ohga", "Grr... Only Miyuki went well because she has a scroll..."),
        (2574.375, "Yuri", "Sorry, Miyuki... Sorry I couldn't let you speak with them..."),
        (2588.125, "Miyuki", "...Ninja from the distant future. What you have done... is more than enough for me."),
        (2600.25, "Miyuki", "Everyone was... smiling. Nothing could bring me more happiness than seeing that."),
        (2603.875, "Miyuki", "...Thank you."),
        (2614.0, "Yuri", "Someone actually... thanked me."),
        (2627.375, "Ohga", "I know this is gonna sound weird coming from me, but... we're really living in a blessed era, huh?"),
        (2635.625, "Yuri", "...I guess taking training seriously once in a while doesn't seem so bad after all."),
        (2639.875, "Ohga", "So the delinquent ninja's seen the light?"),
        (2649.5, "Yuri", "But then again... since it's so peaceful and everything, who's gonna get mad at me for skipping training?"),
        (2654.0, "Ohga", "Boy, oh boy. Now that's the Yuri I know."),
        (2661.875, "Ohga", "I have to say, that was intense, though. Maybe I should go home sometimes, too...")]
    ids = {"Yuri": 100009000, "Ohga": 100009100, "Miyuki": 100009200}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text} for t, name, text in lines]
    def xy(x, y):
        return [round(58+x*1.515), round(58+y*1.315)]
    path = "data/events/art/7550808-bamboo-reunion-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7550808-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "-XvYbAP2kU4:2542-2669.5", "generation_report": generation,
        "source_gap": "Existing negative Data dump evidence establishes missing 297551 scene artwork. Current full source is a distinct reunion clearing, not the prior same-looking path. Weak11/13inlier repeated-leaf matches to older views are rejected.",
        "coverage": "Complete640x1385background: source621x947native world coverage, plus19pixels right and438lower adapted continuation. Corrected full outer geometry retains both left segmented trunks, lower-right trunk, curved grove and all three actual ponds. Actors/UI/baked beams removed; original native sunbeam supplies light.",
        "limits": "Initial export cropped source trunks and enlarged two ponds. One deliberate native edit corrects those exact defects; both calls/history remain factual. Landmark fitting is approximate and foliage partly obscures the left pond. Generated contours/soil differ from source, no recovered original tile claim."}
    textures = [{"path": path, "name": "scene_7550808_reunion.png", "sha256": digest, "provenance": scenery}]
    objects = [{"name": "complete three-pond bamboo reunion clearing", "texture": digest, "provenance": scenery,
        "parts": [{"rectangle": [0, 0, 640, 1385], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7550808-fade-ownership.json").read_text(encoding="utf8"))
    actors = [
        {"event_id": 200001, "npc_id": 100009000, "xy": xy(204, 164), "layer": 3},
        {"event_id": 200002, "npc_id": 100009100, "xy": xy(148, 142), "layer": 3},
        {"event_id": 200003, "npc_id": 100009200, "xy": xy(111, 295), "layer": 3},
        {"event_id": 200004, "npc_id": 100009400, "xy": xy(223, 251), "layer": 3},
        {"event_id": 200005, "npc_id": 100009500, "xy": xy(260, 295), "layer": 3},
        {"event_id": 200006, "npc_id": 100009300, "xy": xy(223, 339), "layer": 3}]
    for name, first in [("family_fade", 200020), ("miyuki_fade", 200040)]:
        asset = assets[name]
        if hashlib.sha256((r.ROOT/asset["path"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("An identity-preserving whole fade source changed")
        for index in range(asset["frame_count"]):
            ident = first+index
            actors.append({"event_id": ident, "event_kind": 0, "xy": asset["native_origin"],
                "image": {"atlas_id": 30000+ident-200000, "name": f"scene_7550808_{name}_{index}.png", "generated_frame": {"animation": name, "index": index},
                    "sha256": asset["native_frame_sha256"][index], "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100],
                    "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 0, 0).hex(), "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la329_la2_a010_event_Prelude.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001, 0)
    script.face(200002, 0)
    script.face(200003, 1)
    for ident in (200004, 200005, 200006):
        script.face(ident, 2)
    script.pause(60)
    script.say(0)
    script.say(1)
    script.window(False, wait=True)
    for ident in (200004, 200005, 200006):
        script.visible(ident, False)
    for index in range(9):
        script.visible(200020+index, True)
        script.pause(15)
        script.visible(200020+index, False)
    script.say(2)
    script.window(False, wait=True)
    script.move(200001, *xy(204, 273), 2)
    script.face(200001, 2)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)
    script.window(False, wait=True)
    script.visible(200003, False)
    for index in range(8):
        script.visible(200040+index, True)
        script.pause(18)
        script.visible(200040+index, False)
    script.say(7)
    script.window(False, wait=True)
    script.move(200002, *xy(148, 207), 2)
    script.music("la201_town_village.acb")
    script.say(8)
    script.say(9)
    script.say(10)
    script.face(200001, 3)
    script.say(11)
    script.say(12)
    script.face(200002, 1)
    script.say(13)
    script.window(False, wait=True, force=True)
    script.pause(60)
    width, height = 22, 24
    native = {"format_version": 1033, "map_resource_id": "297551", "room_id": 13, "start_position": [13, 6, 10],
        "camera_origin": [58, 58], "camera_target": [378, 626], "dimensions": [width, height], "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors,
        **script.finish(), "provenance": {"source": "-XvYbAP2kU4:2541-2669.5",
            "boundary": "Source2538.5-2540isconnecting/loading. The actual clearing opens with all six figures already present. No unrecorded arrival spell, summoning mechanism or extra page is invented. The written plan's15frame count has14actual listed/source-checked dialogue pages.",
            "dialogue": "Fourteen complete source English panels, exact Huff/Wheeze stage directions and ellipsis wording retained. Original English NPC names and Exvius IDs remain unchanged.",
            "actors": "Original full Yuri000,Ohga100,Miyuki200,Chizuru300,Hayate400,Jiraiya500sheets. Hayate is the brown-haired scarf figure at source223,251; Jiraiya the blond spiky-haired figure at260,295; Chizuru blue-haired at223,339; Miyuki at111,295facesEast. Unbounded ancestor matches onto dirt/other figures are rejected. Source whole-pose geometry and original2Dalpha components establish the foreground identities.",
            "fade_identity": "One native generation authors all nine phases of the synchronized three-family fade, a separate one authors all eight phases of Miyuki's later fade. Exact original RGB, full hair/hands/feet/shadows and1.86native display geometry survive whole-source integration. Original full2Dconnected pose silhouettes are selected by their own alpha components and cropped only to their individual bounds with padding, never grid/row/gap cuts. Family phase explicitly owns all three separate complete bodies together. Export normalization is exactly1.0, frame placement preserves source geometry.",
            "alpha_timing": "Family fade sampled2560.25-2562.25at0.25seconds, native15ticks/phase, relative medians0.9503,0.8589,0.6870,0.5335,0.4716,0.3677,0.2751,0.1578,0.0433. Miyuki fade sampled2606.2-2608.3at0.3seconds, native18ticks/phase, relative alpha0.9921,0.9242,0.7323,0.6669,0.5745,0.4152,0.2537,0.1410. Both hide fully afterward. Native moving-sunbeam residual is documented in the source-alpha evidence; no opacity opcode is guessed.",
            "movement": "After the failed three-family summon, Yuri walks109sourcepixels south to204,273and turnsWest to Miyuki. After Miyuki's thanks/fade and Yuri's reflection, Ohga approaches65sourcepixels south to148,207. Yuri facesNorth for her renewed excuse to skip training; Ohga turnsEast for the final private thought. Initial figures are held in their actual distinct ensemble positions.",
            "camera": "Fixed new clearing,786source landmark inliers between2550.5and2635.625with effectivelyzero movement. Prior weak repeated-foliage matches are rejected. Complete outer trunks/ponds and native portrait coverage remain in the approved current background.",
            "music": "Preserved Prelude329atopening: source2543/2553/2563/2577/2600correlations0.637/0.716/0.790/0.818/0.731, advancing offsets2.384375through59.384375. Village201startsaround2616.147125afterMiyuki'sfade/reflection: source2618/2645/2660correlations0.600/0.663/0.613, offsets1.852875/28.852875/43.852875. Both banks unchanged. See scene-7550808-music-source.json.",
            "light": "Original common5111001 sunbeam/anime through the exact proven op85 payload, no generated light or new crystal prop.",
            "termination": "Standard native opcode8 dialogue and normal op24/op67/op4/op92 completion. No engine edits, version change, build or runtime claim."}}
    fields = {"actors": [_original_actor(name, ident) for name, ident in [("Yuri",100009000),("Ohga",100009100),("Miyuki",100009200),("Chizuru",100009300),("Hayate",100009400),("Jiraiya",100009500)]],
        "dialogue": dialogue, "authored_textures": textures, "animation_assets": assets,
        "backdrop": {"texture_name": "scene_7550808_reunion.png", "bounds_native": [58, 58, 698, 1443], "provenance": scenery}, "native": native,
        "status": "Individually authored fourteen-page ancestral reunion, original family identities, measured synchronized family fade, Miyuki's separate thanks/fade and modern reflection movement. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "Fourteen actual complete source-checked English pages.", "background": "Complete corrected three-pond clearing and outer trunks, explicit source/margin limits.",
            "poses": "Original full sheets plus exact-RGB whole2Dforegrounds integrated into one generation per complete fade animation.", "runtime": "Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells": [width, height], "origin_native": [58, 58], "native_grid": [[1.515, 0, 0], [1.315, 0, 0]],
        "source_viewport": [1080, 1440], "normalized_viewport": [410, 720], "reference_seconds": 2542, "measured_source_native_viewport_height": 946.8,
        "source_world_coverage_native": [621, 947], "camera_evidence": "build/release/beta/r55/scene-7550808-camera-source.json"}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58, 58, 698, 1443], "projection": projection, "generation_report": generation},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest),
        "actor_evidence": "build/release/beta/r55/scene-7550808-actor-source.json", "boundary_evidence": "Temporary/story-scene-planning/7550808-boundary-contact.jpg",
        "foreground_evidence": "build/release/beta/r55/scene-7550808-original-foreground-ownership.json", "alpha_evidence": "build/release/beta/r55/scene-7550808-alpha-source.json",
        "fade_evidence": "build/release/beta/r55/scene-7550808-fade-ownership.json", "music_evidence": "build/release/beta/r55/scene-7550808-music-source.json", "dialogue_pages": 14,
        "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_the_secret(value):
    """Ayaka's departure, Sakura's stair entrance and Ohga's actual private concern."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550901"
    lines = [
        (2694.0, "Ayaka", "Yuri! Ohga! Skipping out on training again..."),
        (2698.875, "Ayaka", "You two are going to make Goken cry one day."),
        (2707.75, "Sakura", "What's this? I drop by after such a long time, and there you are, making a racket."),
        (2717.5, "Ayaka", "Mistress Sakura! It is because the younger ones are skipping their training on the traditional techniques."),
        (2723.875, "Sakura", "That sounds like a tricky thing to solve indeed. Well, take your time and it'll work out some day."),
        (2730.875, "Ayaka", "Mistress, you are always so laid back about everything!"),
        (2735.125, "Ohga", "Hey! It's granny Sakura!"),
        (2744.125, "Sakura", "Who said you could call me \"granny\"!? I know that voice. You're Ohga, the weirdo who's trying to make feudal fashion happen, right?"),
        (2752.125, "Ohga", "You came at just the right time! I needed to consult you on something!"),
        (2759.375, "Ohga", "So, like... there's something I've been finding hard to tell Yuri lately..."),
        (2767.375, "Sakura", "The same Yuri you're always hanging out with?"),
        (2774.25, "Ohga", "Yeah, but still! It's just...the more we hang out, the harder it is to say."),
        (2781.25, "Sakura", "How about this. Go on an expedition together or something, and then you can tell her."),
        (2789.0, "Sakura", "Considering your abilities, that would be good training, as well. Two birds with one stone!"),
        (2799.625, "Yuri", "Heeeey! It's granny Sakura!"),
        (2804.625, "Sakura", 'Stop calling me "granny"! Where are your manners!?'),
        (2812.625, "Ohga", "Yuri! Granny Sakura said it'd be better training for us if we went on an expedition together!"),
        (2817.5, "Yuri", "Hmm? If we did that, nobody would scold us even if we skipped a lesson or two, right?"),
        (2825.0, "Sakura", "That's exactly what it means! So let's hurry up and get going already."),
        (2832.875, "Yuri", "Granny can't possibly be wrong about something like this, so okay! We're going!")]
    ids = {"Ayaka": 100005300, "Sakura": 100000600, "Ohga": 100009100, "Yuri": 100009000}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": name == "Sakura", "text": text} for t, name, text in lines]
    def xy(x, y, pan=0):
        return [round(58+x*1.515), round(58+(86.97+pan+y)*1.315)]
    middle, final = 130.50, 43.52
    original = next(s for s in value["scenes"] if s["mission_id"] == "7550301")["native"]["existing_map_extension"]
    extension = dict(original)
    path = "data/events/art/7550901-temple-courtyard-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7550901-background-margin-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "-XvYbAP2kU4:2684.25-2840.25", "generation_report": generation,
        "reuse": "Same complete accepted7550208temple courtyard,863current source world inliers to679.5. Initial current camera is86.97sourcepixels farther south. Preserve all727040accepted interior pixels, zero mismatches; one native edit adds432lower pixels for actual portrait camera coverage.",
        "original_gap": "Known original271202room26/16matches are rejected after complete rendering: unrelated house/interior rooms, no red-column courtyard. Original map bytes and binding remain untouched, a new room31is appended.",
        "coverage": "Whole640x1568background at58,58. Current camera origin starts58,172, pans to58,344thenreturns to58,230. All accepted stair/pillar/stone-path geometry is unchanged. New lower432pixels explicitly continue terrain beyond prior source coverage.",
        "limits": "Accepted generated removals/terrain contours and the added lower garden continuation remain explicit adaptations. No NPC stretching, sprite replacement, reflected bands or source dialogue pane as scenery."}
    textures = [{"path": path, "name": "scene_7550901_temple_courtyard.png", "sha256": digest, "provenance": scenery}]
    objects = [{"name": "complete accepted temple courtyard with lower native margin", "texture": digest, "provenance": scenery,
        "parts": [{"rectangle": [0, 0, 640, 1568], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    actors = [
        {"event_id": 200001, "npc_id": 100005300, "xy": xy(151, 251), "layer": 3},
        {"event_id": 200002, "npc_id": 100000600, "xy": xy(166, 420, middle), "layer": 3, "initial_visible": False,
            "event_fields": [64, 64, 23, 52, 58, 58, 186]},
        {"event_id": 200003, "npc_id": 100009100, "xy": xy(185, -100, final), "layer": 3, "initial_visible": False},
        {"event_id": 200004, "npc_id": 100009000, "xy": xy(450, 273, final), "layer": 3, "initial_visible": False}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 740])
    script.music("la214_la2_a006_town_F.acb")
    script.face(200001, 2)
    script.face(200002, 3)
    script.face(200003, 0)
    script.face(200004, 2)
    script.say(0)
    script.face(200001, 3)
    script.say(1)
    script.face(200001, 0)
    script.say(2, wait=False)
    script.camera(378, 912, 2, wait=False)
    script.visible(200002, True)
    script.move(200002, *xy(166, 311, middle), 2, wait=False)
    script.add(1)
    script.move(200001, *xy(170, 207, middle), 2, wait=False, vertical_first=True)
    script.move(200002, *xy(166, 273, middle), 2)
    script.add(1)
    script.say(3)
    script.say(4)
    script.face(200001, 2)
    script.face(200002, 2)
    script.say(5, wait=False)
    script.move(200001, *xy(-60, 207, middle), 3, wait=False)
    script.add(1)
    script.visible(200001, False)
    script.face(200002, 3)
    script.camera(378, 798, 2, wait=False)
    script.move(200002, *xy(166, 208, final), 2, wait=False)
    script.say(6, wait=False)
    script.visible(200003, True)
    script.move(200003, *xy(185, 120, final), 2, wait=False)
    script.add(1)
    for index in range(7, 14):
        script.say(index)
    script.visible(200004, True)
    script.move(200004, *xy(330, 273, final), 4)
    script.add(70, script.actor(200004)+struct.pack(">4i", 1, 80, 0, 0), wait=False)
    script.move(200004, *xy(241, 273, final), 4, wait=False)
    script.face(200003, 1)
    script.face(200002, 1)
    script.say(14)
    script.say(15)
    script.face(200003, 0)
    script.face(200004, 3)
    for index in range(16, 20):
        script.say(index)
    script.window(False, wait=True, force=True)
    script.face(200004, 2)
    script.face(200003, 1)
    script.move(200004, *xy(167, 273, final), 4, wait=False)
    script.move(200003, *xy(204, 120, final), 2, wait=False)
    script.pause(15)
    script.face(200003, 0)
    script.move(200003, *xy(204, 720, final), 2, wait=False)
    script.pause(13)
    script.face(200004, 0)
    script.move(200004, *xy(167, 800, final), 3, wait=False)
    script.face(200002, 0)
    script.pause(220)
    width, height = 22, 28
    native = {"format_version": 1033, "map_resource_id": "271202", "existing_map_extension": extension,
        "room_id": 31, "start_position": [31, 6, 12], "camera_origin": [58, 172], "camera_target": [378, 740], "dimensions": [width, height],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors,
        **script.finish(), "provenance": {"source": "-XvYbAP2kU4:2684.25-2840.25",
            "dialogue": "Twenty actual complete English panels. The written plan's Otogiri-lineage description is incorrect for this recording: the real scene is Ayaka scolding, then Ohga asking Sakura how to tell Yuri something. No invented revelation or absent dialogue is substituted. Existing English NPC masters are retained; source-local Sakura teller avoids exposing internal1stSakuraform text.",
            "map": "Preserve original authoritative271202, Ver25_171020200.cpk,format1045. Original room set lacks31, prior authored extensions29/30retained. Add room31only, same original CPK hash/extension metadata as prior two scenes, no existing member/room/header mutation.",
            "sakura": "Whole original first-form Sakura100000600,448x512RGBA, seven64pxcolumns. Source64pxframe matches16.55/18.21RGBerror and later17.15/19.09. Verified event frame width/height64, collision23,52,58,58and display186unchanged. Metadata64:64,16,6,1does not prove timing semantics: bounded pinned getImageInfo only returns stored string and checkPage reads native page settings. Parent directed retaining normal timing defaults, no guessed16/6/1override. No sprite sheet partition or custom replacement identity.",
            "movement": "Ayaka begins at151,251facingWest, turnsNorth for her second line, thenSouth toward Sakura's offscreen voice. Camera pans130.50sourcepixels south while Sakura climbs in from the lower stair. Ayaka approaches170,207and Sakura166,273in that camera. Ayaka walksWest while complaining. Sakura then walksNorth to166,208in the final camera while it returns86.98sourcepixels north. Ohga entersNorth and stops185,120. Yuri entersEast, shows the proven native exclamation, and stops241,273; Sakura/Ohga turn to her. Final Yuri crossesWest to the central stair lane167and exitsSouth first; Ohga shiftsEast to204and followsSouth. Sakura remains and turnsSouth to watch.",
            "reaction": "Original already-proven GL9 opcode70, actor200004,icon1,duration80ticks,zero offsets. Same native payload used by earlier authored source exclamations, no new artwork or guessed effect opcode.",
            "camera": "863world inliers establish2694relative to679.5at+86.97Y;1060inliers establish relation to1060.625. Source2707/2717camera130.50south,973/915inliers. Source2735/2799camera43.52south of initial,1203/1111inliers. Absolute native targets740,912,798use existing320,568offset. Largest target912requires28blank58pxrows for full portrait viewport; backdrop extends to1626native.",
            "music": "Preserved TownF resource400214,la214_la2_a006_town_F.acb. Source2695/2736/2790/2825correlations0.923/0.904/0.841/0.913, advancing offsets11.135875/52.135875with original65.454-second loop wraps. Bank bytes unchanged. See scene-7550901-music-source.json.",
            "termination": "Standard native opcode8 dialogue and op24/op67/op4/op92 completion. Final southward departure continues under black fade; no engine changes or runtime pass claimed."}}
    actor_rows = [_original_actor(name, ident) for name, ident in [("Ayaka",100005300),("Sakura",100000600),("Ohga",100009100),("Yuri",100009000)]]
    actor_rows[1]["native_sprite_frames"] = {"width": 64, "height": 64, "sheet_dimensions": [448,512], "columns": 7,
        "reader_evidence": "build/release/beta/r55/scene-755-large-npc-frame-correction.json", "source_evidence": "build/release/beta/r55/scene-7550901-actor-source.json",
        "preserved": "Original master/collision/display scale and existing normal page timing. Metadata interval/pattern interpretation remains unproven and is not applied."}
    fields = {"actors": actor_rows, "dialogue": dialogue, "authored_textures": textures,
        "backdrop": {"texture_name": "scene_7550901_temple_courtyard.png", "bounds_native": [58,58,698,1626], "provenance": scenery}, "native": native,
        "status": "Individually authored twenty-page courtyard scene, actual Ayaka/Sakura/Ohga/Yuri staging, source camera pans, original64pxSakura, native exclamation and final stair departures. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "Twenty actual complete English source panels, incorrect plan narrative replaced by actual recording.", "background": "Accepted complete courtyard interior retained exactly, generated432pixel lower margin only.",
            "poses": "Four whole original NPC sheets, verified64pxSakura frame and original native reaction icon.", "runtime": "Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells": [width,height], "origin_native": [58,58], "camera_origin_native": [58,172], "native_grid": [[1.515,0,0],[1.315,0,0]],
        "source_viewport": [1080,1440], "normalized_viewport": [410,720], "reference_seconds": 2694, "translations_to_7550208_reference": [[2694,0,86.97],[2707.75,0,217.47],[2735.125,0,130.49]],
        "measured_source_native_viewport_height": 946.8, "camera_evidence": "build/release/beta/r55/scene-7550901-camera-source.json"}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58,58,698,1626], "projection": projection, "generation_report": generation},
        "geometry": dict(projection, observed_cells=native["terrain"], objects=objects, recorded_background_texture=digest), "existing_map_extension": extension,
        "actor_evidence": "build/release/beta/r55/scene-7550901-actor-source.json", "movement_evidence": "Temporary/story-scene-planning/7550901-movement-contact.jpg",
        "original_map_evidence": "build/release/beta/r55/scene-7550901-map-source.json", "music_evidence": "build/release/beta/r55/scene-7550901-music-source.json",
        "dialogue_pages": 20, "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_sad_side_of_lineage(value):
    """The complete forest approach, lake-bank camera changes and actual confession."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7550907"
    lines = [
        (2967.75, "Yuri", "*Sigh*! That was tough! Things are just so different the farther you get from town."),
        (2982.0, "Ohga", "By the way, Yuri. I went back to my hometown for a bit the other day."),
        (2987.875, "Yuri", "Yeah? You get yelled at as usual?"),
        (2995.375, "Ohga", "Sure, they totally bit my head off... Wait. That doesn't really matter."),
        (3002.375, "Ohga", "The thing is... I found some old documents in our storeroom, too."),
        (3005.375, "Yuri", "Something like Miyuki's scroll?"),
        (3015.625, "Ohga", "Apparently... I descended from the family of Otogiri. You know, the one that appeared in Miyuki's story?"),
        (3022.875, "Yuri", "No way!? Are you serious!?"),
        (3032.25, "Ohga", "That woman really did a number on Miyuki and her family, and it was just hard for me to say..."),
        (3034.75, "Yuri", "Why would it bother you, though?"),
        (3040.25, "Ohga", "How can you be so nonchalant about this!?"),
        (3051.125, "Yuri", "If you're so curious about it, we should look into Otogiri's story as well. I'm sure she had her reasons too."),
        (3060.75, "Ohga", "Sigh... you're right. Man, now I feel like a moron for struggling with the news for so long."),
        (3063.625, "Yuri", "You ARE a moron."),
        (3073.0, "Ohga", "Hahah! You wound me with your words! Well then, let's head back and see if we can't find any clues!")]
    ids = {"Yuri": 100009000, "Ohga": 100009100}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "text": text} for t, name, text in lines]
    views = {"opening": [58,230], "lake": [815,230], "shore": [984,230], "final": [984,58]}
    def xy(x, y, view="opening"):
        ox, oy = views[view]
        return [round(ox+x*1.515), round(oy+y*1.315)]
    path = "data/events/art/7550907-forest-lake-panorama.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7550907-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": "-XvYbAP2kU4:2954.5-3076.625", "generation_report": generation,
        "source_gap": "Reuse the already confirmed missing297551Data dump evidence, no repeated filename searches. One deliberate native generation recreates the entire connected forest approach and later lake bank from three actual full-world views.",
        "projection": "Background1568x1500at58,58. Source2954.5view maps to background0,172;2962to757,172;3075to926,0. Measured full camera walk611.27sourcepixelsEast and130.49North, independent scales1.515/1.315. All recorded connected terrain coverage is retained, no collage or room switch.",
        "coverage": "Recorded full-world union approximately1547x1119native, plus21pixels right and381lower adapted continuation for portrait coverage. All actor/UI/light/mist overlays removed from terrain; original native sunbeam supplies light.",
        "limits": "Generated canopy/tree/bank/soil contours and shoreline details differ from recording. Whole returned map was fitted using terrain landmarks without cropping, factual report retains that adaptation. No independent lake-water cycle is claimed."}
    textures = [{"path": path, "name": "scene_7550907_forest_lake.png", "sha256": digest, "provenance": scenery}]
    objects = [{"name": "complete forest path to blue lake bank panorama", "texture": digest, "provenance": scenery,
        "parts": [{"rectangle": [0,0,1568,1500], "translation": [58,58], "scale_percent": 100, "layer": 1}]}]
    actors = [{"event_id": 200001, "npc_id": 100009000, "xy": xy(167,251), "layer": 3},
              {"event_id": 200002, "npc_id": 100009100, "xy": xy(62,316), "layer": 3}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,798])
    script.music("la312_dungeon_beach1.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001,1)
    script.face(200002,1)
    script.camera(1135,798,2,wait=False)
    script.move(200001,*xy(167,251,"lake"),2,wait=False)
    script.move(200002,*xy(130,316,"lake"),2)
    script.face(200001,0)
    script.face(200002,3)
    script.say(0)
    script.face(200001,1)
    script.camera(1304,798,2,wait=False)
    script.move(200001,*xy(185,251,"shore"),2)
    script.face(200001,3)
    script.move(200001,*xy(185,99,"shore"),2,wait=False)
    script.add(70,script.actor(200002)+struct.pack(">4i",5,80,0,0),wait=False)
    script.pause(80)
    script.move(200002,*xy(130,294,"lake"),2)
    script.face(200002,1)
    script.move(200002,*xy(167,294,"shore"),3)
    script.face(200002,3)
    script.camera(1304,626,2,wait=False)
    script.move(200002,*xy(167,294,"final"),2)
    script.say(1)
    script.face(200001,0)
    for index in range(2,6):
        script.say(index)
    script.add(87)
    script.say(6)
    script.add(70,script.actor(200001)+struct.pack(">4i",1,80,0,0),wait=True)
    script.say(7)
    script.music("la312_dungeon_beach1.acb")
    script.face(200002,0)
    script.say(8)
    script.say(9)
    script.face(200002,3)
    script.say(10)
    script.say(11)
    script.face(200001,2)
    script.move(200001,*xy(148,229,"final"),2)
    script.face(200001,0)
    script.say(12)
    script.say(13)
    script.say(14)
    script.window(False,wait=True,force=True)
    script.face(200001,0)
    script.face(200002,0)
    script.move(200001,*xy(148,286,"final"),1,wait=False)
    script.move(200002,*xy(167,360,"final"),2,wait=False)
    script.pause(43)
    script.face(200002,2)
    script.move(200002,*xy(122,360,"final"),2,wait=False)
    script.pause(40)
    width,height = 34,26
    native = {"format_version": 1033, "map_resource_id": "297551", "room_id": 14, "start_position": [14,6,13],
        "camera_origin": [58,230], "camera_target": [378,798], "dimensions": [width,height], "common_resource_ids": ["5111001"],
        "terrain": [{"xy": [x,y], "layers": [None]*5} for y in range(height) for x in range(width)], "objects": objects, "actors": actors,
        **script.finish(), "provenance": {"source": "-XvYbAP2kU4:2954.5-3076.625",
            "dialogue": "Fifteen complete actual English source panels, exact Sigh stage direction and capitalized ARE retained. Original Yuri/Ohga English NPC masters preserved; no new ancestor is shown or invented here.",
            "opening": "Full source begins with a camera-follow walkEast through dense forest, not a static lakeside dialogue. Actual terrain registration2954.5->2962measures499.73sourcepixelsEast with403/419/540/381/593landmark inliers across consecutive views. Both original actors walkEast; Yuri stops first and Ohga catches up. Opening black-faded image is normalized only for position reading: measured fade factors0.4305/0.4217/0.3955recover actual Yuri167,251andOhga62,316with22.88/17.44RGBerror. No game asset colors or display scale changed.",
            "movement": "After her first line Yuri walksEast while the camera follows another111.54sourcepixels, thenNorth to185,99in the intermediate view. Ohga pauses with a recorded three-dot native reaction, follows toward the bank and turnsNorth as the camera pans130.49sourcepixelsNorth. Final source positions areYuri185,229andOhga167,294. Ohga looksSouth while voicing guilt, thenNorth toward Yuri; Yuri later steps37sourcepixelsWest to148,229. Final short departure retains last observed3075positionsYuri148,286South andOhga122,360West rather than inventing an unseen stop or offscreen route.",
            "camera": "Whole continuous panorama, no scene switch. Absolute targets378,798then1135,798then1304,798then1304,626. Masked intermediate2971/2973/2975/2977landmarks prove horizontal pan first and vertical pan afterward; source final bank remains fixed131-185inliers through3075. Native26blankrows cover largest absolute cameraY798plus692.5portrait half-height.",
            "reactions": "Original GL9 opcode70 with80ticks/zero offsets. Icon5emo_tinmoku/anime supplies Ohga's three-dot silence; icon1emo_bikkuri/anime supplies Yuri's reaction to the lineage revelation. Exact pinned reader mapping in story-native-reaction-source.json, no new art or guessed effect type.",
            "music": "Preserved Beach1resource400312,la312_dungeon_beach1.acb. Initial source2965/2990correlations0.816/0.816, offsets11.13925/36.139125. Stop before the lineage confession: source3014and3026areexactzeroPCM, their degenerate1.0matches are rejected as silence. Restart before Ohga's Thatwoman page around3027.74675:3042/3050/3065correlations0.666/0.835/0.839, offsets14.25325/22.25325/37.25325. This is a proven cue restart, not an assumed loop wrap. Bank bytes unchanged. See scene-7550907-music-source.json.",
            "light": "Original common5111001sunbeam/anime through the proven op85payload. No baked shafts in terrain or new ancestor/crystal graphic.",
            "termination": "Standard native opcode8dialogue and op24/op67/op4/op92normal completion, source departure begins before final fade. Runtime comparison remains pending, no engine edits."}}
    fields = {"actors": [_original_actor("Yuri",100009000),_original_actor("Ohga",100009100)], "dialogue": dialogue, "authored_textures": textures,
        "backdrop": {"texture_name": "scene_7550907_forest_lake.png", "bounds_native": [58,58,1626,1558], "provenance": scenery}, "native": native,
        "status": "Individually authored fifteen-page forest-to-lake scene, complete camera-follow approach, measured bank paths/turns, original silence/shock icons and source-proved BGM silence/restart. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "Fifteen complete original English pages.", "background": "Complete continuous forest/path/lake panorama including opening route and native portrait margins.",
            "poses": "Original whole Yuri/Ohga sheets and native original reaction icons.", "runtime": "Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells": [width,height], "origin_native": [58,58], "camera_origin_native": [58,230], "native_grid": [[1.515,0,0],[1.315,0,0]],
        "source_viewport": [1080,1440], "normalized_viewport": [410,720], "reference_seconds": 2954.5,
        "source_view_origins_native": [[2954.5,0,172],[2962,757,172],[3075,926,0]], "measured_source_native_viewport_height": 946.8,
        "camera_evidence": "build/release/beta/r55/scene-7550907-camera-source.json"}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58,58,1626,1558], "projection": projection, "generation_report": generation},
        "geometry": dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "actor_evidence": "build/release/beta/r55/scene-7550907-actor-source.json", "movement_evidence": "Temporary/story-scene-planning/7550907-movement-contact.jpg",
        "music_evidence": "build/release/beta/r55/scene-7550907-music-source.json", "dialogue_pages": 15, "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene = next(s for s in current["scenes"] if s["mission_id"] == mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_truth_of_the_past(value):
    """Otogiri's measured materialization, complete confession and armed ending."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7551001"
    lines = [
        (3095.0, "Yuri", "Like I said, it should be possible if I use you, one of her descendants, as a catalyst for the summoning."),
        (3103.375, "Ohga", "So we're finally gonna meet Otogiri... Man, I'm a nervous wreck."),
        (3110.0, "Yuri", "Here goes... *Mumble* *mumble*"),
        (3122.0, "Otogiri", "Who... is... calling me...?"),
        (3129.375, "Ohga", "I-I'm Ohga. One of your... distant descendants."),
        (3134.0, "Ohga", "I called you out because I wanted to know more about my clan."),
        (3145.0, "Otogiri", "Heh... you want to know more about my filthy methods...? How precious..."),
        (3153.0, "Yuri", "We already know about you manipulating a ninja called Miyuki to destroy an entire country."),
        (3155.375, "Yuri", "But you unified Pharm after that, didn't you?"),
        (3172.125, "Otogiri", "That tragic family and princess... Their land was small and vulnerable. It was only a matter of time before they were annihilated."),
        (3185.5, "Otogiri", "The master I served was a forward-thinker. Someone who sought to abandon old customs and create a modern nation."),
        (3199.125, "Otogiri", "My master was the one who unified the once war-torn Kingdom of Pharm. That is why I have no regrets."),
        (3210.0, "Ohga", "Granny Sakura said you helped her when she came to Pharm."),
        (3215.125, "Ohga", "Helping to lay the foundation for the country... I think that's amazing."),
        (3225.75, "Otogiri", "Even so, it doesn't erase my sin of destroying the bond of that small family..."),
        (3235.875, "Yuri", "Oh no! Monsters are being drawn here by her feelings of sadness!"),
        (3243.625, "Ohga", "Hah! I couldn't ask for anything better! You'd better watch my back, Yuri!"),
        (3249.5, "Yuri", "And you'd better not trip and fall on that smug face of yours, Ohga!")]
    ids = {"Yuri":100009000,"Ohga":100009100,"Otogiri":100009700}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),"text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.515),round(344+y*1.315)]
    path = "data/events/art/7551001-bamboo-reunion-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7551001-background-margin-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15","recording":"-XvYbAP2kU4:3088-3253","generation_report":generation,
        "coverage":"Same accepted complete three-pond reunion clearing as7550808, registered217.56sourcepixelsSouth. All886400existing640x1385pixels remain exactly unchanged. One native image edit adds only183lower terrain pixels through1568height. Existing missing297551Data dump evidence reused without repeated searches.",
        "limits":"The accepted complete generated clearing retains its documented soil, grove and pond contour differences. The newly extended lower fringe was outside recorded coverage. Original actors and independent measured1.515/1.315placement remain unchanged."}
    textures = [{"path":path,"name":"scene_7551001_bamboo_reunion.png","sha256":digest,"provenance":scenery}]
    objects = [{"name":"complete bamboo reunion clearing with lower portrait margin","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,640,1568],"translation":[58,58],"scale_percent":100,"layer":1}]}]
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7551001-ready-ownership.json").read_text(encoding="utf8"))
    assets["otogiri_materialization"] = json.loads((r.ROOT/"build/release/beta/r55/scene-7551001-materialization-ownership.json").read_text(encoding="utf8"))
    actors = [{"event_id":200001,"npc_id":100009000,"xy":xy(130,229),"layer":3},
        {"event_id":200002,"npc_id":100009100,"xy":xy(111,185),"layer":3},
        {"event_id":200003,"npc_id":100009700,"xy":xy(223,207),"layer":3,"initial_visible":False}]
    for ident,name in [(200004,"ohga_north_ready"),(200005,"yuri_low_ready")]:
        asset=assets[name]
        ground=xy(*asset["source_ground"])
        actors.append({"event_id":ident,"event_kind":0,"xy":[ground[0]-asset["target_pivot"][0],ground[1]-asset["target_pivot"][1]],
            "image":{"atlas_id":30000+ident-200000,"name":f"scene_7551001_{name}.png","generated_strip":{"animation":name},
                "sha256":asset["native_strip_sha256"],"event_fields":[*asset["frame_size"],0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,1,4,12,0,3,0,0).hex(),"page_flags_hex":"00000000"}})
    material = assets["otogiri_materialization"]
    for index,framehash in enumerate(material["native_frame_sha256"]):
        ident=200020+index
        actors.append({"event_id":ident,"event_kind":0,"xy":material["native_origin"],
            "image":{"atlas_id":30020+index,"name":f"scene_7551001_otogiri_phase{index}.png",
                "generated_frame":{"animation":"otogiri_materialization","index":index},"sha256":framehash,
                "event_fields":[*material["frame_size"],0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,3,0,0).hex(),"page_flags_hex":"00000000"}})
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([378,912])
    script.music("la324_dungeon_temple2.acb")
    script.add(85,bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001,1)
    script.face(200002,0)
    script.face(200003,2)
    script.pause(45)
    script.face(200001,3)
    script.say(0)
    script.say(1)
    script.face(200002,1)
    script.move(200002,*xy(148,185),2)
    script.face(200001,1)
    script.add(87)
    script.say(2)
    script.window(False)
    for index in range(8):
        if index:script.visible(200019+index,False)
        script.visible(200020+index,True)
        script.pause(12)
    script.visible(200027,False)
    script.visible(200003,True)
    script.music("la310_dungeon_bog1.acb")
    for index in range(3,15):script.say(index)
    script.add(70,script.actor(200001)+struct.pack(">4i",1,80,0,0),wait=True)
    script.face(200001,0)
    script.music("la304_dungeon_tower1.acb")
    script.say(15)
    script.face(200002,3)
    script.say(16,wait=False)
    script.pause(45)
    script.visible(200002,False)
    script.visible(200004,True)
    script.add(1)
    script.face(200001,3)
    script.say(17)
    script.window(False,wait=True,force=True)
    script.visible(200001,False)
    script.visible(200005,True)
    script.pause(90)
    width,height=22,28
    native={"format_version":1033,"map_resource_id":"297551","room_id":15,"start_position":[15,6,15],
        "camera_origin":[58,344],"camera_target":[378,912],"dimensions":[width,height],"common_resource_ids":["5111001"],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],"objects":objects,"actors":actors,**script.finish(),
        "provenance":{"source":"-XvYbAP2kU4:3082-3254.125",
            "dialogue":"All18complete actual English source pages. Original Exvius Yuri100009000, Ohga100009100and Otogiri100009700and effective English teller records preserved.",
            "camera":"Actual3095frame registers217.6167sourcepixelsSouthof2542with81inliers and217.5566Southof2550.5with110inliers. Later3118/3251retainfixedcamera620/791inliers. Source-native origin58,344and target378,912.28blank58pxrows cover912+692.5portrait half-height.",
            "movement":"Yuri briefly facesEast thenNorth for her opening reply. Ohga facesSouth then steps37sourcepixelsEast after his nervous reply, both faceEast for the chant. All three retain their actual conversation positions. Otogiri remains facingWestand visible through the ending. Yuri reacts with original native icon1thenSouthfor the threat. Ohga turnsNorth and draws his raised-weapon back-view during his reply. Yuri turnsNorth for her reply, then settles into the recorded low wide South-facing armed crouch. No visible monster body or battle wave is invented.",
            "materialization":"One actual native generation supplies all8phases, followed by authorized complete originalRGBAforeground integration. Exact original body, greenhair, bluekimono, carried red/goldbox, feet and shadow retained together. Whole2Dcomponent9fromfulloriginalsheet is owned by its silhouette and padded2pixels, not a cell cut. Display186preserved.8measured relative alpha samples3113.0-3114.4,12tick phases. Exact export1.0with native origin403,611; original source-colored actor replaces final phase. No unsupported per-actor opacity opcode or invented summoning ring/flash.",
            "poses":"Two distinct deliberately prompted whole4phaseanimations, one actual native generation call each, complete2Dsilhouetteownership including weapons and shadows. North Ohga and low South Yuri differ from earlier South standing guards. Recorded ground pivots188,258and164,293preserved, uniform body scale, generated outline differences remain explicit in ownership provenance.",
            "music":"Preserved Temple324during opening, stop before quiet chant. Bog310begins after Otogiri fully appears:3118/3140/3185/3228correlations0.802/0.763/0.762/0.638with actual loop wraps. Tower304begins before Yuri warning,3234/3245/3250correlations0.802/0.691/0.662advance1.45975/12.45975/17.45975. No appearance SE guessed; all working bank bytes unchanged. See scene-7551001-music-source.json.",
            "light":"Original mounted5111001map_effect.ssbp sunbeam/anime through proven op85. No baked shafts in generated terrain.",
            "termination":"Standard native opcode8dialogue and op24/op67/op4/op92normal completion. No engine changes or completed-set runtime pass claimed."}}
    fields={"actors":[_original_actor(name,ident) for name,ident in ids.items()],"dialogue":dialogue,"authored_textures":textures,"animation_assets":assets,
        "backdrop":{"texture_name":"scene_7551001_bamboo_reunion.png","bounds_native":[58,58,698,1626],"provenance":scenery},"native":native,
        "status":"Individually authored18page Otogiri confession, complete original measured materialization, actual positions/turns and two distinct source combat stances. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"18complete source English pages.","background":"Accepted whole clearing interior preserved exactly,183lower portrait margin generated.","poses":"Original complete NPCs and eight-phase whole-original-RGBA materialization, plus two individually generated four-phase combat guards.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,344],"native_grid":[[1.515,0,0],[1.315,0,0]],
        "source_viewport":[1080,1440],"normalized_viewport":[410,720],"reference_seconds":3095,"measured_source_native_viewport_height":946.8,
        "camera_evidence":"build/release/beta/r55/scene-7551001-camera-source.json"}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,698,1626],"projection":projection,"generation_report":generation},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "actor_evidence":"build/release/beta/r55/scene-7551001-actor-source.json","movement_evidence":"Temporary/story-scene-planning/7551001-movement-contact.jpg",
        "alpha_evidence":"build/release/beta/r55/scene-7551001-alpha-source.json","music_evidence":"build/release/beta/r55/scene-7551001-music-source.json",
        "dialogue_pages":18,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_beyond_dreams(value):
    """Otogiri's farewell, Sakura's entrance and the actual solitary ending."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission="7551007"
    lines=[
        (3490.875,"Ohga","Listen to me, Otogiri. This ninja beside me, her name is Yuri, and..."),
        (3496.75,"Ohga","...she's a descendant of that ninja family you destroyed."),
        (3499.375,"Yuri","But I'm not bothered at all."),
        (3505.375,"Yuri","Because it's peaceful now, and I have friends like him I can hang out with."),
        (3510.0,"Yuri","So there's no need for you to feel sad about what you've done!"),
        (3523.375,"Otogiri","Heheheh... What an eccentric ninja you are. But I guess this goes to show how times have changed."),
        (3529.75,"Otogiri","Thank you... for summoning me."),
        (3546.0,"Sakura","Looks like you have found the answer you've been looking for."),
        (3555.25,"Yuri","Granny Sakura! You were here all along!? Why didn't you help out?"),
        (3557.875,"Sakura","This is good training, that's why."),
        (3561.75,"Ohga","I knew you'd say that."),
        (3570.5,"Sakura","...Nowadays, the King of Pharm is chosen by the common people. You know that too, don't you?"),
        (3577.5,"Ohga","Yeah. 'Cos it solves the problem of succession and reduces corruption... or something like that?"),
        (3584.75,"Sakura","It was the house of Otogiri's master that pushed for this democratization. I helped, too."),
        (3598.0,"Sakura","Much blood was spilled in the process, and not everything that had to be done to get there was ethical."),
        (3605.5,"Yuri","But that also means, we owe a lot of what we have right now to Ohga's ancestor, too."),
        (3615.875,"Sakura","The present is made up of an accumulation of past events. Which is why you can never move forward if you are trapped in the past."),
        (3625.5,"Yuri","You hear that, Ohga? So don't hold back and keep telling me everything on your mind like you always used to, all right?"),
        (3638.75,"Ohga","...Point taken. Sorry, but to be honest, I really did feel bad about it for a while."),
        (3642.375,"Yuri","That's so not like you at all!"),
        (3645.5,"Sakura","Now that's settled, shall we return to town?"),
        (3655.125,"Yuri","Hehehe... With Granny Sakura accompanying us, this is gonna be a cinch!"),
        (3661.875,"Sakura","Oh dear. I just remembered I needed to run an errand. I'll be going on ahead."),
        (3666.25,"Ohga","That's not fair!"),
        (3670.875,"Yuri","Sigh... So it was all a scheme to train us?"),
        (3689.0,"Sakura","Yes... The past is something we accumulate, not something we become trapped in."),
        (3697.5,"Sakura","I hope the younger generation will build a new era of their own, just like that.")]
    ids={"Yuri":100009000,"Ohga":100009100,"Otogiri":100009700,"Sakura":100000600}
    dialogue=[{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),"native_teller":name=="Sakura","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.515),round(344+y*1.315)]
    previous=next(s for s in value["scenes"] if s["mission_id"]=="7551001")
    textures=json.loads(json.dumps(previous["authored_textures"]))
    scenery={"source":"approved_offline_adaptation","approval_date":"2026-12-15","recording":"-XvYbAP2kU4:3487-3705",
        "reused_asset":"7551001 complete accepted640x1568clearing, including preserved7550808interior and approved lower portrait margin.",
        "camera_evidence":"build/release/beta/r55/scene-7551007-camera-source.json",
        "coverage":"617inliers match opening3492to3095.0with below0.03pixeloffset;604/1198/578/687inliers prove camera stays fixed during Sakura's entrance, group relocation and solitary ending. No terrain regeneration or repeated missing-map search necessary.",
        "limits":"Previously documented generated grove, pond and soil differences remain. Existing art, scale and all interior pixels retained."}
    textures[0]["provenance"]=scenery
    digest=textures[0]["sha256"]
    objects=[{"name":"complete fixed bamboo reunion clearing","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,640,1568],"translation":[58,58],"scale_percent":100,"layer":1}]}]
    material=json.loads((r.ROOT/"build/release/beta/r55/scene-7551007-farewell-ownership.json").read_text(encoding="utf8"))
    actors=[{"event_id":200001,"npc_id":100009000,"xy":xy(148,229),"layer":3},
        {"event_id":200002,"npc_id":100009100,"xy":xy(148,185),"layer":3},
        {"event_id":200003,"npc_id":100009700,"xy":xy(223,207),"layer":3},
        {"event_id":200004,"npc_id":100000600,"xy":xy(-90,295),"layer":3,"initial_visible":False,"event_fields":[64,64,23,52,58,58,186]}]
    for index,framehash in enumerate(material["native_frame_sha256"]):
        actors.append({"event_id":200020+index,"event_kind":0,"xy":material["native_origin"],
            "image":{"atlas_id":30020+index,"name":f"scene_7551007_otogiri_phase{index}.png",
                "generated_frame":{"animation":"otogiri_farewell","index":index},"sha256":framehash,
                "event_fields":[*material["frame_size"],0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,3,0,0).hex(),"page_flags_hex":"00000000"}})
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([378,912])
    script.music("la310_dungeon_bog1.acb")
    script.add(85,bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.face(200001,1)
    script.face(200002,0)
    script.face(200003,2)
    script.face(200004,1)
    script.say(0)
    script.say(1)
    script.face(200002,1)
    for index in range(2,7):script.say(index)
    script.window(False,wait=True,force=True)
    script.visible(200003,False)
    for index in range(8):
        if index:script.visible(200019+index,False)
        script.visible(200020+index,True)
        script.pause(15)
    script.visible(200027,False)
    script.pause(40)
    script.visible(200004,True)
    script.move(200004,*xy(110,295),3)
    script.face(200001,0)
    script.face(200002,0)
    script.say(7)
    script.music("la324_dungeon_temple2.acb")
    script.face(200002,2)
    script.move(200002,*xy(93,185),2)
    script.face(200002,0)
    script.move(200002,*xy(93,229),2)
    script.face(200004,3)
    script.say(8)
    script.say(9)
    script.say(10)
    script.face(200004,1)
    for index in range(11,17):script.say(index)
    script.face(200001,2)
    script.say(17)
    script.face(200002,1)
    script.say(18)
    script.say(19)
    script.say(20)
    script.window(False,wait=True,force=True)
    script.face(200001,2)
    script.move(200001,*xy(55,229),3,wait=False)
    script.face(200002,2)
    script.move(200002,*xy(18,229),3)
    script.face(200001,0)
    script.move(200001,*xy(55,273),3,wait=False)
    script.face(200002,0)
    script.move(200002,*xy(18,338),3,wait=False)
    script.face(200004,1)
    script.move(200004,*xy(129,295),2)
    script.face(200004,2)
    script.pause(40)
    script.face(200002,3)
    script.say(21)
    script.face(200001,3)
    script.face(200004,3)
    script.say(22)
    script.say(23)
    script.face(200002,1)
    script.move(200002,*xy(55,338),2)
    script.face(200002,3)
    script.say(24)
    script.window(False,wait=True,force=True)
    script.face(200001,2)
    script.move(200001,*xy(-110,273),3,wait=False)
    script.pause(40)
    script.face(200002,2)
    script.move(200002,*xy(-110,338),3)
    script.visible(200001,False)
    script.visible(200002,False)
    script.pause(75)
    script.face(200004,1)
    script.say(25)
    script.say(26)
    script.window(False,wait=True,force=True)
    script.pause(45)
    width,height=22,28
    native={"format_version":1033,"map_resource_id":"297551","room_id":16,"start_position":[16,6,15],
        "camera_origin":[58,344],"camera_target":[378,912],"dimensions":[width,height],"common_resource_ids":["5111001"],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],"objects":objects,"actors":actors,**script.finish(),
        "provenance":{"source":"-XvYbAP2kU4:3482.125-3705",
            "dialogue":"27complete actual English source pages. Exact contractions, leading ellipses and Pharm capitalization retained. Source-local Sakura teller resolves the recorded name without changing the original1st Sakura master record.",
            "camera":"617/604/1198/578/687terrain inliers prove identical fixed scene throughout. No pan or new scene invented. The portrait canvas remains22x28with absolute target378,912and accepted whole640x1568background.",
            "opening":"Yuri148,229East,Ohga148,185SouthandOtogiri223,207West. Ohga turnsEast after introducing Yuri. All original body/box identities preserved, Sakura initially hidden.",
            "farewell":"Otogiri alone fades after her thanks. All8phases come from one actual native generation call, then authorized whole originalRGBAintegration with measured3534-3535.75alpha0.9262/0.8638/0.7213/0.5938/0.4968/0.3214/0.2221/0.1577. Exact full-body96x120input preserves original RGB, carriedbox and shadow, no cell/row/grid cuts.15ticks perphase; final complete disappearance before Sakura's entrance. No invented opacity opcode or flash.",
            "entrance":"Actual3541/3543/3546source shows Sakura walkingEast from the left to110,295. Ohga moves55sourcepixelsWest and44Southto93,229; Yuri remains148,229and both turnSouth toward her. Verified64x64Sakura frame fields, original collision and186display scale, normal timing defaults. Sakura alternatesNorth/East facing during discussion.",
            "ending":"Actual recording contradicts the old written plan: Sakura neither fades away nor leaves. After asking to return to town, Yuri movesWest93andSouth44to55,273;OhgaWest75andSouth109to18,338;SakuraEast19to129,295. The two young ninja turnNorth at the errand remark. Ohga shifts37Eastto55,338thenNorth. Yuri leavesWest first and Ohga follows roughly40ticks later. Sakura stays visible, turnsEast and speaks the final two reflective pages alone. Party exploration shown after3710is outside this authored event.",
            "music":"Original Bog310at3488/3505/3525/3535correlations0.823/0.798/0.747/0.771advance4.40875/21.40875/41.40875/51.40875. Temple324starts around3549.333afterSakura's first reply:3585/3630/3665/3695correlations0.756/0.851/0.803/0.821with actual59.4285secondloop wraps. All working bank bytes unchanged.",
            "termination":"Mounted original5111001sunbeam, normal opcode8dialogue and op24/op67/op4/op92completion. Final fade leaves Sakura in place. No engine edits, headless or phone pass claimed."}}
    sakura=_original_actor("Sakura",100000600)
    sakura["native_sprite_frames"]={"width":64,"height":64,"sheet_dimensions":[448,512],"columns":7,"reader_evidence":"build/release/beta/r55/scene-755-large-npc-frame-correction.json","source_evidence":"build/release/beta/r55/scene-7551007-actor-source.json","preserved":"Original NPC master, collision fields,186display scale and existing normal page timing, no unproven metadata override."}
    fields={"actors":[_original_actor("Yuri",100009000),_original_actor("Ohga",100009100),_original_actor("Otogiri",100009700),sakura],"dialogue":dialogue,"authored_textures":textures,"animation_assets":{"otogiri_farewell":material},
        "backdrop":{"texture_name":textures[0]["name"],"bounds_native":[58,58,698,1626],"provenance":scenery},"native":native,
        "status":"Individually authored27page Warrior ending, measured original Otogiri farewell, actual Sakura entrance and persistent final solitary reflection, two native westward departures. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"27complete actual source English pages.","background":"Accepted complete clearing retained unchanged.","poses":"Four original whole NPC sheets, verified64pxSakura and one eight-phase whole-original-RGBA farewell.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,344],"native_grid":[[1.515,0,0],[1.315,0,0]],
        "source_viewport":[1080,1440],"normalized_viewport":[410,720],"reference_seconds":3492,"measured_source_native_viewport_height":946.8,"camera_evidence":"build/release/beta/r55/scene-7551007-camera-source.json"}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,698,1626],"projection":projection,"reused_from":"7551001"},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),"actor_evidence":"build/release/beta/r55/scene-7551007-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7551007-fades-movement.jpg","alpha_evidence":"build/release/beta/r55/scene-7551007-alpha-source.json",
        "music_evidence":"build/release/beta/r55/scene-7551007-music-source.json","dialogue_pages":27,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_day_of_the_coronation(value):
    """Black threat, intact throne tableau, tavern departure and night thoughts."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700101"
    lines = [
        (41.875, "???", "Heheheh..."),
        (45.25, "???", "With the coronation tomorrow, I am one step closer to becoming emperor."),
        (49.375, "???", "Soon, the suffering of the people will come to an end."),
        (53.25, "???", "Today shall mark the end of the Zoldaad bloodline!"),
        (81.0, "Jake", "Ahahahaha! This thing is great!"),
        (87.375, "Riley", "That's a noise maker, Jake. You can store just about any sound in it."),
        (91.125, "Jake", "Wow, really? Any sound? I bet you could have a lot of fun with this."),
        (97.625, "Riley", "But not for anything criminal, am I right? It's great for surprises or a few laughs."),
        (107.25, "Jake", "I'm so glad I came back to Zoldaad, 'cos this is where I get to meet interesting people like you, Riley."),
        (111.875, "Riley", "With that kind of praise, I just have to share this piece of news with you, don't I?"),
        (119.625, "Riley", "This is top secret, got it? Apparently, the official coronation of Crown Prince Shera is going to be held very soon."),
        (124.875, "Jake", "Shera's...coronation...?"),
        (129.25, "Riley", "Hm? What's the matter Jake? You look like something hit you."),
        (134.125, "Jake", "Nah, it's just the lighting in here. I just remembered... I better get going."),
        (138.0, "Riley", "So soon? That's too bad. Hope to see you again."),
        (142.5, "Jake", "Yeah, me too. It was fun, Riley. Take care."),
        (168.0, "Jake", "(Shera... You're finally going to be crowned as the Emperor of Zoldaad.)"),
        (175.0, "Jake", "(With all the prepping for the journey, I don't have time to drop by, I guess...)")]
    dialogue = [{"evidence_seconds":t,"display_name":name,"native_teller":name in ("???","Jake"),"text":text,
        **({"actor_npc_id":str(100000710 if name=="Jake" else 100011400)} if name!="???" else {})} for t,name,text in lines]
    sx,sy = 1.5772,1.5793
    origins = {"tavern":[58,58],"night":[1044,58],"throne":[634,655]}
    def xy(x,y,location="tavern"):
        ox,oy=origins[location]
        return [round(ox+x*sx),round(oy+y*sy)]
    original="data/client/files/common_lang/sd/map/42/Ver17_142010300.cpk"
    original_hash=hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()
    blackout=json.loads((r.ROOT/"build/release/beta/r55/scene-7700101-source-black-title.json").read_text(encoding="utf8"))
    def static_graphic(ident,name,path,position,size,layer=3,visible=False):
        return {"event_id":ident,"event_kind":0,"xy":position,"image":{"atlas_id":30000+ident-200000,"name":name,"source":path,
            "sha256":hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest(),"event_fields":[*size,0,0,0,0,100],
            "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,layer,int(visible),0).hex(),"page_flags_hex":"00000000"}}
    fallen_path="data/events/art/7700701-original-shera-special-sheet.png"
    fallen_evidence=json.loads((r.ROOT/"build/release/beta/r55/scene-7700101-original-fallen-source.json").read_text(encoding="utf8"))
    first_actors=[{"event_id":200001,"npc_id":100003300,"xy":xy(172,339,"throne"),"layer":3},
        static_graphic(200002,"scene_7700101_source_black.png",blackout["black_field"]["path"],[634,530],[640,1385],7,True),
        static_graphic(200003,"scene_7700101_fallen_figure.png",fallen_path,fallen_evidence["native_anchor"],[58,58],3,True)]
    first_actors[2]["image"]["event_fields"][-1]=186
    first_actors[2]["image"]["page_image_hex"]=struct.pack(">hh7B",58,58,0,1,0,0,3,1,0).hex()

    opening=r.SceneScript(cinema_continuous=True)
    opening.initialize([954,1223])
    opening.music("la104_event_wrongness.acb")
    opening.face(200001,2)
    for i in range(4):opening.say(i)
    opening.window(False,wait=True,force=True)
    opening.add(14,bytes.fromhex("010000000303"),wait=True)
    opening.visible(200002,False)
    opening.add(14,bytes.fromhex("000000000303"),wait=True)
    opening.pause(180)
    opening.add(14,bytes.fromhex("010000000303"),wait=True)
    opening.add(87)
    opening.add(121,r.native_string("event_days_before_770.png")+struct.pack(">i",180),wait=True)
    opening.add(119,struct.pack(">4i",1,0,6,10))
    textures,objects=[],[]
    for key,stem,label in [("tavern","tavern","complete wooden tavern and front doorway"),("night","night-path","complete moonlit village fork and houses")]:
        path=f"data/events/art/7700101-{stem}-background.png"
        digest=hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
        report=f"build/release/beta/r55/scene-7700101-{stem}-generated.json"
        json.loads((r.ROOT/report).read_text(encoding="utf8"))
        provenance={"source":"approved_offline_adaptation","approval_date":"2026-12-15","recording":"DcyVjCbLOeQ:80-151" if key=="tavern" else "DcyVjCbLOeQ:160-185",
            "generation_report":report,"source_gap":"One targeted Data dump search found no usable original 297701 artwork. Each different complete venue has its own deliberate prompt and one actual native generation call.",
            "coverage":"Whole source viewport at independently measured 1.5772/1.5793 scale covers about 647x1137 native pixels. Full 672x1385 terrain retains that source view, with 25 right and 248 lower adapted pixels. All dialogue and status UI excluded.",
            "limits":"Factual generation report records actual returned size, whole-terrain landmark fitting and remaining furniture/wood or path/cliff/house contour differences. Original NPC scale remains unchanged. No original terrain pixels or recovered atlas are falsely claimed."}
        textures.append({"path":path,"name":f"scene_7700101_{key}.png","sha256":digest,"provenance":provenance})
        objects.append({"name":label,"texture":digest,"provenance":provenance,"parts":[{"rectangle":[0,0,672,1385],"translation":origins[key],"scale_percent":100,"layer":1}]})
    jake_fields=[64,64,23,52,58,58,186]
    actors=[{"event_id":200001,"npc_id":100000710,"xy":xy(241,244),"event_fields":jake_fields,"layer":3},
        {"event_id":200002,"npc_id":100011400,"xy":xy(190,246),"layer":3},
        {"event_id":200003,"npc_id":200102100,"xy":xy(15,173),"layer":3},
        {"event_id":200004,"npc_id":200101000,"xy":xy(102,357),"layer":3},
        {"event_id":200005,"npc_id":200101010,"xy":xy(102,393),"layer":3},
        {"event_id":200006,"npc_id":100000710,"xy":xy(430,247,"night"),"event_fields":jake_fields,"layer":3,"initial_visible":False}]
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la203_town_porttown.acb")
    script.face(200001,2)
    script.face(200002,1)
    script.face(200003,1)
    script.face(200004,3)
    script.face(200005,3)
    script.say(4,wait=False)
    script.move(200003,*xy(279,173),2)
    script.face(200003,3)
    script.move(200003,*xy(279,143),2)
    script.face(200003,1)
    script.move(200003,*xy(430,143),2)
    script.visible(200003,False)
    script.add(1)
    for i in range(5,13):script.say(i)
    script.face(200001,0)
    script.say(13)
    script.say(14)
    script.say(15)
    script.window(False,wait=True,force=True)
    script.pause(30)
    script.move(200001,*xy(241,273),2)
    script.face(200001,2)
    script.move(200001,*xy(167,273),2)
    script.face(200001,0)
    script.move(200001,*xy(167,650),2)
    script.add(14,bytes.fromhex("010000000303"),wait=True)
    for ident in range(200001,200006):script.visible(ident,False)
    script.camera(1364,626)
    script.visible(200006,True)
    script.face(200006,2)
    script.music("la206_town_bord1.acb")
    script.add(14,bytes.fromhex("000000000303"),wait=True)
    script.pause(90)
    script.move(200006,*xy(167,247,"night"),2)
    script.face(200006,0)
    script.move(200006,*xy(167,312,"night"),2)
    script.add(70,script.actor(200006)+struct.pack(">4i",5,80,0,0),wait=True)
    script.say(16)
    script.say(17)
    script.window(False,wait=True,force=True)
    script.pause(45)
    script.move(200006,*xy(167,650,"night"),2)
    script.visible(200006,False)
    width,height=32,24
    continued={"format_version":1033,"script_binding":["397700102","770010201",11],"map_resource_id":"297701","room_id":0,
        "start_position":[0,6,10],"dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],"objects":objects,"actors":actors,**script.finish(),
        "provenance":{"source":"DcyVjCbLOeQ:78-185","script":"Original second Exvius script397700102, version11, authored native SPR6 binding770010201. One real phase handoff only. Distinct tavern/night locations in the same missing297701 room preserve both original script masters.",
            "camera":"Measured native scale1.5772/1.5793 from intact throne room. Tavern81->145 has136 stable terrain inliers; night160->165 and165->180 have386/341. No recorded in-location camera pan. Bar target378,626; night1364,626, instant change only under the actual black transition.",
            "actors":"Original whole 2nd Jake100000710 is the actual source outfit and matches at11.59/13.17 RGB error. Verified64x64 complete frame fields,448x576 whole sheet, seven columns, collision and display186 retained. Scene-local Jake teller preserves actual label without changing the original 2nd Jake master. Original Riley100011400, barmaid200102100 and two men200101000/200101010 retain their master IDs and complete sheets.",
            "barmaid":"Actual source80-83.25 moves east from30,173to274,173 at about76 source pixels per second. Source83.5 North pose5at279,161,84 East pose13at299,143,84.5 East pose15at337,143. She leaves the right edge and never returns in actual90-144views. Normal op7 reproduces this single east/north/east route while the first dialogue remains active. No invented looping pacer or guessed autonomous route page bits.",
            "departure":"Jake turnsSouth after the coronation news, finishes his farewell, then follows the clear central-floor route from241,273through167,273to the front doorway. Source145/150 positions241,273and167,578 have13.90/14.37 error. Riley and the two male patrons remain. After the actual black location change, Jake enters the night path fromEast, source162/163 West poses308,247and233,247, then167,255South at164 and167,312at165. Original native silence bubble precedes two actual parenthesized thoughts. Jake walksSouth afterward, source176/178/180positions167,321/411/562, errors12.99/12.31/12.74. No invented eastward exit or camera follow.",
            "music":"Preserved Port Town203at82/110/137 correlations0.997/0.996/0.996 advancing3.758/31.758/58.758; actual loop at150offset1.578625. Night Bord1206at161/174/183 correlations0.992/0.995/0.995 advances2.69025/15.69025/24.69025, cue158.30975. Original bank bytes unchanged. No guessed noisemaker SE or visible prop.",
            "termination":"Native opcode8 and normal op24/op67/op4/op92 completion only in this final original-script part. Headless and actual phone comparison remain pending."}}
    native={"format_version":1033,"map_resource_id":"242103","room_id":0,"start_position":[0,16,21],"dimensions":[33,43],
        "camera_origin":[634,655],"camera_target":[954,1223],"existing_map":{"resource_id":"242103","cpk":original,"format_version":1045,"sha256":original_hash},
        "actors":first_actors,"commands":opening.commands,"label_command_indices":[],"handoff_command_index":len(opening.commands)-1,
        "title_asset":{"path":blackout["title"]["path"],"name":"event_days_before_770.png","sha256":blackout["title"]["sha256"],"provenance":blackout["title"]},
        "additional_event_parts":[continued],"provenance":{"source":"DcyVjCbLOeQ:37.375-78",
            "map":"Intact original242103 room0,33x43, format1045, original Ver17_142010300.cpk binding and all member/room bytes untouched. Source65 registration has121 inliers, measured sx1.577215/sy1.579270, origin633.5356/654.5787. No map fallback or rebound for this location.",
            "blackout":"Four complete ??? pages are actual black narration. The retained source37.5world field is exactly RGB0, not a generated stand-in. Full640x1385graphic at634,530covers known portrait world, native image layer7(z33) below original cinema layer40, preserving ordinary opcode8 UI. Hide only under black before throne reveal. Pinned fade-out/in operands have established out/RGB/speed/layer meaning and are used only with dialogue closed.",
            "tableau":"Original whole Amelia100003300 standsWest at source172,339, source pose8 error26.05. Newlyverified wholeoriginal npc100003211sheet supplies exact source pronefigure at sourceanchor98,339, native789,1190, pixelUV58,58, complete58frameandoriginal186scale. Source65RGBerror13.9995. No artcuts or newgeneration. The four???pages stillrevealnoidentityandnoextra nameisinvented. Prior generatedattemptretainedasfactualhistoryonly, supersededbythispositiveoriginalsource. Exact evidence scene-7700101-original-fallen-source.json.",
            "title":"Exact whole recorded '- Days before the coronation -' lettering recovered from source75, including both dashes and every glyph together. Original pixels, truthful alpha ownership and hash retained; native op121 draws the source title. No substituted font or invented chapter wording.",
            "music":"Preserved Wrongness104at41/50/62 correlations0.985/0.989/0.988 advance3.4085/12.408625/24.4085, cue37.5915. Stop before the actual black title and subsequent Port Town cue.",
            "handoff":"Original script397700101 version5 hands off via proven op119progress1,room0,x6,y10to original397700102version11and generated297701room0. Only the continued part uses normal completion."}}
    jake=_original_actor("Jake",100000710)
    jake["native_sprite_frames"]={"width":64,"height":64,"sheet_dimensions":[448,576],"columns":7,"source_evidence":"build/release/beta/r55/scene-7700101-actor-source.json","preserved":"Original master, whole sheet, collision23,52,58,58, display186and normal page timing; no unproven metadata interval override."}
    fields={"actors":[jake,_original_actor("Riley",100011400),_original_actor("Amelia",100003300),_original_actor("Woman at Bar",200102100),_original_actor("Man",200101000),_original_actor("Man",200101010)],
        "dialogue":dialogue,"authored_textures":textures,"backdrop":{"texture_name":textures[0]["name"],"bounds_native":[58,58,730,1443],"provenance":textures[0]["provenance"]},"native":native,
        "status":"Individually authored two-original-script opening with18actual English pages, black threat, intact throne tableau, exact source title, three native civilian routes/positions, tavern and night departures. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"18 complete actual English panels, including two night thoughts missing from the plan's16 listed frames.","background":"Original throne room retained byte-for-byte; two separate deliberate complete venue generations for missing297701.","poses":"Original whole Amelia,64pxJake,Rileyand three civilian sheets; newlyverified whole211pronefigure at pixelUV58,58/sourceanchor98,339/original186scale, actual narration black field and whole original chapter lettering. Prior generatedproneattemptretainedhistoryonly.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"primary_canvas_cells":[33,43],"continued_canvas_cells":[width,height],"native_grid":[[sx,0,0],[sy,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "primary_camera_origin":[634,655],"continued_camera_origins":origins,"measured_source_native_viewport_height":1137.096,"reference_seconds":[65,81,160]}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"original_map":{"resource_id":"242103","room":0,"sha256":original_hash},
        "geometry":dict(projection,observed_cells=continued["terrain"],objects=objects),"background_source":{"projection":projection,"generation_reports":[x["provenance"]["generation_report"] for x in textures]},
        "map_evidence":"build/release/beta/r55/scene-7700101-throne-room-source.json","camera_evidence":"build/release/beta/r55/scene-7700101-location-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700101-actor-source.json","ambient_evidence":"build/release/beta/r55/scene-7700101-ambient-source.json",
        "barmaid_evidence":"Temporary/story-scene-planning/7700101-barmaid-route-contact.jpg","black_title_evidence":"build/release/beta/r55/scene-7700101-source-black-title.json",
        "music_evidence":"build/release/beta/r55/scene-7700101-music-source.json","dialogue_pages":18,"native_commands":[len(opening.commands),len(script.commands)]},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_the_sly_aristocrat(value):
    """The original landing, two simultaneous noble departures and Madal's exit."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission="7700107"
    lines=[
        (544.375,"Prime Minister Madal","Prince Shera, the day for you to finally accept the throne of emperor has arrived."),
        (550.625,"Crafty Aristocrat","Hahahah! How does it feel to know that you will stand above all of Zoldaad?"),
        (555.5,"Shera","A ruler must think of the people above all else. I do not view my role as being above anybody."),
        (559.875,"Shera","The fact that I am able to ascend the throne at all is only due to the support of the common folk and the nobles who live here."),
        (572.375,"Prime Minister Madal","If only Emperor Sozhe, may he rest in peace, heard your words. I am certain he would be most pleased."),
        (573.875,"Crafty Aristocrat","Hmm..."),
        (580.75,"Prime Minister Madal","Prince Shera, there is one matter that requires your attention. You are aware that each emperor's crown is fitted with a special gemstone, are you not?"),
        (587.375,"Shera","I am. All of the emperors of yore braved a dangerous cave in order to obtain the gems on their crowns."),
        (593.25,"Shera","In accordance with tradition, I too plan on making the journey. Part of the reason I have summoned you all here today was to inform you of my departure."),
        (598.25,"Prime Minister Madal","Wonderful. Tradition also dictates that you are allowed one guard and one scholar to accompany you."),
        (603.125,"Prime Minister Madal","I have taken the liberty of finding the most capable candidates for the task."),
        (609.125,"Sly Aristocrat","You certainly are well prepared, Prime Minister. If my memory serves, I believe it was General Wilhelm who accompanied Emperor Sozhe into the cave."),
        (613.5,"Prime Minister Madal","Rest assured, I have chosen an outstanding scholar as well as a warrior who rivals even the general in skill."),
        (617.125,"Shera","Hold on just a moment. I already have people whom I trust. I was going to have them-"),
        (620.5,"Prime Minister Madal","Your Highness, I would ask that you please consider my choices."),
        (625.25,"Prime Minister Madal","One of our towns is currently being overrun by a band of thieves. I'm afraid our common soldiers have proven ineffective."),
        (630.125,"Prime Minister Madal","Thus I would ask that you send your strongest men instead to help remedy this problem."),
        (636.625,"Shera","Very well. If the people are suffering, I do not see much choice in the matter. I will have them make for this town at once."),
        (640.625,"Prime Minister Madal","Thank you, Your Highness. I will convey your orders to your guard at once. These thieves will be dealt with swiftly."),
        (644.0,"Prime Minister Madal","Come everyone, we should not hinder His Highness's departure any longer. Let us return to our duties."),
        (648.875,"Crafty Aristocrat","Prince Shera, we believe that you will bring back a fine gemstone for the crown."),
        (652.875,"Sly Aristocrat","Yes, yes. The journey will be dangerous, but we eagerly await your return."),
        (659.25,"Prime Minister Madal","We shall take our leave. Godspeed, and I pray for good fortune on your journey."),
        (667.375,"Shera","(This is a test that will determine whether the people will approve of me as the rightful emperor...)"),
        (670.125,"Shera","(I must not betray their faith in me!)")]
    ids={"Shera":100003200,"Prime Minister Madal":100011600,"Crafty Aristocrat":200106600,"Sly Aristocrat":200106610}
    dialogue=[{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),"native_teller":True,"text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(633+x*1.5772),round(771+y*1.5793)]
    actors=[{"event_id":200001,"npc_id":100003200,"xy":xy(205,211),"layer":3},
        {"event_id":200002,"npc_id":100011600,"xy":xy(131,210),"layer":3},
        {"event_id":200003,"npc_id":200106600,"xy":xy(168,283),"layer":3},
        {"event_id":200004,"npc_id":200106610,"xy":xy(242,283),"layer":3}]
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([953,1339])
    script.music("la108_event_army.acb")
    script.face(200001,2)
    script.face(200002,1)
    script.face(200003,3)
    script.face(200004,3)
    script.say(0)
    script.say(1)
    script.face(200001,0)
    script.say(2)
    script.say(3)
    script.say(4)
    script.face(200002,2)
    script.face(200003,0)
    script.say(5)
    script.face(200003,3)
    script.face(200002,1)
    script.say(6)
    script.face(200001,2)
    script.say(7)
    script.face(200001,0)
    script.say(8)
    script.face(200001,2)
    for index in range(9,19):script.say(index)
    script.face(200002,0)
    script.face(200001,0)
    script.say(19)
    script.say(20)
    script.say(21)
    script.window(False)
    script.face(200003,0)
    script.face(200004,0)
    script.move(200003,*xy(168,500),2,wait=False)
    script.move(200004,*xy(242,500),2)
    script.visible(200003,False)
    script.visible(200004,False)
    script.face(200002,1)
    script.face(200001,2)
    script.say(22)
    script.window(False)
    script.face(200002,0)
    script.move(200002,*xy(131,500),2)
    script.visible(200002,False)
    script.face(200001,0)
    script.pause(45)
    script.say(23)
    script.say(24)
    original="data/client/files/common_lang/sd/map/42/Ver17_142010300.cpk"
    digest=hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()
    native={"format_version":1033,"map_resource_id":"242103","room_id":0,"start_position":[0,16,23],"dimensions":[33,43],
        "camera_origin":[633,771],"camera_target":[953,1339],"existing_map":{"resource_id":"242103","cpk":original,"format_version":1045,"sha256":digest},
        "actors":actors,**script.finish(),"provenance":{"source":"DcyVjCbLOeQ:537.625-671.5",
            "dialogue":"25 complete actual English source panels. Scene-local Shera, Prime Minister Madal, Crafty Aristocrat and Sly Aristocrat labels preserve the source name reveals and titles while retaining every original Exvius NPC master. The source's interrupted them- uses an ordinary hyphen.",
            "map":"Intact original 242103 room0, version17, format1045 and33x43 geometry.121/122 actual source terrain inliers establish the same complete palace landing used by the opening, now about117 native pixels farther south. No replacement atlas or map edit. Source544.375->575/649/668 has670/692/691 inliers and below0.04pixel offsets, proving no in-scene pan.",
            "cast":"Four actual characters, rather than a third invented aristocrat from the old plan. Original Crown Prince Shera100003200 at205,211 West, Madal100011600 at131,210 East, Aristocrat1 200106600 at168,283 North and Aristocrat2 200106610 at242,283 North. Original whole sheets and default frame/display/timing fields retained. Their initial RGB errors are22.86/13.67/9.39/9.72. False earlier generic-gentleman registrations are retained as rejected evidence, never used as actors or positions.",
            "turns":"Shera turnsSouth to address the common people and nobles, West toward Madal for the crown-gem discussion, South for his departure announcement, then West again. Crafty Aristocrat turnsSouth for Hmm... and backNorth afterward, source575pose0 error13.21. Madal briefly turnsWest toward that aside, thenEast to Shera, South when dismissing the group, East for his final farewell.",
            "departures":"Both aristocrats leaveSouth simultaneously after the Sly Aristocrat's final reply. Direct paired source653.5/654/654.5 positions are168,319and242,319;168,358and242,358;168,395and242,395, errors11.50-13.85. This proves a shared roughly76sourcepixels/second route, native speed2, not staggered exits. Their later positions below the cinema panel are hidden. Madal then delivers his farewell facingEast, turnsSouth and follows alone:660at131,263 and662at131,414, errors15.57/21.38, same speed2. Shera remainsSouth for two closing thoughts. Cinema stays open during the departures exactly as in the source; no extra exposed floor or unrecorded scene switch.",
            "music":"Preserved Army resource400108, la108_event_army.acb. Source541/578/618/650/667 normalized correlations0.9925/0.9896/0.9964/0.9954/0.9838; actual offsets3.324125/40.324125/21.88825/53.88825/12.452375 reflect normal58.435875-second loop wraps. Original working bank bytes unchanged.",
            "termination":"Standard native opcode8 dialogue and op24/op67/op4/op92 completion after the final source fade. No engine changes, generated replacement art or runtime pass claimed."}}
    fields={"actors":[_original_actor(name,ident) for name,ident in ids.items()],"dialogue":dialogue,"native":native,
        "status":"Individually authored25-page intact-palace scene with four original actors, measured simultaneous noble departures, Madal's later exit and Shera's solitary thoughts. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"25 complete original English pages.","background":"Intact original map242103 room0, all member and room bytes preserved.","poses":"Four original whole NPC sheets, source-facing changes and measured normal native movement.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"canvas_cells":[33,43],"camera_origin_native":[633,771],"camera_target":[953,1339],"native_grid":[[1.5772,0,0],[1.5793,0,0]],
        "source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"measured_source_native_viewport_height":1137.096,"reference_seconds":544.375}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"original_cpk":original,"room":0,"sha256":digest,"projection":projection},"geometry":projection,
        "map_evidence":"build/release/beta/r55/scene-7700107-map-source.json","camera_evidence":"build/release/beta/r55/scene-7700107-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700107-actor-source.json","movement_evidence":"Temporary/story-scene-planning/7700107-movement-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700107-music-source.json","dialogue_pages":25,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_captain_of_the_guard(value):
    """Original torchlit hall, northern approach and measured southward reframe."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission="7700201"
    lines=[
        (765.25,"???","Prince Shera! Prince Shera!"),
        (770.875,"Shera","I'm sorry, do I know you?"),
        (773.5,"???","Apologies, Your Highness! My name is Ozetta."),
        (777.0,"Ozetta","I came as quickly as I could. Prime Minister Madal has instructed me to join you on your journey."),
        (780.25,"Shera","Ozetta, was it? I suppose that would mean you are to be my guard."),
        (783.875,"Ozetta","Yes, sir. Officer Ozetta, Magitek Armor Division, at your service."),
        (790.375,"Ozetta","I personally trained under General Wilhelm in my early days. I will serve you as best I can, Prince Shera!"),
        (797.25,"Shera","Good. I will be glad to have your help, Ozetta. If you received instruction from the general, I have every faith in your abilities."),
        (802.875,"Shera","You look troubled. Is something on your mind?"),
        (807.375,"Ozetta","I...feel that I should inform you...I was only just appointed an officer a few days ago, so my experience is very limited..."),
        (811.375,"Ozetta","But please, rest assured! Should the need arise, I am prepared to give my life to protect yours, sir!"),
        (814.25,"Shera","Every great commander begins somewhere. I am pleased to have you here, soldier."),
        (819.5,"Ozetta","Thank you, sir... The general did not exaggerate when he told me what a kind person you are..."),
        (822.125,"Ozetta","I swear to you! I will not let you down!"),
        (826.375,"Shera","That's the spirit. Now, where is this scholar who is supposed to accompany us?"),
        (829.375,"Ozetta","The scholar has arranged to meet us in a nearby village, sir."),
        (833.0,"Ozetta","If it pleases Your Highness, we can head there now. This way, Prince Shera!")]
    ids={"Shera":100003200,"Ozetta":100011300}
    dialogue=[{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids.get(name,100011300)),"native_teller":name!="Ozetta","text":text} for t,name,text in lines]
    origins={"initial":[1736,2222],"final":[1736,2338]}
    def xy(x,y,view="initial"):
        ox,oy=origins[view]
        return [round(ox+x*1.5772),round(oy+y*1.5793)]
    actors=[{"event_id":200001,"npc_id":100003200,"xy":xy(187,-40),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(150,-100),"layer":3,"initial_visible":False}]
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([2056,2790])
    script.window(False,force=True)
    script.music("la202_town_imperialcapital.acb")
    script.face(200001,0)
    script.face(200002,0)
    script.move(200001,*xy(187,285),2)
    script.window(True)
    script.say(0)
    script.face(200001,3)
    script.visible(200002,True)
    script.move(200002,*xy(150,136),2)
    for i in range(1,6):script.say(i)
    script.window(False)
    script.camera(2056,2906,1,wait=False)
    script.move(200002,*xy(150,210,"final"),2)
    script.face(200002,1)
    script.face(200001,2)
    for i in range(6,16):script.say(i)
    script.face(200001,0)
    script.face(200002,0)
    script.move(200002,*xy(150,283,"final"),2)
    script.face(200002,3)
    script.say(16)
    script.window(False,wait=True,force=True)
    script.face(200002,0)
    script.move(200002,*xy(150,600,"final"),2,wait=False)
    script.pause(60)
    script.face(200001,0)
    script.move(200001,*xy(187,500,"final"),2,wait=False)
    script.pause(67)
    original="data/client/files/common_lang/sd/map/42/Ver17_142010300.cpk"
    digest=hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()
    native={"format_version":1033,"map_resource_id":"242103","room_id":9,"start_position":[9,35,48],"dimensions":[71,66],
        "camera_origin":[1736,2222],"camera_target":[2056,2790],"existing_map":{"resource_id":"242103","cpk":original,"format_version":1045,"sha256":digest},
        "actors":actors,**script.finish(),"provenance":{"source":"DcyVjCbLOeQ:759.75-838.125",
            "dialogue":"17 complete source English pages. Preserve the actual ??? caller through the self-introduction, then original English Ozetta100011300. Source-local Shera resolves the source label without renaming Crown Prince Shera100003200.",
            "map":"Original242103 room9,71x66, version17 and format1045, preserved byte-for-byte. Bounded source registration ranks room9first with22/39inliers and native source origin1736.10,2221.93. Direct full native-plane/object comparison rejects unrelated room10/14. Room9retains all177originalobjects, including20111/20112lighting atlases and native foreground column geometry. Parent confirmed that helper alpha-only preview omits some native blend/lighting/SSbp behavior; no original lighting is repainted to satisfy that preview.",
            "opening":"Full-world source initially has Shera walkingSouth on the red carpet. Authored initial offscreen187,-40to observed187,285uses native speed2. He stops for the actual offscreen call, turnsNorth, and Ozetta entersSouthfrom above at150,-100to150,136. Source769/771/783OzettaSouthpose0matches14.62/14.47/14.68RGBerror; Shera remains187,285North. No invented caller body or third NPC.",
            "approach":"After introducing the Magitek Armor Division, Ozetta walksSouth to stand at Shera's left while the camera quietly pansSouth. Source765.25->790terrain registration has165inliers and -73.3818sourceY; native displacement116. Fixed initial origin1736,2222and final1736,2338, targets2056,2790and2056,2906. Camera speed1and Ozetta movement speed2retain quiet simultaneous motion. Final original NPC positionsOzetta150,210EastandShera187,211Westmatch14.42/25.93RGBerror. Ordinary original East pose12 matches the actual pledge; no extra kneel or oath effect is invented.",
            "departure":"After the village directions, Ozetta steps73sourcepixelsSouthto150,283and turnsNorth to call Thisway, source833pose4error12.57. Shera turnsSouth. Cinema closes for the actual full-world departure. Ozetta leadsSouth and Shera follows60ticks later; source836positions150,444and187,296,errors21.06/23.81, are reproduced by the observed speed2and127tickdeparture hold. Both continue under the final fade; unseen stopping endpoints are authored beyond the visible route, not claimed recorded stops.",
            "camera":"Initial765.25->771/783has415/375inliers and below0.01pixel vertical displacement. Final790->833/836has369/371inliers and below0.02pixel displacement. No follow-pan after the final departure.",
            "music":"Preserved Imperial Capital resource400202,la202_town_imperialcapital.acb. Source763/785/810/831correlations0.99265/0.98671/0.98403/0.99276; offsets3.121875/25.121875/50.121875/7.11025reflect actual64.011625-second loop wrap. Original working bank bytes unchanged.",
            "termination":"Standard native opcode8dialogue and normal op24/op67/op4/op92completion. Full original columns, torches, light blending and ambient animation remain native. No engine edits or runtime pass claimed."}}
    fields={"actors":[_original_actor(name,id) for name,id in ids.items()],"dialogue":dialogue,"native":native,
        "status":"Individually authored17-page original palace-hall scene, offscreen name reveal, measured Ozetta approach and quiet south pan, intact native torch/column lighting, staggered final departure. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"17 complete original English panels, actual ??? name reveal retained.","background":"Intact242103room9and all177originalobjects, native lighting preserved.","poses":"Two original complete NPC sheets, actual standing pledge and measured paths/turns.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"canvas_cells":[71,66],"camera_origin_native":[1736,2222],"camera_target":[2056,2790],"final_camera_origin":[1736,2338],"native_grid":[[1.5772,0,0],[1.5793,0,0]],
        "source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"measured_source_native_viewport_height":1137.096,"reference_seconds":765.25}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"original_cpk":original,"room":9,"sha256":digest,"projection":projection},"geometry":projection,
        "map_evidence":"build/release/beta/r55/scene-7700201-map-source.json","map_comparison":"Temporary/story-scene-planning/7700201-original-room-comparison.jpg",
        "camera_evidence":"build/release/beta/r55/scene-7700201-camera-source.json","actor_evidence":"build/release/beta/r55/scene-7700201-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700201-movement-contact.jpg","music_evidence":"build/release/beta/r55/scene-7700201-music-source.json",
        "dialogue_pages":17,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_the_go_getter_assassin(value):
    """Complete dining-chamber reveal and Shine's source-specific held threat."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700204"
    lines = [
        (1015.75, "Crafty Aristocrat", "What will you do, Lord Madal? Once that upstart becomes the emperor, he'll..."),
        (1027.5, "Sly Aristocrat", "After all that's happened, I've no doubt Shera despises Lazarov. Given that it's known we supported Lazarov, we will likely lose our positions at court."),
        (1030.875, "Prime Minister Madal", "I know. That is why Shera must be eliminated before the coronation."),
        (1036.25, "Prime Minister Madal", "An official coronation... What utter nonsense... Curse the rabbles and their support for that brat...!"),
        (1039.625, "???", "There's no need to get so agitated. Why else would you have me here?"),
        (1044.75, "Prime Minister Madal", "Ah, yes. You're right, Shine. As long as we have you around, we've nothing to fear."),
        (1047.375, "Superficial Aristocrat", "Lord Madal, who is this woman?"),
        (1053.5, "Prime Minister Madal", "A spy who used to work for Sozhe as a maid. Her name is Shine."),
        (1056.75, "Sly Aristocrat", "Shine? I've heard that name before. She has quite the reputation in the underworld..."),
        (1062.625, "Prime Minister Madal", "At present, Shine is serving as Shera's maid. She's the one who has been supplying us with information on the prince."),
        (1064.0, "Crafty Aristocrat", "Shera's maid?"),
        (1070.0, "Crafty Aristocrat", "...Splendid. Shera's most trusted subordinate is in fact a traitor working for us."),
        (1073.875, "Sly Aristocrat", "But, after Sozhe's death, why did this woman align herself with you and not Shera?"),
        (1079.875, "Superficial Aristocrat", "Because she knows who the real emperor should be, no doubt."),
        (1086.25, "Sly Aristocrat", "Hm... Even so, she used to be in Sozhe's employ. Can she truly be trusted?"),
        (1090.0, "Shine", "For the right price, I'll do anything. ...Even this."),
        (1092.375, "Sly Aristocrat", "Eeek! What is the meaning of this!?"),
        (1097.625, "Shine", "Does anyone want this fellow dead? If so, you need but hand over the coin...and I'll send his head flying right away."),
        (1101.125, "Sly Aristocrat", "E-enough! You've made your point! You can be trusted... Now, let go of me!"),
        (1106.0, "Shine", "It appears no one is willing to pay for your death. Consider yourself lucky."),
        (1113.375, "Prime Minister Madal", "Heheheh... I do believe everyone understands just how trustworthy you are now. Shine, be sure to take good care of Shera for me."),
        (1116.5, "Shine", "I do the work I'm paid for. Nothing more, nothing less.")]
    ids = {"Prime Minister Madal":100011600, "Crafty Aristocrat":200106600, "Sly Aristocrat":200106610, "Superficial Aristocrat":200106620}
    dialogue = [{"evidence_seconds":t, "display_name":name, "native_teller":True, "text":text,
        **({"actor_npc_id":str(ids[name])} if name in ids else {})} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772), round(58+y*1.5793)]
    path = "data/events/art/7700204-dining-chamber-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    report = "build/release/beta/r55/scene-7700204-background-generated.json"
    json.loads((r.ROOT/report).read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation", "approval_date":"2026-12-15", "recording":"DcyVjCbLOeQ:1004-1118.375", "generation_report":report,
        "source_gap":"Reuse the single confirmed negative Data dump finding for missing 297701. One deliberate native generation creates this different whole venue, no repeated resource variants or search elsewhere.",
        "projection":"The source 1012 conversation view maps to background origin 0,0; source 1007 early view maps to 275,0. Measured independent scale 1.5772/1.5793 and 174.498 source pixels of west pan give a whole two-view union about 922x1137 native pixels.",
        "coverage":"Complete 1024x1385 background retains the stone dining table and fruit bowl, red chair, upper-right column, both white-cloth flower stands, actual black structural face and foreground sofa corners. The 102 right and 248 lower native pixels beyond the recorded union are adapted continuation or actual exterior black void. UI excluded.",
        "limits":"Generated stone cracks, cloth, fruit, foliage, column and sofa contours differ from source. The factual report records actual returned size and whole-terrain landmark fitting. No missing texture is falsely called recovered original art."}
    textures = [{"path":path, "name":"scene_7700204_dining_chamber.png", "sha256":digest, "provenance":scenery}]
    objects = [{"name":"complete dim dining chamber and source exterior void", "texture":digest, "provenance":scenery,
        "parts":[{"rectangle":[0,0,1024,1385], "translation":[58,58], "scale_percent":100, "layer":1}]}]
    assets = json.loads((r.ROOT/"build/release/beta/r55/scene-7700204-shine-ownership.json").read_text(encoding="utf8"))
    actors = [{"event_id":200001, "npc_id":100011600, "xy":xy(117,203), "layer":3},
        {"event_id":200002, "npc_id":200106600, "xy":xy(98,276), "layer":3},
        {"event_id":200003, "npc_id":200106610, "xy":xy(154,276), "layer":3},
        {"event_id":200004, "npc_id":200106620, "xy":xy(62,240), "layer":3}]
    def graphic(ident,name,visible):
        asset = assets[name]
        ground = xy(316,328)
        actors.append({"event_id":ident, "event_kind":0,
            "xy":[ground[0]-asset["target_pivot"][0],ground[1]-asset["target_pivot"][1]],
            "image":{"atlas_id":30000+ident-200000, "name":f"scene_7700204_{name}.png", "generated_strip":{"animation":name},
                "sha256":asset["native_strip_sha256"], "event_fields":[*asset["frame_size"],0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,1,4,12,0,3,int(visible),0).hex(), "page_flags_hex":"00000000"}})
    graphic(200005,"shine_standing",True)
    graphic(200006,"shine_knife_threat",False)
    def knife_origin(x,y):
        px,py = xy(x,y)
        pivot = assets["shine_knife_threat"]["target_pivot"]
        return [px-pivot[0],py-pivot[1]]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([653,626])
    script.window(False,force=True)
    script.music("la104_event_wrongness.acb")
    script.face(200001,0)
    script.face(200002,3)
    script.face(200003,3)
    script.face(200004,1)
    script.pause(180)
    script.camera(378,626,2)
    script.window(True)
    for i in range(5):script.say(i)
    script.face(200001,3)
    script.move(200001,*xy(117,184),2)
    script.face(200001,1)
    script.face(200002,1)
    script.face(200003,1)
    script.say(5)
    script.say(6)
    script.face(200001,0)
    script.face(200002,3)
    script.face(200003,3)
    for i in range(7,11):script.say(i)
    script.face(200002,1)
    script.face(200003,1)
    for i in range(11,16):script.say(i)
    script.visible(200005,False)
    script.visible(200006,True)
    script.move(200002,*xy(80,276),4,wait=False)
    script.move(200003,*xy(144,276),4,wait=False)
    script.move(200006,*knife_origin(238,328),8)
    for i in range(16,20):script.say(i)
    script.move(200006,*knife_origin(316,328),8)
    script.visible(200006,False)
    script.visible(200005,True)
    script.face(200001,1)
    script.say(20)
    script.say(21)
    script.pause(45)
    width,height = 22,24
    native = {"format_version":1033, "map_resource_id":"297701", "room_id":1, "start_position":[1,11,10],
        "camera_origin":[333,58], "camera_target":[653,626], "dimensions":[width,height],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)], "objects":objects, "actors":actors, **script.finish(),
        "provenance":{"source":"DcyVjCbLOeQ:1004-1118.375",
            "dialogue":"22 complete actual English panels. Preserve ??? until Madal names Shine, and all four exact source titles including Superficial Aristocrat. Scene-local tellers supply Shine without inventing a master NPC record.",
            "cast":"Original Madal100011600 and all three separate Aristocrat masters200106600/610/620. Source initial RGB errors11.19/10.92/10.46/12.08. Shine's actual blue hood, mask, costume and small planted shadow are individually generated from this recording; no verified original binding exists. The sole targeted Data dump Shine check found only an unusable summon banner. No Amelia replacement or fabricated NPC ID is used.",
            "reveal":"Full-world source begins east of the group with only Shine visible. Native initial origin333,58 and target653,626 pans275nativepixels West to58,58/378,626. Direct1007->1012 has74 stable inliers and174.498sourceX; later1012->1045/1093/1114 has212/221/215inliers and below0.08pixel offsets. Cinema opens only after the reveal. No extra camera move accompanies the threat.",
            "turns":"Madal beginsSouth, steps19sourcepixelsNorth to117,184 and turnsEast toward the first unknown speaker. The two front nobles turnEast toward Shine, thenNorth during Madal's explanation; Superficial Aristocrat remainsEast. Both front nobles turnEast again as they question her loyalty. Madal remainsSouth through the held threat and turnsEast for his final order. No one leaves before the final fade.",
            "threat":"After For the right price...Even this, Shine makes the short fast westward move from measured boot support316,328 to238,328. Her complete weapon action includes hood, face covering, body, entire arm/hand, gold hilt, full pale blade and shadow as one2Downer per phase. Sly recoils10sourcepixelsWest to144,276 and Crafty18West to80,276, retaining original East poses; their1093errors10.48/10.23and1114errors10.49/10.35prove they remain there after release. No invented strike, injury, blood, victim replacement pose or combat outcome. Shine withdrawsEast to her original ground after the lucky-death line and resumes her recorded quiet stance.",
            "artwork":"Each separate Shine action was generated with all four phases in one actual native call. A precise complete-animation native edit corrects only the short blade reach in all four threat phases, retaining measured body scale and placement; initial generation and correction reports remain separate truthful evidence. Complete2Dsilhouette ownership includes detached hood/blade/boot/shadow parts, no row/grid/gap partitions. Generated fine contours, slight idle/hold timing and exact original pixel fidelity remain explicit adaptations.",
            "music":"Preserved Wrongness104,la104_event_wrongness.acb. Source1008/1040/1074/1094/1112 correlations0.99017/0.99018/0.99312/0.99055/0.98753, advancing offsets4.086875/36.086875/9.1345/29.1345/47.1345 with actual60.952375-second loop. Original bank bytes unchanged; no guessed weapon sound or magic effect.",
            "termination":"Standard native opcode8 dialogue and normal op24/op67/op4/op92 completion. All five source characters remain visible through final fade. No engine edits, headless or phone pass claimed."}}
    generated_cast = [{"name":"Shine", "native_event_ids":[200005,200006], "npc_master_status":"No verified original NPC binding, no fabricated master allocated.",
        "source":"DcyVjCbLOeQ:1015.75-1118.375", "provenance":"approved_offline_adaptation", "approval_date":"2026-12-15", "animations":["shine_standing","shine_knife_threat"]}]
    fields = {"actors":[_original_actor(name,id) for name,id in ids.items()], "generated_cast":generated_cast, "dialogue":dialogue, "authored_textures":textures, "animation_assets":assets,
        "backdrop":{"texture_name":"scene_7700204_dining_chamber.png", "bounds_native":[58,58,1082,1443], "provenance":scenery}, "native":native,
        "status":"Individually authored22-page conspiracy chamber, complete early camera reveal, four original conspirators and true source-specific blue-hooded Shine, measured knife threat/recoil/release. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"22 complete actual English pages and exact source name reveal.", "background":"One complete connected dining chamber with all recorded furniture, actual structural black face and native portrait margin.",
            "poses":"Four original whole NPC sheets plus two deliberately generated complete four-phase Shine actions, whole-animation blade correction and2Downership.", "runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height], "origin_native":[58,58], "camera_origin_native":[333,58], "camera_target":[653,626], "final_camera_origin":[58,58],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]], "source_viewport":[5,0,613,1080], "normalized_viewport":[410,720], "reference_seconds":1012, "measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission, "background_source":{"bounds_native":[58,58,1082,1443], "projection":projection, "generation_report":report},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest), "camera_evidence":"build/release/beta/r55/scene-7700204-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700204-actor-source.json", "generated_actor_ground":"build/release/beta/r55/scene-7700204-shine-ground-source.json",
        "art_gap":"build/release/beta/r55/scene-7700204-art-source-gap.json", "movement_evidence":"Temporary/story-scene-planning/7700204-movement-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700204-music-source.json", "dialogue_pages":22, "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True



def native_the_nameless_village(value):
    """Roof-occluded entrance, translucent original Amelia and westward guidance."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission="7700208"
    lines=[
        (1354.5,"Shera","I'm glad we made it to the village, but I don't see our scholar anywhere..."),
        (1359.125,"Ozetta","I'm terribly sorry! I didn't double-check all the details of my mission! Please punish me as you see fit!"),
        (1362.0,"Shera","O-Ozetta, there's no need for any kind of punishment. All we have to do is search the village together."),
        (1366.875,"Ozetta","Oh...your kindness knows no bounds, Prince Shera... I swear, I will find our scholar!"),
        (1371.875,"???","...Prince Shera."),
        (1375.125,"Ozetta","Who goes there? What manner of knave are you? Stay away from Prince Shera!"),
        (1379.5,"???","I have the information you require regarding the scholar."),
        (1382.375,"Ozetta","What are you playing at...?"),
        (1386.625,"Shera","Ozetta, it's all right. I know that voice... Right, Amelia?"),
        (1391.625,"Amelia","Circumstances dictated this mode of arrival. Please forgive my indiscretion."),
        (1395.125,"Shera","It is no matter. More importantly, where is our scholar?"),
        (1400.5,"Amelia","Of course. His name is Riley, and he is more renowned for being a hunter of ores rather than a scholar."),
        (1405.125,"Amelia","It seems he patrons the tavern every day, but his knowledge is on par with that of any expert."),
        (1408.5,"Amelia","He is probably at the tavern right now. I will show you the way."),
        (1414.375,"Ozetta","Just a moment. By order of the prime minister, you were supposed to be with the raid unit, Lady Amelia."),
        (1417.0,"Ozetta","So, what exactly are you doing here?"),
        (1422.875,"Amelia","I cannot answer your question at this time."),
        (1426.25,"Amelia","But, I will say this. Everything I do is for the sake of the prince."),
        (1430.0,"Ozetta","...Very well. However, if you try any funny business with Prince Shera, I won't hesitate to cut you down. Are we clear?"),
        (1433.5,"Amelia","And, I would do the same to you. Now then, Prince Shera. This way.")]
    ids={"Shera":100003200,"Ozetta":100011300,"Amelia":100003300}
    dialogue=[{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids.get(name,100003300)),"native_teller":name in ("Shera","???"),"text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path="data/events/art/7700208-village-junction-background.png"
    digest=hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    report="build/release/beta/r55/scene-7700208-background-generated.json"
    json.loads((r.ROOT/report).read_text(encoding="utf8"))
    scenery={"source":"approved_offline_adaptation","approval_date":"2026-12-15","recording":"DcyVjCbLOeQ:1348.125-1438.25","generation_report":report,
        "source_gap":"Confirmed missing297701Data dump evidence reused without repeat variants. One deliberate native generation recreates the whole sunny village junction.",
        "coverage":"Full672x1385terrain retains source647x1137native view at1.5772/1.5793scale, including the lower-left large roof actually visible in the source full-world opening. Only25right/248lower pixels extend beyond recording. All UI and original actors excluded from terrain.",
        "limits":"Generated grass, dirt, flowers, shop sign, timber/roof contours and lower adapted frontage differ from source. Whole-terrain landmark fitting is factual, no recovered original atlas claim. Original NPC positions, display scale and complete bodies are not stretched."}
    textures=[{"path":path,"name":"scene_7700208_village_junction.png","sha256":digest,"provenance":scenery}]
    objects=[{"name":"complete sunny village junction and two house foregrounds","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":1}]}]
    ghost=json.loads((r.ROOT/"build/release/beta/r55/scene-7700208-translucent-ownership.json").read_text(encoding="utf8"))
    roof=json.loads((r.ROOT/"build/release/beta/r55/scene-7700208-foreground-roof-ownership.json").read_text(encoding="utf8"))
    def ghost_xy(x,y):
        p=xy(x,y)
        return [p[0]+ghost["native_origin_offset"][0],p[1]+ghost["native_origin_offset"][1]]
    actors=[{"event_id":200001,"npc_id":100003200,"xy":xy(430,266),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(400,228),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(113,265),"layer":3,"initial_visible":False}]
    for ident,animated in [(200004,True),(200005,False)]:
        image={"atlas_id":30000+ident-200000,"name":f"scene_7700208_amelia_{'walk' if animated else 'hold'}.png",
            "sha256":ghost["native_strip_sha256"] if animated else ghost["native_frame_sha256"][0],
            "event_fields":[*ghost["frame_size"],0,0,0,0,100],"page_image_hex":struct.pack(">hh7B",0,0,int(animated),4 if animated else 1,20 if animated else 0,0,3,0,0).hex(),"page_flags_hex":"00000000"}
        image.update({"generated_strip":{"animation":"amelia_translucent"}} if animated else {"generated_frame":{"animation":"amelia_translucent","index":0}})
        actors.append({"event_id":ident,"event_kind":0,"xy":ghost_xy(-50,265) if animated else ghost_xy(113,265),"image":image})
    actors.append({"event_id":200006,"event_kind":0,"xy":roof["native_origin"],"image":{"atlas_id":30006,"name":"scene_7700208_foreground_roof.png",
        "source":roof["path"],"sha256":roof["sha256"],"event_fields":[*roof["dimensions"],0,0,0,0,100],
        "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,4,1,0).hex(),"page_flags_hex":"00000000"}})
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.window(False,force=True)
    script.music("la201_town_village.acb")
    script.face(200001,2)
    script.face(200002,2)
    script.face(200003,1)
    script.move(200001,*xy(223,266),2,wait=False)
    script.move(200002,*xy(150,228),2)
    script.window(True)
    script.say(0)
    script.face(200002,1)
    script.move(200002,*xy(168,228),2)
    script.say(1)
    script.say(2)
    script.say(3)
    script.visible(200004,True)
    script.move(200004,*ghost_xy(113,265),2)
    script.visible(200004,False)
    script.visible(200005,True)
    script.say(4)
    script.face(200002,0)
    script.move(200002,*xy(168,265),2)
    script.face(200002,2)
    script.say(5)
    script.say(6)
    script.move(200002,*xy(150,265),2)
    script.say(7)
    script.say(8)
    script.visible(200005,False)
    script.visible(200003,True)
    for index in range(9,20):script.say(index)
    script.window(False,wait=True,force=True)
    script.face(200003,2)
    script.move(200003,*xy(-110,265),2,wait=False)
    script.pause(120)
    script.face(200002,2)
    script.face(200001,2)
    script.move(200002,*xy(-110,265),2,wait=False)
    script.move(200001,*xy(-110,266),2,wait=False)
    script.pause(120)
    width,height=22,24
    native={"format_version":1033,"map_resource_id":"297701","room_id":2,"start_position":[2,6,10],"dimensions":[width,height],
        "camera_origin":[58,58],"camera_target":[378,626],"terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{"source":"DcyVjCbLOeQ:1348.125-1438.25",
            "dialogue":"20 complete original English pages. Preserve both ??? labels and Shera's recognition before Amelia's source name. Exact patrons the tavern wording retained, no editorial correction or later twin reveal.",
            "camera":"One fixed village view. Actual1349->1355has704terrain inliers;1355->1376/1395/1436has1276/1281/1272with below0.06pixeloffset. No pan or invented second location. Native camera378,626and blank24row portrait canvas.",
            "entrance":"Original Shera100003200and Ozetta100011300walkWestfrom offscreen430,266and400,228to source223,266and150,228. The complete lower-right foreground roof has its actual global2Dred-tile component123, whole convex silhouette, rim and all internal black seams, not a strip/grid cut. Its canonical RGB exactly matches the complete background,0mismatches. Native layer4overNPC layer3preserves actual partial leg occlusion while they emerge from behind the roof.",
            "movement":"Ozetta steps18sourcepixelsEastto168,228and facesEast for his apology, verified1359.125/1362/1366.875/1371.875pose12errors15.01/14.56/14.60/14.61. After Amelia calls, he steps37Southto168,265and facesWest to challenge her. He then advances18Westto150,265for What are you playing at, before Shera's recognition;1386.625pose8error14.43. Shera remains223,266West throughout the exchange.",
            "translucency":"Amelia100003300actually WALKS EAST while already translucent, from offscreenWestto113,265. The early fixed-position0.02/0.06delta values are rejected as an opacity ramp because actual1369.25shows her displaced walking pose entering the mask. Actual held relative alpha is0.610247, range0.6090-0.6132through1386.625. One actual native generation call contains ALL FOUR complete original East-walk bodies, followed by authorized whole-originalRGBAintegration with0RGB/alpha/silhouette mismatches. Each original full2Dcomponent13-16was owned from the whole sheet, not cell cuts. Original186percent scale and exact native pose offsets retained; normalized export scale1.0. Native op7supplies East translation, then the complete first pose holds statically. After Shera recognizes her, source1386.75is fully visible; switch directly to the original normal NPC. No invented slow fade, spell, jump, magic ring or guessed opacity opcode.",
            "guidance":"Amelia remainsEast through the discussion, actual opaque1395pose12at113,265with29.71RGBerror. After her final Thisway, full cinema closes, she leadsWest at native speed2; Ozetta and Shera follow together120ticks later. At source1436they have only just begun moving, Ozetta148,265andShera222,266, then continueWestunder the final fade. No unseen stop or forced additional departure is claimed.",
            "music":"Preserved Village resource400201,la201_town_village.acb. Source1351/1376/1405/1431correlations0.99439/0.99254/0.99074/0.97657, offsets2.8055/27.8055/56.8055/18.3905with actual64.415-secondloop. Bank bytes unchanged.",
            "termination":"Standard native opcode8dialogue and op24/op67/op4/op92completion. Every source identity retains its Exvius master; no engine changes or completed-set runtime pass claimed."}}
    fields={"actors":[_original_actor(name,id) for name,id in ids.items()],"dialogue":dialogue,"authored_textures":textures,"animation_assets":{"amelia_translucent":ghost},
        "backdrop":{"texture_name":"scene_7700208_village_junction.png","bounds_native":[58,58,730,1443],"provenance":scenery},"native":native,
        "status":"Individually authored20-page village scene, actual roof-occluded entrance, original constant-translucent Amelia East walk and static hold, exact recognition reveal, guarded approaches and guide-led west departure. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"20 complete actual English panels, source name reveal and unusual exact wording retained.","background":"One complete sunny village junction and full2Downed foreground roof with identical RGB.","poses":"Three original whole NPC sheets and all four original East-walk poses in one generated/integrated constant-alpha animation, no fabricated fade ramp.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],"native_grid":[[1.5772,0,0],[1.5793,0,0]],
        "source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"reference_seconds":1355,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,730,1443],"projection":projection,"generation_report":report},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),"camera_evidence":"build/release/beta/r55/scene-7700208-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700208-actor-source.json","alpha_evidence":"build/release/beta/r55/scene-7700208-alpha-source.json",
        "foreground_evidence":"build/release/beta/r55/scene-7700208-foreground-roof-ownership.json","movement_evidence":"Temporary/story-scene-planning/7700208-movement-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700208-music-source.json","dialogue_pages":20,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True






def native_the_night_before(value):
    """Original two-script forest plan, dining report and actual black threat."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700608"
    lines = [
        (4627.5,"Shera","The truth is, I wish for you to lend me your strength. I will not force you to go against your will, however."),
        (4631.0,"Shera","Please decide for yourselves if you are willing to cooperate."),
        (4634.5,"Amelia","Prince Shera, are you...are you sure this is a good idea?"),
        (4637.5,"Shera","I feel that everyone here can be trusted."),
        (4642.5,"Shera","Any failure shall rest solely on me. It will mean that I was not worthy of the crown."),
        (4644.125,"Amelia","...As you wish."),
        (4649.0,"Shera","Very well, let us begin. The plan shall be..."),
        (4692.875,"Mercenary","Prime Minister, it looks like Shera made it back in one piece. Is he going to get us back for what happened at the cave?"),
        (4698.25,"Prime Minister Madal","I'm aware of the situation. I didn't think it would come down to this, but the time has come for our last resort..."),
        (4700.125,"Mercenary","Oh? And, what is it?"),
        (4702.875,"Prime Minister Madal","Before being questioned, we take advantage of the chaos and assassinate Shera."),
        (4709.375,"Mercenary","The assassin's gonna be that woman, Shine? Can we really trust her?"),
        (4716.125,"Prime Minister Madal","So far, Shine has provided me with complete and accurate information about Shera. There shouldn't be any problem."),
        (4719.125,"Prime Minister Madal","She's an assassin. She'd kill her own best friend for the right price."),
        (4724.625,"Prime Minister Madal","In fact, I've even arranged for her to be silenced afterwards. There's nothing to fear."),
        (4729.375,"Mercenary","Hmph...I certainly hope so. As long as I can make a royal mess of things, I'm fine with whatever."),
        (4743.125,"Prime Minister Madal","Finally, the time has come."),
        (4746.25,"???","Heheheh..."),
        (4750.625,"???","With the coronation tomorrow, I am one step closer to becoming emperor."),
        (4754.875,"???","Soon, the suffering of the people will come to an end."),
        (4759.0,"???","Today shall mark the end of the Zoldaad bloodline!")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400,
        "Fohlen":100004500,"Ilias":100004600,"Camille":100004700,"Emilia":100003310,"Prime Minister Madal":100011600}
    dialogue = [{"evidence_seconds":t,"display_name":name,"native_teller":name in ("Shera","Prime Minister Madal","Mercenary","???"),
        "text":text,**({"actor_npc_id":str(ids[name])} if name in ids else {})} for t,name,text in lines]
    previous = next(x for x in value["scenes"] if x["mission_id"]=="7700607")
    forest_textures = json.loads(json.dumps(previous["authored_textures"]))
    forest_objects = json.loads(json.dumps(previous["native"]["objects"]))
    for texture in forest_textures:
        texture["provenance"] = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
            "recording":"DcyVjCbLOeQ:4627-4651","reused_from":"7700607:4482.125-4614.0",
            "original_authoring":texture["provenance"],
            "registration":"Actual source4627..4649is exactlysame accepted forest,55.17source/87nativecameraWestfrom prior final view,752..784inliers. All canonical art and ownership bytes reused unchanged, no duplicate generation or art search."}
    def forest_xy(x,y):
        return [round(422+x*1.5772),round(58+y*1.5793)]
    forest_actors = [{"event_id":200001,"npc_id":100003200,"xy":forest_xy(79,283),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":forest_xy(42,320),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":forest_xy(116,320),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":forest_xy(42,247),"layer":3},
        {"event_id":200005,"npc_id":100004500,"xy":forest_xy(79,192),"layer":3,"event_fields":[80,80,23,52,58,58,186]},
        {"event_id":200006,"npc_id":100003310,"xy":forest_xy(171,320),"layer":3},
        {"event_id":200007,"npc_id":100004600,"xy":forest_xy(245,283),"layer":3},
        {"event_id":200008,"npc_id":100004700,"xy":forest_xy(189,247),"layer":3}]
    opening = r.SceneScript(cinema_continuous=True)
    opening.initialize([655,626])
    opening.music("la305_dungeon_grass1.acb")
    for ident,direction in ((200001,1),(200002,3),(200003,3),(200004,0),(200005,0),(200006,2),(200007,2),(200008,2)):
        opening.face(ident,direction)
    opening.say(0)
    opening.face(200001,3)
    opening.say(1)
    opening.say(2)
    opening.face(200001,0)
    opening.say(3)
    opening.say(4)
    opening.say(5)
    opening.face(200001,1)
    opening.say(6)
    opening.window(False,force=True,wait=True)
    opening.add(14,bytes.fromhex("010000000303"),wait=True)
    opening.add(87)
    opening.add(119,struct.pack(">4i",1,26,6,10))
    path = "data/events/art/7700608-dining-chamber-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700608-dining-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:4683-4731","generation_report":generation,
        "source_gap":"One bounded original242103room match was rejected by actual room10geometry comparison. Single Data dump check142010300found one JP1050archive, same unsupported room layout, no complete actual dining venue. Immediate one native CLI whole venue generation from source, no subsequent art searches.",
        "geometry":"Whole672x1385plate at58,58: paired reararmor alcoves, central goldenstone buttress/lantern, pale table leftofcenter with fruitbowl/two redchairs, black sidecolumns, four edge-clipped cloth/flower stands, actual lower black structuralface and diagonal darkstonefloor. Fixedcamera378,626, source registrations250/309/308/302inliers below0.03pxmotion.",
        "coverage":"Source above dialogue pane conservatively647x731native pixels, right25/lower654pixels are explicit quiet floor/edge adaptation. Actual source black structuralface is retained as recorded, no recovered original table/map claim.",
        "limits":"Generated armor is lower, sidecolumns shorter, tablelegs somewhat extended, lantern brighter and lower floor textures repeat. Exactfurniture/stone/plantdetails differ, see generationreport. Original map242103isextendedwithout changinganyexistingroom/memberbytes."}
    textures = forest_textures+[{"path":path,"name":"scene_7700608_dining.png","sha256":digest,"provenance":scenery}]
    objects = [{"name":"complete actual dining chamber venue","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":1}]}]
    turn_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7700608-mercenary-turn-ownership.json").read_text(encoding="utf8"))
    turn = turn_report["asset"]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    actors = [{"event_id":200001,"npc_id":100011600,"xy":xy(279,265),"layer":3}]
    ground = xy(130,344)
    for i,frame in enumerate(turn_report["exported_frames"]):
        actors.append({"event_id":200020+i,"event_kind":0,
            "xy":[ground[0]-turn["target_pivot"][0],ground[1]-turn["target_pivot"][1]],
            "image":{"atlas_id":30020+i,"name":f"scene_7700608_mercenary_turn_{i}.png",
                "generated_frame":{"animation":"mercenary_turn","index":i},"sha256":frame["sha256"],
                "event_fields":[*turn["frame_size"],0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,3,int(i==0),0).hex(),"page_flags_hex":"00000000"}})
    black_path = "data/events/art/7700101-recorded-black-field.png"
    black_hash = hashlib.sha256((r.ROOT/black_path).read_bytes()).hexdigest()
    for ident,y in ((200010,-67),(200011,0)):
        actors.append({"event_id":ident,"event_kind":0,"xy":[58,y],
            "image":{"atlas_id":30000+ident-200000,"name":f"scene_7700608_source_black_{ident}.png",
                "source":black_path,"sha256":black_hash,"event_fields":[640,1385,0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,7,0,0).hex(),"page_flags_hex":"00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la104_event_wrongness.acb")
    script.face(200001,0)
    script.pause(150)
    script.face(200001,3)
    script.move(200001,*xy(279,210),2,wait=False)
    script.say(7)
    script.say(8)
    script.say(9)
    script.face(200001,2)
    script.say(10)
    script.say(11)
    script.face(200001,0)
    script.move(200001,*xy(279,265),2)
    script.say(12)
    script.say(13)
    script.face(200001,2)
    script.say(14)
    script.visible(200020,False)
    script.visible(200021,True)
    script.say(15)
    script.window(False,force=True,wait=True)
    script.add(14,bytes.fromhex("010000000303"),wait=True)
    script.visible(200001,False)
    script.visible(200021,False)
    script.visible(200010,True)
    script.visible(200011,True)
    script.add(14,bytes.fromhex("000000000303"),wait=True)
    script.pause(120)
    script.add(87)
    script.pause(420)
    script.window(True)
    script.say(16)
    script.music("la104_event_wrongness.acb")
    for i in range(17,21):script.say(i)
    original = "data/client/files/common_lang/sd/map/42/Ver17_142010300.cpk"
    original_hash = hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()
    extension = {"resource_id":"242103","cpk":original,"format_version":1045,"version":17,"sha256":original_hash}
    continued = {"format_version":1033,"script_binding":["397700604","770060401",5],"map_resource_id":"242103",
        "room_id":26,"existing_map_extension":extension,"start_position":[26,6,10],"dimensions":[22,24],
        "camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(24) for x in range(22)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:4683-4764.625",
            "original_script":"Exact original397700604version5, authored770060401SPR6filename following native convention, normal completion only in this second part. First603part hands off once, actual recorder loading/menu is omitted.",
            "map":"Source required dining room is not accepted as unrelated low-inlierroom10corridor. Both original1045and one DataDump1050archive give same insufficientgeometry. One source-specific complete venue fallback, appendedasroom26 tooriginal242103CPKversion17, original roomIDs0,1,2,3,9..25andallroom/memberbytes preserved. No original map rebound, replacement or archiveIDoverwrite.",
            "cast":"Original full Madal100011600matches8.1..13.4RGBerror. Actual brown/tanarmored Mercenary body master remains unresolved. English named200107400exists but darktealsheetdoesnotmatch, alternate401isfallenonly, prior thief27..31backgroundfalsematches rejected. ExactlocalMercenaryteller and complete actual recordedfiguregraphics are used, no fabricatedNPCmaster or unrelated outfit substituted.",
            "mercenary_turn":"First source-specific native one-call completeEaststaticcutout is retained as factual earlier history. Final COMPLETE East/Southtwo-held-state turn was generated in ONE native call, then integrated with actual recordedRGBforbothcompletefiguresusingwhole2Dsilhouetteownership. All relevant head/bandanna/pauldrons/arms/boots/shadowbelongtotheirfigures, no grid/row/cell/gap slicing. Eastheldthrough14, instantaneousSouthbeforefinalHmph15, no inventedturnintermediates orwalk. Exportedactualscale/pivots/hashesin ownershipreport; sourcealpha/edge/shadowfloorcontamination remains explicit.",
            "madal_routes":"Actual nonloopingroute, no autonomouspacerinvented. Initial279,265South, quietinitialholdthenNorth55to279,210duringfirstmercenarypage7. Source4685at279,265South,4688at279,218North,4690held279,210North, RGB13.4/9.2/8.2. HoldNorth7/8/9;Westbeforeassassination10/11. South55backto279,265before12/13. Westfor14/15. Source4702/4709Westerrors11.4/11.5,4716/4719Southerrors13.1,4724/4729West11.1/11.2. No loopinggraphic or guessedpageflags.",
            "actual_black":"Aftermercenary15sourcefadesactualworldblackandholdsUIbuttonswithoutdialogueforabout9seconds, thenMadal16Finallythetimehascomeandfour???threatpages17..20onblack. Three independent4743.125/4746.25/4759world samples143500pixelseachareexactRGB0. Retainedcanonicalsourceblackfield is the actualvisualcontent, not a terrainstand-in. Whole640x1385graphicstogethercoverportraitunionY-67..1385atlayer7belowcinema40;actorshidden. Proven ordinaryfadeonlywhilepaneclosed, no guessedworld-onlyfadeoropacity.",
            "music":"Preserved104Wrongnessthroughdining4686/4705/4727scores.99030/.98764/.98470, sourcecue4664.216875occurredinrecorderloadingwhichisomitted. Nativecueatcontinuedroomstartretainscorrecttrack, exactloading-timephasecannotbeclaimed.4730/4732narrow1.5secscore.98711/.97825with65.783125/6.83075offsetsprove60.952375sloop.4734RMS.00495and4740/4742RMS.0000666/.00444provequietblackinterval. Stopviaestablishedop87afterinitialblackhold; source104newcue4744.134125matches4745/4746/4760scores.99511/.99438/.96467offsets.865875/1.865875/15.865875. RestartafterMadal16before???17.4736/4738unmatchedtransientaudiohasnoverifiedSEbindingandisnotinvented. Existingworkingbankbytesunchanged.",
            "termination":"Original compoundscriptIDs, normalnativeopcode8UIandop24/op67/op4/op92completion. No enginechange, tests, headlessbuild/install/phoneoutcome claimed."}}
    native = {"format_version":1033,"map_resource_id":"297701","room_id":14,"start_position":[14,11,10],
        "dimensions":[22,24],"camera_origin":[335,58],"camera_target":[655,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(24) for x in range(22)],
        "objects":forest_objects,"actors":forest_actors,"commands":opening.commands,"label_command_indices":[],
        "handoff_command_index":len(opening.commands)-1,"additional_event_parts":[continued],"provenance":{
            "source":"DcyVjCbLOeQ:4627-4651",
            "forest":"Complete accepted7700607panorama/foregrountreesandallworldpositionsreused. Camera87nativeWest,target655,626, heldthrough7pages. Actualsource4613.8->4627/4634.5/4644.125/4649has784/762/752/784inliers,55.17sourcepixelsEastimageoffsetandbelow.02pxY. No in-scene camera pan or actortranslation.",
            "cast_and_faces":"Eightoriginalsheets, mounted4500verified80framesremainingcollision/display186/timingunchanged. NewlocalviewShera134,284/Ozetta97,320/Riley97,247/Fohlen134,191/Ilias300,283/Camille244,247/Amelia171,320/Emilia226,320allreusepriorworldpositions. SheraEast0,North1/2,South3/4/5,East6;OzettaNorth,AmeliaNorth,RileySouth,FohlenSouth,EmiliaWest,IliasWest,CamilleWesthold. Fourcomplete8-actorframesfit13..20error, no newposeorgestureinvented.",
            "dialogue":"All7forestrequestpages, includingliteralareyou...areyouandunfinishedTheplanshallbe..., followedby9actualdiningpagesand5actualblackpages. Actualnarration???labelsremainunknown, not renamedasMadal. No extraaidanswerornewplotline.",
            "music":"305Grass1source4628/4645scores.98366/.97832offsets12.755875/29.755875, continuousphasefromprior305cue4482.2345through66.504875sloops. Nativefirstpartselectspreservedcorrectbank; recorderstage/menuelapsedphaseisnotfabricated. Actualswitchto104beforenextdiningvenue, no bankwrites.",
            "handoff":"Original397700603version10authored770060301hands offonceviaop119progress1,room26,x6,y10tooriginal397700604version5in original242103extension. Recorderloading/menuoverlayisomitted, not authoredasgamecontent."}}
    cast = [_original_actor(name,npc) for name,npc in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Original full mountedsheet, collision/display186/timing unchanged."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"animation_assets":{"mercenary_turn":turn},
        "native":native,"backdrop":{"texture_name":forest_textures[0]["name"],"bounds_native":[0,58,1114,1443],"provenance":forest_textures[0]["provenance"]},
        "status":"Individually authored21-page two-original-script forest/dining/black-threat scene, exact eight-person state, Madal native route, whole recorded MercenaryEast/Southturn and source-backedBGMquiet/restart. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"All21completeactualEnglishpagesandunknownclosinglabels.","background":"Acceptedforestartreused;onecompleteactualdiningvenuefallbackappendedtointactoriginal242103;actualretainedRGB0blackcontent.",
            "poses":"EightoriginalforestNPCsandoriginalMadal, completeactualrecordedMercenarytwo-stateactionwithunknownmasterbindingexplicit.",
            "runtime":"Compoundnativecontentreadyforrootserializedcompile/stage. Completed-setheadlessandphoneoutcomespending; unmatchedblacktransientaudiolimitretained."}}
    projection = {"primary_canvas_cells":[22,24],"continued_canvas_cells":[22,24],"native_grid":[[1.5772,0,0],[1.5793,0,0]],
        "source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"primary_camera_origin":[335,58],
        "primary_camera_target":[655,626],"continued_camera_origin":[58,58],"continued_camera_target":[378,626],
        "measured_source_native_viewport_height":1137.096,"reference_seconds":[4627.5,4692.875]}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"projection":projection,
        "generation_report":generation,"forest_reuse":"7700607","existing_map_extension":extension},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=forest_objects),
        "map_evidence":"build/release/beta/r55/scene-7700608-map-source.json","map_rejection":"Temporary/story-scene-planning/7700608-original-dining-comparison.jpg",
        "data_dump_evidence":"build/release/beta/r55/scene-7700608-dining-art-search.json",
        "camera_evidence":"build/release/beta/r55/scene-7700608-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700608-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700608-movement-contact.jpg",
        "poses_evidence":"Temporary/story-scene-planning/7700608-poses-contact.jpg",
        "mercenary_evidence":"build/release/beta/r55/scene-7700608-mercenary-turn-ownership.json",
        "actual_black":"build/release/beta/r55/scene-7700608-source-black.json",
        "music_evidence":"build/release/beta/r55/scene-7700608-music-source.json",
        "known_limitations":["OriginalMercenarybodymasterunresolved;actualsourceRGBwithestimatedalpha/edge/shadowownershipused.",
            "Dininggenerationfurniture/stone/lightingdetailsdiffer;lowercoverageadapted.","Unmatchedtransientaudiounderblack4736/4738hasnoverifiedSEbindingandisunreplicated.",
            "Recorderloading/stagemenuelapsedmusicphaseisnotfabricatedbynativeseek."],
        "event_parts":[{"script":"397700603","map":"297701","room":14},{"script":"397700604","version":5,"map":"242103","room":26}],
        "dialogue_pages":21,"native_commands":[len(opening.commands),len(script.commands)]},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(x for x in current["scenes"] if x["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_meetup(value):
    """The eight-person crossroads reunion, disguise reveal and actual gestures."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700607"
    lines = [
        (4493.25,"Fohlen","I don't believe my eyes... What's the meaning of this!?"),
        (4495.375,"Ozetta","Not one, but two Lady Amelias stand before us!"),
        (4504.125,"???","Hello there, or should I say...how fare you today? In any case, it looks like everything went swimmingly well, right Amelia?"),
        (4509.375,"Amelia","Your imitation of me is as poor as ever, Emilia."),
        (4515.375,"Emilia","So, I've failed as a spy?But you still made it out of the cavern, which means my information was right."),
        (4517.625,"Amelia","Yes, I'll give you that."),
        (4522.5,"Ilias","So, we have Lady Amelia and...Miss...Emilia?"),
        (4533.25,"Emilia","Yes, I'm Emilia. Also known as Shine. Glad to meet all of you."),
        (4541.75,"Riley","So, you're the one those guys were talking about!"),
        (4548.0,"Emilia","I have no idea what \"guys\" you're talking about, but I'm the only Shine there is."),
        (4552.5,"Ilias","You used to work for Emperor Sozhe as a maid, didn't you?"),
        (4560.625,"Emilia","Yep. I served as the emperor's spy, but after Lazarov did the old man in, my life was in real danger."),
        (4565.25,"Emilia","That's why I left Zoldaad for a while. Having to speak like Shine all the time was really exhausting."),
        (4571.875,"Emilia","But then one day, my dear sister Amelia came looking for me."),
        (4575.125,"Amelia","You're lying straight through your teeth, Emilia."),
        (4578.625,"Amelia","You were originally approached by the prime minister and only joined me because I offered double what he did."),
        (4583.75,"Emilia","You bet I did. And that's why I really, really, really love you, Sis!"),
        (4588.875,"Amelia","Good grief... You would be much more difficult to deal with if you weren't my sister."),
        (4594.875,"Riley","Now wait just one minute. I'm not following at all... Someone explain things to the new guy here."),
        (4601.5,"Camille","Emilia is Amelia's twin sister. They're both Shine, and..."),
        (4609.375,"Fohlen","So, I was right in feeling something was off with Amelia... It's because we were actually with Emilia the whole time."),
        (4610.875,"Emilia","Yep!"),
        (4613.25,"Ozetta","But, to what end would you go through all this deception for?")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400,
        "Fohlen":100004500,"Ilias":100004600,"Camille":100004700,"Emilia":100003310}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids.get(name,100003310)),
        "native_teller":name=="???","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(422+x*1.5772),round(58+y*1.5793)]
    def opening_xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700607-forest-crossroads-panorama.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700607-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    foreground_path = "data/events/art/7700607-crossroads-trees-foreground.png"
    foreground_hash = hashlib.sha256((r.ROOT/foreground_path).read_bytes()).hexdigest()
    foreground_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7700607-tree-ownership.json").read_text(encoding="utf8"))
    greeting_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7700607-original-greeting-source.json").read_text(encoding="utf8"))
    greeting_path = greeting_report["canonical"]
    greeting_hash = greeting_report["sha256"]
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:4482.125-4614.0","generation_report":generation,
        "source_gap":"Prior single negative Data dump finding for missing297701 map family reused, no repeated variants. One deliberate whole continuous crossroads generation, one narrow58px left coverage edit preserving every accepted interior RGBA pixel, one complete foreground tree ownership edit.",
        "geometry":"One1114x1385 panorama at0,58. Accepted1056x1385 interior remains exact at58,0 within new image. Original4483 camera maps to378,626, settled original camera to742,626 after230.4source/363.4native East shift. Actual broad dirt meeting area, northeast road around upper tree, lower wooded terrain, gray rocks, flowers and near trees retained.",
        "coverage":"Actual initial full-height camera pan precedes blue pane and supplies source terrain down to720px, approximately1137native high. Only lowest248native pixels and narrow right46/left58 fringes are adapted continuation. Source4482.125 is black;4482.25 has only5 low-confidence fade inliers and is not reliable geometry. First robust4482.375 registration47inliers places original4483 view54native pixels to its East, within the58px left margin. Source-native view1137.096high is separate from native640x1385 portrait canvas.",
        "limits":"Generated foliage, cliff, roots, dirt contours and boulder details differ. The southwest dirt route is less continuous than the recorded source. New left fringe may repeat small texture. No recovered-original claim, route story action or new landmark."}
    textures = [{"path":path,"name":"scene_7700607_crossroads.png","sha256":digest,"provenance":scenery},
        {"path":foreground_path,"name":"scene_7700607_foreground_trees.png","sha256":foreground_hash,"provenance":foreground_report}]
    objects = [{"name":"complete continuous eight-person forest crossroads","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,1114,1385],"translation":[0,58],"scale_percent":100,"layer":1}]},
        {"name":"complete owned foreground trees over the opening party","texture":foreground_hash,"provenance":foreground_report,
        "parts":[{"rectangle":[0,0,1114,1385],"translation":[0,58],"scale_percent":100,"layer":4}]}]
    actors = [{"event_id":200001,"npc_id":100003200,"xy":opening_xy(29.5,283),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":opening_xy(-44.5,320),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":opening_xy(66.5,320),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":opening_xy(-44.5,247),"layer":3},
        {"event_id":200005,"npc_id":100004500,"xy":opening_xy(29.5,192),"layer":3,
            "event_fields":[80,80,23,52,58,58,186]},
        {"event_id":200006,"npc_id":100003300,"xy":opening_xy(970.7,283),"layer":3,
            "provenance":"Original Amelia300 sheet is Emilia's actual recorded initial red-ribbon disguise, not a new NPC master. Separate original Emilia310 actor remains hidden until the source appearance changes after page7."},
        {"event_id":200007,"npc_id":100004600,"xy":opening_xy(1007.7,320),"layer":3},
        {"event_id":200008,"npc_id":100004700,"xy":opening_xy(1007.7,246),"layer":3},
        {"event_id":200009,"npc_id":100003310,"xy":xy(189,210),"layer":3,"initial_visible":False}]
    greeting_poses = [7,5,8,9,10,11,4]
    for i,pose in enumerate(greeting_poses):
        actors.append({"event_id":200020+i,"event_kind":0,"xy":xy(189,210),
            "image":{"atlas_id":30020+i,"name":f"scene_7700607_original_emilia_pose_{pose}.png",
                "source":greeting_path,"sha256":greeting_hash,"event_fields":[58,58,0,0,0,0,186],
                "page_image_hex":struct.pack(">hh7B",pose%4*58,pose//4*58,0,1,0,0,3,0,0).hex(),
                "page_flags_hex":"00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([320,626])
    script.window(False,force=True)
    script.music("la305_dungeon_grass1.acb")
    for ident in range(200001,200006):script.face(ident,1)
    for ident in (200006,200007,200008):script.face(ident,2)
    for ident,position in ((200001,(79,283)),(200002,(42,320)),(200003,(116,320)),(200004,(42,247)),
                           (200005,(79,192)),(200006,(263,283)),(200007,(300,320)),(200008,(300,246))):
        script.move(ident,*xy(*position),2,wait=False)
    camera_knots = [(0,320),(15,324),(23,333),(38,355),(53,378),(68,399),
        (173,555),(188,576),(233,640),(293,729),(308,742)]
    for (t0,x0),(t1,x1) in zip(camera_knots,camera_knots[1:]):
        for tick in range(t0+1,t1+1):
            x = round(x0+(x1-x0)*(tick-t0)/(t1-t0))
            script.camera(x,626,0,wait=False)
            script.pause(1)
    script.pause(70)
    script.add(1)
    script.window(True)
    script.say(0)
    script.say(1)
    script.move(200006,*xy(226,283),2)
    for i in range(2,6):script.say(i)
    script.move(200007,*xy(244,320),2)
    script.face(200007,3)
    script.say(6)
    script.face(200006,0)
    script.pause(30)
    script.face(200006,2)
    script.move(200006,*xy(189,283),2)
    script.face(200006,3)
    script.move(200006,*xy(189,210),2,wait=False)
    for ident in (200001,200002,200003):script.face(ident,3,wait=False)
    script.add(1)
    script.say(7)
    script.visible(200006,False)
    for i in (0,1,0,2,3,4):
        script.visible(200020+i,True)
        script.pause(8)
        script.visible(200020+i,False)
    script.visible(200025,True)
    script.say(8)
    script.visible(200025,False)
    script.visible(200026,True)
    script.pause(6)
    script.visible(200026,False)
    script.visible(200009,True)
    script.face(200009,2)
    script.say(9)
    script.face(200009,0)
    script.move(200007,*xy(244,283),2)
    script.face(200007,3)
    script.say(10)
    script.move(200009,*xy(189,283),2)
    script.pause(30)
    script.face(200009,1)
    for ident in (200001,200002,200003):script.face(ident,1)
    script.face(200007,2)
    script.say(11)
    script.face(200009,0)
    script.say(12)
    script.move(200009,*xy(189,320),2)
    script.face(200009,2)
    script.move(200009,*xy(171,320),2)
    script.face(200005,0)
    for i in range(13,19):script.say(i)
    script.face(200008,2)
    script.move(200008,*xy(189,247),2,wait=False)
    for ident in (200003,200009):script.face(ident,3,wait=False)
    script.add(1)
    script.face(200008,0)
    script.say(19)
    script.say(20)
    script.say(21)
    script.face(200009,2)
    script.say(22)
    width,height = 22,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":13,"start_position":[13,6,14],
        "dimensions":[width,height],"camera_origin":[0,58],"camera_target":[320,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:4482.125-4614.0",
            "dialogue":"All23complete source English pages, including initial??? label, Emilia's actual name reveal, source spy?But spacing, exact sister/double-payment replies and final Ozetta question. Source ends here; Shera aid request from broad storyboard is not in this interval and is not invented. Emilia's actual blue-ribbon appearance follows her introduction page7, not an early reveal.",
            "camera_trajectory":"Proven1033 op6 absolute speed0 targets with pause1, same batch as eight opening moves. Measured source knots relative4482.125:0->320;0.25->324;0.375->333;0.625->355;0.875->378;1.125->399;2.875->555;3.125->576;3.875->640;4.875->729;5.125->742, Y626fixed. Integer1/2px interpolation reproduces the source approximately1.5native/tick East pan without guessed fractional operands or format changes.4483->4485 source112.279px,4485->4485.25 source13.349px, total230.4source/363.4native to settled view. Last view stays fixed through4613.8. Source early fade4482.25 has only5inliers, first robust4482.375 has47; the first camera knot within fade is conservative interpolation. Original source-native viewport1137.096high retained separately from1385native canvas.",
            "opening_party":"All five enterEast at native2 while camera follows. At4483 mounted96,191/Riley22,247/Ozetta23,320; fade and tree raiseerrors31.9..34.9, Shera/Amy are genuinely occluded and their falsematches rejected. At4485 Amy170,320 pluscamera112.279 givesworld282.279; mounted134,192+112.279 gives246.279, matching native2 motion from4483. At4487 partyheldexceptcamera: mount87,192/Shera86,283/Riley50,247/Ozetta50,320/Amy123,320 witherrors16.8..20.4;final4493formation79,192/79,283/42,247/42,320/116,320. Initial sourceworld positions back-project only the recorded East entry. Complete near tree layer4 supplies actual partial occlusion, not clipped actor pieces.",
            "opposing_unit":"Original red-ribbon disguised woman approachesWest first, source4487 only her partial sprite at approximately377,283 while Camille/Ilias remain beyond rightedge. Three actual West2 paths share477.3sourcepixels of back-projected unseen approach, with disguise37sourcepixels ahead, matching final263,283 versusCamille300,246/Ilias300,320. Current room may hold starting actor coordinates outside visible bounds; no extra visible actor or invented route is added. Allheld by4489 before the first dialogue.",
            "twin_movement":"Disguise stepsWest37to226,283 before???2, holds through5. IliasWest56to244,320 andNorth before6. Disguise turnsSouthbriefly thenWest37,North73to189,210 before7;source4525 still226,283South,4528 at189,228North,4530held189,210North. Shera/Ozetta/Amelia turnNorth towatch. Full original300sheet provides the recorded initial red-ribbon disguise while original310remains hidden, distinct eight person roles and ExviusmasterIDs preserved.",
            "greeting":"Original complete npc100003311sheet recovered from Data dump555070501.cpk, copied byte-for-byte to canonicalart, no cuts. Earlier ignored-file negative is INVALID and its generatedattempt remains retainedhistoryonly. Proven nativepixelUV selecting complete58x58poses at original186scale:4533.25redNorthpose2,4535.5blueEast7,4535.625blueWest5,4535.75blueEast7,4535.875gesture8,4536star9,4536.125gesture10,4536.25heldwink11. Native sequenceE7/W5/E7/8/9/10each8ticks then11heldduringRiley8, normalblueSouth4beforeoriginal310West9. Allobservedpositions189,210, sourceRGBerrors14.5..19.2. Originalbody/ribbon/star/handproportionsandalpha retained, no newlygeneratedidentity or unrecordedmotion. ExactpixelUV/reader/sourceevidence in scene-7700607-original-greeting-source.json.",
            "later_paths":"Before10 IliasNorth37to244,283, EmiliaSouthface. Before11 EmiliaSouth73to189,283 thenEasttowardIliasWest; Shera/Ozetta/AmyEast. Before12 EmiliaSouth. Before13 EmiliaSouth37thenWest18to171,320West, FohlenSouthwatching. Sources4550,4555,4558,4563,4567,4570 and completepageframes record these positions/faces. Before19 CamilleWest111to189,247 thenSouth; Amelia andEmiliaNorthwatch. Source4596Camille297,247West,4599held189,247South,4601.5..4613.25allheld. AfterYep21 EmiliaWestforOzetta22. No actor departs, no finale aid request or additional identity invented.",
            "parallel_waits":"Opcode1is whole-current-batch fence; all per-tick camera moves and actor approach moves remain in one batch until378ticks. Parallel North turn watching and lateCamille approach useface(wait=False) until intended barrier. Pinned evidence build/release/beta/r55/story-native-opcode1-wait-source.json. Original event header remains1033 independently of original map format.",
            "music":"Preserved305Grass1silently matched4485/4510/4545/4580/4607 at0.96514/0.98794/0.99307/0.96504/0.97541, offsets2.7655/27.7655/62.7655/31.260625/58.260625. Cue4482.2345with66.504875second loopwrap. No playback or workingbank replacement.",
            "termination":"Normal native opcode8dialogue and op24/op67/op4/op92completion. Allauthoredartandposition limits remain explicit, completed-set runtime/phone outcomes pending. No engine/test edits."}}
    cast = [_original_actor(name,npc) for name,npc in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Complete mounted original, native collision fields/display186/timing unchanged."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"animation_assets":{},"native":native,
        "backdrop":{"texture_name":"scene_7700607_crossroads.png","bounds_native":[0,58,1114,1443],"provenance":scenery},
        "status":"Individually authored23-page eight-person reunion, continuous measured camera pan, full original twin disguise/identity sheets, complete original special-sheet greeting, actual assembly paths and late Camille approach. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"All23complete source pages, initial???and original names, literal reveal timing and finalquestion.",
            "background":"One continuous crossroads with narrow byte-preserving coverage extension and complete foreground tree ownership.",
            "poses":"Eight real source roles, original full normal sheets, complete original311greetingposes, measured directions and native XYpaths. Unseen approach prefix explicitly back-projected.",
            "runtime":"Native source ready for root serialized compilation/staging; completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[0,58],"camera_origin_native":[0,58],"camera_target":[320,626],
        "camera_targets":[[320,626],[378,626],[742,626]],"absolute_camera_knots_ticks":camera_knots,
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":4483,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[0,58,1114,1443],
        "projection":projection,"generation_report":generation},"geometry":dict(projection,observed_cells=native["terrain"],
        objects=objects,recorded_background_texture=digest),"camera_evidence":"build/release/beta/r55/scene-7700607-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700607-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700607-movement-contact.jpg",
        "pose_evidence":"Temporary/story-scene-planning/7700607-poses-contact.jpg",
        "disguise_evidence":"Temporary/story-scene-planning/7700607-disguise-contact.jpg",
        "foreground_evidence":"build/release/beta/r55/scene-7700607-tree-ownership.json",
        "greeting_evidence":"build/release/beta/r55/scene-7700607-original-greeting-source.json",
        "music_evidence":"build/release/beta/r55/scene-7700607-music-source.json",
        "known_limitations":["Generated environment differs in foliage/rock details and southwest path continuity.",
"Invisible approach prefixes are explicit motion back-projections; earliest dark fade camera lacks robust geometry."],
        "dialogue_pages":23,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_soaked_in_doubt(value):
    """Northbound arrival, the recorded accusation and staggered East exits."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700601"
    lines = [
        (3981.875,"Fohlen","...It's been weighing on my mind for some time now."),
        (3986.5,"Fohlen","The raid unit was dispatched to a certain village to fend off bandits."),
        (3989.875,"Fohlen","The unit consisted of Ilias, Camille, myself...and Lady Amelia."),
        (3992.625,"Fohlen","In which case, who might this lady be?"),
        (3996.0,"Riley","She's probably that Shine person, right?"),
        (3997.5,"Ozetta","Just who is Shine?"),
        (4002.0,"Fohlen","I've heard that name before. She was a master spy who worked under Emperor Sozhe."),
        (4007.125,"Fohlen","Answer me this, Lady Amelia. Are you the one they call Shine?"),
        (4013.125,"Amelia","When we meet up with the raid unit, I will explain everything."),
        (4017.25,"Shera","I understand your suspicions, but she is not the enemy."),
        (4020.5,"Shera","Please, trust in me and follow my lead for now.")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400,"Fohlen":100004500}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name=="Shera","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700601-forest-clearing-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700601-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:3977.625-4027.75","generation_report":generation,
        "source_gap":"Prior single negative Data dump evidence for missing map family297701 reused. One deliberate native Codex CLI image generation of this distinct clearing, no repeated filename variants.",
        "geometry":"Fixed source camera. Whole672x1385opaque meadow and fork plate at58,58. Upper-left cropped teal crown, forked trunk/roots and gray stones, open green center, actual lower tan fork and gray outcrop/right tree retained. All actors, shadows and blue dialogue UI removed from the environment.",
        "coverage":"Recorded410x463world area covers about647x731native pixels. Right25and lower654native pixels are conservative adapted meadow/path continuation beyond the recorded dialogue pane, not recovered original terrain. Native22x24blank room covers actual640x1385portrait viewport without stretching actors or source coordinates.",
        "limits":"Generated foliage, roots, grass texture, rock and path contours differ. Right tree is approximately17source pixels lower and rock slightly right/lower than source; factual generation report retains limits. No new event or narrative landmark added."}
    textures = [{"path":path,"name":"scene_7700601_forest_clearing.png","sha256":digest,"provenance":scenery}]
    objects = [{"name":"complete fixed forest clearing and fork","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":1}]}]
    actors = [{"event_id":200001,"npc_id":100003200,"xy":xy(150,340),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(113,457),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(150,265),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":xy(76,430),"layer":3},
        {"event_id":200005,"npc_id":100004500,"xy":xy(76,228),"layer":3,
            "event_fields":[80,80,23,52,58,58,186]}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la206_town_bord1.acb")
    for ident in range(200001,200006):script.face(ident,3)
    for ident,position in ((200001,(150,237)),(200002,(113,309)),(200003,(150,199)),
                           (200004,(76,254)),(200005,(76,162))):
        script.move(ident,*xy(*position),2,wait=False)
    script.pause(53)
    script.face(200005,1,wait=False)
    script.face(200003,1,wait=False)
    script.move(200005,*xy(113,162),2,wait=False)
    script.move(200003,*xy(260,199),2,wait=False)
    script.pause(29)
    script.face(200001,1,wait=False)
    script.move(200001,*xy(223,237),2,wait=False)
    script.pause(58)
    script.face(200001,2,wait=False)
    script.face(200003,2,wait=False)
    script.add(1)
    for i in range(3):script.say(i)
    script.face(200005,0)
    script.say(3)
    script.face(200004,1)
    script.say(4)
    script.face(200004,0)
    script.say(5)
    script.say(6)
    for ident in (200005,200004,200002):script.face(ident,1)
    script.face(200001,3)
    script.say(7)
    script.face(200003,1)
    script.face(200001,1)
    script.move(200003,*xy(297,199),2)
    script.say(8)
    script.move(200003,*xy(430,199),2,wait=False)
    script.face(200001,2,wait=False)
    script.say(9,wait=False)
    script.say(10)
    script.face(200001,1)
    script.move(200001,*xy(470,237),2,wait=False)
    script.pause(240)
    for ident in (200005,200004,200002):script.face(ident,1,wait=False)
    for ident,position in ((200005,(470,162)),(200004,(470,254)),(200002,(470,309))):
        script.move(ident,*xy(*position),2,wait=False)
    script.pause(45)
    width,height = 22,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":12,"start_position":[12,6,14],
        "dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:3977.625-4027.75",
            "dialogue":"All11complete English source pages, including opening literal ellipsis, question about the lady, Shine spy history, actual Amelia promise and Shera request. Original English labels and Exvius NPC masters preserved; no invented answer or premature identity reveal.",
            "camera":"Actual camera stays fixed across3979,3982,4008,4022,4025 source frames, registrations1232/1547/2081/2257/920inliers with less than0.05px shift. Native source-scale coordinates1.5772X1.5793Y and1137.096high source viewport retained separately from actual portrait640x1385canvas.",
            "arrival":"Actual opening is a North march, not assumed East entry. Source3979mount76,190/Amy150,227/Shera150,302/Riley76,392 fits15.50/13.32/23.27/15.01. Ozetta is partly under bluepane at3979 and its false44error match rejected. Native2North starts interpolate that short observed prefix. Mount and Amy turnEast after53ticks, Shera after82; all reach measured3982formation by140ticks. Fohlen113,162East, Amy260,199West, Shera223,237West, Riley76,254North, Ozetta113,309North. Invisible Ozetta prefix is a back-projection to its first measured held position, not recovered original command data.",
            "parallel_waits":"Pinned MapEventData::doScript opcode1 waits every unfinished command of the current batch. Opening staggered turns retain wait=False while the other North and East legs continue; initial batch closes only after140ticks and final facing. Source evidence build/release/beta/r55/story-native-opcode1-wait-source.json. Multiple normal opcode8 pages serialize natively in one batch, allowing actual Amy exit beneath Shera's following two pages.",
            "discussion_faces":"Fohlen turnsSouth for who-might-lady3 and holds through spy6. RileyEast for Shine4 thenSouth for Ozetta5. Before direct accusation7, Fohlen/Riley/OzettaEast and SheraNorth toward AmyWest. Measured4008formation preserves all positions. Before8AmyEast steps37sourcepixels to297,199 at native2, SheraEast watches;4008/4012 source sampling proves both faces and Amy step.",
            "departures":"After8AmycontinuesEast alone, exits before9; source4018 Amy46error false match rejected, all others held. SheraWest answers9/10, thenEast alone after10. Source4022Shera232,237alreadyEast,4025gone while all three followers still113,162/76,254/113,309. Native240tick hold then mounted Fohlen, Riley and Ozetta allEast2 together. Source4027fade-normalized fits16.46/14.37/19.07 at188,162/151,254/188,309, each exactly75sourcepixelsEast. All three continue under fade, no invented individual stagger or visible stop.",
            "cast":"Five complete original sheets, four58pxpeople and original mounted Fohlen4500whole400x320 with verified80x80frames. Remaining collision fields, display186 and animation timing defaults unchanged. No foot Fohlen substitute, altered mount or newly generated identity.",
            "music":"Unmodified206TownBorder1 matched silently at3980/3995/4010/4022scores0.98058/0.98774/0.98407/0.97810, offsets2.300875/17.300875/32.300875/44.300875, cue3977.699125. Existing working bank bytes preserved, no playback or bank replacement.",
            "termination":"Normal native opcode8 dialogue and op24/op67/op4/op92 completion; no engine change, headless test or installed-phone result claimed."}}
    cast = [_original_actor(name,npc) for name,npc in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Complete original mounted sheet, native collision/display186and default timing."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"native":native,
        "backdrop":{"texture_name":"scene_7700601_forest_clearing.png","bounds_native":[58,58,730,1443],"provenance":scenery},
        "status":"Individually authored11-page fixed forest clearing, measured North arrival, actual accusation faces and staggered Amy/Shera/followers East departures. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"All11complete original English pages.","background":"One deliberate whole generated forest clearing with explicit source and portrait-margin adaptation limits.",
            "poses":"Five complete original sheets, measured North and East legs, mounted80frames, fixed camera and actual three-stage departure.",
            "runtime":"Native source ready for root compilation and staging; completed-set headless and phone outcome pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],"camera_target":[378,626],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":3982,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,730,1443],
        "projection":projection,"generation_report":generation},"geometry":dict(projection,observed_cells=native["terrain"],
        objects=objects,recorded_background_texture=digest),"camera_evidence":"build/release/beta/r55/scene-7700601-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700601-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700601-movement-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700601-music-source.json",
        "wait_reader":"build/release/beta/r55/story-native-opcode1-wait-source.json",
        "dialogue_pages":11,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_escape(value):
    """Continuous cliff road, mounted reunion and actual trailing Amelia."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700508"
    lines = [
        (3816.875,"Riley","Phew! We made it out of there!"),
        (3819.375,"Shera","That's because everyone did their part. Thank you, all of you."),
        (3823.125,"Riley","Come now, don't be so modest. If not for you, we'd all be monster food by now."),
        (3824.625,"Fohlen","Prince Shera!"),
        (3828.0,"Shera","That voice... Fohlen!"),
        (3830.0,"Ozetta","He's from the elite raid unit!"),
        (3834.5,"Fohlen","Prince Shera, you're all right! After I found the entrance caved in, I've been searching the area around for you."),
        (3837.125,"Amelia","There's nothing to worry about. Prince Shera is unharmed."),
        (3839.75,"Shera","And, we even managed to get the gem."),
        (3841.75,"Fohlen","Is that so? That's a relief."),
        (3849.125,"Fohlen","(What is Lady Amelia doing here with Prince Shera?)"),
        (3851.625,"Fohlen","(Even though I rushed here on chocobo, she somehow arrived here first and led the prince to safety?)"),
        (3854.5,"Fohlen","(Don't be ridiculous, Fohlen. That's impossible...)"),
        (3856.375,"Ozetta","Sir Fohlen? Is something amiss?"),
        (3859.125,"Fohlen","It's nothing. Let us quit this place!")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400,"Fohlen":100004500}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name=="Shera","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700508-cliff-road-panorama.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700508-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    foreground_path = "data/events/art/7700508-road-trees-foreground.png"
    foreground_hash = hashlib.sha256((r.ROOT/foreground_path).read_bytes()).hexdigest()
    foreground_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7700508-tree-ownership.json").read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:3812.5-3864.125","generation_report":generation,
        "source_gap":"Confirmed missing297701map family, prior single negative Data dump evidence reused. One deliberate whole continuous panorama generation, one narrow geometry edit and one complete foreground scenery ownership edit. No repeated search or per-camera picture replacement.",
        "geometry":"One2112x1385continuousplate at58,58. Source first camera0, second147.17source/native232, third220.78source/native348, final883.03source/native1393. Actual connected cliff road, central junction and farther road bend retained through all source overlaps. First large tree moved exactly45Right5Down to actual foot1135,645; invented thin dirt connector removed, both actual road arms retained. Every pixel outside the two precise repair areas remains exact accepted RGBA.",
        "coverage":"Actual five overlapping reference views cover sourceworldX0..1293.03, about2040nativepixelswide and731nativepixelshigh above persistent bluepane. Right72andlower654nativepixels are conservative adapted terrain/roots/grass/forest continuation, never claimed recovered original map.38x24blanknativecells cover all horizontal camera targets and portraitheight.",
        "limits":"Generated cliff/ivy/log/boulder/tree/floor details, some road widths/grass/verge contours, roots and lower continuation differ as factual report records. Matched source actor positions and display scales are retained, no NPC stretch or collage to hide geometry errors. No round cave doorway, new route, monster or effect is inserted."}
    textures = [{"path":path,"name":"scene_7700508_cliff_road.png","sha256":digest,"provenance":scenery},
        {"path":foreground_path,"name":"scene_7700508_foreground_trees.png","sha256":foreground_hash,"provenance":foreground_report}]
    objects = [{"name":"complete continuous cliff road and forest panorama","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,2112,1385],"translation":[58,58],"scale_percent":100,"layer":1}]},
        {"name":"complete owned near-road trees above passing party","texture":foreground_hash,"provenance":foreground_report,
        "parts":[{"rectangle":[0,0,2112,1385],"translation":[58,58],"scale_percent":100,"layer":4}]}]
    actors = [{"event_id":200001,"npc_id":100003200,"xy":xy(-34,241),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(-72,276),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(39,246),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":xy(131,276),"layer":3},
        {"event_id":200005,"npc_id":100004500,"xy":xy(636,199),"event_fields":[80,80,23,52,58,58,186],
            "layer":3,"initial_visible":False}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la308_dungeon_way1.acb")
    for ident in range(200001,200005):script.face(ident,1)
    script.face(200005,2)
    for ident,position in ((200001,(173,241)),(200002,(135,276)),(200003,(246,246)),(200004,(283,276))):
        script.move(ident,*xy(*position),2,wait=False)
    script.pause(164)
    script.say(0)
    script.say(1)
    script.say(2)
    script.say(3)
    script.face(200003,2)
    script.face(200004,2)
    for ident in (200001,200002,200004):
        script.add(70,script.actor(ident)+struct.pack(">4i",1,80,0,0),wait=False)
    script.pause(80)
    script.say(4)
    script.face(200003,1)
    script.face(200004,1)
    script.move(200001,*xy(192,241),2,wait=False)
    script.move(200002,*xy(154,276),2)
    script.say(5)
    script.camera(610,626,4,wait=False)
    script.visible(200005,True)
    script.move(200005,*xy(370,199),4)
    for i in range(6,10):script.say(i)
    script.face(200005,0)
    script.move(200004,*xy(957,199),2,wait=False)
    script.pause(30)
    script.move(200001,*xy(925,241),2,wait=False)
    script.move(200003,*xy(850,240),2,wait=False)
    script.move(200002,*xy(522,276),2,wait=False)
    script.pause(144)
    script.camera(726,626,2,wait=False)
    script.pause(58)
    script.pause(90)
    script.face(200002,2,wait=False)
    script.face(200005,1,wait=False)
    script.say(10,wait=False)
    script.say(11,wait=False)
    script.say(12,wait=False)
    script.say(13)
    script.add(1)
    script.say(14)
    script.move(200001,*xy(1350,241),2,wait=False)
    script.move(200003,*xy(1350,240),2,wait=False)
    script.move(200004,*xy(1350,199),2,wait=False)
    script.camera(1771,626,8,wait=False)
    script.move(200005,*xy(1350,199),3,wait=False)
    script.pause(20)
    script.face(200002,1,wait=False)
    script.move(200002,*xy(1350,276),2,wait=False)
    script.pause(111)
    script.pause(90)
    width,height = 38,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":11,"start_position":[11,6,14],
        "dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:3812.5-3864.125",
            "dialogue":"All15complete original English pages, including Fohlen'sthree literal parenthesizedthoughts and exact Don'tberidiculous wording. Original English Riley,Ozetta,Amelia,Fohlen labels and source-local Shera. No premature Amelia/Emilia reveal, invented new reply or extra exit text.",
            "cast_and_opening":"Four original full58pxsheets emergeEastfromtheactualshadedclifffoot at native2, no invented round cave portal. Riley first stops283,276, thenShera173,241,Ozetta135,276,Amelia246,246. Source3815walkingShera124,241/guard86,276/Amelia196,246andheldRiley283,276fits22.47/18.02/15.77/19.89. Source3818held173,241/135,276/246,246/283,276fits25.88/18.86/19.68/19.77. Initial off-left start coordinates interpolate only the recorded entry prefix, not an unseen new route.",
            "call_and_arrival":"After original mountedFohlen4500callsPrinceShera3fromoffscreen, actual3exclamationbubbles occur overShera,Ozetta,Riley, NOTAmelia. Proven nativeop70icon1duration80offset0for all3;Amelia andRileyturnWesttowardtheprince. Shera andOzetta advanceEast19to192,241and154,276beforeelite-unit5. First camera target610,626movesEast232nativeatspeed4:source3830.5/3830.75terrainX-35.518/-73.590proves38.072sourcepixels/quartersec. MountedFohlen entersWestatnative4fromoffscreenworld636,199to370,199;actual3831.5/3831.75local301/260pluscamera147givesworld448/407, then3832local223givesworld370. Whole original400x320sheet, proven80x80fields, remaining collision/display186/timing defaults preserved.",
            "continuous_cameras":"One continuous map, no new venue/collage. First232nativeEastpan4; second116Eastpan2,target726,626, actual3846.5/3846.75terrainX-168.716/-187.808delta19.092source/quartersec. Final1045Eastpan8,target1771,626; overlaps through3860/60.5/61/61.5/62have1135/1139/1285/790/870inliers andtotal883.032sourceEast. Final3862->3863.5cameraheld1950/1311/727inliers. Originalsource geometry/source-nativeview1137.096high retained separately from native640x1385portraitwindow.",
            "early_departure":"Actual scene differs from storyboard. AfterFohlen'srelief9, Riley leadsEast first; after30ticksShera,AmeliaandOzettawalkEastatnative2whilemountedFohlenstaysworld370,199andturnsSouthtowatch. Source3843.5Rileyworld299whileother3stillworld192/246/154;3844world337/209/263/171;3846world487/359/413/321. Camera'ssecondEastshiftthenframesstationaryFohlenEastandOzettaWestatworld522,276forhisthoughts. Ozetta'sarrival/Westturnoccursbeforefirstthought10;source3852/3857local301,276isworld522,whileFohlenlocal150,199isworld371. Other3remainoffscreenEast.",
            "unobserved_transition":"Thethreeaheadareoutsideallrecordedviewsforseveralseconds, andtheirfinalformationchangesorder/rows. Their unseen exactoriginalroute/pausetiming cannotberecoveredfromvideo. AuthoredminimalX-then-YinterpolationusesonlylastobservedpositionsandlatevisibleEasttrajectories, not a claimed recovered command sequence. Source3862worldShera1107.032,Amelia1032.032,Riley1139.032and late native2motionback-projectto common3859.6waypointsapproximately925,241/850,240/957,199. Commands interpolate tothoseoffscreenwaypointsandwaitbeforefinalmovement. AnyNorthlegforRiley/Ameliaisunobserved, no visible sidewayscornerornewstoryactionclaimed. This explicit adaptation makesall latevisiblepositionsmatchwithoutinventingwhytheirrelativeorderchanged.",
            "last_pan_and_trailing_actor":"Afterlastreply14thethreeaheadcontinueEast2. FohlenalsoheadsEast, native3, simultaneouslywiththefastcamera8. Source3859.75/3860.25mountedworld389.623/444.655diff55.032sourceover0.5secprovesapproximatelynative3, not an assumed5speed. Guardwaits20ticksthenfollowsEast2. Camera overtakes BOTHFohlenandOzettaandshowsthethreealreadyfartherahead; it does not falsely frame Fohlen leadingthem. Final3862Shera224,241/Amelia149,240/Riley256,199correspondtoworld1107/1032/1139;3863.5fadedShera338,241andAmelia264,240continueat76sourcepixels/sec. Amelia is the final trailing visible actor, both mountedrescuer andguardoffscreenbehind. Allcontinueunderthefade, no added visible stop or party exit reordered to match oldplan.",
            "foreground":"One actual native cutout/edit of whole near-road treefigures, completecanopy/trunk/root/belongingleafownership, exact acceptedbackgroundRGBandpixelcoordinates retained, no row/column/grid/gappartitions. Staticfullforegroundlayer4aboveNPC3providesactualpartialtreeocclusionthroughcamera motion. Sourceworldedgeclippingand inferredleafholes/blendededgealphaareexplicit inownershipreport, no new tree design substituted.",
            "music_and_limit":"Preserved308Way1at3815/3835scores0.994598/0.994681offsets2.476125/22.476125,cue3812.523875. Duringthoughts3850RMS0.00360andinvalidbankcorrelation0.0181showsrecordeddip.3858resumessamebankat45.476125,score0.987316,exactcontinuousphase. OneboundedpinnedMapScriptData::doScriptreadfoundplay/start/fadeIn/fadeOut/stopcallsbutNOprovenphase-preservingvolume/duckpayload. Keep308runningcontinuouslywithoutguessedstop/restart;theactualmonologuedipremainsUNREPLICATEDfidelitylimitation, notclaimedfixed. Originalworkingbankbytesunchanged. See exact readercallcontextsandpinnedSHAin scene-7700508-bgm-reader-source.json.",
            "batch_wait_reader":"Pinned MapEventData::doScript 0x1fc5e48 consumes opcode1 as a whole-batch fence; 0x1fc5f1c..5f40 serializes active opcode8 pages inside one batch. Thought pages10..13 share one batch with the continuing offscreen party, with no direction-change barriers. Final guard turns after20ticks without fencing preceding camera/rider/party motion. Exact evidence: build/release/beta/r55/story-native-opcode1-wait-source.json.",
            "termination":"Normal native opcode8andop24/op67/op4/op92completion. No engine edits, tests, headless or installed-phone outcome claimed."}}
    cast = [_original_actor(name,npc) for name,npc in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Original full mounted sheet, native collision/display186and established timing defaults."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"native":native,
        "backdrop":{"texture_name":"scene_7700508_cliff_road.png","bounds_native":[58,58,2170,1443],"provenance":scenery},
        "status":"Individually authored15-page continuous escape panorama, original mounted arrival and triple reactions, actual early party departure, two quiet and one fast camera pan, Fohlen/Ozetta heldthoughts and final trailing Amelia. Recorded monologue music dip remains unresolved. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"15complete source English pages including literalthoughtparentheses and exact names.",
            "background":"Complete connected2112x1385panorama, narrow source-landmarkrepair and whole owned near-road foreground trees.",
            "poses":"Five original full sheets, measured arrival/reactions/visiblepaths and camera phases; unobserved transition explicitly adapted from final trajectories.",
            "runtime":"Native source ready for root compilation and staging. Source music-dip limitation explicit. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],"camera_target":[378,626],
        "camera_targets":[[378,626],[610,626],[726,626],[1771,626]],"camera_speeds":[0,4,2,8],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":3815,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,2170,1443],
        "projection":projection,"generation_report":generation},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence":"build/release/beta/r55/scene-7700508-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700508-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700508-movement-contact.jpg",
        "foreground_evidence":"build/release/beta/r55/scene-7700508-tree-ownership.json",
        "music_evidence":"build/release/beta/r55/scene-7700508-music-source.json",
        "music_reader":"build/release/beta/r55/scene-7700508-bgm-reader-source.json",
        "known_limitations":["Recorded phase-preserving music dip duringthoughts is not replicated by an unproven payload.",
            "Three offscreen actor transition routes/pauses are an explicit minimal interpolation between measured visible phases."],
        "dialogue_pages":15,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_ozettas_sensation(value):
    """Both recorded fork checks, rear-guard debate and threat-facing formation."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700504"
    lines = [
        (3445.375,"Riley","It seems to be over here."),
        (3449.5,"Ozetta","Fancy that, an escape route in a place like this... But, which path should we take?"),
        (3461.125,"Riley","My gut is telling me to go...this way. We'll find out if it's the right one soon enough."),
        (3464.25,"Amelia","It is hazardous to fight in an enclosed space. I shall go first."),
        (3466.5,"Ozetta","Halt. I sense monsters down that path."),
        (3469.25,"Riley","Really? How can you tell?"),
        (3474.375,"Ozetta","Even as a child, I have always been sensitive to the presence of monsters. I even made it through a forest once without encountering any monsters."),
        (3476.125,"Riley","So he says. What'll it be, milord?"),
        (3479.875,"Shera","I shall place my trust in Ozetta."),
        (3484.75,"Shera","If we travel in single file, we may also be attacked from behind. I shall guard the rear."),
        (3488.25,"Ozetta","I think not, my prince! This was my suggestion, so the rearguard will fall to me!"),
        (3491.75,"Shera","But, I was the one who decided our path. If we are assailed by monsters, the fault should lie with me."),
        (3496.625,"Ozetta","My lord, please! If anything should befall you, I won't be able to face General Wilhelm! Please, allow me!"),
        (3498.25,"Shera","Ozetta..."),
        (3501.375,"Riley","I get where you're coming from, milord, but this guy isn't going to budge an inch."),
        (3504.125,"Shera","Very well. Ozetta, I entrust the rear to you."),
        (3506.25,"Ozetta","Thank you my lord!"),
        (3509.25,"Riley","Now that that's settled, let's make haste or whatever you knights say!"),
        (3514.5,"Ozetta","Ah...wait! I sense monsters coming from the other route!"),
        (3521.75,"Riley","Which means...we were right to trust your instincts!"),
        (3525.0,"Shera","We'll make our stand here!")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name=="Shera","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700504-cavern-fork-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700504-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:3441.5-3527.25","generation_report":generation,
        "source_gap":"Same confirmed missing297701map family, single negative Data dump evidence reused. One deliberate native whole-background generation for this distinct dry branching passage, no repeated search.",
        "geometry":"One complete672x1385drycavern at58,58, connected lower room and both asymmetrical upper passages around the original central rock spur. Whole-terrain fitting uses the spur, tiny left warm outcrop and irregular right cliff, smoothing the initial compressed floor strip without another generation. Original NPC scale/positions unchanged.",
        "coverage":"Fixed camera throughout,178-295terrain inliers across all action phases. Only world above persistent source bluepane is recorded, approximately647x731nativepixels. Right25andlower654pixels are conservative adapted cave-floor/cliff/black-exterior continuation, explicit unrecorded margins.",
        "limits":"Generated rock facets, spur/cliff outlines, passage-mouth widths and lower continuation differ from the original. Factual report retains remaining contour differences. No lava, new route, visible monster, torch, glow, chest or original tile recovery is claimed."}
    textures = [{"path":path,"name":"scene_7700504_cavern_fork.png","sha256":digest,"provenance":scenery}]
    objects = [{"name":"complete two-branch dry cavern and lower shelf","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":1}]}]
    actors = [{"event_id":200001,"npc_id":100003200,"xy":xy(168,256),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(242,291),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(95,273),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":xy(168,199),"layer":3}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la309_dungeon_volcano1.acb")
    for ident in range(200001,200005):script.face(ident,3)
    script.pause(60)
    script.say(0)
    script.say(1)
    script.face(200004,1)
    script.move(200004,*xy(279,199),2)
    script.face(200004,3)
    script.pause(90)
    script.face(200004,2)
    script.move(200004,*xy(95,199),2)
    script.face(200004,3)
    script.pause(120)
    script.say(2)
    script.move(200003,*xy(95,254),2)
    script.say(3)
    script.face(200002,2)
    script.say(4,wait=False)
    script.face(200002,3)
    script.move(200002,*xy(242,217),2)
    script.face(200002,2)
    script.move(200002,*xy(224,217),2)
    script.add(1)
    script.face(200004,1)
    script.move(200004,*xy(113,199),2)
    script.face(200001,1)
    script.face(200003,1)
    for i in range(5,9):script.say(i)
    script.face(200001,3)
    script.say(9)
    script.say(10)
    script.face(200001,1)
    script.say(11)
    script.face(200002,0)
    script.move(200002,*xy(224,254),2)
    script.face(200002,2)
    script.move(200002,*xy(205,254),2)
    script.say(12)
    script.face(200001,2)
    script.say(13)
    script.say(14)
    script.face(200001,1)
    script.say(15)
    script.say(16)
    script.face(200001,3)
    script.say(17,wait=False)
    script.move(200004,*xy(260,199),2)
    script.face(200004,3)
    script.move(200004,*xy(260,162),2)
    script.face(200004,0)
    script.add(1)
    script.move(200003,*xy(205,254),2,wait=False)
    script.pause(60)
    script.face(200002,1)
    script.move(200002,*xy(242,254),2)
    script.face(200002,3)
    script.move(200002,*xy(242,236),2,wait=False)
    script.face(200003,3)
    script.move(200003,*xy(205,199),2,wait=False)
    script.pause(15)
    script.face(200002,2)
    script.pause(29)
    script.face(200003,1)
    script.pause(45)
    script.say(18,wait=False)
    script.pause(30)
    for ident in (200001,200003,200004):script.face(ident,2)
    script.add(1)
    script.say(19)
    script.say(20)
    script.pause(45)
    width,height = 22,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":10,"start_position":[10,6,14],
        "dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:3441.5-3527.25",
            "dialogue":"All21complete original English pages, exact General Wilhelm and rearguard wording, normal opcode8. Original English Riley,Ozetta,Amelia names and source-local Shera label. No extra warning, monster dialogue or invented battle content.",
            "camera":"Actual fixed camera throughout despite storyboard follow suggestion. Registrations3443->3446/3446->3455/3455->3460/3460->3470/3470->3500/3500->3515/3515->3523have226/228/295/189/279/178/265inliers, motion below0.14sourcepixels. Constant source-native scale1.5772X1.5793Y and target378,626. Complete24blank58pxrows preserve native portrait world below dialogue.",
            "opening_and_checks":"Four original complete normal sheets initiallyNorth:Shera168,256,Ozetta242,291,Amelia95,273,Riley168,199. Source3446fits31.61/12.37/17.15/13.14RGBerrors. After Ozetta'swhichpath, Riley checksBOTHuppermouths: East111to279,199,Northhold,West184to95,199,Northholdbeforehischoice2. Exact3451East203,199/3452East279,199/3453North279,199/3454West258,199/3455West182,199/3460North95,199fits16.11/13.40/12.31/17.23/15.81/11.88. Native2matches76sourcepixels/sec; no invisible teleport or camera change substitutes for the exploration.",
            "first_warning":"Amelia first advancesNorth19to95,254forIshallgofirst. Ozetta turnsWestat242,291beforeHalt4, thenNorth74to242,217andWest18to224,217duringhiswarning. Exact3465/3465.5Westat242,291,3466Northat242,267fits14.71/14.72/12.29. Riley stepsEast18to113,199andfacesEast, Shera andAmeliaEasttowardOzetta. Held3470Ozetta224,217West,Amelia95,254East,Riley113,199Eastfit20.68/17.68/11.79; source cell/pose phase variation up to1pixel is retained, no NPC rescale.",
            "rear_guard_debate":"SheraEastfortrust8,Northforhisrear-guardoffer9,andEastforreply11. OzettaWestat224,217throughhisfirstrefusal10and3494frame. Beforehislaterplea12heSouth37to224,254thenWest19to205,254, standingjustEastofShera. SheraWestforOzetta13andRiley14,thenEastforentrusting15. OzettaWestforThankyou16. No kneeling, salute or weapon pose is inferred from text when original normal directional poses match.",
            "single_file_route":"DuringRiley17heleadsEast147to260,199thenNorth37to260,162atnative2andlooksSouthbackattheparty. Source3510Northat260,176,error14.00confirms themovingupperleg;3515Southat260,162,error19.58. Amelia followsEast110from95,254to205,254thenNorth55to205,199,Eastfinal. Ozetta movesEast37from205,254to242,254ahead ofherarrival,thenNorth18to242,236,Westfinal. Everyaxis/faceisexplicit; no holdingonefacingwhilewalkingaroundacorner. Sherastays168,256Northattherearuntilwarning. Exact3515formationAmelia205,199East/Ozetta242,236West/Riley260,162South,14.52/15.03/19.58errors.",
            "threat":"Ozetta18warns of the OTHERroutewhileWest. DuringthatpageShera,AmeliaandRileyalso turnWest, actual3518/3523allWestwithpositionsunchanged. Source final20shows no monster body or new attack animation. Preserve the heldfour-personWest-facingstand and normalfade, no invented battle wave/stat/effect or exit.",
            "music":"Preserved309Volcano1,la309_dungeon_volcano1.acb. Actual3444/3468/3495/3520scores0.978842/0.971121/0.994612/0.992268offsets21.55825/45.558125/5.359625/30.359625, actual67.1985secondloop. Already playing before event3441.5, so selecting same native bank does not claim a source-zero restart. No audio bank bytes changed.",
            "termination":"Normal native opcode8andop24/op67/op4/op92completion, source blue cinema remains enabled throughout. No tests, engine edits or runtime pass claimed."}}
    fields = {"actors":[_original_actor(name,npc) for name,npc in ids.items()],"dialogue":dialogue,
        "authored_textures":textures,"native":native,
        "backdrop":{"texture_name":"scene_7700504_cavern_fork.png","bounds_native":[58,58,730,1443],"provenance":scenery},
        "status":"Individually authored21-page dry cavern fork, actual two-path Riley exploration, Ozetta's first intervention and rear-guard plea, source single-file movement and final four-person West-facingstand. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"21complete source English pages and actual names, no inferred monsters or combat dialogue.",
            "background":"Complete connected two-branch cave and lower room, native portrait margins explicitly adapted.",
            "poses":"Four original whole sheets, source two-branch checks, measured approaches/turns and explicit single-file corner facings.",
            "runtime":"Native source ready for root compilation and staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],"camera_target":[378,626],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":3446,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,730,1443],
        "projection":projection,"generation_report":generation},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence":"build/release/beta/r55/scene-7700504-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700504-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700504-movement-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700504-music-source.json","dialogue_pages":21,
        "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_disbelieving_amelia(value):
    """Shera interrupts the accusation, then the expedition leaves south."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700501"
    lines = [
        (3158.875,"Riley","You got to have some kind of explanation for us, right?"),
        (3162.125,"Shera","Amelia..."),
        (3166.25,"Riley","Get our dear milord to come here, then give the signal for those hooligans to appear..."),
        (3170.5,"Riley","Finally, buy some time with a scuffle and bury everyone alive. Am I right or am I wrong?"),
        (3176.0,"Ozetta","It pains me to say this, but there are many things about you that warrant suspicion, Lady Amelia."),
        (3180.0,"Ozetta","When we saw you in the village, you were concealing yourself..."),
        (3182.75,"Riley","Miss Amelia, do you really have nothing to say?"),
        (3184.625,"Shera","Wait!"),
        (3189.0,"Shera","I trust Amelia. Please, is there any way I could convince you to cease this line of questioning?"),
        (3192.5,"Riley","Whoa there, milord... Are you serious?"),
        (3195.25,"Ozetta","If that is your wish, Prince Shera, I will comply."),
        (3197.75,"Shera","Thank you Ozetta. Sir Riley, please..."),
        (3204.5,"Riley","Okay, okay! Don't look at me with those eyes! Good grief, the usual brew isn't going to cut it this time!"),
        (3206.5,"Amelia","Prince Shera...please forgive me."),
        (3210.125,"Shera","Pay it no mind. Allow me to return the favor and protect you once in a while."),
        (3212.125,"Riley","Jeez, get a room you two! Enough of this nonsense. We have to find the escape route!"),
        (3216.75,"Ozetta","Escape route? Do you know of one?"),
        (3221.75,"Riley","It just so happens that I heard about something like this from an old hunter friend. Allow me to search for it.")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name=="Shera","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(186+y*1.5793)]
    prior = next(s for s in value["scenes"] if s["mission_id"]=="7700308")
    names = {"scene_7700308_blocked_passage.png","scene_7700308_fixed_ground.png"}
    textures = json.loads(json.dumps([t for t in prior["authored_textures"] if t["name"] in names]))
    texture_keys = {t["sha256"] for t in textures}
    objects = json.loads(json.dumps([o for o in prior["native"]["objects"] if o["texture"] in texture_keys]))
    for obj in objects:
        for part in obj["parts"]:part["translation"][0]-=986
    lava = json.loads(json.dumps(prior["animation_assets"]["lava_flow"]))
    actors = [{"event_id":200001,"npc_id":100003200,"xy":xy(168,150),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(242,191),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(205,302),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":xy(113,191),"layer":3},
        {"event_id":200005,"event_kind":0,"xy":[41,371],"image":{"atlas_id":30005,"name":"scene_7700501_lava_flow.png",
            "generated_strip":{"animation":"lava_flow"},"sha256":lava["native_strip_sha256"],"event_fields":[184,1130,0,0,0,0,100],
            "page_image_hex":struct.pack(">hh7B",0,0,1,8,6,0,1,1,0).hex(),"page_flags_hex":"00000000"}}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,754])
    script.music("la307_dungeon_castle1.acb")
    for ident in range(200001,200005):script.face(ident,0)
    script.move(200004,*xy(113,302),2)
    script.face(200004,1)
    script.move(200004,*xy(131,302),2)
    script.pause(15)
    for i in range(7):script.say(i)
    script.add(87)
    script.say(7,wait=False)
    script.move(200001,*xy(168,303),4)
    script.add(1)
    script.face(200001,2)
    script.face(200003,2)
    script.say(8)
    script.say(9)
    script.face(200004,3)
    script.face(200001,3)
    script.face(200002,2)
    script.move(200002,*xy(168,191),2)
    script.face(200002,0)
    script.move(200002,*xy(168,228),2)
    script.say(10)
    script.face(200001,2)
    script.face(200004,1)
    script.say(11)
    script.music("la305_dungeon_grass1.acb")
    script.face(200004,2)
    script.move(200004,*xy(95,302),2)
    script.say(12)
    script.face(200001,1)
    script.say(13)
    script.face(200004,1)
    script.say(14)
    script.face(200001,2)
    script.face(200002,2)
    script.say(15)
    script.say(16)
    script.say(17)
    script.face(200004,1)
    script.move(200004,*xy(132,302),2)
    script.face(200004,0)
    script.move(200004,*xy(132,338),2)
    script.face(200004,1)
    script.move(200004,*xy(168,338),2)
    script.face(200004,0)
    script.move(200004,*xy(168,650),2,wait=False)
    script.face(200001,0)
    script.pause(54)
    script.face(200003,0)
    script.face(200002,0)
    script.pause(60)
    script.move(200002,*xy(168,650),2,wait=False)
    script.pause(12)
    script.move(200001,*xy(168,650),2,wait=False)
    script.pause(8)
    script.move(200003,*xy(205,650),2,wait=False)
    script.pause(75)
    width,height = 22,25
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:3155.25-3228.625","reused_from":"7700308 blocked passage",
        "source_evidence":"Actual2228->3160registration271inliers, translation0.130X0.066Y, same entire venue and final camera. Exact accepted672x1393background, full fixed shore/ground layer and complete8phaseflow reused with all source art hashes unchanged. No further search or generation needed.",
        "geometry":"Copy only prior blocked-passage venue, translate its nativeXby-986from1044to58. OriginalY58remains. Camera378,754origin58,186as measured prior final128nativeSouthoffset. New22x25blankcellcanvas covers max754+692.5portrait half-height;1393pxart ends1451andcovers the actual native fringe. Original generated/adapted source coverage and shoreline/texture differences carry forward explicitly."}
    native = {"format_version":1033,"map_resource_id":"297701","room_id":9,"start_position":[9,6,19],
        "dimensions":[width,height],"camera_origin":[58,186],"camera_target":[378,754],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:3155.25-3228.625",
            "dialogue":"All18complete source English pages, including source You got to have, Thank you Ozetta without added comma, PrinceShera...pleaseforgiveme and Riley's exact usual brew line. Normal native opcode8, original English NPC names and source-local Shera label. No invented confession or extra rescue/battle dialogue.",
            "background":"Exact accepted blocked cavern, fixed full rock-ground ownership and whole8phaseflow from7700308. Source2228->3160samevenue271inliers,0.13/0.07sourcepixel residual. Current3160->3185/3185->3204.5/3204.5->3225/3225->3227.5fixed391/405/418/339inliers. No new camera pan or false camera correction for actual different actor starting positions.",
            "opening":"Four original complete sheets and measured initial formation: Shera168,150South,Ozetta242,191South,Amelia205,302South,Riley113,191South. Their new starting positions differ from the earlier scene even though background is fixed. Riley walksSouthto113,302thenEast18to131,302before his opening question. Clear3160fits27.46/18.63/16.52/15.98RGBerrors. Initial3156fade causes poor matches and is not used to change source body scale.",
            "interruption":"After Riley6, stop307. Shera'sWait7appears during his rapid South advance153sourcepixels from150to303, then he turnsWest between Riley and Amelia. Actual3183/3183.5still150;3184at162,3184.25at200,3184.5at238,3185at303. The38sourcepixel quarter-second steps prove native4, not an invented jump or teleport. Amelia turnsWest toward him for his trust8, Riley remainsEast for his startled9.",
            "guard_and_request":"Ozetta movesWest74thenSouth37from242,191to168,228before his compliance10. Shera andRileyturnNorth toward him while Amelia staysWest. Source3195.25SheraNorth169,303,OzettaSouth168,228,RileyNorth132,302. Shera thenWestandRileyEastforSirRileyplease11, actual3197.75fits24.98/16.34. Riley retreatsWest36to95,302andstaysWestforOkay12. SheraEastforAmelia'sapology13andhisreply14; Riley turnsEast after her apology, source3206.5stillWestat95,302and3210East. Shera andOzettaWestforRiley'sescapeproposal15-17.",
            "zigzag_departure":"Actual final departure is preserved, not an unseen straight route. Riley East37to132,302,South36to132,338,East36to168,338thenSouthat native2. Source3223Riley123,302East,3223.5at132,331South,3224at158,338East,3224.5at168,366Southfits14.93/19.55/15.81/19.64. Shera turnsSouthfirst, thenAmelia/OzettaSouth. After the measured wait, Ozetta startsSouthfrom168,228first, Sherafollows12ticks laterfrom168,303andAmelia8ticks laterfrom205,302. The guard still looks behind because he starts75sourcepixelsfartherNorth. Actual3226.5positionsShera168,331/Ozetta168,269/Amelia205,320,3227at168,366/168,304/205,355,3227.5Ozetta168,342/Amelia205,393whileSheraispartlyunderpanel. Native2paths continue under the final fade, no false offscreen stop or dialog-panel close.",
            "music":"Preserved307Castle at3158/3170/3180scores0.996564/0.997106/0.992826offsets2.6645/14.6645/24.6645,cue3155.3355. Stop before SheraWait7, actual3186/3190lowRMS0.00307/0.00249and no validBGMcorrelation, ambient residual retained without claiming exactzeroPCM.305Grass begins before RileyOkay12, cue3200.005375:3205/3210/3218/3224scores0.995360/0.994072/0.995082/0.994159offsets4.994625/9.994625/17.994625/23.994625.3200mixedintro0.601notusedalone. All bank bytes unchanged.",
            "termination":"Standard native opcode8andop24/op67/op4/op92completion. No engine edits, tests or runtime outcome claimed."}}
    fields = {"actors":[_original_actor(name,npc) for name,npc in ids.items()],"dialogue":dialogue,
        "authored_textures":textures,"animation_assets":{"lava_flow":lava},"native":native,
        "backdrop":{"texture_name":"scene_7700308_blocked_passage.png","bounds_native":[58,58,730,1451],"provenance":scenery},
        "status":"Individually authored18-page cavern defense of Amelia, complete accepted animated-lava venue reused, measured rapid Shera intervention and Ozetta approach, Riley's actual final zigzag and staggered South party departure. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"18complete source English pages and original actual labels.",
            "background":"Same verified complete blocked-lava venue and fixed shoreline/whole flow reused, all artwork hashes unchanged.",
            "poses":"Four original whole sheets, actual new initial formation, native4rush, source approaches/turns and measured departure legs.",
            "runtime":"Native source ready for root compilation and staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,186],"camera_target":[378,754],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":3160,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,730,1451],
        "projection":projection,"reused_scene":"7700308","generation_report":"build/release/beta/r55/scene-7700308-background-generated.json"},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=textures[0]["sha256"]),
        "camera_evidence":"build/release/beta/r55/scene-7700501-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700501-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700501-movement-contact.jpg",
        "departure_evidence":"Temporary/story-scene-planning/7700501-final-departure-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700501-music-source.json","dialogue_pages":18,
        "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_rescue_for_shera(value):
    """Defeated soldiers leave, camera reveals left yard, Fohlen rides alone."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700408"
    lines = [
        (3017.875,"Boorish Zoldaad Soldier","Damn! Fall back!"),
        (3020.375,"Impudent Zoldaad Soldier","And they said it'd be a cinch with Shine around!"),
        (3026.125,"Camille","Shine... That's the name of the late Emperor Sozhe's maid, isn't it?"),
        (3029.125,"Ilias","It's rumored that she had a secret identity, but what does she have to do with all this?"),
        (3031.0,"Amelia","This is no time for detective work. Prince Shera may be in danger."),
        (3034.25,"Camille","That's right! But, what can we do?"),
        (3037.625,"Fohlen","I'll go on ahead by chocobo and help Prince Shera. The rest of you follow!"),
        (3039.625,"Amelia","Keep Prince Shera safe."),
        (3041.875,"Fohlen","You don't have to tell me that!")]
    ids = {"Ilias":100004600,"Camille":100004700,"Fohlen":100004500,"Amelia":100003300,
           "Boorish Zoldaad Soldier":200100140,"Impudent Zoldaad Soldier":200100140}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name in ("Boorish Zoldaad Soldier","Impudent Zoldaad Soldier"),"text":text}
                for t,name,text in lines]
    def xy(x,y):
        return [round(232+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700408-village-left-extended-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700408-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    prior = next(s for s in value["scenes"] if s["mission_id"]=="7700405")
    foreground = json.loads(json.dumps(next(t for t in prior["authored_textures"] if t["name"]=="scene_7700405_front_house.png")))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:3014.5-3045.25","generation_report":generation,
        "reuse":"Same accepted7700405village and exact complete front-house foreground. One actual native LEFTedgeedit adds174nativepixels. Entire old672x1385RGBAinterior remains byte-exact at newx174,0mismatches. Prior scene assets and hashes unchanged.",
        "geometry":"One consistent174nativeXworld translation applies to accepted oldterrain, foreground, actors and both camera targets. New complete846x1385plate at58,58, oldinterior at232,58. Source prior2790->3018motion18.4217sourceX,866inliers, initialcamera29nativeWest. Source3018->3024another73.5856sourceX,1052/1147inliers, cameraWest116native at quiet speed1. Initialsource-nativeorigin203,58target523,626; final87,58target407,626. No sprite stretch or interior movement to hide a fringe.",
        "coverage":"The new left174pixels include145nativepixels of actual newly revealed upper-source tree/fence/grass plus29nativepixels of explicit left native fringe. New lower margin below the cinema pane is adapted grass/edge continuation. All previously documented generated contours and old unrecorded lower654pixels remain unchanged, not newly claimed source coverage.",
        "limits":"New generated left-tree/diagonal-fence/hedge contours and connection details remain adapted as factual report records. Accepted original generated inn, roofs, bright grass, fencepost and foliage differences carry forward. Whole plate preserves recorded layout and full native portrait coverage, not original recovered map tiles."}
    textures = [{"path":path,"name":"scene_7700408_left_extended_village.png","sha256":digest,"provenance":scenery},foreground]
    objects = [{"name":"complete accepted village with actual left camera coverage","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,846,1385],"translation":[58,58],"scale_percent":100,"layer":1}]},
        {"name":"unchanged complete foreground house translated with same original world","texture":foreground["sha256"],"provenance":foreground["provenance"],
        "parts":[{"rectangle":[0,0,672,1385],"translation":[232,58],"scale_percent":100,"layer":4}]}]
    actors = [{"event_id":200001,"npc_id":100004600,"xy":xy(76,199),"layer":3},
        {"event_id":200002,"npc_id":100004500,"xy":xy(135,203),"event_fields":[80,80,23,52,58,58,186],"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(39,273),"layer":3},
        {"event_id":200004,"npc_id":100004700,"xy":xy(131,273),"layer":3},
        {"event_id":200005,"npc_id":200100140,"xy":xy(282,239),"layer":3},
        {"event_id":200006,"npc_id":200100140,"xy":xy(279,199),"layer":3}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([523,626])
    script.music("la315_dungeon_mountains1.acb")
    for ident in range(200001,200005):script.face(ident,1)
    script.face(200005,2)
    script.face(200006,2)
    script.pause(60)
    script.say(0)
    script.face(200005,1)
    script.face(200006,1)
    script.say(1,wait=False)
    script.move(200005,*xy(430,239),2,wait=False)
    script.move(200006,*xy(430,199),2,wait=False)
    script.pause(30)
    script.camera(407,626,1,wait=False)
    script.pause(116)
    script.add(1)
    script.face(200001,0)
    script.face(200002,0)
    script.face(200004,3)
    script.say(2)
    script.say(3)
    script.face(200003,3)
    script.face(200004,2)
    script.face(200002,2)
    script.say(4)
    script.say(5)
    script.face(200001,1)
    script.face(200003,1)
    script.face(200004,3)
    script.say(6)
    script.say(7)
    script.say(8)
    script.face(200001,2)
    script.face(200004,2)
    script.face(200003,3)
    script.move(200002,*xy(-210,203),5,wait=False)
    script.pause(100)
    width,height = 22,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":8,"start_position":[8,9,14],
        "dimensions":[width,height],"camera_origin":[203,58],"camera_target":[523,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:3014.5-3045.25",
            "dialogue":"All9complete actual English pages. Preserve late Emperor Sozhe, rumored secret identity, exact Chocobo instruction and unchanged Amelia name through her two pages. Two source-local soldier labels retain original200100140master, separate events, no fabricated Shine/Emilia master or new reply.",
            "cast":"Same original Ilias4600,Camille4700,Amelia3300and mountedFohlen4500complete sheets, plus both200100140soldiers. Verified80x80mounted sampling and remaining native collision/display/timing defaults unchanged. Initial source3018Ilias95,199East,Camille150,273East,Amelia58,273East,Fohlen154,203Eastfit13.29/16.50/17.29/14.07RGBerrors. Same prior world positions plus exact camera29nativeWest and world translation174.",
            "retreat":"After Boorish'sfirstpage, both original soldiers faceEast and retreat along their own199/239rows through the same right-side foreground house. Their actual second page remains visible during the departure, no bodies, death fade or battle stance invented. The camera begins its quiet116nativeWestpan while the original party stays in place. First source page1stillhasmovingguards, source3023guardsaregone. No party follows those soldiers.",
            "camera":"Retained source registration866inliers proves old2790->3018terrain+18.4217X. Two further registrations1052/1147inliers give+53.2614/+20.3242Xto3024, total73.5856sourceWestcamera, native116. Final3024->3026/3026->3037/3037->3042/3042->3043fixed1800/1176/1827/1578inliers. Native targets523,626then407,626; all source interior positions remain fixed under the174world translation and exact left extension. No continuous final follow-pan.",
            "discussion":"Final-view held positions Ilias168,199,Camille223,272,Amelia131,273,Fohlen227,203. Ilias andFohlenSouth,CamilleNorthforShine/rumor discussion. Amelia turnsNorth, CamilleWestandFohlenWestforThisisnotimefordetectivework. Before Fohlen volunteers, IliasEast,AmeliaEast,CamilleNorth. FohlenWestthroughhis promise, Amelia'sKeepPrincesherasafeandhislastreply. Complete original normal poses, no bluehood or transformation shown or generated.",
            "mounted_departure":"Actual source differs from storyboard: only Fohlen ridesoffWest before fade. The other3turnIliasWest,CamilleWest,AmeliaNorthand remain exactly168,199/223,272/131,273. Source3042.25Fohlen227,203Westpose10,error14.32;3042.5at192pose11,error16.35;3042.75at141pose12,error18.05;3043at97pose12,error14.35;3043.25at46pose13,error15.90. Native speed5matches approximately190sourcepixels/sec; quarter-secondtemplateorigins vary3-4sourcepixels with source30fps sampling and pose fit. Source3044alreadyshowsmountgonewhileall3companionsstillhold, no invented following path.100native ticks before standard fade retain the observed rapid solo exit.",
            "art":"Only one actual native left edge edit. Every old672x1385RGBApixel retained at174offset, original background/foreground assets and previous scene remain unchanged. Exact full house foreground reused at translated232,58. New source tree/fence and explicit29pxleft fringe/new lower continuation carry factual limitations in report. No repeated missing-family search or native engine mutation.",
            "music":"Preserved315Mountains1,la315_dungeon_mountains1.acb,source3016/3027/3036/3040scores0.964791/0.966156/0.949085/0.941154offsets1.463625/12.463625/21.463625/25.463625, cue3014.536375. All original working bank bytes unchanged.",
            "termination":"Normal native opcode8andop24/op67/op4/op92completion. No tests, headless pass, installed-phone result or engine change claimed."}}
    cast = [_original_actor(name,npc) for name,npc in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Original full mounted sheet and native collision/display/timing defaults."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"native":native,
        "backdrop":{"texture_name":"scene_7700408_left_extended_village.png","bounds_native":[58,58,904,1443],"provenance":scenery},
        "status":"Individually authored9-page rescue scene, exact retained village interior with source left-edge extension, two original retreating soldiers, measured West camera pan and actual rapid solo mounted exit while three companions hold. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"9complete source English pages, actual unrevealed Amelia name and source-local soldiers.",
            "background":"Accepted entire old interior preserved byte-exact, new source-specific left terrain and original house foreground retained.",
            "poses":"Four original party sheets and two original soldiers, source turns, retreat and measured solo mounted departure.",
            "runtime":"Native source ready for root compilation and staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[203,58],"camera_target":[523,626],
        "final_camera_origin":[87,58],"world_translation_from_prior":[174,0],"old_background_origin":[232,58],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":3018,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,904,1443],
        "projection":projection,"generation_report":generation},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence":"build/release/beta/r55/scene-7700408-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700408-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700408-movement-contact.jpg",
        "mounted_departure_evidence":"Temporary/story-scene-planning/7700408-mounted-departure-contact.jpg",
        "music_evidence":"build/release/beta/r55/scene-7700408-music-source.json","dialogue_pages":9,
        "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_targeted_village(value):
    """Peaceful yard, two original soldiers and the actual call to Shine."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700405"
    lines = [
        (2776.75,"Ilias","The village is the very picture of peace...isn't it?"),
        (2778.5,"Camille","Wasn't it attacked by thieves?"),
        (2781.875,"Fohlen","Looks like we were set up after all. We should return at once."),
        (2785.0,"Boorish Zoldaad Soldier","Hey, you there! You suspicious lot!"),
        (2790.5,"Impudent Zoldaad Soldier","What are you up to? You must be thieves, coming to raid the village!"),
        (2792.875,"Camille","W-wait a minute! We're actually here to help protect the village..."),
        (2795.75,"Boorish Zoldaad Soldier","That's not what we've heard, is it? Heh heh heh..."),
        (2800.5,"Impudent Zoldaad Soldier","The prime minister said to bring in anyone who talks back, no matter who they were."),
        (2802.5,"Fohlen","The prime minister... Of course."),
        (2805.25,"Ilias","Our worries were on the mark, it seems..."),
        (2808.625,"Boorish Zoldaad Soldier","You guys look suspicious, right? So now we have to do our job! For Zoldaad's peace!"),
        (2810.25,"Impudent Zoldaad Soldier","Shine! You know what to do! Back us up!")]
    ids = {"Ilias":100004600,"Camille":100004700,"Fohlen":100004500,"Amelia":100003300,
           "Boorish Zoldaad Soldier":200100140,"Impudent Zoldaad Soldier":200100140}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name in ("Boorish Zoldaad Soldier","Impudent Zoldaad Soldier"),"text":text}
                for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700405-village-inn-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700405-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    foreground_path = "data/events/art/7700405-front-house-foreground.png"
    foreground_hash = hashlib.sha256((r.ROOT/foreground_path).read_bytes()).hexdigest()
    foreground_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7700405-house-ownership.json").read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:2770-2812.875","generation_report":generation,
        "source_gap":"Confirmed missing297701map family, existing single negative Data dump finding reused. One deliberate complete village-inn background generation, no repeated filename search.",
        "coverage":"Complete672x1385venue at58,58. Source cinema panel is visible throughout, so only approximately647x731nativepixels are recorded terrain. Right25pixels and lower654nativepixels are explicit conservative adapted grass/house/fence continuation. No lower meadow below the panel is falsely called recovered.",
        "geometry":"Actual camera fixed,696/1222/1285/1339/1512inliers and less0.02sourcepixels across full scene. Complete upper inn, mug sign, left tree/fence, open grassy yard and foreground slate-roof house retain their connected arrangement. Original measured NPC scale stays1.5772/1.5793, no actor stretching to generated buildings.",
        "limits":"Generated facade masonry/beam spacing, shingle size, tree crown/trunk, brighter grass, flower/fern shapes, fencepost contours and some roof/eave/garden edges differ from original. Main inn foundation near355,312and foreground eave near498,518are fitted whole-map landmarks; source report retains factual remaining offsets. No original map or blend data claimed."}
    textures = [{"path":path,"name":"scene_7700405_village_inn.png","sha256":digest,"provenance":scenery},
        {"path":foreground_path,"name":"scene_7700405_front_house.png","sha256":foreground_hash,"provenance":foreground_report}]
    objects = [{"name":"complete peaceful inn yard and fenced garden","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":1}]},
        {"name":"complete foreground slate house covering approaching soldiers","texture":foreground_hash,"provenance":foreground_report,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":4}]}]
    actors = [{"event_id":200001,"npc_id":100004600,"xy":xy(-93,199),"layer":3},
        {"event_id":200002,"npc_id":100004500,"xy":xy(-34,203),"event_fields":[80,80,23,52,58,58,186],"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(-174,273),"layer":3},
        {"event_id":200004,"npc_id":100004700,"xy":xy(-100,273),"layer":3},
        {"event_id":200005,"npc_id":200100140,"xy":xy(430,239),"layer":3,"initial_visible":False},
        {"event_id":200006,"npc_id":200100140,"xy":xy(448,199),"layer":3,"initial_visible":False}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la201_town_village.acb")
    for ident in range(200001,200005):script.face(ident,1)
    script.face(200005,2)
    script.face(200006,2)
    for ident,position in ((200001,(76,199)),(200002,(135,203)),(200003,(39,273)),(200004,(113,273))):
        script.move(ident,*xy(*position),2,wait=False)
    script.pause(134)
    script.face(200002,3)
    script.pause(34)
    script.face(200004,3)
    script.pause(45)
    script.face(200002,0)
    script.pause(60)
    script.face(200002,2)
    script.say(0)
    script.say(1)
    script.face(200001,0)
    script.face(200002,0)
    script.say(2)
    script.add(87)
    for ident in range(200001,200005):script.face(ident,1)
    script.visible(200005,True)
    script.move(200005,*xy(282,239),2,wait=False)
    script.pause(102)
    script.say(3,wait=False)
    script.pause(15)
    script.visible(200006,True)
    script.move(200006,*xy(297,199),2,wait=False)
    script.pause(120)
    script.music("la304_dungeon_tower1.acb")
    script.add(1)
    script.say(4)
    script.move(200004,*xy(131,273),2)
    script.say(5)
    for i in range(6,11):script.say(i)
    script.move(200006,*xy(279,199),2)
    script.say(11)
    script.pause(45)
    width,height = 22,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":7,"start_position":[7,6,14],
        "dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:2770-2812.875",
            "dialogue":"All12complete original English pages and exact Boorish/Impudent Zoldaad Soldier local labels. Both use original Exvius Zoldaad Soldier200100140, with separate runtime actors and local tellers, no invented global NPC master. Source Amelia remains present in her actual300sheet and receives no fabricated reply or early graphic/name reveal when Shine is called.",
            "cast":"Original Ilias100004600,Camille100004700,Amelia100003300and mountedFohlen100004500, plus TWOoriginal200100140soldiers. Fohlen retains complete400x320sheet and proven80x80frame fields, remaining collision/display186/timing defaults unchanged. Initial underexposed2771fullmountedEastpose15fits42,203at27.73RGBerror; clear2773Northpose5at135,203fits14.53and2775Southpose0fits15.79.",
            "opening":"Source always retains blue cinema panel. Four original actors enterEastat native2, Ilias/Fohlen stop first at76,199and135,203; Amelia39,273andCamille113,273follow on lower row. Mounted Fohlen looksNorth2773,South2775andWest2777while inspecting the quiet village; CamilleNorthforherquestion. IliasEastforhisopening, thenIliasandFohlenSouthforFohlen'sreturnwarning. No invented camera pan or unseen civilian.",
            "soldier_entry":"Both original soldiers enterWestfromtheRIGHT, actual lower/frontBoorish first, partly hidden by the complete foreground house/roof/sign. All4partyturnEasttowardthecall. Source2785Boorishstillapproachesat301,240Westpose8,error15.22duringhisfirstpage; he finishes282,239,error17.00. Upper/rearImpudentthenentersandstops297,199Westpose8,error11.36at2790and11.00at2800. Initial bounded upper ROI175..255wronglyexcluded the full68pxframe, so its34.8error/incorrect181Yfit is explicitly superseded by wholefigure ROI175..285and199Y; no soldier size or identity is changed.",
            "protest_and_last_call":"Camille stepsEast18sourcepixels to131,273before W-waitaminute, verified2792.875/2795.75/2808.625/2810.25Eastpose12errors17.79/17.67/17.73/17.71. All4partyremainEastthroughboththreats. Only the upperImpudentstepsWest18from297,199to279,199beforecallingShine; source2811partialoverlapwithlower soldier explains27.42whole-templateerror, not a new costume or scaling. LowerBoorishstays282,239. Actual all6remain through fade, no movement to battle positions or generated drawn-weapon/bluehood actor is invented.",
            "foreground":"One native whole-object cutout/edit retains the complete accepted visible front-house roof, timber wall, foundation, window and projecting hanging sign at exactly the same pixels as the opaque base. Full2Dalphaownership only, no row/grid/gap partitions or opaque grass rectangle. The source world clips the rightmost house naturally; all visible belongings retained. Foreground native layer4aboveNPC3reproduces the recorded partial soldier entry occlusion. Matte limitations factual in ownership report.",
            "music":"Preserved201Village source2772/2778scores0.992751/0.977297offsets1.917125/7.917125, cue2770.082875. Stop after Fohlen'swarning before first soldiercall.304TowerstartsafterBoorishfirstpagewhile upper soldier finishesapproach, source2793/2804/2808scores0.993788/0.995554/0.995354offsets4.662875/15.662875/19.662875, cue2788.337125.2786mixedqueryscore0.2698doesnotprove earliercue. All original bank bytes unchanged.",
            "termination":"Standard native opcode8andop24/op67/op4/op92completion. No engine changes, generated battle stats, tests or runtime pass claimed."}}
    cast = [_original_actor(name,npc) for name,npc in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Full original mounted sheet, collision/display/timing defaults."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"native":native,
        "backdrop":{"texture_name":"scene_7700405_village_inn.png","bounds_native":[58,58,730,1443],"provenance":scenery},
        "status":"Individually authored12-page village ambush, six original actors, quiet mounted inspection, two separate right-side soldier approaches behind the complete front house, Camille's protest step and final upper-soldier advance. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"12complete source English pages and two exact original source-local soldier labels.",
            "background":"Complete inn yard, fences/garden and native portrait margins; complete front-house foreground ownership.",
            "poses":"Original four party sheets and two distinct original soldier events, verified80x80mounted frames and measured routes.",
            "runtime":"Native source ready for root compilation and staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],"camera_target":[378,626],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":2790,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,730,1443],
        "projection":projection,"generation_report":generation},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence":"build/release/beta/r55/scene-7700405-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700405-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700405-movement-contact.jpg",
        "foreground_evidence":"build/release/beta/r55/scene-7700405-house-ownership.json",
        "music_evidence":"build/release/beta/r55/scene-7700405-music-source.json","dialogue_pages":12,
        "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_fleeting_discomfort(value):
    """Mounted woodland entry, actual Amelia disguise and paired final walk."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700401"
    lines = [
        (2387.0,"Ilias","A village attacked by thieves...in the exact opposite direction of Prince Shera's destination."),
        (2391.375,"Fohlen","I don't want to cast doubt on the prime minister...but the timing of this mission is quite suspect."),
        (2394.25,"Amelia","Aren't you reading too much into it?"),
        (2399.125,"Amelia","We are to defend the peace of our country. And, Prince Shera is to take his next step towards becoming emperor."),
        (2401.625,"Amelia","It's as simple as that, isn't it?"),
        (2404.375,"Camille","Well...I guess so. But, something still doesn't feel right."),
        (2406.875,"Fohlen","Yeah...it just doesn't sit right."),
        (2410.5,"Ilias","Worrying about it won't do any good. Let's settle the mission quickly, and go meet Prince Shera outside the cavern."),
        (2413.125,"Amelia","Yes, that's the spirit."),
        (2419.875,"Camille","You seem a little more...carefree today, Amelia... Don't you guys agree?"),
        (2425.625,"Amelia","How so? I'm the same old me. Come on, Camille. If you have time to worry about things like that, pick up the pace why don't you?"),
        (2431.0,"Camille","Ah! Slow down, Amelia!"),
        (2436.625,"Ilias","Camille's right. Amelia's definitely not her usual serious self today."),
        (2438.625,"Fohlen","It's not a bad thing though. I'll take this Amelia any day."),
        (2441.125,"Ilias","I suppose I would, too.")]
    ids = {"Ilias":100004600,"Fohlen":100004500,"Amelia":100003300,"Camille":100004700}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),"text":text}
                for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(58+y*1.5793)]
    path = "data/events/art/7700401-forest-junction-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    generation = "build/release/beta/r55/scene-7700401-background-generated.json"
    json.loads((r.ROOT/generation).read_text(encoding="utf8"))
    tree_path = "data/events/art/7700401-left-tree-foreground.png"
    tree_hash = hashlib.sha256((r.ROOT/tree_path).read_bytes()).hexdigest()
    tree_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7700401-tree-ownership.json").read_text(encoding="utf8"))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:2375.125-2444.0","generation_report":generation,
        "source_gap":"Confirmed missing297701map family, existing single negative Data dump evidence reused. One deliberate whole forest generation, no further search.",
        "coverage":"Complete672x1385nativebackground at58,58. Full source opening records the lower tree, trunk, rocks and flowers below the later dialogue panel. Approximately647x1137nativepixels recorded; right25andlower248pixels are explicitly adapted conservative edge continuation. No unrecorded cinema panel pixels treated as terrain.",
        "geometry":"Actual camera fixed throughout,949/890/1817/2207/1742terrain inliers and less0.04sourcepixel movement. Normal native scale1.5772X1.5793Y retained independently of camera offset320,568 and native640x1385portraitcanvas.",
        "limits":"Generated upper-right trunk is19nativepixelsRightand20Up, upper stone11Right21Up, near tree11Rightand2Down, other measured landmarks within18nativepixels. Joined left canopy, flower counts, trunk width, leaf contours, rocks and path-edge textures differ as documented. No original map pixels falsely claimed. Exact source actor scale and coordinates are retained rather than stretched to generated terrain."}
    textures = [{"path":path,"name":"scene_7700401_forest_junction.png","sha256":digest,"provenance":scenery},
        {"path":tree_path,"name":"scene_7700401_left_tree.png","sha256":tree_hash,"provenance":tree_report}]
    objects = [{"name":"complete woodland junction and recorded lower meadow","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":1}]},
        {"name":"complete owned left tree above entering party","texture":tree_hash,"provenance":tree_report,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,58],"scale_percent":100,"layer":4}]}]
    actors = [{"event_id":200001,"npc_id":100004600,"xy":xy(-142,191),"layer":3},
        {"event_id":200002,"npc_id":100004500,"xy":xy(-69,165),"layer":3,"event_fields":[80,80,23,52,58,58,186]},
        {"event_id":200003,"npc_id":100003300,"xy":xy(-179,247),"layer":3},
        {"event_id":200004,"npc_id":100004700,"xy":xy(-69,283),"layer":3}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.window(False,force=True)
    script.music("la308_dungeon_way1.acb")
    for ident in range(200001,200005):script.face(ident,1)
    for ident,position in ((200001,(131,191)),(200002,(223,165)),(200003,(113,247)),(200004,(223,283))):
        script.move(ident,*xy(*position),2,wait=False)
    script.pause(215)
    script.window(True)
    script.pause(15)
    script.face(200002,2)
    script.face(200004,3)
    script.say(0)
    script.say(1)
    script.face(200001,0)
    script.face(200004,2)
    for i in range(2,7):script.say(i)
    script.face(200001,1)
    script.face(200004,3)
    script.say(7)
    script.say(8)
    script.face(200001,0)
    script.face(200004,2)
    script.say(9)
    script.say(10)
    script.face(200001,1)
    script.face(200002,1)
    script.face(200004,1)
    script.move(200003,*xy(430,247),2,wait=False)
    script.pause(200)
    script.say(11,wait=False)
    script.move(200004,*xy(430,283),2)
    script.add(1)
    script.say(12)
    script.say(13)
    script.say(14)
    script.move(200001,*xy(430,191),2,wait=False)
    script.move(200002,*xy(430,165),2,wait=False)
    script.pause(60)
    width,height = 22,24
    native = {"format_version":1033,"map_resource_id":"297701","room_id":6,"start_position":[6,6,14],
        "dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:2375.125-2444.0",
            "dialogue":"All15complete original English pages, normal opcode8, exact source Ilias,Fohlen,Amelia,Camille labels. Keep source spelling It's not a bad thing though and You seem a little more...carefree. No early Emilia reveal or renamed teller.",
            "mounted_fohlen":"Original100004500full400x320RGBA. Exact F_NPC_MST metadata80:80,16,4,1proves80x80frames, matching5originalcompletecolumns and4directionrows. Existing pinned NPC reader establishes first2eventfields as frame sampling. Set only those to80,80, retain23,52,58,58collision and186display defaults and established animation timing. Original South/North/West/East fullsheet sampling, no cutting or generated rider replacement. Actual mounted Westpose10at223,166has15.56RGBerror; Eastpose17at121,165has15.52.",
            "disguise":"The recorded character is visually Amelia100003300and is named Amelia on every page. Source2381/2395/2412/2420/2425whole-sheet fits16.78/16.27/16.32/16.28/16.32RGBerror; distinct Emilia100003310fits27.01/26.47/26.55/26.49/26.54and is rejected. Storyboard identity does not override actual costume or Exvius master. Keep complete Amelia300sheet and effective English Amelia name, no invented disguise master or forced Emilia310graphic.",
            "opening":"Full-world left entrance with all4original actors walkingEast at native2. Fohlen leads upper row165, Ilias row191follows73sourcepixelsWest, Camille row283travelswithFohlen'sX, Amelia row247trailsanother110sourcepixels. Source2378Ilias50,191East,Camille123,283East,Fohlen121,165East; first earlier partially hidden/unresolved matches rejected. Ilias stops131,191first; other3finishFohlen223,165West,Amelia113,247East,Camille223,283North. Cinema opens while the last steps settle, as actual2379/2380. The native left-tree layer4foreground supplies recorded partial canopy occlusion for Camille and Amelia, source2377.5/2379.",
            "discussion":"Ilias facesEast for opening doubt; mounted FohlenWest. Ilias turnsSouth and CamilleWest for Amelia's simple explanation, Camille's doubt and Fohlen's agreement. IliasEastandCamilleNorth for Worryingaboutit, then IliasSouthandCamilleWest for the carefree observation. Amelia staysEast at113,247, no substituted alternate personality pose or invented reveal.",
            "departures":"After her long reply Amelia walksEast first along row247at native2. Ilias,Fohlen,CamilleallturnEast to watch her. Camille calls Ah!Slowdown then followsEast at row283during that page; source2432Camille294,283Eastpose14,error17.21confirms normal path. Two men hold all3remainingpages, stillEast. Only after Ilias final reply do both walkEast together at native2, no cinema close or follow-pan. Source2442/2442.5/2443/2443.5Ilias156/192/230/268shows76sourcepixels/sec, native2; fade-normalized2443.5error19.25and actual0.418/0.429/0.394fadefactors retained as measurement only. Final60tickwalk precedes standard fade; both continue walking through fade, no invented stop or invisible final departure.",
            "foreground":"One actual native cutout/edit of complete accepted left tree. Whole visible canopy/trunk/root ownership, exact retained RGB and coordinates, no row/column/grid/gap slicing or rectangular grass swatch. The accepted canonical world itself clips the leftmost canopy at its left edge; all visible belonging leaf parts retained and source clipping explicit. Original background remains unchanged below. See actual matte/leaf-hole limitations in ownership report.",
            "music":"Preserved308Way1,la308_dungeon_way1.acb,source2377/2393/2415/2436scores0.974822/0.972835/0.947378/0.954081and offsets1.872625/17.872625/39.872625/60.872625, cue2375.127375. No bank replacements or inferred exploration music.",
            "termination":"Normal native opcode8andop24/op67/op4/op92completion. No engine edits, runtime pass or phone outcome claimed."}}
    cast = [_original_actor(name,id) for name,id in ids.items()]
    next(a for a in cast if a["npc_id"]=="100004500")["native_sprite_frames"] = {"width":80,"height":80,
        "sheet_dimensions":[400,320],"columns":5,"source":"data/mst_decoded/F_NPC_MST.ndjson:100004500,80:80,16,4,1",
        "preserved":"Original complete sheet, collision defaults, display186and existing animation settings."}
    fields = {"actors":cast,"dialogue":dialogue,"authored_textures":textures,"native":native,
        "backdrop":{"texture_name":"scene_7700401_forest_junction.png","bounds_native":[58,58,730,1443],"provenance":scenery},
        "status":"Individually authored15-page forest scene, four original actors including complete mounted Fohlen and source Amelia disguise, partial left-tree entry occlusion, actual staggered departures and fixed camera. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"15complete source English pages with actual Amelia name and graphic.",
            "background":"Complete source forest junction including recorded lower meadow and native portrait margins, whole owned foreground tree.",
            "poses":"Original complete Ilias,Fohlen,Amelia,Camille sheets; verified80x80mounted sampling, source-fitted directions and paths.",
            "runtime":"Native source ready for root compilation and staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],"camera_target":[378,626],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":2395,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,730,1443],
        "projection":projection,"generation_report":generation},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence":"build/release/beta/r55/scene-7700401-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700401-actor-source.json",
        "movement_evidence":"Temporary/story-scene-planning/7700401-entrance-exit-contact.jpg",
        "foreground_evidence":"build/release/beta/r55/scene-7700401-tree-ownership.json",
        "music_evidence":"build/release/beta/r55/scene-7700401-music-source.json","dialogue_pages":15,
        "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_locked_off_path(value):
    """Actual two-state soldier aftermath and the blocked lava-side passage."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700308"
    lines = [
        (2180.125,"Zoldaad Soldier","D-damn it... Shine...you damn traitor..."),
        (2184.125,"Zoldaad Soldier","Even so...it's too late, heh. You will perish here, along with Shera...*cough*"),
        (2188.375,"Ozetta","...What's that supposed to mean?"),
        (2191.5,"Riley","Who knows? Maybe he was just being a sore loser."),
        (2195.125,"Shera","What was that sound...?"),
        (2199.0,"Riley","An explosion! I have a bad feeling about this... Quick, back to the entrance!"),
        (2206.875,"Riley","You've got to be kidding... There's a boulder blocking our path...!"),
        (2210.875,"Ozetta","That explosion...was meant to trap us in the cavern...?"),
        (2216.75,"Shera","Standing here will accomplish nothing... Let's look for another way out."),
        (2219.125,"Amelia","As you wish. Let us split up."),
        (2223.25,"Riley","Wait!"),
        (2225.625,"Riley","Before that, there's something I want to ask you, Amelia."),
        (2228.75,"Amelia","...What is it?"),
        (2231.75,"Riley","Those soldiers called you a traitor. Care to explain that?"),
        (2233.875,"Ozetta","They also called you...Shine..."),
        (2238.875,"Riley","You got to have some kind of explanation for us, right?"),
        (2242.0,"Shera","Amelia...")]
    ids = {"Shera":100003200,"Ozetta":100011300,"Amelia":100003300,"Riley":100011400,"Zoldaad Soldier":200100140}
    dialogue = [{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),
                 "native_teller":name=="Shera","text":text} for t,name,text in lines]
    def xy(x,y,second=False):
        return [round((1044 if second else 58)+x*1.5772),round(58+y*1.5793)]
    previous = next(s for s in value["scenes"] if s["mission_id"]=="7700304")
    textures = json.loads(json.dumps(previous["authored_textures"]))
    objects = json.loads(json.dumps(previous["native"]["objects"]))
    scenery = {"source":"approved_offline_adaptation","approval_date":"2026-12-15",
        "recording":"DcyVjCbLOeQ:2203-2244.375","generation_report":"build/release/beta/r55/scene-7700308-background-generated.json",
        "source_gap":"Same confirmed missing297701map family, prior negative Data dump evidence reused. One deliberate complete blocked-passage generation and one narrow bottom8pxnative edit, no repeated search.",
        "geometry":"Complete672x1393blocked northern boulder passage at1044,58, actual left lava lip and irregular right cliff. Shared source2207->2228terrain shift81.052sourcepixelsNorth,246SIFTinliers, native South camera128. Entire original1385rows remain byte-exactRGBA after native lower8pxedit,0interior mismatches. Twenty-five blank58pxrows cover maxcameraY754+692.5.",
        "coverage":"Actual two views cover approximately647x870nativepixels. Right25pixels and lowernativeportrait continuation are explicitly adapted. Final8pixel lower extension covers the measured portrait fringe without moving terrain or stretching actors.",
        "limits":"Generated boulder/rock/shore textures and contours differ from original pixels. The background is one connected venue; black transition from the earlier chamber is actual source, no continuous traversal or extra tunnel is invented."}
    path = "data/events/art/7700308-blocked-passage-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    json.loads((r.ROOT/scenery["generation_report"]).read_text(encoding="utf8"))
    textures.append({"path":path,"name":"scene_7700308_blocked_passage.png","sha256":digest,"provenance":scenery})
    objects.append({"name":"complete blocked lava-side passage","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1393],"translation":[1044,58],"scale_percent":100,"layer":1}]})
    ground = json.loads((r.ROOT/"build/release/beta/r55/scene-7700308-ground-ownership.json").read_text(encoding="utf8"))
    textures.append({"path":ground["path"],"name":"scene_7700308_fixed_ground.png","sha256":ground["sha256"],"provenance":ground})
    objects.append({"name":"complete fixed rock floor and cliff ownership above molten flow","texture":ground["sha256"],"provenance":ground,
        "parts":[{"rectangle":[0,0,672,1393],"translation":[1044,58],"scale_percent":100,"layer":2}]})
    original = json.loads((r.ROOT/"build/release/beta/r55/scene-7700308-source-figure-ownership.json").read_text(encoding="utf8"))
    lava = json.loads((r.ROOT/"build/release/beta/r55/scene-7700308-lava-ownership.json").read_text(encoding="utf8"))
    actors = [{"event_id":200001,"npc_id":100003200,"xy":xy(150,311),"layer":3},
        {"event_id":200002,"npc_id":100011300,"xy":xy(223,328),"layer":3},
        {"event_id":200003,"npc_id":100003300,"xy":xy(168,273),"layer":3},
        {"event_id":200004,"npc_id":100011400,"xy":xy(113,273),"layer":3},
        {"event_id":200011,"npc_id":100003200,"xy":xy(169,274,True),"layer":3,"initial_visible":False},
        {"event_id":200012,"npc_id":100011300,"xy":xy(223,309,True),"layer":3,"initial_visible":False},
        {"event_id":200013,"npc_id":100003300,"xy":xy(205,236,True),"layer":3,"initial_visible":False},
        {"event_id":200014,"npc_id":100011400,"xy":xy(113,199,True),"layer":3,"initial_visible":False}]
    for ident,name,visible in ((200005,"wounded_soldier",True),(200006,"cynical",True),
                               (200007,"impulsive",True),(200008,"prone_soldier",False)):
        pose = original["poses"][name]
        w,h = pose["dimensions"]
        actors.append({"event_id":ident,"event_kind":0,"xy":pose["native_origin_first_view"],
            "image":{"atlas_id":30000+ident-200000,"name":f"scene_7700308_source_{name}.png",
                "source":pose["path"],"sha256":pose["sha256"],"event_fields":[w,h,0,0,0,0,158],
                "page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,3,int(visible),0).hex(),"page_flags_hex":"00000000"}})
    actors.append({"event_id":200040,"event_kind":0,"xy":[1027,371],
        "image":{"atlas_id":30040,"name":"scene_7700308_lava_flow.png","generated_strip":{"animation":"lava_flow"},
            "sha256":lava["native_strip_sha256"],"event_fields":[184,1130,0,0,0,0,100],
            "page_image_hex":struct.pack(">hh7B",0,0,1,8,6,0,1,1,0).hex(),"page_flags_hex":"00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,626])
    script.music("la104_event_wrongness.acb")
    for ident in (200001,200002,200003,200004,200011,200012,200013,200014):script.face(ident,3)
    script.pause(60)
    script.say(0)
    script.say(1)
    script.visible(200005,False)
    script.visible(200008,True)
    script.pause(20)
    script.camera(378,742,1,wait=False)
    script.pause(116)
    script.face(200004,1)
    script.say(2)
    script.say(3)
    script.camera(379,741)
    script.pause(15)
    script.camera(379,743)
    script.pause(15)
    script.camera(376,740)
    script.face(200004,3)
    script.move(200004,*xy(113,237),2)
    script.face(200004,0)
    script.say(4)
    script.say(5)
    script.face(200004,3)
    script.pause(30)
    script.add(87)
    script.add(14,bytes.fromhex("010000000303"),wait=True)
    for ident in (200001,200002,200003,200004,200006,200007,200008):script.visible(ident,False)
    script.camera(1364,626)
    for ident in (200011,200012,200013,200014):script.visible(ident,True)
    script.add(14,bytes.fromhex("000000000303"),wait=True)
    script.pause(45)
    script.music("la307_dungeon_castle1.acb")
    script.pause(45)
    script.say(6)
    script.say(7)
    script.face(200013,0)
    script.face(200014,0)
    script.say(8)
    script.say(9)
    script.face(200014,1)
    script.face(200011,0)
    script.face(200012,1)
    script.move(200012,*xy(242,309,True),2,wait=False)
    script.face(200012,0)
    script.move(200013,*xy(205,419,True),3,wait=False)
    script.camera(1364,754,1,wait=False)
    script.pause(128)
    script.face(200014,0)
    script.say(10)
    script.say(11,wait=False)
    script.move(200014,*xy(113,309,True),2)
    script.add(1)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15,wait=False)
    script.move(200014,*xy(113,419,True),2)
    script.face(200014,1)
    script.move(200014,*xy(131,419,True),2)
    script.add(1)
    script.say(16)
    script.pause(45)
    width,height = 32,25
    native = {"format_version":1033,"map_resource_id":"297701","room_id":5,"start_position":[5,6,16],
        "dimensions":[width,height],"camera_origin":[58,58],"camera_target":[378,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{
            "source":"DcyVjCbLOeQ:2176.125-2244.375",
            "dialogue":"All17complete original English pages, including exact You got to have phrasing, source ellipses and cough. Normal opcode8, original effective English NPC names and scene-local Shera label. No invented fall dialogue or extra exit/battle content.",
            "first_venue":"Reuse accepted complete7700304cavern without edits. Actual1883->2177registration128inliers, motion below0.14sourcepixels. Actor positions now reflect the battle aftermath: Shera150,311North, Ozetta223,328North, Amelia168,273North, Riley113,270North-pose7; original default animation timing retained, event baseline113,273allows its3pxphase variation. Original four whole58pxsheets unchanged.",
            "source_figures":"Actual native generation fallback was performed independently for both prone thieves and all8soldieractionphases; one whole-action correction still distorted proportions. Parent explicitly accepted complete original recorded figures against actual vacated terrain instead. Original1875actor-freebackground registers to2180with136inliers. Independent complete2Dbody ownership retains every colored pixel, detached belonging hand/cloth/boot parts, whole owned bounds plus4padding. Source RGB unchanged, no row/column/grid/gap partitions. Video compression and source-blended edge RGB remain, alpha is isolated rather than recovered original alpha. Original NPC masters200100140/200102700/200102710remain authoritative identities/tellers.",
            "actual_switch":"Wounded soldier visible at2184.2, already prone at2184.3and remains so. Author exactly this rapid two-state switch after his cough. Rejected eight-phase generated slow-collapse attempts stay factual source history only and are not inserted into the scene. Distinct fallen thieves are already present at scene start and remain until venue fade.",
            "first_camera":"2180->2190terrain movesNorth73.565sourcepixels with271inliers, actual South native camera116at quiet speed1, target378,626to378,742. Riley turnsEast for his sore-loser comment. Actual2192.75/2193/2193.25terrain translations(-0.591,+0.643),(-0.588,-0.654),(+1.234,+1.403)have289/283/277inliers; proven op6camera targets379,741then379,743then376,740preserve these small native jolts and final persistent2pxNWoffset. No guessed shake opcode or explosionSEbinding. Riley then advancesNorth to the measured finalview113,163and turnsSouth for the warning.",
            "transition":"Actual source2201still holds the party, then fades to the different blocked passage. No invented group walk offscreen or continuous follow-camera between venues. The two complete backgrounds are separated horizontally in one authored room; camera switches only under native black transition. Cinema remains enabled, no force-close. Native fade-layer framing still awaits actual runtime comparison.",
            "second_venue":"All four original actors already assembled when the world fades in. Initial native origin1044,58,target1364,626. Source2205->2207and2207->2217fixed1143/756inliers. Initial source Shera169,274North,Ozetta223,309North,Amelia205,236North,Riley113,199North. Riley and Amelia turnSouth for Shera's proposal, before Amelia's agreement.",
            "split_and_questions":"After Amelia9she walksSouth183sourcepixels; Ozetta stepsEast19and turnsSouth, Shera turnsSouth. Camera movesSouth128nativepixels at speed1, source2217->2228translation-81.052with246inliers. Riley Wait10stops at the upper position113,118in the final view. During his next page11he walksSouth110to113,228. Amelia remains205,338South,Ozetta242,228South,Shera168,193South. Only after Ozetta14does Riley approachanother110Souththen18Eastto131,338Eastwhile his page15appears. Final Shera16is delivered with everybody still present; no departure before fade.",
            "lava":"One actual native call supplies all8complete flow faces. Entire2Dalphaownership with fixed mouth pivots, uniform scale, native8phase6tickloop. Full accepted source-specific base is unchanged beneath; a complete fixed rock-floor/cliff ownership graphic above the lava preserves all background RGB,0mismatches, and prevents the slight generated shoreline changes from moving the banks. Fluid is selected by whole connected2Dcolorownership and exterior-contour topology, no row/grid/gap partitions. The hot-band pattern/cycle and lower extension remain adapted, not recovered tile or native effect data.",
            "music":"Preserved Wrongness104at2178/2188/2196scores0.994768/0.935698/0.992303with offsets1.89425/11.89425/19.89425, cue2176.10575. Stop before venue fade. Preserved Castle307at2206/2215/2227/2238scores0.984572/0.966529/0.962526/0.975089with offsets0.34625/9.34625/21.34625/32.34625, cue2205.65375. Original sound banks unchanged, no fabricated matching explosion sound claimed.",
            "termination":"Normal native dialogue and op24/op67/op4/op92completion. No engine changes, tests or runtime pass claimed."}}
    fields = {"actors":[_original_actor(name,id) for name,id in ids.items()]+[
            _original_actor("Cynical Thief",200102700),_original_actor("Impulsive Thief",200102710)],
        "dialogue":dialogue,"authored_textures":textures,"animation_assets":{"lava_flow":lava},"native":native,
        "backdrop":{"texture_name":"scene_7700304_cavern.png","bounds_native":[58,58,1716,1451],"provenance":scenery},
        "status":"Individually authored17-page two-venue aftermath, complete original recorded wounded/prone figures and actual two-state switch, measured source camera jolts and split-party questioning, complete flowing lava beneath fixed shoreline. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"17complete source English pages with exact original names and wording.",
            "background":"Accepted previous cavern reused, distinct whole blocked lava-side passage with complete portrait coverage and exact retained interior.",
            "poses":"Four original whole NPC sheets and source-owned complete enemy figures, measured two-state switch and individual party paths.",
            "runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection = {"canvas_cells":[width,height],"origin_native":[58,58],"camera_origin_native":[58,58],
        "camera_target":[378,626],"venue_origins":[[58,58],[1044,58]],"final_camera_origin":[1044,186],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],
        "reference_seconds":2180,"measured_source_native_viewport_height":1137.096}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,58,1716,1451],
        "projection":projection,"generation_report":scenery["generation_report"]},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence":"build/release/beta/r55/scene-7700308-camera-source.json",
        "shake_evidence":"build/release/beta/r55/scene-7700308-shake-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700308-actor-source.json",
        "source_figure_evidence":"build/release/beta/r55/scene-7700308-source-figure-ownership.json",
        "movement_evidence":"Temporary/story-scene-planning/7700308-movement-contact.jpg",
        "lava_evidence":"build/release/beta/r55/scene-7700308-lava-ownership.json",
        "fixed_shore_evidence":"build/release/beta/r55/scene-7700308-ground-ownership.json",
        "music_evidence":"build/release/beta/r55/scene-7700308-music-source.json","dialogue_pages":17,
        "native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_cavern_depths(value):
    """Recorded gem glint, north camera shift and seven original cavern actors."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700304"
    lines = [
        (1864.625, "Shera", "Thank you Riley. You've helped us find the gem we needed."),
        (1868.375, "Riley", "Don't mention it! I found one too, so let's say both our backs are scratched now."),
        (1874.625, "Riley", "Whew! Look at that luster! Incredible... It's even more beautiful than the rumors say!"),
        (1883.375, "Zoldaad Soldier", "...Crown Prince Shera and his retainers, I presume?"),
        (1887.125, "Ozetta", "What are you lot doing here!? As soldiers of Zoldaad, you should know how sacred this place is!"),
        (1889.625, "Zoldaad Soldier", "Hmph...what a fool."),
        (1894.875, "Cynical Thief", "Look at us. Do we look like we'd be on your side? You've all been abandoned by the prime minister."),
        (1898.0, "Riley", "You've been played, milord."),
        (1900.625, "Amelia", "I will protect you, Prince Shera. Fear not."),
        (1904.625, "Zoldaad Soldier", "...Hm? What are you doing here...?"),
        (1911.5, "Cynical Thief", "This wasn't in the plan. Wasn't Shine supposed to be sent off with those other troops?"),
        (1914.75, "Impulsive Thief", "It doesn't matter! As long as Shine's here, we're set!"),
        (1918.25, "Riley", "Shine...? Amelia, do you know these goons? What's going on here?"),
        (1924.5, "Zoldaad Soldier", "You won't need to know that once you're dead! Leave no one alive!")]
    ids = {"Shera": 100003200, "Riley": 100011400, "Ozetta": 100011300, "Amelia": 100003300,
           "Zoldaad Soldier": 200100140, "Cynical Thief": 200102700, "Impulsive Thief": 200102710}
    dialogue = [{"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]),
                 "native_teller": name in ("Shera", "Cynical Thief", "Impulsive Thief"), "text": text}
                for t, name, text in lines]
    def xy(x, y):
        return [round(58 + x * 1.5772), round(58 + y * 1.5793)]
    path = "data/events/art/7700304-cavern-junction-background.png"
    digest = hashlib.sha256((r.ROOT / path).read_bytes()).hexdigest()
    background_report = "build/release/beta/r55/scene-7700304-background-generated.json"
    json.loads((r.ROOT / background_report).read_text(encoding="utf8"))
    glint = json.loads((r.ROOT / "build/release/beta/r55/scene-7700304-glint-ownership.json").read_text(encoding="utf8"))
    scenery = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "DcyVjCbLOeQ:1857.375-1926.875", "generation_report": background_report,
        "source_evidence": "Confirmed missing 297701 map family, reuse its single negative Data dump search. One actual native generation from the new complete cavern views, no repeated filename search.",
        "geometry": "Complete 672x1385 terrain at native 58,58, landmark fitted to both jagged chamber rims, amber-brown outcrops and narrow north passage. Actual source union is approximately 647x789 native pixels. Rightmost 25 pixels and lower approximately 596 pixels are adapted black void/edge continuation for the native portrait viewport, not claimed recorded terrain.",
        "limits": "Generated rock texture and exact contour details differ from original pixels. No new lava, torches, floor gem, treasure prop, identities or effects are added. Source 1926 retains the cinema panel and does not establish its hidden lower terrain."}
    textures = [{"path": path, "name": "scene_7700304_cavern.png", "sha256": digest, "provenance": scenery}]
    objects = [{"name": "complete source cavern junction", "texture": digest, "provenance": scenery,
                "parts": [{"rectangle": [0, 0, 672, 1385], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}]
    actors = [{"event_id": 200001, "npc_id": 100003200, "xy": xy(150,311), "layer": 3},
        {"event_id": 200002, "npc_id": 100011300, "xy": xy(223,309), "layer": 3},
        {"event_id": 200003, "npc_id": 100003300, "xy": xy(205,383), "layer": 3},
        {"event_id": 200004, "npc_id": 100011400, "xy": xy(113,362), "layer": 3},
        {"event_id": 200005, "npc_id": 200100140, "xy": xy(168,-80), "layer": 3, "initial_visible": False},
        {"event_id": 200006, "npc_id": 200102700, "xy": xy(113,-117), "layer": 3, "initial_visible": False},
        {"event_id": 200007, "npc_id": 200102710, "xy": xy(223,-117), "layer": 3, "initial_visible": False}]
    chest = [round(58+184*1.5772), round(116+310*1.5793)]
    for i in range(8):
        actors.append({"event_id": 200020+i, "event_kind": 0, "xy": [chest[0]-33, chest[1]-33],
            "image": {"atlas_id": 30020+i, "name": f"scene_7700304_gem_glint_{i}.png",
                "generated_frame": {"animation": "gem_glint", "index": i}, "sha256": glint["native_frame_sha256"][i],
                "event_fields": [66,66,0,0,0,0,100], "page_image_hex": struct.pack(">hh7B",0,0,0,1,0,0,4,0,0).hex(),
                "page_flags_hex": "00000000"}})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378,684])
    script.music("la309_dungeon_volcano1.acb")
    for actor, direction in ((200001,0),(200002,2),(200003,2),(200004,1),(200005,0),(200006,0),(200007,0)):
        script.face(actor,direction)
    script.pause(120)
    for i in range(8):
        script.visible(200020+i,True)
        script.pause(4)
        script.visible(200020+i,False)
    script.pause(72)
    script.face(200004,3)
    for i in range(3): script.say(i)
    script.add(87)
    for actor in range(200001,200005): script.face(actor,3)
    script.camera(378,626,1,wait=False)
    for actor, target in ((200006,(113,125)),(200007,(223,125)),(200005,(168,162))):
        script.visible(actor,True)
        script.move(actor,*xy(*target),2,wait=actor==200005)
    script.pause(60)
    script.move(200006,*xy(113,181),2)
    script.say(10)
    script.face(200007,2)
    script.say(11)
    script.face(200007,0)
    script.move(200004,*xy(113,270),2)
    script.say(12)
    script.say(13)
    script.pause(45)
    width,height = 22,24
    native = {"format_version": 1033, "map_resource_id": "297701", "room_id": 4, "start_position": [4,6,17],
        "dimensions": [width,height], "camera_origin": [58,116], "camera_target": [378,684],
        "terrain": [{"xy": [x,y], "layers": [None]*5} for y in range(height) for x in range(width)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": "DcyVjCbLOeQ:1857.375-1926.875",
            "dialogue": "All 14 complete original English pages, normal opcode 8. Exact original NPC masters, source-local Shera, Cynical Thief and Impulsive Thief labels. No fabricated Shine master or additional dialogue.",
            "camera": "Source 1863->1875 fixed, 172 inliers. Source 1863->1883 terrain translates down36.489 source pixels, 127 inliers, so camera moves North58 native pixels at quiet speed1 from378,684to378,626. Source1883->1925 fixed, 289 inliers. Native measured scale1.5772x1.5793 and source-native viewport1137.096 high are retained separately from the640x1385runtime canvas. Twenty-four blank58pxrows cover max684+692.5 and minimum1385.",
            "party": "Opening source Shera150,274South, Ozetta223,273West, Amelia205,346West, Riley113,325East thenNorth. Their final-view coordinates are150,311;223,309;205,383;113,362, matching the58native North camera move without any character translation. Seven full original58pxNPC sheets are retained, no replacement action identities.",
            "entrance": "Soldier200100140 entersSouth at168,162, Cynical200102700at113,125 and Impulsive200102710at223,125. Their37source-pixel stagger and simultaneous South approach are preserved. All four party members turnNorth before the first hostile page. No guessed battle stats or new encounter data.",
            "advances": "Ozetta stepsNorth18sourcepixels to223,291 before challenging them. Amelia advancesNorth92 and West37 to168,291 before her promise. Riley remains113,362 throughout that promise. Impulsive advancesSouth55 to223,180 during the captain's recognition, then Cynical advancesSouth56 to113,181. Impulsive turnsWest for his own line and backSouth. Only after that does Riley advanceNorth92 to113,270 for his question. Final ordinary North/South poses fit the actual source, no invented readiness animation or weapon.",
            "glint": "One targeted Data dump item_get/crystal_get/gem spark search had no usable original. One deliberate actual native generation includes all eight complete phases, whole two-dimensional alpha ownership and original white-core pivots, no row/grid/gap partitions. Eight manually clocked static graphics produce exactly one32tickchest pulse. The66x66canvas preserves the approximately47native-pixel source peak. Original Shera remains visible beneath it. No guessed native effect ID or sound cue.",
            "music": "Preserved309Volcano at1860/1870scores0.995625/0.993506, offsets21.405875/31.405875. It was already playing from1838.594125, so no source-zero restart claim. Stop309 before hostile entrance, preserved304Tower begins before captain's first page:1882/1894/1910/1920scores0.993906/0.995985/0.996659/0.994659with offsets2.07975/14.07975/30.07975/40.07975, cue1879.92025. Original bank bytes untouched.",
            "termination": "All seven remain for the source final fade. Normal op24/op67/op4/op92 completion. No runtime pass, headless test or phone outcome claimed."}}
    fields = {"actors": [_original_actor(name,npc) for name,npc in ids.items()], "dialogue": dialogue,
        "authored_textures": textures, "animation_assets": {"gem_glint": glint},
        "backdrop": {"texture_name": "scene_7700304_cavern.png", "bounds_native": [58,58,730,1443], "provenance": scenery}, "native": native,
        "status": "Individually authored14-page cavern confrontation, seven original actors, measured North camera shift and advances, one complete source-specific chest glint. Compilation, staging and playback pending.",
        "authoring_progress": {"dialogue": "All14source English pages and exact local thief labels.",
            "background": "Complete source-specific cavern with native portrait coverage and factual unrecorded margins.",
            "poses": "Seven original whole NPC sheets, observed staggered entrance and exact individual advances.",
            "runtime": "Native source ready for root compilation and staging. Completed-set testing pending."}}
    projection = {"canvas_cells": [width,height], "origin_native": [58,58], "camera_origin_native": [58,116],
        "camera_target": [378,684], "final_camera_origin": [58,58], "native_grid": [[1.5772,0,0],[1.5793,0,0]],
        "source_viewport": [5,0,613,1080], "normalized_viewport": [410,720], "reference_seconds": 1883.375,
        "measured_source_native_viewport_height": 1137.096}
    r.work_report(mission).write_text(json.dumps({"scene": mission, "background_source": {"bounds_native": [58,58,730,1443],
        "projection": projection, "generation_report": background_report},
        "geometry": dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),
        "camera_evidence": "build/release/beta/r55/scene-7700304-camera-source.json",
        "actor_evidence": "build/release/beta/r55/scene-7700304-actor-source.json",
        "movement_evidence": "Temporary/story-scene-planning/7700304-full-movement-contact.jpg",
        "glint_evidence": "build/release/beta/r55/scene-7700304-glint-ownership.json",
        "music_evidence": "build/release/beta/r55/scene-7700304-music-source.json", "dialogue_pages": 14,
        "native_commands": len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"]==mission).update(fields)
        r.save_source(current)
    return True


def native_ore_hunter(value):
    """Daylight tavern, source door arrivals and Riley's offscreen right return."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission="7700301"
    lines=[
        (1568.375,"Riley","Huh? Who are you guys?"),
        (1572.0,"Amelia","This is Prince Shera, next in line to the throne of Zoldaad, and we are his retainers."),
        (1578.0,"Ozetta","If you are the scholar we seek, then surely you have received the prime minister's instructions, yes?"),
        (1582.25,"Riley","Ah...you're talking about that idiotic request to enter some dangerous cavern."),
        (1587.0,"Riley","I'm even more astounded to see the boy in person. You're telling me this brat's the next emperor?"),
        (1591.375,"Ozetta","Hold your tongue before I cut it off!"),
        (1595.875,"Riley","A greenhorn of a guard, a very young-looking maid, and an adventurer like me to top it all off."),
        (1601.25,"Riley","Would a real emperor set out to explore the cavern with such a motley crew?"),
        (1604.875,"Amelia","Only the royal family of Zoldaad and related parties may enter the cavern."),
        (1607.125,"Amelia","Prince Shera is the true and rightful lord, as he will prove by overcoming this trial. Come with us and see for yourself."),
        (1615.0,"Riley","And milord, what's your take on all this?"),
        (1619.875,"Riley","As she said, only emperors and their cronies have ever been inside the cavern, so there isn't a map of the place."),
        (1624.5,"Riley","Even I've only ever heard half-baked stories about it from an old miner friend of mine."),
        (1629.0,"Riley","It's a dangerous enterprise, and you may very well lose your life in there. Are you really prepared to take that risk?"),
        (1633.875,"Shera","Once I become the emperor of Zoldaad, I want to create a country where people can live in peace. That thought is always on my mind."),
        (1638.125,"Shera","To that end, I will enter the cavern, no matter how wrought with danger it may be. That is my answer."),
        (1641.125,"Riley","...Hmph. In that case, I have one condition."),
        (1644.875,"Riley","Any gems I find inside the cavern belong to me, deal?"),
        (1650.625,"Ozetta","What nerve! That cavern and everything within is the property of the emperor of Zoldaad! And, you're asking to take its gems!?"),
        (1653.25,"Riley","Well, I'm asking the owner directly, aren't I?"),
        (1657.625,"Ozetta","Ugh... Prince Shera, we are wasting our time with this fool! Let us make haste at once!"),
        (1663.5,"Riley","Come on, it's just for my personal collection. If the gems ever get sold or used for nefarious purposes, you can toss me in a dungeon, promise."),
        (1667.0,"Shera","Very well. I accept your conditions."),
        (1668.125,"Ozetta","My Lord!?"),
        (1670.75,"Shera","We need this man's help to retrieve the gem."),
        (1675.875,"Shera","And, should my status or pride as emperor get in the way of that, I would gladly abandon them."),
        (1680.375,"Ozetta","Prince Shera...I did not know you had given the matter such deep thought..."),
        (1684.125,"Riley","Well, well, aren't you the big-headed one? I like that."),
        (1694.25,"Riley","I can smell the adventure waiting for us already. Come on, and try to keep up.")]
    ids={"Riley":100011400,"Shera":100003200,"Ozetta":100011300,"Amelia":100003300}
    dialogue=[{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),"native_teller":name=="Shera","text":text} for t,name,text in lines]
    def xy(x,y):
        return [round(58+x*1.5772),round(249+y*1.5793)]
    def early_xy(x,y):
        return [round(58+x*1.5772),round(162+y*1.5793)]
    path="data/events/art/7700301-tavern-day-background.png"
    digest=hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    report="build/release/beta/r55/scene-7700301-window-generated.json"
    json.loads((r.ROOT/report).read_text(encoding="utf8"))
    scenery={"source":"approved_offline_adaptation","approval_date":"2026-12-15","recording":"DcyVjCbLOeQ:1554.25-1697.25","generation_report":report,
        "reuse":"Same complete accepted7700101tavern geometry,60stable original source landmarks. One actual native image edit opens the complete rear window for the actual daylight garden view and tied green curtains. All892185pixels outside that window retain exact RGBA,0mismatches. Earlier canonical night art remains unchanged.",
        "geometry":"Whole accepted672x1385background is placed at58,232in this new room. The entire source scene, actors and cameras share a174native-pixel world translation to retain the recorded north opening and south pan within the authored canvas. No source-relative interior landmark or NPC position moves, no fringe is hidden by a shifted interior.",
        "limits":"Previously documented generated furniture, plank, crate and rug contour differences remain. The new window view is generated, not recovered original pixels. No independent window light cycle or whole-floor relighting is invented."}
    textures=[{"path":path,"name":"scene_7700301_day_tavern.png","sha256":digest,"provenance":scenery}]
    objects=[{"name":"complete accepted tavern with source daylight window","texture":digest,"provenance":scenery,
        "parts":[{"rectangle":[0,0,672,1385],"translation":[58,232],"scale_percent":100,"layer":1}]}]
    light_path="data/events/art/7700301-doorway-light.png"
    light_hash=hashlib.sha256((r.ROOT/light_path).read_bytes()).hexdigest()
    json.loads((r.ROOT/"build/release/beta/r55/scene-7700301-doorway-light-generated.json").read_text(encoding="utf8"))
    light_mouth=xy(200,594)
    actors=[{"event_id":200001,"npc_id":100011400,"xy":xy(168,229),"layer":3},
        {"event_id":200002,"npc_id":100003200,"xy":xy(169,530),"layer":3,"initial_visible":False},
        {"event_id":200003,"npc_id":100011300,"xy":xy(168,530),"layer":3,"initial_visible":False},
        {"event_id":200004,"npc_id":100003300,"xy":xy(168,530),"layer":3,"initial_visible":False},
        {"event_id":200005,"npc_id":200102000,"xy":early_xy(279,202),"layer":3},
        {"event_id":200006,"npc_id":200101010,"xy":xy(303,530),"layer":3},
        {"event_id":200007,"event_kind":0,"xy":[light_mouth[0]-64,light_mouth[1]-20],
            "image":{"atlas_id":30007,"name":"scene_7700301_doorway_light.png","source":light_path,"sha256":light_hash,
                "event_fields":[128,112,0,0,0,0,100],"page_image_hex":struct.pack(">hh7B",0,0,0,1,0,0,2,1,0).hex(),"page_flags_hex":"00000000"}}]
    script=r.SceneScript(cinema_continuous=True)
    script.initialize([378,730])
    script.window(False,force=True)
    script.music("la203_town_porttown.acb")
    script.face(200001,1)
    script.face(200002,3)
    script.face(200003,3)
    script.face(200004,1)
    script.face(200005,0)
    script.face(200006,1)
    script.pause(90)
    script.camera(378,817,1,wait=False)
    script.move(200005,*xy(279,162),2,wait=False)
    script.pause(87)
    script.pause(150)
    script.visible(200004,True)
    script.pause(30)
    script.face(200004,3)
    script.move(200004,*xy(168,328),2,wait=False)
    script.pause(106)
    script.visible(200003,True)
    script.move(200003,*xy(168,328),2,wait=False)
    script.pause(54)
    script.face(200004,2)
    script.move(200004,*xy(131,328),2,wait=False)
    script.pause(13)
    script.visible(200002,True)
    script.move(200002,*xy(169,384),2,wait=False)
    script.pause(93)
    script.face(200004,3)
    script.face(200003,1)
    script.move(200003,*xy(205,328),2)
    script.face(200003,3)
    script.face(200001,0)
    script.window(True)
    script.say(0)
    script.say(1)
    script.move(200005,*xy(279,144),2)
    script.face(200005,1)
    script.move(200005,*xy(430,144),2,wait=False)
    script.say(2)
    script.face(200001,1)
    for i in range(3,10):script.say(i)
    script.face(200001,0)
    for i in range(10,18):script.say(i)
    script.move(200003,*xy(205,236),3)
    script.face(200003,2)
    script.say(18)
    script.say(19)
    script.face(200003,1)
    script.move(200003,*xy(242,236),2)
    script.face(200003,0)
    script.say(20)
    script.say(21)
    script.say(22)
    script.face(200003,2)
    script.say(23)
    script.move(200002,*xy(169,311),2)
    script.face(200002,1)
    script.face(200004,1)
    script.say(24)
    script.say(25)
    script.move(200003,*xy(205,309),2)
    script.say(26)
    script.face(200002,3)
    script.face(200003,3)
    script.face(200004,3)
    script.say(27)
    script.window(False)
    script.face(200001,0)
    script.move(200001,*xy(168,266),2)
    script.face(200001,1)
    script.move(200001,*xy(430,266),2)
    script.pause(30)
    script.face(200001,0)
    script.move(200001,*xy(430,291),2)
    script.face(200001,2)
    script.move(200001,*xy(260,291),2)
    script.face(200002,1)
    script.face(200003,1)
    script.face(200004,1)
    script.move(200003,*xy(205,328),2)
    script.face(200003,1)
    script.say(28)
    script.pause(45)
    width,height=22,27
    native={"format_version":1033,"map_resource_id":"297701","room_id":3,"start_position":[3,6,19],"dimensions":[width,height],
        "camera_origin":[58,162],"camera_target":[378,730],"terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(height) for x in range(width)],
        "objects":objects,"actors":actors,**script.finish(),"provenance":{"source":"DcyVjCbLOeQ:1554.25-1697.25",
            "dialogue":"29 complete original English pages. Preserve the source's wrought with danger, exact personal-collection condition and no invented final departure dialogue. Original Riley, Ozetta and Amelia English NPC names plus scene-local Shera label.",
            "camera":"Same tavern as7700101, source81.0->1568.375has60inliers and -10.6861sourceY. Actual1556->1568has99inliers and -55.1176sourceY, native87South, not a guessed73pixelpan. Quiet camera speed1from378,730to378,817. Later1568->1685/1695has342/309stable inliers, no final follow-pan. World translation174nativepixels applies equally to all art, actors, camera and fixed doorway light;27blank58pxrows cover maximum817+692.5portrait half-height.",
            "interior":"One narrow native window edit preserves892185outside-window RGBA pixels exactly. Same floor, bar, tables, stools, crates and entrance geometry retained. Daylight garden, blue-gray barrel, red-flower pot and tied green curtains are the only background changes. Source-derived light is a separate whole static cone, not a new room or relit floor.",
            "doorway":"Steady pale gray-white cone already exists at1556before Amelia appears and remainsat1560/1564. One targeted Data dump object check was negative and parent has no proven native payload. One deliberate complete-object generation supplies the static128x112light, upper mouth at source200,594in final view, under NPC layer3at native layer2. No invented player warp, pulse, effect type or alpha opcode.",
            "arrivals":"Six original NPC masters: Riley100011400, Shera100003200, Ozetta100011300, Amelia100003300, bartender200102000and blond Man200101010. Amelia first appearsEastat the door168,530, verified1560error31.11, then walksNorthandWestto131,328. Ozetta and Shera follow through that SAME door column, source1564positions168,425and168,510, errors14.43/23.03. They finish205,328Northand169,384North, while Amelia131,328Northand Riley168,229South. Authored timing follows the actual stagger and native speed2, not the recorder's reading dwell.",
            "civilians":"The blond patron is stationaryEastat303,530, errors14.50/14.30. Initial1556position303,585is exactly the camera displacement, not an invented walking route; after dialogue starts the cinema panel hides him. Bartender initially279,202in opening view moves15sourcepixelsSouth while the camera pans, reaching279,162in the final view. After Amelia's introduction, he backsNorthwhile stillSouth-facing to279,144, exact1573error14.12, then turnsEast and walksright, source1574at319,144,error23.20. He remains offscreen after this one observed departure, no autonomous loop guessed.",
            "discussion":"Riley turnsEast away from the group for his initial disrespect and turnsSouth again to ask Shera's opinion. Ozetta advances92sourcepixelsNorth for Whatnerve, verified1650.625at205,236West,error14.74, then37Eastto242,236andSouthto address Shera. Shera advances73North to169,311and turnsEast as Amelia turnsEast. After Shera's explanation, Ozetta returnsWest/Southto205,309, source1680.375Westerror15.17, and all three turnNorth for Riley's quip.",
            "ending":"Actual scene differs from the old plan: no assembled party exits before the fade. Riley walksSouththenEastoff the right edge, briefly changes his offscreen row and returnsWestto260,291; direct1692/1694.25Westpose8errors14.58/14.58prove the held final position. Native route uses the observed intermediate1685at217,266and entire offscreen-right return, without inventing its purpose. Ozetta settles19sourcepixelsSouthto205,328, and all three visitors faceEast toward him for the last invitation. Final group remains visible through the source fade.",
            "music":"Preserved Port Town203,la203_town_porttown.acb. Source1558/1600/1660/1690correlations0.98847/0.99335/0.94317/0.94952, offsets3.691625/45.691625/35.512125/65.512125with actual70.1795secondloop. Bank bytes unchanged.",
            "termination":"Normal native opcode8dialogue and op24/op67/op4/op92completion, cinema remainsopen during Riley's route as confirmed source1690. No engine changes, generated stand-in NPCs or runtime pass claimed."}}
    fields={"actors":[_original_actor(name,id) for name,id in ids.items()]+[_original_actor("Man at Bar",200102000),_original_actor("Man",200101010)],
        "dialogue":dialogue,"authored_textures":textures,"backdrop":{"texture_name":"scene_7700301_day_tavern.png","bounds_native":[58,232,730,1617],"provenance":scenery},"native":native,
        "status":"Individually authored29-page daylight tavern scene, preserved accepted interior, measured opening pan and doorway arrivals, two original civilians, Ozetta's confrontation and Riley's actual offscreen-right return. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"29 complete source English pages, actual final invitation before the held group fade.","background":"Accepted complete tavern reused, exact outside-window pixels retained, native portrait canvas and steady source doorway cone.","poses":"Six original complete NPC sheets with measured faces, civilian behavior and staggered doorway paths; no invented NPC masters or party exit.","runtime":"Native source ready for root compilation and cumulative staging. Completed-set headless and phone outcomes pending."}}
    projection={"canvas_cells":[width,height],"origin_native":[58,232],"camera_origin_native":[58,162],"camera_target":[378,730],"final_camera_origin":[58,249],
        "native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"reference_seconds":1568.375,"measured_source_native_viewport_height":1137.096,"world_translation_from_prior_tavern":[0,174]}
    r.work_report(mission).write_text(json.dumps({"scene":mission,"background_source":{"bounds_native":[58,232,730,1617],"projection":projection,"generation_report":report},
        "geometry":dict(projection,observed_cells=native["terrain"],objects=objects,recorded_background_texture=digest),"camera_evidence":"build/release/beta/r55/scene-7700301-camera-source.json",
        "actor_evidence":"build/release/beta/r55/scene-7700301-actor-source.json","movement_evidence":"Temporary/story-scene-planning/7700301-movement-contact.jpg",
        "doorway_light":"build/release/beta/r55/scene-7700301-doorway-light-generated.json","music_evidence":"build/release/beta/r55/scene-7700301-music-source.json",
        "dialogue_pages":29,"native_commands":len(script.commands)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding="utf8"))
        scene=next(s for s in current["scenes"] if s["mission_id"]==mission)
        scene.update(fields)
        r.save_source(current)
    return True

def native_as_an_emperor(value):
    """Three surviving scripts, the actual ruse, memory and palace confrontation."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700701"
    lines = [
        (4868.0,"Prime Minister Madal","Good work, Shine. Now Zoldaad will be mine..."),
        (4874.5,"Prime Minister Madal","Fear not, little prince. I will rule as emperor in your place."),
        (4882.625,"Prime Minister Madal","The foolish people of this nation will rally when I remind them you would not have wanted us to mourn your death, but to overcome our loss in order to grow stronger!"),
        (4885.75,"Prime Minister Madal","Heh. Hehehe... Bwahahahah!!!"),
        (4893.625,"Shera","So, you've finally shown your true colors."),
        (4898.125,"Prime Minister Madal","Wh-what!? How are you still alive!? Shine stabbed you! Shine! What is the meaning of this!? What is going on!?"),
        (4905.375,"Emilia","My apologies, sir."),
        (4908.125,"Emilia","I'm afraid the knife is a toy and the blood is fake. People are so easily fooled when you show them exactly what they want to see."),
        (4914.0,"Prime Minister Madal","N-no... You've been working against me!?"),
        (4927.875,"Shera","I have known for some time that the prime minister and his entourage do not look upon me favorably."),
        (4932.125,"Shera","But instead of any overt conflict, all our battles have taken place under a veneer of civility thus far."),
        (4936.5,"Amelia","However, when they learned that Prince Shera was leaving the castle, they finally made their move."),
        (4938.0,"Amelia","After sending the raid unit on a wild rukh chase, they planned to turn the cavern into the prince's grave."),
        (4946.5,"Shera","So, we thought of a way to turn the tables against them."),
        (4951.125,"Emilia","If their plan failed outright, they'd resort to more extreme measures. And, that's where we'll get them."),
        (4955.375,"Riley","I get the picture now. You might not look like it, but you've got cannonballs of steel, milord."),
        (4957.875,"Ilias","But, are you sure it'll work? The prime minister won't be fooled so easily..."),
        (4964.875,"Amelia","We've seen nothing but success so far. Madal trusts Emilia because he believes he's dealing with me."),
        (4974.75,"Emilia","I relay any intel from Amelia directly to him, but it probably never even occurred to him that we could be twins."),
        (4979.375,"Emilia","Amelia protects Prince Shera, while I deceive the prime minister. That's the power of twins for you!"),
        (4983.375,"Shera","I have only one objective remaining. I must get Madal to confess his misdeeds to me."),
        (4986.5,"Ozetta","So, you require the prime minister to incriminate himself."),
        (4991.125,"Riley","I get the plan. But, what about running the country? You're taking on the prime minister, you know?"),
        (4994.75,"Amelia","All they have done is exploit the populace and grow fat on taxes."),
        (4995.875,"Amelia","Removing them would not affect the administration in any way. In fact, it would be for the better of the nation."),
        (5002.5,"Shera","The people have suffered too much because of my powerlessness. I intend to take responsibility for that."),
        (5009.125,"Riley","So, you're going to be paying their tab for all the bad deeds they've racked up? That's a really lousy deal."),
        (5015.875,"Shera","But with this plan, I shall expose the prime minister and nobles' plot against me, and remove them from power once and for all."),
        (5019.5,"Shera","Should my plan succeed and we snuff out the corruption, it will surely usher in a new future for Zoldaad."),
        (5023.5,"Shera","A future where the people have a voice in deciding the future of the country..."),
        (5025.875,"Fohlen","So, all that's left is the final act..."),
        (5032.0,"Camille","I know this sounds rude,  but you've really grown up, Prince Shera. You're far more mature than I thought."),
        (5035.0,"Shera","No, it is only thanks to you all that I made it this far."),
        (5038.0,"Shera","But even so, what happens next is a complete gamble."),
        (5041.625,"Shera","With only Amelia, Emilia, and myself, there are parts of the plan that cannot be fully assured."),
        (5044.625,"Shera","So, I ask you all once more. Will you lend me your aid?"),
        (5049.75,"Riley","You didn't even need to ask! As they say, there's no getting off this train we're on, milord!"),
        (5053.5,"Fohlen","You don't need our approval, Prince Shera. This unit is yours to command."),
        (5056.625,"Ozetta","I may not be capable of much, but I stand with you, Prince Shera!"),
        (5059.625,"Shera","Thank you. I'm... I'm truly grateful."),
        (5064.375,"Emilia","Now that we've got that figured out, let's talk about the plan."),
        (5067.625,"Emilia",'I call it "A Tale of Two Emperors!"'),
        (5078.875,"Shera","Accept your loss, Madal."),
        (5082.875,"Prime Minister Madal","Th-this can't be... Why have you betrayed me, Shine!? I gave you all the money you asked for!"),
        (5088.125,"Emilia","I found a more lucrative benefactor. Your money was no longer necessary. Isn't that right, Amelia?"),
        (5098.875,"Amelia","I would do anything to protect Prince Shera. A little money is nothing in exchange for his safety."),
        (5105.25,"Prime Minister Madal","You look like... No! Are you telling me that it was you back in the cave!?"),
        (5112.125,"Prime Minister Madal","B-but that explosion still has the castle in disarray! I can still kill Shera!"),
        (5116.375,"Ozetta","I wouldn't bet on that if I were you. Your would-be bombers have been apprehended."),
        (5124.625,"Prime Minister Madal","What!?"),
        (5130.0,"Emilia","What did you expect? I told them all about your little plan.Every. Single. Bit."),
        (5134.375,"Prime Minister Madal","Then what was that blast I heard!? You can't tell me there was no explosion!"),
        (5139.625,"Prime Minister Madal","The Magitek Armor Division should be making the castle's evacuation a priority..."),
        (5143.75,"Riley","Oh, you mean the sound from this noisemaker of mine?"),
        (5152.0,"Riley","I can have it make a different sound if you prefer something other than an explosion."),
        (5155.25,"Prime Minister Madal","I-it can't be... How could a little fool like you...get the better of me?"),
        (5158.875,"Prime Minister Madal","Curse you... Curse you all!!!"),
        (5163.5,"Prime Minister Madal","Soldiers! It's time! Protect me!"),
        (5180.5,"Shera","Prime Minister Madal. I give you one last chance."),
        (5185.5,"Shera","Will you renounce your actions against me and admit to your crimes? You will still have a place at my side if you do."),
        (5189.875,"Prime Minister Madal","It's too late for that! After I kill you, I will be emperor!"),
        (5192.75,"Shera","How unfortunate..."),
        (5197.375,"Shera","Then you leave me no choice! As emperor, it is my duty to protect Zoldaad from its enemies!")]
    ids = {"Shera":100003210,"Prime Minister Madal":100011600,"Emilia":100003310,"Amelia":100003300,
        "Ozetta":100011300,"Riley":100011400,"Fohlen":100004500,"Ilias":100004600,"Camille":100004700}
    dialogue = [{"evidence_seconds":t,"display_name":name,"native_teller":True,"actor_npc_id":str(ids[name]),"text":text} for t,name,text in lines]
    def castle_xy(x,y): return [round(633+x*1.5772),round(829+y*1.5793)]
    def forest_xy(x,y): return [round(368+x*1.5772),round(58+y*1.5793)]
    def npc(ident,master,point,visible=True):
        return {"event_id":ident,"npc_id":master,"xy":point,"layer":3,"initial_visible":visible}
    def static(ident,name,path,point,dimensions,uv=(0,0),display=186,visible=False,layer=3):
        return {"event_id":ident,"event_kind":0,"xy":point,"image":{"atlas_id":30000+ident-200000,
            "name":name,"source":path,"sha256":hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest(),
            "event_fields":[*dimensions,0,0,0,0,display],
            "page_image_hex":struct.pack(">hh7B",*uv,0,1,0,0,layer,int(visible),0).hex(),"page_flags_hex":"00000000"}}
    original = "data/client/files/common_lang/sd/map/42/Ver17_142010300.cpk"
    existing = {"resource_id":"242103","cpk":original,"format_version":1045,"sha256":hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()}
    prone = "data/events/art/7700701-original-shera-special-sheet.png"
    knife = "data/events/art/7700701-original-knife-sheet.png"
    actors = [npc(200001,100003210,castle_xy(99,228),False),npc(200002,100011600,castle_xy(430,247)),
        npc(200003,100003300,castle_xy(172,228),False),
        static(200010,"scene_7700701_original_prone.png",prone,castle_xy(99,229),(58,58),(58,58),visible=True),
        static(200011,"scene_7700701_original_knife.png",knife,castle_xy(172,228),(58,58),(116,58),visible=True)]
    opening = r.SceneScript(cinema_continuous=True)
    opening.initialize([953,1397]);opening.music("la104_event_wrongness.acb")
    opening.face(200002,2);opening.move(200002,*castle_xy(224,247),2)
    opening.say(0);opening.move(200002,*castle_xy(150,247),2)
    opening.face(200002,0);opening.move(200002,*castle_xy(150,339),2,wait=False);opening.say(1)
    opening.say(2);opening.say(3)
    opening.visible(200010,False);opening.visible(200001,True);opening.face(200001,2)
    opening.pause(45);opening.face(200001,0);opening.say(4)
    opening.music("la317_dungeon_ruins1.acb");opening.face(200002,3);opening.say(5)
    opening.visible(200011,False);opening.visible(200003,True);opening.face(200003,0)
    opening.say(6);opening.say(7);opening.say(8)
    opening.window(False,force=True,wait=True);opening.add(14,bytes.fromhex("01ffffff0303"),wait=True)
    opening.add(87);opening.add(119,struct.pack(">4i",1,15,11,10))
    previous = next(x for x in value["scenes"] if x["mission_id"]=="7700607")
    textures = json.loads(json.dumps(previous["authored_textures"]))
    forest_objects = json.loads(json.dumps(previous["native"]["objects"]))
    fa = [npc(200001,100003210,forest_xy(95,250)),npc(200002,100011300,forest_xy(169,320)),
        npc(200003,100003300,forest_xy(138,210)),npc(200004,100011400,forest_xy(119,314)),
        npc(200005,100004500,forest_xy(260,210)),npc(200006,100003310,forest_xy(187,210)),
        npc(200007,100004600,forest_xy(260,278)),npc(200008,100004700,forest_xy(230,314))]
    fa[4]["event_fields"]=[80,80,23,52,58,58,186]
    vignette="data/events/art/7700701-memory-vignette.png"
    fa.append(static(200020,"scene_7700701_memory_haze.png",vignette,[368,58],(640,747),display=100,visible=True,layer=5))
    memory = r.SceneScript(cinema_continuous=True);memory.initialize([688,626]);memory.music("la305_dungeon_grass1.acb")
    directions={200001:1,200002:3,200003:0,200004:3,200005:2,200006:0,200007:2,200008:2}
    for ident,d in directions.items():memory.face(ident,d)
    memory.add(14,bytes.fromhex("00ffffff0303"),wait=True)
    # Complete actual page-facing states, independently fitted from the recording.
    south_shera={15,21,22,23,24,27,28,29,36,38}
    north_ilias={14,18,19};north_camille={14,16,17,18,19,40,41}
    for index in range(9,42):
        faces={200001:0 if index in south_shera else 1,200004:1 if index in (16,31) else 3,
            200007:3 if index in north_ilias else 2,200008:3 if index in north_camille else 2}
        for ident,d in faces.items():
            if directions[ident]!=d:memory.face(ident,d);directions[ident]=d
        if index==37:memory.face(200005,2);memory.move(200005,*forest_xy(242,210),2)
        if index==40:memory.face(200006,0);memory.move(200006,*forest_xy(187,228),2)
        if index==41:memory.face(200006,2)
        memory.say(index)
    memory.window(False,force=True,wait=True);memory.add(14,bytes.fromhex("01ffffff0303"),wait=True)
    memory.add(87);memory.add(119,struct.pack(">4i",2,0,16,24))
    forest = {"format_version":1033,"script_binding":["397700702","770070201",11],"map_resource_id":"297701",
        "room_id":15,"start_position":[15,11,10],"dimensions":[22,24],"camera_origin":[368,58],"camera_target":[688,626],
        "terrain":[{"xy":[x,y],"layers":[None]*5} for y in range(24) for x in range(22)],"objects":forest_objects,
        "actors":fa,"commands":memory.commands,"label_command_indices":[],"handoff_command_index":len(memory.commands)-1,
        "provenance":{"source":"approved_offline_adaptation","approval_date":"2026-12-15",
            "recording":"DcyVjCbLOeQ:4921.704875-5069","terrain":"Reuse complete accepted7700607panorama and four full foreground trees unchanged. Native camera688,626, source registration20.95px East from prior0608 view,33native,276-296inliers. Room15 is new authored room in confirmed missing297701 family.",
            "cast":"Eight original whole NPC sheets. Source actually uses EmperorShera3210 even in this memory, directly compared against rejected3200. Fohlen80x80 preserves other collision/display/timing fields. Only FohlenWest18 and EmiliaSouth18 translate, exact per-page source-facing states retained.",
            "memory_effect":"One native CLI whole persistent white edge haze generation, canonical640x747 at368,58layer5, transparent center and source white borders below cinema40. Full white entry/exit cuts use proven op14, haze does not substitute for terrain.",
            "handoff":"Original702version11, progress2 to original703version11, original242103room0. Exact original IDs and native normal dialogue retained."}}
    anim={}
    ownership={}
    for key,name in (("officer","officer-north"),("bombers","captured-bombers")):
        ownership[key]=json.loads((r.ROOT/f"build/release/beta/r55/scene-7700701-{name}-ownership.json").read_text(encoding="utf8"))
        anim[key]=ownership[key]["asset"]
    ra=[npc(200001,100003210,castle_xy(99,228)),npc(200002,100011600,castle_xy(150,339)),
        npc(200003,100003300,castle_xy(172,228)),npc(200004,100003300,castle_xy(430,228)),
        npc(200005,100011300,castle_xy(430,283)),npc(200006,100011400,castle_xy(-75,320))]
    def generated(ident,key,point,walk,visible=False):
        asset=anim[key];inds=[0,1,2,3] if walk else [4]
        return {"event_id":ident,"event_kind":0,"xy":[point[0]-asset["target_pivot"][0],point[1]-asset["target_pivot"][1]],
            "image":{"atlas_id":30000+ident-200000,"name":f"scene_7700701_{key}_{'walk' if walk else 'hold'}.png",
                "generated_strip":{"animation":key,"frame_indices":inds,"direction_rows":4},
                "sha256":ownership[key]["native_strip_hashes"]["walk" if walk else "hold"],
                "event_fields":[*asset["frame_size"],0,0,0,0,100],
                "page_image_hex":struct.pack(">hh7B",0,0,int(walk),4 if walk else 1,8 if walk else 0,0,3,int(visible),0).hex(),"page_flags_hex":"00000000"}}
    ra.extend([generated(200020,"bombers",castle_xy(430,362),True),generated(200021,"bombers",castle_xy(350,362),False),
        generated(200022,"officer",castle_xy(202,564),True),generated(200023,"officer",castle_xy(202,454),False)])
    guard_points=[(58,412),(95,431),(132,412),(205,412),(242,431),(279,412)]
    ra += [npc(200030+i,200100140,castle_xy(x,y+110)) for i,(x,y) in enumerate(guard_points)]
    final=r.SceneScript(cinema_continuous=True);final.initialize([953,1397]);final.music("la317_dungeon_ruins1.acb")
    for ident,d in ((200001,0),(200002,3),(200003,0),(200004,0),(200005,2),(200006,1)):
        final.face(ident,d)
    for i in range(6):final.face(200030+i,3)
    final.add(14,bytes.fromhex("00ffffff0303"),wait=True)
    final.say(42);final.move(200002,*castle_xy(150,320),2);final.face(200002,3);final.say(43)
    final.face(200003,3);final.say(44)
    final.face(200004,2);final.move(200004,*castle_xy(217,228),2);final.face(200004,0);final.face(200003,0);final.say(45)
    final.face(200001,1);final.face(200002,3);final.move(200002,*castle_xy(150,302),2)
    final.move(200002,*castle_xy(205,302),2);final.face(200002,3);final.say(46)
    final.move(200002,*castle_xy(205,320),2);final.face(200002,3);final.say(47);final.say(48)
    final.face(200002,1);final.face(200005,2);final.visible(200020,True);final.face(200020,2)
    final.move(200005,*castle_xy(279,283),2,wait=False)
    a=anim["bombers"];dest=castle_xy(350,362)
    final.move(200020,dest[0]-a["target_pivot"][0],dest[1]-a["target_pivot"][1],1)
    final.visible(200020,False);final.visible(200021,True)
    final.say(49);final.say(50);final.face(200002,3);final.say(51)
    final.face(200006,1);final.move(200006,*castle_xy(58,320),2);final.face(200002,2);final.say(52);final.say(53)
    final.add(16,struct.pack(">i",380));final.pause(387);final.say(54)
    final.face(200001,0);final.face(200002,2);final.move(200002,*castle_xy(168,320),2);final.say(55)
    final.face(200002,3);final.say(56);final.move(200002,*castle_xy(168,357),2);final.face(200002,3);final.say(57)
    # The established opcode7 default preserves explicit facing while translating.
    final.move(200002,*castle_xy(168,467),2,wait=False,auto_face=False);final.pause(87);final.add(1)
    final.music("la304_dungeon_tower1.acb")
    final.visible(200022,True);final.face(200022,3)
    a=anim["officer"];dest=castle_xy(202,454)
    final.move(200022,dest[0]-a["target_pivot"][0],dest[1]-a["target_pivot"][1],2,wait=False)
    for i,(x,y) in enumerate(guard_points):final.move(200030+i,*castle_xy(x,y),2,wait=False)
    final.pause(45)
    # Measured source camera1397 at5168,1502 at5170,1542 at5171. Instant absolute steps and pause1 preserve fractional mean speed in1033.
    for tick in range(1,181):
        cy=1397+round(min(145,tick*145/180))
        final.camera(953,cy,wait=False);final.pause(1)
    final.add(1);final.visible(200022,False);final.visible(200023,True)
    final.face(200006,0);final.face(200005,0)
    final.face(200001,1);final.move(200001,*castle_xy(172,228),2);final.face(200001,0);final.move(200001,*castle_xy(172,302),2)
    final.move(200005,*castle_xy(279,320),2,wait=False)
    final.move(200004,*castle_xy(217,302),2,wait=False)
    final.face(200003,2);final.move(200003,*castle_xy(117,228),2);final.face(200003,0);final.move(200003,*castle_xy(117,302),2)
    final.add(1);final.say(58);final.say(59)
    final.face(200002,3);final.move(200002,*castle_xy(168,449),2);final.say(60);final.say(61);final.say(62)
    continued={"format_version":1033,"script_binding":["397700703","770070301",11],"map_resource_id":"242103",
        "room_id":0,"existing_map":existing,"start_position":[0,16,24],"dimensions":[33,43],"camera_origin":[633,829],"camera_target":[953,1397],
        "actors":ra,**final.finish(),"provenance":{"source":"DcyVjCbLOeQ:5074.221875-5199.75",
            "venue":"Intact original242103room0 and all original objects, lighting and room bytes unchanged, initial source camera633,829,target953,1397. Quiet South145nativepan shows the arriving six original200100140guards and larger source-owned officer. No shake in source noisemaker event.",
            "roles":"Red-ribbonEmilia remains disguised in Amelia300body. RealAmelia300 enters separately. Purple-hairedOzetta11300escorts capturedpair from right; green-backpackRiley11400 entersleft. Report prompt earlier called purpleactorRiley but target pair visually excludes him; native roles use correct masters. Officer and capturedpair original body masters unresolved, exact complete source RGB graphics and local roles used, no fabricated NPCmaster.",
            "poses":"Original3210SheraSouth/East; actual actor positions and all finalformation steps source-fitted. Madal North-facing Southbackpedal uses unchanged proven nativeop7 speed,0,0,1 defaults, direction policy+70=0 preserves current facing. Guards and officer North route enters from below cinema, held by5170; subsequent apparent motion of officer is camera only. Five source samples include repeated poses, no unrecorded foot gait claimed.",
            "audio":"Preserved317Ruins1return then304Tower1armycue. Source fakeblast positivelymatches existing commonSE.acb cueID380 (actualindex379), opcode16 directlyplayCommonSe(CueID), not an invented effect/resource.387ticks gives actual6.44675s sourcecue. Actual stableterrain registrations prove no cameraquake or explosion visual, none authored.",
            "coverage_and_limits":"All original native terrain preserved. Recorded custom figures have estimated alpha/shadowcarpettint/compression, original masterunresolved. Native source-to-pixel scale about1.58 recorded in wholeownership reports. Exact unseen entry distance below persistent dialogue panel is conservatively continued from observed cardinal route. Runtime framing remains pending."}}
    native={"format_version":1033,"map_resource_id":"242103","room_id":0,"existing_map":existing,
        "start_position":[0,16,24],"dimensions":[33,43],"camera_origin":[633,829],"camera_target":[953,1397],"actors":actors,
        "commands":opening.commands,"label_command_indices":[],"handoff_command_index":len(opening.commands)-1,
        "additional_event_parts":[forest,continued],"provenance":{"source":"DcyVjCbLOeQ:4859.125-5199.75",
            "scripts":"Exact original397700701v9,397700702v11,397700703v11, authoredSPR6filenames701/201/301, op119progress1then2. Completion only afterfinal703part.",
            "opening":"Source begins already prone, no stabbing or fall shown, none invented. Complete original211sheetpose4UV58,58 at99,229; original301knifeheldpose6UV116,58 at172,228. Madal entersWest, stepsWest74thenSouth92duringpage1, facesSouththroughlaughter. Source4886..4887.25stillprone,4888.5alreadyWeststanding3210; instantaneous original body switch thenSouthbefore4. No invented rising animation. After5 knifehidden and Emilia red-ribbon300South, no premature blue disguisechange.",
            "dialogue":"All63actualEnglishpages including source labels and literalpunctuation, normalnativeopcode8. Original form3210matchesbothcastleandmemory, scene-localSherateller. No new NPC master, fake bombing imagery or unrecorded assassination action.",
            "music":"Original104Wrongnesscue4859.172375,317Ruins1cue4894.255625,305Grass1memory4921.704875,317return5074.221875,304Tower1army5168.514, source PCM evidence retained. Native exactbanksselectedatobservedphasechanges; recorder loading/menu phase not fabricated by seek. Workingbanks untouched.",
            "verification":"Source authoring only. No engine change, tests, build, staging or phonepass claimed."}}
    cast=[_original_actor(name,master) for name,master in ids.items()]+[_original_actor("Soldier",200100140)]
    next(x for x in cast if x['npc_id']=='100004500')['native_sprite_frames']={"width":80,"height":80,"sheet_dimensions":[400,320],"columns":5,"preserved":"Original collision/display186 and timing unchanged."}
    fields={"actors":cast,"dialogue":dialogue,"authored_textures":textures,"animation_assets":anim,"native":native,
        "status":"Individually authored63-page three-original-script ruse/memory/confrontation, exact original venue and special poses, complete source-owned missing roles and source-backed commonSE. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"All63actualEnglishpages.","background":"Intact original palace room0 for both parts, complete accepted forest reused room15, actual persistent white memoryhaze.","poses":"Original proneShera/knife sheets, original3210inbothphases, eight original forest actors, two actual twins, Ozetta/Riley roles and six original guards. Unknown officer and captive pair whole source-owned action.","runtime":"Ready for parent serialized compilation. No completed-set test or phone outcome yet."}}
    evidence=["special-pose-source","memory-form-source","forest-camera-source","forest-actors-source","castle-camera-source","return-actors-source","twin-return-source","final-formation-source","final-camera-source","army-entry-source","officer-north-ownership","captured-bombers-ownership","music-source","noisemaker-source","noisemaker-native-reader","noisemaker-camera-source"]
    report={"scene":mission,"background_source":{"original_cpk":existing,"forest_reused_from":"7700607","projection":{"native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"measured_source_native_viewport_height":1137.096,"castle_camera_initial":[953,1397],"castle_camera_final":[953,1542],"forest_camera":[688,626]}},
        "geometry":{"castle_original_dimensions":[33,43],"forest_canvas_cells":[22,24],"objects":forest_objects},"evidence":[f"build/release/beta/r55/scene-7700701-{x}.json" for x in evidence],"direction_reader":"build/release/beta/r55/story-native-op7-preserved-facing-source.json",
        "dialogue_pages":63,"event_parts":[{"script":"397700701","version":9,"map":"242103","room":0},{"script":"397700702","version":11,"map":"297701","room":15},{"script":"397700703","version":11,"map":"242103","room":0}],
        "native_commands":[len(opening.commands),len(memory.commands),len(final.commands)],"limitations":["Source alpha and soft shadow ownership of unknown officer/captives estimated from flattened recording, exact RGB retained before measured native resampling.","Complete memory haze is generated adaptation, accepted forest art retains prior recorded adaptation limits.","Offscreen route continuation is explicit, no invented visible gait or hidden action claimed.","Completed-set actual renderer and phone framing remain pending."]}
    r.work_report(mission).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding='utf8'))
        next(x for x in current['scenes'] if x['mission_id']==mission).update(fields)
        r.save_source(current)
    return True

def native_end_of_the_conspiracy(value):
    """Intact palace aftermath, actual injured troops and distinct farewell routes."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission="7700707"
    lines=[
        (5738.0,"Prime Minister Madal","I've lost...everything..."),
        (5744.625,"Fohlen","Prince Shera! The majority of the enemy has been captured."),
        (5748.375,"Camille","However, a few seem to have escaped. Ilias is seeing to the wounded."),
        (5753.75,"Shera","Don't worry about capturing the ones who have fled. See that Madal is dealt with first."),
        (5755.875,"Fohlen","At once!"),
        (5759.625,"Camille","Come on. Get up. I know you can still walk."),
        (5766.625,"Riley","Is it...finally over?"),
        (5772.5,"Emilia","Yep, it looks like it. Amelia, let me know if you ever need anything, all right? I'll be waiting."),
        (5774.625,"Amelia","You take care of yourself."),
        (5777.75,"Emilia","Hahaha, stop that. You're making me blush."),
        (5785.5,"Riley","I'm leaving too. I need a drink after all that."),
        (5794.375,"Riley","Your Highness, you're going to make a fine emperor. You can take my word for it."),
        (5799.875,"Ozetta","I'll go lend the raid unit a hand."),
        (5804.25,"Ozetta","Prince Shera, I truly believe that you will create the Zoldaad that General Wilhelm was trying to achieve."),
        (5806.875,"Ozetta","Oh... And I apologize for my impertinence!"),
        (5814.5,"Amelia","Prince Shera, you must be exhausted. Might I suggest you get some rest before your coronation tomorrow?"),
        (5816.375,"Shera","My coronation..."),
        (5819.0,"Amelia","Is something bothering you?"),
        (5822.0,"Shera","Does...anybody know where Jake is?"),
        (5825.375,"Amelia","Apologies, Your Highness. With everything that has been happening, we were unable to find him..."),
        (5827.875,"Shera","I see... Well, thank you. I was just wondering."),
        (5830.5,"Shera","I'm sure he'll come and help us in our time of need."),
        (5833.875,"Shera","I suppose it was just that we didn't need it this time."),
        (5837.0,"Shera","I am a little disappointed that he won't be here for the coronation though."),
        (5838.5,"Amelia","Prince Shera..")]
    ids={"Shera":100003210,"Prime Minister Madal":100011600,"Fohlen":100004510,"Camille":100004700,
        "Riley":100011400,"Ozetta":100011300,"Amelia":100003300,"Emilia":100003310}
    dialogue=[{"evidence_seconds":t,"display_name":name,"actor_npc_id":str(ids[name]),"native_teller":True,"text":text} for t,name,text in lines]
    def xy(x,y):return [round(633+x*1.5772),round(1119+y*1.5793)]
    def actor(ident,master,x,y,visible=True):return {"event_id":ident,"npc_id":master,"xy":xy(x,y),"layer":3,"initial_visible":visible}
    actors=[actor(200001,100003210,187,136),actor(200002,100011600,187,210),
        actor(200003,100003300,76,136),actor(200004,100003300,260,136),
        actor(200005,100011400,3,173),actor(200006,100011300,334,173),
        actor(200007,100004510,150,500),actor(200008,100004700,187,537),actor(200009,100003310,76,136,False)]
    guard_report=json.loads((r.ROOT/"build/release/beta/r55/scene-7700707-kneeling-guard-ownership.json").read_text(encoding="utf8"))
    points=[(3,247),(40,283),(76,210),(260,283),(334,247),(334,320)]
    for i,(x,y) in enumerate(points):
        entry=guard_report["actors"][i]
        actors.append({"event_id":200020+i,"event_kind":0,"xy":xy(*entry["video_xy"]),
            "image":{"atlas_id":30020+i,"name":f"scene_7700707_injured_guard_{i}.png","source":entry["path"],
                "sha256":entry["sha256"],"event_fields":[58,58,0,0,0,0,186],
                "page_image_hex":struct.pack(">hh7B",*entry["uv"],0,1,0,0,3,1,0).hex(),"page_flags_hex":"00000000"}})
        actors.append(actor(200030+i,200100140,x,y,False))
    script=r.SceneScript(cinema_continuous=True);script.initialize([953,1687]);script.music("la202_town_imperialcapital.acb")
    for ident,d in ((200001,0),(200002,3),(200003,0),(200004,0),(200005,0),(200006,0),(200007,3),(200008,3),(200009,0)):
        script.face(ident,d)
    script.say(0)
    script.move(200007,*xy(150,283),2,wait=False);script.move(200008,*xy(187,320),2)
    for index in range(1,6):script.say(index)
    # All six source troops stand before the shared South escort, no invented rise frames.
    for i,d in enumerate((1,1,2,2,2,1)):
        script.visible(200020+i,False);script.visible(200030+i,True);script.face(200030+i,d,wait=False)
    script.pause(40);script.add(1)
    for ident in [200002,200007,200008,*range(200030,200036)]:script.face(ident,0,wait=False)
    for ident,(x,y) in [(200002,(187,550)),(200007,(150,550)),(200008,(187,587)),*[(200030+i,(x,y+340)) for i,(x,y) in enumerate(points)]]:
        script.move(ident,*xy(x,y),2,wait=False)
    script.pause(270);script.add(1)
    for ident in [200002,200007,200008,*range(200030,200036)]:script.visible(ident,False)
    script.say(6)
    script.visible(200003,False);script.visible(200009,True)
    script.say(7);script.say(8);script.say(9)
    script.face(200009,0);script.move(200009,*xy(76,500),2);script.visible(200009,False)
    script.say(10);script.face(200005,0);script.move(200005,*xy(3,320),2);script.face(200005,3);script.say(11)
    script.face(200005,0);script.move(200005,*xy(3,500),2);script.visible(200005,False)
    for index in (12,13,14):script.say(index)
    script.face(200006,0);script.move(200006,*xy(334,500),3);script.visible(200006,False)
    for index in range(15,25):script.say(index)
    original="data/client/files/common_lang/sd/map/42/Ver17_142010300.cpk"
    existing={"resource_id":"242103","cpk":original,"format_version":1045,"sha256":hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()}
    native={"format_version":1033,"map_resource_id":"242103","room_id":0,"start_position":[0,16,29],"dimensions":[33,43],
        "existing_map":existing,"camera_origin":[633,1119],"camera_target":[953,1687],"actors":actors,**script.finish(),
        "provenance":{"source":"DcyVjCbLOeQ:5733.625-5841.375",
            "map":"Intact original242103room0,33x43,original1045 and all originalroom/member/lighting bytes preserved. Registered camera633,1119,target953,1687,71/64/62/66/63/63terraininliers against accepted0701finalview, Yshift-91.7source, no in-scene pan. No new map or generated venue.",
            "cast":"Actual original EmperorShera3210South187,136, Madal11600North187,210, disguisedEmiliared300South76,136,Amelia300South260,136,Riley11400South3,173,Ozetta11300South334,173. FootFohlen4510 verified58frame metadata and full original sheet, actualfits11.4-19.2; mounted4500rejected43.4errors. Camille4700North187,320. Ilias is spokenaboutbutnever appears, no extraactor.",
            "injured_troops":"Six actual kneelingtroops, not ordinary standing replacements. One targeted ignored-inclusiveDataDumpfamilysearch recovered originalnpc200100141 complete232x58sheet. Source-positive Westpose1 plus whole-sheet horizontalreflection for actualEastfacingtroops, no row/cell/grid/gap art slicing. Original140masters retained on normal stand/walkactors, no fabricated141NPCmaster. Wholeownership/mapping evidence in kneelingguardreport. AfterCamille5 all six switch to ordinary original140West/Eastheldposes, thenSouth together.",
            "routes":"Fohlen4510Northat150,354 andCamilleNorth187,391 at5741, nextsecondheld150,283and187,320 prove speed2. After5 all3Madal/Fohlen/Camille and6troops turnSouth andwalkat2together, actual5761positions20/21sourcebelowpriorheld,5762another75, alloffscreenby5764/65. SourceMadal remainsstandingNorth initially, no proneMadalart or invented riseaction.",
            "farewells":"Emilia300redbodyhidden and310bluebodyshown before7, source310Southfits20.5vsred25.1, thenSouth76,136→500after9, source5779y152,5780y226,5781y301. Rileyafter10South3,173→320, Northfor11source5794/95held, thenSouth500source5796y342. OzettaSouth334,173through12/13/14, thenleavesatx334, actual5809y271,5810y365, measured94source/s=2.47native/frame. Nativeformat1033 integer speed3 explicitly authorized by parent, timing quantization about21percentfaster than measuredsource, routeandverifiednormalwalk preserved. No guessedfractionalpayload or newenginepath.",
            "audio":"Preserved202ImperialCapitalbank positiveactualsilentPCM5735/.99171offset1.281875,5770/.95715offset36.28175,5834/.95712offset36.27025, sourcecue5733.718125 and64.0115sloop.5800crossloop5secqueryscore.53318 explicitlylower, not falsehighconfidence. Workingbankbytesuntouched, no imaginedSFX.",
            "termination":"All25actualEnglishpages, literalPrinceShera..closing, originalscript397700704version11, normalopcode8window andop24/op67/op4/op92completion. No engine change, tests, build or phonepass claimed."}}
    fields={"actors":[_original_actor(name,master) for name,master in ids.items()]+[_original_actor("Soldier",200100140)],
        "dialogue":dialogue,"native":native,"animation_assets":{},
        "status":"Individually authored25-page intact-palace aftermath, actual injuredtroops, footFohlen, shared escort and separatefarewellroutes. Compilation, staging and playback pending.",
        "authoring_progress":{"dialogue":"25actualEnglishpages, exactlabels andclosingpunctuation.","background":"Intact original242103room0,no map edit.","poses":"Six source-positive original kneelingguards, actualfootFohlen4510, standingMadal andEmiliared→blue310reveal.","runtime":"Ready for rootserializedcompilation. Ozettaexitinteger3timingquantization explicitly documented; completed-setphoneoutcomepending."}}
    geometry={"canvas_cells":[33,43],"camera_origin_native":[633,1119],"camera_target":[953,1687],"native_grid":[[1.5772,0,0],[1.5793,0,0]],"source_viewport":[5,0,613,1080],"normalized_viewport":[410,720],"measured_source_native_viewport_height":1137.096}
    report={"scene":mission,"background_source":{"original_cpk":existing,"room":0,"projection":geometry},"geometry":geometry,
        "evidence":[f"build/release/beta/r55/scene-7700707-{suffix}.json" for suffix in ["actor-source","camera-source","motion-source","foot-fohlen-soldiers-source","soldier-art-search","defeated-soldiers-source","kneeling-guard-ownership","music-source"]],
        "movement_contact":"Temporary/story-scene-planning/7700707-movement-contact.jpg","dialogue_pages":25,"native_commands":len(script.commands),
        "known_limitations":["Ozetta source exit2.47native/frame uses explicitly approvednativeinteger3, about21percentfaster, with originalnormalwalk and preciseSouthroute.","ExactoffscreenYcontinuation belowcinemapane is explicit, no unseen action invented.","Finalactualnativeframing andphoneoutcome pending."]}
    r.work_report(mission).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    with source_lock():
        current=json.loads(r.SOURCE.read_text(encoding='utf8'));next(s for s in current['scenes'] if s['mission_id']==mission).update(fields);r.save_source(current)
    return True


def native_proceed_and_support(value):
    """Coronation balcony pan and lower water-channel corridor standoff (7700801)."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700801"
    source = "DcyVjCbLOeQ:5965.875-6096.25"
    lines = [
        (5975.375, "Pious Cleric", "Shera Zoldaad. We hereby recognize you..."),
        (5980.25, "Pious Cleric", "...as the rightful successor to Sozhe Zoldaad and the next emperor of Zoldaad."),
        (5984.125, "Shera", "I hereby swear that I will devote my life in service to the country and people of Zoldaad."),
        (5999.0, "Cowardly Remnant Soldier", "Hey, is it really true? If we kill Shera and free the prime minister, we'll be rewarded with whatever we want!?"),
        (6005.75, "Remnant Leader", "Is that all you can think about right now? We turned our blades against Emperor Shera. Either we do this or it'll be the gallows for us."),
        (6009.875, "Zealous Remnant Soldier", "Exactly, which is why we're left with no other choice...!"),
        (6012.125, "Remnant Leader", "Onward! Death to Shera!"),
        (6019.125, "Cowardly Remnant Soldier", "Wh-what's with this guy? Security's supposed to be spread really thin right now...!"),
        (6023.375, "Remnant Leader", "Hey you! Are you another royal lapdog? Or are you with us!?"),
        (6027.125, "Jake", "You guys really know how to be subtle, don't you? Didn't your folks ever teach you not to barge into other people's houses?"),
        (6032.625, "Jake", "Can't a guy just watch his little brother get crowned in peace?"),
        (6035.125, "Zealous Remnant Soldier", "Get out of our way or we'll shoot!"),
        (6038.875, "Jake", "If you don't wanna get burnt, you'd better not play with fire."),
        (6043.0, "Jake", "And trust me, I'm going to roast you all alive if you don't leave right this minute."),
        (6045.625, "Cowardly Remnant Soldier", "Wh-what are we gonna do!?"),
        (6048.0, "Remnant Leader", "...We can't go back now."),
        (6050.0, "Ozetta", "What's going on here!?"),
        (6052.625, "Zealous Remnant Soldier", "Damn, a soldier found us!"),
        (6057.0, "Emilia", "Great going... We almost had an exciting battle on our hands."),
        (6060.5, "Ozetta", "Miss Emilia! Are you acquainted with these intruders!?"),
        (6062.875, "Emilia", "Never seen them before. Besides, I'm here pro bono today."),
        (6068.25, "Emilia", "That guy over there seems to know Shera though. You could ask him."),
        (6070.875, "Jake", "Do my eyes deceive me? Not one, but TWO beauties? The goddess of love is really spoiling me today!"),
        (6075.5, "Cowardly Remnant Soldier", "It doesn't look like they're working together!"),
        (6077.75, "Remnant Leader", "Then this is our chance! Take them out!"),
        (6080.625, "Jake", "They're coming this way, ladies! Stand back!"),
        (6083.625, "Ozetta", "Your concern is unfounded! My duty is to protect this castle!"),
        (6088.0, "Emilia", "Just so you know, if you stand too close to me and end up getting poked by my knife, it's all on you."),
        (6090.875, "Jake", "The world is full of tough girls these days, huh? Color me impressed."),
        (6093.5, "Jake", "Well then ladies, shall we?"),
    ]
    ids = {
        "Pious Cleric": 200103800,
        "Shera": 100003210,
        "Cowardly Remnant Soldier": 200100140,
        "Remnant Leader": 200100270,
        "Zealous Remnant Soldier": 200100140,
        "Jake": 100000710,
        "Ozetta": 100011300,
        "Emilia": 100003310,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    def bxy(x, y):
        return [round(58 + x * 1.5772), round(58 + y * 1.5793)]

    def cxy(x, y):
        return [round(1044 + x * 1.5772), round(58 + y * 1.5793)]

    def npc(ident, master, xy, visible=False, **extra):
        return {"event_id": ident, "npc_id": master, "xy": xy, "layer": 3, "initial_visible": visible, **extra}

    def _build_asset(rel_path, size, pivots, target, ticks=1):
        rgba = r.np.array(r.Image.open(r.ROOT / rel_path).convert("RGBA"))
        n, _, stats, centroids = r.cv2.connectedComponentsWithStats((rgba[:, :, 3] > 0).astype(r.np.uint8))
        ordered = sorted(range(1, n), key=lambda i: float(centroids[i, 0]))
        groups = [[i] for i in ordered]
        assert len(groups) == len(pivots), f"{rel_path}: {len(groups)} != {len(pivots)}"
        return {
            "path": rel_path,
            "sha256": hashlib.sha256((r.ROOT / rel_path).read_bytes()).hexdigest(),
            "alpha_threshold": 0,
            "frame_count": len(groups),
            "frame_component_groups": groups,
            "components": {str(i): stats[i].tolist() for i in ordered},
            "source_pivots": pivots,
            "target_pivot": target,
            "frame_size": size,
            "frame_ticks": ticks,
            "normalization": "uniform",
            "provenance": {
                "source": "approved_offline_adaptation",
                "approval_date": "2026-12-15",
                "recording": source,
            },
        }

    def _gen_graphic(ident, atlas, name, asset, xy, *, index=None, visible=False):
        frame = index is not None
        raw = r.generated_animation_frames(asset)[index] if frame else r.generated_animation_strip(asset, direction_rows=1)
        spec = {"animation": name, **({"index": index} if frame else {"direction_rows": 1})}
        return {
            "event_id": ident,
            "event_kind": 0,
            "xy": xy,
            "image": {
                "atlas_id": atlas,
                "name": name + (f"_{index}" if frame else "") + ".png",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "page_image_hex": struct.pack(
                    ">hh7B", 0, 0, 0 if frame else 1, 0 if frame else asset["frame_count"],
                    0 if frame else asset["frame_ticks"], 0, 3, int(visible), 0
                ).hex(),
                "page_flags_hex": "00000000",
                "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100],
                "generated_frame" if frame else "generated_strip": spec,
            },
        }

    cleric_asset = _build_asset(
        "data/events/art/7700801-recorded-pious-cleric-held.png",
        [128, 160], [[50, 95]], [64, 114], ticks=1,
    )
    ozetta_asset = _build_asset(
        "data/events/art/7700801-ozetta-jump-shield-action.png",
        [168, 256], [[k * 160 + 85, 144] for k in range(24)], [82, 125], ticks=7,
    )
    jake_asset = _build_asset(
        "data/events/art/7700801-jake-dualgun-ready-action.png",
        [160, 176], [[32 + k * 132 + 34, 101] for k in range(12)], [80, 123], ticks=1,
    )
    animation_assets = {
        "cleric_held": cleric_asset,
        "ozetta_jump_shield": ozetta_asset,
        "jake_dualgun_ready": jake_asset,
    }

    shera_special_path = "data/events/art/7700701-original-shera-special-sheet.png"
    emilia_special_path = "data/events/art/7700607-emilia-original-special-sheet.png"
    shera_kneel = {
        "event_id": 200001,
        "event_kind": 0,
        "xy": bxy(150, 236),
        "image": {
            "atlas_id": 30001,
            "name": "scene_7700801_shera_kneel.png",
            "source": shera_special_path,
            "sha256": hashlib.sha256((r.ROOT / shera_special_path).read_bytes()).hexdigest(),
            "event_fields": [58, 58, 0, 0, 0, 0, 186],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 1, 0, 0, 3, 1, 0).hex(),
            "page_flags_hex": "00000000",
        },
    }
    cleric_held = _gen_graphic(200002, 30002, "cleric_held", cleric_asset, [338, 418], index=0, visible=True)
    emilia_ready = {
        "event_id": 200012,
        "event_kind": 0,
        "xy": cxy(235, 235),
        "image": {
            "atlas_id": 30012,
            "name": "scene_7700801_emilia_knife_ready.png",
            "source": emilia_special_path,
            "sha256": hashlib.sha256((r.ROOT / emilia_special_path).read_bytes()).hexdigest(),
            "event_fields": [58, 58, 0, 0, 0, 0, 186],
            "page_image_hex": struct.pack(">hh7B", 0, 174, 0, 1, 0, 0, 3, 0, 0).hex(),
            "page_flags_hex": "00000000",
        },
    }

    still_npc = {"npc_image_settings_hex": "0000000001041400030000"}
    ozetta_jump_frames = [
        _gen_graphic(200020 + k, 30020 + k, "ozetta_jump_shield", ozetta_asset, [1219, 301], index=k, visible=False)
        for k in range(24)
    ]
    actors = [
        shera_kneel,
        cleric_held,
        # Corridor actors (hidden during Balcony segment)
        npc(200003, 100000710, cxy(173, 132), False,
            event_fields=[64, 64, 23, 52, 64, 64, 186], **still_npc),  # Jake at top stairs (64x64)
        npc(200004, 200100270, [cxy(175, 0)[0], 1180], False, **still_npc),  # Remnant Leader (green)
        npc(200005, 200100140, [cxy(148, 0)[0], 1244], False, **still_npc),  # Cowardly Remnant Soldier (left)
        npc(200006, 200100140, [cxy(200, 0)[0], 1244], False, **still_npc),  # Zealous Remnant Soldier (right)
        npc(200007, 100011300, cxy(150, 98), False, **still_npc),            # Ozetta
        npc(200008, 100003310, cxy(255, 181), False, **still_npc),           # Emilia
        _gen_graphic(200011, 30011, "jake_dualgun_ready", jake_asset, [1308, 422], index=0, visible=False),
        emilia_ready,
        *ozetta_jump_frames,
    ]

    balcony_path = "data/events/art/7700801-coronation-balcony-background.png"
    corridor_path = "data/events/art/7700801-water-channel-passage-background.png"
    balcony_sha = hashlib.sha256((r.ROOT / balcony_path).read_bytes()).hexdigest()
    corridor_sha = hashlib.sha256((r.ROOT / corridor_path).read_bytes()).hexdigest()
    textures = [
        {"path": balcony_path, "sha256": balcony_sha, "name": "scene_7700801_coronation_balcony.png",
         "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source}},
        {"path": corridor_path, "sha256": corridor_sha, "name": "scene_7700801_water_channel_passage.png",
         "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source}},
    ]
    objects = [
        {
            "name": "complete coronation balcony and courtyard",
            "texture": balcony_sha,
            "provenance": {"path": balcony_path, "sha256": balcony_sha, "source": "approved_offline_adaptation", "recording": source},
            "parts": [{"rectangle": [0, 0, 672, 1965], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}],
        },
        {
            "name": "complete water channel corridor",
            "texture": corridor_sha,
            "provenance": {"path": corridor_path, "sha256": corridor_sha, "source": "approved_offline_adaptation", "recording": source},
            "parts": [{"rectangle": [0, 0, 672, 1669], "translation": [1044, 58], "scale_percent": 100, "layer": 0, "flip": 0}],
        },
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Coronation Balcony pan from courtyard crowd up to Shera & Pious Cleric
    script.initialize([378, 1137])
    script.window(False, force=True)
    script.music("la105_event_grandnavigation.acb")
    script.pause(20)
    script.camera(378, 626, 2)
    script.pause(20)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.say(2)
    script.pause(35)

    # Transition to Venue 2: Lower Water-Channel Corridor (op 11 dirs: 0=S, 1=N, 2=W, 3=E)
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200001, False)
    script.visible(200002, False)
    for ident, d in ((200004, 1), (200005, 1), (200006, 1)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.face(200003, 1, wait=False)
    script.camera(1364, 1040)
    script.music("la306_dungeon_sewer1.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)

    # Remnant soldiers march North out of the mist (wait=True on longest path)
    script.move(200005, cxy(148, 0)[0], 984, 2, wait=False)
    script.move(200006, cxy(200, 0)[0], 984, 2, wait=False)
    script.move(200004, cxy(175, 0)[0], 868, 2)
    script.window(True, force=True)
    script.say(3)
    script.say(4)
    script.say(5)
    script.say(6)

    # Soldiers advance & camera pans North to reveal Jake at the stairs
    script.window(False, force=True)
    script.visible(200003, True)
    script.camera(1364, 626, 2, wait=False)
    script.move(200004, *cxy(175, 383), 2, wait=False)
    script.move(200005, *cxy(122, 365), 2, wait=False, vertical_first=False)
    script.move(200006, *cxy(227, 365), 2, vertical_first=False)
    for ident in (200004, 200005, 200006):
        script.face(ident, 1)
    script.pause(15)
    script.window(True, force=True)
    script.say(7)
    script.say(8)

    # Jake speaks (still watching North), music shifts to la101_event_initiate
    script.music("la101_event_initiate.acb")
    script.say(9)
    script.say(10)
    script.say(11)

    # Jake turns South and walks down the stairs
    script.face(200003, 0)
    script.move(200003, *cxy(173, 225), 2)
    script.say(12)
    script.say(13)
    script.say(14)
    script.say(15)

    # Ozetta enters from top stairs
    script.face(200007, 0)
    script.visible(200007, True)
    script.say(16)
    script.move(200007, *cxy(150, 162), 2)
    script.say(17)

    # Emilia enters from upper-right walkway (walks West, then turns South)
    script.face(200008, 2)
    script.visible(200008, True)
    script.move(200008, *cxy(236, 181), 2)
    script.face(200008, 0)
    script.say(18)
    script.face(200007, 3)
    script.say(19)
    script.face(200008, 2)
    script.say(20)
    script.face(200007, 0)
    script.say(21)

    # Jake turns North to admire Ozetta & Emilia
    script.face(200003, 1)
    script.say(22)
    script.say(23)
    script.say(24)

    # Jake turns back South to face the soldiers
    script.face(200003, 0)
    script.face(200008, 0)
    script.say(25)

    # Ozetta leaps down once (explicit 24-frame one-shot, never looping) and holds shield-ready pose
    script.visible(200007, False)
    for k in range(24):
        if k > 0:
            script.visible(200020 + k - 1, False)
        script.visible(200020 + k, True)
        if k < 23:
            script.pause(7 if k % 2 == 0 else 8)
    script.say(26)

    # Emilia steps South and draws her knife
    script.move(200008, *cxy(236, 236), 2)
    script.visible(200008, False)
    script.visible(200012, True)
    script.say(27)
    script.say(28)

    # Jake draws his dual guns
    script.visible(200003, False)
    script.visible(200011, True)
    script.say(29)
    script.pause(30)

    native = {
        "format_version": 1033,
        "map_resource_id": "297701",
        "room_id": 16,
        "start_position": [16, 6, 19],
        "dimensions": [31, 36],
        "camera_origin": [58, 58],
        "camera_target": [378, 1137],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(36) for x in range(31)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 30 exact English pages visually transcribed from DcyVjCbLOeQ:5965.875-6096.25.",
            "audio": "Verified PCM cross-correlation (>0.95): la105_event_grandnavigation.acb (balcony), la306_dungeon_sewer1.acb (corridor entry), la101_event_initiate.acb (Jake confrontation).",
            "map": "Shared 297701 extended with room 15 (31x36) holding Coronation Balcony (58,58) and Water-Channel Corridor (1044,58) without removing rooms 1..14.",
            "cast": "Original masters: Shera 100003210 (special kneeling pose 0), Pious Cleric 200103800 (recorded crown-held pose), Jake 100000710 (+ dual-gun ready), Ozetta 100011300 (+ 24-frame jump-shield strip), Emilia 100003310 (+ special knife-ready pose 12), Remnant Leader 200100270, Cowardly/Zealous Remnant Soldiers 200100140.",
        },
    }
    fields = {
        "actors": [_original_actor(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": animation_assets,
        "native": native,
        "status": "Individually authored 30-page Coronation Balcony + Water-Channel Corridor scene (7700801). Ready for compilation and phone verification.",
        "authoring_progress": {
            "dialogue": "30 verified English pages transcribed verbatim from DcyVjCbLOeQ:5965.875-6096.25.",
            "background": "Complete Coronation Balcony (672x1965) + Water-Channel Corridor (672x1669) in 297701 room 16.",
            "poses": "Shera kneeling, Pious Cleric crown-held, Ozetta 24-frame jump-shield strip, Emilia knife-ready, Jake dual-gun ready.",
            "runtime": "Compiled and ready to bind.",
        },
    }
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True


def native_behind_brother(value):
    """Coronation cheers, corridor aftermath, and celebrating Zoldaad street (7700807)."""
    import recreate_story_scenes as r
    from plan_story_scenes import source_lock
    mission = "7700807"
    source = "DcyVjCbLOeQ:6666.25-6796.625"
    lines = [
        (6669.75, "Commoner A", "Yay! Emperor Shera!"),
        (6672.625, "Commoner B", "Long live the new emperor of Zoldaad!"),
        (6681.375, "Zoldaad Soldier", "Emperor Shera! Pardon the interruption, but I have an urgent report for you..."),
        (6683.125, "Shera", "What is the matter?"),
        (6688.5, "Shera", "An attack by remnants loyal to Madal...!?"),
        (6692.0, "Pious Cleric", "Emperor Shera, is there a problem?"),
        (6695.125, "Shera", "Please excuse me, I've some business I must attend to. I will return soon, so don't worry."),
        (6703.875, "Jake", "Good work ladies. You both fought beautifully."),
        (6707.25, "Ozetta", "Thank you. But, my training is far from complete... I must refine my skills further."),
        (6710.875, "Jake", "O-okay. ...Quite the serious one we have here..."),
        (6713.75, "Jake", "Anyway, my job here is done. I'll be going now."),
        (6716.625, "Jake", "It pains me to say goodbye to you lovely ladies, but I have friends who are waiting for me."),
        (6722.0, "Emilia", "Aren't you going to see Shera at least?"),
        (6738.625, "Shera", "What is going on...? Ozetta, and Emilia, too? What happened here?"),
        (6741.5, "Ozetta", "Emperor Shera! Fear not. We've eliminated the threat."),
        (6745.25, "Emilia", "Yes...with some help from a flirtatious, but skilled man."),
        (6748.75, "Shera", "Could that have been...?"),
        (6754.125, "Shera", "I see... So he did come back after all..."),
        (6756.625, "Ozetta", "Do you know him? He seemed to know you, my lord..."),
        (6760.25, "Shera", "That man is the reason I can walk tall today."),
        (6763.875, "Shera", "(One day, I'll become an emperor that you and Father can be proud of.)"),
        (6766.25, "Shera", "(Thank you...Jake.)"),
        (6774.875, "Commoner A", "Glory to Zoldaad! Glory to Emperor Shera!"),
        (6778.125, "Commoner B", "We have a new emperor! Today we celebrate!"),
        (6783.75, "Commoner C", "A toast to the future of Zoldaad! Ain't no one calling us militaristic now!"),
        (6786.25, "Commoner D", "Ah! It's good to be alive! Zoldaad has nothing but better days ahead!"),
    ]
    ids = {
        "Commoner A": 200102000,
        "Commoner B": 200102100,
        "Commoner C": 200102200,
        "Commoner D": 200102300,
        "Zoldaad Soldier": 200100140,
        "Pious Cleric": 200103800,
        "Shera": 100003210,
        "Jake": 100000710,
        "Ozetta": 100011300,
        "Emilia": 100003310,
    }
    dialogue = [
        {"evidence_seconds": t, "display_name": name, "actor_npc_id": str(ids[name]), "native_teller": True, "text": text}
        for t, name, text in lines
    ]

    def bxy(x, y):
        return [round(58 + x * 1.5772), round(58 + y * 1.5793)]

    def cxy(x, y):
        return [round(1044 + x * 1.5772), round(58 + y * 1.5793)]

    def sxy(x, y):
        return [round(2030 + x * 1.5772), round(58 + y * 1.5793)]

    still_npc = {"npc_image_settings_hex": "0000000001041400030000"}
    jake_fields = {"event_fields": [64, 64, 23, 52, 64, 64, 186]}

    def npc(ident, master, xy, visible=False, **extra):
        return {"event_id": ident, "npc_id": master, "xy": xy, "layer": 3, "initial_visible": visible, **still_npc, **extra}

    actors = [
        # Venue 1: Balcony
        npc(200001, 100003210, bxy(175, 255), True),                 # Shera standing South on balcony
        npc(200002, 200103800, bxy(222, 232), True),                 # Pious Cleric standing West
        npc(200003, 200100140, bxy(158, 170), False),                # Zoldaad Soldier reporting
        # Venue 2: Corridor
        npc(200004, 100000710, cxy(173, 255), False, **jake_fields), # Jake
        npc(200005, 100011300, cxy(126, 225), False),                # Ozetta
        npc(200006, 100003310, cxy(236, 205), False),                # Emilia
        npc(200007, 100003210, cxy(173, 125), False),                # Shera arriving in corridor
        npc(200008, 200100140, cxy(173, 95), False),                 # Zoldaad Soldier escorting Shera
        # Venue 3: Celebrating Street
        npc(200009, 100000710, sxy(173, 180), False, **jake_fields), # Jake strolling South
    ]

    balcony_path = "data/events/art/7700801-coronation-balcony-background.png"
    corridor_path = "data/events/art/7700801-water-channel-passage-background.png"
    street_path = "data/events/art/7700807-celebrating-street-background.png"
    b_sha = hashlib.sha256((r.ROOT / balcony_path).read_bytes()).hexdigest()
    c_sha = hashlib.sha256((r.ROOT / corridor_path).read_bytes()).hexdigest()
    s_sha = hashlib.sha256((r.ROOT / street_path).read_bytes()).hexdigest()
    textures = [
        {"path": balcony_path, "sha256": b_sha, "name": "scene_7700801_coronation_balcony.png",
         "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source}},
        {"path": corridor_path, "sha256": c_sha, "name": "scene_7700801_water_channel_passage.png",
         "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source}},
        {"path": street_path, "sha256": s_sha, "name": "scene_7700807_celebrating_street.png",
         "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-20", "recording": source}},
    ]
    objects = [
        {"name": "coronation balcony", "texture": b_sha, "provenance": {"path": balcony_path, "sha256": b_sha},
         "parts": [{"rectangle": [0, 0, 672, 1965], "translation": [58, 58], "scale_percent": 100, "layer": 0, "flip": 0}]},
        {"name": "water channel corridor", "texture": c_sha, "provenance": {"path": corridor_path, "sha256": c_sha},
         "parts": [{"rectangle": [0, 0, 672, 1669], "translation": [1044, 58], "scale_percent": 100, "layer": 0, "flip": 0}]},
        {"name": "celebrating zoldaad street", "texture": s_sha, "provenance": {"path": street_path, "sha256": s_sha},
         "parts": [{"rectangle": [0, 0, 672, 1740], "translation": [2030, 58], "scale_percent": 100, "layer": 0, "flip": 0}]},
    ]

    script = r.SceneScript(cinema_continuous=True)
    # Venue 1: Courtyard cheers -> pan up to Balcony (dirs: 0=S, 1=N, 2=W, 3=E)
    script.initialize([378, 1137])
    script.face(200001, 0, wait=False)
    script.face(200002, 2, wait=False)
    script.music("la105_event_grandnavigation.acb")
    script.say(0)
    script.say(1)
    script.window(False, force=True)
    script.camera(378, 626, 2)
    script.face(200003, 0, wait=False)
    script.visible(200003, True)
    script.move(200003, *bxy(158, 215), 2)
    script.window(True, force=True)
    script.say(2)
    script.face(200001, 1)
    script.say(3)
    script.say(4)
    script.face(200001, 0)
    script.say(5)
    script.say(6)
    script.window(False, force=True)
    script.move(200003, *bxy(158, 165), 3, wait=False)
    script.move(200001, *bxy(175, 165), 3)
    script.visible(200001, False)
    script.visible(200003, False)

    # Venue 2: Water-Channel Corridor aftermath
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200002, False)
    for ident, d in ((200004, 1), (200005, 0), (200006, 0)):
        script.face(ident, d, wait=False)
        script.visible(ident, True)
    script.camera(1364, 626)
    script.music("la101_event_initiate.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    script.say(7)
    script.move(200005, *cxy(126, 255), 2)
    script.face(200005, 3)
    script.face(200004, 2)
    script.say(8)
    script.say(9)
    script.face(200004, 1)
    script.say(10)
    script.face(200004, 0)
    script.say(11)
    script.face(200005, 0)
    script.move(200004, *cxy(173, 365), 2)
    script.say(12)
    script.pause(15)
    script.move(200004, *cxy(173, 520), 2)
    script.visible(200004, False)

    # Shera & Soldier arrive from the stairs
    script.window(False, force=True)
    script.face(200007, 0, wait=False)
    script.face(200008, 0, wait=False)
    script.visible(200007, True)
    script.visible(200008, True)
    script.move(200007, *cxy(173, 215), 2, wait=False)
    script.move(200008, *cxy(173, 132), 2)
    script.face(200005, 1)
    script.face(200006, 1)
    script.window(True, force=True)
    script.say(13)
    script.say(14)
    script.say(15)
    script.say(16)
    script.move(200007, *cxy(173, 300), 2)
    script.face(200005, 0)
    script.face(200006, 0)
    script.say(17)
    script.say(18)
    script.say(19)
    script.say(20)
    script.say(21)

    # Venue 3: Celebrating Zoldaad Street
    script.window(False, force=True)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in (200005, 200006, 200007, 200008):
        script.visible(ident, False)
    script.face(200009, 0, wait=False)
    script.visible(200009, True)
    script.camera(2350, 626)
    script.music("la204_town_metropolis.acb")
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200009, *sxy(173, 340), 2, wait=False)
    script.camera(2350, 740, 2)
    script.window(True, force=True)
    script.say(22)
    script.move(200009, *sxy(173, 470), 2, wait=False)
    script.camera(2350, 900, 2)
    script.say(23)
    script.move(200009, *sxy(173, 620), 2, wait=False)
    script.camera(2350, 1080, 2)
    script.say(24)
    script.move(200009, *sxy(173, 760), 2, wait=False)
    script.camera(2350, 1210, 2)
    script.say(25)
    script.window(False, force=True)
    script.move(200009, *sxy(173, 940), 2)
    script.pause(20)

    native = {
        "format_version": 1033,
        "map_resource_id": "297701",
        "room_id": 17,
        "start_position": [17, 6, 19],
        "dimensions": [48, 36],
        "camera_origin": [58, 58],
        "camera_target": [378, 1137],
        "terrain": [{"xy": [x, y], "layers": [None] * 5} for y in range(36) for x in range(48)],
        "objects": objects,
        "actors": actors,
        **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All 26 exact English pages visually transcribed from DcyVjCbLOeQ:6666.25-6796.625.",
            "audio": "Verified PCM (>0.96): la105_event_grandnavigation.acb, la101_event_initiate.acb, la204_town_metropolis.acb.",
            "map": "Shared 297701 extended with room 17 (48x36) holding Balcony, Water-Channel Corridor, and Celebrating Zoldaad Street.",
        },
    }
    fields = {
        "actors": [_original_actor(name, master) for name, master in ids.items()],
        "dialogue": dialogue,
        "authored_textures": textures,
        "animation_assets": {},
        "native": native,
        "status": "Individually authored 26-page Behind Brother finale (7700807). Ready for compilation and phone verification.",
        "authoring_progress": {
            "dialogue": "26 verified English pages transcribed verbatim from DcyVjCbLOeQ:6666.25-6796.625.",
            "background": "Balcony + Water-Channel Corridor + Celebrating Zoldaad Street in 297701 room 17.",
            "runtime": "Compiled and ready to bind.",
        },
    }
    with source_lock():
        current = json.loads(r.SOURCE.read_text(encoding="utf8"))
        next(s for s in current["scenes"] if s["mission_id"] == mission).update(fields)
        r.save_source(current)
    return True
