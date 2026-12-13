# Tasks

## 1. SOLID/CQRS Log Rotation Module and Unit Tests

- [ ] 1.1 Create `source/exvius/nightly_log_rotation.py` implementing frozen DTOs (`RotationPolicy`, `LogEntry`, `PlannedRotation`, `PlannedDeletion`, `SkippedLog`, `RotationPlan`, `RotationResult`), segregated `Clock`, `LogFileReader`, and `LogFileWriter` protocols, `LogRotationPlanner` (read-only query), `LogRotationExecutor` (mutating command with symlink rejection and directory containment), POSIX adapters, and the `plan` / `apply` CLI (`--log-dir`, `--retention-days`, `--tz`, `--json`); verify syntax and CLI help with `.venv-ios/bin/python -B -m exvius.nightly_log_rotation --help` (with `PYTHONPATH=source`).
- [ ] 1.2 Create `source/exvius/test_nightly_log_rotation.py` covering previous-day rollover to plain `run.YYYY-MM-DD.log` / `error.YYYY-MM-DD.log`, same-day skip, 0-byte skip, collision-safe `.1`/`.2` suffixing, 14-day retention pruning preserving `latest-summary.md`, `America/New_York` timezone/DST boundary handling, symlink rejection, `0600`/`0700` permissions, and zero-write verification of `plan`; verify all tests pass with `PYTHONPATH=source .venv-ios/bin/python -B -m unittest source/exvius/test_nightly_log_rotation.py`.

## 2. Runner Script Opt-In Log Routing

- [ ] 2.1 Update `scripts/run_bolt_agy_nightly.sh` to invoke `exvius.nightly_log_rotation apply` and redirect stdout/stderr (`exec >> "${BOLT_LOG_DIR}/run.log" 2>> "${BOLT_LOG_DIR}/error.log"`) only when `BOLT_LOG_DIR` is non-empty; add integration tests in `source/exvius/test_bolt_agy_nightly_runner.py` verifying both `BOLT_LOG_DIR`-unset stdout/stderr preservation and `BOLT_LOG_DIR`-set rotation + banner routing, and verify with `bash -n scripts/run_bolt_agy_nightly.sh` and `PYTHONPATH=source .venv-ios/bin/python -B -m unittest source/exvius/test_bolt_agy_nightly_runner.py`.
- [ ] 2.2 Update `scripts/run_bolt_nightly.sh` with the matching opt-in `BOLT_LOG_DIR` rotation and redirection flow; add runner tests verifying both `BOLT_LOG_DIR`-unset behavior and `BOLT_LOG_DIR`-set rotation + banner routing (preserving `latest-summary.md`), and verify with `bash -n scripts/run_bolt_nightly.sh` and running the Codex runner test suite.

## 3. Git-Tracked LaunchAgent Plists and Reload Scripts

- [ ] 3.1 Create `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist` and `scripts/launchd/com.exvius-offline.bolt-nightly.plist` matching the live schedules (`01:00` / `02:00` `America/New_York`), `Umask` `63`, `BOLT_LOG_DIR`, `BOLT_LOG_RETENTION_DAYS` (`14`), and `StandardErrorPath` pointing to `launchd-bootstrap-error.log` (without binding `StandardOutPath`/`StandardErrorPath` to `run.log`/`error.log` and without secrets); verify both with `plutil -lint scripts/launchd/*.plist`.
- [ ] 3.2 Update `scripts/reload_bolt_agy_nightly.sh` and add executable `scripts/reload_bolt_nightly.sh` to lint the tracked plist in `scripts/launchd/`, install it to `~/Library/LaunchAgents/` with `install -m 600`, and reload via `launchctl bootout` + `launchctl bootstrap`; verify syntax with `bash -n scripts/reload_bolt_agy_nightly.sh scripts/reload_bolt_nightly.sh`.

## 4. Integration Verification and Rollout

- [ ] 4.1 Run the full nightly rotation and runner test suites (`PYTHONPATH=source .venv-ios/bin/python -B -m unittest source/exvius/test_nightly_log_rotation.py source/exvius/test_bolt_agy_nightly_runner.py` plus the Codex runner test suite) and check diff hygiene with `git diff --check`.
- [ ] 4.2 Run `./scripts/reload_bolt_agy_nightly.sh` and `./scripts/reload_bolt_nightly.sh` (after confirming no local-only secrets exist in `~/Library/LaunchAgents/*.plist`), verify installed plist modes (`0600`) and `launchctl print` state, and run a read-only `plan` dry-run against both `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy` and `/Users/david/Library/Logs/Exvius Offline/Bolt`.

## Workflow follow-up

- Verify the next scheduled `01:00` Agy and `02:00` Codex runs roll over prior-day logs into plain dated archives and write new banners to fresh `run.log` / `error.log` files.
- Archive the change (`openspec archive "rotate-nightly-bolt-logs"`) after implementation and verification are complete.
