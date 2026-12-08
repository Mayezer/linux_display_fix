"""Guards for the explicitly requested single startup trial; no desktop access."""
import contextlib
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import fullscreen_cycle as cycle
import startup_cycle as trial


class StartupTrial(unittest.TestCase):
    def setUp(self):
        self.identity = {"kind": cycle.STARTUP_SCOPE, "window": 101, "pid": 200, "start_ticks": 500}
        self.state = {"focus": {"active_window": 101}, "states": [cycle.FULLSCREEN],
                      "frame_extents": [0, 0, 0, 0], "wm_state": [1, 0],
                      "management": {"root": 890, "listed_as_managed": True,
                                     "override_redirect": False, "map_state": 2, "wm_check": [777]}}
        self.x = SimpleNamespace(prop=Mock(return_value=None), atom=lambda name: name,
                                 snapshot=Mock(return_value=self.state))

    def test_old_process_is_refused_before_snapshot_or_attempt(self):
        with patch.object(cycle, "find_dota", return_value=self.identity), \
                patch.object(cycle, "attempt") as attempt:
            with self.assertRaisesRegex(cycle.Refused, "predates"):
                trial.run(self.x, Path("unused"), 501, 1)
        self.x.snapshot.assert_not_called()
        attempt.assert_not_called()

    def test_ambiguous_target_is_refused_without_attempt(self):
        with patch.object(cycle, "find_dota", side_effect=cycle.Refused("found 2")), \
                patch.object(cycle, "attempt") as attempt:
            with self.assertRaises(cycle.Refused):
                trial.run(self.x, Path("unused"), 499, 1)
        attempt.assert_not_called()

    def test_loading_window_gets_one_attempt_without_home_declarations_or_retry(self):
        result = {"transition_observed": False, "primary_error": {"type": "TimeoutError"}}
        with patch.object(cycle, "find_dota", side_effect=[
                cycle.Refused("Exactly one verified Dota 2 window is required; found 0"), self.identity]), \
                patch.object(cycle, "attempt", return_value=result) as attempt, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertIs(trial.run(self.x, Path("unused"), 499, 1), result)
        attempt.assert_called_once_with(self.x, self.identity, Path("unused"), "dota-startup", 3.0)

    def test_no_active_fullscreen_window_does_not_attempt(self):
        self.state["focus"]["active_window"] = 999
        with patch.object(cycle, "find_dota", return_value=self.identity), \
                patch.object(cycle, "attempt") as attempt:
            with self.assertRaises(TimeoutError):
                trial.run(self.x, Path("unused"), 499, 0.2)
        attempt.assert_not_called()

    def test_startup_scope_cannot_generate_manual_home_or_health_declarations(self):
        with self.assertRaisesRegex(cycle.Refused, "Manual validation"):
            cycle.run_dota_attempt(self.x, Path("unused"), 3, 30, cycle.STARTUP_SCOPE)

    def test_novid_in_actual_process_refuses_intro_trial_before_snapshot_or_cycle(self):
        with patch.object(cycle, "find_dota", return_value=self.identity), \
                patch.object(Path, "read_bytes", return_value=b'dota2\0-novid\0'), \
                patch.object(cycle, "attempt") as attempt:
            with self.assertRaisesRegex(cycle.Refused, "without -novid"):
                trial.run(self.x, Path("unused"), 499, 1, require_no_novid=True)
        self.x.snapshot.assert_not_called()
        attempt.assert_not_called()

    def test_intro_trial_records_verified_novid_absence_after_one_cycle(self):
        with patch.object(cycle, "find_dota", return_value=self.identity), \
                patch.object(Path, "read_bytes", return_value=b'dota2\0-prewarm_panorama\0'), \
                patch.object(cycle, "attempt", return_value={}) as attempt, \
                contextlib.redirect_stdout(io.StringIO()):
            result = trial.run(self.x, Path("unused"), 499, 1, require_no_novid=True)
        self.assertIs(result['novid_present'], False)
        attempt.assert_called_once()


if __name__ == "__main__":
    unittest.main()
