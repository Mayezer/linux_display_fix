#!/usr/bin/env python3
"""Check selective result logging against controlled returns and real GPU frames."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import run
from vulkan_check import invoke


def records_at(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert [r['seq'] for r in rows] == list(range(1, len(rows) + 1))
    assert all(r['begin_ns'] <= r['mono_ns'] for r in rows)
    assert path.stat().st_mode & 0o777 == 0o600
    return rows


def main():
    if sys.argv[1:] not in ([], ['--runtime']):
        raise RuntimeError('Usage: vulkan_frame_check.py [--runtime]')
    runtime = bool(sys.argv[1:])
    directory, _ = run.build()
    manifests, layer = run.build_vulkan()
    fixture = directory / 'vulkan-result-check.so'
    subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-shared', '-fPIC', '-I', str(run.HEADERS),
                    str(run.ROOT / 'vulkan_result_check.c'), '-o', str(fixture),
                    '-pthread', '-ldl'], check=True)
    trial = Path(tempfile.mkdtemp(prefix='frame-check-', dir=directory))
    log = trial / 'controlled.jsonl'
    command = [sys.executable, '-c',
               'import ctypes,sys; sys.exit(ctypes.CDLL(sys.argv[1]).main())', str(fixture)]
    if runtime:
        sniper = Path.home() / '.local/share/Steam/steamapps/common/SteamLinuxRuntime_sniper/run'
        command = [str(sniper), '--', 'python3', *command[1:]]
    invoke(command, dict(os.environ, LDF_VULKAN_TRACE_LOG=str(log), LDF_VULKAN_TRACE_PATHS='1'))
    rows = records_at(log)
    paths = [r for r in rows if r['api'] == 'call_path']
    assert len(paths) == 19, len(paths)
    assert all(r['caller_found'] and r['frames'][0]['module'] == fixture.name for r in paths)
    assert all(r['frames'][0]['offset'] > 0 for r in paths)
    rows = [r for r in rows if r['api'] != 'call_path']
    counts = {api: sum(r['api'] == api for r in rows) for api in {r['api'] for r in rows}}
    assert counts == {'vkCreateSwapchainKHR': 5, 'vkDestroySwapchainKHR': 4,
                      'vkAcquireNextImageKHR': 5, 'vkAcquireNextImage2KHR': 4,
                      'vkQueuePresentKHR': 9, 'swapchain_stats': 15}, counts
    first = [r for r in rows if r['api'] == 'vkAcquireNextImageKHR']
    assert [r['result'] for r in first] == [0, 1000001003, 0, -1000001004, 2]
    assert [r['call'] for r in first] == [1, 3, 5, 6, 8]
    destroyed = [r for r in rows if r['api'] == 'swapchain_stats' and r['reason'] == 'destroyed']
    expected = {'0x1010': [(8, 5, 2, 2), (5, 4, 1, 1), (7, 4, 2, 2)],
                '0x1020': [(0, 0, 0, 0), (0, 0, 0, 0), (7, 4, 2, 2)],
                '0x1030': [(0, 0, 0, 0), (0, 0, 0, 0), (1, 0, 0, 0)],
                '0x1040': [(0, 0, 0, 0)] * 3}
    for handle, statistics in expected.items():
        actual = [tuple(r[k] for k in ('calls', 'non_success', 'out_of_date', 'suboptimal'))
                  for r in destroyed if r['swapchain'] == handle]
        assert actual == statistics, (handle, actual)
    assert all(r['scope'] == 'queue_aggregate' for r in rows if r['api'] == 'vkQueuePresentKHR')
    assert [r['result'] for r in rows if r['api'] == 'vkCreateSwapchainKHR'] == [0, 0, 0, -2, 0]
    print(json.dumps({'controlled_returns': 'pass', 'runtime': 'sniper' if runtime else 'host',
                      'forwarding_and_outputs': 'unchanged', 'selective_counts': 'pass',
                      'private_log': str(log)}), flush=True)
    if runtime:
        return
    # A short real X11 program checks loader dispatch and actual acquire/present calls.
    command = ['vkcube', '--wsi', 'xlib', '--c', '8', '--width', '160', '--height', '100', '--suppress_popups']
    invoke(command, dict(os.environ))
    gpu_log = trial / 'gpu.jsonl'
    invoke(command, run.vulkan_environment(dict(os.environ, LDF_VULKAN_TRACE_PATHS='1'), manifests, gpu_log))
    rows = records_at(gpu_log)
    assert any(r.get('frame_results') == 'changes_and_counts_v1' for r in rows)
    assert not any(r.get('coverage') is False for r in rows)
    paths = [r for r in rows if r['api'] == 'call_path']
    assert paths and all(r['caller_found'] and r['frames'] for r in paths)
    assert any('vkcube' in f['module'] for r in paths for f in r['frames'])
    stats = [r for r in rows if r['api'] == 'swapchain_stats' and r['reason'] == 'destroyed']
    acquired = sum(r['calls'] for r in stats if r['command'] in ('vkAcquireNextImageKHR', 'vkAcquireNextImage2KHR'))
    presented = sum(r['calls'] for r in stats if r['command'] == 'vkQueuePresentKHR')
    assert acquired >= 8 and presented >= 8, (acquired, presented)
    print(json.dumps({'real_gpu_frames': 'pass', 'acquires': acquired, 'presents': presented,
                      'layer': str(layer), 'private_log': str(gpu_log)}))


if __name__ == '__main__':
    main()
