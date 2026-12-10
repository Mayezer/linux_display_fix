#!/usr/bin/env python3
"""Calibrate bounded selector observation against an owned branch fixture."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    trial = Path(tempfile.mkdtemp(prefix='selector-check-', dir=ROOT / '.local'))
    fixture = trial / 'fixture'
    subprocess.run(['gcc', '-O1', '-g', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie',
                    '-Wall', '-Wextra', '-Werror', str(ROOT / 'selector_fixture.c'),
                    '-o', str(fixture)], check=True)
    baseline = subprocess.check_output([str(fixture)], text=True)
    for label, seconds in [('normal', 10), ('deadline', 1)]:
        log = trial / (label + '.jsonl')
        config = trial / (label + '-config.json')
        config.write_text(json.dumps({'mode': 'fixture', 'log': str(log), 'seconds': seconds}))
        config.chmod(0o600)
        env = dict(os.environ, LDF_SELECTOR_CONFIG=str(config))
        if label == 'deadline':
            env['LDF_SELECTOR_FIXTURE_WAIT'] = '1'
        result = subprocess.run(['gdb', '-q', '-nx', '-batch', '-ex',
            'source ' + str(ROOT / 'selector_trace.gdb.py'), '--args', str(fixture)],
            env=env, capture_output=True, text=True, timeout=20)
        (trial / (label + '-gdb.txt')).write_text(result.stdout + result.stderr)
        assert result.returncode == 0, result.stderr
        assert all(line in result.stdout.splitlines() for line in baseline.splitlines())
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert not any(r['event'] in ('observer_error', 'detach_error') for r in rows), rows
        assert [r['seq'] for r in rows] == list(range(1, len(rows) + 1))
        assert log.stat().st_mode & 0o777 == 0o600
        selections = [r for r in rows if r['event'] == 'selection']
        assert [r['native'] for r in selections] == [False, True, True]
        assert [r['pending_active'] for r in selections] == [0, 0, 1]
        assert len([r for r in rows if r['event'] == 'current_return']) == 2
        assert len([r for r in rows if r['event'] == 'pending_return']) == 3
        if label == 'deadline':
            assert any(r['event'] == 'capture_finished' and r['deadline_expired'] for r in rows)
            assert rows[-1]['event'] == 'detached' and rows[-1]['breakpoints_removed']
        print(json.dumps({'selector_calibration':label, 'pass': True,
                          'fixture_output_unchanged':True, 'private_trial':str(trial)}), flush=True)


if __name__ == '__main__':
    main()
