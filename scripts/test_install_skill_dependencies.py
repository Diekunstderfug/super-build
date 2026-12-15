"""Verify command selection and isolated package installation without downloads."""

from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import install_skill_dependencies as dependencies


class SkillDependencyTests(unittest.TestCase):
    def invoke(self, system, *args):
        output = io.StringIO()
        with patch.object(sys, 'argv', ['install_skill_dependencies.py', *args]), \
                patch.object(dependencies.platform, 'system', return_value=system), redirect_stdout(output):
            dependencies.main()
        return output.getvalue()

    def test_preview_uses_windows_paths_without_installation(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(dependencies, 'run') as run:
            root = Path(temporary) / 'preview'
            output = self.invoke('Windows', '--models', '--poppler', '--tesseract', '--root', str(root))
            self.assertIn(str(Path('Scripts') / 'docling.exe'), output)
            self.assertIn('oschwartz10612.Poppler', output)
            self.assertIn('tesseract-ocr.tesseract', output)
            self.assertFalse(root.exists())
            run.assert_not_called()

    def test_native_packages_match_platform(self):
        selected = ['poppler', 'tesseract']
        self.assertEqual(dependencies.native_commands('Darwin', selected),
                         [['brew', 'install', 'poppler', 'tesseract']])
        with patch.object(dependencies.os, 'geteuid', return_value=1000, create=True):
            apt = dependencies.native_commands('Linux', selected)
        self.assertEqual(apt[0], ['sudo', 'apt-get', 'update'])
        self.assertEqual(apt[1], ['sudo', 'apt-get', 'install', 'poppler-utils',
                                  'tesseract-ocr', 'tesseract-ocr-eng'])
        self.assertEqual(dependencies.native_commands('Windows', selected)[0],
                         ['winget', 'install', '--exact', '--source', 'winget',
                          '--id', 'oschwartz10612.Poppler'])

    def test_apply_models_uses_private_venv(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(dependencies, 'run') as run, \
                patch.object(dependencies, 'check_docling') as check, \
                patch.object(dependencies.venv, 'EnvBuilder') as builder:
            root = Path(temporary)
            self.invoke('Linux', '--models', '--root', temporary, '--apply')
            environment = builder.return_value.create.call_args.args[0]
            self.assertEqual(environment.parent, root)
            python = environment / 'bin' / 'python'
            check.assert_called_once_with(python, environment / 'bin' / 'docling', dependencies.DOCLING_VERSION)
            install, prefetch = [call.args[0] for call in run.call_args_list]
            self.assertEqual(install[:4], [python, '-m', 'pip', 'install'])
            self.assertIn(f'docling=={dependencies.DOCLING_VERSION}', install)
            self.assertEqual(prefetch[:4],
                             [environment / 'bin' / 'docling-tools', 'models', 'download', '--output-dir'])
            self.assertTrue((prefetch[-1] / '.prefetch-complete').is_file())
            self.assertFalse((root / '.docling-install.lock').exists())


if __name__ == '__main__':
    unittest.main()
