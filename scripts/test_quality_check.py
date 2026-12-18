import argparse
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
import unittest.mock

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

    def test_unsupported_source_stops_before_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'kernel.cu').write_text('')
            args = argparse.Namespace(repo=root, paths=['kernel.cu'])
            with self.assertRaises(quality.QualityError):
                quality.run(args)

    def test_standard_auto_creates_coverage_dir_and_skips_duplicate_baseline(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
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
            args = argparse.Namespace(
                repo=root, bin=bin_dir, paths=['source.py'], profile='standard',
                test_command=f'{sys.executable} -c "raise SystemExit(99)"',
                coverage_command='echo cov', coverage_report='target/cov/lcov.info',
                seconds=10, workers=1,
            )
            with unittest.mock.patch.object(quality, 'read_edn', side_effect=[{'entries': [{'coverage': 100, 'crap': 1}]}, {'candidates': []}]), \
                 contextlib.redirect_stdout(io.StringIO()):
                code = quality.run(args)
            self.assertEqual(code, 0)
            self.assertTrue((root / 'target/cov').is_dir())

    def test_discover_tool_bin_read_edn_fallback_and_missing_tool_fast_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'source.py').write_text('value = 1\n', encoding='utf-8')
            fake_root = root / 'repo-root'
            bin1 = fake_root / '.multica' / 'tools' / 'env-a' / 'venv' / 'bin'
            bin2 = fake_root / '.multica' / 'tools' / 'env-b' / 'venv' / 'bin'
            bin1.mkdir(parents=True)
            (bin1 / 'crapper').write_text('#!/bin/sh\n', encoding='utf-8')

            with unittest.mock.patch.object(quality, 'ROOT', fake_root):
                self.assertEqual(quality.discover_tool_bin(), bin1)
                bin2.mkdir(parents=True)
                (bin2 / 'crapper').write_text('#!/bin/sh\n', encoding='utf-8')
                with self.assertRaisesRegex(quality.QualityError, 'Multiple toolkit environments'):
                    quality.discover_tool_bin()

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

            # read_edn falls back to tool_bin/python when current interpreter lacks edn_format
            py_helper = root / 'tool-bin'
            py_helper.mkdir()
            (py_helper / 'python').write_text(
                '#!/usr/bin/env python3\nimport json\nprint(json.dumps({"entries": [{"coverage": 100, "crap": 1}]}))\n',
                encoding='utf-8',
            )
            (py_helper / 'python').chmod(0o755)
            edn_file = root / 'crap.edn'
            edn_file.write_text('{:entries [{:coverage 100 :crap 1}]}', encoding='utf-8')
            with unittest.mock.patch.dict(sys.modules, {'edn_format': None}):
                parsed = quality.read_edn(edn_file, tool_bin=py_helper)
            self.assertEqual(parsed, {'entries': [{'coverage': 100, 'crap': 1}]})


if __name__ == '__main__':
    unittest.main()
