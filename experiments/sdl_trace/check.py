#!/usr/bin/env python3
"""Calibrate app-boundary delivery and deliberate loss against bundled SDL."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
LIBRARY = Path.home() / '.local/share/Steam/steamapps/common/dota 2 beta/game/bin/linuxsteamrt64/libSDL3.so.0'
RESIZED = 0x206
PIXEL_SIZE = 0x207


class WindowEvent(C.Structure):
    _fields_ = [('type', C.c_uint32), ('reserved', C.c_uint32),
                ('timestamp', C.c_uint64), ('window', C.c_uint32),
                ('data1', C.c_int32), ('data2', C.c_int32)]


class Event(C.Union):
    _fields_ = [('window', WindowEvent), ('padding', C.c_uint8 * 128),
                ('alignment', C.c_uint64)]


def fixture(mode):
    os.environ['SDL_VIDEO_DRIVER'] = 'dummy'
    sdl = C.CDLL(str(LIBRARY), mode=os.RTLD_GLOBAL, use_errno=True)
    callback_type = C.CFUNCTYPE(C.c_bool, C.c_void_p, C.POINTER(Event))
    signatures = {
        'SDL_Init': ([C.c_uint32], C.c_bool),
        'SDL_CreateWindow': ([C.c_char_p, C.c_int, C.c_int, C.c_uint64], C.c_void_p),
        'SDL_DestroyWindow': ([C.c_void_p], None),
        'SDL_GetWindowID': ([C.c_void_p], C.c_uint32),
        'SDL_SetWindowSize': ([C.c_void_p, C.c_int, C.c_int], C.c_bool),
        'SDL_GetWindowSize': ([C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)], C.c_bool),
        'SDL_GetWindowSizeInPixels': ([C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)], C.c_bool),
        'SDL_PushEvent': ([C.POINTER(Event)], C.c_bool),
        'SDL_PollEvent': ([C.POINTER(Event)], C.c_bool),
        'SDL_PeepEvents': ([C.POINTER(Event), C.c_int, C.c_int, C.c_uint32, C.c_uint32], C.c_int),
        'SDL_WaitEvent': ([C.POINTER(Event)], C.c_bool),
        'SDL_WaitEventTimeout': ([C.POINTER(Event), C.c_int32], C.c_bool),
        'SDL_FlushEvent': ([C.c_uint32], None),
        'SDL_FlushEvents': ([C.c_uint32, C.c_uint32], None),
        'SDL_SetEventFilter': ([callback_type, C.c_void_p], None),
        'SDL_Quit': ([], None),
    }
    for name, (args, result) in signatures.items():
        function = getattr(sdl, name)
        function.argtypes, function.restype = args, result
    assert C.sizeof(Event) == 128 and WindowEvent.data1.offset == 20
    assert sdl.SDL_Init(0x20)
    window = None
    try:
        window = sdl.SDL_CreateWindow(b'Owned SDL trace calibration', 3440, 1403, 0)
        assert window
        window_id = sdl.SDL_GetWindowID(window)
        event = Event()
        while sdl.SDL_PollEvent(C.byref(event)):
            pass
        for getter in [sdl.SDL_GetWindowSize, sdl.SDL_GetWindowSizeInPixels]:
            initial_w, initial_h = C.c_int(), C.c_int()
            assert getter(window, C.byref(initial_w), C.byref(initial_h))
            assert (initial_w.value, initial_h.value) == (3440, 1403)
        assert sdl.SDL_SetWindowSize(window, 3440, 1440)
        w, h = C.c_int(), C.c_int()
        assert sdl.SDL_GetWindowSize(window, C.byref(w), C.byref(h))
        assert (w.value, h.value) == (3440, 1440)
        for getter in [sdl.SDL_GetWindowSize, sdl.SDL_GetWindowSizeInPixels]:
            assert getter(window, C.byref(w), C.byref(h))
            assert (w.value, h.value) == (3440, 1440)
        sdl.SDL_FlushEvents(0, 0xffff)
        event = Event()
        event.window.type = RESIZED
        event.window.window = window_id
        event.window.data1, event.window.data2 = 3440, 1440
        filter_calls = []

        @callback_type
        def rejecting_filter(userdata, incoming):
            assert userdata == 12345
            filter_calls.append(incoming.contents.window.type)
            return incoming.contents.window.type != RESIZED

        if mode == 'filter':
            sdl.SDL_SetEventFilter(rejecting_filter, C.c_void_p(12345))
        pushed = bool(sdl.SDL_PushEvent(C.byref(event)))
        assert pushed == (mode != 'filter')
        if mode == 'flush':
            sdl.SDL_FlushEvent(RESIZED)
        output = Event()
        if mode == 'poll':
            received = int(sdl.SDL_PollEvent(C.byref(output)))
        elif mode == 'peep':
            received = sdl.SDL_PeepEvents(C.byref(output), 1, 2, RESIZED, RESIZED)
        elif mode == 'peek':
            received = sdl.SDL_PeepEvents(C.byref(output), 1, 1, RESIZED, RESIZED)
        elif mode == 'wait':
            received = int(sdl.SDL_WaitEvent(C.byref(output)))
        else:
            received = int(sdl.SDL_WaitEventTimeout(C.byref(output), 0))
        assert received == (0 if mode in {'filter', 'flush'} else 1)
        result = {'mode': mode, 'pushed': pushed, 'received': received,
                  'size': [w.value, h.value], 'filter_calls': filter_calls}
        if received:
            assert output.window.type == RESIZED
            assert (output.window.data1, output.window.data2) == (3440, 1440)
            result['peeked' if mode == 'peek' else 'delivered'] = [
                output.window.type, output.window.data1, output.window.data2]
        if mode == 'peek':
            sdl.SDL_FlushEvent(RESIZED)
            assert not sdl.SDL_WaitEventTimeout(C.byref(output), 0)
        if mode == 'filter':
            sdl.SDL_SetEventFilter(callback_type(), None)
        # Non-window payload remains outside the trace, even when consumed.
        marker = C.create_string_buffer(b'PRIVATE_TRACE_TEST_PAYLOAD')
        unrelated = Event()
        unrelated.window.type = 0x8001
        C.c_void_p.from_buffer(unrelated, 24).value = C.addressof(marker)
        assert sdl.SDL_PushEvent(C.byref(unrelated))
        while sdl.SDL_PollEvent(C.byref(output)):
            pass
        print(json.dumps(result), flush=True)
    finally:
        if window:
            sdl.SDL_DestroyWindow(window)
        sdl.SDL_Quit()


def check():
    for mode in ['poll', 'peep', 'peek', 'wait', 'timeout', 'flush', 'filter']:
        command = [sys.executable, str(Path(__file__).resolve()), '--fixture', mode]
        environment = dict(os.environ)
        environment.pop('SDL3_DYNAMIC_API', None)
        baseline = subprocess.run(command, env=environment, text=True, capture_output=True,
                                  timeout=10, check=True)
        traced = subprocess.run([sys.executable, str(ROOT / 'run.py'), '--', *command],
                                env=environment, text=True, capture_output=True,
                                timeout=10, check=True)
        lines = traced.stdout.splitlines()
        metadata = json.loads(lines[0])
        assert json.loads(baseline.stdout) == json.loads(lines[-1]), (mode, baseline.stdout, traced.stdout)
        path = Path(metadata['sdl_trace_log'])
        assert path.stat().st_mode & 0o777 == 0o600
        body = path.read_text()
        records = [json.loads(line) for line in body.splitlines()]
        assert records[0]['stage'] == 'ready', (mode, records)
        assert any(row['stage'] == 'watch_installed' and row['a'] == 1 for row in records)
        assert 'PRIVATE_TRACE_TEST_PAYLOAD' not in body
        assert all(row['type'] == 0 or 0x202 <= row['type'] <= 0x219 for row in records)
        for api in ['SDL_GetWindowSize', 'SDL_GetWindowSizeInPixels']:
            queries = [r for r in records if r['stage'] == 'size_query' and r['api'] == api]
            assert {r['data2'] for r in queries} == {1403, 1440}, (api, queries)
            assert all(r['caller_module'].startswith('libffi.so') for r in queries)
        # The fixture emits the same final resize twice: real resize then push.
        final_watch = [row for row in records if row['stage'] == 'watch'
                       and row['type'] == RESIZED and row['data2'] == 1440]
        final_dequeue = [row for row in records if row['stage'] == 'dequeue'
                         and row['type'] == RESIZED and row['data2'] == 1440]
        assert final_watch, (mode, records)
        if mode in {'flush', 'filter', 'peek'}:
            assert not final_dequeue, (mode, records)
        else:
            api = {'poll': 'SDL_PollEvent', 'peep': 'SDL_PeepEvents',
                   'wait': 'SDL_WaitEvent', 'timeout': 'SDL_WaitEventTimeout'}[mode]
            assert any(row['api'] == api for row in final_dequeue), (mode, records)
            delivered = [row for row in final_dequeue if row['api'] == api]
            assert all(row['caller_module'].startswith('libffi.so') for row in delivered), delivered
            assert all(row['caller_offset'] > 0 for row in delivered), delivered
        print(json.dumps({'case': mode, 'passed': True,
                          'baseline_unchanged': True, 'trace': str(path)}), flush=True)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--fixture':
        fixture(sys.argv[2])
    else:
        check()
