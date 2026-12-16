"""Tests for scripts/run_bolt_copilot_nightly.sh."""

import json
import os
from pathlib import Path
import select
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPO_ROOT / "scripts" / "run_bolt_copilot_nightly.sh"


class BoltCopilotNightlyRunnerTests(unittest.TestCase):
    def _write_stub(self, directory: Path, body: str) -> Path:
        stub = directory / "stub_copilot.sh"
        stub.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + body, encoding="utf-8")
        stub.chmod(0o755)
        return stub

    def _base_env(self, stub: Path, tmp_base: Path, **overrides: str) -> dict[str, str]:
        env = dict(os.environ)
        env.update(
            {
                "COPILOT_BIN": str(stub),
                "TMPDIR_BASE": str(tmp_base),
            }
        )
        env.update(overrides)
        return env

    def test_normal_execution_flags_banners_and_tmpdir_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            record_file = root / "record.json"
            stub = self._write_stub(
                root,
                f"""
python3 - <<'PY' "$TMPDIR" "{record_file}" "$@"
import json, os, stat, sys
tmpdir, record_path, *argv = sys.argv[1:]
mode = stat.S_IMODE(os.stat(tmpdir).st_mode)
with open(os.path.join(tmpdir, "artifact.txt"), "w", encoding="utf-8") as fh:
    fh.write("temp")
with open(record_path, "w", encoding="utf-8") as fh:
    json.dump({{"tmpdir": tmpdir, "mode": mode, "argv": argv}}, fh)
PY
echo "stub-ok"
""",
            )
            res = subprocess.run(
                [str(RUNNER)],
                input="hello copilot prompt\n",
                text=True,
                capture_output=True,
                env=self._base_env(stub, tmp_base),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("start=", res.stdout)
            self.assertIn("model=fusion", res.stdout)
            self.assertIn("hard_timeout=3000s", res.stdout)
            self.assertIn("stub-ok", res.stdout)
            self.assertIn("end=", res.stdout)
            self.assertIn("exit=0", res.stdout)

            rec = json.loads(record_file.read_text(encoding="utf-8"))
            self.assertEqual(rec["mode"], 0o700)
            expected_extra: list[str] = []
            venv_python = REPO_ROOT / ".venv-ios" / "bin" / "python"
            if venv_python.exists():
                toolchain_root = venv_python.resolve().parent.parent
                try:
                    toolchain_root.relative_to(REPO_ROOT.resolve())
                except ValueError:
                    if toolchain_root.is_dir():
                        expected_extra = ["--add-dir", str(toolchain_root)]
            self.assertEqual(
                rec["argv"],
                [
                    "--model",
                    "fusion",
                    "--sandbox",
                    "--allow-all-tools",
                    "--allow-all-paths",
                    *expected_extra,
                    "--trust-folder",
                    "--no-ask-user",
                    "--no-color",
                    "--no-auto-update",
                    "--output-format",
                    "text",
                    "-p",
                    "hello copilot prompt",
                ],
            )
            self.assertFalse(Path(rec["tmpdir"]).exists(), "per-run TMPDIR was not removed")
            self.assertEqual(list(tmp_base.iterdir()), [])

    def test_model_env_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            argv_file = root / "argv.txt"
            stub = self._write_stub(
                root,
                f'printf "%s\\n" "$@" > "{argv_file}"\n',
            )
            res = subprocess.run(
                [str(RUNNER)],
                input="prompt",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    COPILOT_MODEL="gpt-5-mini",
                ),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            lines = argv_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0:2], ["--model", "gpt-5-mini"])
            self.assertIn("model=gpt-5-mini", res.stdout)

    def test_hard_watchdog_sigterm_then_sigkill_escalation_and_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            child_pid_file = root / "child.pid"
            stub = self._write_stub(
                root,
                f"""
trap '' TERM
: > "$TMPDIR/work.dat"
sleep 30 &
echo $! > "{child_pid_file}"
wait
""",
            )
            started = time.monotonic()
            res = subprocess.run(
                [str(RUNNER)],
                input="hang",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    HARD_TIMEOUT_SECONDS="1",
                    GRACE_SECONDS="0.3",
                ),
                timeout=10,
                check=False,
            )
            elapsed = time.monotonic() - started
            self.assertNotEqual(res.returncode, 0)
            self.assertLess(elapsed, 5.0)
            self.assertIn("hard timeout after 1s", res.stderr)
            self.assertIn("sending SIGKILL", res.stderr)
            self.assertEqual(list(tmp_base.iterdir()), [])
            if child_pid_file.exists():
                child_pid = int(child_pid_file.read_text(encoding="utf-8").strip())
                with self.assertRaises(ProcessLookupError):
                    os.kill(child_pid, 0)

    def test_external_sigterm_exits_promptly_and_cleans_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            ready_file = root / "ready"
            term_file = root / "got_term"
            stub = self._write_stub(
                root,
                f"""
trap 'touch "{term_file}"; exit 0' TERM
: > "$TMPDIR/state.tmp"
touch "{ready_file}"
while true; do sleep 0.05; done
""",
            )
            r_fd, w_fd = os.pipe()
            try:
                proc = subprocess.Popen(
                    [str(RUNNER)],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    pass_fds=(w_fd,),
                    env=self._base_env(stub, tmp_base, HARD_TIMEOUT_SECONDS="30", GRACE_SECONDS="4"),
                )
            finally:
                os.close(w_fd)
            try:
                assert proc.stdin is not None
                proc.stdin.write("prompt")
                proc.stdin.close()

                deadline = time.monotonic() + 5.0
                while not ready_file.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(ready_file.exists(), "stub did not reach ready state")

                t0 = time.monotonic()
                proc.send_signal(signal.SIGTERM)
                proc.wait(timeout=5)
                elapsed = time.monotonic() - t0
                assert proc.stdout is not None and proc.stderr is not None
                stdout = proc.stdout.read()
                stderr = proc.stderr.read()
                proc.stdout.close()
                proc.stderr.close()

                self.assertEqual(proc.returncode, 143, stderr)
                self.assertLess(elapsed, 1.5, f"runner waited grace period instead of exiting promptly ({elapsed:.3f}s)")
                self.assertTrue(term_file.exists(), "SIGTERM was not forwarded to stub")
                self.assertIn("received TERM; forwarding", stderr)
                self.assertIn("exit=143", stdout)
                self.assertEqual(list(tmp_base.iterdir()), [])
                ready_fds, _, _ = select.select([r_fd], [], [], 1.0)
                self.assertEqual(ready_fds, [r_fd], "lingering child kept inherited pipe open")
                self.assertEqual(os.read(r_fd, 1), b"")
            finally:
                os.close(r_fd)

    def test_external_sigint_forwards_and_exits_130(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            ready_file = root / "ready"
            int_file = root / "got_int"
            stub = self._write_stub(
                root,
                f"""
trap 'touch "{int_file}"; exit 0' INT
touch "{ready_file}"
while true; do sleep 0.05; done
""",
            )
            proc = subprocess.Popen(
                [str(RUNNER)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=self._base_env(stub, tmp_base, HARD_TIMEOUT_SECONDS="30", GRACE_SECONDS="4"),
            )
            assert proc.stdin is not None
            proc.stdin.write("prompt")
            proc.stdin.close()

            deadline = time.monotonic() + 5.0
            while not ready_file.exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(ready_file.exists(), "stub did not reach ready state")

            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=5)
            assert proc.stdout is not None and proc.stderr is not None
            stdout = proc.stdout.read()
            stderr = proc.stderr.read()
            proc.stdout.close()
            proc.stderr.close()

            self.assertEqual(proc.returncode, 130, stderr)
            self.assertTrue(int_file.exists(), "SIGINT was not forwarded to stub")
            self.assertIn("received INT; forwarding", stderr)
            self.assertIn("exit=130", stdout)
            self.assertEqual(list(tmp_base.iterdir()), [])

    def test_fast_exit_leaves_no_lingering_watchdog_sleep(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            stub = self._write_stub(root, "exit 0\n")
            marker_timeout = "618"
            r_fd, w_fd = os.pipe()
            try:
                started = time.monotonic()
                proc = subprocess.Popen(
                    [str(RUNNER)],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    pass_fds=(w_fd,),
                    env=self._base_env(stub, tmp_base, HARD_TIMEOUT_SECONDS=marker_timeout),
                )
            finally:
                os.close(w_fd)
            try:
                assert proc.stdin is not None
                proc.stdin.write("fast")
                proc.stdin.close()
                proc.wait(timeout=5)
                elapsed = time.monotonic() - started
                assert proc.stdout is not None and proc.stderr is not None
                stderr = proc.stderr.read()
                proc.stdout.close()
                proc.stderr.close()

                self.assertEqual(proc.returncode, 0, stderr)
                self.assertLess(elapsed, 2.0)
                ready_fds, _, _ = select.select([r_fd], [], [], 1.0)
                self.assertEqual(ready_fds, [r_fd], "lingering watchdog/sleep kept inherited pipe open")
                self.assertEqual(os.read(r_fd, 1), b"")

                pgrep = subprocess.run(
                    ["pgrep", "-f", f"sleep {marker_timeout}"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if pgrep.returncode != 3:
                    self.assertEqual(pgrep.returncode, 1, f"lingering watchdog sleep: {pgrep.stdout}")
            finally:
                os.close(r_fd)

    def test_bolt_log_dir_unset_preserves_stdout_and_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            stub = self._write_stub(
                root,
                'echo "copilot-stdout"\necho "copilot-stderr" >&2\n',
            )
            env = self._base_env(stub, tmp_base)
            env.pop("BOLT_LOG_DIR", None)
            res = subprocess.run(
                [str(RUNNER)],
                input="prompt",
                text=True,
                capture_output=True,
                env=env,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("start=", res.stdout)
            self.assertIn("copilot-stdout", res.stdout)
            self.assertIn("end=", res.stdout)
            self.assertIn("copilot-stderr", res.stderr)

    def test_bolt_log_dir_set_rotates_prior_logs_and_routes_banners(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            log_dir = root / "Bolt-Copilot"
            log_dir.mkdir(mode=0o700)

            ny_tz = ZoneInfo("America/New_York")
            yesterday = (datetime.now(tz=ny_tz) - timedelta(days=1)).replace(
                hour=3, minute=0, second=0, microsecond=0
            )
            expired_day = (datetime.now(tz=ny_tz) - timedelta(days=20)).date()

            old_run = log_dir / "run.log"
            old_err = log_dir / "error.log"
            expired_archive = log_dir / f"run.{expired_day.isoformat()}.log"
            old_run.write_text("prior copilot run\n", encoding="utf-8")
            old_err.write_text("prior copilot err\n", encoding="utf-8")
            expired_archive.write_text("expired\n", encoding="utf-8")
            os.utime(old_run, (yesterday.timestamp(), yesterday.timestamp()))
            os.utime(old_err, (yesterday.timestamp(), yesterday.timestamp()))

            stub = self._write_stub(
                root,
                'echo "fresh-copilot-stdout"\necho "fresh-copilot-stderr" >&2\n',
            )
            res = subprocess.run(
                [str(RUNNER)],
                input="prompt",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    BOLT_LOG_DIR=str(log_dir),
                    BOLT_LOG_RETENTION_DAYS="14",
                    TZ="America/New_York",
                ),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "")
            self.assertEqual(res.stderr, "")

            archived_run = log_dir / f"run.{yesterday.date().isoformat()}.log"
            archived_err = log_dir / f"error.{yesterday.date().isoformat()}.log"
            self.assertTrue(archived_run.exists())
            self.assertTrue(archived_err.exists())
            self.assertEqual(archived_run.read_text(encoding="utf-8"), "prior copilot run\n")
            self.assertEqual(archived_err.read_text(encoding="utf-8"), "prior copilot err\n")
            self.assertFalse(expired_archive.exists())

            new_run_text = (log_dir / "run.log").read_text(encoding="utf-8")
            new_err_text = (log_dir / "error.log").read_text(encoding="utf-8")
            self.assertIn("start=", new_run_text)
            self.assertIn("fresh-copilot-stdout", new_run_text)
            self.assertIn("end=", new_run_text)
            self.assertIn("fresh-copilot-stderr", new_err_text)
            self.assertEqual(stat.S_IMODE(log_dir.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE((log_dir / "run.log").stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE((log_dir / "error.log").stat().st_mode), 0o600)

    def test_alternating_mode_selects_bolt_and_scout_by_date_ordinal(self) -> None:
        bolt_text = (REPO_ROOT / "docs" / "bolt-prompt.md").read_text(encoding="utf-8")
        scout_text = (REPO_ROOT / "docs" / "scout-prompt.md").read_text(encoding="utf-8")
        cases = [
            ("2026-12-14", "bolt", bolt_text),
            ("2026-12-15", "scout", scout_text),
            ("2026-12-31", "scout", scout_text),
            ("2027-01-01", "bolt", bolt_text),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            prompt_capture = root / "captured_prompt.txt"
            stub = self._write_stub(
                root,
                f'printf "%s" "${{@: -1}}" > "{prompt_capture}"\n',
            )
            for day_str, expected_persona, expected_text in cases:
                with self.subTest(day=day_str, persona=expected_persona):
                    res = subprocess.run(
                        [str(RUNNER)],
                        input="",
                        text=True,
                        capture_output=True,
                        env=self._base_env(
                            stub,
                            tmp_base,
                            NIGHTLY_PROMPT_MODE="alternate",
                            NIGHTLY_DATE=day_str,
                            TZ="America/New_York",
                        ),
                        check=False,
                    )
                    self.assertEqual(res.returncode, 0, res.stderr)
                    self.assertIn(f"persona={expected_persona}", res.stdout)
                    self.assertEqual(prompt_capture.read_text(encoding="utf-8"), expected_text.rstrip("\n"))

    def test_prompt_override_precedence_and_missing_file_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            prompt_capture = root / "captured_prompt.txt"
            custom_prompt = root / "custom-scout.md"
            custom_prompt.write_text("custom scout override\n", encoding="utf-8")
            stub = self._write_stub(
                root,
                f'printf "%s" "${{@: -1}}" > "{prompt_capture}"\n',
            )
            # NIGHTLY_PROMPT_FILE wins over NIGHTLY_PERSONA and NIGHTLY_PROMPT_MODE
            res = subprocess.run(
                [str(RUNNER)],
                input="ignored stdin",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    NIGHTLY_PROMPT_FILE=str(custom_prompt),
                    NIGHTLY_PERSONA="bolt",
                    NIGHTLY_PROMPT_MODE="alternate",
                    NIGHTLY_DATE="2026-12-14",
                ),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("persona=bolt", res.stdout)
            self.assertEqual(prompt_capture.read_text(encoding="utf-8"), "custom scout override")

            # NIGHTLY_PERSONA wins over NIGHTLY_PROMPT_MODE
            res_persona = subprocess.run(
                [str(RUNNER)],
                input="ignored stdin",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    NIGHTLY_PERSONA="scout",
                    NIGHTLY_PROMPT_MODE="alternate",
                    NIGHTLY_DATE="2026-12-14",
                ),
                check=False,
            )
            self.assertEqual(res_persona.returncode, 0, res_persona.stderr)
            self.assertIn("persona=scout", res_persona.stdout)
            self.assertIn('You are "Scout"', prompt_capture.read_text(encoding="utf-8"))

            # Missing NIGHTLY_PROMPT_FILE fails fast
            res_missing = subprocess.run(
                [str(RUNNER)],
                input="",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    NIGHTLY_PROMPT_FILE=str(root / "does-not-exist.md"),
                ),
                check=False,
            )
            self.assertNotEqual(res_missing.returncode, 0)
            self.assertIn("prompt file missing or empty", res_missing.stderr)

    def test_dynamic_add_dir_for_venv_python_toolchain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            fake_repo = root / "repo"
            (fake_repo / "scripts").mkdir(parents=True)
            fake_runner = fake_repo / "scripts" / "run_bolt_copilot_nightly.sh"
            shutil.copy2(RUNNER, fake_runner)
            fake_runner.chmod(0o755)

            argv_file = root / "argv.txt"
            stub = self._write_stub(root, f'printf "%s\\n" "$@" > "{argv_file}"\n')

            def run_once() -> list[str]:
                res = subprocess.run(
                    [str(fake_runner)],
                    input="prompt",
                    text=True,
                    capture_output=True,
                    env=self._base_env(stub, tmp_base, BOLT_LOG_ROTATOR_PYTHON=sys.executable),
                    check=False,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                return argv_file.read_text(encoding="utf-8").splitlines()

            # 1. Missing .venv-ios/bin/python omits --add-dir
            argv_missing = run_once()
            self.assertIn("--allow-all-paths", argv_missing)
            self.assertNotIn("--add-dir", argv_missing)

            # 2. In-repo .venv-ios/bin/python omits --add-dir
            in_repo_bin = fake_repo / ".venv-ios" / "bin"
            in_repo_bin.mkdir(parents=True)
            in_repo_py = in_repo_bin / "python"
            in_repo_py.write_text("#!/bin/sh\n", encoding="utf-8")
            in_repo_py.chmod(0o755)
            argv_in_repo = run_once()
            self.assertIn("--allow-all-paths", argv_in_repo)
            self.assertNotIn("--add-dir", argv_in_repo)

            # 3. External symlinked .venv-ios/bin/python passes --add-dir <toolchain-root>
            external_root = root / "external_uv" / "cpython-3.12"
            (external_root / "bin").mkdir(parents=True)
            external_py = external_root / "bin" / "python3.12"
            external_py.write_text("#!/bin/sh\n", encoding="utf-8")
            external_py.chmod(0o755)
            in_repo_py.unlink()
            in_repo_py.symlink_to(external_py)

            argv_external = run_once()
            self.assertIn("--allow-all-paths", argv_external)
            add_dir_idx = argv_external.index("--add-dir")
            self.assertEqual(argv_external[add_dir_idx + 1], str(external_root.resolve()))


if __name__ == "__main__":
    unittest.main()
