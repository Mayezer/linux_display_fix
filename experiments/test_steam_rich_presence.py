"""Privacy and lifecycle boundaries with a fake SDK; never connect to Steam."""
import json
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import steam_rich_presence as probe


def fake_api(keys=(), values=None, app_id=570, account=123456789):
    values = {} if values is None else values
    api = SimpleNamespace()
    for name, value in {
        "SteamAPI_IsSteamRunning": True, "SteamAPI_InitFlat": 0,
        "SteamAPI_Shutdown": None, "SteamAPI_RunCallbacks": None,
        "SteamAPI_SteamFriends_v018": 1, "SteamAPI_SteamUser_v023": 2,
        "SteamAPI_SteamUtils_v010": 3, "SteamAPI_ISteamUtils_GetAppID": app_id,
        "SteamAPI_ISteamUser_GetSteamID": account, "SteamAPI_ISteamUser_BLoggedOn": True,
        "SteamAPI_ISteamFriends_RequestFriendRichPresence": None,
        "SteamAPI_ISteamFriends_GetFriendRichPresenceKeyCount": len(keys),
    }.items():
        setattr(api, name, Mock(return_value=value))
    api.SteamAPI_ISteamFriends_GetFriendRichPresenceKeyByIndex = Mock(
        side_effect=lambda friends, subject, index: keys[index])
    api.SteamAPI_ISteamFriends_GetFriendRichPresence = Mock(
        side_effect=lambda friends, subject, key: values.get(key, b""))
    return api


class PresenceBoundaries(unittest.TestCase):
    def test_only_own_account_and_selected_state_values_are_read(self):
        account = 123456789
        api = fake_api(
            (b"steam_display", b"connect", b"steam_player_group", b"status"),
            {b"steam_display": b"#DotaRP_Menu", b"status": b"PRIVATE_NAME_VALUE"},
            account=account,
        )
        report = probe.read_presence(api, sample_count=1, interval=0)
        self.assertEqual(report["status"], "connected_with_keys")
        self.assertEqual(report["home_eligibility"], "unknown")
        self.assertEqual(report["freshness"], "unverified_cache_possible")
        self.assertNotIn(str(account), json.dumps(report))
        self.assertNotIn("PRIVATE_NAME_VALUE", json.dumps(report))
        reads = api.SteamAPI_ISteamFriends_GetFriendRichPresence.call_args_list
        self.assertEqual([call.args[2] for call in reads], [b"steam_display", b"status"])
        self.assertTrue(all(call.args[1] == account for call in reads))
        api.SteamAPI_ISteamFriends_RequestFriendRichPresence.assert_called_once_with(1, account)
        api.SteamAPI_Shutdown.assert_called_once()
        self.assertTrue(report["sdk_shutdown_completed"])

    def test_no_steam_client_does_not_initialize_or_query(self):
        api = fake_api()
        api.SteamAPI_IsSteamRunning.return_value = False
        report = probe.read_presence(api, sample_count=1)
        self.assertEqual(report["status"], "steam_unavailable")
        api.SteamAPI_InitFlat.assert_not_called()
        api.SteamAPI_ISteamUser_GetSteamID.assert_not_called()

    def test_wrong_app_context_is_refused_before_reading_account(self):
        api = fake_api(app_id=999)
        report = probe.read_presence(api, sample_count=1)
        self.assertEqual(report["status"], "wrong_app_context")
        api.SteamAPI_ISteamUser_GetSteamID.assert_not_called()
        api.SteamAPI_ISteamFriends_RequestFriendRichPresence.assert_not_called()
        api.SteamAPI_Shutdown.assert_called_once()

    def test_missing_account_is_not_replaced_by_an_arbitrary_steam_id(self):
        api = fake_api(account=0)
        report = probe.read_presence(api, sample_count=1)
        self.assertEqual(report["status"], "own_account_unavailable")
        api.SteamAPI_ISteamFriends_GetFriendRichPresenceKeyCount.assert_not_called()
        self.assertTrue(report["sdk_shutdown_completed"])

    def test_empty_presence_never_means_home(self):
        api = fake_api()
        report = probe.read_presence(api, sample_count=1)
        self.assertEqual(report["status"], "connected_no_presence")
        self.assertEqual(report["home_eligibility"], "unknown")
        self.assertFalse(report["correction_performed"])
        self.assertEqual(report["samples"][0]["state_candidates"], {})

    def test_unexpected_count_stops_enumeration_and_shuts_down(self):
        api = fake_api()
        api.SteamAPI_ISteamFriends_GetFriendRichPresenceKeyCount.return_value = 10000
        report = probe.read_presence(api, sample_count=1)
        self.assertEqual(report["status"], "sdk_query_failed")
        api.SteamAPI_ISteamFriends_GetFriendRichPresenceKeyByIndex.assert_not_called()
        self.assertTrue(report["sdk_shutdown_completed"])

    def test_native_connection_failure_does_not_continue(self):
        api = fake_api()
        api.SteamAPI_InitFlat.return_value = 2
        report = probe.read_presence(api, sample_count=1)
        self.assertEqual(report["status"], "sdk_initialization_failed")
        api.SteamAPI_SteamFriends_v018.assert_not_called()
        api.SteamAPI_Shutdown.assert_not_called()


class WorkerBoundaries(unittest.TestCase):
    def test_invalid_native_library_exits_and_removes_temporary_app_context(self):
        with tempfile.TemporaryDirectory() as root:
            library = Path(root) / "invalid.so"
            library.write_bytes(b"Not a native library")
            directory = Path(root) / "report"
            directory.mkdir(mode=0o700)
            with patch.object(probe.tempfile, "mkdtemp", return_value=str(directory)):
                with redirect_stdout(io.StringIO()):
                    result = probe.main(["--library", str(library)])
            report = json.loads((directory / "report.json").read_text())
            self.assertEqual(result, 2)
            self.assertEqual(report["status"], "sdk_load_or_query_failed")
            self.assertEqual(report["worker_exit_code"], 2)
            self.assertFalse((directory / "steam_appid.txt").exists())
            self.assertEqual((directory / "report.json").stat().st_mode & 0o777, 0o600)

    def test_deadline_keeps_environment_private_and_cleans_app_file(self):
        with tempfile.TemporaryDirectory() as root:
            library = Path(root) / "unused.so"
            library.write_bytes(b"Never loaded")
            directory = Path(root) / "report"
            directory.mkdir(mode=0o700)
            original_environment = dict(os.environ)

            def timeout(command, **kwargs):
                self.assertEqual(kwargs["timeout"], 10)
                self.assertEqual(kwargs["stdout"], subprocess.DEVNULL)
                self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
                self.assertEqual(kwargs["env"]["SteamAppId"], "570")
                self.assertEqual((directory / "steam_appid.txt").read_text().strip(), "570")
                raise subprocess.TimeoutExpired(command, kwargs["timeout"])

            with patch.object(probe.tempfile, "mkdtemp", return_value=str(directory)):
                with patch.object(probe.subprocess, "run", side_effect=timeout):
                    with redirect_stdout(io.StringIO()):
                        result = probe.main(["--library", str(library)])
            report = json.loads((directory / "report.json").read_text())
            self.assertEqual(result, 2)
            self.assertEqual(report["status"], "worker_timeout")
            self.assertFalse(report["sdk_shutdown_completed"])
            self.assertFalse((directory / "steam_appid.txt").exists())
            self.assertEqual(dict(os.environ), original_environment)


if __name__ == "__main__":
    unittest.main()
