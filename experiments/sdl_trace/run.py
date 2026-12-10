#!/usr/bin/env python3
"""Temporary SDL event trace; exec preserves the launched command's identity."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

LIBRARY = Path.home() / '.local/share/Steam/steamapps/common/dota 2 beta/game/bin/linuxsteamrt64/libSDL3.so.0'
EXPECTED = '089fc104ca00863107be1f97a26781b8d80ec5c64c63aa0772b569b91d29c2fd'
ROOT = Path(__file__).resolve().parent
LAYER_NAME = 'VK_LAYER_LDF_extent_probe'
HEADERS = ROOT / '.local/headers/Vulkan-Headers-1.4.303/include'


def build():
    if hashlib.sha256(LIBRARY.read_bytes()).hexdigest() != EXPECTED:
        raise RuntimeError('Bundled SDL changed; recalibrate before tracing')
    directory = ROOT / '.local'
    directory.mkdir(mode=0o700, exist_ok=True)
    source, binary = ROOT / 'trace.c', directory / 'trace.so'
    if not binary.exists() or binary.stat().st_mtime_ns < source.stat().st_mtime_ns:
        temporary = directory / f'trace-{os.getpid()}.so'
        try:
            subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-fPIC', '-shared', '-fvisibility=hidden', '-Wl,-z,relro,-z,now',
                            str(source), '-o', str(temporary), '-ldl'], check=True)
            temporary.replace(binary)
        finally:
            temporary.unlink(missing_ok=True)
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    archived = directory / f'trace-{digest}.so'
    try:
        os.link(binary, archived)
    except FileExistsError:
        if hashlib.sha256(archived.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Archived probe fingerprint mismatch')
    return directory, archived


def build_vulkan():
    if not (HEADERS / 'vulkan/vk_layer.h').is_file():
        raise RuntimeError('Vulkan-Headers v1.4.303 missing; see the probe README')
    source, binary = ROOT / 'vulkan_layer.c', ROOT / '.local/vulkan-layer.so'
    if not binary.exists() or binary.stat().st_mtime_ns < source.stat().st_mtime_ns:
        temporary = binary.with_name(f'vulkan-layer-{os.getpid()}.so')
        try:
            subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-fPIC', '-shared', '-fvisibility=hidden', '-Wl,-z,relro,-z,now',
                            '-I', str(HEADERS), str(source), '-o', str(temporary),
                            '-pthread', '-ldl'], check=True)
            temporary.replace(binary)
        finally:
            temporary.unlink(missing_ok=True)
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    directory = ROOT / '.local' / f'vulkan-{digest}'
    directory.mkdir(mode=0o700, exist_ok=True)
    archived = directory / 'layer.so'
    try:
        os.link(binary, archived)
    except FileExistsError:
        if hashlib.sha256(archived.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Archived Vulkan probe fingerprint mismatch')
    manifest = {'file_format_version': '1.1.0', 'layer': {
        'name': LAYER_NAME, 'type': 'GLOBAL', 'library_path': str(archived),
        'api_version': '1.4.303', 'implementation_version': '1',
        'description': 'Temporary LDF surface and swapchain extent observer'}}
    (directory / 'layer.json').write_text(json.dumps(manifest) + '\n')
    return directory, archived


def vulkan_environment(environment, directory, log):
    environment = dict(environment)
    key = 'VK_LAYER_PATH' if 'VK_LAYER_PATH' in environment else 'VK_ADD_LAYER_PATH'
    environment[key] = str(directory) + (':' + environment[key] if environment.get(key) else '')
    layers = environment.get('VK_INSTANCE_LAYERS', '')
    if LAYER_NAME in layers.split(':'):
        raise RuntimeError('The Vulkan extent probe is already enabled')
    environment['VK_INSTANCE_LAYERS'] = LAYER_NAME + (':' + layers if layers else '')
    environment['LDF_VULKAN_TRACE_LOG'] = str(log)
    return environment


def main():
    args = sys.argv[1:]
    vulkan = bool(args and args[0] == '--vulkan')
    if vulkan:
        args = args[1:]
    if args != ['--build-only'] and (len(args) < 2 or args[0] != '--'):
        raise RuntimeError('Usage: run.py [--vulkan] -- command [args...] | [--vulkan] --build-only')
    if os.environ.get('SDL3_DYNAMIC_API'):
        raise RuntimeError('An SDL3_DYNAMIC_API override is already configured')
    directory, binary = build()
    vulkan_metadata = {}
    if vulkan:
        manifest_directory, layer = build_vulkan()
        vulkan_metadata = {'vulkan_manifest_directory': str(manifest_directory),
                           'vulkan_probe_sha256': hashlib.sha256(layer.read_bytes()).hexdigest()}
    if args == ['--build-only']:
        print(json.dumps({'probe': str(binary), 'vendor_sha256': EXPECTED,
                          'probe_sha256': hashlib.sha256(binary.read_bytes()).hexdigest(),
                          **vulkan_metadata}))
        return 0
    trial = Path(tempfile.mkdtemp(prefix='trial-', dir=directory))
    log = trial / 'events.jsonl'
    environment = dict(os.environ, SDL3_DYNAMIC_API=str(binary),
                       LDF_SDL_REAL_LIBRARY=str(LIBRARY), LDF_SDL_TRACE_LOG=str(log))
    if vulkan:
        environment = vulkan_environment(environment, manifest_directory, trial / 'vulkan.jsonl')
        environment.setdefault('LDF_VULKAN_TRACE_PATHS', '1')
        arm = directory / 'internal-trace-arm.json'
        if arm.exists():
            armed = json.loads(arm.read_text())
            if armed.get('schema') != 1 or not isinstance(armed.get('token'), str):
                raise RuntimeError('Invalid internal-trace arm file')
            arm.replace(trial / 'internal-arm.json')
            environment['LDF_VULKAN_INTERNAL_GATE'] = '1'
    print(json.dumps({'sdl_trace_log': str(log), 'scope': 'instrumented_app_boundary',
                      'vendor_sha256': EXPECTED,
                      'probe_sha256': hashlib.sha256(binary.read_bytes()).hexdigest(),
                      **vulkan_metadata}), flush=True)
    os.execvpe(args[1], args[1:], environment)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(json.dumps({'sdl_trace_refused': str(error)}), file=sys.stderr)
        raise SystemExit(2)
