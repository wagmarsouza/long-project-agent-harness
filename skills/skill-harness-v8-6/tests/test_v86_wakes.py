"""Physical wake execution, isolation of pending decisions, and recovery."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/harness.py'
spec = importlib.util.spec_from_file_location('v86_harness', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class WakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='v86-wake-')
        self.root = Path(self.temp.name)
        (self.root / 'source.bin').write_bytes(b'\x01\x02\x03')
        self.runner = self.root / 'runner.py'
        self.runner.write_text('from pathlib import Path\nimport sys,time\n'
                               'if sys.argv[3] == "sleep": time.sleep(2)\n'
                               'if sys.argv[3] == "fail": raise SystemExit(7)\n'
                               'Path(sys.argv[1]).write_text(sys.argv[2])\nprint("performed")\n', encoding='utf-8')
        self.h = module.Harness(self.root)
        self.mission = {
            'objective': 'Exercise authorized local operations', 'mode': 'light',
            'in_scope': ['source.bin', 'runner.py', 'out*.txt'], 'out_of_scope': ['network'],
            'criteria': [{'id': 'C1', 'description': 'Check fixture',
                          'argv': [sys.executable, '-c', 'print("ok")'], 'artifacts': ['source.bin']}],
            'wake_policy': {'domain': 'fixture', 'max_wakes': 9, 'runners': [{
                'id': 'local', 'argv_prefix': [sys.executable, str(self.runner)],
                'effect': 'workspace-reversible', 'max_seconds': 1,
                'file': str(self.runner), 'sha256': self.sha(self.runner)}]}}
        self.h.init(self.mission)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def unit(self, identifier, marker='ok', *, kind='primary', human=False, trigger=None):
        return {'id': identifier, 'kind': kind, 'runner': 'local',
                'argv': [sys.executable, str(self.runner), f'out-{identifier}.txt', identifier, marker],
                'inputs': ['source.bin'], 'outputs': [f'out-{identifier}.txt'],
                'subject': {'domain': 'fixture', 'unit': identifier}, 'human_pending': human,
                **({'on_failure_of': trigger} if trigger else {})}

    def test_executes_primary_while_human_decision_is_pending(self):
        self.h.wake_register(self.unit('approval', human=True))
        self.h.wake_register(self.unit('unblock', kind='prerequisite'))
        self.h.wake_register(self.unit('decode'))
        plan = self.h.wake_plan()
        self.assertEqual(plan['selected'], 'decode')
        self.assertIn('approval', [row['id'] for row in plan['blocked']])
        result = self.h.wake_execute()
        self.assertEqual(result['run']['status'], 'observed')
        self.assertFalse(result['run']['semantic_truth_verified'])
        self.assertEqual((self.root / 'out-decode.txt').read_text(), 'decode')
        self.assertEqual(self.h.wake_plan()['selected'], 'unblock')

    def test_failed_primary_selects_registered_unblock_action(self):
        self.h.wake_register(self.unit('decode', marker='fail'))
        self.h.wake_register(self.unit('repair', kind='prerequisite', trigger='decode'))
        self.assertEqual(self.h.wake_execute()['run']['status'], 'failed')
        self.assertEqual(self.h.wake_plan()['selected'], 'repair')
        self.assertEqual(self.h.wake_execute()['run']['status'], 'observed')
        self.assertIsNone(self.h.wake_plan()['selected'])

    def test_output_rename_cannot_repeat_the_same_method(self):
        self.h.wake_register(self.unit('a'))
        duplicate = self.unit('a')
        duplicate['id'] = 'a-new-name'
        duplicate['argv'][2] = 'out-a-new-name.txt'
        duplicate['outputs'] = ['out-a-new-name.txt']
        with self.assertRaises(module.Refusal) as caught:
            self.h.wake_register(duplicate)
        self.assertEqual(caught.exception.code, 'WAKE_BLIND_RETRY')

    def test_timeout_is_uncertain_and_other_ready_unit_continues(self):
        self.h.wake_register(self.unit('a', marker='sleep'))
        self.h.wake_register(self.unit('b'))
        result = self.h.wake_execute()['run']
        self.assertEqual(result['status'], 'unknown')
        self.assertEqual(result['failure'], 'backend_timeout')
        self.assertEqual(self.h.wake_plan()['selected'], 'b')
        self.assertEqual(self.h.wake_execute()['run']['status'], 'observed')
        proof = self.root / 'outcome.txt'
        proof.write_text('prior process was terminated', encoding='utf-8')
        with self.assertRaises(module.Refusal) as wrong:
            self.h.wake_reconcile({'run': result['id'], 'status': 'observed',
                                   'evidence': 'outcome.txt', 'reason': 'Unrelated file'})
        self.assertEqual(wrong.exception.code, 'WAKE_RECONCILE')
        reconciled = self.h.wake_reconcile({'run': result['id'], 'status': 'failed',
                                            'evidence': 'outcome.txt', 'reason': 'Observed no output'})
        self.assertFalse(reconciled['verification_granted'])

    def test_concurrent_wakes_claim_different_units(self):
        self.h.wake_register(self.unit('a'))
        self.h.wake_register(self.unit('b'))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: module.Harness(self.root).wake_execute(), range(2)))
        self.assertEqual({r['run']['unit'] for r in results}, {'a', 'b'})
        self.assertEqual({r['run']['status'] for r in results}, {'observed'})

    def test_legacy_mission_does_not_adopt_wake_policy(self):
        other = self.root / 'legacy'
        other.mkdir()
        mission = {key: value for key, value in self.mission.items() if key != 'wake_policy'}
        legacy = module.Harness(other)
        legacy.init(mission)
        with self.assertRaises(module.Refusal) as caught:
            legacy.wake_plan()
        self.assertEqual(caught.exception.code, 'WAKE_POLICY')


if __name__ == '__main__':
    unittest.main()
