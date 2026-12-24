# Proposal

## Why

Prepared gameplay startup validates every published native table in `preparation.load_prepared()`. A fresh-worker baseline against the repository's synthetic, full 364-table fixture measured a 274.075 ms median first load (273.102–277.189 ms); `cProfile` attributed 54 ms of a 129 ms profiled pass to 1,462 `Path.resolve()` calls and counted 12,342 `lstat()` calls. The repeated generation-directory resolution is avoidable host-side startup work, although the fixture is much smaller than production and does not establish an end-to-end or iPhone delay.

## What Changes

- Reuse the already validated generation directory's resolved path within one `load_prepared()` call, while retaining per-file runtime-root and generation-containment checks, full SHA-256/MD5/size verification, and native table decoding.
- Add focused BDD coverage for output parity, corrupt files, and generation-escaping symlinks; run the existing preparation, full-table, and prepared-host regression suites.
- Keep the change local to one snapshot read. Add no cross-call cache, file format, dependency, query behavior, or delivery contract.

## Capabilities

### New Capabilities

### Modified Capabilities

None. This is a purely internal path-validation optimization with unchanged requirements; `.openspec.yaml` sets `skip_specs: true`.

## Impact

- **Production path:** `source/exvius/macos_ios_server.py start` dispatches through `ios_server.cli.serve()` and `Service.start()` to `Gameplay.start()` → `Engine.initialize(prepared=True)` → `preparation.open_prepared()` → `load_prepared()`. After initialization, `source/server/capture_server.py Handler._cdn_fetch()` routes exact native table GET/HEAD requests through `ios_server.table_delivery.serve()`; that delivery path is not changed.
- **Likely implementation/test files:** `source/ios_server/preparation.py`, `source/exvius/test_ios_preparation.py`, `source/exvius/test_ios_full_tables.py`, and `source/exvius/test_ios_hosting.py`.
- **Compatibility:** No CLI/JSON, encrypted request/reply, manifest, table-byte, GET/HEAD, save, profile, or legacy behavior changes; no new dependencies. Preserve missing/corrupt snapshot errors, path containment, and read-only startup validation.
- **Falsifiable implementation target:** On the same synthetic full-registry fixture and Python environment, reduce warm `load_prepared()` median from 61.961 ms to at most 55.8 ms and fresh-worker first-load median from 274.075 ms to at most 252 ms. These are targets, not measured gains. Keep exact output parity and all containment/integrity checks.
- **Non-goals:** Reduce table validation, cache file integrity or freshness across startups, alter prepared artifacts, optimize full server startup, or claim a physical-iPhone speedup.
