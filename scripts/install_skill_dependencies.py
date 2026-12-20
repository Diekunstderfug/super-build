#!/usr/bin/env python3
"""Preview, install or check selected PDF skill dependencies on the worker host."""

# Adapted from Multica Engineer Practices 3fd451f (MIT, see README.md#license).
import argparse
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCLING_VERSION = '2.159.0'
DOCLING_INTEL_MAC_VERSION = '2.73.0'
NATIVE_PACKAGES = {
    'Linux': {'poppler': 'poppler-utils', 'tesseract': 'tesseract-ocr'},
    'Darwin': {'poppler': 'poppler', 'tesseract': 'tesseract'},
    'Windows': {'poppler': 'oschwartz10612.Poppler', 'tesseract': 'tesseract-ocr.tesseract'},
}


def run(command, *, capture=False):
    result = subprocess.run([str(part) for part in command], check=True, capture_output=capture,
                            text=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    return result.stdout if capture else None


def native_commands(system, tools, languages):
    packages = [NATIVE_PACKAGES[system][tool] for tool in tools]
    if system == 'Linux':
        packages += ['tesseract-ocr-' + lang.replace('_', '-') for lang in languages]
    if not packages:
        return []
    if system == 'Linux':
        elevate = [] if os.geteuid() == 0 else ['sudo']
        return [elevate + ['apt-get', 'update'], elevate + ['apt-get', 'install', *packages]]
    if system == 'Darwin':
        return [['brew', 'install', *packages]]
    return [['winget', 'install', '--exact', '--source', 'winget', '--id', package]
            for package in packages]


def missing_native(tools, languages):
    missing = []
    if 'poppler' in tools and not (shutil.which('pdftoppm') and shutil.which('pdftotext')):
        missing.append('poppler')
    if 'tesseract' in tools:
        executable = shutil.which('tesseract')
        if not executable:
            missing.append('tesseract')
        else:
            available = run([executable, '--list-langs'], capture=True).splitlines()
            languages = [lang for lang in languages if lang not in available]
    return missing, languages


def setup_native(system, tools, languages, apply):
    missing, data = missing_native(tools, languages)
    if apply:
        commands = native_commands(system, missing, data)
        for command in commands:
            if not shutil.which(command[0]) or (system == 'Linux' and not shutil.which('apt-get')):
                raise ValueError(f'Cannot run {" ".join(command)}. Install the missing packages manually.')
            run(command)
        if commands:
            missing, data = missing_native(tools, languages)
    if missing or data:
        problems = []
        if missing:
            problems.append('Check worker PATH for ' + ', '.join(missing))
        if data:
            problems.append('Check Tesseract language data for ' + ', '.join(data))
        raise ValueError('. '.join(problems) + '. Run --doctor again in the worker session.')


def docling_packages(system):
    if system == 'Darwin':
        if platform.machine().lower() == 'x86_64':
            if not (3, 10) <= sys.version_info[:2] <= (3, 12):
                raise ValueError('Use Python 3.10 to 3.12 for the Intel Mac Docling build')
            return DOCLING_INTEL_MAC_VERSION, ['docling-parse==4.7.2', 'torch==2.2.2',
                                                'torchvision==0.17.2', 'numpy<2']
        if int(platform.mac_ver()[0].split('.')[0]) < 14:
            raise ValueError('The pinned Apple Silicon Docling parser requires macOS 14 or newer')
    return DOCLING_VERSION, []


def check_docling(uv, python, cli, expected):
    if not (python.is_file() and cli.is_file() and os.access(cli, os.X_OK)):
        raise ValueError(f'Docling is missing at {cli}. Run --docling --apply.')
    run([uv, 'pip', 'check', '--offline', '--no-cache', '--python', python])
    installed = run([python, '-I', '-B', '-c', 'from importlib.metadata import version; print(version("docling"))'],
                    capture=True).strip()
    if installed != expected:
        raise ValueError(f'Expected Docling {expected}. Found {installed}. Run --docling --apply.')


def check_model_files(artifacts):
    # Catch an empty directory or a leftover marker without loading any model.
    if not any(path.is_file() and path.stat().st_size and not path.name.startswith('.')
               for path in artifacts.rglob('*')):
        raise ValueError(f'No model files found under {artifacts}. Run --models --apply.')
    print('Model files found. Test the intended pipeline to verify model coverage and usability.')


def setup_docling(system, root, models, apply, doctor):
    version, extra = docling_packages(system)
    packages = [f'docling=={version}', *extra]
    base = root.expanduser().resolve()
    environment = base / f'docling-{version}-py{sys.version_info.major}.{sys.version_info.minor}'
    windows = system == 'Windows'
    executables = environment / ('Scripts' if windows else 'bin')
    python = executables / ('python.exe' if windows else 'python')
    cli = executables / ('docling.exe' if windows else 'docling')
    tools = executables / ('docling-tools.exe' if windows else 'docling-tools')
    artifacts = base / f'docling-{version}-models'
    marker = artifacts / '.prefetch-complete'
    print(f'Docling executable: {cli}', flush=True)
    print(f'Private uv environment packages: {", ".join(packages)}', flush=True)
    if models:
        print(f'Default model directory for --artifacts-path: {artifacts}', flush=True)
    if not (apply or doctor):
        return

    uv = shutil.which('uv')
    if not uv:
        raise ValueError('Install uv on the worker to manage the private Docling environment.')
    if environment.is_symlink() or (models and artifacts.is_symlink()):
        raise ValueError('Choose a private --root without symlinked environment or model directories.')
    if doctor:
        check_docling(uv, python, cli, version)
        if models:
            if not marker.is_file():
                raise ValueError('Model prefetch was not recorded. Run --models --apply.')
            check_model_files(artifacts)
        return

    base.mkdir(parents=True, exist_ok=True)
    lock = base / '.docling-install.lock'
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as error:
        raise ValueError(f'An installation lock exists at {lock}. Check whether installation is running.') from error
    try:
        if not environment.exists():
            run([uv, 'venv', '--no-project', '--python', sys.executable, environment])
        elif not ((environment / 'pyvenv.cfg').is_file() and python.is_file()):
            raise ValueError(f'Incomplete environment at {environment}. Choose a different --root.')
        run([uv, 'pip', 'install', '--python', python, '--only-binary', ':all:', *packages])
        check_docling(uv, python, cli, version)
        run([cli, '--version'])
        if models:
            artifacts.mkdir(exist_ok=True)
            marker.unlink(missing_ok=True)
            run([tools, 'models', 'download', '--output-dir', artifacts])
            check_model_files(artifacts)
            marker.touch()
    finally:
        lock.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--docling', action='store_true', help='Select pinned Docling in a private uv venv')
    parser.add_argument('--models', action='store_true', help='Include Docling and prefetch its default models')
    parser.add_argument('--poppler', action='store_true', help='Select pdftoppm and pdftotext')
    parser.add_argument('--tesseract', action='store_true', help='Select the Tesseract OCR engine')
    parser.add_argument('--ocr-lang', action='append', default=[], metavar='CODE',
                        help='Tesseract language required by the scans, e.g. chi_sim (repeat for more)')
    parser.add_argument('--root', type=Path, default=ROOT / '.multica' / 'skill-tools',
                        help='Directory for the optional Docling environment and models')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--plan', action='store_true', help='Preview selected dependencies (default)')
    mode.add_argument('--apply', action='store_true', help='Install selected dependencies')
    mode.add_argument('--doctor', action='store_true', help='Check selected dependencies without installing')
    args = parser.parse_args(argv)
    docling = args.docling or args.models
    native = [name for name in ('poppler', 'tesseract') if getattr(args, name)]
    if args.ocr_lang and not args.tesseract:
        parser.error('--ocr-lang requires --tesseract')
    languages = list(dict.fromkeys(args.ocr_lang))
    if any(not re.fullmatch(r'[a-z]{3}(?:_[a-z0-9]+)*', lang) for lang in languages):
        parser.error('Use one Tesseract language code per --ocr-lang, e.g. chi_sim or eng')
    if not (docling or native):
        parser.error('Select at least one of --docling, --models, --poppler or --tesseract')

    system = platform.system()
    if system not in NATIVE_PACKAGES:
        raise ValueError('Supported platforms are Windows, Ubuntu and macOS')
    if native:
        if languages:
            print('Required Tesseract data: ' + ', '.join(languages), flush=True)
            if system != 'Linux':
                print('Provision extra language data separately on this platform.', flush=True)
        if not args.doctor:
            for command in native_commands(system, native, languages):
                print('If needed: ' + ' '.join(command), flush=True)
        if args.apply or args.doctor:
            setup_native(system, native, languages, args.apply)
    if docling:
        setup_docling(system, args.root, args.models, args.apply, args.doctor)
    if args.apply or args.doctor:
        print('Selected dependency checks passed on this host.')
    else:
        print('Preview complete. Add --apply to install.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Optional dependency setup stopped: {error}') from error
