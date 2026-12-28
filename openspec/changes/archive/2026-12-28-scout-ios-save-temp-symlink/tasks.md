# Tasks

## 1. RED — Reproduce unsafe staging and containment gaps

- [x] 1.1 Create `source/exvius/test_player_state_save.py` with failing
  synthetic-state regressions covering: (a) a pre-existing `<save>.tmp` symlink
  to an outside file (assert outside file stays untouched, `<save>` stays a
  regular file, and `save()` succeeds without following `<save>.tmp`), (b)
  symlinked save target, symlinked save parent, and paths escaping an injected
  `allowed_root` (assert `save()` returns `False`, outside file untouched, prior
  save bytes and `dirty` flag preserved), and (c) pre-replace write/`fsync`/
  `os.replace` failure cleanup and post-replace dir-`fsync` non-split-brain
  behavior. Verify the stale-symlink and containment cases fail before the fix
  via `.venv-ios/bin/python -B source/exvius/test_player_state_save.py`.
- [x] 1.2 Add an iOS-profile end-to-end save containment test in
  `source/exvius/test_ios_server.py` (exercising `InitializeCampaign` /
  `Engine` with `allowed_root` wiring, `copy.deepcopy(player)` preservation, and
  CQRS check that `ios_server.queries` does not import `save_staging` or
  `player_state`). Verify it fails before implementation via
  `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.

## 2. GREEN — Implement `save_staging.py` and wire `PlayerState`

- [x] 2.1 Implement stdlib-only `source/server/save_staging.py` with
  `SaveFileStager` protocol (`write_text_atomic`), `AtomicSaveStager`
  (`allowed_root`, symlinked target/parent/ancestor rejection, `mkstemp` unique
  staging in validated directory, `flush` + `os.fsync`, `os.replace` commit
  boundary, pre-replace staging cleanup, best-effort post-replace dir `fsync`,
  and `__deepcopy__` safety), and `DEFAULT_SAVE_STAGER`. Verify unit tests in
  `source/exvius/test_player_state_save.py` pass via
  `.venv-ios/bin/python -B source/exvius/test_player_state_save.py`.
- [x] 2.2 Wire optional `stager: SaveFileStager | None = None` into
  `PlayerState.__init__`, `PlayerState.load`, and `PlayerState.save` in
  `source/server/player_state.py` (preserving canonical JSON `indent=1`, overlay
  `force` semantics, `ephemeral`/`frozen` non-writing guard, bare-filename
  handling, and `dirty` flag behavior), and wire
  `AtomicSaveStager(allowed_root=data_paths.STATE_DIR)` in
  `source/server/ffbe_state.py` for `ios-revival` without importing `ios_server`
  into `player_state.py`. Verify
  `.venv-ios/bin/python -B source/exvius/test_player_state_save.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_server.py` both pass.

## 3. Legacy and transaction regressions

- [x] 3.1 Verify legacy save/new-game/rollback parity with
  `.venv-ios/bin/python -B source/exvius/test_offline_menu.py` and legacy-profile
  cases inside `.venv-ios/bin/python -B source/exvius/test_player_state_save.py`.
- [x] 3.2 Run summon transaction and iOS campaign upgrade suites to confirm
  canonical transaction rollback and backup/publish ordering remain intact:
  `.venv-ios/bin/python -B source/exvius/test_summon_transactions.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_campaign_upgrade.py`.

## 4. Foundation integration

- [x] 4.1 Run `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py` to verify
  hosting lifecycle and native transport remain unchanged.
- [x] 4.2 Run `.venv-ios/bin/python -B source/exvius/test_ios_request_staging.py`
  to verify request-local candidate staging and state locking remain intact.

## 5. Validation and diff hygiene

- [x] 5.1 Run `openspec validate "scout-ios-save-temp-symlink" --strict` and
  `git diff --check` to confirm strict spec validity and clean formatting.
- [x] 5.2 Run `git --no-pager status --short` and confirm only scoped files
  (`source/server/save_staging.py`, `source/server/player_state.py`,
  `source/server/ffbe_state.py`, `source/server/offline_menu.py`, targeted
  tests including `source/exvius/test_offline_menu.py`, and the OpenSpec
  change) are modified.

## Workflow follow-up

- Perform manual physical-iPhone validation of a save, process restart, and
  replay of a previously failed gameplay transaction after implementation.
- Run `/openspec-verify-change` after implementation passes all tasks.
- Archive the change with `openspec archive "scout-ios-save-temp-symlink"` only
  after implementation and verification pass.
