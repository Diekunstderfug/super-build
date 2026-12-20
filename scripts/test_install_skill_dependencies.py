"""Exercise optional PDF dependency setup offline, with simulated external commands."""

# Adapted from Multica Engineer Practices 3fd451f (MIT, see README.md#license).
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import install_skill_dependencies as dependencies


class SkillDependencyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'tools'
        self.venv = self.root / f'docling-{dependencies.DOCLING_VERSION}-py{sys.version_info.major}.{sys.version_info.minor}'
        self.marker = self.root / f'docling-{dependencies.DOCLING_VERSION}-models' / '.prefetch-complete'
        self.lock = self.root / '.docling-install.lock'
        self.run = self.enterContext(patch.object(dependencies, 'run'))
        self.which = self.enterContext(patch.object(dependencies.shutil, 'which', side_effect=lambda tool: tool))

    def invoke(self, *args, system='Linux'):
        output = io.StringIO()
        with patch.object(dependencies.platform, 'system', return_value=system), redirect_stdout(output):
            dependencies.main(['--root', str(self.root), *args])
        return output.getvalue()

    def commands(self):
        return [call.args[0] for call in self.run.call_args_list]

    def test_requires_explicit_selection_and_mode(self):
        for args in [(), ('--apply',), ('--poppler', '--app'), ('--models', '--doctor', '--apply'),
                     ('--ocr-lang', 'chi_sim', '--apply'), ('--tesseract', '--ocr-lang', 'eng+fra', '--apply')]:
            with self.subTest(args=args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.invoke(*args)
        self.assertFalse(self.root.exists())
        self.run.assert_not_called()

    def test_preview_is_offline_even_for_models_and_system_tools(self):
        output = self.invoke('--models', '--poppler', '--tesseract', system='Windows')
        self.assertIn(str(Path('Scripts') / 'docling.exe'), output)
        self.assertIn('oschwartz10612.Poppler', output)
        self.assertIn('tesseract-ocr.tesseract', output)
        self.assertIn('--artifacts-path', output)
        self.assertIn('brew install poppler', self.invoke('--plan', '--poppler', system='Darwin'))
        self.assertFalse(self.root.exists())
        self.run.assert_not_called()

    def test_doctor_checks_only_requested_ocr_data(self):
        self.run.return_value = 'List of available languages (1):\nchi_sim\n'
        self.invoke('--tesseract', '--doctor')
        self.invoke('--tesseract', '--ocr-lang', 'chi_sim', '--doctor')
        with self.assertRaisesRegex(ValueError, 'language data for eng'):
            self.invoke('--tesseract', '--ocr-lang', 'eng', '--ocr-lang', 'chi_sim', '--doctor')
        self.assertEqual(self.commands(), [['tesseract', '--list-langs']] * 3)
        self.assertFalse(self.root.exists())

    def test_apt_selects_only_missing_languages_and_rechecks(self):
        self.run.side_effect = ['fra\n', None, None, 'fra\nchi_sim\n']
        with patch.object(dependencies.os, 'geteuid', return_value=1000, create=True):
            self.invoke('--tesseract', '--ocr-lang', 'fra', '--ocr-lang', 'chi_sim',
                        '--ocr-lang', 'chi_sim', '--apply')
        self.assertEqual(self.commands(), [['tesseract', '--list-langs'], ['sudo', 'apt-get', 'update'],
                                           ['sudo', 'apt-get', 'install', 'tesseract-ocr-chi-sim'],
                                           ['tesseract', '--list-langs']])
        self.assertFalse(self.root.exists())

    def test_missing_extra_language_is_reported_without_reinstalling_engine(self):
        self.run.return_value = 'eng\n'
        with self.assertRaisesRegex(ValueError, 'chi_sim'):
            self.invoke('--tesseract', '--ocr-lang', 'chi_sim', '--apply', system='Darwin')
        self.assertEqual(self.commands(), [['tesseract', '--list-langs']])

    def test_missing_poppler_does_not_install_in_doctor(self):
        self.which.side_effect = lambda tool: None if tool == 'pdftotext' else tool
        with self.assertRaisesRegex(ValueError, 'poppler'):
            self.invoke('--poppler', '--doctor')
        self.run.assert_not_called()

    def test_native_apply_reuses_available_tools(self):
        self.invoke('--poppler', '--apply')
        self.run.assert_not_called()
        self.assertFalse(self.root.exists())

    def fake_venv(self):
        binary = self.venv / 'bin'
        binary.mkdir(parents=True)
        (self.venv / 'pyvenv.cfg').touch()
        (binary / 'python').touch()
        (binary / 'docling').touch(mode=0o755)
        return binary

    def test_docling_apply_targets_private_uv_environment_without_models(self):
        with patch.object(dependencies, 'check_docling') as check:
            self.invoke('--docling', '--apply')
        binary = self.venv / 'bin'
        check.assert_called_once_with('uv', binary / 'python', binary / 'docling', dependencies.DOCLING_VERSION)
        self.assertEqual(self.commands(), [
            ['uv', 'venv', '--no-project', '--python', sys.executable, self.venv],
            ['uv', 'pip', 'install', '--python', binary / 'python', '--only-binary', ':all:',
             f'docling=={dependencies.DOCLING_VERSION}'],
            [binary / 'docling', '--version'],
        ])
        self.assertFalse(self.marker.parent.exists())
        self.assertFalse(self.lock.exists())

    def test_models_reuse_venv_and_doctor_never_prefetches(self):
        binary = self.fake_venv()
        self.run.return_value = dependencies.DOCLING_VERSION
        with self.assertRaisesRegex(ValueError, 'prefetch'):
            self.invoke('--models', '--doctor')
        self.assertFalse(self.marker.parent.exists())
        self.assertEqual(len(self.commands()), 2)
        self.assertEqual(self.commands()[0][:5], ['uv', 'pip', 'check', '--offline', '--no-cache'])
        self.assertEqual(self.commands()[1][:3], [binary / 'python', '-I', '-B'])
        self.marker.parent.mkdir()
        self.marker.touch()
        with self.assertRaisesRegex(ValueError, 'No model files'):
            self.invoke('--models', '--doctor')
        (self.marker.parent / 'weights.bin').write_bytes(b'simulated')
        self.invoke('--models', '--apply')
        self.assertEqual(self.commands()[-1], [binary / 'docling-tools', 'models', 'download',
                                              '--output-dir', self.marker.parent])
        self.assertTrue(self.marker.is_file())
        self.assertFalse(any('venv' in command for command in self.commands()))
        self.assertIn('verify model coverage', self.invoke('--models', '--doctor'))
        self.assertEqual(self.commands()[-2:], self.commands()[:2])

    def test_failure_clears_completion_marker_and_releases_lock(self):
        self.marker.parent.mkdir(parents=True)
        self.marker.touch()
        self.run.side_effect = [None, None, None, subprocess.CalledProcessError(1, 'docling-tools')]
        with patch.object(dependencies, 'check_docling'), self.assertRaises(subprocess.CalledProcessError):
            self.invoke('--models', '--apply')
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.lock.exists())

    def test_doctor_detects_mismatch_and_does_not_repair(self):
        self.fake_venv()
        self.run.return_value = '0.0.1'
        with self.assertRaisesRegex(ValueError, 'Expected Docling'):
            self.invoke('--docling', '--doctor')
        self.assertFalse(self.lock.exists())
        self.assertFalse(any('install' in command for command in self.commands()))

    def test_respects_existing_installation_lock(self):
        self.root.mkdir()
        self.lock.touch()
        with self.assertRaisesRegex(ValueError, 'installation lock'):
            self.invoke('--docling', '--apply')
        self.assertTrue(self.lock.exists())
        self.run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
