# Design

## Context

See [proposal.md](proposal.md) for motivation and [specs/nightly-automation/spec.md](specs/nightly-automation/spec.md) for behavioral requirements.

Two technical constraints shape this design:
1. **`launchd` file-descriptor ownership:** When a LaunchAgent plist sets `StandardOutPath` and `StandardErrorPath` to `run.log` and `error.log`, `launchd` opens those paths *before* spawning `ProgramArguments`. Renaming `run.log` inside the runner while fd 1/2 are already bound to the old inode causes the new run to keep writing into the archived file.
2. **Existing runner test compatibility:** `source/exvius/test_bolt_agy_nightly_runner.py` (and equivalent Codex runner tests) invoke the runner scripts directly via `subprocess.run(..., capture_output=True)` and assert on stdout/stderr banners. Unconditional redirection to disk would break interactive terminal runs and existing test suites.

Both runners (`scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh`) already run with `Umask 63` (`077`), `TZ=America/New_York`, and the repository's Python 3.12 runtime (`.venv-ios/bin/python` or system `python3`).

## Goals / Non-Goals

**Goals:**
- Provide a pure-stdlib, SOLID/CQRS Python module (`source/exvius/nightly_log_rotation.py`) with a strict read-only query path (`plan`) and a separate mutating command path (`apply`).
- Roll over non-empty previous-day `run.log` and `error.log` files in both `Bolt-Agy/` and `Bolt/` before each `launchd` run opens them, keeping same-day reruns appending to today's files.
- Prune dated archives older than `BOLT_LOG_RETENTION_DAYS` (default `14`) without touching unrelated files (`latest-summary.md`) or following symlinks.
- Track both LaunchAgent plists in git under `scripts/launchd/` and keep `~/Library/LaunchAgents/` synchronized via `0600` install-on-reload scripts without storing secrets in git.

**Non-Goals:**
- Introducing external Python or Homebrew dependencies (`logrotate`, `coreutils`, etc.).
- Compressing rotated logs (`.gz`) or rotating `latest-summary.md`.
- Changing nightly schedules (`01:00` Agy, `02:00` Codex), watchdog timeouts, or per-run `TMPDIR` cleanup.

## Decisions

### 1. SOLID / CQRS Architecture (`source/exvius/nightly_log_rotation.py`)

```text
  CLI (`plan` / `apply`)
     |
     +--> Query path (`plan`, `--dry-run`, JSON/text output)
     |       `LogRotationPlanner(policy, clock: Clock, reader: LogFileReader)`
     |          `-> returns frozen `RotationPlan` (zero writes)
     |
     +--> Command path (`apply`)
             `LogRotationExecutor(planner, writer: LogFileWriter)`
                `-> validates containment & non-symlink invariants
                `-> applies `RotationPlan` (rename + prune) -> frozen `RotationResult`
```

- **CQRS Separation:**
  - **Query (`plan`):** Accepts a `RotationPolicy` (log dir, filenames `("run.log", "error.log")`, timezone `America/New_York`, `retention_days=14`), reads directory entries and file metadata through the read-only `LogFileReader` protocol and current time through `Clock`, and returns an immutable `RotationPlan` containing `rotations`, `deletions`, and `skipped` records. It performs zero filesystem mutations.
  - **Command (`apply`):** Consumes a `RotationPlan` and executes it via `LogFileWriter` (`ensure_directory`, `rename_file`, `delete_file`), returning an immutable `RotationResult`. Because `LogRotationPlanner` only depends on `LogFileReader`, the read path is structurally prevented from mutating disk.
- **SOLID Mapping:**
  - **Single Responsibility (S):** Frozen DTOs (`RotationPolicy`, `LogEntry`, `PlannedRotation`, `PlannedDeletion`, `RotationPlan`, `RotationResult`), archive filename parser/formatter, `LogRotationPlanner` (query), `LogRotationExecutor` (command), OS adapters (`SystemClock`, `PosixLogFileSystem`), and CLI argument parsing (`main`) are cleanly separated.
  - **Open/Closed (O):** Adding another managed log stem or changing retention/timezone requires only policy configuration, not modifying planner or executor logic.
  - **Liskov Substitution (L):** In-memory test doubles for `Clock`, `LogFileReader`, and `LogFileWriter` substitute seamlessly for POSIX adapters in unit tests.
  - **Interface Segregation (I):** `LogFileReader` (`directory_exists`, `list_entries`, `stat_entry`) is segregated from `LogFileWriter` (`ensure_directory`, `rename_entry`, `delete_entry`) so queries cannot access mutating methods.
  - **Dependency Inversion (D):** `LogRotationPlanner` and `LogRotationExecutor` depend exclusively on `typing.Protocol` abstractions and value objects, never directly on `os`, `pathlib`, or wall-clock time.
- **Alternative considered:** Writing rotation directly in bash using `find -mtime` and `mv`. Rejected because bash date/timezone arithmetic (`America/New_York` DST transitions), symlink safety, collision handling, and read-only `--dry-run` planning are brittle in POSIX/macOS bash and lack clean SOLID/CQRS unit-test seams.

### 2. Daily Rollover, Collision-Safe Naming, and Retention Semantics

- **Date basis:** Determine a log file's calendar date by converting its `mtime` to `zoneinfo.ZoneInfo("America/New_York")`. Compare against `today` in the same timezone.
  - If `file_date < today` and `size > 0`: schedule rename `<stem>.log` -> `<stem>.<YYYY-MM-DD>.log`.
  - If `file_date >= today` or `size == 0`: skip rollover (same-day reruns append to today's `run.log`/`error.log` with existing `start=`/`end=` banners; empty files do not create empty archives).
- **Collision safety:** If `<stem>.<YYYY-MM-DD>.log` already exists, probe `<stem>.<YYYY-MM-DD>.1.log`, `<stem>.<YYYY-MM-DD>.2.log`, etc., until an unused name is found so no prior archive is ever overwritten.
- **Retention pruning:** Match only plain rotated archives `<stem>.YYYY-MM-DD(.N)?.log` for managed stems (`run`, `error`). Delete archives whose parsed calendar date is strictly earlier than `today - timedelta(days=retention_days)` (default `14`). Ignore all other files (such as `latest-summary.md` or `launchd-error.log`).
- **Path containment & symlink safety:** Reject symlinks (via `lstat` / `is_symlink`) for both active logs and dated archives, and verify every resolved target stays strictly inside the configured `BOLT_LOG_DIR`. Enforce `0700` on `BOLT_LOG_DIR` when created and preserve `0600` (`umask 077`) on log files.

### 3. Opt-In Runner-Owned Log Routing (`BOLT_LOG_DIR`)

- In both `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh`, check whether `BOLT_LOG_DIR` is non-empty near startup (before printing the `start=` banner):
  1. Ensure `BOLT_LOG_DIR` exists (`mkdir -p` + `chmod 700`).
  2. Run `${BOLT_LOG_ROTATOR_PYTHON:-/Users/david/Projects/exvius-offline/.venv-ios/bin/python}` (falling back to `python3` if the venv path does not exist) with `PYTHONPATH="${REPO_ROOT}/source"` invoking `-B -m exvius.nightly_log_rotation apply --log-dir "${BOLT_LOG_DIR}" --retention-days "${BOLT_LOG_RETENTION_DAYS:-14}" --tz "${TZ:-America/New_York}"`.
  3. Redirect runner stdout and stderr: `exec >> "${BOLT_LOG_DIR}/run.log" 2>> "${BOLT_LOG_DIR}/error.log"`.
- When `BOLT_LOG_DIR` is unset (interactive terminal runs and existing runner tests), skip rotation and redirection completely so stdout/stderr behave identically to today.
- **Alternative considered:** Adding a third `launchd` job at `00:55` to rotate logs while keeping `StandardOutPath`/`StandardErrorPath` in the Bolt plists. Rejected per user preference for Option 1 so manual `launchctl kickstart` runs also roll over stale logs immediately without adding another LaunchAgent to manage.

### 4. Git-Tracked LaunchAgent Plists under `scripts/launchd/`

- Store canonical plists in git at:
  - `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist`
  - `scripts/launchd/com.exvius-offline.bolt-nightly.plist`
- In each plist:
  - Add `BOLT_LOG_DIR` (`/Users/david/Library/Logs/Exvius Offline/Bolt-Agy` or `.../Bolt`) and `BOLT_LOG_RETENTION_DAYS` (`14`) to `EnvironmentVariables`.
  - Remove `StandardOutPath` and point `StandardErrorPath` to a dedicated bootstrap fallback (e.g., `.../launchd-bootstrap-error.log`, or omit both) so `launchd` never holds `run.log` or `error.log` open while still surfacing pre-exec `launchd` spawn failures if they occur.
  - Never commit secrets (API keys/tokens) into `scripts/launchd/*.plist`.
- Update `scripts/reload_bolt_agy_nightly.sh` and add `scripts/reload_bolt_nightly.sh` to:
  1. Validate the tracked plist in `scripts/launchd/` with `plutil -lint`.
  2. Install it to `~/Library/LaunchAgents/<label>.plist` with `install -m 600` (real file, not symlink, matching macOS `launchd` expectations).
  3. Bootout (if loaded) and bootstrap into `gui/$(id -u)`.

## Risks / Trade-offs

- **Pre-redirection runner errors if `StandardErrorPath` is removed** -> Point `StandardErrorPath` in each plist to `launchd-bootstrap-error.log` inside the respective log directory (never touched by the rotator) so any pre-`exec` failure (e.g., missing bash/python) is still captured without holding `run.log`/`error.log` open.
- **Rotation command failure blocking a nightly run** -> If the rotator exits non-zero (e.g., symlink detected or permission error), log the error to stderr (captured by `launchd-bootstrap-error.log`) and fail fast rather than silently corrupting logs or following a symlink.
- **Unarchived `harden-agy-bolt-nightly-job` change in `openspec/changes/`** -> This change uses purely `ADDED` requirements in `specs/nightly-automation/spec.md` and does not conflict with archiving `harden-agy-bolt-nightly-job`.
- **Local uncommitted env vars in live `~/Library/LaunchAgents/*.plist`** -> Before running the updated reload script for the first time, inspect the live plist so any intentional non-secret overrides (e.g., `AGY_MODEL`) are mirrored into `scripts/launchd/` and any secrets are kept out of git.

## Migration Plan

1. Implement `source/exvius/nightly_log_rotation.py` and unit/BDD tests in `source/exvius/test_nightly_log_rotation.py`.
2. Add opt-in `BOLT_LOG_DIR` rotation and redirection to `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh`, with runner integration tests.
3. Add tracked plists under `scripts/launchd/` (mirroring current live settings minus `StandardOutPath`/`StandardErrorPath` on `run.log`/`error.log`, plus `BOLT_LOG_DIR` and `BOLT_LOG_RETENTION_DAYS=14`).
4. Update `scripts/reload_bolt_agy_nightly.sh` and add `scripts/reload_bolt_nightly.sh` to lint and `install -m 600` from `scripts/launchd/` before reloading.
5. Run both reload scripts, verify with `plutil -lint` and `launchctl print`, and run `python3 -m exvius.nightly_log_rotation plan` (dry-run) against both live log directories.
6. **Rollback:** Restore `StandardOutPath`/`StandardErrorPath` to `run.log`/`error.log`, unset `BOLT_LOG_DIR` in the plists, and reload both LaunchAgents.
