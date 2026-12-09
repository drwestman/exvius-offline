# Design

## Context

See `proposal.md` for motivation. The existing nightly job at `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist` runs `/opt/homebrew/bin/codex` (`gpt-6-luna`, `model_reasoning_effort="max"`) at `01:00` `America/New_York` with `StandardInPath` set to `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`.

`agy` (`/Users/david/.local/bin/agy`) supports non-interactive execution via `--print` (reading text input from stdin by default when `--input-format text`), `--model gemini-4-neon-high`, `--sandbox`, `--dangerously-skip-permissions`, and `--output-format text`.

## Goals / Non-Goals

**Goals:**
- Mirror `com.exvius-offline.bolt-nightly.plist` structure, environment (`PATH`, `TZ`), `WorkingDirectory`, `StandardInPath`, `StartCalendarInterval` (`01:00`), `RunAtLoad` (`false`), and `Umask` (`63`).
- Use `/Users/david/.local/bin/agy` with `--model gemini-4-neon-high` for unattended execution.
- Isolate logs under `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy/` (`run.log`, `error.log`).

**Non-Goals:**
- Modifying `com.exvius-offline.bolt-nightly.plist` or `docs/bolt-prompt.md`.
- Introducing a wrapper shell script or `latest-summary.md` post-processing unless needed later (`agy --print --output-format text` writes the final response directly to `StandardOutPath`).

## Decisions

1. **Inline `/bin/sh -c` `exec` with `$(cat)` (no separate wrapper script)**
   - *Rationale:* `agy --print` requires a non-empty prompt string as its flag value rather than reading stdin directly. Using `/bin/sh -c 'exec /Users/david/.local/bin/agy ... --print "$(cat)"'` lets `launchd` still feed `docs/bolt-prompt.md` via `StandardInPath` without maintaining an extra script file.
   - *Alternative considered:* Invoking `agy --print` directly in `ProgramArguments` (fails with `empty prompt` or consumes the next flag as the prompt), or maintaining a standalone wrapper script.

2. **Label `com.exvius-offline.bolt-agy-nightly` and log directory `Bolt-Agy`**
   - *Rationale:* Clearly identifies both the Bolt task and the `agy` runner while keeping `~/Library/Logs/Exvius Offline/Bolt/` dedicated to the Codex job.
   - *Alternative considered:* `com.exvius-offline.agy-nightly`. Rejected because it omits the `bolt` task name if other `agy` nightly jobs (e.g., Palette) are added later.

3. **Unattended flags: `--print --model gemini-4-neon-high --sandbox --dangerously-skip-permissions --output-format text`**
   - *Rationale:* `--print` runs non-interactively and exits after one turn; `--sandbox` enables terminal restrictions analogous to Codex's `--sandbox workspace-write`; `--dangerously-skip-permissions` prevents interactive tool-approval prompts analogous to Codex's `--ask-for-approval never`.

## Risks / Trade-offs

- **Simultaneous 01:00 execution against one working tree** → Both `bolt-nightly` and `bolt-agy-nightly` run at `01:00`. Although `docs/bolt-prompt.md` restricts edits to `openspec/changes/bolt-<topic>/` and `docs/journals/bolt.md`, if both agents choose the same `bolt-<topic>` name or edit `docs/journals/bolt.md` concurrently, one may fail `openspec new change` or overwrite journal edits. Mitigation: monitor initial runs in `Bolt-Agy/run.log` and stagger `Minute` (e.g., `30`) later if collisions occur.
- **Unverified `launchd` stdin behavior with `agy --print`** → `agy --help` documents text stdin in print mode, but `launchd` environment differences (e.g., auth/keyring access) should be verified once loaded via a manual `launchctl kickstart` or test run during implementation.
