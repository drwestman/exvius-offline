# Tasks

## 1. Add bounded keyed-row indexes

- [x] 1.1 Extend `IndexSource` bounded indexing for `F_MISSION_PHASE_MST.qo3PECw6` and `F_BATTLE_LOTTERY_MST.c2gnh6Jd` (keeping indexes source-owned, immutable after publication, and row-reference based), and align the scan fallbacks in `rows_for_keys()` and `IndexSource.rows_for_keys()` to exclude `row[key] is None` and return rows grouped in requested key order. Add tests for stable ordering, multi-key interleaved ordering parity, `None`-key exclusion, duplicate rows, missing keys, and parity with `Source.load()` scanning; verify with `cd source/exvius && ../../.venv-ios/bin/python -B -m unittest test_ios_server`.
- [x] 1.2 Verify lazy index construction is safe under concurrent access and a failed build leaves no partial published index; verify the focused concurrency and failure cases with `cd source/exvius && ../../.venv-ios/bin/python -B -m unittest test_ios_server`.

## 2. Use indexes in regular battle derivation

- [x] 2.1 Update only the non-field `derive_mission()` branch to query mission phases, selected lottery candidates, selected battle groups, and selected monster parts (`F_MONSTER_PARTS_MST.xqartN26`, replacing the full-table `parts_all` rebuild/sort) through `rows_for_keys()`, preserving `mission_phases`-order `group_ids`, sorting, tie-breaking, duplicates, `EventSource` compatibility, and the generic-source scan fallback. Add a serial-oracle parity scenario (including multi-part drop aggregation and phase-order group emission) and verify with `cd source/exvius && ../../.venv-ios/bin/python -B -m unittest test_ios_server test_ios_authored_content`.
- [x] 2.2 Verify repeated iOS derivation does not write cache files, access the network, mutate source rows, campaign state, save bytes, or RNG state; verify with the relevant BDD scenarios in `cd source/exvius && ../../.venv-ios/bin/python -B -m unittest test_ios_server test_ios_authored_content`.

## 3. Verify native and shared-engine compatibility

- [x] 3.1 Run the foundation suite and affected iOS content suites, including the native request path, authored-content fallback, and field projection regression coverage: `cd source/exvius && ../../.venv-ios/bin/python -B -m unittest test_ios_server test_ios_authored_content test_ios_exploration_loot`.

## 4. Paired performance and change verification

- [x] 4.1 Repeat the fixed baseline command in `design.md` before and after the implementation on the same host, Python 3.12 environment, tracked index, dynamically selected workload, and settings; use seven sequential fresh workers with one initial derivation and ten warm repetitions each. Keep profiling runs sequential and separate from timing; report medians, ranges, traced allocations (not RSS), post-GC retained index allocation across all four bounded indexes, and verify exact serialized output parity plus the updated targets (warm median ≥ 70% reduction and ≤ 3.5 ms, cold ≤ 1.25× baseline, warm traced peak ≤ 2.5 MB, retained index allocation ≤ 8 MiB).
- [x] 4.2 Run `git diff --check` and inspect the implementation diff for accidental protocol, wire, save, preparation, or cache-write changes; confirm only intended implementation/test files changed and the benchmark left no repository artifacts.

## Workflow follow-up

- Waived in this checkout (external unversioned assets absent): `test_local_game`, `test_mission_repeat`, `test_battle_trust` (missing `data/client/files/en/sd/static_banner/gacha` and `mst_decoded/F_UNIT_MST.ndjson`), and `test_event_archive` (missing `data/mst_decoded/F_MISSION_MST.ndjson`). Run on an environment with those assets when available; legacy `battle_content.assemble()` parity already passed in `test_ios_server`.
- After implementation, run manual mission-load validation on a physical iPhone; host tests and microbenchmarks do not establish device acceptance.
- Archive with `openspec archive "bolt-ios-index-mission-battle-rows"` only after implementation, paired benchmarks, regression verification, and review are complete.
