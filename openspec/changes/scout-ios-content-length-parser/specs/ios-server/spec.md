# Spec Delta

## MODIFIED Requirements

### Requirement: BoundNativePostFraming

Native gameplay POST SHALL require one nonnegative decimal `Content-Length` <=
4 MiB (<= 64 MiB for bound native report uploads) and reject transfer encoding
before dispatch, applying the same check to `Expect: 100-continue`. Connections
SHALL close after response with bounded socket I/O timeouts.

- **Implementation**: `handler::source/ios_server/game_http.py`, `Server::source/ios_server/http.py`

#### Scenario: Reject oversized or ambiguous framing

- **GIVEN** missing, duplicate, negative or oversized `Content-Length`, transfer encoding, or decimal text that exceeds the implementation's bounded integer parsing limit
- **WHEN** a native gameplay POST arrives
- **THEN** it receives an HTTP 400 or 413 response
- **AND** the canonical action is not dispatched
- **AND** the campaign, private reports, and save state remain unchanged

#### Scenario: Preserve route-specific report limits

- **GIVEN** a bound native report-upload route or an ordinary native gameplay route
- **WHEN** a POST carries a syntactically valid decimal `Content-Length` at or below the route-specific limit
- **THEN** canonical dispatch or the report adapter SHALL receive the declared bounded body
- **AND** a length above 64 MiB for reports or 4 MiB for ordinary gameplay SHALL receive 413
