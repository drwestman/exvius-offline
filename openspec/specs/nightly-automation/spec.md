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
