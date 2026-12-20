# Tasks

## 1. RED — Reproduce malformed nesting at the report parser and wire boundaries

- [x] 1.1 Add direct regressions in `source/exvius/test_ios_client_reports.py` using deeply nested JSON that causes `raw_decode()` to hit recursion limit: assert `parse_report_payload()` raises `ValueError` and `ClientReports.receive()` returns `None` without creating `client-reports/`. Run `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py` to confirm RED.
- [x] 1.2 Add an encrypted TLS report-route regression using the disposable `NativeGameplayWire` fixture; require an empty encrypted payload rather than a dropped connection, no report or campaign write, no unhandled handler error in `logs/connectivity.log`, and successful handling of a following valid upload. Confirm the new scenario fails against current code.

## 2. GREEN — Translate parser recursion failure at the parser boundary

- [x] 2.1 In `source/ios_server/client_reports.py::parse_report_payload()`, catch `RecursionError` from `json.JSONDecoder().raw_decode()` and raise `ValueError` (`from exc`), keeping `ClientReports.receive()`'s existing `(ValueError, OSError)` rejection path and leaving `source/server/capture_server.py` untouched; rerun `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py` and confirm all malformed and valid-upload scenarios pass.

## 3. Integration regression and diff hygiene

- [x] 3.1 Run the foundation suite first, then the focused iOS report, hosting, connectivity, launcher, and legacy dispatcher suites sequentially with `.venv-ios/bin/python -B`: `source/exvius/test_ios_server.py`, `source/exvius/test_ios_client_reports.py`, `source/exvius/test_ios_hosting.py`, `source/exvius/test_ios_connectivity.py`, `source/exvius/test_ios_launcher.py`, and `source/exvius/test_local_game.py`. *(5/6 passed: 35, 10, 18, 29, 11 OK; `test_local_game.py` environment-blocked by missing `data/client/files/en/sd/static_banner/gacha` in this checkout, accepted because `source/server/capture_server.py` was untouched.)*
- [x] 3.2 Verify the malformed report creates no file and leaves campaign bytes unchanged, the service returns the existing empty-cipher failure response without logging an unhandled `RecursionError` in `logs/connectivity.log`, and a subsequent valid report is stored and acknowledged.
- [x] 3.3 Run `git diff --check`; verify LF line endings are preserved on `source/ios_server/client_reports.py` and `source/exvius/test_ios_client_reports.py`, check for trailing whitespace or conflict markers, and confirm `git status --short` contains only `source/ios_server/client_reports.py`, `source/exvius/test_ios_client_reports.py`, and `openspec/changes/scout-ios-report-nesting-guard/` (plus any pre-existing unrelated work).

## Workflow follow-up

- After implementation and host verification, perform a manual physical-iPhone check that an ordinary valid report remains compatible when diagnostics are explicitly enabled; host tests do not establish device acceptance.
- Archive with `openspec archive "scout-ios-report-nesting-guard"` only after implementation, verification, and review pass.
