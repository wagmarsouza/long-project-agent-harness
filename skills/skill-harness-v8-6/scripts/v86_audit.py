"""Optional candidate-bound independent review gate for Control 8.6."""
from __future__ import annotations


def extend(Base, require, digest, file_digest, now, nonempty, Refusal):
    class AuditedHarness(Base):
        def normalize_mission(self, mission):
            normalized = super().normalize_mission(mission)
            policy = normalized.get('audit_policy')
            if policy is None:
                return normalized
            require(isinstance(policy, dict) and set(policy) ==
                    {'candidate_files', 'criteria', 'executor_actor', 'executor_session'},
                    'AUDIT_POLICY', 'Pin candidate files, per-criterion controls and executor identity')
            files = policy['candidate_files']
            require(isinstance(files, list) and files and len(files) == len(set(files)),
                    'AUDIT_POLICY', 'Candidate files must be a nonempty unique list')
            for name in files:
                self.project_file(name, exists=False)
            require(nonempty(policy['executor_actor']) and nonempty(policy['executor_session']),
                    'AUDIT_POLICY', 'Executor actor and session required')
            criteria = policy['criteria']
            known = {item['id'] for item in normalized['criteria']}
            require(isinstance(criteria, dict) and set(criteria) == known,
                    'AUDIT_POLICY', 'Every criterion needs an audit control')
            for cid, control in criteria.items():
                require(isinstance(control, dict) and set(control) == {'kind', 'negative_control'} and
                        control['kind'] in ('bug', 'feature', 'research', 'maintenance') and
                        type(control['negative_control']) is bool,
                        'AUDIT_POLICY', 'Invalid audit control for ' + cid)
            return normalized

        def _audit_bundle(self, state, cycle):
            policy = state['mission'].get('audit_policy')
            require(policy is not None, 'AUDIT_POLICY', 'Mission did not adopt independent review')
            files = {name: file_digest(self.project_file(name)) for name in policy['candidate_files']}
            checks = {}
            for cid in cycle['criteria']:
                records = [row for row in cycle['checks'] if row['criterion'] == cid]
                checks[cid] = {'status': 'missing', 'check_id': None} if not records else {
                    'status': 'pass' if records[-1]['passed'] else records[-1]['outcome'],
                    'check_id': records[-1]['id'], 'argv_hash': records[-1]['argv_hash'],
                    'artifacts': records[-1]['artifacts']}
            body = {'format': 'verimission-candidate-v1', 'mission_hash': state['mission_hash'],
                    'cycle': cycle['id'], 'criteria': list(cycle['criteria']), 'files': files,
                    'checks': checks, 'audit_policy': policy}
            return {**body, 'sha256': digest(body)}

        def audit_bundle(self, cycle_id):
            with self.state() as state:
                return self._audit_bundle(state, self.cycle(state, cycle_id))

        def audit_import(self, receipt):
            fields = {'cycle', 'bundle_sha256', 'reviewer_actor', 'reviewer_session',
                      'isolation', 'criteria', 'findings'}
            require(isinstance(receipt, dict) and set(receipt) == fields and
                    type(receipt['cycle']) is int and receipt['cycle'] > 0 and
                    all(nonempty(receipt[key]) for key in ('bundle_sha256', 'reviewer_actor',
                                                          'reviewer_session', 'isolation')),
                    'AUDIT_RECEIPT', 'Review receipt lacks candidate or reviewer identity')
            with self.state(write=True) as state:
                cycle = self.cycle(state, receipt['cycle'])
                require(cycle['status'] == 'active', 'AUDIT_RECEIPT', 'Review needs an active candidate')
                bundle = self._audit_bundle(state, cycle)
                policy = state['mission']['audit_policy']
                require(receipt['bundle_sha256'] == bundle['sha256'], 'AUDIT_STALE', 'Candidate changed since review')
                require((receipt['reviewer_actor'], receipt['reviewer_session']) !=
                        (policy['executor_actor'], policy['executor_session']) and
                        receipt['reviewer_actor'] != policy['executor_actor'],
                        'AUDIT_SELF', 'Executor cannot review their own candidate')
                require(isinstance(receipt['criteria'], dict) and
                        set(receipt['criteria']) == set(cycle['criteria']),
                        'AUDIT_RECEIPT', 'Review must assess every selected criterion')
                evidence = {}
                for cid, assessment in receipt['criteria'].items():
                    require(isinstance(assessment, dict) and set(assessment) ==
                            {'status', 'check_id', 'evidence', 'red_before', 'negative_control'},
                            'AUDIT_RECEIPT', 'Incomplete assessment for ' + cid)
                    require(assessment['status'] in ('pass', 'fail', 'missing', 'skipped', 'timeout',
                                                     'stale', 'inconclusive', 'not-applicable') and
                            assessment['check_id'] == bundle['checks'][cid]['check_id'] and
                            isinstance(assessment['evidence'], list) and assessment['evidence'],
                            'AUDIT_RECEIPT', 'Assessment status, check or evidence invalid for ' + cid)
                    require(assessment['red_before'] in ('pass', 'fail', 'not-applicable') and
                            assessment['negative_control'] in ('pass', 'fail', 'not-applicable'),
                            'AUDIT_RECEIPT', 'Discriminating controls invalid for ' + cid)
                    for name in assessment['evidence']:
                        evidence[name] = file_digest(self.project_file(name))
                require(isinstance(receipt['findings'], list) and all(
                    isinstance(row, dict) and set(row) == {'severity', 'description', 'resolved'} and
                    row['severity'] in ('critical', 'high', 'medium', 'low') and
                    nonempty(row['description']) and type(row['resolved']) is bool
                    for row in receipt['findings']), 'AUDIT_RECEIPT', 'Invalid findings')
                row = {**receipt, 'evidence_sha256': evidence, 'imported_at': now(),
                       'independence_authenticated': False}
                state.setdefault('v86_audits', []).append(row)
                return {'imported': True, 'bundle_sha256': bundle['sha256'],
                        'independence_authenticated': False}

        def review_close(self, state, cycle):
            policy = state['mission'].get('audit_policy')
            if policy is None:
                return
            bundle = self._audit_bundle(state, cycle)
            reviews = [r for r in state.get('v86_audits', []) if r['cycle'] == cycle['id'] and
                       r['bundle_sha256'] == bundle['sha256']]
            require(reviews, 'AUDIT_MISSING', 'Independent review of the current candidate is required')
            review = reviews[-1]
            require(all(file_digest(self.project_file(name)) == value
                        for name, value in review['evidence_sha256'].items()),
                    'AUDIT_STALE', 'Review evidence changed')
            require(not any(f['severity'] in ('critical', 'high') and not f['resolved']
                            for f in review['findings']), 'AUDIT_FINDING', 'Blocking finding remains open')
            for cid in cycle['criteria']:
                assessment = review['criteria'][cid]
                control = policy['criteria'][cid]
                require(assessment['status'] == 'pass', 'AUDIT_CRITERION', 'Criterion ' + cid + ' lacks a passing review')
                require(control['kind'] != 'bug' or assessment['red_before'] == 'pass',
                        'AUDIT_RED', 'Bug criterion ' + cid + ' lacks red-before evidence')
                require(not control['negative_control'] or assessment['negative_control'] == 'pass',
                        'AUDIT_NEGATIVE', 'Criterion ' + cid + ' lacks a passing negative control')

        def audit_preview(self, cycle_id):
            with self.state() as state:
                cycle = self.cycle(state, cycle_id)
                try:
                    self.review_close(state, cycle)
                except Refusal as error:
                    return {'passed': False, 'code': error.code, 'detail': error.detail,
                            'wakes_paused': False}
                return {'passed': True, 'wakes_paused': False}

    return AuditedHarness
