"""Collect currently flagged S5 banners for the user's manual review.
Move generated exports without changing bytes; link originals for ungenerated jobs.
"""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'Japan content/Season 5/localization/banner-images'
REVIEW = BASE / 'needs-rework'
GEN = ROOT / 'Japan content/Season 5/recovery/generation'
RECEIPT = GEN / 'rework-folder.json'
BACKUP = ROOT / 'backup/engine-snapshots/season5-banner-preparation/rework-folder/results'


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def main() -> None:
    if REVIEW.exists() or RECEIPT.exists():
        raise RuntimeError('Review collection already exists; do not overwrite or duplicate it.')
    entries = []
    seen = set()
    for worker in range(1, 5):
        progress = json.loads((GEN / 'workers' / f'worker-{worker}.progress.json').read_text(encoding='utf8'))
        for group in ('needs_attention_ids', 'blocked_ids'):
            for job_id in progress.get(group, []):
                if job_id in seen:
                    raise RuntimeError('Duplicate review owner: ' + job_id)
                seen.add(job_id)
                result_path = GEN / 'results' / (job_id.replace('/', '__') + '.json')
                raw_result = result_path.read_bytes()
                result = json.loads(raw_result.decode('utf8'))
                output = ROOT / (result.get('output_path') or relative(BASE / (job_id + '.png')))
                original = ROOT / result['original_source']
                if not original.is_file():
                    raise RuntimeError('Original image missing: ' + str(original))
                if output.is_file():
                    if not output.is_relative_to(BASE):
                        raise RuntimeError('Unexpected output outside banner folder: ' + str(output))
                    destination = REVIEW / Path(job_id + '.png')
                    kind = 'generated_rework'
                    digest = hashlib.sha256(output.read_bytes()).hexdigest()
                else:
                    subfolder = 'blocked-originals' if group == 'blocked_ids' else 'not-generated-originals'
                    destination = REVIEW / subfolder / Path(job_id + '.original-japanese.lnk')
                    kind = 'blocked_original_shortcut' if group == 'blocked_ids' else 'ungenerated_original_shortcut'
                    digest = None
                if destination.exists():
                    raise RuntimeError('Destination already exists: ' + str(destination))
                entries.append({
                    'job_id': job_id,
                    'worker': worker,
                    'status': result['status'],
                    'review_kind': kind,
                    'review_path': relative(destination),
                    'previous_output_path': relative(output) if output.is_file() else None,
                    'original_source': result['original_source'],
                    'original_source_absolute': str(original.resolve()),
                    'reasons': result.get('remaining_defects', []),
                    'observations': result.get('inspection_observations', []),
                    'result_path': relative(result_path),
                    'image_sha256': digest,
                    'result_sha256_before': hashlib.sha256(raw_result).hexdigest(),
                })
    REVIEW.mkdir(parents=True)
    receipt = {
        'scope': 'Current flagged-job snapshot for manual user review; no image edits, regeneration or quality promotion.',
        'review_directory': relative(REVIEW),
        'counts': dict(Counter(entry['review_kind'] for entry in entries)),
        'total_flagged_jobs': len(entries),
        'entries': entries,
        'collection_complete': False,
        'future_worker_outputs_not_automatically_collected': True,
    }
    RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    for entry in entries:
        destination = ROOT / entry['review_path']
        destination.parent.mkdir(parents=True, exist_ok=True)
        if entry['review_kind'] != 'generated_rework':
            continue
        source = ROOT / entry['previous_output_path']
        result_path = ROOT / entry['result_path']
        raw_result = result_path.read_bytes()
        if hashlib.sha256(raw_result).hexdigest() != entry['result_sha256_before']:
            raise RuntimeError('A worker changed this result during collection: ' + entry['job_id'])
        if hashlib.sha256(source.read_bytes()).hexdigest() != entry['image_sha256']:
            raise RuntimeError('A worker changed this image during collection: ' + entry['job_id'])
        backup = BACKUP / result_path.name
        backup.parent.mkdir(parents=True, exist_ok=True)
        if backup.exists():
            raise RuntimeError('Previous result backup already exists: ' + str(backup))
        shutil.copy2(result_path, backup)
        source.rename(destination)
        result = json.loads(raw_result.decode('utf8'))
        result['output_path'] = relative(destination)
        result['manual_review_directory'] = relative(REVIEW)
        result.setdefault('export_location_history', []).append({
            'from': entry['previous_output_path'],
            'to': relative(destination),
            'reason': 'User requested flagged/rework outputs gathered for manual inspection.',
            'image_bytes_unchanged': True,
            'previous_result_backup': relative(backup),
        })
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        assert hashlib.sha256(destination.read_bytes()).hexdigest() == entry['image_sha256']
        assert not source.exists()
        assert json.loads(result_path.read_text(encoding='utf8'))['output_path'] == relative(destination)
    # Windows shortcuts expose the actual originals without copying source assets.
    powershell = '''$ErrorActionPreference='Stop'; $root=$args[0]; $manifest=$args[1];
$d=Get-Content -LiteralPath $manifest -Raw -Encoding UTF8 | ConvertFrom-Json;
$w=New-Object -ComObject WScript.Shell;
foreach($entry in $d.entries) {
 if($entry.review_kind -eq 'generated_rework') { continue };
 $path=Join-Path $root $entry.review_path;
 $link=$w.CreateShortcut($path);
 $link.TargetPath=$entry.original_source_absolute;
 $link.WorkingDirectory=[System.IO.Path]::GetDirectoryName($entry.original_source_absolute);
 $link.Description='Original Japanese image only - no prepared English output. Status: '+$entry.status;
 $link.Save();
 if(-not (Test-Path -LiteralPath $path)) { throw 'Shortcut not created' };
 $readback=$w.CreateShortcut($path);
 if($readback.TargetPath -ne $entry.original_source_absolute) { throw 'Shortcut target mismatch' };
}
'''
    # Pass paths as literals because powershell -Command does not populate script $args reliably.
    escaped_root = str(ROOT).replace("'", "''")
    escaped_manifest = str(RECEIPT).replace("'", "''")
    powershell = powershell.replace('$root=$args[0]; $manifest=$args[1];', f"$root='{escaped_root}'; $manifest='{escaped_manifest}';")
    subprocess.run(['powershell.exe', '-NoProfile', '-Command', powershell], check=True, capture_output=True, text=True)
    columns = ['job_id', 'worker', 'status', 'review_kind', 'review_path', 'reported_problems', 'original_source']
    with (REVIEW / 'job-problems.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for entry in entries:
            row = {key: entry[key] for key in columns if key != 'reported_problems'}
            row['reported_problems'] = ' | '.join(entry['reasons']) or 'Earlier padding issue repaired; still awaiting final acceptance. See result observations.'
            writer.writerow(row)
    (REVIEW / 'READ ME.txt').write_text(
        'FLAGGED BANNERS FOR YOUR REVIEW\n\n'
        'event/ and summon/: generated images moved here unchanged, not copied.\n'
        'not-generated-originals/: shortcuts to the original Japanese images; no English output exists.\n'
        'blocked-originals/: original-image shortcuts for blocked generation; not retried.\n'
        'job-problems.csv: exact job names, saved statuses, locations and reported problems.\n\n'
        'Some padding issues were already cropped, but the old attention status is retained for your acceptance.\n'
        'No image was regenerated or changed by this collection. Original game resources remain in place.\n'
        'This folder contains the current flagged snapshot. The remaining running worker may flag more jobs later.\n', encoding='utf8')
    assert len(entries) == len(seen)
    assert all((ROOT / entry['review_path']).is_file() for entry in entries)
    assert sum(1 for _ in REVIEW.rglob('*.png')) == receipt['counts'].get('generated_rework', 0)
    assert sum(1 for _ in REVIEW.rglob('*.lnk')) == sum(value for key, value in receipt['counts'].items() if key != 'generated_rework')
    receipt['collection_complete'] = True
    RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({key: value for key, value in receipt.items() if key != 'entries'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
