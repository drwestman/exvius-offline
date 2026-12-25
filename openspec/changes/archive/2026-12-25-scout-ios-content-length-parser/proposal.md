# Proposal

## Why

Native HTTP POST framing is required to reject malformed or oversized
`Content-Length` headers before canonical dispatch. Probing
`source/ios_server/game_http.py::handler` with a 5,000-digit decimal
`Content-Length` reproduced an uncaught
`ValueError: Exceeds the limit (4300 digits) for integer string conversion`
instead of an HTTP 413 response; the server logs the exception and closes the
connection with no HTTP status. The same unbounded `int()` pattern is duplicated
in `source/ios_server/clash_delivery.py` and
`source/ios_server/rates_delivery.py`, and naive leading-zero stripping inside
`game_http.py` alone would still leave downstream `int(Content-Length)` readers
(such as `capture_server.py::_handle`) crashing on >4,300-digit zero-padded
headers.

## What Changes

- Extract a pure, shared bounded `Content-Length` parser
  (`parse_content_length(headers, max_bytes)`) in `source/ios_server/game_http.py`
  that validates single-header ASCII decimal syntax and rejects
  `Transfer-Encoding`, normalizes leading zeroes before comparing against the
  route limit, and converts only a bounded decimal string to `int`.
- Canonicalize accepted `Content-Length` headers in `game_http.py::body_length`
  so downstream `int(...)` readers (including `capture_server.py::_handle`)
  never receive an unbounded zero-padded header.
- Return 400 for syntactically invalid, missing, duplicate, negative, or
  transfer-encoded framing, and 413 when a syntactically valid decimal exceeds
  the route limit (4 MiB ordinary gameplay, 64 MiB bound native reports, 64 KiB
  Clash/Drop Rates WebView forms).
- Reuse `parse_content_length` in `source/ios_server/clash_delivery.py` and
  `source/ios_server/rates_delivery.py` so sibling iOS POST WebView adapters
  enforce the same bounded parsing and 400/413 classification.
- Expose `max_body` on `ClientReports` alongside `owns` and resolve report
  route limits in `game_http.py` through the injected `reports` collaborator
  instead of inline-importing `ios_server.client_reports`.
- Add RED/GREEN unit and socket regressions covering >4,300-digit decimals,
  >4,300-digit leading-zero headers, HTTP/1.1 `Expect: 100-continue`, sibling
  WebView adapters, and 4 MiB / 64 MiB / 64 KiB boundaries.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: `BoundNativePostFraming` SHALL enforce bounded decimal
  `Content-Length` parsing and canonicalization across native POST framing and
  sibling iOS POST WebView adapters, returning 413 for valid oversized decimals
  (including >4,300 digits) and 400 for malformed or ambiguous framing instead
  of leaking parser exceptions or closing without a status.

## Impact

- **Execution paths:**
  - `source/exvius/macos_ios_server.py start` -> `source/ios_server/service.py` ->
    `source/ios_server/hosting.py::Gameplay.start` ->
    `source/ios_server/game_http.py` -> `source/server/capture_server.py::do_POST`
    (`_handle` for encrypted gameplay actions/queries and report uploads;
    `_cdn_fetch` -> `rates_delivery.serve` / `clash_delivery.serve` for native
    WebView POSTs).
- **Production files:** `source/ios_server/game_http.py`,
  `source/ios_server/client_reports.py`, `source/ios_server/clash_delivery.py`,
  and `source/ios_server/rates_delivery.py`.
- **Test files:** `source/exvius/test_ios_hosting.py`,
  `source/exvius/test_ios_client_reports.py`,
  `source/exvius/test_ios_clash_pages.py`, and
  `source/exvius/test_ios_rates.py`.
- **Compatibility:** No change to valid request/reply envelopes, save formats,
  route body limits, public HTTP routes, TLS behavior, or legacy HTTP handling.
- **Non-goals:** No gameplay balancing, public contract expansion, asset
  changes, chunked request support, or changes to outbound download parsing in
  `pack_download.py`.
