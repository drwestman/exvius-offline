# Spec Delta

## ADDED Requirements

### Requirement: ServeIosMonthlyLoginRotation

On `ios-revival`, `LoginBonusRequest` (`vw9RP3i4`) SHALL build the 28-day daily login calendar for the current month in the campaign's saved timezone by merging `rotation.shared_days` and `rotation.monthly_days[MM]` from `login_calendar.json`, preserving idempotent daily-login mail delivery and leaving `legacy` profile behavior unchanged.

#### Scenario: Serve current month's 28-day rotation board on ios-revival

- **GIVEN** a live `ios-revival` campaign logging in during a calendar month `MM` (`01`–`12`) in the campaign's saved timezone
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled
- **THEN** the reply returns 28 daily rows combining `rotation.shared_days` with `rotation.monthly_days[MM]`
- **AND** advancing the daily counter delivers that day's rotation reward once to the Mailbox as a native daily-login mail without duplicating on repeat logins the same day.

#### Scenario: Legacy profile keeps historical months login calendar

- **GIVEN** a session running on the `legacy` profile
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled
- **THEN** the reply continues selecting the historical `login_calendar.json['months']` entry for the active season (or `LOGIN_MONTH` fallback) without switching to `rotation`.

#### Scenario: Fail visibly on malformed login_calendar.json rotation metadata

- **GIVEN** a `login_calendar.json` whose `rotation` section is missing required days, contains invalid month keys, or has malformed `[kind, id, count]` triples
- **WHEN** the rotation calendar is loaded or inspected by `doctor`
- **THEN** validation raises a clear error without fabricating fallback rewards or mutating files.

## MODIFIED Requirements

### Requirement: DeliverIosRewardMailExplicitly

The iOS profile SHALL mail the weekly summon gift once per rotation week, due Global replay mails, enabled verified free event units, enabled cleared Adventurer Story awakening-material milestones, and enabled annual holiday gifts from `login_calendar.json['rotation']['holidays']`. `InitializeRequest`, `RoutineHomeUpdateRequest`, and story-milestone settlement SHALL synchronize due mail atomically; `MailListRequest`, diagnostics, and previews SHALL be read-only, and frozen/ephemeral commands SHALL grant nothing.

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

#### Scenario: Deliver annual fixed and movable holiday gifts on their local calendar date

- **GIVEN** a live `ios-revival` campaign with `holiday_gifts` enabled (including existing v1 saves where the key is omitted) whose saved-timezone local date matches a fixed holiday (`01-01`, `02-14`, `10-31`, `12-25`) or movable holiday (Gregorian Easter Sunday or US Thanksgiving — 4th Thursday of November)
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** that holiday's gift mail is delivered once with its configured title, message, attachments, and deterministic numeric `mail_id` in the `950000000000` band, and recorded in `exvius_holiday_gifts` under `<year>:<holiday>` in the same atomic save
- **AND** subsequent `MailListRequest`, `status`, `doctor`, and `rotation` queries remain strictly read-only.

#### Scenario: Refuse holiday gift delivery when disabled or non-live

- **GIVEN** an `ios-revival` campaign initialized with `EXVIUS_HOLIDAY_GIFTS=0`, or running in `frozen` or `ephemeral` mode
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` runs on a holiday date
- **THEN** no holiday gift mail or `exvius_holiday_gifts` receipt is written and the save file remains unchanged.

### Requirement: PreserveRewardMailIdentity

Reward issue keys, free-event-unit receipts, per-mission Adventurer Story receipts, and per-year holiday gift receipts SHALL survive inbox deletion without reissuing delivered gifts. Numeric inbox IDs SHALL stay distinct across all mail bands, malformed settings, receipts, or unsupported attachments SHALL fail atomically without resetting ledgers, and diagnostics SHALL report errors read-only.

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

#### Scenario: Claim, delete, and reload annual holiday gift mail without same-year reissue

- **GIVEN** an `ios-revival` campaign that has received a holiday gift mail for year `Y`
- **WHEN** the player claims and deletes the mail, reloads from disk, and synchronizes again on the same holiday date in year `Y`
- **THEN** `exvius_holiday_gifts["<Y>:<holiday>"]` prevents duplicate delivery in year `Y`
- **AND** when the same holiday arrives in year `Y + 1`, a new distinct `mail_id` (`950000000000 + (Y + 1) * 100 + index`) is delivered once.

#### Scenario: Roll back on invalid holiday gift attachment, ID collision, or save failure

- **GIVEN** a holiday gift entry with an unsupported attachment, a `mail_id` colliding with an existing inbox or issued reward ID, or a failing save operation
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** synchronization fails visibly before publishing any partial weekly, replay, free-event, or holiday mail
- **AND** the previous inbox, `ios_mail_rewards` ledger, `exvius_holiday_gifts` receipts, and save bytes remain intact.

#### Scenario: Report malformed holiday receipts or rotation metadata read-only

- **GIVEN** a campaign save (initialized or uninitialized) with malformed `exvius_holiday_gifts` receipts, or a damaged `login_calendar.json['rotation']`
- **WHEN** `status`, `doctor`, or `rotation` inspects the installation
- **THEN** diagnostics report the error visibly without repairing or modifying the save or metadata files
- **AND** no engine state loader is imported.
