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
        output = io.StringIO()
        with patch.object(sys, 'argv', ['setup.py', '--config', str(self.config_file), *args]), contextlib.redirect_stdout(output):
            setup.main()
        return output.getvalue()

    def summary(self, *args):
        # Setup writes progress messages around the JSON report.
        text = self.invoke(*args)
        report, _ = json.JSONDecoder().raw_decode(text[text.index('{'):])
        return report

    def test_plan_never_provisions_or_writes_remote_objects(self):
        with patch.object(setup.bootstrap_tools, 'install') as install:
            plan = self.summary('--plan')
            install.assert_not_called()
        self.assertEqual(plan['squad_names']['software-delivery'], 'Software Delivery Squad')
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

    def test_plan_shows_selected_squad_names_with_shared_prefix(self):
        plan = self.summary('--plan', '--prefix', 'GC-')
        self.assertEqual(plan['prefix'], 'GC')
        self.assertEqual(plan['squad_prefix'], 'GC')
        self.assertEqual(plan['squads'], ['software-delivery', 'open-research'])
        self.assertEqual(plan['squad_names'], {'software-delivery': 'GC-Software Delivery Squad',
                                               'open-research': 'GC-Open Research Squad'})
        self.assertEqual(json.loads(self.db.read_text())['writes'], 0)

    def test_squad_prefix_override_is_independent_of_the_agent_prefix(self):
        self.config_file.write_text(self.config_file.read_text().replace(
            '[multica]', '[multica]\nprefix="GC"\nsquad_prefix="Platform"'))
        plan = self.summary('--plan', '--squad-prefix', 'Design')
        self.assertEqual(plan['prefix'], 'GC')
        self.assertEqual(plan['squad_names']['software-delivery'], 'Design-Software Delivery Squad')
        _, args, *_ = setup.config(self.config_file, prefix='Other')
        self.assertEqual(args.catalog.squad_prefix, 'Platform')
        self.assertEqual(args.catalog.agents['lead'][0], 'Other-Lead')
        _, args, *_ = setup.config(self.config_file, squad_prefix='')
        self.assertEqual(args.catalog.squad_name('software-delivery'), 'Software Delivery Squad')
        self.assertEqual(args.catalog.agents['lead'][0], 'GC-Lead')

    def test_apply_then_doctor_and_idempotent_refresh(self):
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')
            before = json.loads(self.db.read_text())
            self.assertEqual((len(before['agents']), len(before['skills']), len(before['squads'])), (9, 12, 2))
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

    def test_apply_reports_skipped_shared_skill_across_squads(self):
        skill = {'id': 'foreign', 'name': 'ub-review', 'created_by': 'other-user',
                 'content': 'workspace version', 'files': []}
        self.db.write_text(json.dumps({'skills': [skill], 'agents': [], 'squads': [],
                                       'runtimes': [{'id': 'runtime-1'}], 'writes': 0}))
        with patch.dict(os.environ, {'DENY_SKILL_ID': 'foreign'}), \
                patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            output = self.invoke('--apply', '--overwrite-skills', '--skip-uneditable-skills')
        self.assertEqual(output.count('Skipped shared skill ub-review'), 1)
        self.assertIn('Setup configured with skipped skills', output)
        installed = json.loads(self.db.read_text())
        self.assertEqual(installed['skills'][0], skill)
        self.assertEqual(len(installed['squads']), 2)
        reviewer = next(a for a in installed['agents'] if a['name'] == 'Test & Code Review Engineer')
        self.assertIn('foreign', reviewer['skills'])
        journal = next(p for p in (setup.ROOT / '.multica/setup').glob('*.json') if not p.name.endswith('.before.json'))
        skipped = json.loads(journal.read_text())['skipped_skills']
        self.assertEqual(skipped, {'ub-review': {'id': 'foreign', 'created_by': 'other-user',
                                                'reason': 'update permission denied'}})

    def test_separate_prefixes_scope_snapshot_refresh_and_doctor(self):
        self.config_file.write_text(self.config_file.read_text().replace(
            '[multica]', '[multica]\nprefix="ops"\nsquad_prefix="Platform"'))
        legacy = {'name': 'ops-ub-review', 'id': 'legacy', 'content': 'custom', 'files': []}
        self.db.write_text(json.dumps({'skills': [legacy], 'agents': [], 'squads': [],
                                       'runtimes': [{'id': 'runtime-1'}], 'writes': 0}))
        with patch.object(setup.bootstrap_tools, 'install', return_value={'state': 'host-checked'}):
            self.invoke('--apply')
        installed = json.loads(self.db.read_text())
        self.assertEqual(installed['skills'][0], legacy)
        self.assertEqual({s['name'] for s in installed['squads']},
                         {'Platform-Software Delivery Squad', 'Platform-Open Research Squad'})
        self.assertTrue(all(a['name'].startswith('ops-') for a in installed['agents']))
        _, args, profiles, _, _ = setup.config(self.config_file)
        path = self.folder / 'snapshot.json'
        setup.snapshot_managed(args, profiles, path)
        snapshot = json.loads(path.read_text())
        self.assertEqual(len(snapshot['skills']), 12)
        self.assertEqual({s['name'] for s in snapshot['skills']}, set(setup.SKILLS))
        self.assertEqual(snapshot['squad_prefix'], 'Platform')
        self.assertEqual({s['name'] for s in snapshot['squads']}, {s['name'] for s in installed['squads']})
        with patch.object(setup.bootstrap_tools, 'doctor', return_value={}):
            report = self.summary('--doctor')
            self.assertEqual(report['squad_prefix'], 'Platform')
            self.assertEqual(report['squad_names'], {'software-delivery': 'Platform-Software Delivery Squad',
                                                     'open-research': 'Platform-Open Research Squad'})
            installed['skills'] = [s for s in installed['skills'] if s['name'] != 'ub-review']
            self.db.write_text(json.dumps(installed))
            with self.assertRaisesRegex(ValueError, 'Missing skill: ub-review'):
                self.invoke('--doctor')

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
        self.assertEqual(len(list(base.iterdir())), 12)
        self.assertIn('name: ub-coding', (base / 'ub-coding/SKILL.md').read_text())


if __name__ == '__main__':
    unittest.main()
