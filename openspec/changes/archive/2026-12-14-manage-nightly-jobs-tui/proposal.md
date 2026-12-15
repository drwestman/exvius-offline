# Proposal

## Why

Managing scheduled nightly LaunchAgents currently requires separate hardcoded scripts (`scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh`) that only know about `com.exvius-offline.bolt-nightly`, leaving `com.exvius-offline.bolt-agy-nightly` and any future plists in `scripts/launchd/` unmanaged. Consolidating them into a single dynamic TUI script lets the user inspect and toggle all tracked nightly jobs in one place without editing scripts whenever plists are added or removed.

## What Changes

- Add an interactive TUI manager exposed at `scripts/manage_nightly_jobs.sh` (backed by Python 3 stdlib `curses` + `plistlib` in `scripts/manage_nightly_jobs.py`) that dynamically discovers all `.plist` files in `scripts/launchd/`.
- Display each job's checkbox state, label, schedule, and live `launchd` status, allowing the user to check/uncheck jobs and apply only changed jobs on `Save`, or exit without changes on `Cancel`.
- On `Save`, auto-validate (`plutil -lint`) and install (`0600`) any newly enabled job's plist to `~/Library/LaunchAgents/` if missing before running `launchctl enable` + `launchctl bootstrap`; for newly disabled jobs, run `launchctl disable` and `launchctl bootout` if loaded; print a concise summary of applied changes and any errors after exiting the TUI.
- **BREAKING**: Remove `scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh`.
- Update the disabled-job hint in `scripts/reload_bolt_nightly.sh` to reference `./scripts/manage_nightly_jobs.sh`.

## Capabilities

### New Capabilities
- None.

### Modified Capabilities
- `nightly-automation`: Add interactive TUI management for discovering, enabling (including auto-installing missing plists), and disabling tracked nightly LaunchAgents in `scripts/launchd/`.

## Impact

- **Removed files**: `scripts/enable_bolt_nightly.sh`, `scripts/disable_bolt_nightly.sh`.
- **New files**: `scripts/manage_nightly_jobs.sh`, `scripts/manage_nightly_jobs.py`, and unit tests for discovery/state/apply logic.
- **Modified files**: `scripts/reload_bolt_nightly.sh` (message update only).
- **Runtime / dependencies**: macOS `launchctl`, `plutil`, and Python 3 standard library (`curses`, `plistlib`, `subprocess`); no new external dependencies.
- **Non-goals**: No changes to Rust `source/` code, existing runner scripts (`run_bolt_*.sh`), or the plist schedules themselves.
