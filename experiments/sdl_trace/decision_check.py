#!/usr/bin/env python3
"""Calibrate the decision profile on owned packet/branch/caller fixtures only."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SYMBOLS = {
    'native_dimensions': 'fixture_native_dimensions',
    'native_flag_branch': 'fixture_native_flag_branch',
    'native_update_call': 'fixture_native_update_call',
    'native_epilogue': 'fixture_native_return', 'recreate': 'fixture_decision_recreate',
    'update': 'fixture_decision_update', 'initialize': 'fixture_decision_initialize',
}
CALLERS = {'initial_constructor': 'fixture_initial_after', 'forced_recreate': 'fixture_forced_after',
           'public_update': 'fixture_public_after', 'native_update': 'fixture_native_after',
           'common_update': 'fixture_init_after'}


def main():
    trial = Path(tempfile.mkdtemp(prefix='decision-check-', dir=ROOT / '.local'))
    fixture = trial / 'fixture'
    subprocess.run(['gcc', '-O1', '-g', '-fno-omit-frame-pointer', '-fno-optimize-sibling-calls',
                    '-fno-pie', '-no-pie', '-Wall', '-Wextra', '-Werror',
                    str(ROOT / 'decision_fixture.c'), '-o', str(fixture)], check=True)
    baseline = subprocess.check_output([str(fixture)], text=True)
    for label, seconds, goal in [('normal', 15, 4), ('deadline', 1, 5)]:
        log, config = trial / (label + '.jsonl'), trial / (label + '-config.json')
        config.write_text(json.dumps({'mode': 'fixture', 'profile': 'native_decision',
            'log': str(log), 'seconds': seconds, 'symbols': SYMBOLS,
            'caller_symbols': CALLERS, 'fixture_invocations': goal}))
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
        assert all(line in result.stdout.splitlines() for line in baseline.splitlines()), result.stdout
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert not any(r['event'] in ('observer_error', 'detach_error', 'unlinked_native_site') for r in rows), rows
        assert [r['seq'] for r in rows] == list(range(1, len(rows) + 1))
        assert log.stat().st_mode & 0o777 == 0o600
        for scenario, expected_updates in enumerate((0, 0, 1, 1)):
            events = [r for r in rows if r.get('scenario') == scenario]
            assert [r['event'] for r in events][0] == 'native_dimensions'
            assert [r['event'] for r in events][-1] == 'native_epilogue'
            assert len([r for r in events if r['event'] == 'update']) == expected_updates
            assert len([r for r in events if r['event'] == 'native_update_call']) == expected_updates
            assert len({r['invocation'] for r in events}) == 1
        branch = next(r for r in rows if r['event'] == 'native_flag_branch' and r['scenario'] == 0)
        assert branch['low_flag_bits'] == 2 and not branch['zero_flag']
        assert not any(r['event'] == 'native_flag_branch' and r['scenario'] == 3 for r in rows)
        roles = [r['caller_role'] for r in rows if r['event'] == 'update']
        assert roles == ['forced_recreate', 'public_update', 'native_update', 'native_update'], roles
        assert next(r for r in rows if r['event'] == 'initialize')['caller_role'] == 'initial_constructor'
        assert all(r['caller_role'] == 'common_update' for r in rows
                   if r['event'] == 'initialize' and r['scenario'] >= 0)
        finished = next(r for r in rows if r['event'] == 'capture_finished')
        assert finished['native_epilogues_observed'] == 4
        assert finished['deadline_expired'] == (label == 'deadline')
        assert finished['native_capture_complete'] == (label == 'normal')
        assert not any(r['event'] in ('watch_armed', 'worker_store', 'consumer_read') for r in rows)
        assert rows[-1]['event'] == 'detached' and rows[-1]['breakpoints_removed']
        print(json.dumps({'decision_calibration': label, 'pass': True, 'native_cases': 4,
                          'caller_roles': roles, 'fixture_output_and_code_bytes_unchanged': True,
                          'private_trial': str(trial)}), flush=True)

    # This process belongs to the test, but source2 mode must refuse it before attach.
    helper = subprocess.Popen(['sleep', '5'])
    try:
        proc = Path('/proc') / str(helper.pid)
        start = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
        log, config = trial / 'wrong-target.jsonl', trial / 'wrong-target-config.json'
        config.write_text(json.dumps({'mode': 'source2', 'profile': 'native_decision',
            'pid': helper.pid, 'start_ticks': start, 'seconds': 1, 'log': str(log)}))
        config.chmod(0o600)
        subprocess.run(['gdb', '-q', '-nx', '-batch', '-ex',
            'source ' + str(ROOT / 'internal_trace.gdb.py')],
            env=dict(os.environ, LDF_INTERNAL_CONFIG=str(config)),
            capture_output=True, text=True, check=True, timeout=10)
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert len(rows) == 1 and rows[0]['event'] == 'observer_error' and rows[0]['pid'] == 0
        assert 'target comm is not dota2' in rows[0]['error']
        assert helper.poll() is None
        assert int(next(l.split(':')[1] for l in (proc / 'status').read_text().splitlines()
                        if l.startswith('TracerPid:'))) == 0
        assert (proc / 'stat').read_text().rsplit(')', 1)[1].split()[0] != 'T'
        print(json.dumps({'decision_wrong_target': 'pass', 'attached': False,
                          'helper_left_running_untraced': True}), flush=True)
    finally:
        if helper.poll() is None:
            helper.terminate()
        helper.wait(timeout=5)


if __name__ == '__main__':
    main()
