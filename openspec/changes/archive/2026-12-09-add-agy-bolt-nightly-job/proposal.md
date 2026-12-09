# Proposal

## Why

The existing nightly Bolt performance-profiling job (`~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist`) runs via Codex (`gpt-6-luna`), leaving no automated nightly coverage using Antigravity CLI (`agy`) with the `gemini-4-neon-high` model. Adding a parallel `launchd` job powered by `agy` lets both agents run the Bolt workflow nightly and compare proposals.

## What Changes

- Add a new macOS `launchd` user agent plist at `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` modeled after `com.exvius-offline.bolt-nightly.plist`.
- Configure the job to invoke `/Users/david/.local/bin/agy` in non-interactive print mode (`--print`) with `--model gemini-4-neon-high`, `--sandbox`, and `--dangerously-skip-permissions` so it runs unattended without interactive prompts.
- Feed `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md` via `StandardInPath` and run in `/Users/david/Projects/exvius-offline` at `01:00` (`America/New_York`), matching `com.exvius-offline.bolt-nightly.plist`.
- Write stdout/stderr logs to a separate directory (`/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/run.log` and `error.log`) so logs do not collide with the existing Codex job.
- Load and validate the new LaunchAgent with `plutil` and `launchctl`.

## Capabilities

### New Capabilities
- `nightly-automation`: Scheduled macOS `launchd` agent configuration for running unattended nightly AI agent workflows against the repository with isolated logging and non-interactive CLI execution.

### Modified Capabilities
<!-- None -->

## Impact

- **System configuration (outside git working tree):**
  - New file: `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist`
  - New log directory: `~/Library/Logs/Exvius Offline/Bolt-Agy/` (`run.log`, `error.log`)
- **Repository files:**
  - Reads `docs/bolt-prompt.md` (unchanged) and runs inside `/Users/david/Projects/exvius-offline`.
  - When the job executes, `agy` may create an uncommitted OpenSpec change under `openspec/changes/bolt-<topic>/` or update `docs/journals/bolt.md`, following `docs/bolt-prompt.md`.
- **Concurrency note:** Running at `01:00` simultaneously with `com.exvius-offline.bolt-nightly` means both jobs inspect the same working tree and could independently pick the same `bolt-<topic>` name or append to `docs/journals/bolt.md`.
