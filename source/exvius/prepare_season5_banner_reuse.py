"""Prepare accepted English S5 banner exports; never regenerate lettering."""
from __future__ import annotations

from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'Japan content/Season 5/recovery/banner-preparation.json'
RECEIPT = ROOT / 'Japan content/Season 5/recovery/banner-reuse-results.json'


def main():
    if RECEIPT.exists():
        raise SystemExit('Reuse receipt already exists; inspect it rather than overwriting progress.')
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    jobs = [job for job in manifest['jobs'] if job['status'] == 'reuse']
    assert len({job['job_id'] for job in jobs}) == len(jobs)
    assert len({job['intended_destination'] for job in jobs}) == len(jobs)
    archives = {}
    results = []
    try:
        for job in jobs:
            source = job['accepted_existing_english_sources'][0]
            archive_path = ROOT / source['archive']
            if source['archive'] not in archives:
                archives[source['archive']] = zipfile.ZipFile(archive_path)
            raw = archives[source['archive']].read(source['member'])
            assert Path(source['member']).name == job['canonical_source']['member']
            with Image.open(BytesIO(raw)) as image:
                original_size = list(image.size)
                assert original_size == source['dimensions'], job['job_id']
                final_size = [640, round(image.height * 640 / image.width)]
                if image.width == 640:
                    exported = raw
                    action = 'accepted_english_bytes_preserved'
                else:
                    buffer = BytesIO()
                    image.resize(tuple(final_size), Image.Resampling.LANCZOS).save(buffer, format='PNG')
                    exported = buffer.getvalue()
                    action = 'accepted_english_proportional_resize'
            output = ROOT / job['intended_destination']
            assert output.is_relative_to(ROOT / 'Japan content/Season 5/localization/banner-images')
            if output.exists():
                if output.read_bytes() != exported:
                    raise RuntimeError(f'Refusing to overwrite existing different artwork: {output}')
                action += '_existing_identical_output_reused'
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(exported)
            with Image.open(output) as saved:
                assert list(saved.size) == final_size, job['job_id']
            results.append({
                'job_id': job['job_id'],
                'category': job['category'],
                'status': 'prepared_existing_english',
                'source': source,
                'output_path': job['intended_destination'],
                'source_dimensions': original_size,
                'output_dimensions': final_size,
                'action': action,
                'lettering_modified': False,
                'generation_performed': False,
                'binding_status_preserved': job['binding_status'],
                'activation': False,
            })
            if len(results) % 50 == 0:
                print(f'Prepared {len(results)}/{len(jobs)} accepted-English exports', flush=True)
    finally:
        for archive in archives.values():
            archive.close()
    receipt = {
        'schema_version': 1,
        'scope': 'Existing accepted English artwork only, from exact original-image ZIP members.',
        'manifest': MANIFEST.relative_to(ROOT).as_posix(),
        'status': 'prepared_inactive',
        'counts': dict(Counter(result['category'] for result in results)),
        'prepared_total': len(results),
        'policy': 'Width640 and proportional height; no new lettering, crop, pad, stretch, active integration or image generation.',
        'results': results,
    }
    RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'prepared_total': len(results), 'by_category': receipt['counts'], 'receipt': str(RECEIPT)}, indent=2))


if __name__ == '__main__':
    main()
