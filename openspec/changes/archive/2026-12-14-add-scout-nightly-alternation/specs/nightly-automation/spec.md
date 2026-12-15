# Spec Delta

## ADDED Requirements

### Requirement: Daily In-Sync Bolt and Scout Prompt Alternation
Both nightly runners (`scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh`) SHALL deterministically alternate in sync between `docs/bolt-prompt.md` and `docs/scout-prompt.md` using the `America/New_York` local calendar date ordinal parity (`ordinal % 2 == 0` selects `bolt`, `ordinal % 2 == 1` selects `scout`) when configured for alternating prompt mode.

#### Scenario: Even local calendar ordinal selects Bolt for both nightly runners
- **GIVEN** `NIGHTLY_PROMPT_MODE=alternate` is configured and the `America/New_York` calendar date has an even ordinal (such as `2026-12-14`, ordinal `739964`)
- **WHEN** `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh` resolve the prompt for that day
- **THEN** both runners select `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`
- **AND** both runners emit `persona=bolt` in their start and end run-boundary log lines

#### Scenario: Odd local calendar ordinal selects Scout for both nightly runners
- **GIVEN** `NIGHTLY_PROMPT_MODE=alternate` is configured and the `America/New_York` calendar date has an odd ordinal (such as `2026-12-15`, ordinal `739965`)
- **WHEN** `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh` resolve the prompt for that day
- **THEN** both runners select `/Users/david/Projects/exvius-offline/docs/scout-prompt.md`
- **AND** both runners emit `persona=scout` in their start and end run-boundary log lines

#### Scenario: Month boundary preserves strict day-by-day alternation
- **GIVEN** `NIGHTLY_PROMPT_MODE=alternate` is configured across a 31-day month boundary (such as `2026-12-31` followed by `2027-01-01` in `America/New_York`)
- **WHEN** the runner resolves the persona for each consecutive day
- **THEN** the two consecutive days select opposite personas (`bolt` and `scout`) without repeating the same persona on consecutive days

#### Scenario: Explicit prompt override or piped stdin takes precedence for manual runs
- **GIVEN** a caller invokes either nightly runner manually with `NIGHTLY_PERSONA=bolt|scout`, `NIGHTLY_PROMPT_FILE=<path>`, or piped stdin content when `NIGHTLY_PROMPT_MODE` is unset
- **WHEN** the runner resolves its prompt input
- **THEN** the explicit override or piped stdin content is passed to the agent instead of the calendar-alternated prompt

### Requirement: Scout Prompt Hygiene and OpenSpec-Only Safety
The Scout prompt at `docs/scout-prompt.md` SHALL enforce OpenSpec-only output (`openspec/changes/scout-<topic>/` and optional `docs/journals/scout.md`), read-only bug reproduction inside auto-cleaned `$TMPDIR` roots, sequential verification commands, and native iOS/shared-engine architectural invariants.

#### Scenario: Scout prompt enforces OpenSpec-only output and playing-installation safety
- **GIVEN** an unattended Scout session reads `/Users/david/Projects/exvius-offline/docs/scout-prompt.md`
- **WHEN** the session investigates a candidate defect and prepares its deliverable
- **THEN** the prompt forbids modifying `source/`, `tools/`, `data/`, `plans/`, `openspec/specs/`, `openspec/changes/archive/`, launchers, or dependencies, and forbids committing, pushing, or creating a pull request
- **AND** the prompt requires proving one real behavioral/correctness bug with a read-only reproducible failing probe/command inside an auto-cleaned `$TMPDIR` root (`tempfile.TemporaryDirectory` or `trap 'rm -rf ...' EXIT`) before scaffolding `openspec/changes/scout-<topic>/`
- **AND** the prompt instructs Scout to run heavy verification commands sequentially without overlapping background tasks or `schedule` polling loops, and to report an honest no-change result if no verified bug is found

## MODIFIED Requirements

### Requirement: Tracked Bounded Codex Runner
The Codex LaunchAgent MUST delegate execution to `scripts/run_bolt_nightly.sh`, invoking `/opt/homebrew/bin/codex` non-interactively with configured model and effort, `--ask-for-approval never`, `--sandbox workspace-write`, `exec`, `--cd`, `--color never`, `--output-last-message`, and resolved prompt input, backed by a 50-minute OS watchdog and signal forwarding.

#### Scenario: Runner invokes codex non-interactively with configured model, effort, and prompt
- **GIVEN** `launchd` triggers `com.exvius-offline.bolt-nightly` with `NIGHTLY_PROMPT_MODE=alternate` (or a manual caller supplies stdin or an explicit prompt override)
- **WHEN** `scripts/run_bolt_nightly.sh` executes
- **THEN** `codex` is invoked with `-m` set to the configured model (default `gpt-6-luna`, overridable via `CODEX_MODEL`), `-c model_reasoning_effort="<effort>"` (default `max`, overridable via `CODEX_REASONING_EFFORT`), `--ask-for-approval never`, `--sandbox workspace-write`, `exec`, `--cd /Users/david/Projects/exvius-offline`, `--color never`, `--output-last-message "/Users/david/Library/Logs/Exvius Offline/Bolt/latest-summary.md"`, and `-` receiving the resolved prompt on stdin
- **AND** `PATH` includes `/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`
- **AND** stdout includes compact start and end run-boundary lines recording timestamp, persona, model, reasoning effort, hard timeout, exit status, and elapsed duration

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

### Requirement: Tracked Bounded Agy Runner
The LaunchAgent MUST delegate execution to `scripts/run_bolt_agy_nightly.sh`, invoking `/Users/david/.local/bin/agy` non-interactively with configured `--model`, `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, `--print-timeout`, and `--print` receiving the resolved prompt, backed by a hard OS timeout watchdog and signal forwarding.

#### Scenario: Runner invokes agy non-interactively with configured model and timeout
- **GIVEN** `launchd` triggers `com.exvius-offline.bolt-agy-nightly` with `NIGHTLY_PROMPT_MODE=alternate` (or a manual caller supplies stdin or an explicit prompt override)
- **WHEN** `scripts/run_bolt_agy_nightly.sh` executes
- **THEN** `agy` is invoked with `--model` set to the configured model (default `claude-sonnet-5-5-high`, overridable via `AGY_MODEL` without modifying this specification), `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, `--print-timeout` (default `45m`), and `--print` receiving the resolved prompt
- **AND** `PATH` includes `/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`
- **AND** stdout includes compact start and end run-boundary lines recording timestamp, persona, model, exit status, and elapsed duration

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
