#!/usr/bin/env python3
"""Unit tests for scripts/manage_nightly_jobs.py."""

from __future__ import annotations

import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.manage_nightly_jobs import (
    ApplyResult,
    NightlyJob,
    _run_tui,
    append_time_digit,
    apply_changes,
    backspace_time_digits,
    derive_state,
    discover_jobs,
    format_schedule,
    format_summary,
    format_time_digits,
    kickstart_job,
    parse_disabled_map,
    parse_time_digits,
    resort_jobs_preserving_focus,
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

    def test_discover_jobs_sorts_chronologically_with_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            launchd_dir = root / "launchd"
            agents_dir = root / "LaunchAgents"
            launchd_dir.mkdir()
            agents_dir.mkdir()

            _write_plist(
                launchd_dir / "copilot.plist",
                {
                    "Label": "com.exvius-offline.bolt-copilot-nightly",
                    "StartCalendarInterval": {"Hour": 3, "Minute": 0},
                },
            )
            _write_plist(
                launchd_dir / "agy.plist",
                {
                    "Label": "com.exvius-offline.bolt-agy-nightly",
                    "StartCalendarInterval": {"Hour": 1, "Minute": 0},
                },
            )
            _write_plist(
                launchd_dir / "codex.plist",
                {
                    "Label": "com.exvius-offline.bolt-nightly",
                    "StartCalendarInterval": {"Hour": 2, "Minute": 0},
                },
            )
            _write_plist(
                launchd_dir / "tied_z.plist",
                {
                    "Label": "com.example.z",
                    "StartCalendarInterval": {"Hour": 2, "Minute": 0},
                },
            )
            _write_plist(
                launchd_dir / "tied_a.plist",
                {
                    "Label": "com.example.a",
                    "StartCalendarInterval": {"Hour": 2, "Minute": 0},
                },
            )
            _write_plist(
                launchd_dir / "multi.plist",
                {
                    "Label": "com.example.multi",
                    "StartCalendarInterval": [
                        {"Hour": 14, "Minute": 0},
                        {"Hour": 1, "Minute": 30},
                    ],
                },
            )
            _write_plist(
                launchd_dir / "periodic.plist",
                {
                    "Label": "com.example.periodic",
                    "StartCalendarInterval": {"Minute": 15},
                },
            )
            _write_plist(
                launchd_dir / "unscheduled.plist",
                {"Label": "com.example.unscheduled"},
            )

            def fake_run(cmd, **_kwargs):
                if cmd[:2] == ["launchctl", "print-disabled"]:
                    return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
                if cmd[:2] == ["launchctl", "list"]:
                    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="")
                raise AssertionError(f"Unexpected command: {cmd}")

            jobs, warnings = discover_jobs(
                launchd_dir=launchd_dir,
                launch_agents_dir=agents_dir,
                domain="gui/501",
                run_cmd=fake_run,
            )

            self.assertEqual(warnings, [])
            self.assertEqual(
                [j.label for j in jobs],
                [
                    "com.exvius-offline.bolt-agy-nightly",
                    "com.example.multi",
                    "com.example.a",
                    "com.example.z",
                    "com.exvius-offline.bolt-nightly",
                    "com.exvius-offline.bolt-copilot-nightly",
                    "com.example.periodic",
                    "com.example.unscheduled",
                ],
            )
            by_label = {j.label: j for j in jobs}
            self.assertTrue(by_label["com.exvius-offline.bolt-nightly"].editable_schedule)
            self.assertFalse(by_label["com.example.multi"].editable_schedule)
            self.assertFalse(by_label["com.example.periodic"].editable_schedule)
            self.assertFalse(by_label["com.example.unscheduled"].editable_schedule)

    def test_set_desired_time_preserves_metadata_and_marks_dirty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            launchd_dir = root / "launchd"
            agents_dir = root / "LaunchAgents"
            launchd_dir.mkdir()
            agents_dir.mkdir()

            _write_plist(
                launchd_dir / "weekly.plist",
                {
                    "Label": "com.example.weekly",
                    "StartCalendarInterval": {"Weekday": 1, "Day": 15, "Hour": 2, "Minute": 0},
                    "EnvironmentVariables": {"TZ": "America/New_York"},
                },
            )

            def fake_run(cmd, **_kwargs):
                return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="")

            jobs, _ = discover_jobs(
                launchd_dir=launchd_dir,
                launch_agents_dir=agents_dir,
                domain="gui/501",
                run_cmd=fake_run,
            )
            job = jobs[0]
            self.assertFalse(job.is_dirty)
            self.assertEqual(job.schedule, "Mon day 15 02:00 America/New_York")

            job.set_desired_time((1, 30))
            self.assertTrue(job.is_dirty)
            self.assertEqual(job.desired_time, (1, 30))
            self.assertEqual(job.schedule, "Mon day 15 01:30 America/New_York")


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
        plist_data = {
            "Label": label,
            "StartCalendarInterval": {"Hour": 1, "Minute": 0},
            "EnvironmentVariables": {"TZ": "America/New_York"},
        }
        _write_plist(src, plist_data)
        dst = root / "LaunchAgents" / f"{label}.plist"
        if installed:
            dst.parent.mkdir(parents=True, exist_ok=True)
            _write_plist(dst, plist_data)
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
            initial_time=(1, 0),
            desired_time=(1, 0),
            editable_schedule=True,
            schedule_tz="America/New_York",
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

    def test_reschedule_loaded_job_updates_both_plists_and_reloads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.loaded", True, True, loaded=True)
            job.set_desired_time((2, 30))
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertTrue(results[0].ok)
            self.assertEqual(results[0].action, "rescheduled to 02:30")

            with job.source_plist.open("rb") as fh:
                src_data = plistlib.load(fh)
            with job.installed_plist.open("rb") as fh:
                dst_data = plistlib.load(fh)
            self.assertEqual(src_data["StartCalendarInterval"], {"Hour": 2, "Minute": 30})
            self.assertEqual(dst_data["StartCalendarInterval"], {"Hour": 2, "Minute": 30})
            self.assertEqual(src_data["EnvironmentVariables"]["TZ"], "America/New_York")
            self.assertEqual(job.installed_plist.stat().st_mode & 0o777, 0o600)
            self.assertIn("    <key>Hour</key>", job.source_plist.read_text(encoding="utf-8"))
            self.assertEqual(
                [c[:2] for c in calls],
                [
                    ["plutil", "-lint"],
                    ["launchctl", "list"],
                    ["launchctl", "bootout"],
                    ["launchctl", "bootstrap"],
                ],
            )

    def test_reschedule_uninstalled_and_disabled_jobs_skip_launchctl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            uninstalled = self._make_job(root, "com.example.uninst", False, False, installed=False)
            uninstalled.set_desired_time((4, 15))
            disabled = self._make_job(root, "com.example.disabled", False, False, installed=True, loaded=False)
            disabled.set_desired_time((5, 45))
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([uninstalled, disabled], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 2)
            self.assertTrue(all(r.ok for r in results))
            self.assertFalse(uninstalled.installed_plist.exists())
            with disabled.installed_plist.open("rb") as fh:
                self.assertEqual(plistlib.load(fh)["StartCalendarInterval"], {"Hour": 5, "Minute": 45})
            self.assertEqual(disabled.installed_plist.stat().st_mode & 0o777, 0o600)
            self.assertEqual([c[:2] for c in calls], [["plutil", "-lint"], ["plutil", "-lint"]])

    def test_enable_and_reschedule_uninstalled_job(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.combo", False, True, installed=False, loaded=False)
            job.set_desired_time((3, 15))
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                if cmd[:2] == ["launchctl", "list"]:
                    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="")
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertTrue(results[0].ok)
            self.assertEqual(results[0].action, "installed & enabled & rescheduled to 03:15")
            self.assertTrue(job.installed_plist.exists())
            self.assertEqual(job.installed_plist.stat().st_mode & 0o777, 0o600)
            self.assertEqual(
                [c[:2] for c in calls],
                [
                    ["plutil", "-lint"],
                    ["launchctl", "enable"],
                    ["launchctl", "list"],
                    ["launchctl", "bootstrap"],
                ],
            )

    def test_disable_and_reschedule_loaded_job(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.discombo", True, False, installed=True, loaded=True)
            job.set_desired_time((6, 0))
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertTrue(results[0].ok)
            self.assertEqual(results[0].action, "disabled & rescheduled to 06:00")
            with job.installed_plist.open("rb") as fh:
                self.assertEqual(plistlib.load(fh)["StartCalendarInterval"], {"Hour": 6, "Minute": 0})
            self.assertEqual(
                [c[:2] for c in calls],
                [
                    ["plutil", "-lint"],
                    ["launchctl", "disable"],
                    ["launchctl", "list"],
                    ["launchctl", "bootout"],
                ],
            )

    def test_reschedule_plutil_failure_aborts_without_modifying_plists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = self._make_job(root, "com.example.badlint", True, True, installed=True, loaded=True)
            job.set_desired_time((2, 30))
            calls: list[list[str]] = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="lint error")

            results = apply_changes([job], domain="gui/501", run_cmd=fake_run)
            self.assertEqual(len(results), 1)
            self.assertFalse(results[0].ok)
            self.assertIn("plutil -lint failed", results[0].detail)
            with job.source_plist.open("rb") as fh:
                self.assertEqual(plistlib.load(fh)["StartCalendarInterval"], {"Hour": 1, "Minute": 0})
            with job.installed_plist.open("rb") as fh:
                self.assertEqual(plistlib.load(fh)["StartCalendarInterval"], {"Hour": 1, "Minute": 0})
            self.assertEqual(len(calls), 1)
            self.assertEqual(list(job.source_plist.parent.glob("*.tmp")), [])


class TimeInputTests(unittest.TestCase):
    def test_format_time_digits_auto_colon(self) -> None:
        self.assertEqual(format_time_digits(""), "")
        self.assertEqual(format_time_digits("0"), "0")
        self.assertEqual(format_time_digits("02"), "02:")
        self.assertEqual(format_time_digits("023"), "02:3")
        self.assertEqual(format_time_digits("0230"), "02:30")

    def test_append_and_backspace_digits_only(self) -> None:
        buf = ""
        for ch in ["a", ":", " ", "0", "x", "1", "3", "0", "9"]:
            buf = append_time_digit(buf, ch)
        self.assertEqual(buf, "0130")
        self.assertEqual(format_time_digits(buf), "01:30")

        buf = backspace_time_digits(buf)
        self.assertEqual(format_time_digits(buf), "01:3")
        buf = backspace_time_digits(buf)
        self.assertEqual(format_time_digits(buf), "01:")
        buf = backspace_time_digits(buf)
        self.assertEqual(format_time_digits(buf), "0")
        buf = backspace_time_digits(buf)
        self.assertEqual(format_time_digits(buf), "")
        self.assertEqual(backspace_time_digits(buf), "")

    def test_parse_time_digits_validation(self) -> None:
        self.assertEqual(parse_time_digits("0000"), (0, 0))
        self.assertEqual(parse_time_digits("2359"), (23, 59))
        self.assertEqual(parse_time_digits("0130"), (1, 30))
        self.assertIsNone(parse_time_digits(""))
        self.assertIsNone(parse_time_digits("013"))
        self.assertIsNone(parse_time_digits("2400"))
        self.assertIsNone(parse_time_digits("2500"))
        self.assertIsNone(parse_time_digits("1260"))
        self.assertIsNone(parse_time_digits("12ab"))

    def test_resort_jobs_preserving_focus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            j1 = NightlyJob(
                label="com.example.one",
                source_plist=root / "1.plist",
                installed_plist=root / "i1.plist",
                schedule="01:00",
                installed=True,
                disabled=False,
                loaded=True,
                initial=True,
                desired=True,
                status_badge="loaded",
                initial_time=(1, 0),
                desired_time=(1, 0),
                editable_schedule=True,
            )
            j2 = NightlyJob(
                label="com.example.two",
                source_plist=root / "2.plist",
                installed_plist=root / "i2.plist",
                schedule="02:00",
                installed=True,
                disabled=False,
                loaded=True,
                initial=True,
                desired=True,
                status_badge="loaded",
                initial_time=(2, 0),
                desired_time=(2, 0),
                editable_schedule=True,
            )
            j3 = NightlyJob(
                label="com.example.three",
                source_plist=root / "3.plist",
                installed_plist=root / "i3.plist",
                schedule="03:00",
                installed=True,
                disabled=False,
                loaded=True,
                initial=True,
                desired=True,
                status_badge="loaded",
                initial_time=(3, 0),
                desired_time=(3, 0),
                editable_schedule=True,
            )
            jobs = [j1, j2, j3]
            j3.set_desired_time((0, 30))
            new_idx = resort_jobs_preserving_focus(jobs, j3.label)
            self.assertEqual(new_idx, 0)
            self.assertEqual([j.label for j in jobs], ["com.example.three", "com.example.one", "com.example.two"])


class KickstartJobTests(unittest.TestCase):
    def _make_job(
        self,
        label: str = "com.example.nightly",
        *,
        installed: bool = True,
        disabled: bool = False,
        loaded: bool = True,
        status_badge: str = "loaded",
    ) -> NightlyJob:
        return NightlyJob(
            label=label,
            source_plist=Path(f"/tmp/{label}.plist"),
            installed_plist=Path(f"/tmp/installed-{label}.plist"),
            schedule="02:00 America/New_York",
            installed=installed,
            disabled=disabled,
            loaded=loaded,
            initial=installed and loaded and not disabled,
            desired=installed and loaded and not disabled,
            status_badge=status_badge,
            initial_time=(2, 0),
            desired_time=(2, 0),
            editable_schedule=True,
        )

    def test_kickstart_loaded_job_invokes_launchctl_without_k(self) -> None:
        job = self._make_job()
        calls: list[list[str]] = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        res = kickstart_job(job, domain="gui/501", run_cmd=fake_run)
        self.assertTrue(res.ok)
        self.assertEqual(res.label, job.label)
        self.assertEqual(res.action, "kickstarted")
        self.assertEqual(calls, [["launchctl", "kickstart", "gui/501/com.example.nightly"]])

    def test_kickstart_refuses_non_ready_jobs(self) -> None:
        cases = [
            ("not installed", False, False, False),
            ("disabled", True, True, False),
            ("unloaded", True, False, False),
            ("disabled, loaded", True, True, True),
        ]
        for badge, installed, disabled, loaded in cases:
            with self.subTest(badge=badge):
                job = self._make_job(
                    installed=installed,
                    disabled=disabled,
                    loaded=loaded,
                    status_badge=badge,
                )
                calls: list[list[str]] = []

                def fake_run(cmd, **_kwargs):
                    calls.append(cmd)
                    return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

                res = kickstart_job(job, domain="gui/501", run_cmd=fake_run)
                self.assertFalse(res.ok)
                self.assertIn("enable and save first", res.detail)
                self.assertIn(badge, res.detail)
                self.assertEqual(calls, [])

    def test_kickstart_propagates_launchctl_error(self) -> None:
        job = self._make_job()

        def fake_run(cmd, **_kwargs):
            return subprocess.CompletedProcess(cmd, 113, stdout="", stderr="Could not find service")

        res = kickstart_job(job, domain="gui/501", run_cmd=fake_run)
        self.assertFalse(res.ok)
        self.assertEqual(res.action, "error")
        self.assertIn("launchctl kickstart failed", res.detail)
        self.assertIn("Could not find service", res.detail)


class _FakeWindow:
    def __init__(self, keys: list[int], max_y: int = 24, max_x: int = 120) -> None:
        self._keys = list(keys)
        self._max_y = max_y
        self._max_x = max_x
        self.rendered_frames: list[list[str]] = []
        self._current_frame: list[str] = []

    def keypad(self, _flag: bool) -> None:
        pass

    def erase(self) -> None:
        self._current_frame = []

    def getmaxyx(self) -> tuple[int, int]:
        return (self._max_y, self._max_x)

    def addnstr(self, _y: int, _x: int, text: str, n: int, _attr: int = 0) -> None:
        self._current_frame.append(text[:n])

    def move(self, _y: int, _x: int) -> None:
        pass

    def refresh(self) -> None:
        self.rendered_frames.append(list(self._current_frame))

    def getch(self) -> int:
        if not self._keys:
            return ord("q")
        return self._keys.pop(0)


class TuiKickstartTests(unittest.TestCase):
    def _make_job(
        self,
        label: str = "com.example.nightly",
        *,
        installed: bool = True,
        disabled: bool = False,
        loaded: bool = True,
        status_badge: str = "loaded",
    ) -> NightlyJob:
        return NightlyJob(
            label=label,
            source_plist=Path(f"/tmp/{label}.plist"),
            installed_plist=Path(f"/tmp/installed-{label}.plist"),
            schedule="02:00 America/New_York",
            installed=installed,
            disabled=disabled,
            loaded=loaded,
            initial=installed and loaded and not disabled,
            desired=installed and loaded and not disabled,
            status_badge=status_badge,
            initial_time=(2, 0),
            desired_time=(2, 0),
            editable_schedule=True,
        )

    def _run_fake_tui(self, keys: list[int], jobs: list[NightlyJob], kickstart_fn):
        win = _FakeWindow(keys)
        with (
            mock.patch("scripts.manage_nightly_jobs.curses.curs_set"),
            mock.patch("scripts.manage_nightly_jobs.curses.has_colors", return_value=False),
        ):
            should_save = _run_tui(win, jobs, [], kickstart_fn=kickstart_fn)
        return should_save, win

    def test_confirm_kickstart_invokes_callback_and_preserves_unsaved_edits(self) -> None:
        job = self._make_job()
        calls: list[str] = []

        def fake_kickstart(target: NightlyJob) -> ApplyResult:
            calls.append(target.label)
            return ApplyResult(label=target.label, action="kickstarted", ok=True)

        # Toggle job (dirty), press r, confirm with y, then quit with q
        should_save, win = self._run_fake_tui([ord(" "), ord("r"), ord("y"), ord("q")], [job], fake_kickstart)
        self.assertFalse(should_save)
        self.assertEqual(calls, ["com.example.nightly"])
        self.assertTrue(job.is_dirty)
        self.assertFalse(job.desired)
        prompt_text = "\n".join(win.rendered_frames[2])
        self.assertIn("Kickstart com.example.nightly now? [y/N]", prompt_text)
        post_text = "\n".join(win.rendered_frames[3])
        self.assertIn("Kickstarted com.example.nightly.", post_text)
        self.assertIn("r: kickstart", post_text)

    def test_decline_kickstart_cancels_without_calling_callback(self) -> None:
        for cancel_key in (ord("n"), ord("\n"), 27):
            with self.subTest(cancel_key=cancel_key):
                job = self._make_job()
                calls: list[str] = []

                def fake_kickstart(target: NightlyJob) -> ApplyResult:
                    calls.append(target.label)
                    return ApplyResult(label=target.label, action="kickstarted", ok=True)

                should_save, win = self._run_fake_tui([ord("r"), cancel_key, ord("q")], [job], fake_kickstart)
                self.assertFalse(should_save)
                self.assertEqual(calls, [])
                post_text = "\n".join(win.rendered_frames[2])
                self.assertIn("Kickstart cancelled for com.example.nightly.", post_text)

    def test_refuses_non_ready_job_without_prompt_or_callback(self) -> None:
        job = self._make_job(installed=True, disabled=True, loaded=False, status_badge="disabled")
        calls: list[str] = []

        def fake_kickstart(target: NightlyJob) -> ApplyResult:
            calls.append(target.label)
            return ApplyResult(label=target.label, action="kickstarted", ok=True)

        should_save, win = self._run_fake_tui([ord("r"), ord("y"), ord("q")], [job], fake_kickstart)
        self.assertFalse(should_save)
        self.assertEqual(calls, [])
        notice_text = "\n".join(win.rendered_frames[1])
        self.assertIn("Cannot kickstart com.example.nightly (disabled): enable and save first.", notice_text)

    def test_surfaces_kickstart_failure_in_status_line(self) -> None:
        job = self._make_job()

        def fake_kickstart(target: NightlyJob) -> ApplyResult:
            return ApplyResult(
                label=target.label,
                action="error",
                ok=False,
                detail="launchctl kickstart failed: service not found",
            )

        should_save, win = self._run_fake_tui([ord("r"), ord("Y"), ord("q")], [job], fake_kickstart)
        self.assertFalse(should_save)
        post_text = "\n".join(win.rendered_frames[2])
        self.assertIn("Kickstart failed for com.example.nightly: launchctl kickstart failed: service not found", post_text)


if __name__ == "__main__":
    unittest.main()
