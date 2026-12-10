#!/usr/bin/env python3
"""Verify real hardware access-watchpoint events in an owned two-thread fixture."""
import json
import os
from pathlib import Path
import subprocess
import signal
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent


def check_gate():
    import run
    manifests, layer = run.build_vulkan()
    trial = Path(tempfile.mkdtemp(prefix='internal-gate-check-', dir=ROOT / '.local'))
    log = trial / 'vulkan.jsonl'
    command = ['vkcube', '--wsi', 'xlib', '--c', '8', '--width', '160', '--height', '100', '--suppress_popups']
    environment = run.vulkan_environment(dict(os.environ, LDF_VULKAN_INTERNAL_GATE='1'), manifests, log)
    process = subprocess.Popen(command, env=environment, stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if log.exists():
                rows = [json.loads(line) for line in log.read_text().splitlines()]
                state = Path('/proc', str(process.pid), 'stat').read_text().rsplit(')', 1)[1].split()[0]
                if any(r['api'] == 'internal_gate' for r in rows) and state == 'T':
                    break
            time.sleep(0.02)
        else:
            raise AssertionError('gate did not stop fixture')
        assert not any(r['api'] == 'vkCreateSwapchainKHR' for r in rows)
        os.kill(process.pid, signal.SIGCONT)
        _, error = process.communicate(timeout=10)
        assert process.returncode == 0, error
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert sum(r['api'] == 'internal_gate' for r in rows) == 1
        assert sum(r['calls'] for r in rows if r['api'] == 'swapchain_stats'
                   and r['command'] == 'vkQueuePresentKHR') == 8
        print(json.dumps({'startup_gate_calibration': 'pass', 'stopped_before_swapchain': True,
                          'resumed_frames': 8, 'private_log': str(log)}), flush=True)
    finally:
        if process.poll() is None:
            os.kill(process.pid, signal.SIGCONT)
            process.terminate()
            process.wait(timeout=5)


def main():
    if sys.argv[1:] == ['--gate']:
        check_gate()
        return
    assert not sys.argv[1:], 'Usage: internal_check.py [--gate]'
    trial = Path(tempfile.mkdtemp(prefix='internal-check-', dir=ROOT / '.local'))
    fixture = trial / 'fixture'
    subprocess.run(['gcc', '-O1', '-g', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie',
                    '-Wall', '-Wextra', '-Werror', '-pthread', str(ROOT / 'internal_fixture.c'),
                    '-o', str(fixture)], check=True)
    baseline = subprocess.run([str(fixture)], capture_output=True, text=True, check=True).stdout
    for label, seconds in [('normal', 15), ('deadline', 1)]:
        config = trial / (label + '-config.json')
        log = trial / (label + '.jsonl')
        config.write_text(json.dumps({'mode': 'fixture', 'log': str(log), 'seconds': seconds,
            'symbols': {'acquire_handler': 'fixture_result', 'recreate': 'fixture_recreate'}}))
        config.chmod(0o600)
        environment = dict(os.environ, LDF_INTERNAL_CONFIG=str(config))
        if label == 'deadline':
            environment['LDF_FIXTURE_WAIT'] = '1'
        result = subprocess.run(['gdb', '-q', '-nx', '-batch', '-ex',
            'set debuginfod enabled off', '-ex', 'source ' + str(ROOT / 'internal_trace.gdb.py'),
            '--args', str(fixture)], env=environment, capture_output=True, text=True, timeout=25)
        output = trial / (label + '-gdb.txt')
        output.write_text(result.stdout + result.stderr)
        output.chmod(0o600)
        assert result.returncode == 0, result.stderr
        assert all(line in result.stdout.splitlines() for line in baseline.splitlines())
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert not any(r['event'] in ['observer_error', 'detach_error'] for r in rows), rows
        assert [r['seq'] for r in rows] == list(range(1, len(rows) + 1))
        assert log.stat().st_mode & 0o777 == 0o600
        stores = [r for r in rows if r['event'] == 'worker_store']
        reads = [r for r in rows if r['event'] == 'consumer_read']
        assert [r['value'] for r in stores] == [0, 1]
        assert [r['value'] for r in reads] == [0, 1]
        for store, read in zip(stores, reads):
            assert store['success_address'] == read['success_address']
            assert store['tid'] != read['tid'] and store['mono_ns'] < read['mono_ns']
        assert len([r for r in rows if r['event'] == 'recreate']) == 1
        if label == 'deadline':
            assert any(r['event'] == 'capture_finished' and r['deadline_expired'] for r in rows)
            assert rows[-1]['event'] == 'detached' and rows[-1]['breakpoints_removed']
        print(json.dumps({'calibration': label, 'pass': True, 'same_value_zero_store_seen': True,
                          'cross_thread_same_byte': True, 'fixture_output_unchanged': True,
                          'private_log': str(log)}), flush=True)


if __name__ == '__main__':
    main()
