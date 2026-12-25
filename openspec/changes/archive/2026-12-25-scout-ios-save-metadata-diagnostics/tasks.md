# Tasks

## 1. RED — Reproduce malformed metadata failures

- [x] 1.1 Add a foundation regression using disposable saves with malformed canonical metadata (`meta.overlay: 42`, `meta.overlay: "foo"`, `meta.overlay: null`, `meta.overlay: [1]`, `meta: null`, `meta: 42`); assert `status` and `doctor` report invalid saved data, `rotation` raises `ValueError`, exact save bytes are preserved, no files are created, and—verified in a fresh child subprocess (`self.child(...)`)—neither `player_state` nor `capture_server` is imported. Confirm it fails before the fix with `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 1.2 Add canonical-loader regressions for the same malformed metadata shapes (including a v1 save with malformed `meta`) under both `ios-revival` (`Engine.initialize()` / `PlayerState.load()`) and `legacy` (`PlayerState.load()` in CRLF-preserved `source/exvius/test_local_game.py`); require `ValueError`, no `State.player` publication, no `.corrupt-*` quarantine, and unchanged save bytes. Confirm it fails before the fix with `.venv-ios/bin/python -B source/exvius/test_ios_server.py && .venv-ios/bin/python -B source/exvius/test_local_game.py`.

## 2. GREEN — Share read-only save validation

- [x] 2.1 Add stdlib-only `source/server/state_validation.py` with frozen `SaveMetadataResult(valid, error)` (enforcing `valid == (error is None)`), `SaveMetadataValidator(Protocol)` (`validate(data: object) -> SaveMetadataResult`, pure and non-throwing), concrete validator rejecting non-mapping `meta` (including `null`) and non-list / `null` / non-string-element `meta.overlay` while accepting missing `meta` and missing `meta.overlay`, and a thin `require_valid_metadata()` helper. Verify unit and protocol-substitutability regressions in `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 2.2 Wire optional `metadata_validator: SaveMetadataValidator | None = None` injection into `ios_server.queries._saved()` and `PlayerState.load()` (validating `raw` before `_upgrade(raw)`, plus enforcing the same invariant in `PlayerState.__init__()`) so diagnostics report unusable metadata and the canonical loader raises `ValueError` before publishing state, without repair or quarantine. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_server.py && .venv-ios/bin/python -B source/exvius/test_local_game.py`.

## 3. Integration and hygiene

- [x] 3.1 Run the iOS foundation and startup suites: `.venv-ios/bin/python -B source/exvius/test_ios_server.py && .venv-ios/bin/python -B source/exvius/test_ios_hosting.py`.
- [x] 3.2 Run shared-engine legacy persistence coverage: `.venv-ios/bin/python -B source/exvius/test_local_game.py`; confirm valid saves and legacy requests retain their existing behavior. *(Accepted via synthetic legacy `PlayerState.load()` coverage in `test_ios_server.py`; unpacked `data/` assets required by `test_local_game.py` are not present in this checkout.)*
- [x] 3.3 Re-run the `$TMPDIR` synthetic metadata probe from `design.md`, confirm diagnostics now report the malformed save, startup rejects it with a validation error, and the original save bytes remain unchanged; then run `git diff --check`, verify `source/exvius/test_local_game.py` retains CRLF while LF files remain LF, and inspect all changed files for trailing whitespace and conflict markers.

## Workflow follow-up

- After implementation and verification pass, perform any relevant manual physical-iPhone check; host tests alone do not establish device acceptance.
- Archive only after review and verification succeed: `openspec archive "scout-ios-save-metadata-diagnostics"`.
