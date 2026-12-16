# Spec Delta

## ADDED Requirements

### Requirement: Scheduled Copilot Bolt Nightly LaunchAgent
The system SHALL define a git-tracked macOS `launchd` user agent plist at `scripts/launchd/com.exvius-offline.bolt-copilot-nightly.plist` (installable to `~/Library/LaunchAgents/com.exvius-offline.bolt-copilot-nightly.plist`) that runs on a configurable daily `StartCalendarInterval` schedule in `America/New_York` with alternating Bolt/Scout prompts and without running at load.

#### Scenario: Copilot LaunchAgent schedule and working directory are configured for unattended daily execution
- **GIVEN** `scripts/launchd/com.exvius-offline.bolt-copilot-nightly.plist` exists
- **WHEN** `launchd` evaluates the plist configuration
- **THEN** `Label` is `com.exvius-offline.bolt-copilot-nightly`
- **AND** `WorkingDirectory` is `/Users/david/Projects/exvius-offline`
- **AND** `StartCalendarInterval` defines a valid daily `Hour` (`0`-`23`) and `Minute` (`0`-`59`) schedule with `TZ` set to `America/New_York`
- **AND** `RunAtLoad` is `false`
- **AND** `NIGHTLY_PROMPT_MODE` is `alternate`

#### Scenario: Copilot LaunchAgent plist is valid and discoverable by the TUI manager without auto-enabling
- **GIVEN** `scripts/launchd/com.exvius-offline.bolt-copilot-nightly.plist` is tracked in `scripts/launchd/`
- **WHEN** `plutil -lint` and `scripts/manage_nightly_jobs.sh` discovery checks are executed
- **THEN** `plutil -lint` exits with status 0
- **AND** `com.exvius-offline.bolt-copilot-nightly` is discovered automatically alongside `com.exvius-offline.bolt-agy-nightly` and `com.exvius-offline.bolt-nightly`
- **AND** the job is not automatically installed or enabled in `launchd`, allowing the user to enable it explicitly via `scripts/manage_nightly_jobs.sh`

### Requirement: Tracked Bounded Copilot Runner
The Copilot LaunchAgent MUST delegate execution to the standalone git-tracked runner script `scripts/run_bolt_copilot_nightly.sh`, which resolves the alternating Bolt/Scout prompt and invokes `/Users/david/.local/bin/copilot` non-interactively with the configured model (default `fusion`), OS command sandboxing, and auto-approved tools, backed by a 50-minute OS-level watchdog and clean signal forwarding.

#### Scenario: Runner invokes copilot non-interactively with configured model, sandboxed permissions, and alternating prompt
- **GIVEN** `scripts/run_bolt_copilot_nightly.sh` executes with `NIGHTLY_PROMPT_MODE=alternate` and default `COPILOT_MODEL`
- **WHEN** the runner resolves the prompt for the current `America/New_York` date (even ordinal day = `docs/bolt-prompt.md`, odd ordinal day = `docs/scout-prompt.md`)
- **THEN** `copilot` is invoked with `--model fusion` (or the `COPILOT_MODEL` override), `--sandbox`, `--allow-all-tools`, `--allow-all-paths`, `--trust-folder`, `--no-ask-user`, `--no-color`, `--no-auto-update`, `--output-format text`, and `-p` receiving the resolved prompt text
- **AND** when `${REPO_ROOT}/.venv-ios/bin/python` resolves outside `${REPO_ROOT}`, `copilot` is also passed `--add-dir` with that interpreter's canonical toolchain root directory (parent of `bin/`)
- **AND** `PATH` includes `/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`
- **AND** stdout includes compact start and end run-boundary lines recording timestamp, persona, model, hard timeout, exit status, and elapsed duration

#### Scenario: Runner resolves symlinked virtual environment toolchain root for Seatbelt sandbox
- **GIVEN** `${REPO_ROOT}/.venv-ios/bin/python` is a symlink pointing to an external Python installation (such as `~/.local/share/uv/python/cpython-3.12.13-macos-aarch64-none/bin/python3.12`)
- **WHEN** `scripts/run_bolt_copilot_nightly.sh` builds the `copilot` invocation
- **THEN** it resolves the canonical interpreter path and passes `--add-dir` with the toolchain root directory (parent of `bin/`) so Seatbelt permits loading shared libraries such as `libpython3.12.dylib`
- **AND** when `.venv-ios/bin/python` is absent or resolves inside `${REPO_ROOT}`, no extra `--add-dir` flag is added

#### Scenario: Hard OS watchdog terminates a wedged copilot process
- **GIVEN** `scripts/run_bolt_copilot_nightly.sh` starts `copilot` under a configured hard timeout backstop (default `3000s` / `50m`)
- **WHEN** `copilot` fails to exit before the hard timeout expires
- **THEN** the watchdog logs a timeout diagnostic to stderr and sends `SIGTERM` to the `copilot` process group
- **AND** if `copilot` does not exit within the configured grace period (default `30s`), the watchdog escalates to `SIGKILL`
- **AND** the runner exits with a non-zero status and no lingering background watchdog or `sleep` child remains alive to hold `launchd` open

#### Scenario: Copilot runner forwards termination signals cleanly
- **GIVEN** `scripts/run_bolt_copilot_nightly.sh` is running `copilot`
- **WHEN** the runner receives `SIGTERM` or `SIGINT` (such as from `launchctl bootout` or `launchctl kill`)
- **THEN** the runner forwards termination to the `copilot` process group, cancels the watchdog without leaving orphaned `sleep` processes, and exits promptly with the signal exit status

### Requirement: Copilot Per-Run Temporary Workspace Cleanup and Isolated Logging
The Copilot nightly runner SHALL create a private per-run temporary directory (`0700`), export it as `TMPDIR` for `copilot` and its subprocesses, and remove it unconditionally on exit or signal, while the LaunchAgent writes stdout, stderr, and bootstrap errors exclusively under `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot/` with `Umask` `63`.

#### Scenario: Copilot private temporary directory is cleaned up after normal completion
- **GIVEN** `scripts/run_bolt_copilot_nightly.sh` starts a nightly run
- **WHEN** `copilot` completes normally
- **THEN** a private directory under `/tmp` with mode `0700` was exported as `TMPDIR` to `copilot`
- **AND** that directory is removed before the runner exits

#### Scenario: Copilot private temporary directory is cleaned up after timeout or signal
- **GIVEN** `scripts/run_bolt_copilot_nightly.sh` is executing a run that wrote files into `$TMPDIR`
- **WHEN** the run is terminated by the hard watchdog, `SIGTERM`, or `SIGINT`
- **THEN** the runner's cleanup handler removes the per-run `TMPDIR` before exiting

#### Scenario: Copilot logs remain isolated from the Agy and Codex Bolt jobs
- **GIVEN** `com.exvius-offline.bolt-agy-nightly`, `com.exvius-offline.bolt-nightly`, and `com.exvius-offline.bolt-copilot-nightly` are configured
- **WHEN** `com.exvius-offline.bolt-copilot-nightly` runs
- **THEN** it writes stdout and stderr to `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot/run.log` and `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot/error.log` with `Umask` `63`
- **AND** `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/` and `/Users/david/Library/Logs/Exvius Offline/Bolt/` files are untouched

## MODIFIED Requirements

### Requirement: Daily Nightly Log Rollover and Retention
The system SHALL roll over non-empty `run.log` and `error.log` files in `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/`, `/Users/david/Library/Logs/Exvius Offline/Bolt/`, and `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot/` when an existing file's local `America/New_York` calendar date is earlier than the current day, archiving each rolled file as a plain dated `.log` file and pruning dated archives older than the configured retention window (default `14` days).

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

### Requirement: Opt-In Runner-Owned Log Routing
`scripts/run_bolt_agy_nightly.sh`, `scripts/run_bolt_nightly.sh`, and `scripts/run_bolt_copilot_nightly.sh` MUST perform daily log rollover and redirect stdout and stderr to `${BOLT_LOG_DIR}/run.log` and `${BOLT_LOG_DIR}/error.log` when `BOLT_LOG_DIR` is set, while leaving stdout and stderr attached to the caller's streams when `BOLT_LOG_DIR` is unset.

#### Scenario: LaunchAgent execution rotates prior logs and writes to fresh daily files
- **GIVEN** `BOLT_LOG_DIR` is set in the environment and contains a non-empty `run.log` from the previous day
- **WHEN** `scripts/run_bolt_agy_nightly.sh`, `scripts/run_bolt_nightly.sh`, or `scripts/run_bolt_copilot_nightly.sh` starts
- **THEN** the runner executes the daily rollover command before opening `run.log` and `error.log`
- **AND** stdout (including the `start=`/`end=` banners) is written to `${BOLT_LOG_DIR}/run.log` and stderr is written to `${BOLT_LOG_DIR}/error.log`
- **AND** the rotated previous-day archive receives none of the new run's output

#### Scenario: Terminal and test invocations without BOLT_LOG_DIR preserve stdout and stderr
- **GIVEN** `BOLT_LOG_DIR` is unset
- **WHEN** `scripts/run_bolt_agy_nightly.sh`, `scripts/run_bolt_nightly.sh`, or `scripts/run_bolt_copilot_nightly.sh` runs
- **THEN** no log rotation or file redirection occurs
- **AND** stdout and stderr remain attached to the caller's streams

### Requirement: Git-Tracked Nightly LaunchAgent Plists
The repository SHALL store the canonical LaunchAgent plist definitions for `com.exvius-offline.bolt-agy-nightly`, `com.exvius-offline.bolt-nightly`, and `com.exvius-offline.bolt-copilot-nightly` under `scripts/launchd/` without embedded secrets, and reload scripts SHALL validate and install them to `~/Library/LaunchAgents/` with mode `0600` before reloading `launchd`.

#### Scenario: Tracked plists configure opt-in log routing without holding run.log open
- **GIVEN** `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist`, `scripts/launchd/com.exvius-offline.bolt-nightly.plist`, and `scripts/launchd/com.exvius-offline.bolt-copilot-nightly.plist` exist in git
- **WHEN** `plutil -lint` and plist configuration checks run
- **THEN** all tracked plists pass `plutil -lint`
- **AND** each plist sets `BOLT_LOG_DIR`, `BOLT_LOG_RETENTION_DAYS` (`14`), and `TZ` (`America/New_York`) in `EnvironmentVariables` without secrets
- **AND** none of the plists bind `StandardOutPath` or `StandardErrorPath` to `run.log` or `error.log`

#### Scenario: Reload script installs tracked plist with 0600 permissions before bootstrapping
- **GIVEN** a tracked plist under `scripts/launchd/` has been updated
- **WHEN** the corresponding reload script runs
- **THEN** it lints the tracked plist, installs it to `~/Library/LaunchAgents/` with permissions `0600`, and reloads the LaunchAgent in `gui/$(id -u)` (or skips bootstrapping with guidance to run `./scripts/manage_nightly_jobs.sh` when the job is disabled)
