# Design

## Context

See `proposal.md` for motivation and scope. Existing nightly LaunchAgent plists live in `scripts/launchd/*.plist` and are installed to `~/Library/LaunchAgents/<Label>.plist` under the user's `gui/<uid>` `launchd` domain. The machine has `python3` (`/opt/homebrew/bin/python3`) with stdlib `curses` and `plistlib`, and does not have `gum`, `dialog`, `whiptail`, or `fzf` installed.

## Goals / Non-Goals

**Goals:**
- Zero external dependencies beyond macOS built-ins (`launchctl`, `plutil`) and Python 3 stdlib (`curses`, `plistlib`, `subprocess`, `shutil`, `pathlib`).
- Clean separation between pure/testable logic (plist discovery, `launchctl` state parsing, diff planning, command execution) and the `curses` TUI rendering loop.
- Safe terminal handling: always restore terminal state on `Save`, `Cancel`, `Ctrl-C`, or unexpected exceptions (`curses.wrapper`).
- Preserve the `scripts/*.sh` invocation convention via an executable `scripts/manage_nightly_jobs.sh` entrypoint.

**Non-Goals:**
- Editing plist schedules, environment variables, or runner arguments from the TUI.
- Replacing `scripts/reload_bolt_nightly.sh` or `scripts/reload_bolt_agy_nightly.sh` (those remain for pushing updated plist definitions to already-enabled jobs).
- Supporting non-macOS init systems (`systemd`, `cron`).

## Decisions

### 1. Python 3 stdlib (`curses` + `plistlib`) behind `scripts/manage_nightly_jobs.sh`
- **Choice:** Implement the manager in `scripts/manage_nightly_jobs.py` using Python 3 stdlib and invoke it via a thin `#!/usr/bin/env bash` wrapper at `scripts/manage_nightly_jobs.sh` (`exec python3 "${SCRIPT_DIR}/manage_nightly_jobs.py" "$@"`).
- **Rationale:** `plistlib` parses XML/binary plists reliably without fragile `grep`/`sed` parsing; `curses` provides proper full-screen TUI drawing, arrow/Tab/Space/Enter handling, and resize safety; separating `.py` makes `unittest` imports trivial without needing `python3` wrappers or shell-testing hacks.
- **Alternatives considered:**
  - *Pure Bash ANSI TUI*: Brittle terminal resize, key escape-sequence parsing, and plist parsing.
  - *Installing `gum` / `dialog`*: Adds an external Homebrew dependency not currently installed.

### 2. Live state derivation & initial checkbox mapping
- **Choice:** For each `.plist` in `scripts/launchd/` (sorted by `Label`), inspect:
  1. Installed: `~/Library/LaunchAgents/<Label>.plist` exists.
  2. Disabled map: single call to `launchctl print-disabled gui/<uid>` parsed for `"<Label>" => disabled` vs `"<Label>" => enabled`.
  3. Loaded: `launchctl list <Label>` exit code `0`.
  - Derive live status badge and initial checkbox:
    - `installed and loaded and not disabled` -> checked (`[x]`), badge `loaded`
    - `not installed` -> unchecked (`[ ]`), badge `not installed`
    - `disabled` -> unchecked (`[ ]`), badge `disabled` (or `disabled, loaded` if still loaded)
    - `installed and not disabled and not loaded` -> unchecked (`[ ]`), badge `unloaded`
- **Rationale:** Matches macOS `launchd` semantics where a job only actually runs on schedule when it is installed, not disabled, and loaded. Showing the badge makes out-of-sync states visible without confusing the binary toggle.

### 3. Diff-only apply & auto-install on `Save`
- **Choice:** Compute `changed = [job for job in jobs if job.desired != job.initial]`.
  - If `desired` is `True` (enabling):
    1. If `~/Library/LaunchAgents/<Label>.plist` does not exist: run `plutil -lint <source_plist>`, `mkdir -p ~/Library/LaunchAgents`, copy file and `chmod 0600`.
    2. Run `launchctl enable gui/<uid>/<Label>`.
    3. If not currently loaded (`launchctl list <Label>` non-zero): run `launchctl bootstrap gui/<uid> ~/Library/LaunchAgents/<Label>.plist`.
  - If `desired` is `False` (disabling):
    1. Run `launchctl disable gui/<uid>/<Label>`.
    2. If currently loaded: run `launchctl bootout gui/<uid>/<Label>`.
  - Collect per-job results (`enabled`, `installed & enabled`, `disabled`, or `error: <detail>`) and print a concise summary to stdout/stderr after `curses.wrapper` restores the terminal. Exit non-zero if any job failed.
- **Rationale:** Avoids disrupting unchanged jobs, prevents partial silent failures from being hidden behind the alternate screen buffer, and mirrors the safety checks (`plutil -lint`, mode `0600`) already established in `scripts/reload_bolt_*.sh`.

### 4. Keyboard & focus model
- **Choice:**
  - `Up`/`Down` or `j`/`k`: move cursor across job rows (and into the `[ Save ]  [ Cancel ]` footer row when at the bottom, or switch between list and buttons with `Tab`).
  - `Space` (or `Enter` on a job row): toggle the focused job's checkbox.
  - `Left`/`Right` or `Tab` on the action bar: switch between `[ Save ]` and `[ Cancel ]`; `Enter` activates the focused button.
  - Shortcuts: `s` focuses/triggers `Save` (or `Enter` on `[ Save ]`), `q` / `Esc` / `Ctrl-C` cancels immediately without applying changes.
- **Rationale:** Feels natural both for users who press `Space` + `Tab` + `Enter` and for users who navigate strictly with arrow keys.

## Risks / Trade-offs

- **[Non-interactive TTY invocation]** Running `scripts/manage_nightly_jobs.sh` when stdin/stdout is not a TTY causes `curses` initialization to fail -> Check `sys.stdin.isatty() and sys.stdout.isatty()` up front and exit cleanly with a clear error message.
- **[Invalid plist in `scripts/launchd/`]** A malformed plist could crash discovery -> Catch `plistlib.InvalidFileException` / missing `Label` per file, skip or mark as invalid with a clear message, without crashing the whole TUI.
- **[Terminal too small]** Narrow or short terminals can raise `curses.error` on `addstr` -> Guard all `addstr` calls against terminal dimensions (`max_y, max_x`) and truncate long lines safely.
- **[Breaking removal of old scripts]** Any external alias/habit invoking `enable_bolt_nightly.sh` or `disable_bolt_nightly.sh` will fail -> Documented as breaking in `proposal.md`; update the only in-repo reference in `scripts/reload_bolt_nightly.sh`.
