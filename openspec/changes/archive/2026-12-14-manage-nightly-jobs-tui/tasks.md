# Tasks

## 1. Core Discovery, State, and Apply Logic

- [x] 1.1 Create `scripts/manage_nightly_jobs.py` with dynamic `scripts/launchd/*.plist` discovery (`plistlib`), schedule formatting, `launchctl print-disabled` / `launchctl list` state inspection, and initial checkbox/badge derivation; verify with unit tests in `scripts/test_manage_nightly_jobs.py` covering multiple plists, empty directory, and malformed plist handling (`python3 -m unittest scripts/test_manage_nightly_jobs.py`).
- [x] 1.2 Implement diff-based `apply_changes` in `scripts/manage_nightly_jobs.py` supporting auto-install (`plutil -lint` + mode `0600` copy into `~/Library/LaunchAgents/`) on enable, `launchctl enable`/`bootstrap`, `launchctl disable`/`bootout`, and summary formatting; verify with mocked-subprocess unit tests in `scripts/test_manage_nightly_jobs.py` covering enable, auto-install enable, failed `plutil -lint`, disable, and unchanged jobs.

## 2. Interactive TUI and Shell Entrypoint

- [x] 2.1 Implement the `curses` TUI loop in `scripts/manage_nightly_jobs.py` (checkbox list, live status badges, keyboard navigation, `[ Save ]` / `[ Cancel ]` action bar, resize/small-terminal safety, non-TTY guard, and post-exit summary output); verify with `python3 -m py_compile scripts/manage_nightly_jobs.py` and a non-TTY invocation check confirming clean exit with guidance.
- [x] 2.2 Create executable `scripts/manage_nightly_jobs.sh` (`chmod 0755`) wrapping `exec python3 "${SCRIPT_DIR}/manage_nightly_jobs.py" "$@"` and verify `bash -n scripts/manage_nightly_jobs.sh` passes and `scripts/manage_nightly_jobs.sh` is executable.

## 3. Legacy Script Cleanup and Integration Verification

- [x] 3.1 Remove `scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh`, update the disabled-job hint in `scripts/reload_bolt_nightly.sh` to reference `./scripts/manage_nightly_jobs.sh`, and verify via `rg "enable_bolt_nightly|disable_bolt_nightly" scripts/` that no stale references remain and `bash -n scripts/reload_bolt_nightly.sh` passes.
- [x] 3.2 Run the full unit test suite (`python3 -m unittest discover -s scripts -p 'test_*.py'`) and perform an interactive smoke test of `./scripts/manage_nightly_jobs.sh` (verifying both `Cancel` leaves `launchd` state untouched and `Save` applies only changed jobs with a clear summary).
