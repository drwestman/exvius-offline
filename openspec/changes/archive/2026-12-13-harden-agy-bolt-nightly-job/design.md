# Design

## Context

See [proposal.md](proposal.md) for motivation and the December 11, 2026 incident summary. Currently `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` runs an inline `/bin/sh -c 'exec /Users/david/.local/bin/agy ... --print "$(cat)"'` with no `--print-timeout`, no OS-level timeout backstop, and no per-run temporary directory cleanup. Because `launchd` does not trigger a new `StartCalendarInterval` instance while an existing PID for the job is still running, any wedged `agy` process blocks all future nightly runs until manually killed.

All existing helper scripts under `scripts/` (`disable_bolt_nightly.sh`, `enable_bolt_nightly.sh`, `reload_bolt_agy_nightly.sh`) use `#!/usr/bin/env bash` with `set -euo pipefail` and executable (`0755`) permissions.

## Goals / Non-Goals

**Goals:**
- Guarantee that every nightly `com.exvius-offline.bolt-agy-nightly` invocation terminates within a bounded wall-clock window (graceful `agy` timeout first, OS watchdog second) with zero lingering child processes (`sleep`, `node`, `python3.12`) holding `launchd` open.
- Guarantee automatic removal of the run's private `TMPDIR` on normal exit, timeout, error, or signal.
- Keep the runner command, defaults (`AGY_MODEL`, `AGY_PRINT_TIMEOUT`, `HARD_TIMEOUT_SECONDS`), and behavior tracked in git and testable with injected binaries/short timeouts.
- Make `nightly-automation` model-agnostic while defaulting the tracked runner to `claude-sonnet-5-5-high`.
- Tighten `docs/bolt-prompt.md` so unattended Bolt runs honor `$TMPDIR` auto-cleanup, avoid multi-GB exploratory preparation copies, and run heavy profiling commands sequentially.

**Non-Goals:**
- Changing the `01:00` `America/New_York` schedule, `Umask` (`63`), or log paths (`/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/{run,error}.log`).
- Modifying `com.exvius-offline.bolt-nightly.plist` (the disabled Codex job) or any Python code under `source/`.
- Introducing external Homebrew dependencies (such as GNU `coreutils` `gtimeout`) for watchdog enforcement.

## Decisions

### 1. Delegate `ProgramArguments` to a git-tracked runner script (`scripts/run_bolt_agy_nightly.sh`)
- **Choice:** Replace the inline `/bin/sh -c 'exec ...'` in `com.exvius-offline.bolt-agy-nightly.plist` with direct invocation of `/Users/david/Projects/exvius-offline/scripts/run_bolt_agy_nightly.sh`. Keep `StandardInPath` pointing to `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`.
- **Rationale:** Reverses the earlier "no wrapper script" decision from `2026-12-09-add-agy-bolt-nightly-job` because inline `exec` cannot enforce an OS-level timeout backstop or clean up a per-run `TMPDIR` after an abnormal exit. Keeping the runner in git also lets future model swaps (e.g., changing `AGY_MODEL` default for quota reasons) take effect on the next nightly run without editing or reloading the plist.
- **Alternative considered:** Keeping inline `exec agy --print-timeout 45m ...`. Rejected because it has no fallback if an `agy` internal wait-loop bug ignores `--print-timeout` and leaves `TMPDIR` cleanup solely to the LLM prompt.

### 2. Two-layer timeout: `--print-timeout 45m` + pure-bash OS watchdog at `50m` (`3000s`)
- **Choice:** Pass `--print-timeout "${AGY_PRINT_TIMEOUT}"` (default `45m`) to `agy`, and run a background watchdog subshell that waits `${HARD_TIMEOUT_SECONDS}` (default `3000` seconds = `50m`) before terminating `agy` (`SIGTERM` -> `${GRACE_SECONDS}` default `30s` -> `SIGKILL` on `AGY_PID` and its direct/descendant children via `pkill -P`).
- **Critical `launchd` child-hygiene detail:** A naive `( sleep 3000; ... ) &` leaves `sleep 3000` running even if the parent kills the subshell PID, which keeps `launchd` thinking the job is still active for 50 minutes after a 14-minute run finishes. To prevent dangling `sleep` processes, the watchdog subshell runs `sleep` in the background, installs `trap 'kill "$SLEEP_PID" 2>/dev/null || true; exit 0' TERM INT`, and waits on `$SLEEP_PID` (with stdout redirected to `/dev/null`). During runner cleanup, killing `WATCHDOG_PID` and `wait`ing on it guarantees immediate teardown of `sleep`.
- **Testability hooks:** Allow environment overrides `AGY_BIN` (default `/Users/david/.local/bin/agy`), `AGY_MODEL` (default `claude-sonnet-5-5-high`), `AGY_PRINT_TIMEOUT` (default `45m`), `HARD_TIMEOUT_SECONDS` (default `3000`), `GRACE_SECONDS` (default `30`), and `TMPDIR_BASE` (default `/tmp`) so automated tests can exercise normal exit, watchdog kill, signal forwarding, and temp cleanup in a few seconds without invoking the live LLM.
- **Alternative considered:** Installing GNU `timeout` (`coreutils`) or writing a Python watchdog wrapper. Rejected to avoid external dependencies and keep the launcher consistent with the existing bash scripts in `scripts/`.

### 3. Signal forwarding and process-tree termination
- **Choice:** Run `agy` in the background (`"${AGY_BIN}" ... & AGY_PID=$!`) and wait on it in a loop that handles trapped signals cleanly. On `SIGTERM`/`SIGINT` (e.g., `launchctl bootout` or manual stop), forward `SIGTERM` to `AGY_PID` (and its children), wait up to `GRACE_SECONDS`, escalate to `SIGKILL` if still alive, stop the watchdog, remove `RUN_TMPDIR`, and exit with the corresponding signal exit status.
- **Rationale:** Ensures `launchctl bootout` / `reload_bolt_agy_nightly.sh` never leaves an orphaned `agy` or `openlore` `node` child behind.

### 4. Private per-run `TMPDIR` and run-boundary log banners
- **Choice:** Create `RUN_TMPDIR="$(mktemp -d "${TMPDIR_BASE}/bolt-agy-XXXXXX")"` with `chmod 700 "${RUN_TMPDIR}"`, export `TMPDIR="${RUN_TMPDIR}"`, and remove `"${RUN_TMPDIR}"` unconditionally in the `EXIT` trap. Emit single-line timestamped start and finish headers to stdout (`run.log`) containing ISO-8601 timestamp, `AGY_MODEL`, timeout settings, exit code, and elapsed seconds.
- **Rationale:** Matches the plist's `Umask 63` (`077`) privacy posture, prevents orphaned temporary directories under `/tmp`, and clearly separates consecutive nightly runs in `run.log`.

### 5. Surgical profiling hygiene additions to `docs/bolt-prompt.md`
- **Choice:** Update the existing "Keep the playing installation safe" and "Profile, select, and measure the baseline" sections in `docs/bolt-prompt.md` with three targeted rules:
  1. Always create disposable runtime roots and scripts inside `$TMPDIR` using auto-cleaning mechanisms (`tempfile.TemporaryDirectory()` or `mktemp -d` + `trap 'rm -rf ...' EXIT`); never leave persistent hardcoded paths like `/tmp/bolt-*`.
  2. Avoid running full-corpus multi-gigabyte preparation commands (`prepare-sounds`, `prepare-data --sounds`) during exploratory hotspot surveys; prefer targeted read-only probes, narrow subsets, or small synthetic fixtures, and remove temporary artifacts immediately after measuring.
  3. Run heavy profiling and benchmark commands sequentially rather than overlapping concurrent background profiling tasks or stacking `schedule` polling timers.
- **Rationale:** Directly addresses both root causes of the Dec 11 incident (3.3 GB written to hardcoded `/tmp/bolt-snd` triggering macOS's 2 GiB/24h disk-write `.diag` warning, and concurrent background tasks + `schedule` timer preceding the `agy` wedge) while improving measurement cleanliness for both `agy` and Codex runs.

## Risks / Trade-offs

- **Hardcoded `/tmp/...` paths still bypass `$TMPDIR`** → Mitigated in two layers: `docs/bolt-prompt.md` explicitly instructs Bolt to use `$TMPDIR` with auto-cleanup, and the wrapper sweeps everything created via `tempfile` / `$TMPDIR` even on crash or kill.
- **Bash subshell/child tracking across nested subprocesses** → Sending `SIGTERM`/`SIGKILL` to `AGY_PID` and its direct children (`pkill -P "$AGY_PID"`) covers `agy` and its `node` MCP server; if `agy` spawns deeper subshells, `launchd` also tracks the job's process coalition when the main job exits, and the wrapper's `pkill` recursion helper can traverse descendants cleanly.
- **45m/50m timeout could interrupt an unusually slow valid run** → Past clean Bolt runs completed in 14–16 minutes (~3x margin). Both `AGY_PRINT_TIMEOUT` and `HARD_TIMEOUT_SECONDS` remain configurable via environment variables or one-line edits in `scripts/run_bolt_agy_nightly.sh`.
- **Switching from inline plist to script requires one `launchctl` reload** → Included explicitly in the implementation tasks using `scripts/reload_bolt_agy_nightly.sh` and verified via `plutil -lint` and `launchctl list`.

## Migration Plan

1. Add `scripts/run_bolt_agy_nightly.sh` (executable) and verify its timeout, signal-forwarding, watchdog teardown, and `TMPDIR` cleanup behavior with automated tests using a stub `AGY_BIN`.
2. Update `docs/bolt-prompt.md` with the profiling hygiene guardrails.
3. Update `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` to invoke `/Users/david/Projects/exvius-offline/scripts/run_bolt_agy_nightly.sh`, lint with `plutil -lint`, and reload with `scripts/reload_bolt_agy_nightly.sh`.
4. **Rollback:** Restore the previous inline `ProgramArguments` in `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` and re-run `scripts/reload_bolt_agy_nightly.sh`.
