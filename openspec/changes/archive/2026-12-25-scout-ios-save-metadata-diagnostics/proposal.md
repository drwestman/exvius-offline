# Proposal

## Why

`status` currently reports a syntactically valid iOS save with malformed canonical metadata as present and error-free, but gameplay initialization reaches `PlayerState.__init__` and fails with an uncaught `TypeError`. A read-only probe through `Engine.initialize()` reproduced this with the synthetic save `{"version":2,"meta":{"overlay":42}}`; the save remained byte-for-byte unchanged. Diagnostics should identify the unusable save before gameplay startup, without importing the engine loader or repairing/quarantining it.

## What Changes

- Add a pure canonical-save metadata validation seam shared by the read-only iOS diagnostics and canonical `PlayerState.load()`.
- Validate the metadata and overlay-label shape before engine startup; report an actionable `ValueError` rather than an unhandled shape error.
- Preserve query isolation and save bytes, and add regressions for diagnostics, startup rejection, valid metadata, and both iOS and legacy loader behavior.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: diagnostics report malformed canonical save metadata without mutation or engine imports.
- `server`: canonical player-state loading rejects malformed metadata explicitly and preserves the source save.

## Impact

- **Execution path:** `source/exvius/macos_ios_server.py status/doctor/start/init-campaign` → `source/ios_server/cli.py` and `ios_server.queries._saved()` / `ios_server.engine.Engine.initialize()` → `source/server/capture_server.py` → `source/server/player_state.py::PlayerState.load()` / `PlayerState.__init__`.
- **Production and tests:** `source/ios_server/queries.py`, new `source/server/state_validation.py`, `source/server/player_state.py`, and focused cases in `source/exvius/test_ios_server.py`, `source/exvius/test_ios_hosting.py`, and `source/exvius/test_local_game.py`.
- No wire, CLI, save-format, dependency, asset, or gameplay changes are intended. Preserve prepared content, campaign data, and existing worktree changes. Physical-iPhone validation is not implied by host tests.
