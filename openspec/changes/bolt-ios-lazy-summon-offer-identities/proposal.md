# Proposal

## Why

Opening the native Summon screen makes the replay planner canonicalize offer identity for every catalogue row, even when a row's selector key cannot collide. In seven fresh workers, the read-only `ffbe_gacha.all_banners()` plus JSON-encoding workload measured 698.238 ms median cold (687.564–705.849) versus 5.911 ms warm per-worker median (5.852–5.960); cProfile attributed 307.088 ms of its separate instrumented cold run to 1,342 offer-identity JSON encodings. This is a host-side list-builder measurement, not an encrypted round trip or iPhone timing.

## What Changes

- Build and retain offer identities only for non-alias banner rows whose existing selector key is shared, preserving the current bounded, one-catalogue process cache.
- Keep replay selection, offer equality, full-list callers, state locking, and serialized output unchanged; add BDD and encrypted-query parity coverage.
- Do not add a disk cache, dependency, prewarming step, or behavior/specification change.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

- Production path: `source/exvius/macos_ios_server.py start` → `ios_server.cli` → `ios_server.service.Service.start()` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize(prepared=True)` → `ios_server.game_http.handler()` → canonical `capture_server.Handler.do_POST()` / `_handle()` under the existing `STATE_LOCK` → `ffbe_pipeline.reply_pipeline()` → `ffbe_gacha.serve_gacha_info()` → `ffbe_gacha.all_banners()` → `revival_summons.plan()`.
- Planned touchpoints: `source/server/revival_summons.py` and focused BDD coverage in `source/exvius/test_ios_summons.py`. The shared engine's legacy path, request/reply fields, query immutability, saves, RNG, and CLI contracts remain unchanged.
- Baseline workload: the checked-in catalogue produced 1,342 source banner rows, 13 selected banner rows, and 94,537 serialized bytes for the measured fixed synthetic replay state. Across seven fresh workers, cold list-builder plus serialization was 698.238 ms median (687.564–705.849); warm per-worker medians were 5.911 ms (5.852–5.960). The OS file cache was not flushed, and imports were outside the timer.
- Implementation targets: cold list-builder plus serialization at most 630 ms median and at least 10% below a paired fresh-process baseline; warm median no more than 5% above its paired baseline; exact serialized bytes and selected IDs across current and historical replay fixtures. These are host-side gates, not projected production gains or physical-device claims.
- No dependencies or save migration. Capability deltas are empty because observable requirements do not change; `.openspec.yaml` sets `skip_specs: true`.
- Non-goals: changing summon eligibility, replay policy, legacy catalogue behavior, moving work into startup, caching campaign/time-dependent selection, or claiming an end-to-end iPhone speedup from this inner-path benchmark.
