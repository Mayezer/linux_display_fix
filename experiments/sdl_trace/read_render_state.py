#!/usr/bin/env python3
"""Read-only sampler pinned to the exact Dota binaries investigated on 2026-12-09."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import time

PROJECT = Path(__file__).resolve().parents[2]
BIN = Path.home() / '.local/share/Steam/steamapps/common/dota 2 beta/game/bin/linuxsteamrt64'
EXPECTED = {
    'libengine2.so': '34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5',
    'librendersystemvulkan.so': '5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11',
    'libSDL3.so.0': '089fc104ca00863107be1f97a26781b8d80ec5c64c63aa0772b569b91d29c2fd',
}


def main():
    result = subprocess.run(['python3', str(PROJECT / 'experiments/fullscreen_cycle.py'),
                             '--inspect-dota'], text=True, capture_output=True, check=False)
    if result.returncode:
        print(result.stdout.strip())
        return result.returncode
    inspection = json.loads(result.stdout)
    pid, start = inspection['identity']['pid'], inspection['identity']['start_ticks']
    proc = Path('/proc') / str(pid)

    def identity():
        fields = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
        assert (proc / 'comm').read_text().strip() == 'dota2' and int(fields[19]) == start

    identity()
    maps = [line.split(None, 5) for line in (proc / 'maps').read_text().splitlines()]
    files, segments, bases = {}, {}, {}
    for name, digest in EXPECTED.items():
        data = (BIN / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, f'{name} changed; recalibrate'
        assert data[:6] == b'\x7fELF\x02\x01'
        offset = struct.unpack_from('<Q', data, 32)[0]
        size, count = struct.unpack_from('<HH', data, 54)
        files[name] = data
        segments[name] = [struct.unpack_from('<IIQQQQQQ', data, offset + i * size)
                          for i in range(count)]
        bases[name] = int(next(row for row in maps if len(row) == 6
                              and row[5] == str(BIN / name) and int(row[2], 16) == 0)[0]
                          .split('-')[0], 16)

    def disk(name, address, length):
        segment = next(s for s in segments[name] if s[0] == 1 and s[3] <= address
                       and address + length <= s[3] + s[5])
        offset = segment[2] + address - segment[3]
        return files[name][offset:offset + length]

    total = 0
    with (proc / 'mem').open('rb', buffering=0) as memory:
        def read(address, length):
            nonlocal total
            assert 0 < length <= 128
            assert any('r' in row[1] and int(row[0].split('-')[0], 16) <= address
                       and address + length <= int(row[0].split('-')[1], 16) for row in maps)
            value = os.pread(memory.fileno(), length, address)
            assert len(value) == length
            total += length
            return value

        def pointer(address):
            return struct.unpack('<Q', read(address, 8))[0]

        for name, offset, length in [('libengine2.so', 0x326150, 128),
                                      ('libengine2.so', 0x3261d0, 128),
                                      ('librendersystemvulkan.so', 0x583630, 64),
                                      ('librendersystemvulkan.so', 0x5a0690, 128)]:
            assert read(bases[name] + offset, length) == disk(name, offset, length)
        engine = bases['libengine2.so']
        render = bases['librendersystemvulkan.so']
        device = pointer(engine + 0xc92188)
        assert pointer(pointer(device) + 0x20) == render + 0x583630
        handle = pointer(engine + 0xa021a8)
        assert handle == 1
        assert struct.unpack('<I', read(device + 0x9ec, 4))[0] & 0x7fffffff
        window = pointer(pointer(device + 0x9f0) + (handle - 1) * 16)
        assert window
        pairs = struct.unpack('<iiii', read(engine + 0xa021b8, 16))
        native = pointer(engine + 0xa021a0)
        assert native
        native_x11 = pointer(pointer(native + 0x188) + 8)
        assert native_x11 == inspection['identity']['window']
        state = {
            'engine_event_size_pair': list(pairs[:2]),
            'engine_selected_size_pair': list(pairs[2:]),
            'requested_size': list(struct.unpack('<ii', read(window + 0x20, 8))),
            'requested_flag_byte': read(window + 0x3d, 1)[0],
            'effective_descriptor_size': list(struct.unpack('<ii', read(window + 0x224, 8))),
            'effective_flag_byte': read(window + 0x241, 1)[0],
            'swapchain_member_present': bool(pointer(window + 0x198)),
            'stored_surface_extent': list(struct.unpack('<II', read(window + 0x1b8, 8))),
            'render_window_handle': handle,
            'native_x11_window': native_x11,
        }
    identity()
    output = {'scope': 'pinned_read_only_render_state', 'pid': pid, 'start_ticks': start,
              'monotonic_ns': time.monotonic_ns(),
              'external_geometry': inspection['snapshot']['geometry'], 'state': state,
              'memory_bytes_read': total, 'memory_writes': 0, 'game_calls': 0,
              'installed_module_sha256': EXPECTED}
    trace = None
    for entry in (proc / 'environ').read_bytes().split(b'\0'):
        if entry.startswith(b'LDF_SDL_TRACE_LOG='):
            trace = Path(os.fsdecode(entry.split(b'=', 1)[1]))
    if trace and trace.parent.resolve().is_relative_to(PROJECT / 'experiments/sdl_trace/.local'):
        target = trace.parent / f'render-state-{output["monotonic_ns"]}.json'
        with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as file:
            json.dump(output, file, indent=2)
            file.write('\n')
        output['private_snapshot'] = str(target)
    print(json.dumps(output, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, StopIteration, ValueError) as error:
        print(json.dumps({'snapshot_refused': str(error) or type(error).__name__}))
        raise SystemExit(2)
