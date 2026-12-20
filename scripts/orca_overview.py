#!/usr/bin/env python3
"""Read-only overview of registered local Orca projects."""

import argparse
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib

READ_ERRORS = (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError)
ITEM_STATES = ('planned', 'in_progress', 'waiting', 'needs_you', 'done', 'canceled')


def check_label(label):
    if (not isinstance(label, str) or not label.strip() or not label.isprintable()
            or '/' in label or '|' in label or label.lstrip().startswith('-')):
        raise ValueError


def selected_projects(projects, owner):
    names = set()
    selected = []
    for project in projects:
        if set(project) != {'path', 'owner'}:
            raise ValueError
        path = Path(project['path'])
        if not path.is_absolute() or '..' in path.parts or path.name in names:
            raise ValueError
        names.add(path.name)
        check_label(path.name)
        check_label(project['owner'])
        if owner is None or owner == project['owner']:
            selected.append(project)
    if not selected:
        raise ValueError
    return selected


def orca(*args):
    cli = os.environ.get('ORCA_CLI_COMMAND') or str(Path.home() / '.orca/cli/bin/orca-ide')
    if Path(cli).name == 'orca' and Path(cli) != Path.home() / '.orca/cli/bin/orca':
        raise ValueError
    result = subprocess.run(
        [cli, *args, '--environment', 'local', '--json'],
        check=True, capture_output=True, timeout=30,
    )
    response = json.loads(result.stdout)
    if response['ok'] is not True:
        raise ValueError
    return response['result']


def local_counts(projects):
    repos = orca('repo', 'list')['repos']
    page = orca('worktree', 'ps', '--limit', '10000')
    rows = page['worktrees']
    scope = page['hostScope']
    if (not isinstance(rows, list) or page['truncated'] is not False
            or type(page['totalCount']) is not int or page['totalCount'] != len(rows)
            or not isinstance(scope['hostIds'], list) or 'local' not in scope['hostIds']
            or not isinstance(scope['omittedHostIds'], list) or 'local' in scope['omittedHostIds']):
        raise ValueError
    repo_ids = Counter(r['id'] for r in repos)
    local = [w for w in rows if w['hostId'] == 'local' and w['workspaceKind'] == 'git']
    if not local:
        raise ValueError
    worktree_ids = Counter(w.get('worktreeId') for w in local)
    counts = {}
    for project in projects:
        path = project['path']
        ids = [r['id'] for r in repos if r['kind'] == 'git' and r['path'] == path]
        if len(ids) != 1 or not ids[0] or repo_ids[ids[0]] != 1:
            continue
        group = [w for w in local if w['repoId'] == ids[0]]
        if any(not w.get('worktreeId') or worktree_ids[w['worktreeId']] != 1
               or not isinstance(w.get('status'), str) or 'workspaceStatus' not in w for w in group):
            continue
        statuses = Counter(w['status'] for w in group)
        known = [statuses[s] for s in ('working', 'active', 'inactive')]
        cards = sum(w['workspaceStatus'] == 'in-progress' for w in group)
        counts[path] = [len(group), *known, len(group) - sum(known), cards]
    return counts


def item_counts(name):
    # Orca aggregates the visible scope before limiting item details.
    page = orca('bot', 'item', 'list', '--bot', name, '--all', '--limit', '1')
    counts, items = page['counts'], page['items']
    if (page['botName'] != name or not isinstance(page['botId'], str) or not page['botId'].strip()
            or not isinstance(counts, dict) or not isinstance(items, list)
            or any(s not in ITEM_STATES or type(n) is not int or n < 0 for s, n in counts.items())):
        raise ValueError
    total = sum(counts.values())
    if (len(items) != min(total, 1) or ('nextCursor' in page) != (total > 1)
            or (total > 1 and not re.fullmatch(r'[0-9]+:[0-9]+', page['nextCursor']))):
        raise ValueError
    if items and (items[0]['owner']['botId'] != page['botId'] or not counts[items[0]['status']]):
        raise ValueError
    return '，'.join(f'{s} {counts[s]}' for s in ITEM_STATES if counts.get(s)) or '0 项'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--owner', help='只汇总指定负责人登记的项目')
    parser.add_argument('--items', action='store_true', help='按负责人汇总本机可见 Item 状态')
    args = parser.parse_args(argv)
    try:
        config = tomllib.loads(args.config.read_text(encoding='utf-8'))
        if set(config) - {'projects', 'lead'}:
            raise ValueError
        if 'lead' in config:
            check_label(config['lead'])
        projects = selected_projects(config['projects'], args.owner)
    except (OSError, KeyError, TypeError, ValueError):
        print('请核对私有登记表、项目路径和负责人。', file=sys.stderr)
        return 2
    try:
        counts = local_counts(projects)
    except READ_ERRORS:
        counts = {}
    print('采样于', datetime.now().astimezone().isoformat(timespec='seconds'))
    print('工作区状态不代表交付进度。\n')
    print('| 项目 | 负责人 | 工作区 | working | active | inactive | 其他 | 标为进行中 |')
    print('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
    for project in projects:
        path = project['path']
        row = [Path(path).name, project['owner'], *counts.get(path, ['未知'] * 6)]
        print('| ' + ' | '.join(map(str, row)) + ' |')
    complete = len(counts) == len(projects)
    if args.items:
        names = [p['owner'] for p in projects]
        if args.owner is None and 'lead' in config:
            names.insert(0, config['lead'])
        print('\n| 负责人 | 可见 Item（含已关闭） |\n| --- | --- |')
        for name in dict.fromkeys(names):
            try:
                summary = item_counts(name)
            except READ_ERRORS:
                summary = '未核实'
                complete = False
            print(f'| {name} | {summary} |')
    return 0 if complete else 1


if __name__ == '__main__':
    raise SystemExit(main())
