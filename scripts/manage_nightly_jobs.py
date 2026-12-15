"""Interactive TUI manager for tracked nightly LaunchAgents."""

from __future__ import annotations

import curses
import os
import plistlib
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

DISABLED_LINE_RE = re.compile(r'^\s*"([^"]+)"\s*=>\s*(disabled|enabled)\s*$')
WEEKDAYS = {
    0: "Sun",
    1: "Mon",
    2: "Tue",
    3: "Wed",
    4: "Thu",
    5: "Fri",
    6: "Sat",
    7: "Sun",
}


@dataclass
class NightlyJob:
    """Represents a tracked LaunchAgent plist and its live launchd state."""

    label: str
    source_plist: Path
    installed_plist: Path
    schedule: str
    installed: bool
    disabled: bool
    loaded: bool
    initial: bool
    desired: bool
    status_badge: str


@dataclass
class ApplyResult:
    """Outcome of applying a single job's state change."""

    label: str
    action: str
    ok: bool
    detail: str = ""


def get_domain() -> str:
    """Return the current user's launchd GUI domain."""
    return f"gui/{os.getuid()}"


def get_launch_agents_dir() -> Path:
    """Return the user's ~/Library/LaunchAgents directory."""
    return Path.home() / "Library" / "LaunchAgents"


def _format_interval(interval: dict) -> str:
    hour = interval.get("Hour")
    minute = interval.get("Minute")
    if isinstance(hour, int) and isinstance(minute, int):
        time_str = f"{hour:02d}:{minute:02d}"
    elif isinstance(hour, int):
        time_str = f"{hour:02d}:00"
    elif isinstance(minute, int):
        time_str = f"*:{minute:02d}"
    else:
        time_str = "periodic"

    parts: list[str] = []
    weekday = interval.get("Weekday")
    if isinstance(weekday, int) and weekday in WEEKDAYS:
        parts.append(WEEKDAYS[weekday])
    day = interval.get("Day")
    if isinstance(day, int):
        parts.append(f"day {day}")
    parts.append(time_str)
    return " ".join(parts)


def format_schedule(plist_data: dict) -> str:
    """Format StartCalendarInterval and TZ from a parsed LaunchAgent plist."""
    raw_interval = plist_data.get("StartCalendarInterval")
    if isinstance(raw_interval, dict):
        schedule_text = _format_interval(raw_interval)
    elif isinstance(raw_interval, list):
        formatted = [_format_interval(item) for item in raw_interval if isinstance(item, dict)]
        schedule_text = ", ".join(formatted) if formatted else "unscheduled"
    else:
        schedule_text = "unscheduled"

    env = plist_data.get("EnvironmentVariables")
    tz = env.get("TZ") if isinstance(env, dict) else None
    if isinstance(tz, str) and tz.strip() and schedule_text != "unscheduled":
        return f"{schedule_text} {tz.strip()}"
    return schedule_text


def parse_disabled_map(output: str) -> dict[str, bool]:
    """Parse `launchctl print-disabled` output into a {label: is_disabled} map."""
    result: dict[str, bool] = {}
    for line in output.splitlines():
        match = DISABLED_LINE_RE.match(line)
        if match:
            label, state = match.groups()
            result[label] = state == "disabled"
    return result


def query_disabled_map(
    domain: str,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> dict[str, bool]:
    """Query launchd for disabled job overrides in the given domain."""
    proc = run_cmd(
        ["launchctl", "print-disabled", domain],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {}
    return parse_disabled_map(proc.stdout or "")


def is_job_loaded(
    label: str,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> bool:
    """Return True when launchd reports the job label as loaded."""
    proc = run_cmd(
        ["launchctl", "list", label],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def derive_state(installed: bool, disabled: bool, loaded: bool) -> tuple[bool, str]:
    """Derive initial checkbox state and human-readable status badge."""
    if not installed:
        return False, "not installed"
    if disabled and loaded:
        return False, "disabled, loaded"
    if disabled:
        return False, "disabled"
    if loaded:
        return True, "loaded"
    return False, "unloaded"


def discover_jobs(
    launchd_dir: Path,
    launch_agents_dir: Path | None = None,
    domain: str | None = None,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> tuple[list[NightlyJob], list[str]]:
    """Discover all valid .plist files in launchd_dir and inspect their live state."""
    if launch_agents_dir is None:
        launch_agents_dir = get_launch_agents_dir()
    if domain is None:
        domain = get_domain()

    plist_files = sorted(launchd_dir.glob("*.plist")) if launchd_dir.is_dir() else []
    if not plist_files:
        return [], []

    disabled_map = query_disabled_map(domain, run_cmd=run_cmd)
    jobs: list[NightlyJob] = []
    warnings: list[str] = []

    for plist_path in plist_files:
        try:
            with plist_path.open("rb") as fh:
                data = plistlib.load(fh)
        except (plistlib.InvalidFileException, OSError, ValueError) as exc:
            warnings.append(f"Skipped malformed plist {plist_path.name}: {exc}")
            continue

        if not isinstance(data, dict):
            warnings.append(f"Skipped {plist_path.name}: root plist object is not a dict")
            continue

        label = data.get("Label")
        if not isinstance(label, str) or not label.strip():
            warnings.append(f"Skipped {plist_path.name}: missing string Label")
            continue

        label = label.strip()
        installed_plist = launch_agents_dir / f"{label}.plist"
        installed = installed_plist.exists()
        disabled = disabled_map.get(label, False)
        loaded = is_job_loaded(label, run_cmd=run_cmd)
        initial, badge = derive_state(installed=installed, disabled=disabled, loaded=loaded)

        jobs.append(
            NightlyJob(
                label=label,
                source_plist=plist_path,
                installed_plist=installed_plist,
                schedule=format_schedule(data),
                installed=installed,
                disabled=disabled,
                loaded=loaded,
                initial=initial,
                desired=initial,
                status_badge=badge,
            )
        )

    jobs.sort(key=lambda job: job.label)
    return jobs, warnings


def _cmd_error(proc: subprocess.CompletedProcess, fallback: str) -> str:
    msg = (proc.stderr or proc.stdout or "").strip()
    return msg if msg else f"{fallback} (exit {proc.returncode})"


def _enable_job(
    job: NightlyJob,
    domain: str,
    run_cmd: Callable[..., subprocess.CompletedProcess],
) -> ApplyResult:
    installed_now = False
    if not job.installed_plist.exists():
        lint_proc = run_cmd(
            ["plutil", "-lint", str(job.source_plist)],
            capture_output=True,
            text=True,
            check=False,
        )
        if lint_proc.returncode != 0:
            return ApplyResult(
                label=job.label,
                action="error",
                ok=False,
                detail=f"plutil -lint failed: {_cmd_error(lint_proc, 'invalid plist')}",
            )
        job.installed_plist.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(job.source_plist, job.installed_plist)
        os.chmod(job.installed_plist, 0o600)
        installed_now = True

    enable_proc = run_cmd(
        ["launchctl", "enable", f"{domain}/{job.label}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if enable_proc.returncode != 0:
        return ApplyResult(
            label=job.label,
            action="error",
            ok=False,
            detail=f"launchctl enable failed: {_cmd_error(enable_proc, 'enable failed')}",
        )

    if not is_job_loaded(job.label, run_cmd=run_cmd):
        boot_proc = run_cmd(
            ["launchctl", "bootstrap", domain, str(job.installed_plist)],
            capture_output=True,
            text=True,
            check=False,
        )
        if boot_proc.returncode != 0:
            return ApplyResult(
                label=job.label,
                action="error",
                ok=False,
                detail=f"launchctl bootstrap failed: {_cmd_error(boot_proc, 'bootstrap failed')}",
            )

    action = "installed & enabled" if installed_now else "enabled"
    return ApplyResult(label=job.label, action=action, ok=True)


def _disable_job(
    job: NightlyJob,
    domain: str,
    run_cmd: Callable[..., subprocess.CompletedProcess],
) -> ApplyResult:
    disable_proc = run_cmd(
        ["launchctl", "disable", f"{domain}/{job.label}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if disable_proc.returncode != 0:
        return ApplyResult(
            label=job.label,
            action="error",
            ok=False,
            detail=f"launchctl disable failed: {_cmd_error(disable_proc, 'disable failed')}",
        )

    if is_job_loaded(job.label, run_cmd=run_cmd):
        bootout_proc = run_cmd(
            ["launchctl", "bootout", f"{domain}/{job.label}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if bootout_proc.returncode != 0:
            return ApplyResult(
                label=job.label,
                action="error",
                ok=False,
                detail=f"launchctl bootout failed: {_cmd_error(bootout_proc, 'bootout failed')}",
            )

    return ApplyResult(label=job.label, action="disabled", ok=True)


def apply_changes(
    jobs: list[NightlyJob],
    domain: str | None = None,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> list[ApplyResult]:
    """Apply launchctl changes only for jobs whose desired state differs from initial."""
    if domain is None:
        domain = get_domain()

    results: list[ApplyResult] = []
    for job in jobs:
        if job.desired == job.initial:
            continue
        if job.desired:
            results.append(_enable_job(job, domain=domain, run_cmd=run_cmd))
        else:
            results.append(_disable_job(job, domain=domain, run_cmd=run_cmd))
    return results


def format_summary(results: list[ApplyResult]) -> str:
    """Format a human-readable summary of applied job changes."""
    if not results:
        return "No changes made."
    lines = ["Nightly LaunchAgent changes:"]
    for res in results:
        if res.ok:
            lines.append(f"  [OK]  {res.label}: {res.action}")
        else:
            lines.append(f"  [ERR] {res.label}: {res.detail}")
    return "\n".join(lines)


def _safe_addstr(stdscr: curses.window, y: int, x: int, text: str, attr: int = 0) -> None:
    max_y, max_x = stdscr.getmaxyx()
    if y < 0 or y >= max_y or x < 0 or x >= max_x:
        return
    avail = max_x - x - 1 if y == max_y - 1 else max_x - x
    if avail <= 0:
        return
    try:
        stdscr.addnstr(y, x, text, avail, attr)
    except curses.error:
        pass


def _run_tui(stdscr: curses.window, jobs: list[NightlyJob], warnings: list[str]) -> bool:
    """Render the interactive TUI and return True if the user chose Save, False for Cancel."""
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    stdscr.keypad(True)
    if curses.has_colors():
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_GREEN, -1)
        curses.init_pair(2, curses.COLOR_YELLOW, -1)
        curses.init_pair(3, curses.COLOR_CYAN, -1)

    focus_area = "jobs"  # "jobs" or "actions"
    job_idx = 0
    action_idx = 0  # 0 = Save, 1 = Cancel
    scroll_offset = 0

    while True:
        stdscr.erase()
        max_y, max_x = stdscr.getmaxyx()

        _safe_addstr(stdscr, 0, 0, "Manage Nightly LaunchAgents (scripts/launchd)", curses.A_BOLD)
        _safe_addstr(stdscr, 1, 0, "-" * max(0, min(max_x - 1, 72)))

        footer_lines = 4 + (1 if warnings else 0)
        list_top = 3
        list_height = max(1, max_y - list_top - footer_lines)

        if job_idx < scroll_offset:
            scroll_offset = job_idx
        elif job_idx >= scroll_offset + list_height:
            scroll_offset = job_idx - list_height + 1

        label_width = max((len(j.label) for j in jobs), default=20)
        sched_width = max((len(j.schedule) for j in jobs), default=10)

        for row_offset in range(min(list_height, len(jobs) - scroll_offset)):
            idx = scroll_offset + row_offset
            job = jobs[idx]
            y = list_top + row_offset
            is_focused = focus_area == "jobs" and idx == job_idx
            pointer = ">" if is_focused else " "
            check = "[x]" if job.desired else "[ ]"
            dirty = "*" if job.desired != job.initial else " "
            line = (
                f" {pointer} {check}{dirty} "
                f"{job.label:<{label_width}}   "
                f"{job.schedule:<{sched_width}}   "
                f"({job.status_badge})"
            )
            attr = curses.A_REVERSE if is_focused else curses.A_NORMAL
            if not is_focused and curses.has_colors():
                if job.desired != job.initial:
                    attr = curses.color_pair(3)
                elif job.desired:
                    attr = curses.color_pair(1)
            _safe_addstr(stdscr, y, 0, line, attr)

        warn_y = max_y - footer_lines
        if warnings:
            _safe_addstr(
                stdscr,
                warn_y,
                1,
                f"Warning: {warnings[0]}",
                curses.color_pair(2) if curses.has_colors() else curses.A_DIM,
            )

        help_y = max_y - 3
        _safe_addstr(
            stdscr,
            help_y,
            1,
            "Space/Enter: toggle   Up/Down: move   Tab: Save/Cancel   s: Save   q/Esc: Cancel",
            curses.A_DIM,
        )

        btn_y = max_y - 1
        save_attr = curses.A_REVERSE | curses.A_BOLD if (focus_area == "actions" and action_idx == 0) else curses.A_BOLD
        cancel_attr = curses.A_REVERSE | curses.A_BOLD if (focus_area == "actions" and action_idx == 1) else curses.A_NORMAL
        _safe_addstr(stdscr, btn_y, 2, "[ Save ]", save_attr)
        _safe_addstr(stdscr, btn_y, 14, "[ Cancel ]", cancel_attr)

        stdscr.refresh()
        ch = stdscr.getch()

        if ch in (ord("q"), ord("Q"), 27):  # q or Esc
            return False
        if ch in (ord("s"), ord("S")):
            return True
        if ch == curses.KEY_RESIZE:
            continue

        if ch in (curses.KEY_UP, ord("k")):
            if focus_area == "actions":
                focus_area = "jobs"
                job_idx = len(jobs) - 1
            elif job_idx > 0:
                job_idx -= 1
        elif ch in (curses.KEY_DOWN, ord("j")):
            if focus_area == "jobs":
                if job_idx < len(jobs) - 1:
                    job_idx += 1
                else:
                    focus_area = "actions"
        elif ch == ord("\t"):
            if focus_area == "jobs":
                focus_area = "actions"
                action_idx = 0
            elif action_idx == 0:
                action_idx = 1
            else:
                focus_area = "jobs"
        elif ch in (curses.KEY_LEFT, ord("h")):
            if focus_area == "actions":
                action_idx = 0
        elif ch in (curses.KEY_RIGHT, ord("l")):
            if focus_area == "actions":
                action_idx = 1
        elif ch == ord(" "):
            if focus_area == "jobs":
                jobs[job_idx].desired = not jobs[job_idx].desired
            else:
                return action_idx == 0
        elif ch in (ord("\n"), ord("\r"), curses.KEY_ENTER):
            if focus_area == "jobs":
                jobs[job_idx].desired = not jobs[job_idx].desired
            else:
                return action_idx == 0


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for managing nightly LaunchAgent jobs."""
    _ = argv
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print(
            "Error: manage_nightly_jobs requires an interactive terminal (TTY).",
            file=sys.stderr,
        )
        return 1

    launchd_dir = Path(__file__).resolve().parent / "launchd"
    jobs, warnings = discover_jobs(launchd_dir=launchd_dir)
    if not jobs:
        for warning in warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        print(f"No nightly plists found in {launchd_dir}.")
        return 0

    try:
        should_save = curses.wrapper(_run_tui, jobs, warnings)
    except KeyboardInterrupt:
        print("Cancelled.")
        return 0

    for warning in warnings:
        print(f"Warning: {warning}", file=sys.stderr)

    if not should_save:
        print("Cancelled. No changes made.")
        return 0

    results = apply_changes(jobs)
    print(format_summary(results))
    return 1 if any(not r.ok for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
