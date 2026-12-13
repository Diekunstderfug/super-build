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
from catalog import SKILLS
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
            self.assertEqual((len(before['agents']), len(before['skills']), len(before['squads'])), (10, len(SKILLS), 2))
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
        self.assertEqual({path.name for path in base.iterdir()}, set(SKILLS))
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
        self.assertEqual(args.model_map, {})
        self.assertEqual(args.thinking_map, {})
        self.assertIsNone(args.max_concurrent_tasks)
        self.assertEqual(args.runtime_concurrency, {})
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

    def test_v13_model_thinking_and_concurrency_plan_apply_snapshot_doctor_and_legacy(self):
        header = (
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        for bad_snippet, pattern in (
            ('model_map="bad"\n', 'model_map must be a table'),
            ('[model_map]\nunknown="gpt-5.4"\n', 'Unknown role in model_map'),
            ('[model_map]\nlead=" "\n', 'Model for role lead'),
            ('[thinking_map]\nlead="VERY HIGH"\n', 'Invalid thinking level'),
            ('[thinking_map]\nlead=true\n', 'Invalid thinking level'),
            ('[runtime_concurrency]\nruntime-1=0\n', 'Runtime concurrency limit'),
            ('[runtime_concurrency]\nruntime-1=51\n', 'Runtime concurrency limit'),
            ('[runtime_concurrency]\nruntime-1=true\n', 'Runtime concurrency limit'),
            ('[runtime_concurrency]\nruntime-1="bad"\n', 'Runtime concurrency limit'),
        ):
            with self.subTest(bad_snippet=bad_snippet):
                text = (bad_snippet + header) if not bad_snippet.startswith('[') else (header + bad_snippet)
                self.config_file.write_text(text)
                with self.assertRaisesRegex(ValueError, pattern):
                    self.invoke('--remote-only', '--plan')

        for bad_mct in ('true', '0', '51', '"bad"'):
            with self.subTest(bad_mct=bad_mct):
                self.config_file.write_text(header.replace('update_existing=true\n', f'update_existing=true\nmax_concurrent_tasks={bad_mct}\n'))
                with self.assertRaisesRegex(ValueError, 'max_concurrent_tasks'):
                    self.invoke('--remote-only', '--plan')

        # Unset 0.13.0+ options remain compatible with 0.7.1 CLI and omitted server fields.
        self.config_file.write_text(header)
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.7.1', 'OMIT_V13_FIELDS': '1'}):
            self.invoke('--remote-only', '--plan')
            self.invoke('--remote-only', '--apply')
            self.invoke('--remote-only', '--doctor')

        # Seed prior state with existing runtime cap and prior agent model to verify .before.json snapshot.
        self.db.write_text(json.dumps({
            'skills': [],
            'agents': [{
                'id': 'agent-1', 'name': 'Lead', 'runtime_id': 'runtime-1',
                'description': 'old', 'instructions': 'old', 'model': 'old-model',
                'thinking_level': 'low', 'max_concurrent_tasks': 2, 'skills': [],
            }],
            'squads': [],
            'runtimes': [
                {'id': 'runtime-1', 'name': 'Local', 'max_concurrent_tasks': 9},
                {'id': 'runtime-2', 'name': 'GPU'},
            ],
            'writes': 0,
        }))
        v13_toml = (
            '[multica]\nworkspace_id="workspace-1"\nruntime_id="runtime-1"\n'
            'squad_profiles=["software-delivery"]\nupdate_existing=true\nmax_concurrent_tasks=4\n'
            '[model_map]\nlead="claude-opus-4-7"\nsoftware-engineer="gpt-5.4"\n'
            '[thinking_map]\nlead="high"\nverifier="xhigh"\n'
            '[runtime_concurrency]\nruntime-1=3\nruntime-2=5\n'
            f'[host]\nlocal_runtime_ids=[]\nresearch=false\ntool_root="{self.folder / "tools"}"\n'
        )
        self.config_file.write_text(v13_toml)

        # Legacy 0.7.1 CLI fails closed on --plan and --doctor when 0.13.0+ options are configured.
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.7.1'}):
            with self.assertRaisesRegex(setup.install_multica.InstallError, '0.13.0'):
                self.invoke('--remote-only', '--plan')
            with self.assertRaisesRegex(setup.install_multica.InstallError, '0.13.0'):
                self.invoke('--remote-only', '--doctor')
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

        # --plan is read-only and reports all 4 options in JSON output.
        plan_buf = io.StringIO()
        with patch.object(sys, 'argv', ['setup.py', '--config', str(self.config_file), '--remote-only', '--plan']), contextlib.redirect_stdout(plan_buf):
            setup.main()
        plan_text = plan_buf.getvalue()
        plan_json = json.loads(plan_text[plan_text.index('{\n'):plan_text.rindex('}\n') + 1])
        self.assertEqual(plan_json['model_map'], {'lead': 'claude-opus-4-7', 'software-engineer': 'gpt-5.4'})
        self.assertEqual(plan_json['thinking_map'], {'lead': 'high', 'verifier': 'xhigh'})
        self.assertEqual(plan_json['max_concurrent_tasks'], 4)
        self.assertEqual(plan_json['runtime_concurrency'], {'runtime-1': 3, 'runtime-2': 5})
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

        before_snapshots = set((setup.ROOT / '.multica/setup').glob('*.before.json'))
        self.invoke('--remote-only', '--apply')
        new_snapshots = set((setup.ROOT / '.multica/setup').glob('*.before.json')) - before_snapshots
        self.assertEqual(len(new_snapshots), 1)
        snap = json.loads(next(iter(new_snapshots)).read_text())
        snap_rt = {r['id']: r['max_concurrent_tasks'] for r in snap['runtimes']}
        self.assertEqual(snap_rt, {'runtime-1': 9, 'runtime-2': None})
        snap_lead = next(a for a in snap['agents'] if a['name'] == 'Lead')
        self.assertEqual(snap_lead['model'], 'old-model')
        self.assertEqual(snap_lead['thinking_level'], 'low')
        self.assertEqual(snap_lead['max_concurrent_tasks'], 2)

        applied_db = json.loads(self.db.read_text())
        by_name = {a['name']: a for a in applied_db['agents']}
        self.assertEqual(by_name['Lead']['model'], 'claude-opus-4-7')
        self.assertEqual(by_name['Software Engineer']['model'], 'gpt-5.4')
        self.assertEqual(by_name['Lead']['thinking_level'], 'high')
        self.assertEqual(by_name['Verifier']['thinking_level'], 'xhigh')
        self.assertTrue(all(a['max_concurrent_tasks'] == 4 for a in applied_db['agents']))
        self.assertEqual({r['id']: r.get('max_concurrent_tasks') for r in applied_db['runtimes']}, {'runtime-1': 3, 'runtime-2': 5})

        # Repeat --apply makes zero additional writes, and --doctor passes.
        self.invoke('--remote-only', '--apply')
        self.assertEqual(json.loads(self.db.read_text()), applied_db)
        self.invoke('--remote-only', '--doctor')

        # Drift in model, thinking_level, agent max_concurrent_tasks, or runtime_concurrency is caught by --doctor.
        for mutate, err_pat in (
            (lambda d: next(a for a in d['agents'] if a['name'] == 'Lead').update(model='drifted'), 'Cannot verify model'),
            (lambda d: next(a for a in d['agents'] if a['name'] == 'Verifier').update(thinking_level='low'), 'Cannot verify thinking_level'),
            (lambda d: next(a for a in d['agents'] if a['name'] == 'Scout').update(max_concurrent_tasks=6), 'Cannot verify max_concurrent_tasks'),
            (lambda d: next(r for r in d['runtimes'] if r['id'] == 'runtime-1').update(max_concurrent_tasks=7), 'Cannot verify runtime concurrency'),
        ):
            drifted = json.loads(json.dumps(applied_db))
            mutate(drifted)
            self.db.write_text(json.dumps(drifted))
            with self.assertRaisesRegex(setup.install_multica.InstallError, err_pat):
                self.invoke('--remote-only', '--doctor')

        # Clearing runtime-2 concurrency via "none" is detected by --doctor before apply and reconciled by --apply.
        self.db.write_text(json.dumps(applied_db))
        self.config_file.write_text(v13_toml.replace('runtime-2=5', 'runtime-2="none"'))
        with self.assertRaisesRegex(setup.install_multica.InstallError, 'Cannot verify runtime concurrency'):
            self.invoke('--remote-only', '--doctor')
        self.invoke('--remote-only', '--apply')
        self.invoke('--remote-only', '--doctor')
        rt_final = {r['id']: r for r in json.loads(self.db.read_text())['runtimes']}
        self.assertEqual(rt_final['runtime-1']['max_concurrent_tasks'], 3)
        self.assertNotIn('max_concurrent_tasks', rt_final['runtime-2'])

    def test_direct_skill_sync_snapshot_doctor_and_concurrent_revision_conflict(self):
        self.invoke('--remote-only', '--apply')
        baseline = json.loads(self.db.read_text())
        mc = next(s for s in baseline['skills'] if s['name'] == 'multica-collab')
        expected_files = setup.install_multica.prepare.skill_files(setup.ROOT, 'multica-collab')
        self.assertEqual({f['path'] for f in mc['files']}, set(expected_files) - {'SKILL.md'})
        self.assertEqual(mc['revision'], len(expected_files))
        self.assertTrue(mc.get('description'))

        # Mutate 1 supporting file + add obsolete file; --doctor catches drift, --apply reconciles with .before.json revision snapshot.
        mc['files'][0]['content'] = '# drifted\n'
        mc['files'].append({'id': 'file-777', 'skill_id': mc['id'], 'path': 'references/extra.md', 'content': '# extra\n'})
        self.db.write_text(json.dumps(baseline))
        with self.assertRaisesRegex(setup.install_multica.InstallError, 'contents differ'):
            self.invoke('--remote-only', '--doctor')

        before_snaps = set((setup.ROOT / '.multica/setup').glob('*.before.json'))
        self.invoke('--remote-only', '--apply')
        new_snaps = set((setup.ROOT / '.multica/setup').glob('*.before.json')) - before_snaps
        self.assertEqual(len(new_snaps), 1)
        snap = json.loads(next(iter(new_snaps)).read_text())
        snap_mc = next(s for s in snap['skills'] if s['name'] == 'multica-collab')
        self.assertEqual(snap_mc['revision'], mc['revision'])
        self.assertTrue(snap_mc.get('description'))
        self.invoke('--remote-only', '--doctor')

        # Concurrent revision bump between skill get and update fails closed without overwriting remote edit.
        drifted = json.loads(self.db.read_text())
        rp = next(s for s in drifted['skills'] if s['name'] == 'review-paper')
        rp['description'] = 'drifted description'
        self.db.write_text(json.dumps(drifted))
        marker = self.folder / 'setup-bump'
        with patch.dict(os.environ, {'CONCURRENT_BUMP_ON_OP': 'review-paper:update', 'CONCURRENT_BUMP_MARKER': str(marker)}):
            with self.assertRaises(setup.install_multica.InstallError):
                self.invoke('--remote-only', '--apply')
        after = next(s for s in json.loads(self.db.read_text())['skills'] if s['name'] == 'review-paper')
        self.assertEqual(after['description'], 'mid-sync concurrent edit')


if __name__ == '__main__':
    unittest.main()
