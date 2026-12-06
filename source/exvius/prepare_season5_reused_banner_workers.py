"""Queue the 276 misclassified reuse entries for real English preparation."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / 'Japan content/Season 5/recovery/generation'
RUN = GEN / 'reused-276'
BACKUP = ROOT / 'backup/engine-snapshots/season5-reused-276-translation'
PRIORITY = ['event/spd_20240630_bn_list_rengoku-goku', 'event/spd_20240911_bn_list_rengoku-goku']
SESSIONS = ['01a1fa1e-f70f-7730-8e52-d3c6f24b87ce', '01a1fa1e-f70d-7e31-bb90-f2927fe0434c',
            '01a1fa1e-f9d2-7ec1-8b22-dd49b6f77300', '01a1fa1e-f99f-7ef1-ab5c-8a3dde8b0318']

PROMPT = """The user has corrected the old Season5 scope: the group of276 reused archive images was falsely labelled accepted English. They reported the two named True Purgatory banners untranslated, then many others, and explicitly ordered 'they all need to be translsted!'. COMPLETE ENGLISH PREPARATION FOR YOUR EXACT REUSE ASSIGNMENT. The earlier prohibition on touching these276 archive-reuse images is SUPERSEDED by this new explicit user authorization. It does NOT authorize touching the12 separately explicitly approved images or any of the other660 exports. This is actual image translation, not just relabelling, an audit-only report, or asking for translation permission again. No delegation.

ASSIGNMENT: {assignment}
PROGRESS: {progress}
IMMUTABLE ORIGINAL INVENTORY: E:/Project/exvius/Japan content/Season 5/recovery/banner-preparation.json
CANONICAL PER-JOB RESULTS: E:/Project/exvius/Japan content/Season 5/recovery/generation/results/
BACKUP ROOT: E:/Project/exvius/backup/engine-snapshots/season5-reused-276-translation/
SHARED EXACT TERMINOLOGY: E:/Project/exvius/Japan content/Season 5/recovery/generation/reused-276/terminology.json

You previously generated English images successfully with direct built-in image_gen.imagegen in this retained session. Invoke that built-in tool DIRECTLY. NEVER start a nested codex/CLI/process/subagent from sandboxed shell: that previously caused app-server Access is denied before any native call. No sandbox weakening, alternate API or credential reads. If the native tool genuinely is unavailable, record the exact real failure. It is not a moderation failure unless a native call actually returns moderation failure. Preserve real native errors; never retry/rephrase a safety refusal.

Read only assigned jobs from manifest and their current canonical result. Parent created new per-job placeholders, preserving historical reuse provenance. Reuse receipt entries and old gallery Accepted flags are NOT evidence of English or user acceptance. The current output files do exist; their existence is not completion. The user's finding that the two named banners are untranslated is authoritative, not a claim to retest or dispute; read their actual Japanese lettering for translation and translate them first if assigned. Each distinct source, including date/top/last variants, must be handled individually.

For EACH assigned image:
1. Read the current output PNG and exact original source with view_image for the complete translation. If the current candidate is genuinely ALREADY entirely English and faithfully preserves all printed source facts, preserve its bytes unchanged; record its complete readable English and actual comparison evidence as already_english_prepared. Do not regenerate correct English needlessly, but never conclude English from archive filename, metadata, a fragment of Latin lettering, or an earlier agent label. Any remaining Japanese in title, epithet, logo tagline, reward conditions or fine print requires actual translation. All276 must have real English outcomes or a specific truthful blocker, not mass-reused labels. Do not claim user acceptance.
2. Resolve complete copy before generation. Use the exact shared bindings in terminology.json and existing full Japan content/Season 5/localization/*.json, data/text_decoded/F_TEXT_*.ndjson, actual data/prepared_tables consumers, source/server content catalogues, Japan content sources and retained Japan content/Season 5/web-sources. Do not stop after new-unit-only files: older items/units/event titles often exist elsewhere. Use exact original JP identity/variant, not another incarnation or a same-date candidate. Same original title/person must reuse the same existing English across workers. For missing JP-only counterparts, translate faithfully into natural English using established Global FFBE terminology, explicitly labelled authored/community-attested rather than claiming official Global. No accepted-name renaming, invented counts, omitted conditions or generic missing-name deferrals. Public source lookup is allowed if genuinely needed, no private accounts or secrets.
3. Bind COMPLETE English in your per-job record BEFORE native generation, including all actual numbers, units, costs, difficulty, rewards, deadlines, draw/pool/box/step counts, rates, exclusions, ticket/license strings, logos/copyright and tiny footers. Rarity badges are not award quantities. Literal pool/currency/license tokens stay exact. No borrowed offer facts. Original language is authoritative; old proposed transcripts may be wrong.
4. For untranslated images, back up the current canonical output PNG BEFORE replacing it, at BACKUP ROOT + its full project-relative output_path. Never overwrite a prior backup. The newly created result JSON also needs a preimage before changing it: BACKUP ROOT/results/<resultfilename>.json if absent. Record backup paths and prior source/hash/history. Use the current image as an actual EDIT TARGET/reference for built-in image_gen.imagegen to replace Japanese lettering, preserving subject identities/sprites, artwork, complete outer frame, composition and colors as closely as native edits allow. Do not substitute another source version, overlay text, paint/clone, programmatically redraw or create fake generator output. Real native art/aspect deviations must be disclosed.
5. Save the actual native generated PNG at its existing Codex generated_images location; no duplicate source tree. Export the final actual English PNG at the SAME existing manifest intended_destination, width640 and proportional height. User task-specific rule overrides old fixed heights. Installed Pillow via py -3.10 may only proportionally Lanczos-resize and trim obvious blank EXTERIOR outside the complete frame. Do not crop meaningful frame/art/text, stretch, add bands or composite. No source/original/master/image-archive edits.
6. View each final saved PNG once to check the concrete translation just produced: all complete English, retained offer/reward facts, identities and full frame. At most2 targeted direct native lettering corrections for actual omissions, never moderation retries. Do not reopen accepted artwork or conduct unrelated checks. Record exact unresolved defects honestly if a true failure cannot be fixed.
7. Update ONLY your assigned canonical JSON: preserve job_id/original_source/binding/history/activation=false/reuse_translation_review=true; write status=ready only when truly prepared; translation_review_status='translated_prepared' or 'already_english_prepared', actual source/output dimensions, generated_source_path/tool for native edits (null/no generation for unchanged English), exact_english_text, translation_evidence, factual observations, remaining_defects and backup/hash provenance. The parent supplied placeholder is not a completed translation. No user_accepted/prepared_user_accepted statuses. Advance your progress immediately after EACH job with completed_ids, translated_ids, already_english_ids, attention_ids, blocked_ids, remaining_ids and exact counts. All groups must be disjoint, assigned union covered, translated+already-English=completed. A blocked job is NOT a completed English image. Checkpoint a tool-wide quota/auth/unavailable failure and stop honestly rather than fabricate outcomes; a safety block affects only that image and must not be bypassed.

Scope is EXACTLY your69 IDs. Do not modify another worker's files, shared terminology, old54 results, the12 explicit accepted images, reuse receipt, manifest, gallery, docs, tools/engine/game data/saves. Parent owns aggregation/gallery/handoff. No gameplay tests, APK/libgame builds, phone/ADB, integration, releases/uploads, installs/downloads over100MB, scratch/Temporary/worktrees, or secrets. Do not create redundant pictures/contact sheets or preemptively back up unchanged English PNGs. Keep working through ALL assigned images, not just first examples. Return real translated/already-English/attention/blocked/remaining counts and actual paths; launch/readiness claims are not images.
"""


def main():
    if RUN.exists():
        raise SystemExit('Reuse translation run already exists; resume its checkpoints.')
    receipt = json.loads((ROOT / 'Japan content/Season 5/recovery/banner-reuse-results.json').read_text(encoding='utf-8'))
    reuse = {r['job_id']: r for r in receipt['results']}
    jobs = {j['job_id']: j for j in json.loads((ROOT / 'Japan content/Season 5/recovery/banner-preparation.json').read_text(encoding='utf-8'))['jobs']}
    ids = PRIORITY + sorted(set(reuse) - set(PRIORITY))
    assert len(ids) == len(set(ids)) == 276 and set(ids) == set(reuse)
    approved = set(json.loads((GEN / 'event-user-acceptance.json').read_text(encoding='utf-8'))['accepted_job_ids'])
    approved.update(['summon/gacha_20250630_allNVplus_11ren_99', 'summon/gacha_20250630_allNV_NVplus1_11ren_99'])
    assert not set(ids) & approved
    for jid in ids:
        assert not (GEN / 'results' / (jid.replace('/', '__') + '.json')).exists(), jid
        assert (ROOT / jobs[jid]['canonical_source']['decoded_path']).is_file(), jid
        assert (ROOT / reuse[jid]['output_path']).is_file(), jid
    RUN.mkdir(parents=True)
    terms = {'policy':'Use exact full identity, preserve established English; missing variants are authored faithfully, never official by assumption.',
             'bindings':[{'japanese':'真・煉獄降臨','english':'True Purgatory Trial','source':'Japan content/Season 5/localization/events-rewards.en.json:4060-4082; preserve established family wording.'},
                         {'japanese':'恩寵','english':'Blessing','source':'Same existing Flame/Light trial bindings; apply complete exact subtitle faithfully.'},
                         {'japanese':'難易度','english':'Difficulty','source':'Standard game term; preserve actual printed550 on the two user-named originals.'},
                         {'japanese':'光耀のルシオ','english':'Lucio, Light of Brilliance','source':'Japan content/Season 5/localization/schedule-updates.en.json:30800-30824; do not invent Radiant Lucio.'},
                         {'japanese':'熱砂の激闘','english':'Fierce Battle in the Burning Sands','source':'Existing companion banner exact original title binding.'},
                         {'japanese':'1st Division Tactics - Defense II','english':'1st Division Tactics - Defense II','source':'Explicitly accepted English; do not rename.'}],
             'standard_terms':['Lapis','Vision Card','NV','NV+','EX Ability','Step-Up Summon','Pickup Summon','fragments']}
    (RUN / 'terminology.json').write_text(json.dumps(terms,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for jid in ids:
        job, old = jobs[jid], reuse[jid]
        record = {'job_id':jid,'status':'translation_pending','reuse_translation_review':True,
                  'translation_review_status':'not_reviewed','original_source':job['canonical_source']['decoded_path'],
                  'original_dimensions':job['original_dimensions'],'output_path':old['output_path'],
                  'output_dimensions':old['output_dimensions'],'generated_source_path':None,'generated_dimensions':None,
                  'exact_english_text':[],'translation_evidence':[],
                  'binding_status_preserved':job['binding_status'],
                  'inspection_observations':['User rejected automatic accepted-English classification and authorized complete English preparation of the reused group. Existing candidate is not proof of completed translation.'],
                  'remaining_defects':['Awaiting actual complete-English preparation; original archive reuse label is not language or approval evidence.'],
                  'historical_reuse_receipt':{'path':'Japan content/Season 5/recovery/banner-reuse-results.json','original_record':old},
                  'user_reported_untranslated':jid in PRIORITY,'activation':False,'user_acceptance':False}
        (GEN / 'results' / (jid.replace('/', '__') + '.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for index in range(4):
        selected = ids[index::4]
        assert len(selected) == 69
        assignment = RUN / f'worker-{index+1}.jobs.json'
        progress = RUN / f'worker-{index+1}.progress.json'
        assignment.write_text(json.dumps({'worker':index+1,'codex_session_id':SESSIONS[index], 'job_ids':selected,'counts_by_category':dict(Counter(jobs[j]['category'] for j in selected))},indent=2)+'\n',encoding='utf-8')
        progress.write_text(json.dumps({'worker':index+1,'status':'assigned_not_started','assigned_total':len(selected),'completed_ids':[],
                                       'translated_ids':[],'already_english_ids':[],'attention_ids':[],'blocked_ids':[],'remaining_ids':selected,'activation':False},indent=2)+'\n',encoding='utf-8')
        (RUN / f'worker-{index+1}.prompt.txt').write_text(PROMPT.format(assignment=assignment.as_posix(),progress=progress.as_posix()),encoding='utf-8')
        print(json.dumps({'worker':index+1,'assigned':len(selected),'session':SESSIONS[index],'priority_first':selected[0]}))
    print(json.dumps({'queued':len(ids),'by_category':dict(Counter(jobs[j]['category'] for j in ids)),'explicit_user_accepted_excluded':len(approved),'pending_is_not_translated':True}))


if __name__ == '__main__':
    main()
