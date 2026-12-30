# Spec Delta

## MODIFIED Requirements

### Requirement: ServeIosMonthlyLoginRotation

On `ios-revival`, `LoginBonusRequest` (`vw9RP3i4`) SHALL build the 28-day daily login calendar for the current month in the campaign's saved timezone by merging `rotation.shared_days` and `rotation.monthly_days[MM]` from `login_calendar.json`. Daily-login mail delivery SHALL track rotation receipts under `rotation:YYYY-MM`, use a disjoint `951000000000` mail ID band, and deliver all unissued reached rotation days once while leaving `legacy` profile behavior unchanged.

#### Scenario: Serve current month's 28-day rotation board on ios-revival

- **GIVEN** a live `ios-revival` campaign logging in during a calendar month `MM` (`01`–`12`) in the campaign's saved timezone
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled
- **THEN** the reply returns 28 daily rows combining `rotation.shared_days` with `rotation.monthly_days[MM]`
- **AND** advancing the daily counter delivers that day's rotation reward once to the Mailbox as a native daily-login mail with `mail_id` `951000000000 + YYYYMM * 100 + day` and records `login_bonus.issued_rewards["rotation:YYYY-MM"]` without duplicating on repeat logins or after deleting the mail.

#### Scenario: Upgrade an existing pre-rotation save mid-month without suppressing mail or colliding IDs

- **GIVEN** a live `ios-revival` save that already logged in during the current calendar month under a legacy schedule (`month: "2019-Jul"`, `day: 5`, `issued_rewards: {"2026-12": 5}`) and still retains an older `900020261201` daily-login mail in its Mailbox
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled in `2026-12`
- **THEN** the calendar resets to Day 1 of the `2026-Dec` rotation board
- **AND** Day 1's rotation reward is delivered as a new unread Mailbox entry with `mail_id` `951020261201` alongside the existing legacy mail
- **AND** `login_bonus.issued_rewards["rotation:2026-12"]` is recorded as `1` while leaving `issued_rewards["2026-12"]` intact.

#### Scenario: Catch up unissued reached rotation days for saves already past day 1

- **GIVEN** a live `ios-revival` save already on `month: "2026-Dec"` at `day: 2` on `2026-12-30` with `issued_rewards: {"2026-12": 5}` and no `rotation:2026-12` receipt yet
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled on `2026-12-30`
- **THEN** every unissued reached rotation day (`1` and `2`) is delivered once to the Mailbox using `951020261201` and `951020261202`
- **AND** `login_bonus.issued_rewards["rotation:2026-12"]` advances to `2`
- **AND** repeating `LoginBonusRequest` on the same day or after deleting those mails delivers no duplicates.

#### Scenario: Legacy profile keeps historical months login calendar

- **GIVEN** a session running on the `legacy` profile
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled
- **THEN** the reply continues selecting the historical `login_calendar.json['months']` entry for the active season (or `LOGIN_MONTH` fallback), records receipts under `issued_rewards["YYYY-MM"]`, and uses the `900000000000` mail ID band without switching to `rotation`.

#### Scenario: Fail visibly on malformed login_calendar.json rotation metadata

- **GIVEN** a `login_calendar.json` whose `rotation` section is missing required days, contains invalid month keys, or has malformed `[kind, id, count]` triples
- **WHEN** the rotation calendar is loaded or inspected by `doctor`
- **THEN** validation raises a clear error without fabricating fallback rewards or mutating files.
