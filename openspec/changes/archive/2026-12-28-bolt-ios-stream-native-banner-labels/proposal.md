# Proposal

## Why

Prepared iOS startup (`start`), `verify-data`, and `check-update` all run `native_inputs.inspect()` on every invocation and re-parse 104 MB of gacha JSON catalogues (~355 ms uninstrumented; 341 MB peak traced allocations because `gacha_named.json` decodes as a 170 MB UCS-2 string) plus serially hash 335+ native `.dat` tables (~164 ms), only to discard the derived `labels` after comparing the snapshot fingerprint. On the current 364-table host corpus, inspection took a 728 ms median first call (719–840 ms) and peaked at 427 MB of traced Python allocations.

## What Changes

- Record full-byte SHA-256 digests of all banner catalogue source files (`gacha_{catalogue,community,named,authored,deals,standard}.json` and present `summon/full/<id>.json` files from `LATE_JP_BANNER_IDS`) in `provenance['documents']` during full native input collection/inspection, and bump `PIPELINE_VERSION` from `10` to `11` (**BREAKING** for pre-change prepared table snapshots: existing snapshots report stale once and require a single `prepare-data` run).
- Add a narrow read-only snapshot-verification seam (`native_inputs.inspect_against_snapshot()`) used by `verify-data`, `check-update`, and `open_prepared()`. It containment-checks and full-byte SHA-256/MD5 hashes every `.dat` table, every metadata document, and every banner source JSON, plus checks `VERSION_TABLE_XML`, `PIPELINE_VERSION`, `REVIVAL_COMMIT`, and saved economy/update settings; when every input matches the cryptographically verified `snapshot.manifest`, it skips re-parsing the 104 MB of gacha JSONs, 21 shipped text tables, `F_MEDAL_EXCHANGE_MST`, and `native_text.plan()`. On any mismatch, missing snapshot, or custom injected loader/reader, it fails closed to the full inspection path.
- Parallelize read-only file hashing across a bounded 4-worker pool behind a narrow `TableFileHasher` protocol with deterministic result ordering and cancel-and-drain abort on failure (mirroring `upfront_resources.py`).
- Add parity, same-size/same-mtime edit detection (`.dat`, `DOCUMENTS`, primary `gacha_*.json`, and `summon/full/*.json`), malformed-input fallback, containment, concurrent-abort, `updated=True` promo-unit remap, read-only audit, and bounded-memory BDD coverage.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: Verify read-only native table inputs against cryptographically verified snapshot provenance using full-byte concurrent hashing before falling back to full banner/text parsing, bounding temporary inspection memory and latency while preserving exact provenance, freshness, and label parity.

## Impact

- **Production paths:**
  - Startup: `source/exvius/macos_ios_server.py start` → `ios_server.cli.serve()` → `ios_server.service.Service.start()` → `ios_server.hosting.Gameplay.start(lease)` → `ios_server.engine.Engine(config, prepared=True).initialize(lease=lease)` → `ios_server.preparation.open_prepared()` → `_complete_inputs(..., snapshot_manifest=...)` → `ios_server.native_inputs.inspect_against_snapshot()`.
  - Read-only queries: `verify-data` (`ios_server.preparation.verify_data()`) and `check-update` (`ios_server.update_queries.check_update()` → `DefaultSnapshotVerifier.verify_all()` → `preparation.verify_data()`).
  - Explicit command: `prepare-data` (`ios_server.preparation.prepare_data()` → `_complete_inputs(..., retain_all_tables=True)` → `native_inputs.collect()`) records the expanded banner document digests at `PIPELINE_VERSION = 11` and continues to run full `SlimBannerLabelLoader` + `native_text.plan()` + full structural validation before atomic publication.
- **Likely files:** `source/ios_server/native_tables.py` (`PIPELINE_VERSION`), `source/ios_server/native_inputs.py`, `source/ios_server/preparation.py`, `source/exvius/test_ios_native_labels.py`, `source/exvius/test_ios_preparation.py`, `source/exvius/test_ios_full_tables.py`, `source/exvius/test_ios_hosting.py`, and `source/exvius/test_ios_updater.py`.
- **Compatibility:** No CLI, encrypted request/reply, save, delivery-byte, dependency, or legacy-profile contract changes. Bumping `PIPELINE_VERSION` from `10` to `11` cleanly marks pre-change v6 snapshots stale so one explicit `prepare-data` refreshes their manifest provenance; `load_prepared()` continues to validate existing manifests without migration scripts.
- **Falsifiable implementation target:** On the same Python 3.12 host and shared 364-table corpus against a verified `PIPELINE_VERSION = 11` snapshot, reduce median first-call verified inspection (`inspect_against_snapshot()` with Vortex/sound retained tables) from 728 ms to at most **260 ms** and peak traced Python allocations from 427 MB to at most **48 MiB**, while maintaining exact provenance/fingerprint/context parity and exact full-path fallback on any input change. These are targets, not measured implementation gains; the host probe is not a full startup or physical-iPhone benchmark.
- **Non-goals:** Do not add third-party packages, persistent sidecar caches, mtime/size freshness shortcuts, or unverified snapshot trust; do not alter banner eligibility, campaign policy, or `banner_inputs.py` in this change; do not claim a physical-iPhone speedup from host benchmarks.
