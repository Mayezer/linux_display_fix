"""Bounded GDB observer for the pinned Source 2 acquisition-result handoff.

Run only through internal_watch.py, or the owned calibration fixture.
Software breakpoints temporarily change instruction bytes; hardware access
watchpoints observe one result byte. No inferior calls or data writes are used.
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


ROOT = Path(__file__).resolve().parent
CONFIG = json.loads(Path(os.environ['LDF_INTERNAL_CONFIG']).read_text())
FIXTURE = CONFIG['mode'] == 'fixture'
EXPECTED = '5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11'
SITES = {'acquire_handler': 0x59d9f0, 'recreate': 0x5a03d0,
         'update': 0x59ff40, 'initialize': 0x59e070}
STORE_AFTER = 0x549259
READ_AFTER = 0x55dc09
rows = 0
bytes_read = 0
last_event = None
watch = None
watch_address = None
handoff = 0
breakpoints = {}
deadline_expired = False
log = os.fdopen(os.open(CONFIG['log'], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w')


def emit(event, **data):
    global rows
    rows += 1
    thread = gdb.selected_thread()
    record = {'seq': rows, 'mono_ns': time.monotonic_ns(), 'event': event,
              'pid': gdb.selected_inferior().pid,
              'tid': thread.ptid[1] if thread else None, **data}
    log.write(json.dumps(record) + '\n')
    log.flush()


def reg(name):
    return int(gdb.parse_and_eval('$' + name))


def read(address, size):
    global bytes_read
    assert 0 < size <= 128 and address > 4096
    assert bytes_read + size <= 65536, 'read budget exhausted'
    value = bytes(gdb.selected_inferior().read_memory(address, size))
    bytes_read += size
    return value


def pointer(address):
    return struct.unpack('<Q', read(address, 8))[0]


def relative(address):
    return address - base if base <= address < module_end else None


def identity():
    proc = Path('/proc') / str(gdb.selected_inferior().pid)
    start = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
    if not FIXTURE:
        assert (proc / 'comm').read_text().strip() == 'dota2'
        assert start == CONFIG['start_ticks']
    return proc, start


def site_event(name):
    global watch, watch_address, handoff
    pc = reg('pc')
    if name == 'acquire_handler':
        if FIXTURE:
            address, result = reg('rdi'), reg('esi')
            parent, job, window = None, None, None
        else:
            result = reg('r12') & 0xffffffff
            parent = relative(pointer(reg('rbp') + 8))
            job = pointer(reg('rbp') - 0x28) if parent == 0x549253 else None
            window = reg('r14')
            address = None
            if job:
                assert pointer(job) == base + 0x88f658, 'unexpected acquisition job vtable'
                assert pointer(pointer(job + 0x48)) == window, 'job/window mismatch'
                address = pointer(job + 0x50)
        result = result if result < 0x80000000 else result - 0x100000000
        emit(name, pc_offset=relative(pc), result=result, parent_offset=parent,
             job=job, window=window, success_address=address)
        if address:
            assert watch is None, 'overlapping handoff watch'
            handoff += 1
            watch_address = address
            watch = gdb.Breakpoint(f'*(unsigned char *){address}',
                                   type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_ACCESS,
                                   internal=True)
            watch.silent = True
            emit('watch_armed', handoff=handoff, success_address=address,
                 initial_value=read(address, 1)[0], watch_type=int(watch.type))
    else:
        if FIXTURE:
            emit(name, pc_offset=relative(pc), handoff=handoff)
        else:
            window = reg('rdi')
            caller = relative(pointer(reg('rsp')))
            emit(name, pc_offset=relative(pc), caller_offset=caller, window=window,
                 requested_size=list(struct.unpack('<ii', read(window + 0x20, 8))),
                 effective_size=list(struct.unpack('<ii', read(window + 0x224, 8))),
                 requested_flags=read(window + 0x3d, 1)[0],
                 active_swapchain=pointer(window + 0x198), handoff=handoff)


def access_event():
    global watch, watch_address
    pc = reg('pc')
    offset = relative(pc)
    kind = ('worker_store' if pc == base + STORE_AFTER else
            'consumer_read' if pc == base + READ_AFTER else 'other_access')
    emit(kind, pc_offset=offset, handoff=handoff, success_address=watch_address,
         value=read(watch_address, 1)[0], al=reg('rax') & 255,
         consumer_local_matches=(reg('rbp') - 0x1c9 == watch_address) if not FIXTURE else None)
    if kind == 'consumer_read':
        watch.delete()
        watch, watch_address = None, None


def on_stop(event):
    global last_event
    last_event = event


def expire():
    global deadline_expired
    deadline_expired = True
    os.kill(os.getpid(), signal.SIGINT)


timer = None
base = module_end = 0
try:
    for command in ['set pagination off', 'set confirm off', 'set debuginfod enabled off',
                    'set print thread-events off', 'set startup-with-shell off',
                    'handle SIGSTOP nostop noprint nopass', 'handle SIGCONT nostop noprint pass']:
        gdb.execute(command, to_string=True)
    if FIXTURE:
        gdb.execute('starti', to_string=True)
        SITES = {name: int(gdb.parse_and_eval('&' + symbol))
                 for name, symbol in CONFIG['symbols'].items()}
        STORE_AFTER = int(gdb.parse_and_eval('&fixture_store_after'))
        READ_AFTER = int(gdb.parse_and_eval('&fixture_read_after'))
        module_end = 0x7fffffffffff
    else:
        gdb.execute('attach ' + str(CONFIG['pid']), to_string=True)
        proc, start = identity()
        module = Path(CONFIG['module'])
        data = module.read_bytes()
        assert hashlib.sha256(data).hexdigest() == EXPECTED, 'renderer changed'
        maps = [line.split(None, 5) for line in (proc / 'maps').read_text().splitlines()]
        mapped = [row for row in maps if len(row) == 6 and row[5] == str(module)]
        base = int(next(row[0].split('-')[0] for row in mapped if int(row[2], 16) == 0), 16)
        module_end = max(int(row[0].split('-')[1], 16) for row in mapped)
        ph = struct.unpack_from('<Q', data, 32)[0]
        size, count = struct.unpack_from('<HH', data, 54)
        segments = [struct.unpack_from('<IIQQQQQQ', data, ph + i * size) for i in range(count)]
        for offset in list(SITES.values()) + [STORE_AFTER - 2, READ_AFTER - 7]:
            segment = next(s for s in segments if s[0] == 1 and s[3] <= offset
                           and offset + 16 <= s[3] + s[5])
            file_offset = segment[2] + offset - segment[3]
            assert read(base + offset, 16) == data[file_offset:file_offset + 16], 'mapped code mismatch'
        emit('identity_verified', start_ticks=start, renderer_sha256=EXPECTED,
             guarded_code_bytes=bytes_read, software_breakpoints=True,
             inferior_data_writes=0, inferior_calls=0)
    for name, offset in SITES.items():
        point = gdb.Breakpoint('*' + str(base + offset), internal=True)
        point.silent = True
        breakpoints[point.number] = (point, name)
    gdb.events.stop.connect(on_stop)
    emit('ready', mode=CONFIG['mode'], sites=SITES, timeout_seconds=CONFIG['seconds'])
    if not FIXTURE:
        os.kill(CONFIG['pid'], signal.SIGCONT)
    timer = threading.Timer(CONFIG['seconds'], expire)
    timer.daemon = True
    timer.start()
    while gdb.selected_inferior().pid and rows < 128:
        last_event = None
        try:
            gdb.execute('continue', to_string=True)
        except (KeyboardInterrupt, gdb.error):
            if deadline_expired:
                break
            raise
        if isinstance(last_event, gdb.ExitedEvent) or not gdb.selected_inferior().pid:
            break
        if isinstance(last_event, gdb.SignalEvent):
            emit('signal_stop', signal=last_event.stop_signal)
            break
        assert isinstance(last_event, gdb.BreakpointEvent), 'unexpected debugger stop'
        for point in last_event.breakpoints:
            if watch is not None and point.number == watch.number:
                access_event()
            elif point.number in breakpoints:
                site_event(breakpoints[point.number][1])
    emit('capture_finished', read_bytes=bytes_read, deadline_expired=deadline_expired,
         event_limit_reached=rows >= 128)
except BaseException as error:
    emit('observer_error', error=type(error).__name__ + ': ' + str(error))
finally:
    if timer:
        timer.cancel()
    if watch is not None and watch.is_valid():
        watch.delete()
    for point, name in breakpoints.values():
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
