# Proposal

## Why

The explicit native iOS `prepare-data` path spends most of its measured table-build time decoding the same independent encrypted master rows in separate transformation and output-validation passes. On the actual shared Global-1167 corpus, `native_tables.build()` (which wraps the same `build_localized()`, `build_masters()`, `resolve_masters()`, and `validate()` stages invoked by `prepare_data()`) took 7.223 s median in five fresh Python 3.12 workers (7.160–7.341 s); an immediate repeat took 7.190 s (7.122–7.271 s). The affected path is `macos_ios_server.py prepare-data` through `ios_server.preparation.prepare_data()` into `ios_server.native_tables` (`build_masters()`, `validate()`, and the `build()` wrapper) and `ios_server.table_codec`.

## What Changes

- Add a bounded, batch-oriented native master-row decoder that reuses the existing cryptography backend across independent CBC/ECB records while retaining per-record base64, alignment, padding, JSON-shape, and full-output validation.
- Keep `table_codec`'s current helper contracts and provide a narrow `MasterRowDecoder` protocol with a serial oracle for tests. `native_tables.build()` will use the batched decoder by default through an optional keyword-only collaborator.
- Add BDD parity and malformed-input coverage across batch boundaries, plus prepared-table integration coverage. Preserve exact output bytes, versions, checksums, localized indexes, atomic publication, and `verify-data` read-only behavior.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

- **Measured workload:** Five sequential fresh workers collected the current 364-table source corpus (381,364,482 input bytes), then timed one `native_tables.build()` and an immediate repeat using the same source bytes, generation, labels, provisional economy settings, and version floors. Input collection took 1.306 s median (1.295–1.310 s). Each build returned 364 tables totaling 381,809,642 bytes. OS filesystem caches were not flushed. A separate `cProfile` pass attributed 1,116,742 calls to `cbc_decrypt()` and 219 full-master validation calls; instrumentation time is not mixed with the latency results. Three fresh-process `tracemalloc` runs measured a 424,642,272-byte peak and 382,010,782 bytes retained after one build. These are component timings and traced Python allocations, not whole-command time, RSS, or iPhone latency.
- **Affected production path:** `source/exvius/macos_ios_server.py` → `source/ios_server/cli.py` → `source/ios_server/commands.py` → `source/ios_server/preparation.py::prepare_data()` → `source/ios_server/native_tables.py::build_masters()` / `validate()` (and `native_tables.py::build()`, plus `source/ios_server/update_tables.py::prepare()` when update policy is active) → `source/ios_server/table_codec.py`.
- **Affected tests:** `source/exvius/test_ios_full_tables.py`, `source/exvius/test_ios_preparation.py`, and focused decoder scenarios added beside the current table-codec coverage.
- **Target:** On the same corpus and host, reduce both first and repeated `native_tables.build()` medians by at least 20% against a paired fresh baseline and to 5.8 seconds or less, while keeping peak traced allocations at or below 1.05× the paired baseline. Every output path, version, byte, checksum, localized index, and validation failure must match the serial decoder oracle.
- **Dependencies and compatibility:** No new dependency. Keep CLI/JSON output, source-compatible preparation callers, manifests, native bytes, Android/browser behavior, and legacy profile behavior unchanged. `verify-data` remains read-only and performs complete validation.
- **Non-goals:** No edits to shared campaign state, asset delivery, source-table freshness checks, CPK hashing, preparation scope, manifests, save formats, or gameplay rules.
