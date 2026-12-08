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
from unittest.mock import Mock, patch

import ldf_launch as launch


class StartupObservation(unittest.TestCase):
    def observe(self, directory, inspector, process=(1, 500), related=True, diagnose_only=True):
        descriptor = os.open(os.devnull, os.O_RDONLY)
        with patch.object(launch, "process_info", return_value=process), \
                patch.object(launch, "inspect_dota", side_effect=inspector), \
                patch.object(launch, "belongs_to_launch", return_value=related), \
                patch.object(launch.cycle, "process_start", return_value=500):
            launch.observe(Path(directory), 400, 500, 0.2, descriptor, False, diagnose_only)
        with self.assertRaises(OSError):
            os.fstat(descriptor)
        return json.loads((Path(directory) / "report.json").read_text())

    def test_diagnose_only_does_not_enable_correction(self):
        probe = {"identity": {"pid": 400, "start_ticks": 500}, "scope": "read_only"}
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(launch.cycle, "attempt") as attempt:
            report = self.observe(directory, lambda timeout: (0, probe))
            self.assertEqual(report["reason"], "diagnostic_completed")
            self.assertFalse(report["correction_performed"])
            self.assertEqual(report["home_eligibility"], "unknown")
            attempt.assert_not_called()
            self.assertEqual((Path(directory) / "report.json").stat().st_mode & 0o777, 0o600)

    def automatic_window(self, active_window=101):
        state = {"focus": {"active_window": active_window}, "states": [launch.cycle.FULLSCREEN],
                 "frame_extents": [0, 0, 0, 0], "wm_state": [1, 0],
                 "management": {"root": 890, "listed_as_managed": True,
                                "override_redirect": False, "map_state": 2, "wm_check": [777]}}
        return SimpleNamespace(prop=Mock(return_value=None), atom=lambda name: name,
                               snapshot=Mock(return_value=state), messages=[], close=Mock())

    def test_automatic_cycle_runs_once_even_when_transition_fails(self):
        probe = {"identity": {"window": 101, "pid": 400, "start_ticks": 500}}
        for passed in (True, False):
            x = self.automatic_window()
            def perform(*args):
                x.messages.append({"message": "_NET_WM_STATE", "values": [0]})
                return {"transition_observed": passed, "attributes_restored": True,
                        "primary_error": None if passed else {"type": "TimeoutError"}}
            with self.subTest(passed=passed), tempfile.TemporaryDirectory() as directory, \
                    patch.object(launch.cycle, "X11", return_value=x), \
                    patch.object(launch.cycle, "supported"), \
                    patch.object(launch.cycle, "attempt", side_effect=perform) as attempt:
                report = self.observe(directory, lambda timeout: (0, probe), diagnose_only=False)
            attempt.assert_called_once()
            self.assertEqual(attempt.call_args.args[1]["kind"], launch.cycle.STARTUP_SCOPE)
            self.assertEqual(report["validation_passed"], passed)
            self.assertTrue(report["correction_performed"])
            self.assertEqual(report["game_correction"], "pending_human_confirmation")
            self.assertEqual(report["home_eligibility"], "unknown")
            x.close.assert_called_once()

    def test_unfocused_window_times_out_without_a_cycle_and_closes_connection(self):
        probe = {"identity": {"window": 101, "pid": 400, "start_ticks": 500}}
        x = self.automatic_window(active_window=999)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(launch.cycle, "X11", return_value=x), \
                patch.object(launch.cycle, "supported"), \
                patch.object(launch.cycle, "attempt") as attempt:
            report = self.observe(directory, lambda timeout: (0, probe), diagnose_only=False)
        self.assertEqual(report["reason"], "startup_timeout")
        self.assertFalse(report["correction_performed"])
        attempt.assert_not_called()
        x.close.assert_called_once()

    def test_launch_binding_lost_during_wait_prevents_cycle(self):
        probe = {"identity": {"window": 101, "pid": 400, "start_ticks": 500}}
        x = self.automatic_window()
        def lose_binding(identity):
            launch.belongs_to_launch.return_value = False
            return x.snapshot.return_value
        x.snapshot.side_effect = lose_binding
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(launch.cycle, "X11", return_value=x), \
                patch.object(launch.cycle, "supported"), \
                patch.object(launch.cycle, "attempt") as attempt:
            report = self.observe(directory, lambda timeout: (0, probe), diagnose_only=False)
        self.assertEqual(report["reason"], "startup_refused")
        self.assertFalse(report["correction_performed"])
        attempt.assert_not_called()
        x.close.assert_called_once()

    def test_window_from_another_launch_is_not_attached(self):
        probe = {"identity": {"pid": 400, "start_ticks": 500}}
        with tempfile.TemporaryDirectory() as directory:
            report = self.observe(directory, lambda timeout: (0, probe), related=False, diagnose_only=False)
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

    def test_automatic_mode_is_default_and_diagnose_only_is_forwarded(self):
        for flags in ([], ["--diagnose-only"]):
            with self.subTest(flags=flags), \
                    patch.object(launch, "startup_helper", return_value=(123, Path('/tmp/unused'))) as helper, \
                    patch.object(launch.os, "execvpe") as execute, \
                    contextlib.redirect_stderr(io.StringIO()) as output:
                launch.main([*flags, "--", "game", "-novid"])
            helper.assert_called_once_with(120, True, bool(flags))
            self.assertEqual(json.loads(output.getvalue())["correction_enabled"], not flags)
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
                self.assertEqual(json.loads(stderr)["event"], "startup_helper_skipped")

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
            self.assertEqual(events[0]["event"], "startup_helper_started", events)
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
                self.assertEqual(event["event"], "startup_helper_started", event)
                report_path = Path(event["report"])
                deadline = time.monotonic() + 5
                while not report_path.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                report = json.loads(report_path.read_text())
                self.assertIn(report["reason"], ("display_unavailable", "startup_timeout"))
                self.assertFalse(report["correction_performed"])
                self.assertTrue(report["correction_enabled"])
                self.assertEqual(report["scope"], launch.cycle.STARTUP_SCOPE)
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
