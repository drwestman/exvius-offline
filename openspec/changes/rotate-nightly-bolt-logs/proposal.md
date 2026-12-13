# Proposal

## Why

Both nightly Bolt `launchd` jobs (`com.exvius-offline.bolt-agy-nightly` and `com.exvius-offline.bolt-nightly`) currently rely on `launchd` `StandardOutPath` and `StandardErrorPath` to append unboundedly to `run.log` and `error.log` under `~/Library/Logs/Exvius Offline/Bolt-Agy/` and `~/Library/Logs/Exvius Offline/Bolt/`, with no automatic rollover or retention pruning. In addition, the two LaunchAgent `.plist` files currently live only in `~/Library/LaunchAgents/` outside git, making plist configuration changes difficult to track, review, and reproduce cleanly across reloads.

## What Changes

- Introduce a SOLID/CQRS Python log-rotation module and CLI (`source/exvius/nightly_log_rotation.py`) with an explicit read-only query path (`plan` / `--dry-run`) and a mutating command path (`apply`) for daily rollover and retention pruning of `run.log` and `error.log`.
- Roll over non-empty `run.log` and `error.log` files in both `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/` and `/Users/david/Library/Logs/Exvius Offline/Bolt/` when the existing file's local `America/New_York` date is from a previous calendar day, archiving as plain dated files (`run.YYYY-MM-DD.log`, `error.YYYY-MM-DD.log`, with collision-safe `.1`/`.2` suffixes if needed) and pruning archives older than `BOLT_LOG_RETENTION_DAYS` (default `14`).
- Update `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh` to invoke the rotator and redirect stdout/stderr (`exec >> "${BOLT_LOG_DIR}/run.log" 2>> "${BOLT_LOG_DIR}/error.log"`) when `BOLT_LOG_DIR` is set in the environment, leaving terminal invocations and existing stdout/stderr tests unchanged when `BOLT_LOG_DIR` is unset.
- Track both LaunchAgent plists in git under `scripts/launchd/` (`com.exvius-offline.bolt-agy-nightly.plist` and `com.exvius-offline.bolt-nightly.plist`) with `BOLT_LOG_DIR` and `BOLT_LOG_RETENTION_DAYS` configured and without `StandardOutPath`/`StandardErrorPath` holding `run.log`/`error.log` open (keeping secrets out of tracked plists).
- Update reload/install helper scripts (`scripts/reload_bolt_agy_nightly.sh` and add/update a Codex reload helper or shared install-on-reload flow) so reloading lints the tracked plist, installs it to `~/Library/LaunchAgents/` with mode `0600`, and reloads via `launchctl bootout`/`bootstrap`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `nightly-automation`: Add daily log rollover and retention pruning requirements for both Agy and Codex nightly log directories (`Bolt-Agy/` and `Bolt/`), runner-owned log routing gated on `BOLT_LOG_DIR`, and git-tracked LaunchAgent plists under `scripts/launchd/` installed with `0600` permissions on reload.

## Impact

- **New Python module & tests:** `source/exvius/nightly_log_rotation.py` and `source/exvius/test_nightly_log_rotation.py` (standard library only; no new external dependencies).
- **Updated runner scripts & tests:** `scripts/run_bolt_agy_nightly.sh`, `scripts/run_bolt_nightly.sh`, `source/exvius/test_bolt_agy_nightly_runner.py`, and runner log-routing tests for the Codex runner.
- **Tracked LaunchAgent plists & reload scripts:** `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist`, `scripts/launchd/com.exvius-offline.bolt-nightly.plist`, `scripts/reload_bolt_agy_nightly.sh`, and `scripts/reload_bolt_nightly.sh` (plus synced live copies in `~/Library/LaunchAgents/`).
- **Operational & privacy posture:** Preserves `0700` log directories, `0600` log/plist permissions (`Umask 63`), symlink rejection/path containment inside `BOLT_LOG_DIR`, and zero secrets in git-tracked plists.
- **Non-goals:** Changing nightly schedules (`01:00` Agy / `02:00` Codex), changing watchdog timeouts or `TMPDIR` cleanup, compressing rotated logs, rotating `latest-summary.md`, or modifying game/server runtime code.
