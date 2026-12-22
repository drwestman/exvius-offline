# Spec Delta

## ADDED Requirements

### Requirement: KeepNativeClashRewardPageReadsReadOnly

The iOS gameplay server SHALL serve Clash reward and ranking pages as read-only projections for GET and HEAD (including when a valid claim token is present), and SHALL keep the ranking page read-only for POST as well.

#### Scenario: Read a claimable rewards page with GET

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives a GET request for the rewards page, including a valid claim token in the query string
- **THEN** the page is returned with a POST collection form carrying the token
- **AND** no rewards are granted and campaign state and save bytes remain unchanged

#### Scenario: Inspect a claimable rewards page with HEAD

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives a HEAD request for the rewards page, including a valid claim token
- **THEN** the response has the GET representation's content length and no body
- **AND** campaign state and save bytes remain unchanged

#### Scenario: Keep the ranking page read-only across methods

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives GET, HEAD, or POST for the Clash ranking page with a valid claim token in the query string or body
- **THEN** the ranking page is served without granting rewards
- **AND** campaign state and save bytes remain unchanged

### Requirement: CollectNativeClashRewardsAtomicallyByPost

Native Clash reward collection SHALL accept only POST requests to the rewards page carrying a valid claim token in a bounded form body, staging and saving campaign state atomically before publishing or reporting collection, while legacy GET collection remains unchanged.

#### Scenario: Collect rewards through the explicit POST form

- **GIVEN** an initialized iOS campaign with selected rewards and a valid claim token
- **WHEN** the generated native form submits that token in the POST body to the rewards page
- **THEN** the claim is applied and persisted once and the response reflects the collected state
- **AND** repeating the same POST does not grant the rewards again or rewrite the save

#### Scenario: Reject query-only, invalid, or malformed POST claims

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives a POST to the rewards page with the token only in the query string, an invalid/missing body token, or a malformed/oversized body
- **THEN** no rewards are granted and campaign state and save bytes remain unchanged
- **AND** malformed or oversized bodies receive a 400 or 413 error response

#### Scenario: Preserve prior state when campaign persistence fails

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards and a failing save target
- **WHEN** a valid POST claim is submitted to the rewards page
- **THEN** the server returns a 500 error without reporting collected rewards
- **AND** the in-memory campaign state and prior on-disk save bytes remain unchanged

#### Scenario: Preserve legacy reward-page collection

- **GIVEN** a legacy-profile campaign with selected rewards and a valid claim token
- **WHEN** its existing GET collection link is followed
- **THEN** the legacy page and single-claim behavior remain unchanged
