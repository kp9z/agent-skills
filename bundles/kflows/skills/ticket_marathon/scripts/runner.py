#!/usr/bin/env python3
"""Marathon dispatch/resume boundary. Effects are supplied by the chat-tool caller."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'harness_improver/scripts'))
from ownership import (LIMIT, VERSION, OwnershipError, Registry, default_registry, fail,
                       identity, request, string)


class Marathon:
    def __init__(self, registry=None):
        self.registry = Registry(registry)

    def result(self, record, status):
        return dict(status=status, schemaVersion=VERSION, worker=record,
                    credentials=dict(token=record['token'], generation=record['generation']))

    def record(self, state, data):
        key = string(data.get('dispatchId'), 128)
        if key in state.get('archivedDispatches', {}):
            fail('archived_dispatch', dispatchId=key)
        if key not in state['dispatches']:
            fail('unknown_dispatch')
        return state['dispatches'][key]

    def prepare(self, data):
        key = string(data.get('dispatchId'), 128)
        with self.registry.locked() as (state, _):
            if key in state.get('archivedDispatches', {}):
                return dict(status='archived_worker', dispatchId=key,
                            archive=state['archivedDispatches'][key]['archive'])
            req = request(data)
            authorization = string(data.get('authorizationRef'))
            cursor = string(data.get('cursor'))
            if key in state['dispatches']:
                record = state['dispatches'][key]
                if record['assignment'] != req or record['authorizationRef'] != authorization:
                    fail('dispatch_disagreement')
                return self.result(record, 'existing_worker' if record['status'] == 'attached' else 'pending_dispatch')
            if len(state['dispatches']) >= 128:
                fail('registry_full')
            claim = self.registry.claim(state, req)
            if any(item['token'] == claim['token'] for item in state['dispatches'].values()):
                fail('claim_already_dispatched')
            record = dict(status='prepared', owner=req['owner'], token=claim['token'], generation=claim['generation'],
                          resources=req['resources'], cursor=cursor, authorizationRef=authorization,
                          phase=req['phase'], pendingAction=req['pendingAction'], assignment=req)
            state['dispatches'][key] = record
            self.registry.write(state)
            return self.result(record, 'prepared')

    def attach(self, data):
        req = request(data)
        worker = identity(data.get('worker'))
        cursor = string(data.get('workerCursor'))
        if worker['hostId'] != req['owner']['hostId']:
            fail('host_mismatch')
        with self.registry.locked() as (state, _):
            record = self.record(state, data)
            if record['status'] != 'prepared' or record['assignment'] != req:
                fail('dispatch_disagreement')
            claim = self.registry.find(state, data, req)
            state['claims'].remove(claim)
            new_claim = self.registry.claim(state, dict(req, owner=worker, pendingAction='worker execution'))
            record.update(status='attached', owner=worker, cursor=cursor, token=new_claim['token'],
                          generation=new_claim['generation'], pendingAction='worker execution')
            self.registry.write(state)
            return self.result(record, 'attached')

    def dispatch(self, data, create_worker):
        prepared = self.prepare(data)
        if prepared['status'] != 'prepared':
            return prepared
        # Intent is durable before the external call. Exceptions/unknown delivery retain it.
        # Resume a pending dispatch by attaching its observed chat; never call create again.
        worker = create_worker(dict(data, ownership=prepared, routineTestingAuthorization=data['authorizationRef']))
        return self.attach(dict(data, **prepared['credentials'], worker=identity({key: worker[key] for key in ('chatId', 'hostId')}),
                                workerCursor=worker['cursor']))

    def resume(self, data, effect=None):
        req = request(data)
        with self.registry.locked() as (state, _):
            record = self.record(state, data)
            if record['status'] != 'attached' or any(record[key] != data.get(key) for key in ('token', 'generation')) or record['owner'] != req['owner']:
                fail('stale_worker')
            if not set(req['resources']) <= set(record['resources']):
                fail('unassigned_resource')
            claim = self.registry.find(state, data, req)
            if data.get('cursor') != record['cursor']:
                fail('stale_cursor', cursor=record['cursor'])
            if data.get('authorizationRef') != record['authorizationRef']:
                fail('authorization_disagreement')
            if 'nextCursor' in data:
                record['cursor'] = string(data['nextCursor'])
            record.update(phase=req['phase'], pendingAction=req['pendingAction'])
            claim.update(phase=req['phase'], pendingAction=req['pendingAction'])
            self.registry.write(state)
            permit = dict(self.result(record, 'resumable'), cursor=record['cursor'],
                          authorizationRef=record['authorizationRef'], resources=req['resources'])
            # The public in-process boundary holds the lock across the supplied effect,
            # so a participating handoff cannot race this operation. CLI permits require
            # the worker to recheck immediately before each operation (cooperative limit).
            if effect is not None:
                effect(permit)
            return permit

    def reassign(self, data):
        req = request(data)
        with self.registry.locked() as (state, _):
            record = self.record(state, data)
            if record['status'] != 'attached' or record['owner'] != req['owner'] or any(record[key] != data.get(key) for key in ('token', 'generation')):
                fail('stale_worker')
            if data.get('cursor') != record['cursor'] or data.get('authorizationRef') != record['authorizationRef']:
                fail('worker_state_disagreement')
            if any(claim['token'] == record['token'] for claim in state['claims']):
                fail('explicit_release_required')
            claim = self.registry.claim(state, req)
            record.update(token=claim['token'], generation=claim['generation'], resources=req['resources'],
                          phase=req['phase'], pendingAction=req['pendingAction'])
            self.registry.write(state)
            return self.result(record, 'reassigned')

    def archive(self, data):
        """Archive a reviewed completed dispatch; never release resources implicitly."""
        if type(data.get('schemaVersion')) is not int or data['schemaVersion'] != VERSION:
            fail('unsupported_schema')
        key = string(data.get('dispatchId'), 128)
        reviewer = identity(data.get('reviewer'))
        authorization = string(data.get('archiveAuthorizationRef'))
        with self.registry.locked() as (state, digest):
            if key in state.get('archivedDispatches', {}):
                return dict(status='archived_worker', dispatchId=key,
                            archive=state['archivedDispatches'][key]['archive'])
            record = self.record(state, data)
            if (record['status'] != 'attached' or record['owner'] != identity(data.get('owner'))
                    or any(record[k] != data.get(k) for k in ('token', 'generation', 'cursor', 'authorizationRef'))):
                fail('worker_state_disagreement')
            if reviewer['hostId'] != record['owner']['hostId']:
                fail('host_mismatch')
            if any(c['token'] == record['token'] or c['owner'] == record['owner'] for c in state['claims']):
                fail('explicit_release_required')
            if record['phase'] != 'complete' or record['pendingAction'] != 'none':
                fail('incomplete_dispatch')
            completion = data.get('completion')
            if (not isinstance(completion, dict) or completion.get('issueState') != 'closed'
                    or completion.get('issueStateReason') != 'completed'
                    or completion.get('workerState') != 'finished'
                    or 'pendingAction' not in completion or completion['pendingAction'] is not None):
                fail('incomplete_dispatch')
            for field in ('issueRef', 'workerRef', 'releaseRef', 'testsRef', 'reviewRef'):
                string(completion.get(field))
            integrations = completion.get('integrations')
            if not isinstance(integrations, list) or not 1 <= len(integrations) <= 16:
                fail('integration_evidence_required')
            required = {r.removeprefix('checkout:') for r in record['resources'] if r.startswith('checkout:')}
            supplied = set()
            for integration in integrations:
                source = string(integration['workerCheckout'])
                if source in supplied:
                    fail('integration_evidence_required')
                supplied.add(source)
                self.verify_integration(integration)
            if supplied != required:
                fail('integration_evidence_required')
            # References attest live issue closure, worker completion and reviews. This
            # local helper verifies ancestry, not remote services or test receipt bodies.
            payload = dict(schemaVersion=VERSION, dispatchId=key, reviewer=reviewer,
                           authorizationRef=authorization, beforeFingerprint=digest,
                           registryBefore=state, completion=completion)
            raw = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
            checksum = hashlib.sha256(raw).hexdigest()
            folder = self.registry.path.with_name(self.registry.path.name + '.archives')
            folder.mkdir(mode=0o700, exist_ok=True)
            destination = folder / (checksum + '.json')
            if destination.exists():
                if destination.read_bytes() != raw:
                    fail('archive_disagreement')
            else:
                # Publish the fsynced recovery snapshot before the registry pointer.
                with tempfile.NamedTemporaryFile(dir=folder, prefix='.pending-', delete=False) as handle:
                    handle.write(raw)
                    handle.flush()
                    os.fsync(handle.fileno())
                    temporary = handle.name
                os.replace(temporary, destination)
                fd = os.open(folder, os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
                self.registry.sync_directory()
            state.setdefault('archivedDispatches', {})[key] = dict(
                archive=str(destination), sha256=checksum, owner=record['owner'], neverRedispatch=True)
            del state['dispatches'][key]
            self.registry.write(state)
            return dict(status='archived_worker', dispatchId=key, archive=str(destination),
                        sha256=checksum, remainingDispatches=len(state['dispatches']))

    @staticmethod
    def verify_integration(integration):
        checkout = Path(string(integration['checkout']))
        if not checkout.is_absolute():
            fail('invalid_checkout')
        commit, tip = (string(integration[k]) for k in ('commit', 'tip'))
        if any(not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', ref) for ref in (commit, tip)):
            fail('exact_commit_required')
        def git(*args):
            return subprocess.run(['git', '-C', str(checkout), *args], capture_output=True, text=True,
                                  env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
        head, clean = git('rev-parse', 'HEAD'), git('status', '--porcelain')
        if head.returncode or clean.returncode or head.stdout.strip() != tip or clean.stdout:
            fail('integration_not_verified')
        if git('merge-base', '--is-ancestor', commit, tip).returncode:
            fail('commit_not_integrated')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', type=Path, default=default_registry())
    parser.add_argument('operation', choices=['prepare', 'attach', 'resume', 'reassign', 'archive'])
    args = parser.parse_args()
    data = json.loads(sys.stdin.read(LIMIT + 1))
    result = getattr(Marathon(args.registry), args.operation)(data)
    result['registry'] = str(Registry(args.registry).path)
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except OwnershipError as error:
        print(json.dumps(error.result))
        sys.exit(2)
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps(dict(status='blocked', error='io_or_invalid_json', recovery='retain dispatch identity and reconcile; never repeat unknown chat creation')))
        sys.exit(2)
