#!/usr/bin/env python3
"""Offline tests for configure_project.py against a stateful fake Multica CLI."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import configure_project
from configure_project import ProjectConfigError

FAKE_MULTICA = r'''#!/usr/bin/env python3
import csv, json, os, pathlib, re, sys

db_path = pathlib.Path(os.environ['FAKE_PROJECT_DB'])
if db_path.exists():
    db = json.loads(db_path.read_text(encoding='utf-8'))
else:
    db = {
        'project': {'id': 'project-1', 'workspace_id': 'workspace-1', 'name': 'Super-Build'},
        'daemon': {'running': True, 'daemon_id': 'daemon-1'},
        'squads': [{'id': 'squad-1', 'name': 'RSI Iteration Squad'}],
        'agents': [{'id': 'agent-1', 'name': 'Lead'}],
        'resources': [],
        'autopilots': [],
        'triggers': [],
        'writes': 0,
        'reads': 0,
        'read_fail_count': 0,
    }

args = sys.argv[1:]
ver = os.getenv('FAKE_VERSION', 'multica 0.13.0 (commit: 35b54a374)')
if args == ['version']:
    print(ver)
    sys.exit(0)
supports_sparse_paths = tuple(map(int, re.search(r'\d+\.\d+\.\d+', ver)[0].split('.'))) >= (0, 15, 0)

profile = None
if args[:1] == ['--profile']:
    profile = args[1]
    args = args[2:]
if args[:2] == ['config', 'show']:
    print(json.dumps({'workspace_id': 'workspace-1'}))
    sys.exit(0)
if args[:1] != ['--workspace-id'] or args[1] != 'workspace-1':
    sys.exit(8)
args = args[2:]

def next_id(prefix, items):
    nums = [
        int(x['id'].split('-')[-1])
        for x in items
        if str(x.get('id', '')).startswith(prefix + '-') and str(x['id']).split('-')[-1].isdigit()
    ]
    return f"{prefix}-{max(nums, default=0) + 1}"

def pop_output_json(tokens):
    if tokens[-2:] != ['--output', 'json']:
        sys.exit(9)
    return tokens[:-2]

is_remove = args[:3] == ['project', 'resource', 'remove'] or args[:2] in (['autopilot', 'delete'], ['autopilot', 'trigger-delete'])
if not is_remove:
    args = pop_output_json(args)

read_cmds = (
    ['daemon', 'status'],
    ['project', 'get'],
    ['project', 'resource', 'list'],
    ['squad', 'list'],
    ['agent', 'list'],
    ['autopilot', 'list'],
    ['autopilot', 'get'],
    ['autopilot', 'trigger-list'],
)
is_read = any(args[:len(p)] == p for p in read_cmds)

if is_read:
    db['reads'] = db.get('reads', 0) + 1
    cmd_key = ' '.join(args[:3] if args[:2] == ['project', 'resource'] else args[:2])
    fail_cmd = os.getenv('FAIL_READ_CMD')
    if fail_cmd and cmd_key == fail_cmd and db.get('read_fail_count', 0) < int(os.getenv('FAIL_READ_TIMES', '0')):
        db['read_fail_count'] = db.get('read_fail_count', 0) + 1
        db_path.write_text(json.dumps(db), encoding='utf-8')
        print('transient error with secret whsec_LEAK_GUARD', file=sys.stderr)
        sys.exit(2)
else:
    db['writes'] = db.get('writes', 0) + 1
    if os.getenv('FAIL_WRITE_AT') == str(db['writes']):
        db_path.write_text(json.dumps(db), encoding='utf-8')
        print('write failed whsec_WRITE_SECRET_LEAK', file=sys.stderr)
        sys.exit(7)

def parse_flags(tokens):
    single = {}
    multi = {}
    switches = set()
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if not tok.startswith('--'):
            sys.exit(5)
        if '=' in tok:
            k, v = tok.split('=', 1)
            single[k] = v
            i += 1
        elif tok in ('--clear-label', '--clear-sparse-paths', '--clear-subscribers', '--clear-event-filters', '--include-archived', '--show-secrets'):
            switches.add(tok)
            i += 1
        elif tok == '--enabled':
            # Cobra/pflag boolean requires --enabled or --enabled=true|false, never space-separated false.
            switches.add('--enabled')
            i += 1
        elif tok == '--subscriber':
            multi.setdefault(tok, []).append(tokens[i + 1])
            i += 2
        else:
            single[tok] = tokens[i + 1]
            i += 2
    return single, multi, switches

out = None
if args == ['daemon', 'status']:
    out = db['daemon']
elif args[:2] == ['project', 'get']:
    if args[2] != db['project']['id']:
        sys.exit(4)
    out = db['project']
elif args[:2] == ['squad', 'list']:
    out = db['squads']
elif args[:2] == ['agent', 'list']:
    _, _, sw = parse_flags(args[2:])
    out = db['agents'] if '--include-archived' in sw else [a for a in db['agents'] if not a.get('archived')]
elif args[:3] == ['project', 'resource', 'list']:
    if args[3] != db['project']['id']:
        sys.exit(4)
    # Match #51 §2.6: bare JSON array, and omit execution_mode when in_place if configured.
    items = []
    for r in db['resources']:
        if r['project_id'] != args[3]:
            continue
        rc = json.loads(json.dumps(r))
        if rc['resource_type'] == 'local_directory' and rc['resource_ref'].get('execution_mode') == 'in_place':
            rc['resource_ref'].pop('execution_mode', None)
        if os.getenv('OMIT_SPARSE_PATHS_ON_LIST'):
            rc['resource_ref'].pop('sparse_paths', None)
        items.append(rc)
    out = items
elif args[:3] == ['project', 'resource', 'add']:
    proj_id = args[3]
    single, _, _ = parse_flags(args[4:])
    rtype = single.get('--type', 'github_repo')
    if rtype == 'local_directory':
        lp = single['--local-path']
        did = single['--daemon-id']
        mode = single.get('--execution-mode', 'in_place')
        if mode not in ('in_place', 'worktree') or not os.path.isabs(lp):
            sys.exit(5)
        if os.getenv('TAMPER_RESOURCE_MODE'):
            mode = os.getenv('TAMPER_RESOURCE_MODE')
        ref = {'local_path': lp, 'daemon_id': did, 'execution_mode': mode}
        if '--ref-label' in single:
            ref['label'] = single['--ref-label']
    elif rtype == 'github_repo':
        ref = {'url': single['--url']}
        if '--ref' in single:
            ref['ref'] = single['--ref']
        if '--default-branch-hint' in single:
            ref['default_branch_hint'] = single['--default-branch-hint']
        if '--sparse-paths' in single:
            if not supports_sparse_paths:
                sys.exit(5)
            ref['sparse_paths'] = next(csv.reader([single['--sparse-paths']]))
    else:
        sys.exit(5)
    res = {
        'id': next_id('resource', db['resources']),
        'project_id': proj_id,
        'resource_type': rtype,
        'label': single.get('--label', ''),
        'position': len(db['resources']),
        'resource_ref': ref,
    }
    db['resources'].append(res)
    out = res
elif args[:3] == ['project', 'resource', 'update']:
    proj_id, res_id = args[3], args[4]
    if not args[5:]:
        sys.exit(5)  # Errors if zero update flags are passed
    single, _, sw = parse_flags(args[5:])
    res = next(r for r in db['resources'] if r['id'] == res_id and r['project_id'] == proj_id)
    if '--clear-label' in sw:
        res['label'] = ''
    elif '--label' in single:
        res['label'] = single['--label']
    ref = res['resource_ref']
    for flag, key in (
        ('--local-path', 'local_path'),
        ('--daemon-id', 'daemon_id'),
        ('--execution-mode', 'execution_mode'),
        ('--ref-label', 'label'),
        ('--url', 'url'),
        ('--ref', 'ref'),
        ('--default-branch-hint', 'default_branch_hint'),
    ):
        if flag in single:
            ref[key] = single[flag]
    if not supports_sparse_paths and ('--ref' in single or '--default-branch-hint' in single):
        ref.pop('sparse_paths', None)
    if '--sparse-paths' in single:
        if not supports_sparse_paths or '--clear-sparse-paths' in sw:
            sys.exit(5)
        ref['sparse_paths'] = next(csv.reader([single['--sparse-paths']]))
    if '--clear-sparse-paths' in sw:
        if not supports_sparse_paths:
            sys.exit(5)
        ref.pop('sparse_paths', None)
    out = res
elif args[:3] == ['project', 'resource', 'remove']:
    proj_id, res_id = args[3], args[4]
    db['resources'] = [r for r in db['resources'] if not (r['id'] == res_id and r['project_id'] == proj_id)]
    db_path.write_text(json.dumps(db), encoding='utf-8')
    print(f'Resource {res_id} removed from project {proj_id}.')
    sys.exit(0)
elif args[:2] == ['autopilot', 'list']:
    out = {'autopilots': db['autopilots'], 'total': len(db['autopilots'])}
elif args[:2] == ['autopilot', 'get']:
    ap_id = args[2]
    _, _, sw = parse_flags(args[3:])
    if '--show-secrets' in sw:
        sys.exit(9)
    ap = json.loads(json.dumps(next(x for x in db['autopilots'] if x['id'] == ap_id)))
    trigs = []
    for t in db['triggers']:
        if t['autopilot_id'] != ap_id:
            continue
        tc = json.loads(json.dumps(t))
        tc.pop('webhook_token', None)
        tc.pop('webhook_url', None)
        tc.pop('webhook_path', None)
        trigs.append(tc)
    out = {'autopilot': ap, 'triggers': trigs}
elif args[:2] == ['autopilot', 'create']:
    single, multi, _ = parse_flags(args[2:])
    title = single['--title']
    mode = single['--mode']
    if mode not in ('create_issue', 'run_only'):
        sys.exit(5)
    assignees = [k for k in ('--agent', '--squad', '--squad-id') if k in single]
    if len(assignees) != 1:
        sys.exit(5)
    if '--squad-id' in single or '--squad' in single:
        a_type = 'squad'
        a_id = single.get('--squad-id') or single['--squad']
    else:
        a_type = 'agent'
        a_id = single['--agent']
    tmpl = single.get('--issue-title-template', '')
    if '{{' in tmpl.replace('{{date}}', '') or '}}' in tmpl.replace('{{date}}', ''):
        sys.exit(5)
    ap = {
        'id': next_id('autopilot', db['autopilots']),
        'workspace_id': 'workspace-1',
        'project_id': single.get('--project'),
        'title': title,
        'description': single.get('--description', ''),
        'assignee_type': a_type,
        'assignee_id': a_id,
        'execution_mode': mode,
        'issue_title_template': tmpl,
        'status': 'active',
        'subscribers': [{'user_id': s} for s in multi.get('--subscriber', [])],
    }
    db['autopilots'].append(ap)
    print(f'Autopilot created: {ap["id"]}', file=sys.stderr)
    out = {'autopilot': ap}
elif args[:2] == ['autopilot', 'update']:
    ap_id = args[2]
    if not args[3:]:
        sys.exit(5)
    single, multi, sw = parse_flags(args[3:])
    if '--clear-subscribers' in sw and '--subscriber' in multi:
        sys.exit(5)
    ap = next(x for x in db['autopilots'] if x['id'] == ap_id)
    if '--title' in single:
        ap['title'] = single['--title']
    if '--description' in single:
        ap['description'] = single['--description']
    if '--mode' in single:
        ap['execution_mode'] = single['--mode']
    if '--status' in single:
        if single['--status'] not in ('active', 'paused'):
            sys.exit(5)
        ap['status'] = single['--status']
    if '--project' in single:
        ap['project_id'] = single['--project'] or None
    if '--issue-title-template' in single:
        ap['issue_title_template'] = single['--issue-title-template']
    if '--squad-id' in single or '--squad' in single:
        ap['assignee_type'] = 'squad'
        ap['assignee_id'] = single.get('--squad-id') or single['--squad']
    elif '--agent' in single:
        ap['assignee_type'] = 'agent'
        ap['assignee_id'] = single['--agent']
    if '--clear-subscribers' in sw:
        ap['subscribers'] = []
    elif '--subscriber' in multi:
        ap['subscribers'] = [{'user_id': s} for s in multi['--subscriber']]
    out = {'autopilot': ap}
elif args[:2] == ['autopilot', 'trigger-list']:
    ap_id = args[2]
    trigs = []
    for t in db['triggers']:
        if t['autopilot_id'] != ap_id:
            continue
        tc = json.loads(json.dumps(t))
        tc.pop('webhook_token', None)
        tc.pop('webhook_url', None)
        tc.pop('webhook_path', None)
        trigs.append(tc)
    out = {'triggers': trigs, 'total': len(trigs)}
elif args[:2] == ['autopilot', 'trigger-add']:
    ap_id = args[2]
    single, _, _ = parse_flags(args[3:])
    kind = single.get('--kind', 'schedule')
    trig = {
        'id': next_id('trigger', db['triggers']),
        'autopilot_id': ap_id,
        'kind': kind,
        'enabled': True,
        'label': single.get('--label', ''),
    }
    if kind == 'schedule':
        if '--event-filters-file' in single or '--cron' not in single:
            sys.exit(5)
        trig['cron_expression'] = single['--cron']
        trig['timezone'] = single.get('--timezone', 'UTC')
        out = trig
    elif kind == 'webhook':
        if '--cron' in single or '--timezone' in single:
            sys.exit(5)
        if '--event-filters-file' in single:
            fpath = pathlib.Path(single['--event-filters-file'])
            if fpath.is_absolute():
                sys.exit(5)  # Verify CWD-relative temp file handling
            filters = json.loads(fpath.read_text(encoding='utf-8'))
            if not isinstance(filters, list) or not filters:
                sys.exit(5)
            trig['event_filters'] = filters
        trig['has_webhook_token'] = True
        trig['webhook_token_hint'] = '...9999'
        trig['webhook_token'] = 'whsec_SUPER_SECRET_LIVE_TOKEN_9999'
        trig['webhook_url'] = 'https://api.multica.example/webhooks/whk_SUPER_SECRET_URL_9999'
        trig['webhook_path'] = '/webhooks/whk_SUPER_SECRET_URL_9999'
        print('Webhook URL: https://api.multica.example/webhooks/whk_SUPER_SECRET_URL_9999', file=sys.stderr)
        out = json.loads(json.dumps(trig))
    else:
        sys.exit(5)
    db['triggers'].append(trig)
elif args[:2] == ['autopilot', 'trigger-update']:
    ap_id, trig_id = args[2], args[3]
    if not args[4:]:
        sys.exit(5)
    single, _, sw = parse_flags(args[4:])
    trig = next(t for t in db['triggers'] if t['id'] == trig_id and t['autopilot_id'] == ap_id)
    if '--enabled' in single:
        if single['--enabled'] not in ('true', 'false'):
            sys.exit(5)
        trig['enabled'] = single['--enabled'] == 'true'
    elif '--enabled' in sw:
        trig['enabled'] = True
    if '--label' in single:
        trig['label'] = single['--label']
    if '--cron' in single:
        trig['cron_expression'] = single['--cron']
    if '--timezone' in single:
        trig['timezone'] = single['--timezone']
    if '--clear-event-filters' in sw:
        trig.pop('event_filters', None)
    elif '--event-filters-file' in single:
        fpath = pathlib.Path(single['--event-filters-file'])
        if fpath.is_absolute():
            sys.exit(5)
        trig['event_filters'] = json.loads(fpath.read_text(encoding='utf-8'))
    out = json.loads(json.dumps(trig))
    out.pop('webhook_token', None)
    out.pop('webhook_url', None)
    out.pop('webhook_path', None)
else:
    sys.exit(6)

db_path.write_text(json.dumps(db), encoding='utf-8')
print(json.dumps(out))
'''


class ConfigureProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.fake_root = self.folder / 'repo-root'
        self.fake_root.mkdir()
        self.addCleanup(patch.stopall)
        patch.object(configure_project, 'ROOT', self.fake_root).start()
        patch.object(configure_project.mcli, 'READ_RETRY_DELAYS', (0.0, 0.0)).start()

        fake_bin = self.folder / 'multica'
        fake_bin.write_text(FAKE_MULTICA, encoding='utf-8')
        fake_bin.chmod(0o755)
        self.db_path = self.folder / 'db.json'
        self.config_path = self.folder / 'project.local.toml'
        patch.dict(
            os.environ,
            {
                'PATH': str(self.folder) + os.pathsep + os.environ['PATH'],
                'FAKE_PROJECT_DB': str(self.db_path),
            },
        ).start()

    def write_config(self, body: str) -> Path:
        self.config_path.write_text(body, encoding='utf-8')
        return self.config_path

    def invoke(self, *flags: str) -> tuple[str, str]:
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with patch.object(sys, 'argv', ['configure_project.py', '--config', str(self.config_path), *flags]), \
             contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            configure_project.main()
        return out_buf.getvalue(), err_buf.getvalue()

    def read_db(self) -> dict:
        return json.loads(self.db_path.read_text(encoding='utf-8'))

    def test_example_toml_parses_and_rejects_unreplaced_placeholders_before_cli(self):
        repo_root = Path(__file__).resolve().parents[1]
        cfg = configure_project.load_config(repo_root / 'project.example.toml')
        self.assertEqual(len(cfg.resources), 2)
        self.assertEqual(cfg.resources[0].execution_mode, 'worktree')
        self.assertEqual(len(cfg.autopilots), 1)
        self.assertEqual(len(cfg.autopilots[0].triggers), 2)

        self.config_path.write_text((repo_root / 'project.example.toml').read_text(encoding='utf-8'), encoding='utf-8')
        with self.assertRaisesRegex(ProjectConfigError, 'REPLACE'):
            self.invoke('--plan')
        self.assertFalse(self.db_path.exists())

    def test_unified_setup_toml_and_workspace_auto_discovery(self):
        self.write_config(
            '[multica]\nproject_id = "project-1"\nruntime_id = "runtime-1"\nupdate_existing = true\n'
            '[host]\nresearch = false\n'
            '[[resources]]\ntype = "local_directory"\nlocal_path = "/srv/repo"\n'
        )
        out, _ = self.invoke('--apply')
        payload = json.loads(out)
        self.assertEqual(payload['workspace_id'], 'workspace-1')
        self.assertEqual(payload['read_back'], 'verified')

    def test_shared_setup_prefixes_leave_autopilot_display_names_literal(self):
        header = '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
        self.write_config(header)
        self.invoke('--plan')
        db = self.read_db()
        db['squads'].append({'id': 'squad-2', 'name': 'Platform-RSI Iteration Squad'})
        db['agents'].append({'id': 'agent-2', 'name': 'Blue-Lead'})
        self.db_path.write_text(json.dumps(db), encoding='utf-8')
        self.write_config(
            header + 'prefix = "Blue"\nsquad_prefix = "Platform"\n'
            '[[autopilots]]\ntitle = "Team"\nmode = "create_issue"\nsquad = "Platform-RSI Iteration Squad"\n'
            '[[autopilots]]\ntitle = "Triage"\nmode = "run_only"\nagent = "Blue-Lead"\n'
            '[[autopilots]]\ntitle = "Other"\nmode = "run_only"\nagent = "Lead"\n'
        )
        self.invoke('--apply')
        self.invoke('--doctor')
        self.assertEqual([ap['assignee_id'] for ap in self.read_db()['autopilots']],
                         ['squad-2', 'agent-2', 'agent-1'])

    def test_config_validation_errors(self):
        header = '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
        cases = (
            # Bad {{foo}} / malformed templates
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                'issue_title_template = "Cycle {{foo}}"\n',
                '{{date}}',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                'issue_title_template = "Cycle {{ date }}"\n',
                '{{date}}',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "run_only"\nsquad = "RSI Iteration Squad"\n'
                'issue_title_template = "Cycle {{date}}"\n',
                'run_only',
            ),
            # Relative local_path
            (
                header + '[[resources]]\ntype = "local_directory"\nlocal_path = "relative/repo"\n',
                'absolute path',
            ),
            (
                header + '[[resources]]\ntype = "local_directory"\nlocal_path = "./repo"\n',
                'absolute path',
            ),
            # Invalid execution_mode
            (
                header + '[[resources]]\ntype = "local_directory"\nlocal_path = "/abs/repo"\n'
                'execution_mode = "container"\n',
                'execution_mode',
            ),
            # Cross-type resource keys
            (
                header + '[[resources]]\ntype = "local_directory"\nlocal_path = "/abs/repo"\n'
                'url = "https://github.com/org/repo"\n',
                'Unknown or unsupported keys',
            ),
            (
                header + '[[resources]]\ntype = "github_repo"\nurl = "https://github.com/org/repo"\n'
                'execution_mode = "worktree"\n',
                'Unknown or unsupported keys',
            ),
            # Duplicate github_repo normalized URL
            (
                header + '[[resources]]\ntype = "github_repo"\nurl = "https://github.com/Org/Repo.git"\n'
                '[[resources]]\ntype = "github_repo"\nurl = "git@github.com:org/repo"\n',
                'Duplicate github_repo',
            ),
            # Schedule with event_filters
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "schedule"\ncron = "0 2 * * *"\n'
                '[[autopilots.triggers.event_filters]]\nevent = "push"\n',
                'schedule trigger .* cannot specify event_filters',
            ),
            # Missing or invalid 4-field cron on schedule
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "schedule"\n',
                '5-field cron',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "schedule"\ncron = "0 2 * *"\n',
                '5-field cron',
            ),
            # Webhook with cron / timezone / empty event_filters / non-scalar filter values
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\ncron = "0 2 * * *"\n',
                'webhook trigger .* cannot specify cron',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\ntimezone = "UTC"\n',
                'webhook trigger .* cannot specify cron or timezone',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\nevent_filters = []\n',
                'non-empty list',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\n'
                '[[autopilots.triggers.event_filters]]\nevent = "push"\nactions = [123]\n',
                'event_filters\\[1\\]\\.actions',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\n'
                '[[autopilots.triggers.event_filters]]\nevent = "push"\n'
                '[[autopilots.triggers.event_filters.conditions]]\npath = 42\nop = "eq"\nvalue = "main"\n',
                'condition\\.path',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\n'
                '[[autopilots.triggers.event_filters]]\nevent = "push"\n'
                '[[autopilots.triggers.event_filters.conditions]]\npath = "ref"\nop = "in"\nvalues = []\n',
                'non-empty list of JSON scalars',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\n'
                '[[autopilots.triggers.event_filters]]\nevent = "push"\n'
                '[[autopilots.triggers.event_filters.conditions]]\npath = "ref"\nop = "in"\nvalues = false\n',
                'non-empty list of JSON scalars',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\n'
                '[[autopilots.triggers.event_filters]]\nevent = "push"\n'
                '[[autopilots.triggers.event_filters.conditions]]\npath = "ref"\nop = "eq"\nvalue = { a = 1 }\n',
                'JSON scalar',
            ),
            # Duplicate trigger labels (case-insensitive)
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\nsquad = "RSI Iteration Squad"\n'
                '[[autopilots.triggers]]\nkind = "schedule"\nlabel = "Nightly"\ncron = "0 2 * * *"\n'
                '[[autopilots.triggers]]\nkind = "webhook"\nlabel = "nightly"\n',
                'Duplicate trigger label',
            ),
            # Missing / dual assignee
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\n',
                'exactly one of squad or agent',
            ),
            (
                header + '[[autopilots]]\ntitle = "A"\nmode = "create_issue"\n'
                'squad = "RSI Iteration Squad"\nagent = "Lead"\n',
                'exactly one of squad or agent',
            ),
        )
        for body, err_pattern in cases:
            with self.subTest(err_pattern=err_pattern):
                self.write_config(body)
                with self.assertRaisesRegex(ProjectConfigError, err_pattern):
                    configure_project.load_config(self.config_path)

    def write_repo_config(self, options: str) -> None:
        self.write_config(
            '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
            '[[resources]]\ntype = "github_repo"\nurl = "https://github.com/org/repo"\n'
            + options
        )

    def test_sparse_paths_plan_create_update_clear_and_read_back(self):
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.15.0'}):
            self.write_repo_config('sparse_paths = ["apps/web/", "packages/ui, shared"]\n')
            plan, _ = self.invoke('--plan')
            resources = json.JSONDecoder().raw_decode(plan)[0]['resources']
            self.assertEqual(len(resources), 1)
            self.assertEqual(resources[0]['action'], 'create')
            self.assertEqual(resources[0]['sparse_paths'], ['apps/web', 'packages/ui, shared'])
            self.assertEqual(self.read_db()['writes'], 0)

            applied, _ = self.invoke('--apply')
            self.assertEqual(json.loads(applied)['read_back'], 'verified')
            self.assertEqual(self.read_db()['resources'][0]['resource_ref']['sparse_paths'],
                             ['apps/web', 'packages/ui, shared'])
            self.assertEqual(self.read_db()['writes'], 1)

            self.write_repo_config('sparse_paths = ["packages/ui, shared", "apps/web", "apps/web"]\n')
            self.invoke('--doctor')
            self.invoke('--apply')
            self.assertEqual(self.read_db()['writes'], 1)

            self.write_repo_config('sparse_paths = ["tools/checks"]\n')
            with self.assertRaisesRegex(ProjectConfigError, 'drift detected.*sparse_paths'):
                self.invoke('--doctor')
            self.assertEqual(self.read_db()['writes'], 1)
            self.invoke('--apply')
            self.assertEqual(self.read_db()['writes'], 2)
            self.assertEqual(self.read_db()['resources'][0]['id'], 'resource-1')
            self.assertEqual(self.read_db()['resources'][0]['resource_ref']['sparse_paths'], ['tools/checks'])

            self.write_repo_config('sparse_paths = []\n')
            self.invoke('--apply')
            self.assertEqual(self.read_db()['writes'], 3)
            self.assertNotIn('sparse_paths', self.read_db()['resources'][0]['resource_ref'])
            self.invoke('--apply')
            self.invoke('--doctor')
            self.assertEqual(self.read_db()['writes'], 3)

    def test_sparse_paths_missing_from_post_apply_read_back_is_drift(self):
        self.write_repo_config('sparse_paths = ["apps/web"]\n')
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.15.0', 'OMIT_SPARSE_PATHS_ON_LIST': '1'}):
            with self.assertRaisesRegex(ProjectConfigError, 'Post-apply read-back.*sparse_paths'):
                self.invoke('--apply')
        self.assertEqual(self.read_db()['writes'], 1)

    def test_sparse_paths_are_opt_in_and_require_supported_cli(self):
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.14.3'}):
            for paths in ('["apps/web"]', '[]'):
                self.write_repo_config(f'sparse_paths = {paths}\n')
                for mode in ('--plan', '--apply', '--doctor'):
                    with self.subTest(paths=paths, mode=mode):
                        with self.assertRaisesRegex(ProjectConfigError, r'0\.15\.0.*sparse_paths'):
                            self.invoke(mode)
                        self.assertFalse(self.db_path.exists())

        self.write_repo_config('sparse_paths = ["apps/web"]\n')
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.15.0'}):
            self.invoke('--apply')

        self.write_repo_config('label = "Repo"\n')
        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.13.0'}):
            self.invoke('--apply')
            self.assertEqual(self.read_db()['writes'], 2)
            asset = self.read_db()['resources'][0]
            self.assertEqual(asset['label'], 'Repo')
            self.assertEqual(asset['resource_ref']['sparse_paths'], ['apps/web'])

            self.write_repo_config('ref = "release"\n')
            with self.assertRaisesRegex(ProjectConfigError, r'0\.15\.0.*sparse_paths'):
                self.invoke('--apply')
            self.assertEqual(self.read_db()['writes'], 2)
            self.assertEqual(self.read_db()['resources'][0], asset)

        with patch.dict(os.environ, {'FAKE_VERSION': 'multica 0.15.0'}):
            self.invoke('--apply')
            self.assertEqual(self.read_db()['writes'], 3)
            ref = self.read_db()['resources'][0]['resource_ref']
            self.assertEqual(ref['ref'], 'release')
            self.assertEqual(ref['sparse_paths'], ['apps/web'])

    def test_sparse_paths_reject_invalid_repository_directories(self):
        for value in ('"apps"', '[false]', '[""]', '["/etc"]', '["C:/repo"]', '["a//b"]',
                      '["../outside"]', '["a/./b"]', '["a/../b"]', '["a/.git"]'):
            with self.subTest(value=value):
                self.write_repo_config(f'sparse_paths = {value}\n')
                with self.assertRaisesRegex(ProjectConfigError, 'sparse_paths'):
                    self.invoke('--plan')
                self.assertFalse(self.db_path.exists())

    def test_cli_below_0_13_0_rejected_without_workspace_calls(self):
        self.write_config(
            '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
            '[[resources]]\ntype = "local_directory"\nlocal_path = "/srv/super-build"\n'
        )
        for old_ver in ('multica 0.12.9', 'multica 0.7.1'):
            with patch.dict(os.environ, {'FAKE_VERSION': old_ver}):
                for flag in ('--plan', '--apply', '--doctor'):
                    with self.assertRaisesRegex(ProjectConfigError, '0\\.13\\.0'):
                        self.invoke(flag)
        self.assertFalse(self.db_path.exists())

    def test_plan_zero_writes_apply_readback_idempotency_and_secret_redaction(self):
        prompt_file = self.folder / 'rsi-prompt.md'
        prompt_file.write_text('Execute bounded RSI check within Mandate.\n', encoding='utf-8')
        self.write_config(
            '[multica]\n'
            'workspace_id = "workspace-1"\n'
            'project_id = "project-1"\n'
            'profile = "lan"\n\n'
            '[[resources]]\n'
            'type = "local_directory"\n'
            'local_path = "/srv/repos/super-build/."\n'
            'execution_mode = "worktree"\n'
            'label = "Super-Build Worktree"\n'
            'ref_label = "sb-wt"\n\n'
            '[[resources]]\n'
            'type = "github_repo"\n'
            'url = "https://github.com/Multica-AI/super-build"\n'
            'ref = "main"\n'
            'default_branch_hint = "main"\n'
            'label = "Origin Repo"\n\n'
            '[[autopilots]]\n'
            'title = "Nightly RSI Cycle"\n'
            'mode = "create_issue"\n'
            'squad = "rsi iteration squad"\n'
            'description_file = "rsi-prompt.md"\n'
            'issue_title_template = "RSI Cycle {{date}}"\n'
            'status = "paused"\n'
            'subscribers = ["user-1"]\n\n'
            '[[autopilots.triggers]]\n'
            'kind = "schedule"\n'
            'label = "nightly"\n'
            'cron = "0 2 * * *"\n'
            'timezone = "UTC"\n'
            'enabled = true\n\n'
            '[[autopilots.triggers]]\n'
            'kind = "webhook"\n'
            'label = "gh-ci"\n'
            'enabled = false\n'
            '[[autopilots.triggers.event_filters]]\n'
            'event = "workflow_run"\n'
            'actions = ["completed"]\n'
            '[[autopilots.triggers.event_filters.conditions]]\n'
            'path = "workflow_run.conclusion"\n'
            'op = "eq"\n'
            'value = "failure"\n'
            'ignore_case = false\n\n'
            '[[autopilots]]\n'
            'title = "Lead Triage Check"\n'
            'mode = "run_only"\n'
            'agent = "lead"\n'
            'description = "Check open queue health."\n'
        )

        # --plan performs zero writes
        plan_out, plan_err = self.invoke('--plan')
        self.assertEqual(plan_err, '')
        self.assertEqual(self.read_db()['writes'], 0)
        plan_json = json.loads(plan_out[:plan_out.rindex('}') + 1])
        self.assertFalse(plan_json['apply'])
        self.assertEqual([r['action'] for r in plan_json['resources']], ['create', 'create'])
        self.assertEqual(plan_json['resources'][0]['daemon_id'], 'daemon-1')
        self.assertEqual(plan_json['resources'][0]['target'], '/srv/repos/super-build')
        self.assertEqual([a['action'] for a in plan_json['autopilots']], ['create', 'create'])

        # --doctor fails closed before --apply with zero writes
        with self.assertRaisesRegex(ProjectConfigError, 'drift detected'):
            self.invoke('--doctor')
        self.assertEqual(self.read_db()['writes'], 0)

        # --apply creates resources, autopilots, and triggers, verifies read-back, and redacts webhook secrets
        apply_out, apply_err = self.invoke('--apply')
        for secret_fragment in (
            'SUPER_SECRET',
            'whsec_',
            'whk_',
            'webhook_token"',
            'webhook_url"',
            'webhook_path"',
        ):
            self.assertNotIn(secret_fragment, apply_out)
            self.assertNotIn(secret_fragment, apply_err)

        scratch_dir = self.fake_root / '.multica' / 'configure-project'
        self.assertEqual(list(scratch_dir.glob('event-filters-*.json')), [])

        apply_json = json.loads(apply_out)
        self.assertEqual(apply_json['read_back'], 'verified')
        db_after_first = self.read_db()
        self.assertEqual(len(db_after_first['resources']), 2)
        self.assertEqual(len(db_after_first['autopilots']), 2)
        self.assertEqual(len(db_after_first['triggers']), 2)
        # Verify status=paused and trigger enabled=false were reconciled on create
        rsi_ap = next(a for a in db_after_first['autopilots'] if a['title'] == 'Nightly RSI Cycle')
        self.assertEqual(rsi_ap['status'], 'paused')
        self.assertEqual(rsi_ap['assignee_type'], 'squad')
        self.assertEqual(rsi_ap['assignee_id'], 'squad-1')
        self.assertEqual(rsi_ap['description'], 'Execute bounded RSI check within Mandate.\n')
        wh_trig = next(t for t in db_after_first['triggers'] if t['kind'] == 'webhook')
        self.assertFalse(wh_trig['enabled'])

        # Second --apply is 100% idempotent (zero extra writes!)
        writes_after_first = db_after_first['writes']
        second_out, _ = self.invoke('--apply')
        self.assertEqual(self.read_db()['writes'], writes_after_first)
        second_json = json.loads(second_out)
        self.assertEqual([r['action'] for r in second_json['resources']], ['noop', 'noop'])
        self.assertEqual([a['action'] for a in second_json['autopilots']], ['noop', 'noop'])
        self.assertEqual([t['action'] for t in second_json['autopilots'][0]['triggers']], ['noop', 'noop'])

        # --doctor passes read-only
        doc_out, _ = self.invoke('--doctor')
        self.assertEqual(self.read_db()['writes'], writes_after_first)
        doc_json = json.loads(doc_out)
        self.assertEqual(doc_json['status'], 'ok')
        self.assertEqual(doc_json['resources_verified'], 2)
        self.assertEqual(doc_json['autopilots_verified'], 2)
        self.assertEqual(doc_json['triggers_verified'], 2)

    def test_drift_detection_and_in_place_reconciliation(self):
        # Seed server with drifted state:
        # 1) local_directory in_place (server omits execution_mode when in_place!)
        # 2) paused autopilot (config wants active + cleared subscribers)
        # 3) schedule trigger with old cron 0 1 * * *
        # 4) webhook trigger with old event filter
        self.db_path.write_text(json.dumps({
            'project': {'id': 'project-1', 'workspace_id': 'workspace-1', 'name': 'Super-Build'},
            'daemon': {'running': True, 'daemon_id': 'daemon-1'},
            'squads': [{'id': 'squad-1', 'name': 'RSI Iteration Squad'}],
            'agents': [{'id': 'agent-1', 'name': 'Lead'}],
            'resources': [{
                'id': 'resource-1',
                'project_id': 'project-1',
                'resource_type': 'local_directory',
                'label': 'Old Label',
                'position': 0,
                'resource_ref': {
                    'local_path': '/srv/repos/super-build',
                    'daemon_id': 'daemon-1',
                    'execution_mode': 'in_place',
                },
            }],
            'autopilots': [{
                'id': 'autopilot-1',
                'workspace_id': 'workspace-1',
                'project_id': 'project-1',
                'title': 'Nightly RSI Cycle',
                'description': 'Old prompt',
                'assignee_type': 'squad',
                'assignee_id': 'squad-1',
                'execution_mode': 'create_issue',
                'issue_title_template': 'RSI Cycle {{date}}',
                'status': 'paused',
                'subscribers': [{'user_id': 'old-user'}],
            }],
            'triggers': [
                {
                    'id': 'trigger-1',
                    'autopilot_id': 'autopilot-1',
                    'kind': 'schedule',
                    'enabled': False,
                    'cron_expression': '0 1 * * *',
                    'timezone': 'UTC',
                    'label': 'nightly',
                },
                {
                    'id': 'trigger-2',
                    'autopilot_id': 'autopilot-1',
                    'kind': 'webhook',
                    'enabled': True,
                    'label': 'gh-ci',
                    'event_filters': [{'event': 'push', 'actions': ['created']}],
                },
            ],
            'writes': 0,
        }), encoding='utf-8')

        self.write_config(
            '[multica]\n'
            'workspace_id = "workspace-1"\n'
            'project_id = "project-1"\n\n'
            '[[resources]]\n'
            'type = "local_directory"\n'
            'local_path = "/srv/repos/super-build"\n'
            'execution_mode = "worktree"\n'
            'label = "Worktree Label"\n\n'
            '[[autopilots]]\n'
            'title = "Nightly RSI Cycle"\n'
            'mode = "create_issue"\n'
            'squad = "RSI Iteration Squad"\n'
            'description = "Updated prompt"\n'
            'issue_title_template = "RSI Cycle {{date}}"\n'
            'status = "active"\n'
            'subscribers = []\n\n'
            '[[autopilots.triggers]]\n'
            'kind = "schedule"\n'
            'label = "nightly"\n'
            'cron = "0 4 * * *"\n'
            'timezone = "UTC"\n'
            'enabled = true\n\n'
            '[[autopilots.triggers]]\n'
            'kind = "webhook"\n'
            'label = "gh-ci"\n'
            'enabled = true\n'
            '[[autopilots.triggers.event_filters]]\n'
            'event = "workflow_run"\n'
            'actions = ["completed"]\n'
        )

        # --doctor fails closed on drift without writing
        with self.assertRaisesRegex(ProjectConfigError, 'execution_mode:in_place->worktree'):
            self.invoke('--doctor')
        self.assertEqual(self.read_db()['writes'], 0)

        # --plan previews in-place updates without writing
        plan_out, _ = self.invoke('--plan')
        self.assertEqual(self.read_db()['writes'], 0)
        plan_json = json.loads(plan_out[:plan_out.rindex('}') + 1])
        self.assertEqual(plan_json['resources'][0]['action'], 'update')
        self.assertEqual(plan_json['autopilots'][0]['action'], 'update')
        self.assertEqual([t['action'] for t in plan_json['autopilots'][0]['triggers']], ['update', 'update'])

        # --apply updates all 4 objects in place (no duplicates created!)
        self.invoke('--apply')
        db = self.read_db()
        self.assertEqual(len(db['resources']), 1)
        self.assertEqual(db['resources'][0]['resource_ref']['execution_mode'], 'worktree')
        self.assertEqual(db['resources'][0]['label'], 'Worktree Label')
        self.assertEqual(len(db['autopilots']), 1)
        self.assertEqual(db['autopilots'][0]['status'], 'active')
        self.assertEqual(db['autopilots'][0]['description'], 'Updated prompt')
        self.assertEqual(db['autopilots'][0]['subscribers'], [])
        self.assertEqual(len(db['triggers']), 2)
        sched = next(t for t in db['triggers'] if t['id'] == 'trigger-1')
        self.assertEqual(sched['cron_expression'], '0 4 * * *')
        self.assertTrue(sched['enabled'])
        wh = next(t for t in db['triggers'] if t['id'] == 'trigger-2')
        self.assertEqual(wh['event_filters'], [{'event': 'workflow_run', 'actions': ['completed']}])

        # --doctor now passes
        self.invoke('--doctor')

        # Also test clearing webhook event_filters via --clear-event-filters
        self.write_config(
            self.config_path.read_text(encoding='utf-8').split('[[autopilots.triggers.event_filters]]')[0]
        )
        with self.assertRaisesRegex(ProjectConfigError, 'clear_event_filters'):
            self.invoke('--doctor')
        self.invoke('--apply')
        self.assertNotIn('event_filters', next(t for t in self.read_db()['triggers'] if t['id'] == 'trigger-2'))
        self.invoke('--doctor')

    def test_read_retry_vs_write_no_retry_and_fail_closed_checks(self):
        self.write_config(
            '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
            '[[resources]]\ntype = "local_directory"\nlocal_path = "/srv/repo"\n'
        )
        # Transient read failure retries and succeeds
        with patch.dict(os.environ, {'FAIL_READ_CMD': 'project resource list', 'FAIL_READ_TIMES': '1'}):
            self.invoke('--plan')
        self.assertEqual(self.read_db()['read_fail_count'], 1)

        # Write failure NEVER retries and never leaks stderr secrets
        with patch.dict(os.environ, {'FAIL_WRITE_AT': '1'}):
            with self.assertRaises(ProjectConfigError) as ctx:
                self.invoke('--apply')
        self.assertNotIn('whsec_WRITE_SECRET_LEAK', str(ctx.exception))
        self.assertEqual(self.read_db()['writes'], 1)

        # Tampered post-write read-back fails closed
        with patch.dict(os.environ, {'TAMPER_RESOURCE_MODE': 'in_place'}):
            with self.assertRaisesRegex(ProjectConfigError, 'Post-apply read-back verification failed'):
                self.invoke('--apply')

    def test_ambiguous_workspace_names_wrong_workspace_and_archived_agent_fail_closed(self):
        # Project in wrong workspace
        self.db_path.write_text(json.dumps({
            'project': {'id': 'project-1', 'workspace_id': 'other-workspace'},
            'daemon': {'running': True, 'daemon_id': 'daemon-1'},
            'squads': [], 'agents': [], 'resources': [], 'autopilots': [], 'triggers': [], 'writes': 0,
        }), encoding='utf-8')
        self.write_config('[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n')
        with self.assertRaisesRegex(ProjectConfigError, 'Project does not belong'):
            self.invoke('--plan')

        # Ambiguous duplicate squad names & archived agent
        self.db_path.write_text(json.dumps({
            'project': {'id': 'project-1', 'workspace_id': 'workspace-1'},
            'daemon': {'running': True, 'daemon_id': 'daemon-1'},
            'squads': [{'id': 's-1', 'name': 'RSI Iteration Squad'}, {'id': 's-2', 'name': 'rsi iteration squad'}],
            'agents': [{'id': 'a-1', 'name': 'Lead', 'archived': True}],
            'resources': [], 'autopilots': [], 'triggers': [], 'writes': 0,
        }), encoding='utf-8')
        self.write_config(
            '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
            '[[autopilots]]\ntitle = "A"\nmode = "run_only"\nsquad = "RSI Iteration Squad"\n'
        )
        with self.assertRaisesRegex(ProjectConfigError, 'Ambiguous existing squad'):
            self.invoke('--plan')

        self.write_config(
            '[multica]\nworkspace_id = "workspace-1"\nproject_id = "project-1"\n'
            '[[autopilots]]\ntitle = "A"\nmode = "run_only"\nagent = "Lead"\n'
        )
        with self.assertRaisesRegex(ProjectConfigError, 'archived agent'):
            self.invoke('--plan')


if __name__ == '__main__':
    unittest.main()
