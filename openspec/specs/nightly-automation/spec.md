# nightly-automation Specification

## Purpose

Defines the scheduled macOS `launchd` automation contract for running unattended nightly AI agent workflows against the Exvius Offline repository without interfering with existing scheduled jobs.

## Requirements

### Requirement: Scheduled Agy Bolt Nightly LaunchAgent
The system SHALL define a macOS `launchd` user agent plist at `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` that runs `/Users/david/.local/bin/agy` daily at 01:00 `America/New_York` without running at load.

#### Scenario: LaunchAgent schedule and working directory match nightly cadence
- **GIVEN** `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` is installed
- **WHEN** `launchd` evaluates the plist configuration
- **THEN** `Label` is `com.exvius-offline.bolt-agy-nightly`
- **AND** `WorkingDirectory` is `/Users/david/Projects/exvius-offline`
- **AND** `StartCalendarInterval` is `Hour` `1`, `Minute` `0` with `TZ` set to `America/New_York`
- **AND** `RunAtLoad` is `false`

#### Scenario: LaunchAgent plist is valid and loadable
- **GIVEN** `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` exists
- **WHEN** `plutil -lint` and `launchctl` load checks are executed
- **THEN** `plutil -lint` exits with status 0
- **AND** the job is registered in the user's `launchd` domain without displacing `com.exvius-offline.bolt-nightly`

### Requirement: Isolated Nightly Logging
The LaunchAgent SHALL write stdout and stderr to a dedicated log directory (`/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/`) separate from `/Users/david/Library/Logs/Exvius Offline/Bolt/` with restrictive file permissions (`Umask` `63`).

#### Scenario: Logs do not collide with the existing Codex Bolt job
- **GIVEN** `com.exvius-offline.bolt-agy-nightly` runs at 01:00 and `com.exvius-offline.bolt-nightly` runs at 02:00 (`America/New_York`)
- **WHEN** both jobs write stdout and stderr
- **THEN** `com.exvius-offline.bolt-agy-nightly` writes to `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/run.log` and `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/error.log`
- **AND** `Umask` is `63` (`077` octal)
- **AND** `/Users/david/Library/Logs/Exvius Offline/Bolt/` files are untouched by the `agy` job

### Requirement: Scheduled Codex Bolt Nightly LaunchAgent
The system SHALL define an enabled macOS `launchd` user agent plist at `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` that runs daily at 02:00 `America/New_York` without running at load and without overlapping the 01:00 `com.exvius-offline.bolt-agy-nightly` job.

#### Scenario: Codex LaunchAgent schedule and working directory avoid overlap with Agy
- **GIVEN** `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` is installed
- **WHEN** `launchd` evaluates the plist configuration
- **THEN** `Label` is `com.exvius-offline.bolt-nightly`
- **AND** `WorkingDirectory` is `/Users/david/Projects/exvius-offline`
- **AND** `StartCalendarInterval` is `Hour` `2`, `Minute` `0` with `TZ` set to `America/New_York`
- **AND** `RunAtLoad` is `false`

#### Scenario: Codex LaunchAgent plist is valid, enabled, and loaded
- **GIVEN** `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` exists
- **WHEN** `plutil -lint` and `launchctl` enable/load checks are executed
- **THEN** `plutil -lint` exits with status 0
- **AND** `com.exvius-offline.bolt-nightly` is enabled and registered in the user's `launchd` domain without displacing `com.exvius-offline.bolt-agy-nightly`

### Requirement: Tracked Bounded Codex Runner
The Codex LaunchAgent MUST delegate execution to the standalone git-tracked runner script `scripts/run_bolt_nightly.sh`, which invokes `/opt/homebrew/bin/codex` non-interactively with an explicitly configured valid model and reasoning effort, `--ask-for-approval never`, `--sandbox workspace-write`, `exec`, `--cd`, `--color never`, `--output-last-message`, and stdin prompt input, backed by a 50-minute OS-level watchdog and clean signal forwarding.

#### Scenario: Runner invokes codex non-interactively with configured model, effort, and prompt
- **GIVEN** `launchd` triggers `com.exvius-offline.bolt-nightly` with `StandardInPath` set to `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`
- **WHEN** `scripts/run_bolt_nightly.sh` executes
- **THEN** `codex` is invoked with `-m` set to the configured model (default `gpt-6-luna`, overridable via `CODEX_MODEL`), `-c model_reasoning_effort="<effort>"` (default `max`, overridable via `CODEX_REASONING_EFFORT`), `--ask-for-approval never`, `--sandbox workspace-write`, `exec`, `--cd /Users/david/Projects/exvius-offline`, `--color never`, `--output-last-message "/Users/david/Library/Logs/Exvius Offline/Bolt/latest-summary.md"`, and `-` receiving the prompt on stdin
- **AND** `PATH` includes `/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`
- **AND** stdout includes compact start and end run-boundary lines recording timestamp, model, reasoning effort, hard timeout, exit status, and elapsed duration

#### Scenario: Hard OS watchdog terminates a wedged codex process
- **GIVEN** `scripts/run_bolt_nightly.sh` starts `codex` under a configured hard timeout backstop (default `3000s` / `50m`)
- **WHEN** `codex` fails to exit before the hard timeout expires
- **THEN** the watchdog logs a timeout diagnostic to stderr and sends `SIGTERM` to the `codex` process group
- **AND** if `codex` does not exit within the configured grace period (default `30s`), the watchdog escalates to `SIGKILL`
- **AND** the runner exits with a non-zero status and no lingering background watchdog or `sleep` child remains alive to hold `launchd` open

#### Scenario: Codex runner forwards termination signals cleanly
- **GIVEN** `scripts/run_bolt_nightly.sh` is running `codex`
- **WHEN** the runner receives `SIGTERM` or `SIGINT` (such as from `launchctl bootout` or `launchctl kill`)
- **THEN** the runner forwards termination to the `codex` process group, cancels the watchdog without leaving orphaned `sleep` processes, and exits promptly with the signal exit status

### Requirement: Codex Per-Run Temporary Workspace Cleanup and Isolated Logging
The Codex nightly runner SHALL create a private per-run temporary directory (`0700`), export it as `TMPDIR` for `codex` and its subprocesses, and remove it unconditionally on exit or signal, while the LaunchAgent writes stdout, stderr, and last-message summaries exclusively under `/Users/david/Library/Logs/Exvius Offline/Bolt/` with `Umask` `63`.

#### Scenario: Codex private temporary directory is cleaned up after normal completion
- **GIVEN** `scripts/run_bolt_nightly.sh` starts a nightly run
- **WHEN** `codex` completes normally
- **THEN** a private directory under `/tmp` with mode `0700` was exported as `TMPDIR` to `codex`
- **AND** that directory is removed before the runner exits

#### Scenario: Codex private temporary directory is cleaned up after timeout or signal
- **GIVEN** `scripts/run_bolt_nightly.sh` is executing a run that wrote files into `$TMPDIR`
- **WHEN** the run is terminated by the hard watchdog, `SIGTERM`, or `SIGINT`
- **THEN** the runner's cleanup handler removes the per-run `TMPDIR` before exiting

#### Scenario: Codex logs remain isolated from the Agy Bolt job
- **GIVEN** both `com.exvius-offline.bolt-agy-nightly` (01:00) and `com.exvius-offline.bolt-nightly` (02:00) are enabled
- **WHEN** `com.exvius-offline.bolt-nightly` runs
- **THEN** it writes stdout, stderr, and summary output to `/Users/david/Library/Logs/Exvius Offline/Bolt/run.log`, `/Users/david/Library/Logs/Exvius Offline/Bolt/error.log`, and `/Users/david/Library/Logs/Exvius Offline/Bolt/latest-summary.md` with `Umask` `63`
- **AND** `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/` files are untouched

### Requirement: Tracked Bounded Agy Runner
The LaunchAgent MUST delegate execution to the git-tracked runner script `scripts/run_bolt_agy_nightly.sh`, which invokes `/Users/david/.local/bin/agy` non-interactively with an explicitly configured valid `--model`, `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, `--print-timeout`, and `--print` reading `StandardInPath`, backed by a hard OS-level timeout watchdog and clean signal forwarding.

#### Scenario: Runner invokes agy non-interactively with configured model and timeout
- **GIVEN** `launchd` triggers `com.exvius-offline.bolt-agy-nightly` with `StandardInPath` set to `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`
- **WHEN** `scripts/run_bolt_agy_nightly.sh` executes
- **THEN** `agy` is invoked with `--model` set to the configured model (default `claude-sonnet-5-5-high`, overridable via `AGY_MODEL` without modifying this specification), `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, `--print-timeout` (default `45m`), and `--print` receiving the prompt from stdin
- **AND** `PATH` includes `/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`
- **AND** stdout includes compact start and end run-boundary lines recording timestamp, model, exit status, and elapsed duration

#### Scenario: Hard OS watchdog terminates a wedged agy process
- **GIVEN** `scripts/run_bolt_agy_nightly.sh` starts `agy` under a configured hard timeout backstop (default `50m`, strictly greater than `--print-timeout`)
- **WHEN** `agy` fails to exit before the hard timeout expires
- **THEN** the watchdog logs a timeout diagnostic to stderr and sends `SIGTERM` to the `agy` process tree
- **AND** if `agy` does not exit within the configured grace period (default `30s`), the watchdog escalates to `SIGKILL`
- **AND** the runner exits with a non-zero status and no lingering background watchdog or `sleep` child remains alive to hold `launchd` open

#### Scenario: Runner forwards termination signals cleanly
- **GIVEN** `scripts/run_bolt_agy_nightly.sh` is running `agy`
- **WHEN** the runner receives `SIGTERM` or `SIGINT` (such as from `launchctl bootout` or `launchctl kill`)
- **THEN** the runner forwards termination to `agy`, cancels the watchdog without leaving orphaned `sleep` processes, and exits promptly

### Requirement: Per-Run Temporary Workspace Cleanup
The nightly runner SHALL create a private per-run temporary directory (`0700`), export it as `TMPDIR` for `agy` and its subprocesses, and remove it unconditionally on exit or signal; the shared Bolt prompt SHALL require auto-cleaned `$TMPDIR` roots, bounded profiling disk writes, and sequential heavy profiling commands.

#### Scenario: Private temporary directory is cleaned up after normal completion
- **GIVEN** `scripts/run_bolt_agy_nightly.sh` starts a nightly run
- **WHEN** `agy` completes normally
- **THEN** a private directory under `/tmp` with mode `0700` was exported as `TMPDIR` to `agy`
- **AND** that directory is removed before the runner exits

#### Scenario: Private temporary directory is cleaned up after timeout or signal
- **GIVEN** `scripts/run_bolt_agy_nightly.sh` is executing a run that wrote files into `$TMPDIR`
- **WHEN** the run is terminated by the hard watchdog, `SIGTERM`, or `SIGINT`
- **THEN** the runner's cleanup handler removes the per-run `TMPDIR` before exiting

#### Scenario: Bolt prompt enforces temporary hygiene and sequential profiling
- **GIVEN** an unattended Bolt session reads `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`
- **WHEN** the session plans and runs read-only baseline measurements
- **THEN** the prompt instructs Bolt to place disposable roots inside `$TMPDIR` using auto-cleaning mechanisms (`tempfile.TemporaryDirectory` or `trap 'rm -rf ...' EXIT`) rather than hardcoded `/tmp/bolt-*` paths
- **AND** the prompt discourages full-corpus multi-gigabyte preparation copies (such as `prepare-sounds` or `prepare-data --sounds`) during exploratory hotspot surveys
- **AND** the prompt instructs Bolt to run heavy profiling commands sequentially without overlapping background profiling tasks or `schedule` polling loops

### Requirement: Dynamic Nightly Job Discovery and TUI Management
The system SHALL provide an interactive terminal UI entrypoint at `scripts/manage_nightly_jobs.sh` that dynamically discovers all `.plist` files in `scripts/launchd/`, displays each job's label, schedule, live `launchd` status, and toggleable checkbox, and offers explicit `Save` and `Cancel` actions.

#### Scenario: TUI lists all tracked plists dynamically with live state
- **GIVEN** `scripts/launchd/` contains one or more valid `.plist` files (such as `com.exvius-offline.bolt-agy-nightly.plist` and `com.exvius-offline.bolt-nightly.plist`)
- **WHEN** the user runs `scripts/manage_nightly_jobs.sh` in an interactive terminal
- **THEN** the TUI displays one row per tracked `.plist` sorted deterministically by label
- **AND** each row shows its checkbox (`[x]` when loaded and not disabled in `gui/<uid>`, `[ ]` otherwise), `Label`, formatted schedule, and live status badge (`loaded`, `disabled`, `unloaded`, or `not installed`)
- **AND** the user can navigate rows, toggle checkboxes, and focus `Save` or `Cancel`

#### Scenario: Cancel exits without modifying launchd state
- **GIVEN** the user opens `scripts/manage_nightly_jobs.sh` and toggles one or more job checkboxes
- **WHEN** the user selects `Cancel` (or presses `q` or `Esc`)
- **THEN** the TUI exits with status 0 without invoking `launchctl enable`, `launchctl disable`, `launchctl bootstrap`, or `launchctl bootout`
- **AND** all existing `launchd` states and `~/Library/LaunchAgents/` files remain unchanged

#### Scenario: Directory with no plist files is handled gracefully
- **GIVEN** `scripts/launchd/` contains no `.plist` files
- **WHEN** the user runs `scripts/manage_nightly_jobs.sh`
- **THEN** the script reports that no nightly plists were found and exits cleanly without crashing

### Requirement: Diff-Based Save with Auto-Install and Summary
When the user selects `Save` in `scripts/manage_nightly_jobs.sh`, the system SHALL apply `launchd` operations only to jobs whose checked state changed, auto-validating and installing missing plists into `~/Library/LaunchAgents/` on enable, and printing a concise summary of applied actions and any errors after exiting the TUI.

#### Scenario: Enabling a disabled job enables and bootstraps it
- **GIVEN** a tracked job plist is installed at `~/Library/LaunchAgents/<Label>.plist` and is currently disabled
- **WHEN** the user checks the job and selects `Save`
- **THEN** the manager runs `launchctl enable gui/<uid>/<Label>` and `launchctl bootstrap gui/<uid> ~/Library/LaunchAgents/<Label>.plist`
- **AND** prints a summary line confirming the job was enabled

#### Scenario: Enabling an uninstalled job validates and installs its plist first
- **GIVEN** a tracked job plist exists in `scripts/launchd/<Label>.plist` but is not yet present in `~/Library/LaunchAgents/`
- **WHEN** the user checks the job and selects `Save`
- **THEN** the manager validates the source plist with `plutil -lint`, installs it to `~/Library/LaunchAgents/<Label>.plist` with mode `0600`, and runs `launchctl enable` and `launchctl bootstrap`
- **AND** if `plutil -lint` fails, the manager reports the validation error in the summary without installing or bootstrapping the invalid plist

#### Scenario: Disabling a loaded job disables and boots it out
- **GIVEN** a tracked job is currently loaded in `gui/<uid>`
- **WHEN** the user unchecks the job and selects `Save`
- **THEN** the manager runs `launchctl disable gui/<uid>/<Label>` and `launchctl bootout gui/<uid>/<Label>`
- **AND** prints a summary line confirming the job was disabled

#### Scenario: Unchanged jobs are not reloaded or modified on Save
- **GIVEN** two tracked jobs are displayed and the user toggles only one of them
- **WHEN** the user selects `Save`
- **THEN** `launchctl` mutation commands are executed only for the toggled job
- **AND** the unchanged job is left untouched

### Requirement: Consolidated Nightly Job Enable/Disable Entrypoint
The repository SHALL replace `scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh` with `scripts/manage_nightly_jobs.sh` and update helper script messages that referenced the removed scripts.

#### Scenario: Legacy enable and disable scripts are removed
- **GIVEN** `scripts/manage_nightly_jobs.sh` is present and executable
- **WHEN** the repository `scripts/` directory is inspected
- **THEN** `scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh` no longer exist

#### Scenario: Reload script references the consolidated manager when a job is disabled
- **GIVEN** `com.exvius-offline.bolt-nightly` is disabled in `launchd`
- **WHEN** `scripts/reload_bolt_nightly.sh` runs
- **THEN** its disabled-state guidance message instructs the user to run `./scripts/manage_nightly_jobs.sh` instead of `./scripts/enable_bolt_nightly.sh`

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

### Requirement: Read-Only Log Rotation Planning Query
The log rotation CLI MUST expose a read-only planning query (`plan` / `--dry-run`) that evaluates the target log directory, timezone, and retention policy and reports the exact rollover and pruning actions without creating, renaming, or deleting any files.

#### Scenario: Read-only plan query reports pending actions without disk writes
- **GIVEN** a nightly log directory contains a previous-day `run.log` and an expired `run.2026-11-01.log` archive
- **WHEN** the rotation CLI is invoked in read-only planning mode (`plan`)
- **THEN** it outputs the planned rename (`run.log` -> `run.2026-12-12.log`) and deletion (`run.2026-11-01.log`)
- **AND** the filesystem contents and timestamps in the log directory remain completely unchanged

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

### Requirement: Interactive Nightly Job Kickstart
The interactive nightly job manager SHALL allow the user to trigger an immediate `launchctl kickstart` for a focused LaunchAgent job that is currently installed, enabled, and loaded in `launchd`, gated by an inline `[y/N]` confirmation prompt and without terminating an already-running instance.

#### Scenario: Confirming kickstart on a loaded job invokes launchctl kickstart and stays in the TUI
- **GIVEN** a tracked LaunchAgent job is installed, enabled, and loaded in `gui/<uid>`
- **WHEN** the user focuses that job in the TUI, initiates kickstart (`r`), and confirms with `y` (or `Y`)
- **THEN** the manager executes `launchctl kickstart gui/<uid>/<Label>` without `-k`
- **AND** remains in the TUI displaying a confirmation status notice while preserving any unsaved toggle or schedule edits

#### Scenario: Declining confirmation cancels kickstart without invoking launchctl
- **GIVEN** a tracked LaunchAgent job is installed, enabled, and loaded in `gui/<uid>`
- **WHEN** the user initiates kickstart (`r`) and presses any key other than `y` or `Y` (such as `n`, `Enter`, or `Esc`)
- **THEN** the confirmation prompt closes without invoking `launchctl kickstart`
- **AND** the job list and any unsaved edits remain unchanged

#### Scenario: Kickstarting a non-ready job is refused with a status notice
- **GIVEN** a tracked LaunchAgent job is not installed, disabled, unloaded, or `disabled, loaded` in `launchd`
- **WHEN** the user focuses that job and attempts to initiate kickstart (`r`)
- **THEN** the manager displays a non-destructive status notice explaining that the job must be enabled and saved first
- **AND** does not install, enable, bootstrap, or invoke `launchctl kickstart` for that job

#### Scenario: Launchctl kickstart failure is surfaced in the TUI status line
- **GIVEN** a tracked LaunchAgent job is installed, enabled, and loaded in `gui/<uid>`
- **WHEN** the user confirms kickstart and `launchctl kickstart gui/<uid>/<Label>` exits non-zero
- **THEN** the manager remains in the TUI and displays the `launchctl` error detail in the status line without crashing or discarding unsaved edits
