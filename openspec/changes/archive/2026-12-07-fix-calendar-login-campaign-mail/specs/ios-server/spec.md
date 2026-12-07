# Spec Delta

## ADDED Requirements

### Requirement: DifferentiateHandlerErrorsInConnectivityLog
The iOS HTTP/HTTPS server error handler SHALL distinguish TLS and socket transport errors from uncaught application exceptions, logging the exception type and safe summary/location for application exceptions without recording request bodies, headers, or credentials.

#### Scenario: Log TLS or socket failure as a transport error
- **GIVEN** an incoming iOS client connection whose handler fails with `ssl.SSLError` or a socket `OSError`
- **WHEN** the server invokes `handle_error`
- **THEN** the connectivity log records the TLS/client connection failure message without leaking request data.

#### Scenario: Log uncaught application exception with exception details
- **GIVEN** an incoming iOS request whose handler raises a non-transport Python exception such as `KeyError` or `ValueError`
- **WHEN** the server invokes `handle_error`
- **THEN** the connectivity log records that a request handler exception occurred along with the exception class, message, and failing frame location
- **AND** does not attribute the failure to certificate trust or hostname configuration, and does not log request bodies or headers.
