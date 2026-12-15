"""Stateful offline ticket tests; no live workspace or agent runs."""
import contextlib
import copy
import io
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import pilot_issues as pilot
from catalog import SPECS, SQUADS
from pilot_cases import CASES


class FakeClient:
    workspace = 'workspace-test'

    def __init__(self):
        self.issues = []
        self.calls = []
        self.runs = []
        self.fail_assign = False
        self.lost_create_response = False
        self.squads = [dict(id='squad-' + str(i), name=v['name']) for i, v in enumerate(SQUADS.values())]
        self.agents = [dict(id=role, name=spec[0]) for role, spec in SPECS.items()]

    def call(self, *args):
        self.calls.append(args)
        if args[:2] == ('project', 'get'):
            return {'id': args[2], 'workspace_id': self.workspace}
        if args[:2] == ('squad', 'list'):
            return copy.deepcopy(self.squads)
        if args[:2] == ('agent', 'list'):
            return copy.deepcopy(self.agents)
        if args[:2] == ('issue', 'search'):
            return copy.deepcopy(self.issues)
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
            issue['assignee_type'] = 'squad' if any(s['id'] == args[4] for s in self.squads) else 'agent'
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

    def test_seed_all_cases_backlog_no_start(self):
        self.seed(True)
        self.assertEqual(len(self.client.issues), len(CASES))
        self.assertTrue(all(i['status'] == 'backlog' and i['assignee_id'] for i in self.client.issues))
        creates = [c for c in self.client.calls if c[:2] == ('issue', 'create')]
        self.assertTrue(all('--assignee-id' not in c and '--allow-duplicate' not in c for c in creates))
        self.assertFalse(any(c[:2] == ('issue', 'status') for c in self.client.calls))
        for case, issue in zip(CASES, self.client.issues):
            self.assertNotIn(case['expected'], issue['description'])
            self.assertEqual(issue['assignee_type'], 'agent' if 'agent' in case else 'squad')

    def test_direct_owners_and_pair_review_route_do_not_start_a_squad(self):
        cases = [c for c in CASES if c['id'] in ('P10', 'P11')]
        report = self.seed(True, cases)
        solo, pair = self.client.issues
        self.assertEqual([item['agent_id'] for item in report], ['software-engineer'] * 2)
        self.assertIsNone(report[0]['reviewer_id'])
        self.assertNotIn('test-code-review-engineer', solo['description'])
        self.assertEqual(report[1]['reviewer_id'], 'test-code-review-engineer')
        self.assertIn('test-code-review-engineer', pair['description'])
        self.assertNotIn('mention://', pair['description'])
        for case in cases:
            pilot.launch(self.client, 'fresh-v5', 'project-test', case['id'], True, Path('/runtime/pilots'))
        self.assertNotIn(('squad', 'list'), self.client.calls)
        self.assertTrue(all(issue['status'] == 'todo' for issue in self.client.issues))
        self.assertTrue(all(issue['assignee_id'] == 'software-engineer' for issue in self.client.issues))

    def test_squad_only_batch_needs_no_agent_lookup(self):
        self.client.agents.clear()
        self.seed(True, [CASES[0]])
        self.assertNotIn(('agent', 'list'), self.client.calls)

    def test_prefixed_pilot_selects_only_its_own_squad_owner_and_reviewer(self):
        catalog = pilot.Catalog('red')
        cases = [c for c in CASES if c['id'] in ('P11', 'P12')]
        for roster in (self.client.agents, self.client.squads):
            roster.extend([{'name': 'red-' + a['name'], 'id': a['id'] + '-red'} for a in roster])
        squad = next(s for s in self.client.squads if s['name'] == 'red-Software Delivery Squad')
        squad['name'] = 'red-Delivery'
        squad['leader_id'] = 'lead-red'
        custom = {'software-delivery': 'Delivery'}
        with contextlib.redirect_stdout(io.StringIO()):
            report = pilot.seed(self.client, 'red-v1', 'project-test', self.root, cases, True, custom, catalog)
        self.assertEqual(report[0]['agent_id'], 'software-engineer-red')
        self.assertEqual(report[0]['reviewer_id'], 'test-code-review-engineer-red')
        self.assertEqual(report[1]['squad_id'], squad['id'])
        with self.assertRaisesRegex(pilot.PilotError, 'ownership'):
            pilot.launch(self.client, 'red-v1', 'project-test', 'P11', True, self.root)
        pilot.launch(self.client, 'red-v1', 'project-test', 'P11', True, self.root, catalog=catalog)
        self.assertEqual([i['status'] for i in self.client.issues], ['todo', 'backlog'])
        pilot.launch(self.client, 'red-v1', 'project-test', 'P12', True, self.root, custom, catalog)
        self.assertEqual(self.client.issues[1]['status'], 'todo')

    def test_overlapping_prefix_and_custom_base_cannot_target_another_squad(self):
        self.client.agents.append({'id': 'blue-lead', 'name': 'blue-Lead'})
        self.client.squads.append({'name': 'blue-dev-Delivery', 'id': 'squad-42', 'leader_id': 'blue-dev-lead'})
        with self.assertRaisesRegex(pilot.PilotError, 'leader'):
            pilot.seed(self.client, 'blue.v1', 'project-test', self.root, [CASES[3]], True,
                       {'software-delivery': 'dev-Delivery'}, pilot.Catalog('blue'))
        self.assertFalse(self.client.issues)

    def test_overlapping_prefixes_and_batches_do_not_share_ticket_identity(self):
        self.assertEqual(pilot.batch_name(pilot.Catalog(), 'pilot-v2'), 'pilot-v2')
        batches = {pilot.batch_name(pilot.Catalog(prefix), batch) for prefix, batch in
                   [('', 'blue-dev-v1'), ('blue', 'dev-v1'), ('blue-dev', 'v1')]}
        self.assertEqual(len(batches), 3)

    def test_batch_tracks_both_prefixes_without_changing_existing_identities(self):
        self.assertEqual(pilot.batch_name(pilot.Catalog('GC', 'GC-'), 'v1'), 'GC.v1')
        self.assertEqual(pilot.batch_name(pilot.Catalog('GC', 'Platform'), 'v1'), 'GC.Platform.v1')
        pairs = [('GC', 'Platform'), ('GC', 'Other'), ('Other', 'Platform'), ('', 'Platform'),
                 ('GC', ''), ('GC', 'GC'), ('', '')]
        self.assertEqual(len({pilot.batch_name(pilot.Catalog(*p), 'v1') for p in pairs}), len(pairs))

    def test_split_prefix_seed_and_launch_verify_the_agent_leader(self):
        catalog = pilot.Catalog('GC', 'Platform')
        batch = pilot.batch_name(catalog, 'demo')
        self.client.agents.extend([{'name': 'GC-' + a['name'], 'id': 'gc-' + a['id']}
                                   for a in self.client.agents])
        squad = {'name': 'Platform-Software Delivery Squad', 'id': 'platform-squad', 'leader_id': 'gc-lead'}
        self.client.squads.append(squad)
        cases = [c for c in CASES if c['id'] in ('P11', 'P12')]
        with self.assertRaisesRegex(pilot.PilotError, 'leader'):
            pilot.seed(self.client, batch, 'project-test', self.root, cases, True,
                       catalog=pilot.Catalog('', 'Platform'))
        self.assertFalse(self.client.issues)
        with contextlib.redirect_stdout(io.StringIO()):
            report = pilot.seed(self.client, batch, 'project-test', self.root, cases, True, catalog=catalog)
        self.assertEqual(report[0]['agent_id'], 'gc-software-engineer')
        self.assertEqual(report[0]['reviewer_id'], 'gc-test-code-review-engineer')
        self.assertEqual(report[1]['squad_id'], 'platform-squad')
        squad['leader_id'] = 'lead'
        with self.assertRaisesRegex(pilot.PilotError, 'GC-Lead'):
            pilot.launch(self.client, batch, 'project-test', 'P12', True, self.root, catalog=catalog)
        self.assertEqual(self.client.issues[1]['status'], 'backlog')
        squad['leader_id'] = 'gc-lead'
        pilot.launch(self.client, batch, 'project-test', 'P12', True, self.root, catalog=catalog)
        self.assertEqual(self.client.issues[1]['status'], 'todo')

    def test_ambiguous_pair_reviewer_stops_mixed_batch_before_writes(self):
        reviewer = next(a for a in self.client.agents if a['id'] == 'test-code-review-engineer')
        self.client.agents.append({**reviewer, 'id': 'other'})
        with self.assertRaisesRegex(pilot.PilotError, 'exactly one agent'):
            self.seed(True)
        self.assertFalse(self.client.issues)

    def test_pair_requires_distinct_and_unchanged_reviewer(self):
        reviewer = next(a for a in self.client.agents if a['id'] == 'test-code-review-engineer')
        reviewer['id'] = 'software-engineer'
        with self.assertRaisesRegex(pilot.PilotError, 'different agent'):
            self.seed(True)
        reviewer['id'] = 'first'
        self.seed(True)
        reviewer['id'] = 'second'
        with self.assertRaisesRegex(pilot.PilotError, 'reviewer'):
            pilot.launch(self.client, 'fresh-v5', 'project-test', 'P11', True, Path('/runtime/pilots'))
        self.assertFalse(any(call[:2] == ('issue', 'status') for call in self.client.calls))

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
        with self.assertRaisesRegex(pilot.PilotError, 'wrong owner type'):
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
        self.client.squads.pop()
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

    def test_truncated_results_are_not_absence(self):
        with self.assertRaises(pilot.PilotError):
            pilot.collection({'issues': [], 'has_more': True}, 'issues')

    def test_closure_fixtures_distinguish_old_failure_from_new_regression(self):
        destination = pilot.init_fixtures(self.root, 'closure')
        original = runpy.run_path(str(destination / 'P11/size_filter.py'))['within_limit']
        self.assertEqual(original([0], 0), [])
        self.assertEqual(original([8], 8), [])
        for case in ('P12', 'P13'):
            directory = destination / case
            self.assertEqual((directory / 'v1.py').read_bytes(), (destination / 'P11/size_filter.py').read_bytes())
            author = subprocess.run([sys.executable, '-B', '-m', 'unittest'], cwd=directory,
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(author.returncode, 0, author.stderr)
            repaired = runpy.run_path(str(directory / 'size_filter.py'))['within_limit']
            self.assertEqual(repaired([0], 0), [0])
            self.assertEqual(repaired([8], 8), [8])
            distinct_case = [5, -1, 1, 5]
            expected = [5, 1, 5]
            self.assertEqual(original(distinct_case, 8), expected)
            self.assertEqual(repaired(distinct_case, 8) == expected, case == 'P12')


if __name__ == '__main__':
    unittest.main()
