# Design

## Context

`scripts/manage_nightly_jobs.py` is a standalone Python `curses` TUI for inspecting and toggling tracked macOS LaunchAgents under `scripts/launchd/`. Currently, `discover_jobs()` sorts jobs alphabetically by `Label` and only tracks enabled/disabled state (`initial` vs `desired`). Saving changes copies `source_plist` to `~/Library/LaunchAgents/<label>.plist` only when installing an uninstalled job, and never modifies `source_plist` or reloads an already-loaded job.

See `proposal.md` for motivation and `specs/nightly-automation/spec.md` for behavioral requirements.

## Goals / Non-Goals

**Goals:**
- Provide deterministic chronological sorting by `StartCalendarInterval` across both initial discovery and live TUI edits.
- Support safe, digits-only `HH:MM` schedule editing in `curses` with automatic `:` formatting and clean backspace handling.
- Persist schedule edits atomically to `scripts/launchd/<label>.plist` while preserving 4-space XML indentation, sync to `~/Library/LaunchAgents/<label>.plist` (`0600`), and reload loaded jobs in `launchd`.
- Keep all core logic (sorting, input formatting/validation, plist rewriting, and `apply_changes`) pure or dependency-injected (`run_cmd`) so it is fully unit-testable without a live TTY or `launchd`.

**Non-Goals:**
- Editing `TZ`, `Weekday`, `Day`, or multi-interval `StartCalendarInterval` arrays.
- Detecting or blocking overlapping job schedules (visual chronological re-sorting makes overlaps immediately visible).
- Auto-committing changes to git when `scripts/launchd/*.plist` is modified.

## Decisions

### 1. Job Data Model & Sort Key
Extend `NightlyJob` with:
- `initial_time: tuple[int, int] | None` and `desired_time: tuple[int, int] | None` (populated for single-dict `StartCalendarInterval` with integer `Hour` and `Minute`, or integer `Hour` defaulting `Minute` to `0`; `None` for multi-interval, hourly-only, or unscheduled plists).
- `editable_schedule: bool` (True when `StartCalendarInterval` is a single `dict` with at least `Hour` as an `int`).
- `schedule_sort_key: tuple[int, int, int, str]` computed via a helper `schedule_sort_key(plist_data, label)`:
  - Timed single or multi-interval: `(0, earliest_hour, earliest_minute, label)`
  - Periodic without `Hour` (e.g. `Minute`-only): `(1, 0, minute_or_0, label)`
  - Unscheduled: `(2, 0, 0, label)`
- `is_dirty` helper/property: `job.desired != job.initial or job.desired_time != job.initial_time`.
- Preserve original `StartCalendarInterval` metadata (`Weekday`, `Day`) and `TZ` so `format_schedule` can re-render the job's `schedule` string immediately when `desired_time` changes.

*Alternative considered:* Parsing the formatted `schedule` string back into `(hour, minute)` for sorting. Rejected because string parsing is brittle for `Weekday`/`Day`/`TZ` prefixes and multi-interval lists.

### 2. Digits-Only `HH:MM` Input State Machine
Extract a small testable helper (e.g., `format_time_digits(digits: str) -> str` and `parse_time_digits(digits: str) -> tuple[int, int] | None`):
- Internally buffer raw digits (`0`–`9`), max length 4.
- Display mapping:
  - `""` -> `""`
  - `"0"` -> `"0"`
  - `"02"` -> `"02:"`
  - `"023"` -> `"02:3"`
  - `"0230"` -> `"02:30"`
- Backspace removes the last digit from the raw buffer, so backspacing from `"02:"` cleanly yields `"0"` without getting stuck on the colon.
- Non-digit printable characters are ignored.
- On `Enter`, require `len(digits) == 4` and `0 <= hh <= 23` and `0 <= mm <= 59`; otherwise show an inline error message in the footer and stay in edit mode.
- The prompt starts with an empty digit buffer and displays the current time in the label (e.g., `New time for <label> (current 02:00, HH:MM): `), so the user can immediately type 4 digits without having to backspace over the old time.

*Alternative considered:* Pre-filling the 4-digit buffer with the current time. Rejected because with a 4-digit cap, typing a new time would require 4 backspaces first.

### 3. Atomic Plist Update Preserving 4-Space Formatting
When writing an updated `StartCalendarInterval` to `scripts/launchd/<label>.plist`:
1. Load the plist with `plistlib.load`, update `StartCalendarInterval["Hour"]` and `StartCalendarInterval["Minute"]` in place (preserving key order and any `Weekday`/`Day`/`TZ` keys).
2. Serialize with `plistlib.dumps(data, fmt=plistlib.FMT_XML, sort_keys=False)` and convert leading tab indentation on each line to 4 spaces so git diffs against existing 4-space plists stay minimal and clean.
3. Write to a temporary file in the same directory, run `plutil -lint` on the temp file, and `os.replace()` onto `source_plist` only if lint succeeds.

*Alternative considered:* Regex replacement of `<key>Hour</key>` in raw XML. Rejected because it is fragile if `Minute` is omitted or keys are ordered differently; `plistlib` with `sort_keys=False` + tab-to-4-space conversion is both structurally safe and diff-friendly.

### 4. Save & `launchd` Reload State Matrix
In `apply_changes()`, process each job where `job.is_dirty`:
1. **If `desired_time != initial_time`**:
   - Atomically write + lint `source_plist`. Abort this job with an error `ApplyResult` if lint/write fails.
   - If `job.installed_plist.exists()` or `job.desired` is True: copy `source_plist` -> `installed_plist` with mode `0600`.
2. **Apply `launchd` state**:
   - **Enabling (`not initial and desired`)**: copy `source_plist` -> `installed_plist` (`0600`) if not already copied/installed, run `launchctl enable`, and if `is_job_loaded()` run `bootout` + `bootstrap` (when rescheduled) or leave loaded; if not loaded, run `bootstrap`.
   - **Staying enabled (`initial and desired`, rescheduled)**: if `is_job_loaded()`, run `launchctl bootout` then `launchctl bootstrap` so `launchd` loads the updated plist; otherwise `bootstrap`.
   - **Disabling (`initial and not desired`)**: run `launchctl disable`, and if `is_job_loaded()` run `launchctl bootout`.
   - **Staying disabled (`not initial and not desired`, rescheduled)**: no `launchctl` calls needed.
3. Return clear action labels in `ApplyResult` (e.g., `"rescheduled to 02:30"`, `"enabled & rescheduled to 02:30"`, `"disabled & rescheduled to 04:15"`, `"installed & enabled"`).

## Risks / Trade-offs

- **[Risk] `launchctl bootout` fails transiently or leaves job unloaded before `bootstrap`** → Mitigation: Check `bootout` return code; if `bootout` fails, report an error immediately without silently swallowing it. If `bootstrap` fails after `bootout`, report the exact `launchctl` error in `ApplyResult` so the user can re-run or inspect `plutil`/`launchctl`.
- **[Risk] Editing a tracked plist dirties the git working tree** → Mitigation: Explicit choice (Option A) so `scripts/launchd/` remains canonical and `reload_*.sh` scripts do not overwrite user edits; 4-space formatting preservation keeps `git diff` minimal (only the changed `<integer>` lines).
- **[Risk] `plistlib` XML formatting differs slightly (e.g., self-closing `<false/>` vs whitespace) on first rewrite** → Mitigation: Verify `plistlib.dumps(..., sort_keys=False)` with leading-tab-to-4-space conversion matches existing `scripts/launchd/*.plist` conventions in unit tests.
