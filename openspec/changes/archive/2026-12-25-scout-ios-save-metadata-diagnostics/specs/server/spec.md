# Spec Delta

## MODIFIED Requirements

### Requirement: PlayerStateValidation

The system SHALL validate PlayerState according to these rules:
- Mode must be one of 'live', 'ephemeral', or 'frozen'
- State mutations must be rejected when mode is 'frozen'
- Natural orb and NRG recovery must respect authored maximum capacity thresholds
- All units and beasts assigned to active decks must exist in player state collections
- Persisted metadata overlay labels SHALL be a list of strings; malformed metadata SHALL fail loading explicitly before state publication.

#### Scenario: LoadAndNormalizePlayerState
- **GIVEN** A saved player state data payload
- **WHEN** load() is invoked
- **THEN** State is upgraded to current schema version, normalized, and verified for state coherence

#### Scenario: ServeClientResponseProjection
- **GIVEN** An active player state
- **WHEN** apply_to_reply() is called
- **THEN** Projections for unit rows, deck rows, equipment, and orb statuses are assembled into the reply

#### Scenario: Reject malformed persisted metadata

- **GIVEN** a syntactically valid saved player state whose metadata overlay field is not a list of strings
- **WHEN** the canonical state loader reads the save
- **THEN** loading fails with a clear validation error rather than an uncaught shape exception
- **AND** the original save remains byte-for-byte unchanged.
