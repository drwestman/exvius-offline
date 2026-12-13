"""SOLID/CQRS nightly Bolt log rotation module and CLI.

Provides a strict read-only query path (`LogRotationPlanner` / `plan`) and a
mutating command path (`LogRotationExecutor` / `apply`) for rolling over
previous-day `run.log` and `error.log` files into plain dated archives and
pruning expired archives beyond the configured retention window.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Protocol, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_MANAGED_STEMS: tuple[str, ...] = ("run", "error")
DEFAULT_TIMEZONE: str = "America/New_York"
DEFAULT_RETENTION_DAYS: int = 14
DEFAULT_DIR_MODE: int = 0o700
DEFAULT_FILE_MODE: int = 0o600


class LogRotationError(Exception):
    """Base exception for log rotation failures."""


class SymlinkDetectedError(LogRotationError):
    """Raised when a symlink is encountered in a managed log path."""


class PathContainmentError(LogRotationError):
    """Raised when a path escapes the configured log directory."""


@dataclass(frozen=True)
class RotationPolicy:
    """Immutable configuration governing log rollover and retention."""

    log_dir: Path
    managed_stems: tuple[str, ...] = DEFAULT_MANAGED_STEMS
    timezone_name: str = DEFAULT_TIMEZONE
    retention_days: int = DEFAULT_RETENTION_DAYS
    dir_mode: int = DEFAULT_DIR_MODE
    file_mode: int = DEFAULT_FILE_MODE

    def __post_init__(self) -> None:
        if self.retention_days < 0:
            raise ValueError("retention_days must be non-negative")
        if not self.managed_stems:
            raise ValueError("managed_stems must not be empty")
        for stem in self.managed_stems:
            if not stem or "/" in stem or "\\" in stem or "." in stem:
                raise ValueError(f"Invalid managed log stem: {stem!r}")
        try:
            ZoneInfo(self.timezone_name)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unknown timezone: {self.timezone_name!r}") from exc


@dataclass(frozen=True)
class LogEntry:
    """Immutable snapshot of a directory entry inside the log directory."""

    name: str
    size: int
    mtime: float
    is_symlink: bool
    is_file: bool
    is_dir: bool


@dataclass(frozen=True)
class PlannedRotation:
    """A single active log file scheduled to be rolled over."""

    source_name: str
    target_name: str
    log_date: date
    size: int

    def to_dict(self) -> dict[str, object]:
        return {
            "source_name": self.source_name,
            "target_name": self.target_name,
            "log_date": self.log_date.isoformat(),
            "size": self.size,
        }


@dataclass(frozen=True)
class PlannedDeletion:
    """An expired dated archive scheduled to be deleted."""

    name: str
    archive_date: date
    size: int

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "archive_date": self.archive_date.isoformat(),
            "size": self.size,
        }


@dataclass(frozen=True)
class SkippedLog:
    """A managed log or archive that requires no action."""

    name: str
    reason: str

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class RotationPlan:
    """Read-only query output describing exact rollover and pruning actions."""

    log_dir: Path
    current_date: date
    timezone_name: str
    retention_days: int
    directory_exists: bool
    rotations: tuple[PlannedRotation, ...]
    deletions: tuple[PlannedDeletion, ...]
    skipped: tuple[SkippedLog, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "log_dir": str(self.log_dir),
            "current_date": self.current_date.isoformat(),
            "timezone": self.timezone_name,
            "retention_days": self.retention_days,
            "directory_exists": self.directory_exists,
            "rotations": [item.to_dict() for item in self.rotations],
            "deletions": [item.to_dict() for item in self.deletions],
            "skipped": [item.to_dict() for item in self.skipped],
        }


@dataclass(frozen=True)
class RotationResult:
    """Command execution output summarizing applied filesystem mutations."""

    plan: RotationPlan
    rotated_count: int
    deleted_count: int
    applied: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "applied": self.applied,
            "rotated_count": self.rotated_count,
            "deleted_count": self.deleted_count,
            "plan": self.plan.to_dict(),
        }


class Clock(Protocol):
    """Abstraction over wall-clock time."""

    def now(self, tz: ZoneInfo) -> datetime: ...


class LogFileReader(Protocol):
    """Read-only filesystem interface for planning log rotation."""

    def directory_exists(self, log_dir: Path) -> bool: ...

    def is_symlink(self, path: Path) -> bool: ...

    def list_entries(self, log_dir: Path) -> tuple[LogEntry, ...]: ...


class LogFileWriter(Protocol):
    """Mutating filesystem interface for executing a rotation plan."""

    def ensure_directory(self, log_dir: Path, mode: int) -> None: ...

    def rename_entry(
        self,
        log_dir: Path,
        source_name: str,
        target_name: str,
        file_mode: int,
    ) -> None: ...

    def delete_entry(self, log_dir: Path, name: str) -> None: ...


def validate_entry_name(name: str) -> None:
    """Ensure a filename is a single plain entry name with no path traversal."""
    if not name or name in (".", "..") or "/" in name or "\\" in name:
        raise PathContainmentError(f"Unsafe entry name outside log_dir: {name!r}")


def ensure_contained_path(log_dir: Path, name: str) -> Path:
    """Resolve and verify that `log_dir / name` stays directly inside `log_dir`."""
    validate_entry_name(name)
    resolved_dir = log_dir.resolve()
    candidate = (log_dir / name)
    if candidate.parent.resolve() != resolved_dir:
        raise PathContainmentError(
            f"Path {candidate} escapes configured log directory {log_dir}"
        )
    return candidate


def build_archive_pattern(managed_stems: Sequence[str]) -> re.Pattern[str]:
    """Compile a regex matching plain dated archives for the configured stems."""
    escaped = "|".join(re.escape(stem) for stem in managed_stems)
    return re.compile(rf"^({escaped})\.(\d{{4}}-\d{{2}}-\d{{2}})(?:\.(\d+))?\.log$")


def parse_archive_name(
    name: str,
    pattern: re.Pattern[str],
) -> tuple[str, date] | None:
    """Parse `<stem>.YYYY-MM-DD(.N)?.log` into `(stem, archive_date)` if valid."""
    match = pattern.match(name)
    if match is None:
        return None
    stem, raw_date, _suffix = match.groups()
    try:
        parsed_date = date.fromisoformat(raw_date)
    except ValueError:
        return None
    return stem, parsed_date


def choose_archive_name(
    stem: str,
    log_date: date,
    existing_names: set[str],
) -> str:
    """Pick `<stem>.YYYY-MM-DD.log` or the next unused numeric `.N.log` suffix."""
    base_name = f"{stem}.{log_date.isoformat()}.log"
    if base_name not in existing_names:
        existing_names.add(base_name)
        return base_name

    counter = 1
    while True:
        candidate = f"{stem}.{log_date.isoformat()}.{counter}.log"
        if candidate not in existing_names:
            existing_names.add(candidate)
            return candidate
        counter += 1


class LogRotationPlanner:
    """Read-only query service that computes a `RotationPlan` with zero writes."""

    def __init__(
        self,
        policy: RotationPolicy,
        clock: Clock,
        reader: LogFileReader,
    ) -> None:
        self._policy = policy
        self._clock = clock
        self._reader = reader
        self._archive_pattern = build_archive_pattern(policy.managed_stems)

    def plan(self) -> RotationPlan:
        tz = ZoneInfo(self._policy.timezone_name)
        today = self._clock.now(tz).date()
        cutoff_date = today - timedelta(days=self._policy.retention_days)
        log_dir = self._policy.log_dir

        if self._reader.is_symlink(log_dir):
            raise SymlinkDetectedError(
                f"Refusing to operate on symlinked log directory: {log_dir}"
            )

        if not self._reader.directory_exists(log_dir):
            return RotationPlan(
                log_dir=log_dir,
                current_date=today,
                timezone_name=self._policy.timezone_name,
                retention_days=self._policy.retention_days,
                directory_exists=False,
                rotations=(),
                deletions=(),
                skipped=(),
            )

        entries = self._reader.list_entries(log_dir)
        for entry in entries:
            validate_entry_name(entry.name)

        entries_by_name = {entry.name: entry for entry in entries}
        existing_names = set(entries_by_name.keys())

        rotations: list[PlannedRotation] = []
        deletions: list[PlannedDeletion] = []
        skipped: list[SkippedLog] = []

        for stem in self._policy.managed_stems:
            active_name = f"{stem}.log"
            entry = entries_by_name.get(active_name)
            if entry is None:
                skipped.append(SkippedLog(name=active_name, reason="missing"))
                continue
            if entry.is_symlink:
                raise SymlinkDetectedError(
                    f"Refusing to rotate symlinked log file: {active_name}"
                )
            if not entry.is_file:
                raise LogRotationError(
                    f"Managed log path is not a regular file: {active_name}"
                )

            file_date = (
                datetime.fromtimestamp(entry.mtime, tz=timezone.utc)
                .astimezone(tz)
                .date()
            )
            if entry.size == 0:
                skipped.append(SkippedLog(name=active_name, reason="empty"))
            elif file_date >= today:
                skipped.append(SkippedLog(name=active_name, reason="same_day"))
            else:
                target_name = choose_archive_name(stem, file_date, existing_names)
                rotations.append(
                    PlannedRotation(
                        source_name=active_name,
                        target_name=target_name,
                        log_date=file_date,
                        size=entry.size,
                    )
                )

        for entry in sorted(entries, key=lambda item: item.name):
            parsed = parse_archive_name(entry.name, self._archive_pattern)
            if parsed is None:
                continue
            if entry.is_symlink:
                raise SymlinkDetectedError(
                    f"Refusing to delete symlinked archive: {entry.name}"
                )
            if not entry.is_file:
                raise LogRotationError(
                    f"Archive path is not a regular file: {entry.name}"
                )
            _stem, archive_date = parsed
            if archive_date < cutoff_date:
                deletions.append(
                    PlannedDeletion(
                        name=entry.name,
                        archive_date=archive_date,
                        size=entry.size,
                    )
                )
            else:
                skipped.append(
                    SkippedLog(name=entry.name, reason="within_retention")
                )

        return RotationPlan(
            log_dir=log_dir,
            current_date=today,
            timezone_name=self._policy.timezone_name,
            retention_days=self._policy.retention_days,
            directory_exists=True,
            rotations=tuple(sorted(rotations, key=lambda item: item.source_name)),
            deletions=tuple(sorted(deletions, key=lambda item: item.name)),
            skipped=tuple(sorted(skipped, key=lambda item: item.name)),
        )


class LogRotationExecutor:
    """Mutating command service that applies a validated `RotationPlan`."""

    def __init__(
        self,
        policy: RotationPolicy,
        planner: LogRotationPlanner,
        writer: LogFileWriter,
    ) -> None:
        self._policy = policy
        self._planner = planner
        self._writer = writer

    def apply(self) -> RotationResult:
        plan = self._planner.plan()
        self._writer.ensure_directory(self._policy.log_dir, self._policy.dir_mode)

        rotated_count = 0
        for rotation in plan.rotations:
            validate_entry_name(rotation.source_name)
            validate_entry_name(rotation.target_name)
            self._writer.rename_entry(
                self._policy.log_dir,
                rotation.source_name,
                rotation.target_name,
                self._policy.file_mode,
            )
            rotated_count += 1

        deleted_count = 0
        for deletion in plan.deletions:
            validate_entry_name(deletion.name)
            self._writer.delete_entry(self._policy.log_dir, deletion.name)
            deleted_count += 1

        return RotationResult(
            plan=plan,
            rotated_count=rotated_count,
            deleted_count=deleted_count,
            applied=True,
        )


class SystemClock:
    """Wall-clock adapter backed by `datetime.now`."""

    def now(self, tz: ZoneInfo) -> datetime:
        return datetime.now(tz=tz)


class PosixLogFileSystem:
    """POSIX filesystem adapter implementing both `LogFileReader` and `LogFileWriter`."""

    def directory_exists(self, log_dir: Path) -> bool:
        return log_dir.is_dir()

    def is_symlink(self, path: Path) -> bool:
        return path.is_symlink()

    def list_entries(self, log_dir: Path) -> tuple[LogEntry, ...]:
        if log_dir.is_symlink():
            raise SymlinkDetectedError(
                f"Refusing to list symlinked log directory: {log_dir}"
            )
        entries: list[LogEntry] = []
        with os.scandir(log_dir) as scan_iter:
            for item in scan_iter:
                lstat_result = os.lstat(item.path)
                mode = lstat_result.st_mode
                entries.append(
                    LogEntry(
                        name=item.name,
                        size=lstat_result.st_size,
                        mtime=lstat_result.st_mtime,
                        is_symlink=stat.S_ISLNK(mode),
                        is_file=stat.S_ISREG(mode),
                        is_dir=stat.S_ISDIR(mode),
                    )
                )
        return tuple(entries)

    def ensure_directory(self, log_dir: Path, mode: int) -> None:
        if log_dir.is_symlink():
            raise SymlinkDetectedError(
                f"Refusing to create or chmod symlinked log directory: {log_dir}"
            )
        log_dir.mkdir(parents=True, exist_ok=True)
        if log_dir.is_symlink():
            raise SymlinkDetectedError(
                f"Log directory resolved to a symlink: {log_dir}"
            )
        os.chmod(log_dir, mode)

    def rename_entry(
        self,
        log_dir: Path,
        source_name: str,
        target_name: str,
        file_mode: int,
    ) -> None:
        if log_dir.is_symlink():
            raise SymlinkDetectedError(
                f"Refusing to rename inside symlinked directory: {log_dir}"
            )
        source_path = ensure_contained_path(log_dir, source_name)
        target_path = ensure_contained_path(log_dir, target_name)

        if source_path.is_symlink():
            raise SymlinkDetectedError(
                f"Refusing to rename symlinked log file: {source_path}"
            )
        if target_path.is_symlink() or target_path.exists():
            raise LogRotationError(
                f"Target archive path already exists: {target_path}"
            )

        os.replace(source_path, target_path)
        os.chmod(target_path, file_mode)

    def delete_entry(self, log_dir: Path, name: str) -> None:
        if log_dir.is_symlink():
            raise SymlinkDetectedError(
                f"Refusing to delete inside symlinked directory: {log_dir}"
            )
        target_path = ensure_contained_path(log_dir, name)
        if target_path.is_symlink():
            raise SymlinkDetectedError(
                f"Refusing to delete symlinked archive: {target_path}"
            )
        os.unlink(target_path)


def format_plan_text(plan: RotationPlan) -> str:
    """Format a `RotationPlan` as human-readable text."""
    lines = [
        f"Log dir: {plan.log_dir}",
        f"Date ({plan.timezone_name}): {plan.current_date.isoformat()}",
        f"Retention: {plan.retention_days} days",
        f"Directory exists: {plan.directory_exists}",
        f"Planned rotations ({len(plan.rotations)}):",
    ]
    for rot in plan.rotations:
        lines.append(
            f"  RENAME {rot.source_name} -> {rot.target_name} "
            f"(date={rot.log_date.isoformat()}, bytes={rot.size})"
        )
    lines.append(f"Planned deletions ({len(plan.deletions)}):")
    for deletion in plan.deletions:
        lines.append(
            f"  DELETE {deletion.name} "
            f"(date={deletion.archive_date.isoformat()}, bytes={deletion.size})"
        )
    return "\n".join(lines)


def format_result_text(result: RotationResult) -> str:
    """Format a `RotationResult` as human-readable text."""
    return (
        f"{format_plan_text(result.plan)}\n"
        f"Applied: {result.applied} "
        f"(rotated={result.rotated_count}, deleted={result.deleted_count})"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m exvius.nightly_log_rotation",
        description="Plan or apply daily rollover and retention pruning for nightly Bolt logs.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for cmd_name, help_text in (
        ("plan", "Read-only query reporting planned rotations and deletions."),
        ("apply", "Execute planned rotations and deletions."),
    ):
        sub = subparsers.add_parser(cmd_name, help=help_text)
        sub.add_argument(
            "--log-dir",
            required=True,
            type=Path,
            help="Target nightly log directory (e.g. BOLT_LOG_DIR).",
        )
        sub.add_argument(
            "--retention-days",
            type=int,
            default=DEFAULT_RETENTION_DAYS,
            help=f"Number of days to retain dated archives (default: {DEFAULT_RETENTION_DAYS}).",
        )
        sub.add_argument(
            "--tz",
            default=DEFAULT_TIMEZONE,
            help=f"IANA timezone for calendar-day boundaries (default: {DEFAULT_TIMEZONE}).",
        )
        sub.add_argument(
            "--json",
            action="store_true",
            help="Emit structured JSON output.",
        )
        if cmd_name == "apply":
            sub.add_argument(
                "--dry-run",
                action="store_true",
                help="Evaluate and print the rotation plan without modifying disk.",
            )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        policy = RotationPolicy(
            log_dir=args.log_dir,
            timezone_name=args.tz,
            retention_days=args.retention_days,
        )
        clock = SystemClock()
        fs = PosixLogFileSystem()
        planner = LogRotationPlanner(policy=policy, clock=clock, reader=fs)

        if args.command == "plan" or getattr(args, "dry_run", False):
            plan = planner.plan()
            if args.json:
                print(json.dumps(plan.to_dict(), indent=2))
            else:
                print(format_plan_text(plan))
            return 0

        executor = LogRotationExecutor(policy=policy, planner=planner, writer=fs)
        result = executor.apply()
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            print(format_result_text(result))
        return 0
    except (LogRotationError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
