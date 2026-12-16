# Spec Delta

## ADDED Requirements

### Requirement: Chronological Ordering of Nightly Jobs
The interactive nightly job manager SHALL order discovered LaunchAgent jobs chronologically by their scheduled `StartCalendarInterval` time (`Hour`, `Minute`) with `Label` as a deterministic tie-breaker, placing periodic (missing `Hour`) and unscheduled jobs after timed jobs.

#### Scenario: Jobs with distinct scheduled times are ordered chronologically
- **GIVEN** `scripts/launchd/` contains plists scheduled at `03:00` (`com.exvius-offline.bolt-copilot-nightly`), `01:00` (`com.exvius-offline.bolt-agy-nightly`), and `02:00` (`com.exvius-offline.bolt-nightly`)
- **WHEN** the nightly job manager loads the job list
- **THEN** the jobs are ordered `01:00`, `02:00`, `03:00` regardless of filename or alphabetical label order

#### Scenario: Tied times and unscheduled jobs follow deterministic fallback order
- **GIVEN** `scripts/launchd/` contains two jobs scheduled at `02:00` (`com.example.z` and `com.example.a`) and one job with no `StartCalendarInterval`
- **WHEN** the nightly job manager loads the job list
- **THEN** `com.example.a` appears before `com.example.z`, and the unscheduled job appears after both timed jobs

#### Scenario: Multi-interval plists sort by their earliest scheduled time
- **GIVEN** a tracked plist defines `StartCalendarInterval` as an array containing `{Hour: 14, Minute: 0}` and `{Hour: 1, Minute: 30}`
- **WHEN** the nightly job manager loads the job list
- **THEN** that job is positioned using its earliest interval (`01:30`)

### Requirement: Interactive Digits-Only Schedule Time Editing
The interactive nightly job manager SHALL allow the user to edit the `Hour` and `Minute` of a focused single-interval LaunchAgent job via a 24-hour `HH:MM` prompt that accepts only numeric digits, automatically inserts `:` after the two hour digits, validates `00:00` through `23:59`, and re-sorts the list immediately upon confirmation while keeping focus on the edited job.

#### Scenario: Digits-only input formats HH:MM and updates the focused job
- **GIVEN** the user focuses a single-interval job currently scheduled at `02:00 America/New_York`
- **WHEN** the user starts a time edit, types `0`, `1`, `3`, `0` (with non-digit keys ignored), and confirms
- **THEN** the prompt displays `01:30` with `:` inserted automatically after `01`
- **AND** the job's pending schedule updates to `01:30 America/New_York` while preserving its `TZ` (and any `Weekday` or `Day` fields)
- **AND** the job row is marked as modified and the list re-sorts chronologically with focus remaining on that job

#### Scenario: Invalid time is rejected without modifying the job
- **GIVEN** the user opens the time editor on a focused job
- **WHEN** the user enters an incomplete value (fewer than 4 digits) or an out-of-range time such as `25:00` or `12:60` and attempts to confirm
- **THEN** the manager displays a validation error and keeps the job's previous pending schedule unchanged

#### Scenario: Unsupported schedule types cannot be edited inline
- **GIVEN** the user focuses a job whose `StartCalendarInterval` is an array of multiple intervals or is absent
- **WHEN** the user attempts to edit its scheduled time
- **THEN** the manager displays a non-destructive notice and leaves the job unchanged

### Requirement: Tracked and Installed Plist Persistence with Launchd Reload
When the user saves a modified job schedule, the nightly job manager SHALL atomically update the git-tracked plist under `scripts/launchd/`, validate it with `plutil -lint`, sync it to `~/Library/LaunchAgents/<label>.plist` with mode `0600` when the job is installed or being enabled, and reload the job in `launchd` (`bootout` then `bootstrap`) when it is loaded so the new schedule takes effect immediately.

#### Scenario: Rescheduling a loaded job updates both plists and reloads launchd
- **GIVEN** a nightly job is installed, enabled, and loaded at `02:00`
- **WHEN** the user changes its time to `02:30` and saves
- **THEN** `scripts/launchd/<label>.plist` is updated with `Hour=2` and `Minute=30` and passes `plutil -lint`
- **AND** the updated plist is copied to `~/Library/LaunchAgents/<label>.plist` with permissions `0600`
- **AND** `launchd` reloads the job via `bootout` followed by `bootstrap`

#### Scenario: Rescheduling a disabled or uninstalled job updates the tracked plist without enabling it
- **GIVEN** a nightly job is not installed (or is installed and disabled)
- **WHEN** the user changes its time to `04:15` without enabling it and saves
- **THEN** `scripts/launchd/<label>.plist` is updated with `Hour=4` and `Minute=15` and passes `plutil -lint`
- **AND** if installed, `~/Library/LaunchAgents/<label>.plist` is updated with permissions `0600`
- **AND** the job is not enabled or bootstrapped in `launchd`

#### Scenario: Cancelling discards pending schedule changes
- **GIVEN** the user edits a job's scheduled time in the TUI
- **WHEN** the user cancels instead of saving
- **THEN** neither `scripts/launchd/<label>.plist` nor `~/Library/LaunchAgents/<label>.plist` is modified and no `launchctl` commands are executed
