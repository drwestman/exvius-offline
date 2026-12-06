"""Recover existing S5 artwork references, without copying or changing assets.

Date-code associations are candidates, never proof of a historical offer identity.
Exact F_BANNER_MST image links are kept separate from candidate inventory links.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[2]
DUMP = ROOT / 'Data dump/FFBE JP EOS Archive/FFBE JP Complete Recovery - Multipart RAR'
TARGET = ROOT / 'Japan content/Season 5/recovery/artwork.json'
DATE = re.compile(r'(?<!\d)(20\d{6})(?!\d)')


def read_csv(relative):
    with (ROOT / relative).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def dimensions(path):
    with path.open('rb') as stream:
        header = stream.read(24)
        if header.startswith(b'\x89PNG\r\n\x1a\n'):
            return list(struct.unpack('>II', header[16:24]))
        if header[:2] != b'\xff\xd8':
            return None
        stream.seek(2)
        while True:
            marker = stream.read(1)
            if not marker:
                return None
            if marker != b'\xff':
                continue
            while marker == b'\xff':
                marker = stream.read(1)
            code = marker[0]
            if code in (0xd8, 0xd9):
                continue
            size = struct.unpack('>H', stream.read(2))[0]
            if code in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
                payload = stream.read(5)
                height, width = struct.unpack('>HH', payload[1:5])
                return [width, height]
            stream.seek(size - 2, 1)


def native_rows(table):
    with (DUMP / 'Master Tables' / (table + '.ndjson')).open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main():
    if TARGET.exists():
        raise SystemExit('Refusing to overwrite the canonical record; read, back up and patch it instead.')
    filenames = defaultdict(list)
    images = []
    for directory in sorted((DUMP / 'Decoded Assets').iterdir()):
        if not directory.is_dir() or not directory.name.startswith(('banner', 'gacha')):
            continue
        for path in sorted(directory.iterdir()):
            if path.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
                continue
            filenames[path.name].append(path)
            codes = DATE.findall(path.name)
            if not any('20241022' <= code <= '20251031' for code in codes):
                continue
            images.append({
                'path': path.relative_to(ROOT).as_posix(),
                'archive': directory.name,
                'member': path.name,
                'filename_date_codes': codes,
                'size': list(dimensions(path) or []),
                'identity_status': 'owned_original_image; date codes are not asserted release dates',
                'english_lettering_status': 'not edited or generated',
            })
    image_lookup = {row['path']: row for row in images}
    links = []
    for row in native_rows('F_BANNER_MST'):
        name = row.get('6Dgaqir0', '')
        for path in filenames.get(name, []):
            relative = path.relative_to(ROOT).as_posix()
            if relative not in image_lookup:
                continue
            links.append({
                'source_table': 'F_BANNER_MST',
                'source_id': row['fSxqkF10'],
                'native_caption': row['G4L0YIB2'],
                'image_field': '6Dgaqir0',
                'image_path': relative,
                'raw_action_type': row.get('w2A76noc'),
                'raw_action_argument': row.get('1X65WPLU'),
                'raw_open_mode': row.get('rUP3Gix0'),
                'evidence': 'Exact native filename field equals the existing original decoded member basename.',
                'limit': 'No assertion that the action argument is a summon/dungeon ID without reading its consumer.',
            })
    by_date = defaultdict(list)
    for row in images:
        for code in row['filename_date_codes']:
            by_date[code].append(row['path'])
    waves = read_csv('Japan content/Banners/banners.csv')
    wave_records = []
    for wave in waves:
        code = wave['start_date_jst'].replace('-', '')
        paths = by_date.get(code, [])
        wave_records.append({
            'wave_id': wave['wave_id'],
            'release_date_from_inventory': wave['start_date_jst'],
            'featured_unit_names_from_inventory': wave['featured_unit_reference_names'],
            'source_unit_ids': wave['source_unit_ids'].split(';'),
            'same_date_code_image_candidates': paths,
            'status': 'candidates_require_identity_binding' if paths else 'no_exact_filename_date_hit; not proof of absent artwork',
        })
    event_records = []
    for event in read_csv('Japan content/Events/events.csv'):
        names = [s.strip() for s in event['jp_names'].split(';') if len(s.strip()) >= 3]
        matches = [r['source_id'] for r in links if any(n in r['native_caption'] for n in names)]
        event_records.append({
            'entry_id': event['entry_id'],
            'title': event['title'],
            'release_date_from_inventory': event['date_jst'],
            'native_dungeon_ids_from_inventory': [s for s in event['jp_dungeon_ids'].split(';') if s],
            'native_caption_match_banner_row_ids': sorted(set(matches), key=int),
            'status': 'native_caption_candidates; verify occurrence and banner action' if matches else 'unbound; owned corpus not excluded',
        })
    offers = read_csv('Japan content/Banners/offers.csv')
    offer_records = []
    for offer in offers:
        start = offer['start_date_jst']
        code = start.replace('-', '') if re.fullmatch(r'\d{4}-\d{2}-\d{2}', start) else None
        offer_records.append({
            'offer_id': offer['offer_id'],
            'row_type': offer['row_type'],
            'title': offer['name'],
            'exact_start_date_from_inventory': start if code else None,
            'same_date_code_image_candidates': by_date.get(code, []) if code else [],
            'status': 'research_task_not_a_proven_offer' if offer['row_type'] == 'discovery_task' else 'date_candidates_not_full_offer_binding',
        })
    observed = {
        'offer_identity': 'Seven-step Fina summon associated with the 2025-06-30 release wave; original image text names 絆を紡ぐ光フィーナ.',
        'step_matrix_image': 'Data dump/FFBE JP EOS Archive/FFBE JP Complete Recovery - Multipart RAR/Decoded Assets/gacha6.cpk/gacha_20250630_7stepup1_01.png',
        'top_image': 'Data dump/FFBE JP EOS Archive/FFBE JP Complete Recovery - Multipart RAR/Decoded Assets/gacha6.cpk/gacha_20250630_7stepup1_top.png',
        'inspection': 'Parent directly viewed both original decoded images; no generated replacement or OCR-only inference.',
        'explicit_text': [
            '1周限定', '7ステップアップ 11連召喚', 'STEP1: ×2500で11連召喚 NV1体確定',
            'STEP2: ×3000で11連召喚 NV2体確定', 'STEP3: NV3体確定', 'STEP4: 無料で11連召喚',
            'STEP5,6,7: 厳選NV50体から1体確定', 'STEP5: 欠片×20', 'STEP7: 欠片×30',
            'STEP6,7: 絆を紡ぐ光フィーナ 出現率10%', '登場NV150体',
        ],
        'limits': [
            'Only step 1 and 2 prices, plus the free fourth step, are visible in these panels.',
            'The STEP5 footnote says no individual featured Fina pickup in that guaranteed slot; it does not prove exclusion from its pool. See summons.json for the exact quote and contract evidence.',
            'The images do not enumerate all 150 normal-pool identities, the curated 50 identities or all slot weights.',
            'Original sizes are evidence assets, not compliant finished Global list/detail banners.',
        ],
    }
    assert len(wave_records) == 26 and len(event_records) == 84 and len(offer_records) == 80
    assert len({r['wave_id'] for r in wave_records}) == 26
    assert len({r['entry_id'] for r in event_records}) == 84
    assert len({r['offer_id'] for r in offer_records}) == 80
    counts = {
        'owned_period_filename_images': len(images),
        'exact_native_banner_to_image_links': len(links),
        'native_banner_ids_linked': len({r['source_id'] for r in links}),
        'waves_recorded': len(wave_records),
        'waves_with_date_code_candidates': sum(bool(r['same_date_code_image_candidates']) for r in wave_records),
        'events_recorded': len(event_records),
        'events_with_native_caption_candidates': sum(bool(r['native_caption_match_banner_row_ids']) for r in event_records),
        'offer_ledger_rows_recorded': len(offer_records),
        'dimensions': {f'{w}x{h}': n for (w, h), n in Counter(tuple(r['size']) for r in images if len(r['size']) == 2).items()},
    }
    document = {
        'schema_version': 1,
        'status': 'source_recovery_only; no active files or original images changed',
        'scope': 'Existing final-JP-year/Season5 event and summon artwork. Preserve prepared English.',
        'native_binding_proof': 'F_BANNER_MST.6Dgaqir0 exact basename lookup, with original native row IDs and image paths.',
        'candidate_warning': 'Filename dates, caption substrings and matching periods are discovery leads, not accepted offer/event identity joins.',
        'locked_output_sizes': {'summon_list': [640, 160], 'summon_detail': [640, 392], 'vortex_event': [640, 240]},
        'counts': counts,
        'images': images,
        'native_banner_links': links,
        'wave_candidates': wave_records,
        'event_candidates': event_records,
        'offer_candidates': offer_records,
        'visually_attested_contract_source': observed,
        'remaining': ['Resolve exact occurrence and offer bindings beyond the explicit native image links.', 'Prepare English image lettering only where Japanese remains.', 'Regenerate noncompliant UI banners with the approved image-generation workflow, preserving original reference art.', 'Do not infer historical pools, costs or rates from a visual template.'],
    }
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(counts, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
