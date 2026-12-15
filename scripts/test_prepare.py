"""Exercise packaging and filesystem safety without contacting Multica."""

import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import zipfile


sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name("prepare.py")
spec = importlib.util.spec_from_file_location("prepare", SCRIPT)
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repo"
        self.root.mkdir()
        for folder in ("agents", "squads", "skills"):
            shutil.copytree(prepare.ROOT / folder, self.root / folder)

    def run_prepare(self):
        with contextlib.redirect_stdout(io.StringIO()):
            prepare.prepare(self.root)

    def outputs(self):
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted((self.root / "build").rglob("*")) if path.is_file()
        }

    def test_complete_deterministic_archives_and_inventory(self):
        self.run_prepare()
        first = self.outputs()
        manifest = json.loads((self.root / "build/multica/bundle.json").read_text())
        self.assertEqual(set(manifest["skills"]), set(prepare.SKILLS))
        self.assertEqual(len(manifest["files"]), len(prepare.ROLES) + len(prepare.SQUADS) + 1)
        self.assertEqual(set(manifest["squads"]), set(prepare.SQUADS))
        for name, metadata in manifest["skills"].items():
            archive_path = self.root / "build/multica" / metadata["archive"]
            self.assertEqual(hashlib.sha256(archive_path.read_bytes()).hexdigest(), metadata["sha256"])
            source = self.root / "skills" / name
            expected = {
                path.relative_to(source).as_posix(): path.read_bytes()
                for path in source.rglob("*") if path.is_file()
            }
            with zipfile.ZipFile(archive_path) as archive:
                self.assertIn("SKILL.md", archive.namelist())
                self.assertEqual(set(archive.namelist()), set(expected))
                self.assertEqual(set(metadata["files"]), set(expected))
                for path, content in expected.items():
                    self.assertEqual(archive.read(path), content)
                    self.assertEqual(metadata["files"][path]["sha256"], hashlib.sha256(content).hexdigest())
        # Source mtime changes must not alter archive bytes or inventory.
        for path in (self.root / "skills").rglob("*.md"):
            path.touch()
        self.run_prepare()
        self.assertEqual(first, self.outputs())

    def test_cli_from_another_working_directory(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        shutil.copy2(SCRIPT, scripts / "prepare.py")
        shutil.copy2(SCRIPT.with_name("catalog.py"), scripts / "catalog.py")
        result = subprocess.run(
            [sys.executable, "-B", str(scripts / "prepare.py")],
            cwd=self.temporary.name, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "build/multica/skills/review-paper.zip").is_file())
        self.assertFalse((Path(self.temporary.name) / "build").exists())

    def test_prefix_keeps_identical_shared_archives(self):
        self.run_prepare()
        unprefixed = self.outputs()
        catalog = prepare.Catalog("Team-A-")
        with contextlib.redirect_stdout(io.StringIO()):
            manifest = prepare.prepare(self.root, catalog)
        directory = self.root / catalog.output
        self.assertEqual(manifest["squads"]["software-delivery"]["name"], "Team-A-Software Delivery Squad")
        self.assertEqual(set(manifest["skills"]), set(prepare.SKILLS))
        for name, metadata in manifest["skills"].items():
            path = directory / metadata["archive"]
            self.assertEqual(path.read_bytes(), unprefixed[f"build/multica/{metadata['archive']}"])
            with zipfile.ZipFile(path) as archive:
                self.assertEqual(archive.read("SKILL.md").splitlines()[1], f"name: {name}".encode())
        with zipfile.ZipFile(directory / "skills/review-paper.zip") as archive:
            self.assertIn(b"`extract-paper-pdf`", archive.read("references/pdf-dissection.md"))
        for path, data in unprefixed.items():
            self.assertEqual((self.root / path).read_bytes(), data)
        self.assertIn("name: ub-review\n", (self.root / "skills/ub-review/SKILL.md").read_text())

    def test_invalid_prefix_cannot_target_an_unrelated_path_or_name(self):
        for value in ("..", "../other", "x/y", "-", " ", "dev--test", 4):
            with self.subTest(prefix=value), self.assertRaises(ValueError):
                prepare.Catalog(value)

    def test_squad_prefix_is_independent_and_preserves_shared_agent_files(self):
        shared = prepare.Catalog('GC')
        same = prepare.Catalog('GC-', 'GC')
        split = prepare.Catalog('GC', 'Platform-')
        with contextlib.redirect_stdout(io.StringIO()):
            original = prepare.prepare(self.root, shared)
            self.assertEqual(prepare.prepare(self.root, same), original)
            separate = prepare.prepare(self.root, split)
        self.assertEqual(shared.output, same.output)
        self.assertEqual(split.output, Path('build/multica/prefixes/GC.Platform'))
        self.assertEqual(original['skills'], separate['skills'])
        self.assertIn('ub-review', separate['skills'])
        for key, profile in prepare.SQUADS.items():
            self.assertEqual(separate['squads'][key]['name'], 'Platform-' + profile['name'])
            self.assertEqual(original['squads'][key]['name'], 'GC-' + profile['name'])
        for role in prepare.ROLES:
            file = f'agents/{role}.md'
            self.assertEqual(original['files'][file], separate['files'][file])
        instructions = (self.root / split.output / 'squad.md').read_text()
        self.assertIn('Platform-', instructions)
        self.assertIn('GC-Lead', instructions)
        self.assertNotIn('Platform-Lead', instructions)

    def test_empty_and_invalid_squad_prefixes(self):
        self.assertEqual(prepare.Catalog('GC', '').squad_name('open-research'), 'Open Research Squad')
        only = prepare.Catalog('', 'Platform')
        self.assertEqual(only.squad_name('open-research'), 'Platform-Open Research Squad')
        self.assertEqual(only.agents['lead'][0], 'Lead')
        self.assertIn('ub-review', only.agents['test-code-review-engineer'][1])
        for value in ('..', '../other', 'x/y', '-', ' ', 'dev--test', 'a.b', 4):
            with self.subTest(squad_prefix=value), self.assertRaises(ValueError):
                prepare.Catalog('GC', value)

    def test_generated_prompts_separate_agent_contract_from_squad_policies(self):
        self.run_prepare()
        common = (self.root / "agents/common.md").read_text().strip()
        with zipfile.ZipFile(self.root / "build/multica/skills/deliver-slice.zip") as archive:
            handoff = archive.read("references/software-handoff.md").decode().strip()
        for role in prepare.ROLES:
            generated = (self.root / "build/multica/agents" / f"{role}.md").read_text()
            parts = [common, (self.root / "agents" / f"{role}.md").read_text().strip()]
            if role in {"lead", "software-engineer", "test-code-review-engineer"}:
                parts.append(handoff)
            self.assertEqual(generated, "\n\n".join(parts) + "\n")
            self.assertNotRegex(generated, r'\b(?:G|U|FR|BR|AC|KPI|OP|RISK|ADR|FINDING)-')
            self.assertNotIn("two unsuccessful", generated.lower())
            self.assertNotIn("repair counter", generated.lower())
            self.assertNotIn("event-driven loop", generated.lower())
        for profile in prepare.SQUADS:
            squad_common = (self.root / prepare.SQUAD_POLICY_COMMON[profile]).read_text().strip()
            generated = (self.root / "build/multica/squads" / f"{profile}.md").read_text()
            self.assertEqual(generated, squad_common + "\n\n" + (self.root / "squads" / f"{profile}.md").read_text().strip() + "\n")
        self.assertEqual(
            (self.root / "build/multica/squad.md").read_text(),
            (self.root / "build/multica/squads/research-engineering.md").read_text(),
        )

    def test_missing_shared_handoff_does_not_partially_update_prompts(self):
        self.run_prepare()
        before = self.outputs()
        (self.root / "agents/lead.md").write_text("New lead instructions")
        (self.root / prepare.SOFTWARE_HANDOFF).unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertEqual(before, self.outputs())

    def test_missing_squad_source_does_not_refresh_outputs(self):
        self.run_prepare()
        before = self.outputs()
        (self.root / "squads/open-research.md").unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertEqual(before, self.outputs())

    def test_skill_resource_links_survive_standalone_import(self):
        for name in prepare.SKILLS:
            skill = self.root / "skills" / name
            for source in skill.rglob("*.md"):
                for raw in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', source.read_text()):
                    link = urlsplit(raw.split(' "')[0].strip("<>"))
                    if link.scheme or not link.path:
                        continue
                    target = (source.parent / unquote(link.path)).resolve()
                    with self.subTest(skill=name, source=source.name, link=raw):
                        self.assertIn(skill, target.parents, "resource link escapes imported skill")
                        self.assertTrue(target.is_file(), "linked resource is missing")

    def test_missing_source_does_not_create_or_refresh_outputs(self):
        missing = self.root / "skills/deliver-slice/SKILL.md"
        original = missing.read_bytes()
        missing.unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertFalse((self.root / "build").exists())
        missing.write_bytes(original)
        self.run_prepare()
        before = self.outputs()
        (self.root / "agents/lead.md").write_text("A changed profile")
        missing.unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertEqual(before, self.outputs())

    def test_empty_entrypoint_fails_before_writing(self):
        (self.root / "skills/analyze-data/SKILL.md").write_text("  \n")
        with self.assertRaisesRegex(ValueError, "Source is empty"):
            self.run_prepare()
        self.assertFalse((self.root / "build").exists())

    def test_symlink_sources_are_rejected(self):
        targets = ("agents/common.md", "skills/review-paper", "skills/analyze-data/assets/analysis-ledger.md")
        for relative in targets:
            with self.subTest(relative=relative):
                source = self.root / relative
                backup = source.with_name(source.name + "-saved")
                source.rename(backup)
                source.symlink_to(backup, target_is_directory=backup.is_dir())
                try:
                    with self.assertRaisesRegex(ValueError, "Refusing symlink"):
                        self.run_prepare()
                    self.assertFalse((self.root / "build").exists())
                finally:
                    source.unlink()
                    backup.rename(source)

    def test_symlink_outputs_are_rejected_without_external_changes(self):
        self.run_prepare()
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir()
        sentinel = outside / "sentinel"
        sentinel.write_text("unchanged")
        targets = ("build/multica/skills", "build/multica/agents/lead.md", "build/multica/bundle.json")
        for relative in targets:
            with self.subTest(relative=relative):
                output = self.root / relative
                backup = output.with_name(output.name + "-saved")
                output.rename(backup)
                output.symlink_to(outside if backup.is_dir() else sentinel, target_is_directory=backup.is_dir())
                try:
                    with self.assertRaisesRegex(ValueError, "Refusing symlink"):
                        self.run_prepare()
                    self.assertEqual(sentinel.read_text(), "unchanged")
                    self.assertEqual(list(outside.iterdir()), [sentinel])
                finally:
                    output.unlink()
                    backup.rename(output)

    def test_unexpected_private_or_generated_files_are_rejected(self):
        for relative in (".env", "assets/token.txt", "references/__pycache__/cached.pyc"):
            with self.subTest(relative=relative):
                path = self.root / "skills/frame-problem" / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("must not be packaged")
                try:
                    with self.assertRaisesRegex(ValueError, "Unexpected skill"):
                        self.run_prepare()
                    self.assertFalse((self.root / "build").exists())
                finally:
                    path.unlink()
                    if path.parent.name == "__pycache__":
                        path.parent.rmdir()

    def test_absolute_paths_and_traversal_are_rejected(self):
        for relative in ("../outside", "skills/../../outside", "/tmp/outside", r"references/..\outside.md"):
            with self.subTest(relative=relative):
                with self.assertRaisesRegex(ValueError, "outside the repository"):
                    prepare.checked_path(self.root, relative)


if __name__ == "__main__":
    unittest.main()
