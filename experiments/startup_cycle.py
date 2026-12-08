#!/usr/bin/env python3
"""Throwaway startup trial: arm with Dota closed, then start it from Steam.

Apply one fullscreen cycle at the first stable active fullscreen window, even
during loading. This explicitly requested experiment does not detect home or
the defect. The Steam launcher now uses the same eligibility and cycle checks.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import tempfile
import time

import fullscreen_cycle as cycle


def run(x, directory, not_before_ticks, timeout, require_no_novid=False):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            identity = cycle.find_dota(x, cycle.STARTUP_SCOPE)
            break
        except cycle.Refused as error:
            if str(error) != "Exactly one verified Dota 2 window is required; found 0":
                raise
            time.sleep(0.025)
    else:
        raise TimeoutError("No new Dota window before the startup deadline")
    if identity["start_ticks"] < not_before_ticks:
        raise cycle.Refused("Dota process predates this startup trial")
    if require_no_novid:
        arguments = (Path('/proc') / str(identity['pid']) / 'cmdline').read_bytes().split(b'\0')
        if b'-novid' in arguments:
            raise cycle.Refused("This trial requires a Dota process without -novid")
    allowed = x.prop(identity["window"], "_NET_WM_ALLOWED_ACTIONS")
    if allowed is not None and x.atom("_NET_WM_ACTION_FULLSCREEN") not in allowed:
        raise cycle.Refused("Fullscreen explicitly unavailable for this Dota window")
    remaining = deadline - time.monotonic()
    cycle.wait_stable(lambda: x.snapshot(identity),
                      lambda state: cycle.active_fullscreen(x, identity, state), remaining,
                      "No stable active fullscreen window before the startup deadline")
    print(json.dumps({"event": "startup_cycle_attempt", "identity": identity}), flush=True)
    # One call only: a failed or partial cycle must never trigger another attempt.
    result = cycle.attempt(x, identity, directory, "dota-startup", 3.0)
    if require_no_novid:
        result['novid_present'] = False
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--startup-timeout", type=float, default=90,
                        help="Maximum wait for the initial window (0.2 to 120 seconds)")
    parser.add_argument("--require-no-novid", action="store_true",
                        help="Refuse before the cycle if the actual game process has -novid")
    args = parser.parse_args()
    if not 0.2 <= args.startup_timeout <= 120:
        parser.error("--startup-timeout must be between 0.2 and 120 seconds")

    def interrupted(signum, frame):
        raise KeyboardInterrupt("Signal " + str(signum))

    signal.signal(signal.SIGTERM, interrupted)
    directory = Path(tempfile.mkdtemp(prefix="ldf-startup-trial-"))
    report = {"scope": cycle.STARTUP_SCOPE, "home_eligibility": "unknown",
              "game_correction": "not_tested", "validation_passed": False,
              "novid_absence_required": args.require_no_novid}
    started, x = time.monotonic(), None
    try:
        cycle.require_game_closed()
        x = cycle.X11()
        cycle.supported(x)
        not_before = int(time.clock_gettime(time.CLOCK_BOOTTIME) * os.sysconf("SC_CLK_TCK"))
        cycle.require_game_closed()
        print(json.dumps({"event": "startup_trial_armed", "report": str(directory / "report.json")}), flush=True)
        result = run(x, directory, not_before, args.startup_timeout, args.require_no_novid)
        report.update(attempt=result, game_correction=result["game_correction"],
                      validation_passed=(result["transition_observed"] and result["attributes_restored"]
                                         and result["primary_error"] is None))
    except (Exception, KeyboardInterrupt) as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        if x:
            report["messages_sent"] = x.messages
            if x.messages:
                report["game_correction"] = "pending_human_confirmation"
            x.close()
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        cycle.write_private(directory / "report.json", report)
    print(json.dumps({"event": "startup_trial_finished", "report": str(directory / "report.json"),
                      "validation_passed": report["validation_passed"],
                      "game_correction": report["game_correction"]}), flush=True)
    return 0 if report["validation_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
