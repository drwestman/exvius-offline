# Proposal

## Why

The canonical `PlayerState.save()` implementation writes to a fixed sibling
`<save>.tmp` path. A symlink at that temporary path is opened and followed, so
disposable saves and the live private save area can publish a symlink or write
JSON outside the configured private runtime directory. The real iOS/legacy
profile save writer reproduced this with `saved=True`, while the outside
fixture received save JSON and the campaign path became a symlink.

## What Changes

- Replace the fixed temporary-save path with a unique, contained staging file
  in the save directory.
- Reject or unlink untrusted staging symlinks before opening, and publish only
  through a regular-file atomic replacement with flushed staging data and
  directory metadata.
- Preserve canonical save JSON/overlay semantics, legacy behavior, save-failure
  rollback, and iOS campaign state authority.
- Add focused regressions for symlink escapes, stale staging paths, replacement
  success/failure, and legacy parity.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ios-server`: Persistence SHALL contain staging and publication under the
  private runtime, preserve the previous save on publication failure, and leave
  no outside write or published save symlink.

## Impact

- Production: `source/server/player_state.py`; possibly `source/server/ffbe_state.py`
  and iOS transaction callers only where save staging semantics are shared.
- Tests: `source/exvius/test_ios_server.py`, `source/exvius/test_macos_emulator.py`,
  `source/exvius/test_summon_transactions.py`, and `source/exvius/test_mission_repeat.py`
  for iOS/legacy parity and save failure behavior.
- Compatibility: Native and legacy save JSON remain unchanged. Legacy entrypoints
  retain the canonical save format and save-failure behavior.
- Non-goals: Campaign balancing, public APIs, certificate identity, asset
  delivery, profile selection, and physical-iPhone acceptance.
