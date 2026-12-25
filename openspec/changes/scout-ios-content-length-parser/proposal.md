# Proposal

## Why

Native gameplay POST framing is supposed to reject malformed or excessive
`Content-Length` values before canonical action dispatch. A read-only socket
probe against the real `ios_server.game_http.handler(PublicHandler)` path with
a decimal header containing 5,000 digits reproduced an uncaught
`ValueError: Exceeds the limit (4300 digits) for integer string conversion`
instead of an HTTP 400 or 413 response. The connection closes with no HTTP
status, violating the native framing contract and leaving malformed-input
handling inconsistent.

## What Changes

- Replace direct integer conversion of unbounded `Content-Length` text with
  bounded decimal validation before dispatch.
- Return 400 for syntactically invalid or ambiguous framing and 413 when the
  declared length exceeds the route's 4 MiB or 64 MiB native report limit.
- Preserve `Expect: 100-continue`, report-upload limits, public-route behavior,
  and canonical encrypted action dispatch.
- Add a RED/GREEN socket regression covering very large decimal headers and
  ordinary 4 MiB/64 MiB boundary cases.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: `BoundNativePostFraming` SHALL return bounded HTTP rejection
  responses for extremely large decimal `Content-Length` values instead of
  leaking parser exceptions or closing without a status.

## Impact

- **Execution path:** `source/exvius/macos_ios_server.py start` ->
  `source/ios_server/service.py` -> `source/ios_server/game_http.py` ->
  `source/server/capture_server.py::_handle` for native actions.
- **Production and tests:** `source/ios_server/game_http.py`,
  `source/exvius/test_ios_hosting.py`, and transport cases in
  `source/exvius/test_ios_server.py`.
- **Compatibility:** No change to valid request/reply envelopes, save formats,
  report limits, public HTTP routes, or TLS behavior.
- **Non-goals:** No gameplay balancing, public contract expansion, asset changes,
  or changes to legacy HTTP handling.
