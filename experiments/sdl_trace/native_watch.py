#!/usr/bin/env python3
"""Bounded external X11 event/state observer; never sends game input or WM requests.

Start before Steam. A controller supplies a fresh PID/start/SDL-log binding.
Unbound event metadata stays in bounded RAM; only the verified target is saved.
"""
import argparse
from collections import deque
import ctypes as C
import json
import os
from pathlib import Path
import re
import select
import signal
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import fullscreen_cycle as fc

STRUCTURE, SUBSTRUCTURE, FOCUS, PROPERTY = 1 << 17, 1 << 19, 1 << 21, 1 << 22
NAMES = {9: 'FocusIn', 10: 'FocusOut', 16: 'CreateNotify', 17: 'DestroyNotify',
         18: 'UnmapNotify', 19: 'MapNotify', 21: 'ReparentNotify', 22: 'ConfigureNotify',
         28: 'PropertyNotify'}
ROOT_PROPS = ('_NET_ACTIVE_WINDOW', '_NET_CLIENT_LIST', '_NET_SUPPORTING_WM_CHECK')
TARGET_PROPS = ('WM_CLASS', '_NET_WM_PID', '_NET_WM_STATE', '_NET_FRAME_EXTENTS',
                'WM_STATE', '_NET_WM_DESKTOP')
SCHEMA = 'native_queries_v2'
PROPERTY_RULES = {
    'WM_CLASS': ('STRING', 8, None), '_NET_WM_PID': ('CARDINAL', 32, 1),
    '_LDF_RECOVERY_POC_TOKEN': ('STRING', 8, 32),
    '_NET_WM_STATE': ('ATOM', 32, None), '_NET_FRAME_EXTENTS': ('CARDINAL', 32, 4),
    'WM_STATE': ('WM_STATE', 32, 2), '_NET_WM_DESKTOP': ('CARDINAL', 32, 1),
    '_NET_ACTIVE_WINDOW': ('WINDOW', 32, 1), '_NET_CLIENT_LIST': ('WINDOW', 32, None),
    '_NET_SUPPORTING_WM_CHECK': ('WINDOW', 32, 1),
    '_NET_CURRENT_DESKTOP': ('CARDINAL', 32, 1),
}
COVERAGE_GAPS = ['creation_to_subscription_race', 'nested_client_discovery',
                 'candidate_expiration_and_per_window_quota',
                 'validated_wm_identity', 'ancestor_geometry_history']


class NativeX11(fc.X11):
    """Probe-only strict reads; leave the workaround's shared X11 behavior alone."""

    def __init__(self):
        self.queries = []
        self._atoms = {}
        super().__init__()

    def query(self, api, window, read, details=None):
        if len(self.queries) >= 96:
            raise fc.Refused('Native query budget exhausted')
        row = {'api': api, 'window': window, 'begin_ns': time.monotonic_ns()}
        try:
            try:
                result = read()
            finally:
                self.sync()
            row['ok'] = True
            # Identity bytes are published only by a successful complete verify.
            row['result'] = {'byte_count': len(result)} if isinstance(result, bytes) else result
            return result
        except Exception as error:
            row.update(ok=False, error=type(error).__name__ + ': ' + str(error))
            raise
        finally:
            row.update(details or {})
            row['end_ns'] = time.monotonic_ns()
            self.queries.append(row)

    def atom(self, name, create=False):
        if name not in self._atoms:
            value = self.query('XInternAtom', None,
                               lambda: super(NativeX11, self).atom(name, create), {'atom_name': name})
            if value:
                self._atoms[name] = value
            return value
        return self._atoms[name]

    def prop(self, window, name):
        if name not in PROPERTY_RULES:
            raise fc.Refused('Property outside native allowlist')
        kind, expected_format, expected_count = PROPERTY_RULES[name]
        atom, expected_type = self.atom(name), self.atom(kind)
        details = {'property': name, 'expected_type': kind, 'expected_format': expected_format}

        def read():
            actual, count, remaining = C.c_ulong(), C.c_ulong(), C.c_ulong()
            fmt, data = C.c_int(), C.POINTER(C.c_ubyte)()
            status = self.lib.XGetWindowProperty(self.display, window, atom, 0, 256, 0, 0,
                C.byref(actual), C.byref(fmt), C.byref(count), C.byref(remaining), C.byref(data))
            details.update(actual_type=actual.value, format=fmt.value, count=count.value)
            try:
                if status or remaining.value:
                    raise fc.Refused('Invalid or oversized property: ' + name)
                if not actual.value:
                    return None
                if actual.value != expected_type or fmt.value != expected_format:
                    raise fc.Refused('Unexpected property type/format: ' + name)
                if expected_count is not None and count.value != expected_count:
                    raise fc.Refused('Unexpected property count: ' + name)
                if not count.value:
                    return b'' if fmt.value == 8 else []
                if not data:
                    raise fc.Refused('Missing property data: ' + name)
                if fmt.value == 8:
                    return C.string_at(data, count.value)
                return list(C.cast(data, C.POINTER(C.c_ulong))[:count.value])
            finally:
                if data:
                    self.lib.XFree(data)

        if not atom:
            return None
        return self.query('XGetWindowProperty', window, read, details)

    def verify(self, identity):
        window, pid, start = (identity[k] for k in ('window', 'pid', 'start_ticks'))
        if not all(type(v) is int and v > 1 for v in (window, pid, start)):
            raise fc.Refused('Invalid target identity')
        if fc.process_start(pid) != start:
            raise fc.Refused('Target process ended or PID was reused')
        if self.prop(window, '_NET_WM_PID') != [pid]:
            raise fc.Refused('Window PID does not match binding')
        kind = identity.get('kind')
        if kind == 'fixture':
            expected = fc.CLASS
            token = identity.get('token')
            if not isinstance(token, str) or not re.fullmatch(r'[0-9a-f]{32}', token):
                raise fc.Refused('Invalid fixture token')
            if self.prop(window, '_LDF_RECOVERY_POC_TOKEN') != token.encode():
                raise fc.Refused('Fixture ownership does not match binding')
        elif kind == fc.DOTA_SCOPE:
            expected = b'dota2'
            if (Path('/proc') / str(pid) / 'comm').read_text().strip() != 'dota2':
                raise fc.Refused('Target process is not dota2')
        else:
            raise fc.Refused('Unknown native target scope')
        classes = self.prop(window, 'WM_CLASS')
        if classes != expected + b'\0' + expected + b'\0':
            raise fc.Refused('WM_CLASS does not match exact instance/class pair')
        if fc.process_start(pid) != start:
            raise fc.Refused('Target process changed during identity queries')
        if kind == fc.DOTA_SCOPE and (Path('/proc') / str(pid) / 'comm').read_text().strip() != 'dota2':
            raise fc.Refused('Target comm changed during identity queries')
        return {'wm_class': {'instance': expected.decode(), 'class': expected.decode()},
                'class_rule': 'exact case-sensitive pair with two NUL terminators',
                'pid_rule': 'CARDINAL/32, exactly one value, bound PID/start checked before and after'}

    def geometry(self, window):
        def read():
            root, x, y = C.c_ulong(), C.c_int(), C.c_int()
            width, height, border, depth = C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
            if not self.lib.XGetGeometry(self.display, window, C.byref(root), C.byref(x), C.byref(y),
                C.byref(width), C.byref(height), C.byref(border), C.byref(depth)):
                raise fc.Refused('Geometry unavailable')
            return {'root': root.value, 'parent_relative_geometry':
                    [x.value, y.value, width.value, height.value, border.value], 'depth': depth.value}
        return self.query('XGetGeometry', window, read)

    def tree(self, window):
        def read():
            root, parent, count = C.c_ulong(), C.c_ulong(), C.c_uint()
            children = C.POINTER(C.c_ulong)()
            try:
                if not self.lib.XQueryTree(self.display, window, C.byref(root), C.byref(parent),
                                           C.byref(children), C.byref(count)):
                    raise fc.Refused('Parent unavailable')
                return {'root': root.value, 'parent': parent.value}
            finally:
                if children:
                    self.lib.XFree(children)
        return self.query('XQueryTree', window, read)

    def snapshot(self, identity):
        verified = self.verify(identity)
        window = identity['window']
        before = self.tree(window)
        geometry = self.geometry(window)['parent_relative_geometry']

        def translate():
            x, y, child = C.c_int(), C.c_int(), C.c_ulong()
            if not self.lib.XTranslateCoordinates(self.display, window, self.root, 0, 0,
                                                 C.byref(x), C.byref(y), C.byref(child)):
                raise fc.Refused('Root translation unavailable')
            return [x.value, y.value]

        origin = self.query('XTranslateCoordinates', window, translate)

        def attributes():
            attrs = fc.WindowAttributes()
            if not self.lib.XGetWindowAttributes(self.display, window, C.byref(attrs)):
                raise fc.Refused('Window attributes unavailable')
            return {'root': attrs.root, 'override_redirect': bool(attrs.override_redirect),
                    'map_state': attrs.map_state}

        management = self.query('XGetWindowAttributes', window, attributes)
        management.update(listed_as_managed=window in (self.prop(self.root, '_NET_CLIENT_LIST') or []),
                          wm_check=self.prop(self.root, '_NET_SUPPORTING_WM_CHECK'))
        state = {'geometry': origin + geometry[2:], 'parent': before['parent'],
                 'states': self.prop(window, '_NET_WM_STATE') or [],
                 'frame_extents': self.prop(window, '_NET_FRAME_EXTENTS'),
                 'desktop': self.prop(window, '_NET_WM_DESKTOP'),
                 'wm_state': self.prop(window, 'WM_STATE'), 'management': management,
                 'wm_class': verified['wm_class']}

        def focus():
            window, revert = C.c_ulong(), C.c_int()
            self.lib.XGetInputFocus(self.display, C.byref(window), C.byref(revert))
            return {'input_focus': window.value, 'focus_revert': revert.value}

        state['focus'] = self.query('XGetInputFocus', None, focus)
        state['focus'].update(active_window=(self.prop(self.root, '_NET_ACTIVE_WINDOW') or [0])[0],
                              current_desktop=self.prop(self.root, '_NET_CURRENT_DESKTOP'))
        after = self.tree(window)
        self.verify(identity)
        state.update(parent_after_queries=after['parent'],
                     parent_checks_disagree=before != after)
        return state


class Create(C.Structure):
    _fields_ = fc.HEADER + [('parent', C.c_ulong), ('window', C.c_ulong)]
    _fields_ += [(n, C.c_int) for n in ('x', 'y', 'width', 'height', 'border_width', 'override_redirect')]


class Configure(C.Structure):
    _fields_ = fc.HEADER + [('event_window', C.c_ulong), ('window', C.c_ulong)]
    _fields_ += [(n, C.c_int) for n in ('x', 'y', 'width', 'height', 'border_width')]
    _fields_ += [('above', C.c_ulong), ('override_redirect', C.c_int)]


class Reparent(C.Structure):
    _fields_ = fc.HEADER + [('event_window', C.c_ulong), ('window', C.c_ulong),
                          ('parent', C.c_ulong), ('x', C.c_int), ('y', C.c_int),
                          ('override_redirect', C.c_int)]


class Structure(C.Structure):
    _fields_ = fc.HEADER + [('event_window', C.c_ulong), ('window', C.c_ulong)]


class FocusEvent(C.Structure):
    _fields_ = fc.HEADER + [('window', C.c_ulong), ('mode', C.c_int), ('detail', C.c_int)]


class Event(C.Union):
    _fields_ = [('type', C.c_int), ('create', Create), ('configure', Configure),
                ('reparent', Reparent), ('structure', Structure), ('focus', FocusEvent),
                ('property', fc.PropertyEvent), ('pad', C.c_long * 24)]


def decode(event, atoms):
    kind = event.type
    if kind not in NAMES:
        return None
    part = (event.create if kind == 16 else event.configure if kind == 22 else
            event.reparent if kind == 21 else event.property if kind == 28 else
            event.focus if kind in (9, 10) else event.structure)
    row = {'native_type': NAMES[kind], 'window': part.window,
           'observed_mono_ns': time.monotonic_ns(), 'serial': part.serial,
           'send_event': bool(part.send_event)}
    if kind in (16, 22):
        row.update(event_geometry=[part.x, part.y, part.width, part.height, part.border_width],
                   override_redirect=bool(part.override_redirect))
    if kind in (16, 21):
        row['parent'] = part.parent
    if kind in (17, 18, 19, 21, 22):
        row['delivery_window'] = part.event_window
    if kind in (9, 10):
        row.update(mode=part.mode, detail=part.detail)
    if kind == 28:
        if part.atom not in atoms:
            return None
        row.update(property=atoms[part.atom], server_time_ms=part.time, property_state=part.state)
    return row


def binding_at(path, fixture, not_before):
    if not path.exists():
        return None
    if path.stat().st_size > 8192:
        raise fc.Refused('Oversized binding')
    value = json.loads(path.read_text())
    pid, start = value['pid'], value['start_ticks']
    if not (type(pid) is int and pid > 1 and type(start) is int and start > 1):
        raise fc.Refused('Invalid binding PID/start')
    if fc.process_start(pid) != start:
        raise fc.Refused('Binding process ended or was reused')
    if fixture:
        if value.get('kind') != 'fixture' or not isinstance(value.get('token'), str) or not re.fullmatch(r'[0-9a-f]{32}', value['token']):
            raise fc.Refused('Invalid fixture binding')
    else:
        if start <= not_before:
            raise fc.Refused('Pre-existing or same-tick process refused')
        if (Path('/proc') / str(pid) / 'comm').read_text().strip() != 'dota2':
            raise fc.Refused('Binding process is not dota2')
        log = Path(value['sdl_log']).resolve()
        if not (log.is_relative_to(ROOT / '.local') and log.name == 'events.jsonl'):
            raise fc.Refused('SDL log outside diagnostic scope')
        env = (Path('/proc') / str(pid) / 'environ').read_bytes().split(b'\0')
        if b'LDF_SDL_TRACE_LOG=' + os.fsencode(log) not in env:
            raise fc.Refused('Collector/launch binding mismatch')
    if fc.process_start(pid) != start:
        raise fc.Refused('Binding process changed during admission')
    return value


def observe(args):
    x, stopped, target, binding = None, False, None, None
    pending, candidates = deque(), {}
    dropped = 0
    rows = 0
    reason = 'deadline'
    last_sample = last_discovery = 0
    not_before = int(time.clock_gettime(time.CLOCK_BOOTTIME) * os.sysconf('SC_CLK_TCK'))
    with os.fdopen(os.open(args.log, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as log:
        def emit(event, **data):
            nonlocal rows
            rows += 1
            assert rows <= 4096, 'Native record budget exhausted'
            log.write(json.dumps({'seq': rows, 'event': event, 'record_mono_ns': time.monotonic_ns(),
                                  **data}) + '\n')
            log.flush()

        def stop(signum, frame):
            nonlocal stopped
            stopped = True

        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        try:
            if not args.fixture:
                fc.require_game_closed()
            x = NativeX11()
            x.lib.XNextEvent.argtypes = [C.c_void_p, C.POINTER(Event)]
            x.lib.XConnectionNumber.argtypes, x.lib.XConnectionNumber.restype = [C.c_void_p], C.c_int
            atoms = {x.atom(n): n for n in ROOT_PROPS + TARGET_PROPS if x.atom(n)}
            select_begin = time.monotonic_ns()
            x.lib.XSelectInput(x.display, x.root, SUBSTRUCTURE | PROPERTY)
            x.sync()
            ready_ns = time.monotonic_ns()
            emit('ready', schema=SCHEMA, seconds=args.seconds, not_before_ticks=not_before,
                 root_mask=SUBSTRUCTURE | PROPERTY, own_connection=True,
                 root_select_begin_ns=select_begin, root_select_end_ns=ready_ns,
                 clock='CLOCK_MONOTONIC', time_namespace=os.readlink('/proc/self/ns/time'),
                 time_namespace_offsets=Path('/proc/self/timens_offsets').read_text(),
                 boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                 geometry_query_atomic=False, candidate_selection_gap_possible=True,
                 early_coverage_complete=False, coverage_gaps=COVERAGE_GAPS,
                 query_end_semantics='after individual query decode and XSync error check')
            deadline = time.monotonic() + args.seconds
            while not stopped and time.monotonic() < deadline and rows < 4090:
                changed = False
                for _ in range(512):
                    if rows >= 4090:
                        break
                    if not x.lib.XPending(x.display):
                        break
                    event = Event()
                    x.lib.XNextEvent(x.display, C.byref(event))
                    row = decode(event, atoms)
                    if row is None:
                        continue
                    window = row['window']
                    if event.type == 16 and target is None:
                        # A new CreateNotify starts a new XID generation.
                        if window in candidates:
                            candidates.pop(window)
                            pending = deque(r for r in pending if r['window'] != window)
                        if len(candidates) >= 128:
                            dropped += 1
                        else:
                            begin = time.monotonic_ns()
                            try:
                                x.lib.XSelectInput(x.display, window, STRUCTURE | PROPERTY | FOCUS)
                                x.sync()
                                candidates[window] = {'select_begin_ns': begin,
                                    'select_end_ns': time.monotonic_ns(), 'discovery': 'CreateNotify',
                                    'create_observed_ns': row['observed_mono_ns']}
                            except fc.Refused:
                                pass  # Short-lived unrelated candidates may disappear before selection.
                    if target:
                        if window in (target['window'], x.root):
                            emit('native_event', **row)
                            changed = True
                    elif window in candidates or window == x.root:
                        if len(pending) == 2048:
                            pending.popleft()
                            dropped += 1
                        pending.append(row)
                    if event.type == 17:
                        if target and window == target['window']:
                            reason, stopped = 'target_destroyed', True
                        elif not target:
                            candidates.pop(window, None)
                            pending = deque(r for r in pending if r['window'] != window)
                if stopped:
                    break
                if binding is None:
                    binding = binding_at(args.binding, args.fixture, not_before)
                now = time.monotonic()
                if binding and target is None and now - last_discovery >= .02:
                    last_discovery = now
                    matches = []
                    for window in list(candidates):
                        try:
                            x.queries.clear()
                            if args.fixture:
                                identity = dict(binding, window=window)
                            else:
                                identity = {'kind': fc.DOTA_SCOPE, 'window': window,
                                            'pid': binding['pid'], 'start_ticks': binding['start_ticks']}
                            x.verify(identity)
                            matches.append(identity)
                        except (fc.Refused, OSError):
                            continue
                    if len(matches) > 1:
                        raise fc.Refused('Ambiguous target windows')
                    if matches:
                        target = matches[0]
                        x.queries.clear()
                        verified = x.verify(target)
                        emit('target_bound', identity=target, selection=candidates[target['window']],
                             verification=verified, identity_queries=x.queries[:],
                             prebinding_drops=dropped, ready_mono_ns=ready_ns,
                             target_time_namespace=os.readlink(f'/proc/{target["pid"]}/ns/time'),
                             target_time_namespace_offsets=Path(f'/proc/{target["pid"]}/timens_offsets').read_text())
                        for row in pending:
                            if row['window'] in (target['window'], x.root):
                                emit('native_event', **row, published_after_binding=True)
                        pending.clear()
                        candidates = {target['window']: candidates[target['window']]}
                        changed = True
                if target and (changed or now - last_sample >= .2):
                    last_sample = now
                    x.queries.clear()
                    begin = time.monotonic_ns()
                    try:
                        state = x.snapshot(target)
                    except (fc.Refused, OSError) as error:
                        emit('snapshot_error', begin_ns=begin, end_ns=time.monotonic_ns(),
                             queries=x.queries[:], error=type(error).__name__ + ': ' + str(error))
                        reason = 'target_unavailable'
                        break
                    end = time.monotonic_ns()
                    emit('snapshot', begin_ns=begin, end_ns=end, state=state,
                         queries=x.queries[:], query_group_not_atomic=True)
                select.select([x.lib.XConnectionNumber(x.display)], [], [], min(.02, max(0, deadline - time.monotonic())))
            if rows >= 4090:
                reason = 'record_budget'
            elif stopped and reason == 'deadline':
                reason = 'controller_stop'
            emit('finished', reason=reason, bound=target is not None, prebinding_drops=dropped,
                 wm_requests_sent=len(x.messages), other_window_buffers_persisted=False)
            return 0 if target else 2
        except BaseException as error:
            emit('observer_error', error=type(error).__name__ + ': ' + str(error))
            return 2
        finally:
            if x:
                x.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binding', type=Path, required=True)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--seconds', type=float, default=90)
    parser.add_argument('--fixture', action='store_true', help='Owned token-bound calibration only')
    args = parser.parse_args()
    if not 1 <= args.seconds <= 120:
        parser.error('seconds must be between 1 and 120')
    return observe(args)


if __name__ == '__main__':
    raise SystemExit(main())
