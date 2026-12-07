#!/usr/bin/env python3
"""Experimental self-only Steam Rich Presence query; never authorizes correction."""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile
import time

from fullscreen_cycle import write_private

APP_ID = 570
STATE_KEYS = {"steam_display", "state", "game_state", "gamestatus", "status"}
STATE_VALUES = {
    "menu", "mainmenu", "main_menu", "main menu", "idle", "playing",
    "in_game", "ingame", "in game", "searching", "searching_for_match",
    "finding_match", "finding match", "matchmaking", "lobby", "spectating",
    "watching", "reconnecting", "loading", "connecting", "post_game",
    "menu principal", "procurando partida", "em partida",
}


def base_report():
    return {"scope": "steam_presence_self_only", "subject": "current_user",
            "requested_app_id": APP_ID, "home_eligibility": "unknown",
            "correction_performed": False, "freshness": "unverified_cache_possible",
            "game_window_binding": "not_established", "sdk_shutdown_completed": False,
            "samples": []}


def bind_library(path):
    api = C.CDLL(str(path))
    pointer, steam_id = C.c_void_p, C.c_uint64
    # shortcut: this probe targets the installed SDK exports; other versions need ABI checks.
    signatures = {
        "SteamAPI_IsSteamRunning": ([], C.c_bool),
        "SteamAPI_InitFlat": ([pointer], C.c_int),
        "SteamAPI_Shutdown": ([], None),
        "SteamAPI_RunCallbacks": ([], None),
        "SteamAPI_SteamFriends_v018": ([], pointer),
        "SteamAPI_SteamUser_v023": ([], pointer),
        "SteamAPI_SteamUtils_v010": ([], pointer),
        "SteamAPI_ISteamUtils_GetAppID": ([pointer], C.c_uint32),
        "SteamAPI_ISteamUser_GetSteamID": ([pointer], steam_id),
        "SteamAPI_ISteamUser_BLoggedOn": ([pointer], C.c_bool),
        "SteamAPI_ISteamFriends_RequestFriendRichPresence": ([pointer, steam_id], None),
        "SteamAPI_ISteamFriends_GetFriendRichPresenceKeyCount": ([pointer, steam_id], C.c_int),
        "SteamAPI_ISteamFriends_GetFriendRichPresenceKeyByIndex": ([pointer, steam_id, C.c_int], C.c_char_p),
        "SteamAPI_ISteamFriends_GetFriendRichPresence": ([pointer, steam_id, C.c_char_p], C.c_char_p),
    }
    for name, (arguments, result) in signatures.items():
        function = getattr(api, name)
        function.argtypes, function.restype = arguments, result
    return api


def safe_state_value(raw):
    if not raw:
        return None
    try:
        value = raw.decode("utf-8")
    except UnicodeError:
        return "redacted_unrecognized_value"
    if (re.fullmatch(r"#[A-Za-z][A-Za-z0-9_.-]{0,127}", value)
            or re.fullmatch(r"DOTA_[A-Z0-9_]{1,90}", value)
            or value.casefold() in STATE_VALUES):
        return value
    return "redacted_unrecognized_value"


def snapshot(api, friends, own_id):
    count = api.SteamAPI_ISteamFriends_GetFriendRichPresenceKeyCount(friends, own_id)
    if not 0 <= count <= 64:
        raise ValueError("Unexpected key count")
    keys, states = [], {}
    for index in range(count):
        raw = api.SteamAPI_ISteamFriends_GetFriendRichPresenceKeyByIndex(friends, own_id, index)
        if not raw:
            continue
        key = raw.decode("utf-8", errors="replace")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", key):
            continue
        keys.append(key)
        if key in STATE_KEYS:
            value = api.SteamAPI_ISteamFriends_GetFriendRichPresence(friends, own_id, raw)
            states[key] = safe_state_value(value)
    return {"key_count": count, "keys": keys, "state_candidates": states}


def read_presence(api, sample_count=3, interval=1.0):
    report = base_report()
    if not api.SteamAPI_IsSteamRunning():
        report["status"] = "steam_unavailable"
        return report
    result = api.SteamAPI_InitFlat(None)
    report["sdk_init_result"] = result
    if result != 0:
        report["status"] = "sdk_initialization_failed"
        return report
    try:
        friends = api.SteamAPI_SteamFriends_v018()
        user = api.SteamAPI_SteamUser_v023()
        utils = api.SteamAPI_SteamUtils_v010()
        if not all((friends, user, utils)):
            report["status"] = "sdk_interface_unavailable"
            return report
        report["sdk_app_id"] = api.SteamAPI_ISteamUtils_GetAppID(utils)
        if report["sdk_app_id"] != APP_ID:
            report["status"] = "wrong_app_context"
            return report
        own_id = api.SteamAPI_ISteamUser_GetSteamID(user)
        if not own_id:
            report["status"] = "own_account_unavailable"
            return report
        report["logged_on"] = bool(api.SteamAPI_ISteamUser_BLoggedOn(user))
        if report["logged_on"]:
            api.SteamAPI_ISteamFriends_RequestFriendRichPresence(friends, own_id)
        report["request_sent"] = report["logged_on"]
        started = time.monotonic()
        for index in range(sample_count):
            if index:
                deadline = time.monotonic() + interval
                while time.monotonic() < deadline:
                    api.SteamAPI_RunCallbacks()
                    time.sleep(min(0.05, max(0, deadline - time.monotonic())))
            api.SteamAPI_RunCallbacks()
            sample = snapshot(api, friends, own_id)
            sample["elapsed_seconds"] = round(time.monotonic() - started, 3)
            report["samples"].append(sample)
        report["status"] = ("connected_with_keys" if any(s["key_count"] for s in report["samples"])
                            else "connected_no_presence")
    except Exception as error:
        report.update(status="sdk_query_failed", error_type=type(error).__name__)
    finally:
        api.SteamAPI_Shutdown()
        report["sdk_shutdown_completed"] = True
    return report


def worker(library, output):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        report = read_presence(bind_library(library))
    except Exception as error:
        report = base_report()
        report.update(status="sdk_load_or_query_failed", error_type=type(error).__name__)
    write_private(output, report)
    return 0 if report["status"].startswith("connected_") else 2


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["--_worker"]:
        if len(arguments) != 3:
            return 2
        return worker(Path(arguments[1]), Path(arguments[2]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True,
                        help="Installed Dota libsteam_api.so; no binary is bundled")
    args = parser.parse_args(arguments)
    library = args.library.resolve(strict=True)
    directory = Path(tempfile.mkdtemp(prefix="ldf-steam-presence-"))
    app_file = directory / "steam_appid.txt"
    write_private(app_file, APP_ID)
    environment = dict(os.environ, SteamAppId=str(APP_ID), SteamGameId=str(APP_ID),
                       PYTHONDONTWRITEBYTECODE="1")
    report = base_report()
    try:
        # Discard native SDK output: it can print account identifiers.
        process = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--_worker", str(library),
             str(directory / "worker.json")], cwd=directory, env=environment,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
            check=False,
        )
        if (directory / "worker.json").is_file():
            report = json.loads((directory / "worker.json").read_text())
        else:
            report["status"] = "worker_failed_without_report"
        report["worker_exit_code"] = process.returncode
    except subprocess.TimeoutExpired:
        report["status"] = "worker_timeout"
    finally:
        app_file.unlink(missing_ok=True)
    report["library_sha256"] = hashlib.sha256(library.read_bytes()).hexdigest()
    write_private(directory / "report.json", report)
    print(json.dumps({"status": report["status"], "sdk_app_id": report.get("sdk_app_id"),
        "sdk_shutdown_completed": report["sdk_shutdown_completed"],
        "samples": report["samples"], "home_eligibility": "unknown",
        "report": str(directory / "report.json")}))
    return 0 if report["status"].startswith("connected_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
