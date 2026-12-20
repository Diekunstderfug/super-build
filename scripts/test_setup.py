"""Unified setup checks with a fake CLI and mocked host provisioning."""
import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import setup
from catalog import SKILLS
from test_install_multica import FAKE

REPO_ROOT = Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        checkout = self.folder / 'checkout'
        for sub in ('agents', 'squads', 'skills'):
            shutil.copytree(REPO_ROOT / sub, checkout / sub)
        self.addCleanup(patch.stopall)
        patch.object(setup, 'ROOT', checkout).start()
        patch.object(setup.install_multica, 'ROOT', checkout).start()
        self.config_file = self.folder / 'setup.toml'
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery","open-research"]\nupdate_existing=true\n'
            '[host]\nlocal_runtime_ids=["runtime-1"]\nresearch=false\n'
            f'tool_root="{self.folder / "tools"}"\n'
        )
        fake = self.folder / 'multica'
        fake.write_text(FAKE, encoding='utf-8')
        fake.chmod(0o755)
        self.db = self.folder / 'db.json'
        patch.dict(os.environ, {'PATH': str(self.folder) + os.pathsep + os.environ['PATH'], 'FAKE_DB': str(self.db)}).start()

    def invoke(self, *args, default_config=False, **env_extra):
        buf = io.StringIO()
        config = [] if default_config else ['--config', str(self.config_file)]
        with patch.dict(os.environ, env_extra), patch.object(sys, 'argv', ['setup.py', *config, *args]), contextlib.redirect_stdout(buf):
            setup.main()
        return buf.getvalue()

    def test_prefixed_setup_doctor_and_content_only_refresh_select_the_same_team(self):
        self.config_file.write_text(self.config_file.read_text().replace(
            '[multica]', '[multica]\nprefix="GC"\nsquad_prefix="Platform"'))
        _, args, *_ = setup.config(self.config_file, prefix='Other')
        self.assertEqual(args.catalog.squad_prefix, 'Platform')
        self.assertEqual(args.catalog.agents['lead'][0], 'Other-Lead')
        plan = self.invoke('--remote-only', '--plan', '--squad-prefix', '')
        self.assertIn('Agent prefix: GC', plan)
        self.assertIn('Squad prefix: (none)', plan)
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)
        self.invoke('--remote-only', '--apply')
        expected = json.loads(self.db.read_text())
        self.assertEqual([s['name'] for s in expected['squads']],
                         ['Platform-Software Delivery Squad', 'Platform-Open Research Squad'])
        self.assertTrue(all(a['name'].startswith('GC-') for a in expected['agents']))
        self.invoke('--remote-only', '--doctor')
        stale = copy.deepcopy(expected)
        stale['agents'][0]['instructions'] = 'old'
        stale['squads'][1]['handoff_mode'] = 'leader'
        self.db.write_text(json.dumps(stale))
        with self.assertRaisesRegex(ValueError, 'GC-Lead.*Platform-Open Research Squad'):
            self.invoke('--content-only', '--doctor')
        with self.assertRaisesRegex(setup.install_multica.InstallError, 'leader'):
            self.invoke('--content-only', '--apply', '--prefix', 'wrong')
        self.assertEqual(json.loads(self.db.read_text()), stale)
        plan = self.invoke('--content-only', '--plan')
        self.assertIn('GC-Lead', plan)
        self.assertIn('Platform-Open Research Squad', plan)
        self.invoke('--content-only', '--apply')
        expected['writes'] += 2
        self.assertEqual(json.loads(self.db.read_text()), expected)
        self.invoke('--content-only', '--doctor')
        latest = sorted((setup.ROOT / '.multica/setup').glob('*.before.json'))[-1]
        snapshot = json.loads(latest.read_text())
        self.assertEqual((snapshot['prefix'], snapshot['squad_prefix']), ('GC', 'Platform'))
        self.assertEqual(snapshot['squads'], stale['squads'])

    def test_plan_never_provisions_or_writes_remote_objects(self):
        with patch.object(setup.bootstrap_tools, 'install') as install:
            self.invoke('--plan')
            install.assert_not_called()
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

    def test_apply_then_doctor_and_single_pass_noop_refresh(self):
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')
            before = json.loads(self.db.read_text())
            self.assertEqual((len(before['agents']), len(before['skills']), len(before['squads'])), (10, len(SKILLS), 2))

            # Second --apply is a 0-write, 0-snapshot, single-pass no-op (~45 reads instead of ~238!)
            snaps_before = set((setup.ROOT / '.multica/setup').glob('*.before.json'))
            read_log = self.folder / 'noop-reads.json'
            self.invoke('--apply', FAKE_READ_LOG=str(read_log))
            self.assertEqual(json.loads(self.db.read_text()), before)
            self.assertEqual(set((setup.ROOT / '.multica/setup').glob('*.before.json')), snaps_before)
            reads = json.loads(read_log.read_text())['reads']
            self.assertLessEqual(reads, 60, f'Expected single-pass preflight (<=60 reads), got {reads}')

        with patch.object(setup.bootstrap_tools, 'doctor', return_value={'state': 'host-checked'}):
            self.invoke('--doctor')
        self.assertEqual(json.loads(self.db.read_text()), before)

    def test_cli_update_existing_flag_overrides_toml_false(self):
        self.config_file.write_text(self.config_file.read_text().replace('update_existing=true', 'update_existing=false'))
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')
            with self.assertRaisesRegex(setup.install_multica.InstallError, 'Existing names found'):
                self.invoke('--apply')
            out = self.invoke('--update-existing', '--apply')
            self.assertIn('zero changes applied', out)

    def test_auto_discovers_workspace_runtime_and_local_runtime_ids(self):
        self.config_file.write_text(
            '[multica]\nsquad_profiles=["software-delivery"]\nupdate_existing=true\n'
            f'[host]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            out = self.invoke('--apply')
            self.assertIn('Workspace: workspace-1', out)
            self.assertIn('Runtime: runtime-1', out)

    def test_host_failure_prevents_workspace_mutation(self):
        with (
            patch.object(setup.bootstrap_tools, 'install', side_effect=setup.bootstrap_tools.BootstrapError('offline')),
            self.assertRaises(setup.bootstrap_tools.BootstrapError),
        ):
            self.invoke('--apply')
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

    def test_unmapped_remote_runtime_is_rejected(self):
        self.config_file.write_text(self.config_file.read_text() + '\n[runtime_map]\nsoftware-engineer="runtime-2"\n')
        with self.assertRaisesRegex(ValueError, 'local to this host'):
            self.invoke('--plan')

    def test_native_collision_and_backup_on_replace(self):
        native_dir = self.folder / 'native'
        (native_dir / 'plan-work').mkdir(parents=True)
        (native_dir / 'plan-work' / 'SKILL.md').write_text('old\n')
        self.config_file.write_text(
            self.config_file.read_text().replace('update_existing=true', 'update_existing=false')
            + f'\n[native]\nskill_directories=["{native_dir}"]\n'
        )
        with self.assertRaisesRegex(ValueError, 'Native skill differs'):
            self.invoke('--host-only', '--plan')

        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--host-only', '--update-existing', '--apply')
        backups = list((setup.ROOT / '.multica/setup/native-backups').glob('*/plan-work/SKILL.md'))
        self.assertEqual(len(backups), 1)

    def test_remote_only_and_preserve_existing_runtimes(self):
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\npreserve_existing_runtimes=true\n'
            f'[host]\nlocal_runtime_ids=["runtime-1"]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        with self.assertRaisesRegex(ValueError, 'preserve_existing_runtimes requires --remote-only'):
            self.invoke('--plan')
        self.invoke('--remote-only', '--apply')
        self.invoke('--remote-only', '--doctor')

    def test_content_only_refresh_preserves_workspace_settings_and_runtime_prompts(self):
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')
        expected = json.loads(self.db.read_text())
        lead = next(a for a in expected['agents'] if a['name'] == 'Lead')
        self.assertIn('Runtime tools provisioned', lead['instructions'])
        lead.update(description='Local coordinator', model='custom-model', thinking_level='xhigh', max_concurrent_tasks=7)
        lead['skills'].append('custom-skill')
        scout = next(a for a in expected['agents'] if a['name'] == 'Scout')
        scout.update(runtime_id='runtime-2', instructions=(setup.ROOT / 'build/multica/agents/scout.md').read_text())
        next(a for a in expected['agents'] if a['name'] == 'Advisor')['runtime_id'] = None
        squad, second = expected['squads']
        squad['members'].extend([
            {'member_type': 'member', 'member_id': 'human', 'role': 'observer'},
            {'member_type': 'agent', 'member_id': scout['id'], 'role': 'guest'},
        ])
        squad['members'][0]['role'] = 'custom role'
        skill = next(s for s in expected['skills'] if s['files'])

        before = copy.deepcopy(expected)
        old_skill = next(s for s in before['skills'] if s['id'] == skill['id'])
        old_skill['content'] = old_skill['files'][0]['content'] = 'stale'
        for agent in before['agents']:
            if agent['id'] in (lead['id'], scout['id']):
                agent['instructions'] = 'stale\n' + agent['instructions']
        before['squads'][0]['instructions'] = 'stale'
        before['squads'][1]['handoff_mode'] = 'leader'
        self.db.write_text(json.dumps(before))
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nsquad_profiles=["software-delivery","open-research"]\n'
            'public_to_workspace=true\nmax_concurrent_tasks=3\n'
            '[runtime_map]\nlead="runtime-2"\n[model_map]\nlead="ignored"\n[thinking_map]\nlead="low"\n'
            '[runtime_concurrency]\nruntime-1=2\n'
            f'[native]\nskill_directories=["{self.folder / "native"}"]\n'
        )
        for module, method in ((setup.bootstrap_tools, 'install'), (setup.bootstrap_tools, 'doctor'),
                               (setup, 'native_plan'), (setup, '_discover_local_runtimes')):
            patch.object(module, method, side_effect=AssertionError(method)).start()

        state_dir = setup.ROOT / '.multica/setup'
        snapshots = set(state_dir.glob('*.before.json'))
        plan = self.invoke('--content-only', '--plan')
        self.assertIn('skill bindings for Lead', plan)
        self.assertNotIn('ignored', plan)
        for summary in ('skills create=0 update=1', 'agents create=0 update=2', 'squads create=0 update=2'):
            self.assertIn(summary, plan)
        with self.assertRaisesRegex(ValueError, 'handoff_mode.*direct'):
            self.invoke('--content-only', '--doctor')
        self.assertEqual(json.loads(self.db.read_text()), before)
        self.assertEqual(set(state_dir.glob('*.before.json')), snapshots)

        with patch.object(setup.install_multica, 'cli', wraps=setup.install_multica.cli) as cli:
            self.invoke('--content-only', '--apply')
        commands = [call.args[1] for call in cli.call_args_list]
        writes = [c for c in commands if not setup.install_multica.is_read_only(c)]
        attachment = skill['files'][0]
        source = f'skills/{skill["name"]}'
        self.assertCountEqual(writes, [
            ['skill', 'files', 'upsert', skill['id'], '--path', attachment['path'], '--content-file',
             f'{source}/{attachment["path"]}', '--base-revision', str(skill['revision'])],
            ['skill', 'update', skill['id'], '--description', skill['description'], '--content-file',
             f'{source}/SKILL.md', '--base-revision', str(skill['revision'] + 1)],
            *[['agent', 'update', a['id'], '--instructions', a['instructions']] for a in (lead, scout)],
            *[['squad', 'update', s['id'], '--instructions', s['instructions'], '--handoff-mode', 'direct']
              for s in (squad, second)],
        ])
        for command in writes:
            kind = command[0]
            object_id = command[3] if command[1] == 'files' else command[2]
            later = commands[commands.index(command) + 1:]
            self.assertIn([kind, 'get', object_id], [c[:3] for c in later])

        skill['revision'] += 2
        expected['writes'] += len(writes)
        self.assertEqual(json.loads(self.db.read_text()), expected)
        new_snapshots = set(state_dir.glob('*.before.json')) - snapshots
        self.assertEqual(len(new_snapshots), 1)
        saved = json.loads(next(iter(new_snapshots)).read_text())
        self.assertEqual(saved['skills'], before['skills'])
        self.assertEqual(saved['squads'], before['squads'])
        self.assertEqual(saved['agents'], [
            {**a, 'skills': [{'skill_id': sid} for sid in a['skills']]} for a in before['agents']
        ])

        self.invoke('--content-only', '--doctor')
        self.config_file.rename(setup.ROOT / 'setup.local.toml')
        self.invoke('--content-only', '--apply', default_config=True)
        self.assertEqual(json.loads(self.db.read_text()), expected)
        self.assertEqual(set(state_dir.glob('*.before.json')), snapshots | new_snapshots)

    def test_content_only_never_falls_back_to_another_workspace(self):
        self.config_file.write_text('[multica]\n')
        with self.assertRaisesRegex(ValueError, 'workspace_id'):
            self.invoke('--content-only', '--apply')
        self.assertFalse(self.db.exists())

    def test_content_only_rejects_creation_and_deletion_before_any_writes(self):
        self.invoke('--remote-only', '--apply')
        baseline = json.loads(self.db.read_text())
        baseline['skills'][0]['content'] = 'also needs an update'
        for missing in ('skills', 'agents', 'squads', None):
            with self.subTest(missing=missing):
                db = copy.deepcopy(baseline)
                if missing:
                    db[missing].pop()
                else:
                    db['skills'][-1]['files'].append({'id': 'extra', 'path': 'local.md', 'content': 'keep'})
                self.db.write_text(json.dumps(db))
                reason = 'Missing' if missing else 'cannot delete.*local.md'
                with self.assertRaisesRegex(setup.install_multica.InstallError, reason):
                    self.invoke('--content-only', '--apply')
                self.assertEqual(json.loads(self.db.read_text()), db)

    def test_content_only_checks_actual_model_after_prompt_update(self):
        self.invoke('--remote-only', '--apply')
        db = json.loads(self.db.read_text())
        lead = next(a for a in db['agents'] if a['name'] == 'Lead')
        lead.update(instructions='previous prompt', model='pinned')
        self.db.write_text(json.dumps(db))
        original_cli = setup.install_multica.cli

        def change_model(args, command, **options):
            response = original_cli(args, command, **options)
            if command[:3] == ['agent', 'update', lead['id']]:
                state = json.loads(self.db.read_text())
                next(a for a in state['agents'] if a['id'] == lead['id'])['model'] = 'unexpected'
                self.db.write_text(json.dumps(state))
            return response

        with (
            patch.object(setup.install_multica, 'cli', side_effect=change_model),
            self.assertRaisesRegex(setup.install_multica.InstallError, 'Protected configuration.*Lead'),
        ):
            self.invoke('--content-only', '--apply')
        self.assertEqual(json.loads(self.db.read_text())['writes'], db['writes'] + 1)

    def test_example_config_parses_with_safe_defaults(self):
        data, args, profiles, root, _ = setup.config(REPO_ROOT / 'setup.example.toml')
        self.assertEqual(root, setup.bootstrap_tools.DEFAULT_ROOT)
        self.assertEqual(args.runtime_context, {})
        self.config_file.write_text('[host]\nresearch=false\n')
        self.assertEqual(setup.config(self.config_file)[3], root)
        context = setup._build_runtime_context(root, False)
        self.assertIn('.venv/bin/ruff', context)
        self.assertIn(str(setup.bootstrap_tools.target(root) / 'venv/bin'), context)
        self.assertIs(data['multica']['public_to_workspace'], False)
        self.assertIs(args.public_to_workspace, False)
        self.assertIs(args.update_existing, False)
        self.assertEqual(len(profiles), 6)

    def test_drift_detection_and_snapshot_reconciliation(self):
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\n'
            'public_to_workspace=true\nmax_concurrent_tasks=4\n'
            '[model_map]\nlead="claude-opus-4-7"\n'
            '[thinking_map]\nverifier="xhigh"\n'
            '[runtime_concurrency]\nruntime-1=3\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        self.invoke('--remote-only', '--apply')
        self.invoke('--remote-only', '--doctor')

        # A manual switch back to the platform default is drift even with the same leader.
        db = json.loads(self.db.read_text())
        db['squads'][0]['handoff_mode'] = 'leader'
        self.db.write_text(json.dumps(db))
        with self.assertRaisesRegex(ValueError, 'Software Delivery Squad.*handoff_mode.*direct'):
            self.invoke('--remote-only', '--doctor')
        self.assertEqual(json.loads(self.db.read_text()), db)

        db['agents'][0]['permission_mode'] = 'private'
        db['agents'][0]['invocation_targets'] = []
        db['runtimes'][0]['max_concurrent_tasks'] = 9
        self.db.write_text(json.dumps(db))
        with self.assertRaisesRegex(ValueError, 'Squad configuration differs'):
            self.invoke('--remote-only', '--doctor')

        snaps_before = set((setup.ROOT / '.multica/setup').glob('*.before.json'))
        self.invoke('--remote-only', '--apply')
        new_snaps = set((setup.ROOT / '.multica/setup').glob('*.before.json')) - snaps_before
        self.assertEqual(len(new_snaps), 1)
        self.assertEqual(json.loads(self.db.read_text())['squads'][0]['handoff_mode'], 'direct')
        self.invoke('--remote-only', '--doctor')

    def test_single_remote_runtime_mismatching_daemon_id_is_not_treated_as_local(self):
        self.db.write_text(json.dumps({
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-2', 'name': 'RemoteOnly', 'daemon_id': 'daemon-2'}],
            'writes': 0,
        }))
        for body in (
            '[multica]\nworkspace_id="workspace-1"\nsquad_profiles=["software-delivery"]\n[host]\nresearch=false\n',
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-2"\nsquad_profiles=["software-delivery"]\n[host]\nresearch=false\n',
        ):
            self.config_file.write_text(body)
            with self.assertRaises(ValueError):
                self.invoke('--plan', FAKE_DAEMON_ID='daemon-1')

    def test_apply_refreshes_workspace_plan_after_host_bootstrap(self):
        # First install workspace objects cleanly
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')

        # Trigger a mutation so --apply enters the update path, and concurrently bump a skill during host bootstrap.
        self.config_file.write_text(self.config_file.read_text() + '[model_map]\nlead="claude-sonnet-4-6"\n')

        def mutate_skill_during_bootstrap(*_):
            db = json.loads(self.db.read_text())
            db['skills'][0]['revision'] = int(db['skills'][0].get('revision', 1)) + 1
            db['skills'][0]['description'] = 'concurrently updated during host install'
            self.db.write_text(json.dumps(db))
            return {'state': 'host-checked'}

        with patch.object(setup.bootstrap_tools, 'install', side_effect=mutate_skill_during_bootstrap):
            self.invoke('--apply')
        with patch.object(setup.bootstrap_tools, 'doctor', return_value={'state': 'host-checked'}):
            self.invoke('--doctor')

    def test_bootstrap_non_directory_target_raises_bootstrap_error(self):
        tool_root = self.folder / 'file-tool-root'
        with (
            patch.object(setup.bootstrap_tools.sys, 'platform', 'linux'),
            patch.object(setup.bootstrap_tools.sys, 'version_info', (3, 12, 0)),
            patch.object(setup.bootstrap_tools, 'create_environment') as create,
        ):
            target = setup.bootstrap_tools.target(tool_root, False)
            target.parent.mkdir(parents=True)
            target.write_text('not a directory', encoding='utf-8')
            with self.assertRaisesRegex(setup.bootstrap_tools.BootstrapError, 'not a directory'):
                setup.bootstrap_tools.install(tool_root, False)
            create.assert_not_called()


if __name__ == '__main__':
    unittest.main()
