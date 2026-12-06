"""Prepare disjoint Codex assignments for the user's exact 54 missing banners."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / 'Japan content/Season 5/recovery/generation'
RUN = GEN / 'remaining-54'
BACKUP = ROOT / 'backup/engine-snapshots/season5-remaining-54-translation'

PROMPT = """Complete the user's explicitly authorized translation of the 54 remaining Japanese Season5 banner images, using the SAME ACTUAL Codex built-in image_gen.imagegen workflow as the earlier banners. You own only the exact IDs in ASSIGNMENT. Do not delegate. Read your assignment and checkpoint after EACH image.

ASSIGNMENT: {assignment}
PROGRESS: {progress}
MANIFEST: E:/Project/exvius/Japan content/Season 5/recovery/banner-preparation.json
CANONICAL RESULTS: E:/Project/exvius/Japan content/Season 5/recovery/generation/results/

The earlier workers failed by checking only units.en.json/events-rewards.en.json, then deferring ordinary Global names and rerun titles. The user explicitly rejected that and ordered actual translation NOW. Resolve the wording rather than recycling those old deferrals. View each original source with view_image, zoom/crop for READING if needed, transcribe every Japanese phrase, then prepare the complete English before generation. Old records are leads, not authoritative readings: star badges aren't quantities, and ???? is not a transcription.

Find existing Global English by the exact original JP identity across Japan content/Season 5/localization/*.json, data/text_decoded/F_TEXT_*.ndjson, corresponding effective data/prepared_tables/*.utf8, data/mst_decoded and the actual source masters, source/server catalogues, Japan content/Events and Banners, Japan content/Season 5/recovery/summons.json/events.json/rewards.json, and retained Japan content/Season 5/web-sources evidence. Use targeted programmatic queries, not printing whole huge files. Existing native ID match alone does not prove regional identity. Read original native name then match exact original-name identity/variant, and use its corresponding established English. Current tables can contain an older unit missing from the NEW-UNIT-only localization file. Match equipment, granted ability and event names in the same way. The canonical '1st Division Tactics - Defense II' and other accepted English must never be renamed. Existing same-title English in other translated banner records can be reused when actually the same original title.

When no verified Global counterpart exists, translation into natural English using established Global FFBE terminology is authorized: translate the complete JP-only epithet/title faithfully and label authored provenance, not 'official Global'. Do not demand an already user-accepted translation for every new JP-only proper title, ask the user to translate it, or stop just because two localization subsets lack it. The user asked us to TRANSLATE remaining Japanese. Never substitute a different incarnation's epithet, omit fine print, invent offer facts, borrow unrelated campaign conditions or claim uncertain facts historical. Use public wiki/source lookup if needed for actual unresolved wording; no private accounts or credential reads. A genuinely unreadable/contradictory phrase needs exact transcription/evidence and a specific limit, not the old generic 'needs canonical name' excuse. Continue other jobs if one truly cannot be completed.

For EACH assigned job:
1. Read manifest job by exact job_id for original canonical_source.decoded_path and intended_destination. Read its previous result for proposed partial wording and reasons; resolve them using the actual original image and broader sources above. Original images and masters are immutable.
2. Record the COMPLETE English text and exact translation-source bindings/provenance in your progress or canonical per-job result BEFORE generation. Preserve every printed name, rate, draw/pool count, price, guarantee, step, deadline, ticket/license identifier, exclusion and copyright. Pool count is not number awarded; a no-individual-pickup guaranteed slot is not an exclusion. License IDs must be read literally. Standard terms include Lapis, NV/NV+, fragments, Step-Up Summon, Pickup Summon, Vision Card. Preserve already translated exact terminology.
3. View original with view_image, then invoke the ACTUAL built-in image_gen.imagegen with that image as EDIT TARGET/reference to replace Japanese lettering with the bound English. Read C:/Users/hanre/.codex/skills/.system/imagegen/SKILL.md if necessary for the native tool. Never use fallback APIs, programmatic text/SVG/HTML overlays, painting, source copies, or fabricated tool results. Preserve artwork, character identity, sprites, composition, colours and complete frame. Request the original wide aspect and no added exterior white/black bands. Genuine native aspect/art deviations must be disclosed, not called pixel-identical.
4. Save final PNG to EXACT manifest intended_destination at width640 and proportional height. Existing task-specific width640/proportional-height rule overrides old fixed heights. Installed Pillow via py -3.10 is available for proportional Lanczos resizing and trimming ONLY obvious blank EXTERIOR padding outside the complete frame, never text/art/frame. No stretching, drawing, text overlays or compositing. Preserve full original printed conditions in readable English. Native output stays at its existing Codex generated_images path as provenance; no duplicate full-size source trees.
5. View the final saved image once for completion of this translation, not an unrelated audit. If an actual lettering omission/defect exists, at most two targeted native corrections. No moderation retry or bypass. A safety refusal is a true recorded block; preserve request ID/error, don't rephrase to evade it, and continue independent other jobs. Quota/auth/tool-wide failure: checkpoint real error and remaining IDs, then stop honestly.
6. Update ONLY your assigned canonical result JSON in place, preserving original job/source/binding/activation fields and historical evidence. Parent already backed up all54 prior results. If an unexpected existing PNG now exists, do not overwrite it: reconcile its existing completed result and preserve accepted content. For necessary overwrites make a preimage under backup/engine-snapshots/season5-remaining-54-translation/ first, never Trash. Results must name actual generated_source_path, generated/output dimensions, complete exact_english_text, translation_evidence, actual native tool used, status, observations, remaining_defects and activation=false. Do not label worker-prepared as user acceptance. Update your progress immediately with completed_ids, attention_ids, blocked_ids, remaining_ids and counts. Remove a job from remaining only after a saved truthful terminal result.

Scope is EXACTLY your assignment, not all old needs_text_binding images: 882 existing English images and accepted December/June moderation cases are protected. No active integration, engine/source gameplay edits, prepared/client/master modification, save, tests/builds, installs, phone/ADB, uploads, downloads over100MB, scratch/Temporary/worktrees, tool installs or secrets. Ignore unrelated dirty repo work. Do not modify shared manifest, reuse records, README, season5.md, another worker's prompt/progress/results or accepted art. Parent owns final aggregation/handoff. No shared dictionary writes; keep your evidence in assigned results/progress. Use the existing original sources and installed tools. Finish every assigned image, not a sample, and return exact ready/attention/blocked/unattempted counts with real paths.
"""


def main():
    if RUN.exists():
        raise SystemExit('Assignments already exist; resume them instead of overwriting.')
    manifest = json.loads((ROOT / 'Japan content/Season 5/recovery/banner-preparation.json').read_text(encoding='utf-8'))
    jobs = {job['job_id']: job for job in manifest['jobs']}
    collection = json.loads((GEN / 'rework-folder.json').read_text(encoding='utf-8'))
    ids = sorted({entry['job_id'] for entry in collection['entries']
                  if entry['review_kind'] == 'ungenerated_original_shortcut'})
    assert len(ids) == 54
    assert sum(jid.startswith('event/') for jid in ids) == 1
    assert sum(jid.startswith('summon/') for jid in ids) == 53
    for jid in ids:
        job = jobs[jid]
        assert (ROOT / job['canonical_source']['decoded_path']).is_file()
        assert not (ROOT / job['intended_destination']).exists(), jid
        record = GEN / 'results' / (jid.replace('/', '__') + '.json')
        old = json.loads(record.read_text(encoding='utf-8'))
        assert not old.get('output_path'), jid
        target = BACKUP / 'results' / record.name
        assert not target.exists(), str(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record, target)
    RUN.mkdir()
    sizes = [14, 14, 13, 13]
    offset = 0
    assigned = []
    for n, size in enumerate(sizes, 1):
        selected = ids[offset:offset + size]
        offset += size
        assigned.extend(selected)
        assignment = RUN / f'worker-{n}.jobs.json'
        progress = RUN / f'worker-{n}.progress.json'
        prompt = RUN / f'worker-{n}.prompt.txt'
        assignment.write_text(json.dumps({'worker': n, 'job_ids': selected,
                                         'scope': 'Exact ungenerated54 snapshot; no accepted/existing image edits',
                                         'manifest': 'Japan content/Season 5/recovery/banner-preparation.json'},
                                        indent=2) + '\n', encoding='utf-8')
        progress.write_text(json.dumps({'worker': n, 'status': 'assigned_not_started',
                                       'assigned_total': size, 'completed_ids': [],
                                       'attention_ids': [], 'blocked_ids': [],
                                       'remaining_ids': selected, 'activation': False},
                                      indent=2) + '\n', encoding='utf-8')
        prompt.write_text(PROMPT.format(assignment=assignment.as_posix(), progress=progress.as_posix()), encoding='utf-8')
        print(json.dumps({'worker': n, 'assigned': size, 'prompt': prompt.as_posix()}))
    assert len(assigned) == len(set(assigned)) == 54
    assert sorted(assigned) == ids


if __name__ == '__main__':
    main()
