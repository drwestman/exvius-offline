# Tasks

## 1. Tracked Bounded Agy Nightly Runner

- [x] 1.1 Create executable `scripts/run_bolt_agy_nightly.sh` (`#!/usr/bin/env bash`, `set -euo pipefail`, `chmod 755`) that reads the prompt from stdin, creates a `0700` per-run `TMPDIR` under `${TMPDIR_BASE:-/tmp}`, exports `TMPDIR`, logs compact start/end run-boundary banners (ISO-8601 timestamp, model, timeout settings, exit code, elapsed seconds), and runs `${AGY_BIN:-/Users/david/.local/bin/agy}` with `--model "${AGY_MODEL:-claude-sonnet-5-5-high}"`, `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, `--print-timeout "${AGY_PRINT_TIMEOUT:-45m}"`, and `--print "${PROMPT}"`; verify syntax with `bash -n scripts/run_bolt_agy_nightly.sh` and confirm `claude-sonnet-5-5-high` appears in `/Users/david/.local/bin/agy models`.
- [x] 1.2 Implement the pure-bash OS watchdog (`HARD_TIMEOUT_SECONDS`, default `3000`, `SIGTERM` -> `GRACE_SECONDS` default `30` -> `SIGKILL` across `AGY_PID` and its child processes) and `EXIT`/`INT`/`TERM` traps in `scripts/run_bolt_agy_nightly.sh` so watchdog `sleep` children never linger after normal completion, external `SIGTERM`/`SIGINT` forwards cleanly to `agy`, and the per-run `TMPDIR` is always removed.
- [x] 1.3 Add an automated unittest suite (e.g., `source/exvius/test_bolt_agy_nightly_runner.py` using stub `AGY_BIN` scripts and short `HARD_TIMEOUT_SECONDS`/`GRACE_SECONDS` overrides) covering: (a) normal execution forwarding `--model`, `--print-timeout`, `--sandbox`, `--dangerously-skip-permissions`, `--output-format text`, and stdin prompt, plus start/end banners and `0700` `TMPDIR` cleanup; (b) hard watchdog `SIGTERM` and `SIGKILL` escalation when a stub ignores `SIGTERM`, verifying non-zero exit, child teardown, and `TMPDIR` removal; (c) external `SIGTERM` forwarding and cleanup; and (d) zero lingering watchdog `sleep` processes after fast exit; verify with `.venv-ios/bin/python -B -m unittest source/exvius/test_bolt_agy_nightly_runner.py`.

## 2. Bolt Prompt Profiling Hygiene

- [x] 2.1 Update `docs/bolt-prompt.md` under "Keep the playing installation safe" and "Profile, select, and measure the baseline" to require auto-cleaned `$TMPDIR` roots (`tempfile.TemporaryDirectory` / `mktemp -d` with `trap 'rm -rf ...' EXIT`, never persistent hardcoded `/tmp/bolt-*` paths), discourage full-corpus multi-gigabyte `prepare-sounds`/`prepare-data --sounds` copies during exploratory hotspot surveys, and instruct Bolt to run heavy profiling commands sequentially without overlapping background profiling tasks or `schedule` polling loops; verify clarity and formatting with `git diff --check -- docs/bolt-prompt.md`.

## 3. LaunchAgent Integration & Verification

- [x] 3.1 Update `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` so `ProgramArguments` invokes `/Users/david/Projects/exvius-offline/scripts/run_bolt_agy_nightly.sh` directly while preserving `Label`, `WorkingDirectory`, `StandardInPath`, `StandardOutPath`, `StandardErrorPath`, `StartCalendarInterval` (`01:00`), `RunAtLoad` (`false`), `EnvironmentVariables` (`PATH`, `TZ`), and `Umask` (`63`); verify with `plutil -lint ~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist`.
- [x] 3.2 Reload the LaunchAgent with `scripts/reload_bolt_agy_nightly.sh` and verify via `launchctl list com.exvius-offline.bolt-agy-nightly` that the job is registered with the updated `ProgramArguments` without altering `com.exvius-offline.bolt-nightly` or `/Users/david/Library/Logs/Exvius Offline/Bolt/`.
- [x] 3.3 Run a quick non-LLM smoke check of the exact `launchd` command path (feeding `docs/bolt-prompt.md` on stdin with a stub `AGY_BIN` in a temporary directory) and run `git diff --check` across all modified tracked files to confirm clean diffs and zero untracked temporary artifacts.

## Workflow follow-up

- Monitor the next 01:00 `America/New_York` nightly run in `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/run.log` and `error.log` to confirm clean completion with `claude-sonnet-5-5-high`, run-boundary headers, and zero orphaned `/tmp/bolt-agy-*` directories.
- Run `openspec archive "harden-agy-bolt-nightly-job"` after implementation and verification pass to sync the `nightly-automation` spec delta into `openspec/specs/nightly-automation/spec.md`.
