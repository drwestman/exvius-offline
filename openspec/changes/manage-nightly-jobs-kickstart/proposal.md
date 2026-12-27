# Proposal

## Why

Operators using `scripts/manage_nightly_jobs.sh` can currently enable/disable nightly LaunchAgents and edit their scheduled times, but have no way to trigger an immediate on-demand run of a loaded job without dropping out to manual `launchctl kickstart` commands. Adding a guarded interactive kickstart action directly in the TUI makes ad-hoc runs and smoke tests fast while protecting against accidental triggers or interrupting active runs.

## What Changes

- Add an immediate `kickstart` action (`r` / `R`) to the interactive nightly job manager (`scripts/manage_nightly_jobs.py`) for the currently focused LaunchAgent job.
- Require an inline `[y/N]` confirmation prompt before executing `launchctl kickstart` so a stray keypress cannot start an unattended AI agent run.
- Refuse to kickstart jobs that are not currently installed, enabled, and loaded in `launchd` (displaying a non-destructive status notice instead of auto-installing or bootstrapping).
- Invoke plain `launchctl kickstart gui/<uid>/<label>` (without `-k`) so an already-running instance is never killed, and report success or failure in the TUI status line while preserving any unsaved toggle or schedule edits.
- Add unit tests in `scripts/test_manage_nightly_jobs.py` covering kickstart readiness checks, `launchctl kickstart` invocation, and failure handling.

## Capabilities

### New Capabilities

(None)

### Modified Capabilities

- `nightly-automation`: Add interactive on-demand job kickstart with `[y/N]` confirmation, loaded-only guardrails, and non-destructive `launchctl kickstart` execution to the nightly job manager TUI.

## Impact

- `scripts/manage_nightly_jobs.py`: New `kickstart_job()` helper and interactive confirmation flow in `_run_tui()`.
- `scripts/test_manage_nightly_jobs.py`: Unit tests for `kickstart_job()` and guardrails.
- `openspec/specs/nightly-automation/spec.md`: Delta spec adding the interactive kickstart requirement.
- No changes to LaunchAgent plists, runner scripts, or `launchd` state unless the user explicitly confirms a kickstart.
