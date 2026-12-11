# Proposal

## Why

On December 11, 2026, the unattended `com.exvius-offline.bolt-agy-nightly` LaunchAgent hung for more than 8 hours after its `agy --print` process stopped advancing while waiting on concurrent background tasks, silently blocking future 01:00 `launchd` triggers and leaving 3.3 GB of orphaned profiling artifacts under `/tmp/bolt-snd` (after triggering a macOS 2.15 GB disk-write diagnostic warning). Additionally, the `nightly-automation` specification currently hardcodes a single model (`gemini-4-neon-high`), even though the active model changes periodically based on quota and usage limits.

## What Changes

- Introduce a git-tracked wrapper script (`scripts/run_bolt_agy_nightly.sh`) invoked by `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` so the unattended job command, defaults, and lifecycle handling are version-controlled and testable.
- Add two-layer runtime bounding: pass `--print-timeout` (default `45m`) to `agy`, backed by an OS-level watchdog (default `50m` with a `30s` `SIGTERM`-to-`SIGKILL` grace period) that terminates `agy` and its child processes if `agy` wedges, ensuring `launchd` never skips the next nightly trigger.
- Isolate temporary files into a private per-run `TMPDIR` (mode `0700`) created by the wrapper and removed automatically on exit or signal (`EXIT`, `INT`, `TERM`), plus log compact timestamped run-boundary headers (start/end time, model, exit code, elapsed duration).
- Make the `nightly-automation` specification model-agnostic (requiring an explicitly configured valid `--model` without pinning a specific model ID) and set the wrapper's default model to `claude-sonnet-5-5-high` (overridable via `AGY_MODEL` without reloading `launchd`).
- Add profiling hygiene guardrails to `docs/bolt-prompt.md` requiring auto-cleaned `$TMPDIR` roots, discouraging multi-gigabyte full-corpus `prepare-sounds`/`prepare-data --sounds` copies during exploratory surveys, and keeping heavy profiling commands sequential without overlapping background tasks or `schedule` polling loops.

## Capabilities

### New Capabilities

### Modified Capabilities
- `nightly-automation`: Replace the model-pinned inline `agy` execution requirement with a model-agnostic, timeout-bounded tracked wrapper contract that guarantees per-run temporary workspace cleanup, signal forwarding, and run-boundary logging while preserving schedule and log-directory isolation.

## Impact

- **New tracked script:** `scripts/run_bolt_agy_nightly.sh` (executable bash wrapper invoked by `launchd`).
- **Updated LaunchAgent plist:** `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` (delegates `ProgramArguments` to `scripts/run_bolt_agy_nightly.sh`; keeps existing `Label`, `WorkingDirectory`, `StandardInPath`, `StandardOutPath`, `StandardErrorPath`, `StartCalendarInterval`, `RunAtLoad`, `EnvironmentVariables`, and `Umask`).
- **Updated shared prompt:** `docs/bolt-prompt.md` (adds temp-directory cleanup, disk-write restraint, and sequential profiling guardrails; applies safely to both `bolt-agy-nightly` and the disabled `bolt-nightly` Codex job).
- **Updated specification:** `openspec/specs/nightly-automation/spec.md` (via delta spec in this change).
- **Verification / tests:** Automated wrapper tests verifying normal execution, `--print-timeout` propagation, OS watchdog termination without dangling `sleep` children, `SIGTERM` forwarding, and per-run `TMPDIR` cleanup, plus `plutil -lint` and `scripts/reload_bolt_agy_nightly.sh`.
- **Non-goals:** No changes to `source/` game engine or iOS server code, no changes to `com.exvius-offline.bolt-nightly.plist`, and no changes to `scripts/reload_bolt_agy_nightly.sh`, `scripts/disable_bolt_nightly.sh`, or `scripts/enable_bolt_nightly.sh`.
