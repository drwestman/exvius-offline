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

### Requirement: Non-Interactive Agy Execution with Gemini 4 Neon High
The LaunchAgent MUST invoke `/Users/david/.local/bin/agy` in non-interactive print mode using the `gemini-4-neon-high` model, passing the Bolt prompt from `StandardInPath` (`/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`) to `--print` with sandbox and unattended permission flags.

#### Scenario: Agy runs unattended with expected model and prompt input
- **GIVEN** `launchd` triggers `com.exvius-offline.bolt-agy-nightly`
- **WHEN** `ProgramArguments` are executed
- **THEN** `agy` is invoked with `--model gemini-4-neon-high`, `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, and `--print` receiving the contents of `StandardInPath`
- **AND** `StandardInPath` supplies `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md` on stdin
- **AND** `PATH` includes `/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`

### Requirement: Isolated Nightly Logging
The LaunchAgent SHALL write stdout and stderr to a dedicated log directory (`/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/`) separate from `/Users/david/Library/Logs/Exvius Offline/Bolt/` with restrictive file permissions (`Umask` `63`).

#### Scenario: Logs do not collide with the existing Codex Bolt job
- **GIVEN** both `com.exvius-offline.bolt-nightly` and `com.exvius-offline.bolt-agy-nightly` run at 01:00
- **WHEN** both jobs write stdout and stderr
- **THEN** `com.exvius-offline.bolt-agy-nightly` writes to `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/run.log` and `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/error.log`
- **AND** `Umask` is `63` (`077` octal)
- **AND** `/Users/david/Library/Logs/Exvius Offline/Bolt/` files are untouched by the `agy` job
