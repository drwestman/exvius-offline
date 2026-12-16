# Design

## Context

Exvius Offline currently runs two unattended nightly macOS `launchd` agents tracked under `scripts/launchd/` (see `proposal.md` for motivation):
- `com.exvius-offline.bolt-agy-nightly` at `01:00` `America/New_York` (`scripts/run_bolt_agy_nightly.sh`, logs in `Bolt-Agy/`)
- `com.exvius-offline.bolt-nightly` at `02:00` `America/New_York` (`scripts/run_bolt_nightly.sh`, logs in `Bolt/`)

Both runners share the same operational pattern: alternating Bolt/Scout prompt resolution (`NIGHTLY_PROMPT_MODE=alternate` using `date.toordinal() % 2`), opt-in runner-owned daily log rotation via `exvius.nightly_log_rotation`, a private `0700` per-run `TMPDIR` cleaned up on exit/signal, a 50-minute (`3000s`) OS-level watchdog with `30s` grace and process-group `SIGTERM`/`SIGKILL` escalation, and clean signal forwarding. `scripts/manage_nightly_jobs.sh` dynamically discovers every `*.plist` file in `scripts/launchd/`.

## Goals / Non-Goals

**Goals:**
- Mirror the established Agy/Codex runner and plist architecture for GitHub Copilot CLI (`/Users/david/.local/bin/copilot`, v1.0.125) on a user-configurable daily `StartCalendarInterval` schedule in `America/New_York`.
- Enforce OS-level command sandboxing (`--sandbox`) and unattended non-interactive execution (`--allow-all-tools --allow-all-paths --trust-folder --no-ask-user --no-color --no-auto-update --output-format text -p`, plus dynamic `--add-dir` for the resolved `.venv-ios/bin/python` toolchain root when outside the repository).
- Pin the free-tier `fusion` model via `COPILOT_MODEL` (default `fusion`), overridable via environment variables without editing scripts.
- Keep logs strictly isolated under `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot/` using existing 14-day plain-text daily rotation (`run.log` and `error.log` only).
- Leave the job uninstalled/disabled in `launchd` so the user enables it explicitly via `scripts/manage_nightly_jobs.sh`.

**Non-Goals:**
- Modifying `scripts/manage_nightly_jobs.py` or `source/exvius/nightly_log_rotation.py` (both already support additional jobs dynamically).
- Enabling `--autopilot`, `--share`, or `--usage-output-file`.
- Refactoring the existing Agy or Codex runner scripts into a shared shell library (keep each runner standalone and self-contained, matching ADR-0020 and existing tests).

## Decisions

### 1. Standalone runner script modeled on `scripts/run_bolt_agy_nightly.sh`
- **Choice:** Create `scripts/run_bolt_copilot_nightly.sh` as a standalone Bash script mirroring `scripts/run_bolt_agy_nightly.sh` (process-group watchdog, signal forwarding, private `0700` `TMPDIR`, alternating prompt resolver, opt-in `BOLT_LOG_DIR` rotation, and start/end banners).
- **Alternatives considered:** Extracting a shared shell library sourced by all three runners. Rejected to keep each runner self-contained and avoid modifying working Agy/Codex runners in this change.

### 2. Non-interactive Copilot CLI flags
- **Choice:** Invoke `"${COPILOT_BIN}" --model "${COPILOT_MODEL}" --sandbox --allow-all-tools --allow-all-paths [--add-dir "<resolved-python-root>"] --trust-folder --no-ask-user --no-color --no-auto-update --output-format text -p "${PROMPT}"`, where `<resolved-python-root>` is dynamically resolved from `${REPO_ROOT}/.venv-ios/bin/python` (canonical `realpath` -> parent of `bin/`) whenever it resolves outside `${REPO_ROOT}`.
- **Rationale:**
  - `--model "${COPILOT_MODEL}"` (default `fusion`) targets the user's free-tier model explicitly and records it in the run-boundary banners.
  - `--sandbox --allow-all-tools --allow-all-paths` matches the safety posture of Agy (`--sandbox --dangerously-skip-permissions`) and Codex (`--sandbox workspace-write --ask-for-approval never`) while keeping URL verification and OS-level Seatbelt enforcement active instead of `--allow-all` / `--yolo`. Without `--allow-all-paths`, Copilot's pre-execution path approval gate denies symlinked workspace binaries like `.venv-ios/bin/python` in non-interactive `-p` mode (`Denied, no one to approve shell path`).
  - Dynamic `--add-dir "<resolved-python-root>"` is required for Layer 2 (MXC Seatbelt): `.venv-ios/bin/python` symlinks to a `uv`-managed Python under `~/.local/share/uv/python/...`, which is not covered by Copilot's default `allowDevToolAccess` paths, causing `dyld` to abort (`exit 134`, `file system sandbox blocked open()`) when loading `@rpath/libpython3.12.dylib`. Resolving the toolchain root dynamically in the runner keeps the configuration self-contained in git and automatically adapts across `uv` Python upgrades.
  - `--trust-folder` avoids interactive folder-trust prompts in unattended sessions without persisting trust state.
  - `--no-ask-user` prevents the agent from blocking on question-form prompts; `--no-color` keeps `run.log` clean; `--no-auto-update` prevents background self-updates during a nightly run.
  - Prompt text (~19 KB) is passed to `-p "${PROMPT}"` (well within macOS `ARG_MAX`), matching `agy --print "${PROMPT}"`.
- **Alternatives considered:**
  - `--allow-all` (broader than needed since URL verification is still desirable).
  - Configuring `sandbox.userPolicy.filesystem.readonlyPaths` in `~/.copilot/settings.json` (strictly read-only on `~/.local/share/uv/python`, but introduces a hidden machine-local config dependency outside git).
  - `--autopilot` (unnecessary for single-prompt Bolt/Scout runs), or omitting `--model` (less explicit in logs and vulnerable to interactive config changes).

### 3. Reload helper behavior with disabled-state guard
- **Choice:** Add `scripts/reload_bolt_copilot_nightly.sh` modeled on `scripts/reload_bolt_nightly.sh` (lints tracked plist, installs with `0600` to `~/Library/LaunchAgents/`, boots out if loaded, checks `launchctl print-disabled` before bootstrapping, and points to `./scripts/manage_nightly_jobs.sh` when disabled).
- **Rationale:** Consistent with the consolidated `manage_nightly_jobs.sh` workflow and prevents accidentally re-enabling a job the user disabled.

### 4. Schedule, naming, and initial state
- **Choice:** Label `com.exvius-offline.bolt-copilot-nightly`, a user-configurable daily `StartCalendarInterval` (`Hour`/`Minute` in `TZ=America/New_York`, seeded at `03:00` and editable via `scripts/manage_nightly_jobs.sh`), log directory `/Users/david/Library/Logs/Exvius Offline/Bolt-Copilot`, `StandardErrorPath` set to `launchd-bootstrap-error.log` (never `run.log`/`error.log`). Do not install or bootstrap during implementation; the user enables it via `scripts/manage_nightly_jobs.sh`.

## Risks / Trade-offs

- **Copilot sandbox compatibility on macOS** → Copilot's `--sandbox` uses macOS Seatbelt (MXC), which requires macOS 15+ and restricts access outside the workspace and `$TMPDIR`. Because `.venv-ios/bin/python` symlinks into `~/.local/share/uv/python/...`, the runner passes `--allow-all-paths` (for Layer 1 path approval) and dynamically passes `--add-dir` for the resolved Python toolchain root (for Layer 2 Seatbelt `dyld` access). Trade-off: `--add-dir` grants read/write rather than strictly read-only access to that single resolved Python toolchain directory inside Seatbelt; if a future Copilot CLI update changes sandbox behavior, stderr diagnostics are captured in `error.log`.
- **Free-tier `fusion` model availability or rate limits** → Overridable via `COPILOT_MODEL` in the plist `EnvironmentVariables` without modifying the runner script; non-zero exit codes are logged in the end banner and `error.log`.
- **Unattended authentication expiration** → If Copilot CLI auth expires, the run exits quickly with an error in `error.log` rather than hanging, and the 50-minute watchdog guards against any stalled auth/network call.

## Migration Plan

1. Add the tracked runner, plist, reload helper, and unit test suite.
2. Validate the plist with `plutil -lint` and run the unit test suite (`source/exvius/test_bolt_copilot_nightly_runner.py` and `scripts/test_manage_nightly_jobs.py`).
3. Leave `~/Library/LaunchAgents/com.exvius-offline.bolt-copilot-nightly.plist` uninstalled so the user enables it via `./scripts/manage_nightly_jobs.sh` whenever ready.
4. Rollback: uncheck and save in `./scripts/manage_nightly_jobs.sh` (or `launchctl bootout`) and remove the tracked files.
