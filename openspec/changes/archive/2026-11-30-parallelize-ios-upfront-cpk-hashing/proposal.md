# Proposal

## Why

Every prepared iOS gameplay startup (`start`), explicit preparation (`prepare-data`), and read-only freshness verification (`verify-data`) runs `ios_server.upfront_resources.collect()`, which sequentially reads and SHA-256 hashes all selected CPK archives (~440 distinct files totaling 5,339,287,450 bytes in the shared corpus; 439 files / ~5.24 GB when Vortex resource `6108101` is excluded). Independent verification against `source/out/browser-data` confirms this serial loop takes ~2.27–2.34 s median (`5,329` SHA-256 `update` calls taking ~1.58 s and `5,769` 1 MiB file reads taking ~0.62–0.67 s), making upfront CPK hashing a measurable host-side startup and verification bottleneck that can be parallelized safely without weakening full-byte integrity checks.

## What Changes

- Introduce a narrow SOLID/CQRS hashing boundary in `source/ios_server/upfront_resources.py`: frozen `CpkInput` and `FileFacts` DTOs, a `CpkFileHasher` protocol, and a default `StreamingCpkFileHasher` that revalidates path containment before opening, streams 1 MiB chunks, counts actual bytes read (never `stat` size), and computes SHA-256.
- Refactor `upfront_resources.collect()` to keep master-table parsing, overlay-before-root selection, containment validation, duplicate-key checks, and missing-resource reporting on the caller thread, then hash selected `CpkInput` entries concurrently with a bounded four-worker sliding window (at most 4 active workers, 4 in-flight futures, 4 open descriptors, and ~4 MiB of live read buffers) before assembling immutable provenance records in the original resource-row/locale order.
- Enforce strict fail-fast cancellation and worker cleanup on hash errors so no partial provenance escapes and mutating commands (`prepare-data`) never publish or alter existing snapshots when hashing fails.
- Preserve zero-caching full-byte re-hashing on every call, read-only query isolation (`verify-data` performs no writes, locks, sockets, or engine imports), source-compatible caller signatures (`hasher` optional keyword-only dependency injection), and manifest/schema/pipeline stability.
- Extend BDD test coverage in `source/exvius/test_ios_foreground_cpk_download.py` (and integration coverage in `source/exvius/test_ios_full_tables.py` and `source/exvius/test_ios_incremental_versioning.py` where needed) for serial-oracle parity, short final chunks, zero-byte rejection, overlay precedence, deterministic ordering under out-of-order completion, the 4-worker concurrency ceiling, worker-failure abort/retry, and same-size/same-mtime edit detection.

## Capabilities

### New Capabilities

<!-- None; bounded concurrent upfront CPK hashing extends the existing native iOS server capability. -->

### Modified Capabilities

- `ios-server`: Add bounded four-worker concurrent full-byte upfront CPK hashing and injectable `CpkFileHasher` contract requirements while preserving existing upfront CPK provenance, ordering, containment, zero-cache freshness, and read-only query invariants.

## Impact

- **Affected code**: `source/ios_server/upfront_resources.py` (only production module modified); test suites `source/exvius/test_ios_foreground_cpk_download.py`, `source/exvius/test_ios_full_tables.py`, and `source/exvius/test_ios_incremental_versioning.py`.
- **Affected execution paths (source-compatible, no caller edits required)**:
  - `macos_ios_server.py start` → `cli.main()` → `cli.serve()` → `Service.start()` → `Gameplay.start()` → `Engine(config, prepared=True)` / `Engine.initialize(lease=lease)` → `preparation.open_prepared()` → `_complete_inputs()` → `upfront_resources.collect()`
  - `macos_ios_server.py prepare-data` → `cli.main()` → `commands.prepare()` → `preparation.prepare_data()` → `_complete_inputs()` → `upfront_resources.collect()`
  - `macos_ios_server.py verify-data` → `cli.main()` → `commands.prepare()` → `preparation.verify_data()` → `_complete_inputs()` → `upfront_resources.collect()`
- **Dependencies & compatibility**: Standard library only (`concurrent.futures`, `dataclasses`, `typing.Protocol`). No manifest schema change, no `PIPELINE_VERSION` change, no CLI JSON contract change, no shared engine or legacy profile changes.
- **Performance target**: At least 20% faster than a paired sequential baseline and ≤1,870 ms cold / ≤1,850 ms warm median on the 440-file corpus (verified read-only 4-in-flight sliding window achieved ~811 ms median vs. ~2,274 ms sequential and ~1,142 ms lockstep batches of 4).
