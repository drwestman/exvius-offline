# Tasks

## 1. Chronological Sorting & Job Schedule Model

- [x] 1.1 Extend `NightlyJob` in `scripts/manage_nightly_jobs.py` with `initial_time`, `desired_time`, `editable_schedule`, schedule formatting metadata (preserving `TZ`, `Weekday`, `Day`), and `is_dirty` / `sort_key` helpers, and update `discover_jobs()` to sort jobs chronologically by `(Hour, Minute)` with `Label` tie-breaking and periodic/unscheduled fallback. Verify by adding unit tests in `scripts/test_manage_nightly_jobs.py` for distinct times, tied times, multi-interval plists, and unscheduled plists and running `python3 -m unittest scripts/test_manage_nightly_jobs.py`.

## 2. Digits-Only Time Input & Live TUI Editing

- [x] 2.1 Implement pure `HH:MM` digits-only formatting and validation helpers (`0`–`9`, max 4 digits, auto-inserting `:` after 2 digits, validating `00:00`–`23:59`) in `scripts/manage_nightly_jobs.py` and add unit tests in `scripts/test_manage_nightly_jobs.py` covering partial input, auto-colon formatting, backspace behavior, out-of-range rejection, and valid times; verify with `python3 -m unittest scripts/test_manage_nightly_jobs.py`.
- [x] 2.2 Wire `t` / `e` time editing into `_run_tui()` in `scripts/manage_nightly_jobs.py` with a footer prompt showing the job's current time, ignoring non-digit keys, handling Escape/Enter/Backspace cleanly, showing a non-destructive notice for non-editable schedules, updating dirty (`*`) indicators, and re-sorting the list immediately while preserving focus on the edited job. Update the footer help line and verify via unit tests for re-sort + focus preservation and a manual TTY smoke test.

## 3. Atomic Plist Persistence & `launchd` Reload

- [x] 3.1 Implement atomic `scripts/launchd/<label>.plist` schedule updating in `scripts/manage_nightly_jobs.py` (updating `StartCalendarInterval.Hour` and `Minute` while preserving `TZ`/`Weekday`/`Day` and 4-space XML indentation, validating with `plutil -lint` before replacing) and update `apply_changes()` to sync to `~/Library/LaunchAgents/<label>.plist` (`0600`) when installed or enabling and reload (`bootout` + `bootstrap`) when loaded. Verify by adding unit tests in `scripts/test_manage_nightly_jobs.py` covering loaded reschedule, disabled/uninstalled reschedule, combined enable+reschedule, disable+reschedule, and `plutil -lint` failure, then running `python3 -m unittest scripts/test_manage_nightly_jobs.py`.

## 4. End-to-End Verification

- [x] 4.1 Run `python3 -m unittest scripts/test_manage_nightly_jobs.py` and confirm all tests pass, and verify `plutil -lint scripts/launchd/*.plist` passes cleanly.
