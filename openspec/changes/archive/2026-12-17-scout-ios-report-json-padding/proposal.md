# Proposal

## Why

When opt-in native iOS report storage is enabled, `ClientReports.receive()` parses decrypted JSON with `raw_decode()` to accommodate the client's manual PKCS#7 padding but never validates the remaining text. A valid report followed by arbitrary non-padding bytes is therefore persisted and acknowledged as successful, contrary to the existing contract that malformed uploads fail without saving.

## What Changes

- Parse exactly one report document and validate that any suffix is the protocol's expected manual PKCS#7 padding; reject arbitrary trailing content before creating report storage.
- Preserve the encrypted request/reply format, valid padded client uploads, report size/retention/private-file guarantees, and the disabled-diagnostics acknowledgement behavior.
- Add regression coverage for accepted client padding and rejected non-padding suffixes through the real report adapter and native encrypted request path.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: Require enabled native report uploads to reject malformed trailing content without saving or acknowledging success.

## Impact

- **Production path:** `source/exvius/macos_ios_server.py start` → `ios_server.cli` → `ios_server.hosting.Gameplay` → `ios_server.engine.Engine.initialize()` binds `ClientReports` → `ios_server.game_http` accepts the report POST → `source/server/capture_server.py Handler._handle()` decrypts the request and delegates to `ClientReports.receive()`.
- **Expected code and test scope:** `source/ios_server/client_reports.py` and focused scenarios in `source/exvius/test_ios_client_reports.py`; the request dispatcher and shared engine remain unchanged unless implementation proves a narrow adapter adjustment necessary.
- **Compatibility:** No new dependencies or public fields. Valid FFBE manual-padding behavior and legacy/browser behavior remain unchanged; malformed enabled reports fail without private storage or gameplay writes.
- **Non-goals:** Changing gameplay request parsing, report encryption or acknowledgement shape, upload limits/retention, report decoding, other HTTP routes, or campaign semantics. Host probes do not establish physical-iPhone acceptance.
