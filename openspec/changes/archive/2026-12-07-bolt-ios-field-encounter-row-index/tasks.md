# Tasks

## 1. Add the keyed-row source seam

- [x] 1.1 Add the frozen row-index DTO and narrow IndexedRows protocol in source/server/battle_content.py; let IndexSource lazily build the bounded group-ID and parts-ID indexes, retain the stable generic scan fallback, and publish complete indexes atomically. Add BDD coverage for row order, duplicate keys, source-root isolation, concurrent first access, and failed-build retry; verify first with .venv-ios/bin/python -B source/exvius/test_ios_server.py, then .venv-ios/bin/python -B source/exvius/test_ios_authored_content.py.
- [x] 1.2 Update the WithGroups adapter in source/server/revival_exploration.py to forward indexed lookups and include authored extra group rows in the same sequence as load(). Cover indexed and fallback parity with synthetic Sources; verify with .venv-ios/bin/python -B source/exvius/test_ios_server.py and .venv-ios/bin/python -B source/exvius/test_ios_authored_content.py.

## 2. Use indexed rows for native field projections

- [x] 2.1 Change battle_content.derive_mission() to resolve each requested field group and only its selected parts through the keyed-row seam, skipping the discarded F_MISSION_PHASE_MST scan when field_groups is supplied; preserve stable group/slot order and the current private output copies. Add serial-scan oracle comparisons for single-zone, multi-zone, repeated-group, and scripted-group inputs; verify with .venv-ios/bin/python -B source/exvius/test_ios_authored_content.py.
- [x] 2.2 Change revival_exploration.encounter_rows() to resolve only the selected monster IDs' raw F_MONSTER_PARTS_MST rows through the keyed-row seam (with scan fallback) instead of rebuilding a second whole-table parts map, preserving the 9BetM2Ds drop channel stripped from bV34YIJQ. Add drop-string and encounter-row parity assertions, including non-empty 9BetM2Ds drop, empty, and multi-part cases; verify with .venv-ios/bin/python -B source/exvius/test_ios_exploration_loot.py.
- [x] 2.3 Confirm an index construction error leaves no partial index and a retry returns the serial result; confirm a fresh IndexSource rebuilds the same result without sharing mutable bundle rows. Verify with .venv-ios/bin/python -B source/exvius/test_ios_authored_content.py.

## 3. Cross-cutting iOS and legacy integration

- [x] 3.1 Exercise the native mission-load path with initialized disposable saves: compare complete serialized replies, preserve expected attempt/save-before-publish behavior, and prove the projection adds no disk cache or network activity. Verify with .venv-ios/bin/python -B source/exvius/test_ios_server.py, .venv-ios/bin/python -B source/exvius/test_ios_authored_content.py, and .venv-ios/bin/python -B source/exvius/test_ios_exploration_loot.py.
- [ ] 3.2 Verify shared battle derivation remains byte-equivalent under the legacy profile, including cache-on-miss behavior and mission retry semantics. Verify with .venv-ios/bin/python -B source/exvius/test_local_game.py and .venv-ios/bin/python -B source/exvius/test_mission_repeat.py.

## 4. Regression, benchmark, and hygiene

- [ ] 4.1 Run the complete iOS regression suite after the focused suites: for test in source/exvius/test_ios_*.py; do .venv-ios/bin/python -B "$test" || exit; done.
- [x] 4.2 Re-run the exact benchmark command in design.md immediately before implementation and after the implementation on the same host, Python version, tracked corpus, synthetic save/settings, worker count, and repeat count. Keep tests and other profiling out of the measurement window; report cold and warm timing separately from traced peak allocations and process RSS. Require exact fixture parity, at least 30% lower paired warm median with a maximum of 13 ms, cold no more than 1.10× its paired baseline, warm per-call traced peak at most 2.4 MB, and added retained index allocation at most 8 MiB.
- [x] 4.3 Run .venv-ios/bin/python -B source/exvius/test_ios_hosting.py, .venv-ios/bin/python -B source/exvius/test_ios_connectivity.py, and .venv-ios/bin/python -B source/exvius/test_ios_launcher.py for the final host-lifecycle regression; verify stdout JSON and stderr diagnostics remain unchanged for affected CLI paths.
- [x] 4.4 Run openspec validate "bolt-ios-field-encounter-row-index" --strict, git diff --check, and inspect git status --short plus the final diff for unrelated changes, trailing whitespace, and conflict markers.

## Workflow follow-up

- Perform manual physical-iPhone validation after implementation: load an exploration map, enter an encounter, complete or exit, and return to town. Record the device observation separately from host timings; automated checks and host benchmarks do not establish iPhone acceptance.
- Archive with openspec archive "bolt-ios-field-encounter-row-index" only after implementation, integration checks, paired benchmark targets, and physical-device review requirements pass.
