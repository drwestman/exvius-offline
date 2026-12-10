# Tasks

## 1. Bounded Foreground CPK Policy

- [x] 1.1 Add `BOUNDED_FOREGROUND_CPKS` (`promote_empty_phase=False`, `promote_define_phase=True`, `audit_all_cpks=True`), set `DEFAULT_POLICY = BOUNDED_FOREGROUND_CPKS`, add `'spdungeon1_common.cpk'` to `MENU_PACKS`, bump `POLICY_VERSION = 3` in `source/ios_server/cpk_foreground_policy.py`, and bump `PIPELINE_VERSION = 10` in `source/ios_server/native_tables.py`; verify classification and audit invariants with unit tests in `source/exvius/test_ios_foreground_cpk_download.py`.
- [x] 1.2 Update default `cpk_policy` parameter from `ALL_CPKS` to `DEFAULT_POLICY` in `source/ios_server/cpk_foreground_policy.py`, `source/ios_server/native_tables.py`, `source/ios_server/upfront_resources.py`, and `source/ios_server/preparation.py`, and update foreground CPK tests in `source/exvius/test_ios_foreground_cpk_download.py` and `source/exvius/test_ios_full_tables.py` to cover `BOUNDED_FOREGROUND_CPKS` (default) as well as explicit `ALL_CPKS` / `ALL_EMPTY_CPKS` / `LEGACY_MENU_AND_UNITS` policies and schema-6 upgrade carry-forward.

## 2. Verification and Snapshot Publication

- [x] 2.1 Run the iOS test suites (`.venv-ios/bin/python -B source/exvius/test_ios_foreground_cpk_download.py`, `test_ios_vortex_art.py`, `test_ios_preparation.py`, `test_ios_full_tables.py`, `test_ios_incremental_versioning.py`) and verify all tests pass with zero regressions.
- [x] 2.2 Run `prepare-data --vortex-art --sounds` and `verify-data` on `source/out/browser-data`, and verify the published snapshot reports `ok: true`, `packs: 1` (`spdungeon1.cpk`), `PRE_TUTO + TUTO` `.cpk` count `<= 120` (with `spdungeon1.cpk` well below index 128), all 439 non-Vortex CPKs audited in `upfront`, and `openspec validate "fix-ios-vortex-crash" --strict` passes.

## Workflow follow-up

- Verify on the physical iPhone that launching downloads the updated `F_RESOURCE_MST` and tapping the Vortex icon opens `GateScene` without crashing.
- Archive the change once physical device verification and review are complete.
