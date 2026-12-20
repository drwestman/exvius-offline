# Proposal

## Why

The native iOS mission-load path can derive a battle bundle when no authored bundle is available. In a read-only host probe of the indexed content, repeated derivation took a median 11.88 ms per warm call (10.63–23.35 ms) across seven fresh processes. Wall-clock breakdown and profiling attribute the bulk of warm derivation cost to rebuilding and sorting the full `F_MONSTER_PARTS_MST` map (`parts_all`, ~5.0 ms / ~43% of warm time) plus repeatedly filtering mission phases, lottery groups, and battle-group rows. This measures the Python projection, not encrypted HTTP latency or an iPhone.

The affected path is `source/exvius/macos_ios_server.py start` → `ios_server.cli.main()` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine(prepared=True).initialize()` → `capture_server.Handler._handle()` → `battle_content.assemble()` → `derive_mission()`.

## What Changes

- Use the existing `Source`/`IndexedRows` seam (`rows_for_keys()`) to select only the mission's phases, lottery members, selected battle-group rows, and already-indexed monster-part rows (`F_MONSTER_PARTS_MST.xqartN26`) when deriving a regular mission bundle, eliminating the per-call full-table `parts_all` rebuild/sort.
- Extend bounded per-`IndexSource` row indexing only for the missing keys required by this path (`F_MISSION_PHASE_MST.qo3PECw6` and `F_BATTLE_LOTTERY_MST.c2gnh6Jd`); align the `rows_for_keys()` scan fallback with the indexed path (`None`-key exclusion and requested-key grouping order) for full Liskov substitutability.
- Add focused BDD and integration coverage for serial-output parity, multi-key ordering and `None`-key exclusion, phase-order `group_ids` preservation, `parts_all` keyed-lookup parity, cache ownership, concurrent index construction, read-only behavior, and the paired performance targets.

This is an internal optimization: do not cache mutable completed bundles or change response bytes, save/RNG behavior, filesystem writes, explicit preparation, profile selection, or legacy behavior.

## Capabilities

### New Capabilities

### Modified Capabilities

No spec-level behavior changes; `.openspec.yaml` sets `skip_specs: true`.

## Impact

- **Production and test paths:** `source/server/battle_content.py`; existing integration coverage in `source/exvius/test_ios_server.py`, `source/exvius/test_ios_authored_content.py`, and `source/exvius/test_ios_exploration_loot.py`. The existing mission-load dispatch in `source/server/capture_server.py` is the caller; no transport change is proposed.
- **Measured workload:** first eligible derivable mission from the tracked index, `IndexSource` supplied explicitly, iOS profile selected, bundle cache absent, `mode="cache"` and `write_cache=False`. Seven sequential fresh child processes each measured one initial derivation and ten repeats. The returned bundle serialized to 4,262 bytes; the separate warm traced call peaked at 3,382,711 Python-allocated bytes.
- **Baseline:** first-derivation median 120.79 ms (120.08–122.16 ms); warm-call median 11.88 ms (10.63–23.35 ms). The candidate-selection step preloaded the mission and phase tables before timing; the remaining tables were loaded on the initial derivation. OS filesystem caches were not flushed. The measurement excludes request decryption, handler lock wait, encryption, network transfer, and device rendering.
- **Falsifiable implementation targets (not measured gains):** reduce paired warm derivation median by at least 70% and to at most 3.5 ms on the same host/workload; keep first-derivation time within 1.25× its paired baseline (accounting for one-time lazy build of the four bounded indexes); add no more than 8 MiB total retained index allocation across those four indexes and keep separately measured warm traced peak at or below 2.5 MB. Compare serialized bundles byte-for-byte and verify no cache files, network access, save changes, or RNG changes.
- **Compatibility and non-goals:** no dependencies, public APIs, wire fields, encrypted envelopes, native asset delivery, campaign persistence, reward/retry receipts, gameplay RNG, path validation, startup/preparation flow, or shared legacy/Android/browser behavior changes. No claim of equivalent end-to-end or physical-iPhone speedup is made.
