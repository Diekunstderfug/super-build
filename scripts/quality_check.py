"""Run bounded quality evidence on explicitly named files; never grants approval."""
import argparse
import hashlib
import json
import os
import shlex
import signal
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path

import bootstrap_tools

SUPPORTED = {'.py', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.java', '.go', '.rs', '.clj', '.cljc', '.cljs'}


class QualityError(Exception):
    pass


def discover_tool_bin(explicit_bin=None):
    local_bin = Path(explicit_bin) if explicit_bin is not None else Path(sys.executable).parent
    # A user bin directory can contain both uv Python shims and our four command links.
    crapper = local_bin / 'crapper'
    if crapper.is_symlink() and crapper.is_file():
        linked = crapper.resolve().parent
        if (linked.parent.parent / 'installation.json').is_file():
            return linked
    if explicit_bin is not None:
        return local_bin
    if crapper.is_file():
        return local_bin
    try:
        return bootstrap_tools.discover_bin() or local_bin
    except bootstrap_tools.BootstrapError as error:
        raise QualityError(str(error)) from error


def _read_edn_via_tool_python(path, tool_bin):
    venv_python = Path(tool_bin) / 'python'
    # Separate venvs often link to the same system Python.
    if not venv_python.is_file() or venv_python.parent == Path(sys.executable).parent:
        return None
    helper = (
        'import json, pathlib, sys; from collections.abc import Mapping; import edn_format; '
        'norm = lambda v: ({str(k).lstrip(":"): norm(x) for k, x in v.items()} if isinstance(v, Mapping) '
        'else ([norm(x) for x in v] if isinstance(v, (list, tuple)) or type(v).__name__ == "ImmutableList" else v)); '
        'print(json.dumps(norm(edn_format.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")))))'
    )
    try:
        proc = subprocess.run([str(venv_python), '-c', helper, str(path)], capture_output=True,
                              text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise QualityError(f'Cannot parse quality report: {path.name}') from error
    if proc.returncode:
        if 'No module named' in proc.stderr and 'edn_format' in proc.stderr:
            raise QualityError('Use the installed toolkit Python: edn-format is required')
        raise QualityError(f'Cannot parse quality report: {path.name}')
    try:
        result = json.loads(proc.stdout)
    except ValueError as error:
        raise QualityError(f'Cannot parse quality report: {path.name}') from error
    if not isinstance(result, dict):
        raise QualityError(f'Unexpected quality report shape: {path.name}')
    return result


def read_edn(path, tool_bin=None):
    try:
        import edn_format
    except ImportError as error:
        if tool_bin is not None:
            parsed = _read_edn_via_tool_python(path, tool_bin)
            if parsed is not None:
                return parsed
        raise QualityError('Use the installed toolkit Python: edn-format is required') from error

    def normalize(value):
        if isinstance(value, Mapping):
            return {str(k).lstrip(':'): normalize(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)) or type(value).__name__ == 'ImmutableList':
            return [normalize(v) for v in value]
        return value
    try:
        result = normalize(edn_format.loads(path.read_text(encoding='utf-8')))
    except Exception as error:
        raise QualityError(f'Cannot parse quality report: {path.name}') from error
    if not isinstance(result, dict):
        raise QualityError(f'Unexpected quality report shape: {path.name}')
    return result


def execute(command, root, deadline, log):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise QualityError('Quality-check budget exhausted')
    with log.open('w', encoding='utf-8') as output:
        process = subprocess.Popen(command, cwd=root, stdout=output, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            return process.wait(timeout=remaining)
        except subprocess.TimeoutExpired as error:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            raise QualityError('Quality-check budget exhausted; process group stopped') from error


def assess(crap, duplicates, mutations=None, *, ruff_findings=False):
    gaps, findings = [], []
    if ruff_findings:
        findings.append('Review Ruff diagnostics in ruff.log')
    entries = crap.get('entries', [])
    if not entries:
        gaps.append('No analyzed functions')
    if any(e.get('coverage') is None or e.get('crap') is None for e in entries):
        gaps.append('Missing coverage or CRAP measurement')
    if any(e.get('coverage', 0) == 0 for e in entries):
        gaps.append('One or more analyzed functions have zero reported coverage')
    if any(e.get('crap') is not None and e['crap'] >= 10 for e in entries):
        findings.append('CRAP score at or above 10 requires scoped review')
    if duplicates.get('candidates'):
        findings.append('Duplicate candidates require semantic review')
    if mutations is not None:
        forms = [form for report in mutations for form in report.get('forms', [])]
        if sum(f.get('killed', 0) + f.get('survived', 0) for f in forms) == 0:
            gaps.append('No executed mutants')
        if any(f.get('uncovered', 0) for f in forms):
            gaps.append('Uncovered mutation sites')
        if any(f.get('survived', 0) for f in forms):
            findings.append('Surviving mutants require test-effectiveness review')
        findings.append('Interpret mutation logs: a killed mutant can include timeout or compile failure')
    return {'evidence_gaps': gaps, 'review_items': findings,
            'state': 'evidence-gap' if gaps else ('review-required' if findings else 'checks-complete'),
            'independent_review': 'not established by this command'}


def run(args):
    root = args.repo.resolve()
    paths = []
    for name in args.paths:
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path.suffix not in SUPPORTED:
            raise QualityError(f'Unsupported, absent or outside-scope file: {name}')
        paths.append(path)
    test_cmd = (getattr(args, 'test_command', None) or '').strip()
    if args.seconds <= 0 or args.workers < 1:
        raise QualityError('Positive time and worker limits are required')
    if args.profile in ('quick-mvp', 'rigorous') and not test_cmd:
        raise QualityError('Test command is required for quick-mvp and rigorous profiles')
    if args.profile != 'quick-mvp' and (not args.coverage_command or not args.coverage_report):
        raise QualityError('Standard/rigorous checks require an explicit coverage command and report path')
    if args.profile != 'quick-mvp':
        tool_bin = discover_tool_bin(getattr(args, 'bin', None)).absolute()
        required_tools = ('crapper', 'dryer', 'mutator') if args.profile == 'rigorous' else ('crapper', 'dryer')
        for tool in required_tools:
            if not (tool_bin / tool).is_file():
                raise QualityError(f'Required quality tool not found in {tool_bin}: {tool}')
    report_dir = root / '.quality-evidence' / str(time.time_ns())
    report_dir.mkdir(parents=True)
    start_ns = time.time_ns()
    deadline = time.monotonic() + args.seconds
    digest = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    report = {'candidate_files': digest, 'profile': args.profile, 'logs': str(report_dir)}
    try:
        # In standard/rigorous, crapper runs --coverage-command (which runs and gates on the test suite),
        # so skip the duplicate pre-crapper baseline run unless explicitly requested via --run-baseline.
        if args.profile == 'quick-mvp' or getattr(args, 'run_baseline', False):
            if not test_cmd:
                raise QualityError('Test command is required to run baseline checks')
            if execute(shlex.split(test_cmd), root, deadline, report_dir / 'baseline.log'):
                raise QualityError('Baseline tests failed; quality interpretation blocked')
        if args.profile == 'quick-mvp':
            report.update(state='checks-complete', independent_review='not established by this command')
        else:
            report['tool_bin'] = str(tool_bin)
            coverage = (root / args.coverage_report).resolve()
            if not coverage.is_relative_to(root):
                raise QualityError('Coverage report path must stay inside the repository')
            coverage.parent.mkdir(parents=True, exist_ok=True)
            relative = [str(p.relative_to(root)) for p in paths]
            python_files = [name for name in relative if name.endswith('.py')]
            ruff_code = None
            if python_files:
                project_ruff = root / '.venv/bin/ruff'
                ruff = project_ruff if project_ruff.is_file() else tool_bin / 'ruff'
                report['ruff'] = {'path': str(ruff)}
                lint = [str(ruff), 'check', '--no-fix', '--no-cache', '--no-fix-only',
                        '--no-force-exclude', '--', *python_files]
                ruff_code = execute(lint, root, deadline, report_dir / 'ruff.log')
                report['ruff']['exit_code'] = ruff_code
                if ruff_code not in (0, 1):
                    raise QualityError(f'Ruff check failed (exit {ruff_code}), see ruff.log')
            command = [str(tool_bin / 'crapper'), '--coverage-command', args.coverage_command, *relative]
            if execute(command, root, deadline, report_dir / 'crapper.log'):
                raise QualityError('Complexity/coverage command failed')
            if not coverage.is_file() or coverage.stat().st_mtime_ns < start_ns:
                raise QualityError('Expected fresh project coverage report is absent')
            if execute([str(tool_bin / 'dryer'), '--threshold', '0.8', *relative], root, deadline, report_dir / 'dryer.log'):
                raise QualityError('Duplication analysis failed')
            snapshots = []
            for name in ('crap.edn', 'dry.edn'):
                path = root / '.metrics' / name
                if not path.exists() or path.stat().st_mtime_ns < start_ns:
                    raise QualityError(f'Fresh {name} is absent')
                snapshots.append(read_edn(path, tool_bin=tool_bin))
            mutations = None
            if args.profile == 'rigorous':
                mutation_start = time.time_ns()
                code = execute([str(tool_bin / 'mutator'), '--mutate-all', '--use-existing-coverage',
                                '--test-command', test_cmd, '--max-workers', str(args.workers),
                                *relative], root, deadline, report_dir / 'mutator.log')
                if code not in (0, 3):
                    raise QualityError(f'Mutation command failed or baseline invalid (exit {code})')
                mutations = [read_edn(p, tool_bin=tool_bin) for p in (root / '.metrics/mutate').glob('*.edn')
                             if p.stat().st_mtime_ns >= mutation_start]
            report.update(assess(*snapshots, mutations, ruff_findings=ruff_code == 1))
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != digest[str(p.relative_to(root))] for p in paths):
            raise QualityError('Candidate changed during checks; results cannot certify the original candidate')
    except (QualityError, OSError, ValueError) as error:
        report.update(state='blocked', reason=str(error))
    (report_dir / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 2 if report['state'] in ('blocked', 'evidence-gap') else (1 if report['state'] == 'review-required' else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--bin', type=Path, default=None, help='Toolkit venv/bin directory (auto-discovered if omitted)')
    parser.add_argument('--profile', choices=['quick-mvp', 'standard', 'rigorous'], default='standard')
    parser.add_argument('--test-command', help='Test command (required for quick-mvp and rigorous; optional for standard)')
    parser.add_argument('--coverage-command')
    parser.add_argument('--coverage-report')
    parser.add_argument('--run-baseline', action='store_true', help='Also run --test-command before crapper in standard/rigorous')
    parser.add_argument('--seconds', type=int, default=300)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('paths', nargs='+')
    return run(parser.parse_args())


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (QualityError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
