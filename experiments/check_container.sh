#!/bin/sh
set -eu
if [ ! -f /.dockerenv ] && [ ! -f /run/.containerenv ]; then
    echo 'Run this check inside a disposable container; it installs test packages.' >&2
    exit 2
fi
if [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; then
    echo 'Do not expose a host display to portability tests.' >&2
    exit 2
fi
if command -v apt-get >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    if ! (apt-get update && apt-get install -y --no-install-recommends python3 libx11-6) >/tmp/ldf-packages.log 2>&1; then
        tail -n 40 /tmp/ldf-packages.log
        exit 1
    fi
elif command -v dnf >/dev/null 2>&1; then
    if ! dnf install -y python3 libX11 >/tmp/ldf-packages.log 2>&1; then
        tail -n 40 /tmp/ldf-packages.log
        exit 1
    fi
else
    echo 'Unsupported test image package manager' >&2
    exit 1
fi
python3 - <<'PY'
import ctypes
import ctypes.util
import json
import os
import platform
import subprocess
import sys

assert not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY')
library = ctypes.util.find_library('X11')
assert library, 'libX11 not found'
ctypes.CDLL(library)
print(json.dumps({'os': platform.freedesktop_os_release()['PRETTY_NAME'], 'python': platform.python_version(), 'libX11': library, 'host_display': False}), flush=True)
subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'experiments', '-p', 'test_*.py'], check=True)
subprocess.run([sys.executable, 'experiments/fullscreen_cycle.py', '--help'], check=True, stdout=subprocess.DEVNULL)
subprocess.run([sys.executable, 'ldf_launch.py', '--help'], check=True, stdout=subprocess.DEVNULL)
subprocess.run([sys.executable, 'experiments/steam_rich_presence.py', '--help'], check=True, stdout=subprocess.DEVNULL)
result = subprocess.run([sys.executable, 'experiments/fullscreen_cycle.py', '--inspect-dota'], text=True, capture_output=True)
assert result.returncode == 2, (result.returncode, result.stdout, result.stderr)
assert json.loads(result.stdout)['error'] == 'X11 connection unavailable', result.stdout
print('PASS: unit tests, libX11 loading, CLI help, and controlled refusal without display', flush=True)
PY
