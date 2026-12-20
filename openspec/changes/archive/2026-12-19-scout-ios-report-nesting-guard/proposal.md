# Proposal

## Why

With opt-in iOS report storage enabled, a syntactically valid but excessively nested JSON upload makes `JSONDecoder.raw_decode()` raise `RecursionError`. The exception escapes `parse_report_payload()` and `ClientReports.receive()`, so the native encrypted POST closes without a response instead of rejecting the malformed upload through the existing empty-cipher failure path; a disposable end-to-end probe confirmed the handler exception and no report was saved.

## What Changes

- Translate JSON nesting `RecursionError` into `ValueError` at the iOS report parser boundary (`parse_report_payload()`), so malformed deeply nested uploads flow through `ClientReports.receive()`'s existing rejection path without adding a broad exception handler or changing shared request dispatch.
- Add direct and encrypted-wire regression coverage proving malformed reports are not stored or acknowledged, the campaign is unchanged, and a following valid report still succeeds.
- Preserve the report encryption envelope, body limit, private storage, disabled-diagnostics behavior, and query-side isolation.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: Require malformed deeply nested native report uploads to fail cleanly without persistence, success acknowledgement, or an unhandled request-handler exception.

## Impact

- **Production path:** `source/exvius/macos_ios_server.py start` → `source/ios_server/cli.py` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize()` binds `ClientReports` → `ios_server.game_http.handler()` → `source/server/capture_server.py Handler._handle()` decrypts and dispatches to `ClientReports.receive()`.
- **Expected code and test scope:** `source/ios_server/client_reports.py` and `source/exvius/test_ios_client_reports.py`. The shared dispatcher remains unchanged; its existing empty encrypted-payload behavior is reused for rejected uploads.
- **Compatibility:** No dependency or public wire-field changes. Valid native uploads and legacy/browser behavior remain unchanged; malformed opt-in uploads receive no successful encrypted acknowledgement and create no private report.
- **Non-goals:** Altering report schema, encryption/padding rules, gameplay handling, upload bounds, persistence policy, or any query/diagnostic path. Host verification does not establish physical-iPhone acceptance.
