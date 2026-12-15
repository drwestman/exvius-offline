#!/usr/bin/env python3
"""Unit tests for scripts/manage_nightly_jobs.py."""

from __future__ import annotations

import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from manage_nightly_jobs import (
    NightlyJob,
    apply_changes,
    derive_state,
    discover_jobs,
    format_schedule,
    format_summary,
    parse_disabled_map,
)


def _write_plist(path: Path, data: dict) -> None:
    with path.open("wb") as fh:
        plistlib.dump(data, fh)


class DiscoveryAndStateTests(unittest.TestCase):
    def test_parse_disabled_map(self) -> None:
        sample = """disabled services = {
\t"com.exvius-offline.bolt-agy-nightly" => enabled
\t"com.exvius-offline.bolt-nightly" => disabled
}
"""
        parsed = parse_disabled_map(sample)
        self.assertEqual(
            parsed,
            {
                "com.exvius-offline.bolt-agy-nightly": False,
                "com.exvius-offline.bolt-nightly": True,
            },
        )

    def test_derive_state_variants(self) -> None:
        self.assertEqual(derive_state(False, False, False), (False, "not installed"))
        self.assertEqual(derive_state(True, True, False), (False, "disabled"))
        self.assertEqual(derive_state(True, True, True), (False, "disabled, loaded"))
        self.assertEqual(derive_state(True, False, True), (True, "loaded"))
        self.assertEqual(derive_state(True, False, False), (False, "unloaded"))

    def test_format_schedule(self) -> None:
        data = {
            "StartCalendarInterval": {"Hour": 1, "Minute": 5},
            "EnvironmentVariables": {"TZ": "America/New_York"},
        }
        self.assertEqual(format_schedule(data), "01:05 America/New_York")
        self.assertEqual(format_schedule({}), "unscheduled")

    def test_discover_jobs_multiple_and_malformed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            launchd_dir = root / "launchd"
            agents_dir = root / "LaunchAgents"
            launchd_dir.mkdir()
            agents_dir.mkdir()

            _write_plist(
                launchd_dir / "b.plist",
                {
                    "Label": "com.example.b",
                    "StartCalendarInterval": {"Hour": 2, "Minute": 0},
                    "EnvironmentVariables": {"TZ": "America/New_York"},
                },
            )
            _write_plist(
                launchd_dir / "a.plist",
                {
                    "Label": "com.example.a",
                    "StartCalendarInterval": {"Hour": 1, "Minute": 0},
                },
            )
            (launchd_dir / "bad.plist").write_text("not xml at all", encoding="utf-8")
            _write_plist(launchd_dir / "nolabel.plist", {"RunAtLoad": False})

            # Install only com.example.a
            (agents_dir / "com.example.a.plist").write_text("stub", encoding="utf-8")

            def fake_run(cmd, **_kwargs):
                if cmd[:2] == ["launchctl", "print-disabled"]:
                    return subprocess.CompletedProcess(
                        cmd,
                        0,
                        stdout='\t"com.example.a" => enabled\n\t"com.example.b" => disabled\n',
                        stderr="",
                    )
                if cmd[:2] == ["launchctl", "list"]:
                    label = cmd[2]
                    rc = 0 if label == "com.example.a" else 1
                    return subprocess.CompletedProcess(cmd, rc, stdout="", stderr="")
                raise AssertionError(f"Unexpected command: {cmd}")

            jobs, warnings = discover_jobs(
                launchd_dir=launchd_dir,
                launch_agents_dir=agents_dir,
                domain="gui/501",
                run_cmd=fake_run,
            )

            self.assertEqual([j.label for j in jobs], ["com.example.a", "com.example.b"])
            self.assertTrue(jobs[0].initial)
            self.assertEqual(jobs[0].status_badge, "loaded")
            self.assertEqual(jobs[0].schedule, "01:00")
            self.assertFalse(jobs[1].initial)
            self.assertEqual(jobs[1].status_badge, "not installed")
            self.assertEqual(jobs[1].schedule, "02:00 America/New_York")
            self.assertEqual(len(warnings), 2)

    def test_discover_jobs_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            launchd_dir = Path(tmp) / "empty"
            launchd_dir.mkdir()
            jobs, warnings = discover_jobs(launchd_dir=launchd_dir, domain="gui/501")
            self.assertEqual(jobs, [])
            self.assertEqual(warnings, [])


class ApplyChangesTests(unittest.TestCase):
    def _make_job(
        self,
        root: Path,
        label: str,
        initial: bool,
        desired: bool,
        installed: bool = True,
        loaded: bool = False,
    ) -> NightlyJob:
        src = root / "launchd" / f"{label}.plist"
        src.parent.mkdir(parents=True, exist_ok=True)
        _write_plist(src, {"Label": label})
        dst = root / "LaunchAgents" / f"{label}.plist"
        if installed:
            dst.parent.mkdir(parents=True, exist_ok=True)
            _write_plist(dst, {"Label": label})
        return NightlyJob(
            label=label,
            source_plist=src,
            installed_plist=dst,
            schedule="01:00 America/New_York",
            installed=installed,
            disabled=not initial,
            loaded=loaded,
            initial=initial,
            desired=desired,
            status_badge="loaded" if initial else "disabled",
        )

    def test_enable_existing_job_and_skip_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            unchanged = self._make_job(root, "com.example.unchanged", True, True, loaded=True)
            to_enable = self._make_job(root, "com.example.enable", False, True, loaded=False)
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                if cmd[:2] == ["launchctl", "list"]:
                    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="")
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([unchanged, to_enable], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertTrue(results[0].ok)
            self.assertEqual(results[0].action, "enabled")
            self.assertEqual(
                calls,
                [
                    ["launchctl", "enable", "gui/501/com.example.enable"],
                    ["launchctl", "list", "com.example.enable"],
                    [
                        "launchctl",
                        "bootstrap",
                        "gui/501",
                        str(to_enable.installed_plist),
                    ],
                ],
            )

    def test_auto_install_on_enable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.new", False, True, installed=False)
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                if cmd[:2] == ["launchctl", "list"]:
                    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="")
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertTrue(results[0].ok)
            self.assertEqual(results[0].action, "installed & enabled")
            self.assertTrue(job.installed_plist.exists())
            self.assertEqual(job.installed_plist.stat().st_mode & 0o777, 0o600)
            self.assertEqual(calls[0], ["plutil", "-lint", str(job.source_plist)])

    def test_failed_plutil_lint_aborts_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.bad", False, True, installed=False)
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="syntax error")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertFalse(results[0].ok)
            self.assertIn("plutil -lint failed", results[0].detail)
            self.assertFalse(job.installed_plist.exists())
            self.assertEqual(len(calls), 1)

    def test_disable_loaded_job(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.disable", True, False, loaded=True)
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertTrue(results[0].ok)
            self.assertEqual(results[0].action, "disabled")
            self.assertEqual(
                calls,
                [
                    ["launchctl", "disable", "gui/501/com.example.disable"],
                    ["launchctl", "list", "com.example.disable"],
                    ["launchctl", "bootout", "gui/501/com.example.disable"],
                ],
            )
            self.assertIn("[OK]  com.example.disable: disabled", format_summary(results))


if __name__ == "__main__":
    unittest.main()
