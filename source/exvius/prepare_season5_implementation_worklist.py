"""Create inactive S5 planning coverage from existing canonical inventories."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'Japan content/Season 5/recovery/implementation-planning'
CALENDAR = ROOT / 'Japan content/Season 5/recovery/schedule-comparison.json'
OBLIGATIONS = ROOT / 'Japan content/Season 5/recovery/schedule-obligations.json'
UNITS = ROOT / 'Japan content/Season 5/recovery/unit-integration-plan.json'

# These route existing obligations to planning work packages, not runtime IDs.
ROUTES = {
    'Other': ('S5-00', ['S5-01'], 'Historical context only; End of Service is not a playable event.'),
    'Event': ('S5-07', ['S5-02', 'S5-04', 'S5-08', 'S5-10'], 'Event identity, mission, battle, reward and acquisition closure.'),
    'Trial': ('S5-07', ['S5-02', 'S5-04', 'S5-10'], 'Exact trial battle/objective/reward graph, not a generic replacement encounter.'),
    'Challenge': ('S5-07', ['S5-02', 'S5-04', 'S5-09', 'S5-10'], 'Retain the separately recovered Challenge of the Brave obligation.'),
    'Unit': ('S5-04', ['S5-02', 'S5-03', 'S5-08', 'S5-10'], 'Use the existing per-family decision matrix; do not infer acquisition from row presence.'),
    'Story': ('S5-06', ['S5-02', 'S5-04', 'S5-05', 'S5-10'], 'Chronological story/map/scene/mission/progression closure.'),
    'Esper': ('S5-05', ['S5-02', 'S5-03', 'S5-06', 'S5-07', 'S5-10'], 'Separate new acquisition/rarity from board expansion and preserve learned nodes.'),
    'Feature': ('S5-09', ['S5-02', 'S5-03', 'S5-04', 'S5-07', 'S5-08', 'S5-10'], 'Bind the specific saved feature contract, not another feature/shop.'),
    'Upgrade': ('S5-04', ['S5-02', 'S5-03', 'S5-09', 'S5-10'], 'Mixed unit/card updates; retain every typed obligation in the source row.'),
    'A. Awakening': ('S5-04', ['S5-02', 'S5-03', 'S5-08', 'S5-10'], 'Actual ability awakening requirements and dependent graph.'),
    'U. Awakening': ('S5-04', ['S5-02', 'S5-03', 'S5-08', 'S5-10'], 'Existing family evolution, not separate character acquisition or automatic player awakening.'),
    'EX Bonus': ('S5-04', ['S5-02', 'S5-03', 'S5-10'], 'Exact existing family EX bonus deltas/materials and display requirements.'),
    'EX Abilities': ('S5-04', ['S5-02', 'S5-03', 'S5-10'], 'Exact existing family EX ability deltas and dependencies.'),
    'Leader Skills': ('S5-04', ['S5-02', 'S5-03', 'S5-10'], 'Source-bound leader/category rules; preserve accepted English.'),
    'Leader Skills Upgrade': ('S5-04', ['S5-02', 'S5-03', 'S5-10'], 'Source-bound dated leader upgrade; numeric/caption conflicts remain explicit.'),
}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, value: object) -> None:
    if path.exists():
        raise SystemExit(f'Existing planning artifact: {path}; read and patch it rather than overwrite')
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
    calendar, obligations, units = load(CALENDAR), load(OBLIGATIONS), load(UNITS)
    assert len(calendar['rows']) == 158
    assert len(obligations['rows']) == 57
    assert len(units['family_decision_matrix']) == 140
    if DEST.exists():
        raise SystemExit('Planning directory already exists; resume rather than recreate')
    by_source = {row['source_row']: i for i, row in enumerate(obligations['rows'])}
    assert len(by_source) == 57
    rows = []
    for index, row in enumerate(calendar['rows']):
        if row['type'] not in ROUTES:
            raise SystemExit(f'Unrouted calendar type {row["type"]!r}')
        package, related, note = ROUTES[row['type']]
        entry = {
            'source_row': row['source_row'],
            'calendar_pointer': f'Japan content/Season 5/recovery/schedule-comparison.json#/rows/{index}',
            'date_raw': row['source_date'], 'type': row['type'],
            'primary_work_package': package, 'related_work_packages': related,
            'planning_route_reason': note,
            'state': 'historical_nonplayable' if row['type'] == 'Other' else 'not_started_preparation_and_approval_gates_apply',
            'routing_is_not_source_identity_or_gameplay_completion': True,
        }
        if row['source_row'] in by_source:
            entry['typed_obligations_pointer'] = (
                'Japan content/Season 5/recovery/schedule-obligations.json#/rows/' + str(by_source[row['source_row']])
            )
        rows.append(entry)
    families = [{
        'family_key': row['family_key'],
        'english_reference_name': row['english_reference_name'],
        'classification_proposal': row['classification'],
        'decision_matrix_pointer': f'Japan content/Season 5/recovery/unit-integration-plan.json#/family_decision_matrix/{index}',
        'work_package': 'S5-04', 'approval_status': 'not_approved_for_implementation',
    } for index, row in enumerate(units['family_decision_matrix'])]
    assert len({r['source_row'] for r in rows}) == 158
    assert len({r['family_key'] for r in families}) == 140
    assert sum('typed_obligations_pointer' in r for r in rows) == 57
    DEST.mkdir(parents=True)
    dump(DEST / 'coverage-worklist.json', {
        'status': 'inactive_planning_route_index_not_implementation_approval',
        'canonical_prose_plan': 'season5.md#comprehensive-implementation-plan',
        'purpose': 'Every saved calendar row and character-family matrix entry has an explicit work-package owner. This routing index does not duplicate master data, close source gaps or assert exhaustive historical offer discovery.',
        'source_hashes': {p.relative_to(ROOT).as_posix(): digest(p) for p in (CALENDAR, OBLIGATIONS, UNITS)},
        'counts': {
            'calendar_rows': len(rows), 'calendar_types': dict(Counter(r['type'] for r in rows)),
            'rows_with_typed_schedule_obligations': 57, 'character_family_entries': len(families),
            'source_forms_covered_by_referenced_matrix': units['counts']['union_source_forms'],
            'calendar_rows_by_primary_package': dict(Counter(r['primary_work_package'] for r in rows)),
        },
        'calendar_rows': rows, 'character_families': families,
        'additional_canonical_scope': {
            'original_and_newly_bound_event_missions': 'Japan content/Season 5/recovery/events.json',
            'event_reward_contracts_and_separate_98_mission_delta': 'Japan content/Season 5/recovery/rewards.json',
            'original_enemy_target_gap': 'Japan content/Season 5/recovery/battles.json',
            'historical_summons_including_discovery_tasks': 'Japan content/Season 5/recovery/summons.json',
            'all_bounded_image_jobs_and_unknown_requirement_limit': 'Japan content/Season 5/recovery/banner-preparation.json',
            'epilogue_separate_from_Water_Palace': 'Japan content/Epilogue/README.md',
            'current_unit_namespace_and_save_constraints': 'Japan content/Season 5/recovery/unit-integration-plan.json',
            'corrected_esper_weapon_feature_source_contracts': 'Japan content/Season 5/web-sources/schedule-obligations/source-closures-13.json',
        },
        'unsupported_or_ambiguous_sources_policy': 'Stop the affected planned dependency and ask for the exact missing fact/decision. No placeholder data, hidden runtime gates, automatic reconstruction or unauthorized scope reduction.',
    })
    sources = [
        'AGENTS.md', 'SITUATION.md', 'docs/ENGINE_FIX_PLAN.md', 'docs/notes/open-bugs.md',
        'custom-engine/src/edits/ds_direct.cpp', 'custom-engine/src/edits/op_core.cpp',
        'custom-engine/src/edits/op_unit.cpp', 'custom-engine/src/edits/op_mission.cpp',
        'custom-engine/src/edits/op_mission_end.cpp', 'custom-engine/src/edits/op_raid.cpp',
        'custom-engine/src/edits/op_summon.cpp', 'custom-engine/src/edits/op_grow.cpp',
        'source/exvius/prepare_game_tables.py', 'tools/phone/sync.py',
        'source/memorial/android/src/main/java/com/exvius/local/DataUpdates.java',
    ]
    dump(DEST / 'source-context.json', {
        'captured_at': datetime.now().astimezone().isoformat(),
        'git_branch': subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip(),
        'tracked_dirty_state': subprocess.check_output(['git', 'status', '--short', '--untracked-files=no'], cwd=ROOT, text=True).splitlines(),
        'source_hashes': {name: digest(ROOT / name) for name in sources},
        'recorded_delivery_state_not_live_device_inspection': {
            'authority': 'SITUATION.md current top handoff; historical headings below it are not a second current baseline',
            'local_beta_record': '0.1.72 / 9112; separate equipment APK candidate built but not installed per current handoff',
            'public_beta_record': '0.1.71 / data r23',
            'public_main_record': '0.1.36 / data r13',
        },
        'pre_execution_rule': 'Other ongoing work can change source and installed artifacts; capture and approve the actual baseline at execution time, without rolling back unrelated newer changes.',
        'phone_network_gameplay_build_test_commands_executed': False,
    })
    print(json.dumps({'calendar_rows_routed': len(rows), 'typed_schedule_rows_linked': 57, 'families_routed': len(families), 'forms_in_referenced_plan': units['counts']['union_source_forms'], 'calendar_types': dict(Counter(r['type'] for r in rows)), 'destination': DEST.as_posix()}))


if __name__ == '__main__':
    main()
