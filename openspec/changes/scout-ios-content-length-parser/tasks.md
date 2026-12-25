# Tasks

## 1. Add failing transport regressions

- [ ] 1.1 Add a socket case to `source/exvius/test_ios_hosting.py` that sends a
  5,000-digit decimal `Content-Length` through the real game HTTP adapter and
  verify it returns 400 or 413, closes cleanly, and dispatches no canonical
  action; run `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py
  GameplayLifecycle.test_given_invalid_body_framing_when_posted_then_reject_before_canonical_dispatch`
  and confirm it fails before the implementation.
- [ ] 1.2 Extend the invalid-framing matrix with leading-zero, route-limit,
  report-limit, duplicate-header, `Expect: 100-continue`, and follow-up healthy
  request cases; run the focused hosting test and verify the new extreme-header
  case is red while existing framing cases remain green.

## 2. Implement bounded framing

- [ ] 2.1 In `source/ios_server/game_http.py`, replace direct conversion of
  unbounded header text with a bounded decimal comparison that normalizes
  leading zeroes before conversion and maps syntax errors to 400 and route-limit
  exceedance to 413; verify the focused hosting test passes and no canonical
  action is dispatched.
- [ ] 2.2 Preserve report-route limit selection and ordinary gameplay limit
  selection without importing engine state or touching save/report storage;
  run `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py` and verify
  transport and lifecycle cases pass.

## 3. Add boundary and isolation coverage

- [ ] 3.1 Add synthetic unit or socket assertions for exactly 4 MiB, 4 MiB + 1,
  exactly 64 MiB on a bound report route, and 64 MiB + 1; verify those cases
  with the focused hosting suite and report suite.
- [ ] 3.2 Verify malformed framing leaves private state and save bytes unchanged
  and never starts or mutates the native campaign; run the relevant
  `source/exvius/test_ios_hosting.py` and `source/exvius/test_ios_server.py`
  cases plus `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`.

## 4. Run integration and diff hygiene

- [ ] 4.1 Run the foundation suite
  `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [ ] 4.2 Run the transport/startup suites
  `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`,
  `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`, and
  `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`.
- [ ] 4.3 Run applicable report and encrypted transport regressions in
  `source/exvius/test_ios_client_reports.py` and
  `source/exvius/test_ios_request_staging.py`; verify no report storage,
  campaign save, or legacy profile behavior changed.
- [ ] 4.4 Check worktree and patch hygiene with
  `git diff --check -- openspec/changes/scout-ios-content-length-parser`
  and inspect `git --no-pager diff --stat` plus `git --no-pager status --short`
  to confirm no source, test, launcher, data, plan, or archive files were changed
  by this implementation.

## Workflow follow-up

- Archive `scout-ios-content-length-parser` with
  `openspec archive "scout-ios-content-length-parser"` only after implementation
  and verification pass.
- Perform manual physical-iPhone validation only after implementation:
  send a malformed/oversized native POST or proxy equivalent if the environment
  permits, verify 400/413 rather than a silent disconnect, then confirm a normal
  gameplay request and encrypted reply remain healthy. Host tests do not establish
  physical-iPhone acceptance.
