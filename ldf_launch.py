#!/usr/bin/env python3
"""Launch Dota through Steam with one bounded startup fullscreen cycle."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time

from experiments import fullscreen_cycle as cycle


class Cancelled(Exception):
    pass


def process_info(pid):
    try:
        raw = (Path("/proc") / str(pid) / "stat").read_text()
        fields = raw[raw.rfind(")") + 2:].split()
        return int(fields[1]), int(fields[19])
    except (OSError, ValueError, IndexError):
        return None


def belongs_to_launch(pid, launcher_pid, launcher_start):
    seen = set()
    while pid > 1 and pid not in seen:
        seen.add(pid)
        info = process_info(pid)
        if info is None:
            return False
        if pid == launcher_pid:
            return info[1] == launcher_start
        pid = info[0]
    return False


def inspect_dota(timeout):
    # Keep the probe read-only so a blocked X11 call can be killed safely.
    result = subprocess.run(
        [sys.executable, str(Path(cycle.__file__).resolve()), "--inspect-dota"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        timeout=timeout, check=False,
    )
    return result.returncode, json.loads(result.stdout)


def observe(directory, launcher_pid, launcher_start, timeout, lock_fd, novid, diagnose_only=False):
    def cancelled(signum, frame):
        raise Cancelled()

    signal.signal(signal.SIGTERM, cancelled)
    signal.signal(signal.SIGINT, cancelled)
    started = time.monotonic()
    deadline = started + timeout
    x = None
    report = {
        "scope": "startup_read_only" if diagnose_only else cycle.STARTUP_SCOPE,
        "helper_pid": os.getpid(), "correction_enabled": not diagnose_only,
        "novid_requested": novid, "correction_performed": False,
        "game_correction": "not_tested", "home_eligibility": "unknown",
        "reason": "startup_timeout", "validation_passed": False,
    }
    try:
        while time.monotonic() < deadline:
            launcher = process_info(launcher_pid)
            if launcher is None or launcher[1] != launcher_start:
                report["reason"] = "launch_process_exited"
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                code, probe = inspect_dota(min(2.0, remaining))
            except subprocess.TimeoutExpired:
                continue
            if code == 0:
                identity = probe["identity"]
                if (cycle.process_start(identity["pid"]) != identity["start_ticks"]
                        or not belongs_to_launch(identity["pid"], launcher_pid, launcher_start)):
                    report["reason"] = "target_not_bound_to_launch"
                    break
                report["diagnostic"] = probe
                if diagnose_only:
                    report["reason"] = "diagnostic_completed"
                    break
                identity = dict(identity, kind=cycle.STARTUP_SCOPE)
                x = cycle.X11()
                cycle.supported(x)
                allowed = x.prop(identity["window"], "_NET_WM_ALLOWED_ACTIONS")
                if allowed is not None and x.atom("_NET_WM_ACTION_FULLSCREEN") not in allowed:
                    raise cycle.Refused("Fullscreen explicitly unavailable for this Dota window")

                def read_target():
                    current_launcher = process_info(launcher_pid)
                    if (current_launcher is None or current_launcher[1] != launcher_start
                            or not belongs_to_launch(identity["pid"], launcher_pid, launcher_start)):
                        raise cycle.Refused("Target is no longer bound to this launch")
                    return x.snapshot(identity)

                cycle.wait_stable(read_target,
                                  lambda state: cycle.active_fullscreen(x, identity, state),
                                  deadline - time.monotonic(),
                                  "Dota did not become a stable active fullscreen window")
                read_target()
                report.update(identity=identity, cycle_attempted=True)
                # Do not retry after this call, even if transition or recovery fails.
                result = cycle.attempt(x, identity, directory, "dota-startup", 3.0)
                passed = result["transition_observed"] and result["attributes_restored"] and result["primary_error"] is None
                report.update(attempt=result, validation_passed=passed,
                              reason="startup_cycle_passed" if passed else "startup_cycle_failed")
                break
            error = probe.get("error", "")
            if error in ("X11 connection unavailable", "libX11 unavailable"):
                report.update(reason="display_unavailable", detail=error)
                break
            if error != "Exactly one verified Dota 2 window is required; found 0":
                report["reason"] = "inspection_refused"
                break
            time.sleep(max(0, min(0.5, deadline - time.monotonic())))
    except Cancelled:
        report["reason"] = "startup_cancelled"
    except TimeoutError as error:
        report.update(reason="startup_timeout", detail=str(error))
    except cycle.Refused as error:
        report.update(reason="startup_refused", detail=str(error))
    except Exception as error:
        report.update(reason="startup_failed", error_type=type(error).__name__)
    finally:
        if x:
            report["messages_sent"] = x.messages
            report["correction_performed"] = any(
                message["message"] == "_NET_WM_STATE" and message["values"][0] == 0
                for message in x.messages)
            if report["correction_performed"]:
                report["game_correction"] = "pending_human_confirmation"
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        try:
            if x:
                x.close()
        finally:
            try:
                cycle.write_private(directory / "report.json", report)
            finally:
                os.close(lock_fd)


def bootstrap(arguments):
    launcher_pid, launcher_start, timeout, lock_fd, directory, novid, diagnose_only = arguments
    child = os.fork()
    if child:
        print(child, flush=True)
        return 0
    try:
        os.setsid()
        with open(os.devnull, "r+b", buffering=0) as null:
            for descriptor in (0, 1, 2):
                os.dup2(null.fileno(), descriptor)
        observe(Path(directory), int(launcher_pid), int(launcher_start),
                float(timeout), int(lock_fd), novid == "1", diagnose_only == "1")
    finally:
        os._exit(0)


def startup_helper(timeout, novid, diagnose_only=False):
    try:
        cycle.require_game_closed()
    except cycle.Refused as error:
        raise cycle.Refused("Dota 2 already running; no startup helper attached") from error
    if not os.environ.get("DISPLAY"):
        raise cycle.Refused("X11 DISPLAY unavailable; startup helper skipped")
    launcher_start = cycle.process_start(os.getpid())
    if launcher_start is None:
        raise cycle.Refused("Launch process identity unavailable")
    lock_path = Path(tempfile.gettempdir()) / ("ldf-startup-" + str(os.getuid()) + ".lock")
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(lock_fd)
        if info.st_uid != os.getuid() or not stat.S_ISREG(info.st_mode):
            raise cycle.Refused("Startup lock is not an owned regular file")
        os.fchmod(lock_fd, 0o600)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise cycle.Refused("A startup helper is already running") from error
        directory = Path(tempfile.mkdtemp(prefix="ldf-startup-"))
        # Reap the bootstrap before exec: the helper must not become a game zombie.
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--_startup-helper",
             str(os.getpid()), str(launcher_start), str(timeout), str(lock_fd),
             str(directory), "1" if novid else "0", "1" if diagnose_only else "0"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, timeout=3, check=True, pass_fds=(lock_fd,),
        )
        return int(result.stdout.strip()), directory
    finally:
        os.close(lock_fd)


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["--_startup-helper"]:
        if len(arguments) != 8:
            return 2
        return bootstrap(arguments[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--startup-timeout", type=float, default=120,
                        help="Maximum wait for the startup window in seconds (0.2 to 300)")
    parser.add_argument("--diagnose-only", action="store_true",
                        help="Inspect the launched window without performing the fullscreen cycle")
    parser.add_argument("command", nargs=argparse.REMAINDER,
                        help="Original Steam command after --, including game arguments")
    args = parser.parse_args(arguments)
    if not 0.2 <= args.startup_timeout <= 300:
        parser.error("--startup-timeout must be between 0.2 and 300 seconds")
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("A game command is required after --")
    helper_pid = None
    try:
        helper_pid, directory = startup_helper(args.startup_timeout, "-novid" in command, args.diagnose_only)
        event = {"event": "startup_helper_started", "helper_pid": helper_pid,
                 "report": str(directory / "report.json"), "correction_enabled": not args.diagnose_only}
    except Exception as error:
        event = {"event": "startup_helper_skipped", "reason": str(error)}
    print(json.dumps(event), file=sys.stderr, flush=True)
    try:
        os.execvpe(command[0], command, os.environ)
    except OSError as error:
        if helper_pid:
            try:
                os.kill(helper_pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        print(json.dumps({"event": "game_launch_failed", "error_type": type(error).__name__}),
              file=sys.stderr)
        return 127 if isinstance(error, FileNotFoundError) else 126


if __name__ == "__main__":
    raise SystemExit(main())
