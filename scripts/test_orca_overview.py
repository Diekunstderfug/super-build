"""Exercise the overview CLI against synthetic local Orca replies."""

import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import orca_overview


class OverviewTest(unittest.TestCase):
    def setUp(self):
        self.config = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'private.toml'
        self.config.write_text('''[[projects]]
path = "/private/api"
owner = "甲"

[[projects]]
path = "/private/ui"
owner = "乙"
''', encoding='utf-8')
        self.repos = [
            dict(id='id-' + name, kind='git', path='/private/' + name)
            for name in ('api', 'ui', 'extra')
        ]
        self.page = {
            'hostScope': {'hostIds': ['local'], 'omittedHostIds': []},
            'totalCount': 4, 'truncated': False,
            'worktrees': [
                dict(hostId='local', workspaceKind=kind, repoId='id-' + repo, worktreeId=wid,
                     status=state, workspaceStatus='in-progress', preview='private conversation')
                for kind, repo, wid, state in (
                    ('git', 'api', 'a1', 'working'),
                    ('git', 'api', 'a2', 'inactive'),
                    ('git', 'extra', 'b1', 'active'),
                    ('folder-workspace', 'bots', 'c1', 'active'),
                )
            ],
        }
        self.enterContext(patch.dict(os.environ, ORCA_CLI_COMMAND='/bin/orca-ide'))
        self.process = self.enterContext(patch('subprocess.run', side_effect=self.run_process))
        self.items = {}

    def run_process(self, command, **kwargs):
        self.assertEqual(command[0], '/bin/orca-ide')
        self.assertEqual(command[-3:], ['--environment', 'local', '--json'])
        if command[1:-3] == ['repo', 'list']:
            result = {'repos': self.repos}
        elif command[1:4] == ['bot', 'item', 'list']:
            name = command[5]
            self.assertEqual(command[4:-3], ['--bot', name, '--all', '--limit', '1'])
            self.assertIn(name, self.items)
            result = self.items.pop(name)
            if result is None:
                raise subprocess.CalledProcessError(1, 'private')
        else:
            self.assertEqual(command[1:-3], ['worktree', 'ps', '--limit', '10000'])
            result = self.page
        return subprocess.CompletedProcess(command, 0, json.dumps({'ok': True, 'result': result}))

    def invoke(self, *flags, code=0):
        with patch('sys.stdout', io.StringIO()) as out, patch('sys.stderr', io.StringIO()) as err:
            self.assertEqual(orca_overview.main(['--config', str(self.config), *flags]), code)
        text = out.getvalue() + err.getvalue()
        self.assertEqual(self.items, {})
        for secret in ('private', 'id-api', 'a1', 'extra'):
            self.assertNotIn(secret, text)
        return out.getvalue()

    def test_local_summary_projects_only_registered_worktree_counts(self):
        text = self.invoke()
        self.assertEqual(text.splitlines()[-2:], [
            '| api | 甲 | 2 | 1 | 0 | 1 | 0 | 2 |',
            '| ui | 乙 | 0 | 0 | 0 | 0 | 0 | 0 |',
        ])

    def test_owner_must_match_before_any_query(self):
        self.invoke('--owner', '未知', code=2)
        self.process.assert_not_called()
        text = self.invoke('--owner', '甲')
        self.assertIn('| api | 甲 |', text)
        self.assertNotIn('ui', text)
        self.assertNotIn('乙', text)

    def test_registered_project_without_worktrees_is_zero_also_when_filtered(self):
        self.assertEqual(self.invoke('--owner', '乙').splitlines()[-1], '| ui | 乙 | 0 | 0 | 0 | 0 | 0 | 0 |')
        self.page.update(totalCount=1, worktrees=self.page['worktrees'][-1:])
        self.assertIn('| ui | 乙 | 未知 |', self.invoke('--owner', '乙', code=1))

    def test_items_use_one_aggregate_per_owner_including_lead_only_when_unfiltered(self):
        source = self.config.read_text(encoding='utf-8').replace('乙', '甲')
        self.config.write_text('lead = "总管"\n' + source, encoding='utf-8')
        self.assertNotIn('总管', self.invoke())
        page = dict(botName='甲', botId='private', items=[dict(status='in_progress',
                    title='private item', owner={'botId': 'private'})], nextCursor='123:4',
                    counts=dict(in_progress=3, done=100, canceled=2))
        self.items = {'总管': dict(botName='总管', botId='private-lead', items=[], counts={}), '甲': page}
        text = self.invoke('--items')
        self.assertIn('| 总管 | 0 项 |', text)
        self.assertIn('| 甲 | in_progress 3，done 100，canceled 2 |', text)
        self.items = {'甲': page}
        self.assertNotIn('总管', self.invoke('--owner', '甲', '--items'))

    def test_unverified_or_inconsistent_items_are_not_zero_and_do_not_hide_other_counts(self):
        page = dict(botName='甲', botId='private', items=[], counts={})
        item = dict(status='done', owner={'botId': 'private'})
        for bad in (None, page | {'botName': '乙'}, page | {'counts': {'done': 1}},
                    page | {'counts': {'private': 0}}, page | {'counts': {'done': False}},
                    page | {'items': [item], 'counts': {'waiting': 1}},
                    page | {'items': [item], 'counts': {'done': 2}}):
            with self.subTest(bad=bad):
                self.items = {'甲': bad, '乙': dict(botName='乙', botId='private-ui', items=[], counts={})}
                text = self.invoke('--items', code=1)
                self.assertIn('| 甲 | 未核实 |', text)
                self.assertIn('| 乙 | 0 项 |', text)

    def test_configuration_rejects_missing_ambiguous_or_unsafe_registration(self):
        source = self.config.read_text(encoding='utf-8')
        for invalid in ('', 'projects=[]', 'invalid private file', source.replace('ui', 'api'),
                        source.replace('/private/', 'private/'), source.replace('甲', ''),
                        source.replace('甲', '/private/甲'), source.replace('甲', '甲|乙'),
                        source + 'unknown = "private"', source + '[other]',
                        'lead = "/private/"\n' + source, source.replace('甲', '--environment')):
            with self.subTest(invalid=invalid):
                self.config.write_text(invalid, encoding='utf-8')
                self.invoke(code=2)
                self.process.assert_not_called()

    def test_truncated_inconsistent_or_empty_snapshot_is_unknown(self):
        for change in ({'truncated': True}, {'totalCount': 5}, {'worktrees': [], 'totalCount': 0},
                       {'hostScope': {'hostIds': ['local'], 'omittedHostIds': ['local']}},
                       {'hostScope': {'hostIds': ['elsewhere'], 'omittedHostIds': []}},
                       {'worktrees': [self.page['worktrees'][0]] * 4}):
            with self.subTest(change=change), patch.dict(self.page, change):
                text = self.invoke(code=1)
                self.assertIn('| api | 甲 | 未知 |', text)

    def test_missing_or_ambiguous_repo_does_not_erase_a_verified_project(self):
        for repos in (self.repos[:1], self.repos + [self.repos[1]]):
            with self.subTest(repos=repos), patch.object(self, 'repos', repos):
                text = self.invoke(code=1)
                self.assertIn('| api | 甲 | 2 | 1 | 0 | 1 | 0 | 2 |', text)
                self.assertIn('| ui | 乙 | 未知 |', text)
        self.repos[1]['id'] = 'id-api'
        self.assertIn('| api | 甲 | 未知 |', self.invoke(code=1))

    def test_linux_screen_reader_is_never_launched(self):
        for command in ('orca', '/usr/bin/orca'):
            with self.subTest(command=command), patch.dict(os.environ, ORCA_CLI_COMMAND=command):
                self.invoke(code=1)
                self.process.assert_not_called()

    def test_orca_failure_is_private(self):
        self.process.side_effect = subprocess.CalledProcessError(1, 'private command', stderr='private')
        self.assertIn('| api | 甲 | 未知 |', self.invoke(code=1))

    def test_incomplete_worktree_affects_only_its_project(self):
        ui = self.page['worktrees'][2]
        ui['repoId'] = 'id-ui'
        for field in ('status', 'worktreeId', 'workspaceStatus'):
            with self.subTest(field=field), patch.dict(ui):
                del ui[field]
                text = self.invoke(code=1)
                self.assertIn('| api | 甲 | 2 | 1 | 0 | 1 | 0 | 2 |', text)
                self.assertIn('| ui | 乙 | 未知 |', text)
