# Spec Delta

## ADDED Requirements

### Requirement: GateWholeStateStagingOnStageableRequestInput
The per-request pipeline SHALL snapshot the whole campaign for field-treasure settlement, and enter the full-player staged candidate for party deck edits, only when the decoded request carries input those commands act on. A request carrying neither SHALL leave campaign data, dirty flag, player identity, and saved bytes untouched without cloning the campaign. Requests that carry such input SHALL keep their existing rollback and atomicity.

#### Scenario: Skip campaign cloning for requests without treasure or deck-edit input
- **GIVEN** an initialized live `ios-revival` campaign with a roster, inventory, and saved bytes recorded
- **WHEN** a request carrying neither a town-chest group, a mission chest group, nor a deck-edit group passes through the treasure and deck-edit steps
- **THEN** no whole-campaign snapshot and no staged player candidate is created
- **AND** `player.data`, the dirty flag, the `State.player` object identity, and the save file bytes equal their values before the request
- **AND** the reply equals the reply produced by always taking the snapshot.

#### Scenario: Match the always-stage oracle across request shapes
- **GIVEN** an always-stage serial oracle and the gated implementation, each on its own copy of the same campaign
- **WHEN** both process the same table of bodies: absent, empty, malformed JSON, a non-object JSON value, an object without the groups, a group that is not a list, a group list with only non-object rows, a group naming unknown towns or decks, and valid settlement or deck-edit bodies
- **THEN** replies, final `player.data`, dirty flag, and recorded diagnostic notes are equal for every shape
- **AND** the snapshot or staged candidate is created exactly when the body carries stageable input.

#### Scenario: Keep rollback for treasure settlement that fails midway
- **GIVEN** a request whose town-chest or mission-chest rows reach a reward grant that raises before completion
- **WHEN** the treasure step runs
- **THEN** the snapshot is taken before any mutation, the campaign data and dirty flag are restored, and the exception propagates
- **AND** a retried identical request after the fault is cleared credits each chest once.

#### Scenario: Keep staged deck edit, malformed-body diagnostic, and frozen policy
- **GIVEN** a deck-edit request group, a malformed non-empty body, and a campaign in frozen mode
- **WHEN** the deck-edit step runs for each
- **THEN** a valid group is applied through the staged candidate and committed only when it changed data
- **AND** the malformed body still records the unparseable-body note without changing the campaign
- **AND** the frozen campaign still records the frozen-state note without applying the edit.

#### Scenario: Preserve profile isolation and request ordering under the state lock
- **GIVEN** concurrent requests, some with treasure or deck-edit input and some without, on the same engine
- **WHEN** they execute under the canonical state lock
- **THEN** each request's snapshot decision depends only on its own body and reply, with no state retained between requests
- **AND** `legacy` profile treasure settlement and its saves behave exactly as before.
