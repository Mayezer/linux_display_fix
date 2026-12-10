#!/usr/bin/env python3
"""Arm one Steam diagnostic launch and attach the bounded internal observer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import uuid

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / '.local'
MODULE = Path.home() / '.local/share/Steam/steamapps/common/dota 2 beta/game/bin/linuxsteamrt64/librendersystemvulkan.so'
EXPECTED = '5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11'


def private_json(path, value):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as file:
        json.dump(value, file, indent=2)
        file.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=int, default=180)
    args = parser.parse_args()
    assert 30 <= args.seconds <= 300
    assert hashlib.sha256(MODULE.read_bytes()).hexdigest() == EXPECTED, 'renderer changed'
    assert subprocess.run(['pgrep', '-x', 'dota2'], stdout=subprocess.DEVNULL).returncode == 1, 'Dota already running'
    token = uuid.uuid4().hex
    arm = LOCAL / 'internal-trace-arm.json'
    private_json(arm, {'schema': 1, 'token': token})
    trial = target = debugger = start = target_comm = None
    try:
        subprocess.run(['steam', '-applaunch', '570'], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True)
        print(json.dumps({'event': 'waiting_for_startup_gate', 'token': token}), flush=True)
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            if trial is None:
                trial = next((p.parent for p in LOCAL.glob('trial-*/internal-arm.json')
                              if json.loads(p.read_text()).get('token') == token), None)
            if trial and (trial / 'vulkan.jsonl').exists():
                lines = (trial / 'vulkan.jsonl').read_text().splitlines()
                records = []
                for line in lines:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass  # The final line may still be in flight.
                gate = next((r for r in records if r['api'] == 'internal_gate'), None)
                if gate:
                    target = gate['pid']
                    break
            time.sleep(0.05)
        assert target, 'startup gate not reached'
        proc = Path('/proc') / str(target)
        start = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
        target_comm = (proc / 'comm').read_text().strip()
        assert target_comm == 'dota2'
        config = trial / 'internal-config.json'
        private_json(config, {'mode': 'source2', 'pid': target, 'start_ticks': start,
                              'module': str(MODULE), 'log': str(trial / 'internal.jsonl'),
                              'seconds': args.seconds})
        with os.fdopen(os.open(trial / 'gdb-output.txt', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
            debugger = subprocess.Popen(['gdb', '-q', '-nx', '-batch', '-ex',
                'set debuginfod enabled off', '-ex', 'source ' + str(ROOT / 'internal_trace.gdb.py')],
                env=dict(os.environ, LDF_INTERNAL_CONFIG=str(config)), stdout=output,
                stderr=subprocess.STDOUT)
            print(json.dumps({'event': 'observer_attaching', 'pid': target, 'start_ticks': start,
                              'trial': str(trial), 'gdb_pid': debugger.pid}), flush=True)
            try:
                debugger.wait(timeout=args.seconds + 60)
            except subprocess.TimeoutExpired:
                debugger.send_signal(signal.SIGINT)
                debugger.wait(timeout=15)
        path = trial / 'internal.jsonl'
        rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
        errors = [r for r in rows if r['event'] in ['observer_error', 'detach_error']]
        print(json.dumps({'event': 'observer_finished', 'trial': str(trial),
                          'gdb_exit': debugger.returncode, 'records': len(rows), 'errors': errors,
                          'detached': any(r['event'] == 'detached' for r in rows)}), flush=True)
        return 1 if errors or not rows else 0
    finally:
        if arm.exists() and json.loads(arm.read_text()).get('token') == token:
            arm.unlink()
        if debugger and debugger.poll() is None:
            debugger.send_signal(signal.SIGINT)
            debugger.wait(timeout=15)
        if target:
            # Resume a matching gated game even if debugger setup failed.
            proc = Path('/proc') / str(target)
            try:
                current = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
                if current == start and (proc / 'comm').read_text().strip() == target_comm:
                    os.kill(target, signal.SIGCONT)
            except FileNotFoundError:
                pass


if __name__ == '__main__':
    raise SystemExit(main())
