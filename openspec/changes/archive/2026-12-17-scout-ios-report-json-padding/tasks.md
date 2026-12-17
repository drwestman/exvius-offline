# Tasks

## 1. RED — Report payload regression coverage

- [x] 1.1 Add a regression through the real encrypted native report request showing that valid JSON with FFBE's complete manual padding is saved and acknowledged, while the same document with non-padding bytes before that padding is rejected without creating a report; verify campaign bytes remain unchanged with `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py`.
- [x] 1.2 Confirm the malformed-suffix regression fails against the current `raw_decode()` behavior and that existing disabled-report and private-storage scenarios remain covered in `source/exvius/test_ios_client_reports.py`.

## 2. GREEN — Validate the report protocol tail

- [x] 2.1 Add a focused pure payload parser in `source/ios_server/client_reports.py` that accepts one valid report with permitted JSON whitespace and the exact native manual-padding form, rejects all other trailing content before storage, and passes the new valid/malformed regression cases without changing the report acknowledgement or ciphertext contract.
- [x] 2.2 Verify invalid enabled uploads do not create or alter report files and valid reports retain private atomic storage and bounded pruning with `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py`.

## 3. iOS integration regression suites

- [x] 3.1 Run the foundation suite first with `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 3.2 Run affected report and transport/lifecycle suites with `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py`, `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`, `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`, and `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`; confirm protocol compatibility, request limits, lock/lease cleanup, and unchanged legacy behavior.

## 4. Diff hygiene

- [x] 4.1 Run `git -c core.whitespace=cr-at-eol diff --check` and inspect `git status --short`; confirm only the intended parser and regression-test changes are present and that the existing CRLF `source/server/capture_server.py` was not rewritten.

## Workflow follow-up

- After implementation, run relevant manual physical-iPhone validation with opt-in diagnostics only when appropriate; host tests do not establish device acceptance.
- Archive with `openspec archive "scout-ios-report-json-padding"` only after implementation, verification, and review are complete.
