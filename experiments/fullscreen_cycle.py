#!/usr/bin/env python3
"""Discardable EWMH experiment: fixtures, healthy control and one manual pilot.

Pilot admission is documented in EV-33; correction needs human confirmation.
"""
import argparse
import ctypes as C
import ctypes.util
import json
import os
from pathlib import Path
import re
import secrets
import signal
import tempfile
import time

CLASS = b"ldf-recovery-poc"
DOTA_SCOPE = "dota_healthy_validation"
PILOT_SCOPE = "dota_manual_pilot"
STARTUP_SCOPE = "dota_startup_experiment"
DOTA_SCOPES = (DOTA_SCOPE, PILOT_SCOPE, STARTUP_SCOPE)
FULLSCREEN = "_NET_WM_STATE_FULLSCREEN"
HEADER = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", C.c_void_p)]


class MessageData(C.Union):
    _fields_ = [("b", C.c_char * 20), ("s", C.c_short * 10), ("l", C.c_long * 5)]


class ClientMessage(C.Structure):
    _fields_ = HEADER + [("window", C.c_ulong), ("message_type", C.c_ulong), ("format", C.c_int), ("data", MessageData)]


class PropertyEvent(C.Structure):
    _fields_ = HEADER + [("window", C.c_ulong), ("atom", C.c_ulong), ("time", C.c_ulong), ("state", C.c_int)]


class Event(C.Union):
    _fields_ = [("type", C.c_int), ("message", ClientMessage), ("property", PropertyEvent), ("pad", C.c_long * 24)]


class XError(C.Structure):
    _fields_ = [("type", C.c_int), ("display", C.c_void_p), ("resourceid", C.c_ulong), ("serial", C.c_ulong), ("error_code", C.c_ubyte), ("request_code", C.c_ubyte), ("minor_code", C.c_ubyte)]


class WindowAttributes(C.Structure):
    _fields_ = [
        ("x", C.c_int), ("y", C.c_int), ("width", C.c_int), ("height", C.c_int),
        ("border_width", C.c_int), ("depth", C.c_int), ("visual", C.c_void_p),
        ("root", C.c_ulong), ("window_class", C.c_int), ("bit_gravity", C.c_int),
        ("win_gravity", C.c_int), ("backing_store", C.c_int),
        ("backing_planes", C.c_ulong), ("backing_pixel", C.c_ulong),
        ("save_under", C.c_int), ("colormap", C.c_ulong), ("map_installed", C.c_int),
        ("map_state", C.c_int), ("all_event_masks", C.c_long),
        ("your_event_mask", C.c_long), ("do_not_propagate_mask", C.c_long),
        ("override_redirect", C.c_int), ("screen", C.c_void_p),
    ]


ERROR_HANDLER = C.CFUNCTYPE(C.c_int, C.c_void_p, C.POINTER(XError))


class Refused(RuntimeError):
    pass


def process_start(pid):
    try:
        raw = (Path("/proc") / str(pid) / "stat").read_text()
        return int(raw[raw.rfind(")") + 2:].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def require_game_closed():
    for comm in Path("/proc").glob("[0-9]*/comm"):
        try:
            if comm.read_text().strip() == "dota2":
                raise Refused("Close Dota 2 before running the fixture validation")
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue


def write_private(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


class X11:
    def __init__(self):
        library = ctypes.util.find_library("X11")
        if not library:
            raise Refused("libX11 unavailable")
        self.lib = C.CDLL(library)
        self.errors = []
        self.messages = []
        self.clock_window = 0
        signatures = {
            "XOpenDisplay": ([C.c_char_p], C.c_void_p),
            "XCloseDisplay": ([C.c_void_p], C.c_int),
            "XDefaultRootWindow": ([C.c_void_p], C.c_ulong),
            "XInternAtom": ([C.c_void_p, C.c_char_p, C.c_int], C.c_ulong),
            "XFree": ([C.c_void_p], C.c_int),
            "XSync": ([C.c_void_p, C.c_int], C.c_int),
            "XPending": ([C.c_void_p], C.c_int),
            "XNextEvent": ([C.c_void_p, C.POINTER(Event)], C.c_int),
            "XSelectInput": ([C.c_void_p, C.c_ulong, C.c_long], C.c_int),
            "XSetErrorHandler": ([ERROR_HANDLER], C.c_void_p),
            "XGetWindowProperty": ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_long, C.c_long, C.c_int, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_int), C.POINTER(C.c_ulong), C.POINTER(C.c_ulong), C.POINTER(C.POINTER(C.c_ubyte))], C.c_int),
            "XGetGeometry": ([C.c_void_p, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_int), C.POINTER(C.c_int), C.POINTER(C.c_uint), C.POINTER(C.c_uint), C.POINTER(C.c_uint), C.POINTER(C.c_uint)], C.c_int),
            "XGetWindowAttributes": ([C.c_void_p, C.c_ulong, C.POINTER(WindowAttributes)], C.c_int),
            "XTranslateCoordinates": ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_int, C.c_int, C.POINTER(C.c_int), C.POINTER(C.c_int), C.POINTER(C.c_ulong)], C.c_int),
            "XQueryTree": ([C.c_void_p, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_ulong), C.POINTER(C.POINTER(C.c_ulong)), C.POINTER(C.c_uint)], C.c_int),
            "XGetInputFocus": ([C.c_void_p, C.POINTER(C.c_ulong), C.POINTER(C.c_int)], C.c_int),
            "XSendEvent": ([C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.POINTER(Event)], C.c_int),
            "XCreateSimpleWindow": ([C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_uint, C.c_uint, C.c_uint, C.c_ulong, C.c_ulong], C.c_ulong),
            "XChangeProperty": ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_ulong, C.c_int, C.c_int, C.c_void_p, C.c_int], C.c_int),
            "XStoreName": ([C.c_void_p, C.c_ulong, C.c_char_p], C.c_int),
            "XMapWindow": ([C.c_void_p, C.c_ulong], C.c_int),
            "XDestroyWindow": ([C.c_void_p, C.c_ulong], C.c_int),
        }
        for name, (args, result) in signatures.items():
            fn = getattr(self.lib, name)
            fn.argtypes, fn.restype = args, result
        self.handler = ERROR_HANDLER(self._error)
        self.lib.XSetErrorHandler(self.handler)
        self.display = self.lib.XOpenDisplay(None)
        if not self.display:
            raise Refused("X11 connection unavailable")
        self.root = self.lib.XDefaultRootWindow(self.display)

    def _error(self, display, pointer):
        error = pointer.contents
        self.errors.append((error.error_code, error.request_code))
        return 0

    def sync(self):
        self.lib.XSync(self.display, 0)
        if self.errors:
            errors, self.errors = self.errors, []
            raise Refused("X11 request failed: " + repr(errors))

    def atom(self, name, create=False):
        return self.lib.XInternAtom(self.display, name.encode(), 0 if create else 1)

    def prop(self, window, name):
        atom = self.atom(name)
        if not atom:
            return None
        actual, count, remaining = C.c_ulong(), C.c_ulong(), C.c_ulong()
        fmt, data = C.c_int(), C.POINTER(C.c_ubyte)()
        status = self.lib.XGetWindowProperty(self.display, window, atom, 0, 256, 0, 0, C.byref(actual), C.byref(fmt), C.byref(count), C.byref(remaining), C.byref(data))
        try:
            self.sync()
            if status or remaining.value:
                raise Refused("Invalid or oversized property: " + name)
            if not data:
                return None
            if fmt.value == 8:
                return C.string_at(data, count.value)
            if fmt.value == 32:
                return list(C.cast(data, C.POINTER(C.c_ulong))[:count.value])
            raise Refused("Unexpected property format: " + name)
        finally:
            if data:
                self.lib.XFree(data)

    def set_prop(self, window, name, kind, value):
        if isinstance(value, bytes):
            data, fmt, count = C.create_string_buffer(value), 8, len(value)
        else:
            data, fmt, count = (C.c_ulong * len(value))(*value), 32, len(value)
        self.lib.XChangeProperty(self.display, window, self.atom(name, True), self.atom(kind, True), fmt, 0, data, count)
        self.sync()

    def desktop(self):
        focus, revert = C.c_ulong(), C.c_int()
        self.lib.XGetInputFocus(self.display, C.byref(focus), C.byref(revert))
        self.sync()
        active = self.prop(self.root, "_NET_ACTIVE_WINDOW") or [0]
        desktop = self.prop(self.root, "_NET_CURRENT_DESKTOP")
        return {"active_window": active[0], "input_focus": focus.value, "focus_revert": revert.value, "current_desktop": desktop}

    def verify(self, identity):
        window, pid, ticks = (identity[k] for k in ("window", "pid", "start_ticks"))
        if not all(type(v) is int and v > 1 for v in (window, pid, ticks)):
            raise Refused("Invalid target identity")
        if process_start(pid) != ticks:
            raise Refused("Target process ended or PID was reused")
        if self.prop(window, "_NET_WM_PID") != [pid]:
            raise Refused("Window PID does not match snapshot")
        classes = self.prop(window, "WM_CLASS")
        kind = identity.get("kind", "fixture")
        if kind == "fixture":
            token = identity.get("token")
            if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{32}", token):
                raise Refused("Invalid fixture token")
            if classes != CLASS + b"\0" + CLASS + b"\0" or self.prop(window, "_LDF_RECOVERY_POC_TOKEN") != token.encode():
                raise Refused("Fixture ownership does not match snapshot")
        elif kind in DOTA_SCOPES:
            if not isinstance(classes, bytes) or b"dota2" not in classes.lower().split(b"\0"):
                raise Refused("Target is not a Dota 2 window")
            if (Path("/proc") / str(pid) / "comm").read_text().strip() != "dota2":
                raise Refused("Target process is not dota2")
        else:
            raise Refused("Unknown target scope")

    def snapshot(self, identity):
        self.verify(identity)
        window = identity["window"]
        root, x, y = C.c_ulong(), C.c_int(), C.c_int()
        width, height, border, depth = C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
        if not self.lib.XGetGeometry(self.display, window, C.byref(root), C.byref(x), C.byref(y), C.byref(width), C.byref(height), C.byref(border), C.byref(depth)):
            self.sync()
            raise Refused("Geometry unavailable")
        child = C.c_ulong()
        if not self.lib.XTranslateCoordinates(self.display, window, self.root, 0, 0, C.byref(x), C.byref(y), C.byref(child)):
            raise Refused("Root coordinates unavailable")
        parent, count, children = C.c_ulong(), C.c_uint(), C.POINTER(C.c_ulong)()
        ok = self.lib.XQueryTree(self.display, window, C.byref(root), C.byref(parent), C.byref(children), C.byref(count))
        if children:
            self.lib.XFree(children)
        self.sync()
        if not ok:
            raise Refused("Parent unavailable")
        attrs = WindowAttributes()
        ok = self.lib.XGetWindowAttributes(self.display, window, C.byref(attrs))
        self.sync()
        if not ok:
            raise Refused("Window management attributes unavailable")
        management = {"root": attrs.root, "listed_as_managed": window in (self.prop(self.root, "_NET_CLIENT_LIST") or []), "override_redirect": bool(attrs.override_redirect), "map_state": attrs.map_state, "wm_check": self.prop(self.root, "_NET_SUPPORTING_WM_CHECK")}
        return {"geometry": [x.value, y.value, width.value, height.value, border.value], "parent": parent.value, "states": sorted(self.prop(window, "_NET_WM_STATE") or []), "frame_extents": self.prop(window, "_NET_FRAME_EXTENTS"), "desktop": self.prop(window, "_NET_WM_DESKTOP"), "wm_state": self.prop(window, "WM_STATE"), "focus": self.desktop(), "management": management}

    def send(self, window, message, values):
        event = Event()
        event.message.type, event.message.window = 33, window
        event.message.message_type = self.atom(message)
        if not event.message.message_type:
            raise Refused("Unsupported message: " + message)
        event.message.format = 32
        for i, value in enumerate(values):
            event.message.data.l[i] = value
        accepted = self.lib.XSendEvent(self.display, self.root, 0, (1 << 19) | (1 << 20), C.byref(event))
        self.sync()
        if not accepted:
            raise Refused("XSendEvent failed")
        self.messages.append({"window": window, "message": message, "values": list(values)})

    def fullscreen(self, identity, enabled):
        self.verify(identity)
        self.send(identity["window"], "_NET_WM_STATE", [int(enabled), self.atom(FULLSCREEN), 0, 2, 0])

    def timestamp(self, identity):
        self.verify(identity)
        # Timestamp requests must never add properties to the game window.
        if not self.clock_window:
            self.clock_window = self.lib.XCreateSimpleWindow(self.display, self.root, 0, 0, 1, 1, 0, 0, 0)
            self.lib.XSelectInput(self.display, self.clock_window, 1 << 22)
            self.sync()
        marker = self.atom("_LDF_RECOVERY_POC_TIME", True)
        self.set_prop(self.clock_window, "_LDF_RECOVERY_POC_TIME", "CARDINAL", [int(time.monotonic() * 1000) & 0xFFFFFFFF])
        deadline = time.monotonic() + 1
        while time.monotonic() < deadline:
            while self.lib.XPending(self.display):
                event = Event()
                self.lib.XNextEvent(self.display, C.byref(event))
                if event.type == 28 and event.property.window == self.clock_window and event.property.atom == marker:
                    return event.property.time
            time.sleep(0.01)
        raise TimeoutError("Server timestamp unavailable")

    def activate(self, window, identity):
        self.verify(identity)
        self.send(window, "_NET_ACTIVE_WINDOW", [2, self.timestamp(identity), 0, 0, 0])

    def close(self):
        try:
            if self.clock_window:
                self.lib.XDestroyWindow(self.display, self.clock_window)
                self.lib.XSync(self.display, 0)
        finally:
            self.lib.XCloseDisplay(self.display)


def wait_stable(read, predicate, timeout, description):
    deadline = time.monotonic() + timeout
    previous, stable_since = None, None
    while time.monotonic() < deadline:
        value = read()
        now = time.monotonic()
        if predicate(value):
            if value == previous:
                if now - stable_since >= 0.12:
                    return value
            else:
                previous, stable_since = value, now
        else:
            previous, stable_since = None, None
        time.sleep(0.025)
    raise TimeoutError(description)


def differences(before, after):
    return {key: {"before": before[key], "after": after.get(key)} for key in before if before[key] != after.get(key)}


def managed(state):
    info = state.get("management", {})
    root, wm = info.get("root"), info.get("wm_check")
    return (type(root) is int and root > 1 and info.get("listed_as_managed") is True
            and info.get("override_redirect") is False and info.get("map_state") == 2
            and isinstance(wm, list) and len(wm) == 1 and type(wm[0]) is int and wm[0] > 1)


def active_fullscreen(x, identity, state):
    return (managed(state)
            and state["focus"]["active_window"] == identity["window"]
            and x.atom(FULLSCREEN) in state["states"]
            and x.atom("_NET_WM_STATE_HIDDEN") not in state["states"]
            and state["frame_extents"] is not None
            and bool(state["wm_state"]) and state["wm_state"][0] == 1)


def unrestored(document, after):
    before = document["attributes"]
    delta = differences(before, after)
    # ICCCM: frame identity belongs to the WM. Keep raw differences separately.
    if (document["schema"] == 2 and managed(before) and managed(after)
            and before["management"] == after["management"]
            and after["parent"] == before["management"]["root"]):
        delta.pop("parent", None)
    return delta


def restore(x, document, timeout):
    if document.get("schema") not in (1, 2):
        raise Refused("Unsupported snapshot")
    identity, original = document["identity"], document["attributes"]
    scope = identity["kind"] if identity.get("kind") in DOTA_SCOPES else "own_fixture_only"
    if document.get("scope") != scope:
        raise Refused("Snapshot and target scopes differ")
    x.verify(identity)
    full = x.atom(FULLSCREEN)
    if full not in original["states"] or original["focus"]["active_window"] != identity["window"]:
        raise Refused("Recovery requires an originally active fullscreen target")
    current = x.snapshot(identity)
    if document["schema"] == 2 and (not managed(original) or not managed(current)
            or original["management"] != current["management"]):
        raise Refused("Recovery requires the same WM and a managed, viewable client")
    if full not in current["states"]:
        x.fullscreen(identity, True)
    if current["focus"] != original["focus"]:
        x.activate(identity["window"], identity)
    # Other attributes must return through the WM's fullscreen restoration.
    # A mismatch is a failed candidate, never permission to change more windows.
    return wait_stable(lambda: x.snapshot(identity), lambda state: not unrestored(document, state), timeout, "External attributes did not return to their snapshot")


def attempt(x, identity, directory, label, timeout, fault=None):
    if fault is not None and identity.get("kind") in DOTA_SCOPES:
        raise Refused("Fault injection is confined to owned fixtures")
    before = x.snapshot(identity)
    full = x.atom(FULLSCREEN)
    if full not in before["states"] or before["focus"]["active_window"] != identity["window"]:
        raise Refused("An active fullscreen target is required")
    if not managed(before):
        raise Refused("A managed, viewable client and WM identity are required")
    scope = identity["kind"] if identity.get("kind") in DOTA_SCOPES else "own_fixture_only"
    document = {"schema": 2, "scope": scope, "identity": identity, "attributes": before}
    path = directory / (label + "-snapshot.json")
    write_private(path, document)
    result = {"case": label, "schema": 2, "snapshot": str(path), "before": before, "transition_observed": False, "attributes_restored": False, "game_correction": "pending_human_confirmation" if scope in (PILOT_SCOPE, STARTUP_SCOPE) else "not_tested", "primary_error": None, "recovery_error": None}
    after = None
    try:
        if fault != "suppress_request":
            x.fullscreen(identity, False)
        off = wait_stable(lambda: x.snapshot(identity), lambda state: full not in state["states"], timeout, "Fullscreen removal was not observed")
        result.update(transition_observed=True, intermediate=off, changed_attributes=differences(before, off))
        if fault == "failure_after_remove":
            raise RuntimeError("Controlled failure after removing fullscreen")
        if fault == "interrupt_after_remove":
            signal.raise_signal(signal.SIGINT)
        x.fullscreen(identity, True)
        if fault == "client_reframe":
            # Isolate a client's reframe from a lingering windowed frame extent.
            wait_stable(lambda: x.snapshot(identity), lambda state: full in state["states"] and state["frame_extents"] == before["frame_extents"], timeout, "Fixture did not return to fullscreen before reframing")
            x.set_prop(identity["window"], "_MOTIF_WM_HINTS", "_MOTIF_WM_HINTS", [2, 0, 0, 0, 0])
            result["client_reframe"] = wait_stable(lambda: x.snapshot(identity), lambda state: state["parent"] == x.root, timeout, "Fixture was not reframed to the root")
    except (Exception, KeyboardInterrupt) as error:
        result["primary_error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        try:
            after = restore(x, document, timeout)
            result["attributes_restored"] = True
        except (Exception, KeyboardInterrupt) as error:
            result["recovery_error"] = {"type": type(error).__name__, "message": str(error)}
            try:
                after = x.snapshot(identity)
            except Exception as read_error:
                result["after_read_error"] = {"type": type(read_error).__name__, "message": str(read_error)}
    if after is not None:
        remaining = unrestored(document, after)
        result.update(after=after, remaining_differences=differences(before, after), unrestored_attributes=remaining, parent_id_preserved=before["parent"] == after["parent"])
        if before["parent"] != after["parent"] and "parent" not in remaining:
            result["wm_observation"] = "Frame parent changed to root; the same WM still manages the viewable client without override_redirect"
    write_private(directory / (label + "-result.json"), result)
    return result


def supported(x):
    names = ("_NET_WM_STATE", FULLSCREEN, "_NET_ACTIVE_WINDOW", "_NET_FRAME_EXTENTS", "_NET_WM_DESKTOP")
    advertised = x.prop(x.root, "_NET_SUPPORTED") or []
    missing = [name for name in names if x.atom(name) not in advertised]
    if missing:
        raise Refused("WM support missing: " + ", ".join(missing))


def create_fixture(x):
    window = x.lib.XCreateSimpleWindow(x.display, x.root, 200, 160, 960, 540, 0, 0, 0x26384C)
    x.sync()
    identity = {"window": window, "pid": os.getpid(), "start_ticks": process_start(os.getpid()), "token": secrets.token_hex(16)}
    try:
        x.lib.XSelectInput(x.display, window, (1 << 17) | (1 << 22))
        x.set_prop(window, "WM_CLASS", "STRING", CLASS + b"\0" + CLASS + b"\0")
        x.set_prop(window, "_NET_WM_PID", "CARDINAL", [os.getpid()])
        x.set_prop(window, "_LDF_RECOVERY_POC_TOKEN", "STRING", identity["token"].encode())
        x.set_prop(window, "_NET_WM_WINDOW_TYPE", "ATOM", [x.atom("_NET_WM_WINDOW_TYPE_NORMAL")])
        x.lib.XStoreName(x.display, window, b"Linux Display Fix - recovery test")
        x.lib.XMapWindow(x.display, window)
        x.sync()
        return identity
    except BaseException:
        x.lib.XDestroyWindow(x.display, window)
        x.sync()
        raise


def find_dota(x, scope=DOTA_SCOPE):
    if scope not in DOTA_SCOPES:
        raise Refused("Unknown Dota attempt scope")
    matches = []
    for window in x.prop(x.root, "_NET_CLIENT_LIST") or []:
        classes = x.prop(window, "WM_CLASS")
        if not isinstance(classes, bytes) or b"dota2" not in classes.lower().split(b"\0"):
            continue
        pid = x.prop(window, "_NET_WM_PID")
        if not isinstance(pid, list) or len(pid) != 1:
            raise Refused("Dota window PID unavailable")
        identity = {"kind": scope, "window": window, "pid": pid[0], "start_ticks": process_start(pid[0])}
        x.verify(identity)
        matches.append(identity)
    if len(matches) != 1:
        raise Refused("Exactly one verified Dota 2 window is required; found " + str(len(matches)))
    return matches[0]


def run_dota_attempt(x, directory, timeout, wait_focus, scope=DOTA_SCOPE):
    if scope not in (DOTA_SCOPE, PILOT_SCOPE):
        raise Refused("Manual validation requires a healthy-control or pilot scope")
    supported(x)
    identity = find_dota(x, scope)
    allowed = x.prop(identity["window"], "_NET_WM_ALLOWED_ACTIONS")
    if allowed is not None and x.atom("_NET_WM_ACTION_FULLSCREEN") not in allowed:
        raise Refused("Fullscreen explicitly unavailable for this Dota window")
    print(json.dumps({"event": "waiting_for_dota_focus", "pid": identity["pid"], "window": identity["window"], "seconds": wait_focus}), flush=True)
    full, hidden = x.atom(FULLSCREEN), x.atom("_NET_WM_STATE_HIDDEN")
    wait_stable(lambda: x.snapshot(identity), lambda state: state["focus"]["active_window"] == identity["window"] and full in state["states"] and hidden not in state["states"] and state["frame_extents"] is not None and state["wm_state"] is not None and state["wm_state"][0] == 1, wait_focus, "Dota did not become an active, visible fullscreen target; no cycle performed")
    result = attempt(x, identity, directory, "dota-manual-pilot" if scope == PILOT_SCOPE else "dota-healthy-validation", timeout)
    passed = result["transition_observed"] and result["attributes_restored"] and result["primary_error"] is None
    declarations = {"home_outside_queue_and_match": True}
    declarations["black_band_present" if scope == PILOT_SCOPE else "healthy_image_and_clicks"] = True
    report = {"scope": scope, "identity": identity, "user_declarations": declarations, "per_window_allowed_actions": allowed, "validation_passed": passed, "game_correction": result["game_correction"], "pilot_admitted": scope == PILOT_SCOPE, "human_check_after_attempt": "pending", "attempt": result, "messages_sent": x.messages}
    write_private(directory / "report.json", report)
    return report


def run_self_test(x, directory, timeout):
    supported(x)
    desktop_before = x.desktop()
    fixture, results = None, []
    report = {"scope": "own_fixture_only", "game_correction": "not_tested", "pilot_admitted": False, "cases": results, "desktop_before": desktop_before, "fixture_destroyed": False}
    try:
        fixture = create_fixture(x)
        x.activate(fixture["window"], fixture)
        wait_stable(lambda: x.snapshot(fixture), lambda state: state["focus"]["active_window"] == fixture["window"] and state["wm_state"] is not None and state["frame_extents"] is not None, timeout, "Fixture was not managed/activated")
        allowed = x.prop(fixture["window"], "_NET_WM_ALLOWED_ACTIONS")
        report["fixture_capabilities"] = {"allowed_actions": allowed, "per_window_hint": "absent" if allowed is None else "present", "fullscreen_action": x.atom("_NET_WM_ACTION_FULLSCREEN"), "window_type": x.prop(fixture["window"], "_NET_WM_WINDOW_TYPE"), "normal_type": x.atom("_NET_WM_WINDOW_TYPE_NORMAL")}
        # An absent hint is unknown, not an explicit denial. This empirical
        # probe is confined to an owned fixture and still requires WM support.
        if allowed is not None and x.atom("_NET_WM_ACTION_FULLSCREEN") not in allowed:
            raise Refused("Fullscreen not allowed for the fixture")
        x.fullscreen(fixture, True)
        full = x.atom(FULLSCREEN)
        wait_stable(lambda: x.snapshot(fixture), lambda state: full in state["states"], timeout, "Initial fullscreen not observed")
        count = len(x.messages)
        invalid = dict(fixture, window=0)
        try:
            x.fullscreen(invalid, False)
        except Refused:
            report["invalid_target_refused_without_message"] = len(x.messages) == count
        else:
            raise AssertionError("Invalid target was accepted")
        cases = [("normal_cycle", None, timeout), ("failure_recovery", "failure_after_remove", timeout), ("interrupt_recovery", "interrupt_after_remove", timeout), ("suppressed_request_timeout", "suppress_request", min(timeout, 0.35)), ("client_reframe", "client_reframe", timeout)]
        for label, fault, case_timeout in cases:
            result = attempt(x, fixture, directory, label, case_timeout, fault)
            results.append(result)
            assert result["attributes_restored"], result.get("recovery_error")
            if fault == "suppress_request":
                assert not result["transition_observed"] and result["primary_error"]["type"] == "TimeoutError"
            else:
                assert result["transition_observed"] and result["intermediate"]["geometry"] != result["before"]["geometry"]
                expected = {None: None, "failure_after_remove": "RuntimeError", "interrupt_after_remove": "KeyboardInterrupt", "client_reframe": None}[fault]
                actual = result["primary_error"]["type"] if result["primary_error"] else None
                assert actual == expected, (label, actual, expected)
                if fault == "client_reframe":
                    assert result["before"]["parent"] != x.root and result["after"]["parent"] == x.root
                    assert not result["parent_id_preserved"] and not result["unrestored_attributes"]
            result["check_passed"] = True
        report["validation_passed"] = True
    except (Exception, KeyboardInterrupt) as error:
        report.update(validation_passed=False, error={"type": type(error).__name__, "message": str(error)})
    finally:
        if fixture:
            try:
                x.verify(fixture)
                x.lib.XDestroyWindow(x.display, fixture["window"])
                x.sync()
                report["fixture_destroyed"] = True
            except Exception as error:
                report["cleanup_error"] = str(error)
        try:
            report["desktop_after"] = wait_stable(x.desktop, lambda state: state == desktop_before, timeout, "Previous desktop/focus did not return after fixture destruction")
            report["desktop_restored"] = True
        except (Exception, KeyboardInterrupt) as error:
            report["desktop_after"] = x.desktop()
            report.update(desktop_restored=False, desktop_cleanup_error=str(error), validation_passed=False)
        report["messages_sent"] = x.messages
        write_private(directory / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--self-test", action="store_true", help="Validate only a fixture created by this process")
    modes.add_argument("--inspect-dota", action="store_true", help="Read the unique Dota target without changing its window")
    modes.add_argument("--validate-dota", action="store_true", help="One external recovery validation on a declared healthy Dota home")
    modes.add_argument("--pilot-dota", action="store_true", help="One manual candidate attempt on a declared defective Dota home")
    modes.add_argument("--restore", type=Path, metavar="SNAPSHOT", help="Restore the same surviving target from its snapshot")
    parser.add_argument("--confirm-home", action="store_true", help="Declare home, outside queue and match")
    visual = parser.add_mutually_exclusive_group()
    visual.add_argument("--confirm-healthy", action="store_true", help="Declare normal image and aligned clicks before validation")
    visual.add_argument("--confirm-defect", action="store_true", help="Declare the black band is present before the pilot")
    parser.add_argument("--wait-focus", type=float, default=30.0, help="Seconds to wait for manual Dota focus, without activating it (1 to 60)")
    parser.add_argument("--timeout", type=float, default=3.0, help="Seconds per observed transition (0.2 to 10)")
    args = parser.parse_args()
    if not 0.2 <= args.timeout <= 10:
        parser.error("--timeout must be between 0.2 and 10 seconds")
    if not 1 <= args.wait_focus <= 60:
        parser.error("--wait-focus must be between 1 and 60 seconds")
    def interrupted(signum, frame):
        raise KeyboardInterrupt("Signal " + str(signum))
    signal.signal(signal.SIGTERM, interrupted)
    x = None
    try:
        if args.validate_dota and not (args.confirm_home and args.confirm_healthy):
            raise Refused("Healthy validation requires both --confirm-home and --confirm-healthy")
        if args.pilot_dota and not (args.confirm_home and args.confirm_defect):
            raise Refused("Manual pilot requires both --confirm-home and --confirm-defect")
        if args.self_test:
            require_game_closed()
        if args.restore:
            if args.restore.stat().st_size > 65536:
                raise Refused("Oversized snapshot")
            document = json.loads(args.restore.read_text())
        x = X11()
        if args.inspect_dota:
            identity = find_dota(x)
            print(json.dumps({"scope": "read_only", "identity": identity, "snapshot": x.snapshot(identity), "game_correction": "not_tested"}))
            return 0
        if args.restore:
            restore(x, document, args.timeout)
            print(json.dumps({"attributes_restored": True, "scope": document["scope"], "game_correction": "not_tested"}))
            return 0
        directory = Path(tempfile.mkdtemp(prefix="ldf-recovery-poc-"))
        os.chmod(directory, 0o700)
        if args.validate_dota or args.pilot_dota:
            scope = PILOT_SCOPE if args.pilot_dota else DOTA_SCOPE
            report = run_dota_attempt(x, directory, args.timeout, args.wait_focus, scope)
            print(json.dumps({"scope": scope, "validation_passed": report["validation_passed"], "attributes_restored": report["attempt"]["attributes_restored"], "human_check_after_attempt": "pending", "game_correction": report["game_correction"], "pilot_admitted": report["pilot_admitted"], "report": str(directory / "report.json")}))
            return 0 if report["validation_passed"] else 1
        report = run_self_test(x, directory, args.timeout)
        print(json.dumps({"validation_passed": report["validation_passed"], "scope": "own_fixture_only", "cases_passed": sum(case.get("check_passed", False) for case in report["cases"]), "fixture_destroyed": report["fixture_destroyed"], "desktop_restored": report["desktop_restored"], "game_correction": "not_tested", "pilot_admitted": False, "report": str(directory / "report.json")}, ensure_ascii=False))
        return 0 if report["validation_passed"] else 1
    except (Exception, KeyboardInterrupt) as error:
        print(json.dumps({"refused_or_failed": True, "error": str(error), "game_correction": "inconclusive" if args.pilot_dota else "not_tested"}))
        return 2
    finally:
        if x:
            x.close()


if __name__ == "__main__":
    raise SystemExit(main())
