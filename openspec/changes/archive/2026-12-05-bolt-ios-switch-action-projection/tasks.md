# Tasks

## 1. Action policy and projection fast path

- [x] 1.1 Extend the frozen `ActionProjectionPolicy` and add a narrow `PlayerReplyPolicy(Protocol)` / `policy_for(reply_id)` seam in `source/server/revival_party_projections.py`; set skip-materialization only for the existing `mRPo5n2j` policy. Add policy BDD coverage in `source/exvius/test_ios_party_equipment.py` and verify with `.venv-ios/bin/python -B source/exvius/test_ios_party_equipment.py`.
- [x] 1.2 Factor the existing warm projection side effects into a focused `PlayerState` helper in `source/server/player_state.py`, then use the action policy and existing safety checks to skip `groups()` only on an eligible warm mRPo path. Extend BDD coverage for exact reply parity, identity/favourite fields, NRG/beast/update-settings effects, cold or malformed-state fallback, validation errors, and legacy behavior; verify with `.venv-ios/bin/python -B source/exvius/test_ios_party_equipment.py`.

## 2. Encrypted command and persistence integration

- [x] 2.1 Extend `source/exvius/test_ios_server.py` with a disposable encrypted `UpdateSwitchInfoRequest` scenario that compares the serial projection oracle and eligible path for decrypted reply bytes, player state, save bytes, dirty flags, and global RNG. Cover failed save preservation, retry, and concurrent requests under the existing `STATE_LOCK`; verify with `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 2.2 Verify the foundation and affected action BDD suites together, including response publication only after the existing save step and unchanged CLI JSON/error-stream behavior; run `.venv-ios/bin/python -B source/exvius/test_ios_server.py` and `.venv-ios/bin/python -B source/exvius/test_ios_party_equipment.py`.

## 3. Cross-cutting transport and legacy checks

- [x] 3.1 Run native request-hosting, connectivity, and launcher regression suites to confirm the wrapper still serves encrypted requests and preserves lifecycle/CLI contracts: `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`, `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`, and `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`.
- [x] 3.2 Run affected shared-engine legacy regression suites with the prepared content root: `FFBE_DATA=source/out/browser-data PYTHONPATH=source/server:source/exvius .venv-ios/bin/python -B -m unittest test_local_game` and `FFBE_DATA=source/out/browser-data PYTHONPATH=source/server:source/exvius .venv-ios/bin/python -B -m unittest test_summon_transactions`.

## 4. Paired performance verification and diff hygiene

- [x] 4.1 Re-run the baseline and implementation in seven fresh Python 3.12 workers using identical read-only `source/out/browser-data`, disposable private roots/saves, a synthetic 100-unit campaign, fixed clock, one application-cache-cold request, and eight alternating warm repetitions per variant. Keep `perf_counter` latency runs separate from `cProfile` and `tracemalloc`, preserve the serial `groups()` oracle as the comparison, and compare decrypted bytes, campaign/save state, dirty flags, and RNG. Use a temporary standard-library harness outside the repository. The recorded baseline is reproducible with `.venv-ios/bin/python -B /tmp/bolt-ios-mrpo-paired.py /Users/david/Projects/exvius-offline`; for the after measurement, adapt that temporary harness to compare the production fast path against a forced serial `groups()` oracle, rather than treating its effects-only probe as the implementation. Pass when the paired warm median is at most 4.0 ms and at least 20% below the freshly remeasured serial baseline, the first application-cache-cold request is no more than 1.05× its paired baseline, and output/state parity is exact. Report host request latency separately from physical-iPhone behavior.
- [x] 4.2 Run the full affected verification set serially without benchmark load, then check `git diff --check`; confirm only the planned production/test files changed, no new dependency or CLI output was introduced, and query/diagnostic read-only behavior remains unchanged.

## Workflow follow-up

- Perform manual physical-iPhone validation of the Manage Party exit/switch flow after implementation, including visible party state and persistence after a clean app/server restart. Host timing and automated tests do not establish device acceptance.
- Archive the change with `openspec archive "bolt-ios-switch-action-projection"` only after implementation, BDD/integration coverage, paired benchmark targets, and manual validation have passed.
