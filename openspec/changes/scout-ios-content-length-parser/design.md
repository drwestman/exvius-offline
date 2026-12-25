# Design

## Context

Native POST framing is enforced in `source/ios_server/game_http.py::body_length`
before requests reach `source/server/capture_server.py::_handle`. The adapter
first validates the header count and digits, but then calls `int(values[0])`
before comparing with the route limit. Python 3.12.13 refuses integer strings
with more than 4,300 digits and raises `ValueError` instead of a normal HTTP
result.

The current source was reproduced with the real `game_http.handler(PublicHandler)`
adapter and a disposable loopback `HTTPServer`. This command emitted no HTTP
response and the server log recorded `ValueError: Exceeds the limit (4300 digits)`:

```sh
PYTHONPATH=source .venv-ios/bin/python -B - <<'PY'
import socket, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from ios_server.game_http import handler

class Base(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_POST(self):
        self.send_body(503, b'unexpected canonical dispatch', 'text/plain')

server = HTTPServer(('127.0.0.1', 0), handler(Base))
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    with socket.create_connection(('127.0.0.1', server.server_port), timeout=3) as peer:
        peer.sendall(('POST /actionSymbol/test.php HTTP/1.1\r\n'
                      'Host: fixture\r\nContent-Length: ' + ('9' * 5000) +
                      '\r\n\r\n').encode())
        peer.settimeout(3)
        response = peer.recv(4096)
    print(response[:200] or b'<no HTTP response>')
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)
PY
```

The expected contract is an HTTP 400 or 413 response with no canonical action
dispatch and no save/report mutation. This defect affects native gameplay
POSTs and report uploads that use the shared game HTTP adapter.

### CQRS Boundaries

This fix is in the native transport command adapter. It performs only bounded
header parsing and response framing. It SHALL not create directories, inspect
or modify saves, import the engine state loader, acquire the campaign lock,
start services, download content, or write caches. Read-only HTTP status,
diagnostic, public setup, and asset projection paths remain unchanged.

## Goals / Non-Goals

**Goals:**

- Reject malformed, ambiguous, and extremely large `Content-Length` values
  deterministically before `Expect: 100-continue` handling or canonical dispatch.
- Preserve route-specific limits: 4 MiB for ordinary native gameplay and
  64 MiB for bound native reports.
- Preserve exact existing behavior for valid one-header POSTs.
- Add a real socket RED/GREEN regression.

**Non-Goals:**

- Changing valid native encrypted wire payloads or reply fields.
- Adding chunked request support.
- Changing legacy HTTP handlers or public connectivity routes.
- Expanding report storage, save formats, or gameplay balancing.

## Decisions

### Bounded decimal parser

`body_length()` SHALL validate the header shape first, then compare the normalized
decimal text with the applicable limit before converting a bounded string to
`int()`. Leading zeroes may be normalized for comparison and final conversion.
Strings that contain no numeric value, negative signs, duplicate headers,
transfer encoding, or non-ASCII digits remain 400. A decimal that is syntactically
valid but exceeds the selected route limit remains 413.

Alternatives considered:

- Catching `ValueError` around `int()`: rejected because it can return 400 while
  failing to distinguish valid values above the route limit and provides no
  bounded pre-conversion guarantee.
- Raising Python's integer conversion limit: rejected because it is a process-wide
  global behavior change and can turn attacker-controlled text into work.
- Keeping `int()` first and returning 413 on `ValueError`: rejected because it
  misclassifies negative or non-decimal text and would not establish a clear
  parser bound.

### Route-limit result

The existing `client_reports.owns()` and `MAX_BODY`/`MAX_REPORT` seams SHALL
continue to select the applicable limit. The parser SHALL send 400 or 413
through `send_body()` and close the connection normally.

### SOLID Mapping

- **S — Single Responsibility:** `game_http.py::body_length` owns HTTP request
  framing only; campaign mutation remains in `capture_server.py::_handle` and
  report persistence remains in `ClientReports.receive`.
- **O — Open/Closed:** Limit selection remains route-driven through existing
  narrow constants and `owns()` functions, without a new HTTP framework or
  conditional table in the canonical engine.
- **L — Liskov Substitution:** Existing injected `base` handlers SHALL retain
  the same `do_POST` contract after adapter preconditions pass.
- **I — Interface Segregation:** The adapter SHALL depend only on existing
  `handler.headers`, `handler.rfile`, and `send_body`; no gameplay engine or
  persistence protocol is added to this seam.
- **D — Dependency Inversion:** The implementation SHALL keep route-limit
  selection behind existing report ownership and constants rather than importing
  engine state or concrete save classes.

No new frozen dataclass or protocol is needed for this contained defect; a
small pure helper or local bounded parser is sufficient. If extracted, it
SHALL accept a decimal string and limit and return a bounded integer or a
specific validation error.

```mermaid
flowchart LR
    Request["Native HTTP POST"] --> Frame["Game HTTP framing adapter"]
    Frame --> Valid{"One decimal header and <= route limit?"}
    Valid -->|No| Reject["400 invalid / 413 oversized"]
    Valid -->|Yes| Body["Read bounded body"]
    Body --> Dispatch["Canonical encrypted action or report adapter"]
    Reject --> Close["Close connection"]
```

### Concurrency, Persistence & Compatibility Invariants

- Header parsing SHALL have no save or lock side effects.
- `Expect: 100-continue` SHALL receive the same 400/413 decision as direct POST.
- Rejection SHALL prevent canonical action dispatch and report persistence.
- Valid 4 MiB gameplay and 64 MiB report boundaries SHALL remain accepted only
  on their existing route.
- Native and legacy transport behavior outside `game_http.py` remains unchanged.

## Risks / Trade-offs

- **Risk:** A decimal string with thousands of leading zeroes could be counted
  as short but normalize to a small value. **Mitigation:** Strip leading zeroes
  before length/limit comparison and then convert only the normalized bounded
  value.
- **Risk:** Very large headers may consume socket or parser memory. **Mitigation:
  **HTTP parser and handler bounds remain in place; the regression keeps the
  header as a fixed test fixture and production reads no campaign state.
- **Risk:** Physical-iPhone behavior differs from host socket tests. **Mitigation:
  **A manual iPhone validation remains limited to representative malformed
  framing and confirm healthy follow-up requests; physical acceptance is not
  inferred from host tests.
