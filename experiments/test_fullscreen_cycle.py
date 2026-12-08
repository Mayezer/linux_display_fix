"""Boundary checks that never connect to the desktop or mutate game windows."""
import contextlib
import copy
import ctypes as C
import io
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import fullscreen_cycle as poc


class ValidationGuards(unittest.TestCase):
    def test_missing_user_declarations_refuse_before_opening_display(self):
        for flags in ([], ["--confirm-home"], ["--confirm-healthy"]):
            with self.subTest(flags=flags), patch("sys.argv", ["poc", "--validate-dota", *flags]), patch.object(poc, "X11") as constructor:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = poc.main()
                self.assertEqual(code, 2)
                self.assertIn("requires both", json.loads(output.getvalue())["error"])
                constructor.assert_not_called()

    def test_missing_pilot_declarations_refuse_before_opening_display(self):
        for flags in ([], ["--confirm-home"], ["--confirm-defect"], ["--confirm-home", "--confirm-healthy"]):
            with self.subTest(flags=flags), patch("sys.argv", ["poc", "--pilot-dota", *flags]), patch.object(poc, "X11") as constructor:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = poc.main()
                self.assertEqual(code, 2)
                self.assertIn("requires both", json.loads(output.getvalue())["error"])
                constructor.assert_not_called()

    def test_conflicting_visual_declarations_refuse_before_display(self):
        flags = ["poc", "--pilot-dota", "--confirm-home", "--confirm-defect", "--confirm-healthy"]
        with patch("sys.argv", flags), patch.object(poc, "X11") as constructor, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                poc.main()
            self.assertEqual(error.exception.code, 2)
            constructor.assert_not_called()

    def test_pilot_execution_error_does_not_claim_no_correction_was_tested(self):
        flags = ["poc", "--pilot-dota", "--confirm-home", "--confirm-defect"]
        x = SimpleNamespace(close=Mock())
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, patch("sys.argv", flags), patch.object(poc, "X11", return_value=x), patch.object(poc.tempfile, "mkdtemp", return_value=directory), patch.object(poc, "run_dota_attempt", side_effect=OSError("Report write failed")) as run, contextlib.redirect_stdout(output):
            self.assertEqual(poc.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["game_correction"], "inconclusive")
        run.assert_called_once()
        x.close.assert_called_once()

    def test_finder_requires_one_verified_target(self):
        for windows in ([], [101, 102]):
            x = SimpleNamespace(root=1, verify=Mock())
            def prop(window, name):
                if window == 1:
                    return windows
                return {"WM_CLASS": b"dota2\0dota2\0", "_NET_WM_PID": [200 + window]}[name]
            x.prop = prop
            with self.subTest(windows=windows), patch.object(poc, "process_start", return_value=500):
                with self.assertRaisesRegex(poc.Refused, "Exactly one"):
                    poc.find_dota(x)

    def test_finder_preserves_process_start_identity(self):
        x = SimpleNamespace(root=1, verify=Mock())
        x.prop = lambda window, name: [101] if window == 1 else {"WM_CLASS": b"dota2\0dota2\0", "_NET_WM_PID": [200]}[name]
        with patch.object(poc, "process_start", return_value=500):
            identity = poc.find_dota(x)
        self.assertEqual(identity, {"kind": poc.DOTA_SCOPE, "window": 101, "pid": 200, "start_ticks": 500})
        x.verify.assert_called_once_with(identity)

    def target_reader(self):
        x = object.__new__(poc.X11)
        x.prop = Mock(side_effect=lambda window, name: {"WM_CLASS": b"dota2\0dota2\0", "_NET_WM_PID": [200]}[name])
        return x

    def test_dota_verification_uses_comm_and_does_not_need_fixture_token(self):
        for scope in poc.DOTA_SCOPES:
            x = self.target_reader()
            identity = {"kind": scope, "window": 101, "pid": 200, "start_ticks": 500}
            with self.subTest(scope=scope), patch.object(poc, "process_start", return_value=500), patch.object(Path, "read_text", return_value="dota2\n"):
                x.verify(identity)
            self.assertNotIn("_LDF_RECOVERY_POC_TOKEN", [call.args[1] for call in x.prop.call_args_list])

    def test_reused_pid_and_wrong_process_are_refused(self):
        identity = {"kind": poc.DOTA_SCOPE, "window": 101, "pid": 200, "start_ticks": 500}
        with patch.object(poc, "process_start", return_value=501):
            with self.assertRaisesRegex(poc.Refused, "PID was reused"):
                self.target_reader().verify(identity)
        with patch.object(poc, "process_start", return_value=500), patch.object(Path, "read_text", return_value="other-app\n"):
            with self.assertRaisesRegex(poc.Refused, "not dota2"):
                self.target_reader().verify(identity)

    def test_snapshot_scope_cannot_be_changed(self):
        for document_scope, identity_scope in [("own_fixture_only", poc.DOTA_SCOPE), (poc.DOTA_SCOPE, poc.PILOT_SCOPE), (poc.PILOT_SCOPE, poc.DOTA_SCOPE)]:
            x = SimpleNamespace(verify=Mock())
            document = {"schema": 2, "scope": document_scope, "identity": {"kind": identity_scope}, "attributes": {}}
            with self.subTest(scope=document_scope, kind=identity_scope), self.assertRaisesRegex(poc.Refused, "scopes differ"):
                poc.restore(x, document, 1)
            x.verify.assert_not_called()

    def test_attempt_reports_keep_human_result_pending_and_scopes_separate(self):
        for scope in (poc.DOTA_SCOPE, poc.PILOT_SCOPE):
            x = SimpleNamespace(prop=Mock(return_value=None), atom=lambda name: 330, messages=[])
            identity = {"kind": scope, "window": 101, "pid": 200, "start_ticks": 500}
            correction = "pending_human_confirmation" if scope == poc.PILOT_SCOPE else "not_tested"
            result = {"transition_observed": True, "attributes_restored": True, "primary_error": None, "game_correction": correction}
            with self.subTest(scope=scope), tempfile.TemporaryDirectory() as directory, patch.object(poc, "supported"), patch.object(poc, "find_dota", return_value=identity) as finder, patch.object(poc, "wait_stable"), patch.object(poc, "attempt", return_value=result) as attempt, contextlib.redirect_stdout(io.StringIO()):
                report = poc.run_dota_attempt(x, Path(directory), 3, 30, scope)
                finder.assert_called_once_with(x, scope)
                attempt.assert_called_once()
                self.assertEqual(attempt.call_args.args[1], identity)
                self.assertTrue(report["validation_passed"])
                self.assertEqual(report["game_correction"], correction)
                self.assertEqual(report["human_check_after_attempt"], "pending")
                self.assertEqual(report["pilot_admitted"], scope == poc.PILOT_SCOPE)
                if scope == poc.PILOT_SCOPE:
                    self.assertTrue(report["user_declarations"]["black_band_present"])
                    self.assertNotIn("healthy_image_and_clicks", report["user_declarations"])
                else:
                    self.assertTrue(report["user_declarations"]["healthy_image_and_clicks"])
                    self.assertNotIn("black_band_present", report["user_declarations"])

    def test_server_timestamp_writes_only_to_unmapped_owned_clock(self):
        x = object.__new__(poc.X11)
        x.display, x.root, x.clock_window = 10, 1, 0
        x.verify, x.sync, x.set_prop = Mock(), Mock(), Mock()
        x.atom = Mock(return_value=77)
        def next_event(display, pointer):
            event = C.cast(pointer, C.POINTER(poc.Event)).contents
            event.type = 28
            event.property.window, event.property.atom, event.property.time = 999, 77, 12345
        x.lib = SimpleNamespace(XCreateSimpleWindow=Mock(return_value=999), XSelectInput=Mock(), XPending=Mock(return_value=1), XNextEvent=Mock(side_effect=next_event))
        identity = {"kind": poc.DOTA_SCOPE, "window": 101, "pid": 200, "start_ticks": 500}
        self.assertEqual(x.timestamp(identity), 12345)
        self.assertEqual(x.set_prop.call_args.args[0], 999)
        self.assertNotEqual(x.set_prop.call_args.args[0], identity["window"])


class RecoveryComparison(unittest.TestCase):
    def setUp(self):
        self.before = {
            "geometry": [0, 0, 3440, 1440, 0], "parent": 222,
            "states": [330, 364], "frame_extents": [0, 0, 0, 0],
            "desktop": [1], "wm_state": [1, 0],
            "focus": {"active_window": 101, "input_focus": 101, "focus_revert": 1, "current_desktop": [1]},
            "management": {"root": 890, "listed_as_managed": True, "override_redirect": False, "map_state": 2, "wm_check": [777]},
        }
        self.after = copy.deepcopy(self.before)
        self.after["parent"] = 890
        self.document = {"schema": 2, "scope": "own_fixture_only", "identity": {"window": 101}, "attributes": self.before}

    def reader(self, state):
        return SimpleNamespace(verify=Mock(), atom=lambda name: 330, snapshot=lambda identity: state, fullscreen=Mock(), activate=Mock())

    def test_frame_to_root_recovers_managed_client_and_keeps_parent_difference(self):
        x = self.reader(self.after)
        after = poc.restore(x, self.document, 0.2)
        self.assertEqual(after, self.after)
        self.assertIn("parent", poc.differences(self.before, after))
        self.assertEqual(poc.unrestored(self.document, after), {})
        x.fullscreen.assert_not_called()
        x.activate.assert_not_called()

    def test_parent_change_never_waives_other_attributes_or_management(self):
        changes = [
            ("parent", 999), ("geometry", [0, 0, 3440, 1403, 0]),
            ("states", [330]), ("frame_extents", [0, 0, 37, 0]),
            ("desktop", [2]), ("wm_state", [3, 0]),
            ("focus", dict(self.before["focus"], input_focus=999)),
        ]
        for key, value in changes:
            state = copy.deepcopy(self.after)
            state[key] = value
            with self.subTest(key=key):
                self.assertTrue(poc.unrestored(self.document, state))
        for key, value in [("root", 999), ("listed_as_managed", False), ("override_redirect", True), ("map_state", 0), ("wm_check", [888]), ("wm_check", None)]:
            state = copy.deepcopy(self.after)
            state["management"][key] = value
            with self.subTest(management=key, value=value):
                self.assertTrue(poc.unrestored(self.document, state))

    def test_unmanaged_baseline_refused_before_mutation(self):
        self.before["management"]["listed_as_managed"] = False
        x = self.reader(self.after)
        with self.assertRaises(poc.Refused):
            poc.restore(x, self.document, 0.2)
        x.fullscreen.assert_not_called()
        x.activate.assert_not_called()

    def test_legacy_snapshot_still_requires_original_parent(self):
        self.document["schema"] = 1
        del self.before["management"]
        del self.after["management"]
        with self.assertRaises(TimeoutError):
            poc.restore(self.reader(self.after), self.document, 0.2)
        self.assertIn("parent", poc.unrestored(self.document, self.after))

    def test_game_fault_injection_refused_before_snapshot_or_mutation(self):
        for scope in poc.DOTA_SCOPES:
            x = SimpleNamespace(snapshot=Mock(), fullscreen=Mock())
            with self.subTest(scope=scope), self.assertRaises(poc.Refused), tempfile.TemporaryDirectory() as directory:
                poc.attempt(x, {"kind": scope}, Path(directory), "invalid", 0.2, "client_reframe")
            x.snapshot.assert_not_called()
            x.fullscreen.assert_not_called()

    def test_recovery_timeout_retains_final_state_and_differences(self):
        x = self.reader(self.before)
        with tempfile.TemporaryDirectory() as directory, patch.object(poc, "wait_stable", side_effect=TimeoutError("controlled")), patch.object(poc, "restore", side_effect=TimeoutError("controlled")):
            result = poc.attempt(x, {"window": 101}, Path(directory), "timeout", 0.2)
            self.assertFalse(result["attributes_restored"])
            self.assertEqual(result["after"], self.before)
            self.assertIn("remaining_differences", result)
            self.assertEqual(result["recovery_error"]["type"], "TimeoutError")


if __name__ == "__main__":
    unittest.main()
