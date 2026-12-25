# Design

## Context

Native POST framing is enforced in `source/ios_server/game_http.py::body_length`
before requests reach `source/server/capture_server.py::do_POST` (which routes
encrypted actions/queries and report uploads to `_handle`, and native WebView
POSTs to `_cdn_fetch` -> `rates_delivery.serve` / `clash_delivery.serve`).

Currently `body_length()` checks header count, `Transfer-Encoding`, and ASCII
digits, then calls `int(values[0])` before comparing with the route limit.
Python 3.12.13 (`sys.get_int_max_str_digits() == 4300`,
`http.client._MAXLINE == 65536`) rejects integer strings longer than 4,300
digits with `ValueError`. In `ios_server/http.py::Server.handle_error`, the
exception is logged and the socket closes with no HTTP status line.

Two related findings were confirmed by inspecting the codebase and running an
in-process reproduction against `game_http.handler`:

1. **Downstream `int()` callers crash on long leading-zero headers.** If
   `body_length()` strips leading zeroes only for comparison and leaves the raw
   5,001-digit `Content-Length: 000...0001` header intact, every downstream
   reader (`capture_server.py::_handle`, `clash_delivery.py::read_claim_token`,
   `rates_delivery.py::banner_id`, and `test_ios_hosting.py::Application.Base`)
   still calls `int(...)` on the raw header and raises the exact same
   `ValueError`.
2. **Sibling iOS POST WebView adapters duplicate the same bug.**
   `source/ios_server/clash_delivery.py::read_claim_token` and
   `source/ios_server/rates_delivery.py::banner_id` repeat the `get_all` +
   `isascii`/`isdigit` + unbounded `int(sizes[0])` check. When invoked directly
   (without `game_http`), `int()` raises `ValueError` instead of `OverflowError`,
   misclassifying valid 5,000-digit oversized values as 400 instead of 413 and
   rejecting >4,300-digit zero-padded small lengths as 400.
3. **`Expect: 100-continue` test fidelity.** Python's
   `BaseHTTPRequestHandler.parse_request()` invokes `handle_expect_100()` only
   when `protocol_version >= "HTTP/1.1"`. Production `capture_server.Handler`
   sets `protocol_version = "HTTP/1.1"`, whereas `test_ios_hosting.py`'s
   `Application.Base` inherits `PublicHandler`'s default `"HTTP/1.0"` and thus
   silently skips `handle_expect_100()`.

Minimal reproduction (in-process or loopback against `game_http.handler(Base)`
with `protocol_version = "HTTP/1.1"`):

```sh
PYTHONPATH=source .venv-ios/bin/python -B - <<'PY'
import io
from http.server import BaseHTTPRequestHandler
from ios_server.game_http import handler

class FakeSock:
    def __init__(self, raw):
        self._r, self._w = io.BytesIO(raw), io.BytesIO()
    def makefile(self, mode, buffering=-1):
        return self._r if 'r' in mode else self._w
    def sendall(self, data):
        self._w.write(data)

class Base(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *_): pass
    def do_POST(self):
        self.send_body(503, b'unexpected dispatch', 'text/plain')

cls = handler(Base)
for label, hdr in [
    ('direct 5000x9', 'Content-Length: ' + '9' * 5000),
    ('expect 5000x9', 'Expect: 100-continue\r\nContent-Length: ' + '9' * 5000),
    ('leading-zero', 'Content-Length: ' + '0' * 5000 + '1'),
]:
    req = f'POST /actionSymbol/test.php HTTP/1.1\r\nHost: x\r\n{hdr}\r\n\r\n'.encode()
    try:
        cls(FakeSock(req), ('127.0.0.1', 0), object())
    except ValueError as exc:
        print(label, '->', exc)
PY
```

### CQRS Boundaries

`game_http.py` is the shared native HTTP POST framing guard ahead of **both**
write commands (encrypted gameplay mutations in `capture_server.py::_handle`,
diagnostic persistence in `ClientReports.receive`, Clash reward claims in
`clash_delivery.apply_claim`) and read-only POST queries (encrypted read-only
projections such as `MailListRequest`/`NoticeUpdateRequest`, plus read-only
Drop Rates POSTs in `rates_delivery.serve`).

- **No state or I/O side effects in framing:** Header validation SHALL NOT
  create directories, inspect or modify saves, import engine state loaders,
  acquire `STATE_LOCK`, start services, download content, or write caches.
- **Function-level CQS:** `parse_content_length(headers, max_bytes)` is a pure
  query function returning a bounded `int` (or raising `ValueError` /
  `OverflowError`) with zero socket or handler mutation. `body_length()` owns
  the HTTP transport side effects (writing 400/413 via `send_body()` and
  canonicalizing the accepted `Content-Length` header).
- **Read-only GET/HEAD routes unchanged:** Diagnostic queries (`status`,
  `doctor`, `rotation`, `verify-data`), public setup/CA routes, asset delivery,
  and GET/HEAD WebView projections remain untouched.

## Goals / Non-Goals

**Goals:**

- Reject malformed, ambiguous, and oversized `Content-Length` headers
  deterministically (400 vs 413) before HTTP/1.1 `Expect: 100-continue` or
  downstream dispatch, including >4,300-digit decimals.
- Guarantee downstream `int(Content-Length)` safety for leading-zero headers
  within route limits by canonicalizing the validated header at the `game_http`
  boundary.
- Eliminate duplicated unbounded `int()` `Content-Length` parsing in
  `clash_delivery.py` and `rates_delivery.py` by sharing `parse_content_length`.
- Remove concrete `ios_server.client_reports` coupling from `game_http.py` by
  reading both `owns(route)` and `max_body` from the injected `reports`
  collaborator.
- Add real HTTP/1.1 `Expect: 100-continue`, socket, and unit RED/GREEN
  regressions.

**Non-Goals:**

- Changing valid native encrypted wire payloads or reply fields.
- Adding chunked request support.
- Changing legacy HTTP handlers, public connectivity routes, or outbound
  `pack_download.py` HTTP client parsing.
- Expanding report storage, save formats, or gameplay balancing.

## Decisions

### Shared pure bounded parser (`parse_content_length`)

Add `parse_content_length(headers, max_bytes) -> int` in
`source/ios_server/game_http.py` (which has zero engine/save/lock imports and
introduces no circular imports when imported by `clash_delivery.py` and
`rates_delivery.py`):

1. Validate `max_bytes >= 0` (exact `int`, not `bool`).
2. Read `values = headers.get_all('Content-Length', [])`. If `len(values) != 1`
   or `headers.get('Transfer-Encoding') is not None`, raise
   `ValueError('Expected one Content-Length.')`.
3. Validate `raw = values[0]`: must be non-empty, `raw.isascii()`, and
   `raw.isdigit()`; otherwise raise `ValueError('Expected one Content-Length.')`.
4. Normalize leading zeroes: `canonical = raw.lstrip('0') or '0'`.
5. Compare lexicographically before converting to `int`:
   `limit_text = str(max_bytes)`. If `len(canonical) > len(limit_text)` or
   `(len(canonical) == len(limit_text) and canonical > limit_text)`, raise
   `OverflowError('Request body too large.')`.
6. Convert the strictly bounded `canonical` string (`len <= len(str(max_bytes))`,
   at most 8 digits for 64 MiB) with `int(canonical)` and return it.

This exception contract (`ValueError` -> 400, `OverflowError` -> 413) already
matches `clash_delivery.serve()` and `rates_delivery.serve()`, and maps
directly to `send_body(400, ...)` / `send_body(413, ...)` in `game_http.py`.

Alternatives considered:

- Catching `ValueError` around `int()`: rejected because it misclassifies valid
  >4,300-digit lengths as 400 instead of 413 and fails on >4,300 leading zeroes.
- Raising `sys.set_int_max_str_digits()`: rejected as a process-wide global
  weakening that allows attacker-controlled big-int conversion work.
- Keeping separate ad-hoc parsers in `game_http.py`, `clash_delivery.py`, and
  `rates_delivery.py`: rejected because duplicated parsing caused the exact
  divergence found in review.

### Header canonicalization at the `game_http` boundary

After `length = parse_content_length(self.headers, limit)` succeeds in
`game_http.py::body_length()`, if `self.headers.get('Content-Length') != str(length)`,
call `self.headers.replace_header('Content-Length', str(length))`.

- Both `http.server.BaseHTTPRequestHandler` (`http.client.HTTPMessage`) and
  `local_game.LocalGame` (`email.message.Message`) support `replace_header()`.
- Canonicalizing once at the framing boundary preserves Liskov substitution for
  every wrapped `base.do_POST` (including `capture_server.py::_handle`, which
  reads `int(self.headers.get("Content-Length") or 0)` and logs
  `dict(self.headers.items())`).
- On HTTP/1.1 `Expect: 100-continue`, `handle_expect_100()` validates and
  canonicalizes before sending `100 Continue`, so the subsequent `do_POST()`
  check sees the canonical short header and passes immediately.

### Injected route-limit collaborator (`reports`)

Add `max_body = MAX_BODY` as a class attribute on `ClientReports` in
`source/ios_server/client_reports.py` (alongside its existing
`owns = staticmethod(owns)`). In `game_http.py::body_length()`:

```python
limit = reports.max_body if reports is not None and reports.owns(self.route()) else MAX_BODY
```

This removes the inline `from ios_server.client_reports import owns, MAX_BODY`
from `game_http.py` while keeping `handler(base, *, reports=None)` and
`hosting.py::Gameplay.start` backward-compatible.

### SOLID Mapping

- **S — Single Responsibility:** `parse_content_length` owns pure bounded
  framing validation only; `game_http.py::body_length` owns HTTP rejection
  responses and header canonicalization; `clash_delivery.py` and
  `rates_delivery.py` own their WebView form decoding; campaign mutation stays
  in `capture_server.py::_handle` and report persistence stays in
  `ClientReports.receive`.
- **O — Open/Closed:** Route-specific body limits are queried from the injected
  `reports` collaborator (`owns` / `max_body`) rather than hardcoded module
  imports inside `body_length()`.
- **L — Liskov Substitution:** Canonicalizing validated `Content-Length` at the
  `game_http` boundary preserves the postcondition that every wrapped
  `base.do_POST` (including `capture_server.Handler`) can safely parse
  `int(self.headers['Content-Length'])` within the route limit. HTTP/1.1 test
  doubles match `capture_server.Handler.protocol_version` when testing
  `Expect: 100-continue`.
- **I — Interface Segregation:** `parse_content_length` depends only on a
  header mapping (`get_all`, `get`) and `max_bytes: int`; `game_http.py`
  depends only on `reports.owns(route)` / `reports.max_body` and narrow handler
  methods (`headers`, `route`, `send_body`). No engine or save protocol enters
  this seam.
- **D — Dependency Inversion:** `game_http.py` depends on the injected
  `reports` collaborator interface rather than importing the concrete
  `ios_server.client_reports` module.

```mermaid
flowchart LR
    Request["Native HTTP POST"] --> Parse["parse_content_length(headers, limit)"]
    Parse -->|"ValueError (syntax / duplicate / TE)"| Bad["400 Bad Request"]
    Parse -->|"OverflowError (> limit)"| Large["413 Payload Too Large"]
    Parse -->|"bounded int"| Canon["Canonicalize Content-Length header"]
    Canon --> Dispatch["base.do_POST (encrypted action/query, report, or WebView)"]
    Bad --> Close["Close connection"]
    Large --> Close
```

### Concurrency, Persistence & Compatibility Invariants

- Header parsing SHALL have no save, report-directory, cache, or `STATE_LOCK`
  side effects.
- HTTP/1.1 `Expect: 100-continue` SHALL receive the exact same 400/413 decision
  as direct POST without emitting `100 Continue` on rejection.
- Rejection SHALL prevent canonical action dispatch, report persistence, and
  Clash reward claims.
- Valid 4 MiB gameplay, 64 MiB bound report, and 64 KiB WebView form boundaries
  SHALL remain accepted only on their existing routes.
- Legacy transport behavior outside the iOS adapters remains unchanged.

## Risks / Trade-offs

- **Risk:** A header with thousands of leading zeroes followed by a small
  number could pass `body_length()` and crash downstream `int()` readers.
  **Mitigation:** `body_length()` canonicalizes the validated `Content-Length`
  header via `replace_header()`, and `clash_delivery.py` / `rates_delivery.py`
  also call `parse_content_length()` directly so even direct (non-`game_http`)
  calls are safe.
- **Risk:** `test_ios_hosting.py`'s `Application.Base` defaults to `HTTP/1.0`,
  which silently skips `handle_expect_100()`. **Mitigation:** Cover
  `Expect: 100-continue` with `protocol_version = "HTTP/1.1"` so
  `handle_expect_100()` is genuinely exercised and proven not to emit
  `100 Continue` on malformed or oversized framing.
- **Risk:** Very large headers consume socket/parser memory up to Python's
  `http.client._MAXLINE` (64 KiB). **Mitigation:** Existing `http.server` line
  limits and socket timeouts remain intact; bounded comparison runs in linear
  time over the already-buffered header string without big-int allocation.
- **Risk:** Physical-iPhone behavior differs from host socket tests.
  **Mitigation:** Keep manual physical-iPhone validation in workflow follow-up;
  host tests do not establish physical-iPhone acceptance.
