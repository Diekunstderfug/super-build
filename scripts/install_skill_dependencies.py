#!/usr/bin/env python3
"""Preview, install or check selected PDF skill dependencies on the worker host."""

import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import venv


ROOT = Path(__file__).resolve().parents[1]
DOCLING_VERSION = '2.159.0'
DOCLING_INTEL_MAC_VERSION = '2.73.0'
NATIVE_PACKAGES = {
    'Linux': {'poppler': ('poppler-utils',), 'tesseract': ('tesseract-ocr', 'tesseract-ocr-eng')},
    'Darwin': {'poppler': ('poppler',), 'tesseract': ('tesseract',)},
    'Windows': {'poppler': ('oschwartz10612.Poppler',), 'tesseract': ('tesseract-ocr.tesseract',)},
}


def run(command, *, capture=False):
    command = [str(part) for part in command]
    result = subprocess.run(command, check=True, capture_output=capture, text=True)
    return result.stdout if capture else None


def native_ready(tool):
    if tool == 'poppler':
        return bool(shutil.which('pdftoppm') and shutil.which('pdftotext'))
    executable = shutil.which('tesseract')
    return bool(executable and 'eng' in run([executable, '--list-langs'], capture=True).splitlines())


def native_commands(system, tools):
    if not tools:
        return []
    packages = [package for tool in tools for package in NATIVE_PACKAGES[system][tool]]
    if system == 'Linux':
        elevate = [] if os.geteuid() == 0 else ['sudo']
        return [elevate + ['apt-get', 'update'], elevate + ['apt-get', 'install', *packages]]
    if system == 'Darwin':
        return [['brew', 'install', *packages]]
    return [['winget', 'install', '--exact', '--source', 'winget', '--id', package]
            for package in packages]


def check_docling(python, cli, expected):
    run([python, '-m', 'pip', 'check'])
    installed = run([python, '-c', 'from importlib.metadata import version; print(version("docling"))'],
                    capture=True).strip()
    if installed != expected:
        raise ValueError(f'Expected Docling {expected}. Found {installed}. Run --apply to reconcile.')
    run([cli, '--version'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--docling', action='store_true', help='Install the pinned Docling package in a private venv')
    parser.add_argument('--models', action='store_true', help='Include Docling and prefetch its default models')
    parser.add_argument('--poppler', action='store_true', help='Install or check pdftoppm and pdftotext')
    parser.add_argument('--tesseract', action='store_true', help='Install or check Tesseract with English data')
    parser.add_argument('--root', type=Path, default=ROOT / '.multica' / 'skill-tools',
                        help='Directory for the optional Docling environment and models')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--plan', action='store_true', help='Preview selected dependencies (default)')
    mode.add_argument('--apply', action='store_true', help='Install selected dependencies')
    mode.add_argument('--doctor', action='store_true', help='Check selected dependencies')
    args = parser.parse_args()
    docling = args.docling or args.models
    native = [name for name in ('poppler', 'tesseract') if getattr(args, name)]
    if not (docling or native):
        parser.error('Select at least one of --docling, --models, --poppler or --tesseract')

    system = platform.system()
    if system not in NATIVE_PACKAGES:
        raise ValueError('Supported platforms are Windows, Ubuntu and macOS')
    intel_mac = system == 'Darwin' and platform.machine().lower() == 'x86_64'
    if docling and intel_mac and not (3, 10) <= sys.version_info[:2] <= (3, 12):
        raise ValueError('Use Python 3.10 to 3.12 for the Intel Mac Docling build')
    if docling and system == 'Darwin' and not intel_mac and int(platform.mac_ver()[0].split('.')[0]) < 14:
        raise ValueError('The pinned Apple Silicon Docling parser requires macOS 14 or newer')
    version = DOCLING_INTEL_MAC_VERSION if intel_mac else DOCLING_VERSION
    base = args.root.expanduser().resolve()
    environment = base / f'docling-{version}-py{sys.version_info.major}.{sys.version_info.minor}'
    windows = system == 'Windows'
    executables = environment / ('Scripts' if windows else 'bin')
    python = executables / ('python.exe' if windows else 'python')
    cli = executables / ('docling.exe' if windows else 'docling')
    tools = executables / ('docling-tools.exe' if windows else 'docling-tools')
    models = base / f'docling-{version}-models'
    models_marker = models / '.prefetch-complete'
    packages = [f'docling=={version}']
    if intel_mac:
        packages += ['docling-parse==4.7.2', 'torch==2.2.2', 'torchvision==0.17.2', 'numpy<2']
    pip_install = [python, '-m', 'pip', 'install', '--only-binary=:all:', *packages]
    download = [tools, 'models', 'download', '--output-dir', models]

    if docling:
        print(f'Docling executable: {cli}', flush=True)
        print(f'Python packages: {", ".join(packages)}', flush=True)
    if args.models:
        print(f'Model directory for --artifacts-path: {models}', flush=True)
    for tool in native:
        print(f'{tool}: {", ".join(NATIVE_PACKAGES[system][tool])}', flush=True)
    if not (args.apply or args.doctor):
        print('Preview complete. Add --apply to install.')
        return

    pending = [tool for tool in native if not native_ready(tool)]
    if args.apply:
        for command in native_commands(system, pending):
            if not shutil.which(command[0]):
                raise ValueError(f'{command[0]} is required to install the selected native packages')
            run(command)
    missing = [tool for tool in pending if not native_ready(tool)]
    if missing:
        raise ValueError(f'Unavailable: {", ".join(missing)}. Check PATH and English OCR data in the worker session. '
                         'On Windows, reopen the shell and run --doctor after installation.')

    if docling and args.apply:
        base.mkdir(parents=True, exist_ok=True)
        lock = base / '.docling-install.lock'
        try:
            with lock.open('x') as handle:
                handle.write('Docling installation in progress\n')
        except FileExistsError as error:
            raise ValueError(f'An installation lock exists at {lock}. Check whether installation is still running.') from error
        try:
            venv.EnvBuilder(with_pip=True).create(environment)
            run(pip_install)
            check_docling(python, cli, version)
            if args.models:
                models.mkdir(exist_ok=True)
                run(download)
                models_marker.touch()
        finally:
            lock.unlink()
    elif docling:
        if not (python.is_file() and cli.is_file()):
            raise ValueError(f'Docling is missing from {environment}. Run --apply.')
        check_docling(python, cli, version)
        if args.models and not models_marker.is_file():
            raise ValueError('Model prefetch was not recorded. Run --models --apply.')

    print('Selected dependencies are available on this host.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Optional dependency setup stopped: {error}') from error
