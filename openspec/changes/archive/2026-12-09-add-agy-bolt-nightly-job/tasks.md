# Tasks

## 1. Create Log Directory and LaunchAgent Plist

- [x] 1.1 Create `/Users/david/Library/Logs/Exvius Offline/Bolt-Agy` with `0700` permissions and verify the directory exists
- [x] 1.2 Create `/Users/david/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` (mode `0600`) invoking `/Users/david/.local/bin/agy` via `/bin/sh -c 'exec ... --print "$(cat)"'` with `--model gemini-4-neon-high --sandbox --dangerously-skip-permissions --output-format text`, `WorkingDirectory` `/Users/david/Projects/exvius-offline`, `StandardInPath` `/Users/david/Projects/exvius-offline/docs/bolt-prompt.md`, `StartCalendarInterval` `Hour=1, Minute=0`, `RunAtLoad=false`, `TZ=America/New_York`, `Umask=63`, and `StandardOutPath`/`StandardErrorPath` in `Bolt-Agy/`
- [x] 1.3 Validate `/Users/david/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` with `plutil -lint` and verify exit code `0`

## 2. Load and Verify LaunchAgent

- [x] 2.1 Bootstrap/load `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist` into `gui/$(id -u)` via `launchctl` and confirm both `com.exvius-offline.bolt-agy-nightly` and `com.exvius-offline.bolt-nightly` appear in `launchctl list`
- [x] 2.2 Verify `agy --print --model gemini-4-neon-high --sandbox --dangerously-skip-permissions --output-format text` accepts stdin non-interactively in `/Users/david/Projects/exvius-offline` (e.g., via a quick read-only smoke prompt or `launchctl print gui/$(id -u)/com.exvius-offline.bolt-agy-nightly`) without modifying repo files
