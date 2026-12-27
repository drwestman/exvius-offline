# Tasks

## 1. Kickstart Helper and Guardrails

- [x] 1.1 Implement `kickstart_job(job, domain=None, run_cmd=subprocess.run) -> ApplyResult` in `scripts/manage_nightly_jobs.py` that rejects non-ready jobs (`not (job.installed and job.loaded and not job.disabled)`), invokes `launchctl kickstart <domain>/<label>` (without `-k`), and returns structured success/error `ApplyResult` values; add unit tests in `scripts/test_manage_nightly_jobs.py` covering loaded success, non-ready refusal (`not installed`, `disabled`, `unloaded`, `disabled, loaded`), and non-zero `launchctl` error propagation, verified by running `python3 -m unittest scripts/test_manage_nightly_jobs.py`.

## 2. Interactive TUI Kickstart Prompt

- [x] 2.1 Wire `r`/`R` in `_run_tui()` in `scripts/manage_nightly_jobs.py` to check focused job readiness, display a non-destructive status notice for non-ready jobs, prompt `Kickstart <label> now? [y/N]` for loaded jobs, execute `kickstart_job()` only on `y`/`Y`, update `status_msg` with the outcome while preserving unsaved edits, and include `r: kickstart` in the footer help bar; add TUI interaction tests (using a fake `curses` window and mocked `kickstart_fn`) in `scripts/test_manage_nightly_jobs.py` covering confirm, cancel, non-ready refusal, failure notice, and unsaved-edit preservation, verified by running `python3 -m unittest scripts/test_manage_nightly_jobs.py`.

## 3. End-to-End Verification

- [x] 3.1 Run the full `scripts/test_manage_nightly_jobs.py` suite (`python3 -m unittest scripts/test_manage_nightly_jobs.py`) and `openspec validate manage-nightly-jobs-kickstart --strict` to confirm all tests pass and the change artifacts are valid.
