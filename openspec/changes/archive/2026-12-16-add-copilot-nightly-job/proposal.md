# Proposal

## Why

Exvius Offline runs unattended nightly AI agent workflows with alternating Bolt (performance) and Scout (review/discovery) prompts using Agy at 01:00 and Codex at 02:00 `America/New_York`. Adding a third nightly job at 03:00 using the GitHub Copilot CLI (`copilot`) with the free-tier `fusion` model expands nightly coverage without overlapping the existing jobs or interfering with their logs and LaunchAgents.

## What Changes

- Add a tracked macOS `launchd` user agent plist `scripts/launchd/com.exvius-offline.bolt-copilot-nightly.plist` scheduled daily at `03:00` `America/New_York` (`RunAtLoad=false`, `Umask=63`, `NIGHTLY_PROMPT_MODE=alternate`, isolated log directory `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot`, 14-day retention).
- Add a standalone git-tracked runner script `scripts/run_bolt_copilot_nightly.sh` that resolves the alternating Bolt/Scout prompt, performs opt-in daily log rotation when `BOLT_LOG_DIR` is set, creates and cleans up a private `0700` per-run `TMPDIR`, enforces a 50-minute (`3000s`) hard OS-level watchdog with `30s` grace and clean `SIGTERM`/`SIGINT` forwarding, and executes `/Users/david/.local/bin/copilot` non-interactively with `--model fusion` (overridable via `COPILOT_MODEL`), `--sandbox`, `--allow-all-tools`, `--trust-folder`, `--no-ask-user`, `--no-color`, `--no-auto-update`, `--output-format text`, and `-p`.
- Add a tracked reload helper `scripts/reload_bolt_copilot_nightly.sh` that lints and installs the plist with `0600` permissions and respects disabled state in `launchd` (deferring initial enablement to the user via `scripts/manage_nightly_jobs.sh`).
- Add unit tests in `source/exvius/test_bolt_copilot_nightly_runner.py` covering invocation flags, prompt alternation/overrides, log routing/rotation, private `TMPDIR` cleanup, watchdog timeout, and signal forwarding.
- Leave the new LaunchAgent uninstalled/disabled by default so the user can enable it explicitly via `scripts/manage_nightly_jobs.sh`.

## Capabilities

### New Capabilities

<!-- None: this extends the existing nightly-automation capability. -->

### Modified Capabilities

- `nightly-automation`: Add requirements for the 03:00 `com.exvius-offline.bolt-copilot-nightly` LaunchAgent, tracked bounded Copilot runner (`scripts/run_bolt_copilot_nightly.sh`), isolated logging and per-run temporary workspace cleanup under `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot/`, and update shared requirements (daily log rollover, opt-in runner-owned log routing, and git-tracked LaunchAgent plists) to include the Copilot nightly job.

## Impact

- New files: `scripts/launchd/com.exvius-offline.bolt-copilot-nightly.plist`, `scripts/run_bolt_copilot_nightly.sh`, `scripts/reload_bolt_copilot_nightly.sh`, and `source/exvius/test_bolt_copilot_nightly_runner.py`.
- Existing tooling: `scripts/manage_nightly_jobs.sh` / `scripts/manage_nightly_jobs.py` automatically discover the new plist in `scripts/launchd/` without code changes; `source/exvius/nightly_log_rotation.py` is reused as-is.
- Existing nightly jobs (`com.exvius-offline.bolt-agy-nightly` at 01:00 and `com.exvius-offline.bolt-nightly` at 02:00) and their log directories remain untouched.
