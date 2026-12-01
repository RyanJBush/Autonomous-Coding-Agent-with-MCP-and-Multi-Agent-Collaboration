"""Paired recovery exercise on the fixed SWARM-001 fixture (protocol v1)."""

import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from uuid import uuid4

from . import evidence
from .controller import demo_operations
from .execution import execute
from .run_history import RunHistory


def _interrupted_worker(root, arm):
    # The generator advances only after the controller accepted the previous operation.
    # Abrupt process exit intentionally bypasses SQLite finalization in this worker.
    def prefix():
        observed = []
        for operation in demo_operations()[:3]:
            yield operation
            observed.append([operation.role.value, operation.tool])
        print(json.dumps(observed), flush=True)
        os._exit(75)

    with RunHistory(root / arm / 'runs.sqlite3') as history:
        execute(history, root / arm, arm, arm == 'on', operations=prefix())
    raise RuntimeError('worker finished before the prescribed interruption')


def _subprocess(module, *args):
    return subprocess.run([sys.executable, '-m', module, *map(str, args)],
                          capture_output=True, text=True, timeout=120)


def _restart(root, arm):
    output = root / arm
    database = output / 'runs.sqlite3'
    worker = _subprocess('swarmos.recovery_evaluation', root, arm)
    if worker.returncode != 75:
        raise RuntimeError(f'interruption checkpoint failed: {worker.stderr}')
    prefix = json.loads(worker.stdout)
    with RunHistory(database) as history:
        pending = [run for run in history.recent() if run.status == 'running']
        if len(pending) != 1:
            raise RuntimeError('expected exactly one interrupted run')
        interrupted_id = pending[0].id
    for command in ('recover', 'export', 'verify'):
        response = _subprocess('swarmos', command, '--database', database, '--output', output,
                               '--run-id', interrupted_id)
        response.check_returncode()
    retry = _subprocess('swarmos', 'demo', '--database', database, '--output', output,
                        '--project', arm, '--memory', arm)
    retry.check_returncode()
    with RunHistory(database) as history:
        recovered = evidence.stored(history, interrupted_id)
        last = history.recent(1)[0]
        data = evidence.stored(history, last.id)
    steps = [[s['role'], s['tool']] for s in data['steps']]
    if recovered['completed'] or recovered['steps'] or len(prefix) != 3 or steps[:len(prefix)] != prefix:
        raise RuntimeError('restart evidence disagrees with checkpoint or fresh retry')
    return recovered, data, prefix


def _export(root, arm, scenario, data):
    with RunHistory(root / arm / 'runs.sqlite3') as history:
        evidence.verify(history, data['run_id'], root / arm)
    source = root / arm / data['run_id'] / 'run-summary.json'
    name = f'{arm}-{scenario}.json'
    raw = source.read_bytes()
    (root / name).write_bytes(raw)
    return {'file': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'run_id': data['run_id']}


def evaluate_recovery(output):
    root = Path(output).resolve() / ('recovery-v1-' + uuid4().hex)
    root.mkdir(parents=True)
    report = {'protocol_version': 1, 'python': platform.python_version(), 'platform': platform.system(),
              'arms': {}}
    for arm in ('off', 'on'):
        enabled = arm == 'on'
        with RunHistory(root / arm / 'runs.sqlite3') as history:
            warmup = execute(history, root / arm, arm, enabled)
            clean = execute(history, root / arm, arm, enabled)
            ops = demo_operations()
            rejected = execute(history, root / arm, arm, enabled, operations=ops[:3] + ops[4:])
        if (not warmup['completed'] or not clean['completed']
                or rejected['termination'] != 'acceptance_failed'
                or 'acceptance requires a verified Git diff' not in rejected['message']):
            raise RuntimeError('unexpected clean or rejection outcome')
        interrupted, retry, prefix = _restart(root, arm)
        measured = (clean, rejected, retry)
        if not retry['completed'] or any(row['memory_hit'] != enabled for row in measured):
            raise RuntimeError('unexpected retry or memory result')
        exports = {case: _export(root, arm, case, row) for case, row in
                   [('clean', clean), ('rejection', rejected), ('interrupted', interrupted), ('retry', retry)]}
        report['arms'][arm] = {
            'warmup_id_excluded': warmup['run_id'], 'exports': exports,
            'memory_hits': sum(row['memory_hit'] for row in measured),
            'memory_observations': len(measured),
            'reviewer_interventions': sum(trace['kind'] == 'operation' and trace['role'] == 'reviewer'
                                          and trace['status'] == 'rejected'
                                          for row in measured for trace in row['traces']),
            'checkpoint_prefix_repeated_on_retry': prefix,
            'repeated_operations': len(prefix),
            'recovery_steps': ['recover interrupted run', 'execute fresh demo'],
        }
    (root / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    return root


if __name__ == '__main__':
    # Private subprocess for the fixed benchmark. Never expose this as a workflow tool.
    _interrupted_worker(Path(sys.argv[1]), sys.argv[2])
