"""Unit and filesystem tests for `exvius.nightly_log_rotation`."""

from __future__ import annotations

from contextlib import redirect_stdout
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from exvius.nightly_log_rotation import (
    LogEntry,
    LogRotationExecutor,
    LogRotationPlanner,
    PathContainmentError,
    PosixLogFileSystem,
    RotationPolicy,
    SymlinkDetectedError,
    main,
)


class FakeClock:
    """Deterministic `Clock` test double."""

    def __init__(self, utc_now: datetime) -> None:
        self._utc_now = utc_now

    def now(self, tz: ZoneInfo) -> datetime:
        return self._utc_now.astimezone(tz)


class ReadOnlyMemoryReader:
    """In-memory `LogFileReader` without any mutating methods (CQRS verification)."""

    def __init__(self, entries: list[LogEntry], dir_exists: bool = True, dir_symlink: bool = False) -> None:
        self._entries = tuple(entries)
        self._dir_exists = dir_exists
        self._dir_symlink = dir_symlink

    def directory_exists(self, log_dir: Path) -> bool:
        return self._dir_exists

    def is_symlink(self, path: Path) -> bool:
        return self._dir_symlink

    def list_entries(self, log_dir: Path) -> tuple[LogEntry, ...]:
        return self._entries


class InMemoryLogFileSystem(ReadOnlyMemoryReader):
    """In-memory `LogFileReader` + `LogFileWriter` double."""

    def __init__(self, entries: list[LogEntry], dir_exists: bool = True) -> None:
        super().__init__(entries, dir_exists=dir_exists)
        self.ensured_dirs: list[tuple[Path, int]] = []
        self.renamed: list[tuple[str, str, int]] = []
        self.deleted: list[str] = []

    def ensure_directory(self, log_dir: Path, mode: int) -> None:
        self.ensured_dirs.append((log_dir, mode))
        self._dir_exists = True

    def rename_entry(
        self,
        log_dir: Path,
        source_name: str,
        target_name: str,
        file_mode: int,
    ) -> None:
        self.renamed.append((source_name, target_name, file_mode))

    def delete_entry(self, log_dir: Path, name: str) -> None:
        self.deleted.append(name)


def _ny_epoch(year: int, month: int, day: int, hour: int, minute: int = 0) -> float:
    dt = datetime(year, month, day, hour, minute, tzinfo=ZoneInfo("America/New_York"))
    return dt.timestamp()


class NightlyLogRotationPlannerTests(unittest.TestCase):
    def test_previous_day_rollover_plan_with_readonly_reader(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"))
        clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))  # 01:00 EST
        reader = ReadOnlyMemoryReader(
            [
                LogEntry("run.log", 128, _ny_epoch(2026, 12, 12, 1, 5), False, True, False),
                LogEntry("error.log", 64, _ny_epoch(2026, 12, 12, 1, 6), False, True, False),
                LogEntry("latest-summary.md", 512, _ny_epoch(2026, 12, 1, 2, 0), False, True, False),
            ]
        )

        plan = LogRotationPlanner(policy, clock, reader).plan()

        self.assertEqual(
            [(r.source_name, r.target_name) for r in plan.rotations],
            [("error.log", "error.2026-12-12.log"), ("run.log", "run.2026-12-12.log")],
        )
        self.assertEqual(plan.deletions, ())

    def test_same_day_and_zero_byte_logs_are_skipped(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"))
        clock = FakeClock(datetime(2026, 12, 13, 15, 0, tzinfo=timezone.utc))  # 10:00 EST
        reader = ReadOnlyMemoryReader(
            [
                LogEntry("run.log", 256, _ny_epoch(2026, 12, 13, 1, 0), False, True, False),
                LogEntry("error.log", 0, _ny_epoch(2026, 12, 12, 1, 0), False, True, False),
            ]
        )

        plan = LogRotationPlanner(policy, clock, reader).plan()

        self.assertEqual(plan.rotations, ())
        self.assertEqual(
            [(s.name, s.reason) for s in plan.skipped],
            [("error.log", "empty"), ("run.log", "same_day")],
        )

    def test_collision_safe_suffixing(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"))
        clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))
        reader = ReadOnlyMemoryReader(
            [
                LogEntry("run.log", 100, _ny_epoch(2026, 12, 12, 23, 0), False, True, False),
                LogEntry("run.2026-12-12.log", 50, _ny_epoch(2026, 12, 12, 2, 0), False, True, False),
                LogEntry("run.2026-12-12.1.log", 50, _ny_epoch(2026, 12, 12, 3, 0), False, True, False),
            ]
        )

        plan = LogRotationPlanner(policy, clock, reader).plan()

        self.assertEqual(len(plan.rotations), 1)
        self.assertEqual(plan.rotations[0].target_name, "run.2026-12-12.2.log")

    def test_retention_pruning_and_unrelated_file_preservation(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"), retention_days=14)
        clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))
        # Cutoff for 14 days on 2026-12-13 is 2026-11-29; strictly earlier (< 2026-11-29) is deleted.
        reader = ReadOnlyMemoryReader(
            [
                LogEntry("run.2026-11-28.log", 10, 0.0, False, True, False),
                LogEntry("error.2026-11-28.1.log", 10, 0.0, False, True, False),
                LogEntry("run.2026-11-29.log", 10, 0.0, False, True, False),
                LogEntry("run.2026-12-12.log", 10, 0.0, False, True, False),
                LogEntry("latest-summary.md", 10, 0.0, False, True, False),
                LogEntry("launchd-bootstrap-error.log", 10, 0.0, False, True, False),
            ]
        )

        plan = LogRotationPlanner(policy, clock, reader).plan()

        self.assertEqual(
            [d.name for d in plan.deletions],
            ["error.2026-11-28.1.log", "run.2026-11-28.log"],
        )
        self.assertEqual(
            [s.name for s in plan.skipped if s.reason == "within_retention"],
            ["run.2026-11-29.log", "run.2026-12-12.log"],
        )

    def test_america_new_york_dst_and_midnight_boundary(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"), timezone_name="America/New_York")
        # 2026-03-08 is US spring-forward DST day:
        # 2026-03-08T04:59:59Z is 2026-03-07 23:59:59 EST (previous day)
        # 2026-03-08T05:30:00Z is 2026-03-08 00:30:00 EST (same day)
        clock = FakeClock(datetime(2026, 3, 8, 12, 0, tzinfo=timezone.utc))
        reader = ReadOnlyMemoryReader(
            [
                LogEntry(
                    "run.log",
                    42,
                    datetime(2026, 3, 8, 4, 59, 59, tzinfo=timezone.utc).timestamp(),
                    False,
                    True,
                    False,
                ),
                LogEntry(
                    "error.log",
                    42,
                    datetime(2026, 3, 8, 5, 30, 0, tzinfo=timezone.utc).timestamp(),
                    False,
                    True,
                    False,
                ),
            ]
        )

        plan = LogRotationPlanner(policy, clock, reader).plan()

        self.assertEqual(
            [(r.source_name, r.target_name) for r in plan.rotations],
            [("run.log", "run.2026-03-07.log")],
        )
        self.assertIn(("error.log", "same_day"), [(s.name, s.reason) for s in plan.skipped])

    def test_executor_delegates_to_writer(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"))
        clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))
        fs = InMemoryLogFileSystem(
            [
                LogEntry("run.log", 20, _ny_epoch(2026, 12, 12, 1, 0), False, True, False),
                LogEntry("run.2026-11-01.log", 20, 0.0, False, True, False),
            ]
        )
        planner = LogRotationPlanner(policy, clock, fs)
        result = LogRotationExecutor(policy, planner, fs).apply()

        self.assertTrue(result.applied)
        self.assertEqual(result.rotated_count, 1)
        self.assertEqual(result.deleted_count, 1)
        self.assertEqual(fs.renamed, [("run.log", "run.2026-12-12.log", 0o600)])
        self.assertEqual(fs.deleted, ["run.2026-11-01.log"])

    def test_rejects_path_traversal_entries(self) -> None:
        policy = RotationPolicy(log_dir=Path("/virtual/logs"))
        clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))
        reader = ReadOnlyMemoryReader(
            [LogEntry("../escape.log", 10, 0.0, False, True, False)]
        )
        with self.assertRaises(PathContainmentError):
            LogRotationPlanner(policy, clock, reader).plan()


class PosixNightlyLogRotationTests(unittest.TestCase):
    def test_posix_apply_rotates_prunes_and_enforces_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "Bolt-Agy"
            log_dir.mkdir(mode=0o755)
            run_log = log_dir / "run.log"
            error_log = log_dir / "error.log"
            expired = log_dir / "run.2026-11-28.log"
            summary = log_dir / "latest-summary.md"

            run_log.write_text("previous run\n", encoding="utf-8")
            error_log.write_text("previous err\n", encoding="utf-8")
            expired.write_text("old archive\n", encoding="utf-8")
            summary.write_text("# summary\n", encoding="utf-8")
            os.chmod(run_log, 0o644)
            os.chmod(error_log, 0o644)

            prev_mtime = _ny_epoch(2026, 12, 12, 1, 15)
            os.utime(run_log, (prev_mtime, prev_mtime))
            os.utime(error_log, (prev_mtime, prev_mtime))

            policy = RotationPolicy(log_dir=log_dir)
            clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))
            fs = PosixLogFileSystem()
            planner = LogRotationPlanner(policy, clock, fs)
            result = LogRotationExecutor(policy, planner, fs).apply()

            self.assertEqual(result.rotated_count, 2)
            self.assertEqual(result.deleted_count, 1)
            self.assertFalse(run_log.exists())
            self.assertFalse(error_log.exists())
            self.assertFalse(expired.exists())
            self.assertTrue(summary.exists())

            archived_run = log_dir / "run.2026-12-12.log"
            archived_err = log_dir / "error.2026-12-12.log"
            self.assertEqual(archived_run.read_text(encoding="utf-8"), "previous run\n")
            self.assertEqual(archived_err.read_text(encoding="utf-8"), "previous err\n")
            self.assertEqual(stat.S_IMODE(log_dir.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(archived_run.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(archived_err.stat().st_mode), 0o600)

    def test_posix_plan_performs_zero_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "Bolt"
            log_dir.mkdir(mode=0o700)
            run_log = log_dir / "run.log"
            expired = log_dir / "run.2026-11-01.log"
            run_log.write_text("yesterday\n", encoding="utf-8")
            expired.write_text("expired\n", encoding="utf-8")

            prev_mtime = _ny_epoch(2026, 12, 12, 2, 0)
            os.utime(run_log, (prev_mtime, prev_mtime))
            before_stat = run_log.stat()

            now_ny = datetime(2026, 12, 13, 7, 0, tzinfo=timezone.utc)
            buf = io.StringIO()
            with (
                patch(
                    "exvius.nightly_log_rotation.SystemClock.now",
                    return_value=now_ny.astimezone(ZoneInfo("America/New_York")),
                ),
                redirect_stdout(buf),
            ):
                exit_code = main(
                    ["plan", "--log-dir", str(log_dir), "--retention-days", "14", "--json"]
                )

            self.assertEqual(exit_code, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["rotations"][0]["target_name"], "run.2026-12-12.log")
            self.assertEqual(payload["deletions"][0]["name"], "run.2026-11-01.log")
            self.assertTrue(run_log.exists())
            self.assertTrue(expired.exists())
            self.assertFalse((log_dir / "run.2026-12-12.log").exists())
            after_stat = run_log.stat()
            self.assertEqual(before_stat.st_mtime_ns, after_stat.st_mtime_ns)
            self.assertEqual(before_stat.st_ino, after_stat.st_ino)

    def test_posix_rejects_symlinks_without_modifying_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outside = tmp_path / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")

            log_dir = tmp_path / "Bolt-Agy"
            log_dir.mkdir(mode=0o700)
            symlink_run = log_dir / "run.log"
            symlink_run.symlink_to(outside)

            policy = RotationPolicy(log_dir=log_dir)
            clock = FakeClock(datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc))
            fs = PosixLogFileSystem()
            planner = LogRotationPlanner(policy, clock, fs)

            with self.assertRaises(SymlinkDetectedError):
                LogRotationExecutor(policy, planner, fs).apply()

            self.assertTrue(outside.exists())
            self.assertEqual(outside.read_text(encoding="utf-8"), "secret\n")

            symlink_run.unlink()
            symlink_archive = log_dir / "run.2026-11-01.log"
            symlink_archive.symlink_to(outside)
            with self.assertRaises(SymlinkDetectedError):
                planner.plan()
            self.assertTrue(outside.exists())

    def test_cli_apply_dry_run_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "Bolt"
            log_dir.mkdir(mode=0o700)
            run_log = log_dir / "run.log"
            run_log.write_text("line\n", encoding="utf-8")
            prev_mtime = _ny_epoch(2026, 12, 12, 2, 0)
            os.utime(run_log, (prev_mtime, prev_mtime))

            now_ny = datetime(2026, 12, 13, 7, 0, tzinfo=timezone.utc)
            with (
                patch(
                    "exvius.nightly_log_rotation.SystemClock.now",
                    return_value=now_ny.astimezone(ZoneInfo("America/New_York")),
                ),
                patch("sys.stdout") as fake_stdout,
            ):
                chunks: list[str] = []
                fake_stdout.write.side_effect = chunks.append
                code = main(["apply", "--dry-run", "--log-dir", str(log_dir), "--json"])

            self.assertEqual(code, 0)
            payload = json.loads("".join(chunks))
            self.assertEqual(payload["rotations"][0]["target_name"], "run.2026-12-12.log")
            self.assertTrue(run_log.exists())


if __name__ == "__main__":
    unittest.main()
