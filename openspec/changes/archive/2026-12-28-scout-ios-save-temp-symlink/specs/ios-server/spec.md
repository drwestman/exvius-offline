# Spec Delta

## ADDED Requirements

### Requirement: ContainCampaignSaveStaging

Canonical iOS campaign saves SHALL stage serialized state in a unique regular
file inside the validated private save directory, sync staged bytes before
atomic replacement, and never follow symlinks. Stale sibling `.tmp` symlinks
SHALL be ignored without outside writes, while symlinked targets, escaping
parents, out-of-root paths, or pre-publication failures SHALL fail closed and
keep prior save bytes and in-memory state authoritative.

#### Scenario: Ignore a stale legacy staging symlink

- **GIVEN** an initialized iOS campaign and a symlink at the legacy `<save>.tmp`
  sibling path pointing outside the private runtime
- **WHEN** initialization or a gameplay transaction saves
- **THEN** the save SHALL NOT open, follow, or modify the outside target
- **AND** the save SHALL succeed via a unique regular staging file
- **AND** the campaign path SHALL remain a regular file containing the new state.

#### Scenario: Reject a symlinked save target or escaping parent

- **GIVEN** an initialized iOS campaign where the save path itself is a symlink,
  its save directory resolves via symlink outside the private runtime, or its
  target lies outside the private runtime root
- **WHEN** initialization or a gameplay transaction attempts to save
- **THEN** no outside file SHALL be created or modified
- **AND** the save SHALL report persistence failure with previous campaign bytes
  and in-memory state authoritative.

#### Scenario: Preserve previous save on pre-publication failure

- **GIVEN** an initialized iOS campaign with an existing regular save file
- **WHEN** staging creation, writing, file sync, or atomic replacement fails
  before publication
- **THEN** the save SHALL report persistence failure
- **AND** the previous campaign bytes and in-memory state SHALL remain
  authoritative with no leftover staging file.
