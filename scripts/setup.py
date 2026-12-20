"""One entry point for pinned host tools, native skills and Multica configuration."""
import argparse
import hashlib
import json
import os
import shutil
import time
import tomllib
from pathlib import Path

import _multica_cli as mcli
import bootstrap_tools
import install_multica
from catalog import Catalog, SKILLS, SPECS, SQUADS, add_prefix_options

ROOT = Path(__file__).resolve().parents[1]


def _build_runtime_context(root, research):
    environment = bootstrap_tools.target(root, research)
    research_context = (
        'The research pack is enabled: PDF libraries include pypdf, pdfplumber and pypdfium2; '
        'numerical/plotting libraries include NumPy and Matplotlib.'
        if research else
        'The research pack is disabled; this setup does not provision PDF or numerical/plotting libraries.'
    )
    return (
        f'{install_multica.RUNTIME_CONTEXT_PREFIX}`{environment / "venv/bin"}`. '
        f'Use `{environment / "venv/bin/python"}` for the toolkit and '
        f'`{ROOT / "scripts/quality_check.py"}` for bounded quality evidence. '
        'For Python, the runner prefers the project .venv/bin/ruff and falls back to the toolkit Ruff. '
        'Use the toolkit for crapper, dryer and mutator. Use explicit project test/coverage commands '
        'with the project interpreter. Report missing required checks even when reviewed manually. '
        'Host installation is not proof of managed-run capability; report inaccessible paths or tools. '
        + research_context
    )


def config(path, prefix=None, squad_prefix=None, *, content_only=False):
    data = tomllib.loads(path.read_text(encoding='utf-8'))
    multica = data.get('multica', {})
    if content_only:
        multica = {k: multica[k] for k in ('workspace_id', 'profile', 'squad_profiles', 'prefix', 'squad_prefix') if k in multica}
        data = {'multica': multica}
    host = data.get('host', {})
    profiles = multica.get('squad_profiles', list(SQUADS))
    if not profiles or not isinstance(profiles, list) or set(profiles) - set(SQUADS) or len(profiles) != len(set(profiles)):
        raise ValueError('squad_profiles must name unique known squad profiles')
    overrides = data.get('runtime_map', {})
    if not isinstance(overrides, dict) or set(overrides) - set(SPECS):
        raise ValueError('runtime_map contains an unknown role')
    public_to_workspace = multica.get('public_to_workspace', False)
    if public_to_workspace is not True and public_to_workspace is not False:
        raise ValueError('public_to_workspace must be a boolean')
    for section in ('model_map', 'thinking_map', 'runtime_concurrency'):
        if section in multica:
            raise ValueError(f'{section} must be a top-level table, not inside [multica]')
        if section in data and not isinstance(data[section], dict):
            raise ValueError(f'{section} must be a table')
    try:
        overrides = install_multica.parse_runtime_map(overrides)
        model_map = install_multica.parse_model_map(data.get('model_map'))
        thinking_map = install_multica.parse_thinking_map(data.get('thinking_map'))
        max_concurrent_tasks = install_multica.parse_max_concurrent_tasks(multica.get('max_concurrent_tasks'))
        runtime_concurrency = install_multica.parse_runtime_concurrency(data.get('runtime_concurrency'))
    except install_multica.InstallError as error:
        raise ValueError(str(error)) from error

    root = Path(host.get('tool_root', bootstrap_tools.DEFAULT_ROOT)).expanduser()
    if not root.is_absolute():
        root = ROOT / root
    research = host.get('research', True)
    workspace_id = str(multica.get('workspace_id', '') or '').strip()
    runtime_id = str(multica.get('runtime_id', '') or '').strip()
    args = argparse.Namespace(
        catalog=Catalog(multica.get('prefix', '') if prefix is None else prefix,
                        multica.get('squad_prefix') if squad_prefix is None else squad_prefix),
        workspace_id=workspace_id,
        runtime_id=runtime_id,
        profile=multica.get('profile'),
        squad_name=None,
        squad_profile=profiles[0],
        content_only=content_only,
        update_existing=content_only or bool(multica.get('update_existing', False)),
        apply=False,
        runtime_map=overrides,
        preserve_existing_runtimes=bool(multica.get('preserve_existing_runtimes', False)),
        public_to_workspace=public_to_workspace,
        model_map=model_map,
        thinking_map=thinking_map,
        max_concurrent_tasks=max_concurrent_tasks,
        runtime_concurrency=runtime_concurrency,
        runtime_context={},
    )
    return data, args, profiles, root, research


def _discover_local_runtimes(workspace_id, profile):
    daemon = mcli.discover_daemon_status(workspace_id, profile, cwd=ROOT, error_cls=ValueError)
    daemon_id = str(daemon.get('daemon_id') or '').strip()
    runtimes = mcli.collection(
        mcli.run_cli(['runtime', 'list'], workspace_id=workspace_id, profile=profile, read_only=True, cwd=ROOT, error_cls=ValueError),
        'runtimes',
        error_cls=ValueError,
    )
    if daemon_id:
        local = [
            mcli.id_value(r, 'runtime', error_cls=ValueError)
            for r in runtimes
            if str(r.get('daemon_id') or '').strip() == daemon_id
        ]
        if local:
            return local
        if len(runtimes) == 1 and not str(runtimes[0].get('daemon_id') or '').strip():
            return [mcli.id_value(runtimes[0], 'runtime', error_cls=ValueError)]
        return []
    if len(runtimes) == 1 and not str(runtimes[0].get('daemon_id') or '').strip():
        return [mcli.id_value(runtimes[0], 'runtime', error_cls=ValueError)]
    return []


def _resolve_ids_and_locality(data, args, options, tool_root, research):
    if options.content_only:
        if not args.workspace_id or 'REPLACE' in args.workspace_id:
            raise ValueError('--content-only requires an explicit [multica] workspace_id')
        return
    if 'REPLACE' in args.workspace_id + args.runtime_id:
        raise ValueError('Fill in the new workspace and runtime IDs in the configuration')
    if not args.workspace_id:
        discovered = mcli.discover_workspace_id(args.profile, cwd=ROOT)
        if not discovered:
            raise ValueError('workspace_id not set and could not be discovered from `multica config show`')
        args.workspace_id = discovered
    explicit_local = data.get('host', {}).get('local_runtime_ids')
    local_ids = None
    if not args.runtime_id or (not options.remote_only and explicit_local is None):
        local_ids = _discover_local_runtimes(args.workspace_id, args.profile)

    if not args.runtime_id:
        if local_ids and len(local_ids) == 1:
            args.runtime_id = local_ids[0]
        else:
            raise ValueError('runtime_id not set and could not be unambiguously discovered; set runtime_id in [multica]')

    if not options.remote_only:
        allowed_local = set(explicit_local) if explicit_local is not None else set(local_ids or ())
        required = {install_multica.runtime_for(args, role) for role in SPECS}
        if not required <= allowed_local:
            raise ValueError('Every selected runtime must be local to this host; declare host.local_runtime_ids or use --remote-only')
        context = _build_runtime_context(tool_root, research)
        args.runtime_context = {rt: context for rt in required}


def files(path):
    result = {}
    for p in path.rglob('*'):
        if p.is_symlink():
            raise ValueError(f'Refusing symlink in native skill: {p}')
        if p.is_file():
            result[p.relative_to(path).as_posix()] = p.read_bytes()
    return result


def native_plan(data, update_existing=False):
    plan = []
    for value in data.get('native', {}).get('skill_directories', []):
        base = mcli.reject_symlinks(value, label='native skill destination', error_cls=ValueError)
        for name in SKILLS:
            source, target = ROOT / 'skills' / name, base / name
            if target.exists() and not target.is_dir():
                raise ValueError(f'Native skill target is not a directory: {target}')
            action = 'create' if not target.exists() else ('reuse' if files(source) == files(target) else 'replace')
            if action == 'replace' and not update_existing:
                raise ValueError(f'Native skill differs: {target}; explicit update_existing is required')
            plan.append((source, target, action))
    return plan


def _write_snapshot(snapshot, destination):
    with open(destination, 'x', opener=lambda path, flags: os.open(path, flags, 0o600)) as output:
        json.dump(snapshot, output, indent=2)


def installation_names(catalog, profiles):
    return {
        'prefix': catalog.prefix,
        'squad_prefix': catalog.squad_prefix,
        'squad_names': {key: catalog.squad_name(key) for key in profiles},
    }


def _print_setup_summary(options, args, profiles, tool_root, research, native):
    if options.content_only:
        return
    print(json.dumps({
        'tools': None if options.remote_only else str(bootstrap_tools.target(tool_root, research)),
        'research_pack': research, 'remote_only': options.remote_only,
        'public_to_workspace': args.public_to_workspace,
        'model_map': args.model_map, 'thinking_map': args.thinking_map,
        'max_concurrent_tasks': args.max_concurrent_tasks,
        'runtime_concurrency': args.runtime_concurrency,
        'native_skills': [{'target': str(p), 'action': a} for _, p, a in native],
        'squads': profiles, 'apply': options.apply,
        **installation_names(args.catalog, profiles),
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_prefix_options(parser, from_config=True)
    parser.add_argument('--config', type=Path, help='Setup TOML (defaults to setup.local.toml for --content-only)')
    parser.add_argument('--update-existing', action='store_true', help='Update existing managed objects in place (overrides TOML update_existing=false)')
    parser.add_argument('--skip-uneditable-skills', action='store_true',
                        help='Keep a shared Multica skill unchanged on update permission denial. Requires update_existing.')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--plan', action='store_true')
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--doctor', action='store_true')
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--content-only', action='store_true',
                       help='Refresh existing Multica prompts and skill files, preserving models, runtimes and bindings')
    scope.add_argument('--host-only', action='store_true', help='Provision/check only this host, without contacting Multica')
    scope.add_argument('--remote-only', action='store_true', help='Configure/check only Multica workspace objects, without provisioning this host or injecting host tool paths')
    options = parser.parse_args()

    if options.skip_uneditable_skills and (options.content_only or options.doctor or options.host_only):
        parser.error('--skip-uneditable-skills cannot be used with --content-only, --doctor or --host-only')
    if not options.config and not options.content_only:
        parser.error('--config is required for provisioning')
    data, args, profiles, tool_root, research = config(
        options.config or ROOT / 'setup.local.toml', options.prefix, options.squad_prefix, content_only=options.content_only)
    names = installation_names(args.catalog, profiles) if not options.host_only else {}
    workspace_only = options.remote_only or options.content_only
    if options.update_existing:
        args.update_existing = True
    args.skip_uneditable_skills = options.skip_uneditable_skills
    if args.skip_uneditable_skills and not args.update_existing:
        parser.error('--skip-uneditable-skills requires --update-existing or update_existing=true')
    if workspace_only:
        native = []
    else:
        if args.preserve_existing_runtimes:
            raise ValueError('preserve_existing_runtimes requires --remote-only so local host tool paths are not injected into remote runtimes')
        native = native_plan(data, update_existing=args.update_existing)

    if not options.host_only:
        _resolve_ids_and_locality(data, args, options, tool_root, research)

    if options.doctor:
        if workspace_only:
            plan = install_multica.plan_workspace(args, profiles, check_only=True)
            if plan['drifts']:
                raise ValueError('; '.join(plan['drifts']))
            scope_name = 'content_only' if options.content_only else 'remote_only'
            print(json.dumps({**names, scope_name: True, 'workspace': 'configuration-read-back-passed'}, indent=2))
            return
        report = bootstrap_tools.doctor(bootstrap_tools.target(tool_root, research))
        for source, destination, _ in native:
            if not destination.is_dir() or files(source) != files(destination):
                raise ValueError(f'Native skill missing or changed: {destination}')
        if not options.host_only:
            plan = install_multica.plan_workspace(args, profiles, check_only=True)
            if plan['drifts']:
                raise ValueError('; '.join(plan['drifts']))
            report.update(names)
            report['workspace'] = 'configuration-read-back-passed'
        print(json.dumps(report, indent=2))
        return

    if not options.apply:
        workspace_plan = None
        if not options.host_only:
            workspace_plan = install_multica.plan_workspace(args, profiles)
            install_multica.print_plan(workspace_plan)
        _print_setup_summary(options, args, profiles, tool_root, research, native)
        print('Plan only; no tools, native skills or Multica objects installed.')
        return

    state_dir = ROOT / '.multica/setup'
    state_dir.mkdir(parents=True, exist_ok=True)
    lock_key = hashlib.sha256(f'{args.profile}:{args.workspace_id}'.encode()).hexdigest()[:16]
    with mcli.file_lock(state_dir / f'{lock_key}.lock', 'Another local setup --apply is running for this workspace', error_cls=ValueError):
        workspace_plan = None
        if not options.host_only:
            workspace_plan = install_multica.plan_workspace(args, profiles)
            install_multica.print_plan(workspace_plan)
        _print_setup_summary(options, args, profiles, tool_root, research, native)
        journal = state_dir / f'{time.time_ns()}.json'
        state = {**names, 'workspace': args.workspace_id, 'steps': [], 'state': 'in-progress'}

        def record(step):
            state['steps'].append(step)
            journal.write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')

        try:
            if not workspace_only:
                report = bootstrap_tools.install(tool_root, research)
                record({'host': report})
                for source, destination, action in native:
                    if action == 'reuse':
                        continue
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    if action == 'replace':
                        backup = state_dir / 'native-backups' / str(time.time_ns()) / destination.name
                        backup.parent.mkdir(parents=True)
                        shutil.move(str(destination), str(backup))
                        record({'native_backup': str(backup)})
                    shutil.copytree(source, destination)
                    record({'native_skill': str(destination)})
                if workspace_plan is not None and workspace_plan['has_mutations']:
                    workspace_plan = install_multica.plan_workspace(args, profiles)
            if workspace_plan and workspace_plan['has_mutations'] and (args.update_existing or args.runtime_concurrency):
                snapshot_path = journal.with_suffix('.before.json')
                _write_snapshot(workspace_plan['snapshot'], snapshot_path)
                record({'before_configuration': str(snapshot_path)})
            skipped = {}
            if workspace_plan is not None:
                skipped = workspace_plan['skipped_skills']
                if args.skip_uneditable_skills:
                    state['skipped_skills'] = skipped
                install_multica.apply_workspace(workspace_plan)
                for profile in profiles:
                    record({'squad': profile, 'state': 'configured-with-skipped-skills' if skipped else 'configuration-read-back-passed'})
            state['state'] = 'configured-with-skipped-skills' if skipped else 'configured'
            next_step = ('Review retained skills and retry with update access before the pilot' if skipped
                         else 'Seed parked pilot issues and explicitly launch one case')
            record({'managed_run_verified': False, 'next': next_step})
            status = 'configured with skipped skill updates' if skipped else 'configured'
            print(f'Setup {status}. Journal: {journal}. Managed-run behavior still needs the pilot.')
        except Exception:
            state['state'] = 'partial-failure'
            retry = '--content-only' if options.content_only else '--update-existing'
            record({'next': f'Inspect actual objects and retry with {retry}; no automatic rollback'})
            raise


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, bootstrap_tools.BootstrapError, install_multica.InstallError) as error:
        raise SystemExit(str(error))
