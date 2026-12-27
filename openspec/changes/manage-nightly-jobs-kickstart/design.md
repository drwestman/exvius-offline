# Design

## Context

`scripts/manage_nightly_jobs.py` is a self-contained curses TUI (invoked via `scripts/manage_nightly_jobs.sh`) that discovers tracked plists under `scripts/launchd/`, inspects live `launchd` state (`print-disabled` + `list`), stages enable/disable toggles and `StartCalendarInterval` schedule edits in memory, and applies diffs on `Save`. See `proposal.md` for motivation.

Key existing constraints:
- Navigation binds `j`/`k`/`h`/`l` alongside arrow keys, so lowercase `k` is already bound to Up.
- `launchctl kickstart gui/<uid>/<label>` only works on services currently bootstrapped in the user's GUI domain and starts the job asynchronously.
- The tracked LaunchAgents run unattended AI agent workflows (`agy`, `codex`, `copilot`), so accidental triggers or killing an active run have real cost.

## Goals / Non-Goals

**Goals:**
- Provide an immediate, guarded kickstart action from the TUI job list that runs `launchctl kickstart gui/<uid>/<label>` and reports the outcome inline.
- Keep kickstart logic isolated in a pure, testable helper (`kickstart_job`) matching the existing `run_cmd` dependency-injection pattern used by `apply_changes`, `_enable_job`, and `_disable_job`.
- Preserve unsaved toggle/schedule edits in the TUI across kickstart attempts.

**Non-Goals:**
- Non-interactive CLI subcommands (e.g., `manage_nightly_jobs.sh kickstart <label>`).
- Auto-installing, enabling, or bootstrapping unloaded/disabled jobs on kickstart.
- Supporting `-k` (kill-and-restart) or live PID/log streaming inside the TUI.

## Decisions

### 1. Immediate TUI action with inline `[y/N]` confirmation
- **Choice:** Pressing `r` or `R` on a focused job enters a `confirming_kickstart` mode in `_run_tui` (mirroring the existing `editing_time` footer prompt) displaying `Kickstart <label> now? [y/N]`. Only `y`/`Y` executes; any other key (including `n`, `Enter`, `Esc`) cancels.
- **Rationale:** Kickstarting is an imperative one-shot run, not a persisted config change. Staging it for `Save` would conflate config persistence with execution. An inline confirmation prevents accidental single-keypress runs.
- **Alternatives considered:**
  - *Staged on Save*: Lets users enable and kickstart in one step, but muddies the Save/Cancel mental model and risks unintentionally running a job when saving unrelated edits.
  - *No confirmation*: Faster, but too easy to trigger an expensive AI agent run by accident.

### 2. Keybinding `r` / `R`
- **Choice:** Bind `r` and `R` (displayed as `r: kickstart` in the footer help bar).
- **Rationale:** Lowercase `k` is already used for Up navigation (`curses.KEY_UP, ord("k")`). `r` ("run") is free, easy to type without Shift, and avoids confusion with `k`.
- **Alternatives considered:** `K` (Shift+k) — matches "Kickstart" but is awkward and easy to slip into `k`.

### 3. Strict readiness guardrail (`installed and loaded and not disabled`)
- **Choice:** Both the TUI pre-check (before showing the prompt) and `kickstart_job()` require `job.installed and job.loaded and not job.disabled`. Otherwise, no `launchctl` command is executed and the user sees a status notice (`Cannot kickstart <label> (<status_badge>): enable and save first.`).
- **Rationale:** Avoids silently mutating `launchd` state or bypassing `Save`/`Cancel`. If a user just checked a disabled job in the TUI without saving, `job.loaded` is still `False`, so the guardrail naturally prompts them to save first.

### 4. Plain `launchctl kickstart` (no `-k`)
- **Choice:** Run `["launchctl", "kickstart", f"{domain}/{job.label}"]` without `-k`.
- **Rationale:** Never kills an in-progress nightly run. If `launchctl` returns non-zero, surface `_cmd_error(proc, "kickstart failed")` in the TUI status line.

### 5. Testable `kickstart_job()` helper and TUI state preservation
- **Choice:** Add `kickstart_job(job: NightlyJob, domain: str | None = None, run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> ApplyResult` and pass an optional `kickstart_fn` (defaulting to `kickstart_job`) or call `kickstart_job` from `_run_tui`. On completion, `_run_tui` stays open, sets `status_msg` to `Kickstarted <label>.` or `Kickstart failed for <label>: <detail>`, and leaves `jobs` (including dirty flags) untouched.
- **Rationale:** Matches the existing `run_cmd` injection pattern in `scripts/manage_nightly_jobs.py` so unit tests in `scripts/test_manage_nightly_jobs.py` can verify all branches without touching real `launchd`.

## Risks / Trade-offs

- **Live state drift while TUI is open** → If a job was unloaded externally after discovery, `job.loaded` is stale and `launchctl kickstart` will fail; the non-zero exit is caught and shown cleanly in `status_msg` without crashing.
- **Unsaved disable toggle on a currently loaded job** → If a job is currently loaded and the user unchecked it without saving, `job.loaded` is still `True` and kickstart would still target the live loaded service; the confirmation prompt names the job explicitly so the user can cancel with `N`.
- **Help bar width on narrow terminals** → Adding `r: kickstart` lengthens the footer help string slightly; `_safe_addstr` already truncates safely to terminal width without raising `curses.error`.
