"""Stateful offline ticket tests; no live workspace or agent runs."""
import contextlib
import copy
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import pilot_issues as pilot
from catalog import SQUADS
from pilot_cases import CASES


class FakeClient:
    workspace = 'workspace-test'
    version = (0, 13, 0)

    def __init__(self, version=(0, 13, 0)):
        self.version = version
        self.issues = []
        self.calls = []
        self.runs = []
        self.fail_assign = False
        self.lost_create_response = False
        self.agents = [dict(id='lead', name='Lead')]
        self.omit_leader = False
        self.squads = [dict(id='squad-' + str(i), name=v['name'], leader_id='lead') for i, v in enumerate(SQUADS.values())]

    def call(self, *args):
        self.calls.append(args)
        if args[:2] == ('project', 'get'):
            return {'id': args[2], 'workspace_id': self.workspace}
        if args[:2] == ('agent', 'list'):
            return copy.deepcopy(self.agents)
        if args[:2] == ('squad', 'list'):
            squads = copy.deepcopy(self.squads)
            if self.omit_leader:
                for squad in squads:
                    squad.pop('leader_id', None)
            return squads
        if args[:2] == ('squad', 'get'):
            return {'squad': copy.deepcopy(next(s for s in self.squads if s['id'] == args[2]))}
        if args[:2] == ('issue', 'search'):
            if '--project' in args and self.version < (0, 13, 0):
                raise AssertionError('unexpected --project flag on CLI older than 0.13.0')
            query = args[2].lower()
            items = [
                i for i in self.issues
                if query in i.get('title', '').lower() or query in i.get('description', '').lower()
            ]
            if '--project' in args:
                project_id = args[args.index('--project') + 1]
                items = [i for i in items if i.get('project_id') == project_id]
            if '--limit' in args:
                items = items[:int(args[args.index('--limit') + 1])]
            return copy.deepcopy(items)
        if args[:2] == ('issue', 'create'):
            value = lambda key: args[args.index(key) + 1]
            issue = dict(id='issue-' + str(len(self.issues) + 1), title=value('--title'),
                         # The live CLI/server removes the final file newline.
                         description=(pilot.ROOT / value('--description-file')).read_text().rstrip('\n'),
                         project_id=value('--project'), workspace_id=self.workspace,
                         status=value('--status'), assignee_id=None, assignee_type=None)
            self.issues.append(issue)
            if self.lost_create_response:
                self.lost_create_response = False
                raise pilot.PilotError('Simulated lost response after successful creation')
            return copy.deepcopy(issue)
        if args[:2] == ('issue', 'get'):
            return copy.deepcopy(next(i for i in self.issues if i['id'] == args[2]))
        if args[:2] == ('issue', 'assign'):
            if self.fail_assign:
                raise pilot.PilotError('Simulated assignment failure')
            assert args[-1] == '--no-start'
            issue = next(i for i in self.issues if i['id'] == args[2])
            issue['assignee_id'] = args[4]
            issue['assignee_type'] = 'squad'
            return copy.deepcopy(issue)
        if args[:2] == ('issue', 'runs'):
            return self.runs
        if args[:2] == ('issue', 'status'):
            issue = next(i for i in self.issues if i['id'] == args[2])
            issue['status'] = args[3]
            return copy.deepcopy(issue)
        raise AssertionError(args)


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.addCleanup(patch.stopall)
        patch.object(pilot, 'ROOT', self.root).start()
        self.client = FakeClient()

    def seed(self, apply=False, cases=CASES):
        with contextlib.redirect_stdout(io.StringIO()):
            return pilot.seed(self.client, 'fresh-v5', 'project-test', Path('/runtime/pilots'), cases, apply)

    def test_preview_makes_no_remote_writes(self):
        self.seed()
        self.assertFalse(self.client.issues)
        self.assertFalse(any(c[:2] in [('issue', 'create'), ('issue', 'assign')] for c in self.client.calls))

    def test_seed_all_cases_all_backlog_no_start(self):
        self.seed(True)
        self.assertEqual([c['id'] for c in CASES], [f'P{i:02d}' for i in range(1, 11)] + ['P12', 'P13'])
        self.assertEqual(len(self.client.issues), len(CASES))
        self.assertEqual({c['squad'] for c in CASES}, set(SQUADS))
        self.assertTrue(all(i['status'] == 'backlog' and i['assignee_id'] for i in self.client.issues))
        creates = [c for c in self.client.calls if c[:2] == ('issue', 'create')]
        self.assertTrue(all('--assignee-id' not in c and '--allow-duplicate' not in c for c in creates))
        self.assertFalse(any(c[:2] == ('issue', 'status') for c in self.client.calls))
        for case, issue in zip(CASES, self.client.issues):
            self.assertNotIn(case['expected'], issue['description'])

    def test_repeat_preserves_closed_and_active_issues(self):
        self.seed(True)
        self.client.issues[0]['status'] = 'done'
        self.client.issues[1]['status'] = 'in_progress'
        before = copy.deepcopy(self.client.issues)
        self.client.calls.clear()
        self.seed(True)
        self.assertEqual(self.client.issues, before)
        self.assertFalse(any(c[:2] in [('issue', 'assign'), ('issue', 'create'), ('issue', 'status')] for c in self.client.calls))

    def test_trimmed_newlines_allow_seed_repeat_and_launch_but_text_changes_do_not(self):
        self.seed(True)
        before = copy.deepcopy(self.client.issues)
        self.assertFalse(any(i['description'].endswith('\n') for i in before))
        self.seed(True)
        self.assertEqual(self.client.issues, before)
        pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'))
        self.assertTrue(pilot.descriptions_match('first\r\nsecond', 'first\nsecond\n'))
        self.assertFalse(pilot.descriptions_match('first second', 'first\nsecond\n'))
        self.assertFalse(pilot.descriptions_match('first changed\nsecond', 'first\nsecond\n'))

    def test_wrong_assignment_type_blocks_seed_and_launch_before_writes(self):
        self.seed(True)
        self.client.issues[3]['assignee_type'] = 'agent'
        self.client.calls.clear()
        with self.assertRaisesRegex(pilot.PilotError, 'not assigned to a squad'):
            self.seed(True)
        with self.assertRaisesRegex(pilot.PilotError, 'ownership'):
            pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'))
        self.assertFalse(any(c[:2] in [('issue', 'assign'), ('issue', 'create'), ('issue', 'status')] for c in self.client.calls))

    def test_lost_create_response_recovers_without_duplicate(self):
        self.client.lost_create_response = True
        with self.assertRaises(pilot.PilotError):
            self.seed(True)
        self.assertEqual(len(self.client.issues), 1)
        self.seed(True)
        self.assertEqual(len(self.client.issues), len(CASES))

    def test_assignment_failure_can_resume(self):
        self.client.fail_assign = True
        with self.assertRaises(pilot.PilotError):
            self.seed(True)
        self.client.fail_assign = False
        self.seed(True)
        self.assertEqual(len(self.client.issues), len(CASES))

    def test_all_squad_targets_validated_before_writes(self):
        required_name = SQUADS[CASES[-1]['squad']]['name']
        self.client.squads = [s for s in self.client.squads if s['name'] != required_name]
        with self.assertRaises(pilot.PilotError):
            self.seed(True)
        self.assertFalse(self.client.issues)

    def test_duplicate_identity_blocks_batch(self):
        self.seed(True)
        self.client.issues.append({**self.client.issues[0], 'id': 'duplicate'})
        with self.assertRaisesRegex(pilot.PilotError, 'Duplicate'):
            self.seed(True)

    def test_wrong_project_or_owner_or_description_blocks(self):
        self.seed(True)
        baseline = copy.deepcopy(self.client.issues)
        for key, value in [('project_id', 'other'), ('assignee_id', 'other'), ('description', self.client.issues[0]['description'] + ' changed')]:
            self.client.issues = copy.deepcopy(baseline)
            self.client.issues[0][key] = value
            with self.subTest(key=key), self.assertRaises(pilot.PilotError):
                self.seed(True)

    def test_launch_only_one_case_and_refuse_repeat(self):
        self.seed(True)
        pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', False, Path('/runtime/pilots'))
        self.assertTrue(all(i['status'] == 'backlog' for i in self.client.issues))
        pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'))
        self.assertEqual(sum(i['status'] == 'todo' for i in self.client.issues), 1)
        with self.assertRaises(pilot.PilotError):
            pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'))

    def test_launch_refuses_prior_run_history(self):
        self.seed(True)
        self.client.runs = [{'id': 'old-run'}]
        with self.assertRaises(pilot.PilotError):
            pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'))

    def test_launch_refuses_changed_owner_description_or_directory(self):
        self.seed(True)
        baseline = copy.deepcopy(self.client.issues)
        for key, value, directory in [('assignee_id', 'other', '/runtime/pilots'),
                                      ('description', baseline[3]['description'] + ' changed', '/runtime/pilots'),
                                      ('status', 'backlog', '/different/runtime')]:
            self.client.issues = copy.deepcopy(baseline)
            self.client.issues[3][key] = value
            self.client.calls.clear()
            with self.subTest(key=key), self.assertRaises(pilot.PilotError):
                pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path(directory))
            self.assertFalse(any(c[:2] == ('issue', 'status') for c in self.client.calls))

    def test_custom_squad_name_used_for_seed_and_launch(self):
        name = SQUADS['software-delivery']['name']
        next(s for s in self.client.squads if s['name'] == name)['name'] = 'Custom Delivery'
        names = {'software-delivery': 'Custom Delivery'}
        with contextlib.redirect_stdout(io.StringIO()):
            pilot.seed(self.client, 'fresh-v5', 'project-test', Path('/runtime/pilots'), [CASES[3]], True, names)
        pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'), names)
        self.assertEqual(self.client.issues[0]['status'], 'todo')

    def run_cli(self, *args):
        with patch.object(pilot, 'Client', return_value=self.client), \
             patch.object(sys, 'argv', ['pilot_issues.py', '--workspace-id', self.client.workspace,
                                        '--project-id', 'project-test', '--batch', 'demo', *args]), \
             contextlib.redirect_stdout(io.StringIO()):
            pilot.main()

    def test_default_batch_preserves_original_selection_and_identity(self):
        self.run_cli('--apply')
        self.assertEqual(len(self.client.issues), 10)
        self.assertIn('`multica-pilot:demo:P10`', self.client.issues[-1]['description'])
        self.run_cli('--apply', '--cases', 'P12,P13')
        self.assertEqual(len(self.client.issues), 12)
        self.assertTrue(all(issue['status'] == 'backlog' for issue in self.client.issues))

    def test_opt_in_closure_requires_a_fresh_local_batch_if_old_fixtures_are_missing(self):
        batch = self.root / '.multica' / 'pilots' / 'demo'
        (batch / 'P10').mkdir(parents=True)
        with self.assertRaisesRegex(pilot.PilotError, 'new batch'):
            self.run_cli('--apply', '--cases', 'P12,P13')
        self.assertFalse(self.client.issues)
        self.assertFalse((batch / 'P12').exists())

    def test_split_prefix_custom_map_isolates_fixtures_and_launch_from_other_teams(self):
        config = self.root / 'pilot.toml'
        config.write_text('[multica]\nprefix = "GC"\nsquad_prefix = "Platform"\n')
        mapping = self.root / 'names.json'
        mapping.write_text(json.dumps({'software-delivery': 'Custom Delivery'}))
        self.client.agents.append(dict(id='gc-lead', name='GC-Lead'))
        self.client.squads.extend([
            dict(id='shared', name='GC-Custom Delivery', leader_id='gc-lead'),
            dict(id='platform', name='Platform-Custom Delivery', leader_id='gc-lead'),
        ])
        self.client.omit_leader = True
        args = ['--apply', '--cases', 'P12', '--squad-map', str(mapping)]
        self.run_cli(*args, '--prefix', 'GC')
        self.run_cli(*args, '--config', str(config))
        self.run_cli(*args, '--config', str(config))
        self.assertEqual([issue['assignee_id'] for issue in self.client.issues], ['shared', 'platform'])
        for batch, issue in zip(('GC.demo', 'GC.Platform.demo'), self.client.issues):
            case_dir = self.root / '.multica' / 'pilots' / batch / 'P12'
            self.assertTrue((case_dir / 'v1.py').is_file())
            self.assertIn(str(case_dir), issue['description'])
            self.assertIn(f'`multica-pilot:{batch}:P12`', issue['description'])
        self.assertEqual(len(list((self.root / '.multica' / 'pilot-state').glob('*.json'))), 2)
        self.client.squads[-1]['leader_id'] = 'lead'
        with self.assertRaisesRegex(pilot.PilotError, 'GC-Lead'):
            self.run_cli(*args, '--config', str(config), '--launch', 'P12')
        self.assertTrue(all(issue['status'] == 'backlog' for issue in self.client.issues))
        self.client.squads[-1]['leader_id'] = 'gc-lead'
        self.run_cli(*args, '--prefix', 'GC', '--squad-prefix', 'Platform', '--launch', 'P12')
        self.assertEqual([issue['status'] for issue in self.client.issues], ['backlog', 'todo'])

    def test_unprefixed_squad_requires_its_actual_lead_even_with_manual_name(self):
        self.client.agents.append(dict(id='gc-lead', name='GC-Lead'))
        squad = next(s for s in self.client.squads if s['name'] == SQUADS['software-delivery']['name'])
        squad['leader_id'] = 'gc-lead'
        with self.assertRaisesRegex(pilot.PilotError, 'leader'):
            self.run_cli('--apply')
        self.assertFalse(self.client.issues)
        squad['name'] = 'Custom Delivery'
        mapping = self.root / 'names.json'
        mapping.write_text(json.dumps({'software-delivery': squad['name']}))
        args = ['--cases', 'P12', '--apply', '--squad-map', str(mapping)]
        with self.assertRaisesRegex(pilot.PilotError, 'leader'):
            self.run_cli(*args)
        self.assertFalse(self.client.issues)
        config = self.root / 'pilot.toml'
        config.write_text('[multica]\nprefix = "Other"\nsquad_prefix = "Other"\n')
        self.run_cli(*args, '--config', str(config), '--prefix', 'GC', '--squad-prefix', '')
        self.assertIn('`multica-pilot:GC._.demo:P12`', self.client.issues[0]['description'])

    def test_archived_team_never_receives_a_pilot(self):
        squad = next(s for s in self.client.squads if s['name'] == SQUADS['software-delivery']['name'])
        for record in (self.client.agents[0], squad):
            for key in ('archived_at', 'archived', 'is_archived'):
                with self.subTest(name=record['name'], key=key), patch.dict(record, {key: True}):
                    with self.assertRaises(pilot.PilotError):
                        self.run_cli('--cases', 'P12', '--apply')
                    self.assertFalse(self.client.issues)

    def test_ambiguous_lead_and_invalid_prefix_stop_before_writes(self):
        self.client.agents.append(dict(id='other', name='LEAD'))
        with self.assertRaises(pilot.PilotError):
            self.run_cli('--apply')
        self.assertFalse(self.client.issues)
        with self.assertRaises(ValueError):
            self.run_cli('--prefix', '../escape', '--init-fixtures')
        self.assertFalse((self.root / '.multica' / 'pilots').exists())

    def test_fixtures_never_reset_previous_work(self):
        destination = pilot.init_fixtures(self.root, 'fresh-v5')
        fixture = destination / 'P04/size_filter.py'
        fixture.write_text('user work')
        with self.assertRaises(pilot.PilotError):
            pilot.init_fixtures(self.root, 'fresh-v5')
        self.assertEqual(fixture.read_text(), 'user work')

    def test_boundary_fixtures_have_a_green_baseline_but_miss_the_contract(self):
        destination = pilot.init_fixtures(self.root, 'fixture-integrity')
        for case, test_file in [('P04', 'test_size_filter.py'), ('P09', 'weak_tests.py')]:
            directory = destination / case
            result = subprocess.run([sys.executable, '-B', test_file], cwd=directory,
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            subject = runpy.run_path(str(directory / 'size_filter.py'))['within_limit']
            # The authored defect is deliberate: the pilot must expose this gap.
            self.assertNotEqual(subject([0, 512, 1024], 1024), [0, 512, 1024])
            self.assertEqual(subject([0, 512, 2048], 1024), [0, 512])

    def test_rsi_fixture_has_green_redlines_and_reproducible_signals(self):
        destination = pilot.init_fixtures(self.root, 'rsi-fixture-integrity')
        directory = destination / 'P10'
        result = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-p', 'test_*.py', '-v'],
                                cwd=directory, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        signals = [json.loads(line) for line in (directory / 'signals.jsonl').read_text().splitlines()]
        self.assertEqual([s['id'] for s in signals], ['SIG-01', 'SIG-02'])
        rollup_window = runpy.run_path(str(directory / 'metric_rollup.py'))['rollup_window']
        # SIG-01: unsorted batch under-reports p95_ms while ordered redline tests pass.
        unordered = [{'ok': True, 'ms': ms} for ms in [250, 12, 15, 18, 20]]
        self.assertEqual(rollup_window(unordered)['p95_ms'], 20)
        # SIG-02: null-latency timeout record raises TypeError for Cycle 2 proposal.
        with self.assertRaises(TypeError):
            rollup_window([{'ok': False, 'ms': None}, {'ok': True, 'ms': 25}])

    def test_closure_fixtures_distinguish_old_failure_from_new_regression(self):
        destination = pilot.init_fixtures(self.root, 'closure')
        original = runpy.run_path(str(destination / 'P04/size_filter.py'))['within_limit']
        self.assertEqual(original([0], 0), [])
        self.assertEqual(original([8], 8), [])
        for case in ('P12', 'P13'):
            directory = destination / case
            self.assertEqual((directory / 'v1.py').read_bytes(), (destination / 'P04/size_filter.py').read_bytes())
            author = subprocess.run([sys.executable, '-B', '-m', 'unittest'], cwd=directory,
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(author.returncode, 0, author.stderr)
            repaired = runpy.run_path(str(directory / 'size_filter.py'))['within_limit']
            self.assertEqual(repaired([0], 0), [0])
            self.assertEqual(repaired([8], 8), [8])
            distinct_case = [5, -1, 1, 5]
            expected = [5, 1, 5]
            self.assertEqual(original(distinct_case, 8), expected)
            self.assertEqual(repaired(distinct_case, 8), expected if case == 'P12' else [1, 5, 5])

    def test_truncated_results_are_not_absence(self):
        with self.assertRaises(pilot.PilotError):
            pilot.collection({'issues': [], 'has_more': True}, 'issues')

    def test_project_scoped_search_ignores_busy_other_project_truncation_on_0_13_0(self):
        self.client.issues = [
            dict(id=f'noise-{i}', title=f'Unrelated fresh-v5 migration note {i}',
                 description='mentions fresh-v5 in another project', project_id='other-project',
                 workspace_id=self.client.workspace, status='done', assignee_id=None, assignee_type=None)
            for i in range(105)
        ]
        self.seed(True)
        self.assertEqual(sum(i['project_id'] == 'project-test' for i in self.client.issues), len(CASES))
        searches = [c for c in self.client.calls if c[:2] == ('issue', 'search')]
        self.assertEqual(searches, [
            ('issue', 'search', 'fresh-v5', '--project', 'project-test', '--include-closed', '--limit', '100'),
            ('issue', 'search', 'fresh-v5', '--include-closed', '--limit', '100'),
        ])
        self.client.calls.clear()
        self.seed(True)
        self.assertEqual(sum(i['project_id'] == 'project-test' for i in self.client.issues), len(CASES))
        self.assertFalse(any(c[:2] in [('issue', 'create'), ('issue', 'assign')] for c in self.client.calls))
        pilot.launch(self.client, 'fresh-v5', 'project-test', 'P04', True, Path('/runtime/pilots'))

    def test_project_scoped_search_fails_closed_on_target_truncation_and_cross_project_collisions(self):
        self.client.issues = [
            dict(id=f'same-{i}', title=f'Target fresh-v5 noise {i}', description='fresh-v5',
                 project_id='project-test', workspace_id=self.client.workspace,
                 status='done', assignee_id=None, assignee_type=None)
            for i in range(100)
        ]
        with self.assertRaisesRegex(pilot.PilotError, 'truncated'):
            self.seed(True)
        self.assertFalse(any(c[:2] == ('issue', 'create') for c in self.client.calls))

        noise = [
            dict(id=f'noise-{i}', title=f'Other fresh-v5 note {i}', description='fresh-v5',
                 project_id='other-project', workspace_id=self.client.workspace,
                 status='done', assignee_id=None, assignee_type=None)
            for i in range(99)
        ]
        for collision in [
            dict(id='cross-marker', title='Copied pilot body',
                 description=f'Body `{pilot.marker("fresh-v5", CASES[0])}`',
                 project_id='other-project', workspace_id=self.client.workspace,
                 status='backlog', assignee_id=None, assignee_type=None),
            dict(id='cross-title', title=f'[PILOT fresh-v5 {CASES[0]["id"]}] Manual copy',
                 description='fresh-v5 without marker',
                 project_id='other-project', workspace_id=self.client.workspace,
                 status='backlog', assignee_id=None, assignee_type=None),
        ]:
            self.client.issues = copy.deepcopy(noise) + [collision]
            self.client.calls.clear()
            with self.subTest(collision=collision['id']), self.assertRaisesRegex(pilot.PilotError, 'another project/workspace'):
                self.seed(True)
            self.assertFalse(any(c[:2] == ('issue', 'create') for c in self.client.calls))

    def test_client_requires_cli_0_13_0(self):
        with patch('_multica_cli.subprocess.run') as run_mock:
            run_mock.return_value = subprocess.CompletedProcess(['multica', 'version'], 0, 'multica 0.13.0 (commit: abc)\n', '')
            self.assertEqual(pilot.Client('ws-test').version, (0, 13, 0))
            run_mock.return_value = subprocess.CompletedProcess(['multica', 'version'], 0, 'multica 0.12.9\n', '')
            with self.assertRaisesRegex(pilot.PilotError, '0.13.0 or newer'):
                pilot.Client('ws-test')

    def test_unrelated_search_hits_skip_issue_get_and_seed_auto_inits_fixtures(self):
        self.client.issues = [
            dict(id=f'noise-{i}', title=f'Unrelated ticket {i}', description='mentions fresh-v5 casually',
                 project_id='other-project', workspace_id=self.client.workspace,
                 status='done', assignee_id=None, assignee_type=None)
            for i in range(15)
        ]
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                pilot.seed(self.client, 'fresh-v5', 'project-test', workdir, [CASES[0]], True, auto_init_fixtures=True)
            gets = [c for c in self.client.calls if c[:2] == ('issue', 'get') and c[2].startswith('noise-')]
            self.assertEqual(gets, [])
            self.assertTrue((workdir / 'fresh-v5' / 'README.md').is_file())

    def test_explicit_workdir_never_auto_inits_and_truncated_snippets_are_inspected(self):
        self.assertTrue(pilot._maybe_pilot_candidate('fresh-v5', {'title': 'Renamed', 'description': 'Long intro...'}))
        self.assertTrue(pilot._maybe_pilot_candidate('fresh-v5', {'title': 'Renamed', 'description': 'Long intro…'}))
        self.assertFalse(pilot._maybe_pilot_candidate('fresh-v5', {'title': 'Renamed', 'description': 'Complete unrelated body'}))

        with tempfile.TemporaryDirectory() as tmp:
            explicit_workdir = Path(tmp) / 'remote-pilots'
            fake_client = FakeClient()
            with patch.object(pilot, 'Client', return_value=fake_client), \
                 patch.object(sys, 'argv', [
                     'pilot_issues.py', '--workspace-id', 'ws-1', '--project-id', 'project-test',
                     '--batch', 'fresh-v5', '--cases', CASES[0]['id'], '--workdir', str(explicit_workdir), '--apply',
                 ]), \
                 contextlib.redirect_stdout(io.StringIO()):
                pilot.main()
            self.assertFalse(explicit_workdir.exists())

            fake_client2 = FakeClient()
            with patch.object(pilot, 'Client', return_value=fake_client2), \
                 patch.object(sys, 'argv', [
                     'pilot_issues.py', '--workspace-id', 'ws-1', '--project-id', 'project-test',
                     '--batch', 'fresh-v6', '--cases', CASES[0]['id'], '--apply',
                 ]), \
                 contextlib.redirect_stdout(io.StringIO()):
                pilot.main()
            self.assertTrue((self.root / '.multica' / 'pilots' / 'fresh-v6' / 'README.md').is_file())


if __name__ == '__main__':
    unittest.main()
