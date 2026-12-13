# Design

## Context

See [proposal.md](proposal.md) for motivation. Currently `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` invokes `/opt/homebrew/bin/codex` inline with `-m gpt-6-luna -c model_reasoning_effort="max" --ask-for-approval never --sandbox workspace-write exec --cd /Users/david/Projects/exvius-offline --color never --output-last-message "/Users/david/Library/Logs/Exvius Offline/Bolt/latest-summary.md" -` at `01:00` `America/New_York`.

The sibling job `com.exvius-offline.bolt-agy-nightly` was hardened in `harden-agy-bolt-nightly-job` with a tracked runner (`scripts/run_bolt_agy_nightly.sh`) that uses `set -m` process-group supervision, a pure-bash watchdog (`HARD_TIMEOUT_SECONDS=3000`, `GRACE_SECONDS=30`), a `0700` per-run `TMPDIR`, signal forwarding, and timestamped start/end banners. `docs/bolt-prompt.md` already includes the `$TMPDIR` and sequential-profiling hygiene rules shared by both jobs.

Unlike `agy`, `codex exec` (`codex-cli 0.177.1`) has no native CLI timeout flag, and it reads the prompt from stdin (`-`) rather than a `--print <prompt>` argument.

## Goals / Non-Goals

**Goals:**
- Bound every `com.exvius-offline.bolt-nightly` run to a 50-minute hard wall-clock window (`3000s` + `30s` `SIGTERM`-to-`SIGKILL` grace) with zero lingering watchdog `sleep` or descendant processes holding `launchd` open.
- Isolate and unconditionally clean up a private `0700` per-run `TMPDIR` on normal exit, error, timeout, or signal.
- Keep `scripts/run_bolt_nightly.sh` completely standalone so `scripts/run_bolt_agy_nightly.sh` and `com.exvius-offline.bolt-agy-nightly.plist` remain untouched.
- Move the Codex job to `02:00` `America/New_York` (leaving a ~10-minute buffer after `bolt-agy-nightly`'s `01:00` + `50m` + `30s` worst-case window) and enable/load it in `launchd`.
- Preserve `gpt-6-luna` and `model_reasoning_effort="max"` as overridable defaults with full unit-test coverage via stub `CODEX_BIN`.

**Non-Goals:**
- Modifying `scripts/run_bolt_agy_nightly.sh`, `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist`, or `docs/bolt-prompt.md`.
- Extracting a shared bash helper library between the Agy and Codex runners.
- Introducing external timeout dependencies (such as GNU `coreutils` `gtimeout`).

## Decisions

### 1. Standalone runner script (`scripts/run_bolt_nightly.sh`)
- **Choice:** Create an independent, executable (`0755`) `scripts/run_bolt_nightly.sh` mirroring the proven `set -m` process-group supervision pattern in `scripts/run_bolt_agy_nightly.sh`, and point `com.exvius-offline.bolt-nightly.plist`'s `ProgramArguments` directly at it.
- **Rationale:** Explicitly keeps the already-verified `agy` nightly runner untouched with zero regression risk, while giving the Codex runner the same version-controlled defaults, testability, and operational guarantees.
- **Alternative considered:** Extracting a shared `scripts/lib/bolt_nightly_common.sh` sourced by both scripts. Rejected to avoid modifying `scripts/run_bolt_agy_nightly.sh`.

### 2. 50-minute pure-bash OS watchdog with process-group termination
- **Choice:** Use `HARD_TIMEOUT_SECONDS="${HARD_TIMEOUT_SECONDS:-3000}"` (`50m`) and `GRACE_SECONDS="${GRACE_SECONDS:-30}"`, launching `codex`, the watchdog subshell, and the signal-grace subshell each in their own process group via `set -m ... & ... set +m`, and terminating via `kill -SIG -- -PID` (with fallback to `kill -SIG PID`).
- **Rationale:** Because `codex exec` provides no built-in timeout flag, the OS watchdog is the sole wall-clock bound. Process-group signaling cleanly terminates both `codex` and any child processes (MCP servers, subshells) as well as the watchdog's `sleep` on fast exit, preventing `launchd` from treating the job as still running.
- **Alternative considered:** Using `45m` (`2700s`) or installing `gtimeout`. `50m` matches `bolt-agy-nightly`'s hard bound and still completes before `03:00`; pure bash avoids external dependencies.

### 3. Buffer stdin into `${RUN_TMPDIR}/prompt.md` for `codex exec ... -`
- **Choice:** Create `RUN_TMPDIR="$(mktemp -d "${TMPDIR_BASE%/}/bolt-codex-XXXXXX")"` (`chmod 700`), copy stdin (`cat > "${PROMPT_FILE}"`), and launch `codex ... exec ... - < "${PROMPT_FILE}" &` under `set -m`.
- **Rationale:** Background jobs started under non-interactive shells can lose inherited stdin or behave inconsistently with `set -m` job control. Redirecting from a file inside the `0700` `RUN_TMPDIR` preserves exact `codex exec ... -` stdin semantics, avoids `ARG_MAX` limits, and automatically cleans up the temporary prompt file on exit.
- **Alternative considered:** Passing `"${PROMPT}"` as a positional argument to `codex exec`. Rejected to keep exact parity with the existing `-` stdin invocation and avoid command-line length/visibility issues in `ps`.

### 4. Schedule at `02:00` `America/New_York` and enable the job
- **Choice:** Change `StartCalendarInterval.Hour` from `1` to `2` (`Minute` `0`) in `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist`, validate with `plutil -lint`, and enable/load via `launchctl` (booting out first if already loaded so `launchd` picks up the updated plist, then enabling and bootstrapping via `scripts/enable_bolt_nightly.sh`).
- **Rationale:** `com.exvius-offline.bolt-agy-nightly` starts at `01:00` and is hard-bounded to `50m` + `30s` grace (`01:50:30`), so `02:00` eliminates concurrent git/workspace/CPU contention between the two nightly agents.

### 5. Testability environment hooks
- **Choice:** Support environment overrides `CODEX_BIN` (default `/opt/homebrew/bin/codex`), `CODEX_MODEL` (default `gpt-6-luna`), `CODEX_REASONING_EFFORT` (default `max`), `CODEX_CD` (default `/Users/david/Projects/exvius-offline`), `CODEX_OUTPUT_LAST_MESSAGE` (default `/Users/david/Library/Logs/Exvius Offline/Bolt/latest-summary.md`), `HARD_TIMEOUT_SECONDS` (default `3000`), `GRACE_SECONDS` (default `30`), and `TMPDIR_BASE` (default `/tmp`).
- **Rationale:** Allows `source/exvius/test_bolt_nightly_runner.py` to verify all flags, stdin delivery, env overrides, watchdog escalation, `SIGTERM` forwarding, zero lingering `sleep` processes, and `TMPDIR` cleanup in a few seconds without invoking the live LLM.

## Risks / Trade-offs

- **No inner soft timeout in `codex exec`** → Unlike `agy`, `codex` will not wrap up gracefully at 45m before the 50m watchdog sends `SIGTERM`. Mitigated by the `30s` `SIGTERM`-to-`SIGKILL` grace period and the `docs/bolt-prompt.md` profiling-restraint guardrails; `HARD_TIMEOUT_SECONDS` can be adjusted in one line if needed.
- **Enabling the job when already loaded in `launchd`** → `scripts/enable_bolt_nightly.sh` does not `bootout` an already-loaded job, so an existing loaded plist would not refresh automatically. Mitigated in tasks by booting out `com.exvius-offline.bolt-nightly` if loaded before running `scripts/enable_bolt_nightly.sh`, then verifying `ProgramArguments` and `StartCalendarInterval` via `launchctl`.
- **Two parallel runs if `agy` is manually triggered near 02:00** → Scheduled runs cannot overlap (`01:00` + `50m30s` < `02:00`), and each job uses isolated log directories (`/Users/david/Library/Logs/Exvius Offline/Bolt/` vs. `Bolt-Agy/`) and private `TMPDIR` roots.

## Migration Plan

1. Create `scripts/run_bolt_nightly.sh` (`chmod 755`) and `source/exvius/test_bolt_nightly_runner.py`; run `bash -n` and the unittest suite.
2. Update `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` (`ProgramArguments` -> `/Users/david/Projects/exvius-offline/scripts/run_bolt_nightly.sh`, `StartCalendarInterval.Hour` -> `2`) and lint with `plutil -lint`.
3. If `com.exvius-offline.bolt-nightly` is currently loaded, `bootout` it first, then run `scripts/enable_bolt_nightly.sh` and verify enabled/loaded state with `launchctl list` and `launchctl print-disabled`.
4. **Rollback:** Restore the inline `ProgramArguments` and `Hour` `1` in `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` and run `scripts/disable_bolt_nightly.sh` (or reload).
