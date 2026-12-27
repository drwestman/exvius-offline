# Spec Delta

## MODIFIED Requirements

### Requirement: DeliverIosRewardMailExplicitly

The iOS profile SHALL mail the pinned weekly summon gift once per rotation week
(current week only on return), due Global replay mails with days-played
appreciation brackets, and enabled verified free event units.
`InitializeRequest` and `RoutineHomeUpdateRequest` SHALL synchronize due mail
atomically; `MailListRequest`, diagnostics, and previews SHALL be read-only.
Mail SHALL add inbox entries only, and frozen/ephemeral commands SHALL grant
nothing.

#### Scenario: Return after several weeks

- **GIVEN** a previously synchronized campaign
- **WHEN** a later login or home synchronization reaches additional history
- **THEN** one current weekly gift and all unissued due historical mails are delivered
- **AND** repeated synchronization leaves the inbox, issue ledger, and save bytes unchanged.

#### Scenario: Synchronize verified free event units on login or home refresh

- **GIVEN** a live `ios-revival` campaign with `free_event_units` enabled and shipped `F_UNIT_MST.ndjson` containing every unit in `content/free_event_units.json`
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** each undelivered free event unit is mailed once as an unclaimed unit attachment with its configured `mail_id` and its root recorded in `exvius_free_event_units` in a single atomic save
- **AND** subsequent `MailListRequest`, `status`, `doctor`, and `rotation` queries remain strictly read-only without mutating `player.data` or the save file.

#### Scenario: Refuse free event unit delivery when disabled or non-live

- **GIVEN** an `ios-revival` campaign that has `free_event_units` disabled or is in `frozen` or `ephemeral` mode
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` runs
- **THEN** no free event unit mails or `exvius_free_event_units` receipts are written and the save file remains unchanged.

### Requirement: PreserveRewardMailIdentity

Reward issue keys and per-root free-event-unit receipts SHALL survive inbox
deletion; claiming, deleting, reloading, or clock rollback SHALL not reissue
delivered gifts. Original replay mail IDs SHALL remain logical keys, numeric
inbox IDs SHALL stay distinct across reward, free-event, catch-up, and automatic
allocations, and malformed settings, receipts, or unsupported attachments SHALL
fail without resetting ledgers. Diagnostics SHALL report malformed data without
repair.

#### Scenario: Mix reward and existing mail

- **GIVEN** catch-up mail and automatically numbered Arena mail
- **WHEN** weekly and replay gifts are delivered, received, and deleted
- **THEN** every native mail ID remains distinct
- **AND** issue records prevent duplicate delivery even when the inbox is empty.

#### Scenario: Claim, delete, and reload free event unit mail without reissue

- **GIVEN** an `ios-revival` campaign whose free event unit mails have been synchronized
- **WHEN** a player claims and deletes a free event unit mail (while other free event unit mails may remain unclaimed in the inbox), reloads from disk, and triggers another `InitializeRequest` or `RoutineHomeUpdateRequest`
- **THEN** the claimed unit is credited once to the roster, its root receipt in `exvius_free_event_units` prevents re-delivery, and unclaimed already-delivered free event unit mails do not block subsequent weekly or replay synchronization
- **AND** existing v1 saves lacking the `free_event_units` setting key load cleanly as enabled without mutating `ios_mail_rewards` or reissuing prior weekly/replay mail.

#### Scenario: Roll back on invalid free event unit catalogue or save failure

- **GIVEN** a `free_event_units.json` entry whose unit is missing from `F_UNIT_MST.ndjson`, is a Brave Shift form, has a mismatched root, has an undelivered `mail_id` colliding with an existing inbox or issued reward ID, or fails atomic save persistence
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** synchronization fails visibly before publishing any partial weekly, replay, or free-event mail
- **AND** the previous inbox, `ios_mail_rewards` ledger, `exvius_free_event_units` receipts, and save bytes remain intact.

#### Scenario: Report malformed free event unit receipts or catalogue read-only

- **GIVEN** a campaign save (initialized or uninitialized) with malformed `exvius_free_event_units` receipts, or a damaged `content/free_event_units.json` catalogue
- **WHEN** `status`, `doctor`, or `rotation` inspects the installation
- **THEN** diagnostics report the error visibly without repairing or modifying the save or catalogue files
- **AND** no engine state loader is imported.
