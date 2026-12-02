# Proposal

## Why

The native iOS Drop Rates request rebuilds and configures the full replay-selected banner list to render one requested banner while holding the canonical state lock. On Python 3.12.13, a read-only synthetic progressed-campaign workload measured a 24.48 ms warm request median; timing `ffbe_gacha.all_banners()` inside that request measured 15.06 ms median. The request produced the same 359,200-byte page on every repetition and left campaign data, save bytes, and RNG unchanged.

## What Changes

- Add a narrow, per-request banner lookup for the requested replay-eligible rates page. Recompute eligibility from the current campaign and clock, and configure only the matching banner.
- Keep the existing renderer, native form/query adapter, state lock, no-ID index page, missing-banner response, and legacy selection behavior.
- Add BDD coverage comparing the targeted result and rendered HTML against the current full-list lookup, including replay changes, concurrent reads under the existing lock, and query immutability.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This is an internal optimization with unchanged observable requirements; `.openspec.yaml` sets `skip_specs: true`.

## Impact

- Production path: `source/exvius/macos_ios_server.py start` → `ios_server.cli` → `ios_server.service.Service.start()` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize()` → `capture_server.Handler._cdn_fetch()` → `ios_server.rates_delivery.serve()` → `source/server/gacha_rates.py page()` → the selected-banner lookup in `source/server/ffbe_gacha.py` and replay selection in `source/server/revival_summons.py`.
- Expected production/test touchpoints: `source/server/gacha_rates.py`, `source/server/ffbe_gacha.py`, `source/server/revival_summons.py`, `source/exvius/test_ios_rates.py`, with `source/exvius/test_ios_summons.py` as the replay-policy oracle. No dependency, CLI, save, wire-format, or asset-preparation changes.
- The baseline was 616.82 ms cold (7 fresh workers, 611.04–627.48 ms), 24.48 ms warm (7 workers × 15 repeats, 24.05–25.02 ms), and 3,513,720 bytes median warm-request peak traced allocations (3 workers). A 7-worker component probe measured `all_banners()` at 15.06 ms median (14.75–30.68 ms); cProfile confirmed full-list configuration as a hotspot but its instrumented time is excluded from latency statistics. These host measurements do not establish TLS, network, or physical-iPhone latency.
- Implementation targets: warm native detail-request median at most 19.5 ms and at least 20% below a paired baseline; cold first-request median no more than 1.05× its paired baseline; warm-request peak traced allocations no more than 75% of paired baseline. Preserve exact HTML bytes, status, headers, and read-only state behavior.
- Non-goals: caching replay eligibility or rendered pages across requests, changing summon rules/catalogues, optimizing the no-ID index, changing query locking, or claiming a device speedup from host measurements.
