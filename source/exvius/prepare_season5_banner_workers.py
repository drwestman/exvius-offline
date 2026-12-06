"""Assign the existing S5 image-localization queue without duplicating sources."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GENERATION = ROOT / 'Japan content/Season 5/recovery/generation'

INSTRUCTIONS = """Continue the user's authorized Season5 event/summon BANNER PREPARATION. You are one of four disjoint Codex image workers. Use actual native image_gen.imagegen for every untranslated image; never substitute code-drawn text, SVG/HTML, source copies or fake outputs. No delegation.

YOUR ASSIGNMENT: {assignment}
IMMUTABLE INVENTORY: E:/Project/exvius/Japan content/Season 5/recovery/banner-preparation.json
YOUR PROGRESS: {progress}
YOUR RESULT DIRECTORY: E:/Project/exvius/Japan content/Season 5/recovery/generation/results/

Load the assignment job IDs, then extract only those exact jobs from the inventory programmatically. Do not dump the whole 5MB inventory or read unrelated code. Each source image and intended destination is explicit. Process every assigned ID in order, checkpointing each completed or blocked job immediately. Other workers own other IDs. Never overwrite any unassigned output or the parent-owned March31 Rain pickup. Do not edit the shared inventory, handoff, README or any other worker's progress. Write no runtime/engine/source changes. No tests/builds/APKs/phones/saves/uploads. Do not use Temporary/, scratch, worktrees or duplicate source trees. Do not inspect credentials. Ignore unrelated repository changes.

For EACH assigned job:
1. Read only that job's source image with view_image before editing, and inspect all its visible lettering. This is image-only localization; a pendingbinding job remains unbound even after its English artwork is prepared. No activation or historical offer identity is inferred from generation.
2. Preserve the original game's characters, costumes, sprites, imagery, complete frame, palette and layout as closely as native image editing permits. This is translation, not a new composition. Label the source as EDIT TARGET and use it as the actual image-generation reference. Preserve complete edge-to-edge frame. Do not add black letterboxing, margins, extra objects or invented offer facts. When native generation changes art/aspect, disclose it in the result; do not claim pixel-identical preservation.
3. Resolve visible proper names and terms from the canonical existing English: Japan content/Season 5/localization/units.en.json, events-rewards.en.json and the job's translation_evidence_refs. Read relevant JSON entries programmatically, not the whole corpus. Use the exact already accepted spelling. Only the job's exact bound event title is authoritative; same-date candidate event/wave IDs are not identity evidence. Never borrow another offer's terms or characters. Use standard Global terms: Lapis, NV, NV+, fragments, Step-Up, Pickup Summon, units, guaranteed slots. Preserve all counts, prices, rates, step/lap limits, ticket conditions and exceptions exactly as this original image prints them. A displayed pool count is not units awarded. No individual pickup is not exclusion from the pool. Translate original Japanese to natural English consistent with accepted terms. If a necessary identity cannot be determined without guessing, record needs_text_binding rather than inventing it.
4. Invoke the ACTUAL native image-generation tool separately for each distinct source. For local edit semantics, first view the original source and then provide it as the edit reference. Ask the tool to preserve the original wide aspect and framing as closely as supported. Do not use the fallback API, install tools or inspect API keys. If the native tool fails or quota/auth blocks it, save the true error and remaining job IDs, then stop; never fabricate completion.
5. Save only the final proportional-width640 PNG at the exact intended_destination. The original native generated PNG may remain at its existing Codex generated_images location as provenance; do not duplicate full-size originals in this project. Installed Pillow via py -3.10 is available for Lanczos resizing ONLY: final height=round(native_height*640/native_width). No crop, pad, stretch, text overlays or programmatic image compositing. User explicitly supersedes old fixed heights: use width640 and proportional height for this task.
6. View the actual final saved PNG once. Inspect the requested English, numbers, conditions, subject identities, full frame and readable lettering. Fix concrete defects with native image generation, not code. Avoid needless repeated re-verification. At most two targeted correction attempts per image; if still defective record generated_with_remaining_defects and continue, never claim ready. If output/result already exists, reuse only an already completed matching result; do not overwrite rejected/unrelated files. Before any necessary overwrite copy previous bytes to backup/engine-snapshots/season5-banner-preparation/<relative-output-path>, using a separate attempt suffix if that backup already exists. Never Trash backups.
7. Write a separate per-job result JSON at results/<job_id with slash replaced by double underscore>.json. Fields: job_id, status (prepared_generated / needs_text_binding / generated_with_remaining_defects / blocked), original_source, original_dimensions, output_path, output_dimensions, generated_source_path, generated_dimensions, exact_english_text, image_generation_tool_used, binding_status_preserved, inspection_observations, remaining_defects, activation=false. Write only factual observations. Immediately update YOUR PROGRESS with assigned_total, completed_ids, needs_attention_ids, blocked_ids, remaining_ids, counts and last_completed_output. A file already present is not proof it passed; follow its actual saved result and avoid regenerating accepted English.

Keep working through ALL your assigned jobs, not merely the first or a sample. Finish with actual prepared/attention/blocked counts and progress path. If interrupted, saved per-job records must allow exact resume without regenerating completed images. This is local preparation, not a release.
"""


def main():
    manifest = json.loads((ROOT / 'Japan content/Season 5/recovery/banner-preparation.json').read_text(encoding='utf-8'))
    jobs = [job for job in manifest['jobs'] if job['status'] in ('generation', 'pendingbinding')]
    assert len(jobs) == 659
    assert len({job['job_id'] for job in jobs}) == len(jobs)
    assert all(job['generation_action'] == 'native_codex_imagegen' for job in jobs)
    assert all(job['worker_allowed_for_artwork_preparation_only'] for job in jobs)
    workers = GENERATION / 'workers'
    workers.mkdir(parents=True, exist_ok=True)
    for index in range(4):
        selected = jobs[index::4]
        assignment = workers / f'worker-{index + 1}.jobs.json'
        prompt = workers / f'worker-{index + 1}.prompt.txt'
        progress = workers / f'worker-{index + 1}.progress.json'
        if assignment.exists() or prompt.exists() or progress.exists():
            raise SystemExit('Worker assignment already exists; preserve and resume it, do not overwrite.')
        assignment.write_text(json.dumps({
            'worker': index + 1,
            'manifest': 'Japan content/Season 5/recovery/banner-preparation.json',
            'job_ids': [job['job_id'] for job in selected],
            'counts_by_category': dict(Counter(job['category'] for job in selected)),
            'prohibited': 'No unassigned images or parent Rain output; no active integration.',
        }, indent=2) + '\n', encoding='utf-8')
        prompt.write_text(INSTRUCTIONS.format(
            assignment=assignment.as_posix(), progress=progress.as_posix()), encoding='utf-8')
        progress.write_text(json.dumps({
            'worker': index + 1,
            'status': 'assigned_not_started',
            'assigned_total': len(selected),
            'completed_ids': [],
            'needs_attention_ids': [],
            'blocked_ids': [],
            'remaining_ids': [job['job_id'] for job in selected],
            'counts': {'prepared': 0, 'needs_attention': 0, 'blocked': 0, 'remaining': len(selected)},
        }, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'worker': index + 1, 'jobs': len(selected), 'assignment': assignment.as_posix()}))


if __name__ == '__main__':
    main()
