"""Offline regressions for in-place updates to shared Multica skills."""
import contextlib
import copy
import io
import json
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import install_multica as installer
import setup
import test_setup


def denied(message='Forbidden: you cannot manage this skill'):
    return subprocess.CompletedProcess([], 4, '', message)


class SkillPermissionTests(unittest.TestCase):
    def setUp(self):
        args = SimpleNamespace(workspace_id='ws', profile=None, update_existing=True, skip_uneditable_skills=True)
        self.name = 'review-paper'
        self.info = dict(id='shared', name=self.name, description='old', revision=7, content='old', files=[])
        self.diff = dict(info=self.info, revision=7, description='new', needs_skill_update=True,
                         files_to_upsert=[], files_to_delete=[])
        self.plan = dict(args=args, manifest={}, has_mutations=True, skills_unchanged={}, skills_to_create=[],
                         skills_to_update={self.name: 'shared'}, skill_diffs={self.name: self.diff}, skipped_skills={},
                         agents_unchanged={}, agents_to_create=[], agents_to_update={}, runtime_concurrency_to_update={},
                         squads_to_create=[], squads_to_update=[])
        self.output = io.StringIO()
        self.enterContext(contextlib.redirect_stdout(self.output))
        self.run_cli = self.enterContext(patch.object(subprocess, 'run'))

    def apply(self, *responses):
        self.run_cli.side_effect = responses
        installer.apply_workspace(self.plan)

    @staticmethod
    def response(data):
        return subprocess.CompletedProcess([], 0, json.dumps(data), '')

    def test_writes_resources_then_body_then_deletes_with_returned_revisions(self):
        self.diff.update(files_to_upsert=['references/full-review.md'], files_to_delete=[('obsolete', 'file-1')])
        self.run_cli.side_effect = [self.response(dict(id='resource', revision=9)),
                                    self.response(dict(id='shared', revision=12)), self.response(None)]
        installer._apply_skill_diff(self.plan['args'], self.name, 'shared', self.diff)
        commands = [call.args[0][3:] for call in self.run_cli.call_args_list]
        self.assertEqual(commands[0][:4], ['skill', 'files', 'upsert', 'shared'])
        self.assertEqual(commands[1][:3], ['skill', 'update', 'shared'])
        self.assertEqual(commands[2][:5], ['skill', 'files', 'delete', 'shared', 'file-1'])
        self.assertEqual([cmd[cmd.index('--base-revision') + 1] for cmd in commands], ['7', '9', '12'])

    def test_denial_needs_opt_in(self):
        self.plan['args'].skip_uneditable_skills = False
        with self.assertRaisesRegex(installer.InstallError, 'denied permission'):
            self.apply(denied())
        self.assertEqual(self.run_cli.call_count, 1)

    def test_denial_after_any_success_stops_before_next_write(self):
        self.diff.update(files_to_upsert=['references/full-review.md'], files_to_delete=[('obsolete', 'file-1')])
        with self.assertRaisesRegex(installer.InstallError, 'partially updated'):
            self.apply(self.response(dict(id='resource', revision=9)), denied())
        self.assertEqual(self.run_cli.call_count, 2)
        self.assertFalse(self.plan['skipped_skills'])

    def test_conflict_local_permissions_or_unknown_failure_cannot_skip(self):
        for message in ('revision conflict', 'open /tmp/file: permission denied', 'unexpected error 403', 'exit status 403',
                        'unknown flag: --base-revision', 'invalid path: forbidden.txt'):
            with self.subTest(message=message), self.assertRaises(installer.InstallError):
                self.apply(denied(message), self.response(self.info))
            self.assertFalse(self.plan['skipped_skills'])

    def test_denied_write_requires_exact_readback(self):
        for change in (dict(id='other'), dict(revision=8), dict(content='changed'), dict(description='changed'),
                       dict(files=[dict(id='extra', path='extra', content='')]), dict(files=None)):
            with self.subTest(change=change), self.assertRaises(installer.InstallError):
                self.apply(denied(), self.response({**self.info, **change}))
            self.assertFalse(self.plan['skipped_skills'])

    def test_readback_failure_after_success_cannot_skip(self):
        with self.assertRaises(installer.InstallError):
            self.apply(self.response(dict(id='shared', revision=8)), self.response(self.info))
        self.assertFalse(self.plan['skipped_skills'])

    def test_file_order_can_change_but_file_ids_and_contents_must_match(self):
        self.info['files'] = [dict(id='old', path='old.txt', content='one'), dict(id='f', path='f.txt', content='two')]
        self.diff.update(needs_skill_update=False, files_to_delete=[('old.txt', 'old')])
        for change in (dict(id='replaced'), dict(content='changed')):
            after = copy.deepcopy(self.info)
            after['files'][0].update(change)
            with self.subTest(change=change), self.assertRaises(installer.InstallError):
                self.apply(denied(), self.response(after))
            self.assertFalse(self.plan['skipped_skills'])
        self.apply(denied(), self.response({**self.info, 'files': self.info['files'][::-1]}))
        self.assertIn(self.name, self.plan['skipped_skills'])

    def test_explicit_denials_can_skip_only_on_matching_readback(self):
        for message in ('HTTP status: 403', 'Only the skill creator can update', 'Permission denied', 'Forbidden'):
            with self.subTest(message=message):
                self.plan['skipped_skills'].clear()
                self.apply(denied(message), self.response(self.info))
                self.assertEqual(self.plan['skipped_skills'][self.name]['id'], 'shared')
                self.assertIn('Skipped shared skill review-paper (shared)', self.output.getvalue())

    def test_requires_explicit_update_mode(self):
        argv = ['install_multica.py', '--workspace-id', 'ws', '--runtime-id', 'rt', '--skip-uneditable-skills']
        with patch.object(sys, 'argv', argv), self.assertRaisesRegex(installer.InstallError, '--update-existing'):
            installer.run(installer.parse_args())
        self.run_cli.assert_not_called()


class SetupPermissionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_setup.SetupTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()

    def test_skip_incompatible_with_strict_modes(self):
        for flag in ('--content-only', '--doctor', '--host-only'):
            with self.subTest(flag=flag), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.fixture.invoke(flag, '--skip-uneditable-skills')

    def test_setup_reuses_id_continues_other_updates_and_records_skip(self):
        fixture = self.fixture
        fixture.invoke('--remote-only', '--apply')
        expected = json.loads(fixture.db.read_text())
        before = copy.deepcopy(expected)
        blocked, other = before['skills'][:2]
        blocked['content'] = other['content'] = 'stale'
        next(a for a in before['agents'] if blocked['id'] in a['skills'])['skills'].remove(blocked['id'])
        fixture.db.write_text(json.dumps(before))
        original_run = subprocess.run

        def fake_run(cmd, **kwargs):
            if cmd[3:6] == ['skill', 'update', blocked['id']]:
                return denied()
            return original_run(cmd, **kwargs)

        with patch.object(subprocess, 'run', side_effect=fake_run):
            report = fixture.invoke('--remote-only', '--skip-uneditable-skills', '--apply')
        actual = json.loads(fixture.db.read_text())
        self.assertEqual(actual['skills'][0], blocked)
        self.assertEqual(actual['skills'][1]['content'], expected['skills'][1]['content'])
        self.assertEqual(actual['agents'], expected['agents'])
        self.assertIn('Skipped shared skill', report)
        journals = sorted(p for p in (setup.ROOT / '.multica/setup').glob('*.json') if '.before.' not in p.name)
        state = json.loads(journals[-1].read_text())
        self.assertEqual(state['state'], 'configured-with-skipped-skills')
        self.assertEqual(state['skipped_skills'][blocked['name']]['id'], blocked['id'])
        self.assertNotIn('configuration-read-back-passed', json.dumps(state))
        with self.assertRaisesRegex(ValueError, 'contents differ'):
            fixture.invoke('--remote-only', '--doctor')


if __name__ == '__main__':
    unittest.main()
