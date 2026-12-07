"""Startup guards and real process lifecycle, without a game or desktop connection."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import ldf_launch as launch


class StartupObservation(unittest.TestCase):
    def observe(self, directory, inspector, process=(1, 500), related=True):
        descriptor = os.open(os.devnull, os.O_RDONLY)
        with patch.object(launch, "process_info", return_value=process), \
                patch.object(launch, "inspect_dota", side_effect=inspector), \
                patch.object(launch, "belongs_to_launch", return_value=related), \
                patch.object(launch.cycle, "process_start", return_value=500):
            launch.observe(Path(directory), 400, 500, 0.2, descriptor, False)
        with self.assertRaises(OSError):
            os.fstat(descriptor)
        return json.loads((Path(directory) / "report.json").read_text())

    def test_identified_window_does_not_enable_correction(self):
        probe = {"identity": {"pid": 400, "start_ticks": 500}, "scope": "read_only"}
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(launch.cycle, "attempt") as attempt:
            report = self.observe(directory, lambda timeout: (0, probe))
            self.assertEqual(report["reason"], "home_signal_unavailable")
            self.assertFalse(report["correction_performed"])
            self.assertEqual(report["home_eligibility"], "unknown")
            attempt.assert_not_called()
            self.assertEqual((Path(directory) / "report.json").stat().st_mode & 0o777, 0o600)

    def test_window_from_another_launch_is_not_attached(self):
        probe = {"identity": {"pid": 400, "start_ticks": 500}}
        with tempfile.TemporaryDirectory() as directory:
            report = self.observe(directory, lambda timeout: (0, probe), related=False)
        self.assertEqual(report["reason"], "target_not_bound_to_launch")
        self.assertNotIn("diagnostic", report)

    def test_missing_window_expires_instead_of_authorizing_an_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            started = time.monotonic()
            report = self.observe(directory, lambda timeout: (
                2, {"error": "Exactly one verified Dota 2 window is required; found 0"}))
        self.assertEqual(report["reason"], "startup_timeout")
        self.assertLess(time.monotonic() - started, 1)
        self.assertFalse(report["correction_performed"])

    def test_exited_or_reused_launch_process_stops_before_inspection(self):
        for process in (None, (1, 501)):
            with self.subTest(process=process), tempfile.TemporaryDirectory() as directory:
                report = self.observe(directory, lambda timeout: self.fail("Unexpected probe"), process=process)
            self.assertEqual(report["reason"], "launch_process_exited")

    def test_process_ancestry_requires_original_start_time(self):
        records = {601: (400, 900), 400: (1, 500)}
        with patch.object(launch, "process_info", side_effect=records.get):
            self.assertTrue(launch.belongs_to_launch(601, 400, 500))
            self.assertFalse(launch.belongs_to_launch(601, 400, 501))
            self.assertFalse(launch.belongs_to_launch(999, 400, 500))

    def test_probe_only_invokes_read_only_mode_with_a_timeout(self):
        with patch.object(launch.subprocess, "run", return_value=SimpleNamespace(
                returncode=2, stdout='{"error":"X11 connection unavailable"}')) as run:
            self.assertEqual(launch.inspect_dota(0.25)[0], 2)
        self.assertEqual(run.call_args.args[0][-1], "--inspect-dota")
        self.assertEqual(run.call_args.kwargs["timeout"], 0.25)

    def test_diagnostic_setup_failure_still_forwards_game(self):
        with patch.object(launch, "startup_helper", side_effect=OSError("controlled")), \
                patch.object(launch.os, "execvpe") as execute, \
                contextlib.redirect_stderr(io.StringIO()):
            launch.main(["--", "game", "-novid"])
        self.assertEqual(execute.call_args.args[:2], ("game", ["game", "-novid"]))

    def test_an_existing_helper_lock_prevents_duplicate_startup(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(launch.tempfile, "gettempdir", return_value=directory), \
                patch.object(launch.cycle, "require_game_closed"), \
                patch.object(launch.cycle, "process_start", return_value=500), \
                patch.dict(os.environ, {"DISPLAY": "ldf-invalid-display"}):
            lock = Path(directory) / ("ldf-startup-" + str(os.getuid()) + ".lock")
            descriptor = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
            try:
                launch.fcntl.flock(descriptor, launch.fcntl.LOCK_EX | launch.fcntl.LOCK_NB)
                with self.assertRaisesRegex(launch.cycle.Refused, "already running"):
                    launch.startup_helper(0.2, False)
            finally:
                os.close(descriptor)

    def test_startup_lock_cannot_follow_a_symlink(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(launch.tempfile, "gettempdir", return_value=directory), \
                patch.object(launch.cycle, "require_game_closed"), \
                patch.object(launch.cycle, "process_start", return_value=500), \
                patch.dict(os.environ, {"DISPLAY": "ldf-invalid-display"}):
            target = Path(directory) / "untouched"
            target.write_text("original")
            lock = Path(directory) / ("ldf-startup-" + str(os.getuid()) + ".lock")
            lock.symlink_to(target)
            with self.assertRaises(OSError):
                launch.startup_helper(0.2, False)
            self.assertEqual(target.read_text(), "original")


class LaunchLifecycle(unittest.TestCase):
    def command(self, *arguments):
        return [sys.executable, str(Path(launch.__file__).resolve()), *arguments]

    def environment(self, directory, display=None):
        environment = dict(os.environ, TMPDIR=directory, PYTHONDONTWRITEBYTECODE="1")
        environment.pop("DISPLAY", None)
        environment.pop("WAYLAND_DISPLAY", None)
        if display is not None:
            environment["DISPLAY"] = display
        return environment

    def test_exec_preserves_pid_exit_status_and_literal_arguments_with_and_without_novid(self):
        for flags in ([], ["-novid"]):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as directory:
                marker = Path(directory) / "must-not-exist"
                arguments = ["space in argument", "$(touch " + str(marker) + ")", ";exit 1", *flags]
                code = "import json,os,sys; print(json.dumps([os.getpid(),sys.argv[1:]])); sys.exit(7)"
                process = subprocess.Popen(self.command("--", sys.executable, "-c", code, *arguments),
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    env=self.environment(directory))
                stdout, stderr = process.communicate(timeout=5)
                self.assertEqual(process.returncode, 7, stderr)
                self.assertEqual(json.loads(stdout), [process.pid, arguments])
                self.assertFalse(marker.exists())
                self.assertEqual(json.loads(stderr)["event"], "startup_diagnostic_skipped")

    def test_missing_game_command_is_reported_without_a_helper(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(self.command("--", "/nonexistent/ldf-test-game"),
                capture_output=True, text=True, env=self.environment(directory), timeout=5)
        self.assertEqual(result.returncode, 127)
        self.assertEqual(json.loads(result.stderr.splitlines()[-1])["event"], "game_launch_failed")

    def test_invalid_deadline_is_refused_before_launch(self):
        for timeout in ("nan", "inf", "0", "301"):
            with self.subTest(timeout=timeout), tempfile.TemporaryDirectory() as directory:
                result = subprocess.run(self.command("--startup-timeout", timeout, "--", sys.executable),
                    capture_output=True, text=True, env=self.environment(directory), timeout=5)
                self.assertEqual(result.returncode, 2)

    def test_failed_game_exec_releases_the_started_helper_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(self.command("--", "/nonexistent/ldf-test-game"),
                capture_output=True, text=True,
                env=self.environment(directory, display="ldf-invalid-display"), timeout=5)
            self.assertEqual(result.returncode, 127)
            events = [json.loads(line) for line in result.stderr.splitlines()]
            self.assertEqual(events[0]["event"], "startup_diagnostic_started", events)
            lock = Path(directory) / ("ldf-startup-" + str(os.getuid()) + ".lock")
            descriptor = os.open(lock, os.O_RDWR)
            try:
                deadline = time.monotonic() + 2
                while True:
                    try:
                        launch.fcntl.flock(descriptor, launch.fcntl.LOCK_EX | launch.fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:
                            self.fail("Startup helper still owns the lock after exec failure")
                        time.sleep(0.02)
            finally:
                os.close(descriptor)

    def test_helper_finishes_while_owned_dummy_game_keeps_running(self):
        with tempfile.TemporaryDirectory() as directory:
            code = "import time; time.sleep(10)"
            game = subprocess.Popen(self.command("--startup-timeout", "0.4", "--", sys.executable, "-c", code),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                env=self.environment(directory, display="ldf-invalid-display"))
            try:
                event = json.loads(game.stderr.readline())
                self.assertEqual(event["event"], "startup_diagnostic_started", event)
                report_path = Path(event["report"])
                deadline = time.monotonic() + 5
                while not report_path.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                report = json.loads(report_path.read_text())
                self.assertIn(report["reason"], ("display_unavailable", "startup_timeout"))
                self.assertFalse(report["correction_performed"])
                self.assertIsNone(game.poll())
                # The finite helper is reparented outside the game before exec.
                helper = launch.process_info(event["helper_pid"])
                if helper is not None:
                    self.assertNotEqual(helper[0], game.pid)
                def helper_running():
                    try:
                        raw = (Path("/proc") / str(event["helper_pid"]) / "stat").read_text()
                        return raw[raw.rfind(")") + 2:].split()[0] != "Z"
                    except OSError:
                        return False
                deadline = time.monotonic() + 2
                while helper_running() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertFalse(helper_running(), "Helper outlived its completed report")
            finally:
                game.terminate()
                game.communicate(timeout=5)


if __name__ == "__main__":
    unittest.main()
