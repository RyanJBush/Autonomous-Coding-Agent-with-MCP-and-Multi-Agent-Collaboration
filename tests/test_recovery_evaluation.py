"""Check the paired process-recovery exercise and its portable native exports."""
import hashlib
import json

from swarmos.recovery_evaluation import evaluate_recovery


def test_paired_recovery_evidence(tmp_path):
    root = evaluate_recovery(tmp_path)
    report = json.loads((root / 'report.json').read_text())
    for arm, expected_hits in [('off', 0), ('on', 3)]:
        row = report['arms'][arm]
        assert row['memory_hits'] == expected_hits
        assert row['reviewer_interventions'] == 1
        assert row['checkpoint_prefix_repeated_on_retry'] == [
            ['planner', 'inspect_workspace'], ['planner', 'propose_plan'], ['implementer', 'apply_patch']]
        for scenario, item in row['exports'].items():
            raw = (root / item['file']).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == item['sha256']
            payload = json.loads(raw)
            assert payload['run_id'] == item['run_id']
            assert payload['schema_version'] == 1
            if scenario == 'rejection':
                handoff, rejection, stop = payload['traces'][-3:]
                assert (handoff['role'], handoff['status']) == ('implementer', 'succeeded')
                assert (rejection['role'], rejection['tool'], rejection['status']) == ('reviewer', 'run_tests', 'rejected')
                assert stop['status'] == 'acceptance_failed'
            elif scenario == 'interrupted':
                assert payload['traces'] == [] and payload['termination'] == 'operation_failed'
            else:
                assert payload['completed'] and payload['steps'][-1]['result'] == 'acceptance:passed=1;skipped=0'
