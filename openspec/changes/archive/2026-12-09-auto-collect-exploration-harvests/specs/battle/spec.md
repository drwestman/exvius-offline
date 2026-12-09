# Spec Delta

## ADDED Requirements

### Requirement: AutoCollectExplorationHarvestsOnClear

When a live-campaign exploration mission ends with `cleared=True`, the server SHALL automatically credit and project all pre-rolled collection point rewards recorded for that attempt onto the mission result response, regardless of client-reported taps. Non-clear exits SHALL retain reported-only settlement, and collection rewards SHALL settle at most once per attempt.

#### Scenario: Clear exploration without tapping any sparkles
- **GIVEN** a live exploration attempt with pre-rolled collection point rewards
- **WHEN** the exploration ends with `cleared=True` and the client reports no collection items
- **THEN** all pre-rolled collection point rewards are credited to player inventory once and projected onto the mission result collection channels

#### Scenario: Clear exploration after tapping a subset of sparkles
- **GIVEN** a live exploration attempt with multiple pre-rolled collection point rewards
- **WHEN** the exploration ends with `cleared=True` and the client reports only a subset of those items
- **THEN** the full pre-rolled collection point reward totals are credited once without double-counting the manually tapped items and projected onto the mission result collection channels

#### Scenario: Exit exploration early without clearing
- **GIVEN** a live exploration attempt with pre-rolled collection point rewards
- **WHEN** the exploration ends with `cleared=False` and the client reports a subset (or none) of those items
- **THEN** only the client-reported items (capped by the pre-rolled totals) are credited to inventory and projected onto the mission result collection channels

#### Scenario: Retry mission end after auto-collected clear
- **GIVEN** an exploration attempt whose pre-rolled collection rewards were already auto-settled on clear
- **WHEN** the same mission end request is retried
- **THEN** no additional items are credited to inventory and the previously settled collection rewards are reprojected onto the mission result response
