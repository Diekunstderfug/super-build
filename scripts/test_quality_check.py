import argparse
import contextlib
import io
import json
import sys
import tempfile
import unittest
import unittest.mock
import venv
from pathlib import Path

import bootstrap_tools
import quality_check as quality


class QualityTests(unittest.TestCase):
    def test_missing_zero_or_null_analysis_is_not_pass(self):
        for entries in ([], [{'coverage': None, 'crap': None}], [{'coverage': 0, 'crap': 2}]):
            self.assertEqual(quality.assess({'entries': entries}, {'candidates': []})['state'], 'evidence-gap')

    def test_exact_threshold_and_duplicates_require_review(self):
        report = quality.assess({'entries': [{'coverage': 100, 'crap': 10}]}, {'candidates': [{}]})
        self.assertEqual(report['state'], 'review-required')
        self.assertEqual(len(report['review_items']), 2)

    def test_zero_mutants_and_uncovered_are_gaps(self):
        crap = {'entries': [{'coverage': 100, 'crap': 1}]}
        for reports in ([], [{'forms': [{'killed': 1, 'uncovered': 2}]}]):
            self.assertEqual(quality.assess(crap, {'candidates': []}, reports)['state'], 'evidence-gap')

    def test_failing_baseline_cannot_succeed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'source.py').write_text('value = 1\n')
            args = argparse.Namespace(repo=root, paths=['source.py'], profile='quick-mvp',
                                      test_command=f'{sys.executable} -c "raise SystemExit(1)"', seconds=10, workers=1)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(quality.run(args), 2)

    def test_quick_mvp_does_not_require_an_installation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'source.py').touch()
            args = argparse.Namespace(repo=root, paths=['source.py'], profile='quick-mvp',
                                      test_command=f'{sys.executable} -c pass', seconds=10, workers=1)
            with unittest.mock.patch.object(bootstrap_tools, 'discover_bin',
                                            side_effect=bootstrap_tools.BootstrapError('Invalid installation')), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(quality.run(args), 0)

    def test_unsupported_source_stops_before_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'kernel.cu').write_text('')
            args = argparse.Namespace(repo=root, paths=['kernel.cu'])
            with self.assertRaises(quality.QualityError):
                quality.run(args)

    def standard_project(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / 'source.py').write_text('value = 1\n', encoding='utf-8')
        bin_dir = root / 'bin'
        bin_dir.mkdir()
        (bin_dir / 'crapper').write_text(
            '#!/usr/bin/env python3\nimport pathlib\n'
            'pathlib.Path("target/cov/lcov.info").write_text("ok")\n'
            'pathlib.Path(".metrics").mkdir(exist_ok=True)\n'
            'pathlib.Path(".metrics/crap.edn").write_text("{:entries [{:coverage 100 :crap 1}]}")\n',
            encoding='utf-8',
        )
        (bin_dir / 'crapper').chmod(0o755)
        (bin_dir / 'dryer').write_text(
            '#!/usr/bin/env python3\nimport pathlib\n'
            'pathlib.Path(".metrics/dry.edn").write_text("{:candidates []}")\n',
            encoding='utf-8',
        )
        (bin_dir / 'dryer').chmod(0o755)
        return argparse.Namespace(
            repo=root, bin=bin_dir, paths=['source.py'], profile='standard',
            test_command=f'{sys.executable} -c "raise SystemExit(99)"',
            coverage_command='echo cov', coverage_report='target/cov/lcov.info',
            seconds=10, workers=1,
        )

    def run_project(self, args):
        snapshots = [{'entries': [{'coverage': 100, 'crap': 1}]}, {'candidates': []}]
        with unittest.mock.patch.object(quality, 'read_edn', side_effect=snapshots), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            code = quality.run(args)
        return code, json.loads(output.getvalue())

    def test_standard_auto_creates_coverage_dir_and_skips_duplicate_baseline(self):
        args = self.standard_project()
        ruff = args.bin / 'ruff'
        ruff.write_text('#!/bin/sh\nexit 0\n')
        ruff.chmod(0o755)
        code, report = self.run_project(args)
        self.assertEqual(code, 0)
        self.assertTrue((args.repo / 'target/cov').is_dir())
        self.assertEqual(report['tool_bin'], str(args.bin))
        self.assertEqual(report['ruff'], {'path': str(ruff), 'exit_code': 0})

    def test_project_ruff_findings_require_review_and_keep_other_evidence(self):
        args = self.standard_project()
        (args.repo / 'other.js').touch()
        args.paths.append('other.js')
        (args.bin / 'ruff').touch()
        ruff = args.repo / '.venv/bin/ruff'
        ruff.parent.mkdir(parents=True)
        ruff.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nexit 1\n')
        ruff.chmod(0o755)
        code, report = self.run_project(args)
        self.assertEqual((code, report['state']), (1, 'review-required'))
        self.assertEqual(report['ruff'], {'path': str(ruff), 'exit_code': 1})
        self.assertIn('Ruff', report['review_items'][0])
        log = (Path(report['logs']) / 'ruff.log').read_text().splitlines()
        self.assertEqual(log[0], 'check')
        self.assertTrue({'--no-fix', '--no-cache', '--no-fix-only'}.issubset(log))
        self.assertEqual(log[log.index('--') + 1:], ['source.py'])
        self.assertTrue((args.repo / '.metrics/crap.edn').is_file())
        self.assertTrue((args.repo / '.metrics/dry.edn').is_file())

    def test_rigorous_blocks_on_ruff_errors(self):
        args = self.standard_project()
        args.profile = 'rigorous'
        (args.bin / 'mutator').touch()
        ruff = args.bin / 'ruff'
        ruff.write_text('#!/bin/sh\nexit 2\n')
        ruff.chmod(0o755)
        code, report = self.run_project(args)
        self.assertEqual((code, report['state']), (2, 'blocked'))
        self.assertEqual(report['ruff']['exit_code'], 2)
        self.assertIn('Ruff', report['reason'])

    def test_standard_requires_ruff_only_for_python(self):
        args = self.standard_project()
        code, report = self.run_project(args)
        self.assertEqual((code, report['state']), (2, 'blocked'))
        self.assertIn('ruff', report['reason'])
        (args.repo / 'other.js').touch()
        args.paths = ['other.js']
        code, report = self.run_project(args)
        self.assertEqual(code, 0)
        self.assertNotIn('ruff', report)

    def test_bin_precedence_and_discovery_error(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            local = root / 'current'
            local.mkdir()
            with unittest.mock.patch.object(sys, 'executable', str(local / 'python')), \
                 unittest.mock.patch.object(bootstrap_tools, 'discover_bin') as discover:
                discover.return_value = root / 'shared'
                self.assertEqual(quality.discover_tool_bin(), root / 'shared')
                discover.side_effect = bootstrap_tools.BootstrapError('Invalid installation')
                with self.assertRaisesRegex(quality.QualityError, 'Invalid installation'):
                    quality.discover_tool_bin()
                (local / 'crapper').touch()
                self.assertEqual(quality.discover_tool_bin(), local)
                self.assertEqual(quality.discover_tool_bin(root / 'chosen'), root / 'chosen')

    def test_user_bin_links_lead_to_toolkit_python(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            binary = root / 'host/venv/bin'
            binary.mkdir(parents=True)
            (root / 'host/installation.json').touch()
            (binary / 'crapper').touch()
            (root / 'crapper').symlink_to(binary / 'crapper')
            with unittest.mock.patch.object(sys, 'executable', str(root / 'python3.11')):
                self.assertEqual(quality.discover_tool_bin(), binary)
                self.assertEqual(quality.discover_tool_bin(root), binary)

    def test_missing_tool_fast_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'source.py').write_text('value = 1\n', encoding='utf-8')
            # Fast-fail when required tool binaries are missing (before running any command)
            empty_bin = root / 'empty-bin'
            empty_bin.mkdir()
            args = argparse.Namespace(
                repo=root, bin=empty_bin, paths=['source.py'], profile='standard',
                coverage_command='echo should_not_run', coverage_report='cov.info',
                seconds=10, workers=1,
            )
            with self.assertRaisesRegex(quality.QualityError, 'Required quality tool not found'):
                quality.run(args)

    def test_read_edn_uses_tool_venv_even_when_python_symlinks_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            venv.create(root, symlinks=True, with_pip=False)
            py_helper = root / 'bin'
            self.assertEqual((py_helper / 'python').resolve(), Path(sys.executable).resolve())
            site, = (root / 'lib').glob('python*/site-packages')
            (site / 'edn_format.py').write_text(
                'def loads(text): return {":entries": [{":coverage": 100, ":crap": 1}]}\n')
            edn_file = root / 'crap.edn'
            edn_file.write_text('{:entries [{:coverage 100 :crap 1}]}', encoding='utf-8')
            with unittest.mock.patch.dict(sys.modules, {'edn_format': None}):
                parsed = quality.read_edn(edn_file, tool_bin=py_helper)
            self.assertEqual(parsed, {'entries': [{'coverage': 100, 'crap': 1}]})


if __name__ == '__main__':
    unittest.main()
