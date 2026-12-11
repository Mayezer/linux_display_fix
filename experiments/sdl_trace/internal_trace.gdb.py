"""Bounded GDB observer for pinned handoff or one native-decision invocation.

Handoff: internal_watch.py. Decision: admitted gate-free diagnostic PID/config.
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
DECISION = CONFIG.get('profile', 'handoff') == 'native_decision'
EXPECTED = '5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11'
SITES = {'acquire_handler': 0x59d9f0, 'recreate': 0x5a03d0,
         'update': 0x59ff40, 'initialize': 0x59e070}
if DECISION:
    SITES.update(native_dimensions=0x5a06b6, native_flag_branch=0x5a074c,
                 native_update_call=0x5a0713, native_epilogue=0x5a0718)
    del SITES['acquire_handler']
CALLER_ROLES = {0x55dc29: 'queuepresent_recreate', 0x5a0443: 'forced_recreate',
                0x5a0718: 'native_update', 0x5a07ed: 'public_update',
                0x5a0165: 'common_update', 0x5a092a: 'initial_constructor'}
target_window = active_native = None
native_sequence = native_completed = 0
decision_complete = False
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


def identity(pid=None):
    proc = Path('/proc') / str(pid if pid is not None else gdb.selected_inferior().pid)
    start = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
    if not FIXTURE:
        if (proc / 'comm').read_text().strip() != 'dota2':
            raise RuntimeError('target comm is not dota2')
        if start != CONFIG['start_ticks']:
            raise RuntimeError('target PID/start identity mismatch')
    return proc, start


def decision_admission(proc):
    if type(CONFIG['x11_window']) is not int or CONFIG['x11_window'] <= 1:
        raise RuntimeError('invalid native X11 binding')
    if b'-insecure' not in (proc / 'cmdline').read_bytes().split(b'\0'):
        raise RuntimeError('diagnostic -insecure argument required')
    env = (proc / 'environ').read_bytes().split(b'\0')
    if b'LDF_VULKAN_INTERNAL_GATE=1' in env:
        raise RuntimeError('native decision profile requires a gate-free process')
    entry = next((v for v in env if v.startswith(b'LDF_SDL_TRACE_LOG=')), None)
    if entry is None:
        raise RuntimeError('diagnostic SDL-log binding missing')
    trace = Path(os.fsdecode(entry.split(b'=', 1)[1])).resolve()
    if not trace.is_relative_to(ROOT / '.local') or trace.name != 'events.jsonl':
        raise RuntimeError('SDL-log binding outside diagnostic scope')


def decision_context(proc):
    """Resolve the primary render window with the existing pinned engine layout."""
    module = Path(CONFIG['engine_module'])
    data = module.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != '34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5':
        raise RuntimeError('engine changed')
    maps = [line.split(None, 5) for line in (proc / 'maps').read_text().splitlines()]
    engine = int(next(row[0].split('-')[0] for row in maps if len(row) == 6
                      and row[5] == str(module) and int(row[2], 16) == 0), 16)
    ph = struct.unpack_from('<Q', data, 32)[0]
    size, count = struct.unpack_from('<HH', data, 54)
    segments = [struct.unpack_from('<IIQQQQQQ', data, ph + i * size) for i in range(count)]
    for offset in (0x326150, 0x3261d0):
        segment = next(s for s in segments if s[0] == 1 and s[3] <= offset and offset + 16 <= s[3] + s[5])
        disk = segment[2] + offset - segment[3]
        if read(engine + offset, 16) != data[disk:disk + 16]:
            raise RuntimeError('engine mapped code mismatch')
    device = pointer(engine + 0xc92188)
    if pointer(pointer(device) + 0x20) != base + 0x583630:
        raise RuntimeError('render device getter mismatch')
    handle = pointer(engine + 0xa021a8)
    if handle != 1 or not struct.unpack('<I', read(device + 0x9ec, 4))[0] & 0x7fffffff:
        raise RuntimeError('primary render handle unavailable')
    window = pointer(pointer(device + 0x9f0))
    native = pointer(engine + 0xa021a0)
    xid = pointer(pointer(native + 0x188) + 8)
    if type(CONFIG['x11_window']) is not int or xid != CONFIG['x11_window']:
        raise RuntimeError('native X11 association mismatch')
    decision_admission(proc)
    if not window:
        raise RuntimeError('primary render window unavailable')
    emit('decision_context_verified', window=window, x11_window=xid,
         engine_sha256=digest, engine_guarded_code_bytes=32,
         exact_primary_handle=handle, gate=False, inferior_calls=0, inferior_data_writes=0)
    return window


def decision_event(name):
    global active_native, native_sequence, native_completed, decision_complete
    native = name.startswith('native_')
    tid = gdb.selected_thread().ptid[1]
    if FIXTURE:
        window = reg('rdi')
        packet = struct.unpack('<10i', read(window, 40))
        state = {'native_size': list(packet[:2]), 'requested_size': list(packet[2:4]),
                 'effective_size': list(packet[4:6]), 'requested_flags': packet[6],
                 'active_swapchain_present': bool(packet[8]), 'scenario': packet[9]}
        key = (tid, window)
    else:
        window = reg('rbx') if native else reg('rdi')
        if window != target_window:
            return
        state = {'requested_size': list(struct.unpack('<ii', read(window + 0x20, 8))),
                 'effective_size': list(struct.unpack('<ii', read(window + 0x224, 8))),
                 'requested_flags': read(window + 0x3d, 1)[0],
                 'active_swapchain_present': bool(pointer(window + 0x198))}
        if native:
            state['native_size'] = list(struct.unpack('<ii', read(reg('rbp') - 0x18, 8)))
        key = (tid, reg('rbp'), window)
    if name == 'native_dimensions':
        if active_native is not None:
            raise RuntimeError('overlapping native invocations')
        native_sequence += 1
        active_native = {'key': key, 'id': native_sequence, 'window': window, 'tid': tid}
    linked = active_native is not None and active_native['window'] == window and active_native['tid'] == tid
    if native and (not linked or active_native['key'] != key):
        emit('unlinked_native_site', site=name, pc_offset=relative(reg('pc')))
        return
    data = {'window': window, 'invocation': active_native['id'] if linked else None,
            'pc_offset': relative(reg('pc')), **state}
    if name == 'native_flag_branch':
        al = packet[6] if FIXTURE else reg('rax') & 255
        zero = bool(packet[7]) if FIXTURE else bool(reg('eflags') & 0x40)
        if zero != (al & 3 == 0):
            raise RuntimeError('native flag condition/register mismatch')
        data.update(al=al, zero_flag=zero, low_flag_bits=al & 3,
                    before_conditional_jump=True)
    elif name == 'native_update_call':
        if not FIXTURE and (reg('rdi') != window or reg('rsi') != window + 0x18):
            raise RuntimeError('native update arguments mismatch')
        data['before_update_call'] = True
    elif not native:
        caller = relative(pointer(reg('rsp')))
        data.update(caller_offset=caller, caller_role=CALLER_ROLES.get(caller, 'unmapped'))
        if name == 'update' and not FIXTURE:
            descriptor = reg('rsi')
            data['input_descriptor_size'] = list(struct.unpack('<ii', read(descriptor + 8, 8)))
    if FIXTURE:
        data['fixture_packet_decoder'] = True
    emit(name, **data)
    if name == 'native_epilogue':
        # Shared epilogue entry, before leave/ret; not the completed function return.
        native_completed += 1
        active_native = None
        goal = CONFIG.get('fixture_invocations', 1) if FIXTURE else 1
        decision_complete = native_completed >= goal


def site_event(name):
    if DECISION:
        decision_event(name)
        return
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
    if CONFIG['mode'] not in ('fixture', 'source2') or CONFIG.get('profile', 'handoff') not in ('handoff', 'native_decision'):
        raise RuntimeError('unsupported observer mode/profile')
    if type(CONFIG['seconds']) is not int or not 1 <= CONFIG['seconds'] <= (30 if DECISION else 300):
        raise RuntimeError('invalid observer deadline')
    if not FIXTURE and (type(CONFIG['pid']) is not int or CONFIG['pid'] <= 1 or
                        type(CONFIG['start_ticks']) is not int or CONFIG['start_ticks'] <= 1):
        raise RuntimeError('invalid PID/start binding')
    for command in ['set pagination off', 'set confirm off', 'set debuginfod enabled off',
                    'set print thread-events off', 'set startup-with-shell off',
                    'handle SIGSTOP nostop noprint nopass', 'handle SIGCONT nostop noprint pass']:
        gdb.execute(command, to_string=True)
    if FIXTURE:
        gdb.execute('starti', to_string=True)
        SITES = {name: int(gdb.parse_and_eval('&' + symbol))
                 for name, symbol in CONFIG['symbols'].items()}
        if DECISION:
            CALLER_ROLES = {int(gdb.parse_and_eval('&' + symbol)): role
                            for role, symbol in CONFIG['caller_symbols'].items()}
        else:
            STORE_AFTER = int(gdb.parse_and_eval('&fixture_store_after'))
            READ_AFTER = int(gdb.parse_and_eval('&fixture_read_after'))
        module_end = 0x7fffffffffff
    else:
        proc, start = identity(CONFIG['pid'])
        if DECISION:
            decision_admission(proc)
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
        extra = ([0x5a0690, 0x5a074a, 0x5a043e, 0x5a07e8, 0x5a0160, 0x5a0925]
                 if DECISION else [STORE_AFTER - 2, READ_AFTER - 7])
        for offset in list(SITES.values()) + extra:
            segment = next(s for s in segments if s[0] == 1 and s[3] <= offset
                           and offset + 16 <= s[3] + s[5])
            file_offset = segment[2] + offset - segment[3]
            assert read(base + offset, 16) == data[file_offset:file_offset + 16], 'mapped code mismatch'
        emit('identity_verified', start_ticks=start, renderer_sha256=EXPECTED,
             guarded_code_bytes=bytes_read, software_breakpoints=True,
             inferior_data_writes=0, inferior_calls=0)
        if DECISION:
            target_window = decision_context(proc)
    for name, offset in SITES.items():
        point = gdb.Breakpoint('*' + str(base + offset), internal=True)
        point.silent = True
        breakpoints[point.number] = (point, name)
    gdb.events.stop.connect(on_stop)
    emit('ready', mode=CONFIG['mode'], profile='native_decision' if DECISION else 'handoff',
         sites=SITES, timeout_seconds=CONFIG['seconds'], one_native_invocation=DECISION and not FIXTURE,
         native_capture_boundary='epilogue_entry' if DECISION else None)
    if not FIXTURE and not DECISION:
        os.kill(CONFIG['pid'], signal.SIGCONT)
    timer = threading.Timer(CONFIG['seconds'], expire)
    timer.daemon = True
    timer.start()
    while gdb.selected_inferior().pid and rows < 128 and not decision_complete:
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
         event_limit_reached=rows >= 128, native_epilogues_observed=native_completed,
         native_capture_complete=decision_complete)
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
