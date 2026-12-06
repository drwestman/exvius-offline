"""Assign only the user's 110 summon-folder formatting repairs."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'Japan content/Season 5/recovery/generation/summon-padding-repair'
IMAGES = ROOT / 'Japan content/Season 5/localization/banner-images/needs-rework/summon'
RESULTS = ROOT / 'Japan content/Season 5/recovery/generation/results'
BACKUP = ROOT / 'backup/engine-snapshots/season5-banner-preparation/summon-padding-repair'

PROMPT = """Complete the user's approved SUMMON IMAGE FORMATTING REPAIRS only. You are worker {worker} of four with disjoint images. Do not delegate. Use actual native image_gen.imagegen editing/inpainting ONLY when simple exterior cropping cannot fix a damaged/extended/filled frame. No simulated generation, code-drawn lettering, masks, pasted objects, compositing, SVG or API fallbacks.

ASSIGNMENT: {assignment}
PROGRESS: {progress}
PER-IMAGE REPAIR RECEIPTS: {receipts}
ROOT: E:/Project/exvius

User: most images in the summon rework folder only need cropping; incorrect images with padding all over the frame need regeneration. They approved executing this repair to finish that batch. Event images are accepted: NEVER open, re-review, edit or regenerate any event image. Do not touch the 54 not-generated-original jobs, original JP assets, any other English image, engine/runtime/data integration, release files, APK, phone, save, upload, credentials, installs, scratch or Temporary. No builds, unrelated audits or gameplay tests.

Read your assignment's existing job records before changing their images. All images and result JSONs in this assignment were already backed up by the parent at the recorded backup paths. Do not overwrite those backups. The existing PNG in needs-rework/summon is THE image to repair, in place, not replace with the JP original. The original_source is optional reference evidence for the frame only, never a file to copy over ours. Keep every current English line, number, item/character, offer condition, icon and meaningful decoration. Do NOT retranslate accepted/prepared lettering, resolve old naming flags, change offers or redo portraits as a separate task. Prior needs_text_binding flags are historical and must remain documented; repairing padding is not localization/integration acceptance.

For EACH assigned image, in order, with an immediate checkpoint:
1. View the actual current English PNG once with view_image. Judge this specific padding/frame task from the pixels, not the old worker PASS/defect flag. An intact image with no exterior padding is left byte-identical and recorded already_no_exterior_padding; no unnecessary generation.
2. If there is simple blank exterior padding outside a complete visible frame, crop it with installed Pillow (py -3.10) to the COMPLETE outer frame. Remove top/bottom and side margins where present, including white/black/transparent colored exterior remnants. Do not remove frame lines, lettering, glow, protruding artwork or conditions. If a meaningful decoration protrudes, simple clipping is not safe: move/rework it INSIDE the frame using native image editing as the user selected for the earlier crystal repair. Preserve existing retained pixels exactly before any proportional resize. Width must be 640; height must be proportional to the cropped art. No forced 160/392 height, stretching or padding. Record the exact integer crop box, input/output dimensions, before/after SHA256 and whether retained pixels were unchanged (not true after a resample).
3. If padding is BUILT INTO/OVER the frame, the frame is duplicated, extended or filled, or safe cropping would cut meaningful artwork, first bind the exact English to preserve from the current image and its exact_english_text. Invoke actual native image_gen.imagegen on this current English EDIT TARGET as the real edit reference, preserving its full frame/art/wording and asking only for the defective framing/padding to be repaired. Do not rewrite it as a fresh JP translation. Include every offer number and condition in the prompt. Request an edge-to-edge wide banner with no exterior blank areas. Native source may stay in its existing .codex/generated_images location; do not duplicate full-size generated files into project folders. Exterior-only crop and width640 proportional Lanczos resize of native output are authorized. No digital painting/text overlay substitute. Allow at most one targeted native correction after the first edit. If lettering/art is still lost or the frame is still wrong, record needs_attention honestly; don't call it complete. If native auth/quota/moderation blocks a call, preserve the real error; never bypass moderation. On global quota/auth failure save progress and stop, leaving real remaining IDs.
4. View the final saved PNG once if changed. Verify this actual repair: no added exterior padding/filled extension, full frame/meaningful artwork retained, same visible English and values. Do not repeat irrelevant semantic/game audits. Check crop-only pixels programmatically against the saved pre-edit backup so retained image bytes/pixels are not silently redrawn; report any proportional resampling honestly.
5. Save one new receipt under the assigned receipts directory, named job_id with slash replaced by double underscore plus .json. Fields: job_id, repair_status (cropped_exterior_padding / native_frame_repaired / already_no_exterior_padding / needs_attention / blocked), input_path, output_path (same canonical current PNG), input_dimensions, output_dimensions, crop_box when applicable, before_sha256, after_sha256, backup_image, backup_result, native_tool_used and generated_source_path when used, native_generated_dimensions, preserved_english_text, exact observations and remaining_padding_defects. Never confuse formatting repair with original text binding or user final acceptance.
6. Update ONLY your assigned pre-existing per-job result JSON, preserving original_source, all English bindings and original defect/history provenance. Set current output_dimensions to actual dimensions, append a padding_repairs history record pointing to this receipt and the prior status. Add padding_repair_status, padding_repair_receipt and formatting_ready. Only remove a prior defect that this actual formatting repair resolves; keep unresolved text/identity flags. Do NOT change overall status to prepared/user_accepted if unresolved binding flags remain. If native edit changes generated_source_path/dimensions, keep the previous native source in the appended history. The parent's backups preserve the old file. Do not update any shared inventory, other worker's progress, README, CSV or handoff.
7. Atomically update YOUR progress JSON after every image: worker, assigned_total, processed_ids, cropped_ids, regenerated_ids, unchanged_ids, needs_attention_ids, blocked_ids, remaining_ids, counts. A needs_attention job counts as processed but not repaired. Do not skip hard cases, stop after a first batch, or say all done with remaining IDs. Inspect the saved file path before claiming a tool succeeded. Back up any intermediate current image before a second native overwrite only if needed, within this same backup root, not Trash.

Keep going through ALL assigned images. Finish with actual counts and progress path. At completion print no fabricated success; if blocked report the exact job and real blocker.
"""


def dump(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
    paths = sorted(IMAGES.glob('*.png'))
    if len(paths) != 110:
        raise SystemExit(f'Expected exact authorized 110-image folder; got {len(paths)}')
    if RUN.exists() or BACKUP.exists():
        raise SystemExit('Run or backup already exists; resume it, do not overwrite')
    jobs = []
    for path in paths:
        result = RESULTS / f'summon__{path.stem}.json'
        record = json.loads(result.read_text(encoding='utf-8'))
        if record['job_id'] != 'summon/' + path.stem:
            raise SystemExit(f'Job mismatch: {path}')
        jobs.append((path, result, record))
    RUN.mkdir(parents=True)
    (RUN / 'receipts').mkdir()
    (BACKUP / 'images').mkdir(parents=True)
    (BACKUP / 'results').mkdir()
    entries = []
    for path, result, record in jobs:
        image_backup = BACKUP / 'images' / path.name
        result_backup = BACKUP / 'results' / result.name
        shutil.copy2(path, image_backup)
        shutil.copy2(result, result_backup)
        entries.append({
            'job_id': record['job_id'],
            'input_path': path.relative_to(ROOT).as_posix(),
            'result_path': result.relative_to(ROOT).as_posix(),
            'original_source': record['original_source'],
            'backup_image': image_backup.relative_to(ROOT).as_posix(),
            'backup_result': result_backup.relative_to(ROOT).as_posix(),
            'prior_status': record['status'],
        })
    dump(RUN / 'scope.json', {
        'scope': 'Only 110 existing needs-rework/summon images; padding/frame repair',
        'total': len(entries),
        'excluded': ['accepted event images', '54 ungenerated-original jobs', 'active integration'],
        'jobs': entries,
    })
    for worker in range(1, 5):
        selected = entries[worker - 1::4]
        assignment = RUN / f'worker-{worker}.jobs.json'
        progress = RUN / f'worker-{worker}.progress.json'
        dump(assignment, {'worker': worker, 'jobs': selected})
        dump(progress, {
            'worker': worker,
            'assigned_total': len(selected),
            'status': 'assigned_not_started',
            'processed_ids': [], 'cropped_ids': [], 'regenerated_ids': [],
            'unchanged_ids': [], 'needs_attention_ids': [], 'blocked_ids': [],
            'remaining_ids': [row['job_id'] for row in selected],
            'counts': {'processed': 0, 'remaining': len(selected)},
        })
        (RUN / f'worker-{worker}.prompt.txt').write_text(PROMPT.format(
            worker=worker, assignment=assignment.as_posix(),
            progress=progress.as_posix(), receipts=(RUN / 'receipts').as_posix(),
        ), encoding='utf-8')
        print(json.dumps({'worker': worker, 'assigned': len(selected), 'assignment': str(assignment)}))
    print(json.dumps({'total': len(entries), 'backup': str(BACKUP)}))


if __name__ == '__main__':
    main()
