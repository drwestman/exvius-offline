"""Tests for scripts/run_bolt_nightly.sh."""

import json
import os
from pathlib import Path
import select
import signal
import stat
import subprocess
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPO_ROOT / "scripts" / "run_bolt_nightly.sh"


class BoltNightlyRunnerTests(unittest.TestCase):
    def _write_stub(self, directory: Path, body: str) -> Path:
        stub = directory / "stub_codex.sh"
        stub.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + body, encoding="utf-8")
        stub.chmod(0o755)
        return stub

    def _base_env(
        self, stub: Path, tmp_base: Path, output_last_message: Path, **overrides: str
    ) -> dict[str, str]:
        env = dict(os.environ)
        env.update(
            {
                "CODEX_BIN": str(stub),
                "TMPDIR_BASE": str(tmp_base),
                "CODEX_OUTPUT_LAST_MESSAGE": str(output_last_message),
            }
        )
        env.update(overrides)
        return env

    def test_normal_execution_flags_stdin_banners_and_tmpdir_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
            record_file = root / "record.json"
            stub = self._write_stub(
                root,
                f"""
python3 -c '
import json, os, stat, sys
tmpdir, record_path, *argv = sys.argv[1:]
mode = stat.S_IMODE(os.stat(tmpdir).st_mode)
stdin_data = sys.stdin.read()
with open(os.path.join(tmpdir, "artifact.txt"), "w", encoding="utf-8") as fh:
    fh.write("temp")
with open(record_path, "w", encoding="utf-8") as fh:
    json.dump({{"tmpdir": tmpdir, "mode": mode, "argv": argv, "stdin": stdin_data}}, fh)
' "$TMPDIR" "{record_file}" "$@"
echo "stub-ok"
""",
            )
            prompt = "hello codex bolt prompt\nline two\n"
            res = subprocess.run(
                [str(RUNNER)],
                input=prompt,
                text=True,
                capture_output=True,
                env=self._base_env(stub, tmp_base, output_last),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("start=", res.stdout)
            self.assertIn("model=gpt-6-luna", res.stdout)
            self.assertIn("reasoning_effort=max", res.stdout)
            self.assertIn("hard_timeout=3000s", res.stdout)
            self.assertIn("stub-ok", res.stdout)
            self.assertIn("end=", res.stdout)
            self.assertIn("exit=0", res.stdout)
            self.assertIn("elapsed=", res.stdout)

            rec = json.loads(record_file.read_text(encoding="utf-8"))
            self.assertEqual(rec["mode"], 0o700)
            self.assertEqual(rec["stdin"], prompt)
            self.assertEqual(
                rec["argv"],
                [
                    "-m",
                    "gpt-6-luna",
                    "-c",
                    'model_reasoning_effort="max"',
                    "--ask-for-approval",
                    "never",
                    "--sandbox",
                    "workspace-write",
                    "exec",
                    "--cd",
                    "/Users/david/Projects/exvius-offline",
                    "--color",
                    "never",
                    "--output-last-message",
                    str(output_last),
                    "-",
                ],
            )
            self.assertFalse(Path(rec["tmpdir"]).exists(), "per-run TMPDIR was not removed")
            self.assertEqual(list(tmp_base.iterdir()), [])

    def test_codex_env_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            custom_cd = root / "workspace"
            custom_cd.mkdir()
            custom_output = root / "custom-logs" / "summary.md"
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
                    custom_output,
                    CODEX_MODEL="gpt-6-custom",
                    CODEX_REASONING_EFFORT="high",
                    CODEX_CD=str(custom_cd),
                ),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("model=gpt-6-custom", res.stdout)
            self.assertIn("reasoning_effort=high", res.stdout)
            lines = argv_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                lines,
                [
                    "-m",
                    "gpt-6-custom",
                    "-c",
                    'model_reasoning_effort="high"',
                    "--ask-for-approval",
                    "never",
                    "--sandbox",
                    "workspace-write",
                    "exec",
                    "--cd",
                    str(custom_cd),
                    "--color",
                    "never",
                    "--output-last-message",
                    str(custom_output),
                    "-",
                ],
            )

    def test_hard_watchdog_sigterm_then_sigkill_escalation_and_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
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
                    output_last,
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

    def _assert_external_signal_exits_promptly(
        self, sig: signal.Signals, sig_name: str, expected_exit_code: int
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
            ready_file = root / "ready"
            sig_file = root / f"got_{sig_name.lower()}"
            stub = self._write_stub(
                root,
                f"""
trap 'touch "{sig_file}"; exit 0' {sig_name}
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
                    env=self._base_env(
                        stub,
                        tmp_base,
                        output_last,
                        HARD_TIMEOUT_SECONDS="30",
                        GRACE_SECONDS="4",
                    ),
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
                proc.send_signal(sig)
                proc.wait(timeout=5)
                elapsed = time.monotonic() - t0
                assert proc.stdout is not None and proc.stderr is not None
                stdout = proc.stdout.read()
                stderr = proc.stderr.read()
                proc.stdout.close()
                proc.stderr.close()

                self.assertEqual(proc.returncode, expected_exit_code, stderr)
                self.assertLess(
                    elapsed,
                    1.5,
                    f"runner waited grace period instead of exiting promptly ({elapsed:.3f}s)",
                )
                self.assertTrue(sig_file.exists(), f"SIG{sig_name} was not forwarded to stub")
                self.assertIn(f"received {sig_name}; forwarding", stderr)
                self.assertIn(f"exit={expected_exit_code}", stdout)
                self.assertEqual(list(tmp_base.iterdir()), [])
                ready_fds, _, _ = select.select([r_fd], [], [], 1.0)
                self.assertEqual(ready_fds, [r_fd], "lingering child kept inherited pipe open")
                self.assertEqual(os.read(r_fd, 1), b"")
            finally:
                os.close(r_fd)

    def test_external_sigterm_exits_promptly_and_cleans_up(self) -> None:
        self._assert_external_signal_exits_promptly(signal.SIGTERM, "TERM", 143)

    def test_external_sigint_exits_promptly_and_cleans_up(self) -> None:
        self._assert_external_signal_exits_promptly(signal.SIGINT, "INT", 130)

    def test_external_sigterm_escalates_to_sigkill_when_stub_ignores_term(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
            ready_file = root / "ready"
            stub = self._write_stub(
                root,
                f"""
trap '' TERM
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
                env=self._base_env(
                    stub,
                    tmp_base,
                    output_last,
                    HARD_TIMEOUT_SECONDS="30",
                    GRACE_SECONDS="0.3",
                ),
            )
            assert proc.stdin is not None
            proc.stdin.write("prompt")
            proc.stdin.close()

            deadline = time.monotonic() + 5.0
            while not ready_file.exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(ready_file.exists())

            proc.send_signal(signal.SIGTERM)
            proc.wait(timeout=5)
            assert proc.stdout is not None and proc.stderr is not None
            stdout = proc.stdout.read()
            stderr = proc.stderr.read()
            proc.stdout.close()
            proc.stderr.close()

            self.assertEqual(proc.returncode, 143, stderr)
            self.assertIn("sending SIGKILL", stderr)
            self.assertIn("exit=143", stdout)
            self.assertEqual(list(tmp_base.iterdir()), [])

    def test_fast_exit_leaves_no_lingering_watchdog_sleep(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
            stub = self._write_stub(root, "exit 0\n")
            marker_timeout = "619"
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
                    env=self._base_env(
                        stub, tmp_base, output_last, HARD_TIMEOUT_SECONDS=marker_timeout
                    ),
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
                self.assertEqual(
                    ready_fds, [r_fd], "lingering watchdog/sleep kept inherited pipe open"
                )
                self.assertEqual(os.read(r_fd, 1), b"")

                pgrep = subprocess.run(
                    ["pgrep", "-f", f"sleep {marker_timeout}"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if pgrep.returncode != 3:
                    self.assertEqual(
                        pgrep.returncode, 1, f"lingering watchdog sleep: {pgrep.stdout}"
                    )
            finally:
                os.close(r_fd)

    def test_bolt_log_dir_unset_preserves_stdout_and_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
            stub = self._write_stub(
                root,
                'echo "codex-stdout"\necho "codex-stderr" >&2\n',
            )
            env = self._base_env(stub, tmp_base, output_last)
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
            self.assertIn("codex-stdout", res.stdout)
            self.assertIn("end=", res.stdout)
            self.assertIn("codex-stderr", res.stderr)

    def test_bolt_log_dir_set_rotates_prior_logs_and_preserves_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            log_dir = root / "Bolt"
            log_dir.mkdir(mode=0o700)
            output_last = log_dir / "latest-summary.md"
            output_last.write_text("# previous summary\n", encoding="utf-8")

            ny_tz = ZoneInfo("America/New_York")
            yesterday = (datetime.now(tz=ny_tz) - timedelta(days=1)).replace(
                hour=2, minute=0, second=0, microsecond=0
            )
            expired_day = (datetime.now(tz=ny_tz) - timedelta(days=20)).date()

            old_run = log_dir / "run.log"
            old_err = log_dir / "error.log"
            expired_archive = log_dir / f"error.{expired_day.isoformat()}.log"
            old_run.write_text("prior codex run\n", encoding="utf-8")
            old_err.write_text("prior codex err\n", encoding="utf-8")
            expired_archive.write_text("expired\n", encoding="utf-8")
            os.utime(old_run, (yesterday.timestamp(), yesterday.timestamp()))
            os.utime(old_err, (yesterday.timestamp(), yesterday.timestamp()))

            stub = self._write_stub(
                root,
                'echo "fresh-codex-stdout"\necho "fresh-codex-stderr" >&2\n',
            )
            res = subprocess.run(
                [str(RUNNER)],
                input="prompt",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    output_last,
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
            self.assertEqual(archived_run.read_text(encoding="utf-8"), "prior codex run\n")
            self.assertEqual(archived_err.read_text(encoding="utf-8"), "prior codex err\n")
            self.assertFalse(expired_archive.exists())
            self.assertTrue(output_last.exists())
            self.assertEqual(output_last.read_text(encoding="utf-8"), "# previous summary\n")

            new_run_text = (log_dir / "run.log").read_text(encoding="utf-8")
            new_err_text = (log_dir / "error.log").read_text(encoding="utf-8")
            self.assertIn("start=", new_run_text)
            self.assertIn("fresh-codex-stdout", new_run_text)
            self.assertIn("end=", new_run_text)
            self.assertIn("fresh-codex-stderr", new_err_text)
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
            output_last = root / "logs" / "latest-summary.md"
            prompt_capture = root / "captured_prompt.txt"
            stub = self._write_stub(
                root,
                f'cat > "{prompt_capture}"\n',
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
                            output_last,
                            NIGHTLY_PROMPT_MODE="alternate",
                            NIGHTLY_DATE=day_str,
                            TZ="America/New_York",
                        ),
                        check=False,
                    )
                    self.assertEqual(res.returncode, 0, res.stderr)
                    self.assertIn(f"persona={expected_persona}", res.stdout)
                    self.assertEqual(prompt_capture.read_text(encoding="utf-8"), expected_text)

    def test_prompt_override_precedence_and_missing_file_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmp_base = root / "tmp_base"
            tmp_base.mkdir()
            output_last = root / "logs" / "latest-summary.md"
            prompt_capture = root / "captured_prompt.txt"
            custom_prompt = root / "custom-scout.md"
            custom_prompt.write_text("custom scout override\n", encoding="utf-8")
            stub = self._write_stub(
                root,
                f'cat > "{prompt_capture}"\n',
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
                    output_last,
                    NIGHTLY_PROMPT_FILE=str(custom_prompt),
                    NIGHTLY_PERSONA="bolt",
                    NIGHTLY_PROMPT_MODE="alternate",
                    NIGHTLY_DATE="2026-12-14",
                ),
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("persona=bolt", res.stdout)
            self.assertEqual(prompt_capture.read_text(encoding="utf-8"), "custom scout override\n")

            # NIGHTLY_PERSONA wins over NIGHTLY_PROMPT_MODE
            res_persona = subprocess.run(
                [str(RUNNER)],
                input="ignored stdin",
                text=True,
                capture_output=True,
                env=self._base_env(
                    stub,
                    tmp_base,
                    output_last,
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
                    output_last,
                    NIGHTLY_PROMPT_FILE=str(root / "does-not-exist.md"),
                ),
                check=False,
            )
            self.assertNotEqual(res_missing.returncode, 0)
            self.assertIn("prompt file missing or empty", res_missing.stderr)


if __name__ == "__main__":
    unittest.main()
