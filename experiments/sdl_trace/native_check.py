#!/usr/bin/env python3
"""Calibrate the external native observer on owned, unmapped X11 windows."""
import ctypes as C
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import native_watch as nw


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def wait_for(path, event, timeout=4):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = next((r for r in rows(path) if r['event'] == event), None)
        if found:
            return found
        time.sleep(.02)
    raise AssertionError('Missing native event: ' + event)


def private_json(path, value):
    temporary = path.with_suffix('.pending')
    with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
        json.dump(value, f)
    assert not path.exists()
    temporary.rename(path)


def binding_calibration(directory):
    path = directory / 'binding-guards.json'
    valid = {'kind': 'fixture', 'pid': os.getpid(),
             'start_ticks': nw.fc.process_start(os.getpid()), 'token': secrets.token_hex(16)}

    def write(value):
        path.write_text(json.dumps(value))
        path.chmod(0o600)

    write(valid)
    assert nw.binding_at(path, True, valid['start_ticks']) == valid
    cases = [dict(valid, pid=True), dict(valid, start_ticks=True),
             dict(valid, start_ticks=valid['start_ticks'] + 1),
             dict(valid, token='z' * 32), dict(valid, kind='other')]
    for value in cases:
        write(value)
        try:
            nw.binding_at(path, True, 0)
        except nw.fc.Refused:
            pass
        else:
            raise AssertionError('Invalid binding accepted')
    write(valid)
    for boundary in (valid['start_ticks'], valid['start_ticks'] + 1):
        try:
            nw.binding_at(path, False, boundary)
        except nw.fc.Refused as error:
            assert 'Pre-existing' in str(error)
        else:
            raise AssertionError('Preexisting/same-tick process accepted')
    with patch.object(nw.fc, 'process_start', side_effect=[valid['start_ticks'], valid['start_ticks'] + 1]):
        try:
            nw.binding_at(path, True, 0)
        except nw.fc.Refused as error:
            assert 'changed during admission' in str(error)
        else:
            raise AssertionError('Binding identity race accepted')


def identity_calibration(directory):
    # Exercise the actual X property boundary, including the previously accepted type.
    x = nw.NativeX11()
    token = secrets.token_hex(16)
    window = x.lib.XCreateSimpleWindow(x.display, x.root, 0, 0, 320, 240, 0, 0, 0)
    identity = {'kind': 'fixture', 'window': window, 'pid': os.getpid(),
                'start_ticks': nw.fc.process_start(os.getpid()), 'token': token}
    classes = nw.fc.CLASS + b'\0' + nw.fc.CLASS + b'\0'

    def refused(label):
        x.queries.clear()
        try:
            x.verify(identity)
        except nw.fc.Refused:
            return
        raise AssertionError('Strict identity accepted ' + label)

    try:
        x.set_prop(window, 'WM_CLASS', 'STRING', classes)
        x.set_prop(window, '_LDF_RECOVERY_POC_TOKEN', 'STRING', token.encode())
        x.set_prop(window, '_NET_WM_PID', 'WINDOW', [os.getpid()])
        refused('_NET_WM_PID WINDOW/32')
        x.set_prop(window, '_NET_WM_PID', 'STRING', str(os.getpid()).encode())
        refused('_NET_WM_PID STRING/8')
        x.set_prop(window, '_NET_WM_PID', 'CARDINAL', [os.getpid(), os.getpid()])
        refused('multi-value PID')
        x.set_prop(window, '_NET_WM_PID', 'CARDINAL', [os.getpid()])
        x.set_prop(window, 'WM_CLASS', 'UTF8_STRING', classes)
        refused('WM_CLASS wrong type')
        for value in (classes.upper(), classes[:-1], classes + b'\0', b'other\0' + nw.fc.CLASS + b'\0'):
            x.set_prop(window, 'WM_CLASS', 'STRING', value)
            refused('nonexact WM_CLASS')
        x.set_prop(window, 'WM_CLASS', 'STRING', classes)
        with patch.object(nw.fc, 'process_start', side_effect=[identity['start_ticks'], identity['start_ticks'] + 1]):
            refused('process identity changing across property reads')
        verified = x.verify(identity)
        assert verified['wm_class'] == {'instance': nw.fc.CLASS.decode(), 'class': nw.fc.CLASS.decode()}
        x.queries.clear()
        state = x.snapshot(identity)
        assert state['geometry'][2:4] == [320, 240]
        assert not state['parent_checks_disagree']
        queries = x.queries[:]
        names = {q['api'] for q in queries}
        assert {'XGetGeometry', 'XTranslateCoordinates', 'XQueryTree',
                'XGetWindowAttributes', 'XGetWindowProperty', 'XGetInputFocus'} <= names
        assert all(q['begin_ns'] <= q['end_ns'] and q['ok'] for q in queries)
        assert all(a['end_ns'] <= b['begin_ns'] for a, b in zip(queries, queries[1:]))
        nw.fc.write_private(directory / 'strict-queries.json', queries)

        parent = x.lib.XCreateSimpleWindow(x.display, x.root, 0, 0, 400, 300, 0, 0, 0)
        original_tree = x.tree
        moved = False

        def reparent_between_queries(target):
            nonlocal moved
            result = original_tree(target)
            if not moved:
                x.lib.XReparentWindow.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_int, C.c_int]
                x.lib.XReparentWindow(x.display, window, parent, 10, 15)
                x.sync()
                moved = True
            return result

        try:
            x.queries.clear()
            with patch.object(x, 'tree', side_effect=reparent_between_queries):
                changed = x.snapshot(identity)
            assert changed['parent_checks_disagree']
            assert changed['parent'] == x.root and changed['parent_after_queries'] == parent
            nw.fc.write_private(directory / 'parent-change-queries.json', x.queries)
        finally:
            x.lib.XReparentWindow(x.display, window, x.root, 0, 0)
            x.lib.XDestroyWindow(x.display, parent)
            x.sync()

        absent = x.lib.XCreateSimpleWindow(x.display, x.root, 0, 0, 1, 1, 0, 0, 0)
        x.lib.XDestroyWindow(x.display, absent)
        x.sync()
        x.queries.clear()
        try:
            x.geometry(absent)
        except nw.fc.Refused:
            pass
        else:
            raise AssertionError('Destroyed-window geometry accepted')
        error = x.queries[-1]
        assert error['api'] == 'XGetGeometry' and not error['ok']
        assert error['begin_ns'] <= error['end_ns'] and error['error']
        nw.fc.write_private(directory / 'query-error.json', error)
    finally:
        x.lib.XDestroyWindow(x.display, window)
        x.sync()
        x.close()


def rejected_then_corrected(directory):
    """Invalid identity must publish no candidate data and remain retryable."""
    x = nw.fc.X11()
    watcher = None
    window = 0
    log, binding = directory / 'identity-retry.jsonl', directory / 'identity-retry-binding.json'
    token = secrets.token_hex(16)
    try:
        watcher = subprocess.Popen([sys.executable, str(nw.ROOT / 'native_watch.py'),
            '--fixture', '--binding', str(binding), '--log', str(log), '--seconds', '6'],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        ready = wait_for(log, 'ready')
        assert ready['schema'] == nw.SCHEMA and not ready['early_coverage_complete']
        window = x.lib.XCreateSimpleWindow(x.display, x.root, 0, 0, 320, 240, 0, 0, 0)
        x.set_prop(window, 'WM_CLASS', 'STRING', nw.fc.CLASS + b'\0' + nw.fc.CLASS + b'\0')
        x.set_prop(window, '_NET_WM_PID', 'WINDOW', [os.getpid()])
        x.set_prop(window, '_LDF_RECOVERY_POC_TOKEN', 'STRING', token.encode())
        private_json(binding, {'kind': 'fixture', 'pid': os.getpid(),
                              'start_ticks': nw.fc.process_start(os.getpid()), 'token': token})
        time.sleep(.2)
        assert watcher.poll() is None
        assert {r['event'] for r in rows(log)} == {'ready'}, 'Rejected candidate was persisted'
        x.set_prop(window, '_NET_WM_PID', 'CARDINAL', [os.getpid()])
        bound = wait_for(log, 'target_bound')
        assert bound['identity']['window'] == window
        assert bound['verification']['wm_class']['class'] == nw.fc.CLASS.decode()
        watcher.terminate()
        _, stderr = watcher.communicate(timeout=4)
        assert watcher.returncode == 0, stderr
        snapshots = [r for r in rows(log) if r['event'] == 'snapshot']
        assert snapshots and all(r['queries'] for r in snapshots)
        for snapshot in snapshots:
            assert snapshot['query_group_not_atomic']
            assert all(snapshot['begin_ns'] <= q['begin_ns'] <= q['end_ns'] <= snapshot['end_ns']
                       for q in snapshot['queries'])
    finally:
        if watcher and watcher.poll() is None:
            watcher.kill()
            watcher.communicate(timeout=4)
        if window:
            x.lib.XDestroyWindow(x.display, window)
        x.sync()
        x.close()


def scenario(directory, observed):
    x = nw.fc.X11()
    windows, watcher = [], None
    token = secrets.token_hex(16)
    identity = {'kind': 'fixture', 'pid': os.getpid(),
                'start_ticks': nw.fc.process_start(os.getpid()), 'token': token}
    log, binding = directory / 'native.jsonl', directory / 'binding.json'
    try:
        if observed:
            watcher = subprocess.Popen([sys.executable, str(nw.ROOT / 'native_watch.py'),
                '--binding', str(binding), '--log', str(log), '--seconds', '12', '--fixture'],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            wait_for(log, 'ready')
        target = x.lib.XCreateSimpleWindow(x.display, x.root, 100, 80, 3440, 1403, 0, 0, 0)
        windows.append(target)
        x.lib.XSelectInput(x.display, target, nw.STRUCTURE)
        x.sync()
        time.sleep(.08)
        x.set_prop(target, 'WM_CLASS', 'STRING', nw.fc.CLASS + b'\0' + nw.fc.CLASS + b'\0')
        x.set_prop(target, '_NET_WM_PID', 'CARDINAL', [os.getpid()])
        x.set_prop(target, '_LDF_RECOVERY_POC_TOKEN', 'STRING', token.encode())
        x.set_prop(target, '_NET_FRAME_EXTENTS', 'CARDINAL', [0, 0, 37, 0])
        x.lib.XResizeWindow.argtypes = [C.c_void_p, C.c_ulong, C.c_uint, C.c_uint]
        x.lib.XResizeWindow(x.display, target, 3440, 1440)
        x.sync()
        time.sleep(.08)
        private_json(binding, identity)
        if observed:
            bound = wait_for(log, 'target_bound')
            assert bound['identity']['window'] == target
        parent = x.lib.XCreateSimpleWindow(x.display, x.root, 0, 0, 3500, 1500, 0, 0, 0)
        windows.append(parent)
        x.lib.XReparentWindow.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_int, C.c_int]
        x.lib.XReparentWindow(x.display, target, parent, 10, 15)
        x.lib.XResizeWindow(x.display, target, 3440, 1403)
        x.sync()
        event = nw.Event()
        event.configure.type, event.configure.event_window, event.configure.window = 22, target, target
        event.configure.width, event.configure.height = 999, 888
        x.lib.XSendEvent.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.POINTER(nw.Event)]
        assert x.lib.XSendEvent(x.display, target, 0, nw.STRUCTURE, C.byref(event))
        x.sync()
        time.sleep(.15)
        state = x.snapshot(dict(identity, window=target))
        assert state['geometry'][2:4] == [3440, 1403] and state['parent'] == parent
        assert state['frame_extents'] == [0, 0, 37, 0]
        own = nw.fc.WindowAttributes()
        assert x.lib.XGetWindowAttributes(x.display, target, C.byref(own))
        x.sync()
        assert own.your_event_mask == nw.STRUCTURE, 'Observer altered this connection\'s selection'
        assert x.lib.XPending(x.display) > 0, 'Observer consumed fixture connection events'
        if observed:
            watcher.terminate()
            stdout, stderr = watcher.communicate(timeout=4)
            assert watcher.returncode == 0, stderr
            data = rows(log)
            assert not any(r['event'] in ('observer_error', 'snapshot_error') for r in data), data
            actual = [r for r in data if r['event'] == 'native_event']
            assert any(r['native_type'] == 'CreateNotify' and r['event_geometry'][2:4] == [3440, 1403] for r in actual)
            assert any(r['native_type'] == 'ConfigureNotify' and r['event_geometry'][2:4] == [3440, 1440]
                       and r.get('published_after_binding') for r in actual)
            assert any(r['native_type'] == 'ReparentNotify' and r['parent'] == parent for r in actual)
            assert any(r['native_type'] == 'ConfigureNotify' and r['event_geometry'][2:4] == [3440, 1403] for r in actual)
            assert any(r['native_type'] == 'ConfigureNotify' and r['send_event']
                       and r['event_geometry'][2:4] == [999, 888] for r in actual)
            assert data[-1]['event'] == 'finished' and data[-1]['wm_requests_sent'] == 0
            assert data[-1]['prebinding_drops'] == 0
            assert all(r.get('window', target) in (target, x.root) for r in actual)
            assert log.stat().st_mode & 0o777 == 0o600
        return {'size': state['geometry'][2:4], 'frame_extents': state['frame_extents'],
                'reparented': True, 'own_event_mask_unchanged': True,
                'own_events_not_consumed': True}
    finally:
        if watcher and watcher.poll() is None:
            watcher.kill()
            watcher.communicate(timeout=4)
        for window in windows:
            x.lib.XDestroyWindow(x.display, window)
        x.sync()
        x.close()


def main():
    nw.fc.require_game_closed()
    directory = Path(tempfile.mkdtemp(prefix='native-check-', dir=nw.ROOT / '.local'))
    binding_calibration(directory)
    identity_calibration(directory)
    rejected_then_corrected(directory)
    baseline, observed = directory / 'baseline', directory / 'observed'
    baseline.mkdir(mode=0o700)
    observed.mkdir(mode=0o700)
    assert scenario(baseline, False) == scenario(observed, True)
    log = directory / 'deadline.jsonl'
    result = subprocess.run([sys.executable, str(nw.ROOT / 'native_watch.py'), '--fixture',
        '--binding', str(directory / 'absent-binding.json'), '--log', str(log), '--seconds', '1'],
        capture_output=True, text=True, timeout=5)
    assert result.returncode == 2, result.stderr
    assert rows(log)[-1]['event'] == 'finished' and not rows(log)[-1]['bound']
    print(json.dumps({'native_calibration': 'pass', 'baseline_unchanged': True,
                      'schema': nw.SCHEMA, 'strict_property_types': True,
                      'exact_class_pair': True, 'process_rechecked': True,
                      'binding_guards_and_race': True,
                      'individual_query_intervals_and_error': True,
                      'parent_change_distinguished': True,
                      'invalid_identity_not_persisted_and_retryable': True,
                      'prebinding_resize': True, 'reparent_subscription': True,
                      'synthetic_event_distinguished': True, 'deadline': True,
                      'private_directory': str(directory)}))


if __name__ == '__main__':
    main()
