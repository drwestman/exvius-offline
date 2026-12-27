# Spec Delta

## MODIFIED Requirements

### Requirement: InitializeCampaignExplicitly

`InitializeRequest` or `init-campaign` SHALL atomically persist the replay
anchor, immutable settings, starting simulated friendships, reward-mail settings,
and home-carousel settings in one save without changing an existing anchor.
Candidate state SHALL publish only after save; projections SHALL not create an
anchor, and frozen persistence SHALL reject initialization.

#### Scenario: Retry after initialization

- **GIVEN** an initialized campaign
- **WHEN** initialization repeats after a request retry or process restart
- **THEN** the original anchor and settings remain unchanged.

#### Scenario: Fail the initialization save

- **GIVEN** a loaded campaign
- **WHEN** its candidate initialization cannot save
- **THEN** initialization reports failure
- **AND** the original player and previous save remain authoritative.

#### Scenario: Reject a symlinked save staging path

- **GIVEN** an initialized iOS campaign and a symlink where its save staging
  file would be created
- **WHEN** initialization or a gameplay transaction attempts to save
- **THEN** the save SHALL NOT follow the symlink or modify any outside file
- **AND** the save SHALL report persistence failure with the previous campaign
  bytes and in-memory state authoritative
- **AND** the campaign path SHALL not become a symlink.
