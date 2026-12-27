# Tasks

## 1. RED — Reproduce unsafe staging

- [ ] 1.1 Add a failing `source/exvius/test_ios_server.py` regression that creates
  a real save directory with a symlink at the canonical staging path, calls the
  real `PlayerState.save()` in a disposable iOS-profile runtime, and verifies the
  outside fixture remains unchanged, the campaign path remains non-symlinked, and
  save reports failure. Verify via
  `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [ ] 1.2 Add legacy parity coverage in `source/exvius/test_macos_emulator.py`
  with synthetic state and assert fixed staging paths cannot redirect a legacy
  save outside its private save directory. Verify via
  `.venv-ios/bin/python -B source/exvius/test_macos_emulator.py`.

## 2. GREEN — Contain and durably publish saves

- [ ] 2.1 Implement secure unique staging in `source/server/player_state.py`
  and preserve the existing canonical JSON/overlay serialization. Verify the
  RED symlink regressions now pass.
- [ ] 2.2 Keep save staging failure before `os.replace` authoritative for existing
  player state and save bytes. Verify with focused success/failure cases in
  `source/exvius/test_ios_server.py`.
- [ ] 2.3 Add a narrow filesystem protocol/helper seam for staging only if needed
  to make deterministic write/replace/fsync failures testable; verify no HTTP,
  engine, or CQRS diagnostics dependency is introduced.

## 3. Transaction and profile regressions

- [ ] 3.1 Run affected iOS transaction suites for summon, mission repeat, and
  save-failure retry behavior:
  `.venv-ios/bin/python -B source/exvius/test_summon_transactions.py` and
  `.venv-ios/bin/python -B source/exvius/test_mission_repeat.py`.
- [ ] 3.2 Run iOS campaign and server foundation suites:
  `.venv-ios/bin/python -B source/exvius/test_ios_campaign_upgrade.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [ ] 3.3 Run legacy synthetic emulator coverage:
  `.venv-ios/bin/python -B source/exvius/test_macos_emulator.py`.

## 4. Foundation integration

- [ ] 4.1 Run `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py` to verify
  lifecycle and native transport remain unchanged.
- [ ] 4.2 Run `.venv-ios/bin/python -B source/exvius/test_ios_request_staging.py`
  to verify request-local isolation and state locking remain intact.
- [ ] 4.3 Run `.venv-ios/bin/python -B source/exvius/test_ios_campaign_upgrade.py`
  again with save-staging changes to verify backup/publish ordering remains intact.

## 5. Diff hygiene

- [ ] 5.1 Run `git diff --check -- openspec/changes/scout-ios-save-temp-symlink`
  and confirm no trailing whitespace or conflict markers in the change.
- [ ] 5.2 Run `git --no-pager status --short` and confirm only the Scout change
  was added or modified within OpenSpec scope, preserving unrelated existing
  worktree changes.

## Workflow follow-up

- Perform manual physical-iPhone validation of a save, process restart, and
  replay of a previously failed gameplay transaction after implementation.
- Run the apply workflow and implementation verification only after review.
- Archive the change with `openspec archive "scout-ios-save-temp-symlink"` only
  after implementation and verification pass.
