# Tasks

## 1. Read-Only Table Payload Decoders (`table_codec.py`)

- [x] 1.1 Add `MasterPayloadReader` protocol, `iter_master_payloads(raw, key, *, mode='cbc', row_decoder=None)`, and `read_text_records(raw, key)` to `source/ios_server/table_codec.py` so plaintext UTF-8 master and localized-text tables validate and decode directly without re-encrypting into discarded ciphertext, while encrypted tables retain exact decoding and validation parity with `master_rows()` / `text_lines()`. Verify with unit/parity assertions in `source/exvius/test_ios_preparation.py` covering encrypted CBC/ECB masters, plaintext masters, encrypted/plaintext localized text tables, empty/malformed/non-object/bad-padding `ValueError` parity, and a spy confirming `_encrypt_master_row` / `_ecb` are not invoked for plaintext reads: `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py`.

## 2. Label-Table Inventory, Slim Banner Labels, and `native_inputs.inspect()`

- [x] 2.1 Export `SHIPPED_TEXT_TABLES: frozenset[str]` from `source/ios_server/native_text.py`, derived directly from `ITEM_TEXT`, `REWARD_NAMES`, `'F_TEXT_GACHA'`, and the five explicit `fill()` tables (21 localized tables total), and verify `native_text.plan()` reads no table outside `SHIPPED_TEXT_TABLES` with a guarded mapping test in `source/exvius/test_ios_native_labels.py`: `.venv-ios/bin/python -B source/exvius/test_ios_native_labels.py`.
- [x] 2.2 Add frozen `InspectedInputs` DTO, `BannerLabelLoader` protocol, and `SlimBannerLabelLoader` (rooted at `revival_summons.HERE`, using `json.loads(..., object_hook=...)` with a shared `_PRUNED` sentinel to preserve `selection` truthiness and `steps` length without calling `revival_summons.catalogue()` or `revival_deals.apply_printed()`) to `source/ios_server/native_inputs.py`. Verify exact `native_text.plan()` parity against `revival_summons.catalogue()` on both the real `gacha_*.json` corpus and adversarial nested-dict synthetic banners, plus `revival_summons.catalogue.cache_info().currsize == 0`, in `source/exvius/test_ios_native_labels.py`: `.venv-ios/bin/python -B source/exvius/test_ios_native_labels.py`.
- [x] 2.3 Implement `native_inputs.inspect(config, *, retain_tables=frozenset(), banner_loader=None) -> InspectedInputs` and refactor `native_inputs.collect(config, *, banner_loader=None)` to share one core pass that: (a) checks containment, positive versions, and full-byte SHA-256 across all 364 tables (streaming 1 MiB chunks for non-retained tables), (b) decodes `F_LOCALIZED_TEXT_MST` once via `iter_master_payloads()` for versions, 145 English MD5/size checks, and `unregistered_localized`, (c) parses `F_MEDAL_EXCHANGE_MST` via `iter_master_payloads()` and only `SHIPPED_TEXT_TABLES` via `read_text_records()`, and (d) retains raw bytes only for `retain_tables` in `inspect()` while keeping `collect()`'s full 364-table 5-tuple return unchanged. Add BDD tests in `source/exvius/test_ios_full_tables.py` and `source/exvius/test_ios_preparation.py` for serial-oracle parity (encrypted and plaintext fixtures), bounded `retained_sources` keys, same-size/same-mtime edit detection on non-label localized and master tables, symlink/path-escape rejection, and `native_inputs.HERE` metadata patching compatibility: `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py && .venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`.

## 3. Query/Command Retention Boundary (`preparation.py`)

- [x] 3.1 Update `source/ios_server/preparation.py` so `_complete_inputs(config, vortex_art=False, sounds=False, *, cpk_policy=..., retain_all_tables=True)` calls `native_inputs.inspect(config, retain_tables=...)` with only the downstream resource tables required by `upfront_resources` / `vortex_art` / `native_sounds` (at most 6 tables) when `retain_all_tables=False`, route read-only `verify_data()` and `open_prepared()` through `retain_all_tables=False`, and keep `prepare_data()` retaining all 364 tables for publication (preserving full structural validation of all 364 tables and atomic rollback on corrupt non-label tables). Verify with integration tests in `source/exvius/test_ios_full_tables.py` and `source/exvius/test_ios_preparation.py` confirming `verify_data()` / `open_prepared()` succeed read-only with zero writes/locks/engine imports, leave `revival_summons.catalogue.cache_info().currsize == 0`, detect stale/tampered inputs, and leave the previous snapshot intact when `prepare_data()` rejects a corrupt non-label table: `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py && .venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`.

## 4. Full Regression, CLI Contract, Paired Benchmark, and Diff Hygiene

- [x] 4.1 Run the foundation suite and all affected preparation, delivery, updater, and hosting regression suites using `.venv-ios/bin/python -B`:
  - `.venv-ios/bin/python -B source/exvius/test_ios_server.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_native_labels.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_vortex_art.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_foreground_cpk_download.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_incremental_versioning.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_updater.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`
- [x] 4.2 Verify read-only CLI JSON stdout / stderr contracts on a disposable `$TMPDIR` runtime root (no repo writes, no active-campaign writes): confirm `python3 source/exvius/macos_ios_server.py verify-data --root "$TMP_ROOT" --data source/out/browser-data` and `python3 source/exvius/macos_ios_server.py check-update --root "$TMP_ROOT" --data source/out/browser-data --summary` emit valid single-document JSON on stdout, diagnostics/summary only on stderr, and create no files under `"$TMP_ROOT"`.
- [x] 4.3 Run the paired before/after benchmark protocol from `design.md` using `.venv-ios/bin/python -B` against read-only `source/out/browser-data` and disposable `$TMPDIR` roots (5 fresh processes for cold wall time and `ru_maxrss`, 1 warmup + 5 repeats for warm wall time, and a separate fresh process for `tracemalloc` peak/holding/retained memory so tracking noise stays separated from timing). Confirm all target metrics in `proposal.md` pass (`inspect()` cold ≤ 720 ms, warm ≤ 680 ms, `ru_maxrss` ≤ 520 MiB, `tracemalloc` peak ≤ 430 MiB, holding ≤ 15 MiB, retained ≤ 2 MiB, `catalogue.cache_info().currsize == 0`, `collect()` cold ≤ 760 ms, and strict equality of `provenance`, `fingerprint`, `context`, and `labels` with the serial oracle).
- [x] 4.4 Run diff hygiene checks (`git diff --check`) and confirm all modified files preserve LF endings with no trailing whitespace, untracked temporary files, or unintended edits outside the four production modules and three test suites.

## Workflow follow-up

- Host unit tests, parity suites, and Mac benchmarks do not establish physical-iPhone acceptance; if desired after implementation, confirm clean `check-update`, `verify-data`, and `start` behavior against the Mac host session without altering the active campaign save or CA identity.
- Archive the change with `openspec archive "bolt-ios-lean-native-input-inspection"` only after implementation, regression suites, and paired benchmark verification pass.
