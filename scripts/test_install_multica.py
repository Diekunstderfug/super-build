"""Offline tests for scripts/install_multica.py against a stateful 0.13.0 fake CLI."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

import install_multica
from catalog import SKILLS, SQUADS

ROOT = Path(__file__).resolve().parents[1]

FAKE = r'''#!/usr/bin/env python3
import json, os, pathlib, sys
p = pathlib.Path(os.environ['FAKE_DB'])
d = json.loads(p.read_text()) if p.exists() else {
    'skills': [], 'agents': [], 'squads': [],
    'runtimes': [
        {'id': 'runtime-1', 'name': 'Local', 'daemon_id': 'daemon-1'},
        {'id': 'runtime-2', 'name': 'Remote', 'daemon_id': 'daemon-2'},
    ],
    'writes': 0,
}
a = sys.argv[1:]
if a == ['version']:
    print(os.getenv('FAKE_VERSION', 'multica 0.13.0'))
    sys.exit(0)
if a[:1] == ['--profile']:
    a = a[2:]
if a[:2] == ['config', 'show']:
    print(json.dumps({'workspace_id': os.getenv('FAKE_DEFAULT_WS', 'workspace-1')}))
    sys.exit(0)
if a[:1] == ['--workspace-id']:
    a = a[2:]
if a[:2] == ['daemon', 'status']:
    print(json.dumps({'running': True, 'daemon_id': os.getenv('FAKE_DAEMON_ID', 'daemon-1')}))
    sys.exit(0)

def val(flag, default=None):
    return a[a.index(flag) + 1] if flag in a else default

def next_id(kind):
    n = sum(1 for x in d[kind] if x['id'].startswith(kind[:-1] + '-')) + 1
    while any(x['id'] == f'{kind[:-1]}-{n}' for x in d[kind]):
        n += 1
    return f'{kind[:-1]}-{n}'

def check_base_rev(skill):
    br = val('--base-revision')
    if br is None:
        return
    if int(br) != int(skill.get('revision', 1)):
        sys.stderr.write(f'revision conflict: expected {br}, actual {skill.get("revision")}\n')
        sys.exit(12)

def maybe_bump(skill, op):
    target = os.getenv('CONCURRENT_BUMP_ON_OP')
    marker = os.getenv('CONCURRENT_BUMP_MARKER')
    if target == f'{skill["name"]}:{op}' and marker and not pathlib.Path(marker).exists():
        pathlib.Path(marker).write_text('1')
        skill['revision'] = int(skill.get('revision', 1)) + 1
        skill['description'] = 'mid-sync concurrent edit'
        p.write_text(json.dumps(d))

write_cmds = {
    ('skill', 'create'), ('skill', 'update'), ('skill', 'files'),
    ('agent', 'create'), ('agent', 'update'), ('agent', 'skills'),
    ('runtime', 'concurrency'),
    ('squad', 'create'), ('squad', 'update'), ('squad', 'member'),
}
is_write = tuple(a[:2]) in write_cmds and a[:3] not in (['agent', 'skills', 'list'], ['squad', 'member', 'list'])
if is_write:
    d['writes'] += 1
    if os.getenv('FAIL_WRITE_AT') == str(d['writes']):
        p.write_text(json.dumps(d))
        sys.stderr.write('simulated write failure\n')
        sys.exit(7)

if os.getenv('FAKE_READ_LOG') and not is_write:
    rp = pathlib.Path(os.environ['FAKE_READ_LOG'])
    rl = json.loads(rp.read_text()) if rp.exists() else {'reads': 0, 'read_calls': {}, 'read_fail_count': 0}
    rl['reads'] += 1
    key = ' '.join(a[:3] if a[:3] in (['agent', 'skills', 'list'], ['squad', 'member', 'list']) else a[:2])
    rl['read_calls'][key] = rl['read_calls'].get(key, 0) + 1
    fail_cmd = os.getenv('FAIL_READ_CMD')
    if fail_cmd and key == fail_cmd and rl['read_fail_count'] < int(os.getenv('FAIL_READ_TIMES', '0')):
        rl['read_fail_count'] += 1
        rp.write_text(json.dumps(rl))
        sys.stderr.write('transient read failure\n')
        sys.exit(2)
    rp.write_text(json.dumps(rl))

if a[:2] == ['runtime', 'list']:
    out = d['runtimes']
elif a[:2] == ['runtime', 'concurrency']:
    rt = next(r for r in d['runtimes'] if r['id'] == a[2])
    if a[3] == 'none':
        rt.pop('max_concurrent_tasks', None)
    else:
        rt['max_concurrent_tasks'] = int(a[3])
    out = rt
elif a[:2] == ['skill', 'list']:
    out = [{k: v for k, v in s.items() if k not in ('content', 'files')} for s in d['skills']]
elif a[:2] == ['skill', 'get']:
    s = next(x for x in d['skills'] if x['id'] == a[2])
    out = dict(s) if '--with-content' in a else {k: v for k, v in s.items() if k not in ('content', 'files')}
elif a[:2] == ['skill', 'create']:
    content = pathlib.Path(val('--content-file')).read_text(encoding='utf-8')
    s = {'id': next_id('skills'), 'name': val('--name'), 'description': val('--description'), 'content': content, 'revision': 1, 'files': []}
    d['skills'].append(s)
    out = s
elif a[:2] == ['skill', 'update']:
    s = next(x for x in d['skills'] if x['id'] == a[2])
    maybe_bump(s, 'update')
    check_base_rev(s)
    s['description'] = val('--description')
    s['content'] = pathlib.Path(val('--content-file')).read_text(encoding='utf-8')
    s['revision'] = int(s.get('revision', 1)) + 1
    out = s
elif a[:3] == ['skill', 'files', 'upsert']:
    s = next(x for x in d['skills'] if x['id'] == a[3])
    maybe_bump(s, 'upsert')
    check_base_rev(s)
    rel = val('--path')
    content = pathlib.Path(val('--content-file')).read_text(encoding='utf-8')
    existing = next((f for f in s['files'] if f['path'] == rel), None)
    if existing:
        existing['content'] = content
        fobj = existing
    else:
        fobj = {'id': f'file-{len(s["files"]) + 1}', 'skill_id': s['id'], 'path': rel, 'content': content}
        s['files'].append(fobj)
    s['revision'] = int(s.get('revision', 1)) + 1
    out = {**fobj, 'revision': s['revision']}
elif a[:3] == ['skill', 'files', 'delete']:
    s = next(x for x in d['skills'] if x['id'] == a[3])
    check_base_rev(s)
    s['files'] = [f for f in s['files'] if f['id'] != a[4]]
    s['revision'] = int(s.get('revision', 1)) + 1
    p.write_text(json.dumps(d))
    print('deleted')
    sys.exit(0)
elif a[:2] == ['agent', 'list']:
    out = d['agents']
elif a[:2] == ['agent', 'get']:
    out = next(x for x in d['agents'] if x['id'] == a[2])
elif a[:2] == ['agent', 'create']:
    ag = {
        'id': next_id('agents'), 'name': val('--name'), 'runtime_id': val('--runtime-id'),
        'description': val('--description'), 'instructions': val('--instructions'),
        'skills': [], 'permission_mode': 'private', 'invocation_targets': [],
    }
    if '--public-to-workspace' in a:
        ag['permission_mode'] = 'public_to'
        ag['invocation_targets'] = [{'target_type': 'workspace'}]
    if val('--model'):
        ag['model'] = val('--model')
    if val('--thinking-level'):
        ag['thinking_level'] = val('--thinking-level')
    if val('--max-concurrent-tasks'):
        ag['max_concurrent_tasks'] = int(val('--max-concurrent-tasks'))
    d['agents'].append(ag)
    out = ag
elif a[:2] == ['agent', 'update']:
    ag = next(x for x in d['agents'] if x['id'] == a[2])
    for field in ('name', 'runtime_id', 'description', 'instructions'):
        flag = '--' + field.replace('_', '-')
        if flag in a:
            ag[field] = val(flag)
    if '--public-to-workspace' in a:
        ag['permission_mode'] = 'public_to'
        ag['invocation_targets'] = [{'target_type': 'workspace'}]
    if val('--model'):
        ag['model'] = val('--model')
    if val('--thinking-level'):
        ag['thinking_level'] = val('--thinking-level')
    if val('--max-concurrent-tasks'):
        ag['max_concurrent_tasks'] = int(val('--max-concurrent-tasks'))
    out = ag
elif a[:3] == ['agent', 'skills', 'list']:
    ag = next(x for x in d['agents'] if x['id'] == a[3])
    out = [{'skill_id': sid} for sid in ag['skills']]
elif a[:3] in (['agent', 'skills', 'add'], ['agent', 'skills', 'set']):
    ag = next(x for x in d['agents'] if x['id'] == a[3])
    sids = [s for s in (val('--skill-ids') or '').split(',') if s]
    ag['skills'] = sids if a[2] == 'set' else ag['skills'] + sids
    out = {'skills': ag['skills']}
elif a[:2] == ['squad', 'list']:
    out = d['squads']
elif a[:2] == ['squad', 'get']:
    out = next(x for x in d['squads'] if x['id'] == a[2])
elif a[:2] == ['squad', 'create']:
    sq = {'id': next_id('squads'), 'name': val('--name'), 'leader_id': val('--leader'), 'instructions': '', 'handoff_mode': 'leader', 'members': []}
    d['squads'].append(sq)
    out = sq
elif a[:2] == ['squad', 'update']:
    sq = next(x for x in d['squads'] if x['id'] == a[2])
    sq['instructions'] = val('--instructions')
    if val('--name'):
        sq['name'] = val('--name')
    if val('--leader'):
        sq['leader_id'] = val('--leader')
    if val('--handoff-mode'):
        sq['handoff_mode'] = val('--handoff-mode')
    out = sq
elif a[:3] == ['squad', 'member', 'list']:
    out = next(x for x in d['squads'] if x['id'] == a[3])['members']
elif a[:3] == ['squad', 'member', 'add']:
    sq = next(x for x in d['squads'] if x['id'] == a[3])
    sq['members'].append({'member_id': val('--member-id'), 'member_type': val('--type'), 'role': val('--role')})
    out = sq
elif a[:3] == ['squad', 'member', 'remove']:
    sq = next(x for x in d['squads'] if x['id'] == a[3])
    sq['members'] = [m for m in sq['members'] if not (m['member_id'] == val('--member-id') and m['member_type'] == val('--type'))]
    out = sq
elif a[:3] == ['squad', 'member', 'set-role']:
    sq = next(x for x in d['squads'] if x['id'] == a[3])
    next(m for m in sq['members'] if m['member_id'] == val('--member-id') and m['member_type'] == val('--member-type'))['role'] = val('--role')
    out = sq
else:
    sys.stderr.write(f'unsupported fake command: {a}\n')
    sys.exit(6)

if os.getenv('MALFORMED_LIST') and a[:2] == ['skill', 'list']:
    out = {'next_cursor': 'next', 'skills': out}
if os.getenv('TAMPER_SKILL') and a[:2] == ['skill', 'get']:
    out = {**out, 'content': 'wrong'}
if os.getenv('TAMPER_SQUAD') and a[:2] == ['squad', 'get'] and d['writes'] > 0:
    out = {**out, 'leader_id': 'wrong'}
if os.getenv('TAMPER_SQUAD_MODE') and a[:2] == ['squad', 'get']:
    out = {**out, 'handoff_mode': 'leader'}
if os.getenv('TAMPER_HUMAN') and a[:3] == ['squad', 'member', 'list'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')):
    out = [m for m in out if m['member_type'] != 'member']

p.write_text(json.dumps(d))
print(json.dumps(out))
'''


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.checkout = self.folder / 'checkout'
        for sub in ('agents', 'squads', 'skills'):
            shutil.copytree(ROOT / sub, self.checkout / sub)
        self.addCleanup(patch.stopall)
        patch.object(install_multica, 'ROOT', self.checkout).start()
        fake = self.folder / 'multica'
        fake.write_text(FAKE, encoding='utf-8')
        fake.chmod(0o755)
        self.db = self.folder / 'db.json'
        patch.dict(os.environ, {'PATH': str(self.folder) + os.pathsep + os.environ['PATH'], 'FAKE_DB': str(self.db)}).start()

    def invoke(self, *cli_args, **env_extra):
        argv = ['install_multica.py', '--workspace-id', 'workspace-1', '--runtime-id', 'runtime-1', *cli_args]
        buf = io.StringIO()
        with patch.dict(os.environ, env_extra), patch.object(sys, 'argv', argv), contextlib.redirect_stdout(buf):
            args = install_multica.parse_args()
            install_multica.run(args)
        return buf.getvalue()

    def state(self):
        return json.loads(self.db.read_text(encoding='utf-8'))

    def test_preview_is_read_only_and_isolated_from_real_repo(self):
        out = self.invoke()
        self.assertIn('Preview only', out)
        self.assertIn('Squad handoff mode: direct', out)
        self.assertEqual(self.state()['writes'], 0)
        self.assertTrue((self.checkout / 'build' / 'multica' / 'bundle.json').is_file())

    def test_install_readback_and_idempotent_update(self):
        out = self.invoke('--apply')
        self.assertIn('read-back passed', out)
        db = self.state()
        self.assertEqual((len(db['skills']), len(db['agents']), len(db['squads'])), (len(SKILLS), 10, 1))
        self.assertEqual(db['squads'][0]['handoff_mode'], 'direct')

        # Existing names fail closed without --update-existing
        with self.assertRaisesRegex(install_multica.InstallError, 'Existing names found'):
            self.invoke('--apply')

        # Repeat with --update-existing performs 0 writes
        writes_before = db['writes']
        out2 = self.invoke('--update-existing', '--apply')
        self.assertIn('zero changes applied', out2)
        self.assertEqual(self.state()['writes'], writes_before)

    def test_two_teams_reuse_matching_skills_and_keep_separate_rosters(self):
        self.invoke('--apply')
        original = self.state()
        args = ('--prefix', 'Blue-', '--squad-prefix', 'Platform', '--squad-name', 'Custom')
        with self.assertRaisesRegex(install_multica.InstallError, 'shared skill'):
            self.invoke(*args, '--apply', TAMPER_SKILL='1')
        self.assertEqual(self.state(), original)
        self.invoke(*args, '--runtime-map', 'advisor=runtime-2', '--apply')
        db = self.state()
        self.assertEqual(db['skills'], original['skills'])
        self.assertEqual(db['agents'][:10], original['agents'])
        self.assertEqual(db['squads'][:1], original['squads'])
        team = {a['name']: a for a in db['agents'][10:]}
        self.assertEqual(len(team), 10)
        squad = db['squads'][1]
        self.assertEqual(squad['name'], 'Platform-Custom')
        self.assertEqual(squad['handoff_mode'], 'direct')
        self.assertEqual(squad['leader_id'], team['Blue-Lead']['id'])
        self.assertEqual({squad['leader_id'], *(m['member_id'] for m in squad['members'])},
                         {a['id'] for a in team.values()})
        self.assertIn('Blue-Lead', squad['instructions'])
        self.assertEqual(team['Blue-Advisor']['runtime_id'], 'runtime-2')
        self.assertIn('zero changes applied', self.invoke(*args, '--update-existing',
                                                         '--preserve-existing-runtimes', '--apply'))
        with self.assertRaisesRegex(install_multica.InstallError, 'leader'):
            self.invoke('--squad-name', 'Platform-Custom', '--update-existing', '--apply')
        self.assertEqual(self.state(), db)

    def test_unprefixed_install_cannot_take_over_a_squad_with_prefixed_agents(self):
        self.invoke('--prefix', 'Blue', '--squad-prefix', '', '--apply')
        before = self.state()
        with self.assertRaisesRegex(install_multica.InstallError, 'leader'):
            self.invoke('--update-existing', '--apply')
        self.assertEqual(self.state(), before)

    def test_squad_moved_after_preflight_is_never_reassigned(self):
        profile = 'open-research'
        name = SQUADS[profile]['name']
        detail = {'id': 's1', 'name': name, 'leader_id': 'one', 'instructions': 'old'}
        with patch.object(install_multica, 'cli', return_value={**detail, 'leader_id': 'another'}) as cli:
            with self.assertRaisesRegex(install_multica.InstallError, 'leader'):
                install_multica._sync_squad(None, profile, name, ('s1', detail, []), {'lead': 'one'}, 'new')
        cli.assert_called_once_with(None, ['squad', 'get', 's1'])

    def test_all_profiles_and_selected_members(self):
        self.invoke('--squad-profile', 'all', '--apply')
        db = self.state()
        self.assertEqual(len(db['squads']), len(SQUADS))
        by_name = {s['name']: s for s in db['squads']}
        self.assertEqual({name: s['handoff_mode'] for name, s in by_name.items()},
                         {profile['name']: 'direct' for profile in SQUADS.values()})
        self.assertEqual(len(by_name['Open Research Squad']['members']), 4)
        self.assertEqual(len(by_name['RSI Iteration Squad']['members']), 9)

    def test_rejects_leader_mode_on_install_readback(self):
        with self.assertRaisesRegex(install_multica.InstallError, 'handoff_mode'):
            self.invoke('--apply', TAMPER_SQUAD_MODE='1')

    def test_update_preserves_human_members_and_detects_tampering(self):
        self.invoke('--apply')
        db = self.state()
        db['squads'][0]['members'].append({'member_id': 'user-1', 'member_type': 'member', 'role': 'owner'})
        db['squads'][0]['instructions'] = 'drifted'
        self.db.write_text(json.dumps(db))

        self.invoke('--update-existing', '--apply')
        after = self.state()
        humans = [m for m in after['squads'][0]['members'] if m['member_type'] == 'member']
        self.assertEqual(humans, [{'member_id': 'user-1', 'member_type': 'member', 'role': 'owner'}])

        db = self.state()
        db['squads'][0]['instructions'] = 'drifted-again'
        writes_now = db['writes']
        self.db.write_text(json.dumps(db))
        with self.assertRaisesRegex(install_multica.InstallError, 'Human squad members'):
            self.invoke('--update-existing', '--apply', TAMPER_HUMAN='remove', TAMPER_AFTER=str(writes_now))

    def test_v13_options_runtime_map_and_preserve_existing_runtimes(self):
        self.invoke(
            '--public-to-workspace',
            '--runtime-map', 'software-engineer=runtime-2',
            '--model-map', 'lead=claude-opus-4-7',
            '--thinking-map', 'verifier=xhigh',
            '--max-concurrent-tasks', '4',
            '--runtime-concurrency', 'runtime-1=3',
            '--apply',
        )
        db = self.state()
        by_name = {a['name']: a for a in db['agents']}
        self.assertEqual(by_name['Software Engineer']['runtime_id'], 'runtime-2')
        self.assertEqual(by_name['Lead']['model'], 'claude-opus-4-7')
        self.assertEqual(by_name['Verifier']['thinking_level'], 'xhigh')
        self.assertEqual(by_name['Lead']['max_concurrent_tasks'], 4)
        self.assertEqual(by_name['Lead']['permission_mode'], 'public_to')
        self.assertEqual(next(r for r in db['runtimes'] if r['id'] == 'runtime-1')['max_concurrent_tasks'], 3)

        # Preserve existing runtimes keeps Software Engineer on runtime-2 without passing --runtime-map
        self.invoke('--update-existing', '--preserve-existing-runtimes', '--apply')
        by_name2 = {a['name']: a for a in self.state()['agents']}
        self.assertEqual(by_name2['Software Engineer']['runtime_id'], 'runtime-2')

    def test_requires_cli_0_13_0_and_fail_closed_guards(self):
        with self.assertRaisesRegex(install_multica.InstallError, '0.13.0'):
            self.invoke(FAKE_VERSION='multica 0.12.9')
        with self.assertRaisesRegex(install_multica.InstallError, 'paginated'):
            self.invoke(MALFORMED_LIST='1')
        with self.assertRaisesRegex(install_multica.InstallError, 'Runtime ID not found'):
            self.invoke('--runtime-map', 'lead=runtime-missing')

    def test_read_retry_and_write_no_retry_and_revision_conflict(self):
        read_log = self.folder / 'reads.json'
        self.invoke(FAKE_READ_LOG=str(read_log), FAIL_READ_CMD='skill list', FAIL_READ_TIMES='1')
        self.assertEqual(json.loads(read_log.read_text())['read_fail_count'], 1)

        with self.assertRaises(install_multica.InstallError):
            self.invoke('--apply', FAIL_WRITE_AT='1')
        self.assertEqual(self.state()['writes'], 1)

        # Concurrent skill revision conflict fails closed
        self.invoke('--update-existing', '--apply')
        db = self.state()
        rp = next(s for s in db['skills'] if s['name'] == 'review-paper')
        rp['description'] = 'stale'
        self.db.write_text(json.dumps(db))
        marker = self.folder / 'bump'
        with self.assertRaises(install_multica.InstallError):
            self.invoke('--update-existing', '--apply', CONCURRENT_BUMP_ON_OP='review-paper:update', CONCURRENT_BUMP_MARKER=str(marker))


if __name__ == '__main__':
    unittest.main()
