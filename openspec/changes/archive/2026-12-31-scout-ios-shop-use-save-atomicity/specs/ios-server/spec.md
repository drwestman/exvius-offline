# Spec Delta

## ADDED Requirements

### Requirement: PersistNativeOrbRechargeAtomically

On `ios-revival`, a `ShopUseRequest` (orb-family recharge or esper board reset)
SHALL stage its mutation and persist the complete candidate before publishing
the change or returning a reply that represents it. Non-live, uninitialized,
non-persisting, or no-op requests SHALL not write; a save failure SHALL retain
the prior campaign, return an unchanged-state reply, and report diagnostics.
Legacy behavior SHALL remain unchanged.

#### Scenario: Commit an orb recharge before publishing it

- **GIVEN** an initialized live iOS campaign and a valid local shop row for an orb recharge
- **WHEN** the native client sends an encrypted `ShopUseRequest` and persistence succeeds
- **THEN** the charge and orb refill are saved together before the updated state is published
- **AND** the protocol-compatible reply reflects the saved campaign and a reload retains the same result

#### Scenario: Preserve campaign when an orb recharge cannot be saved

- **GIVEN** an initialized live iOS campaign with a valid orb-recharge request and a durable save
- **WHEN** persistence fails while processing the encrypted `ShopUseRequest`
- **THEN** the live campaign and durable save remain unchanged
- **AND** the protocol-compatible reply projects the unchanged campaign rather than the uncommitted charge or refill
- **AND** server diagnostics report the persistence failure

#### Scenario: Preserve campaign when an esper board reset cannot be saved

- **GIVEN** an initialized live iOS campaign with an owned esper that has learned board pieces and a durable save
- **WHEN** persistence fails while processing an encrypted `ShopUseRequest` for `shopId` `60`
- **THEN** the live campaign, esper board, reset count, Lapis balance, and durable save remain unchanged
- **AND** server diagnostics report the persistence failure

#### Scenario: Skip writes for non-live, uninitialized, non-persisting, or refused ShopUse requests

- **GIVEN** an `ios-revival` engine whose campaign is `ephemeral`, `frozen`, uninitialized, or running with persistence disabled, or a live campaign receiving a refused/no-op `ShopUseRequest`
- **WHEN** the encrypted `ShopUseRequest` is processed
- **THEN** no campaign mutation or save write occurs
- **AND** the reply projects the unchanged campaign without reporting a spurious persistence failure

#### Scenario: Keep legacy ShopUse handling

- **GIVEN** the canonical engine is running with the legacy profile
- **WHEN** it processes a `ShopUseRequest`
- **THEN** its existing reply and persistence behavior remain unchanged.
