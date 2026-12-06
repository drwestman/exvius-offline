"""Read-only structural/source checks for pending S5 English sources.

This checks source identity, coverage and structural tokens. It does not certify
translation quality, native rendering, implementation or phone gameplay.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import re
import sys
import unicodedata
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / 'Japan content/Season 5/localization'
DUMP = ROOT / 'Data dump/FFBE JP EOS Archive/FFBE JP Complete Recovery - Multipart RAR/Master Tables'
JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff]')
TAG = re.compile(r'<[^>]*>')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def skill_fields(document):
    for entry in document['entries']:
        original = entry.get('original', entry.get('source'))
        english = entry['english']
        bindings = entry.get('bindings') or [entry]
        for binding in bindings:
            yield {
                'table': binding.get('source_table', binding.get('table')),
                'id': str(binding.get('source_id', binding.get('id'))),
                'field': binding.get('source_field', binding.get('field')),
                'id_field': binding.get('id_field'),
                'original': original,
                'english': english,
            }


def main():
    errors = []
    tables = {}
    indexes = {}
    totals = Counter()

    def check_text(label, original, english, numeric_note=None, prose=False):
        if not isinstance(original, str) or not isinstance(english, str):
            errors.append((label, 'non-string source/English'))
            return
        if original.strip() and not english.strip():
            errors.append((label, 'nonempty source has blank English'))
        if JP.search(TAG.sub('', english)):
            errors.append((label, 'Japanese in displayed English'))
        if TAG.findall(original) != TAG.findall(english):
            errors.append((label, 'ordered control tags differ'))
        if re.search(r'\b(?:TODO|TBD|translation pending|unknown effect)\b', english, re.I):
            errors.append((label, 'placeholder English'))
        # Separating tags avoids turning "1500<br>12" into the number 150012.
        original_numbers = unicodedata.normalize('NFKC', TAG.sub(' ', original))
        english_number_text = unicodedata.normalize('NFKC', TAG.sub(' ', english))
        # Singular targets and ordinary English count/ordinal words are semantic
        # equivalents, not dropped combat quantities. "One-handed" is a weapon
        # classification, not an additional count in dual-wield descriptions.
        # This applies only to combat targets, never a ticket's "NV 1 unit".
        original_numbers = re.sub(r'(?<=敵)1体|(?<=味方)1体', '', original_numbers)
        english_number_text = re.sub(r'\b(?:1|one|single) (?:enemy|ally|target)\b', '', english_number_text, flags=re.I)
        # Do not turn every prose "one" into a new numeric operand (for example
        # the standard multi-cast wording "in one turn" or "one's resolve").
        english_number_text = re.sub(r'\btwo one-handed weapons\b', '2 weapons', english_number_text, flags=re.I)
        if '第1部隊' in original_numbers:
            english_number_text = re.sub(r'\bFirst Division\b', 'Division 1', english_number_text, flags=re.I)
        source_numbers = re.findall(r'\d+(?:\.\d+)?', original_numbers)
        english_numbers = re.findall(r'\d+(?:\.\d+)?', english_number_text)
        # Both native names below have the attested Global name Reflectx2.
        official_name_exception = original in ('リフレク', 'リフレク倍返し') and english == 'Reflectx2'
        numbers_match = (Counter(source_numbers) == Counter(english_numbers) if prose else source_numbers == english_numbers)
        if not numbers_match and not numeric_note and not official_name_exception:
            errors.append((label, 'numeric tokens differ without an explicit rendering note', source_numbers, english_numbers))

    def native_match(binding, original, label):
        table = binding['table']
        path = DUMP / (table + '.ndjson')
        if not path.is_file():
            errors.append((label, 'native source table absent: ' + table))
            return
        if table not in tables:
            with path.open(encoding='utf-8-sig') as stream:
                tables[table] = [json.loads(line) for line in stream if line.strip()]
        rows = tables[table]
        # Challenge rows begin with their mission foreign key, not row identity.
        id_field = binding.get('id_field') or {
            'F_CHALLENGE_MST': 'V36ygRYs',
        }.get(table, next(iter(rows[0])))
        cache_key = (table, id_field)
        if cache_key not in indexes:
            index = {}
            for row in rows:
                index.setdefault(str(row.get(id_field)), []).append(row)
            indexes[cache_key] = index
        matches = indexes[cache_key].get(str(binding['id']), [])
        subkey = binding.get('subkey_field')
        if subkey:
            matches = [r for r in matches if str(r.get(subkey)) == str(binding['source_subkey'])]
        if len(matches) != 1:
            errors.append((label, 'native identity not unique: ' + str(len(matches))))
            return
        if binding['field'] not in matches[0] or matches[0][binding['field']] != original:
            errors.append((label, 'original text differs from exact native field'))
        totals['native_field_matches'] += 1

    inventory = csv_rows(ROOT / 'Japan content/Banners/units.csv')
    expected_skills = {i for row in inventory for i in row['raw_direct_skill_ids'].split(';') if i}
    sorted_ids = sorted(expected_skills, key=int)
    skill_owners = Counter()
    for number in range(1, 5):
        path = HOME / ('skills-' + str(number) + '.en.json')
        document = load(path)
        fields = list(skill_fields(document))
        seen = Counter()
        ids = set()
        for binding in fields:
            label = (path.name, binding['table'], binding['id'], binding['field'])
            seen[(binding['table'], binding['id'], binding['field'])] += 1
            ids.add(binding['id'])
            check_text(label, binding['original'], binding['english'])
            native_match(binding, binding['original'], label)
        target = set(sorted_ids[number - 1::4])
        if ids != target:
            errors.append((path.name, 'wrong numeric slice', {'missing': sorted(target - ids, key=int), 'extra': sorted(ids - target, key=int)}))
        if len(fields) != 696 or any(n != 1 for n in seen.values()):
            errors.append((path.name, 'expected exactly 696 unique name/description bindings'))
        if any(n != 2 for n in Counter(b['id'] for b in fields).values()):
            errors.append((path.name, 'expected two fields per skill ID'))
        skill_owners.update(ids)
        totals[path.name + '_ids'] = len(ids)
        totals['skill_field_bindings'] += len(fields)
    if set(skill_owners) != expected_skills or any(n != 1 for n in skill_owners.values()):
        errors.append(('combined_skills', 'expected complete nonoverlapping 1392 IDs', {'covered': len(skill_owners), 'missing': len(expected_skills - set(skill_owners)), 'overlaps': sum(n > 1 for n in skill_owners.values())}))

    units = load(HOME / 'units.en.json')
    plan = {r['source_unit_id']: r['proposed_new_unit_id'] for r in csv_rows(ROOT / 'Japan content/Banners/new-unit-id-plan.csv')}
    actual_plan = {r['source_unit_id']: r['destination_unit_id'] for r in units['units']}
    if actual_plan != plan:
        errors.append(('units', 'variant mapping differs from source ID plan'))
    translations = {r['id']: r for r in units['translations']}
    seen = set()
    for row in translations.values():
        narrative = all(b['table'] == 'F_UNIT_EXPLAIN_MST' and b['field'] == 'fYhnz5N9' for b in row['bindings'])
        check_text(('units', row['id']), row['source_japanese'], row['english'], row.get('numeric_rendering_note'), prose=narrative)
        for b in row['bindings']:
            binding = dict(b, id=b['source_id'])
            label = ('units', b['table'], b['source_id'], b['field'], b.get('source_subkey'))
            if label in seen:
                errors.append((label, 'duplicate source binding'))
            seen.add(label)
            native_match(binding, row['source_japanese'], label)
    for row in units['units']:
        for translation_id in row['fields'].values():
            if translation_id not in translations:
                errors.append(('units', row['source_unit_id'], 'unresolved translation reference'))
    totals['unit_variants'] = len(actual_plan)
    totals['unit_field_bindings'] = len(seen)
    totals['unit_nonempty_strings'] = sum(bool(r['source_japanese']) for r in translations.values())

    events = load(HOME / 'events-rewards.en.json')
    seen = set()
    for row in events['entries']:
        b = row['source']
        label = ('events', b['table'], str(b['id']), b['field'])
        if label in seen:
            errors.append((label, 'duplicate source binding'))
        seen.add(label)
        if 'canonical_reference' in row:
            reference = row['canonical_reference']
            if reference['file'] != 'Japan content/Season 5/localization/units.en.json':
                errors.append((label, 'unexpected canonical source'))
                continue
            if 'translation_id' in reference:
                linked = translations[reference['translation_id']]
                original = linked['source_japanese']
                if not any(v['table'] == b['table'] and str(v['source_id']) == str(b['id']) and v['field'] == b['field'] for v in linked['bindings']):
                    errors.append((label, 'canonical translation lacks exact source binding'))
            else:
                linked = units
                for part in reference['json_pointer'].strip('/').split('/'):
                    linked = linked[int(part)] if isinstance(linked, list) else linked[part]
                original = linked['source_japanese']
                if str(linked['source_category_id']) != str(b['id']):
                    errors.append((label, 'canonical category identity differs'))
            if original != row['japanese']:
                errors.append((label, 'canonical original text differs'))
            english = linked['english']
        else:
            english = row['english']
        check_text(label, row['japanese'], english, row.get('numeric_rendering_note'))
        if not b['table'].startswith('community/'):
            native_match(b, row['japanese'], label)
    wanted_missions = {r['mission_id'] for subpath in ['Season 5/missions.csv', 'Events/event-missions.csv'] for r in csv_rows(ROOT / 'Japan content' / subpath)}
    represented = {str(r['source']['id']) for r in events['entries'] + events['existing_canonical_references'] if r['source']['table'] == 'F_MISSION_MST' and r['source']['field'] == 'G4L0YIB2'}
    if represented != wanted_missions:
        errors.append(('events', 'mission-name coverage differs', {'missing': sorted(wanted_missions - represented), 'extra': sorted(represented - wanted_missions)}))
    totals['event_translation_records'] = sum('english' in r for r in events['entries'])
    totals['event_canonical_references'] = sum('canonical_reference' in r for r in events['entries'])
    totals['mission_names'] = len(represented)
    totals['errors'] = len(errors)
    categories = Counter((str(e[0][0] if isinstance(e[0], tuple) else e[0]), e[1]) for e in errors)
    print(json.dumps({'counts': dict(totals), 'error_categories': [
        {'scope': scope, 'reason': reason, 'count': count}
        for (scope, reason), count in categories.items()
    ], 'errors': errors[:20]}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
