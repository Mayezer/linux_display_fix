#!/usr/bin/env python3
"""Real WSI calibration: compare identical owned baseline and layered programs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import run


def invoke(command, environment):
    result = subprocess.run(command, env=environment, text=True,
                            capture_output=True, timeout=45)
    if result.returncode:
        raise RuntimeError(f'Fixture exit {result.returncode}: {result.stderr}')
    return result


def main():
    if sys.argv[1:] not in ([], ['--runtime']):
        raise RuntimeError('Usage: vulkan_check.py [--runtime]')
    directory, _ = run.build()
    manifests, layer = run.build_vulkan()
    fixture = directory / 'vulkan-check.so'
    subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-fPIC', '-shared', '-I', str(run.HEADERS), str(run.ROOT / 'vulkan_check.c'),
                    '-o', str(fixture), '-l:libvulkan.so.1', '-lX11'], check=True)
    environment = dict(os.environ)
    assert 'LDF_VULKAN_TRACE_LOG' not in environment
    command = [sys.executable, '-c',
               'import ctypes,sys; sys.exit(ctypes.CDLL(sys.argv[1]).main())', str(fixture)]
    if sys.argv[1:]:
        runtime = Path.home() / '.local/share/Steam/steamapps/common/SteamLinuxRuntime_sniper/run'
        command = [str(runtime), '--', 'python3', *command[1:]]
    baseline = invoke(command, environment)
    trial = Path(tempfile.mkdtemp(prefix='vulkan-check-', dir=directory))
    log = trial / 'vulkan.jsonl'
    layered = invoke(command, run.vulkan_environment(environment, manifests, log))
    assert layered.stdout == baseline.stdout, (baseline.stdout, layered.stdout)
    records = [json.loads(line) for line in log.read_text().splitlines()]
    counts = {}
    for record in records:
        counts[record['api']] = counts.get(record['api'], 0) + 1
        assert record['begin_ns'] <= record['mono_ns']
        assert record.get('result', 0) == 0
    assert counts == {'vkCreateInstance': 2, 'vkCreateDevice': 2,
                      'vkGetPhysicalDeviceSurfaceCapabilitiesKHR': 4,
                      'vkGetPhysicalDeviceSurfaceCapabilities2KHR': 4,
                      'vkCreateSwapchainKHR': 4, 'vkDestroyDevice': 2,
                      'vkDestroyInstance': 2, 'vkDestroySwapchainKHR': 4,
                      'swapchain_stats': 12}, counts
    assert all(not r['observed'] and r['calls'] == 0 for r in records
               if r['api'] == 'swapchain_stats')
    expected = [(640, 360), (640, 397), (640, 397), (640, 360)]
    for api, field in [('vkGetPhysicalDeviceSurfaceCapabilitiesKHR', 'current'),
                       ('vkGetPhysicalDeviceSurfaceCapabilities2KHR', 'current'),
                       ('vkCreateSwapchainKHR', 'extent')]:
        assert [tuple(r[field]) for r in records if r['api'] == api] == expected
    assert [r['seq'] for r in records] == list(range(1, len(records) + 1))
    assert log.stat().st_mode & 0o777 == 0o600
    # Preserve both pre-existing explicit path configurations and enabled layers.
    for key in ('VK_LAYER_PATH', 'VK_ADD_LAYER_PATH'):
        test = {key: '/existing', 'VK_INSTANCE_LAYERS': 'VK_LAYER_existing'}
        merged = run.vulkan_environment(test, manifests, log)
        assert merged[key] == str(manifests) + ':/existing'
        assert merged['VK_INSTANCE_LAYERS'] == run.LAYER_NAME + ':VK_LAYER_existing'
        assert test[key] == '/existing'
    print(json.dumps({'calibration': 'pass', 'baseline_equal': True,
                      'runtime': 'sniper' if sys.argv[1:] else 'host',
                      'instances': 2, 'devices': 2, 'extent_transitions': expected,
                      'records': counts, 'layer': str(layer), 'private_log': str(log)}))


if __name__ == '__main__':
    main()
