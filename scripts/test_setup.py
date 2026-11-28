"""Unified setup checks with a fake CLI and mocked host provisioning."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import setup
from test_install_multica import FAKE


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        checkout = self.folder / 'checkout'
        shutil.copytree(setup.ROOT / 'skills', checkout / 'skills')
        self.addCleanup(patch.stopall)
        patch.object(setup, 'ROOT', checkout).start()
        self.config_file = self.folder / 'setup.toml'
        self.config_file.write_text('[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
                                    'squad_profiles=["software-delivery","open-research"]\nupdate_existing=true\n'
                                    '[host]\nlocal_runtime_ids=["runtime-1"]\nresearch=false\n'
                                    f'tool_root="{self.folder / "tools"}"\n')
        fake = self.folder / 'multica'
        fake.write_text(FAKE); fake.chmod(0o755)
        self.db = self.folder / 'db.json'
        patch.dict(os.environ, {'PATH': str(self.folder) + os.pathsep + os.environ['PATH'], 'FAKE_DB': str(self.db)}).start()

    def invoke(self, *args):
        with patch.object(sys, 'argv', ['setup.py', '--config', str(self.config_file), *args]), contextlib.redirect_stdout(io.StringIO()):
            setup.main()

    def test_plan_never_provisions_or_writes_remote_objects(self):
        with patch.object(setup.bootstrap_tools, 'install') as install:
            self.invoke('--plan')
            install.assert_not_called()
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

    def test_apply_then_doctor_and_idempotent_refresh(self):
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')
            before = json.loads(self.db.read_text())
            self.assertEqual((len(before['agents']), len(before['skills']), len(before['squads'])), (9, 13, 2))
            self.invoke('--apply')
            self.assertEqual(json.loads(self.db.read_text()), before)
        with patch.object(setup.bootstrap_tools, 'doctor', return_value={'state': 'host-checked'}):
            self.invoke('--doctor')
        self.assertEqual(json.loads(self.db.read_text()), before)

    def test_host_failure_prevents_workspace_mutation(self):
        with patch.object(setup.bootstrap_tools, 'install', side_effect=setup.bootstrap_tools.BootstrapError('offline')):
            with self.assertRaises(setup.bootstrap_tools.BootstrapError):
                self.invoke('--apply')
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

    def test_unmapped_remote_runtime_is_rejected(self):
        self.config_file.write_text(self.config_file.read_text().replace('local_runtime_ids=["runtime-1"]', 'local_runtime_ids=[]'))
        with self.assertRaisesRegex(ValueError, 'declared local'):
            self.invoke('--plan')
        self.assertFalse(self.db.exists())

    def test_native_collision_requires_explicit_update(self):
        base = self.folder / 'skills'
        (base / 'ub-coding').mkdir(parents=True)
        (base / 'ub-coding/SKILL.md').write_text('custom')
        with self.assertRaisesRegex(ValueError, 'differs'):
            setup.native_plan({'native': {'skill_directories': [str(base)]}, 'multica': {'update_existing': False}})

    def test_native_update_keeps_backup_outside_discovery_directory(self):
        base = self.folder / 'native-skills'
        (base / 'ub-coding').mkdir(parents=True)
        (base / 'ub-coding/SKILL.md').write_text('custom instruction')
        self.config_file.write_text(self.config_file.read_text() + f'\n[native]\nskill_directories=["{base}"]\n')
        backup_root = setup.ROOT / '.multica/setup/native-backups'
        before = set(backup_root.glob('*/ub-coding/SKILL.md'))
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--host-only', '--apply')
        backups = set(backup_root.glob('*/ub-coding/SKILL.md')) - before
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups.pop().read_text(), 'custom instruction')
        self.assertEqual(len(list(base.iterdir())), 13)
        self.assertIn('name: ub-coding', (base / 'ub-coding/SKILL.md').read_text())

    def test_remote_only_skips_host_tools_native_skills_and_runtime_context(self):
        self.db.write_text(json.dumps({
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-1'}, {'id': 'runtime-2'}, {'id': 'runtime-3'}],
            'writes': 0,
        }))
        seed = subprocess.run(
            [sys.executable, '-B', str(setup.Path(__file__).resolve().parent / 'install_multica.py'),
             '--workspace-id', 'workspace-1', '--runtime-id', 'runtime-1', '--squad-profile', 'software-delivery',
             '--runtime-map', 'software-engineer=runtime-2', '--runtime-map', 'systems-engineer=runtime-2', '--apply'],
            cwd=setup.Path(__file__).resolve().parents[1], env=os.environ, text=True, capture_output=True,
        )
        self.assertEqual(seed.returncode, 0, seed.stderr)
        native_dir = self.folder / 'native-skills'
        (native_dir / 'ub-coding').mkdir(parents=True)
        (native_dir / 'ub-coding/SKILL.md').write_text('custom untouched')
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery","rsi-loop"]\nupdate_existing=true\n'
            'preserve_existing_runtimes=true\n'
            '[runtime_map]\nsystems-engineer="runtime-3"\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
            f'[native]\nskill_directories=["{native_dir}"]\n'
        )
        with patch.object(setup.bootstrap_tools, 'install') as host_install, \
             patch.object(setup.bootstrap_tools, 'doctor') as host_doctor:
            self.invoke('--remote-only', '--plan')
            self.invoke('--remote-only', '--apply')
            self.invoke('--remote-only', '--doctor')
            host_install.assert_not_called()
            host_doctor.assert_not_called()
        db = json.loads(self.db.read_text())
        self.assertEqual(len(db['squads']), 2)
        self.assertEqual((native_dir / 'ub-coding/SKILL.md').read_text(), 'custom untouched')
        by_name = {a['name']: a for a in db['agents']}
        self.assertEqual(by_name['Lead']['runtime_id'], 'runtime-1')
        self.assertEqual(by_name['Software Engineer']['runtime_id'], 'runtime-2')
        self.assertEqual(by_name['Systems Engineer']['runtime_id'], 'runtime-3')
        self.assertTrue(all('Runtime tools provisioned' not in a['instructions'] for a in db['agents']))
        self.assertTrue(list((setup.ROOT / '.multica/setup').glob('*.before.json')))

    def test_remote_only_and_host_only_cannot_combine(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.invoke('--remote-only', '--host-only', '--plan')

    def test_preserve_existing_runtimes_requires_remote_only(self):
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\npreserve_existing_runtimes=true\n'
            f'[host]\nlocal_runtime_ids=["runtime-1"]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        with self.assertRaisesRegex(ValueError, '--remote-only'):
            self.invoke('--plan')
        self.assertFalse(self.db.exists())

    def test_remote_only_doctor_preserves_runtimes_with_update_existing_false_and_stripped_ids(self):
        self.db.write_text(json.dumps({
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-1'}, {'id': 'runtime-2'}, {'id': 'runtime-3'}],
            'writes': 0,
        }))
        seed = subprocess.run(
            [sys.executable, '-B', str(setup.Path(__file__).resolve().parent / 'install_multica.py'),
             '--workspace-id', 'workspace-1', '--runtime-id', 'runtime-1', '--squad-profile', 'software-delivery',
             '--runtime-map', 'software-engineer=runtime-2', '--runtime-map', 'systems-engineer=runtime-2', '--apply'],
            cwd=setup.Path(__file__).resolve().parents[1], env=os.environ, text=True, capture_output=True,
        )
        self.assertEqual(seed.returncode, 0, seed.stderr)
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id=" runtime-1 "\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\n'
            'preserve_existing_runtimes=true\n'
            '[runtime_map]\nsystems-engineer=" runtime-3 "\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        self.invoke('--remote-only', '--apply')
        # Now switch to update_existing=false and confirm read-only --doctor still succeeds.
        self.config_file.write_text(self.config_file.read_text().replace('update_existing=true', 'update_existing=false'))
        with patch.object(setup.bootstrap_tools, 'doctor') as host_doctor:
            self.invoke('--remote-only', '--doctor')
            host_doctor.assert_not_called()
        by_name = {a['name']: a['runtime_id'] for a in json.loads(self.db.read_text())['agents']}
        self.assertEqual(by_name['Lead'], 'runtime-1')
        self.assertEqual(by_name['Software Engineer'], 'runtime-2')
        self.assertEqual(by_name['Systems Engineer'], 'runtime-3')

    def test_example_config_parses_with_safe_defaults(self):
        repo_root = Path(__file__).resolve().parents[1]
        data, args, profiles, _, _ = setup.config(repo_root / 'setup.example.toml')
        self.assertIs(data['multica']['public_to_workspace'], False)
        self.assertIs(args.public_to_workspace, False)
        self.assertIs(args.update_existing, False)
        self.assertEqual(len(profiles), 6)

    def test_public_to_workspace_and_handoff_mode_plan_apply_and_doctor(self):
        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\n'
            'public_to_workspace="yes"\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        with self.assertRaisesRegex(ValueError, 'public_to_workspace must be a boolean'):
            self.invoke('--remote-only', '--plan')

        self.config_file.write_text(
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery","open-research"]\nupdate_existing=true\n'
            'public_to_workspace=true\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        plan_out = io.StringIO()
        with patch.object(sys, 'argv', ['setup.py', '--config', str(self.config_file), '--remote-only', '--plan']), contextlib.redirect_stdout(plan_out):
            setup.main()
        self.assertIn('"public_to_workspace": true', plan_out.getvalue())
        self.assertIn('Agent permissions: public_to (--public-to-workspace)', plan_out.getvalue())
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

        self.invoke('--remote-only', '--apply')
        db = json.loads(self.db.read_text())
        self.assertTrue(all(a['permission_mode'] == 'public_to' and a['invocation_targets'] == [{'target_type': 'workspace'}] for a in db['agents']))
        self.assertTrue(all(s['handoff_mode'] == 'leader' for s in db['squads']))
        self.invoke('--remote-only', '--doctor')

        # Squad handoff_mode drift to 'direct' is caught by --doctor and reconciled by --apply.
        db['squads'][0]['handoff_mode'] = 'direct'
        self.db.write_text(json.dumps(db))
        with self.assertRaisesRegex(ValueError, 'Squad configuration differs'):
            self.invoke('--remote-only', '--doctor')
        self.invoke('--remote-only', '--apply')
        self.assertEqual(json.loads(self.db.read_text())['squads'][0]['handoff_mode'], 'leader')
        self.invoke('--remote-only', '--doctor')

        # Agent permission drift back to 'private' is caught by --doctor and reconciled by --apply.
        db = json.loads(self.db.read_text())
        db['agents'][0]['permission_mode'] = 'private'
        db['agents'][0]['invocation_targets'] = []
        self.db.write_text(json.dumps(db))
        with self.assertRaisesRegex(setup.install_multica.InstallError, 'workspace invocation permissions'):
            self.invoke('--remote-only', '--doctor')
        self.invoke('--remote-only', '--apply')
        restored = json.loads(self.db.read_text())
        self.assertEqual(restored['agents'][0]['permission_mode'], 'public_to')
        self.assertEqual(restored['agents'][0]['invocation_targets'], [{'target_type': 'workspace'}])
        self.invoke('--remote-only', '--doctor')


if __name__ == '__main__':
    unittest.main()
