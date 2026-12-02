"""Archival invariants through the public runner and disposable local Git repos."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from runner import Marathon
from ownership import OwnershipError


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = self.root / 'repo'
        self.git('init', '-q', '-b', 'main', str(self.repo), cwd=self.root)
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        (self.repo / 'file').write_text('base')
        self.git('add', 'file')
        self.git('-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'fixture')
        self.commit = self.git('rev-parse', 'HEAD')
        self.path = self.root / 'registry.json'
        self.marathon = Marathon(self.path)
        self.request = dict(schemaVersion=1, dispatchId='run:139',
                            owner=dict(chatId='orchestrator', hostId='local'),
                            checkout=str(self.repo), branch='main', phase='implementation',
                            pendingAction='dispatch', resources=['checkout:' + str(self.repo)],
                            cursor='initial', authorizationRef='user://test-scope')
        self.creations = []
        self.attached = self.marathon.dispatch(self.request, self.create)
        record = self.attached['worker']
        self.saved = dict(self.request, owner=record['owner'], cursor=record['cursor'],
                          **self.attached['credentials'])

    def git(self, *args, cwd=None):
        return subprocess.check_output(['git', '-C', str(cwd or self.repo), *args],
                                       stderr=subprocess.PIPE, text=True).strip()

    def create(self, prompt):
        self.creations.append('worker')
        return dict(chatId='worker', hostId='local', cursor='finished-cursor')

    def completed(self):
        self.marathon.resume(dict(self.saved, phase='complete', pendingAction='none'))
        self.marathon.registry.operate('release', self.saved)
        return dict(self.saved, reviewer=self.request['owner'],
                    archiveAuthorizationRef='user://marathon-invocation', completion=dict(
                        issueState='closed', issueStateReason='completed', issueRef='fixture://issue/139',
                        workerState='finished', pendingAction=None, workerRef='fixture://finished',
                        releaseRef='fixture://released', testsRef='fixture://tests-passed',
                        reviewRef='fixture://reviews-approved', integrations=[dict(
                            workerCheckout=str(self.repo), checkout=str(self.repo),
                            commit=self.commit, tip=self.commit)]))

    def blocked_unchanged(self, error, request):
        before = self.path.read_bytes()
        with self.assertRaises(OwnershipError) as caught:
            self.marathon.archive(request)
        self.assertEqual(caught.exception.result['error'], error)
        self.assertEqual(self.path.read_bytes(), before)

    def test_archive_preserves_claims_snapshot_and_blocks_duplicate_after_restart(self):
        request = self.completed()
        other = dict(self.request, owner=dict(chatId='another-worker', hostId='local'),
                     resources=['output:' + str(self.root / 'other')])
        self.marathon.registry.operate('claim', other)
        before = json.loads(self.path.read_text())
        result = self.marathon.archive(request)
        after = json.loads(self.path.read_text())
        self.assertEqual(after['claims'], before['claims'])
        self.assertEqual(after['generation'], before['generation'])
        self.assertNotIn('run:139', after['dispatches'])
        raw = Path(result['archive']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), result['sha256'])
        self.assertEqual(json.loads(raw)['registryBefore'], before)
        self.assertEqual(json.loads(raw)['completion'], request['completion'])
        self.assertEqual(os.stat(result['archive']).st_mode & 0o777, 0o600)
        self.assertEqual(self.marathon.archive(request)['archive'], result['archive'])
        shutil.rmtree(self.repo)
        restarted = Marathon(self.path)
        self.assertEqual(restarted.dispatch(self.request, self.create)['status'], 'archived_worker')
        self.assertEqual(self.creations, ['worker'])

    def test_live_claims_and_nonterminal_workers_cannot_be_archived(self):
        request = self.completed()
        # A resumed/deferred worker owns resources again; no implicit release.
        reassigned = self.marathon.reassign(dict(self.saved, phase='deferred', pendingAction='approval'))
        request.update(reassigned['credentials'])
        self.blocked_unchanged('explicit_release_required', request)
        self.marathon.registry.operate('release', dict(self.saved, **reassigned['credentials']))
        self.blocked_unchanged('incomplete_dispatch', request)

    def test_incomplete_stale_and_missing_evidence_are_rejected(self):
        request = self.completed()
        for field, value in [('issueState', 'open'), ('issueStateReason', 'not_planned'),
                             ('workerState', 'idle'), ('pendingAction', 'approve push')]:
            with self.subTest(field=field):
                bad = copy.deepcopy(request)
                bad['completion'][field] = value
                self.blocked_unchanged('incomplete_dispatch', bad)
        for field in ['issueRef', 'workerRef', 'releaseRef', 'testsRef', 'reviewRef']:
            with self.subTest(field=field):
                bad = copy.deepcopy(request)
                del bad['completion'][field]
                self.blocked_unchanged('invalid_input', bad)
        self.blocked_unchanged('worker_state_disagreement', dict(request, cursor='stale'))
        self.blocked_unchanged('worker_state_disagreement', dict(request, token='stale'))

    def test_unintegrated_commit_changed_tip_and_dirty_integration_are_rejected(self):
        request = self.completed()
        self.git('checkout', '-qb', 'unintegrated')
        (self.repo / 'file').write_text('worker change')
        self.git('-c', 'core.hooksPath=/dev/null', 'commit', '-qam', 'worker change')
        unintegrated = self.git('rev-parse', 'HEAD')
        self.blocked_unchanged('integration_not_verified', request)
        self.git('checkout', '-q', 'main')
        bad = copy.deepcopy(request)
        bad['completion']['integrations'][0]['commit'] = unintegrated
        self.blocked_unchanged('commit_not_integrated', bad)
        (self.repo / 'file').write_text('uncommitted')
        self.blocked_unchanged('integration_not_verified', request)

    def test_every_assigned_checkout_requires_integration_evidence(self):
        request = self.completed()
        bad = copy.deepcopy(request)
        bad['completion']['integrations'][0]['workerCheckout'] = str(self.root / 'unrelated')
        self.blocked_unchanged('integration_evidence_required', bad)

    def test_snapshot_failure_keeps_active_record(self):
        request = self.completed()
        before = self.path.read_bytes()
        with patch('runner.os.replace', side_effect=OSError('snapshot failure')):
            with self.assertRaises(OSError):
                self.marathon.archive(request)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.marathon.dispatch(self.request, self.create)['status'], 'existing_worker')
        self.assertEqual(self.creations, ['worker'])

    def test_registry_failure_preserves_snapshot_and_requires_reconciliation(self):
        request = self.completed()
        before = self.path.read_bytes()
        replace = os.replace
        def fail_registry(source, destination):
            if Path(destination) == self.path:
                raise OSError('registry publication interrupted')
            return replace(source, destination)
        with patch('runner.os.replace', side_effect=fail_registry):
            with self.assertRaises(OSError):
                self.marathon.archive(request)
        self.assertEqual(self.path.read_bytes(), before)
        archives = list(self.path.with_name(self.path.name + '.archives').glob('*.json'))
        self.assertEqual(len(archives), 1)
        self.blocked_unchanged('interrupted_write', request)
        self.marathon.registry.operate('reconcile', dict(
            self.saved, expected=[], recoverInterrupted=True, reviewer=self.request['owner'],
            expectedFingerprint=hashlib.sha256(before).hexdigest(), evidence=[str(archives[0])]))
        result = self.marathon.archive(request)
        self.assertEqual(result['archive'], str(archives[0]))

    def test_legacy_manual_archive_marker_prevents_redispatch(self):
        self.completed()
        with self.marathon.registry.locked() as (state, _):
            record = state['dispatches'].pop('run:139')
            state['archivedDispatches'] = {'run:139': dict(record=record, neverRedispatch=True,
                                                         archive=str(self.root / 'manual.json'))}
            self.marathon.registry.write(state)
        self.assertEqual(self.marathon.dispatch(self.request, self.create)['status'], 'archived_worker')
        self.assertEqual(self.creations, ['worker'])

    def test_cli_archive_is_idempotent(self):
        request = self.completed()
        command = [sys.executable, str(Path(__file__).resolve().parents[1] / 'scripts/runner.py'),
                   '--registry', str(self.path), 'archive']
        first = subprocess.run(command, input=json.dumps(request), capture_output=True, text=True)
        second = subprocess.run(command, input=json.dumps(request), capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertEqual(json.loads(first.stdout)['archive'], json.loads(second.stdout)['archive'])

    def test_archive_frees_full_registry_capacity_without_losing_dispatch_history(self):
        request = self.completed()
        with self.marathon.registry.locked() as (state, _):
            for number in range(127):
                state['dispatches']['older:' + str(number)] = copy.deepcopy(state['dispatches']['run:139'])
            self.marathon.registry.write(state)
        next_request = dict(self.request, dispatchId='run:140')
        with self.assertRaises(OwnershipError):
            self.marathon.prepare(next_request)
        self.assertEqual(len(json.loads(self.path.read_text())['dispatches']), 128)
        self.marathon.archive(request)
        self.assertEqual(self.marathon.prepare(next_request)['status'], 'prepared')
        state = json.loads(self.path.read_text())
        self.assertEqual(len(state['dispatches']), 128)
        self.assertIn('run:139', state['archivedDispatches'])
        self.assertEqual(self.marathon.dispatch(self.request, self.create)['status'], 'archived_worker')
        self.assertEqual(self.creations, ['worker'])


if __name__ == '__main__':
    unittest.main()
