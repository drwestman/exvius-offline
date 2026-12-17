# Design

## Context

See [proposal.md](proposal.md) for the observed failure. In `source/ios_server/client_reports.py`, `ClientReports.receive()` calls `JSONDecoder.raw_decode()` and uses only the parsed document, so it accommodates FFBE's manual PKCS#7 suffix but ignores all remaining text. `source/server/capture_server.py` dispatches the native report request to this adapter after decryption; `ios_server.engine.Engine.initialize()` binds it only for prepared iOS gameplay. The endpoint is a command that may persist a private report when explicitly enabled, not a query.

The failing probe ran against the real `ffbe_crypto` encrypt/decrypt functions and `ClientReports.receive()` using a disposable private runtime under `$TMPDIR`:

```sh
.venv-ios/bin/python -B - <<'PY'
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path[:0] = ['source', 'source/server']
import ffbe_crypto
from ios_server.client_reports import ClientReports

document = {'a8035010': [{'FPGJbL8x': 'synthetic native report line'}]}
malformed = json.dumps(document, separators=(',', ':')).encode() + b'NOT-JSON'
key = ffbe_crypto.key16('ScoutProbe')
encrypted = ffbe_crypto.cbc_encrypt(key, malformed, double_pad=True)
decrypted = ffbe_crypto.cbc_decrypt(key, encrypted).decode('utf-8', errors='replace')

with tempfile.TemporaryDirectory(prefix='scout-report-probe-', dir=os.environ['TMPDIR']) as tmp:
    runtime = Path(tmp) / 'private-runtime'
    reply = ClientReports(runtime, enabled=True).receive(decrypted)
    reports = list((runtime / 'client-reports').glob('report-*.json'))
    print({'suffix': decrypted[len(json.dumps(document, separators=(',', ':'))):],
           'reply': reply, 'saved_reports': len(reports)})
PY
```

Observed: the suffix contained `NOT-JSON` followed by the cipher-removed manual padding; `receive()` printed `CLIENT REPORT: saved ...`, returned the success acknowledgement, and created one report containing only the valid JSON prefix. Expected: reject this malformed upload before storage and do not return a successful encrypted acknowledgement. The probe's temporary directory cleaned itself up.

Relevant current scenarios are in `source/exvius/test_ios_client_reports.py`. `client_reports.py` and that test file use ASCII LF line endings. The shared `source/server/capture_server.py` has CRLF line endings; it is not expected to change.

### CQRS Boundaries

Report upload is the explicitly enabled command path. The correction validates input before private report writes and does not add engine access to queries. Doctor, status, rotation, preparation verification, and other application queries/diagnostics remain free of disk writes, network I/O, locks, campaign initialization, or engine imports. Existing `capture_server` request locking and `Engine` runtime-lease ownership remain unchanged.

## Goals / Non-Goals

**Goals:**

- Accept a single valid report document with either no trailing text or only the complete native manual PKCS#7 padding (and permitted JSON whitespace).
- Reject any other suffix before report-directory creation, persistence, or success acknowledgement.
- Preserve report privacy, atomic publication, byte/count limits, opt-in behavior, campaign immutability, and encrypted wire compatibility.

**Non-Goals:**

- Changing ciphertext framing, request IDs, response envelope/ack fields, report decoding, storage policy, legacy HTTP behavior, gameplay command parsing, or physical-device setup.
- Reworking diagnostic storage, introducing a parser framework, or changing query/command boundaries elsewhere.

## Decisions

### Validate the complete decrypted report payload

Use one focused pure parsing step in `ios_server.client_reports` that returns the parsed report only after confirming the remainder is empty, JSON whitespace, or exactly one complete native manual-padding suffix. Keep the existing `receive()` responsibility for opt-in policy, report validation, private save, and acknowledgement. A malformed suffix raises the existing validation error path before `save()`; the established adapter behavior then logs a bounded failure and returns no acknowledgement.

The decrypted client body intentionally retains one manual padding layer: `ffbe_crypto.cbc_decrypt()` removes only the outer cipher padding. Keeping unrestricted `raw_decode()` would preserve valid clients but retain the defect; switching to `json.loads()` would reject genuine native uploads. A small padding-aware boundary preserves the protocol while rejecting invalid tails.

```mermaid
flowchart TD
    POST["Encrypted native report POST"] --> LIMIT["iOS body-size guard"]
    LIMIT --> DECRYPT["Canonical request decrypt"]
    DECRYPT --> PARSE["Parse one JSON document and validate tail"]
    PARSE -->|valid| STORE["Atomic private report save"]
    STORE --> ACK["Existing encrypted acknowledgement"]
    PARSE -->|invalid| REJECT["No save; no successful acknowledgement"]
```

### SOLID Mapping

| Principle | Concrete mapping |
|---|---|
| **Single Responsibility (S)** | `ios_server.client_reports.ClientReports.receive()` remains the opt-in upload command; a pure parser helper in the same module owns JSON-document and protocol-padding validation. `capture_server.Handler._handle()` remains responsible for decrypting and dispatching. |
| **Open/Closed (O)** | The validation policy is isolated at the report parser boundary. Additional evidence-backed wire encodings can be handled there without changing `capture_server` routing, report persistence, or gameplay dispatch. No generalized format registry is needed for one known encoding. |
| **Liskov Substitution (L)** | No inheritance or alternate storage implementation is introduced. Existing `ClientReports` instances retain the same public `receive()`/`project()` contract: valid uploads work, disabled uploads are acknowledged without storage, invalid enabled uploads do not succeed. |
| **Interface Segregation (I)** | The report adapter remains the narrow interface consumed by the canonical request dispatcher; storage and parser details stay private to `ios_server.client_reports`. The already-separated `project()` query projection does not gain write methods. |
| **Dependency Inversion (D)** | Parsing depends only on its string input and standard-library JSON operations, not the engine, filesystem, network, or campaign. The command adapter calls the pure parser before its existing `save()` boundary. A new `typing.Protocol` or injected decoder would add indirection without an alternate implementation or external consumer. |

No new frozen dataclass/DTO is required: the validated report is the existing JSON object contract and its externally visible acknowledgement remains the existing `ACK`. Adding a second representation would not strengthen validation or substitution.

### Concurrency, Persistence & Compatibility Invariants

- The canonical request `STATE_LOCK` and the hosting `InstanceLock`/runtime lease retain current ownership and release behavior; the parser adds no lock.
- Invalid input is rejected before `ClientReports.save()` can create `client-reports`. Valid reports continue through the existing private `0700` directory, `0600` file, fsync, atomic replace, and bounded pruning path.
- No gameplay state, save, RNG, request-record body, or cache changes for either valid or invalid report uploads. This change introduces no cache; existing report retention remains bounded by its established policy.
- Preserve the report route and its 64 MiB request cap, reply encryption/shape, native manual padding, and the disabled-diagnostics queued-report acknowledgement. Do not change legacy/browser code or the shared dispatcher unless a regression demonstrates the parser seam cannot meet the contract.

Alternatives considered: `json.loads()` alone is incompatible with the manual client padding; continuing to ignore the tail leaves malformed requests indistinguishable from valid requests; changing the native wire format is a larger, unnecessary compatibility break.

## Risks / Trade-offs

- **Risk:** An overly strict padding check rejects a valid client variant. → Accept exact JSON plus the evidenced manual padding form (and JSON whitespace), and add both encrypted valid-padding and malformed-suffix regression cases before changing the parser.
- **Risk:** Parser failure accidentally follows a success-shaped response. → Assert the real native encrypted route contains no successful acknowledgement and creates no report on malformed input; retain the existing failure handling.
- **Risk:** Host tests are mistaken for device compatibility proof. → The report feature is opt-in; when enabled, manually validate one real iPhone upload only after implementation, and keep physical-iPhone acceptance distinct from host test results.

## Migration Plan

No data migration or deployment step is required. Existing stored reports are unchanged. Rollback is limited to reverting the parser validation and its tests; the encrypted request/reply contract and on-disk report format do not change.
