#!/usr/bin/env python3
"""One admitted P3 startup with external X11 observation and the unchanged API probes.

Leaves the identified diagnostic game open for the user's outcome report.
The caller must close only that PID/start after freezing the user's result.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

import native_watch as nw
import read_render_state as render
import run

ROOT, LOCAL = nw.ROOT, nw.ROOT / '.local'
EXPECTED = dict(render.EXPECTED,
    **{'libinputsystem.so': '15a8c0e8e86d14cfd0a6647a13f4d9f4dab94a3929583074d88fd17a3c99f2fb'})
CALIBRATED = {'SDL': '6fe8ab4ee50697d16e3ae09a4b7fba2e8222fa3947e3be9d5276fed2eb193f93',
              'Vulkan': 'ae615544da3eaa19c7c1edffae2306bef47bce14e5755b28b062660185aa8916'}


def records(path):
    text = path.read_text() if path.exists() else ''
    lines = text.splitlines()
    if text and not text.endswith('\n'):
        lines = lines[:-1]
    return [json.loads(line) for line in lines]


def launch_options(steam):
    options = []
    for path in (steam / 'userdata').glob('*/config/localconfig.vdf'):
        tokens = re.findall(r'"((?:\\.|[^"\\])*)"|([{}])', path.read_text())
        stack, index = [], 0
        while index < len(tokens):
            key, brace = tokens[index]
            if brace == '}':
                stack.pop()
                index += 1
                continue
            assert not brace
            value, brace = tokens[index + 1]
            if brace == '{':
                stack.append(key)
            else:
                assert not brace
                if key.lower() == 'launchoptions' and '570' in stack:
                    options.append(value)
            index += 2
    assert len(options) == 1, 'Ambiguous/missing Dota launch options'
    value = options[0]
    assert 'experiments/sdl_trace/run.py' in value and '--vulkan -- %command%' in value
    assert 'ldf_launch.py' not in value, 'Correction wrapper must be disabled'
    return value


def main():
    nw.fc.require_game_closed()
    assert not (LOCAL / 'internal-trace-arm.json').exists()
    preflight = json.loads(subprocess.check_output([sys.executable, str(ROOT / 'selector_preflight.py')],
                                                 text=True, timeout=10))
    assert preflight['preflight'] == 'pass'
    for name, digest in EXPECTED.items():
        assert hashlib.sha256((render.BIN / name).read_bytes()).hexdigest() == digest, name + ' changed'
    _, sdl = run.build()
    _, vulkan = run.build_vulkan()
    assert hashlib.sha256(sdl.read_bytes()).hexdigest() == CALIBRATED['SDL'], 'SDL probe requires calibration'
    assert hashlib.sha256(vulkan.read_bytes()).hexdigest() == CALIBRATED['Vulkan'], 'Vulkan probe requires calibration'
    steam = Path.home() / '.local/share/Steam'
    options = launch_options(steam)
    video = list((steam / 'userdata').glob('*/570/local/cfg/video.txt'))
    assert len(video) == 1, 'Ambiguous video file'
    out = Path(tempfile.mkdtemp(prefix='native-p3-', dir=LOCAL))
    binding, log = out / 'binding.json', out / 'native.jsonl'
    watcher = None
    pid = start = trial = None
    with os.fdopen(os.open(out / 'native-output.txt', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
        try:
            watcher = subprocess.Popen([sys.executable, str(ROOT / 'native_watch.py'),
                '--binding', str(binding), '--log', str(log), '--seconds', '90'],
                stdout=output, stderr=subprocess.STDOUT)
            limit = time.monotonic() + 10
            while not any(r['event'] == 'ready' for r in records(log)):
                assert watcher.poll() is None and time.monotonic() < limit, 'Native observer not ready'
                time.sleep(.02)
            ready = next(r for r in records(log) if r['event'] == 'ready')
            assert ready['schema'] == nw.SCHEMA, 'Native observer schema mismatch'
            before = video[0].stat()
            body = video[0].read_bytes()
            after = video[0].stat()
            assert (before.st_ino, before.st_mtime_ns, before.st_size) == (after.st_ino, after.st_mtime_ns, after.st_size)
            with os.fdopen(os.open(out / 'video-prelaunch.txt', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as f:
                f.write(body)
            manifest = (steam / 'steamapps/appmanifest_570.acf').read_text()
            nw.fc.write_private(out / 'prelaunch.json', {
                'scope': 'P3_external_native_and_unchanged_API', 'preflight': preflight,
                'video_path': str(video[0]), 'video_sha256': hashlib.sha256(body).hexdigest(),
                'video_metadata': {'inode': before.st_ino, 'mtime_ns': before.st_mtime_ns, 'bytes': before.st_size},
                'steam_launch_options_raw': options, 'steam_build_id': re.search(r'"buildid"\s*"(\d+)"', manifest).group(1),
                'installed_sha256': EXPECTED, 'probe_sha256': CALIBRATED,
                'native_source_sha256': hashlib.sha256((ROOT / 'native_watch.py').read_bytes()).hexdigest(),
                'native_schema': nw.SCHEMA, 'native_coverage_gaps': ready['coverage_gaps'],
                'mono_ns': time.monotonic_ns(), 'wall_ns': time.time_ns(),
                'startup_seconds': 30, 'native_deadline_seconds': 90,
                'no_debugger': True, 'no_gate': True, 'agent_display_requests': 0})
            old = set(LOCAL.glob('trial-*'))
            nw.fc.require_game_closed()
            assert video[0].read_bytes() == body, 'Video changed before launch'
            subprocess.run(['steam', '-applaunch', '570'], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=True, timeout=10)
            print(json.dumps({'event': 'P3_startup_started', 'private_round': str(out)}), flush=True)
            limit = time.monotonic() + 60
            while time.monotonic() < limit and trial is None:
                for candidate in set(LOCAL.glob('trial-*')) - old:
                    data = records(candidate / 'vulkan.jsonl')
                    if data and data[0]['api'] == 'vkCreateInstance' and data[0].get('ready'):
                        trial, pid = candidate, data[0]['pid']
                        break
                assert watcher.poll() is None, 'Native observer ended before binding'
                time.sleep(.02)
            assert trial and pid, 'No API-bound startup'
            start = nw.fc.process_start(pid)
            temporary_binding = out / 'binding.pending'
            nw.fc.write_private(temporary_binding, {'pid': pid, 'start_ticks': start, 'sdl_log': str(trial / 'events.jsonl')})
            temporary_binding.rename(binding)
            maps = (Path('/proc') / str(pid) / 'maps').read_text()
            assert str(sdl) in maps and str(vulkan) in maps, 'Actual probe mapping mismatch'

            def identity():
                proc = Path('/proc') / str(pid)
                assert nw.fc.process_start(pid) == start and (proc / 'comm').read_text().strip() == 'dota2'
                assert int(next(l.split(':')[1] for l in (proc / 'status').read_text().splitlines() if l.startswith('TracerPid:'))) == 0
                assert b'LDF_VULKAN_INTERNAL_GATE=1' not in (proc / 'environ').read_bytes().split(b'\0')

            first = None
            while time.monotonic() < limit:
                identity()
                first = next((r for r in records(trial / 'vulkan.jsonl') if r['api'] == 'vkCreateSwapchainKHR' and r['result'] == 0), None)
                if first:
                    break
                time.sleep(.02)
            assert first, 'No initial swapchain'
            while time.monotonic_ns() < first['mono_ns'] + 30_000_000_000:
                identity()
                assert watcher.poll() is None, 'Native observer ended before cutoff'
                time.sleep(.05)
            sample = json.loads(subprocess.check_output([sys.executable, str(ROOT / 'read_render_state.py')], text=True, timeout=10))
            assert (sample['pid'], sample['start_ticks']) == (pid, start)
            identity()
            cutoff = time.monotonic_ns()
            vk, sdl_rows = records(trial / 'vulkan.jsonl'), records(trial / 'events.jsonl')
            watcher.terminate()
            watcher.wait(timeout=5)
            assert watcher.returncode == 0, 'Native observer failed'
            native = records(log)
            assert native[-1]['event'] == 'finished' and native[-1]['reason'] == 'controller_stop'
            bound = next(r for r in native if r['event'] == 'target_bound')
            assert bound['verification']['wm_class'] == {'instance': 'dota2', 'class': 'dota2'}
            snapshots = [r for r in native if r['event'] == 'snapshot']
            assert snapshots and all(r['queries'] for r in snapshots), 'Missing individual native queries'
            assert all(r['begin_ns'] <= q['begin_ns'] <= q['end_ns'] <= r['end_ns']
                       for r in snapshots for q in r['queries']), 'Invalid native query intervals'
            assert bound['identity']['window'] == sample['state']['native_x11_window']
            assert not bound['prebinding_drops'], 'Early native buffer overflow'
            assert native[0]['time_namespace_offsets'] == bound['target_time_namespace_offsets'], 'Different time offsets'
            assert not any(r.get('coverage') is False or r.get('api') == 'internal_gate' for r in vk)
            assert any(r.get('stage') == 'ready' for r in sdl_rows) and any(r.get('stage') == 'watch_installed' for r in sdl_rows)
            assert not any(r.get('stage') in ('query_capacity_reached', 'size_query_capacity') for r in sdl_rows)
            evidence = {'scope': 'P3_external_native_and_API', 'pid': pid, 'start_ticks': start,
                'cutoff_ns': cutoff, 'api_trial': str(trial), 'startup_seconds': 30,
                'sample': sample, 'native_rows': native, 'vulkan_rows': vk, 'sdl_rows': sdl_rows,
                'debugger': False, 'startup_gate': False, 'agent_display_requests': 0}
            nw.fc.write_private(out / 'startup-evidence.json', evidence)
            print(json.dumps({'event': 'P3_capture_finished', 'private_round': str(out),
                'pid': pid, 'start_ticks': start, 'native_events': sum(r['event'] == 'native_event' for r in native),
                'extents': [r['extent'] for r in vk if r['api'] == 'vkCreateSwapchainKHR' and r['result'] == 0],
                'effective_size': sample['state']['effective_descriptor_size'], 'game_left_open_for_user_report': True}), flush=True)
        except BaseException as error:
            nw.fc.write_private(out / 'round-error.json', {'error': type(error).__name__ + ': ' + str(error),
                'pid': pid, 'start_ticks': start, 'api_trial': str(trial) if trial else None})
            print(json.dumps({'event': 'P3_round_error', 'private_round': str(out), 'pid': pid, 'start_ticks': start}), flush=True)
            raise
        finally:
            if watcher and watcher.poll() is None:
                watcher.terminate()
                try:
                    watcher.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    watcher.kill()
                    watcher.wait(timeout=3)


if __name__ == '__main__':
    main()
