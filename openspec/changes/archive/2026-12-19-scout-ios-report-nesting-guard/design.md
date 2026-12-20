# Design

## Context

See [proposal.md](proposal.md) and [specs/ios-server/spec.md](specs/ios-server/spec.md) for the defect and required behavior. The current flow decrypts the dedicated report request in `source/server/capture_server.py::Handler._handle()` and calls `source/ios_server/client_reports.py::ClientReports.receive()`, which delegates JSON and manual PKCS#7 parsing to `parse_report_payload()`. `receive()` catches `ValueError` and `OSError`, but `json.JSONDecoder.raw_decode()` inside `parse_report_payload()` raises `RecursionError` for a deeply nested JSON document (at depth 9,997+ on Python 3.12). That exception escapes `parse_report_payload()`, bypasses `receive()`'s invalid-report path, and escapes the request handler. (Earlier in `Handler._handle()`, `mission_id_from(plaintext)` catches `Exception`, including `RecursionError`, and records only a non-fatal diagnostic note without leaking plaintext.)

The following read-only probe was run successfully. Its real TLS server, campaign, and prepared synthetic content are created by the existing `NativeGameplayWire` fixture under `TMPDIR` and removed by its cleanup. It sends a native encrypted report with 10,000 nested JSON arrays, observes the handler exception, then verifies a valid upload still works:

```sh
TMPDIR="$TMPDIR" PYTHONPATH=source/exvius:source:source/server .venv-ios/bin/python -B - <<'PY'
import json
from unittest.mock import patch
import test_ios_client_reports as reports_test

case = reports_test.ClientReportWire('runTest')
try:
    case.setUp(); case.prepare()
    with patch.dict('os.environ', {'EXVIUS_CLIENT_REPORTS': '1'}):
        case.start()
        import ffbe_crypto as crypto
        endpoint = json.loads((reports_test.SOURCE / 'server/endpoints.json').read_bytes())['by_class']['sgStoreLogReportRequest']
        key = crypto.key16(endpoint['encode_key'])
        saved = case.config.state_file.read_bytes()
        malformed = b'[' * 10000 + b'0' + b']' * 10000
        envelope = {'TEAYk6R1': {'z5hB3P01': endpoint['request_id'], 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
                    't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(key, malformed, double_pad=True)}}
        try:
            case.request(endpoint['url'], 'POST', json.dumps(envelope).encode(), secure=True)
        except Exception as exc:
            outcome = type(exc).__name__
        log = (case.config.root / 'logs/connectivity.log').read_text()
        report_dir = case.config.root / 'client-reports'
        assert outcome == 'RemoteDisconnected', outcome
        assert 'Request handler failed (RecursionError:' in log
        assert not report_dir.exists()
        assert case.config.state_file.read_bytes() == saved
        print('malformed report:', outcome, '| unhandled RecursionError: yes | saved: no | campaign unchanged')
        good = {'a8035010': [{'FPGJbL8x': 'synthetic native report line'}]}
        assert case.post('sgStoreLogReportRequest', good) == {'cd87bd8b': [{'950510b8': '0'}]}
        assert len(list(report_dir.glob('report-*.json'))) == 1
        assert case.config.state_file.read_bytes() == saved
        print('following valid report: acknowledged | saved reports: 1 | campaign unchanged')
finally:
    case.doCleanups()
PY
```

Observed output:

```text
malformed report: RemoteDisconnected | unhandled RecursionError: yes | saved: no | campaign unchanged
following valid report: acknowledged | saved reports: 1 | campaign unchanged
```

The expected malformed-upload path is the existing response envelope with an empty encrypted payload, no report file, and unchanged campaign bytes; a subsequent valid request remains processable. `client_reports.py` and `test_ios_client_reports.py` use LF line endings. Shared `capture_server.py` uses CRLF and is not expected to change.

### CQRS Boundaries

Report upload is an explicitly enabled command that may persist private diagnostics. The fix remains inside its adapter and adds no writes before validation. Query and diagnostic code (`queries.py`, `update_queries.py`, verification commands) remains untouched and continues to avoid campaign initialization, disk writes, network I/O, locks, and engine imports. The shared encrypted dispatcher and runtime lease remain unchanged.

## Goals / Non-Goals

**Goals:**

- Convert parser recursion-limit failures into the existing invalid-report outcome.
- Keep report parsing, validation, and private storage at the existing `ClientReports` boundary.
- Preserve the empty-cipher failure response, valid native padding behavior, campaign bytes, and subsequent request handling.

**Non-Goals:**

- Imposing a new JSON nesting limit or changing JSON/report formats.
- Catching arbitrary exceptions in the shared request handler.
- Changing request encryption, upload bounds, storage limits, query paths, or legacy engine behavior.

## Decisions

### Translate the decoder's recursion failure into `ValueError` at the report parser

Catch `RecursionError` around `json.JSONDecoder().raw_decode()` inside `parse_report_payload()` and raise `ValueError` (chaining the cause with `from exc`). This keeps the parser's public failure contract uniform (`ValueError` for every malformed payload, whether called directly or through `ClientReports.receive()`) and avoids coupling `ClientReports.receive()` to CPython's decoder recursion internals. The resulting `ValueError` flows through `ClientReports.receive()`'s existing `(ValueError, OSError)` rejection handler and returns `None`, which `capture_server.Handler._handle()` already maps to its empty encrypted-payload response. Verified on Python 3.12.13 that `raw_decode()` hits its recursion limit before `json.dumps()` (depth 9,997 vs. `json.dumps()` succeeding on the deepest accepted document). Do not catch `Exception` in the shared dispatcher or turn malformed reports into successful acknowledgements.

```mermaid
flowchart LR
    POST["Encrypted report POST"] --> DECRYPT["capture_server decrypts"]
    DECRYPT --> RECEIVE["ClientReports.receive"]
    RECEIVE --> PARSE["parse_report_payload (raw_decode)"]
    PARSE -->|valid| STORE["Private atomic report save"]
    PARSE -->|ValueError incl. translated RecursionError| REJECT["Return None; do not save"]
    REJECT --> EMPTY["Existing empty-cipher response"]
```

Alternatives considered:

- **Catch `RecursionError` only in `ClientReports.receive()`:** Rejected because it leaks a `JSONDecoder` implementation detail out of `parse_report_payload()`, leaving direct callers and parser unit tests exposed to raw `RecursionError` instead of the parser's established `ValueError` contract.
- **Catch all exceptions in the shared handler:** Rejected because it would blur error ownership across every gameplay request and could hide unrelated production defects.
- **Add a hand-written nesting scanner or a new maximum depth:** Rejected because it duplicates JSON parsing, creates a new protocol limit, and is unnecessary when the decoder already reports this bounded failure type.
- **Add a parser service, DTO, or new dependency:** Rejected because translating one parser exception at an established boundary does not justify a new abstraction or representation.

### SOLID Mapping

- **Single Responsibility (S):** `ios_server.client_reports.parse_report_payload()` owns JSON/padding parsing and normalizes all malformed-input parser failures—including `RecursionError`—into `ValueError`. `ClientReports.receive()` owns the report command's schema validation and persistence decision without depending on `JSONDecoder` internals. `capture_server.Handler._handle()` continues to own transport and encryption.
- **Open/Closed (O):** The existing parser failure contract and report rejection path handle the decoder's recursion failure without changing `ClientReports.receive()`, the shared handler, report format, or other routes.
- **Liskov Substitution (L):** `parse_report_payload()` preserves its uniform `ValueError` failure contract for malformed inputs, and `ClientReports.receive()` keeps its existing accepted-report `ACK` / rejected-report `None` behavior so the bound `State.native_reports` collaborator remains substitutable in the shared dispatcher.
- **Interface Segregation (I):** No new broad interface is added. `ClientReports.receive()` remains the narrow report command seam; query and verification modules gain no access to report writes.
- **Dependency Inversion (D):** The shared request dispatcher continues to call its already-bound report collaborator rather than importing concrete storage logic. No new `typing.Protocol` is warranted for a local exception translation.
- **DTOs and protocols:** No frozen dataclass or DTO is needed: the correction creates no new state or response shape. No new protocol is introduced; the existing adapter binding is sufficient and is exercised through the real encrypted request path.

### Concurrency, Persistence & Compatibility Invariants

- The existing `STATE_LOCK`, gameplay runtime lease, and report-adapter lifecycle are unchanged.
- Malformed nested input must be rejected before `ClientReports.save()` creates its directory or file; valid reports retain their existing private permissions, atomic replacement, retention bounds, and pruning behavior.
- Campaign bytes, gameplay RNG, request-record privacy, caches, and content generations remain unaffected. No new cache or invalidation key is introduced.
- Encrypted request/reply fields, `GameSetting` opt-in behavior, manual PKCS#7 parsing, disabled-diagnostics acknowledgements, GET/HEAD behavior, and legacy/browser handling remain unchanged.

## Risks / Trade-offs

- **[Risk] A future parser may signal excessive nesting with a different exception.** Keep the regression against the supported Python 3.12 runtime and add only specific parser failures demonstrated by tests; do not replace this with a broad catch.
- **[Risk] Host fixtures cannot prove behavior of the physical iPhone's generated diagnostic report.** After implementation, verify an ordinary valid native report still follows the existing upload path on device only when diagnostics are explicitly enabled; do not submit synthetic nested payloads from the phone.
- **[Trade-off] The HTTP envelope still uses the established empty-cipher failure representation.** This avoids a wire-contract change while ensuring malformed input no longer drops the connection.
