"""Record exact crop/provenance checks and review sheets for the approved repair batch."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'Japan content/Season 5/recovery/generation/summon-padding-repair'
READY = {'cropped_exterior_padding', 'native_frame_repaired', 'already_no_exterior_padding'}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    scope = load(RUN / 'scope.json')
    jobs = scope['jobs']
    assert len(jobs) == scope['total'] == 110
    assert len({job['job_id'] for job in jobs}) == 110
    checks = []
    counts: Counter[str] = Counter()
    problems = []
    native_ids = []
    for job in jobs:
        jid = job['job_id']
        receipt_path = RUN / 'receipts' / (jid.replace('/', '__') + '.json')
        if not receipt_path.exists():
            counts['unprocessed'] += 1
            problems.append({'job_id': jid, 'error': 'Missing repair receipt'})
            continue
        receipt = load(receipt_path)
        current = ROOT / job['input_path']
        backup = ROOT / job['backup_image']
        prior = load(ROOT / job['backup_result'])
        record = load(ROOT / job['result_path'])
        status = receipt['repair_status']
        counts[status] += 1
        before = Image.open(backup).convert('RGBA')
        after = Image.open(current).convert('RGBA')
        result = {'job_id': jid, 'repair_status': status, 'output_dimensions': list(after.size)}
        errors = []
        if receipt['job_id'] != jid:
            errors.append('Receipt identity differs')
        if receipt.get('before_sha256') != sha(backup):
            errors.append('Before hash differs from preserved actual backup')
        if receipt.get('after_sha256') != sha(current):
            errors.append('After hash differs from actual current image')
        if list(after.size) != receipt.get('output_dimensions') or list(after.size) != record.get('output_dimensions'):
            errors.append('Declared dimensions differ from saved PNG')
        if after.width != 640:
            errors.append('Output is not width640')
        for field in ('job_id', 'original_source', 'exact_english_text', 'binding_status_preserved', 'activation'):
            if record.get(field) != prior.get(field):
                errors.append(f'Unrequested source/English/binding/activation change: {field}')
        if status == 'already_no_exterior_padding':
            result['unchanged_bytes_proven'] = sha(backup) == sha(current)
            if not result['unchanged_bytes_proven']:
                errors.append('Claimed unchanged image has different bytes')
        elif status == 'cropped_exterior_padding':
            box = receipt.get('crop_box')
            if not box or len(box) != 4 or not all(isinstance(n, int) for n in box):
                errors.append('Crop lacks four integer source coordinates')
            elif not (0 <= box[0] < box[2] <= before.width and 0 <= box[1] < box[3] <= before.height):
                errors.append('Crop exceeds saved input boundaries')
            else:
                expected = before.crop(box)
                result['proportional_resampling'] = expected.width != 640
                if expected.width != 640:
                    expected = expected.resize((640, round(expected.height * 640 / expected.width)), Image.Resampling.LANCZOS)
                # Some workers resize in the source mode before RGBA conversion.
                original_mode_expected = Image.open(backup).crop(box)
                if original_mode_expected.width != 640:
                    original_mode_expected = original_mode_expected.resize(
                        (640, round(original_mode_expected.height * 640 / original_mode_expected.width)),
                        Image.Resampling.LANCZOS,
                    )
                result['exact_crop_or_proportional_resize_proven'] = (
                    expected.size == after.size and expected.tobytes() == after.tobytes()
                ) or (
                    original_mode_expected.size == after.size
                    and original_mode_expected.convert('RGBA').tobytes() == after.tobytes()
                )
                if not result['exact_crop_or_proportional_resize_proven']:
                    errors.append('Saved pixels are not the declared backup crop/proportional resize')
        elif status == 'native_frame_repaired':
            native_ids.append(jid)
            source = receipt.get('generated_source_path')
            if not receipt.get('native_tool_used') or not source or not Path(source).is_file():
                errors.append('Native edit lacks real saved native source/tool provenance')
            else:
                result['native_source_exists'] = True
                result['native_source_dimensions'] = list(Image.open(source).size)
                result['native_source_sha256'] = sha(Path(source))
        else:
            errors.append('Worker did not finish this image formatting repair')
        if status in READY and receipt.get('remaining_padding_defects'):
            errors.append('Ready formatting status conflicts with remaining padding defects')
        if not record.get('formatting_ready') and status in READY:
            errors.append('Canonical record does not retain formatting-ready result')
        result['errors'] = errors
        if errors:
            problems.append({'job_id': jid, 'errors': errors})
        checks.append(result)
    report = {
        'scope': scope['scope'], 'expected': 110,
        'receipt_count': len(checks), 'counts': dict(counts),
        'programmatic_artifact_checks_passed': len(checks) == 110 and not problems,
        'checks': checks, 'problems': problems,
        'native_edited_job_ids': native_ids,
        'parent_visual_frame_review': 'Pending examination of the generated contact sheets/native outputs; programmatic checks do not judge frame or lettering quality.',
        'not_user_acceptance_or_integration': True,
    }
    (RUN / 'parent-artifact-checks.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if len(checks) == 110:
        font = ImageFont.load_default()
        sheets = RUN / 'review-sheets'
        sheets.mkdir(exist_ok=True)
        entries = []
        for number, job in enumerate(jobs, 1):
            im = Image.open(ROOT / job['input_path']).convert('RGBA')
            im.thumbnail((480, 320), Image.Resampling.LANCZOS)
            label = '\n'.join(textwrap.wrap(f'{number:03} {job["job_id"]}', width=73))
            label_height = max(32, len(label.splitlines()) * 14 + 8)
            entries.append((job, im, label, label_height))
        for page, start in enumerate(range(0, len(entries), 10), 1):
            chunk = entries[start:start + 10]
            row_heights = [max(item[1].height + item[3] + 14 for item in chunk[i:i + 2]) for i in range(0, len(chunk), 2)]
            canvas = Image.new('RGB', (1000, sum(row_heights)), (42, 42, 42))
            draw = ImageDraw.Draw(canvas)
            y = 0
            for row, height in enumerate(row_heights):
                for col, (_, im, label, label_height) in enumerate(chunk[row * 2:row * 2 + 2]):
                    x = col * 500 + 8
                    draw.multiline_text((x, y + 3), label, font=font, fill=(245, 245, 245), spacing=3)
                    canvas.paste(im, (x, y + label_height), im)
                y += height
            path = sheets / f'summon-frame-{page:02}.jpg'
            canvas.save(path, quality=95)
            print('REVIEW_SHEET', path.as_posix())
    print(json.dumps({'receipts': len(checks), 'expected': 110, 'counts': dict(counts), 'problem_count': len(problems)}, ensure_ascii=False))
    if problems or len(checks) != 110:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
