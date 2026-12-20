# Spec Delta

## MODIFIED Requirements

### Requirement: CollectNativeReportsWithoutGameplayWrites

The prepared iOS engine SHALL bind a private diagnostic adapter; `EXVIUS_CLIENT_REPORTS=1`
SHALL request logs on `GameSetting` only. Uploads SHALL bypass gameplay commands
and return encrypted acknowledgments without saving when disabled or failing on
invalid/unsaved uploads when enabled. Closing SHALL unbind the adapter.

#### Scenario: Receive a queued log with diagnostics disabled

- **GIVEN** a native campaign and disabled diagnostic storage
- **WHEN** an encrypted queued report arrives
- **THEN** the reply acknowledges it without saving its body or changing campaign bytes
- **AND** periodic home replies never request another log.

#### Scenario: Accept a report with native manual padding

- **GIVEN** opt-in diagnostics and a valid report whose decrypted request ends with the client's complete manual PKCS#7 padding
- **WHEN** the report is uploaded through the native encrypted request path
- **THEN** the report is saved and acknowledged without a campaign write.

#### Scenario: Reject arbitrary data after a report document

- **GIVEN** opt-in diagnostics and a report document followed by bytes that are not its complete native manual PKCS#7 padding
- **WHEN** the decrypted upload is parsed
- **THEN** it fails without saving a report or returning a successful encrypted acknowledgment
- **AND** campaign state remains unchanged.

#### Scenario: Reject a deeply nested malformed report without dropping the request

- **GIVEN** opt-in diagnostics and an encrypted report whose JSON nesting exceeds the parser's supported depth
- **WHEN** the native report upload is decrypted and parsed
- **THEN** the response contains no successful encrypted acknowledgment
- **AND** no report is saved and campaign state remains unchanged
- **AND** a following valid report can still be received by the running service.

- **Implementation**: `ClientReports::source/ios_server/client_reports.py`, `project::source/ios_server/client_reports.py`, `parse_report_payload::source/ios_server/client_reports.py`
