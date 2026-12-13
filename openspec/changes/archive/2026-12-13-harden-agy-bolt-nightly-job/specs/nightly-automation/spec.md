# Spec Delta

## REMOVED Requirements

### Requirement: Non-Interactive Agy Execution with Gemini 4 Neon High
**Reason**: Hardcoding a single model identifier in the specification causes drift whenever the nightly model changes based on provider quota limits, and running `agy` inline without timeout bounds allowed a wedged run to remain alive indefinitely and block future nightly triggers.
**Migration**: Replace inline model-pinned invocation with the model-agnostic `Tracked Bounded Agy Runner` and `Per-Run Temporary Workspace Cleanup` requirements via `scripts/run_bolt_agy_nightly.sh`.

## ADDED Requirements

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
