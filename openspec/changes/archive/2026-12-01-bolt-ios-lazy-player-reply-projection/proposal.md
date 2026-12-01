# Proposal

## Why

In the measured iOS engine path, ordinary dictionary replies with no player-state group still build and discard the complete player projection before returning unchanged. On a synthetic 100-unit campaign this cost a 0.841 ms warm median and 146,045 bytes of peak traced Python allocations; the affected path is the encrypted gameplay request pipeline from `macos_ios_server.py` through `ios_server` to `ffbe_pipeline` and `PlayerState.apply_to_reply()`.

## What Changes

- Add an iOS-only eligibility gate before constructing player groups for untagged ordinary replies once the base and active feature-conditional master caches are warm. On the warm safe path, preserve NRG settlement (`settle_nrg()`), owned-beast switch synchronization (`_sync_beast_switches()`), and `revival_update.settings()` validation so progressed campaigns (with espers, accepted map quests, `ios_revival_update` / Guide, NV EX units, Brave-Shift loadouts, and existing special parties) stay eligible; fall back to full `groups()` when cold-cache master reads are still needed, `inventory.items` is missing or non-list, or `reply_id` enters an action-specific projection branch (`4uCSA3ko`, class-up, enhancement, or `Q7jV6pno`), while retaining the existing state lock.
- Preserve reply bytes, return identity where currently observable, save behavior, engine state, and the legacy profile; add focused BDD and integration coverage for eligible base/progressed saves and ineligible fallback replies.
- Keep this as an internal optimization with no change to externally observable requirements.

## Capabilities

### New Capabilities

### Modified Capabilities

No spec-level requirement changes. `.openspec.yaml` sets `skip_specs: true` because this change preserves the existing reply contract and alters only internal work.

## Impact

- Production path: `source/exvius/macos_ios_server.py` → `source/ios_server/` request hosting → `source/server/capture_server.py` (`Handler.do_POST` under `STATE_LOCK`) → `source/server/ffbe_pipeline.py` (`apply_to_reply` step) → `source/server/player_state.py` (`PlayerState.apply_to_reply`) and `source/server/revival_guide.py` (`caches_warm`).
- Tests: focused coverage near `source/exvius/test_ios_party_equipment.py`, encrypted request integration coverage in `source/exvius/test_ios_server.py`, and a legacy-profile regression check.
- Target: in paired measurements on both the synthetic base 100-unit workload and a progressed 100-unit workload (with owned beasts, map quests, `ios_revival_update`, NV EX, and a special party), reduce warm projection-plus-JSON median to at most 0.15 ms with warm peak traced allocations at most 8 KiB, while preserving paired application-cache-cold parity (the cold call continues through full projection with unchanged cold master reads and latency within normal paired variance). On the warm safe path, preserve NRG settlement, beast switch synchronization, and update-policy validation while avoiding discarded unit, equipment, party, quest, Guide, and recipe projections. These are implementation targets, not measured gains.
- No dependency, wire-format, CLI, save-format, gameplay, preparation, or Android/browser behavior change is intended.
