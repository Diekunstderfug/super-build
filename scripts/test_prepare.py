"""Exercise packaging and filesystem safety without contacting Multica."""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import zipfile
import zlib


sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name("prepare.py")
spec = importlib.util.spec_from_file_location("prepare", SCRIPT)
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


def valid_png_bytes():
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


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

    def test_generated_prompts_separate_agent_contract_from_squad_policies(self):
        self.run_prepare()
        common = (self.root / "agents/common.md").read_text().strip()
        for role in prepare.ROLES:
            generated = (self.root / "build/multica/agents" / f"{role}.md").read_text()
            self.assertEqual(generated, common + "\n\n" + (self.root / "agents" / f"{role}.md").read_text().strip() + "\n")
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

    def test_missing_squad_source_does_not_refresh_outputs(self):
        self.run_prepare()
        before = self.outputs()
        (self.root / "squads/open-research.md").unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertEqual(before, self.outputs())

    def test_skill_resource_links_survive_standalone_import(self):
        for name in prepare.SKILLS:
            skill = (self.root / "skills" / name).resolve()
            packaged = prepare.skill_files(self.root, name)
            for source in skill.rglob("*.md"):
                for raw in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', source.read_text()):
                    link = urlsplit(raw.split(' "')[0].strip("<>"))
                    if link.scheme or not link.path:
                        continue
                    target = (source.parent / unquote(link.path)).resolve()
                    with self.subTest(skill=name, source=source.name, link=raw):
                        self.assertIn(skill, target.parents, "resource link escapes imported skill")
                        self.assertTrue(target.is_file(), "linked resource is missing")
                        self.assertIn(
                            target.relative_to(skill).as_posix(),
                            packaged,
                            "linked resource is missing from packaged archive",
                        )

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

    def test_helper_scripts_packaged_with_executable_mode_and_determinism(self):
        skill = self.root / "skills/analyze-data"
        scripts_dir = skill / "scripts"
        scripts_dir.mkdir()
        helper_py = scripts_dir / "helper.py"
        check_sh = scripts_dir / "check.sh"
        helper_py.write_text("#!/usr/bin/env python3\nprint('ok')\n", encoding="utf-8")
        check_sh.write_text("#!/usr/bin/env sh\nexit 0\n", encoding="utf-8")
        entrypoint = skill / "SKILL.md"
        entrypoint.write_text(
            entrypoint.read_text(encoding="utf-8") + "\nSee [helper](scripts/helper.py).\n",
            encoding="utf-8",
        )
        ref_doc = next((skill / "references").glob("*.md"))
        ref_doc.write_text(
            ref_doc.read_text(encoding="utf-8") + "\nRun [check](../scripts/check.sh).\n",
            encoding="utf-8",
        )
        self.test_skill_resource_links_survive_standalone_import()

        self.run_prepare()
        first = self.outputs()
        manifest = json.loads((self.root / "build/multica/bundle.json").read_text(encoding="utf-8"))
        recorded = manifest["skills"]["analyze-data"]["files"]
        for rel, disk_path in (("scripts/helper.py", helper_py), ("scripts/check.sh", check_sh)):
            raw = disk_path.read_bytes()
            self.assertEqual(recorded[rel], {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})

        with zipfile.ZipFile(self.root / "build/multica/skills/analyze-data.zip") as archive:
            for info in archive.infolist():
                expected_mode = (0o100755 if info.filename.startswith("scripts/") else 0o100644) << 16
                self.assertEqual(info.external_attr, expected_mode, info.filename)

        for target in (helper_py, check_sh, entrypoint, ref_doc):
            os.utime(target, (1_700_000_123, 1_700_000_123))
        self.run_prepare()
        self.assertEqual(first, self.outputs())

    def test_vetted_structured_and_visual_assets_packaged(self):
        skill = self.root / "skills/frame-problem"
        assets_dir = skill / "assets"
        assets_dir.mkdir(exist_ok=True)
        payloads = {
            "assets/schema.json": b'{"version": 1}\n',
            "assets/sample.csv": b"id,value\n1,42\n",
            "assets/diagram.svg": b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>\n',
            "assets/chart.png": valid_png_bytes(),
        }
        for rel, content in payloads.items():
            (skill / rel).write_bytes(content)

        entrypoint = skill / "SKILL.md"
        entrypoint.write_text(
            entrypoint.read_text(encoding="utf-8")
            + "\nAssets: [schema](assets/schema.json) and ![diagram](assets/diagram.svg).\n",
            encoding="utf-8",
        )
        ref_doc = skill / "references/design-methods.md"
        ref_doc.write_text(
            ref_doc.read_text(encoding="utf-8")
            + "\nSee [sample](../assets/sample.csv) and ![chart](../assets/chart.png).\n",
            encoding="utf-8",
        )
        self.test_skill_resource_links_survive_standalone_import()

        self.run_prepare()
        first = self.outputs()
        manifest = json.loads((self.root / "build/multica/bundle.json").read_text(encoding="utf-8"))
        recorded = manifest["skills"]["frame-problem"]["files"]
        with zipfile.ZipFile(self.root / "build/multica/skills/frame-problem.zip") as archive:
            for rel, content in payloads.items():
                self.assertEqual(archive.read(rel), content)
                self.assertEqual(archive.getinfo(rel).external_attr, 0o100644 << 16)
                self.assertEqual(
                    recorded[rel],
                    {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)},
                )

        for rel in payloads:
            os.utime(skill / rel, (1_700_000_456, 1_700_000_456))
        self.run_prepare()
        self.assertEqual(first, self.outputs())

    def test_unvetted_or_corrupt_resources_fail_closed_without_mutating_outputs(self):
        self.run_prepare()
        before = self.outputs()
        (self.root / "agents/lead.md").write_text("Uncommitted edit that must not flush on failure\n")
        skill = self.root / "skills/frame-problem"

        cases = (
            ("assets/token.txt", b"secret-token\n", "Unexpected skill resource:"),
            ("scripts/bad.pyc", b"\x42\x0d\x0d\x0a", "Unexpected skill resource:"),
            ("scripts/bad.pyo", b"\x42\x0d\x0d\x0a", "Unexpected skill resource:"),
            ("scripts/native.so", b"\x7fELF", "Unexpected skill resource:"),
            ("scripts/tool.exe", b"MZ\x90\x00", "Unexpected skill resource:"),
            ("scripts/.env", b"SECRET=1\n", "Unexpected skill resource:"),
            ("scripts/.secret.py", b"SECRET = 1\n", "Unexpected skill resource:"),
            ("references/data.json", b"{}\n", "Unexpected skill resource:"),
            ("templates/script.py", b"x = 1\n", "Unexpected skill resource:"),
            ("root_helper.py", b"x = 1\n", "Unexpected skill resource:"),
            ("assets/fake.png", b"not-a-png-payload", "Invalid PNG header"),
            ("assets/corrupt.png", b"\x89PNG\r\n\x1a\n", "Invalid PNG header"),
            ("assets/truncated.png", b"\x89PNG\r\n", "Invalid PNG header"),
            ("assets/empty.png", b"", "Source is empty"),
            ("scripts/empty.py", b"   \n", "Source is empty"),
            ("assets/bad.svg", b"\xff\xfe<svg/>", "Invalid UTF-8"),
            ("scripts/bad.sh", b"\xff\xfe#!/bin/sh\n", "Invalid UTF-8"),
        )
        for relative, payload, pattern in cases:
            with self.subTest(relative=relative):
                target = skill / relative
                created_dir = not target.parent.exists()
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(payload)
                try:
                    with self.assertRaisesRegex(ValueError, pattern):
                        self.run_prepare()
                    self.assertEqual(before, self.outputs())
                finally:
                    target.unlink()
                    if created_dir:
                        target.parent.rmdir()

        pycache = skill / "scripts/__pycache__"
        pycache.mkdir(parents=True)
        cached = pycache / "helper.cpython-312.pyc"
        cached.write_bytes(b"\x00\x01")
        try:
            with self.assertRaisesRegex(ValueError, "Unexpected skill directory:"):
                self.run_prepare()
            self.assertEqual(before, self.outputs())
        finally:
            cached.unlink()
            pycache.rmdir()
            pycache.parent.rmdir()

    def test_open_agent_skills_limits_fail_closed_without_mutating_outputs(self):
        self.run_prepare()
        before = self.outputs()
        lead = self.root / "agents/lead.md"
        original_lead = lead.read_bytes()
        lead.write_text("Pending edit that must not flush when limits fail\n")

        skill = self.root / "skills/explain-work"
        entrypoint = skill / "SKILL.md"
        original_entry = entrypoint.read_bytes()

        # 1) SKILL.md > 1 MiB (1,048,576 bytes) must fail closed.
        entrypoint.write_bytes(b"# Oversized\n" + b"a" * prepare.MAX_SKILL_ENTRYPOINT_BYTES)
        try:
            with self.assertRaisesRegex(ValueError, str(prepare.MAX_SKILL_ENTRYPOINT_BYTES)):
                self.run_prepare()
            self.assertEqual(before, self.outputs())
        finally:
            entrypoint.write_bytes(original_entry)

        # 2) > 512 total files in one skill archive must fail closed.
        existing_count = len([p for p in skill.rglob("*") if p.is_file()])
        extra_refs = [
            skill / "references" / f"extra-{index:03d}.md"
            for index in range(prepare.MAX_SKILL_FILES + 1 - existing_count)
        ]
        for path in extra_refs:
            path.write_bytes(b"# Extra\n")
        try:
            with self.assertRaisesRegex(ValueError, str(prepare.MAX_SKILL_FILES)):
                self.run_prepare()
            self.assertEqual(before, self.outputs())
        finally:
            for path in extra_refs:
                path.unlink()

        # 3) > 8 MiB (8,388,608 bytes) total uncompressed bytes must fail closed.
        assets_dir = skill / "assets"
        created_assets = not assets_dir.exists()
        assets_dir.mkdir(exist_ok=True)
        chunk = b'{"data":"' + (b"x" * 1_000_000) + b'"}\n'
        chunks = [assets_dir / f"part-{index}.json" for index in range(9)]
        for path in chunks:
            path.write_bytes(chunk)
        try:
            with self.assertRaisesRegex(ValueError, str(prepare.MAX_SKILL_TOTAL_BYTES)):
                self.run_prepare()
            self.assertEqual(before, self.outputs())
        finally:
            for path in chunks:
                path.unlink()
            if created_assets:
                assets_dir.rmdir()

        # Exact boundaries (1 MiB SKILL.md, 512 files, 8 MiB total) remain valid.
        lead.write_bytes(original_lead)
        entrypoint.write_bytes(b"# Exact\n" + b"b" * (prepare.MAX_SKILL_ENTRYPOINT_BYTES - 8))
        exact_refs = [
            skill / "references" / f"bound-{index:03d}.md"
            for index in range(prepare.MAX_SKILL_FILES - existing_count)
        ]
        for path in exact_refs:
            path.write_bytes(b"# Ok\n")
        current_bytes = sum(p.stat().st_size for p in skill.rglob("*") if p.is_file())
        exact_refs[-1].write_bytes(b"# Ok\n" + b"c" * (prepare.MAX_SKILL_TOTAL_BYTES - current_bytes))
        try:
            self.run_prepare()
            manifest = json.loads((self.root / "build/multica/bundle.json").read_text(encoding="utf-8"))
            files = manifest["skills"]["explain-work"]["files"]
            self.assertEqual(len(files), prepare.MAX_SKILL_FILES)
            self.assertEqual(files["SKILL.md"]["bytes"], prepare.MAX_SKILL_ENTRYPOINT_BYTES)
            self.assertEqual(sum(item["bytes"] for item in files.values()), prepare.MAX_SKILL_TOTAL_BYTES)
        finally:
            entrypoint.write_bytes(original_entry)
            for path in exact_refs:
                path.unlink()


if __name__ == "__main__":
    unittest.main()
