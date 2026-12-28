# Proposal

## Why

The canonical `PlayerState.save()` implementation writes to a fixed sibling
`<save>.tmp` path using `open(tmp, "w")` and replaces `<save>` with it. A
symlink at `<save>.tmp` is opened and followed, letting a save write JSON
outside the configured private runtime directory and publish a symlink at the
campaign path. Reproducing this against the real `PlayerState.save()` under
`ios-revival` returned `saved=True` while overwriting an outside fixture and
turning `campaign.json` into a symlink.

## What Changes

- Replace the fixed `<save>.tmp` staging path with a unique `mkstemp` regular
  staging file in the validated save directory, so stale sibling `<save>.tmp`
  symlinks are never opened, followed, or modified.
- Fail closed before staging if the target save path is a symlink, any parent
  directory escapes containment via symlink, or the resolved path lies outside
  an allowed private runtime root.
- Flush and `fsync` staged bytes before `os.replace`, unlink the staging file
  on any pre-publication error, and keep `os.replace` as the commit boundary so
  post-replace durability checks never cause memory/disk split-brain.
- Extract a dedicated stdlib-only `SaveFileStager` protocol and concrete
  `AtomicSaveStager` (`source/server/save_staging.py`) injected into
  `PlayerState`, preserving canonical JSON/overlay/mode/`dirty` semantics and
  CQRS read-only query isolation.
- Add focused iOS and legacy regressions for stale `<save>.tmp` symlinks,
  symlinked targets/parents, root escapes, pre-publication failure rollback,
  and CQRS read-only boundaries.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ios-server`: Add `ContainCampaignSaveStaging` requiring contained unique
  staging, symlink non-following, fail-closed target/parent/root checks, and
  atomic rollback on pre-publication failure across all canonical iOS saves.

## Impact

- Production:
  - New stdlib-only persistence module: `source/server/save_staging.py`.
  - Updated canonical save boundary: `source/server/player_state.py`, plus iOS
    composition-root wiring (`source/server/ffbe_state.py` /
    `source/ios_server/engine.py`) and `source/server/offline_menu.py`
    (`new_game` forwarding existing `state.player._stager`) without importing
    `ios_server` into `player_state.py`.
- Tests:
  - New focused unit/parity suite: `source/exvius/test_player_state_save.py`
    (covering both `ios-revival` and `legacy` profiles with synthetic state).
  - Updated/verified integration suites: `source/exvius/test_ios_server.py`,
    `source/exvius/test_offline_menu.py`,
    `source/exvius/test_ios_campaign_upgrade.py`,
    `source/exvius/test_ios_request_staging.py`,
    `source/exvius/test_summon_transactions.py`,
    `source/exvius/test_ios_hosting.py`, and
    `source/exvius/test_ios_connectivity.py`.
- Compatibility: Native and legacy save JSON, overlay semantics, and `bool`
  save-return contracts remain unchanged.
- Non-goals: Other standalone `.tmp` writers (`exvius_events.py`,
  `exvius_raid_progress.py`, `battle_content.py`), campaign balancing, public
  APIs, certificate identity, asset delivery, profile selection, and
  physical-iPhone acceptance.
