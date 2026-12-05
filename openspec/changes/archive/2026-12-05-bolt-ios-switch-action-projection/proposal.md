# Proposal

## Why

The native encrypted `UpdateSwitchInfoRequest` (`mRPo5n2j`) spends warm time building a full player-state projection that its existing iOS action policy does not merge into the reply. On a synthetic 100-unit campaign, the seven-worker baseline measured 5.044 ms median per warm request (5.030–5.086 ms across worker medians); cProfile saw one `PlayerState.groups()` call. An in-memory effects-only probe measured 3.917 ms (3.893–3.968 ms), 22.4% lower, with identical decrypted reply bytes, campaign/save state, dirty flags, and global RNG. The path is the iOS Manage Party exit sequence; these host measurements do not establish iPhone latency.

## What Changes

- Add a warm, iOS-only fast path for `mRPo5n2j` that avoids materializing discarded player groups when the existing projection safety checks allow it.
- Preserve the action's existing identity/favourite reply transformation, NRG settlement, beast-switch synchronization, iOS update-settings validation, command mutation, and save-before-publish order. Fall back to the full projection when the safety checks fail.
- Keep the action policy, encrypted reply, legacy profile, save format, dependencies, and externally visible behavior unchanged; add BDD and encrypted integration coverage for parity, fallback, effects, persistence failure, and retries.

## Capabilities

### New Capabilities

<!-- None. -->

### Modified Capabilities

<!-- None. This is internal computation reuse with no requirement change. -->

## Impact

- **Production path:** `source/exvius/macos_ios_server.py start` → `source/ios_server/cli.py` → `source/ios_server/service.py::Service.start` → `source/ios_server/hosting.py::Gameplay.start` → `source/ios_server/engine.py::Engine.initialize` → `source/ios_server/game_http.py` → `source/server/capture_server.py::Handler.do_POST` (under `STATE_LOCK`) → `source/server/ffbe_pipeline.py::reply_pipeline` → `source/server/player_state.py::PlayerState.apply_to_reply` → `source/server/revival_party_projections.py::filter_reply_groups`.
- **Expected implementation and test files:** `source/server/player_state.py`, `source/server/revival_party_projections.py`, `source/exvius/test_ios_party_equipment.py`, and encrypted request integration coverage in `source/exvius/test_ios_server.py` (with native transport regression checks in `source/exvius/test_ios_hosting.py`).
- **Compatibility:** No API, encrypted JSON, reply ordering, CLI output, save schema, dependency, preparation behavior, or legacy behavior changes. The command still mutates and persists through the canonical pipeline; only unused reply-group construction is skipped on the eligible warm path.
- **Implementation success targets:** On the same 100-unit synthetic request, reduce the paired warm median by at least 20% and to at most 4.0 ms, with byte-identical decrypted replies and unchanged campaign/save/RNG effects. Keep the application-cache-cold first request within 5% of a freshly measured paired baseline by retaining full projection when the existing safety checks require it. Traced allocations were about 251 KB for both baseline and probe, so this proposal makes no memory-reduction claim.
- **Non-goals:** Changing switch semantics, action policy output, player-group content, NRG or beast effects, state locking, persistence guarantees, other request IDs, cross-request caches, shared query behavior, Android/browser behavior, or physical-device configuration.
