# Spec Delta

## ADDED Requirements

### Requirement: Daily Nightly Log Rollover and Retention
The system SHALL roll over non-empty `run.log` and `error.log` files in both `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/` and `/Users/david/Library/Logs/Exvius Offline/Bolt/` when an existing file's local `America/New_York` calendar date is earlier than the current day, archiving each rolled file as a plain dated `.log` file and pruning dated archives older than the configured retention window (default `14` days).

#### Scenario: Previous-day logs roll over to plain dated archives
- **GIVEN** `run.log` and `error.log` in a nightly log directory are non-empty and were last modified on `2026-12-12` (`America/New_York`)
- **WHEN** the daily rollover command executes on `2026-12-13` (`America/New_York`)
- **THEN** `run.log` is renamed to `run.2026-12-12.log` and `error.log` is renamed to `error.2026-12-12.log`
- **AND** no gzip or other archive compression is applied
- **AND** permissions on rotated files remain owner-only (`0600`)

#### Scenario: Same-day reruns and empty log files do not roll over
- **GIVEN** `run.log` was last modified today (`2026-12-13` `America/New_York`) and `error.log` is `0` bytes from a previous day
- **WHEN** the daily rollover command executes on `2026-12-13` (`America/New_York`)
- **THEN** `run.log` remains in place so same-day runs append to it
- **AND** the empty `error.log` is not archived to a dated file

#### Scenario: Existing archive filename is preserved via collision-safe suffix
- **GIVEN** `run.log` from `2026-12-12` is non-empty and `run.2026-12-12.log` already exists in the same log directory
- **WHEN** the daily rollover command executes on `2026-12-13` (`America/New_York`)
- **THEN** `run.log` is renamed to `run.2026-12-12.1.log` (or the next unused numeric suffix)
- **AND** the pre-existing `run.2026-12-12.log` file is not overwritten

#### Scenario: Archives older than the retention window are pruned
- **GIVEN** a nightly log directory contains dated archives `run.2026-11-28.log`, `error.2026-11-28.log`, and `run.2026-12-12.log` alongside `latest-summary.md`
- **WHEN** the daily rollover command executes on `2026-12-13` (`America/New_York`) with retention set to `14` days
- **THEN** `run.2026-11-28.log` and `error.2026-11-28.log` are deleted
- **AND** `run.2026-12-12.log` and unrelated files such as `latest-summary.md` are preserved

#### Scenario: Symlinks and out-of-directory paths are rejected
- **GIVEN** a nightly log directory contains a symlink named `run.log` or a symlink matching a dated archive pattern
- **WHEN** the daily rollover planner or command inspects the directory
- **THEN** it refuses to rename or delete the symlink target and reports an error without modifying files outside the log directory

### Requirement: Read-Only Log Rotation Planning Query
The log rotation CLI MUST expose a read-only planning query (`plan` / `--dry-run`) that evaluates the target log directory, timezone, and retention policy and reports the exact rollover and pruning actions without creating, renaming, or deleting any files.

#### Scenario: Read-only plan query reports pending actions without disk writes
- **GIVEN** a nightly log directory contains a previous-day `run.log` and an expired `run.2026-11-01.log` archive
- **WHEN** the rotation CLI is invoked in read-only planning mode (`plan`)
- **THEN** it outputs the planned rename (`run.log` -> `run.2026-12-12.log`) and deletion (`run.2026-11-01.log`)
- **AND** the filesystem contents and timestamps in the log directory remain completely unchanged

### Requirement: Opt-In Runner-Owned Log Routing
Both `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh` MUST perform daily log rollover and redirect stdout and stderr to `${BOLT_LOG_DIR}/run.log` and `${BOLT_LOG_DIR}/error.log` when `BOLT_LOG_DIR` is set, while leaving stdout and stderr attached to the caller's streams when `BOLT_LOG_DIR` is unset.

#### Scenario: LaunchAgent execution rotates prior logs and writes to fresh daily files
- **GIVEN** `BOLT_LOG_DIR` is set in the environment and contains a non-empty `run.log` from the previous day
- **WHEN** `scripts/run_bolt_agy_nightly.sh` or `scripts/run_bolt_nightly.sh` starts
- **THEN** the runner executes the daily rollover command before opening `run.log` and `error.log`
- **AND** stdout (including the `start=`/`end=` banners) is written to `${BOLT_LOG_DIR}/run.log` and stderr is written to `${BOLT_LOG_DIR}/error.log`
- **AND** the rotated previous-day archive receives none of the new run's output

#### Scenario: Terminal and test invocations without BOLT_LOG_DIR preserve stdout and stderr
- **GIVEN** `BOLT_LOG_DIR` is unset
- **WHEN** `scripts/run_bolt_agy_nightly.sh` or `scripts/run_bolt_nightly.sh` runs
- **THEN** no log rotation or file redirection occurs
- **AND** stdout and stderr remain attached to the caller's streams

### Requirement: Git-Tracked Nightly LaunchAgent Plists
The repository SHALL store the canonical LaunchAgent plist definitions for `com.exvius-offline.bolt-agy-nightly` and `com.exvius-offline.bolt-nightly` under `scripts/launchd/` without embedded secrets, and reload scripts SHALL validate and install them to `~/Library/LaunchAgents/` with mode `0600` before reloading `launchd`.

#### Scenario: Tracked plists configure opt-in log routing without holding run.log open
- **GIVEN** `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist` and `scripts/launchd/com.exvius-offline.bolt-nightly.plist` exist in git
- **WHEN** `plutil -lint` and plist configuration checks run
- **THEN** both plists pass `plutil -lint`
- **AND** each plist sets `BOLT_LOG_DIR`, `BOLT_LOG_RETENTION_DAYS` (`14`), and `TZ` (`America/New_York`) in `EnvironmentVariables` without secrets
- **AND** neither plist binds `StandardOutPath` or `StandardErrorPath` to `run.log` or `error.log`

#### Scenario: Reload script installs tracked plist with 0600 permissions before bootstrapping
- **GIVEN** a tracked plist under `scripts/launchd/` has been updated
- **WHEN** the corresponding reload script runs
- **THEN** it lints the tracked plist, installs it to `~/Library/LaunchAgents/` with permissions `0600`, and reloads the LaunchAgent in `gui/$(id -u)`
