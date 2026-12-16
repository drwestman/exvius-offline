# Proposal

## Why

`scripts/manage_nightly_jobs.py` currently lists tracked nightly LaunchAgents alphabetically by label, which displays the 03:00 Copilot job between the 01:00 Agy job and the 02:00 Codex job and makes it harder to inspect the nightly execution sequence at a glance. In addition, changing when a nightly job runs currently requires hand-editing its XML plist and manually syncing and reloading `launchd`, rather than adjusting the schedule directly in the interactive manager.

## What Changes

- Sort discovered nightly LaunchAgents chronologically by their scheduled `StartCalendarInterval` time (`Hour`, `Minute`) with `Label` as a tie-breaker, placing periodic or unscheduled jobs after timed jobs.
- Add interactive schedule time editing (`t` / `e`) in the TUI for single-interval LaunchAgent plists, using a digits-only `HH:MM` (24-hour) input prompt that automatically inserts `:` after the two hour digits and validates `00:00`–`23:59`.
- Immediately re-sort the job list in the TUI when a time edit is confirmed while preserving focus on the edited job, and show a dirty indicator (`*`) when either enabled state or scheduled time has unsaved changes.
- Persist saved schedule changes to the canonical git-tracked plist in `scripts/launchd/<label>.plist` (validated with `plutil -lint` and preserving 4-space XML formatting), sync to `~/Library/LaunchAgents/<label>.plist` (`0600`) when installed or being enabled, and reload via `launchctl bootout` + `bootstrap` when the job is loaded so `launchd` picks up the new schedule.
- Expand unit tests in `scripts/test_manage_nightly_jobs.py` to cover chronological sorting, `HH:MM` input formatting/validation, plist persistence, and `launchd` reload sequences.

## Capabilities

### New Capabilities

### Modified Capabilities
- `nightly-automation`: Add requirements for chronological job ordering and interactive schedule editing with tracked/installed plist persistence and `launchd` reload in `scripts/manage_nightly_jobs.py`.

## Impact

- `scripts/manage_nightly_jobs.py`: Data model (`NightlyJob`), `discover_jobs`, plist update/sync helpers, `apply_changes`, and `_run_tui` input/rendering loop.
- `scripts/test_manage_nightly_jobs.py`: Unit tests for sorting, time editing/validation, and apply/reload behavior.
- `scripts/launchd/*.plist` & `~/Library/LaunchAgents/*.plist`: Updated atomically and linted when the user saves a schedule change.
