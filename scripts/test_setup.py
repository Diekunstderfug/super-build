"""Unified setup checks with a fake CLI and mocked host provisioning."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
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
        patch.object(setup.install_multica, 'BUNDLE', checkout / 'build' / 'multica').start()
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

    def invoke(self, *args, **env_extra):
        buf = io.StringIO()
        with patch.dict(os.environ, env_extra), patch.object(sys, 'argv', ['setup.py', '--config', str(self.config_file), *args]), contextlib.redirect_stdout(buf):
            setup.main()
        return buf.getvalue()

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
        with patch.object(setup.bootstrap_tools, 'install', side_effect=setup.bootstrap_tools.BootstrapError('offline')):
            with self.assertRaises(setup.bootstrap_tools.BootstrapError):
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

    def test_example_config_parses_with_safe_defaults(self):
        data, args, profiles, _, _ = setup.config(REPO_ROOT / 'setup.example.toml')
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
        target = setup.bootstrap_tools.target(tool_root, False)
        target.parent.mkdir(parents=True)
        target.write_text('not a directory', encoding='utf-8')
        with patch.object(setup.bootstrap_tools.sys, 'platform', 'linux'), \
             patch.object(setup.bootstrap_tools.sys, 'version_info', (3, 12, 0)):
            with self.assertRaisesRegex(setup.bootstrap_tools.BootstrapError, 'not a directory'):
                setup.bootstrap_tools.install(tool_root, False)


if __name__ == '__main__':
    unittest.main()
