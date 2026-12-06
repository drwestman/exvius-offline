"""Build the local S5 before/after gallery; never change images or approvals."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
RECOVERY = ROOT / 'Japan content/Season 5/recovery'
OUTPUT = ROOT / 'Japan content/Season 5/localization/banner-review.html'
BACKUP = ROOT / 'backup/engine-snapshots/season5-banner-review-site'


def load(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def resolve(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def url(path: Path) -> str:
    # Relative links keep a directly opened file:// page independent of a server.
    return quote(os.path.relpath(path, OUTPUT.parent).replace('\\', '/'), safe='/.:')


def dimensions(path: Path) -> list[int]:
    with path.open('rb') as stream:
        header = stream.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'Expected existing PNG: {path}')
    return list(struct.unpack('>II', header[16:24]))


def collect() -> dict:
    manifest = load(RECOVERY / 'banner-preparation.json')
    jobs = manifest['jobs']
    reuse_receipt = load(RECOVERY / 'banner-reuse-results.json')
    reuse = {r['job_id']: r for r in reuse_receipt['results']}
    event_approval_path = RECOVERY / 'generation/event-user-acceptance.json'
    event_approved = set(load(event_approval_path)['accepted_job_ids'])
    latest = {r['job_id'] for r in load(RECOVERY / 'generation/remaining-54/parent-final-review.json')['records']}
    frozen_review_path = RECOVERY / 'generation/user-requested-133/review-decisions.json'
    frozen_review = {r['job_id']: r for r in load(frozen_review_path)['decisions']} if frozen_review_path.is_file() else {}
    entries = []
    for job in jobs:
        jid = job['job_id']
        result_path = RECOVERY / 'generation/results' / (jid.replace('/', '__') + '.json')
        if result_path.is_file():
            result = load(result_path)
            evidence_path = result_path
        elif jid in reuse:
            result = reuse[jid]
            evidence_path = RECOVERY / 'banner-reuse-results.json'
        elif job.get('generation_result'):
            evidence_path = resolve(job['generation_result'])
            result = load(evidence_path)
        else:
            raise ValueError(f'No result owner: {jid}')
        before = resolve(job['canonical_source']['decoded_path'])
        after = resolve(result.get('output_path') or job['intended_destination'])
        if not before.is_file() or not after.is_file():
            raise FileNotFoundError(f'Missing pair for {jid}: {before} / {after}')
        after_sha = hashlib.sha256(after.read_bytes()).hexdigest()
        resolution = result.get('current_artwork_resolution')
        if resolution and result.get('user_acceptance') is True:
            assert result['output_sha256'] == after_sha, f'Accepted output hash changed: {jid}'
        kind = 'none'
        reason = 'Prepared artwork; no explicit user approval recorded.'
        approval_evidence = evidence_path
        if jid in event_approved:
            kind = 'user'
            reason = 'Explicit user acceptance of this exact event artwork, recorded in the ten-image acceptance ledger.'
            approval_evidence = event_approval_path
        elif result.get('status') in {'user_accepted_as_is', 'prepared_user_accepted', 'padding_fixed_user_content_accepted', 'user_supplied_accepted_exterior_cleaned'} or result.get('user_artwork_acceptance', {}).get('status') == 'accepted_as_is':
            kind = 'user'
            reason = 'Explicit use-as-is / user-artwork acceptance recorded for this exact image.'
        elif result.get('user_supplied_padding_repair'):
            reason = 'User-supplied replacement with requested padding repair; the result records no separate final artwork approval.'
        elif job.get('status') == 'generated_current':
            reason = 'Parent-prepared image; agent visual acceptance is not user approval.'
        supplied = bool(result.get('user_supplied_padding_repair')) or result.get('status') == 'user_supplied_accepted_exterior_cleaned'
        previous_review = frozen_review.get(jid)
        superseded_review = previous_review if kind == 'user' and resolution and previous_review and previous_review['after_sha256'] == after_sha else None
        reuse_review = bool(result.get('reuse_translation_review'))
        needs_english = reuse_review and result.get('translation_review_status') not in {'translated_prepared', 'already_english_prepared'}
        if needs_english:
            reason = 'The old archive-reuse English/approval label was invalidated. Actual English preparation is pending; this current file is not claimed translated.'
        entries.append({
            'id': jid, 'category': job['category'], 'role': job['role'],
            'dates': job.get('filename_date_codes', []),
            'before': url(before), 'after': url(after),
            'afterLabel': 'CURRENT FILE · English preparation pending' if needs_english else 'AFTER · current English',
            'needsEnglish': needs_english, 'reuseReview': reuse_review,
            'translationState': result.get('translation_review_status', 'previously_prepared'),
            'beforePath': str(before.relative_to(ROOT)).replace('\\', '/'),
            'afterPath': str(after.relative_to(ROOT)).replace('\\', '/'),
            'beforeSize': dimensions(before), 'afterSize': dimensions(after),
            'afterSha256': after_sha,
            'supersededReview': superseded_review,
            'approvalKind': kind, 'approvalReason': reason,
            'approvalEvidence': url(approval_evidence),
            'resultEvidence': url(evidence_path), 'resultStatus': result.get('status', job['status']),
            'notes': [] if kind != 'none' else result.get('remaining_defects', []),
            'english': [] if supplied else result.get('exact_english_text', []),
            'textNote': 'The saved worker proposal is not a transcription of the user-supplied replacement.' if supplied else '',
            'latest54': jid in latest,
        })
    ids = [e['id'] for e in entries]
    assert len(ids) == len(set(ids)) == manifest['counts']['s5_ui_banner_jobs_in_this_bounded_inventory'] == 936
    assert len(event_approved) == 10 and event_approved <= set(ids)
    assert len(latest) == 54 and latest <= set(ids)
    counts = Counter(e['approvalKind'] for e in entries)
    return {'schemaVersion': 1, 'scope': '936 unique Season5 banner jobs in the bounded inventory; not an exhaustive historical-offer count.',
            'approvalPolicy': 'The276 archive-reuse acceptance labels were invalidated by user findings. Only actual explicit acceptance records remain accepted; worker readiness, agent checks and archive membership do not prove translation or approval.',
            'counts': {'all': len(entries), 'accepted': counts['user'] + counts['existing'], 'explicitUser': counts['user'], 'existingAccepted': counts['existing'], 'pending': counts['none'], 'latest54': len(latest), 'reuseReviewTotal': sum(e['reuseReview'] for e in entries), 'englishPreparationPending': sum(e['needsEnglish'] for e in entries), 'byCategory': dict(Counter(e['category'] for e in entries))},
            'entries': entries}


PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Season 5 · Banner review</title>
<meta name="color-scheme" content="dark light">
<style>
:root{--bg:#141516;--panel:#1d1f21;--ink:#f1f0eb;--muted:#a9adb0;--line:#383c40;--gold:#d8ba75;--green:#8ed5ac;--amber:#ebc77a;--red:#f09c96;--button:#282c2f;font-family:"Segoe UI",Tahoma,sans-serif;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-size:14px;line-height:1.5}button,input,select,textarea{font:inherit;color:inherit}button,select,.file-button{min-height:38px;padding:7px 12px;border:1px solid var(--line);border-radius:5px;background:var(--button);cursor:pointer}button:hover,.file-button:hover{border-color:var(--gold)}button:disabled{opacity:.48;cursor:default}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible,a:focus-visible{outline:2px solid var(--gold);outline-offset:3px}a{color:var(--gold);text-underline-offset:3px}.top{position:sticky;top:0;z-index:5;padding:16px 24px 12px;background:var(--bg);border-bottom:1px solid var(--line)}.title-row,.row,.filters,.paging,.actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.title-row{justify-content:space-between}.eyebrow{color:var(--gold);font-size:11px;letter-spacing:.14em;text-transform:uppercase}h1{font-size:23px;line-height:1.2;margin:3px 0 6px;font-weight:600}.sub{color:var(--muted);margin:0;font-size:12px}.filters{margin-top:13px}input[type=search]{min-width:220px;flex:1;min-height:40px;border:1px solid var(--line);border-radius:5px;background:var(--panel);padding:8px 12px}.tabs{display:flex;gap:5px}.tabs button[aria-pressed=true]{background:var(--gold);border-color:var(--gold);color:#171819}.tabs .count{margin-left:7px;font-variant-numeric:tabular-nums}.label{color:var(--muted);font-size:12px}.check{display:flex;gap:6px;align-items:center;cursor:pointer}.statusline{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:10px;color:var(--muted);font-size:12px}#message{color:var(--amber)}main{padding:0 24px 24px}.banner{padding:20px 0;border-bottom:1px solid var(--line);scroll-margin-top:190px}.banner-head{display:flex;gap:12px;justify-content:space-between;align-items:flex-start;margin-bottom:10px}.identity{min-width:0}h2{font:13px/1.5 Consolas,"Cascadia Code",monospace;overflow-wrap:anywhere;margin:0 0 4px}.meta{font-size:12px;color:var(--muted)}.badge{display:inline-block;font-size:11px;border:1px solid var(--line);border-radius:4px;padding:2px 7px;white-space:nowrap}.badge.accepted{color:var(--green)}.badge.pending{color:var(--amber)}.badge.changes{color:var(--red)}.pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:start}figure{margin:0;min-width:0}figcaption{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:12px;color:var(--muted);margin-bottom:6px}.image-well{min-height:70px;padding:8px;background:repeating-conic-gradient(#242627 0% 25%,#202223 0% 50%) 0/16px 16px;border:1px solid var(--line);overflow:auto}.image-well img{display:block;width:100%;max-width:640px;height:auto;cursor:zoom-in}.image-well img.failed{min-height:80px;max-height:150px;object-fit:contain}.missing{color:var(--red);font-size:12px}.actions{margin-top:12px}.approve{color:var(--green)}.request{color:var(--red)}details{margin-top:10px;font-size:12px;color:var(--muted)}summary{cursor:pointer;min-height:30px}details ul{margin:7px 0;padding-left:20px}details p{margin:6px 0;overflow-wrap:anywhere}.transcript{white-space:pre-wrap;line-height:1.65;color:var(--ink);font-size:12px;margin-top:8px}textarea{display:block;width:100%;max-width:900px;min-height:56px;background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:8px;margin-top:7px;resize:vertical}.paging{justify-content:space-between;padding:18px 0}.empty{padding:60px 0;color:var(--muted)}.file-button input{display:none}.help{padding:16px 24px;color:var(--muted);font-size:12px;border-bottom:1px solid var(--line)}.help summary{min-height:24px}.help p{max-width:1100px}dialog{color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:6px;width:calc(100vw - 28px);max-width:none;max-height:94vh;padding:16px}dialog::backdrop{background:#000b}.dialog-head{display:flex;gap:12px;align-items:center;justify-content:space-between;margin-bottom:12px}.dialog-head h2{font-size:14px}.dialog-tools{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:12px}.zoom-scroll{overflow:auto;max-height:65vh}.zoom-scroll.native .pair{grid-template-columns:max-content max-content}.zoom-scroll.native figure{width:max-content}.zoom-scroll.native img{max-width:none;width:auto}.zoom-scroll .image-well{overflow:visible}.zoom-scroll img{cursor:default}.zoom-scroll:not(.native) img{max-width:none}#zoom{width:150px}.local{color:var(--gold)}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
@media(max-width:700px){.top{position:static;padding:14px 12px}main{padding:0 12px 16px}.pair{grid-template-columns:1fr}.title-row{align-items:flex-start}.banner-head{flex-direction:column;gap:6px}.tabs{flex-wrap:wrap}.help{padding:12px}h1{font-size:21px}.dialog-head{align-items:flex-start}button,select,.file-button{min-height:44px}.zoom-scroll.native .pair{grid-template-columns:max-content}.filters input{width:100%;flex-basis:100%}}
@media(prefers-color-scheme:light){:root{--bg:#f5f4ef;--panel:#fff;--ink:#202327;--muted:#5b6268;--line:#c7cace;--gold:#785616;--green:#17613a;--amber:#805b13;--red:#a32d2a;--button:#fff;color-scheme:light}.tabs button[aria-pressed=true]{color:#fff}.image-well{background:repeating-conic-gradient(#e2e2de 0% 25%,#d5d5d1 0% 50%) 0/16px 16px}}
</style></head><body>
<header class="top"><div class="title-row"><div><div class="eyebrow">Local artwork review · no game changes</div><h1>Season 5 — before &amp; after</h1><p class="sub" id="inventory"></p></div><div class="row"><button id="export" disabled>Export my review</button><label class="file-button">Import review<input id="import" type="file" accept="application/json,.json"></label></div></div>
<div class="filters"><nav class="tabs" aria-label="Approval filter"><button data-status="all" aria-pressed="true">All <span class="count" id="count-all"></span></button><button data-status="pending" aria-pressed="false">Pending approval <span class="count" id="count-pending"></span></button><button data-status="accepted" aria-pressed="false">Accepted <span class="count" id="count-accepted"></span></button><button data-status="changes" aria-pressed="false">Changes requested <span class="count" id="count-changes"></span></button></nav>
<input id="search" type="search" placeholder="Search filename, unit, date or English text…" aria-label="Search banners"><select id="category" aria-label="Banner category"><option value="all">Events + summons</option><option value="event">Events only</option><option value="summon">Summons only</option></select><label class="check"><input type="checkbox" id="latest">Latest 54</label><select id="page-size" aria-label="Images per page"><option>12</option><option>24</option><option>48</option><option>96</option></select></div>
<div class="statusline"><span id="results" role="status"></span><span id="message" role="status"></span></div></header>
<details class="help"><summary>Approval records, local decisions and original-image sources</summary><p>Left: the exact original Japanese image. Right: the current output file, including files moved into the review folder. If it is still awaiting English preparation, the caption says so; its existence is not proof of translation. Images are linked in place; this gallery copies or modifies none. Transparent areas use a checkerboard. Click either image for a larger comparison.</p><p>The276 archive-reuse “accepted English” labels were wrong and have been invalidated following your untranslated-image findings. Only explicit per-image user approvals are accepted in project records; the current counts are shown above. Current English-preparation status is shown in the inventory above; completed English still awaits your approval unless explicitly accepted. Worker “ready”, agent checks, archive membership and formatting fixes are <strong>not</strong> user approval. Dates are filename codes, not proof of historical occurrence dates.</p><p>Approve / Needs changes / notes are saved only in this browser for this exact current-image SHA256. They do not rewrite project approval records or change artwork. Use <strong>Export my review</strong> and send the JSON back to apply your decisions later. Import restores only decisions whose exact job ID and image hash still match. An exact old review superseded by your later recorded acceptance is ignored; new local review decisions still work. The HTML and translation status are snapshots of the last gallery rebuild.</p></details>
<main><div class="paging" id="paging-top"></div><section id="cards" aria-label="Before and after comparisons"></section><div class="paging" id="paging-bottom"></div></main>
<dialog id="viewer"><div class="dialog-head"><h2 id="viewer-title"></h2><button id="close-viewer" aria-label="Close comparison">Close ×</button></div><div class="dialog-tools"><button id="previous-image">← Previous</button><button id="next-image">Next →</button><label class="check"><input type="checkbox" id="native-size">Actual pixels</label><label>Zoom <input type="range" id="zoom" min="100" max="300" step="25" value="100"></label><span id="zoom-label">100%</span><button class="approve" id="viewer-approve">Approve locally</button><button class="request" id="viewer-changes">Needs changes</button><span id="viewer-state"></span></div><div class="zoom-scroll" id="zoom-scroll"><div id="viewer-pair" class="pair"></div></div></dialog>
<script type="application/json" id="banner-data">__DATA__</script>
<script>
'use strict';
const DATA=JSON.parse(document.getElementById('banner-data').textContent);
const entries=DATA.entries, byId=new Map(entries.map(e=>[e.id,e]));
const testMode=new URLSearchParams(location.search).has('test');
const storageKey='season5-banner-review-v1'+(testMode?'-test':'');
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let decisions={},status='all',category='all',search='',latest=false,page=1,pageSize=12,filtered=[],currentId=null;
let storageOK=true;
function decisionKey(e){return e.id+'@'+e.afterSha256;}
function supersededDecision(d,e){const old=e?.supersededReview;return old&&d?.job_id===old.job_id&&d.after_sha256===old.after_sha256&&d.decision===old.decision&&d.note===old.note&&d.reviewed_at===old.reviewed_at;}
function validDecision(d,e){return d&&e&&d.job_id===e.id&&d.after_sha256===e.afterSha256&&['approved','changes','note'].includes(d.decision)&&typeof d.note==='string'&&!supersededDecision(d,e);}
try{const raw=JSON.parse(localStorage.getItem(storageKey)||'{}');if(raw&&typeof raw==='object')for(const [key,d]of Object.entries(raw)){const e=byId.get(d?.job_id);if(validDecision(d,e)&&key===decisionKey(e))decisions[key]=d;}}catch(err){storageOK=false;}
function local(e){return decisions[decisionKey(e)];}
function state(e){const d=local(e);return d?.decision==='changes'?'changes':d?.decision==='approved'?'accepted':e.approvalKind!=='none'?'accepted':'pending';}
function label(e){const d=local(e);if(d?.decision==='changes')return'Changes requested · local';if(d?.decision==='approved')return'Approved · local';if(e.approvalKind==='user')return'Accepted · user record';if(e.approvalKind==='existing')return'Accepted · existing English';if(e.needsEnglish)return'English preparation pending';return'Pending your approval';}
function save(){try{localStorage.setItem(storageKey,JSON.stringify(decisions));storageOK=true;}catch(err){storageOK=false;}updateMessage();}
function updateMessage(){const n=Object.keys(decisions).length;$('export').disabled=n===0;$('message').textContent=(testMode?'TEST MODE · ':'')+(storageOK?(n?n+' local review record'+(n===1?'':'s')+' · export to keep/apply':'No local decisions yet · project records unchanged'):'Browser storage unavailable · export your review before closing');}
function mark(id,value){const e=byId.get(id),key=decisionKey(e),old=local(e);decisions[key]={job_id:e.id,after_sha256:e.afterSha256,decision:value,note:old?.note||'',reviewed_at:new Date().toISOString()};save();render();if(currentId)updateViewerState();}
function note(id,value){const e=byId.get(id),old=local(e),key=decisionKey(e);if(!value&&!old)return;if(!value&&old?.decision==='note'){delete decisions[key];}else{decisions[key]={job_id:id,after_sha256:e.afterSha256,decision:old?.decision||'note',note:value,reviewed_at:new Date().toISOString()};}save();}
function undo(id){delete decisions[decisionKey(byId.get(id))];save();render();if(currentId)updateViewerState();}
function imageFigure(e,before){const source=before?e.before:e.after,size=before?e.beforeSize:e.afterSize;return`<figure><figcaption><span>${esc(before?'BEFORE · Japanese original':e.afterLabel)} · ${size[0]} × ${size[1]}</span><a href="${esc(source)}" target="_blank" rel="noopener">Open image ↗</a></figcaption><div class="image-well"><img loading="lazy" decoding="async" src="${esc(source)}" alt="${esc(before?'Japanese original':e.afterLabel)}: ${esc(e.id)}" data-open="${esc(e.id)}" data-side="${before?'before':'after'}"></div></figure>`;}
function card(e){const d=local(e),s=state(e);return`<article class="banner" data-id="${esc(e.id)}"><div class="banner-head"><div class="identity"><h2>${esc(e.id)}</h2><div class="meta">${esc(e.category.toUpperCase())} · ${esc(e.role.replaceAll('_',' '))} ${e.dates.length?'· filename date '+esc(e.dates.join(', ')):''} ${e.latest54?'· latest 54':''}</div></div><span class="badge ${s}">${esc(label(e))}</span></div><div class="pair">${imageFigure(e,true)}${imageFigure(e,false)}</div><div class="actions"><button class="approve" data-mark="approved" data-id="${esc(e.id)}" ${(s==='accepted'&&d?.decision!=='changes')?'disabled':''}>${s==='accepted'?'Approved':'Approve locally'}</button><button class="request" data-mark="changes" data-id="${esc(e.id)}">Needs changes</button><button data-view="${esc(e.id)}">Enlarge comparison</button>${d?`<button data-undo="${esc(e.id)}">Undo local decision</button>`:''}</div><details><summary>Notes, source paths &amp; approval evidence${e.notes.length?' · saved preparation notes':''}</summary><p>${esc(e.approvalReason)} <a href="${esc(e.approvalEvidence)}" target="_blank" rel="noopener">Approval source</a> · <a href="${esc(e.resultEvidence)}" target="_blank" rel="noopener">Preparation result</a></p><p>Saved preparation status: ${esc(e.resultStatus)}. This is not an approval decision.</p>${e.notes.length?`<p>Saved preparation notes (not a new rejection or audit):</p><ul>${e.notes.map(n=>`<li>${esc(n)}</li>`).join('')}</ul>`:''}<p>Original: ${esc(e.beforePath)}<br>English: ${esc(e.afterPath)}<br>English SHA256: ${esc(e.afterSha256)}</p>${e.english.length?`<details><summary>Recorded English copy</summary><div class="transcript">${esc(e.english.join('\n'))}</div></details>`:''}${e.textNote?`<p>${esc(e.textNote)}</p>`:''}<label class="label">Your review note (browser-local)<textarea data-note="${esc(e.id)}" placeholder="Describe what should change…">${esc(d?.note||'')}</textarea></label></details></article>`;}
function updateCounts(){const counts={all:entries.length,pending:0,accepted:0,changes:0};for(const e of entries)counts[state(e)]++;for(const[k,v]of Object.entries(counts))$('count-'+k).textContent=v;}
function pageControls(target,pages){$(target).innerHTML=`<div class="row"><button data-page="${page-1}" ${page<=1?'disabled':''}>← Previous page</button><span>Page ${page} / ${pages}</span><button data-page="${page+1}" ${page>=pages?'disabled':''}>Next page →</button></div><span class="label">${filtered.length} matching banner${filtered.length===1?'':'s'} · images linked, not copied</span>`;}
function render(){updateCounts();const terms=search.toLowerCase().trim().split(/\s+/).filter(Boolean);filtered=entries.filter(e=>(status==='all'||state(e)===status)&&(category==='all'||e.category===category)&&(!latest||e.latest54)&&terms.every(term=>e.searchText.includes(term)));const pages=Math.max(1,Math.ceil(filtered.length/pageSize));page=Math.min(Math.max(page,1),pages);const start=(page-1)*pageSize;$('cards').innerHTML=filtered.length?filtered.slice(start,start+pageSize).map(card).join(''):'<div class="empty">No banners match these filters.</div>';$('results').textContent=filtered.length?`Showing ${start+1}–${Math.min(start+pageSize,filtered.length)} of ${filtered.length} matching · ${entries.length} total`:`0 matching · ${entries.length} total`;pageControls('paging-top',pages);pageControls('paging-bottom',pages);for(const b of document.querySelectorAll('[data-status]'))b.setAttribute('aria-pressed',String(b.dataset.status===status));}
function updateViewerState(){const e=byId.get(currentId);$('viewer-state').textContent=label(e);$('viewer-approve').disabled=state(e)==='accepted';}
function applyZoom(){const native=$('native-size').checked,scale=Number($('zoom').value)/100;const area=$('zoom-scroll');area.classList.toggle('native',native);$('zoom-label').textContent=Math.round(scale*100)+'%';$('zoom').disabled=!native;for(const img of $('viewer-pair').querySelectorAll('img')){const e=byId.get(currentId),size=img.dataset.side==='before'?e.beforeSize:e.afterSize;img.style.width=native?Math.round(size[0]*scale)+'px':'';}}
function view(id){currentId=id;const e=byId.get(id);$('viewer-title').textContent=e.id;$('viewer-pair').innerHTML=imageFigure(e,true)+imageFigure(e,false);for(const img of $('viewer-pair').querySelectorAll('img'))img.loading='eager';updateViewerState();applyZoom();if(!$('viewer').open)$('viewer').showModal();}
function step(direction){if(!filtered.length)return;let i=filtered.findIndex(e=>e.id===currentId);i=i<0?0:Math.min(Math.max(i+direction,0),filtered.length-1);view(filtered[i].id);}
for(const e of entries)e.searchText=[e.id,e.role,...e.dates,...e.english,...e.notes].join(' ').toLowerCase();
document.addEventListener('click',event=>{const b=event.target.closest('button');if(b?.dataset.status){status=b.dataset.status;page=1;render();}else if(b?.dataset.page){page=Number(b.dataset.page);render();window.scrollTo({top:0,behavior:'instant'});}else if(b?.dataset.mark){mark(b.dataset.id,b.dataset.mark);}else if(b?.dataset.undo){undo(b.dataset.undo);}else if(b?.dataset.view){view(b.dataset.view);}else if(event.target.matches('img[data-open]')&&!$('viewer').open){view(event.target.dataset.open);}});
document.addEventListener('change',event=>{if(event.target.dataset.note)note(event.target.dataset.note,event.target.value);});
document.addEventListener('error',event=>{if(event.target.tagName==='IMG'){event.target.classList.add('failed');const p=document.createElement('p');p.className='missing';p.textContent='Image could not load in this browser. Use Open image or check the recorded local path.';event.target.parentNode.append(p);}},true);
let timer;$('search').addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(()=>{search=$('search').value;page=1;render();},130);});
$('category').addEventListener('change',()=>{category=$('category').value;page=1;render();});$('latest').addEventListener('change',()=>{latest=$('latest').checked;page=1;render();});$('page-size').addEventListener('change',()=>{pageSize=Number($('page-size').value);page=1;render();});
$('close-viewer').onclick=()=>{$('viewer').close();currentId=null;};$('viewer').addEventListener('close',()=>{currentId=null;});$('previous-image').onclick=()=>step(-1);$('next-image').onclick=()=>step(1);$('native-size').onchange=applyZoom;$('zoom').oninput=applyZoom;$('viewer-approve').onclick=()=>mark(currentId,'approved');$('viewer-changes').onclick=()=>mark(currentId,'changes');
document.addEventListener('keydown',event=>{if($('viewer').open&&!event.target.matches('input,textarea,select')){if(event.key==='ArrowRight'){event.preventDefault();step(1);}if(event.key==='ArrowLeft'){event.preventDefault();step(-1);}}});
function exportPayload(){return{schema_version:1,review_type:'season5_banner_artwork_decisions',exported_at:new Date().toISOString(),scope:DATA.scope,canonical_records_modified:false,decisions:Object.values(decisions)};}
$('export').onclick=()=>{const payload=exportPayload();if(testMode){window.__testExport=payload;return;}const blob=new Blob([JSON.stringify(payload,null,2)+'\n'],{type:'application/json'}),href=URL.createObjectURL(blob),a=document.createElement('a');a.href=href;a.download='season5-banner-review-decisions.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(href),1000);};
$('import').addEventListener('change',async()=>{const file=$('import').files[0];if(!file)return;try{const payload=JSON.parse(await file.text());if(payload.schema_version!==1||payload.review_type!=='season5_banner_artwork_decisions'||!Array.isArray(payload.decisions))throw Error('Not a Season5 review export');const candidate={...decisions};let count=0;for(const d of payload.decisions){const e=byId.get(d.job_id);if(!validDecision(d,e))throw Error('Unknown job, changed image, or invalid decision: '+String(d.job_id));candidate[decisionKey(e)]=d;count++;}decisions=candidate;save();render();$('message').textContent=`Imported ${count} matching local review records. Project files unchanged.`;}catch(err){$('message').textContent='Import not applied: '+err.message;}finally{$('import').value='';}});
$('inventory').textContent=`${DATA.counts.all} source/current pairs · ${DATA.counts.accepted} recorded accepted · ${DATA.counts.pending} pending your approval · ${DATA.counts.englishPreparationPending} awaiting English preparation`;
updateMessage();render();
</script></body></html>'''


def main() -> None:
    data = collect()
    # Escaping '<' prevents source strings from ending the JSON script element.
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    html = PAGE.replace('__DATA__', payload)
    if OUTPUT.exists():
        previous = BACKUP / ('banner-review-' + hashlib.sha256(OUTPUT.read_bytes()).hexdigest()[:16] + '.html')
        previous.parent.mkdir(parents=True, exist_ok=True)
        if not previous.exists():
            shutil.copy2(OUTPUT, previous)
        elif previous.read_bytes() != OUTPUT.read_bytes():
            raise FileExistsError(f'Backup identity mismatch: {previous}')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html, encoding='utf-8')
    print(json.dumps({'html': str(OUTPUT), 'counts': data['counts'], 'image_copies_created': 0,
                      'image_or_approval_records_modified': False}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
