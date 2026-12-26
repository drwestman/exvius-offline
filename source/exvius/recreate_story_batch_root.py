"""Individually authored scenes owned by the integration agent."""
import copy
import hashlib
import json
import struct

SCENE_FILES = {
    "7500901": ("397500901", "750090101", 12),
    "7500907": ("397500902", "750090102", 12),
    "7501001": ("397501001", "750100101", 9),
    "7501007": ("397501002", "750100102", 9),
    "7650101": ("397650101", "765010101", 10),
    "7650107": ("397650103", "765010301", 10),
    "7650201": ("397650201", "765020101", 11),
    "7650205": ("397650202", "765020201", 9),
    "7650208": ("397650203", "765020301", 13),
    "7650301": ("397650301", "765030101", 7),
    "7650307": ("397650302", "765030201", 11),
    "7650401": ("397650401", "765040101", 12),
    "7650407": ("397650402", "765040201", 7),
    "7650501": ("397650501", "765050101", 10),
    "7650507": ("397650502", "765050201", 10),
    "7650601": ("397650601", "765060101", 10),
    "7650607": ("397650602", "765060201", 10),
    "7650701": ("397650701", "765070101", 5),
    "7650707": ("397650702", "765070201", 10),
    "7650801": ("397650801", "765080101", 6),
    "7650806": ("397650802", "765080201", 10),
    "7650808": ("397650803", "765080301", 10),
    "8280101": ("398280101", "828010101", 5),
    "8280107": ("398280102", "828010102", 4),
    "8280201": ("398280201", "828020101", 4),
    "8280207": ("398280202", "828020102", 4),
    "8280301": ("398280301", "828030101", 4),
    "8280306": ("398280302", "828030102", 4),
    "8280308": ("398280303", "828030103", 4),
    "8280401": ("398280401", "828040101", 4),
    "8280405": ("398280402", "828040102", 4),
    "8280501": ("398280501", "828050101", 4),
    "8280507": ("398280502", "828050102", 4),
}
CAST = {"Duke": "100008400", "Mystea": "100008500", "Olif": "100008600", "Charie": "100008700"}


def scene_profile(mission):
    if mission in ("8280401", "8280405", "8280501", "8280507"):
        return {"terrain_sources": ()}
    if mission in ("7650101", "7650107", "7650501", "7650507", "7650601", "7650607", "7650701", "7650707", "7650801", "7650806", "7650808", "8280101", "8280107", "8280201", "8280207", "8280301", "8280306", "8280308"):
        return {"terrain_sources": ()}
    return None


def native_scene(value, mission):
    if mission == "7500901":
        native_monster_eradication(value)
    elif mission == "7500907":
        native_another_threat(value)
    elif mission == "7501001":
        native_legacy_great_war(value)
    elif mission == "7501007":
        native_protecting_village(value)
    elif mission == "7650107":
        native_unforgiving_hound(value)
    elif mission == "7650101":
        native_reminiscence(value)
    elif mission == "7650201":
        native_lost_travellers(value)
    elif mission == "7650205":
        native_erwins_curiosity(value)
    elif mission == "7650208":
        native_search_for_outsider(value)
    elif mission == "7650301":
        native_wadows_irritation(value)
    elif mission == "7650307":
        native_noblemans_messenger(value)
    elif mission == "7650401":
        native_thoughts_of_ruler(value)
    elif mission == "7650407":
        native_silencing_visit(value)
    elif mission == "7650501":
        native_strong_words(value)
    elif mission == "7650507":
        native_do_it_for_yourself(value)
    elif mission == "7650601":
        native_trial_of_the_beasts(value)
    elif mission == "7650607":
        native_resolution_and_recognition(value)
    elif mission == "7650701":
        native_compromise(value)
    elif mission == "7650707":
        native_doppelgangers(value)
    elif mission == "7650801":
        native_good_friends(value)
    elif mission == "7650806":
        native_ruin_depths(value)
    elif mission == "7650808":
        native_a_strange_friendship(value)
    elif mission == "8280101":
        native_a_fated_meeting(value)
    elif mission == "8280107":
        native_general(value)
    elif mission == "8280201":
        native_a_new_plan(value)
    elif mission == "8280207":
        native_a_peculiar_girl(value)
    elif mission == "8280301":
        native_beginning_dream(value)
    elif mission == "8280306":
        native_a_summons(value)
    elif mission == "8280308":
        native_coming_together(value)
    elif mission == "8280401":
        native_uncompromising_feelings(value)
    elif mission == "8280405":
        native_a_deepening_friendship(value)
    elif mission == "8280501":
        native_an_odd_young_girl(value)
    elif mission == "8280507":
        native_scorn(value)
    else:
        return False
    return True


def prepare(value, mission, pages):
    scene = next(s for s in value["scenes"] if s["mission_id"] == mission)
    source = "WWQ4jXAcRpM:"+"-".join(map(str, scene["source"]["window_seconds"]))
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": "npc"+ident+".png",
                        "provenance": ["data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT="+ident, source]}
                       for name, ident in CAST.items()]
    scene["dialogue"] = [{"display_name": name, "actor_npc_id": CAST[name], "text": text,
                          "source_seconds": seconds} for name, text, seconds in pages]
    scene["authoring_progress"] = {
        "dialogue": f"{len(pages)} complete English source pages transcribed from retained recording panels.",
        "scenery": "Intact original Exvius map502101 and its original rooms, graphics and ambient effects.",
        "runtime": "Native event authored; compilation, cumulative staging and playback pending."}
    return scene


def original_native(scene, room, dimensions, camera, actors, script, details):
    import recreate_story_scenes as r
    original = "data/client/files/common_lang/sd/map2/02/Ver25_550210100.cpk"
    scene["native"] = {
        "format_version": 1033, "room_id": room,
        "start_position": [room, round(camera[0]/58), round(camera[1]/58)],
        "dimensions": dimensions, "camera_origin": [camera[0]-320, camera[1]-568],
        "camera_target": camera,
        "existing_map": {"resource_id": "502101", "cpk": original, "format_version": 1048,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": actors, **script.finish(),
        "provenance": {"source": scene["source"],
            "dialogue": "Complete original English panels, existing four Exvius NPC names, standard native opcode8.",
            "map": f"Intact original room{room}, source registration and room choice in scene-{scene['mission_id']}-map-source.json. No map replacement.",
            "timing": "Recorded actions reconstructed with native commands. Script ticks are authored, dialogue dwell is user-controlled.",
            "termination": "Established normal op24/op67/op4/op92 completion contract.", **details}}
    scene["status"] = "Native event authored against the intact original map; compilation, staging and playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": scene["mission_id"], "pages": len(scene["dialogue"]),
                      "commands": len(scene["native"]["commands"]), "room": room}))


def ready_graphic(ident, atlas, name, asset, xy):
    import recreate_story_scenes as r
    raw = r.generated_animation_strip(asset)
    return {"event_id": ident, "event_kind": 0, "xy": [xy[0]-1, xy[1]-41],
            "image": {"atlas_id": atlas, "name": name+".png", "sha256": hashlib.sha256(raw).hexdigest(),
                "page_image_hex": struct.pack(">hh7B", 0, 0, 1, asset["frame_count"], asset["frame_ticks"], 0, 3, 0, 0).hex(),
                "page_flags_hex": "00000000", "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100],
                "generated_strip": {"animation": name, "direction_rows": 1}}}


def native_monster_eradication(value):
    import recreate_story_scenes as r
    scene = prepare(value, "7500901", [
        ("Charie", "This is the den of those monsters that have gone berserk, correct?", 2001.0),
        ("Olif", "Yes. Apparently it was an effect of the dragon's resurrection before.", 2009.0),
        ("Duke", "Just when I thought we could finally focus on the resistance...", 2014.875),
        ("Mystea", "Fret not, for all will be resolved once we mop up this place.", 2019.25),
        ("Charie", "Or would you prefer we take care of things here while you go back to the village, Duke?", 2026.125),
        ("Duke", "Why would I go back? Right now, my spear is for the protection of the village.", 2032.0),
        ("Mystea", "Hehe... Good boy. Well then, let us commence our cleanup operation.", 2038.875)])
    prior = next(s for s in value["scenes"] if s["mission_id"] == "7500606")
    scene["animation_assets"] = {name: copy.deepcopy(asset) for name, asset in prior["animation_assets"].items()
                                  if name.endswith("_ready")}
    positions = [[463, 581], [377, 754], [348, 639], [493, 727]]
    actors = [{"event_id": 200001+i, "npc_id": int(ident), "xy": [xy[0], xy[1]+522], "layer": 3}
              for i, (ident, xy) in enumerate(zip(CAST.values(), positions))]
    for i, (name, xy) in enumerate(zip(("duke_ready", "mystea_ready", "olif_ready", "charie_ready"), positions)):
        target = xy if i != 3 else [493, 697]
        actors.append(ready_graphic(200005+i, 30005+i, name, scene["animation_assets"][name], target))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([464, 808])
    script.music("la303_dungeon_cave1.acb")
    script.move(200001, *positions[0], 2, wait=False)
    script.pause(38)
    script.move(200003, *positions[2], 2, wait=False)
    script.move(200004, *positions[3], 2, wait=False)
    script.pause(22)
    script.move(200002, *positions[1], 2)
    script.add(1)
    for ident, direction in ((200001, 0), (200002, 3), (200003, 0), (200004, 1)):
        script.face(ident, direction, wait=False)
    script.window(True)
    for index in range(7):
        if index == 2:
            script.face(200002, 1)
        elif index == 4:
            script.move(200004, 493, 697, 1)
            script.face(200004, 1)
        elif index == 5:
            script.visible(200001, False)
            script.visible(200005, True)
        elif index == 6:
            for original, ready in zip(range(200002, 200005), range(200006, 200009)):
                script.visible(original, False)
                script.visible(ready, True)
        script.say(index)
    script.pause(80)
    original_native(scene, 0, [33, 32], [464, 808], actors, script, {
        "actors": "Staggered northward party entrance from below, recorded facing changes and Charie's29px north step. Source-observed raised spear followed by all four ready loops; same complete previously generated poses with measured floor alignment[-1,-41]. Failed ready-pose template matches are not used as actor motion.",
        "music": "Existing400303 la303_dungeon_cave1.acb. Original working bank unchanged.",
        "registration": "Room0:71/101 feature inliers, native source origin144.305,240.233, scale1.534. Competing room10 rejected in favor of the complete matching room0."})


def native_another_threat(value):
    import recreate_story_scenes as r
    scene = prepare(value, "7500907", [
        ("Olif", "How odd. The dragon's influence should have waned because of the seal, and yet...", 2058.375),
        ("Mystea", "I am of the same sentiment. Perhaps someone unknown is interfering with its power.", 2064.0),
        ("Charie", "Someone unknown... Wait, what exactly do you mean?", 2068.75),
        ("Olif", "I'll need to investigate a little more to answer that...", 2073.25),
        ("Duke", "Our mission is the dragon's seal. By right, anything not dragon-related really should be left to the village, but...", 2081.875),
        ("Mystea", "...Hehe. You have no intention of quitting, right?", 2086.625),
        ("Charie", "I'm not gonna quit halfway and run back to the village either. How about you, Olif?", 2092.5),
        ("Olif", "It is my obligation as priest to support Duke's decisions. You will hear no objections from me.", 2099.0),
        ("Duke", "Thanks, everyone. Just let me investigate a little more.", 2103.875)])
    actors = [{"event_id": 200001+i, "npc_id": int(ident), "xy": xy, "layer": 3}
              for i, (ident, xy) in enumerate(zip(CAST.values(), [[754, 638], [870, 580], [1102, 638], [841, 697]]))]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([986, 866])
    script.music("la306_dungeon_sewer1.acb")
    for ident, direction in ((200001, 3), (200002, 3), (200003, 2), (200004, 3)):
        script.face(ident, direction, wait=False)
    script.pause(210)
    script.add(70, script.actor(200003)+struct.pack(">4i", 5, 150, 0, 0), wait=True)
    script.window(True)
    for index in range(9):
        if index in (4, 8):
            script.face(200002, 2, wait=False)
            script.face(200004, 2)
        elif index == 6:
            script.face(200002, 3, wait=False)
            script.face(200004, 3)
        elif index == 7:
            script.move(200003, 986, 638, 1)
            script.face(200003, 2)
        script.say(index)
    original_native(scene, 7, [40, 40], [986, 866], actors, script, {
        "actors": "Recorded four-person arrangement, native ellipsis5 above Olif before dialogue, women's turns toward each speaker and Olif's116px westward approach. No unobserved entrance or departure.",
        "music": "Existing400306 la306_dungeon_sewer1.acb. Original working bank unchanged.",
        "registration": "Room7:160/208 feature inliers, source origin666.385,297.521, scale1.535. Original room has ambient effect without exploration NPCs."})


def generated_graphic(ident, atlas, name, asset, xy, *, index=None, visible=False, rows=1):
    import recreate_story_scenes as r
    frame = index is not None
    raw = r.generated_animation_frames(asset)[index] if frame else r.generated_animation_strip(asset, direction_rows=rows)
    spec = {"animation": name, **({"index": index} if frame else {"direction_rows": rows})}
    return {"event_id": ident, "event_kind": 0, "xy": xy,
        "image": {"atlas_id": atlas, "name": name+(f"_{index}" if frame else "")+".png",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0 if frame else 1, 0 if frame else asset["frame_count"],
                0 if frame else asset["frame_ticks"], 0, 3, int(visible), 0).hex(),
            "page_flags_hex": "00000000", "event_fields": [*asset["frame_size"], 0, 0, 0, 0, 100],
            "generated_frame" if frame else "generated_strip": spec}}


def authored_asset(path, groups, size, pivots, target, ticks, report, source):
    import recreate_story_scenes as r
    rgba = r.np.array(r.Image.open(r.ROOT/path).convert("RGBA"))
    _, _, stats, _ = r.cv2.connectedComponentsWithStats((rgba[:, :, 3] > 4).astype(r.np.uint8))
    return {"path": path, "sha256": hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest(),
        "alpha_threshold": 4, "frame_count": len(groups), "frame_component_groups": groups,
        "components": {str(i): stats[i].tolist() for group in groups for i in group},
        "frame_size": size, "source_pivots": pivots, "target_pivot": target,
        "normalization": "uniform", "frame_ticks": ticks,
        "ownership": "Explicit complete two-dimensional body, spear and effect ownership, with associated detached rays. No row, column, grid or gap partitions. Distant generated haze is unowned background; the complete bright silhouettes remain within source bounds.",
        "provenance": {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
            "recording": source, "generation": "One complete animation in one native imagegen call through Codex CLI.",
            "generation_report": report, "limitations": "Generated reference adaptation, not archive pixels. Raw source halos and recovery-weapon limitations are retained in the generation report."}}


def native_legacy_great_war(value):
    import recreate_story_scenes as r
    scene = prepare(value, "7501001", [
        ("Duke", "The monsters here aren't the kind you usually see in this area.", 2119.875),
        ("Olif", "Hmm... I have a bad feeling about this.", 2123.125),
        ("Charie", "Is this feeling...about whatever's making the monsters go berserk?", 2126.625),
        ("Mystea", "...Father Olif, if memory serves, these ruins have existed since the great war 700 years ago.", 2131.25),
        ("Olif", "Which would make them...legacies of the war, then...?", 2135.0),
        ("Duke", "Tell me more.", 2135.875),
        ("Olif", "As you both know, there was once a great war in Paladia that split the world into two.", 2144.125),
        ("Charie", "The war between Emperor Aldore and Hess...?", 2146.625),
        ("Olif", "Yes. Though the Emperor wiped out most of Hess' legacy, not all of it has been discovered yet.", 2152.0),
        ("Mystea", "And there may be something among them that can cause monsters or animals to go berserk...", 2156.875),
        ("Duke", "Is there any chance some of those ruins could've been awakened by the dragon's resurrection or the impact on the seal?", 2163.375),
        ("Olif", "It is a distinct possibility.", 2165.5),
        ("Duke", "So that makes it even more important that we take care of this matter now.", 2169.625),
        ("Charie", "Agreed! Anything to do with the dragon's seal is totally under our jurisdiction!", 2175.125),
        ("Mystea", "Heh... Well, it's not like we would've left it alone even if it had nothing to do with the seal.", 2180.0),
        ("Olif", "My sentiments exactly.", 2181.875),
        ("Duke", "This'll probably be a tough fight, but I'm confident we can take it. I have faith in all of you.", 2186.75)])
    strike = authored_asset("data/events/art/7501001-duke-spear-strike-animation.png",
        [[11], [9], [2], [1], [23], [25], [30, 36], [42], [67], [70], [73], [72]],
        [174, 400], [[157, 447], [396, 447], [632, 447], [868, 447],
                    [157, 959], [396, 959], [632, 959], [868, 959],
                    [158, 1380], [396, 1380], [622, 1377], [868, 1377]],
        [87, 350], 15, "build/release/beta/r55/scene-7501001-strike-generation.json",
        "WWQ4jXAcRpM:2109.125-2113.5")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "7500606")
    scene["animation_assets"] = {name: copy.deepcopy(asset) for name, asset in prior["animation_assets"].items()
                                  if name in ("mystea_ready", "olif_ready", "charie_ready")}
    scene["animation_assets"]["duke_strike"] = strike
    positions = [[551, 1538], [464, 1624], [614, 1688], [522, 1770]]
    actors = [{"event_id": 200001+i, "npc_id": int(ident), "xy": xy, "layer": 3, "initial_visible": False}
              for i, (ident, xy) in enumerate(zip(CAST.values(), positions))]
    for i, name in enumerate(("mystea_ready", "olif_ready", "charie_ready")):
        actor = ready_graphic(200005+i, 30005+i, name, scene["animation_assets"][name], positions[i+1])
        actor["image"]["page_image_hex"] = struct.pack(">hh7B", 0, 0, 1, 4, 12, 0, 3, 1, 0).hex()
        actors.append(actor)
    # The original native sheet supplies the final side/front recovery views.
    # This avoids substituting the generated recovery's indistinct short shaft.
    for index in range(10):
        actors.append(generated_graphic(200010+index, 30010+index, "duke_strike", strike,
                                        [517, 1294], index=index, visible=index == 0))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([609, 1765])
    script.music("la104_event_wrongness.acb")
    script.face(200001, 1)
    for index in range(10):
        script.pause(15)
        script.visible(200010+index, False)
        if index < 9:
            script.visible(200011+index, True)
    script.visible(200001, True)
    script.face(200001, 3)
    script.pause(15)
    script.face(200001, 0)
    script.pause(15)
    for original, ready in zip(range(200002, 200005), range(200005, 200008)):
        script.visible(ready, False)
        script.visible(original, True)
        script.face(original, 1, wait=False)
    script.pause(190)
    script.window(True)
    for index in range(17):
        if index == 1:
            script.move(200003, 614, 1631, 1)
            script.face(200003, 1)
        elif index == 3:
            script.face(200002, 3)
        elif index == 4:
            script.face(200003, 2)
        elif index == 5:
            script.move(200001, 551, 1567, 1)
            script.face(200001, 0)
        elif index == 7:
            script.move(200004, 522, 1712, 1)
            script.face(200004, 1)
        elif index == 8:
            script.face(200003, 0)
        elif index == 9:
            script.face(200002, 1)
        elif index == 11:
            script.face(200003, 1)
        elif index == 12:
            script.music("la102_event_gathering.acb")
        elif index == 13:
            script.move(200004, 522, 1684, 1)
            script.face(200004, 1)
        elif index == 14:
            script.face(200002, 3)
        elif index == 15:
            script.face(200003, 2)
        script.say(index)
    original_native(scene, 1, [21, 50], [609, 1765], actors, script, {
        "actors": "Original four NPCs, Olif's northward approach, Duke's29px south step and Charie's two north steps. Complete generated spear-thrust/slash states supply the missing opening action, followed by original side/front recovery poses. Source weapon tip is part of Duke's spear, not an invented enemy.",
        "effects": "Twelve-frame complete generated source, whole-body/weapon/effect ownership; first ten states are used, original native character graphics supply final recovery. Broad source haze is excluded by complete2D ownership. Generated slash shape differs slightly from recording; report retained.",
        "music": "Silent PCM comparison proves wrongness early(0.996 at2120), then gathering after the resolution(0.984 at2175). Correct order differs from the old draft plan. Banks unchanged. scene-7501001-music-source.json.",
        "registration": "Original room1,36/64 feature inliers, source origin288.708,1196.601, scale1.536. Original conditional exploration events retained unchanged."})


def native_protecting_village(value):
    import recreate_story_scenes as r
    scene = prepare(value, "7501007", [
        ("Duke", "Is it...over?", 2194.25),
        ("Mystea", "The atmosphere...has changed?", 2197.625),
        ("Olif", "Yes, I can feel it too. The air of danger enshrouding the area has dissipated for now.", 2203.125),
        ("Charie", "Woohoo! We've just achieved another great feat, haven't we?", 2208.875),
        ("Mystea", "Oh, Charie...you're just like a kid.", 2211.875),
        ("Duke", "Don't get too excited, or Mystea will start cracking wise again.", 2214.75),
        ("Olif", "I see nothing wrong in rejoicing over an achievement.", 2218.0),
        ("Duke", "...You're right. Still, this is only the beginning.", 2223.5),
        ("Duke", "Whether it's Aldore's domination or resurrected monsters... I'll stand against anything that threatens the village", 2229.375),
        ("Duke", "That's the reason I wield this spear. Are you guys with me?", 2233.875),
        ("Mystea", "Heh... Did you even need to ask? After all this time?", 2237.5),
        ("Charie", "Every time you collapse, I'll refresh you with my healing dances!", 2240.625),
        ("Olif", "To face not merely ancient legends, but forthcoming threats as well... Quite the lucky ones, aren't we?", 2249.0),
        ("Olif", "To Duke, and everyone here. I offer my support and assistance, for as long as I am able to keep up.", 2254.5),
        ("Duke", "You're not old enough to be talking like a frail old man yet, you know.", 2258.75),
        ("Olif", "Well, when I think back about how much you three have grown, I cannot help but...", 2265.5),
        ("Mystea", "It's very much like a priest to care for us so.", 2267.625),
        ("Charie", "All right then, let's head back!", 2270.25),
        ("Duke", "Back to Dragon's Village, the place we've sworn to protect...!", 2276.0)])
    speaking = authored_asset("data/events/art/7501007-duke-speaking-animation.png",
        [[2], [6], [5], [4]], [108, 174], [[310, 568], [839, 568], [1380, 568], [1917, 567]],
        [54, 162], 18, "build/release/beta/r55/scene-7501007-speaking-generation.json",
        "WWQ4jXAcRpM:2233.875")
    prior = next(s for s in value["scenes"] if s["mission_id"] == "7500606")
    scene["animation_assets"] = {name: copy.deepcopy(asset) for name, asset in prior["animation_assets"].items()
                                  if name.endswith("_ready")}
    scene["animation_assets"]["duke_speaking"] = speaking
    positions = [[436, 464], [348, 523], [522, 581], [436, 610]]
    actors = [{"event_id": 200001+i, "npc_id": int(ident), "xy": xy, "layer": 3, "initial_visible": False}
              for i, (ident, xy) in enumerate(zip(CAST.values(), positions))]
    for i, name in enumerate(("duke_ready", "mystea_ready", "olif_ready", "charie_ready")):
        actor = ready_graphic(200005+i, 30005+i, name, scene["animation_assets"][name], positions[i])
        actor["image"]["page_image_hex"] = struct.pack(">hh7B", 0, 0, 1, 4, 12, 0, 3, 1, 0).hex()
        actors.append(actor)
    actors.append(generated_graphic(200009, 30009, "duke_speaking", speaking, [435, 408]))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([493, 645])
    script.music("la308_dungeon_way1.acb")
    script.pause(180)
    script.visible(200005, False)
    script.visible(200001, True)
    script.face(200001, 1)
    script.window(True)
    for index in range(19):
        if index == 1:
            script.visible(200006, False)
            script.visible(200002, True)
            script.face(200002, 1)
        elif index == 2:
            for original, ready in ((200003, 200007), (200004, 200008)):
                script.visible(ready, False)
                script.visible(original, True)
                script.face(original, 1, wait=False)
        elif index == 3:
            script.move(200004, 436, 552, 1)
            script.face(200004, 2)
        elif index == 4:
            script.face(200002, 3)
        elif index == 5:
            script.face(200001, 0, wait=False)
            script.face(200004, 1)
        elif index == 6:
            script.move(200003, 522, 552, 1)
            script.face(200003, 1)
        elif index == 9:
            script.visible(200001, False)
            script.visible(200009, True)
        elif index == 10:
            script.face(200002, 1)
        elif index == 12:
            script.move(200003, 522, 464, 1)
            script.face(200003, 1)
        elif index == 13:
            script.face(200003, 0)
        elif index == 14:
            script.visible(200009, False)
            script.visible(200001, True)
            script.face(200001, 3)
        elif index == 15:
            script.face(200003, 2)
        elif index == 16:
            script.face(200002, 3)
        elif index == 17:
            script.face(200003, 0, wait=False)
            script.face(200001, 0)
        script.say(index)
    script.window(False, force=True)
    script.pause(80)
    original_native(scene, 3, [31, 21], [493, 645], actors, script, {
        "actors": "Four source-specific ready poses settle individually. Charie cheers after her58px approach, Olif advances29then88px, and Mystea turns with the speakers. Duke's raised-spear speaking hold uses its own complete four-frame reference animation, then returns to original east/front poses. Failed special-pose template coordinates are rejected, not used as movement.",
        "camera": "Recorded fixed camera; at2277.5 the cinema panel closes to reveal the lower room. The aligned upper bridge remains fixed, so no invented final pan or departure is added.",
        "music": "Existing400308 la308_dungeon_way1.acb. Original working bank unchanged.",
        "registration": "Original room3:34/69 feature inliers, source origin173.401,77.468, scale1.535. Whole original room and its ambient effect retained."})


def native_unforgiving_hound(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650107")
    source = "hER_2pn8KYA:148.5-220.75"
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Kunshira", 100010600), ("Wadow", 100010800))]
    pages = [
        (156.875, "Kunshira", "*Huff...huff...*"),
        (160.25, "Wadow", "Isn't it time you dropped this pretense of being a Natura?"),
        (171.125, "Kunshira", "Y-you're...King Yashka's personal guard..."),
        (176.0, "Wadow", "Even from a distance, I could tell it was you right away."),
        (179.375, "Wadow", "You run far too slow for a Natura."),
        (186.0, "Wadow", "I will never accept an outsider like you serving as aide to our king."),
        (193.125, "Kunshira", "Me, an outsider...!? Surely you realize that we are all the same, living on the same land."),
        (198.375, "Kunshira", "Besides, King Yashka personally welcomed me into the Natura tribe."),
        (206.375, "Wadow", "Even if my king accepts you, I do not. My job is to protect my lord, and that means watching out for suspicious elements...like you."),
        (211.625, "Kunshira", "But, we both have King Yashka's best interests at heart..."),
        (215.125, "Wadow", "...We'll see about that.")]
    ids = {"Kunshira": "100010600", "Wadow": "100010800"}
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                          for t, name, text in pages]
    path = "data/events/art/7650107-gungan-hillside-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": source, "generation_report": "build/release/beta/r55/scene-7650107-background-generation.json",
        "limitations": "Generated complete video-reference landscape. Tree contours and small grass details differ; terrain below the recorded dialogue framing is an explicit continuation. Not recovered archive pixels."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650107_hillside.png",
                                  "sha256": digest, "provenance": provenance}]
    scene["backdrop"] = {"bounds_native": [58, 58, 698, 1194], "texture_name": "scene_7650107_hillside.png",
                         "provenance": provenance}
    # Video's capture chrome ends at38normalized pixels. The original hall
    # registration proves independent native scales1.538and1.718 for this recording.
    def position(x, y):
        return [round(58+x*1.538), round(58+(y-38)*1.718)]
    kunshira = position(204, 268)
    kunshira_final = position(171, 268)
    wadow_arrived = position(204, 318)
    wadow_final = position(91, 285)
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": kunshira, "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [wadow_arrived[0], 1136],
               "layer": 3, "initial_visible": False}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.face(200001, 2)
    script.pause(100)
    script.window(True)
    script.say(0)
    script.say(1)
    script.move(200001, *kunshira_final, 1, wait=False)
    script.visible(200002, True)
    script.move(200002, *wadow_arrived, 2)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    script.say(2)
    script.say(3)
    script.move(200002, *wadow_final, 2)
    script.face(200001, 2, wait=False)
    script.face(200002, 3)
    for index in range(4, 11):
        script.say(index)
    script.pause(70)
    scene["native"] = {
        "format_version": 1033, "map_resource_id": "297651", "room_id": 1001,
        "start_position": [1001, 6, 9], "dimensions": [14, 22],
        "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(14)],
        "objects": [{"name": "complete Gungan hillside", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58],
                       "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Eleven complete original English panels with native opcode8 and existing Kunshira/Wadow names.",
            "actors": "Original npc100010600 and npc100010800. Their own original front/back direction rows are upright, side rows quadruped; no separate standing substitute or generated character. Source152 matches Kunshira at19.912RGB error;171.125 standing pose0 at20.750. Wadow's upright back pose and quadruped side pose match16.8/16.5. Unresolved156.875 and incorrect610 matches are rejected.",
            "movement": "Kunshira shifts west before turning south toward the entering Wadow. Wadow's voice begins offscreen, he approaches north, then moves west/north and faces east. Both hold through the last challenge; no invented final departure.",
            "camera": "Fixed camera confirmed967-1092source inliers across opening and outcome. No zoom or camera pan. ScaleX1.538/scaleY1.718 and capture-chrome offset are explicit measurements, not default video assumptions.",
            "scenery": provenance,
            "music": "Existing400302 la302_dungeon_forest1.acb, no working bank replacement.",
            "timing": "Native movement ticks are an authored reconstruction. Dialogue dwell remains player-controlled.",
            "termination": "Established normal op24/op67/op4/op92 completion contract."}}
    r.extend_native_canvas(scene["native"], 24)
    scene["authoring_progress"] = {"dialogue": "Eleven source-checked English pages.",
        "scenery": "Complete generated hillside and original characters ready.",
        "runtime": "Native scene authored; compilation, staging and playback pending."}
    scene["status"] = "Native Unforgiving Hound authored with original beast-person forms and complete English dialogue."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650107", "pages": 11, "commands": len(script.commands)}))


def native_reminiscence(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650101")
    source = "hER_2pn8KYA:1.125-82.75"
    scene["plan"]["observed_cast"] = ["Kunshira", "Wadow", "Fina", "Sakura"]
    scene["plan"]["camera_plan"] = "Original hall, white recollection transition, then measured539.5native-pixel westward field pan and Kunshira's run. Both original event resource IDs retained. Recorded battle footage excluded."
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Kunshira", 100010600), ("Wadow", 100010800), ("Sakura", 100000610))]
    pages = [
        (5.75, "???", "*Growl*", "100010800"),
        (10.0, "Fina", "Wh-what? Why are you angry?", None),
        (14.875, "???", "There is a legend passed down in Gungan about Hess's angel of death.", "100010800"),
        (22.25, "???", "It's the story of a cold-blooded woman who tried to completely destroy Gungan, all with a smile on her face.", "100010800"),
        (26.75, "???", "And you look just like her... Who or what are you?!", "100010800"),
        (31.375, "Kunshira", "Wadow, please stop. You are frightening our guests.", "100010600"),
        (38.875, "Kunshira", "I apologize Fina. He's always like this.", "100010600"),
        (44.25, "Fina", "He's always this angry? How scary...", None),
        (48.625, "Wadow", "*Growl*", "100010800"),
        (55.375, "Kunshira", "Haha. He does seem that way, doesn't he? He was the same way when I first met him.", "100010600"),
        (61.125, "Kunshira", "Actually, he may have been even scarier back then.", "100010600")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          **({"actor_npc_id": npc} if npc else {"native_teller": True})}
                         for t, name, text, npc in pages]
    fina_source = json.loads((r.ROOT/"build/release/beta/r55/scene-7650808-fina-original-actions.json").read_bytes())
    fina = copy.deepcopy(fina_source["assets"]["idle"])
    scene["animation_assets"] = {"fina_idle": fina}
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver25_550320200.cpk"
    # This winning repaired package contains the original hall room6.
    archive, members = r.package(original)
    _, _, original_rooms, _ = r.original_map_reader()(archive.file_bytes(members["map.bin"]))
    if any(room[0] in (1000, 1001) for room in original_rooms):
        raise ValueError("Authored Gungan room IDs collide with the intact original map")
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [712, 551], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [725, 628], "layer": 3},
              {"event_id": 200003, "npc_id": 100000610, "xy": [615, 524], "layer": 3,
               "event_fields": [64, 64, 23, 52, 58, 58, 182]},
              generated_graphic(200004, 30004, "fina_idle", fina, fina_source["reminiscence_initial_xy"], visible=True, rows=4)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([732, 671])
    script.music("la205_town_desertedmetropolis1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 0)
    script.window(True)
    for index in range(11):
        if index == 6:
            script.face(200001, 2, wait=False)
            script.face(200002, 1, wait=False)
            script.face(200003, 3, wait=False)
            script.move(200004, *fina_source["reminiscence_retreated_xy"], 1)
        script.say(index)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.window(False, force=True)
    script.pause(45)
    # Original opcode119 selects progress1, then room and grid coordinates.
    # The old script stops here; only the recollection part completes the mission.
    script.add(119, struct.pack(">4i", 1, 1000, 20, 13))
    path = "data/events/art/7650101-recollection-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": "hER_2pn8KYA:68-76",
        "generation_report": "build/release/beta/r55/scene-7650101-recollection-generation.json",
        "limitations": "Generated continuous video-reference panorama. Source trees and cliff positions retained from registered guide, but texture and contour differences remain. Missing source patches are explicit generated repairs, not archive pixels."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650101_recollection.png",
                                  "sha256": digest, "provenance": provenance}]
    memory = r.SceneScript()
    memory.initialize([918, 626])
    memory.music("la302_dungeon_forest1.acb")
    memory.face(200001, 2)
    memory.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    memory.camera(378, 626, 1, wait=False)
    memory.move(200001, -116, 682, 3, wait=False)
    memory.pause(420)
    memory.add(1)
    forest = {"format_version": 1033, "script_binding": ["397650102", "765010201", r.resource_versions()["397650102"]],
        "map_resource_id": "297651", "room_id": 1000, "start_position": [1000, 20, 13],
        "dimensions": [24, 22], "camera_origin": [598, 58], "camera_target": [918, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(24)],
        "objects": [{"name": "complete recollection panorama", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 1170, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [1508, 682], "layer": 3}],
        **memory.finish(),
        "provenance": {"source": "hER_2pn8KYA:68-76",
            "camera": "Original69-75 source registration gives58.5normalized-pixel west steps per second,885-1377inliers. Native camera travels540px west over the complete panorama.",
            "actors": "Original Kunshira NPC graphic runs from beyond the right edge toward the west as recorded. Complete reference positions define the route. RGB template candidates with incorrect facing/positions are retained as rejected diagnostics, not accepted coordinates. Exact gait/scale playback remains pending.",
            "termination": "Second original script resource performs the normal native completion only after the field run. Recorded battle banner and battle footage are excluded from this cutscene recreation."}}
    r.extend_native_canvas(forest, 24)
    scene["native"] = {
        "format_version": 1033, "room_id": 6, "start_position": [6, 12, 10], "dimensions": [24, 26],
        "camera_origin": [412, 103], "camera_target": [732, 671],
        "existing_map": {"resource_id": "503202", "cpk": original, "format_version": 1045,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": actors, "commands": script.commands, "label_command_indices": [],
        "handoff_command_index": len(script.commands)-1, "additional_event_parts": [forest],
        "provenance": {"source": source,
            "cast": "Four source characters only. Lasswell in the old plan is rejected: no visible Lasswell is present. Original Kunshira and Wadow use their own upright front/back and quadruped side views; second Sakura uses original64px/7-column sheet at the recorded182percent. Fina now uses complete ORIGINAL recording poses recovered against the later vacated same hall. Their measured native1.538/1.718projection corrects the earlier oversized generated figure, preserving her recorded ground and26pixelretreat. Exact scene-local English teller retained, no invented NPCmaster.",
            "dialogue": "Eleven complete source English pages. Wadow's first four utterances retain???, his name is shown only after Kunshira introduces it. Standard native opcode8 only.",
            "map": "Original hall room6,89/179feature inliers, source scaleX1.538/Y1.718 and origin411.638,102.590. Winning existing repaired CPK is retained unchanged.",
            "movement": "Kunshira and Wadow turn between their original forms, Sakura turns right, Fina retreats26native pixels while still looking right. No invented actor entrance or departure.",
            "music": "Original400205 desertedmetropolis bank silently correlates0.829at40and0.844at58; forest400302follows the recollection. Working banks unchanged.",
            "handoff": "Pinned original opcode119 target1fcc0d0 reads progress,room,x,y and enters native state19. Existing op_mission_data.cpp explicit phase mapping binds503202/397650101 then297651/397650102. Both authoritative Exvius script IDs retained; no empty extra script or phase skip.",
            "timing": "Native turns, run and transition ticks are authored from the recording, not recovered original bytecode. Playback remains pending."}}
    scene["authoring_progress"] = {"dialogue": "Eleven source-checked English pages, unknown-name reveal preserved.",
        "scenery": "Original hall and complete generated recollection panorama, original three NPCs and recovered whole original Fina ready.",
        "runtime": "Both native event parts authored; compilation, staging and playback pending."}
    scene["status"] = "Native Reminiscence authored as both original Exvius script parts, with the intact hall and recorded recollection transition."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650101", "pages": 11, "event_parts": 2,
                      "commands": [len(script.commands), len(forest["commands"])]}))


def native_lost_travellers(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650201")
    source = "hER_2pn8KYA:222.375-320.625"
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Kunshira", 100010600), ("Erwin", 100010900))]
    pages = [
        (232.625, "Kunshira", '...First it was "outsider," then it was "imposter"...'),
        (238.25, "Kunshira", "I was truly happy when King Yashka saved me, but..."),
        (245.0, "Kunshira", "...What do I have to do to be accepted as a Natura...?"),
        (248.25, "Kunshira", "Who goes there!?"),
        (254.875, "???", "Whoa! A talking cat!"),
        (268.625, "???", "...Ah, I'm very sorry. You're one of the beastmen of Gungan, right?"),
        (274.625, "???", "I was just surprised... Please don't be offended."),
        (279.875, "???", "My name is Erwin. And you are?"),
        (285.125, "Kunshira", "I'm Kunshira. And I'm sorry for surprising you."),
        (291.375, "Erwin", "I'm so glad I finally found someone to talk to, Kunshira."),
        (298.375, "Erwin", "I've just arrived here, and if you don't mind, could you show me around Gungan?"),
        (305.375, "Kunshira", "(What's his purpose here? I've never seen anyone like him in these parts. What if he's some shady character...?)"),
        (312.625, "Kunshira", "(...No. It's wrong to judge someone just because they're an outsider. I should know that...)"),
        (319.5, "Kunshira", "Sure. I'll show you around.")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name,
                          "actor_npc_id": "100010600" if name == "Kunshira" else "100010900", "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = 14
    scene["plan"]["camera_plan"] = "Full-height opening walk. Pan653native pixels north to Erwin, then follow his southward approach back to the initial view. Kunshira takes a29px north step before her introduction. No departure before the final fade."
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver24_550310300.cpk"
    script = r.SceneScript()
    script.initialize([326, 2111])
    script.music("la310_dungeon_bog1.acb")
    script.pause(90)
    script.move(200001, 290, 2004, 2)
    script.face(200001, 0)
    script.pause(50)
    script.window(True)
    script.cinema_continuous = True
    for index in range(14):
        if index == 3:
            script.face(200001, 1)
        elif index == 4:
            script.camera(326, 1458, 1)
        elif index == 5:
            script.move(200002, 290, 1772, 1, wait=False)
            script.camera(326, 2111, 1)
            script.face(200002, 0)
        elif index == 8:
            script.move(200001, 290, 1975, 1)
            script.face(200001, 1)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 1, "start_position": [1, 5, 34],
        "dimensions": [13, 45], "camera_origin": [6, 1543], "camera_target": [326, 2111],
        "existing_map": {"resource_id": "503103", "cpk": original, "format_version": 1048,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [290, 1458], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010900, "xy": [290, 1119], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Fourteen complete original English pages recovered by the existing Windows OCR scanner with manually confirmed451-685panel bounds, then read against the retained source contact. Blue forest defeated the automatic pause/blue-panel detector. No dialogue was invented. Erwin retains???through his self-introduction.",
            "map": "Intact original503103 room1, original blue forest, complete giant branches and original parallax op114records unchanged. Room1and2have identical matching terrain and only their original ambient controller. Final95/188inliers, reveal127/277inliers.",
            "camera": "Original-map registration resolves native origin[6.414,1543.255]at304and[4.780,890.382]at254.875. Source-to-source matches against repeated branches gave a false west/south shift and are explicitly rejected. Actual route is653px north, then back south following Erwin. No extra map or invented scenery.",
            "actors": "Original Kunshira and Erwin. Clear template fits range14.28-22.26RGB error. Kunshira walks south from the empty north opening, turns to the voice, then steps29px north when introducing herself. Erwin walks653px south while the camera follows, preserving his recorded screen position. Unreliable offscreen and breathing-pose candidates are rejected.",
            "music": "Existing400310 la310_dungeon_bog1.acb, original working bank unchanged.",
            "timing": "Authored native walk/camera timing from the recording, with normal user-controlled dialogue dwell.",
            "termination": "Established normal op24/op67/op4/op92 completion, no invented final departure."}}
    scene["authoring_progress"] = {"dialogue": "Fourteen full source pages checked; previously missing scan evidence reconciled.",
        "scenery": "Original native forest and both original NPCs, no generated scenery needed.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Lost Travellers authored with the complete opening, Erwin reveal, camera follow and fourteen English pages."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650201", "pages": 14, "commands": len(script.commands)}))


def native_erwins_curiosity(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650205")
    source = "hER_2pn8KYA:385.75-479.25"
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Kunshira", 100010600), ("Erwin", 100010900))]
    pages = [
        (394.5, "Erwin", "While I was lost and wandering, I came across some intriguing ruins."),
        (402.5, "Erwin", "My curiosity piqued, I thought of going in to take a closer look, but..."),
        (407.875, "Erwin", "I couldn't even get past the entrance. What's that all about?"),
        (416.0, "Kunshira", "Ah, you speak of the ruins in the jungle... I'm impressed you made it out that far."),
        (421.375, "Kunshira", "There are several ruins though. Which one are you talking about?"),
        (431.375, "Erwin", "Well... There were two empty thrones on either side of the door, as I recall."),
        (437.5, "Kunshira", "Ah, that structure is from before the conflict between Shibyra and Natura."),
        (444.875, "Kunshira", "If the two races don't work together, you can't even enter the ruins, much less survive its traps, I've heard."),
        (451.0, "Kunshira", "But now, the two races aren't getting along...so no one knows what's inside."),
        (456.625, "Erwin", "Hmm. That's a rather elaborate design for a ruin, isn't it?"),
        (462.875, "Kunshira", "Yes, indeed. It's as if there's treasure behind those doors."),
        (472.0, "Erwin", "Treasure... I like the sound of that. Now I'm even more interested...")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": "100010600" if name == "Kunshira" else "100010900"}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Original forest room11. Eastward opening follow1044native pixels, first dialogue during the last part of the walk, fixed conversation, then642native-pixel eastward follow behind the original foreground tree before fading."
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver24_550310300.cpk"
    script = r.SceneScript()
    script.initialize([354, 630])
    script.music("la310_dungeon_bog1.acb")
    script.face(200001, 3, wait=False)
    script.face(200002, 3)
    script.move(200001, 1120, 581, 1, wait=False)
    script.move(200002, 982, 550, 1, wait=False)
    script.camera(1140, 630, 1)
    script.window(True)
    script.cinema_continuous = True
    script.say(0, wait=False)
    script.move(200001, 1422, 581, 1, wait=False)
    script.move(200002, 1248, 550, 1, wait=False)
    script.camera(1399, 630, 1, wait=False)
    script.add(1)
    script.face(200001, 2)
    for index in range(1, len(pages)):
        script.say(index)
    script.window(False, force=True)
    script.move(200001, 2064, 581, 1, wait=False)
    script.move(200002, 1890, 550, 1, wait=False)
    script.camera(2040, 630, 1)
    scene["native"] = {"format_version": 1033, "room_id": 11, "start_position": [11, 6, 10],
        "dimensions": [44, 24], "camera_origin": [34, 62], "camera_target": [354, 630],
        "existing_map": {"resource_id": "503103", "cpk": original, "format_version": 1048,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "common_resource_ids": ["5111001"],
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [334, 581], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010900, "xy": [196, 550], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Twelve complete original English pages read from source contact. Twenty-three detector hits contained partial typing states and duplicate panels, not23utterances. Original English names and standard native opcode8 preserved.",
            "map": "Original503103 room11,44x24, with315original map objects. Complete native-object render matches52of89features at416seconds. Tile-only room5candidate is rejected because its complete original object layout is visibly different. No generated scenery or replacement map.",
            "camera": "Original map registrations:387origin34.221,61.729(58inliers);390origin427.260,61.399(72);416origin1078.536,61.231(52);478origin1720.142,61.594(96). Measured scaleX1.538/Y1.719-1.721. Repeated-tree source-to-source387/390/478fits are rejected. Actual camera moves east1044px, holds for speech, then east642px.",
            "actors": "Original Kunshira600 and Erwin900 field sheets at186percent. Source387east-facing fits21.89/13.14RGB error;416west-facing Kunshira21.26and east-facing Erwin14.77. Kunshira turns west toward Erwin after their opening approach. Both depart east behind the intact foreground trunk. Occluded390/478Kunshira candidates are rejected.",
            "ambient": "Original room11controller calls native mist/anime from map_effect.ssbp. Verified common resource5111001 mounts the existing tutorial map-effect bank through the established native resource mechanism. Original1048controller bytes are retained, not copied into an incompatible event format.",
            "music": "Existing400310 la310_dungeon_bog1.acb, working bank unchanged.",
            "timing": "First speech overlaps the last opening walk as recorded. Native movement ticks are authored from source geometry; dialogue dwell remains user-controlled. Playback pending.",
            "termination": "Native cinema closes before the eastward departure. Normal op24/op67/op4/op92 completion follows the final black fade."}}
    scene["authoring_progress"] = {"dialogue": "Twelve complete source English pages, duplicate typing states reconciled.",
        "scenery": "Intact original room11, both original NPCs and explicit original mist dependency.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Erwin's Curiosity authored with both eastward camera follows and complete source dialogue."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650205", "pages": len(pages), "commands": len(script.commands)}))


def native_search_for_outsider(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650208")
    source = "hER_2pn8KYA:481.875-567.5"
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Kunshira", 100010600), ("Erwin", 100010900))]
    pages = [
        (486.5, "Erwin", "If it's a matter of the Shibyra and the Natura working together..."),
        (493.0, "Erwin", "Then we just need you and someone of the other race so we can get inside the ruin."),
        (500.625, "Kunshira", "...Well, I'm not sure about that. I might not be of much use to you."),
        (503.875, "Erwin", "And why not?"),
        (510.25, "Kunshira", "...I left the Shibyra tribe to join the Natura."),
        (517.25, "Kunshira", "I can't go back to the Shibyra, but the Natura don't think kindly of me, either."),
        (523.25, "Kunshira", "I'm not welcomed by either race. That's why."),
        (529.625, "Erwin", "I see. But this will be the key to entering that ruin..."),
        (534.75, "Kunshira", "How so?"),
        (539.625, "Erwin", "I have a feeling that what I'm looking for lies in that ruin, you see."),
        (548.125, "Erwin", "I'll look around some more, and when I'm sure it's the place, I'll be there."),
        (555.75, "Erwin", "I hope you'll lend me a hand when that happens. Thank you for showing me around."),
        (559.125, "Kunshira", "Huh, but I'm...!"),
        (566.375, "Kunshira", "...")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": "100010600" if name == "Kunshira" else "100010900"}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Static original tree clearing, then232native-pixel southward pan after Erwin's assertion. Erwin walks348px south, turns back to speak, then leaves alone. Kunshira hesitates, walks115px south and pauses before the fade."
    scene["plan"]["storyboard"][2]["action"] = "Erwin walks south ahead, turns back for two pages, then leaves. Kunshira hesitates, takes a short southward walk and remains alone."
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver24_550310300.cpk"
    script = r.SceneScript()
    script.initialize([499, 571])
    script.music("la303_dungeon_cave1.acb")
    script.face(200001, 2, wait=False)
    script.face(200002, 3)
    script.pause(90)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 10:
            script.face(200001, 0, wait=False)
            script.move(200002, 405, 812, 1, wait=False)
            script.camera(499, 803, 1)
            script.face(200002, 1)
        elif index == 12:
            script.move(200002, 405, 1276, 1, wait=False)
        elif index == 13:
            script.add(1)
            script.pause(70)
            script.move(200001, 522, 579, 1)
            script.face(200001, 0)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 12, "start_position": [12, 9, 8],
        "dimensions": [17, 32], "camera_origin": [179, 3], "camera_target": [499, 571],
        "existing_map": {"resource_id": "503103", "cpk": original, "format_version": 1048,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "common_resource_ids": ["5111001"],
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [522, 464], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010900, "xy": [405, 464], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Fourteen complete original English pages checked against retained source contacts, including the final ellipsis missed by OCR's minimum-white-pixel threshold. The earlier ellipsis is the typing prefix of'I left', not a separate utterance. Standard native opcode8 and original Exvius NPC tellers only.",
            "map": "Intact503103 room12,17x32,36original map objects. Full map matching137of175inliers gives scaleX1.539014/Y1.720564, origin179.335,3.264at526.875seconds. Existing original CPK unchanged.",
            "camera": "Source camera holds through540seconds, then moves232native pixels south. Source-to-source registration masked the static top85pixels:268-329inliers give source135px south shift and original y235.28-235.57. Unmasked preliminary zero-shift fits were dominated by static HUD and are rejected. See scene-7650208-camera-registration.json.",
            "actors": "Original Kunshira600 and Erwin900 at186percent, no generated actors. Initial west/east-facing fits16.92/13.11RGB error. At548.125Kunshira faces south in place(world522,464), Erwin stands348px south(world405,812), facing north(fit8.74). Erwin leaves alone after his thanks. Kunshira remains, then walks115px south before her final ellipsis. Offscreen or breathing-state fits above25RGB error are rejected.",
            "ambient": "Room12's intact original opcode85controller uses map_effect.ssbp/mist/anime. Original common resource5111001 is explicitly mounted through the native resource list, preserving the original1048ambient payload.",
            "music": "Original mission-bound400303 la303_dungeon_cave1.acb retained unchanged. No invented extra cue or bank replacement.",
            "timing": "Native movement and pause ticks are authored from the source, while dialogue dwell remains user-controlled. Playback pending.",
            "termination": "Kunshira remains visible alone until the final black fade, followed by normal op24/op67/op4/op92 completion."}}
    scene["authoring_progress"] = {"dialogue": "Fourteen source-checked English pages, including the final ellipsis.",
        "scenery": "Original room12, original NPCs and original mist dependency.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Search for the Outsider authored with the source-confirmed separate departure and final hesitation."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650208", "pages": len(pages), "commands": len(script.commands)}))


def native_wadows_irritation(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650301")
    source = "hER_2pn8KYA:570.25-629.75"
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Wadow", 100010800), ("Natura Male", 200105900))]
    pages = [
        (577.5, "Natura Folk", "Wadow, have you heard the news?"),
        (582.875, "Wadow", "News? What happened?"),
        (588.125, "Natura Folk", "I heard that some strange humans have been seen wandering around here lately."),
        (596.25, "Natura Folk", "They aren't from around here. It's a bit scary... I don't know what they're here for, but I wish they would hurry up and leave."),
        (602.875, "Wadow", "You don't say. Maybe I should go pay them a visit."),
        (608.0, "Natura Folk", "Really? Thank you! I didn't want to bother you a royal guard like yourself."),
        (615.375, "Wadow", "It's my pleasure. Besides, King Yashka's safety may be at risk."),
        (622.125, "Wadow", "Don't worry. I'm not about to let some outsiders do whatever they please in Naturia."),
        (627.5, "Wadow", "(Damn! Outsiders again?)")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          **({"native_teller": True} if name == "Natura Folk" else {"actor_npc_id": "100010800"})}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["observed_cast"] = ["Wadow", "Natura Folk (speaking)", "Natura Folk (right-hand branch)"]
    scene["plan"]["storyboard"] = [
        {"order": 1, "action": "Two Natura villagers approach their separate branch positions. Wadow walks down from the upper trunk."},
        {"order": 2, "action": "The middle villager reports the human outsiders while the right-hand villager remains facing north."},
        {"order": 3, "action": "Wadow turns east into his original quadruped side view for his final thought. Both villagers remain visible until the fade."}]
    scene["plan"]["camera_plan"] = "Fixed original village view at native origin440,119, preserving all three branch-supported actors. No final villager exit or invented camera pan."
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver25_550320200.cpk"
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([760, 687])
    script.music("la205_town_desertedmetropolis1.acb")
    script.move(200002, 696, 638, 1, wait=False)
    script.move(200003, 813, 610, 1)
    script.face(200003, 1, wait=False)
    script.move(200002, 696, 522, 1, wait=False)
    script.move(200001, 696, 406, 1)
    script.face(200001, 0, wait=False)
    script.face(200002, 1)
    for index in range(len(pages)):
        if index == 8:
            script.face(200001, 3)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 0, "start_position": [0, 12, 7],
        "dimensions": [26, 35], "camera_origin": [440, 119], "camera_target": [760, 687],
        "existing_map": {"resource_id": "503202", "cpk": original, "format_version": 1045,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": [{"event_id": 200001, "npc_id": 100010800, "xy": [696, 58], "layer": 3},
                   {"event_id": 200002, "npc_id": 200105900, "xy": [580, 638], "layer": 3},
                   {"event_id": 200003, "npc_id": 200105900, "xy": [930, 610], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Nine full English source pages read against the retained contact, including the original Naturia spelling in the penultimate page. Natura Folk uses its exact native scene teller without renaming the original Natura Male master. Standard native opcode8 only.",
            "map": "Intact original503202 room0,26x35and150original objects. Complete rendered room0matches the source branching trunks and vines; alternative room1has different open sky, branch height and foliage and is rejected. Original registration27of45inliers, scaleX1.538622/Y1.721840, origin440.408,118.784. See scene-7650301-map-source.json. No generated background.",
            "cast": "Three actors are visible, correcting the earlier two-person plan. Original Wadow100010800 and two original Natura Male200105900instances. All use native186percent field graphics. Right-hand villager stays visible throughout the scene.",
            "movement": "Opening has the two villagers approaching from opposite sides, then the middle villager climbs north while Wadow walks down. Recorded575Wadowvideo166,128then577.5video166,167(error16.66/13.82); middle166,234(error10.58); right242,285(error13.72). Original world positions696,406;696,522;813,610. At627.5Wadowpose12faces east(error15.71), with both villagers still north-facing. No villager departs. Initial faded/occluded fits above25RGB error are rejected; exact opening start positions and ticks are authored from the visible routes.",
            "ambient": "Original village map and its original controller records are retained unchanged. No invented replacement effect or sound bank.",
            "music": "Existing400205 la205_town_desertedmetropolis1.acb retained, working bank unchanged.",
            "timing": "Recorded opening approaches and final turn use native movement commands. Dialogue dwell is user-controlled. Playback pending.",
            "termination": "All three actors remain through the final black fade, then normal op24/op67/op4/op92 completion."}}
    scene["authoring_progress"] = {"dialogue": "Nine complete original English panels, including source-specific Natura Folk teller.",
        "scenery": "Original village room0, original Wadow and both original villagers.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Wadow's Irritation authored with the three actual villagers and corrected opening/final turn."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650301", "pages": len(pages), "commands": len(script.commands)}))


def native_noblemans_messenger(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650307")
    source = "hER_2pn8KYA:667.75-767.5"
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (("Wadow", 100010800), ("Erwin", 100010900))]
    pages = [
        (675.75, "Erwin", "Thank you so much for your cooperation..."),
        (679.875, "Wadow", "Stop right there."),
        (684.875, "Erwin", "Oh, what's with the scary tone of voice all of a sudden?"),
        (690.125, "Wadow", "Why did you come to Gungan? Depending on your answer, I might kill you too."),
        (695.25, "Erwin", "I heard that the two races were fighting each other... Can't I join in the fun too?"),
        (702.375, "Wadow", "I am King Yashka's guardian. If you are not with King Yashka, then you are my enemy."),
        (707.125, "Erwin", "To defend your king, you deal in absolutes..."),
        (712.875, "Erwin", "But it appears we share similar philosophies."),
        (717.125, "Erwin", "Rest assured, for I am an ally."),
        (723.75, "Erwin", "In fact, it was my master, one of King Yashka's friends and a most noble personage, who sent me here to visit him."),
        (732.25, "Erwin", "No one views King Yashka with as much importance. No harm will come to your king. See, does this not make us allies?"),
        (738.625, "Wadow", "...I don't trust you one bit. Who is this noble personage you speak of?"),
        (744.0, "Erwin", "It pains me to withhold that information, but trust me, it is a glorious name."),
        (749.875, "Wadow", "...So be it. Come with me to the castle."),
        (757.875, "Wadow", "However, should any harm befall the king, I'll have your head."),
        (762.5, "Erwin", "I understand. Fear not. Everything is going to be just fine.")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": "100010800" if name == "Wadow" else "100010900"}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Fixed original jungle room0 throughout. Both begin in their recorded armed poses, relax, then converse. Wadow moves174native pixels south and turns back for his warning; both walk south during the final fade."
    scene["plan"]["effect_plan"] = ["Complete source-referenced armed breathing loops, followed by original native field poses. No invented attack or aura."]
    scene["animation_assets"] = {name+"_armed": json.loads((r.ROOT/f"build/release/beta/r55/scene-7650307-{name}-generation.json").read_bytes())["asset"]
                                 for name in ("wadow", "erwin")}
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver23_550310200.cpk"
    actors = [{"event_id": 200001, "npc_id": 100010800, "xy": [319, 812], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100010900, "xy": [435, 870], "layer": 3, "initial_visible": False},
              generated_graphic(200003, 30003, "wadow_armed", scene["animation_assets"]["wadow_armed"], [333, 816], visible=True),
              generated_graphic(200004, 30004, "erwin_armed", scene["animation_assets"]["erwin_armed"], [447, 863], visible=True)]
    script = r.SceneScript()
    script.initialize([413, 1019])
    script.music("la309_dungeon_volcano1.acb")
    script.pause(180)
    script.visible(200003, False)
    script.visible(200004, False)
    script.visible(200001, True)
    script.visible(200002, True)
    script.face(200001, 1, wait=False)
    script.face(200002, 2)
    script.pause(45)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 1:
            script.face(200001, 3)
        elif index == 6:
            script.face(200002, 1)
        elif index == 8:
            script.face(200002, 2)
        elif index == 14:
            script.move(200001, 319, 986, 1)
            script.face(200001, 1, wait=False)
            script.face(200002, 0)
        script.say(index)
    script.window(False, force=True)
    script.move(200001, 319, 1392, 1, wait=False)
    script.pause(30)
    script.move(200002, 435, 1276, 1, wait=False)
    script.pause(100)
    scene["native"] = {"format_version": 1033, "room_id": 0, "start_position": [0, 7, 15],
        "dimensions": [13, 32], "camera_origin": [93, 451], "camera_target": [413, 1019],
        "existing_map": {"resource_id": "503102", "cpk": original, "format_version": 1045,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Sixteen complete source English pages read against retained source contact, original two English NPC tellers, normal native opcode8 only.",
            "map": "Intact original503102 room0,13x32and217original map objects. Complete original render registration247of328inliers, scaleX1.538383/Y1.719403, origin92.520,450.508. Original map package unchanged.",
            "camera": "Fixed view verified against five original moments670,675.75,753,762.5and766.5,592-700inliers with subpixel translations below0.05. No invented pan or cut.",
            "opening": "The original field sheets do not contain the visible armed ready poses. One targeted Data dump filename search found no usable1000108/1000109alternate. Each distinct character's complete four-frame breathing animation was generated in one Codex CLI native imagegen call, with source670and672and its original field sheet as identity references. Full2D silhouette ownership includes complete horns, claws and blade; normalized support pivots are pinned. Generated art differences are explicit in the two generation reports.",
            "actors": "Original Wadow and Erwin field sheets replace the generated opening loops after the source relaxes. Original675.75Wadow147,210north pose4error15.20and Erwin223,244west pose8error12.41. Wadow turns east, Erwin turns north for his philosophy then back west. Wadow moves174px south and faces north(error17.33), Erwin faces south(error13.55), before their separate southward walks. Opening Wadow's35.38RGB-error native candidate is rejected because his source battle pose differs.",
            "music": "Original mission-bound400309 la309_dungeon_volcano1.acb is retained unchanged. Source690and740five-second PCM windows are entirely zero and cannot verify the music cue. This is an explicit source-audio limitation, not a source-confirmed cue or silence claim. See scene-gungan-music-source.json.",
            "timing": "Movement distances follow the recording. Native ticks and four-phase breathing loops are authored adaptations, not recovered original animation periods. Dialogue dwell is user-controlled. Playback pending.",
            "termination": "Cinema closes, Wadow leads south and Erwin follows, then normal native black fade and op24/op67/op4/op92 completion."}}
    scene["authoring_progress"] = {"dialogue": "Sixteen complete original English pages.",
        "scenery": "Original jungle, original field NPCs and two explicit complete generated opening loops.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Nobleman's Messenger authored with both armed opening poses, source turns and separate final walks."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650307", "pages": len(pages), "commands": len(script.commands)}))


def native_thoughts_of_ruler(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650401")
    source = "hER_2pn8KYA:769.875-931.75"
    cast = (("Yashka", 100010700), ("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in cast]
    pages = [
        (777.75, "Kunshira", "You!"),
        (784.0, "Erwin", "Hello to you too, Kunshira! I was going to go looking for you after this, but I got a little tied up."),
        (788.25, "Wadow", "You know this person?!"),
        (797.0, "Yashka", "Those clothes... Now I understand who asked you to come see me."),
        (800.625, "Yashka", "It would seem a treasure hunter's habits die hard."),
        (807.25, "Erwin", "I had planned on being a bit more inconspicuous, but this way seemed much quicker."),
        (815.875, "Yashka", "Hahaha. You've no need to hide from the world while you're here."),
        (821.25, "Erwin", "I would rather not take my chances. My life is at stake too."),
        (827.125, "Kunshira", "(Hide from the world? Lives at stake?)"),
        (833.25, "Wadow", "(How is the king connected to this man's master?)"),
        (838.75, "Yashka", "So, what brings you here?"),
        (843.625, "Erwin", "I have discovered that the treasure my master seeks is here in Gungan."),
        (850.125, "Erwin", "And I have come to ask your permission to borrow Kunshira and Wadow here to explore the jungle ruins."),
        (860.375, "Yashka", "I see. You think that both Natura and Shibyra together can open the way..."),
        (867.75, "Yashka", "Very well. I trust you two have no objections?"),
        (873.875, "Kunshira", "But...Your Majesty..."),
        (880.5, "Wadow", "I am a member of the royal guard! I refuse to help the likes of you!"),
        (884.75, "Erwin", "Ah, so you would refuse a direct order from your king himself?"),
        (891.625, "Wadow", "...! Your Majesty!"),
        (898.125, "Yashka", "If anything happens to our guests, our honor would be in question. See to it this does not happen."),
        (909.25, "Erwin", "It's decided then. C'mon, you two. Let's get going."),
        (928.0, "Yashka", "This is a good opportunity for those two to try walking along the same path. I just hope they use it...")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Original hall room5. Full-height opening entrance, normal cinema dialogue,87px west to Kunshira's thought,174px east to Wadow's thought,87px back to the king. Staggered exits, then58px north for Yashka's final reflection."
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver25_550320200.cpk"
    script = r.SceneScript()
    script.initialize([609, 717])
    script.music("la205_town_desertedmetropolis1.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 0, wait=False)
    script.move(200004, 551, 754, 1, wait=False)
    script.move(200003, 609, 639, 1)
    script.move(200003, 696, 639, 1)
    script.face(200003, 0)
    script.add(70, script.actor(200002)+struct.pack(">4i", 1, 80, 0, 0), wait=True)
    script.move(200002, 435, 754, 1)
    script.face(200002, 3, wait=False)
    script.face(200004, 2)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 2:
            script.face(200003, 2)
        elif index == 3:
            script.move(200002, 406, 639, 1, vertical_first=True)
            script.face(200002, 0, wait=False)
            script.face(200003, 0, wait=False)
            script.face(200004, 1)
        elif index == 8:
            script.camera(522, 717, 1)
        elif index == 9:
            script.camera(696, 717, 1)
        elif index == 10:
            script.camera(609, 717, 1)
        elif index == 15:
            script.move(200002, 465, 639, 1)
            script.face(200002, 1, wait=False)
            script.face(200003, 2)
        elif index == 16:
            script.move(200003, 639, 754, 1)
            script.face(200003, 2)
        elif index == 18:
            script.move(200003, 639, 639, 1)
            script.face(200003, 1)
        elif index == 20:
            script.move(200003, 639, 696, 1)
            script.face(200003, 2, wait=False)
            script.face(200002, 0, wait=False)
            script.face(200004, 0)
        elif index == 21:
            script.move(200004, 551, 1276, 1, wait=False)
            script.pause(90)
            script.move(200002, 551, 639, 1)
            script.move(200002, 551, 1276, 1, wait=False)
            script.pause(70)
            script.face(200003, 0)
            script.add(70, script.actor(200003)+struct.pack(">4i", 3, 80, 0, 0), wait=True)
            script.move(200003, 580, 696, 1)
            script.move(200003, 580, 1276, 1)
            script.camera(609, 659, 1)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 5, "start_position": [5, 10, 13],
        "dimensions": [21, 28], "camera_origin": [289, 149], "camera_target": [609, 717],
        "existing_map": {"resource_id": "503202", "cpk": original, "format_version": 1045,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": [{"event_id": 200001, "npc_id": 100010700, "xy": [491, 457], "layer": 2,
                    "event_fields": [116, 58, 23, 52, 58, 58, 186]},
                   {"event_id": 200002, "npc_id": 100010600, "xy": [406, 639], "layer": 3},
                   {"event_id": 200003, "npc_id": 100010800, "xy": [609, 1074], "layer": 3},
                   {"event_id": 200004, "npc_id": 100010900, "xy": [551, 1190], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Twenty-two complete original English panels read against source contacts. Exact Exvius English NPC names and normal native opcode8. Parenthesized thoughts stay normal native speech pages, not invented narration UI.",
            "map": "Intact original503202 room5,21x28,40original objects,296of393inliers. Source scaleX1.538303/Y1.719913, origin289.462,148.546. Full original render confirms the foliage throne is scenery, without a baked-in Yashka actor. Original entrance soldiers and all original map records are retained unchanged. This is a different actual hall room from Reminiscence's room6.",
            "camera": "Most source frames retain the center view. Measured827.125relativeX-56.532and833.25relativeX56.553give87px west and174px east for the two thoughts(466/481inliers), then return. Final928relativeY-33.670gives58px north(403inliers). Fixed geometry is not mistaken for a new background.",
            "actors": "Four original NPC sheets. Yashka's original464x232sheet contains116x58frames, not square58px cells. Native fields explicitly preserve116x58at186percent and the original complete bitmap. Whole-body RGB fit is34.26and upper-body29.76because the throne foliage/background interferes; alternative scales2.2-3.72are worse and rejected, not accepted as invented magnification. Original King identity and source location are retained, with visual playback still required. Other clear actor fits are7.85-22.97RGB error.",
            "movement": "Wadow and Erwin enter from the lower hall. Kunshira reacts with verified native exclamation1and approaches Erwin, then returns. Her59px east step and Wadow's57px west/116px south challenge are recorded. Wadow returns north for his king's command, steps58px south, then all three leave separately. The final visible irritation swirl uses verified native icon3before Wadow follows. Exact initial start positions and movement ticks are authored from the visible routes.",
            "music": "Original400205 desertedmetropolis bank retained unchanged. Later source recording PCM windows are zero, so no new source-verified cue claim is made for this interval.",
            "termination": "Yashka remains for his closing reflection after the three departures and58px northward reframing, followed by the normal native final fade and op24/op67/op4/op92 completion."}}
    scene["authoring_progress"] = {"dialogue": "Twenty-two complete original English panels.",
        "scenery": "Original hall5and all four original NPC sheets, explicit rectangular Yashka frame geometry.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Thoughts of the Ruler authored with the original hall, three thought/reflection pans, entrances and staggered exits."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650401", "pages": len(pages), "commands": len(script.commands)}))


def native_silencing_visit(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650407")
    source = "hER_2pn8KYA:1046.5-1085"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in cast]
    pages = [
        (1053.0, "Erwin", "......"),
        (1056.0, "Kunshira", "......"),
        (1059.0, "Wadow", "......"),
        (1063.0, "Erwin", "(...)"),
        (1071.375, "Erwin", "(Let me guess... Getting these two to become friends is going to be incredibly hard, isn't it?)"),
        (1076.25, "Erwin", "(But if I succeed, my master will be very happy...)"),
        (1081.0, "Erwin", "(Time to pull out all the stops.)")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Fixed original branch room10. The three enter from the east, stop facing west, exchange three actual six-dot pages, then Erwin turns toward the viewer for four thought pages. All three resume westward walking before the fade."
    scene["plan"]["storyboard"] = [
        {"order": 1, "action": "Kunshira and Wadow walk west on separate heights of the same wide branch, with Erwin following."},
        {"order": 2, "action": "Display the original six-dot pages in Erwin, Kunshira, Wadow order, then Erwin's parenthesized ellipsis."},
        {"order": 3, "action": "Erwin turns south for the three internal-monologue pages, then the three walk west into the final fade."}]
    original = "data/memorial_fill/common_lang/sd/map2/03/Ver24_550310300.cpk"
    script = r.SceneScript()
    script.initialize([903, 757])
    script.music("la309_dungeon_volcano1.acb")
    script.move(200001, 840, 639, 1, wait=False)
    script.move(200002, 840, 697, 1, wait=False)
    script.move(200003, 986, 666, 1)
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 2)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 3:
            script.face(200003, 0)
        script.say(index)
    script.move(200001, 666, 639, 1, wait=False)
    script.move(200002, 666, 697, 1, wait=False)
    script.move(200003, 812, 666, 1, wait=False)
    script.pause(140)
    scene["native"] = {"format_version": 1033, "room_id": 10, "start_position": [10, 15, 11],
        "dimensions": [24, 24], "camera_origin": [583, 189], "camera_target": [903, 757],
        "existing_map": {"resource_id": "503103", "cpk": original, "format_version": 1048,
                         "sha256": hashlib.sha256((r.ROOT/original).read_bytes()).hexdigest()},
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [1276, 639], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010800, "xy": [1276, 697], "layer": 3},
                   {"event_id": 200003, "npc_id": 100010900, "xy": [1421, 666], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Seven actual source panels, not the earlier detector's three. Four explicit low-text pages at1053,1056,1059and1063were read in full-resolution source contact, including six dots and the parenthesized ellipsis. They are actual dialogue, not blank pauses or added placeholders. Standard native opcode8 and original English NPC tellers.",
            "map": "Intact original503103 room10,24x24and289original objects,226of354inliers. Source scaleX1.539858/Y1.720384, origin582.509,189.487. Complete wide branch, upper branch, vines, original ambient controller and parallax records retained unchanged. No generated scenery.",
            "actors": "Original three NPC sheets. At1056Kunshira167,261west(error17.60), Wadow167,295west(error20.55), Erwin262,277west(error13.34). These register to840,639;840,697;986,666. Source1049both beasts are still walking west at305,261/295; absent Erwin's26.73RGB-error background fit is rejected. Erwin faces south for his parenthesized thoughts. Source1083all three move west together, clear fits14.54-23.67.",
            "movement": "Full-height east-side entrance, separate vertical branch positions, fixed conversation view, then a174native-pixel westward walk continuing into the recorded fade. No invented full offscreen departure or camera pan. Initial offscreen starts and native ticks are authored from the visible paths.",
            "music": "Original mission-bound400309 la309_dungeon_volcano1.acb retained unchanged. Later zero-PCM reference windows do not establish an actual in-game silence or a source-confirmed cue; the audio limitation remains explicit.",
            "termination": "Native cinema stays open through the final westward walk and black fade, then normal op24/op67/op4/op92 completion."}}
    scene["authoring_progress"] = {"dialogue": "Seven source-checked panels, including all four sparse-text pages missed by the earlier scan.",
        "scenery": "Original branch room10and original three NPCs.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native A Silencing Visit authored with all seven source pages, branch entrance, original poses and final walk."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650407", "pages": len(pages), "commands": len(script.commands)}))


def native_strong_words(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650501")
    source = "hER_2pn8KYA:1089.5-1237.25"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in cast]
    pages = [
        (1099.0, "Erwin", "Wadow, if you consider all outsiders a threat, then what about me? I'm clearly not a Natura."),
        (1106.125, "Wadow", "Make no mistake, I resent you for getting me into this situation..."),
        (1111.25, "Wadow", "But, I'm still fine with you. You don't pretend to be someone you're not."),
        (1116.625, "Kunshira", "Were you referring to me?"),
        (1121.625, "Wadow", "Why would you think that?"),
        (1127.875, "Kunshira", "No reason. I just think it's childish of you to keep harping on it."),
        (1134.875, "Wadow", "What did you say, you imposter?"),
        (1141.75, "Kunshira", "I love nature and everything in it, probably more than you do! I'm much more Natura in spirit than you'll ever be!"),
        (1149.5, "Wadow", "So, you're an expert on Natura psychology now, huh!? We have a far closer bond with the land than you could ever imagine!"),
        (1153.5, "Kunshira", "Oh really!?"),
        (1156.25, "Wadow", "Really!"),
        (1166.0, "Wadow", "If you love nature so much, you must have been an anomaly among the Shibyra."),
        (1171.25, "Wadow", "Even if you went back to them, not a soul would welcome you, am I wrong!?"),
        (1175.875, "Wadow", "I mean...! Uh..."),
        (1183.375, "Kunshira", "...This discussion is pointless. Let's keep moving."),
        (1193.0, "Erwin", "...You certainly handled that well."),
        (1197.125, "Wadow", "...Shut up."),
        (1200.875, "Erwin", "Even you think you went too far, don't you?"),
        (1204.25, "Wadow", "No I don't!"),
        (1207.0, "Erwin", "Is that so?"),
        (1214.0, "Wadow", "...Everything I do is for the good of King Yashka."),
        (1220.25, "Wadow", "He is far too compassionate a ruler. That is why I have to make up for his leniency."),
        (1227.625, "Wadow", "No matter how harmless someone may look...as the king's personal guard, I must remain wary."),
        (1234.125, "Wadow", "If you are not with me, then you are my enemy. And, the Shibyra...are all my enemies.")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Fixed forest-ruins view. Three staggered east-side starting positions enter west together, then turn for the argument. Wadow steps29px west when regretting his words; Kunshira leaves west after her final page. Wadow and Erwin remain for the final refusal."
    path = "data/events/art/7650501-forest-ruins-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": source, "generation_report": "build/release/beta/r55/scene-7650501-background-generation.json",
        "limitations": "Complete generated video-reference backdrop. Visible fallen log, ruins and floor layout retained; bark/vine/brick details differ. Lower427pixels obscured by source dialogue are generated continuation, not original terrain."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650501_forest_ruins.png",
                                  "sha256": digest, "provenance": provenance}]
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650501" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"]
                and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1002):
            raise ValueError("Strong Words room1002collides with an existing authored Gungan room")
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la302_dungeon_forest1.acb")
    script.move(200001, 227, 349, 1, wait=False)
    script.move(200002, 372, 292, 1, wait=False)
    script.move(200003, 458, 349, 1)
    script.face(200001, 3, wait=False)
    script.face(200002, 3, wait=False)
    script.face(200003, 2)
    for index in range(len(pages)):
        if index == 6:
            script.face(200002, 2)
        elif index == 13:
            script.move(200002, 343, 292, 1)
            script.face(200002, 2)
        elif index == 15:
            script.move(200001, -116, 349, 1)
            script.visible(200001, False)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 1002, "start_position": [1002, 6, 10],
        "dimensions": [13, 22], "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(22) for x in range(13)],
        "objects": [{"name": "complete forest ruins and fallen trunk", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1136], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [727, 349], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010800, "xy": [872, 292], "layer": 3},
                   {"event_id": 200003, "npc_id": 100010900, "xy": [958, 349], "layer": 3}],
        **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Twenty-four complete original English source panels read against retained contacts and the original scan. The first Natura ending is complete in1101source. Normal native opcode8, original English NPC tellers, original impertinent language and pauses retained.",
            "scenery": "One targeted Data dump filename search returned no matching missing765010100/765050100/297651art. Immediate one-call whole-background generation followed from1099and1200.875source frames, without another asset search. Complete640x1136RGBsource is canonical under data/events/art, with hash and limitations. New room1002extends missing shared297651without removing rooms1000or1001.",
            "actors": "All three original NPC field sheets at186percent. Source1099Kunshira110,207east(error21.63), Wadow204,174east(error16.18), Erwin260,207west(error11.84). Source-to-native mapping x58+x*1.538and y58+(y-38)*1.72 gives227,349;372,292;458,349. Wadow turns west during the insult, then source185,174gives a29px west step. Kunshira's later32-33RGB-error offscreen fits are rejected; she has left.",
            "movement": "Opening1090is empty and1091.5shows Kunshira arriving before her companions, all reach the recorded locations by1093. Kunshira turns west and leaves after'Let's keep moving'; Wadow and Erwin stay through the final refusal and fade. Initial offscreen starts and native ticks are authored from those paths, not recovered original bytecode.",
            "music": "Original mission-bound400302 forest bank retained unchanged. Later zero-PCM source windows do not establish a source-confirmed cue or actual in-game silence.",
            "termination": "Recorded two-actor final hold, native black fade and established op24/op67/op4/op92 completion. No invented second departure or battle transition."}}
    r.extend_native_canvas(scene["native"], 24)
    scene["authoring_progress"] = {"dialogue": "Twenty-four complete original English pages.",
        "scenery": "Distinct complete generated ruins approach with explicit video provenance, original three NPCs.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Strong Words authored with the complete argument, east-side entrance, Wadow's step and Kunshira's departure."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650501", "pages": len(pages), "commands": len(script.commands)}))


def native_do_it_for_yourself(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650507")
    source = "hER_2pn8KYA:1239.5-1384.38"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900),
            ("Kunshira (standing)", 100010610))
    ids = {name: str(ident) for name, ident in cast}
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in cast]
    pages = [
        (1249.0, "Kunshira", "There's the entrance to the ruins."),
        (1254.25, "Kunshira", "And, they say a Shibyra and Natura have to stand on either side to open it."),
        (1266.0, "Erwin", "All right Wadow, you're over here."),
        (1277.25, "Erwin", "And, Kunshira...could you stand over here?"),
        (1286.375, "Erwin", "What's the matter?"),
        (1291.125, "Kunshira", "I've tried to suppress my Shibyra side for so long..."),
        (1295.375, "Kunshira", "But, I feel like this will make it all for nothing."),
        (1303.875, "Erwin", "I'm sorry for asking this difficult favor of you."),
        (1307.0, "Erwin", "But you know, you don't need to suppress anything."),
        (1314.125, "Erwin", "No matter how hard you try, you can't change or erase your past..."),
        (1319.625, "Erwin", "And besides, isn't it nice to have the best of both worlds instead?"),
        (1325.375, "Kunshira", "Erwin..."),
        (1332.125, "Erwin", "Don't worry. You are a Natura now. I guarantee it."),
        (1335.875, "Kunshira", "...Thank you."),
        (1342.75, "Kunshira", "I feel like everything's going to be fine now."),
        (1357.5, "Kunshira", "It really opened..."),
        (1364.875, "Erwin", "Just as the legend said it would. All right, let's head in."),
        (1379.75, "Wadow", "Hmph... So, she really is a Shibyra. No doubt about it now.")]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "One continuous temple panorama. Opening376px south pan to the approaching party, fixed reassurance conversation,174px then230px north to the two side platforms and gate opening,172px south to Erwin's invitation, then separate northward entries."
    background_path = "data/events/art/7650507-background.png"
    digest = hashlib.sha256((r.ROOT/background_path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": source, "generation_report": "build/release/beta/r55/scene-7650507-background-generation.json",
        "limitations": "Registered whole-source world pixels with generated uncovered regions and flame removal. First unregistered geometry is rejected. Video blur remains; generated lower approach/corners differ. Not recovered archive artwork."}
    scene["authored_textures"] = [{"path": background_path, "name": "scene_7650507_temple.png",
                                  "sha256": digest, "provenance": provenance}]
    scene["animation_assets"] = {name: json.loads((r.ROOT/f"build/release/beta/r55/scene-7650507-{name}-generation.json").read_bytes())["asset"]
                                 for name in ("flame", "door")}
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [401, 1264], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [227, 1350], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [313, 1321], "layer": 3},
              {"event_id": 200004, "npc_id": 100010610, "xy": [487, 689], "layer": 3,
               "initial_visible": False}]
    flame_frames = r.generated_animation_frames(scene["animation_assets"]["flame"])
    bowls = [(140, 561), (604, 561), (82, 677), (662, 677), (141, 794), (603, 794)]
    for index, ((x, y), phase) in enumerate(zip(bowls, (0, 3, 5, 1, 6, 2))):
        actor = generated_graphic(200010+index, 30010+index, "flame", scene["animation_assets"]["flame"], [x-22, y-44], visible=True)
        order = list(range(phase, 8))+list(range(phase))
        actor["image"]["generated_strip"]["frame_indices"] = order
        actor["image"]["name"] = f"temple_flame_phase{phase}.png"
        actor["image"]["sha256"] = hashlib.sha256(r.generated_animation_strip(scene["animation_assets"]["flame"], [flame_frames[i] for i in order])).hexdigest()
        actors.append(actor)
    for index in range(8):
        actor = generated_graphic(200020+index, 30020+index, "door", scene["animation_assets"]["door"], [286, 108], index=index)
        settings = bytearray.fromhex(actor["image"]["page_image_hex"])
        settings[8] = 2
        actor["image"]["page_image_hex"] = settings.hex()
        actors.append(actor)
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650507" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1003):
            raise ValueError("Do It For Yourself room1003collides with another authored room")
    script = r.SceneScript()
    script.initialize([378, 654])
    script.music("la310_dungeon_bog1.acb")
    script.camera(378, 1030, 1, wait=False)
    script.move(200001, 401, 916, 1, wait=False)
    script.move(200002, 227, 1002, 1, wait=False)
    script.move(200003, 313, 973, 1)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 2:
            script.move(200003, 313, 741, 1)
            script.add(70, script.actor(200003)+struct.pack(">4i", 5, 80, 0, 0), wait=True)
            script.face(200003, 2)
        elif index == 3:
            script.move(200002, 140, 689, 1, vertical_first=True)
            script.face(200002, 1, wait=False)
            script.face(200003, 3)
        elif index == 4:
            script.face(200002, 3, wait=False)
            script.face(200001, 2, wait=False)
            script.face(200003, 0)
        elif index == 7:
            script.move(200003, 313, 915, 1)
            script.face(200003, 3)
        elif index == 15:
            script.camera(378, 856, 1, wait=False)
            script.move(200001, 487, 689, 1, vertical_first=True)
            script.face(200002, 1, wait=False)
            script.face(200004, 1, wait=False)
            script.visible(200001, False)
            script.visible(200004, True)
            script.move(200003, 313, 799, 1)
            script.face(200003, 1)
            script.pause(180)
            script.camera(378, 626, 1, wait=False)
            for frame in range(8):
                if frame:
                    script.visible(200019+frame, False)
                script.visible(200020+frame, True)
                script.pause(8)
            script.add(1)
        elif index == 16:
            script.camera(378, 798, 1)
        elif index == 17:
            script.move(200003, 313, 170, 1, wait=False)
            script.pause(60)
            script.move(200004, 313, 689, 1)
            script.move(200004, 313, 170, 1, wait=False)
            script.pause(120)
            script.move(200002, 313, 689, 1)
            script.move(200002, 313, 600, 1)
            script.face(200002, 1)
            script.add(1)
            script.visible(200003, False)
            script.visible(200004, False)
        script.say(index)
    script.window(False, force=True)
    script.move(200002, 313, 170, 1, wait=False)
    script.pause(120)
    scene["native"] = {"format_version": 1033, "room_id": 1003, "start_position": [1003, 6, 17],
        "dimensions": [13, 31], "camera_origin": [58, 86], "camera_target": [378, 654],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(31) for x in range(13)],
        "objects": [{"name": "registered complete temple panorama", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1536], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Eighteen complete English source pages, normal native opcode8 and original NPC names. Source1333Kunshira ellipsis is the typing prefix of'Thank you', not an added page. Upright graphical NPC610never changes the source teller from plain Kunshira.",
            "scenery": "One targeted Data dump search found no usable missing temple artwork. Complete background generation followed, then one targeted registered-guide correction because the first image placed platforms too low. The accepted panorama preserves recorded world geometry with generated repairs and lower continuation. First candidate is rejected and absent from runtime. No archive-filename claim.",
            "camera": "Measured source-to1254.25relativeY:1240.5=-219.391(192inliers),1346=-101.114(382),1357.5=-235.110(187),1364.875=-134.699(345). Native pans are376south,174north,230north,172south. One continuous640x1536panorama, no false room cut. See scene-7650507-camera-source.json and background-guide.json.",
            "actors": "Original Kunshira600, Wadow800, Erwin900and the genuine standing Kunshira610sheet. Clear ordinary fits7.72-21.28RGB error. Source positions establish initial401,916/227,1002/313,973; Erwin232px north, Wadow to140,689, Erwin174px south for reassurance, then Kunshira to487,689. After activation she uses original standing610whose1364.875fit15.04beats the wrong600fit34.37. Background/offscreen fits24-39are rejected, never treated as positions.",
            "effects": "Six original bowl positions are registered from complete bright source flame components, not guessed. One whole eight-phase flame loop generation supplies their separate phase-shifted strips. One whole eight-state doorway generation supplies the opaque upward opening, packed by complete2D alpha ownership. Door aspect normalization is explicit; exact original loop periods/door bytecode are not recovered.",
            "movement": "Opening northward approach beneath a southward camera reveal. Erwin directs Wadow to the left platform and waits with native silence icon5, then approaches the reluctant Kunshira. She goes north then east onto the right platform, both beasts stand north, and the gate opens. Erwin enters first, Kunshira second, Wadow last after his recorded private thought. Movement ticks and effect holds are authored from the recording, not copied native bytes.",
            "music": "Original mission resources400310and400313remain available and working bytes are unchanged. The original first bog binding is retained; a second cue is not inserted merely from prefetch order. Later source PCM limits prevent a source-confirmed switch claim.",
            "canvas_baseline": "Native13x31(754x1798)canvas covers the maxcameraY1030plus692.5half of the known640x1385authored portrait, as well as640x1136reference. Actual phone framing remains pending.",
            "termination": "Cinema closes for the last entrance, followed by normal native fade and op24/op67/op4/op92 completion. Recorded subsequent battle footage is excluded."}}
    scene["authoring_progress"] = {"dialogue": "Eighteen source-checked English pages with the original Kunshira teller across both real graphics.",
        "scenery": "Registered whole temple panorama, six complete flame loops and one eight-state door opening, all provenance explicit.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Do It For Yourself authored with the full temple route, reassurance conversation, both activations, opening and separate entries."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650507", "pages": len(pages), "commands": len(script.commands)}))


def native_trial_of_the_beasts(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650601")
    source = "hER_2pn8KYA:1387.25-1435.12"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1399.875, "Erwin", "Kunshira, what exactly is the secret behind these ruins again?"),
        (1405.375, "Kunshira", "Huh? I told you already, didn't I...?"),
        (1412.625, "Erwin", "Ah yes, indeed you did. Two beastmen, one Shibyra and one Natura, must cooperate to progress."),
        (1419.5, "Erwin", "So, I'm expecting a lot of cooperation from you two. Let us be on our way."),
        (1423.625, "Wadow", "Cooperation...?"),
        (1428.25, "Kunshira", "Correct. And, I intend on doing whatever is needed of me."),
        (1433.5, "Wadow", "What...? Grr...")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in cast]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Fixed corridor view throughout. Kunshira leads the three north from below, turns south to address the two men, and remains there. After his final page Wadow takes the recorded short southward step and faces north again before the fade. No northward departure or trap is added."
    path = "data/events/art/7650601-corridor-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15",
        "recording": source, "generation_report": "build/release/beta/r55/scene-7650601-background-generation.json",
        "limitations": "Registered whole source-world pixels retain recorded geometry and black surrounding space. Generated repairs replace masked people/fire and extend the unseen lower corridor. Video blur remains. Not recovered archive artwork."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650601_corridor.png", "sha256": digest,
                                  "provenance": provenance}]
    scene["animation_assets"] = {"flame": copy.deepcopy(next(s for s in value["scenes"]
        if s["mission_id"] == "7650507")["animation_assets"]["flame"])}
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [313, 1324], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [255, 1498], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [372, 1498], "layer": 3}]
    flame = generated_graphic(200010, 30010, "flame", scene["animation_assets"]["flame"], [296, 168], visible=True)
    flame["image"]["event_fields"][-1] = 75
    actors.append(flame)
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650601" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1004):
            raise ValueError("Trial of the Beasts room1004collides with another authored room")
    script = r.SceneScript()
    script.initialize([378, 626])
    script.music("la206_town_bord1.acb")
    script.move(200001, 313, 395, 1, wait=False)
    script.move(200002, 255, 512, 1, wait=False)
    script.move(200003, 372, 510, 1)
    script.face(200001, 0, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        script.say(index)
    script.move(200002, 255, 541, 1)
    script.face(200002, 1)
    script.pause(24)
    scene["native"] = {"format_version": 1033, "room_id": 1004, "start_position": [1004, 6, 10],
        "dimensions": [13, 30], "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(13)],
        "objects": [{"name": "registered complete trial corridor", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1536], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Seven complete source English panels with original Exvius tellers and standard native opcode8.",
            "scenery": "Confirmed missing297651family search evidence reused. One native imagegen call through Codex CLI supplied complete corridor repairs and lower continuation. No repeated filename hunt or invented archive identity.",
            "camera": "Static source-to1405registration at1388,1392.994,1399,1419,1428and1434.5:282-497inliers and translation below0.16pixel. Source scene-7650601-source-registration.json. Camera remains378,626throughout.",
            "actors": "Original Kunshira600, Wadow800, Erwin900. Source Kunshira600fits15.30-18.99RGB error while incorrect610fits42-43and is rejected. Final mapped313,395/255,512/372,510; clear Wadow/Erwin fits9.40-20.55. Complete source evidence in scene-7650601-kunshira-source.json.",
            "movement": "Northward approach from below in full-height view, Kunshira leads then faces south. All seven pages retain the triangle. Source1434.5Wadow is16video pixels farther south, represented by29native pixels, then faces north again. No invented northward departure. Entry starts and timing authored from the recorded path.",
            "effect": "One visible small wall torch at native313,201reuses the accepted complete eight-phase temple flame at75percent scale. Its base aligns to the actual accepted holder's mouth at panorama143plus58, rather than the warm-halo bounding-box bottom. Original holder and halo remain in the background; bright moving core was masked and repaired. Loop period authored, original effect bytes unavailable.",
            "music": "Original mission first resource400206 retained as existing la206_town_bord1.acb. Working audio bytes unchanged. Later source PCM windows contain zero samples, so no source-confirmed cue/silence or switching claim is made.",
            "canvas_baseline": "New13x30native blank canvas retains the640x1536background and covers known640x1136and640x1385authored portrait baselines plus offscreen entrances. Actual phone framing remains pending.",
            "termination": "Normal native fade and op24/op67/op4/op92completion after Wadow's recorded backward step. No following battle footage or unrecorded mechanics added."}}
    scene["authoring_progress"] = {"dialogue": "Seven complete English source pages and original NPC tellers.",
        "scenery": "Registered corridor with generated repairs and reused whole flame animation.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Trial of the Beasts authored with fixed camera, original three actors, all seven pages and Wadow's short backward step."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650601", "pages": len(pages), "commands": len(script.commands)}))


def native_resolution_and_recognition(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650607")
    source = "hER_2pn8KYA:1436.88-1602.25"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1455.75, "Erwin", "Hmm, what a curious stone slab."),
        (1466.5, "Kunshira", 'Let\'s see... "For a Natura to progress, the trap a Shibyra must suppress."'),
        (1472.0, "Kunshira", "Suppress the trap... I wonder if it's referring to that switch over there."),
        (1480.875, "Wadow", "I don't care what some rock says."),
        (1487.875, "Wadow", "Something this simple can easily be disabled without the help of a Shibyra."),
        (1503.875, "Kunshira", "Wadow, watch out...!"),
        (1509.875, "Wadow", "Ah! Gaaah!"),
        (1513.0, "Kunshira", "Are you okay?"),
        (1522.5, "Wadow", "N-never mind that... Are you hurt!?"),
        (1531.0, "Wadow", "I mean, it's nothing! So, you're finally showing your true colors as a Shibyra?"),
        (1538.75, "Kunshira", "...Because I wanted to be accepted as a Natura, I've been holding back the Shibyra side of myself."),
        (1546.0, "Kunshira", "But now, thanks to what Erwin said, I realize that it doesn't have to be that way."),
        (1557.375, "Kunshira", "Even if I can't act like a real Natura...even if I'll always be a Shibyra deep down...I'm a Natura because I chose to be one."),
        (1562.0, "Kunshira", "I never needed to deny the Shibyra within me."),
        (1565.75, "Kunshira", "If it'll help you, I can use my hands like this."),
        (1572.25, "Kunshira", "...If it'll help my friends, I'm not afraid to walk upright like this."),
        (1597.75, "Kunshira", "Come on, let's go.")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
                         "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                        for name, ident in (*cast, ("Kunshira", 100010610))]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Connected whole junction, western trap chamber and eastern entrance. Opening westward follow, north gate glance and return;534.8sourcepixel west trap pan; recorded vertical jolts and fast east rescue return; later west switch and open-gate return. Four ruined columns are fixed scenery. The actual trap is a falling boulder, not moving columns."
    scene["plan"]["effect_plan"] = ["Wadow's native exclamation, source-positioned falling boulder and dust, Kunshira's rescue and Wadow's held hurt pose.",
        "Kunshira uses her actual upright graphic for the switch. North gate is already open when the recording returns to it; no unrecorded door-motion sequence."]
    path = "data/events/art/7650607-junction-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source,
        "generation_report": "build/release/beta/r55/scene-7650607-background-generation.json",
        "limitations": "Registered whole source-world geometry plus generated masked repairs and unseen continuation. Four fixed source column shafts restored by targeted correction. Source video blur remains; original room bytes unavailable."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650607_junction.png", "sha256": digest, "provenance": provenance}]
    scene["animation_assets"] = {name: json.loads((r.ROOT/f"build/release/beta/r55/scene-7650607-{report}-generation.json").read_bytes())["asset"]
        for name, report in (("boulder", "boulder"), ("open_gate", "open-gate"), ("wadow_hurt", "wadow-hurt"))}
    scene["animation_assets"]["flame"] = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "7650507")["animation_assets"]["flame"])
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [2166, 764], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [2050, 821], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [2137, 908], "layer": 3},
              {"event_id": 200004, "npc_id": 100010610, "xy": [1401, 817], "layer": 3, "initial_visible": False}]
    for index, x in enumerate((906, 1708, 2059)):
        actor = generated_graphic(200010+index, 30010+index, "flame", scene["animation_assets"]["flame"], [x-17, 603], visible=True)
        actor["image"]["event_fields"][-1] = 75
        actors.append(actor)
    for index, y in enumerate((360, 470, 580, 690, 780, 850, 890, 900)):
        actors.append(generated_graphic(200020+index, 30020+index, "boulder", scene["animation_assets"]["boulder"], [344, y-256], index=index))
    actors.append(generated_graphic(200030, 30030, "wadow_hurt", scene["animation_assets"]["wadow_hurt"], [1330, 856], index=0))
    gate = generated_graphic(200031, 30031, "open_gate", scene["animation_assets"]["open_gate"], [1152, 212], index=0)
    settings = bytearray.fromhex(gate["image"]["page_image_hex"]);settings[8] = 2;gate["image"]["page_image_hex"] = settings.hex()
    actors.append(gate)
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650607" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1005):
            raise ValueError("Resolution and Recognition room1005collides with another authored room")
    script = r.SceneScript()
    script.initialize([1930, 900])
    script.music("la317_dungeon_ruins1.acb")
    script.camera(1320, 900, 1, wait=False)
    script.move(200001, 1372, 764, 1, wait=False)
    script.move(200002, 1197, 705, 1, wait=False)
    script.move(200003, 1255, 908, 1)
    for ident in (200001, 200002, 200003):
        script.face(ident, 0, wait=False)
    script.camera(1320, 674, 1)
    script.pause(40)
    script.camera(1320, 900, 1)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 1:
            script.move(200001, 1343, 937, 1)
            script.face(200001, 2)
        elif index == 2:
            script.move(200002, 1197, 821, 1)
            script.face(200002, 2, wait=False)
            script.face(200003, 2)
        elif index == 5:
            script.window(False, force=True)
            script.camera(498, 900, 1, wait=False)
            script.move(200002, 433, 827, 1)
            script.face(200002, 1)
            script.pause(60)
            script.add(70, script.actor(200002)+struct.pack(">4i", 1, 70, 0, 0), wait=True)
            script.window(True)
        elif index == 6:
            script.window(False, force=True)
            for cy in (1064, 1280, 1150, 900):
                script.camera(498, cy, 4)
                script.pause(8)
            script.visible(200001, False)
            script.move(200004, 433, 827, 4)
            script.visible(200004, True)
            script.move(200004, 1401, 817, 4, wait=False)
            script.move(200002, 1286, 817, 4, wait=False)
            for frame in range(8):
                if frame:
                    script.visible(200019+frame, False)
                script.visible(200020+frame, True)
                script.pause(5)
            script.visible(200027, False)
            script.camera(1320, 900, 4)
            script.visible(200002, False)
            script.visible(200030, True)
            script.move(200003, 1198, 903, 1)
            script.face(200003, 3, wait=False)
            script.face(200004, 2)
            script.window(True)
        elif index == 8:
            script.add(70, script.actor(200030)+struct.pack(">4i", 1, 70, 0, 0), wait=True)
        elif index == 12:
            script.visible(200030, False)
            script.visible(200002, True)
            script.move(200002, 1286, 817, 1)
            script.face(200002, 1)
            script.move(200004, 1257, 729, 1)
            script.visible(200004, False)
            script.move(200001, 1257, 729, 1)
            script.visible(200001, True)
            script.face(200001, 0, wait=False)
            script.face(200003, 1)
        elif index == 14:
            script.visible(200001, False)
            script.visible(200004, True)
            script.face(200004, 0)
        elif index == 16:
            script.window(False, force=True)
            script.camera(498, 900, 1, wait=False)
            script.move(200004, 433, 827, 1)
            script.face(200004, 1)
            script.pause(70)
            script.visible(200031, True)
            script.camera(1320, 638, 4)
            script.pause(50)
            script.move(200003, 1197, 779, 1, wait=False)
            script.move(200002, 1341, 779, 1, wait=False)
            script.visible(200004, False)
            script.move(200001, 433, 827, 4)
            script.visible(200001, True)
            script.move(200001, 1155, 894, 2, wait=False)
            script.camera(1320, 900, 1)
            script.pause(100)
            script.face(200003, 0, wait=False)
            script.face(200002, 0)
            script.window(True)
        script.say(index)
    script.window(False, force=True)
    script.move(200001, 1257, 817, 1)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    scene["native"] = {"format_version": 1033, "room_id": 1005, "start_position": [1005, 33, 15],
        "dimensions": [40, 36], "camera_origin": [1610, 332], "camera_target": [1930, 900],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(36) for x in range(40)],
        "objects": [{"name": "registered complete junction and western boulder trap", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 2304, 2048], "translation": [0, 0], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Seventeen complete source English pages. Original master tellers remain unchanged across Kunshira's genuine600/610graphics and Wadow's generated held pose; normal native opcode8 throughout.",
            "scenery": "One connected registered2304x2048panorama. The first repair incorrectly removed static columns and is rejected. Targeted whole-image correction restores all four original source columns. Falling-boulder frames and a single already-open gate are separate complete objects. Missing297651negative evidence reused, no extended artwork hunt.",
            "camera": "Opening396.2sourcepixel west follow and131.45north glance; actual trap534.8sourcepixelsWEST of main junction. Repeated-brick false zero translation was rejected using dense121-429landmark inlier chains. Native targets1930/1320/498atY900, gateglance674, quake900-1280, finalgate638andreturn900. Exact native ticks are authored, not recovered bytes.",
            "actors": "Original600/800/900sheets, genuine upright610after rescue and for the switch. Clear610fits17.49at1513and15.94/16.31at1565/1572; wrong600fits32-38are rejected. Source800normalfit36.95does not reproduce the held prone pose, so one complete generated pose is used with explicit provenance and unchanged Wadow teller.",
            "action": "Read slab, Wadow rejects cooperation and goes west alone. His real exclamation precedes Kunshira's warning. Actual vertical screen jolts and falling boulder replace the inaccurate plan's moving columns. Kunshira rescues him eastward; he remains prone during the early exchange, then recovers for her identity statement. Her real upright form operates the left switch; the north door is already open on return. Final gathering stops at the observed positions, no invented full offscreen departure.",
            "effects": "Eight complete fall/impact phases from one generation call per whole candidate, one held hurt pose, one already-open doorway and reused complete flame loops. Whole2Dcomponent ownership only. Boulder/fall ticks and shape are authored adaptations, original effect resources are unavailable.",
            "music": "Original first mission resource400317la317_dungeon_ruins1.acb retained.400318prefetch does not establish a switch; later recording PCM is zero. No source-confirmed switch invented and no working bank bytes changed.",
            "canvas_baseline": "New40x36canvas2320x2088covers the whole2304x2048panorama, maxcameraX1930plus320and quakeY1280plus692.5known authored halfheight. Actual phone framing remains pending.",
            "termination": "Normal native blackfade and op24/op67/op4/op92completion, retaining final gathering rather than adding a battle or unrecorded escape."}}
    scene["authoring_progress"] = {"dialogue": "Seventeen exact source pages and normal native dialogue.",
        "scenery": "Connected source-registered junction, fixed ruined columns, boulder/rescue and open-gate state.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Resolution and Recognition authored with the actual western boulder trap, rescue, identity statement, upright switch and open north gate."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650607", "pages": len(pages), "commands": len(script.commands)}))


def native_compromise(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650701")
    source = "hER_2pn8KYA:1605.62-1648.75"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1614.375, "Kunshira", '"For a Shibyra to progress, the trap a Natura must suppress."'),
        (1622.875, "Erwin", "Now it's time for the Natura to shine. Although in this case, it doesn't really matter who goes."),
        (1626.5, "Wadow", "...Leave this to me."),
        (1632.0, "Wadow", "...Don't get me wrong. I'm not saying that you're not a Natura."),
        (1637.875, "Wadow", "I'm just more suitable for the job. You know, acting like a Natura."),
        (1642.0, "Kunshira", "Wadow..."),
        (1646.625, "Wadow", "All right, here I go!")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]} for name, ident in cast]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Fixed chamber/alcove view throughout. Original three approach from the west and south into the alcove. Kunshira turns north and Erwin west for Wadow's offer. All remain at their actual positions through the final line and fade; the earlier plan's switch approach is not in this scene."
    scene["plan"]["effect_plan"] = []
    scene["plan"]["storyboard"] = [{"order": 1, "action": "Enter the small south alcove and read the actual Shibyra/Natura inscription."},
        {"order": 2, "action": "Kunshira turns north and Erwin west as Wadow offers to act as the Natura and clarifies his respect for her."},
        {"order": 3, "action": "Hold the three source positions through Wadow's final declaration and fade. No unrecorded switch action."}]
    path = "data/events/art/7650701-alcove-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source,
        "generation_report": "build/release/beta/r55/scene-7650701-background-generation.json",
        "limitations": "Registered whole source geometry and video blur retained. Masked character repairs and unseen lower continuation generated; not original room bytes."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650701_alcove.png", "sha256": digest, "provenance": provenance}]
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650701" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1006):
            raise ValueError("Compromise room1006collides with another authored Gungan room")
    script = r.SceneScript()
    script.initialize([378, 626])
    script.music("la206_town_bord1.acb")
    script.move(200001, 313, 528, 1, vertical_first=False, wait=False)
    script.move(200002, 255, 469, 1, vertical_first=False, wait=False)
    script.move(200003, 372, 509, 1, vertical_first=False)
    for ident in (200001, 200002, 200003):
        script.face(ident, 0, wait=False)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 2:
            script.face(200001, 1, wait=False)
            script.face(200003, 2)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 1006, "start_position": [1006, 6, 10],
        "dimensions": [13, 30], "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(13)],
        "objects": [{"name": "registered complete sunken alcove chamber", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1536], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [145, 296], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010800, "xy": [-116, 296], "layer": 3},
                   {"event_id": 200003, "npc_id": 100010900, "xy": [-29, 295], "layer": 3}],
        **script.finish(), "provenance": {"source": source,
            "dialogue": "Seven complete original English panels with correct original Exvius names and standard native opcode8.",
            "camera": "Static view confirmed at1606/1609/1614/1626/1637,58-469background inliers and below0.16pixeltranslation. Earlier apparent contact-scale shifts were not actual camera pans. See scene-7650701-source.json.",
            "actors": "Original600/800/900sheets. Clear source matches11.68-20.97RGB error. Source1607Kunshira166,218south, Wadow99,177east, Erwin156,176east; final166,311/128,277/204,300. Native313,528/255,469/372,509with actual later north/west turns. Exact fits in source and motion reports.",
            "movement": "West-side entry becomes southward descent into alcove, original Erwin's last46native-pixel south step included. Source1648all three retain positions/facings; no switch approach or exit is added after the final page. Initial offscreen starts and native ticks are authored from actual visible approach.",
            "scenery": "Missing297651family negative search evidence reused. One native whole-background generation repairs complete-character holes and hidden lower continuation in the registered alcove guide. Original room bytes unavailable, generated provenance explicit.",
            "music": "Original first400206la206_town_bord1.acb retained. Later reference PCM is zero, so no source-confirmed cue or switch claim and no bank replacement.",
            "canvas_baseline": "New13x30blanknativecanvas754x1740covers the1536panorama and known640x1136/1385authored portrait baselines. Actual phone framing pending.",
            "termination": "Final source hold, normal native fade and op24/op67/op4/op92completion. No unrecorded trap activation or battle."}}
    scene["authoring_progress"] = {"dialogue": "Seven complete source panels and original tellers.",
        "scenery": "Registered alcove, original three actors, source-confirmed fixed camera and final hold.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Compromise authored with actual inscription, seven pages, original approach/turns and fixed final hold."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650701", "pages": len(pages), "commands": len(script.commands)}))


def native_doppelgangers(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650707")
    source = "hER_2pn8KYA:1651.88-1744.75"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1659.5, "Kunshira", "What's gotten into you?"),
        (1666.125, "Wadow", "The truth is...I'm more of an outsider than you are, Kunshira."),
        (1671.25, "Wadow", "I was born and raised...outside of Gungan."),
        (1674.5, "Wadow", "That's where my weapons and gear come from..."),
        (1680.5, "Wadow", "But King Yashka accepted me without any concern for my past."),
        (1689.875, "Wadow", "I should have been glad when he did the same for you... But instead, I've done the complete opposite of what he did for me."),
        (1694.5, "Wadow", "...Forgive me."),
        (1699.125, "Kunshira", "...It's okay. That's all history now."),
        (1704.5, "Kunshira", "I had no idea that you had such a past. Thank you for sharing it with me."),
        (1710.875, "Erwin", "From the looks of it, it seems all three of us come from similar circumstances."),
        (1715.625, "Erwin", "I'm sure we'll get along just fine."),
        (1719.875, "Wadow", "...Hold on."),
        (1724.125, "Wadow", "We don't know a single thing about your circumstances."),
        (1730.125, "Erwin", "That's true, but it's lonely being the odd one out, don't you think?"),
        (1734.75, "Wadow", "What's that supposed to mean!?"),
        (1742.25, "Kunshira", "Hehe... There's no need to think too much about it. Similar circumstances and all, right?")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]} for name, ident in cast]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Fixed vertical torch-pillar passage throughout. Three original actors enter north, then Wadow turns south, west for his reflection, and south again. Erwin and Kunshira turn toward each other for his joking response, then north again. No actor transforms or leaves."
    scene["plan"]["effect_plan"] = ["Eight actual pillar-top flame loops, including the lower four visible in the full-height opening."]
    path = "data/events/art/7650707-pillar-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source,
        "generation_report": "build/release/beta/r55/scene-7650707-background-generation.json",
        "limitations": "Registered whole source pixels preserve both four-column bays. Generated masked repairs and hidden lower continuation; original blur remains, no original native-room claim."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650707_pillars.png", "sha256": digest, "provenance": provenance}]
    scene["animation_assets"] = {"flame": copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "7650507")["animation_assets"]["flame"])}
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [352, 1050], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [319, 767], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [275, 962], "layer": 3}]
    frames = r.generated_animation_frames(scene["animation_assets"]["flame"])
    bases = ((112, 318), (231, 318), (524, 318), (643, 318), (643, 900), (112, 900), (231, 900), (524, 900))
    for index, ((x, y), phase) in enumerate(zip(bases, (0, 3, 5, 1, 6, 2, 4, 7))):
        actor = generated_graphic(200010+index, 30010+index, "flame", scene["animation_assets"]["flame"], [round(x-16.5), y-33], visible=True)
        actor["image"]["event_fields"][-1] = 75
        order = list(range(phase, 8))+list(range(phase))
        actor["image"]["generated_strip"]["frame_indices"] = order
        actor["image"]["name"] = f"doppelgangers_flame_phase{phase}.png"
        actor["image"]["sha256"] = hashlib.sha256(r.generated_animation_strip(scene["animation_assets"]["flame"], [frames[i] for i in order])).hexdigest()
        actors.append(actor)
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650707" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1007):
            raise ValueError("Doppelgangers room1007collides with another authored Gungan room")
    script = r.SceneScript()
    script.initialize([378, 626])
    script.music("la317_dungeon_ruins1.acb")
    script.move(200002, 319, 361, 1, wait=False)
    script.move(200003, 275, 498, 1, wait=False)
    script.move(200001, 352, 528, 1)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 1:
            script.face(200002, 0)
        elif index == 4:
            script.face(200002, 2)
        elif index == 6:
            script.face(200002, 0)
        elif index == 9:
            script.face(200003, 3)
        elif index == 10:
            script.face(200001, 2)
        elif index == 12:
            script.face(200001, 1, wait=False)
            script.face(200003, 1)
        script.say(index)
    scene["native"] = {"format_version": 1033, "room_id": 1007, "start_position": [1007, 6, 10],
        "dimensions": [13, 30], "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(13)],
        "objects": [{"name": "registered complete eight-pillar passage", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1536], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(), "provenance": {"source": source,
            "dialogue": "Sixteen complete original English pages, three original Exvius names and standard native opcode8.",
            "camera": "Static source1653.5registration to1659/1680/1715/1742has188-200inliers and below0.13pixeltranslation. No pan or zoom invented.",
            "actors": "Unchanged600/800/900sheets. Source clear fits9.28-22.25RGBerror; final source frame origins191,311/170,214/141,294map to352,528/319,361/275,498. Source opening1653.5origins191,439/170,274/141,389establish distinct northward approach. Original Wadow front/sitting and west-facing frames supply his actual posture, no generated or invented upright transformation.",
            "scenery": "Confirmed missing297651negative evidence reused. One complete registered panorama preserves all eight torch columns, not merely the four above the later dialogue. Generated repairs and lower continuation have explicit provenance.",
            "flames": "Eight complete bright source components at upper y168-189andlower505-526prove the actual bowl positions. Source scene-7650707-source.json. Flame bases align with the accepted panorama's actual bowl mouths at112/231/524/643and318/900native. Accepted whole eight-phase temple flame reused at75percent with separately shifted phases; rawsource untouched and no frame partition. Original loop timing not recovered.",
            "movement": "Three northward approaches, Wadow's south/west/south turns, Erwin's eastward joke and Kunshira's westward response, then both look north again. Final source hold, no invented departures. Initial starts and command ticks are authored from visible paths.",
            "music": "Original mission400317la317_dungeon_ruins1.acb retained. Later source PCM zero prevents an asserted recording-confirmed cue; no working bank replacement.",
            "canvas_baseline": "New13x30blankcanvas754x1740retains1536panorama and known640x1136/1385portrait baselines. Actual phone framing pending.",
            "termination": "Native cinema stays open through final hold and normal blackfade, followed by op24/op67/op4/op92completion."}}
    scene["authoring_progress"] = {"dialogue": "Sixteen original English panels with original tellers.",
        "scenery": "Both four-column bays, eight separate flame loops, actual original posture/turn sequence.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Doppelgangers authored with all sixteen pages, original approach/turns and eight torch pillars."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650707", "pages": len(pages), "commands": len(script.commands)}))


def native_good_friends(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650801")
    source = "hER_2pn8KYA:1748.5-1800.25"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1755.25, "Erwin", "Come, let us press on. The treasure is undoubtedly nearby."),
        (1763.75, "Erwin", "With the power of friendship forged through the trials we've surmounted, nothing can stand in our way."),
        (1768.125, "Wadow", "The power of friendship!? Doesn't such subjects embarrass you?"),
        (1776.625, "Kunshira", "Wadow, how could you...? I suppose this means you still don't see me as a friend?"),
        (1782.75, "Wadow", "What? No, that's not what I meant...!"),
        (1793.25, "Kunshira", "That was a joke. It's just payback for everything so far."),
        (1797.75, "Wadow", "Why why you...!")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]} for name, ident in cast]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Opening149nativepixel westward follow, then fixed platform view. Original party enters from the east, Kunshira and Wadow settle another78/28pixels west before her joke; Wadow turns south then takes his source29pixel north step. Full-height final hold reveals the platform support below."
    scene["plan"]["effect_plan"] = ["Three actual wall-sconce flame loops; partial next-bay edge illumination retained in the panorama."]
    path = "data/events/art/7650801-platform-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source,
        "generation_report": "build/release/beta/r55/scene-7650801-background-generation.json",
        "limitations": "Complete registered panorama joins both actual camera views with original support-column silhouette. Masked character/fire repairs and hidden continuation generated; source video blur remains."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650801_platform.png", "sha256": digest, "provenance": provenance}]
    scene["animation_assets"] = {"flame": copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "7650507")["animation_assets"]["flame"])}
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [914, 559], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [856, 473], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [632, 500], "layer": 3}]
    for index, (x, y) in enumerate(((502, 373), (270, 719), (734, 719))):
        actor = generated_graphic(200010+index, 30010+index, "flame", scene["animation_assets"]["flame"], [round(x-16.5), y-33], visible=True)
        actor["image"]["event_fields"][-1] = 75
        actors.append(actor)
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650801" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1008):
            raise ValueError("Good Friends room1008collides with another authored Gungan room")
    script = r.SceneScript()
    script.initialize([655, 626])
    script.music("la302_dungeon_forest1.acb")
    script.camera(506, 626, 1, wait=False)
    script.move(200001, 610, 559, 1, wait=False)
    script.move(200002, 560, 473, 1, wait=False)
    script.move(200003, 387, 500, 1)
    script.face(200001, 2, wait=False)
    script.face(200002, 2, wait=False)
    script.face(200003, 3)
    script.window(True)
    script.cinema_continuous = True
    for index in range(len(pages)):
        if index == 3:
            script.move(200002, 532, 473, 1, wait=False)
            script.move(200001, 532, 559, 1)
            script.face(200002, 2, wait=False)
            script.face(200001, 1)
        elif index == 4:
            script.face(200002, 0)
        elif index == 6:
            script.move(200002, 532, 444, 1)
            script.face(200002, 0)
        script.say(index)
    script.window(False, force=True)
    script.pause(35)
    scene["native"] = {"format_version": 1033, "room_id": 1008, "start_position": [1008, 11, 10],
        "dimensions": [18, 30], "camera_origin": [335, 58], "camera_target": [655, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(18)],
        "objects": [{"name": "registered complete square-platform passage", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 960, 1536], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "actors": actors, **script.finish(), "provenance": {"source": source,
            "dialogue": "Seven complete original English panels. Recorded grammar, punctuation and final'Why why you'wording preserved. Original Exvius tellers and standard opcode8.",
            "camera": "Source1749.5to1755.25shows96.817pixel westward camera follow,113inliers. All later views are fixed,240-298inliers and below0.03pixeltranslation. Native149pixel pan655to506, exact guide631pixel source-world scale1.538and1.72. See scene-7650801-source.json.",
            "actors": "Original600/800/900sheets. Clear fits11.66-20.12RGBerror; missing offscreen opening Kunshira37.13false match is rejected. Initial stable131,295/243,279/276,329source positions become387,500/560,473/610,559native. Later source225,279and225,329become532,473and532,559, then Wadow225,262becomes532,444. Exact source turns retained.",
            "scenery": "Confirmed missing297651negative evidence reused. One whole source-registered960x1536panorama includes both recorded camera views, smaller flanking squares and full dark support below the central platform. Original source geometry retained through generated repairs, no fabricated native room identity.",
            "flames": "Three confirmed complete wall-sconce cores at source205and55/356identify the fixtures. Native bases502,373/270,719/734,719align to the accepted background's actual empty bowl mouths, rather than the warm-halo bounding-box ends. Accepted whole eight-phase temple flame reused at75percent, original brackets/halos stay in background. Partially recorded next-bay edge illumination is retained without asserting an unseen flame location. Loop period authored.",
            "movement": "East-side entrance under westward camera follow; then Kunshira78pixelswest and Wadow28west for her joking accusation, her northward look, his southward reply and final29pixelnorthstep. Cinema closes to the actual full-height final view; no invented departure.",
            "music": "Original first400302la302_dungeon_forest1.acb retained, working bytes unchanged. Later reference PCM zero prevents an asserted recording-confirmed cue or invented switch.",
            "canvas_baseline": "New18x30canvas1044x1740covers whole960x1536panorama at58,58, maxcameraX655plus320and known640x1136/1385portrait baselines. Actual phone framing pending.",
            "termination": "Final full-height hold and native blackfade, normal op24/op67/op4/op92completion. No added battle, reward or exit."}}
    scene["authoring_progress"] = {"dialogue": "Seven complete source pages and original tellers.",
        "scenery": "Connected square platform panorama with support, three separate flames and measured westward follow.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Good Friends authored with all seven pages, measured camera/approach, teasing turns and final backward step."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650801", "pages": len(pages), "commands": len(script.commands)}))


def native_ruin_depths(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650806")
    source = "hER_2pn8KYA:1803.75-1860.75"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1812.125, "Kunshira", "It seems this is the deepest part of the ruins..."),
        (1820.625, "Wadow", "It sure looks that way. The monsters here are certainly bigger than what we've fought so far."),
        (1830.875, "Erwin", "And soon, I'll have the treasure I've been looking for...and praise will be sung in my name...!"),
        (1838.875, "Erwin", "No, wait one moment. It's also possible that I won't find what I'm looking for despite coming all this way."),
        (1844.125, "Erwin", "Wh-what if there's no treasure? What ever will I do...?"),
        (1850.5, "Kunshira", "You can wallow in disappointment later! Right now, we have monsters to defeat!"),
        (1856.0, "Wadow", "Kunshira's right. Come on Erwin, let's go!")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]} for name, ident in cast]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": ids[name], "text": text}
                         for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Recorded black cut from lower party chamber to upper monster pool after first page, then black return after second page. Lower return is58nativepixels north of its opening view. Separate logical source views retain exact visible geometry without inventing a connecting map. Final north-facing armed party holds beneath normal cinema."
    scene["plan"]["effect_plan"] = ["Original common Gungan native mist, stopped for the pool cut and restarted on return.",
        "Four complete guardian idle phases with both lower tentacles, actual foreground-column occlusion and three pool-wall flames.",
        "Three source-specific armed party figures, each complete four-phase readiness loop, all generated in one cohort call."]
    textures = []
    for kind, height in (("lower", 1536), ("upper", 1385)):
        path = f"data/events/art/7650806-{kind}-background.png"
        digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
        provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source,
            "generation_report": f"build/release/beta/r55/scene-7650806-{kind}-background-generation.json",
            "limitations": "Registered complete source-world geometry with generated masked repairs and invisible continuation. Original native room bytes unavailable; original source blur remains."}
        textures.append({"path": path, "name": f"scene_7650806_{kind}.png", "sha256": digest, "provenance": provenance})
    scene["authored_textures"] = textures
    scene["animation_assets"] = {"guardian": json.loads((r.ROOT/"build/release/beta/r55/scene-7650806-guardian-generation.json").read_bytes())["asset"],
        "foreground": json.loads((r.ROOT/"build/release/beta/r55/scene-7650806-foreground-generation.json").read_bytes())["asset"],
        "flame": copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "7650507")["animation_assets"]["flame"])}
    ready = json.loads((r.ROOT/"build/release/beta/r55/scene-7650806-party-ready-generation.json").read_bytes())["assets"]
    scene["animation_assets"].update({name: item["asset"] for name, item in ready.items()})
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [227, 772], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [401, 802], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [313, 917], "layer": 3}]
    guardian = generated_graphic(200010, 30010, "guardian", scene["animation_assets"]["guardian"], [919, 64], visible=True)
    settings = bytearray.fromhex(guardian["image"]["page_image_hex"]);settings[8] = 2;guardian["image"]["page_image_hex"] = settings.hex()
    actors.append(guardian)
    foreground_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7650806-foreground-generation.json").read_bytes())
    foreground = generated_graphic(200011, 30011, "foreground", scene["animation_assets"]["foreground"], foreground_report["native_xy"], index=0, visible=True)
    settings = bytearray.fromhex(foreground["image"]["page_image_hex"]);settings[8] = 4;foreground["image"]["page_image_hex"] = settings.hex()
    actors.append(foreground)
    for index, (x, y) in enumerate(((1272, 89), (972, 315), (1574, 315))):
        actor = generated_graphic(200012+index, 30012+index, "flame", scene["animation_assets"]["flame"], [round(x-16.5), y-33], visible=True)
        actor["image"]["event_fields"][-1] = 75
        settings = bytearray.fromhex(actor["image"]["page_image_hex"]);settings[8] = 5;actor["image"]["page_image_hex"] = settings.hex()
        actors.append(actor)
    for index, (name, item) in enumerate(ready.items()):
        actors.append(generated_graphic(200020+index, 30020+index, name, item["asset"], item["xy"]))
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650806" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1009):
            raise ValueError("Ruin Depths room1009collides with another authored Gungan room")
    mist_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7650806-native-mist-source.json").read_bytes())
    mist = bytes.fromhex(mist_report["payload1033"])
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 684])
    script.music("la306_dungeon_sewer1.acb")
    script.window(True)
    script.add(85, mist)
    script.move(200001, 227, 424, 1, wait=False)
    script.move(200002, 401, 454, 1, wait=False)
    script.move(200003, 313, 569, 1)
    for ident in (200001, 200002, 200003):
        script.face(ident, 1, wait=False)
    for index in range(len(pages)):
        if index == 1:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.add(111, struct.pack(">i", 1401))
            script.camera(1278, 639, 4)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.camera(1278, 626, 1)
        elif index == 2:
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.camera(378, 626, 4)
            script.add(85, mist)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 4:
            script.face(200001, 0, wait=False)
            script.face(200002, 0)
        elif index == 6:
            script.face(200002, 1)
        script.say(index)
    script.add(1)
    for ident in (200001, 200002, 200003):
        script.visible(ident, False)
    for ident in (200020, 200021, 200022):
        script.visible(ident, True)
    script.pause(60)
    scene["native"] = {"format_version": 1033, "room_id": 1009, "start_position": [1009, 6, 11],
        "dimensions": [30, 30], "camera_origin": [58, 116], "camera_target": [378, 684],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(30) for x in range(30)],
        "objects": [{"name": f"registered complete {kind} source view", "texture": texture["sha256"], "provenance": texture["provenance"],
            "parts": [{"rectangle": [0, 0, 640, height], "translation": [58 if kind == "lower" else 958, 58], "scale_percent": 100, "layer": 1}]}
            for texture, (kind, height) in zip(textures, (("lower", 1536), ("upper", 1385)))],
        "common_resource_ids": ["5111001"], "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "Seven complete original English panels, original three Exvius tellers, standard native opcode8. Upper monster view retains Wadow's real offscreen line, no new monster speaker or master invented.",
            "camera": "Actual1814world98percentblack and zeroSIFTfeatures prove a black cut, not a recoverable continuous pan. Pool1816-1820views650-687inliers, then a second black transition. Direct1808to1830lower registration33.612sourcepixels with313inliers proves native58pixelnorth return, not three identical actor moves. Lower opening684, return626; upper639to626smallsettle. No invented connecting floor.",
            "actors": "Unchanged600/800/900sheets. Clear normalfits7.36-21.61RGBerror, lower native227,424/401,454/313,569and real south/north turns. Final normalKunshira37.30andWadow34.72matches are rejected, not used as poses. One whole-cohort generation supplies all three complete north-ready figures/fourphases with greenclaws, twinshortblades and blueblade; exact original tellers remain.",
            "scenery": "Two deliberately generated complete source views preserve their own recorded architecture and black-cut relationship. Lower earlyframe is registered+34sourceYbefore fog-minimum guide union. Masks repair completeactors/fog/guardian/fire, no unregistered doublewalls. Missing297651family negative Data dump evidence reused.",
            "guardian": "One complete four-phase greencrested indigohead, both lowerpurplecoils and ripples. Initial wide/shallowcandidate rejected; one whole-fourphase correction restores verticalarrangement. Every wholeframe owns all associateddetachedparts; no framegrid/row/column/gap cuts. Source-proportions/fineanatomy/idleticks remain adapted. Complete upper column pair AND raised buttonplatform/stairs at foreground layer4supply sourceocclusion above monsterlayer2; wallflames5stay visible.",
            "mist": "Exact original Gungan503103room11opcode85mist/anime reused from common5111001. Effecttype1401is retained, not mistaken for a resourceID. Only1048finalmodebyte omitted by pinned1033reader gate. Native111stops matching1401during poolcut; same originalpayload restarts onreturn. MissingRuinDepthsscriptbytes are not claimed recovered, originalBGMbanks untouched.",
            "music": "Original mission400306la306_dungeon_sewer1.acb retained. Later referencePCMzero does not establish actualsilence or an invented cue switch.",
            "canvas_baseline": "New30x30canvas1740x1740covers both logicalviews, maxcameraX1278plus320andmaxY684plus692.5known portraithalfheight. Full lower1536andupper1385sourcepanoramas retained. Actual phoneframing pending.",
            "termination": "Final blank nativecinema under the recorded armedformation, followed by blackfade and op24/op67/op4/op92completion. Subsequent battle, stats and rewards are not invented."}}
    scene["authoring_progress"] = {"dialogue": "Seven complete source pages and original tellers.",
        "scenery": "Both actual black-cut views, exact original native movingmist, complete guardian, foreground occlusion and armed party.",
        "runtime": "Native event authored; compilation, staging and playback pending."}
    scene["status"] = "Native Ruin Depths authored with the actual monster preview cuts, camera return, fog, seven pages and final ready formation."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650806", "pages": len(pages), "commands": len(script.commands)}))


def native_a_strange_friendship(value):
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "7650808")
    source = "hER_2pn8KYA:1862.38-2030"
    cast = (("Kunshira", 100010600), ("Wadow", 100010800), ("Erwin", 100010900), ("Sakura", 100000610))
    ids = {name: str(ident) for name, ident in cast}
    pages = [
        (1871.375, "Erwin", "Yes, this is exactly it. This slate...is the treasure I've been looking for."),
        (1880.125, "Erwin", "These slates lie scattered all over Paladia, and it is her purpose...no, our purpose to gather all of them."),
        (1890.25, "Erwin", "I'm glad this treasure wasn't simply a means to get the Shibyras and the Naturas to cooperate... I can't imagine what I'd do with myself then."),
        (1902.25, "Erwin", "Now that I have the slate, there's no reason to stay here anymore. I must report back immediately."),
        (1907.625, "Wadow", "So, that's it? After all that talk about friendship?"),
        (1910.25, "Wadow", "...That's real cold of you."),
        (1915.5, "Kunshira", "Wadow's right. You got what you came for...and the next moment you're gone?"),
        (1926.25, "Erwin", "Indeed. I must report back at once. Thank you for your assistance."),
        (1936.0, "Erwin", "Ah yes, one more thing before I go."),
        (1941.375, "Erwin", "When should I return for our next adventure?"),
        (1944.75, "Wadow", "Huh?"),
        (1952.0, "Erwin", "We are friends, aren't we? As a man of many secrets, I have quite a hard time making friends."),
        (1955.125, "Kunshira", "Friends..."),
        (1958.375, "Wadow", "*...Sigh* What a weird guy."),
        (1961.5, "Kunshira", "Hehe, you can say that again."),
        (1978.25, "Fina", "I guess Wadow isn't such a scary person after all!"),
        (1983.125, "Fina", "You two seem like such good friends now! I'm glad!"),
        (1988.25, "Kunshira", "That we are. Right, Wadow?"),
        (1991.75, "Wadow", "*Growl*"),
        (1996.125, "Fina", "I'm jealous! Be good friends with me too!"),
        (2002.625, "Wadow", "Stop that! Don't pet me! You're going to ruffle up my fur!"),
        (2015.75, "Sakura", "The legend of Hess's angel of death... That may actually have been Fina..."),
        (2019.625, "Kunshira", "Hm? Did you say something?"),
        (2025.75, "Sakura", "No... It was nothing.")]
    scene["actors"] = [{"name": name, "npc_id": str(ident), "npc_asset": f"npc{ident}.png",
        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]} for name, ident in cast]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
        **({"actor_npc_id": ids[name]} if name in ids else {"native_teller": True})} for t, name, text in pages]
    scene["plan"]["dialogue_frame_seconds"] = [t for t, _, _ in pages]
    scene["plan"]["recovered_dialogue_frame_count"] = len(pages)
    scene["plan"]["camera_plan"] = "Treasure platform view,232nativepixel south follow for Erwin's returned friendship question, then real white recollection return to intact hall6. Original hall camera remains fixed through all nine closing panels and final full-height departures; late apparent contact-size changes are not pans."
    scene["plan"]["storyboard"] = [
        {"order": 1, "action": "Erwin explains the slate, steps south and back north with actual native note reaction, and the red slate disappears from the pedestal."},
        {"order": 2, "action": "He leaves south then turns back for the friendship invitation, under the measured southward camera follow. Both beasts respond before the white transition."},
        {"order": 3, "action": "Return to original hall6. Fina praises their friendship, approaches and pets Wadow. Wadow departs south first, then Fina follows."},
        {"order": 4, "action": "Sakura's three closing panels, Kunshira's westward question, then both walk south under the full-height final view and fade."}]
    scene["plan"]["effect_plan"] = ["Verified native common sunbeam, music-note reaction2, actual empty pedestal and white transition.",
        "Original source-owned Fina idle, entire touching Fina/Wadow petting group and Fina south gait, each complete body and shadow retained."]
    path = "data/events/art/7650808-treasure-background.png"
    digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
    provenance = {"source": "approved_offline_adaptation", "approval_date": "2026-12-15", "recording": source,
        "generation_report": "build/release/beta/r55/scene-7650808-background-generation.json",
        "limitations": "Registered complete treasure-platform/late lower-floor panorama, generated masked repairs and hidden continuation. Original source blur retained, native room bytes unavailable."}
    scene["authored_textures"] = [{"path": path, "name": "scene_7650808_treasure.png", "sha256": digest, "provenance": provenance}]
    fina_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7650808-fina-original-actions.json").read_bytes())
    pedestal_report = json.loads((r.ROOT/"build/release/beta/r55/scene-7650808-empty-pedestal-generation.json").read_bytes())
    scene["animation_assets"] = {"fina_idle": copy.deepcopy(fina_report["assets"]["idle"]),
        "fina_pet_pair": copy.deepcopy(fina_report["assets"]["petting_pair"]),
        "fina_south": copy.deepcopy(fina_report["assets"]["south_walk"]),
        "empty_pedestal": pedestal_report["asset"],
        "flame": copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "7650507")["animation_assets"]["flame"])}
    for part in r.expanded_scenes(value):
        if (part["mission_id"] != "7650808" and "297651" in part["resource_plan"]["maps"]
                and "existing_map" not in part["native"] and r.map_binding(part, value)[0] == "297651"
                and part["native"].get("room_id") == 1010):
            raise ValueError("A Strange Friendship room1010collides with another authored Gungan room")
    actors = [{"event_id": 200001, "npc_id": 100010600, "xy": [378, 593], "layer": 3},
              {"event_id": 200002, "npc_id": 100010800, "xy": [261, 593], "layer": 3},
              {"event_id": 200003, "npc_id": 100010900, "xy": [319, 388], "layer": 3},
              generated_graphic(200011, 30011, "empty_pedestal", scene["animation_assets"]["empty_pedestal"], pedestal_report["native_xy"], index=0)]
    for index, x in enumerate((58, 696)):
        flame = generated_graphic(200012+index, 30012+index, "flame", scene["animation_assets"]["flame"], [round(x-16.5), 189], visible=True)
        flame["image"]["event_fields"][-1] = 75
        actors.append(flame)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 626])
    script.music("la301_dungeon_temple1.acb")
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    for ident in (200001, 200002, 200003):
        script.face(ident, 1, wait=False)
    script.window(True)
    for index in range(15):
        if index == 1:
            script.face(200003, 0)
        elif index == 2:
            script.move(200003, 319, 447, 1)
            script.face(200003, 0)
        elif index == 3:
            script.add(1)
            script.move(200003, 319, 417, 1)
            script.face(200003, 1)
            script.add(70, script.actor(200003)+struct.pack(">4i", 2, 70, 0, 0), wait=True)
        elif index == 7:
            script.add(1)
            script.visible(200011, True)
            script.pause(35)
            script.face(200003, 0, wait=False)
            script.face(200002, 2, wait=False)
            script.face(200001, 3)
        elif index == 8:
            script.camera(378, 858, 1, wait=False)
            script.move(200003, 319, 766, 1)
            script.face(200003, 0, wait=False)
            script.face(200001, 0, wait=False)
            script.face(200002, 0)
        elif index == 9:
            script.face(200003, 1)
        script.say(index)
    script.add(1)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.move(200003, 319, 1114, 2, wait=False)
    script.pause(130)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.window(False, force=True)
    script.add(111, struct.pack(">i", 1102))
    script.pause(35)
    script.add(119, struct.pack(">4i", 1, 6, 12, 10))
    present = r.SceneScript(cinema_continuous=True)
    present.initialize([732, 671])
    present.music("la205_town_desertedmetropolis1.acb")
    present.face(200001, 2, wait=False)
    present.face(200002, 1, wait=False)
    present.face(200003, 3)
    present.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    present.window(True)
    for index in range(15, 24):
        if index == 16:
            present.face(200003, 0)
        elif index == 17:
            present.face(200001, 0, wait=False)
            present.face(200002, 2)
        elif index == 19:
            start = fina_report["assets"]["idle"]["native_xy"]
            present.move(200004, start[0]+60, start[1], 1)
            present.visible(200004, False)
            present.visible(200002, False)
            present.visible(200005, True)
        elif index == 21:
            present.add(1)
            present.visible(200005, False)
            present.visible(200002, True)
            present.visible(200007, True)
            present.face(200002, 0)
            present.move(200002, 725, 976, 2, wait=False)
            present.pause(60)
            present.visible(200007, False)
            present.visible(200006, True)
            south = fina_report["assets"]["south_walk"]["native_xy"]
            present.move(200006, south[0], south[1]+348, 2, wait=False)
            present.pause(125)
            present.visible(200002, False)
            present.visible(200006, False)
        elif index == 22:
            present.face(200001, 2)
        present.say(index)
    present.window(False, force=True)
    present.move(200001, 712, 726, 1, wait=False)
    present.pause(20)
    present.move(200003, 615, 660, 1)
    original = copy.deepcopy(next(s for s in value["scenes"] if s["mission_id"] == "7650101")["native"]["existing_map"])
    hall = {"format_version": 1033, "script_binding": ["397650804", "765080302", r.resource_versions()["397650804"]],
        "map_resource_id": "503202", "room_id": 6, "start_position": [6, 12, 10], "dimensions": [24, 26],
        "camera_origin": [412, 103], "camera_target": [732, 671], "existing_map": original,
        "actors": [{"event_id": 200001, "npc_id": 100010600, "xy": [712, 551], "layer": 3},
                   {"event_id": 200002, "npc_id": 100010800, "xy": [725, 628], "layer": 3},
                   {"event_id": 200003, "npc_id": 100000610, "xy": [615, 524], "layer": 3,
                    "event_fields": [64, 64, 23, 52, 58, 58, 182]},
                   generated_graphic(200004, 30004, "fina_idle", scene["animation_assets"]["fina_idle"], fina_report["assets"]["idle"]["native_xy"], visible=True, rows=4),
                   generated_graphic(200005, 30005, "fina_pet_pair", scene["animation_assets"]["fina_pet_pair"], fina_report["assets"]["petting_pair"]["native_xy"]),
                   generated_graphic(200006, 30006, "fina_south", scene["animation_assets"]["fina_south"], fina_report["assets"]["south_walk"]["native_xy"]),
                   generated_graphic(200007, 30007, "fina_south", scene["animation_assets"]["fina_south"], fina_report["assets"]["south_walk"]["native_xy"], index=0)],
        **present.finish(), "provenance": {"source": "hER_2pn8KYA:1974-2030",
            "map": "Exact intact original503202hall6from winningVer25_550320200.cpk reused unchanged. Source5.75to1978identity376inliers,1978to2002/2015identity443/470;2015to2029identity483. Final full-height reveal is native cinema closing, not a camera pan or fabricated floor.",
            "actors": "Original600/800and64px182percentSakura610. Their source1978frame origins195,261/204,306/131,245map to the existing712,551/725,628/615,524. English Sakura teller retained. Fina's missing field binding is not replaced with a fabricated master.",
            "fina": "Whole ORIGINAL Fina idles, full touching Fina+Wadow petting group and original Southgait recovered against the actual later vacated hall2015.75. Reviewed complete2Dcomponents and neighboring softedges include every hair/cape/boot/tail/shadow. Overlapping people stay together, never cut apart. Exact sourcecolors retained, native1.538/1.718projection explicit; video compression/soft floor fringe remains. Same original idle also corrects earlier Reminiscence's oversized generated Fina.",
            "movement": "Fina approaches60nativepixelsEast and pets Wadow. His real South departure leads hers by60ticks; source2005.25-2006fullSouthfigures end above cinema edge and are normalized by their actual grounds before nativewalking. After Sakura's three closing panels, both remaining actors walk to their actual last-seen South positions under full-height view. No invented full offscreen exit.",
            "music": "Original phase400205desertedmetropolisbank retained unchanged. Later referencePCMzero does not prove actualsilence or a new cue.",
            "termination": "Only this second original script completes the mission through native blackfade and op24/op67/op4/op92. First script only hands off by proven119/progress1. Actual final nativeplayback pending."}}
    scene["native"] = {"format_version": 1033, "map_resource_id": "297651", "room_id": 1010,
        "start_position": [1010, 6, 10], "dimensions": [13, 32], "camera_origin": [58, 58], "camera_target": [378, 626],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(32) for x in range(13)],
        "objects": [{"name": "complete registered treasure platform and lower approach", "texture": digest, "provenance": provenance,
            "parts": [{"rectangle": [0, 0, 640, 1740], "translation": [58, 58], "scale_percent": 100, "layer": 1}]}],
        "common_resource_ids": ["5111001"], "actors": actors, "commands": script.commands,
        "label_command_indices": [], "handoff_command_index": len(script.commands)-1, "additional_event_parts": [hall],
        "provenance": {"source": source,
            "dialogue": "All24complete original English panels, original Exvius namedtellers and exact scene-local Fina name under standard nativeopcode8. Both original scriptmasters retained;804uses its actual localversion10and reconstructed nativefilename765080302, not a newmasterID.",
            "scenery": "Confirmed missing297651negative evidence reused, followed by one complete640x1740panorama generation from correctly registered source views. Redslate remains before claim; one whole generated already-empty pedestal replaces it only at recorded removal. Fine pedestal contours/aspect are adapted explicitly; no new inventory/reward mechanic invented.",
            "camera": "Source1871to1863/1890/1915/1926identity420-518inliers.1936/1952/1961are134.87-134.92sourcepixelsnorth inimage,139-149inliers, proving232nativepixelsSouth camera follow. Native626to858with Erwin's descent, no fake roomcut. Known13x32blankcanvas754x1856covers max858+692.5portrait halfheight and1740panorama at58,58.",
            "actors": "Original three beast/adventurer sheets. Stable nativeKu378,593/Wadow261,593/Erwin319,388. ErwinSouth59,North30, actual note2, thenSouth349under the camera. Sourcecoded latefront/back and side turns retained. Green-ray-masked high-error footprints are not accepted as new positions; stable laterclear matches establish them.",
            "light": "Original verified common5111001map_effect.ssbp/map_effect/sunbeam/anime opcode85type1102payload reused, source-pinned native1033layout. Original reaction2is musicalnote, not guessedicon. Specificsunbeam is stopped by verified111/1102before the actual white handoff, preventing rays in the present hall.",
            "music": "Original phase400301la301_dungeon_temple1.acb then400205desertedmetropolis. Existing banksunchanged. Later recordingPCMzero prevents an asserted sourceconfirmedcue timing.",
            "handoff": "Existing op119reads progress/room/grid, selects original secondscript397650804on original503202room6via proven explicit native phase mapping. Firstscript stops there; only second completes. No skippedphase, dummy event or fabricated master.",
            "runtime": "Both phases authored against actual source, compilation/staging and completed-set headless/phoneplayback pending."}}
    scene["authoring_progress"] = {"dialogue": "All24original English pages across both actual scriptparts.",
        "scenery": "Complete treasureview, native rays, empty pedestal, original hall and complete original-source Fina actions.",
        "runtime": "Both native phases authored; compilation, staging and playback pending."}
    scene["status"] = "Native A Strange Friendship authored with complete treasure/friendship sequence, original hall, actual petting/departures and both original script IDs."
    r.save_scene(scene)
    print(json.dumps({"mission": "7650808", "pages": len(pages), "event_parts": 2, "commands": [len(script.commands), len(present.commands)]}))


def native_a_fated_meeting(value):
    """Original gallery approach, nameless recollection and five-dwarf meeting."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280101")
    source = "js6WPdixCmk:47.5-184.25"
    pages = [
        (51.75, "Lid", "Evan, this way!"),
        (55.125, "Evan", "Stop running around, Lid!"),
        (58.25, "Evan", "There are a lot of priceless paintings being kept in this room, understand? Watch your step!"),
        (60.25, "Lid", "Yeah, yeah, I will."),
        (69.875, "Evan", "You're always heading straight for Cid's portrait. Do you even know or care about the other paintings here?"),
        (72.5, "Evan", "You can't be a great airship technician without knowing something about history."),
        (76.25, "Lid", "Don't be a meanie! I AM a budding technician after all!"),
        (80.375, "Lid", "I might be especially fond of Cid's portrait, but it doesn't mean I don't study the others!"),
        (82.25, "Evan", "Really? Well then..."),
        (98.875, "Evan", "You should know what this one is about, right?"),
        (102.5, "Lid", "Oooooofff... 'Course I do!"),
        (106.875, "Lid", "This is where it all began... The fateful scene where Cid meets the dwarves for the first time."),
        (118.125, "", "...I know of technology much more interesting than that which makes a mere clock tick."),
        (122.625, "", "I can teach you what I know...as a token of appreciation for the clock."),
        (126.625, "", "The only human technology ye could give us dwarves that we don't already have is how to fly in the sky, lali!"),
        (131.875, "", "Heh... A ship that flies in the sky is exactly what I'm talkin' about."),
        (141.25, "Dwarf A", "He's here, lali!"),
        (145.375, "Dwarf B", "Finally! What took yeh so long, lali!?"),
        (148.5, "Dwarf C", "Quickly! Yeh said you'd teach us how to build a flyin' ship, lali!"),
        (151.25, "Cid", "I'm sorry you had to wait, but..."),
        (155.375, "Cid", "...you were the ones to insist I remove my armor before talking to you about this."),
        (158.625, "Dwarf A", "It's because that armor is so embarrassin', lali!"),
        (160.0, "Dwarf B", "And scary, lali!"),
        (163.75, "Dwarf C", "We can't introduce yeh to our friends wearin' that, lali!"),
        (167.75, "Dwarf C", "Don't yeh worry, lad! Yeh look like a proper human bein' now, lali!"),
        (171.75, "Dwarf C", "I'll introduce yeh to everyone! C'mon, lali!")]
    named = {"Evan": "100002500", "Cid": "100009800"}
    scene["dialogue"] = []
    for seconds, name, text in pages:
        line = {"source_seconds": seconds, "display_name": name, "text": text,
                "provenance": {"source": source, "review": "Complete original English panel visually inspected, normal native dialogue UI retained."}}
        if not name:
            line["narration"] = True
        elif name in named:
            line["actor_npc_id"] = named[name]
        else:
            line["native_teller"] = True
            if name.startswith("Dwarf"):
                line["actor_npc_id"] = "200103400"
        scene["dialogue"].append(line)
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in (("Evan", "100002500"), ("Cid", "100009800"), ("Dwarf", "200103400"))]
    lid_report = json.loads((r.REPORT.parent/"scene-8280101-lid-generation.json").read_bytes())
    lid = copy.deepcopy(lid_report["asset"])
    scene["animation_assets"] = {"lid_walk": lid}
    direction_indices = [list(range(i, i+4)) for i in (0, 4, 8, 12)]
    raw = r.generated_animation_strip(lid, direction_frame_indices=direction_indices)
    actors = [{"event_id": 200001, "event_kind": 0, "xy": [451, 1403],
        "image": {"atlas_id": 30001, "name": "scene_8280101_lid_walk.png",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "generated_strip": {"animation": "lid_walk", "direction_frame_indices": direction_indices},
            "page_image_hex": struct.pack(">hh7B", 0, 0, 1, 4, 12, 0, 3, 1, 0).hex(),
            "page_flags_hex": "00000000", "event_fields": [80, 120, 0, 0, 0, 0, 100]}},
        {"event_id": 200002, "npc_id": 100002500, "xy": [417, 1674], "layer": 3},
        {"event_id": 200003, "npc_id": 100009800, "xy": [2762, 958], "layer": 3, "initial_visible": False}]
    dwarf_positions = [(2678, 419), (2762, 389), (2845, 419), (2541, 419), (2984, 419)]
    actors.extend({"event_id": 200004+i, "npc_id": 200103400, "xy": [x, y+174],
                   "layer": 3, "initial_visible": False} for i, (x, y) in enumerate(dwarf_positions))
    textures, objects = [], []
    for label, width, height, x in (("gallery", 1856, 1740, 0), ("forge", 640, 1385, 2500)):
        path = f"data/events/art/8280101-{label}-background.png"
        evidence = json.loads((r.REPORT.parent/f"scene-8280101-{label}-generation.json").read_bytes())
        digest = hashlib.sha256((r.ROOT/path).read_bytes()).hexdigest()
        if digest != evidence["sha256"]:
            raise ValueError("Source-specific Skies scenery differs from its generation record")
        textures.append({"path": path, "sha256": digest, "name": f"scene_8280101_{label}.png", "provenance": evidence})
        objects.append({"name": "complete recorded "+label, "texture": digest,
                        "provenance": evidence, "parts": [{"rectangle": [0, 0, width, height],
                        "translation": [x, 174], "scale_percent": 100, "layer": 0, "flip": 0}]})
    title_report = json.loads((r.REPORT.parent/"scene-8280101-title-source.json").read_bytes())
    title = {k: title_report[k] for k in ("path", "sha256")}
    title.update(name="event_title_828.png", provenance={"source": "js6WPdixCmk:181", "method": title_report["method"]})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([475, 1174])
    script.music("la201_town_village.acb")
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.move(200001, 465, 918, 4)
    script.face(200001, 0)
    script.window(True)
    for index in range(12):
        if index == 1:
            script.face(200002, 1, wait=False)
            script.move(200002, 417, 1025, 3)
        elif index == 4:
            script.add(1)
            script.face(200001, 1, wait=False)
            script.move(200001, 465, 635, 3, wait=False)
            script.move(200002, 389, 654, 3, wait=False)
            script.camera(475, 890, 3)
            script.face(200002, 1)
        elif index == 5:
            script.face(200002, 3)
        elif index == 6:
            script.face(200001, 2)
        elif index == 8:
            script.face(200001, 1, wait=False)
            script.face(200002, 1)
        elif index == 9:
            script.add(1)
            script.move(200002, 389, 597, 2)
            script.face(200002, 2)
            script.camera(320, 890, 2)
            script.pause(20)
            script.camera(475, 890, 2)
            script.face(200002, 3, wait=False)
            script.face(200001, 3, wait=False)
            script.move(200002, 1443, 597, 3, wait=False)
            script.move(200001, 1406, 633, 3, wait=False)
            script.camera(1529, 890, 3)
            script.add(1)
            script.face(200002, 1, wait=False)
            script.face(200001, 1)
        elif index == 11:
            script.add(1)
            script.move(200001, 1518, 548, 2, wait=False)
            script.camera(1529, 805, 2)
            script.face(200001, 1)
        script.say(index)
    script.add(1)
    script.add(87)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200001, False)
    script.visible(200002, False)
    script.camera(4320, 866)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    for index in range(12, 16):
        script.say(index)
    script.add(1)
    script.add(14, bytes.fromhex("01ffffff0303"), wait=True)
    script.window(False, force=True)
    script.camera(2820, 866)
    for ident in range(200003, 200009):
        script.visible(ident, True)
    for ident, direction in ((200003, 1), (200004, 0), (200005, 0), (200006, 0), (200007, 1), (200008, 1)):
        script.face(ident, direction, wait=False)
    script.music("la309_dungeon_volcano1.acb")
    script.add(14, bytes.fromhex("00ffffff0303"), wait=True)
    script.pause(35)
    script.add(70, script.actor(200004)+struct.pack(">4i", 1, 70, 0, 0), wait=True)
    script.move(200003, 2762, 650, 2, wait=False)
    script.window(True)
    for index in range(16, 26):
        if index == 17:
            script.add(1)
        elif index == 18:
            script.move(200004, 2706, 650, 2, wait=False)
            script.move(200006, 2817, 650, 2)
            script.face(200004, 3, wait=False)
            script.face(200006, 2, wait=False)
            script.face(200003, 3)
        elif index == 20:
            script.face(200003, 1)
        elif index == 23:
            script.face(200003, 3)
        script.say(index)
    script.add(1)
    script.window(False, force=True)
    for ident in (200004, 200005, 200006):
        script.face(ident, 1, wait=False)
    script.move(200005, 2762, 204, 2, wait=False)
    script.move(200004, 2706, 261, 2, wait=False)
    script.move(200006, 2817, 261, 2, wait=False)
    script.pause(35)
    script.face(200003, 1, wait=False)
    script.move(200003, 2762, 319, 2)
    for ident in (200003, 200004, 200005, 200006):
        script.visible(ident, False)
    script.add(121, r.native_string("event_title_828.png")+struct.pack(">i", 180), wait=True)
    scene["authored_textures"] = textures
    scene["native"] = {
        "format_version": 1033, "map_resource_id": "298281", "room_id": 0,
        "start_position": [0, 8, 20], "dimensions": [80, 33],
        "camera_origin": [155, 482], "camera_target": [475, 1174],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(33) for x in range(80)],
        "objects": objects, "actors": actors, "title_asset": title, **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "All26complete source panels retained. Four source nameless black recollection pages carry narration=True, omitting a fabricated speaker label while using normal nativeopcode8. DwarfA/B/CandLiduse exact localtellers; no fake master IDs. Actual167.75completeframe restores the earlier167.5typingprefix with exact proper human bein' now, lali ending. No invented completion.",
            "gallery": "One registered1856x1740complete gallery generation retains Cidportrait and two different historicalpaintings with their original tables/models/walls. SIFT source63->65/67 proves179.68sourceNorthpan;69->86proves99.22sourceWestpeek;86->98actualEasttraverse reaches674.99sourceEastfromopening. Evanoriginalfullsheet fits9.6-18.6RGBprove North57step then stationary duringWestpeek and subsequent1054nativeEastwalk. Lidcompletegeneratedwalk follows source entrance, turns, eastfollow and final112East/85Northapproach. No tile/columnartcuts.",
            "geometry": "Entire scene art, actors and cameras translated174nativeY before authoring so smallestcamera805exceeds692.5portraitbaseline. Original assets unchanged.80x33blanknativecanvas4640x1914supports max1174+692.5. Gallery0/174,forge2500/174andemptyblackrecordedmemoryview4000/174are separate logical locations, never visibly panned between. Both locations and blackmemory have actualsourcefades. Phonegeometry not yet verified.",
            "forge": "Five original blue dwarf200103400wholeNPCs, originalcivilianCid100009800andEvan100002500retained. InitialA/B/Candtwofurnaceworkerfits13.9-21.6RGB; actualA/Capproach28X/57South, CidNorthentry, source turns, three-dwarfNorthdeparturethenCidfollow. Workersremainatfurnaces. Failed141Cidtemplate33.5at25UIis explicitlyrejected, notused asanentranceposition. Static source-specificforgegenerationpreservesactualfurnaces/platforms/floor/blackboundary, withreportedgeneratedsurfaceanduppercoveragevariation.",
            "music": "Silent originalPCM201Village.991at67.263and309Volcano.994at159.488, no bankbyteschanged. Townfadesby110andactual112/114/116/120/126/130constantzero;87underrecordedblackcutkeepsnamelessmemorysilentexceptsourceadvanceeffects. Volcanoafterwhiteforgeentry, notprefetchorderguess. Source reports scene-8280101-audio-source.jsonandscene-8280101-silent-memory-source.json.",
            "title": title["provenance"],
            "completion": "Exact originalTaking to the Skiescompleteletteringownedin2D, originalnative121goldornament/banner afteractualdeparture. Standardnativefinish24/67/4/92. No reward/gameplay/battleinvented."}}
    scene["authoring_progress"] = {"dialogue": "All26complete original English panels, including source167.75full reassurance and four nameless memory pages.",
        "scenery": "Source-specific complete gallery and forge generated, originalNPCs and originaltitle retained.",
        "runtime": "Native authoring complete; compilation, cumulative staging and playback pending."}
    scene["status"] = "Native A Fated Meeting authored with26complete pages, gallery traversal, nameless memory, original dwarf/Cid gathering and title. Compilation and playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280101", "pages": len(pages), "commands": len(script.commands)}))


def native_general(value):
    """The workshop gathering, actual general entrance and dispersal."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280107")
    source = "js6WPdixCmk:541.5-705.375"
    pages = [
        (550.125, "Dwarf A", "Everyone's here, so let's get started, lali!"),
        (558.5, "Dwarf B", "Except the general...yeh sure we should do this without 'im, lali?"),
        (562.125, "Dwarf C", "He's out on an errand, anyway! We'll tell 'im what we learned later. It's fine, lali!"),
        (567.0, "Dwarf C", "Anyway, hurry up! Tell us everythin', lali!"),
        (570.625, "Cid", "All right, here goes. This is how we go about building an airship..."),
        (576.125, "Dwarf", "What's that, lali?"),
        (580.375, "Dwarf", "Air...ship... A ship for the air! An airship, lali!"),
        (583.75, "Dwarf", "That's really clever, lali!"),
        (589.75, "???", "Ain't yeh guys having a lotta fun without me 'round, eh?"),
        (599.875, "Dwarf B", "I-it's Nagflar!"),
        (603.0, "Dwarf C", "I-I thought yeh were out on an errand, lali!"),
        (605.75, "Dwarf A", "Yeh misunderstand, General! We weren't tryin' to have fun without yeh 'round, lali!"),
        (609.375, "Dwarf C", "Listen and be amazed! We're goin' to build an airship, lali! This human said he'll teach us how!"),
        (612.5, "Nagflar", "What? An airship?"),
        (614.5, "Nagflar", "That's gotta be...an elaborate scam!"),
        (619.625, "Nagflar", "We dwarves belong on the ground, lali!"),
        (624.625, "Nagflar", "Yeh all listen up! Airships ain't nothin' but a pipe dream! It ain't our place, lali!"),
        (629.125, "Nagflar", "We weren't meant to fly, lali!"),
        (634.375, "Dwarf A", "Oh boy... Bet he's just mad he got left out, lali."),
        (638.0, "Dwarf B", "There's no stoppin' 'im once he gets like this. He'll harp on it until he gets his way, lali."),
        (641.25, "Nagflar", "I dare yeh to say that again, lali!"),
        (643.125, "Dwarf C", "I-I didn't say anythin', lali!"),
        (647.875, "Nagflar", "Get back to work, yeh buncha gadders!"),
        (656.375, "Nagflar", "Listen, whippersnapper. Yeh picked the wrong crowd to swindle, lali!"),
        (666.375, "Cid", "...I'm indebted to the dwarves, and this is how I've chosen to repay them; that is all."),
        (670.375, "Nagflar", "Keh! Says yeh! I'd bet my beard you've actually got somethin' else in mind, lali!"),
        (676.625, "Nagflar", "What the heck is this drawing supposed to be? Your so-called airship?"),
        (680.125, "Nagflar", "You just drew some nonsense, thinking we wouldn't understand it anyway, didn't ya?"),
        (683.875, "Nagflar", "This is the dwarves' workplace, lali! Take that scrap of paper with yeh and go back home!"),
        (696.5, "Cid", "...Home, huh?"),
        (702.0, "Cid", "...If I could go back, I would've done that already.")]
    names = {"Cid": "100009800", "Nagflar": "100017700", "Dwarf": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in names.items()]
    scene["dialogue"] = []
    for seconds, name, text in pages:
        line = {"source_seconds": seconds, "display_name": name, "text": text,
                "actor_npc_id": names.get(name, "100017700" if name == "???" else "200103400"),
                "provenance": {"source": source, "review": "Complete English source panel visually checked,567supplies the complete earlier typing prefix."}}
        if name not in names:
            line["native_teller"] = True
        scene["dialogue"].append(line)
    table_report = json.loads((r.REPORT.parent/"scene-8280107-table-generation.json").read_bytes())
    table = copy.deepcopy(table_report["asset"])
    scene["animation_assets"] = {"table_reveal": table}
    crowd = [([124, 609], 0), ([248, 576], 0), ([392, 614], 0),
             ([217, 679], 0), ([370, 753], 2), ([270, 861], 1),
             ([133, 943], 1), ([242, 982], 1), ([326, 967], 1)]
    actors = [{"event_id": 200001, "npc_id": 100009800, "xy": [292, 732], "layer": 3},
              {"event_id": 200002, "npc_id": 100017700, "xy": [370, 1260], "layer": 3, "initial_visible": False}]
    for index, (xy, direction) in enumerate(crowd):
        start = list(xy)
        if index >= 3:
            start[1] += 174
        actors.append({"event_id": 200003+index, "npc_id": 200103400, "xy": start,
                       "layer": 3, "provenance": {"source": source, "role": "Separate actual blue workshop dwarf", "direction": direction}})
    for index in range(2):
        actor = generated_graphic(200012+index, 30012+index, "table_reveal", table,
                                  table_report["native_xy"], index=index, visible=index == 0)
        settings = bytearray.fromhex(actor["image"]["page_image_hex"])
        settings[8] = 4
        actor["image"]["page_image_hex"] = settings.hex()
        actors.append(actor)
    bg = json.loads((r.REPORT.parent/"scene-8280107-workshop-generation.json").read_bytes())
    texture = {"path": bg["path"], "sha256": bg["sha256"], "name": "scene_8280107_workshop.png", "provenance": bg}
    objects = [{"name": "complete workshop with separate foreground table", "texture": bg["sha256"],
                "provenance": bg, "parts": [{"rectangle": [0, 0, 640, 1740], "translation": [58, 174],
                "scale_percent": 100, "layer": 0, "flip": 0}]}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 836])
    script.music("la212_la2_a004_town_O.acb")
    script.window(False, force=True)
    script.face(200001, 1, wait=False)
    script.move(200001, 292, 688, 1, wait=False)
    for index, (xy, direction) in enumerate(crowd):
        script.face(200003+index, 1 if index >= 3 else direction, wait=False)
        if index >= 3:
            script.move(200003+index, *xy, 2, wait=False)
    script.camera(378, 1174, 3)
    script.add(1)
    script.face(200001, 0, wait=False)
    for index, (_, direction) in enumerate(crowd):
        script.face(200003+index, direction, wait=False)
    script.window(True)
    for index in range(31):
        if index == 1:
            script.face(200007, 0)
        elif index == 2:
            script.face(200008, 3)
        elif index == 3:
            script.face(200008, 1)
        elif index == 4:
            script.visible(200012, False)
            script.visible(200013, True)
            script.face(200007, 2)
        elif index == 6:
            script.face(200003, 3)
        elif index == 7:
            script.face(200003, 0)
        elif index == 8:
            script.add(87)
            script.face(200003, 3)
        elif index == 9:
            script.add(1)
            script.music("la309_dungeon_volcano1.acb")
            script.visible(200002, True)
            script.face(200002, 1, wait=False)
            script.move(200002, 370, 864, 3, wait=False)
            targets = [(200003, 124, 579), (200004, 248, 548), (200005, 392, 586),
                       (200006, 216, 651), (200007, 370, 734), (200008, 240, 861),
                       (200009, 103, 943), (200010, 214, 982), (200011, 298, 967)]
            for ident, x, y in targets:
                script.move(ident, x, y, 3, wait=False)
            script.add(1)
            for ident in range(200003, 200008):
                script.face(ident, 0, wait=False)
            script.face(200008, 3)
            script.add(70, script.actor(200007)+struct.pack(">4i", 8, 65, 0, 0), wait=True)
        elif index == 13:
            script.move(200002, 326, 864, 2)
            script.face(200002, 2)
        elif index == 14:
            script.move(200002, 370, 864, 2)
            script.face(200002, 1)
        elif index == 15:
            script.face(200002, 2)
        elif index == 16:
            script.move(200002, 370, 873, 1)
            script.face(200002, 0)
            for ident, x, y in [(200003, 124, 570), (200004, 248, 535), (200005, 392, 576),
                               (200006, 216, 660), (200007, 370, 714), (200008, 261, 861),
                               (200009, 103, 953), (200010, 214, 990), (200011, 298, 976)]:
                script.move(ident, x, y, 2, wait=False)
            script.add(1)
            script.face(200008, 3)
        elif index == 17:
            script.move(200002, 370, 818, 2)
            script.face(200002, 0)
        elif index == 19:
            script.face(200007, 1)
        elif index == 20:
            script.face(200007, 0)
            script.move(200006, 202, 660, 1)
        elif index == 22:
            script.move(200007, 370, 704, 1)
        elif index == 23:
            script.add(1)
            for ident in range(200003, 200008):
                x = next(a["xy"][0] for a in actors if a["event_id"] == ident)
                script.face(ident, 1, wait=False)
                script.move(ident, x, 315, 4, wait=False)
            for ident, x in ((200008, 261), (200009, 103), (200010, 214), (200011, 298)):
                script.face(ident, 0, wait=False)
                script.move(ident, x, 1305, 4, wait=False)
            script.move(200002, 370, 777, 2, wait=False)
            script.pause(155)
            for ident in range(200003, 200012):
                script.visible(ident, False)
            script.face(200002, 1)
        elif index == 24:
            script.move(200001, 277, 644, 1)
            script.face(200001, 1)
        elif index == 26:
            script.move(200002, 366, 777, 1)
            script.face(200002, 2)
        elif index == 28:
            script.face(200002, 1)
        elif index == 29:
            script.add(1)
            script.move(200002, 366, 350, 3)
            script.visible(200002, False)
            script.pause(50)
            script.move(200001, 277, 688, 1)
            script.face(200001, 0)
        elif index == 30:
            script.face(200001, 3)
        script.say(index)
    script.pause(35)
    scene["authored_textures"] = [texture]
    scene["native"] = {
        "format_version": 1033, "map_resource_id": "298281", "room_id": 1,
        "start_position": [1, 6, 14], "dimensions": [13, 33],
        "camera_origin": [58, 144], "camera_target": [378, 836],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(33) for x in range(13)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {
            "source": source,
            "dialogue": "31complete English panels,567completeAnywaypage replaces564.875typingprefix. Exact localDwarfA/B/CandunknownNagflarlabel untilsourceintroduction; EnglishCid100009800/Nagflar100017700/Dwarf200103400mastersretained. No fakeNPCIDor inventedreassurance/rewards.",
            "background": bg,
            "table": table["provenance"],
            "foreground": "Complete262x134native table states at136,747with8pxownershippadding, actuallayer4z24aboveNPC3z21. Empty->paper onlybeforeCid'sairshipexplanation. OriginalsourceextractionwasrejectedbecauseCidtouchesupperrim, so one complete two-stategeneration directly supplies missing cleanforeground. No floating hands from the rejected reference are used.",
            "camera": "Opening actual542/543/544worldY213.667/139.623/65.448relative550, thus337.6nativeSouthcamera836->1174. After546,278-1240independentfeatureinliersprovefixedcamera through704. No invented post-gatheringpan. Entireauthoredcanvastranslated174nativeY;min836>692.5and33rows1914meet1174+692.5. Knownbaseline, not actualphoneproof.",
            "cast_and_actions": "Nine separately instantiatedoriginalblue200103400dwarfs, actualoriginalhorned100017700andcivilian100009800wholePNGs. Sourcefits10.1-34.3RGBwithforegroundocclusionexplicit. InitialsixlowerdwarfsapproachNorthunderactualopeningpan, allsourcefacings/tableturns, originalNative8sweatfromrighttableB. ForemanentersfromSouthafterunknownspeech;upperfivebackNorthandlowerfourWestclearhisapproach, measuredsmallsettlingstepsretained. ActualWest44reaction,South9andNorth55/41foremansteps, nine-dwarfNorth/Southdispersal, CidWest15/North44andlaterSouth44, foremanNorthdeparture. Direct652showsnocrowd; an apparenthorizontalblueposeinresizedcontactwasrejected, no inventedprone/rotatedfleeasset. InitialglobalCidfits32.0-32.9onfloorarearejected; initial44Northapproachisregistrationofvisiblewholebody, notthosefalsematches.",
            "music": "Actual400212TownOstartsunderopening .984at542bank.256/.972at565.331;wrongfirstprefetch309notusedforopening. Stop87beforeunknownspeech, source589/591near-silentwithnostrongbankmatch. Actual309begins594.2725, source595/597/599 .994/.994/.981and620.938/.993, so15Volcanoisbeforephysicalforemanentry. Existingworkingbankbytesunchanged. Reports scene-8280107-audio-source.jsonandscene-8280107-music-entrance-source.json.",
            "termination": "Cid'slastEast-facingreplyremainsat277,688behindtablebeforestandardnativefade/24/67/4/92. Ciddoesnotleaveor vanish; failed699floorfit33.99isnotanexit. Sourceblueprintremainsontable, no inventeditemclaim."}}
    scene["authoring_progress"] = {"dialogue": "31complete original English panels authored.",
        "scenery": "Source-specific workshop, complete two-state foreground table, original nine dwarfs/Nagflar/Cid.",
        "runtime": "Native authoring complete, compilation, cumulative staging and playback pending."}
    scene["status"] = "Native General authored with31complete pages, workshop gathering, paper reveal, actual foreman entrance/dispersal, two original music cues and finalCidreply. Compilation/playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280107", "pages": len(pages), "commands": len(script.commands)}))


def native_a_new_plan(value):
    """The workshop apology, writing state and offscreen warning."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280201")
    source = "js6WPdixCmk:787.125-872.25"
    pages = [
        (795.0, "Dwarf A", "Cid, we're so sorry, lali..."),
        (802.125, "Dwarf B", "Nagflar is the leader of the dwarves in this region, lali."),
        (807.375, "Dwarf C", "With 'im so opposed to the idea, I doubt we could start on a large-scale project like an airship anytime soon, lali..."),
        (811.375, "Cid", "Don't take it to heart. I only wish to pass on airship technology to you as repayment for your kindness."),
        (820.25, "Cid", "I'll draft a more detailed blueprint. When the day eventually comes, I'm sure you'll be able to build it without my help."),
        (826.625, "Dwarf C", "...Okay! I'm sure Nagflar will get over 'imself one day, and then we can finally build that airship!"),
        (832.75, "Dwarf B", "Can yeh make a blueprint that's not completely unreadable, though?"),
        (836.75, "Cid", "Right... I knew it wouldn't be easy to convey my methods."),
        (840.75, "Cid", "That's why I was hoping I could supplement the blueprint by advising you in person..."),
        (843.125, "Nagflar", "Heeeey!!"),
        (847.625, "Nagflar", "Where is everybody? You'd better not let me catch yeh slackin' off somewhere, lali!"),
        (849.25, "Dwarf A", "Uh-oh!"),
        (853.125, "Dwarf B", "He's gonna ignore us for at least a month if he sees Cid still standin' 'round here, lali!"),
        (860.5, "Dwarf C", "Okay, Cid, just make sure yer next blueprint is dwarf-friendly!"),
        (864.25, "Cid", "Oh boy..."),
        (868.0, "Cid", "Guess I should head to town to look for some stationery...")]
    masters = {"Cid": "100009800", "Nagflar": "100017700", "Dwarf": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in masters.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": masters.get(name, "200103400"),
                          **({"native_teller": True} if name.startswith("Dwarf ") else {}),
                          "provenance": {"source": source, "review": "Complete English panel visually inspected;843.125supplies actual brief shout."}}
                         for t, name, text in pages]
    furniture = json.loads((r.REPORT.parent/"scene-8280201-original-furniture-source.json").read_bytes())
    props = {item["state"]: item for item in furniture["outputs"]}
    writing = json.loads((r.REPORT.parent/"scene-8280201-writing-generation.json").read_bytes())
    scene["animation_assets"] = {"cid_writing_table": copy.deepcopy(writing["asset"])}

    def original_object(ident, atlas, name, shown, layer):
        item = props[name]
        if hashlib.sha256((r.ROOT/item["path"]).read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Complete original workshop furnishing changed")
        return {"event_id": ident, "event_kind": 0, "xy": item["native_xy"], "image": {
            "atlas_id": atlas, "name": f"scene_8280201_{name}.png", "source": item["path"], "sha256": item["sha256"],
            "page_image_hex": struct.pack(">hh7B", 0, 0, 0, 0, 0, 0, layer, int(shown), 0).hex(),
            "page_flags_hex": "00000000", "event_fields": [*item["size"], 0, 0, 0, 0, 100]}}

    actors = [{"event_id": 200001, "npc_id": 100009800, "xy": [184, 625], "layer": 3},
              {"event_id": 200002, "npc_id": 200103400, "xy": [248, 671], "layer": 3},
              {"event_id": 200003, "npc_id": 200103400, "xy": [270, 616], "layer": 3},
              {"event_id": 200004, "npc_id": 200103400, "xy": [248, 559], "layer": 3}]
    for ident, name, shown, layer in ((200010, "empty_table", True, 4), (200011, "stationery_table", False, 4),
                                      (200012, "left_stool", True, 2), (200013, "right_stool", True, 2)):
        actors.append(original_object(ident, 30000+ident-200000, name, shown, layer))
    writer = generated_graphic(200014, 30014, "cid_writing_table", writing["asset"], writing["native_xy"], index=0)
    settings = bytearray.fromhex(writer["image"]["page_image_hex"])
    settings[8] = 4
    writer["image"]["page_image_hex"] = settings.hex()
    actors.append(writer)
    bg = json.loads((r.REPORT.parent/"scene-8280201-workshop-generation.json").read_bytes())
    scene["authored_textures"] = [{"path": bg["path"], "sha256": bg["sha256"],
                                  "name": "scene_8280201_extended_workshop.png", "provenance": bg}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([542, 939])
    script.music("la309_dungeon_volcano1.acb")
    script.window(False, force=True)
    for ident, direction in ((200001, 3), (200002, 1), (200003, 2), (200004, 2)):
        script.face(ident, direction, wait=False)
    script.camera(378, 1024, 2)
    script.window(True)
    for index in range(16):
        if index == 2:
            script.face(200004, 2)
        elif index == 3:
            script.face(200002, 2)
        elif index == 4:
            script.add(1)
            script.move(200001, 184, 684, 1)
            for ident in (200001, 200010):
                script.visible(ident, False)
            script.visible(200014, True)
            script.face(200002, 0, wait=False)
            script.face(200004, 0)
        elif index == 5:
            script.visible(200014, False)
            script.visible(200011, True)
            script.visible(200001, True)
            script.face(200001, 0, wait=False)
            script.face(200002, 2)
        elif index == 7:
            script.face(200001, 0)
        elif index == 8:
            script.face(200001, 1)
        elif index == 9:
            script.add(1)
            script.move(200001, 184, 600, 2)
            script.face(200001, 0, wait=False)
            for ident, x, y in ((200002, 248, 643), (200003, 270, 588), (200004, 248, 531)):
                script.move(ident, x, y, 3, wait=False)
            script.add(1)
            for ident in (200002, 200003, 200004):
                script.face(ident, 0, wait=False)
            for x in (383, 373, 383):
                script.camera(x, 1024)
                script.pause(3)
        elif index == 10:
            script.camera(373, 1024)
        elif index == 11:
            script.face(200004, 2)
        elif index == 12:
            for ident, x in ((200002, 248), (200003, 270)):
                script.face(ident, 1, wait=False)
                script.move(ident, x, 325, 3, wait=False)
            script.face(200004, 0, wait=False)
            script.move(200004, 384, 643, 2, wait=False, vertical_first=True)
        elif index == 13:
            script.add(1)
            script.visible(200002, False)
            script.visible(200003, False)
            script.face(200004, 3)
        elif index == 14:
            script.move(200004, 760, 643, 4)
            script.visible(200004, False)
            script.face(200001, 0)
        elif index == 15:
            script.face(200001, 3)
        script.say(index)
    script.pause(60)
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 2,
        "start_position": [2, 9, 16], "dimensions": [16, 33],
        "camera_origin": [222, 246], "camera_target": [542, 939],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(33) for x in range(16)],
        "objects": [{"name": "complete source-exposed farEast workshop", "texture": bg["sha256"],
            "provenance": bg, "parts": [{"rectangle": [0, 0, 824, 1740], "translation": [58, 174],
            "scale_percent": 100, "layer": 0, "flip": 0}]}], "actors": actors, **script.finish(),
        "provenance": {"source": source, "background": bg, "furniture": furniture,
            "writing": writing["asset"]["provenance"],
            "dialogue": "16complete actual English pages, including843.125Heeeey!!. Nagflar'stwo linesareoffscreen, no inventedvisibleforeman. ExistingEnglishCid/NagflarandlocalDwarfA/B/Cnames retained.",
            "camera": "Source702->795workshop106featureinlierswith94.896YestablishesNorth150nativebaseline1024. Opening788relative795has-104.838X/+53.577Y,140inliers:542,939->378,1024. Source802-840650-780inliersprovesfixedlatercamera. Actualbriefshout-3.1Xthen+3.0isnative5pxop6jolt, settlesWest5.16x33blankcanvascontains862maxXand1716.5Y. Phonegeometrypending.",
            "writing_alignment": "Originaltablegrayanchor[4,5]alignsexporteduniformcompound[11,79]at126,681. Failedsourcecropcontainedfloorandisnotusedtostretchbody. HideordinaryCidandemptytableonlyfordrawingpage, restoreoriginalCidandactualsmallstationeryafterward. EarlierGeneral'slargepaperisnotusedasthisscene'snewbooks/papers.",
            "actors": "OriginalCidEast81,186/RGB15.1, laterSouth81,223/RGB21.3then170/RGB18.1-18.5.59Southand84Northsteps, finalEastturn. Failed820floorfitRGB34triggersdirectgenerationofheldwritingcompound. OriginalblueNPCsleaveNorth/North/East, source860.5lastEastpose8at212,197RGB17.7gives384,643. Source870CidstillstandsEast, so no finalwalkoutinvented.",
            "music": "Existing400309continuous, originalPCM799.144/.995,827.188/.994,855.231/.971withnativebankloop. No inventedstopatNagflarvoice, no bankbyteschanged.",
            "completion": "OriginalfurnitureandlaststationeryreplyholdEast, normalnative8and24/67/4/92completion. No inventeditemclaim/reward."}}
    scene["authoring_progress"] = {"dialogue": "16complete English source panels.",
        "scenery": "Source-specific chain extension, complete original furniture, held generated writingcompound.",
        "runtime": "Native authoring complete; compilation, staging and playback pending."}
    scene["status"] = "Native A New Plan authored with16complete panels, actual writingstate, offscreen warning and three departures. Compilation/playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280201", "pages": len(pages), "commands": len(script.commands)}))


def native_a_peculiar_girl(value):
    """Actual shop conversation and Melete's street drawing encounter."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280207")
    source = "js6WPdixCmk:1246-1391.875"
    pages = [
        (1249.75, "Shopkeeper", "We don't stock stuff like that, unfortunately..."),
        (1254.625, "Shopkeeper", "Can't you just estimate? What could you possibly need a measuring tool like that for, anyway?"),
        (1257.625, "Cid", "...Never mind. Thanks for checking."),
        (1271.0, "Cid", "This is bad... It's like drafting supplies and guidebooks don't exist in Lapis at all."),
        (1276.125, "Cid", "(Even though it's been a few hundred years since we were blasted to this planet...)"),
        (1279.875, "Cid", "(...I still know virtually next to nothing about Lapis.)"),
        (1289.0, "Cid", "(...What a strange person!)"),
        (1292.0, "Cid", "(Or...is that normal for Lapis? I just don't know...)"),
        (1294.625, "Cid", "(I don't know a single thing about this world!)"),
        (1302.375, "Cid", "(I don't even have an inkling of what's so hard to understand about this blueprint of mine...)"),
        (1308.625, "???", "Are you trying to draw something?"),
        (1313.25, "Cid", "(That weirdo's talking to me...)"),
        (1315.625, "Cid", "No, not a drawing. I'm trying to make a draft...a blueprint."),
        (1319.25, "???", "A blueprint. Isn't that basically a drawing?"),
        (1321.5, "Cid", "I guess that's true..."),
        (1323.5, "???", "In that case..."),
        (1327.125, "???", "...leave it to me! The name's Melete."),
        (1333.5, "Melete", "Is that what you're trying to draw?"),
        (1338.625, "Cid", "Y-yeah, but wait. Apparently this format is difficult to understand for the people here, so..."),
        (1352.0, "Melete", '"Blueprint For Dummies" - By Melete'),
        (1354.0, "Cid", "What the...!?"),
        (1360.0, "Cid", "...It's perfect."),
        (1363.625, "Cid", "Visually easy to follow...yet technically accurate and comprehensive!"),
        (1366.5, "Melete", "Well, that was fun. What is this, anyway?"),
        (1369.875, "Cid", "It's...a ship. A ship that flies."),
        (1372.75, "Melete", "That would be a lovely thing to see indeed."),
        (1380.5, "Melete", "Ciao!"),
        (1389.375, "Cid", "Who exactly was that?")]
    cast = {"Cid": "100009800", "Shopkeeper": "200101030", "Melete": "100017600"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": cast.get(name, "100017600"),
                          **({"native_teller": True} if name in ("Shopkeeper", "???") else {}),
                          "provenance": {"source": source, "review": "Complete source panel visually checked,1360and1389.375restore truncated drafts."}}
                         for t, name, text in pages]
    reading = json.loads((r.REPORT.parent/"scene-8280207-reading-generation.json").read_bytes())
    scene["animation_assets"] = {"cid_reading": copy.deepcopy(reading["asset"])}
    actors = [{"event_id": 200001, "npc_id": 100009800, "xy": [320, 592], "layer": 3},
              {"event_id": 200002, "npc_id": 200101030, "xy": [320, 480], "layer": 3},
              {"event_id": 200003, "npc_id": 100009800, "xy": [1320, 929], "layer": 3, "initial_visible": False},
              {"event_id": 200004, "npc_id": 100017600, "xy": [1458, 420], "layer": 3, "initial_visible": False},
              generated_graphic(200005, 30005, "cid_reading", reading["asset"], reading["native_xy"])]
    textures, objects = [], []
    for name in ("shop", "lane"):
        bg = json.loads((r.REPORT.parent/f"scene-8280207-{name}-generation.json").read_bytes())
        textures.append({"path": bg["path"], "sha256": bg["sha256"], "name": f"scene_8280207_{name}.png", "provenance": bg})
        objects.append({"name": "complete registered "+name, "texture": bg["sha256"], "provenance": bg,
            "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"],
                       "scale_percent": 100, "layer": 0, "flip": 0}]})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 866])
    script.music("la201_town_village.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 0)
    for index in range(28):
        if index == 3:
            script.add(1)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200001, False)
            script.visible(200002, False)
            script.camera(1378, 1174)
            script.visible(200003, True)
            script.face(200003, 1)
            script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
            script.add(14, bytes.fromhex("000000000303"), wait=True)
        elif index == 6:
            script.add(1)
            script.visible(200004, True)
            script.face(200004, 1, wait=False)
            script.move(200003, 1320, 589, 3, wait=False)
            script.camera(1378, 948, 2)
        elif index == 10:
            script.add(1)
            script.move(200003, 1320, 617, 1, wait=False)
            script.move(200004, 1320, 475, 2)
            script.face(200004, 0)
        elif index == 13:
            script.music("la302_dungeon_forest1.acb")
        elif index == 16:
            script.face(200004, 0)
        elif index == 19:
            script.add(1)
            script.pause(60)
            script.face(200004, 1)
            script.pause(180)
            script.face(200004, 0)
            script.pause(180)
            script.visible(200003, False)
            script.visible(200005, True)
            script.pause(180)
        elif index == 26:
            script.add(1)
            script.visible(200005, False)
            script.visible(200003, True)
            script.face(200003, 1, wait=False)
            script.move(200004, 1320, 362, 2, wait=False)
            script.camera(1378, 834, 2)
            script.face(200004, 3)
        elif index == 27:
            script.add(1)
            script.move(200004, 1320, 50, 4)
            script.visible(200004, False)
        script.say(index)
    script.add(111, struct.pack(">i", 1102))
    script.pause(30)
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 3,
        "start_position": [3, 6, 15], "dimensions": [30, 34],
        "camera_origin": [58, 174], "camera_target": [378, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(34) for x in range(30)],
        "objects": objects, "actors": actors, "common_resource_ids": ["5111001"], **script.finish(),
        "provenance": {"source": source,
            "dialogue": "28complete source English panels. Shop startswithactualShopkeeperreply, no inventedmissingCidquestion. ExactShopkeeperlocaltellerand???untilMeleteintroducesherself.1360full ...It's perfect. hasactualperiod,1389.375fullWho exactly was that? replacesdrafttypingprefix. No inventedblueprinttextbeyondsource'squotedtitle.",
            "cast": "UnchangedoriginalCid100009800andMelete100017600wholePNGs. OneboundedcommonsheetfitidentifiesactualShopkeeperas200101030South17.45RGB, competinggenericmen34-35rejected. CidshopNorth168,265RGB16.70,keeper168,194;source projection640/410X,1.58Y. OutdoorCidNorth168,283RGB15.3then211duringpan,229after28South,301atfinalcameraRGB16.87. OriginalMeleteN256,104thenSouth168,139;higher31-42RGBunderleaflightrecordedaslimitation, notafakereplacementmaster.",
            "backgrounds": [t["provenance"] for t in textures],
            "layout": "Wholegeneratedplateintegrationusesactualshop43andlane24featureinliers. Shopwhole812x1110at-27,191reflectssource1.2689X/.8017Y;lanewhole640x1158at1058,193reflectsdominant.60524Ywhilefullviewportwidthretained. No localartcuts, drawnpatchesoractorcoordinatechanges. Rawpre-normalizationimagesretainedonceinexistingbackuphomeforrecovery. Generatedlandmark/textureandfewpixelrotation/horizontaldiscrepanciesremainexplicit.",
            "routes_and_camera": "Realblackshop-to-lanecut, no visiblepanthroughgap. Firstoutdoorcamera1378,1174. NativeCidNorth340withsourceNorthcamera226to948revealsMelete, actualCidSouth28andMeleteWest138/South55beforeherspeech. Static193-216inliersproveconversationview, lastNorthcamera114to834beforeCiao, MeleteNorth113then312exit. Cidunchanged1320,617renderssourcefinal168,301. Allcameras>=834;1740x1972blankcanvascontainsmax1698X/1866.5Y, source-bluecinemaoccludesunrecordedlowerterrain. Phonegeometrypending.",
            "drawing": reading["asset"]["provenance"],
            "drawing_action": "Direct1340/1343/1346/1349fieldreviewestablishesblankcinemawhileMeletefacesNorththenSouthandCidraisesforearms. Native180ticksourceheldphasespreservetheautoactionwithoutasubstitutedlightbulborinventedtoolpickup. OrdinaryCidreturnsbeforefarewell. No physicalgiantBlueprintForDummiesplacard, thatwordingbelongsinactualnative8dialogueonly.",
            "light": "Actualleaf-lightvariesoveractorsandroad. Exactprovennative85map_effect.ssbp/map_effect/sunbeam/anime,type1102,existingcommon5111001unchanged. MountviaexplicitexistingF_MAP_EXTmechanismandclear111/int1102beforecompletion. No sunbeaminside shop, no86misusedasdelete.",
            "music": "Existing400201Village.998at1267.131inside/outsideinitialcontinuity;400302Forest.975at1365.744offset47.99establishes1317.75cuebetweenCid'sblueprintclarificationandMelete'sreply.1316.438five-secondwindowstraddlescueandweak.309isnotacceptedasanewbankidentity. Switchbeforepage13, no bankbyteschanged.",
            "termination": "MeletevisibleforCiaoafterNorth113step/camera114, thenoriginalNorthdeparturebeforelastCidquestion. Cidwatchesfromsameworldposition, notinventeddeparture/reward. Standardnative8and24/67/4/92finish."}}
    scene["authoring_progress"] = {"dialogue": "28complete English source panels with exact unknown-name reveal.",
        "scenery": "Two source-specific whole registered backgrounds, original three masters and generated complete reading action.",
        "runtime": "Native authoring complete; compilation, cumulative staging and playback pending."}
    scene["status"] = "Native A Peculiar Girl authored with28complete panels, shop cut, two actual Northpans, Melete drawing/read action and farewell. Compilation/playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280207", "pages": len(pages), "commands": len(script.commands)}))


def native_beginning_dream(value):
    """Revised blueprint agreement, original painting and Melete's approach."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280301")
    source = "js6WPdixCmk:1476.625-1620.5"
    pages = [
        (1484.125, "Dwarf", "Cid! Have yeh fixed yer blueprint, lali?"),
        (1488.75, "Cid", "Yes. Prepare to be amazed."),
        (1492.75, "Nagflar", "Yeh again, lali! What do yeh want this time!?"),
        (1499.75, "Dwarf", "Ge-General!"),
        (1503.125, "Cid", "I don't care that you hate me, but look at this blueprint first, before you say anything."),
        (1505.875, "Cid", "I'm confident you'll like it, at least."),
        (1508.125, "Nagflar", "Keh! Probably more incomprehensible hogwash yeh came up with to try to trick us again, lali..."),
        (1514.75, "Nagflar", "What...What is this!?"),
        (1517.25, "Nagflar", "I can't... This is just..."),
        (1520.5, "Nagflar", "It's just amazin', lali! Both the mechanism and design..."),
        (1522.875, "Nagflar", "This thin' can fly!"),
        (1525.875, "Nagflar", "Hey, yeh! Yeh tellin' me we can build this thin'!?"),
        (1528.625, "Cid", "Yeah, but only with your permission."),
        (1532.75, "Nagflar", "Permission bermission, lali! I ain't gonna say no after seein' this beauty!"),
        (1536.25, "Nagflar", "Yeh lot, listen up! From now on, us dwarves are gonna be changing gears!"),
        (1539.25, "Nagflar", "Now, we aim for the sky, lali!"),
        (1542.25, "Nagflar", "We're at the dawn of a new era of airship buildin'!"),
        (1547.125, "Nagflar", "Hey, yeh! What's yer name?"),
        (1548.625, "Cid", "Cid."),
        (1552.875, "Nagflar", "Right then, Cid! Yeh gotta understand that there ain't no gettin' off this ship we're on, lali!"),
        (1556.0, "Nagflar", "You're stickin' with us until we finish buildin' it, whether yeh like it or not!"),
        (1559.25, "Cid", "You couldn't get rid of me if you tried."),
        (1587.5, "Nagflar", "Wh-who's this!?"),
        (1592.0, "Cid", "Y-you're...! What are you doing here?"),
        (1593.625, "Melete", "Don't mind me."),
        (1596.5, "Nagflar", "Don't mind yeh? This is the workplace of the dwarves, lali!"),
        (1601.875, "Nagflar", "Yeh can't just come waltzin' in like it belongs to yeh!"),
        (1604.5, "Melete", "I only wish to draw."),
        (1608.5, "Melete", "Mister over there looks picture-perfect when he's working."),
        (1612.5, "Nagflar", "...Picture-perfect? Ya mean, you're making a record of my great accomplishments?"),
        (1618.125, "Nagflar", "I like yeh, lali! Stay and draw as many pictures as yeh want!")]
    cast = {"Cid": "100009800", "Nagflar": "100017700", "Melete": "100017600", "Dwarf": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": cast[name], **({"native_teller": True} if name == "Dwarf" else {}),
                          "provenance": {"source": source, "review": "Complete original English panel visually transcribed."}}
                         for t, name, text in pages]
    blueprint = json.loads((r.REPORT.parent/"scene-8280301-cid_blueprint-original-source.json").read_bytes())
    painting = json.loads((r.REPORT.parent/"scene-8280301-painting-original-source.json").read_bytes())
    raised = json.loads((r.REPORT.parent/"scene-8280301-nagflar-raised-original-source.json").read_bytes())
    bg = json.loads((r.REPORT.parent/"scene-8280301-hall-generation.json").read_bytes())
    scene["animation_assets"] = {"cid_blueprint": copy.deepcopy(blueprint["asset"]),
                                  "painting": copy.deepcopy(painting["asset"]),
                                  "nagflar_raised": copy.deepcopy(raised["asset"])}
    actors = [{"event_id": 200001, "npc_id": 100009800, "xy": [320, 853], "layer": 3},
              {"event_id": 200002, "npc_id": 100017700, "xy": [756, 593], "layer": 3, "initial_visible": False},
              {"event_id": 200003, "npc_id": 100017600, "xy": [320, 1075], "layer": 3, "initial_visible": False},
              generated_graphic(200004, 30004, "cid_blueprint", blueprint["asset"], blueprint["native_xy"], index=0),
              generated_graphic(200005, 30005, "painting", painting["asset"], painting["native_xy"], index=0),
              generated_graphic(200006, 30006, "nagflar_raised", raised["asset"], raised["native_xy"], index=0),
              {"event_id": 200007, "npc_id": 100017600, "xy": [2320, 1075], "layer": 3, "initial_visible": False}]
    dwarf_positions = [[209, 367], [264, 424], [375, 452], [70, 536], [125, 536], [514, 536], [598, 536]]
    for index, xy in enumerate(dwarf_positions):
        actors.append({"event_id": 200010+index, "npc_id": 200103400, "xy": xy, "layer": 3})
    textures = [{"path": bg["path"], "sha256": bg["sha256"], "name": "scene_8280301_hall.png", "provenance": bg}]
    objects = [{"name": "complete registered forge hall", "texture": bg["sha256"], "provenance": bg,
                "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"],
                           "scale_percent": 100, "layer": 0, "flip": 0}]}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 866])
    script.music("la309_dungeon_volcano1.acb")
    for ident, direction in ((200001, 1), (200010, 2), (200011, 3), (200012, 2),
                             (200013, 1), (200014, 1), (200015, 1), (200016, 1)):
        script.face(ident, direction, wait=False)
    script.move(200001, 320, 593, 3)
    for ident, direction in ((200010, 0), (200011, 0), (200012, 0),
                             (200013, 3), (200014, 3), (200015, 2), (200016, 2)):
        script.face(ident, direction, wait=False)
    for index in range(len(pages)):
        if index == 1:
            script.add(1)
            script.face(200010, 3, wait=False)
            script.move(200010, 320, 367, 2, wait=False)
            script.move(200013, 125, 536, 2, wait=False)
            script.move(200014, 153, 536, 2, wait=False)
            script.move(200016, 542, 536, 2)
            script.face(200013, 0, wait=False)
            script.face(200014, 0, wait=False)
            script.face(200015, 0, wait=False)
            script.face(200016, 0, wait=False)
            script.move(200013, 125, 650, 2, wait=False)
            script.move(200014, 153, 564, 2, wait=False)
            script.move(200015, 514, 593, 2, wait=False)
            script.move(200016, 542, 650, 2)
            for ident, direction in ((200010, 0), (200013, 3), (200014, 3), (200015, 2), (200016, 2)):
                script.face(ident, direction, wait=False)
        elif index == 3:
            script.add(1)
            script.face(200001, 3, wait=False)
            script.camera(544, 866, 2)
            script.visible(200002, True)
            script.face(200002, 2)
            script.move(200002, 680, 593, 3)
            script.move(200002, 437, 593, 3, wait=False)
            script.camera(378, 866, 2)
        elif index == 4:
            script.add(1)
            script.face(200001, 2, wait=False)
            script.move(200001, 292, 593, 1, wait=False)
            script.move(200002, 403, 593, 1)
            script.face(200001, 3)
            script.visible(200001, False)
            script.visible(200004, True)
            script.move(200015, 514, 536, 1)
            script.face(200015, 2)
        elif index == 6:
            script.visible(200004, False)
            script.visible(200001, True)
            script.move(200002, 348, 593, 1)
        elif index == 7:
            script.add(1)
            script.face(200002, 3)
            script.move(200002, 375, 593, 1)
            script.face(200002, 1)
            script.add(70, struct.pack(">iiiii", 200002, 1, 0, 100, 0))
        elif index == 10:
            script.visible(200002, False)
            script.visible(200006, True)
            script.music("la315_dungeon_mountains1.acb")
        elif index == 17:
            script.visible(200006, False)
            script.visible(200002, True)
            script.face(200002, 2)
        elif index == 22:
            script.add(1)
            script.window(False, force=True)
            script.visible(200003, True)
            script.face(200003, 1)
            script.move(200003, 320, 705, 3)
            script.face(200003, 3)
            script.move(200003, 459, 705, 2)
            script.face(200003, 1)
            script.move(200003, 459, 593, 2)
            script.face(200003, 2)
            script.pause(45)
            script.face(200003, 0)
            script.move(200003, 459, 1075, 4)
            script.face(200003, 2)
            script.move(200003, 320, 1075, 2)
            script.face(200003, 0)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200003, False)
            script.visible(200005, True)
            script.camera(2378, 866)
            script.face(200007, 0)
            script.visible(200007, True)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.pause(180)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200005, False)
            script.visible(200007, False)
            script.camera(378, 866)
            script.visible(200003, True)
            script.face(200003, 1)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.music("la309_dungeon_volcano1.acb")
            script.move(200003, 320, 956, 2, wait=False)
            script.camera(378, 1092, 2)
            script.face(200001, 0, wait=False)
            script.face(200002, 3)
            script.move(200002, 389, 593, 1)
            script.face(200002, 0)
            script.window(True, force=True)
        elif index == 23:
            script.add(1)
            script.move(200003, 320, 735, 3)
            script.face(200003, 1)
        elif index == 30:
            script.visible(200002, False)
            script.move(200006, raised["native_xy"][0]+14, raised["native_xy"][1], 1)
            script.visible(200006, True)
        script.say(index)
    script.pause(30)
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 4,
        "start_position": [4, 6, 15], "dimensions": [52, 34],
        "camera_origin": [58, 174], "camera_target": [378, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(34) for x in range(52)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "All31complete English source pages, Dwarf exact local teller and existing named Exvius IDs. Blueprint discussion is in actual entrance hall, not earlier plan's invented table.",
            "cast": "Seven separate original blue dwarfs, civilianCid, Nagflar and Melete. Exact normal masters unchanged. Original whole heldCid/paper and raisedNagflar bodies recovered from same1478vacatedfloor, no generated pose or fake combined NPCmaster. Originalpose reports pin ownership/placement.",
            "camera": "Source1478/1482identity330/1078inliers. Actual1495/1497East106.46sourcepixels(166native), then1499identity393inliers. Later1582/1584Southpan reaches143.27sourcepixels(226native); all dialogue before1562static518-534inliers. Source-relative actors preserve measured world positions through pans.52x34canvas contains actualplatecamera and all baselines.",
            "routes": "CidNorth260entry thenWest28, seven dwarfs separate recorded sides and upperDwarfEast111. NagflarWestentry under actualEastreveal/return, West34then55 andEast27toexamineblueprint. Actualnative exclamation beforeWhat is this. LastSouthraisedpose is actual original, not guessed genericemotion. MeleteSouthentrance, East/Northinspection, returnSouth, North119withcameraSouth226andNorth221approach beforeCidquestion. Invisible short transition legs retain explicit adaptation rather than fictitious originalcommands.",
            "art": bg,
            "painting": painting["asset"]["provenance"],
            "painting_action": "Blankcinema exposes complete lowerroundfurnaces. Melete's full original framed painting includes its detached Launching a Dreamplaque and genuine signature, owned asonewholeobject; originalpaintedactorsremainwithinactualpainting. Dedicatedemptyfieldblackarea shows exactfullart and originalMeleteoutside, thenreturnsactualhall. Sourcegrowingframe/dissolve is approximated by nativeblacktransition aroundwholeoriginalstill; no fabricated painting/image or UItext substitute. No content omitted from fullpainting/plaque.",
            "music": "Original309.994at1497.456offset36.27425.315.952at1546.062offset24.07establishes1521.99cuebeforeThis thin can fly.309.983at1594.669offset10.82establishes1583.85return duringSouthcamera. No guessed302prefetchcue or bankbyteschanged.",
            "termination": "Melete remainsNorth withCid/NagflarSouth, actualraisedapproval beforelastpage. Normalnative8dialogue and24/67/4/92completion, no inventedrewards/mechanics."}}
    scene["authoring_progress"] = {"dialogue": "31complete original English panels.",
        "scenery": "Wholeforgehall with both realcameraextents, complete originalpainting/plaque, originalheldposes.",
        "runtime": "Nativeauthoringcomplete, compilation/staging/playbackpending."}
    scene["status"] = "Native Beginning of the Dream authored with31panels, actualblueprintposes, originalpainting andMeleteentrance. Playbackpending."
    scene["plan"].update({
        "setting": "Actual paired-furnace entrance hall, with upper stairs and both lower round furnaces visible during the painting action.",
        "observed_cast": ["Cid", "Nagflar", "Melete", "Seven Dwarves"],
        "storyboard": [{"order": 1, "action": "Bring Cid North, separate the seven dwarfs and use the recorded East reveal/West return for Nagflar's entrance."},
                       {"order": 2, "action": "Present the blueprint as Cid's actual held pose in the hall, retain Nagflar's examination and raised-arm agreement."},
                       {"order": 3, "action": "Expose the full hall, bring Melete around the pair and South, show her original framed painting with its plaque, then follow her return and approval."}],
        "camera_plan": "Initial static hall, actual East166/West166 reveal, full-height painting action, then South226 follow before Melete's North approach.",
        "effect_plan": ["Native exclamation at the examination", "Original whole framed painting and plaque", "Actual raised-arm character poses"],
        "asset_plan": "Original masters and complete recorded held poses, original complete painting/plaque; complete generated hall retains both camera extents and all four furnaces."})
    r.save_scene(scene)
    print(json.dumps({"mission": "8280301", "pages": len(pages), "commands": len(script.commands)}))


def native_a_summons(value):
    """Both actual craft locations, working counter occlusion and harbor water."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280306")
    source = "js6WPdixCmk:1908-1983.875"
    pages = [
        (1916.0, "Dwarven Welder", "General Nagflar!? What are yeh doin' here?"),
        (1920.875, "Nagflar", "What do yeh mean, what?"),
        (1922.75, "Nagflar", "Yeh oughta be askin' yerself why you're still here, hammerin' away at these petty jobs!"),
        (1926.625, "Nagflar", "Haven't yeh heard? From now on, us dwarves are gonna be..."),
        (1928.75, "Nagflar", "...buildin' airships, lali!"),
        (1934.25, "Dwarven Welder", "Say what now? Airships!?"),
        (1938.375, "Dwarven Welder", "That sounds amazin', lali!"),
        (1939.625, "Dwarven Welder", "I always knew yeh had it in yeh, sir!"),
        (1942.75, "Dwarven Welder", "What am I still doin' here? I gotta return to the forge right away, lali!"),
        (1957.375, "Dwarven Polisher", "General! Listen to me, lali!"),
        (1960.25, "Dwarven Polisher", "No matter what we do, ye humans are so cold to us!"),
        (1962.75, "Dwarven Polisher", "They're always mockin' us and bein' rude, even when we do such good work for them!"),
        (1966.125, "Nagflar", "Quit yer yappin' and come back to the forge! Now is the time for us dwarves to band together as one, lali!"),
        (1967.375, "Nagflar", "Because from now on..."),
        (1969.625, "Nagflar", "...we're gonna be building airships!"),
        (1974.875, "Dwarven Polisher", "D-did yeh say, airships!? Yeh should've said so sooner, lali!"),
        (1978.375, "Dwarven Polisher", "I'm in! I'm in! I'm totally in!"),
        (1979.375, "Dwarven Polisher", "I'm headin' back right now! Full speed ahead, lali!")]
    cast = {"Nagflar": "100017700", "Dwarven Welder": "200103400", "Dwarven Polisher": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": cast[name], **({"native_teller": True} if name != "Nagflar" else {}),
                          "provenance": {"source": source, "review": "Complete original English source panel visually transcribed."}}
                         for t, name, text in pages]
    counter = json.loads((r.REPORT.parent/"scene-8280306-counter-generation.json").read_bytes())
    raised = json.loads((r.REPORT.parent/"scene-8280306-raised-original-source.json").read_bytes())
    water = json.loads((r.REPORT.parent/"scene-8280306-water-generation.json").read_bytes())
    scene["animation_assets"] = {"counter": copy.deepcopy(counter["asset"]),
                                  "nagflar_raised": copy.deepcopy(raised["asset"]),
                                  "harbor_water": copy.deepcopy(water["asset"])}
    actors = [{"event_id": 200001, "npc_id": 100017700, "xy": [496, 488], "layer": 3},
              {"event_id": 200002, "npc_id": 200103400, "xy": [209, 964], "layer": 3},
              {"event_id": 200003, "npc_id": 100017700, "xy": [2275, 807], "layer": 3, "initial_visible": False},
              {"event_id": 200004, "npc_id": 200103400, "xy": [2459, 664], "layer": 3, "initial_visible": False},
              {"event_id": 200005, "npc_id": 200101020, "xy": [2099, 294], "layer": 3, "initial_visible": False},
              {"event_id": 200006, "npc_id": 200101200, "xy": [2375, 297], "layer": 3, "initial_visible": False},
              {"event_id": 200007, "npc_id": 200101110, "xy": [2534, 1230], "layer": 3, "initial_visible": False},
              generated_graphic(200008, 30008, "nagflar_raised", raised["asset"], raised["native_xy"], index=0),
              generated_graphic(200009, 30009, "counter", counter["asset"], counter["native_xy"], index=0, visible=True),
              generated_graphic(200010, 30010, "harbor_water", water["asset"], water["native_xy"], visible=True),
              generated_graphic(200011, 30011, "nagflar_raised", raised["asset"],
                                [raised["native_xy"][0]-1835, raised["native_xy"][1]+6], index=0)]
    for actor, layer in ((actors[8], 4), (actors[9], 0)):
        image = bytearray.fromhex(actor["image"]["page_image_hex"])
        image[8] = layer
        actor["image"]["page_image_hex"] = image.hex()
    textures, objects = [], []
    for name, layer in (("smithy", 0), ("harbor", 1)):
        bg = json.loads((r.REPORT.parent/f"scene-8280306-{name}-generation.json").read_bytes())
        textures.append({"path": bg["path"], "sha256": bg["sha256"], "name": f"scene_8280306_{name}.png", "provenance": bg})
        objects.append({"name": "complete registered "+name, "texture": bg["sha256"], "provenance": bg,
            "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"],
                       "scale_percent": 100, "layer": layer, "flip": 0}]})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([544, 866])
    script.window(False, force=True)
    script.music("la212_la2_a004_town_O.acb")
    script.face(200001, 0, wait=False)
    script.face(200002, 2, wait=False)
    script.move(200001, 496, 670, 2, wait=False)
    script.camera(378, 1068, 2, vertical_first=True)
    script.face(200002, 1)
    script.window(True, force=True)
    for index in range(len(pages)):
        if index == 1:
            script.add(1)
            script.face(200002, 3)
            script.move(200002, 496, 964, 3, wait=False)
            script.camera(544, 897, 2, wait=False)
            script.pause(80)
            script.face(200002, 1)
            script.move(200002, 496, 793, 3)
        elif index == 4:
            script.visible(200001, False)
            script.visible(200011, True)
        elif index == 5:
            script.visible(200011, False)
            script.visible(200001, True)
            script.face(200001, 0)
        elif index == 6:
            script.add(1)
            script.move(200002, 496, 766, 1)
        elif index == 9:
            script.add(1)
            script.window(False, force=True)
            script.face(200002, 3)
            script.move(200002, 580, 766, 8)
            script.face(200002, 0)
            script.move(200002, 580, 1106, 8)
            script.face(200002, 3)
            script.move(200002, 899, 1106, 8)
            script.visible(200002, False)
            script.add(14, bytes.fromhex("010000000303"), wait=True)
            script.visible(200001, False)
            for ident, direction in ((200003, 3), (200004, 2), (200005, 2), (200006, 0), (200007, 3)):
                script.face(ident, direction, wait=False)
                script.visible(ident, True)
            script.camera(2378, 1031)
            script.add(14, bytes.fromhex("000000000303"), wait=True)
            script.pause(30)
            script.face(200003, 1)
            script.camera(2378, 866, 2)
            script.move(200003, 2275, 664, 3)
            script.face(200003, 3)
            script.move(200003, 2331, 664, 2)
            script.window(True, force=True)
        elif index == 14:
            script.visible(200003, False)
            script.visible(200008, True)
        elif index == 15:
            script.visible(200008, False)
            script.visible(200003, True)
            script.face(200003, 3)
        script.say(index)
    script.pause(30)
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 5,
        "start_position": [5, 9, 15], "dimensions": [58, 34],
        "camera_origin": [58, 174], "camera_target": [544, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(34) for x in range(58)],
        "objects": objects, "actors": actors, **script.finish(),
        "provenance": {"source": source,
            "dialogue": "18complete source English panels. Exact Dwarven Welder/Polisher names use normal native8 local tellers bound to unchanged original200103400. NamedNagflar100017700retained. Single originalscriptmaster398280302v4 and explicit reconstructed828030102filename, no archiveID substitutes.",
            "cast": "OriginalNagflarandtwoindependentblueDwarfinstances. Onebounded73originalcommonNPClookup identifies exactharbor townspeople200101020West17.36RGB,200101200South20.56,200101110East16.34. No inventedmasters. Exactwholeoriginal1969raisedNagflar from actual1951vacateddock, with original compressedpixels, reused same actualraisedpose behindcounterinfirstlocation. Fullbodyownership preserved; counterperforms actualocclusion rather than cuttingbody.",
            "smithy_camera": "1909to1916sourceM(+105.96,-126.98),28featureinliers;1912isintermediateWest76.54/South127.76. Nativeinitial544866, South202thenWest166camera whileNagflarSouth182 to496670. ActualWelder remains209964atleftworkbench untilfirstline. ThenEast287/North171to496793withcameraEast166/North171to544897,135inliers. RecordedminorXjitter1.8-3.5sourcepixels is not a newroomoractorroute.",
            "counter": counter,
            "smithy_departure": "Source1938North27advance to496766. Afterlastlineactual1944full231384,1944.5full231533,1945full339570proveEast84/South340/East169thenoutEast. Fastnative8movement, everycornerfacesitsactualdirection. No inventedNorthdeparture throughcounter. Fullcinemaoff exposes originalrecorded exitbelowdialogue.",
            "harbor_camera": "Actualblacklocationcut. Initialharborcamera23781031, Nagflar2275807/Polisher2459664. Actual1951to1954/1957M(0,+104.4)325/315inliers provesNorth165camera, thenNagflarNorth143/East56to2331664. Static305inliersat1979. SourceallvisibleNPCpositions mappedby640/410X and1.58Y, not a shared fixed actor arrangement.",
            "harbor_art": textures[1]["provenance"],
            "water": water["asset"]["provenance"],
            "layering": "Wholetrue-alpha dock/boats/awnings onmaplayer1over fourwhole causticwaterfields atgraphiclayer0. Originalpeoplelayer3. Entire smithycounter/props atgraphiclayer4occludesNagflar'sfeet exactlyasarchitecture, not replacedbylowerbodycuts. No bakedpeopleorcounterduplication.",
            "ending": "Polisher remainsbesideactualstall through1982.5-1983.625final sourcefade, with onlyoriginalWestanimation/briefsourceblur. Despite dialoguehehasnotvisiblyleft; no inventedoffscreenexit. Both actual craftconversations conclude throughnormalnative24/67/4/92, no reward/itemclaim invented.",
            "music": "Sameunchanged400212la212_la2_a004_town_O throughoutbothlocations, actual1918.631/1943.438/1968.244correlation.997andphase10.51/35.31/60.12. No locationcue restart or bankbytesmodified.",
            "fidelity": "Generatedsceneryisexplicitlyadapted: exact114pxNorthpierrestored, lowerpierWestedge354versus387andsmallfurnishingdetailsremainapproximate. Causticloop iswhole4phase authored12tickadaptation, not recovered originalcommands. Portrait/runtimegeometrypendingcompleted-setQA."}}
    scene["authoring_progress"] = {"dialogue": "18complete original English panels across bothactualcraftlocations.",
        "scenery": "Wholeweaponsmith, foregroundcounter, transparentfullharbor, fourwholewaterframes andoriginalcast.",
        "runtime": "Nativeauthoringcomplete, compilation/staging/playbackpending."}
    scene["status"] = "Native A Summons authored with18panels, both actuallocations, counterocclusion, camera follows andWelder's actualEast/Southdeparture. Playbackpending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280306", "pages": len(pages), "commands": len(script.commands)}))


def native_coming_together(value):
    """Continuous village tour and both original hidden-listener camera visits."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280308")
    source = "js6WPdixCmk:2090.625-2184.625"
    pages = [
        (2109.125, "Nagflar", "Finally found yeh, lali!"),
        (2112.0, "Nagflar", "You're the last! Pack up and let's go already!"),
        (2115.125, "Migrant Dwarf", "This loud voice... Is that yeh, General?"),
        (2118.75, "Migrant Dwarf", "What's the rush, lali? I still have some work left to do here..."),
        (2120.875, "Nagflar", "Yer confounded work can wait, but the sky can't!"),
        (2123.75, "Nagflar", "We're all waitin' for yeh, lali!"),
        (2128.0, "Migrant Dwarf", "The sky?"),
        (2129.875, "???", "The...sky!?"),
        (2144.125, "Nagflar", "That's right, lali! The sky's waitin'! It's waitin' for us and our airship!"),
        (2146.375, "Migrant Dwarf", "Airship? ...What's an airship?"),
        (2152.375, "Migrant Dwarf", "Oh, wait! Airship! Ah-hah! A ship that sails in the air, right!?"),
        (2154.125, "Nagflar", "Keep yer voice down, yeh dunderhead!"),
        (2158.25, "Nagflar", "We're talkin' 'bout a top secret, dwarves-only project here, lali!"),
        (2160.25, "Migrant Dwarf", "But yer voice is louder than mine!"),
        (2161.875, "Nagflar", "Quiet!"),
        (2164.75, "Nagflar", "What I'm sayin' is we've got a huge job waitin' for us, so get back to the forge already, lali!"),
        (2167.125, "Migrant Dwarf", "Y-yes, lali! Right away, sir!"),
        (2178.375, "???", "...Airship?"),
        (2179.125, "???", "A ship...that sails in the air?")]
    cast = {"Nagflar": "100017700", "Migrant Dwarf": "200103400", "???": "100017800"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png",
                        "provenance": [f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}", source]}
                       for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "text": text,
                          "actor_npc_id": cast[name], **({"native_teller": True} if name != "Nagflar" else {}),
                          "provenance": {"source": source, "review": "Complete source English page.2112restores fullsentence from2111.5typingprefix. Unknownspeakerlabel retained."}}
                         for t, name, text in pages]
    reports = {key: json.loads((r.REPORT.parent/f"scene-8280308-{key}-generation.json").read_bytes())
               for key in ("ground", "west-trees", "east-trees", "upper-tree", "fire")}
    raised = json.loads((r.REPORT.parent/"scene-8280306-raised-original-source.json").read_bytes())
    scene["animation_assets"] = {"nagflar_raised": copy.deepcopy(raised["asset"])}
    for key in ("west-trees", "east-trees", "upper-tree", "fire"):
        scene["animation_assets"][key.replace("-", "_")] = copy.deepcopy(reports[key]["asset"])
    actors = [{"event_id": 200001, "npc_id": 100017700, "xy": [792, 1122], "layer": 3},
              {"event_id": 200002, "npc_id": 200103400, "xy": [236, 803], "layer": 3},
              {"event_id": 200003, "npc_id": 100017800, "xy": [792, 1795], "layer": 3, "initial_visible": False},
              generated_graphic(200004, 30004, "nagflar_raised", raised["asset"], [782, 986], index=0)]
    for ident, key, layer in ((200005, "fire", 1), (200006, "west-trees", 4),
                              (200007, "east-trees", 4), (200008, "upper-tree", 4)):
        q = reports[key]
        actor = generated_graphic(ident, ident-170000, key.replace("-", "_"), q["asset"], q["native_xy"],
                                  **({} if key == "fire" else {"index": 0}), visible=True)
        image = bytearray.fromhex(actor["image"]["page_image_hex"])
        image[8] = layer
        actor["image"]["page_image_hex"] = image.hex()
        actors.append(actor)
    bg = reports["ground"]
    textures = [{"path": bg["path"], "sha256": bg["sha256"], "name": "scene_8280308_world.png", "provenance": bg}]
    objects = [{"name": "whole connected village and forest ground", "texture": bg["sha256"], "provenance": bg,
        "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"],
                   "scale_percent": 100, "layer": 0, "flip": 0}]}]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([850, 1219])
    script.window(False, force=True)
    script.music("la201_town_village.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 1, wait=False)
    script.add(85, bytes.fromhex("0000044e000f6d61705f6566666563742e73736270000a6d61705f656666656374000d73756e6265616d2f616e696d6500000000000000000000000701"))
    script.move(200001, 792, 1002, 2)
    script.camera(1239, 1043, 3, vertical_first=True)
    script.camera(378, 1041, 4)
    script.face(200002, 0, wait=False)
    script.move(200002, 236, 861, 2, wait=False)
    script.camera(378, 1219, 3)
    script.face(200002, 3, wait=False)
    script.move(200002, 958, 861, 4, wait=False)
    script.camera(850, 1219, 3)
    script.window(True, force=True)
    for index in range(len(pages)):
        if index == 2:
            script.add(1)
            script.face(200002, 2)
            script.move(200002, 792, 861, 2)
            script.face(200002, 3)
        elif index == 3:
            script.face(200002, 0)
        elif index == 5:
            script.visible(200001, False)
            script.visible(200004, True)
        elif index == 6:
            script.visible(200004, False)
            script.visible(200001, True)
            script.face(200001, 1)
        elif index == 8:
            script.add(1)
            script.window(False, force=True)
            script.visible(200003, True)
            script.camera(850, 2012, 8)
            script.pause(15)
            script.face(200003, 2)
            script.move(200003, 748, 1795, 2)
            script.move(200003, 459, 1795, 3, wait=False)
            script.camera(517, 2012, 3, wait=False)
            script.pause(96)
            script.face(200003, 1)
            script.move(200003, 459, 1766, 1)
            script.pause(30)
            script.camera(850, 1219, 8, vertical_first=True)
            script.window(True, force=True)
        elif index == 11:
            for offset in (-4, 4, -2, 2, 0):
                script.camera(850+offset, 1219)
                script.pause(2)
        elif index == 17:
            script.add(1)
            script.window(False, force=True)
            script.visible(200001, False)
            script.visible(200004, True)
            script.face(200002, 0, wait=False)
            script.move(200004, 782, 2684, 8, wait=False)
            script.move(200002, 792, 2700, 8, wait=False)
            script.pause(15)
            script.camera(850, 1266, 2, wait=False)
            script.pause(90)
            script.camera(850, 2012, 8)
            script.camera(517, 2012, 8)
            script.pause(30)
            script.window(True, force=True)
        script.say(index)
    script.add(111, struct.pack(">i", 1102))
    script.pause(30)
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 6,
        "start_position": [6, 15, 21], "dimensions": [34, 54],
        "camera_origin": [58, 348], "camera_target": [850, 1219],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(54) for x in range(34)],
        "objects": objects, "actors": actors, "common_resource_ids": ["5111001"], **script.finish(),
        "provenance": {"source": source,
            "dialogue": "19complete English pages including full2112You're the last! Pack up and let's go already!, replacing truncated2111.5candidate. ExactMigrant Dwarflocalteller and allthree???pages retained. Unknownlistener neverrevealedasFalmainvisibletext.",
            "cast": "OriginalNagflar100017700, blueDwarf200103400 andactualFalma100017800. Exact EnglishF_TEXT_NPC_NAME MST_NPC_NAME_100017800=Falma and originalNpcMst17800/sheet plus2133fullNorthpose14.62RGB proveoriginalhiddenbody, no inventedmasterorgeneratedperson. Shaded2115/2118orientationresolvedbyoriginaltemplateNCC.9608/.9616andchannelgain.59/.55: actualEastthenSouth, highrawRGBerrorwasleaflighting, not a newpose.",
            "world_and_camera": "Oneconnectedworld, not two inventedblackcuts. Whole-frameSIFTgraph registersEast248.78/North111.09source, West302.25/North112.56, basevillage261-412inliers, forestSouth501.85, andfinalforestWest213.45/South501.86. Nativebase8501219, East12391043, West3781041, base8501219; forest8502012then5172012. Fullgenworld1540x2436at58348, terrain34x54 containsallactualtargets/1385baseline. Originalbackgroundpixel/landmarkmatchingnotclaimedforgeneratedsurface.",
            "intro": "NagflarNorth120. ActualwasherblueDwarfstarts236803North; captured2105/2106/2107/2108proveSouth58thenEast722. CameraSouth178thenEast472followsbackfromWesthouse tobase, withsameoneblueactor, no inventedduplicatewasher. FirstactualreplyfacesEast; afterWest166stepstillfacesEastforThis loudvoice, thenSouthforrushreply, asshade-corrected sourcefitproves.",
            "first_listener_visit": "Afteractual???The sky page, cinemaoff exposescontinuousSouth793camera. OriginalFalmaNorthfullbodyvisible7921795, thenactualWest44beforecameraWest333andremainingWest289, North29behindcrowns at4591766. Source2133/2134cameraidentity660inliers,2134/35West86.45source and2135/37West126.89source. Native camera returnsNorth/East tosamevillagebeforeThat's right. No black/fade or secondmaploadinvented.",
            "foreground": "WholeWestcohort24hascomplete633x1086silhouette; clippedoriginalEasterncomponents1/22wereREJECTEDandneverexported. ONEentireEasternreplacementcall givescompleteupperTree1andlowercohort56withopaqueedgepadding (rawleftedgeonlyalpha1unownedhaze). Eachwhole2Dobject/cohortnormalizedandplacedwithoutgrid/row/gapcuts. Source-scaleauthoringlayout(not runtime) shows100%firstbody/42%hiddenbodyvisibility; actualengine/phoneplaybackpending.",
            "fire": reports["fire"],
            "light": "Exactoriginalnative85map_effect.ssbp/map_effect/sunbeam/anime,type1102/common5111001 acrossvillage/forest, sourcevisibleleaflightvariesovercast/ground. Actual111/int1102clearbeforecompletion, no mislabeledmist/no bankchange.",
            "ending": "SourceafterRight away bothleaveSouth, no forgednewspokenline. OriginalSouthraisedNagflarbodycontinuesasheldwholepose, blueDwarf usesoriginalSouthwalk; unseen lowercontinuationendsbelowview2700ratherthanassertedrecoveredcommand. CameraSouth47thenremaining746andWest333revealsoriginalsameFalmafortheactualtwofinal???questions. Originalmaskedposes/actorremaininoneworld; no artificialforestcut.",
            "music": "Unchanged400201Village confirmed2103.975.992offset13.43,2135.125.988offset44.58,2166.275.965offset11.31underoriginalbankloop. Preservecontinuouscue, no guessedstop/restartorworkingbankwrites.",
            "fidelity": "Generatedground/treecohortlandmarksandcrowndetailsremainapproximate; completeoriginalcast, actualroute/cameraendpointsand19pagesareseparateverifiedsourcefacts. Cookingfireanchorsgeneratedpot (about68nativeEastofsource), fourwholeeffectphaseshavefixedgroundpivots,12tickloopisadapted. No native/headless/phonepassclaimed."}}
    scene["plan"].update({"setting": "One continuous village/cliff, cooking yard, washing/crop yard and South forest.",
        "observed_cast": ["Nagflar", "Migrant Dwarf", "Unknown listener, original Falma body with source ??? label"],
        "storyboard": [{"order": 1, "action": "Show Nagflar's North approach and the complete East/North then West camera tour, following the washer South/East back to the conversation."},
                       {"order": 2, "action": "Preserve every actual reply, the raised-arm sky announcement and the first masked voice, then follow Falma South/West into hiding before returning continuously to the lane."},
                       {"order": 3, "action": "Retain the quiet warning and both actual South departures, then return continuously to the same hidden listener for her final two masked questions."}],
        "camera_plan": "Registered continuous tour: East389/North176, West861, South178/East472; listenerSouth793/West333 andreturn; finalSouth47+746/West333.",
        "effect_plan": ["Original native moving sunbeam", "Four whole cookingfire/smoke phases", "Whole original raised-arm announcement", "Source-specific foreground tree occlusion"],
        "asset_plan": "Original three master/sheet bodies, complete whole generatedconnectedground and fullyownedtreecohorts, no clippedEasterncrowns or generatedlistener."})
    scene["authoring_progress"] = {"dialogue": "19complete source English pages with allthreeoriginalmaskedlabels.",
        "scenery": "Wholeconnectedworld, originalcast, completeforegroundtrees, fourwholefirephases andnativeleaflight.",
        "runtime": "Nativeauthoringcomplete, compilation/staging/playbackpending."}
    scene["status"] = "Native Coming Together authored with19pages, completevillagecameratour, bothcontinuouslistenerreveals andactualSouthdepartures. Playbackpending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280308", "pages": len(pages), "commands": len(script.commands)}))


def native_uncompromising_feelings(value):
    """Ship inspection, private doubts, construction dispute and paired brawl."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280401")
    source = "js6WPdixCmk:2250.125-2402.375"
    pages = [
        (2270, "Cid", "(I ended up telling the Earthlord I was getting them to build the airship for the sake of our revenge...)"),
        (2274.875, "Cid", "(Since I can't build an airship by myself, teaching the dwarves airship technology will benefit everyone in the end.)"),
        (2277.625, "Cid", "(With an airship, we may be able to find a way to return to Paladia...)"),
        (2281.25, "Cid", "(...Yes, it's true. I'm just using the dwarves for my own ends.)"),
        (2283.625, "Cid", "(In order to return to Paladia...to my family...)"),
        (2285.375, "Cid", "(But...)"),
        (2289.125, "Cid", "...Hmm? What's that?"),
        (2303, "Cid", "Hey, Nagflar."),
        (2305.25, "Nagflar", "Yo, Cid!"),
        (2309.25, "Nagflar", "What do yeh think of this? Work is goin' smoothly, lali! Just sit back and feast yer eyes on the wonders of dwarven technology!"),
        (2313.375, "Cid", "I just saw the bow of the ship, and it wasn't built according to the blueprint. Can you check it?"),
        (2316.125, "Nagflar", "Oh, the bow? Nah, don't worry! Ain't nothin' wrong with it, lali!"),
        (2318.5, "Cid", "What? What's going on here?"),
        (2322.375, "Nagflar", "I changed the blueprint; that's what's goin' on, lali! Now it looks much cooler, don't it?"),
        (2325.625, "Cid", "That's not the point. If you don't follow the blueprints to a T..."),
        (2329.5, "Nagflar", "I can't agree to that, lali! It's not the dwarven way to have such a borin'-lookin' bow."),
        (2332.5, "Cid", "Listen, Nagflar. This is your first time building an airship. Any personalization should be done on the next one."),
        (2335.375, "Nagflar", "What did yeh say!?"),
        (2340.875, "Nagflar", "Yeh just stand here and keep complainin' 'bout our methods non-stop..."),
        (2343.375, "Nagflar", "Who the heck do yeh think yeh are, lali!?"),
        (2346.25, "Cid", "I'm not rejecting the dwarven way of doing things. It's just..."),
        (2348.875, "Nagflar", "Nuh-uh! Yeh are absolutely tryin' to make a fool of us, lali!"),
        (2352.375, "Nagflar", "Actin' all high-and-mighty just 'cause yeh know a few slightly advanced techniques, lali!"),
        (2356, "Nagflar", "We ain't a bunch of airship-makin' tools yeh can wave 'round as yeh please, understand!?"),
        (2364.25, "Nagflar", "Keh! I always knew yeh had an ulterior motive for teachin' us how to build airships, lali!"),
        (2367.25, "Nagflar", "But we ain't gonna let yeh interfere with our dream of flyin'!"),
        (2370.125, "Cid", "...You don't know anything."),
        (2372.5, "Nagflar", "Speak up, lali! I can't hear yeh!"),
        (2376.5, "Cid", "...You're right. I do have another goal... Something I must do no matter the cost..."),
        (2380, "Cid", "This airship is much more important to me than you'll ever understand."),
        (2384.125, "Cid", "That's why I just can't bring myself to cheer you on for some casual, lighthearted dream about flying in the sky!"),
        (2387.5, "Nagflar", "Light...hearted...!? Oohhh... Yeh just got on my last nerve, lali!"),
        (2392.375, "Dwarf A", "Oh no! The general's finally snapped, lali!"),
        (2394, "Cid", "...Now you've done it!"),
        (2398.125, "Dwarf B", "Cid hit back, lali!"),
        (2400, "Dwarf C", "It's a brawl, lali!")]
    cast = {"Cid": "100009800", "Nagflar": "100017700", "Dwarf A": "200103400", "Dwarf B": "200103400", "Dwarf C": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [source, f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}"]} for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": cast[name], "text": text, **({"native_teller": True} if name.startswith("Dwarf") else {}), "provenance": {"source": source, "review": "Complete recorded English panel."}} for t, name, text in pages]
    dock, forge = [json.loads((r.REPORT.parent/f"scene-8280401-{key}-generation.json").read_bytes()) for key in ("dock", "forge")]
    fight = json.loads((r.REPORT.parent/"scene-8280401-fight-generation.json").read_bytes())
    raised = json.loads((r.REPORT.parent/"scene-8280306-raised-original-source.json").read_bytes())
    scene["animation_assets"] = {"brawl": copy.deepcopy(fight["asset"]), "nagflar_raised": copy.deepcopy(raised["asset"])}
    textures, objects = [], []
    for key, bg in (("dock", dock), ("forge", forge)):
        textures.append({"path": bg["path"], "sha256": bg["sha256"], "name": f"scene_8280401_{key}.png", "provenance": bg})
        objects.append({"name": "complete construction "+key, "texture": bg["sha256"], "provenance": bg,
                        "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"], "scale_percent": 100, "layer": 0, "flip": 0}]})
    actors = [{"event_id": 200001, "npc_id": 100009800, "xy": [320, 1499], "layer": 3},
              {"event_id": 200002, "npc_id": 100017700, "xy": [2403, 593], "layer": 3, "initial_visible": False},
              generated_graphic(200003, 30003, "nagflar_raised", raised["asset"], [2393, 577], index=0),
              {"event_id": 200004, "npc_id": 100009800, "xy": [2149, 593], "layer": 3, "initial_visible": False}]
    dock_positions = [(486, 706, 1), (375, 678, 3), (209, 534, 1), (99, 706, 2), (486, 480, 0), (654, 648, 2)]
    for index, (x, y, direction) in enumerate(dock_positions):
        actors.append({"event_id": 200010+index, "npc_id": 200103400, "xy": [x, y], "layer": 3})
    floor_positions = [(2320, 706, 1), (2292, 424, 0), (2375, 452, 0), (2264, 593, 3), (2514, 593, 2), (2486, 536, 2)]
    for index, (x, y, direction) in enumerate(floor_positions):
        actors.append({"event_id": 200020+index, "npc_id": 200103400, "xy": [x, y], "layer": 3, "initial_visible": False})
    for index in range(8):
        actors.append(generated_graphic(200030+index, 30030+index, "brawl", fight["asset"], fight["native_xy"], index=index))
    actors.append(generated_graphic(200038, 30038, "brawl", fight["asset"], fight["native_xy"]))
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 866])
    script.music("la309_dungeon_volcano1.acb")
    script.face(200001, 1, wait=False)
    for index, (_, _, direction) in enumerate(dock_positions):
        script.face(200010+index, direction, wait=False)
    script.pause(120)
    script.window(True, force=True)
    script.camera(378, 1715, 8)
    script.add(70, script.actor(200001)+struct.pack(">4i", 5, 90, 0, 0), wait=True)
    for index in range(7):
        script.say(index)
    script.face(200001, 3)
    script.move(200001, 378, 1499, 3)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    for ident in range(200010, 200016):
        script.visible(ident, False)
    script.visible(200001, False)
    script.visible(200003, True)
    for index, (_, _, direction) in enumerate(floor_positions):
        script.visible(200020+index, True)
        script.face(200020+index, direction, wait=False)
    script.camera(2378, 866)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.move(200023, 2080, 593, 4, wait=False)
    script.move(200024, 2700, 593, 4, wait=False)
    script.face(200025, 0, wait=False)
    script.move(200025, 2486, 593, 4, wait=False)
    script.pause(15)
    script.face(200025, 3, wait=False)
    script.move(200025, 2700, 593, 4)
    for ident in (200023, 200024, 200025):
        script.visible(ident, False)
    script.visible(200003, False)
    script.visible(200002, True)
    script.face(200002, 0)
    script.visible(200004, True)
    script.face(200004, 3)
    script.say(7, wait=False)
    script.move(200004, 2236, 593, 3)
    script.face(200002, 2)
    for index in range(8, 32):
        if index == 18:
            script.add(87)
        elif index in (19, 23):
            script.add(70, script.actor(200002)+struct.pack(">4i", 4, 60, 0, 0), wait=True)
        elif index == 26:
            script.face(200004, 1)
        elif index == 28:
            script.face(200004, 3)
        script.say(index)
    script.move(200004, 2292, 593, 4, wait=False)
    script.move(200002, 2347, 593, 4)
    script.visible(200004, False)
    script.visible(200002, False)
    script.visible(200030, True)
    script.pause(9)
    script.visible(200030, False)
    script.visible(200031, True)
    script.say(32)
    script.say(33)
    script.visible(200031, False)
    script.visible(200032, True)
    script.pause(9)
    script.visible(200032, False)
    script.visible(200033, True)
    script.pause(9)
    script.visible(200033, False)
    script.visible(200038, True)
    script.say(34)
    script.say(35)
    script.pause(60)
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 7,
        "start_position": [7, 7, 15], "dimensions": [56, 58],
        "camera_origin": [58, 298], "camera_target": [378, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(58) for x in range(56)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": source,
            "dialogue": "36 complete original English panels. Hey,Nagflar completed from2303 and full Listen,Nagflar from2332.5. Standard native opcode8, exact original Cid/Nagflar masters; three source Dwarf labels use local tellers without fabricated NPC masters.",
            "camera": "Actual ship-deck inspection, continuous South537.369source/849native pan to private Cid thoughts, then actual black location cut to central furnace work floor. SIFT chain2256/2260/2261/2262/2263 uses111/148/59/191inliers, avoids false repetitive brace alias. Source camera reference205,438, X640/410,Y1.58 from original same-recording NPC matching. No invented continuous travel between separate dock/furnace views.",
            "cast": "Original common Cid100009800,Nagflar100017700,blueDwarf200103400. Initial dock has five full matches12-19RGB and sixth visible clipped source-right original dwarf; partial pose not asserted fully recovered. Central six workers before three leave, remaining three matches11-18RGB. One partly overlapping right worker position follows source geometry; original full sheet retained, no clipped sprite exports.",
            "opening": "Cid initially North below dock; original ellipsis5, actual7private pages, East step and black cut. Central original recovered raised-arm Nagflar pose as three workers depart left/right. Same Cid master in separate scene-local actor at actual left entrance, walks East while Hey,Nagflar displays. Three permanent dwarfs remain. No fabricated duplicate NPC master.",
            "brawl": fight["asset"]["provenance"],
            "motion": "Source Cid and Nagflar close about56native each before first punch. Full paired phase1/2 held through general snapped and Now done it, actual counterpunch before DwarfB, complete eight-phase loop continues through final two comments. Frame112-high field at100percent, original normal fields stay186percent. Generated action timing9ticks/phase is adapted, not recovered script bytes.",
            "music": "309Volcano original bank confirmed2272.213.993offset39.78,2323.75.982offset24.12 and2330/2332/2334.973/.982/.969 progressing30.37/32.37/34.37. Fade2336.905,2338/2340zero and2342nearzero. Native87 after What did yeh say!? before complaints. All717 preserved BGM candidates at2375 give no positive match, so no invented late cue. Two cached original impact candidates344/568 fail PCM match .138/.080; neither bound. Original punch SFX remains an explicit source recovery gap. Working bank bytes unchanged.",
            "art": [dock, forge],
            "fidelity": "Whole generated scenery and paired punch silhouettes are approved source adaptations with explicit dimensions/normalization and residuals. They are not archive-original pixels. No native/headless/phone playback pass claimed; unverified impact cue deliberately not invented."}}
    scene["plan"].update({"setting": "Two actual construction locations: incomplete ship bow/scaffold and lower private cobbled floor, then central glowing-furnace floor after a black cut.",
        "observed_cast": ["Cid", "Nagflar", "Six dock workers", "Six furnace workers, three depart and three remain"],
        "storyboard": [{"order": 1, "action": "Inspect full incomplete airship bow with original workers, pan South continuously to seven private Cid thought pages."},
                       {"order": 2, "action": "Cut at the actual black transition, show raised-arm Nagflar dispatch three workers and Cid approach from the left, then all complete dispute pages."},
                       {"order": 3, "action": "Fade original music at the actual argument escalation, close both actors and show first punch, counterpunch and full paired brawl under the three workers' comments."}],
        "camera_plan": "Initial378866, continuousSouth849to3781715, actualblackcut to2378866.",
        "asset_plan": "Whole source-specific dock and central-furnace artwork after established Data dump map-family negative; original three NPC masters/raised pose, complete eight-phase paired action generated once after bounded special-sheet lookup."})
    scene["authoring_progress"] = {"dialogue": "36 complete recorded English pages.", "scenery": "Both actual locations, original cast/raised pose and complete paired brawl action.", "runtime": "Native authoring complete; compilation, cumulative staging and playback pending.", "audio": "Original309 and stop source confirmed. Impact SFX not positively identified."}
    scene["status"] = "Native Uncompromising Feelings authored with36pages, deck inspection/Southpan, actual furnace cut, six-worker dispersal and paired fight. Playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280401", "pages": len(pages), "commands": len(script.commands)}))


def native_a_deepening_friendship(value):
    """The continuing brawl, mutual recognition and original second painting."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280405")
    source = "js6WPdixCmk:2578.625-2712"
    pages = [
        (2581.25, "Dwarf A", "Get 'em! Sock 'em where it hurts, lali!"),
        (2586.375, "Nagflar", "I always knew...yeh were a downright jerk...right from the moment we met, lali!"),
        (2590, "Nagflar", "Bet yeh just wanted to come in and cause some division among us!"),
        (2595, "Cid", "You're doing a much better job at that than I am, you obstinate mule!"),
        (2598.875, "Dwarf B", "General!"),
        (2600.125, "Dwarf C", "Cid!"),
        (2602.875, "Dwarf A", "Fight on, lali!"),
        (2607.375, "Cid", "(What am I even doing? I shouldn't be arguing with him like this if I need him to build the airship for me...)"),
        (2611.25, "Cid", "(But, no... I don't just want them to build the airship... If I had a choice...)"),
        (2613.125, "Cid", "If I had a choice...!"),
        (2617, "Cid", "I'd want to chase my dream with companions of my own too! All I want..."),
        (2620.875, "Cid", "...is to pursue my dream of an infinite sky..."),
        (2627.25, "Cid", "(But I know that's something out of reach...)"),
        (2630.625, "Cid", "(...for this body of mine that's just surviving, here in Lapis.)"),
        (2639.625, "Nagflar", "Cid... Feels like I've finally heard what's truly in yer heart."),
        (2645.75, "Nagflar", "Hah! Wipe that glum look off yer face! If there's somethin' yeh wanna chase, then chase it, lali!"),
        (2650, "Nagflar", "Glad to see yeh actually have a blazin' soul beneath that cool exterior of yers, after all!"),
        (2652.75, "Cid", "Nagflar... The thing is, I'm actually..."),
        (2655, "Nagflar", "Not another word, lali!"),
        (2658.25, "Nagflar", "Yeh and us dwarves have the same yearnin' for the sky, and that's enough for me!"),
        (2661.5, "Cid", "...You're a real simpleton. Reminds me of a man I know."),
        (2665.5, "Cid", "I guess it must be a trait of all master craftsmen. You two even look alike."),
        (2670, "Nagflar", "Fwahaha! Must be a macho dwarf, just like me!"),
        (2673.5, "Cid", "No, not really... To begin with, Ignacio's not even a dwarf... Haha. Hahaha..."),
        (2700.5, "Nagflar", "We're gonna hold a meetin' to discuss the ship's bow now, lali!"),
        (2704.125, "Nagflar", "All yeh gotta do is convince me to stick to the blueprint! What do yeh say, lali!?"),
        (2707.375, "Cid", "...Haha. Hopefully we'll have a proper discussion that doesn't break down into another fist-fight."),
        (2709.125, "Nagflar", "You're one to talk!")]
    cast = {"Cid": "100009800", "Nagflar": "100017700", "Melete": "100017600", "Dwarf A": "200103400", "Dwarf B": "200103400", "Dwarf C": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [source, f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}"]} for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": cast[name], "text": text, **({"native_teller": True} if name.startswith("Dwarf") else {}), "provenance": {"source": source, "review": "Complete recorded English panel."}} for t, name, text in pages]
    bg = json.loads((r.REPORT.parent/"scene-8280401-forge-generation.json").read_bytes())
    fight = json.loads((r.REPORT.parent/"scene-8280401-fight-generation.json").read_bytes())
    raised = json.loads((r.REPORT.parent/"scene-8280306-raised-original-source.json").read_bytes())
    painting = json.loads((r.REPORT.parent/"scene-8280405-painting-original-source.json").read_bytes())
    scene["animation_assets"] = {"brawl": copy.deepcopy(fight["asset"]), "nagflar_raised": copy.deepcopy(raised["asset"]), "painting": copy.deepcopy(painting["asset"])}
    textures = [{"path": bg["path"], "sha256": bg["sha256"], "name": "scene_8280401_forge.png", "provenance": bg}]
    objects = [{"name": "same complete furnace work floor", "texture": bg["sha256"], "provenance": bg,
                "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"], "scale_percent": 100, "layer": 0, "flip": 0}]}]
    actors = [{"event_id": 200001, "npc_id": 100009800, "xy": [2292, 593], "layer": 3, "initial_visible": False},
              {"event_id": 200002, "npc_id": 100017700, "xy": [2375, 593], "layer": 3, "initial_visible": False},
              {"event_id": 200003, "npc_id": 100017600, "xy": [2320, 1280], "layer": 3, "initial_visible": False},
              generated_graphic(200004, 30004, "brawl", fight["asset"], fight["native_xy"], visible=True),
              generated_graphic(200005, 30005, "nagflar_raised", raised["asset"], [2365, 577], index=0),
              generated_graphic(200006, 30006, "painting", painting["asset"], painting["native_xy"], index=0),
              {"event_id": 200007, "npc_id": 100017600, "xy": [4320, 1075], "layer": 3, "initial_visible": False}]
    dwarfs = [(2292, 424, 0), (2347, 480, 0), (2070, 593, 3), (2125, 536, 3), (2542, 536, 2), (2597, 593, 2)]
    for index, (x, y, _) in enumerate(dwarfs):
        actors.append({"event_id": 200010+index, "npc_id": 200103400, "xy": [x, y], "layer": 3})
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([2378, 866])
    script.music("la317_dungeon_ruins1.acb")
    for index, (_, _, direction) in enumerate(dwarfs):
        script.face(200010+index, direction, wait=False)
    script.window(True, force=True)
    for index in range(14):
        if index == 12:
            script.add(87)
        script.say(index)
    script.visible(200004, False)
    script.visible(200001, True)
    script.visible(200002, True)
    script.face(200001, 3, wait=False)
    script.face(200002, 2)
    script.add(70, script.actor(200002)+struct.pack(">4i", 5, 90, 0, 0), wait=True)
    script.say(14)
    script.music("la318_dungeon_barren1.acb")
    for index in range(15, 24):
        if index in (16, 22):
            script.visible(200002, False)
            script.visible(200005, True)
        elif index == 17:
            script.visible(200005, False)
            script.visible(200002, True)
            script.face(200002, 2)
        elif index == 20:
            script.face(200001, 1)
        elif index == 23:
            script.face(200001, 3)
        script.say(index)
    script.window(False, force=True)
    script.music("la302_dungeon_forest1.acb")
    script.visible(200003, True)
    script.face(200003, 1)
    script.move(200003, 2320, 706, 5)
    script.move(200003, 2403, 593, 3, vertical_first=True)
    script.face(200003, 1)
    script.move(200003, 2403, 537, 2)
    script.pause(30)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200003, False)
    script.visible(200006, True)
    script.visible(200007, True)
    script.face(200007, 0)
    script.camera(4378, 866)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.pause(240)
    script.add(87)
    script.add(14, bytes.fromhex("010000000303"), wait=True)
    script.visible(200006, False)
    script.visible(200007, False)
    script.visible(200005, False)
    script.visible(200002, True)
    script.face(200002, 2)
    script.camera(2378, 866)
    script.add(14, bytes.fromhex("000000000303"), wait=True)
    script.window(True, force=True)
    for index in range(24, 28):
        script.say(index)
    scene["authored_textures"] = textures
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 8,
        "start_position": [8, 41, 15], "dimensions": [88, 38], "camera_origin": [2058, 298], "camera_target": [2378, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(38) for x in range(88)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": source, "dialogue": "28 complete English source pages with exact three Dwarf local tellers and original Cid/Nagflar master names. The scene has no prone/fallen recovery, contrary to the earlier general plan. Full gap review reveals Melete's silent visit and second painting, now included.",
            "camera": "Same original furnace venue proven against2309.25by709near-unitSIFTinliers, and unchanged from2581.25to2709.125by895inliers. Reuse exact already authored whole furnace PNG/position. Main camera2378866, portrait4378866in black zone. Normal known640x1385canvas fully covered by88x38room.",
            "actors": "Original Cid9800,Nagflar17700,Melete17600 and six blue200103400workers. Five separate initialworker fits13.96-20.44RGB; source-right sixth visible geometry uses original same common sheet. Cid normalEast at2292593andNagflarWest2375593 sourcefit13-14RGB. CidNorth2661.5fit13.68. No invented NPC master or extra spoken Melete line.",
            "fight": "Same whole eight-phase paired animation from immediately preceding actual brawl, no additional generation. Loop continues across first14pages including Cid private thoughts, then both stop, original ellipsis appears and normal original actors face each other. No fabricated collapse or stand-up action.",
            "painting": painting["asset"]["provenance"],
            "melete": "Source silent gap was reviewed before authoring. OriginalMelete2680Northwalk fit14.81 at2320706,2684originalpose22.88at2403537,2690South fit26.39at43201075. She enters from actual lower corridor, passes right of pair, reaches drawing spot, and stands below original painting during black reveal. Entry starts at1280just below first full visible pose; speed5is quantized from filmed partial approach, not recovered script bytes.",
            "music": "Preserved317source2597.881.962and2604-2622.917-.982withprogressing41.24-59.24s,2624nearzero/2626zero proves stop after infinite sky page.318clear2650/2660/2670.986/.986/.978at3.854/13.854/23.854, before Hah/recognition.302startsMeleteapproach about2678.07,2687.744.965offset9.68,2690.960offset11.93,2692.890then2698zero. Normal87stop at painting return; no working bank bytes changed. Mixed early318/302windows rejected as exact onset proof.",
            "limits": "Generated furnace and reused paired brawl remain approximate approved artwork. Complete original painting/frame/plaque/signature lettering retained from2690, never redrawn or OCR-replaced. Native black-zone reveal uses discrete camera/fade, so recorded painting growth and final overlapping crossfade are approximated rather than claimed exact. Unidentified punch SFX not guessed. Runtime/headless/phone playback pending."}}
    scene["plan"].update({"setting": "Same central furnace floor throughout, with original Bromance in the Air painting reveal during Melete's silent visit.",
        "observed_cast": ["Cid", "Nagflar", "Six cheering dwarfs", "Melete, silent"],
        "storyboard": [{"order": 1, "action": "Continue the actual standing brawl through cheers and Cid's private thoughts; stop both and retain Nagflar's ellipsis before recognition."},
                       {"order": 2, "action": "Preserve normal original actor turns, the raised-arm laughter and all28complete English pages, with317stop/318change source confirmed."},
                       {"order": 3, "action": "Show silent originalMelete approach from South, her drawing position, the complete original second painting/plaque against black, then return for the final four replies."}],
        "camera_plan": "Fixed2378866 furnace floor, actual black painting reveal in separate black zone4378866, then return.",
        "asset_plan": "Reuse whole furnace and paired action from preceding scene; original full common cast/raised pose and whole original second painting plus associated title plaque. No new generation or invented fallen pose."})
    scene["authoring_progress"] = {"dialogue": "28 complete recorded English pages.", "scenery": "Same furnace, six workers, actual brawl and Melete's original painting reveal.", "runtime": "Native authoring complete; compilation, cumulative staging and playback pending."}
    scene["status"] = "Native A Deepening Friendship authored with28pages, continuing brawl, original cast and second painting/plaque. Playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280405", "pages": len(pages), "commands": len(script.commands)}))


def native_an_odd_young_girl(value):
    """Falma's continuous village walk, collision and named self-assertion."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280501")
    source = "js6WPdixCmk:2786.875-2871.75"
    pages = [
        (2792.75, "???", "I...I heard them say it with my own ears... A ship."),
        (2796.625, "???", "A ship that sails in the sky... An airship!"),
        (2802.625, "???", "The \"air\" part definitely refers to the sky, whereas \"ship\" must refer to the shape of the vessel..."),
        (2807.125, "???", "An airship...!"),
        (2810.375, "???", "That has to be it! Those dwarves are actually thinking of flying in the sky!"),
        (2816.2, "???", "Just like I am!"),
        (2820.5, "???", "Ow! That hurts!"),
        (2824.125, "Neighborhood Woman", "Oh boy, Falma just \"crashed-landed\" again."),
        (2827.625, "Neighborhood Man", "If it isn't Falma, the pilot wannabe! What are you up to now?"),
        (2830, "Neighborhood Man", "Is your new strategy bumping into trees so you can send your consciousness into flight or something?"),
        (2834.25, "Neighborhood Woman", "Just admit that it's impossible to fly!"),
        (2839.25, "Falma", "I-it's going to work this time! I overheard the dwarves talking about it just now!"),
        (2843.375, "Neighborhood Woman", "Dwarves? You mean those cretins always goin' \"Lali-ho!\" at everything?"),
        (2846, "Neighborhood Woman", "Those runts can't possibly invent something so clever, I'm telling you."),
        (2849.625, "Neighborhood Man", "It'd be as shocking as Falma actually gaining some common sense; that's for sure."),
        (2852.375, "Neighborhood Woman", "Snap out of your delusions and get real, Falma."),
        (2854.25, "Neighborhood Woman", "This is exactly why you haven't found a husband yet."),
        (2861.125, "Falma", "P-please...do not decide for me what my life values should be!"),
        (2863.5, "Falma", "I'm living the best life ever! I'm so close to being able to fulfill my dream!"),
        (2867.125, "Neighborhood Woman", "Hey, where are you going!?"),
        (2869.375, "Falma", "The sky is waiting for me!")]
    cast = {"???": "100017800", "Falma": "100017800", "Neighborhood Woman": "200101110", "Neighborhood Man": "200101010"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [source, f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}"]} for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": cast[name], "text": text, **({"native_teller": True} if name != "Falma" else {}), "provenance": {"source": source, "review": "Complete recorded English panel; short page completed from2816.2 and long reply from2863.5."}} for t, name, text in pages]
    bg = json.loads((r.REPORT.parent/"scene-8280501-ground-generation.json").read_bytes())
    trees = {key: json.loads((r.REPORT.parent/f"scene-8280501-{key}-generation.json").read_bytes()) for key in ("well-tree", "crash-tree")}
    scene["animation_assets"] = {key.replace("-", "_"): copy.deepcopy(q["asset"]) for key, q in trees.items()}
    scene["authored_textures"] = [{"path": bg["path"], "sha256": bg["sha256"], "name": "scene_8280501_lane.png", "provenance": bg}]
    objects = [{"name": "whole continuous upperwell to lower village lane", "texture": bg["sha256"], "provenance": bg,
                "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"], "scale_percent": 100, "layer": 0, "flip": 0}]}]
    actors = [{"event_id": 200001, "npc_id": 100017800, "xy": [320, 424], "layer": 3},
              {"event_id": 200002, "npc_id": 200101110, "xy": [153, 1725], "layer": 3},
              {"event_id": 200003, "npc_id": 200101010, "xy": [99, 1782], "layer": 3},
              {"event_id": 200004, "npc_id": 200101100, "xy": [97, 763], "layer": 3},
              {"event_id": 200005, "npc_id": 200101000, "xy": [97, 876], "layer": 3}]
    for index, (key, q) in enumerate(trees.items()):
        actor = generated_graphic(200006+index, 30006+index, key.replace("-", "_"), q["asset"], q["native_xy"], index=0, visible=True)
        settings = bytearray.fromhex(actor["image"]["page_image_hex"])
        settings[8] = 4
        actor["image"]["page_image_hex"] = settings.hex()
        actors.append(actor)
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 866])
    script.add(87)
    script.face(200001, 1, wait=False)
    script.face(200002, 1, wait=False)
    script.face(200003, 3, wait=False)
    script.face(200004, 0, wait=False)
    script.face(200005, 3)
    script.pause(30)
    script.face(200001, 0)
    script.window(True, force=True)
    script.say(0)
    script.say(1)
    script.music("la203_town_porttown.acb")
    script.face(200001, 3)
    script.move(200001, 431, 424, 3)
    script.face(200001, 0)
    script.move(200001, 431, 944, 5, wait=False)
    script.camera(378, 1271, 4, wait=False)
    script.face(200004, 3, wait=False)
    script.say(2, wait=False)
    script.add(1)
    script.move(200001, 431, 1048, 4, wait=False)
    script.camera(378, 1375, 4, wait=False)
    script.say(3, wait=False)
    script.add(1)
    script.move(200001, 431, 1388, 5, wait=False)
    script.camera(378, 1715, 5, wait=False)
    script.say(4, wait=False)
    script.add(1)
    script.move(200001, 431, 1558, 4, wait=False)
    script.camera(378, 1884, 4, wait=False)
    script.say(5, wait=False)
    script.add(1)
    script.move(200001, 431, 1641, 4, wait=False)
    script.camera(378, 1998, 4)
    script.face(200001, 2)
    script.move(200001, 320, 1641, 5)
    script.move(200001, 326, 1641, 3)
    script.move(200001, 320, 1641, 3)
    for index in range(6, 19):
        if index == 10:
            script.face(200002, 0)
        elif index == 11:
            script.face(200002, 3)
        elif index == 17:
            script.move(200003, 125, 1782, 1)
            script.face(200003, 3)
        elif index == 18:
            script.face(200001, 0)
        script.say(index)
    script.face(200001, 3)
    script.move(200001, 486, 1641, 4, wait=False)
    script.say(19, wait=False)
    script.add(1)
    script.move(200001, 820, 1641, 4, wait=False)
    script.say(20)
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 9,
        "start_position": [9, 7, 15], "dimensions": [18, 52], "camera_origin": [58, 298], "camera_target": [378, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(52) for x in range(18)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": source, "dialogue": "21 complete original English pages. Short Just like I am! verified2816.2before window closes2816.3; full livingbestlife reply2863.5. Seven original???labels before namedFalma, exact Neighborhood Woman/Man local tellers. Source printed crashed-landed and unusual lifevalues wording preserved.",
            "camera": "One continuous South717source/1132native route, no lateralpan or blackcuts. SIFTchain2792.75/2800/2804/2808/2812/2815/2820.5has420/230/408/354/307/352inliers, near-unit transforms, dy35.166+221.138+66.051+88.952+126.114+179.146. Nativecamera378866to3781998. Native room18x52contains full640x1385baseline, actual-device framing pending.",
            "cast": "OriginalFalma17800matches16.78initialSouth,22.25walking,18.72finalWest,26.94finalSouth. Originalgreenwoman200101100matches17.51/19.30, silentupperman20010100018.44; actuallowerneighbors200101010matches15.06and20010111012.74. One ignored-inclusive Data dump200101family lookup/wholePNGhashdedup, no invented NPC master or generatedcast. Shaded initialwoman poses havehigherrawRGB, later clear originalmatch establishes identity; no false bestmatch accepted as a different master.",
            "route": "FalmainitialNorththenSouth, originalbodycoordinates320424. East111beforeSouth1217, camera follows source-registered stages while normal native dialogue holds. FinalWest111to3201641collides at actualtree side; small6nativeactor-only recoil, no invented cameraquake. Source otherwomen/man preserve upper positions; lowerblondmanEast26aftermarriagetaunt. FalmaturnsSouthforassertion, thenEastoffscreen during finaltwoactualreplies.",
            "art": bg,
            "foreground": {key: q["asset"]["provenance"] for key, q in trees.items()},
            "layering": "Two distinct complete generated foregroundtrees, each deliberate singlecall and explicit2Dsilhouetteownership. Whole associatedrockcluster stayswithcollisiontree, duplicategroundclusterremovedinwholebackgroundcorrection. Native graphiclayer4aboveoriginal actors3 permits source occlusion. Assetlayoutcomparison is authoring only, not game/headless proof.",
            "music": "Source2788/2792exactzeroPCM.2795onlylowRMS.004unmatched203(.041); mixed2797notexactonsetproof. Existing203PortTown clear2798.856.994offset1.79,2826.812.994offset29.74,2854.769.995offset57.70and2868.899nearbankloop. Native87initial,203aftersecondprivatepage, continuous thereafter. No302prefetchguess, no workingbank change.",
            "limits": "Generatedterrain/treepixels/crownshapesapproximate and wholeaxisnormalized; recordedactor/camerapositionsare independent evidence. Dialogue dwell is player-controlled, integer walking/camera speeds are reconstructed timing. Unidentified impact noise not invented. No native/headless/phone playback pass claimed."}}
    scene["plan"].update({"setting": "One continuous village lane from upper stone well to lower tree collision and neighborhood pair.",
        "observed_cast": ["Falma, original masked labels first", "Two upper silent neighbors", "Lower Neighborhood Woman and Neighborhood Man"],
        "storyboard": [{"order": 1, "action": "Hold original North/South turn and first two masked thoughts, then follow Falma East and far South through the same connected lane while she reasons about an airship."},
                       {"order": 2, "action": "Retain the complete short masked exclamation, foreground-tree occlusion, West collision and recoil, then all neighborhood scorn and first named Falma reply."},
                       {"order": 3, "action": "Keep both full self-assertions, the man's short East step, Falma's East departure and final offscreen sky reply."}],
        "camera_plan": "Continuous South1132nativepixels in source-confirmed stages, fixedX378 throughout.",
        "asset_plan": "Original five common bodies, whole source-specific connected ground and two individually generated complete foregroundtrees after established missingmap negative; no fabricated cast or script IDs."})
    scene["authoring_progress"] = {"dialogue": "21 complete recorded English pages with all seven original masked labels.", "scenery": "Connected original route, five original NPC bodies and two fully owned foregroundtrees.", "runtime": "Native authoring complete; compilation, cumulative staging and playback pending."}
    scene["status"] = "Native An Odd Young Girl authored with21pages, complete continuous lane walk, treecollision and actual East departure. Playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280501", "pages": len(pages), "commands": len(script.commands)}))


def native_scorn(value):
    """Nagflar's rejection, retreating worker and the silent watching Cid."""
    import recreate_story_scenes as r
    scene = next(s for s in value["scenes"] if s["mission_id"] == "8280507")
    source = "js6WPdixCmk:3329.875-3420.25"
    pages = [
        (3336.625, "Nagflar", "What's with the influx of human visitors lately, lali?"),
        (3345.5, "Nagflar", "I'm the leader of the dwarves in these parts! Name's Nagflar!"),
        (3347.5, "Falma", "Eeeek!"),
        (3350.375, "Nagflar", "What do yeh want already? Can't yeh see I'm busy, lali!?"),
        (3353.875, "Falma", "Um... I...I..."),
        (3356.125, "Nagflar", "What's that? Yeh gotta speak up, lali!"),
        (3360, "Falma", "I...I would like to ride on the flying ship!"),
        (3362, "Nagflar", "What did you say!?"),
        (3366.5, "Nagflar", "I don't know where yeh heard it from, but this ain't no project for human curiosity seekers lookin' for a free joyride!"),
        (3368.25, "Nagflar", "Go home!"),
        (3371.625, "Falma", "I-I'm not a curiosity seeker! I'll do honest work for the project, promise!"),
        (3374.625, "Nagflar", "Yeah? What can yeh even do, lali!?"),
        (3376.5, "Falma", "I... Err..."),
        (3384.25, "Nagflar", "No can do, lali!"),
        (3386.5, "Falma", "Wha... B-b-but... If I..."),
        (3389.375, "Nagflar", "No ifs or buts about it, yeh loofah!"),
        (3391.25, "Nagflar", "Ain't about to have impulsive strangers on a whim pokin' their noses into our project of a lifetime!"),
        (3395.5, "Dwarf", "You're pretty impulsive yerself, General."),
        (3401.25, "Nagflar", "Shaddap and get back to work!"),
        (3403.125, "Dwarf", "Y-yes, lali!"),
        (3413, "Falma", "He... He called me a loofah...")]
    cast = {"Nagflar": "100017700", "Falma": "100017800", "Cid": "100009800", "Dwarf": "200103400"}
    scene["actors"] = [{"name": name, "npc_id": ident, "npc_asset": f"npc{ident}.png", "provenance": [source, f"data/mst_decoded/F_NPC_MST.ndjson:Qvb5N1WT={ident}"]} for name, ident in cast.items()]
    scene["dialogue"] = [{"source_seconds": t, "display_name": name, "actor_npc_id": cast[name], "text": text, **({"native_teller": True} if name == "Dwarf" else {}), "provenance": {"source": source, "review": "Complete original recorded English panel, including inspected3339-3343gap."}} for t, name, text in pages]
    bg = json.loads((r.REPORT.parent/"scene-8280507-hall-generation.json").read_bytes())
    raised = json.loads((r.REPORT.parent/"scene-8280306-raised-original-source.json").read_bytes())
    scene["animation_assets"] = {"nagflar_raised": copy.deepcopy(raised["asset"])}
    scene["authored_textures"] = [{"path": bg["path"], "sha256": bg["sha256"], "name": "scene_8280507_forge.png", "provenance": bg}]
    objects = [{"name": "complete lower entrance and upper forge hall", "texture": bg["sha256"], "provenance": bg,
                "parts": [{"rectangle": [0, 0, *bg["native_size"]], "translation": bg["translation"], "scale_percent": 100, "layer": 0, "flip": 0}]}]
    actors = [{"event_id": 200001, "npc_id": 100017800, "xy": [320, 593], "layer": 3},
              {"event_id": 200002, "npc_id": 100017700, "xy": [320, 86], "layer": 3},
              {"event_id": 200003, "npc_id": 200103400, "xy": [320, 480], "layer": 3},
              {"event_id": 200004, "npc_id": 100009800, "xy": [181, 198], "layer": 3},
              generated_graphic(200005, 30005, "nagflar_raised", raised["asset"], [310, 408], index=0),
              generated_graphic(200006, 30006, "nagflar_raised", raised["asset"], [310, 493], index=0)]
    script = r.SceneScript(cinema_continuous=True)
    script.initialize([378, 866])
    script.music("la309_dungeon_volcano1.acb")
    script.face(200001, 1, wait=False)
    script.face(200002, 0, wait=False)
    script.face(200003, 0, wait=False)
    script.face(200004, 0)
    script.window(True, force=True)
    script.face(200003, 2)
    script.move(200003, 236, 480, 2, wait=False)
    script.face(200002, 0, wait=False)
    script.move(200002, 320, 424, 2)
    script.face(200003, 3)
    script.visible(200002, False)
    script.visible(200005, True)
    for index in range(21):
        if index == 2:
            script.move(200001, 320, 621, 4)
        elif index == 4:
            script.face(200001, 2)
        elif index == 5:
            script.visible(200005, False)
            script.visible(200002, True)
            script.face(200002, 0)
            script.move(200002, 320, 509, 2)
            script.visible(200002, False)
            script.visible(200006, True)
        elif index == 6:
            script.face(200001, 1)
        elif index == 13:
            script.visible(200006, False)
            script.visible(200002, True)
            script.face(200002, 1)
            script.move(200002, 320, 424, 2)
            script.visible(200002, False)
            script.visible(200005, True)
        elif index == 18:
            script.visible(200005, False)
            script.visible(200002, True)
            script.face(200002, 2)
        elif index == 19:
            script.face(200003, 1)
            script.move(200003, 236, -100, 3, wait=False)
        elif index == 20:
            script.add(1)
            script.pause(30)
            script.face(200002, 1)
            script.move(200002, 320, -100, 3)
            script.visible(200002, False)
            script.visible(200003, False)
            script.face(200001, 3)
        script.say(index)
    script.window(False, force=True)
    script.face(200001, 0)
    script.move(200001, 320, 1018, 3, wait=False)
    script.camera(378, 640, 2)
    script.pause(45)
    scene["native"] = {"format_version": 1033, "map_resource_id": "298281", "room_id": 10,
        "start_position": [10, 7, 15], "dimensions": [18, 32], "camera_origin": [58, 298], "camera_target": [378, 866],
        "terrain": [{"xy": [x, y], "layers": [None]*5} for y in range(32) for x in range(18)],
        "objects": objects, "actors": actors, **script.finish(), "provenance": {
            "source": source,
            "dialogue": "21 complete original English pages. Early3339/3341/3343source gap confirms the full leader introduction, no inferred extra line. Exact Dwarf local teller, original Nagflar/Falma master names; Cid remains silent.",
            "cast": "OriginalFalma17800North21.40initial,14.37-14.96afterSouth28,18.48Eastfinal; originalDwarf200103400East18.96/19.04andNorth13.31duringdeparture; NagflaroriginalWest13.24/13.27/13.38beforedeparture andNorth13.56at3407; Cid9800South13.86in finalfullview at181198. Initial watchingCid partly abovevisibleworld, finaloriginalposeproves stableposition; no invented speech or NPC master. One current Data dump178family query found only normal sheet, and actual motions use original normalposes rather than invented wounded/fallen artwork.",
            "camera": "Main fixed378866 through all21pages,213/436/515/509/424/395near-unitSIFTinliers. FinalNorthpan3414/3416/3418movesbackgroundSouth137.11+6.18sourcepx,196/331inliers, nativeNorth226to378640. Earlier hall comparison15-30repetitivestoneinliers was insufficient for a completevenue match, so no unsupported oldhallplate reuse. Whole newhall fromactualfull final3418coversbothcameraextents.",
            "choreography": "Originalworker initially320480South, stepsWest84to236480asNagflarentersSouthfromNorth. Whole original recovered SouthraisedNagflar pose holdsat310408, FalmaNorthbackpedalsSouth28forEeeek, facesWestforUmthenNorthforride. NagflarSouth85beforeSpeakup, North85beforeNocando, sameoriginal heldpose at bothlocations. No new peractoropacity/animationflag/quake. SourceWestnormalat3401/3403/3405 thenNorth3407proves normal original admonition/departure ratherthan raisingarmswhilewalking.",
            "ending": "Dwarf startsNorthdeparture underY-yes, matching3403UV114101andgone3405. NagflarholdsWestthrough3405, thenNorthleaves; sourcequantized speed3withbriefhold retained. FalmaEastforHe...loofah, thenSouthleavesunderactualcontinuousNorthcamera revealingoriginalCid. FinalSouthcontinuation1018is offscreen-path reconstruction matchingvisibledeparture, not recovered originalscriptbytes.",
            "music": "Unchanged309Volcano throughout:3342.681.976offset12.67,3372.562.980offset42.55,3402.444.995offset5.23afteroriginalbankloop. No prefetch307/308substitution and no soundbankwrites.",
            "scenery": bg,
            "limits": "Generatedhallstone/kiln details and about30sourcepixelshorterSouthdoor remain explicit. Normal original actors, independent sourcepositions and complete21pages are preserved. Integer movementtimings/player-controlleddialogue are reconstructed, no native/headless/phone pass claimed."}}
    scene["plan"].update({"setting": "Lower forge entrance between two incandescent round furnaces, with a real North view of the upper brick-kiln pair.",
        "observed_cast": ["Falma", "Nagflar", "Dwarf worker", "Cid, silent upstairs witness"],
        "storyboard": [{"order": 1, "action": "Have the worker step West as Nagflar entersSouth, retain his original raised-arm complaint/introduction, and Falma's North-facing South recoil."},
                       {"order": 2, "action": "Preserve all21complete pages, Falma's actual turns and Nagflar's South/Northapproaches before rejection; use original standard body poses."},
                       {"order": 3, "action": "Show worker then Nagflar leavingNorth, Falma's finalEastcomment/Southdeparture, and actualNorth226camera revealing silentCid."}],
        "camera_plan": "Fixed378866throughdialogue, then continuousNorth226to378640.",
        "asset_plan": "One whole source-specific four-kiln hall after established map-familynegative, original four masters/common sheets and exact recovered original Nagflar raised body. No invented woundedFalma, genericfurnaceplate or extra scriptmaster."})
    scene["authoring_progress"] = {"dialogue": "21 complete recorded English pages.", "scenery": "Actual lower/upper forge extent, all four original cast bodies and source-confirmed departures.", "runtime": "Native authoring complete; compilation, cumulative staging and playback pending."}
    scene["status"] = "Native Scorn authored with21pages, original cast/raised pose, actual approaches/recoils/departures and finalNorthcamera. Playback pending."
    r.save_scene(scene)
    print(json.dumps({"mission": "8280507", "pages": len(pages), "commands": len(script.commands)}))
