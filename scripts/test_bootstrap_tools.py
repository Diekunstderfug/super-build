import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bootstrap_tools as tools


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.host = self.root / 'shared'
        self.legacy = self.root / '.multica/tools'
        (self.root / 'requirements-research.lock').write_text('example==1\n')

    def fixture(self, root, research=False):
        directory = tools.target(root, research)
        binary = directory / 'venv/bin'
        binary.mkdir(parents=True)
        (directory / 'installation.json').write_text(json.dumps({
            'lock_sha256': hashlib.sha256(tools.lock_bytes(research)).hexdigest(),
            'fixture_checks': 'passed', 'research': research,
        }))
        return binary

    def test_discovery_requires_completed_current_lock_and_prefers_shared_quality_pack(self):
        with patch.object(tools, 'DEFAULT_ROOT', self.host), patch.object(tools, 'ROOT', self.root):
            (self.host / 'old/venv/bin').mkdir(parents=True)
            (self.host / 'old/venv/bin/crapper').touch()
            self.assertIsNone(tools.discover_bin())
            legacy = self.fixture(self.legacy)
            self.assertEqual(tools.discover_bin(), legacy)
            research = self.fixture(self.host, True)
            self.assertEqual(tools.discover_bin(), research)
            quality = self.fixture(self.host)
            self.assertEqual(tools.discover_bin(), quality)
            (quality.parents[1] / 'installation.json').write_text('{}')
            self.assertEqual(tools.discover_bin(), research)

    def test_uv_installs_locked_dependencies_in_selected_venv(self):
        environment = self.host / 'venv'
        with patch.object(tools.shutil, 'which', return_value='/bin/uv'), patch.object(tools, 'run') as run:
            installer = tools.create_environment(environment, False)
        self.assertEqual(installer, ['/bin/uv', 'pip', 'install', '--python', environment / 'bin/python', '--no-deps'])
        commands = [c.args[0] for c in run.call_args_list]
        self.assertEqual(commands, [
            ['/bin/uv', 'venv', '--no-project', '--python', sys.executable, environment],
            ['/bin/uv', 'pip', 'install', '--python', environment / 'bin/python', '--no-deps', '-r', tools.REQUIREMENTS],
        ])

    def test_without_uv_uses_isolated_pip_for_both_locks(self):
        environment = self.host / 'venv'
        with patch.object(tools.shutil, 'which', return_value=None), patch.object(tools.venv, 'EnvBuilder') as builder, patch.object(tools, 'run') as run:
            tools.create_environment(environment, True)
        builder.assert_called_once_with(with_pip=True)
        builder.return_value.create.assert_called_once_with(environment)
        self.assertEqual(run.call_args.args[0], [environment / 'bin/python', '-m', 'pip', 'install',
                         '--disable-pip-version-check', '--no-deps', '-r', tools.REQUIREMENTS,
                         '-r', tools.ROOT / 'requirements-research.lock'])

    def test_ruff_version_must_match_lock(self):
        with patch.object(tools, 'run', return_value='ruff 0.0.1'), self.assertRaisesRegex(tools.BootstrapError, 'Ruff'):
            tools.check_ruff(self.host, '0.0.2')

    def test_link_only_tool_commands_and_never_replace_foreign_commands(self):
        links = self.root / 'bin'
        links.mkdir()
        binaries = self.fixture(self.host)
        expected = {'crapper', 'dryer', 'mutator', 'ruff'}
        for name in expected | {'python', 'pytest', 'coverage'}:
            (binaries / name).touch(mode=0o755)
        (links / 'ruff').write_text('mine')
        with self.assertRaisesRegex(tools.BootstrapError, 'ruff'):
            tools.link_commands(binaries, links)
        self.assertEqual(list(links.iterdir()), [links / 'ruff'])
        self.assertEqual((links / 'ruff').read_text(), 'mine')
        (links / 'ruff').unlink()
        tools.link_commands(binaries, links)
        tools.link_commands(binaries, links)
        self.assertEqual({f.name for f in links.iterdir()}, expected)
        for name in expected:
            self.assertEqual((links / name).readlink(), binaries / name)

        upgraded = self.fixture(self.host, True)
        for name in expected:
            (upgraded / name).touch(mode=0o755)
        with self.assertRaisesRegex(tools.BootstrapError, 'command'):
            tools.link_commands(upgraded, links, check_only=True)
        tools.link_commands(upgraded, links)
        tools.link_commands(upgraded, links, check_only=True)
        for name in expected:
            self.assertEqual((links / name).readlink(), upgraded / name)

    def test_refuse_unrelated_symlinks(self):
        links = self.root / 'bin'
        links.mkdir()
        other = self.root / 'another-tool'
        (links / 'ruff').symlink_to(other)
        with self.assertRaisesRegex(tools.BootstrapError, 'ruff'):
            tools.link_commands(self.fixture(self.host), links)
        self.assertEqual((links / 'ruff').readlink(), other)

    def test_only_publish_the_marker_after_validation(self):
        destination = tools.target(self.host)
        destination.mkdir(parents=True)
        marker = destination / 'installation.json'
        info = {'fixture_checks': 'passed', 'research': False,
                'lock_sha256': hashlib.sha256(tools.lock_bytes()).hexdigest()}
        with (
            patch.object(tools, '_validate', side_effect=tools.BootstrapError('invalid')),
            self.assertRaisesRegex(tools.BootstrapError, 'invalid'),
        ):
            tools.publish_installation(destination, info)
        self.assertFalse(marker.exists())
        with patch.object(tools, '_validate', return_value={'state': 'host-checked'}):
            tools.publish_installation(destination, info)
        self.assertEqual(json.loads(marker.read_text()), info)
