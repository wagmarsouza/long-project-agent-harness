"""Candidate-bound audit gate and legacy compatibility."""
import importlib.util
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/harness.py'
spec = importlib.util.spec_from_file_location('v86_harness_audit', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='v86-audit-')
        self.root = Path(self.temp.name)
        (self.root / 'candidate.txt').write_text('working', encoding='utf-8')
        runner = self.root / 'runner.py'
        runner.write_text('from pathlib import Path\nPath("wake.txt").write_text("worked")\nprint("worked")\n',
                          encoding='utf-8')
        self.h = module.Harness(self.root)
        self.mission = {'objective': 'Check candidate', 'mode': 'light',
                        'in_scope': ['candidate.txt'], 'out_of_scope': [],
                        'criteria': [{'id': 'C1', 'description': 'Candidate exists',
                                      'argv': [sys.executable, '-c', 'print(1)'],
                                      'artifacts': ['candidate.txt']}],
                        'audit_policy': {'candidate_files': ['candidate.txt'],
                                         'executor_actor': 'builder', 'executor_session': 'build-1',
                                         'criteria': {'C1': {'kind': 'bug', 'negative_control': True}}},
                        'wake_policy': {'domain': 'fixture', 'max_wakes': 3, 'runners': [{
                            'id': 'local', 'argv_prefix': [sys.executable, str(runner)],
                            'effect': 'workspace-reversible', 'max_seconds': 5,
                            'file': str(runner), 'sha256': hashlib.sha256(runner.read_bytes()).hexdigest()}]}}
        self.h.init(self.mission)
        review = self.h.review('candidate')['review']
        self.cycle = self.h.start({'topic': 'candidate', 'task': 'verify',
                                   'premise': 'candidate works', 'residual': 'Run declared check',
                                   'review_id': review['id'], 'reviewed_claims': review['claims'],
                                   'criteria': ['C1'],
                                   'approach': {'method': 'run-check', 'inputs': 'candidate.txt',
                                                'environment': 'test'}})['cycle']
        self.check = self.h.check(self.cycle, 'C1')

    def tearDown(self):
        self.temp.cleanup()

    def receipt(self, *, status='pass', actor='reviewer', red='pass', negative='pass'):
        bundle = self.h.audit_bundle(self.cycle)
        return {'cycle': self.cycle, 'bundle_sha256': bundle['sha256'],
                'reviewer_actor': actor, 'reviewer_session': 'audit-2',
                'isolation': 'separate read-only checkout (self-attested)',
                'findings': [], 'criteria': {'C1': {'status': status,
                    'check_id': self.check['id'], 'evidence': ['candidate.txt'],
                    'red_before': red, 'negative_control': negative}}}

    def refuse(self, code, callback):
        with self.assertRaises(module.Refusal) as caught:
            callback()
        self.assertEqual(caught.exception.code, code)

    def test_missing_review_blocks_close_but_preview_does_not_pause_wakes(self):
        self.assertEqual(self.h.audit_preview(self.cycle)['code'], 'AUDIT_MISSING')
        self.refuse('AUDIT_MISSING', lambda: self.h.close(self.cycle, 'verified', 'complete'))
        self.h.wake_register({'id': 'work', 'kind': 'primary', 'runner': 'local',
                              'argv': self.mission['wake_policy']['runners'][0]['argv_prefix'],
                              'inputs': ['candidate.txt'], 'outputs': ['wake.txt'],
                              'subject': {'domain': 'fixture', 'unit': 'work'}})
        self.assertEqual(self.h.wake_execute()['run']['status'], 'observed')

    def test_distinct_review_passes_and_keeps_independence_limit_explicit(self):
        result = self.h.audit_import(self.receipt())
        self.assertFalse(result['independence_authenticated'])
        self.assertTrue(self.h.audit_preview(self.cycle)['passed'])
        self.assertEqual(self.h.close(self.cycle, 'verified', 'complete')['status'], 'verified')

    def test_self_review_stale_candidate_and_failed_controls_refused(self):
        self.refuse('AUDIT_SELF', lambda: self.h.audit_import(self.receipt(actor='builder')))
        self.h.audit_import(self.receipt(negative='fail'))
        self.refuse('AUDIT_NEGATIVE', lambda: self.h.close(self.cycle, 'verified', 'complete'))
        stale_receipt = self.receipt()
        (self.root / 'candidate.txt').write_text('changed', encoding='utf-8')
        self.refuse('AUDIT_STALE', lambda: self.h.audit_import(stale_receipt))


if __name__ == '__main__':
    unittest.main()
