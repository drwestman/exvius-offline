# Spec Delta

## MODIFIED Requirements

### Requirement: KeepDiagnosticsReadOnly

Doctor, status, rotation, verify-data, plan-data and verify-packs SHALL neither
import the engine state loader nor create files, initialize campaigns, download
assets, or start services. Malformed
saved data SHALL be reported without repair, quarantine, or replacement. Read-only
queries SHALL validate canonical player metadata through `state_validation` before
reporting a save as usable.

#### Scenario: Inspect an unconfigured installation

- **GIVEN** missing data and no private runtime directory
- **WHEN** diagnostics or calendar previews run
- **THEN** missing prerequisites and a provisional calendar are reported
- **AND** the filesystem remains unchanged.

#### Scenario: Report malformed canonical save metadata

- **GIVEN** a syntactically valid save whose root is not an object, whose `meta` is not an object, or whose `meta.overlay` is not a list of strings
- **WHEN** `status`, `doctor`, `rotation`, or `Gameplay.preflight` inspects the save
- **THEN** the query rejects the save with an actionable `ValueError` (reported as an error by `status` and `doctor`)
- **AND** the save bytes and directory contents remain unchanged
- **AND** the query does not import `player_state` or `capture_server` or create files.
