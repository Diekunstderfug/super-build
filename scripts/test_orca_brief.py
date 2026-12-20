"""Check the Orca references against the live Super Build sources, without a runtime."""

from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import catalog
import orca_brief
import prepare


class OrcaBriefTests(unittest.TestCase):
    def test_direct_roles_share_the_contract_and_methods_with_native_coordination(self):
        root = prepare.ROOT
        seen = set()
        for role, (_, skills, _) in catalog.SPECS.items():
            with self.subTest(role=role):
                result = orca_brief.brief(role)
                self.assertIn(prepare.read_text(root, 'agents/common.md'), result)
                self.assertIn(prepare.read_text(root, f'agents/{role}.md'), result)
                self.assertNotIn('multica', result.replace(str(root), '').casefold())
                self.assertIn(str(root / 'integrations/orca/skills/orca-collab/SKILL.md'), result)
                for profile in catalog.SQUADS:
                    self.assertNotIn(prepare.read_text(root, f'squads/{profile}.md'), result)
                actual = {s for s in catalog.SKILLS if str(root / 'skills' / s / 'SKILL.md') in result}
                self.assertEqual(actual, set(skills) - {'multica-collab'})
                seen.update(actual)
        self.assertEqual(seen, set(catalog.SKILLS) - {'multica-collab'})
        self.assertEqual(len(seen), 16)

    def test_every_squad_uses_its_own_shared_policy_and_roster(self):
        self.assertEqual(len(catalog.SQUADS), 6)
        for name, squad in catalog.SQUADS.items():
            for role in catalog.ROLES:
                with self.subTest(squad=name, role=role):
                    if role != 'lead' and role not in squad['members']:
                        with self.assertRaises(ValueError):
                            orca_brief.brief(role, name)
                        continue
                    result = orca_brief.brief(role, name)
                    self.assertEqual(result.count(str(prepare.ROOT / 'skills/check-host-resources/SKILL.md')), 1)
                    self.assertIn(prepare.read_text(prepare.ROOT, prepare.SQUAD_POLICY_COMMON[name]), result)
                    self.assertIn(prepare.read_text(prepare.ROOT, f'squads/{name}.md'), result)
                    self.assertNotIn('multica', result.replace(str(prepare.ROOT), '').casefold())
                    self.assertIn(squad['name'], result)

    def test_standalone_checkout_without_other_runtime_files_or_commands(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('agents', 'squads', 'skills', 'integrations/orca/skills'):
                shutil.copytree(prepare.ROOT / name, root / name, ignore=shutil.ignore_patterns('multica-collab'))
            scripts = root / 'scripts'
            scripts.mkdir()
            for name in ('catalog.py', 'prepare.py', 'orca_brief.py'):
                shutil.copyfile(prepare.ROOT / 'scripts' / name, scripts / name)
            result = subprocess.run(
                [sys.executable, '-B', '-S', str(scripts / 'orca_brief.py'), 'lead', '--squad', 'research-engineering'],
                env={'PATH': '', 'HOME': folder}, capture_output=True, text=True, check=True,
            )
            self.assertEqual(result.stdout, orca_brief.brief('lead', 'research-engineering', root=root) + '\n')
            self.assertIn(str(root / 'skills/team-memory/SKILL.md'), result.stdout)
            self.assertIn('Use `orca-collab` for platform coordination.', result.stdout)

    def test_unknown_or_unreadable_resources_cannot_produce_a_brief(self):
        for role, squad in [('engineer', None), ('lead', 'unknown')]:
            with self.assertRaises(ValueError):
                orca_brief.brief(role, squad)
        with TemporaryDirectory() as folder:
            with self.assertRaises((ValueError, OSError)):
                orca_brief.brief('lead', root=Path(folder))

    def test_orca_collab_skill_passes_skill_content_validation(self):
        rel = Path('integrations/orca/skills/orca-collab/SKILL.md')
        content = (prepare.ROOT / rel).read_bytes()
        prepare.validate_skill_content(rel, Path('SKILL.md'), content, expected_name='orca-collab')
