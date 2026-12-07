# Proposal

## Why

Native iOS exploration loads reach `battle_content.field_mission_bundle()` inside the canonical request path. Seven fresh Python 3.12 workers measured a 131.0 ms application-cache-cold projection and a 19.0 ms warm median; a separate warm profile attributed repeated full-table scans to field-group selection and monster-parts indexing. This is a host-side projection measurement, not an encrypted HTTP or iPhone timing.

The affected path is `macos_ios_server.py start` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize(prepared=True)` → `capture_server.Handler.do_POST()` under `STATE_LOCK` → `battle_content.field_mission_bundle()` → `revival_exploration.field_bundle()` → `battle_content.derive_mission()` and `revival_exploration.encounter_rows()`.

## What Changes

- Add bounded secondary row indexes owned by the process-local `IndexSource` for repeated battle-group and monster-parts lookups used by native field encounter projection.
- Keep the generic `Source` scan behavior available to alternate and test sources; use immutable row references and preserve current source order, filtering, and output copies.
- Add BDD coverage for serial-oracle reply parity, query purity, concurrent access, failure cleanup, and the paired performance target.

The optimization is internal. Native reply fields and bytes, campaign state, save behavior, gameplay RNG, and legacy profile behavior remain unchanged. No dependency is added.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

- **Production path:** `source/exvius/macos_ios_server.py` → `source/ios_server/hosting.py` → `source/ios_server/engine.py` → `source/server/capture_server.py` → `source/server/battle_content.py` → `source/server/revival_exploration.py`.
- **Planned implementation and BDD coverage:** `source/server/battle_content.py`, `source/server/revival_exploration.py`, `source/exvius/test_ios_authored_content.py`, `source/exvius/test_ios_exploration_loot.py`, and the relevant read-only/dispatch scenarios in `source/exvius/test_ios_server.py`.
- **Measured workload:** one synthetic iOS exploration projection returned 195 native encounter rows from four enemy slot rows across three distinct battle groups and two monster-part identities; compact JSON size was 48,521 bytes, measured after timing. The seven workers each made twelve warm repeats after the first cold call.
- **Baseline:** cold median 130.98 ms (130.29–132.04 ms); warm per-worker median 19.04 ms (18.83–19.50 ms), with all warm calls spanning 17.29–23.54 ms. One separately traced warm projection peaked at 3,869,125 traced Python bytes. Cold means application-cache-cold with OS file caches left warm. The timed function excludes HTTP, encryption, request-lock wait, JSON encoding, and device rendering.
- **Implementation targets, not measured gains:** at least 30% lower paired warm projection median and no more than 13 ms on the same fixture; cold projection no more than 1.10× its paired baseline; warm per-call traced peak at most 2.4 MB; added retained index allocation at most 8 MiB. Require exact reply parity and no campaign/save mutation or disk/network side effects.
- **Compatibility and non-goals:** preserve GET/HEAD, encrypted request/reply, asset bytes and metadata, campaign state, RNG, save/retry behavior, profile selection, Android/browser behavior, legacy behavior, explicit preparation, and existing path/security checks. Do not add a result cache or change any wire or CLI contract.
