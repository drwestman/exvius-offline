# Tasks

## 1. Sparse identity map and planner parity

- [x] 1.1 In `source/server/revival_summons.py`, retain the existing selector-key and alias rules while building canonical offer identities only for colliding non-alias rows; preserve the one-catalogue cache (guarded by `banners is None and families is None`) and recompute selection on every call. Add focused tests in `source/exvius/test_ios_summons.py` for unique and duplicate selector groups, aliases, custom `families=` overrides, catalogue-tuple replacement, and failed cache construction; verify with `.venv-ios/bin/python -B -m pytest -q source/exvius/test_ios_summons.py`.
- [x] 1.2 Add BDD regression coverage in `source/exvius/test_ios_summons.py` comparing selected IDs and serialized GachaEntry rows with the existing full-identity oracle for current, historical, and synthetic duplicate-heavy catalogues; assert replay-state immutability and concurrent-call parity without a new lock. Verify with `.venv-ios/bin/python -B -m pytest -q source/exvius/test_ios_summons.py`.

## 2. Native and shared-engine integration

- [x] 2.1 Exercise the encrypted native GachaEntry request through the existing iOS test harness and assert byte-for-byte response parity, unchanged response fields, unchanged campaign/save state, and unchanged error behavior. Run `.venv-ios/bin/python -B -m pytest -q source/exvius/test_ios_server.py source/exvius/test_ios_summons.py`.
- [x] 2.2 Verify affected native query callers and shared legacy behavior using `.venv-ios/bin/python -B -m pytest -q source/exvius/test_ios_rates.py source/exvius/test_ios_events.py source/exvius/test_ios_deals.py source/exvius/test_ios_notices.py source/exvius/test_summon_transactions.py source/exvius/test_mission_repeat.py source/exvius/test_macos_emulator.py source/exvius/test_browser_launcher.py`.

## 3. Paired performance and release checks

- [x] 3.1 Before editing production code, run the exact documented baseline command from `design.md`, preserve its output only under an auto-cleaned `$TMPDIR` location, and record the seven-worker cold median/range, warm worker medians/range, traced Python peak, workload size, Python version, and separate cProfile attribution. Repeat the same command after implementation with the same interpreter, inputs, settings, and fresh-worker protocol; do not overlap runs or profiling, and require cold median ≤630 ms and ≥10% below the paired baseline, warm median ≤5% above baseline, and exact serialized parity. Treat these as host-only results.
- [x] 3.2 Run the combined affected iOS and legacy regression sets from tasks 2.1–2.2, then run `openspec validate "bolt-ios-lazy-summon-offer-identities" --strict`; verify no change to CLI stdout JSON/stderr diagnostics or transport contracts, and run `git diff --check -- source/server/revival_summons.py source/exvius/test_ios_summons.py`.

## Workflow follow-up

- Manually validate native Summon-screen opening and repeat behavior on a physical iPhone after implementation; host tests and timings do not establish device acceptance.
- Archive with `openspec archive "bolt-ios-lazy-summon-offer-identities"` only after implementation, paired benchmark, regression tests, and physical-device acceptance pass.
