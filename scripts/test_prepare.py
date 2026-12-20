"""Exercise plain-text bundle generation, skill UTF-8/frontmatter validation, and filesystem safety without contacting Multica."""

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
import zlib
from catalog import SPECS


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

    def test_plain_text_deterministic_inventory_without_zip_archives(self):
        # Seed a stale build/multica/skills/*.zip file to verify cleanup on prepare().
        stale_skills_dir = self.root / "build/multica/skills"
        stale_skills_dir.mkdir(parents=True)
        (stale_skills_dir / "review-paper.zip").write_bytes(b"PK\x03\x04stale")
        (self.root / "build/multica/obsolete.md").write_text("stale\n", encoding="utf-8")

        self.run_prepare()
        first = self.outputs()
        self.assertFalse(any(path.endswith(".zip") for path in first))
        self.assertFalse((self.root / "build/multica/skills").exists())
        self.assertFalse((self.root / "build/multica/obsolete.md").exists())

        manifest = json.loads((self.root / "build/multica/bundle.json").read_text(encoding="utf-8"))
        self.assertEqual(set(manifest["skills"]), set(prepare.SKILLS))
        self.assertEqual(len(manifest["files"]), len(prepare.ROLES) + len(prepare.SQUADS) + 1)
        self.assertEqual(set(first), {*("build/multica/" + k for k in manifest["files"]), "build/multica/bundle.json"})
        self.assertEqual(set(manifest["squads"]), set(prepare.SQUADS))
        for squad in manifest["squads"].values():
            self.assertEqual(squad["leader"], "lead")
            self.assertEqual(squad.get("handoff_mode"), "direct")
        for name, metadata in manifest["skills"].items():
            self.assertNotIn("archive", metadata)
            self.assertEqual(metadata["entrypoint"], "SKILL.md")
            self.assertTrue(isinstance(metadata.get("description"), str) and metadata["description"].strip())
            source = self.root / "skills" / name
            expected = {
                path.relative_to(source).as_posix(): path.read_bytes()
                for path in source.rglob("*") if path.is_file()
            }
            self.assertIn("SKILL.md", metadata["files"])
            self.assertEqual(set(metadata["files"]), set(expected))
            for path, content in expected.items():
                self.assertEqual(
                    metadata["files"][path],
                    {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)},
                )
        # Source mtime changes must not alter generated prompt bytes or inventory.
        for path in (self.root / "skills").rglob("*.md"):
            path.touch()
        self.run_prepare()
        self.assertEqual(first, self.outputs())

    def test_prefixes_keep_bundles_isolated_and_skills_shared(self):
        self.run_prepare()
        original = self.outputs()
        same = prepare.Catalog('GC-')
        split = prepare.Catalog('GC', 'Platform-')
        self.assertEqual(same.output, prepare.Catalog('GC', 'GC-').output)
        self.assertEqual(split.output, Path('build/multica/prefixes/GC.Platform'))
        with contextlib.redirect_stdout(io.StringIO()):
            first = prepare.prepare(self.root, same)
            second = prepare.prepare(self.root, split)
        self.assertEqual(second['skills'], json.loads(original['build/multica/bundle.json'])['skills'])
        for role in prepare.ROLES:
            path = f'agents/{role}.md'
            self.assertEqual(first['files'][path], second['files'][path])
            instructions = (self.root / split.output / path).read_text()
            self.assertIn('GC-Lead', instructions)
            self.assertNotIn('Platform-', instructions)
        for key, metadata in prepare.SQUADS.items():
            self.assertEqual(second['squads'][key]['name'], 'Platform-' + metadata['name'])
            self.assertEqual(second['squads'][key]['handoff_mode'], 'direct')
            instructions = (self.root / split.output / f'squads/{key}.md').read_text()
            self.assertIn('Platform-', instructions)
            self.assertIn('GC-Lead', instructions)
        before = self.outputs()
        self.run_prepare()
        self.assertEqual(before, self.outputs())
        for path, data in original.items():
            self.assertEqual(before[path], data)

    def test_prefix_validation_and_empty_overrides(self):
        self.assertEqual(prepare.Catalog('GC', '').squad_name('open-research'), 'Open Research Squad')
        only = prepare.Catalog('', 'Platform')
        self.assertEqual(only.squad_name('open-research'), 'Platform-Open Research Squad')
        self.assertEqual(only.agents['lead'][0], 'Lead')
        self.assertEqual(only.prompt('original'), 'original')
        self.assertIn('rsi-cycle', only.agents['advisor'][1])
        for value in ('..', '../other', 'x/y', '-', ' ', 'dev--test', 'a.b', 4):
            with self.subTest(prefix=value), self.assertRaises(ValueError):
                prepare.Catalog(value)
            with self.subTest(squad_prefix=value), self.assertRaises(ValueError):
                prepare.Catalog('GC', value)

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
        self.assertTrue((self.root / "build/multica/bundle.json").is_file())
        self.assertFalse((self.root / "build/multica/skills").exists())
        self.assertFalse((Path(self.temporary.name) / "build").exists())

    def test_generated_prompts_separate_agent_contract_from_squad_policies(self):
        self.run_prepare()
        common = (self.root / "agents/common.md").read_text().strip()
        for role in prepare.ROLES:
            generated = (self.root / "build/multica/agents" / f"{role}.md").read_text()
            body = (self.root / "agents" / f"{role}.md").read_text().strip()
            self.assertEqual(generated, f"{common}\n\nUse `multica-collab` for platform coordination.\n\n{body}\n")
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

    def test_platform_operations_live_in_the_bound_collaboration_skill(self):
        self.run_prepare()
        bundle = self.root / "build/multica"
        self.assertEqual(len(SPECS), 10)
        self.assertEqual(len(prepare.SQUADS), 6)
        packaged = json.loads((bundle / "bundle.json").read_text())["skills"]
        shared = {"team-memory", "multica-collab", "check-host-resources"}
        self.assertTrue(shared <= packaged.keys())
        self.assertEqual(len(packaged), 17)
        instructions = {}
        for role, (_, skills, _) in SPECS.items():
            for skill in shared:
                self.assertEqual(skills.count(skill), 1, role)
            prompt = (bundle / "agents" / f"{role}.md").read_text()
            self.assertEqual(prompt.count("`multica-collab`"), 1, role)
            instructions[role] = prompt
        for profile in prepare.SQUADS:
            instructions[profile] = (bundle / "squads" / f"{profile}.md").read_text()
        for name in prepare.SKILLS:
            if name != "multica-collab":
                for path, body in prepare.skill_files(self.root, name).items():
                    if path.endswith(".md"):
                        instructions[f"{name}/{path}"] = body.decode("utf-8")
        operations = re.compile(
            r"multica_collab\.py|\bmultica (?:issue|squad|doc|repo|attachment)\b|mention://|"
            r"--(?:steer|parent|no-start|attachment|siblings|rsi-transition|blocked-by)\b|"
            r"\b(?:advisor_severity|dispatch_comment_id|handoff_mode|can_supplement)\b"
        )
        leaks = {name: match[0] for name, body in instructions.items() if (match := operations.search(body))}
        self.assertEqual(leaks, {})

    def test_deployed_prompts_keep_decision_rules_without_operator_guides(self):
        self.run_prepare()
        bundle = self.root / "build/multica"
        for role in prepare.ROLES:
            with self.subTest(role=role):
                prompt = (bundle / "agents" / f"{role}.md").read_text()
                self.assertIn("Only the receiving Lead dispatches", prompt)
                self.assertRegex(prompt, r"recipient lacks access.*sanitized excerpt")
                self.assertNotIn("issue usage", prompt)
                self.assertNotIn("remaining budget", prompt)

        lead = (bundle / "agents/lead.md").read_text()
        self.assertRegex(lead, r"Serialize benchmarks.*worktrees")
        self.assertRegex(lead, r"`BLOCKED`.*missing input.*owner.*resume condition.*polling")
        for profile in prepare.SQUADS:
            if profile == "open-research":
                continue
            with self.subTest(profile=profile):
                policy = (bundle / "squads" / f"{profile}.md").read_text()
                self.assertRegex(policy, r"clear request.*authorizes that demo")
                self.assertIn("Do not assign a default budget", policy)
                self.assertRegex(policy, r"integrated demonstration.*original request")
                self.assertIn("Apply a total repair limit only if explicitly set", policy)
                self.assertRegex(policy, r"two unsuccessful rounds.*same problem")

        rsi = (bundle / "squads/rsi-loop.md").read_text()
        self.assertRegex(rsi, r"no-gain.*comparable conditions")
        self.assertNotIn("skip dead ends", rsi)
        method = (self.root / "skills/rsi-cycle/SKILL.md").read_text()
        self.assertNotIn("Exclude dead-end hypotheses", method)
        self.assertRegex(method, r"Reassess.*baseline.*workload.*method")
        self.assertRegex(method, r"Irreversible.*migration.*explicit human release authority")
        iteration = (self.root / "skills/multica-collab/references/iteration.md").read_text()
        self.assertRegex(iteration, r"verified RSI gain.*--hypothesis.*--metric-delta.*land")
        self.assertIn("auto_cycle_limit=N", iteration)
        card = (self.root / "skills/rsi-cycle/templates/key-node-card.md").read_text()
        self.assertIn("继续吧", card)
        self.assertNotIn("Reply exactly", card)
        self.assertNotRegex(card.lower(), r"\b(?:usage|tokens?)\b")

    def test_internal_updates_stay_quiet_without_losing_verdicts_or_blockers(self):
        self.run_prepare()
        agents = self.root / "build/multica/agents"
        for role in prepare.ROLES:
            prompt = (agents / f"{role}.md").read_text()
            self.assertIn("Do not post acknowledgments, progress updates or partial results", prompt, role)
            self.assertIn("Send a real blocker immediately", prompt, role)
        self.assertIn("Do not post a comment for routine advice", (agents / "advisor.md").read_text())
        refs = self.root / "skills/multica-collab/references"
        self.assertRegex((refs / "coordination.md").read_text(), r"Each required reviewer.*own final verdict")
        iteration = (refs / "iteration.md").read_text()
        self.assertRegex(iteration, r"read back.*`done`")
        self.assertIn("immediately post one reply", iteration)
        self.assertNotIn("metadata updated", iteration)

    def test_missing_squad_source_does_not_refresh_outputs(self):
        self.run_prepare()
        before = self.outputs()
        (self.root / "squads/open-research.md").unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertEqual(before, self.outputs())

    def test_skill_resource_links_survive_standalone_import(self):
        def heading_slug(text):
            cleaned = re.sub(r"`", "", text.strip().lower())
            cleaned = re.sub(r"[^\w\- ]", "", cleaned)
            return cleaned.replace(" ", "-")

        for name in prepare.SKILLS:
            skill = (self.root / "skills" / name).resolve()
            packaged = prepare.skill_files(self.root, name)
            for source in skill.rglob("*.md"):
                for raw in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', source.read_text()):
                    link = urlsplit(raw.split(' "')[0].strip("<>"))
                    if link.scheme or (not link.path and not link.fragment):
                        continue
                    target = (source.parent / unquote(link.path)).resolve() if link.path else source.resolve()
                    with self.subTest(skill=name, source=source.name, link=raw):
                        if link.path:
                            self.assertIn(skill, target.parents, "resource link escapes imported skill")
                            self.assertTrue(target.is_file(), "linked resource is missing")
                            self.assertIn(
                                target.relative_to(skill).as_posix(),
                                packaged,
                                "linked resource is missing from validated skill inventory",
                            )
                        if link.fragment and target.suffix == ".md" and not re.fullmatch(r"L\d+(?:-L\d+)?", link.fragment):
                            headings = {
                                heading_slug(h)
                                for h in re.findall(r"^#+\s+(.*?)\s*#*$", target.read_text(encoding="utf-8"), re.M)
                            }
                            self.assertIn(link.fragment, headings, "linked heading anchor is missing")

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

    def test_empty_or_invalid_frontmatter_entrypoint_fails_before_writing(self):
        entrypoint = self.root / "skills/analyze-data/SKILL.md"
        original = entrypoint.read_text(encoding="utf-8")
        bad_entrypoints = (
            ("  \n", "Source is empty"),
            ("# No frontmatter\nBody\n", "Missing YAML frontmatter"),
            ("---\nname: analyze-data\ndescription: oops\nBody\n", "Unterminated YAML frontmatter"),
            ("---\nname: wrong-name\ndescription: Valid desc.\n---\n# Body\n", "does not match"),
            ("---\nname: analyze-data\ndescription:   \n---\n# Body\n", "requires non-empty name and description"),
            ("---\nname: analyze-data\ndescription: Reports: counts and rates\n---\n# Body\n", "Quote.*description"),
            ("---\nname: analyze-data\n---\n# Body\n", "requires non-empty name and description"),
        )
        for content, pattern in bad_entrypoints:
            with self.subTest(pattern=pattern):
                entrypoint.write_text(content, encoding="utf-8")
                try:
                    with self.assertRaisesRegex(ValueError, pattern):
                        self.run_prepare()
                    self.assertFalse((self.root / "build").exists())
                finally:
                    entrypoint.write_text(original, encoding="utf-8")

    def test_frontmatter_preserves_colons_in_quoted_and_block_descriptions(self):
        description = "Reports: counts and rates at https://example.org"
        for value, expected in (
            (f'"{description}"', description),
            (f"'{description}'", description),
            (f">-\n  {description}", description),
            ('"Reports: #1" # note: example', "Reports: #1"),
            ("'Use ''fix'' #42 for details' # note", "Use 'fix' #42 for details"),
            (r'"Use \"fix\" #42 for details" # note', 'Use "fix" #42 for details'),
            ("See https://example.org/#reports # note: example", "See https://example.org/#reports"),
        ):
            with self.subTest(value=value):
                entry = f"---\nname: analyze-data\ndescription: {value}\n---\n# Body\n"
                parsed = prepare.parse_skill_frontmatter(entry, "SKILL.md")
                self.assertEqual(parsed["description"], expected)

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
        # Even unreferenced subdirectories (like leftover build/multica/skills) must fail closed if symlinked.
        symlink_dir = self.root / "build/multica/skills"
        symlink_dir.symlink_to(outside, target_is_directory=True)
        try:
            with self.assertRaisesRegex(ValueError, "Refusing symlink"):
                self.run_prepare()
            self.assertEqual(sentinel.read_text(), "unchanged")
            self.assertEqual(list(outside.iterdir()), [sentinel])
        finally:
            symlink_dir.unlink()

        targets = ("build/multica/agents", "build/multica/agents/lead.md", "build/multica/bundle.json")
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
        for relative in (".env", "assets/token.txt", "assets/chart.png", "references/__pycache__/cached.pyc"):
            with self.subTest(relative=relative):
                path = self.root / "skills/frame-problem" / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(valid_png_bytes() if relative.endswith(".png") else b"must not be packaged")
                try:
                    with self.assertRaisesRegex(ValueError, "Unexpected skill"):
                        self.run_prepare()
                    self.assertFalse((self.root / "build").exists())
                finally:
                    path.unlink()
                    if path.parent.name in ("__pycache__", "assets") and not any(path.parent.iterdir()):
                        path.parent.rmdir()

    def test_absolute_paths_and_traversal_are_rejected(self):
        for relative in ("../outside", "skills/../../outside", "/tmp/outside", r"references/..\outside.md"):
            with self.subTest(relative=relative):
                with self.assertRaisesRegex(ValueError, "outside the repository"):
                    prepare.checked_path(self.root, relative)

    def test_helper_scripts_inventoried_deterministically(self):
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

        for target in (helper_py, check_sh, entrypoint, ref_doc):
            os.utime(target, (1_700_000_123, 1_700_000_123))
        self.run_prepare()
        self.assertEqual(first, self.outputs())

    def test_vetted_utf8_structured_and_svg_assets_inventoried(self):
        skill = self.root / "skills/frame-problem"
        assets_dir = skill / "assets"
        assets_dir.mkdir(exist_ok=True)
        payloads = {
            "assets/schema.json": b'{"version": 1}\n',
            "assets/sample.csv": b"id,value\n1,42\n",
            "assets/diagram.svg": b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>\n',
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
            + "\nSee [sample](../assets/sample.csv).\n",
            encoding="utf-8",
        )
        self.test_skill_resource_links_survive_standalone_import()

        self.run_prepare()
        first = self.outputs()
        manifest = json.loads((self.root / "build/multica/bundle.json").read_text(encoding="utf-8"))
        recorded = manifest["skills"]["frame-problem"]["files"]
        for rel, content in payloads.items():
            self.assertEqual(
                recorded[rel],
                {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)},
            )

        for rel in payloads:
            os.utime(skill / rel, (1_700_000_456, 1_700_000_456))
        self.run_prepare()
        self.assertEqual(first, self.outputs())

    def test_unvetted_binary_or_corrupt_resources_fail_closed_without_mutating_outputs(self):
        self.run_prepare()
        before = self.outputs()
        (self.root / "agents/lead.md").write_text("Uncommitted edit that must not flush on failure\n")
        skill = self.root / "skills/frame-problem"

        cases = (
            ("assets/token.txt", b"secret-token\n", "Unexpected skill resource:"),
            ("assets/chart.png", valid_png_bytes(), "Unexpected skill resource:"),
            ("scripts/bad.pyc", b"\x42\x0d\x0d\x0a", "Unexpected skill resource:"),
            ("scripts/bad.pyo", b"\x42\x0d\x0d\x0a", "Unexpected skill resource:"),
            ("scripts/native.so", b"\x7fELF", "Unexpected skill resource:"),
            ("scripts/tool.exe", b"MZ\x90\x00", "Unexpected skill resource:"),
            ("scripts/.env", b"SECRET=1\n", "Unexpected skill resource:"),
            ("scripts/.secret.py", b"SECRET = 1\n", "Unexpected skill resource:"),
            ("references/data.json", b"{}\n", "Unexpected skill resource:"),
            ("templates/script.py", b"x = 1\n", "Unexpected skill resource:"),
            ("root_helper.py", b"x = 1\n", "Unexpected skill resource:"),
            ("scripts/empty.py", b"   \n", "Source is empty"),
            ("assets/empty.json", b"", "Source is empty"),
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
        header = b"---\nname: explain-work\ndescription: Explain work clearly.\n---\n# Exact\n"

        # Patch limits to small values so boundary checks run fast without writing 17+ MiB to disk.
        orig_limits = (prepare.MAX_SKILL_ENTRYPOINT_BYTES, prepare.MAX_SKILL_FILES, prepare.MAX_SKILL_TOTAL_BYTES)
        prepare.MAX_SKILL_ENTRYPOINT_BYTES = 8192
        prepare.MAX_SKILL_FILES = 10
        prepare.MAX_SKILL_TOTAL_BYTES = 131_072
        try:
            # 1) SKILL.md > MAX_SKILL_ENTRYPOINT_BYTES must fail closed.
            entrypoint.write_bytes(header + b"a" * prepare.MAX_SKILL_ENTRYPOINT_BYTES)
            try:
                with self.assertRaisesRegex(ValueError, str(prepare.MAX_SKILL_ENTRYPOINT_BYTES)):
                    self.run_prepare()
                self.assertEqual(before, self.outputs())
            finally:
                entrypoint.write_bytes(original_entry)

            # 2) > MAX_SKILL_FILES total files in one skill directory must fail closed.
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

            # 3) > MAX_SKILL_TOTAL_BYTES total uncompressed bytes must fail closed.
            assets_dir = skill / "assets"
            created_assets = not assets_dir.exists()
            assets_dir.mkdir(exist_ok=True)
            chunk = b'{"data":"' + (b"x" * 40_000) + b'"}\n'
            chunks = [assets_dir / f"part-{index}.json" for index in range(4)]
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

            # Exact boundaries remain valid.
            lead.write_bytes(original_lead)
            entrypoint.write_bytes(header + b"b" * (prepare.MAX_SKILL_ENTRYPOINT_BYTES - len(header)))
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
        finally:
            prepare.MAX_SKILL_ENTRYPOINT_BYTES, prepare.MAX_SKILL_FILES, prepare.MAX_SKILL_TOTAL_BYTES = orig_limits

    def test_skill_repo_only_path_references_are_rejected(self):
        self.run_prepare()
        before = self.outputs()
        cases = (
            ("skills/explain-work/SKILL.md", "`agents/common.md`"),
            ("skills/explain-work/SKILL.md", "`squads/common.md`"),
            ("skills/explain-work/SKILL.md", "`docs/design.md`"),
            ("skills/explain-work/SKILL.md", "`integrations/orca/README.md`"),
            ("skills/explain-work/references/explanation-patterns.md", "`agents/common.md`"),
        )
        for relative, bad_ref in cases:
            with self.subTest(relative=relative, bad_ref=bad_ref):
                target = self.root / relative
                original = target.read_text(encoding="utf-8")
                target.write_text(f"{original}\nSee {bad_ref}.\n", encoding="utf-8")
                try:
                    with self.assertRaisesRegex(ValueError, "repo-only path"):
                        self.run_prepare()
                    self.assertEqual(before, self.outputs())
                finally:
                    target.write_text(original, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
