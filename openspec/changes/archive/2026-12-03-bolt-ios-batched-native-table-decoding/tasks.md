# Tasks

## 1. Add the bounded decoder and codec scenarios

- [x] 1.1 Run the iOS server foundation suite before implementation and record the result: `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 1.2 Add `MasterRowDecoder`, the frozen batch-span DTO, the serial oracle, and the bounded batch implementation in `source/ios_server/table_codec.py`; add BDD parity and malformed-input scenarios in `source/exvius/test_ios_full_tables.py` for CBC/ECB, padding layers, blank and CR/LF-separated lines, invalid base64/alignment/padding/JSON shapes (including error-ordering parity when a staging error follows an invalid buffered row in the same batch), empty tables, batch edges, one oversized valid row, and concurrent independent decoder calls. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`.

## 2. Inject the codec at the native table boundary

- [x] 2.1 Thread the optional keyword-only decoder through `native_tables.build()`, `build_masters()`, `update_tables.prepare()`, `append_master()`, master transforms, and complete output validation while preserving existing caller signatures; extend BDD checks for serial-oracle output bytes, versions, changes, localized indexes, checksums, and failure parity. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py` and `.venv-ios/bin/python -B source/exvius/test_ios_native_labels.py`.
- [x] 2.2 Cover prepared-generation integration, retry/restart, and failed staging/publication cleanup with synthetic content and disposable private roots. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py` and `.venv-ios/bin/python -B source/exvius/test_ios_incremental_versioning.py`.

## 3. Preserve query, delivery, and command behavior

- [x] 3.1 Add BDD regression coverage showing `verify-data` and other diagnostics stay read-only: no directory/cache creation, network access, engine-state import, campaign mutation, or writer lock; retain complete freshness and integrity checks. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py` and `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 3.2 Check encrypted table GET/HEAD delivery, exact bytes and advertised metadata, corrupt/missing handling, retry behavior, and CLI stdout JSON versus stderr diagnostics using disposable prepared data. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py`, `.venv-ios/bin/python -B source/exvius/test_ios_update_native.py`, and `.venv-ios/bin/python -B source/exvius/test_ios_updater.py`.

## 4. Run cross-cutting regression and performance verification

- [x] 4.1 Run the foundation suite first, followed by every affected iOS subsystem suite: `.venv-ios/bin/python -B source/exvius/test_ios_server.py`, `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`, `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py`, `.venv-ios/bin/python -B source/exvius/test_ios_incremental_versioning.py`, `.venv-ios/bin/python -B source/exvius/test_ios_native_labels.py`, `.venv-ios/bin/python -B source/exvius/test_ios_update_native.py`, `.venv-ios/bin/python -B source/exvius/test_ios_updater.py`, and `.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py`.
- [x] 4.2 Re-run the benchmark in `design.md` before and after the implementation with the same Global-1167 inputs, settings, host, and Python 3.12 interpreter; retain the pre-change output outside the repository, use fresh workers for each cold build and memory sample, keep cProfile runs separate from latency samples, and compare medians plus min–max. Also compare serial-oracle and batched outputs byte-for-byte. Require at least 20% lower first and repeated build medians and no more than 1.05× the paired baseline traced peak; report component results without claiming whole-command, RSS, or iPhone gains.
- [x] 4.3 Check CLI stdout JSON and stderr diagnostics for `prepare-data` and read-only `verify-data` against disposable roots, then run `git diff --check` and confirm no generated benchmark data, saves, assets, or private files entered the repository.

## Workflow follow-up

- Perform manual physical-iPhone reconnect and table-backed screen validation after implementation; host tests and benchmarks do not establish device acceptance.
- Archive only after implementation and verification pass: `openspec archive "bolt-ios-batched-native-table-decoding"`.
