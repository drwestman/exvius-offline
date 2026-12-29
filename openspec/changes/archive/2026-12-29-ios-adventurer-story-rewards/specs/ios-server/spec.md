# Spec Delta

## ADDED Requirements

### Requirement: DeliverAdventurerStoryMaterialMilestones

On `ios-revival`, the server SHALL deliver each of the 40 awakening-material milestone bundles from `content/adventurer_story.json` once to the Mailbox when its story mission appears in `progress.cleared_missions`, using deterministic `960000000000 + int(mission_id)` IDs and durable `exvius_adventurer_story_rewards` receipts, leaving `adventurer_story.json` and `legacy` unchanged.

#### Scenario: Newly cleared story milestone delivers awakening materials atomically to Mailbox

- **GIVEN** a live `ios-revival` campaign with `adventurer_story_rewards` enabled that has not yet cleared story mission `1110103` (*Earth Shrine - Exit*)
- **WHEN** the player completes mission `1110103` (recording it in `progress.cleared_missions`) and settles the mission or synchronizes on home refresh
- **THEN** a single Mailbox entry titled `"Adventurer Story: Earth Shrine - Exit"` with `mail_id` `"960001110103"` and the milestone's `materials` attachments (`20:290010000:56`) is delivered atomically
- **AND** `exvius_adventurer_story_rewards["1110103"]` is recorded as `true` in the same save.

#### Scenario: Retroactive delivery on login or home refresh for already-cleared story missions

- **GIVEN** an existing live `ios-revival` save (including a v1 save lacking the `adventurer_story_rewards` setting key) whose `progress.cleared_missions` already includes multiple Adventurer Story material milestones (e.g. `1110103` and `1110201`) with no `exvius_adventurer_story_rewards` receipts yet
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** all undelivered cleared milestone bundles are mailed once in a single atomic save with their deterministic `960000000000 + int(mission_id)` IDs and recorded in `exvius_adventurer_story_rewards`
- **AND** uncleared milestones are not delivered.

#### Scenario: Refuse Adventurer Story delivery when disabled or non-live

- **GIVEN** an `ios-revival` campaign initialized with `EXVIUS_ADVENTURER_STORY_REWARDS=0`, or running in `frozen` or `ephemeral` mode
- **WHEN** `InitializeRequest`, `RoutineHomeUpdateRequest`, or mission completion runs
- **THEN** no Adventurer Story milestone mails or `exvius_adventurer_story_rewards` receipts are written and the save file remains unchanged.

## MODIFIED Requirements

### Requirement: DeliverIosRewardMailExplicitly

The iOS profile SHALL mail the weekly summon gift once per rotation week, due Global replay mails, enabled verified free event units, and enabled cleared Adventurer Story awakening-material milestones. `InitializeRequest`, `RoutineHomeUpdateRequest`, and story-milestone settlement SHALL synchronize due mail atomically; `MailListRequest`, diagnostics, and previews SHALL be read-only, and frozen/ephemeral commands SHALL grant nothing.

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

#### Scenario: MailListRequest and diagnostics stay read-only when cleared milestones are pending

- **GIVEN** a live `ios-revival` save with a cleared Adventurer Story milestone not yet synchronized
- **WHEN** `MailListRequest` (`KQHpi0D7`), `status`, `doctor`, or `rotation` runs
- **THEN** no mail is delivered and `player.data` and the save file remain unmodified.

### Requirement: PreserveRewardMailIdentity

Reward issue keys, free-event-unit receipts, and per-mission Adventurer Story receipts SHALL survive inbox deletion without reissuing delivered gifts. Numeric inbox IDs SHALL stay distinct across all mail bands, malformed settings, receipts, or unsupported attachments SHALL fail atomically without resetting ledgers, and diagnostics SHALL report errors read-only.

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

#### Scenario: Claim, delete, and reload Adventurer Story milestone mail without reissue

- **GIVEN** an `ios-revival` campaign that has received an Adventurer Story milestone mail for cleared mission `1110103`
- **WHEN** the player claims and deletes the mail (while other milestone mails may remain unclaimed in the inbox), reloads from disk, and triggers another `InitializeRequest` or `RoutineHomeUpdateRequest`
- **THEN** all awakening materials in the bundle are credited once, `exvius_adventurer_story_rewards["1110103"]` prevents re-delivery, and unclaimed already-delivered milestone mails do not cause ID collision errors on subsequent syncs.

#### Scenario: Roll back on invalid Adventurer Story milestone attachment, ID collision, or save failure

- **GIVEN** an Adventurer Story milestone entry with an unsupported attachment, an undelivered `mail_id` colliding with an existing inbox or issued reward ID, or a failing save operation
- **WHEN** synchronization runs
- **THEN** synchronization fails visibly before publishing any partial weekly, replay, free-event, or Adventurer Story mail
- **AND** the previous inbox, `ios_mail_rewards` ledger, `exvius_adventurer_story_rewards` receipts, and save bytes remain intact.

#### Scenario: Report malformed Adventurer Story receipts or catalogue read-only

- **GIVEN** a campaign save (initialized or uninitialized) with malformed `exvius_adventurer_story_rewards` receipts, or a damaged `content/adventurer_story.json` catalogue
- **WHEN** `status`, `doctor`, or `rotation` inspects the installation
- **THEN** diagnostics report the error visibly without repairing or modifying the save or catalogue files
- **AND** no engine state loader is imported.
