"""Interactive TUI manager for tracked nightly LaunchAgents."""

from __future__ import annotations

import curses
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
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
    initial_time: tuple[int, int] | None = None
    desired_time: tuple[int, int] | None = None
    editable_schedule: bool = False
    schedule_tz: str | None = None
    schedule_weekday: int | None = None
    schedule_day: int | None = None
    base_sort_key: tuple[int, int, int, str] | None = None

    @property
    def is_dirty(self) -> bool:
        """Return True when enabled state or scheduled time has unsaved changes."""
        return self.desired != self.initial or self.desired_time != self.initial_time

    @property
    def sort_key(self) -> tuple[int, int, int, str]:
        """Return chronological sort key (priority, hour, minute, label)."""
        if self.desired_time is not None:
            return (0, self.desired_time[0], self.desired_time[1], self.label)
        if self.base_sort_key is not None:
            return self.base_sort_key
        return (2, 0, 0, self.label)

    def set_desired_time(self, new_time: tuple[int, int]) -> None:
        """Update desired_time and re-render the human-readable schedule string."""
        self.desired_time = new_time
        interval: dict[str, int] = {"Hour": new_time[0], "Minute": new_time[1]}
        if self.schedule_weekday is not None:
            interval["Weekday"] = self.schedule_weekday
        if self.schedule_day is not None:
            interval["Day"] = self.schedule_day
        schedule_text = _format_interval(interval)
        if self.schedule_tz:
            self.schedule = f"{schedule_text} {self.schedule_tz}"
        else:
            self.schedule = schedule_text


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


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _interval_sort_key(interval: dict, label: str) -> tuple[int, int, int, str]:
    hour = interval.get("Hour")
    minute = interval.get("Minute")
    if _is_int(hour):
        m = minute if _is_int(minute) else 0
        return (0, int(hour), int(m), label)
    if _is_int(minute):
        return (1, 0, int(minute), label)
    return (2, 0, 0, label)


def schedule_sort_key(plist_data: dict, label: str) -> tuple[int, int, int, str]:
    """Compute a deterministic chronological sort key for a LaunchAgent plist."""
    raw_interval = plist_data.get("StartCalendarInterval")
    if isinstance(raw_interval, dict):
        return _interval_sort_key(raw_interval, label)
    if isinstance(raw_interval, list):
        keys = [_interval_sort_key(item, label) for item in raw_interval if isinstance(item, dict)]
        if keys:
            return min(keys)
    return (2, 0, 0, label)


def extract_schedule_metadata(
    plist_data: dict,
) -> tuple[tuple[int, int] | None, bool, str | None, int | None, int | None]:
    """Extract editable (Hour, Minute) and preserved metadata from a parsed plist."""
    env = plist_data.get("EnvironmentVariables")
    raw_tz = env.get("TZ") if isinstance(env, dict) else None
    tz = raw_tz.strip() if isinstance(raw_tz, str) and raw_tz.strip() else None

    raw_interval = plist_data.get("StartCalendarInterval")
    if isinstance(raw_interval, dict) and _is_int(raw_interval.get("Hour")):
        hour = int(raw_interval["Hour"])
        raw_min = raw_interval.get("Minute")
        minute = int(raw_min) if _is_int(raw_min) else 0
        raw_weekday = raw_interval.get("Weekday")
        weekday = int(raw_weekday) if _is_int(raw_weekday) else None
        raw_day = raw_interval.get("Day")
        day = int(raw_day) if _is_int(raw_day) else None
        return (hour, minute), True, tz, weekday, day

    return None, False, tz, None, None


def format_time_digits(digits: str) -> str:
    """Format up to 4 raw digits as HH:MM, auto-inserting ':' after 2 digits."""
    if len(digits) < 2:
        return digits
    return f"{digits[:2]}:{digits[2:]}"


def append_time_digit(digits: str, ch: str) -> str:
    """Append a single ASCII digit (0-9) up to 4 digits; ignore non-digits."""
    if len(ch) == 1 and "0" <= ch <= "9" and len(digits) < 4:
        return digits + ch
    return digits


def backspace_time_digits(digits: str) -> str:
    """Remove the last digit from the raw HH:MM digit buffer."""
    return digits[:-1]


def parse_time_digits(digits: str) -> tuple[int, int] | None:
    """Parse a 4-digit HHMM string into (hour, minute) if valid 24-hour time."""
    if len(digits) != 4 or not digits.isdigit():
        return None
    hour = int(digits[:2])
    minute = int(digits[2:])
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return (hour, minute)
    return None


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
        initial_time, editable_schedule, tz, weekday, day = extract_schedule_metadata(data)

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
                initial_time=initial_time,
                desired_time=initial_time,
                editable_schedule=editable_schedule,
                schedule_tz=tz,
                schedule_weekday=weekday,
                schedule_day=day,
                base_sort_key=schedule_sort_key(data, label),
            )
        )

    jobs.sort(key=lambda job: job.sort_key)
    return jobs, warnings


def _cmd_error(proc: subprocess.CompletedProcess, fallback: str) -> str:
    msg = (proc.stderr or proc.stdout or "").strip()
    return msg if msg else f"{fallback} (exit {proc.returncode})"


def _tabs_to_4spaces(xml_text: str) -> str:
    """Convert leading tab indentation in plistlib XML output to 4 spaces."""
    lines: list[str] = []
    for line in xml_text.splitlines(keepends=True):
        stripped = line.lstrip("\t")
        tabs = len(line) - len(stripped)
        lines.append(("    " * tabs) + stripped)
    return "".join(lines)


def update_plist_schedule(
    source_plist: Path,
    new_time: tuple[int, int],
    label: str,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> ApplyResult | None:
    """Atomically update StartCalendarInterval Hour/Minute in source_plist after plutil -lint."""
    try:
        with source_plist.open("rb") as fh:
            data = plistlib.load(fh)
    except (plistlib.InvalidFileException, OSError, ValueError) as exc:
        return ApplyResult(
            label=label,
            action="error",
            ok=False,
            detail=f"Failed to read {source_plist.name}: {exc}",
        )

    if not isinstance(data, dict) or not isinstance(data.get("StartCalendarInterval"), dict):
        return ApplyResult(
            label=label,
            action="error",
            ok=False,
            detail=f"{source_plist.name} does not have a single StartCalendarInterval dict",
        )

    data["StartCalendarInterval"]["Hour"] = new_time[0]
    data["StartCalendarInterval"]["Minute"] = new_time[1]

    xml_text = _tabs_to_4spaces(plistlib.dumps(data, fmt=plistlib.FMT_XML, sort_keys=False).decode("utf-8"))
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=source_plist.parent,
            prefix=f".{source_plist.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_fh:
            tmp_fh.write(xml_text)
            tmp_path = Path(tmp_fh.name)

        lint_proc = run_cmd(
            ["plutil", "-lint", str(tmp_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if lint_proc.returncode != 0:
            return ApplyResult(
                label=label,
                action="error",
                ok=False,
                detail=f"plutil -lint failed: {_cmd_error(lint_proc, 'invalid plist')}",
            )

        os.replace(tmp_path, source_plist)
        tmp_path = None
        return None
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


def _sync_installed_plist(job: NightlyJob) -> None:
    job.installed_plist.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(job.source_plist, job.installed_plist)
    os.chmod(job.installed_plist, 0o600)


def _reload_loaded_job(
    job: NightlyJob,
    domain: str,
    run_cmd: Callable[..., subprocess.CompletedProcess],
) -> ApplyResult | None:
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
    return None


def _enable_job(
    job: NightlyJob,
    domain: str,
    run_cmd: Callable[..., subprocess.CompletedProcess],
    force_reload: bool = False,
    installed_before: bool | None = None,
) -> ApplyResult:
    if installed_before is None:
        installed_before = job.installed_plist.exists()

    installed_now = not installed_before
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
        _sync_installed_plist(job)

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

    if is_job_loaded(job.label, run_cmd=run_cmd):
        if force_reload:
            reload_err = _reload_loaded_job(job, domain=domain, run_cmd=run_cmd)
            if reload_err is not None:
                return reload_err
    else:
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


def kickstart_job(
    job: NightlyJob,
    domain: str | None = None,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> ApplyResult:
    """Trigger an immediate launchctl kickstart for a loaded, enabled job (without -k)."""
    if not (job.installed and job.loaded and not job.disabled):
        return ApplyResult(
            label=job.label,
            action="refused",
            ok=False,
            detail=f"Cannot kickstart {job.label} ({job.status_badge}): enable and save first.",
        )

    if domain is None:
        domain = get_domain()

    proc = run_cmd(
        ["launchctl", "kickstart", f"{domain}/{job.label}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return ApplyResult(
            label=job.label,
            action="error",
            ok=False,
            detail=f"launchctl kickstart failed: {_cmd_error(proc, 'kickstart failed')}",
        )

    return ApplyResult(label=job.label, action="kickstarted", ok=True)


def apply_changes(
    jobs: list[NightlyJob],
    domain: str | None = None,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> list[ApplyResult]:
    """Apply plist schedule updates and launchctl state changes for modified jobs."""
    if domain is None:
        domain = get_domain()

    results: list[ApplyResult] = []
    for job in jobs:
        time_changed = job.desired_time != job.initial_time and job.desired_time is not None
        state_changed = job.desired != job.initial
        if not time_changed and not state_changed:
            continue

        installed_before = job.installed_plist.exists()
        time_str = f"{job.desired_time[0]:02d}:{job.desired_time[1]:02d}" if time_changed else ""

        if time_changed:
            assert job.desired_time is not None
            update_err = update_plist_schedule(
                job.source_plist,
                job.desired_time,
                label=job.label,
                run_cmd=run_cmd,
            )
            if update_err is not None:
                results.append(update_err)
                continue
            if installed_before or job.desired:
                _sync_installed_plist(job)

        if state_changed:
            if job.desired:
                res = _enable_job(
                    job,
                    domain=domain,
                    run_cmd=run_cmd,
                    force_reload=time_changed,
                    installed_before=installed_before,
                )
            else:
                res = _disable_job(job, domain=domain, run_cmd=run_cmd)
            if not res.ok:
                results.append(res)
                continue
            action = f"{res.action} & rescheduled to {time_str}" if time_changed else res.action
            results.append(ApplyResult(label=job.label, action=action, ok=True))
        else:
            if job.desired:
                if is_job_loaded(job.label, run_cmd=run_cmd):
                    reload_err = _reload_loaded_job(job, domain=domain, run_cmd=run_cmd)
                    if reload_err is not None:
                        results.append(reload_err)
                        continue
                else:
                    boot_proc = run_cmd(
                        ["launchctl", "bootstrap", domain, str(job.installed_plist)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if boot_proc.returncode != 0:
                        results.append(
                            ApplyResult(
                                label=job.label,
                                action="error",
                                ok=False,
                                detail=f"launchctl bootstrap failed: {_cmd_error(boot_proc, 'bootstrap failed')}",
                            )
                        )
                        continue
            results.append(ApplyResult(label=job.label, action=f"rescheduled to {time_str}", ok=True))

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


def resort_jobs_preserving_focus(jobs: list[NightlyJob], focused_label: str) -> int:
    """Sort jobs chronologically in-place and return the new index of focused_label."""
    jobs.sort(key=lambda job: job.sort_key)
    for idx, job in enumerate(jobs):
        if job.label == focused_label:
            return idx
    return 0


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


def _run_tui(
    stdscr: curses.window,
    jobs: list[NightlyJob],
    warnings: list[str],
    kickstart_fn: Callable[[NightlyJob], ApplyResult] = kickstart_job,
) -> bool:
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
    status_msg = ""
    editing_time = False
    time_digits = ""
    edit_error = ""
    confirming_kickstart = False

    while True:
        stdscr.erase()
        max_y, max_x = stdscr.getmaxyx()

        _safe_addstr(stdscr, 0, 0, "Manage Nightly LaunchAgents (scripts/launchd)", curses.A_BOLD)
        _safe_addstr(stdscr, 1, 0, "-" * max(0, min(max_x - 1, 72)))

        has_notice = bool(status_msg or warnings)
        footer_lines = 4 + (1 if has_notice else 0)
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
            dirty = "*" if job.is_dirty else " "
            line = (
                f" {pointer} {check}{dirty} "
                f"{job.label:<{label_width}}   "
                f"{job.schedule:<{sched_width}}   "
                f"({job.status_badge})"
            )
            attr = curses.A_REVERSE if is_focused else curses.A_NORMAL
            if not is_focused and curses.has_colors():
                if job.is_dirty:
                    attr = curses.color_pair(3)
                elif job.desired:
                    attr = curses.color_pair(1)
            _safe_addstr(stdscr, y, 0, line, attr)

        warn_y = max_y - footer_lines
        if status_msg:
            _safe_addstr(
                stdscr,
                warn_y,
                1,
                status_msg,
                curses.color_pair(2) if curses.has_colors() else curses.A_DIM,
            )
        elif warnings:
            _safe_addstr(
                stdscr,
                warn_y,
                1,
                f"Warning: {warnings[0]}",
                curses.color_pair(2) if curses.has_colors() else curses.A_DIM,
            )

        help_y = max_y - 3
        if editing_time:
            focused_job = jobs[job_idx]
            cur_time = (
                f"{focused_job.desired_time[0]:02d}:{focused_job.desired_time[1]:02d}"
                if focused_job.desired_time is not None
                else "unscheduled"
            )
            formatted_input = format_time_digits(time_digits)
            prompt = f"New time for {focused_job.label} (current {cur_time}, 24h HH:MM): {formatted_input}"
            _safe_addstr(stdscr, help_y, 1, prompt, curses.A_BOLD)
            sub_y = max_y - 2
            if edit_error:
                _safe_addstr(
                    stdscr,
                    sub_y,
                    1,
                    edit_error,
                    curses.color_pair(2) if curses.has_colors() else curses.A_BOLD,
                )
            else:
                _safe_addstr(
                    stdscr,
                    sub_y,
                    1,
                    "Digits 0-9 only (auto ':')   Backspace: delete   Enter: confirm   Esc: cancel",
                    curses.A_DIM,
                )
            cursor_x = min(max_x - 1, 1 + len(prompt))
            if 0 <= help_y < max_y and 0 <= cursor_x < max_x:
                try:
                    stdscr.move(help_y, cursor_x)
                except curses.error:
                    pass
        elif confirming_kickstart:
            focused_job = jobs[job_idx]
            _safe_addstr(
                stdscr,
                help_y,
                1,
                f"Kickstart {focused_job.label} now? [y/N]",
                curses.A_BOLD,
            )
            _safe_addstr(
                stdscr,
                max_y - 2,
                1,
                "y: confirm kickstart   any other key: cancel",
                curses.A_DIM,
            )
        else:
            _safe_addstr(
                stdscr,
                help_y,
                1,
                "Space/Enter: toggle   t/e: edit time   r: kickstart   Up/Down: move   Tab: Save/Cancel   s: Save   q/Esc: Cancel",
                curses.A_DIM,
            )

        btn_y = max_y - 1
        save_attr = curses.A_REVERSE | curses.A_BOLD if (focus_area == "actions" and action_idx == 0) else curses.A_BOLD
        cancel_attr = curses.A_REVERSE | curses.A_BOLD if (focus_area == "actions" and action_idx == 1) else curses.A_NORMAL
        _safe_addstr(stdscr, btn_y, 2, "[ Save ]", save_attr)
        _safe_addstr(stdscr, btn_y, 14, "[ Cancel ]", cancel_attr)

        stdscr.refresh()
        ch = stdscr.getch()

        if ch == curses.KEY_RESIZE:
            continue

        if editing_time:
            if ch == 27:  # Esc
                editing_time = False
                time_digits = ""
                edit_error = ""
                try:
                    curses.curs_set(0)
                except curses.error:
                    pass
            elif ch in (curses.KEY_BACKSPACE, 127, 8):
                time_digits = backspace_time_digits(time_digits)
                edit_error = ""
            elif ch in (ord("\n"), ord("\r"), curses.KEY_ENTER):
                parsed = parse_time_digits(time_digits)
                if parsed is None:
                    edit_error = "Enter 4 digits for a valid 24h time (00:00 - 23:59)."
                else:
                    edited_job = jobs[job_idx]
                    edited_job.set_desired_time(parsed)
                    job_idx = resort_jobs_preserving_focus(jobs, edited_job.label)
                    editing_time = False
                    time_digits = ""
                    edit_error = ""
                    try:
                        curses.curs_set(0)
                    except curses.error:
                        pass
            elif ord("0") <= ch <= ord("9"):
                time_digits = append_time_digit(time_digits, chr(ch))
                edit_error = ""
            continue

        if confirming_kickstart:
            confirming_kickstart = False
            focused_job = jobs[job_idx]
            if ch in (ord("y"), ord("Y")):
                res = kickstart_fn(focused_job)
                if res.ok:
                    status_msg = f"Kickstarted {res.label}."
                elif res.action == "error":
                    status_msg = f"Kickstart failed for {res.label}: {res.detail}"
                else:
                    status_msg = res.detail
            else:
                status_msg = f"Kickstart cancelled for {focused_job.label}."
            continue

        status_msg = ""
        if ch in (ord("q"), ord("Q"), 27):  # q or Esc
            return False
        if ch in (ord("s"), ord("S")):
            return True
        if ch in (ord("r"), ord("R")):
            if focus_area == "jobs":
                focused_job = jobs[job_idx]
                if not (focused_job.installed and focused_job.loaded and not focused_job.disabled):
                    status_msg = (
                        f"Cannot kickstart {focused_job.label} ({focused_job.status_badge}): "
                        "enable and save first."
                    )
                else:
                    confirming_kickstart = True
        elif ch in (ord("t"), ord("T"), ord("e"), ord("E")):
            if focus_area == "jobs":
                focused_job = jobs[job_idx]
                if not focused_job.editable_schedule:
                    status_msg = f"Cannot edit schedule inline for {focused_job.label} (requires single StartCalendarInterval)."
                else:
                    editing_time = True
                    time_digits = ""
                    edit_error = ""
                    try:
                        curses.curs_set(1)
                    except curses.error:
                        pass
        elif ch in (curses.KEY_UP, ord("k")):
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
