# Tasks

## 1. Author Scout Prompt

- [x] 1.1 Create `docs/scout-prompt.md` modeled on `docs/bolt-prompt.md` for **Scout 🧭**, scoped to the native iOS host (`source/ios_server/`, `source/exvius/macos_ios_server.py`, and relevant shared `source/server/`), enforcing OpenSpec-only output (`openspec/changes/scout-<topic>/` and optional `docs/journals/scout.md`), read-only failing reproduction inside auto-cleaned `$TMPDIR` roots, sequential verification commands, SOLID/CQRS and playing-installation invariants, high-signal behavioral bug focus, and honest no-change reporting; verify the file exists with clean formatting and covers all `Scout Prompt Hygiene and OpenSpec-Only Safety` spec requirements.
- [x] 1.2 Add prompt-hygiene assertions for `docs/scout-prompt.md` in `source/exvius/test_bolt_agy_nightly_runner.py` (checking `$TMPDIR` auto-cleanup guidance, sequential command rules, OpenSpec-only `scout-<topic>` boundaries, and no hardcoded `/tmp/scout-*` paths) and verify `.venv-ios/bin/python -B -m unittest source/exvius/test_bolt_agy_nightly_runner.py` passes.

## 2. Add In-Sync Daily Alternation to Both Nightly Runners

- [x] 2.1 Update `scripts/run_bolt_agy_nightly.sh` to resolve prompt input using the precedence order (`NIGHTLY_PROMPT_FILE` → `NIGHTLY_PERSONA` → `NIGHTLY_PROMPT_MODE=alternate` using `America/New_York` calendar date ordinal parity with optional `NIGHTLY_DATE=YYYY-MM-DD` → stdin default), fail fast if a resolved prompt file is missing or empty, and log `persona=bolt|scout|custom` in the start/end run banners; verify syntax with `bash -n scripts/run_bolt_agy_nightly.sh`.
- [x] 2.2 Extend `source/exvius/test_bolt_agy_nightly_runner.py` with tests covering even/odd `America/New_York` date ordinals (`2026-12-14` → `bolt`, `2026-12-15` → `scout`), 31-day month boundary (`2026-12-31` → `2027-01-01`), `NIGHTLY_PERSONA` / `NIGHTLY_PROMPT_FILE` / stdin override precedence, missing-file failure, and `persona=` banner output; verify `.venv-ios/bin/python -B -m unittest source/exvius/test_bolt_agy_nightly_runner.py` passes.
- [x] 2.3 Update `scripts/run_bolt_nightly.sh` with the identical prompt-resolution logic, fail-fast missing-file check, and `persona=bolt|scout|custom` start/end run banners; verify syntax with `bash -n scripts/run_bolt_nightly.sh`.
- [x] 2.4 Extend `source/exvius/test_bolt_nightly_runner.py` with matching alternation, month-boundary, override-precedence, missing-file, and banner-logging tests; verify `.venv-ios/bin/python -B -m unittest source/exvius/test_bolt_nightly_runner.py` passes.

## 3. Update LaunchAgent Plists and Verify Integration

- [x] 3.1 Update `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist` and `scripts/launchd/com.exvius-offline.bolt-nightly.plist` to remove hardcoded `StandardInPath` pointing to `docs/bolt-prompt.md` and set `NIGHTLY_PROMPT_MODE=alternate` under `EnvironmentVariables` while preserving labels, schedules, `TZ=America/New_York`, `Umask`, and log directories; verify both plists pass `plutil -lint` and update any plist assertions in `test_bolt_agy_nightly_runner.py` and `test_bolt_nightly_runner.py`.
- [x] 3.2 Run the full nightly automation test suite (`.venv-ios/bin/python -B -m unittest source/exvius/test_bolt_agy_nightly_runner.py source/exvius/test_bolt_nightly_runner.py source/exvius/test_nightly_log_rotation.py`) and confirm all tests pass.
- [x] 3.3 Reload both LaunchAgents using `./scripts/reload_bolt_agy_nightly.sh` and `./scripts/reload_bolt_nightly.sh`, confirm both are valid and loaded via `plutil -lint` and `launchctl list`, and check diff hygiene with `git diff --check`.

## Workflow follow-up

- Archive the change (`openspec archive "add-scout-nightly-alternation"`) after implementation and verification pass.
