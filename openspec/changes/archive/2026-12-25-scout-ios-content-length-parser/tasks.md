# Tasks

## 1. Add failing transport and parser regressions (RED)

- [x] 1.1 Add unit and socket regressions in `source/exvius/test_ios_hosting.py`
  covering a 5,000-digit decimal `Content-Length` (expecting HTTP 413, clean
  close, zero canonical dispatch), a >4,300-digit leading-zero header for a
  small valid payload (`'0' * 5000 + '7'`, proving downstream `int()` safety),
  and HTTP/1.1 (`protocol_version = 'HTTP/1.1'`) `Expect: 100-continue` with
  5,000-digit and `MAX_BODY + 1` headers (proving 413 without `100 Continue`);
  run `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py GameplayLifecycle`
  and confirm the new cases fail before implementation.
- [x] 1.2 Add >4,300-digit oversized (`413`) and >4,300-digit leading-zero
  small-form cases to `source/exvius/test_ios_clash_pages.py` and
  `source/exvius/test_ios_rates.py` (exercising `clash_delivery.read_claim_token`
  and `rates_delivery.banner_id` directly); run both focused suites and confirm
  the new extreme-decimal cases fail before implementation while existing cases
  remain green.

## 2. Implement shared bounded parser and SOLID collaborator seam (GREEN)

- [x] 2.1 In `source/ios_server/game_http.py`, implement pure
  `parse_content_length(headers, max_bytes) -> int` (rejecting missing,
  duplicate, non-ASCII, non-digit, or `Transfer-Encoding` framing with
  `ValueError` and values exceeding `max_bytes` via leading-zero-normalized
  decimal comparison with `OverflowError`), update `body_length()` to call it,
  map `ValueError` -> 400 and `OverflowError` -> 413, and canonicalize accepted
  `Content-Length` headers via `replace_header()` before downstream dispatch;
  verify `GameplayLifecycle` in `source/exvius/test_ios_hosting.py` passes.
- [x] 2.2 Expose `max_body = MAX_BODY` on `ClientReports` in
  `source/ios_server/client_reports.py` and update `game_http.py::body_length()`
  to resolve report limits through the injected `reports` collaborator
  (`reports.owns(self.route())` and `reports.max_body`) with no concrete
  `ios_server.client_reports` import in `game_http.py`; verify
  `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py` pass.
- [x] 2.3 Reuse `parse_content_length` in
  `source/ios_server/clash_delivery.py::read_claim_token` and
  `source/ios_server/rates_delivery.py::banner_id` (preserving combined
  `length + len(query) <= MAX_FORM` checking in `rates_delivery.py`); verify
  `.venv-ios/bin/python -B source/exvius/test_ios_clash_pages.py` and
  `.venv-ios/bin/python -B source/exvius/test_ios_rates.py` pass.

## 3. Add boundary, follow-up, and isolation coverage

- [x] 3.1 Add boundary unit/socket assertions for exact 4 MiB, 4 MiB + 1, exact
  64 MiB on a bound report route, 64 MiB + 1, exact 64 KiB and 64 KiB + 1 on
  Clash/Drop Rates WebView POSTs, plus a healthy follow-up request after
  rejected extreme-decimal framing; verify with `test_ios_hosting.py`,
  `test_ios_client_reports.py`, `test_ios_clash_pages.py`, and
  `test_ios_rates.py`.
- [x] 3.2 Verify malformed and >4,300-digit framing leaves campaign saves,
  private report storage, and Clash claim state unchanged without importing or
  mutating engine state on rejection; verify with the real-wire suites in
  `source/exvius/test_ios_hosting.py`, `source/exvius/test_ios_client_reports.py`,
  and `source/exvius/test_ios_clash_pages.py`.

## 4. Run integration verification and diff hygiene

- [x] 4.1 Run the foundation suite
  `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 4.2 Run the transport, launcher, and WebView/report suites
  `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`,
  `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`,
  `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`,
  `.venv-ios/bin/python -B source/exvius/test_ios_client_reports.py`,
  `.venv-ios/bin/python -B source/exvius/test_ios_clash_pages.py`,
  `.venv-ios/bin/python -B source/exvius/test_ios_rates.py`, and
  `.venv-ios/bin/python -B source/exvius/test_ios_request_staging.py`.
- [x] 4.3 Check patch and worktree hygiene with `git diff --check`,
  `git --no-pager diff --stat`, and `git --no-pager status --short` to confirm
  only the scoped iOS transport files, test files, and OpenSpec change
  artifacts were modified with no stray data, launcher, plan, or archive edits.

## Workflow follow-up

- Archive `scout-ios-content-length-parser` with
  `openspec archive "scout-ios-content-length-parser"` only after implementation
  and verification pass.
- Perform manual physical-iPhone validation only after implementation:
  send a malformed/oversized native POST or proxy equivalent if the environment
  permits, verify 400/413 rather than a silent disconnect, then confirm a normal
  gameplay request and encrypted reply remain healthy. Host tests do not establish
  physical-iPhone acceptance.
