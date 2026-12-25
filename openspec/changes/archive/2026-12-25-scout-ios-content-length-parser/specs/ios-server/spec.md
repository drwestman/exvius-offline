# Spec Delta

## MODIFIED Requirements

### Requirement: BoundNativePostFraming

Native POST SHALL require one nonnegative ASCII decimal `Content-Length` within
the route limit (4 MiB gameplay, 64 MiB reports, 64 KiB WebView) and reject
transfer encoding before dispatch, including `Expect: 100-continue`. Parsing
SHALL bound comparison before `int()` and canonicalize accepted headers.
Connections SHALL close with bounded socket timeouts.

- **Implementation**: `game_http.py`, `http.py`, `clash_delivery.py`, `rates_delivery.py`

#### Scenario: Reject oversized or ambiguous framing

- **GIVEN** missing, duplicate, negative, or non-ASCII-decimal `Content-Length`, `Transfer-Encoding`, or a syntactically valid decimal exceeding the route limit (including decimal text exceeding Python's 4,300-digit integer conversion limit)
- **WHEN** a native gameplay POST or HTTP/1.1 `Expect: 100-continue` POST arrives
- **THEN** syntactically invalid or ambiguous framing receives HTTP 400 and syntactically valid oversized decimals receive HTTP 413
- **AND** canonical action dispatch, report persistence, and Clash reward claims do not run
- **AND** the campaign, private reports, and save state remain unchanged

#### Scenario: Accept canonicalized leading-zero lengths within route limits

- **GIVEN** a native gameplay POST or bound report upload carrying a single nonnegative ASCII decimal `Content-Length` with leading zeroes (including more than 4,300 leading zeroes) whose value is at or below the route-specific limit
- **WHEN** the request arrives at the game HTTP framing adapter
- **THEN** the adapter parses the bounded length and canonicalizes `Content-Length` before downstream dispatch
- **AND** canonical dispatch or the WebView/report adapter receives the exact declared body without integer-conversion errors
- **AND** a value above 64 MiB for bound reports, 4 MiB for ordinary gameplay, or 64 KiB for native Clash/Drop Rates forms receives HTTP 413
