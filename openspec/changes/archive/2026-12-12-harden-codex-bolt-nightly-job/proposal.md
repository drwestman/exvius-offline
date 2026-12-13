# Proposal

## Why

The Codex nightly Bolt LaunchAgent (`com.exvius-offline.bolt-nightly`) still runs `/opt/homebrew/bin/codex` inline from its plist with no wall-clock timeout bound, no per-run temporary directory isolation or cleanup, and no run-boundary logging. It is also scheduled for 01:00 `America/New_York`, which would overlap with the hardened `com.exvius-offline.bolt-agy-nightly` job once re-enabled. Hardening `com.exvius-offline.bolt-nightly` with a standalone tracked wrapper, a 50-minute OS watchdog, a non-overlapping 02:00 schedule, and re-enabling the job brings both nightly Bolt agents up to the same operational safety bar without touching the `agy` runner.

## What Changes

- Introduce a standalone git-tracked wrapper script (`scripts/run_bolt_nightly.sh`) invoked by `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist`, leaving `scripts/run_bolt_agy_nightly.sh` and `com.exvius-offline.bolt-agy-nightly.plist` untouched.
- Enforce a 50-minute OS-level watchdog (`HARD_TIMEOUT_SECONDS` default `3000`, with a `30s` `SIGTERM`-to-`SIGKILL` grace period across the `codex` process group) and clean `SIGTERM`/`SIGINT` forwarding so a wedged Codex run cannot block future `launchd` triggers or leave dangling `sleep`/child processes.
- Isolate temporary files in a private per-run `TMPDIR` (mode `0700`) removed unconditionally on exit or signal, buffer stdin into that `TMPDIR` to feed `codex exec ... -` cleanly under background supervision, and log compact timestamped start/end run-boundary headers (timestamp, model, reasoning effort, hard timeout, exit code, elapsed duration).
- Keep `gpt-6-luna` with `model_reasoning_effort="max"` as the wrapper's defaults (overridable via `CODEX_MODEL` and `CODEX_REASONING_EFFORT` without reloading `launchd`), while keeping the `nightly-automation` specification model-agnostic.
- Move `com.exvius-offline.bolt-nightly` from `01:00` to `02:00` `America/New_York` so it starts cleanly after `com.exvius-offline.bolt-agy-nightly`'s `01:00` + `50m` window, and enable/load the updated job in `launchd`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `nightly-automation`: Add requirements for the standalone tracked, timeout-bounded Codex Bolt nightly LaunchAgent (`com.exvius-offline.bolt-nightly`) scheduled at `02:00` `America/New_York`, its private per-run `TMPDIR` cleanup, signal forwarding, and isolated logging under `/Users/david/Library/Logs/Exvius Offline/Bolt/`.

## Impact

- **New tracked script:** `scripts/run_bolt_nightly.sh` (executable standalone bash wrapper invoked by `launchd`).
- **Updated LaunchAgent plist:** `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` (delegates `ProgramArguments` to `scripts/run_bolt_nightly.sh` and updates `StartCalendarInterval` `Hour` from `1` to `2`; preserves `Label`, `WorkingDirectory`, `StandardInPath`, `StandardOutPath`, `StandardErrorPath`, `RunAtLoad`, `EnvironmentVariables`, and `Umask`).
- **LaunchAgent activation:** Enable and load `com.exvius-offline.bolt-nightly` via `scripts/enable_bolt_nightly.sh` (or reload if already loaded) and verify with `plutil -lint` and `launchctl`.
- **Updated specification:** `openspec/specs/nightly-automation/spec.md` (via delta spec in this change).
- **Verification / tests:** Standalone automated unittest suite (`source/exvius/test_bolt_nightly_runner.py`) verifying normal execution and flag/stdin forwarding, `CODEX_*` env overrides, 50m watchdog `SIGTERM`->`SIGKILL` escalation, external `SIGTERM` forwarding, zero lingering watchdog `sleep` processes, and `0700` `TMPDIR` cleanup.
- **Non-goals:** No changes to `scripts/run_bolt_agy_nightly.sh`, `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist`, `docs/bolt-prompt.md` (already hardened), or any game/server code under `source/`.
