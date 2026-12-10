"""Opt-in, portable wake execution on the existing VeriMission YAML store."""
from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import time
import uuid


EFFECTS = {'pure', 'workspace-reversible', 'external-idempotent', 'external-nonrepeatable'}


def extend(Base, require, digest, now, file_digest, nonempty, Refusal):
    class WakeHarness(Base):
        def normalize_mission(self, mission):
            normalized = super().normalize_mission(mission)
            policy = normalized.get('wake_policy')
            if policy is None:
                return normalized  # Old missions retain the old CLI and gates.
            require(isinstance(policy, dict) and {'domain', 'runners', 'max_wakes'} <= set(policy) and
                    set(policy) <= {'domain', 'runners', 'max_wakes', 'target_sha256'},
                    'WAKE_POLICY', 'Declare domain, runners and max_wakes in the approved mission')
            require(nonempty(policy['domain']) and type(policy['max_wakes']) is int and policy['max_wakes'] > 0,
                    'WAKE_POLICY', 'Domain and positive max_wakes required')
            if 'target_sha256' in policy:
                require(isinstance(policy['target_sha256'], str) and len(policy['target_sha256']) == 64 and
                        all(c in '0123456789abcdef' for c in policy['target_sha256']),
                        'WAKE_POLICY', 'Target SHA-256 must be lowercase hexadecimal')
            runners = policy['runners']
            require(isinstance(runners, list) and runners, 'WAKE_POLICY', 'At least one approved runner is required')
            ids = set()
            for runner in runners:
                require(isinstance(runner, dict) and set(runner) == {'id', 'argv_prefix', 'effect', 'max_seconds', 'file', 'sha256'},
                        'WAKE_POLICY', 'Runner needs exact identity, command prefix, effect, time limit and file digest')
                require(nonempty(runner['id']) and runner['id'] not in ids, 'WAKE_POLICY', 'Runner IDs must be unique')
                ids.add(runner['id'])
                require(isinstance(runner['argv_prefix'], list) and runner['argv_prefix'] and
                        all(nonempty(v) for v in runner['argv_prefix']), 'WAKE_POLICY', 'Runner argv prefix required')
                require(runner['effect'] in EFFECTS and type(runner['max_seconds']) is int and
                        runner['max_seconds'] > 0, 'WAKE_POLICY', 'Runner effect and positive time limit required')
                path = Path(runner['file']).resolve(strict=True)
                require(path.is_file() and not path.is_symlink() and file_digest(path) == runner['sha256'],
                        'WAKE_POLICY', 'Approved runner file digest does not match')
            return normalized

        @staticmethod
        def _wake_policy(state):
            return state['mission'].get('wake_policy')

        def _wake_runner(self, state, runner_id):
            policy = self._wake_policy(state)
            require(policy is not None, 'WAKE_POLICY', 'Adopt wake_policy through init or an authorized mission revision')
            runner = next((r for r in policy['runners'] if r['id'] == runner_id), None)
            require(runner is not None, 'WAKE_RUNNER', 'Runner is not in the approved mission')
            path = Path(runner['file']).resolve(strict=True)
            require(path.is_file() and not path.is_symlink() and file_digest(path) == runner['sha256'],
                    'WAKE_RUNNER', 'Approved runner changed; revise the mission before using it')
            return runner

        def wake_register(self, entry):
            fields = {'id', 'kind', 'runner', 'argv', 'inputs', 'outputs', 'depends_on',
                      'on_failure_of', 'subject', 'priority', 'human_pending', 'fingerprint_inputs'}
            require(isinstance(entry, dict) and set(entry) <= fields and
                    {'id', 'kind', 'runner', 'argv', 'inputs', 'outputs', 'subject'} <= set(entry),
                    'WAKE_UNIT', 'Supply unit identity, kind, approved runner, argv, inputs, outputs and subject')
            require(nonempty(entry['id']) and entry['kind'] in ('primary', 'prerequisite') and
                    isinstance(entry['subject'], dict) and entry['subject'], 'WAKE_UNIT', 'Invalid unit identity, kind or subject')
            require(type(entry.get('priority', 1)) is int and entry.get('priority', 1) >= 0 and
                    type(entry.get('human_pending', False)) is bool, 'WAKE_UNIT', 'Invalid priority or human pending flag')
            require(isinstance(entry['argv'], list) and all(nonempty(v) for v in entry['argv']) and
                    isinstance(entry['inputs'], list) and entry['inputs'] and
                    isinstance(entry['outputs'], list) and all(nonempty(v) for v in entry['outputs']),
                    'WAKE_UNIT', 'argv, input files and output files must be declared')
            require(len(set(entry['inputs'])) == len(entry['inputs']) and len(set(entry['outputs'])) == len(entry['outputs']),
                    'WAKE_UNIT', 'Duplicate input or output path')
            fingerprint_inputs = entry.get('fingerprint_inputs', entry['inputs'])
            require(isinstance(fingerprint_inputs, list) and fingerprint_inputs and
                    len(set(fingerprint_inputs)) == len(fingerprint_inputs) and
                    set(fingerprint_inputs) <= set(entry['inputs']), 'WAKE_UNIT',
                    'Fingerprint inputs must be a nonempty subset of declared inputs')
            inputs = {name: file_digest(self.project_file(name)) for name in entry['inputs']}
            for name in entry['outputs']:
                self.project_file(name, exists=False)
            with self.state(write=True) as state:
                self.contract_valid(state)
                runner = self._wake_runner(state, entry['runner'])
                require(entry['argv'][:len(runner['argv_prefix'])] == runner['argv_prefix'],
                        'WAKE_RUNNER', 'Action does not use the approved command prefix')
                require(entry['subject'].get('domain') == state['mission']['wake_policy']['domain'],
                        'WAKE_UNIT', 'Unit is outside the approved domain')
                target_sha = state['mission']['wake_policy'].get('target_sha256')
                require(target_sha is None or entry['subject'].get('target_sha256') == target_sha,
                        'WAKE_UNIT', 'Unit target differs from the approved target')
                units = state.setdefault('wake_units', {})
                require(entry['id'] not in units, 'WAKE_UNIT', 'Unit ID already exists')
                deps = entry.get('depends_on', [])
                require(isinstance(deps, list) and len(set(deps)) == len(deps) and
                        all(nonempty(v) and v in units for v in deps), 'WAKE_UNIT', 'Dependencies must be existing units')
                trigger = entry.get('on_failure_of')
                require(trigger is None or (entry['kind'] == 'prerequisite' and trigger in units),
                        'WAKE_UNIT', 'Failure trigger must name an existing primary or prerequisite')
                normalized_argv = ['<OUTPUT>' if value in entry['outputs'] else value
                                   for value in entry['argv']]
                fingerprint = digest({'runner': entry['runner'], 'argv': normalized_argv,
                                      'subject': entry['subject'],
                                      'inputs': {name: inputs[name] for name in fingerprint_inputs}})
                require(not any(u.get('fingerprint') == fingerprint for u in units.values()),
                        'WAKE_BLIND_RETRY', 'Repeated action requires a distinct method, unit or input')
                units[entry['id']] = {**entry, 'depends_on': deps, 'priority': entry.get('priority', 1),
                                      'human_pending': entry.get('human_pending', False),
                                      'status': 'open', 'mission_hash': state['mission_hash'],
                                      'input_sha256': inputs, 'fingerprint': fingerprint,
                                      'registered_at': now(), 'attempts': []}
                return {'registered': entry['id'], 'fingerprint': fingerprint, 'authorized_by': state['mission_hash']}

        def _wake_candidates(self, state):
            units = state.get('wake_units', {})
            ready, blocked = [], []
            input_digests = {}
            for unit in units.values():
                if unit['status'] != 'open':
                    continue
                issues = []
                if unit['mission_hash'] != state['mission_hash']:
                    issues.append('historical_mission')
                if unit.get('human_pending'):
                    issues.append('human_decision_for_this_unit')
                for dep in unit['depends_on']:
                    if units.get(dep, {}).get('status') != 'observed':
                        issues.append('dependency:' + dep)
                for name, expected in unit['input_sha256'].items():
                    try:
                        if name not in input_digests:
                            input_digests[name] = file_digest(self.project_file(name))
                        if input_digests[name] != expected:
                            issues.append('stale_input:' + name)
                    except (OSError, Refusal):
                        issues.append('missing_input:' + name)
                trigger = unit.get('on_failure_of')
                if trigger and units.get(trigger, {}).get('status') != 'failed':
                    issues.append('failure_trigger:' + trigger)
                (blocked if issues else ready).append({'unit': unit, 'blockers': issues})
            ready.sort(key=lambda row: (0 if row['unit']['kind'] == 'primary' else 1,
                                        row['unit']['priority'], row['unit']['id']))
            return ready, blocked

        def wake_plan(self):
            with self.state() as state:
                require(self._wake_policy(state) is not None, 'WAKE_POLICY', 'Wake policy was not adopted')
                ready, blocked = self._wake_candidates(state)
                return {'selected': ready[0]['unit']['id'] if ready else None,
                        'ready': [row['unit']['id'] for row in ready],
                        'blocked': [{'id': row['unit']['id'], 'reasons': row['blockers']} for row in blocked],
                        'pending_human_is_global_wait': False, 'state_revision': state['revision'],
                        'executed': False}

        def wake_execute(self):
            with self.state(write=True) as state:
                self.contract_valid(state)
                policy = self._wake_policy(state)
                require(policy is not None, 'WAKE_POLICY', 'Wake policy was not adopted')
                runs = state.setdefault('wake_runs', [])
                require(len(runs) < policy['max_wakes'], 'WAKE_BUDGET', 'Approved wake budget exhausted')
                ready, _ = self._wake_candidates(state)
                require(ready, 'WAKE_NO_ACTION', 'No registered, authorized action is ready; register a concrete prerequisite')
                unit = ready[0]['unit']
                runner = self._wake_runner(state, unit['runner'])
                current_inputs = {name: file_digest(self.project_file(name)) for name in unit['inputs']}
                require(current_inputs == unit['input_sha256'], 'WAKE_STALE', 'Input changed; register a fresh action')
                run_id = str(uuid.uuid4())
                record = {'id': run_id, 'unit': unit['id'], 'at': now(), 'status': 'pending',
                          'kind': unit['kind'], 'effect': runner['effect'], 'argv_sha256': digest(unit['argv']),
                          'inputs': current_inputs, 'mission_hash': state['mission_hash']}
                runs.append(record)
                unit['status'] = 'pending'
                unit['attempts'].append(run_id)
                argv, timeout = list(unit['argv']), runner['max_seconds']
                output_names = list(unit['outputs'])
                before_outputs = {name: (file_digest(self.project_file(name)) if self.project_file(name, exists=False).is_file() else None)
                                  for name in output_names}
                record['before_outputs'] = before_outputs
            started = time.monotonic()
            try:
                outcome = subprocess.run(argv, cwd=self.root, shell=False, capture_output=True, timeout=timeout)
                code = outcome.returncode
                output_sha = hashlib.sha256(outcome.stdout + b'\x00' + outcome.stderr).hexdigest()
                output_size = len(outcome.stdout) + len(outcome.stderr)
                failure = None if code == 0 else 'command_exit'
            except subprocess.TimeoutExpired:
                code, output_sha, output_size, failure = None, None, 0, 'backend_timeout'
            except OSError:
                code, output_sha, output_size, failure = None, None, 0, 'launch_failed'
            try:
                after_outputs = {name: (file_digest(self.project_file(name)) if self.project_file(name, exists=False).is_file() else None)
                                 for name in output_names}
                inputs_unchanged = all(file_digest(self.project_file(name)) == value for name, value in current_inputs.items())
            except (OSError, Refusal):
                after_outputs, inputs_unchanged = {}, False
            fresh_output = output_size > 0 or any(after_outputs.get(name) and after_outputs.get(name) != old
                                                 for name, old in before_outputs.items())
            if failure == 'backend_timeout' or not inputs_unchanged:
                status = 'unknown'
                failure = failure or 'input_changed_during_run'
            elif failure or not fresh_output or any(after_outputs.get(name) is None for name in output_names):
                status = 'failed'
                failure = failure or 'missing_fresh_evidence'
            else:
                status = 'observed'  # Execution observed, never semantic verification.
            with self.state(write=True) as state:
                run = next(row for row in state['wake_runs'] if row['id'] == run_id)
                unit = state['wake_units'][run['unit']]
                require(run['status'] == 'pending' and unit['status'] == 'pending',
                        'WAKE_CONFLICT', 'Run was reconciled concurrently; inspect the result')
                run.update(status=status, completed_at=now(), seconds=time.monotonic() - started,
                           exit_code=code, output_sha256=output_sha, output_bytes=output_size,
                           outputs=after_outputs, failure=failure, semantic_truth_verified=False)
                unit['status'] = status
                next_ready, _ = self._wake_candidates(state)
                return {'run': run, 'next': next_ready[0]['unit']['id'] if next_ready else None}

        def wake_reconcile(self, entry):
            require(isinstance(entry, dict) and set(entry) == {'run', 'status', 'evidence', 'reason'} and
                    entry['status'] in ('observed', 'failed') and nonempty(entry['reason']),
                    'WAKE_RECONCILE', 'Supply run, observed or failed status, evidence and reason')
            proof = file_digest(self.project_file(entry['evidence']))
            with self.state(write=True) as state:
                run = next((row for row in state.get('wake_runs', []) if row['id'] == entry['run']), None)
                require(run and run['status'] in ('pending', 'unknown'), 'WAKE_RECONCILE', 'Only uncertain runs can be reconciled')
                unit = state['wake_units'][run['unit']]
                if entry['status'] == 'observed':
                    require(entry['evidence'] in unit['outputs'], 'WAKE_RECONCILE',
                            'Observed reconciliation must cite a declared output')
                    require(all(file_digest(self.project_file(name)) == value
                                for name, value in run['inputs'].items()),
                            'WAKE_STALE', 'Run inputs changed')
                    outputs = {name: file_digest(self.project_file(name)) for name in unit['outputs']}
                    require(any(value != run.get('before_outputs', {}).get(name)
                                for name, value in outputs.items()), 'WAKE_RECONCILE',
                            'Observed reconciliation needs a fresh output')
                    run['outputs'] = outputs
                run.update(status=entry['status'], reconciliation={**entry, 'evidence_sha256': proof, 'at': now()},
                           semantic_truth_verified=False)
                unit['status'] = entry['status']
                return {'reconciled': run['id'], 'status': run['status'], 'verification_granted': False}

        def wake_status(self):
            with self.state() as state:
                return {'units': list(state.get('wake_units', {}).values()), 'runs': state.get('wake_runs', []),
                        'budget': self._wake_policy(state)['max_wakes'] if self._wake_policy(state) else None,
                        'state_revision': state['revision']}

    return WakeHarness
