#!/usr/bin/env python3
"""Preview/seed parked Multica 0.13.0+ pilot issues; launch exactly one case explicitly."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tomllib

import _multica_cli as mcli
from catalog import Catalog, SQUADS, add_prefix_options
from pilot_cases import CASES, DEFAULT_CASE_IDS, FIXTURES

ROOT = Path(__file__).resolve().parents[1]
READ_ONLY_COMMANDS = (('project', 'get'), ('agent', 'list'), ('squad', 'list'), ('squad', 'get'),
                      ('issue', 'search'), ('issue', 'get'), ('issue', 'runs'))


class PilotError(Exception):
    pass


def collection(value, key):
    return mcli.collection(value, key, error_cls=PilotError)


def obj(value):
    return mcli.object_response(value, 'issue', error_cls=PilotError)


class Client:
    def __init__(self, workspace, profile=None):
        self.workspace = workspace
        self.profile = profile
        self.version = mcli.check_cli_version(mcli.MIN_CLI_VERSION, error_cls=PilotError)

    def call(self, *command):
        cmd = list(command)
        read_only = any(tuple(cmd[:len(p)]) == p for p in READ_ONLY_COMMANDS)
        return mcli.run_cli(
            cmd,
            workspace_id=self.workspace,
            profile=self.profile,
            json_output=True,
            read_only=read_only,
            cwd=ROOT,
            error_cls=PilotError,
        )


def marker(batch, case):
    return f'multica-pilot:{batch}:{case["id"]}'


def batch_name(catalog, batch):
    if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]{0,47}', batch):
        raise PilotError('Batch must be a short letter-led identifier using letters, digits, _ or -')
    return f'{catalog.installation_key}.{batch}' if catalog.installation_key else batch


def description(batch, case, workdir):
    return (
        f'{case["request"]}\n\nWorking directory in the agent runtime: '
        f'`{workdir / batch / case["id"]}`. Use only this case directory for new files. '
        'If it is unavailable, report the access gap before implementation.\n\n'
        f'Pilot identity: `{marker(batch, case)}`\n'
    )


def descriptions_match(actual, expected):
    return mcli.descriptions_equal(actual, expected)


def init_fixtures(workdir, batch):
    destination = workdir / batch
    if destination.exists():
        raise PilotError(f'Fixture directory already exists; refusing to reset prior work: {destination}')
    destination.mkdir(parents=True)
    for case in CASES:
        path = destination / case['id']
        path.mkdir()
        for name, content in FIXTURES.get(case['id'], {}).items():
            (path / name).write_text(content, encoding='utf-8')
    (destination / 'README.md').write_text('Disposable pilot inputs. Each case owns its directory. Do not reset these files during an active test.\n', encoding='utf-8')
    return destination


def _inspect_pilot_issue(client, batch, project, issue, found, cases=CASES):
    cross_scope = (
        issue.get('project_id') != project
        or issue.get('workspace_id', client.workspace) != client.workspace
    )
    for case in cases:
        token = f'`{marker(batch, case)}`'
        has_title = issue.get('title', '').startswith(f'[PILOT {batch} {case["id"]}]')
        if token not in issue.get('description', ''):
            if has_title:
                if cross_scope:
                    raise PilotError('This batch already exists in another project/workspace; choose a new batch identifier')
                raise PilotError('Pilot title exists but its identity marker is missing; inspect before retrying')
            continue
        if cross_scope:
            raise PilotError('This batch already exists in another project/workspace; choose a new batch identifier')
        if case['id'] in found:
            raise PilotError(f'Duplicate pilot identity: {case["id"]}; resolve it manually')
        found[case['id']] = issue


def _maybe_pilot_candidate(batch, item):
    title = item.get('title')
    desc = item.get('description')
    if isinstance(title, str) and title.startswith(f'[PILOT {batch} '):
        return True
    if isinstance(desc, str):
        if desc.rstrip().endswith(('...', '…')):
            return True
        return f'multica-pilot:{batch}:' in desc
    # Search summary omitted description; must fetch full issue to be safe.
    return True


def find_existing(client, batch, project, *, query=None, cases=CASES):
    term = query or batch
    project_items = collection(
        client.call('issue', 'search', term, '--project', project, '--include-closed', '--limit', '100'),
        'issues',
    )
    if len(project_items) >= 100:
        raise PilotError('Pilot search may be truncated; use a narrower/new batch after inspecting existing tickets')
    found, seen = {}, set()
    for item in project_items:
        item_id = str(item['id'])
        seen.add(item_id)
        if not _maybe_pilot_candidate(batch, item):
            continue
        _inspect_pilot_issue(client, batch, project, obj(client.call('issue', 'get', item_id)), found, cases=cases)
    workspace_items = collection(
        client.call('issue', 'search', term, '--include-closed', '--limit', '100'),
        'issues',
    )
    for item in workspace_items:
        item_id = str(item['id'])
        if item_id in seen or not _maybe_pilot_candidate(batch, item):
            continue
        seen.add(item_id)
        _inspect_pilot_issue(client, batch, project, obj(client.call('issue', 'get', item_id)), found, cases=cases)
    return found


def resolve_targets(client, cases, squad_names, catalog):
    """Verify the selected installation's Lead for every distinct squad before writes."""
    catalog = catalog or Catalog()
    names = {case['id']: catalog.squad_name(case['squad'], (squad_names or {}).get(case['squad']))
             for case in cases}
    lead_name = catalog.agents['lead'][0]

    def archived(record):
        return record.get('archived_at') or record.get('archived') or record.get('is_archived')

    def resolve(kind, wanted):
        items = collection(client.call(kind, 'list'), kind + 's')
        matches = mcli.matching_objects(items, wanted, kind, error_cls=PilotError)
        for name in wanted:
            item = matches.get(name.casefold())
            if (not item or item['name'] != name or archived(item)
                    or item.get('workspace_id', client.workspace) != client.workspace):
                raise PilotError(f'Expected exactly one active {kind} named {name} in the selected workspace')
        return matches

    lead = resolve('agent', [lead_name])[lead_name.casefold()]
    lead_id = mcli.id_value(lead, 'agent', error_cls=PilotError)
    squads = resolve('squad', names.values())
    ids = {}
    for squad in squads.values():
        name = squad['name']
        squad_id = mcli.id_value(squad, 'squad', error_cls=PilotError)
        if 'leader_id' not in squad:
            squad = mcli.object_response(client.call('squad', 'get', squad_id), 'squad', error_cls=PilotError)
        if (str(squad['id']) != squad_id or squad.get('name') != name or archived(squad)
                or squad.get('workspace_id', client.workspace) != client.workspace
                or str(squad.get('leader_id', '')) != lead_id):
            raise PilotError(f'Cannot confirm the expected leader {lead_name} of {name}')
        ids[name] = squad_id
    return {case_id: ids[name] for case_id, name in names.items()}


def seed(client, batch, project, workdir, cases, apply=False, squad_names=None, *, auto_init_fixtures=False, catalog=None):
    project_obj = obj(client.call('project', 'get', project))
    if project_obj['id'] != project or project_obj.get('workspace_id', client.workspace) != client.workspace:
        raise PilotError('Project does not belong to the selected workspace')
    targets = resolve_targets(client, cases, squad_names, catalog)
    existing = find_existing(client, batch, project)
    for case in cases:
        item = existing.get(case['id'])
        if item and item.get('assignee_id') not in (None, '', targets[case['id']]):
            raise PilotError(f'{case["id"]} has a different owner; refusing to reassign it')
        if item and item.get('assignee_id') and item.get('assignee_type') != 'squad':
            raise PilotError(f'{case["id"]} is not assigned to a squad; inspect before retrying')
        if item and not descriptions_match(item.get('description'), description(batch, case, workdir)):
            raise PilotError(f'{case["id"]} description or runtime directory changed; inspect it or use a new batch')
        if item and not item.get('assignee_id') and item.get('status') != 'backlog':
            raise PilotError('Unassigned existing case is no longer backlog; refusing to change ownership')
    if auto_init_fixtures:
        destination = workdir / batch
        if destination.exists():
            for case in cases:
                if case['id'] not in existing and not (destination / case['id']).is_dir():
                    raise PilotError(f'Local fixtures missing for {case["id"]}; use a new batch')
        elif apply:
            init_fixtures(workdir, batch)
    report = []
    for case in cases:
        item = existing.get(case['id'])
        action = 'reuse' if item else 'create backlog'
        if apply:
            if item is None:
                body_dir = ROOT / '.multica/pilot-descriptions' / batch
                body_dir.mkdir(parents=True, exist_ok=True)
                body = body_dir / (case['id'] + '.md')
                body.write_text(description(batch, case, workdir), encoding='utf-8')
                item = obj(client.call(
                    'issue', 'create', '--title', f'[PILOT {batch} {case["id"]}] {case["title"]}',
                    '--description-file', str(body.relative_to(ROOT)), '--project', project, '--status', 'backlog',
                ))
                item = obj(client.call('issue', 'get', str(item['id'])))
                if (item.get('status') != 'backlog' or item.get('project_id') != project
                        or not descriptions_match(item.get('description'), description(batch, case, workdir))):
                    raise PilotError('Created issue read-back differs; inspect before retrying')
            if not item.get('assignee_id'):
                if item.get('status') != 'backlog':
                    raise PilotError('Unassigned existing case is no longer backlog; refusing to change ownership')
                client.call('issue', 'assign', str(item['id']), '--to-id', targets[case['id']], '--no-start')
                item = obj(client.call('issue', 'get', str(item['id'])))
                if (item.get('assignee_id') != targets[case['id']] or item.get('assignee_type') != 'squad'
                        or item.get('status') != 'backlog'):
                    raise PilotError('Ownership/status read-back differs; inspect before retrying')
        report.append({
            'case': case['id'], 'action': action, 'issue_id': item['id'] if item else None,
            'identifier': item.get('identifier') if item else None,
            'status': item.get('status') if item else None,
            'assignee_type': item.get('assignee_type') if item else None,
            'squad_id': targets[case['id']], 'expected': case['expected'],
        })
        print(f'{case["id"]}: {action}; issue={item["id"] if item else "not created"}', flush=True)
    return report


def launch(client, batch, project, case_id, apply, workdir, squad_names=None, *, catalog=None):
    case = next(c for c in CASES if c['id'] == case_id)
    found = find_existing(client, batch, project, query=marker(batch, case), cases=[case])
    if case_id not in found:
        raise PilotError('Case has not been seeded')
    issue = found[case_id]
    if issue.get('status') != 'backlog' or not issue.get('assignee_id'):
        raise PilotError('Launch requires an assigned backlog issue; it will not rerun an active/completed case')
    expected_squad = resolve_targets(client, [case], squad_names, catalog)[case_id]
    if expected_squad != issue['assignee_id'] or issue.get('assignee_type') != 'squad':
        raise PilotError('Case ownership no longer matches the configured squad; inspect before launching')
    if not descriptions_match(issue.get('description'), description(batch, case, workdir)):
        raise PilotError('Case description or runtime directory changed; inspect before launching')
    runs = collection(client.call('issue', 'runs', str(issue['id'])), 'runs')
    if runs:
        raise PilotError('Case already has run history; use a new batch for a clean retest')
    if apply:
        client.call('issue', 'status', str(issue['id']), 'todo')
        state = obj(client.call('issue', 'get', str(issue['id'])))
        if state.get('status') == 'backlog':
            raise PilotError('Launch outcome uncertain; inspect runs before retrying')
    return {'case': case_id, 'issue_id': issue['id'], 'action': 'launch requested' if apply else 'would launch'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, help='Optional setup/project TOML supplying default workspace_id, project_id, profile and prefixes')
    parser.add_argument('--workspace-id')
    parser.add_argument('--project-id')
    parser.add_argument('--profile')
    add_prefix_options(parser, from_config=True)
    parser.add_argument('--batch', default='pilot-v2')
    parser.add_argument('--workdir', type=Path, help='Absolute runtime directory for pilot fixtures (default: <repo>/.multica/pilots)')
    parser.add_argument('--cases', default=','.join(DEFAULT_CASE_IDS),
                        help='Comma-separated case IDs (default P01–P10, opt in to closure with P12,P13)')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--init-fixtures', action='store_true')
    parser.add_argument('--launch', choices=[c['id'] for c in CASES])
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--squad-map', type=Path, help='JSON map of profile keys to custom squad base names without the prefix')
    args = parser.parse_args()
    if args.list:
        print(json.dumps(CASES, indent=2))
        return
    cfg_data = {}
    if args.config:
        cfg_data = tomllib.loads(args.config.read_text(encoding='utf-8')).get('multica', {})
        args.workspace_id = args.workspace_id or cfg_data.get('workspace_id')
        args.project_id = args.project_id or cfg_data.get('project_id')
        args.profile = args.profile or cfg_data.get('profile')
    catalog = Catalog(
        args.prefix if args.prefix is not None else cfg_data.get('prefix', ''),
        args.squad_prefix if args.squad_prefix is not None else cfg_data.get('squad_prefix'),
    )
    args.batch = batch_name(catalog, args.batch)
    workdir = args.workdir if args.workdir is not None else (ROOT / '.multica/pilots')
    if not workdir.is_absolute():
        raise PilotError('Supply an absolute --workdir as seen by the worker runtime')
    if args.init_fixtures:
        if args.launch or args.apply:
            raise PilotError('--init-fixtures cannot be combined with --launch or --apply')
        print(init_fixtures(workdir, args.batch))
        return
    if not args.workspace_id or not args.project_id:
        raise PilotError('Explicit --workspace-id and --project-id (or --config) are required')
    selected = args.cases.split(',')
    if set(selected) - {c['id'] for c in CASES} or len(set(selected)) != len(selected):
        raise PilotError('Unknown or repeated case ID')
    names = json.loads(args.squad_map.read_text(encoding='utf-8')) if args.squad_map else None
    if names is not None and (not isinstance(names, dict) or set(names) - set(SQUADS)
                              or any(not isinstance(v, str) or not v.strip() for v in names.values())):
        raise PilotError('Squad map must map known profile keys to nonempty squad names')
    client = Client(args.workspace_id, args.profile)
    key = hashlib.sha256(f'{args.profile}:{args.workspace_id}:{args.project_id}:{args.batch}'.encode()).hexdigest()[:20]
    state_dir = ROOT / '.multica/pilot-state'
    state_dir.mkdir(parents=True, exist_ok=True)
    with mcli.file_lock(state_dir / f'{key}.lock', 'Another local invocation is handling this batch', error_cls=PilotError):
        if args.launch:
            report = launch(client, args.batch, args.project_id, args.launch, args.apply, workdir, names, catalog=catalog)
        else:
            report = seed(client, args.batch, args.project_id, workdir,
                          [c for c in CASES if c['id'] in selected], args.apply, names,
                          auto_init_fixtures=(args.workdir is None), catalog=catalog)
        (state_dir / f'{key}.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(report, indent=2))
        if not args.apply:
            print('Preview only: no Multica changes. Add --apply to perform the displayed action.')


if __name__ == '__main__':
    try:
        main()
    except (PilotError, OSError, ValueError, KeyError) as error:
        raise SystemExit(str(error))
