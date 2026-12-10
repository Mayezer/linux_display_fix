"""Bounded observer of the pinned resolution-panel descriptor and radio branch.

Software breakpoints change mapped instructions temporarily. No inferior calls
or game-data writes. Use LDF_SELECTOR_CONFIG; never reuse offsets after an update.
"""
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import threading
import time

import gdb

CONFIG = json.loads(Path(os.environ['LDF_SELECTOR_CONFIG']).read_text())
FIXTURE = CONFIG['mode'] == 'fixture'
EXPECTED = {
    'client': 'f3c578c4937b53dabd5c150303fabbdbdc68fa6f80cb32b3e1de45e3e8e035cc',
    'engine': '34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5',
    'renderer': '5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11',
}
PATHS = {
    'A': {'pending_return': 0x79427a2, 'current_return': 0x79427b7,
          'desktop_return_1': 0x7942c98, 'desktop_return_2': 0x7942d35,
          'native_call': 0x7942a75, 'custom_call': 0x7942b7f,
          'native_member': 0x4e0, 'custom_member': 0x4e8},
    'B': {'pending_return': 0x81e7322, 'current_return': 0x81e7337,
          'desktop_return_1': 0x81e7818, 'desktop_return_2': 0x81e78b5,
          'native_call': 0x81e75f5, 'custom_call': 0x81e76ff,
          'native_member': 0x268, 'custom_member': 0x270},
}
points, bases, files, segments = {}, {}, {}, {}
chosen_frames = {}
last_event = timer = None
expired = False
rows = bytes_read = 0
log = os.fdopen(os.open(CONFIG['log'], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w')


def emit(event, **data):
    global rows
    rows += 1
    thread = gdb.selected_thread()
    log.write(json.dumps({'seq': rows, 'mono_ns': time.monotonic_ns(),
                         'event': event, 'pid': gdb.selected_inferior().pid,
                         'tid': thread.ptid[1] if thread else None, **data}) + '\n')
    log.flush()


def reg(name):
    return int(gdb.parse_and_eval('$' + name))


def read(address, length):
    global bytes_read
    assert address > 4096 and 0 < length <= 128
    assert bytes_read + length <= 65536, 'read budget exhausted'
    result = bytes(gdb.selected_inferior().read_memory(address, length))
    bytes_read += length
    return result


def pointer(address):
    return struct.unpack('<Q', read(address, 8))[0]


def descriptor(address):
    if not address:
        return None
    return {'address': address, 'size': list(struct.unpack('<ii', read(address + 8, 8))),
            'flags': read(address + 0x25, 1)[0]}


def identity():
    proc = Path('/proc') / str(gdb.selected_inferior().pid)
    start = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
    if not FIXTURE:
        assert start == CONFIG['start_ticks']
        assert (proc / 'comm').read_text().strip() == 'dota2'
    return proc


def disk(name, address, size):
    segment = next(s for s in segments[name] if s[0] == 1 and s[3] <= address
                   and address + size <= s[3] + s[5])
    offset = segment[2] + address - segment[3]
    return files[name][offset:offset + size]


def context():
    engine, client, renderer = (bases[n] for n in ('engine', 'client', 'renderer'))
    manager = pointer(client + 0xb082008)
    assert manager == engine + 0xa02200, 'service singleton mismatch'
    table = pointer(manager)
    assert table == engine + 0x9bf018, 'service vtable mismatch'
    for slot, offset in [(0x128, 0x323e10), (0xa8, 0x323c30), (0x120, 0x323dc0)]:
        assert pointer(table + slot) == engine + offset, 'service slot mismatch'
    device = pointer(engine + 0xc92188)
    assert pointer(pointer(device) + 0x20) == renderer + 0x583630
    handle = pointer(engine + 0xa021a8)
    assert handle == 1
    assert struct.unpack('<I', read(device + 0x9ec, 4))[0] & 0x7fffffff
    window = pointer(pointer(device + 0x9f0) + (handle - 1) * 16)
    active = read(manager + 0x214, 1)[0]
    return {'pending_active': active, 'pending_address': manager + 0x1ec,
            'pending': descriptor(manager + 0x1ec) if active else None,
            'effective': descriptor(window + 0x21c),
            'requested_size': list(struct.unpack('<ii', read(window + 0x20, 8)))}


def site_event(path, name):
    if FIXTURE:
        # Owned fixture packet: pending, descriptor W/H, desktop W/H, native.
        packet = struct.unpack('<6i', read(reg('rdi'), 24))
        emit(name, path=path, pending_active=packet[0], descriptor_size=list(packet[1:3]),
             desktop_size=list(packet[3:5]), native=bool(packet[5]))
        return False
    state = context()
    frame_key = (path, gdb.selected_thread().ptid[1], reg('rbp'), reg('rbx'))
    data = {'path': path, 'pc_offset': reg('pc') - bases['client'],
            'panel': reg('rbx'), **state}
    if name in ('pending_return', 'current_return'):
        actual = reg('rax')
        expected = (state['pending_address'] if state['pending_active'] else 0)
        if name == 'current_return':
            expected = state['effective']['address']
        assert actual == expected, 'getter returned unexpected descriptor'
        data.update(returned=descriptor(actual), source=('pending' if name == 'pending_return'
                                                       else 'effective_renderer'))
        if name == 'pending_return':
            chosen_frames.pop(frame_key, None)
        if actual:
            chosen_frames[frame_key] = {'address':actual, 'source':data['source'],
                                        'at_getter_return':descriptor(actual)}
    else:
        # r12 is reused for a UI control before the selection call. Preserve the
        # actual getter return by invocation instead of treating late r12 as it.
        captured = chosen_frames[frame_key]
        chosen = captured['address']
        data.update(chosen=descriptor(chosen),
                    source=captured['source'], descriptor_at_getter_return=captured['at_getter_return'])
        if name.startswith('desktop_return'):
            data['desktop_size'] = [struct.unpack('<i', read(reg('rbp') - off, 4))[0]
                                    for off in (0x160, 0x140)]
            data['loaded_descriptor_size'] = [reg('r14') & 0xffffffff,
                struct.unpack('<i', read(reg('rbp') - 0x174, 4))[0]]
        else:
            kind = 'native' if name == 'native_call' else 'custom'
            control = reg('rdi')
            assert control == pointer(reg('rbx') + PATHS[path][kind + '_member'])
            assert reg('rsi') & 0xff == 1, 'unexpected selection argument'
            target = pointer(pointer(control) + 0x248)
            data.update(selection=kind, selection_argument=1, control=control,
                        selection_boolean=reg('r15') & 255,
                        radio_method_client_offset=target - bases['client'],
                        stop_is_before_selection_call=True)
    emit(name, **data)
    return name.endswith('_call')


def on_stop(event):
    global last_event
    last_event = event


def expire():
    global expired
    expired = True
    os.kill(os.getpid(), signal.SIGINT)


try:
    for command in ['set pagination off', 'set confirm off', 'set debuginfod enabled off',
                    'set print thread-events off', 'set startup-with-shell off',
                    'handle SIGCONT nostop noprint pass']:
        gdb.execute(command, to_string=True)
    if FIXTURE:
        gdb.execute('starti', to_string=True)
        sites = [('fixture', name, int(gdb.parse_and_eval('&fixture_' + name)))
                 for name in ('pending_return', 'current_return', 'desktop_return', 'selection')]
    else:
        gdb.execute('attach ' + str(CONFIG['pid']), to_string=True)
        proc = identity()
        maps = [line.split(None, 5) for line in (proc / 'maps').read_text().splitlines()]
        for name, pathname in CONFIG['modules'].items():
            module = Path(pathname)
            data = module.read_bytes()
            assert hashlib.sha256(data).hexdigest() == EXPECTED[name], name + ' changed'
            files[name] = data
            mapped = [r for r in maps if len(r) == 6 and r[5] == str(module)]
            bases[name] = int(next(r[0].split('-')[0] for r in mapped if int(r[2], 16) == 0), 16)
            offset = struct.unpack_from('<Q', data, 32)[0]
            size, count = struct.unpack_from('<HH', data, 54)
            segments[name] = [struct.unpack_from('<IIQQQQQQ', data, offset + i * size)
                              for i in range(count)]
        sites = [(path, name, bases['client'] + address) for path, spec in PATHS.items()
                 for name, address in spec.items() if not name.endswith('_member')]
        guards = [('client', address - bases['client']) for _, _, address in sites]
        guards += [('engine', x) for x in (0x323e10, 0x323c30, 0x323dc0)]
        guards += [('renderer', 0x583630)]
        for name, address in guards:
            assert read(bases[name] + address, 16) == disk(name, address, 16), 'mapped code mismatch'
        emit('identity_verified', start_ticks=CONFIG['start_ticks'], sha256=EXPECTED,
             code_guard_bytes=bytes_read, inferior_calls=0, inferior_data_writes=0,
             software_breakpoints=True, initial_context=context())
    for path, name, address in sites:
        point = gdb.Breakpoint('*' + str(address), internal=True)
        point.silent = True
        points[point.number] = (point, path, name)
    gdb.events.stop.connect(on_stop)
    emit('ready', breakpoint_count=len(points), seconds=CONFIG['seconds'])
    timer = threading.Timer(CONFIG['seconds'], expire)
    timer.daemon = True
    timer.start()
    finished = False
    while gdb.selected_inferior().pid and rows < 80 and not finished:
        last_event = None
        try:
            gdb.execute('continue', to_string=True)
        except (KeyboardInterrupt, gdb.error):
            if expired:
                break
            raise
        if isinstance(last_event, gdb.ExitedEvent) or not gdb.selected_inferior().pid:
            break
        if isinstance(last_event, gdb.SignalEvent):
            emit('signal_stop', signal=last_event.stop_signal)
            break
        assert isinstance(last_event, gdb.BreakpointEvent)
        for stopped in last_event.breakpoints:
            point, path, name = points[stopped.number]
            finished = site_event(path, name) or finished
    emit('capture_finished', read_bytes=bytes_read, deadline_expired=expired,
         selection_call_observed=finished)
except BaseException as error:
    emit('observer_error', error=type(error).__name__ + ': ' + str(error))
finally:
    if timer:
        timer.cancel()
    for point, _, _ in points.values():
        if point.is_valid():
            point.delete()
    if gdb.selected_inferior().pid:
        try:
            identity()
            gdb.execute('detach', to_string=True)
            emit('detached', breakpoints_removed=True)
        except BaseException as error:
            emit('detach_error', error=str(error))
    log.close()
