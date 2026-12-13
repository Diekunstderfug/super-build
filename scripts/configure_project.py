#!/usr/bin/env python3
"""Provision or verify Multica 0.13.0+ project resources and autopilots from TOML.

Supports read-only preview (`--plan`), idempotent create/in-place update with
post-write read-back (`--apply`), and fail-closed drift checks (`--doctor`).
Live webhook tokens and URLs returned by `autopilot trigger-add` are redacted
and never echoed to stdout, stderr, or local state files.
"""
import argparse
import csv
from dataclasses import dataclass
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.parse

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]

READ_ONLY_COMMANDS = (
    ('daemon', 'status'),
    ('project', 'get'),
    ('project', 'resource', 'list'),
    ('squad', 'list'),
    ('agent', 'list'),
    ('autopilot', 'list'),
    ('autopilot', 'get'),
    ('autopilot', 'trigger-list'),
)
READ_RETRY_DELAYS = (0.25, 0.75)
MIN_CLI_VERSION = (0, 13, 0)
SPARSE_CHECKOUT_CLI_VERSION = (0, 15, 0)
SECRET_KEYS = frozenset({'webhook_token', 'webhook_url', 'webhook_path'})
CRON_FIELD_RE = re.compile(
    r'^(?:\*(?:/[1-9]\d*)?|[A-Za-z0-9]+(?:-[A-Za-z0-9]+)?(?:/[1-9]\d*)?)'
    r'(?:,(?:\*(?:/[1-9]\d*)?|[A-Za-z0-9]+(?:-[A-Za-z0-9]+)?(?:/[1-9]\d*)?))*$'
)


class ProjectConfigError(Exception):
    pass


@dataclass(frozen=True)
class ResourceSpec:
    type: str
    local_path: str | None = None
    daemon_id: str | None = None
    execution_mode: str = 'worktree'
    url: str | None = None
    normalized_url: str | None = None
    ref: str | None = None
    default_branch_hint: str | None = None
    label: str | None = None
    ref_label: str | None = None
    sparse_paths: tuple[str, ...] | None = None


@dataclass(frozen=True)
class TriggerSpec:
    kind: str
    label: str | None = None
    enabled: bool = True
    cron: str | None = None
    timezone: str = 'UTC'
    event_filters: list[dict] | None = None


@dataclass(frozen=True)
class AutopilotSpec:
    title: str
    mode: str
    assignee_type: str
    assignee_name: str
    description: str | None = None
    issue_title_template: str | None = None
    status: str = 'active'
    subscribers: tuple[str, ...] | None = None
    triggers: tuple[TriggerSpec, ...] = ()


@dataclass(frozen=True)
class ProjectConfig:
    workspace_id: str
    project_id: str
    profile: str | None
    resources: tuple[ResourceSpec, ...]
    autopilots: tuple[AutopilotSpec, ...]


def _has_control_chars(value: str, allow_newlines: bool = False) -> bool:
    for ch in value:
        code = ord(ch)
        if code == 0 or code == 127:
            return True
        if code < 32 and not (allow_newlines and ch in ('\n', '\r', '\t')):
            return True
    return False


def _require_token(raw, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip() or any(ch.isspace() for ch in raw.strip()) or _has_control_chars(raw):
        raise ProjectConfigError(f'{field} must be a non-empty identifier without whitespace')
    return raw.strip()


def _require_nonempty_str(raw, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip() or _has_control_chars(raw):
        raise ProjectConfigError(f'{field} must be a non-empty string')
    return raw.strip()


def _optional_str(raw, field: str, allow_empty: bool = True) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str) or _has_control_chars(raw):
        raise ProjectConfigError(f'{field} must be a string')
    if not allow_empty and not raw.strip():
        raise ProjectConfigError(f'{field} must not be empty when specified')
    return raw.strip() if not allow_empty else raw


def normalize_repo_url(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip() or any(ch.isspace() for ch in raw.strip()) or _has_control_chars(raw):
        raise ProjectConfigError('github_repo url must be a non-empty URL without whitespace')
    url = raw.strip()
    scp_match = re.fullmatch(r'(?:[^@/\s]+@)?([A-Za-z0-9.-]+):([^\s]+)', url)
    if scp_match and '://' not in url:
        host = scp_match.group(1).casefold()
        path = scp_match.group(2).strip('/')
    else:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme.casefold() not in ('https', 'http', 'ssh', 'git') or not parsed.hostname:
            raise ProjectConfigError(f'Invalid github_repo url: {url!r}')
        host = parsed.hostname.casefold()
        if parsed.port:
            host = f'{host}:{parsed.port}'
        path = parsed.path.strip('/')
    if path.casefold().endswith('.git'):
        path = path[:-4].rstrip('/')
    parts = [segment for segment in path.split('/') if segment]
    if len(parts) < 2 or any(segment in ('.', '..') for segment in parts):
        raise ProjectConfigError(f'Invalid github_repo url (expected owner/repo path): {url!r}')
    return f'{host}/{"/".join(parts).casefold()}'


def validate_issue_title_template(template: str) -> str:
    if not isinstance(template, str) or _has_control_chars(template):
        raise ProjectConfigError('issue_title_template must be a single-line string')
    cleaned = template.replace('{{date}}', '')
    if '{{' in cleaned or '}}' in cleaned:
        raise ProjectConfigError('issue_title_template only supports the {{date}} placeholder')
    return template


def validate_cron(raw: str) -> str:
    if not isinstance(raw, str) or _has_control_chars(raw):
        raise ProjectConfigError('schedule trigger cron must be a 5-field cron string')
    fields = raw.strip().split()
    if len(fields) != 5 or any(not CRON_FIELD_RE.fullmatch(field) for field in fields):
        raise ProjectConfigError(f'schedule trigger cron must be a valid 5-field cron expression: {raw!r}')
    return ' '.join(fields)


def _parse_condition(raw, index: int) -> dict:
    if not isinstance(raw, dict):
        raise ProjectConfigError(f'event_filters condition #{index} must be a table')
    unknown = set(raw) - {'path', 'op', 'value', 'values', 'ignore_case'}
    if unknown:
        raise ProjectConfigError(f'Unknown keys in event_filters condition: {", ".join(sorted(unknown))}')
    path = _require_nonempty_str(raw.get('path'), 'condition.path')
    op = _require_token(raw.get('op'), 'condition.op')
    if 'value' in raw and 'values' in raw:
        raise ProjectConfigError('condition cannot specify both value and values')
    cond = {'path': path, 'op': op}
    if 'value' in raw:
        val = raw['value']
        if not isinstance(val, (str, int, float, bool)) or (_has_control_chars(val) if isinstance(val, str) else False):
            raise ProjectConfigError('condition.value must be a JSON scalar')
        cond['value'] = val
    if 'values' in raw:
        vals = raw['values']
        if not isinstance(vals, list) or not vals or any(not isinstance(v, (str, int, float, bool)) for v in vals):
            raise ProjectConfigError('condition.values must be a non-empty list of JSON scalars')
        cond['values'] = list(vals)
    ignore_case = raw.get('ignore_case', False)
    if not isinstance(ignore_case, bool):
        raise ProjectConfigError('condition.ignore_case must be a boolean')
    cond['ignore_case'] = ignore_case
    return cond


def _parse_event_filters(raw) -> list[dict] | None:
    if raw is None:
        return None
    if not isinstance(raw, list) or not raw:
        raise ProjectConfigError('webhook trigger event_filters must be a non-empty list when specified')
    parsed = []
    for idx, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ProjectConfigError(f'event_filters entry #{idx} must be a table')
        unknown = set(item) - {'event', 'actions', 'conditions'}
        if unknown:
            raise ProjectConfigError(f'Unknown keys in event_filters entry #{idx}: {", ".join(sorted(unknown))}')
        event = _require_token(item.get('event'), f'event_filters[{idx}].event')
        entry = {'event': event}
        if 'actions' in item:
            actions = item['actions']
            if not isinstance(actions, list) or not actions:
                raise ProjectConfigError(f'event_filters[{idx}].actions must be a non-empty list of strings when specified')
            entry['actions'] = [_require_token(act, f'event_filters[{idx}].actions') for act in actions]
        if 'conditions' in item:
            conditions = item['conditions']
            if not isinstance(conditions, list) or not conditions:
                raise ProjectConfigError(f'event_filters[{idx}].conditions must be a non-empty list when specified')
            entry['conditions'] = [_parse_condition(c, c_idx) for c_idx, c in enumerate(conditions, start=1)]
        parsed.append(entry)
    return parsed


def canonical_event_filters(filters) -> list[dict]:
    if not filters:
        return []
    if not isinstance(filters, list):
        raise ProjectConfigError('Unexpected non-list event_filters in CLI response')
    normalized = []
    for item in filters:
        if not isinstance(item, dict) or not isinstance(item.get('event'), str):
            raise ProjectConfigError('Malformed event_filter item in CLI response')
        entry = {'event': item['event']}
        actions = item.get('actions') or []
        if actions:
            entry['actions'] = [str(a) for a in actions]
        conditions = item.get('conditions') or []
        if conditions:
            norm_conds = []
            for cond in conditions:
                if not isinstance(cond, dict):
                    raise ProjectConfigError('Malformed condition in CLI response')
                c_out = {'path': str(cond.get('path', '')), 'op': str(cond.get('op', ''))}
                if 'value' in cond and cond['value'] is not None:
                    c_out['value'] = cond['value']
                if cond.get('values'):
                    c_out['values'] = list(cond['values'])
                c_out['ignore_case'] = bool(cond.get('ignore_case', False))
                norm_conds.append(c_out)
            entry['conditions'] = norm_conds
        normalized.append(entry)
    return normalized


def _parse_sparse_paths(raw, field: str) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise ProjectConfigError(f'{field} must be an array of repository-relative directories')
    paths = {}
    for entry in raw:
        value = _require_nonempty_str(entry, field)
        normalized = value.replace('\\', '/').rstrip('/')
        if value.startswith(('/', '\\')) or value[1:2] == ':' or any(
            part in ('', '.', '..', '.git') for part in normalized.split('/')
        ):
            raise ProjectConfigError(f'{field} contains an invalid repository-relative directory: {entry!r}')
        paths[normalized] = None
    return tuple(paths)


def _sparse_paths_option(paths: tuple[str, ...]) -> list[str]:
    # Cobra's StringSlice flag parses one CSV record, including quoted commas.
    value = io.StringIO()
    csv.writer(value, lineterminator='').writerow(paths)
    return ['--sparse-paths', value.getvalue()]


def _parse_resource(raw, index: int) -> ResourceSpec:
    if not isinstance(raw, dict):
        raise ProjectConfigError(f'resources[{index}] must be a table')
    rtype = raw.get('type')
    if rtype == 'local_directory':
        unknown = set(raw) - {'type', 'local_path', 'daemon_id', 'execution_mode', 'label', 'ref_label'}
        if unknown:
            raise ProjectConfigError(f'Unknown or unsupported keys on local_directory resource: {", ".join(sorted(unknown))}')
        raw_path = raw.get('local_path')
        if not isinstance(raw_path, str) or not raw_path.strip() or _has_control_chars(raw_path):
            raise ProjectConfigError('local_directory local_path must be a non-empty absolute path string')
        if raw_path != raw_path.strip() or not os.path.isabs(raw_path):
            raise ProjectConfigError(f'local_directory local_path must be an absolute path (got {raw_path!r})')
        norm_path = os.path.normpath(raw_path)
        daemon_id = _require_token(raw['daemon_id'], 'daemon_id') if raw.get('daemon_id') is not None else None
        execution_mode = raw.get('execution_mode', 'worktree')
        if not isinstance(execution_mode, str) or execution_mode not in ('in_place', 'worktree'):
            raise ProjectConfigError(f'execution_mode must be "in_place" or "worktree" (got {execution_mode!r})')
        label = _optional_str(raw.get('label'), 'resources.label')
        ref_label = _optional_str(raw.get('ref_label'), 'resources.ref_label')
        return ResourceSpec(
            type='local_directory',
            local_path=norm_path,
            daemon_id=daemon_id,
            execution_mode=execution_mode,
            label=label,
            ref_label=ref_label,
        )
    if rtype == 'github_repo':
        unknown = set(raw) - {'type', 'url', 'ref', 'default_branch_hint', 'label', 'sparse_paths'}
        if unknown:
            raise ProjectConfigError(f'Unknown or unsupported keys on github_repo resource: {", ".join(sorted(unknown))}')
        url = _require_token(raw.get('url'), 'github_repo.url')
        normalized_url = normalize_repo_url(url)
        ref = _optional_str(raw.get('ref'), 'github_repo.ref')
        if ref is not None and any(ch.isspace() for ch in ref):
            raise ProjectConfigError('github_repo.ref must not contain whitespace')
        hint = _optional_str(raw.get('default_branch_hint'), 'github_repo.default_branch_hint')
        if hint is not None and any(ch.isspace() for ch in hint):
            raise ProjectConfigError('github_repo.default_branch_hint must not contain whitespace')
        label = _optional_str(raw.get('label'), 'resources.label')
        return ResourceSpec(
            type='github_repo',
            url=url,
            normalized_url=normalized_url,
            ref=ref,
            default_branch_hint=hint,
            label=label,
            sparse_paths=(
                _parse_sparse_paths(raw['sparse_paths'], 'github_repo.sparse_paths')
                if 'sparse_paths' in raw else None
            ),
        )
    raise ProjectConfigError(f'resources[{index}].type must be "local_directory" or "github_repo" (got {rtype!r})')


def _parse_trigger(raw, ap_title: str, index: int) -> TriggerSpec:
    if not isinstance(raw, dict):
        raise ProjectConfigError(f'autopilot {ap_title!r} triggers[{index}] must be a table')
    kind = raw.get('kind')
    enabled = raw.get('enabled', True)
    if not isinstance(enabled, bool):
        raise ProjectConfigError(f'autopilot {ap_title!r} triggers[{index}].enabled must be a boolean')
    label = _optional_str(raw.get('label'), f'triggers[{index}].label', allow_empty=False)
    if kind == 'schedule':
        if 'event_filters' in raw:
            raise ProjectConfigError(f'schedule trigger on {ap_title!r} cannot specify event_filters')
        unknown = set(raw) - {'kind', 'cron', 'timezone', 'label', 'enabled'}
        if unknown:
            raise ProjectConfigError(f'Unknown keys on schedule trigger: {", ".join(sorted(unknown))}')
        if 'cron' not in raw:
            raise ProjectConfigError(f'schedule trigger on {ap_title!r} requires cron')
        cron = validate_cron(raw['cron'])
        timezone = _require_token(raw.get('timezone', 'UTC'), 'schedule.timezone')
        return TriggerSpec(kind='schedule', label=label, enabled=enabled, cron=cron, timezone=timezone)
    if kind == 'webhook':
        if 'cron' in raw or 'timezone' in raw:
            raise ProjectConfigError(f'webhook trigger on {ap_title!r} cannot specify cron or timezone')
        unknown = set(raw) - {'kind', 'label', 'enabled', 'event_filters'}
        if unknown:
            raise ProjectConfigError(f'Unknown keys on webhook trigger: {", ".join(sorted(unknown))}')
        event_filters = _parse_event_filters(raw.get('event_filters'))
        return TriggerSpec(kind='webhook', label=label, enabled=enabled, event_filters=event_filters)
    raise ProjectConfigError(f'autopilot {ap_title!r} triggers[{index}].kind must be "schedule" or "webhook" (got {kind!r})')


def _parse_autopilot(raw, config_dir: Path, index: int) -> AutopilotSpec:
    if not isinstance(raw, dict):
        raise ProjectConfigError(f'autopilots[{index}] must be a table')
    unknown = set(raw) - {
        'title', 'mode', 'squad', 'agent', 'description', 'description_file',
        'issue_title_template', 'status', 'subscribers', 'triggers',
    }
    if unknown:
        raise ProjectConfigError(f'Unknown keys in autopilots[{index}]: {", ".join(sorted(unknown))}')
    title = _require_nonempty_str(raw.get('title'), f'autopilots[{index}].title')
    mode = raw.get('mode')
    if not isinstance(mode, str) or mode not in ('create_issue', 'run_only'):
        raise ProjectConfigError(f'autopilot {title!r} mode must be "create_issue" or "run_only" (got {mode!r})')
    has_squad = raw.get('squad') is not None
    has_agent = raw.get('agent') is not None
    if has_squad == has_agent:
        raise ProjectConfigError(f'autopilot {title!r} must specify exactly one of squad or agent')
    if has_squad:
        assignee_type = 'squad'
        assignee_name = _require_nonempty_str(raw['squad'], f'autopilot {title!r} squad')
    else:
        assignee_type = 'agent'
        assignee_name = _require_nonempty_str(raw['agent'], f'autopilot {title!r} agent')
    if 'description' in raw and 'description_file' in raw:
        raise ProjectConfigError(f'autopilot {title!r} cannot specify both description and description_file')
    description = None
    if 'description' in raw:
        if not isinstance(raw['description'], str) or _has_control_chars(raw['description'], allow_newlines=True):
            raise ProjectConfigError(f'autopilot {title!r} description must be a valid string')
        description = raw['description']
    elif 'description_file' in raw:
        rel = _require_nonempty_str(raw['description_file'], f'autopilot {title!r} description_file')
        desc_path = Path(rel).expanduser()
        if not desc_path.is_absolute():
            desc_path = config_dir / desc_path
        if desc_path.is_symlink():
            raise ProjectConfigError(f'Refusing symlink description_file for {title!r}: {desc_path}')
        if not desc_path.is_file():
            raise ProjectConfigError(f'Autopilot description_file not found for {title!r}: {desc_path}')
        text = desc_path.read_text(encoding='utf-8')
        if _has_control_chars(text, allow_newlines=True):
            raise ProjectConfigError(f'Autopilot description_file contains control characters: {desc_path}')
        description = text
    issue_title_template = None
    if 'issue_title_template' in raw and raw['issue_title_template'] is not None:
        issue_title_template = validate_issue_title_template(raw['issue_title_template'])
        if mode == 'run_only' and issue_title_template:
            raise ProjectConfigError(f'autopilot {title!r} cannot set issue_title_template when mode is "run_only"')
    status = raw.get('status', 'active')
    if not isinstance(status, str) or status not in ('active', 'paused'):
        raise ProjectConfigError(f'autopilot {title!r} status must be "active" or "paused" (got {status!r})')
    subscribers = None
    if 'subscribers' in raw and raw['subscribers'] is not None:
        raw_subs = raw['subscribers']
        if not isinstance(raw_subs, list):
            raise ProjectConfigError(f'autopilot {title!r} subscribers must be a list of strings')
        seen_subs = set()
        parsed_subs = []
        for sub in raw_subs:
            s_val = _require_nonempty_str(sub, f'autopilot {title!r} subscriber')
            key = s_val.casefold()
            if key in seen_subs:
                raise ProjectConfigError(f'Duplicate subscriber on autopilot {title!r}: {s_val!r}')
            seen_subs.add(key)
            parsed_subs.append(s_val)
        subscribers = tuple(parsed_subs)
    raw_triggers = raw.get('triggers', [])
    if not isinstance(raw_triggers, list):
        raise ProjectConfigError(f'autopilot {title!r} triggers must be a list of tables')
    triggers = []
    seen_labels = set()
    unlabeled_kinds = set()
    for t_idx, raw_trig in enumerate(raw_triggers, start=1):
        trig = _parse_trigger(raw_trig, title, t_idx)
        if trig.label is not None:
            lkey = trig.label.casefold()
            if lkey in seen_labels:
                raise ProjectConfigError(f'Duplicate trigger label on autopilot {title!r}: {trig.label!r}')
            seen_labels.add(lkey)
        else:
            if trig.kind in unlabeled_kinds:
                raise ProjectConfigError(
                    f'Multiple unlabeled {trig.kind} triggers on autopilot {title!r}; set unique trigger labels'
                )
            unlabeled_kinds.add(trig.kind)
        triggers.append(trig)
    return AutopilotSpec(
        title=title,
        mode=mode,
        assignee_type=assignee_type,
        assignee_name=assignee_name,
        description=description,
        issue_title_template=issue_title_template,
        status=status,
        subscribers=subscribers,
        triggers=tuple(triggers),
    )


def load_config(path: Path) -> ProjectConfig:
    try:
        data = tomllib.loads(path.read_text(encoding='utf-8'))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ProjectConfigError(f'Cannot parse TOML config {path}: {error}') from error
    unknown_top = set(data) - {'multica', 'resources', 'autopilots'}
    if unknown_top:
        raise ProjectConfigError(f'Unknown top-level table(s): {", ".join(sorted(unknown_top))}')
    multica = data.get('multica')
    if not isinstance(multica, dict):
        raise ProjectConfigError('[multica] table is required')
    unknown_multica = set(multica) - {'workspace_id', 'project_id', 'profile'}
    if unknown_multica:
        raise ProjectConfigError(f'Unknown [multica] keys: {", ".join(sorted(unknown_multica))}')
    workspace_id = _require_token(multica.get('workspace_id'), 'multica.workspace_id')
    project_id = _require_token(multica.get('project_id'), 'multica.project_id')
    profile = _require_token(multica['profile'], 'multica.profile') if multica.get('profile') is not None else None

    raw_resources = data.get('resources', [])
    if not isinstance(raw_resources, list):
        raise ProjectConfigError('resources must be an array of tables ([[resources]])')
    resources = tuple(_parse_resource(item, idx) for idx, item in enumerate(raw_resources, start=1))
    seen_local = set()
    seen_repos = set()
    for res in resources:
        if res.type == 'local_directory' and res.daemon_id is not None:
            key = (res.daemon_id, res.local_path)
            if key in seen_local:
                raise ProjectConfigError(f'Duplicate local_directory resource in config: {res.local_path} ({res.daemon_id})')
            seen_local.add(key)
        elif res.type == 'github_repo':
            if res.normalized_url in seen_repos:
                raise ProjectConfigError(f'Duplicate github_repo resource in config: {res.url}')
            seen_repos.add(res.normalized_url)

    raw_autopilots = data.get('autopilots', [])
    if not isinstance(raw_autopilots, list):
        raise ProjectConfigError('autopilots must be an array of tables ([[autopilots]])')
    config_dir = path.resolve().parent
    autopilots = []
    seen_titles = set()
    for idx, raw_ap in enumerate(raw_autopilots, start=1):
        ap = _parse_autopilot(raw_ap, config_dir, idx)
        tkey = ap.title.casefold()
        if tkey in seen_titles:
            raise ProjectConfigError(f'Duplicate autopilot title in config: {ap.title!r}')
        seen_titles.add(tkey)
        autopilots.append(ap)

    return ProjectConfig(
        workspace_id=workspace_id,
        project_id=project_id,
        profile=profile,
        resources=resources,
        autopilots=tuple(autopilots),
    )


def validate_no_placeholders(cfg: ProjectConfig) -> None:
    tokens = [cfg.workspace_id, cfg.project_id]
    for res in cfg.resources:
        if res.local_path:
            tokens.append(res.local_path)
        if res.daemon_id:
            tokens.append(res.daemon_id)
        if res.url:
            tokens.append(res.url)
    for ap in cfg.autopilots:
        for sub in ap.subscribers or ():
            tokens.append(sub)
    if any('REPLACE' in token for token in tokens):
        raise ProjectConfigError('Replace placeholder REPLACE-* values in the TOML configuration before running')


def redact_secrets(value):
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if key in SECRET_KEYS:
                continue
            cleaned[key] = redact_secrets(item)
        return cleaned
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    return value


def is_read_only(command: list[str]) -> bool:
    return any(tuple(command[:len(prefix)]) == prefix for prefix in READ_ONLY_COMMANDS)


def check_cli_version() -> tuple[int, int, int]:
    try:
        result = subprocess.run(['multica', 'version'], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ProjectConfigError('Cannot run multica version') from error
    match = re.search(r'\bmultica\s+(\d+)\.(\d+)\.(\d+)', result.stdout)
    if result.returncode or not match:
        raise ProjectConfigError('Multica CLI 0.13.0 or newer is required')
    version = tuple(map(int, match.groups()))
    if version < MIN_CLI_VERSION:
        raise ProjectConfigError(
            f'Multica CLI 0.13.0 or newer is required for project resource and autopilot configuration '
            f'(found {version[0]}.{version[1]}.{version[2]})'
        )
    return version


def cli(cfg: ProjectConfig, command: list[str], expect_json: bool = True):
    cmd = ['multica']
    if cfg.profile:
        cmd += ['--profile', cfg.profile]
    cmd += ['--workspace-id', cfg.workspace_id, *command]
    if expect_json:
        cmd += ['--output', 'json']
    label = ' '.join(command[:3] if command[:2] == ['project', 'resource'] else command[:2])
    attempts = 1 + len(READ_RETRY_DELAYS) if is_read_only(command) else 1
    for attempt in range(attempts):
        try:
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as error:
            if attempt + 1 < attempts:
                time.sleep(READ_RETRY_DELAYS[attempt])
                continue
            raise ProjectConfigError(f'Cannot run Multica CLI for {label}: {type(error).__name__}') from error
        if result.returncode:
            if attempt + 1 < attempts:
                time.sleep(READ_RETRY_DELAYS[attempt])
                continue
            # Never echo CLI stderr/stdout on failure to avoid leaking tokens or webhook secrets.
            raise ProjectConfigError(
                f'Multica command {label} failed (exit {result.returncode}); inspect separately with the CLI if needed'
            )
        if not expect_json:
            return None
        try:
            parsed = json.loads(result.stdout)
        except ValueError as error:
            raise ProjectConfigError(f'Unexpected non-JSON response from {label}') from error
        return redact_secrets(parsed)


def id_value(item: dict, kind: str = 'object') -> str:
    value = item.get('id')
    if not isinstance(value, (str, int)) or not str(value):
        raise ProjectConfigError(f'Expected a non-empty {kind} ID in CLI response')
    return str(value)


def object_response(value, kind: str) -> dict:
    if isinstance(value, dict):
        if isinstance(value.get('id'), (str, int)) and str(value['id']):
            return value
        for key in (kind, 'data', 'result'):
            if key in value:
                try:
                    return object_response(value[key], kind)
                except ProjectConfigError:
                    pass
    raise ProjectConfigError(f'Unrecognized {kind} response: missing object ID')


def unwrap_autopilot(value) -> dict:
    if isinstance(value, dict) and isinstance(value.get('autopilot'), dict):
        return object_response(value['autopilot'], 'autopilot')
    return object_response(value, 'autopilot')


def collection(value, kind: str) -> list[dict]:
    if isinstance(value, list) and all(isinstance(item, dict) for item in value):
        return value
    if isinstance(value, dict):
        if value.get('next_cursor') or value.get('nextCursor') or value.get('has_more') or value.get('hasMore'):
            raise ProjectConfigError(f'Cannot safely inspect paginated {kind} list')
        matches = [value[k] for k in (kind, 'items', 'data', 'results') if k in value]
        if len(matches) == 1:
            return collection(matches[0], kind)
    raise ProjectConfigError(f'Unrecognized {kind} list response; cannot verify workspace state')


def resolve_named_targets(items: list[dict], wanted_names: set[str], label: str, reject_archived: bool = False) -> dict[str, str]:
    if any(not isinstance(item.get('name'), str) or not item.get('name') for item in items):
        raise ProjectConfigError(f'{label} list contains an item without a name; cannot verify collisions')
    wanted_map = {name.casefold(): name for name in wanted_names}
    matched: dict[str, dict] = {}
    for item in items:
        key = item['name'].casefold()
        if key not in wanted_map:
            continue
        if key in matched:
            raise ProjectConfigError(f'Ambiguous existing {label.lower()} name: {item["name"]}')
        matched[key] = item
    resolved = {}
    for key, original_name in wanted_map.items():
        if key not in matched:
            raise ProjectConfigError(f'{label} not found in workspace: {original_name}')
        target = matched[key]
        if reject_archived and (target.get('archived') or target.get('is_archived') or target.get('archived_at')):
            raise ProjectConfigError(f'Cannot assign autopilot to archived {label.lower()}: {target["name"]}')
        resolved[key] = id_value(target, label.lower())
    return resolved


def _descriptions_equal(live_val, expected: str) -> bool:
    actual = live_val if isinstance(live_val, str) else ''
    return actual.replace('\r\n', '\n').rstrip('\n') == expected.replace('\r\n', '\n').rstrip('\n')


def _subscribers_match(live_subscribers, expected: tuple[str, ...]) -> bool:
    live_list = live_subscribers if isinstance(live_subscribers, list) else []
    if len(live_list) != len(expected):
        return False
    remaining = list(live_list)
    for wanted in expected:
        w_fold = wanted.casefold()
        match_idx = None
        for idx, entry in enumerate(remaining):
            if isinstance(entry, str) and entry.casefold() == w_fold:
                match_idx = idx
                break
            if isinstance(entry, dict):
                tokens = {
                    str(entry[k]).casefold()
                    for k in ('user_id', 'id', 'member_id', 'name')
                    if isinstance(entry.get(k), (str, int)) and str(entry.get(k))
                }
                if w_fold in tokens:
                    match_idx = idx
                    break
        if match_idx is None:
            return False
        remaining.pop(match_idx)
    return True


def _write_event_filters_temp(filters: list[dict]) -> tuple[Path, str]:
    scratch_dir = ROOT / '.multica' / 'configure-project'
    scratch_dir.mkdir(parents=True, exist_ok=True)
    fd, raw_path = tempfile.mkstemp(prefix='event-filters-', suffix='.json', dir=scratch_dir)
    path = Path(raw_path)
    try:
        os.chmod(path, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(filters, handle)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path, str(path.relative_to(ROOT))


def _plan_resources(
    cfg: ProjectConfig,
    live_resources: list[dict],
    resolved_daemon_id: str | None,
    supports_sparse_paths: bool,
) -> list[dict]:
    effective_local = set()
    plans = []
    for spec in cfg.resources:
        if spec.type == 'local_directory':
            daemon_id = spec.daemon_id or resolved_daemon_id
            if not daemon_id:
                raise ProjectConfigError('Cannot resolve daemon_id for local_directory resource')
            dedup_key = (daemon_id, spec.local_path)
            if dedup_key in effective_local:
                raise ProjectConfigError(
                    f'Duplicate local_directory resource after resolving daemon_id: {spec.local_path} ({daemon_id})'
                )
            effective_local.add(dedup_key)
            matches = []
            for item in live_resources:
                if item.get('resource_type') != 'local_directory':
                    continue
                ref = item.get('resource_ref')
                if not isinstance(ref, dict):
                    raise ProjectConfigError('Malformed local_directory resource_ref in CLI response')
                raw_lp = str(ref.get('local_path') or '').strip()
                if not raw_lp:
                    continue
                if str(ref.get('daemon_id') or '') == daemon_id and os.path.normpath(raw_lp) == spec.local_path:
                    matches.append(item)
            if len(matches) > 1:
                raise ProjectConfigError(
                    f'Ambiguous duplicate local_directory resources on server for {spec.local_path} ({daemon_id})'
                )
            if not matches:
                add_cmd = [
                    'project', 'resource', 'add', cfg.project_id,
                    '--type', 'local_directory',
                    '--local-path', spec.local_path,
                    '--daemon-id', daemon_id,
                    '--execution-mode', spec.execution_mode,
                ]
                if spec.label:
                    add_cmd += ['--label', spec.label]
                if spec.ref_label:
                    add_cmd += ['--ref-label', spec.ref_label]
                plans.append({
                    'type': 'local_directory',
                    'target': spec.local_path,
                    'daemon_id': daemon_id,
                    'execution_mode': spec.execution_mode,
                    'action': 'create',
                    'resource_id': None,
                    'changes': ['create'],
                    '_command': add_cmd,
                })
            else:
                existing = matches[0]
                res_id = id_value(existing, 'resource')
                ref = existing['resource_ref']
                live_mode = str(ref.get('execution_mode') or 'in_place')
                update_flags = []
                changes = []
                if live_mode != spec.execution_mode:
                    update_flags += ['--execution-mode', spec.execution_mode]
                    changes.append(f'execution_mode:{live_mode}->{spec.execution_mode}')
                if spec.label is not None:
                    live_label = str(existing.get('label') or '')
                    if live_label != spec.label:
                        update_flags += ['--clear-label'] if spec.label == '' else ['--label', spec.label]
                        changes.append('label')
                if spec.ref_label is not None:
                    live_ref_label = str(ref.get('label') or '')
                    if live_ref_label != spec.ref_label:
                        update_flags += ['--ref-label', spec.ref_label]
                        changes.append('ref_label')
                plans.append({
                    'type': 'local_directory',
                    'target': spec.local_path,
                    'daemon_id': daemon_id,
                    'execution_mode': spec.execution_mode,
                    'action': 'update' if update_flags else 'noop',
                    'resource_id': res_id,
                    'changes': changes,
                    '_command': (['project', 'resource', 'update', cfg.project_id, res_id, *update_flags]
                                 if update_flags else None),
                })
        else:
            sparse_config = {'sparse_paths': list(spec.sparse_paths)} if spec.sparse_paths is not None else {}
            matches = []
            for item in live_resources:
                if item.get('resource_type') != 'github_repo':
                    continue
                ref = item.get('resource_ref')
                if not isinstance(ref, dict):
                    raise ProjectConfigError('Malformed github_repo resource_ref in CLI response')
                raw_url = str(ref.get('url') or '').strip()
                if not raw_url:
                    continue
                if normalize_repo_url(raw_url) == spec.normalized_url:
                    matches.append(item)
            if len(matches) > 1:
                raise ProjectConfigError(f'Ambiguous duplicate github_repo resources on server for {spec.url}')
            if not matches:
                add_cmd = ['project', 'resource', 'add', cfg.project_id, '--type', 'github_repo', '--url', spec.url]
                if spec.ref:
                    add_cmd += ['--ref', spec.ref]
                if spec.default_branch_hint:
                    add_cmd += ['--default-branch-hint', spec.default_branch_hint]
                if spec.label:
                    add_cmd += ['--label', spec.label]
                if spec.sparse_paths:
                    add_cmd += _sparse_paths_option(spec.sparse_paths)
                plans.append({
                    'type': 'github_repo',
                    'target': spec.url,
                    **sparse_config,
                    'action': 'create',
                    'resource_id': None,
                    'changes': ['create'],
                    '_command': add_cmd,
                })
            else:
                existing = matches[0]
                res_id = id_value(existing, 'resource')
                ref = existing['resource_ref']
                update_flags = []
                changes = []
                if spec.ref is not None and str(ref.get('ref') or '') != spec.ref:
                    update_flags += ['--ref', spec.ref]
                    changes.append('ref')
                if spec.default_branch_hint is not None and str(ref.get('default_branch_hint') or '') != spec.default_branch_hint:
                    update_flags += ['--default-branch-hint', spec.default_branch_hint]
                    changes.append('default_branch_hint')
                if update_flags and not supports_sparse_paths and ref.get('sparse_paths'):
                    # Older ref shortcuts rebuild resource_ref without the sparse paths.
                    raise ProjectConfigError('Multica CLI 0.15.0 or newer is required to preserve existing sparse_paths when changing the repository ref')
                if spec.sparse_paths is not None:
                    live_paths = ref.get('sparse_paths')
                    current = _parse_sparse_paths([] if live_paths is None else live_paths, 'resource_ref.sparse_paths')
                    if set(current) != set(spec.sparse_paths):
                        update_flags += _sparse_paths_option(spec.sparse_paths) if spec.sparse_paths else ['--clear-sparse-paths']
                        changes.append('sparse_paths')
                if spec.label is not None:
                    live_label = str(existing.get('label') or '')
                    if live_label != spec.label:
                        update_flags += ['--clear-label'] if spec.label == '' else ['--label', spec.label]
                        changes.append('label')
                plans.append({
                    'type': 'github_repo',
                    'target': spec.url,
                    **sparse_config,
                    'action': 'update' if update_flags else 'noop',
                    'resource_id': res_id,
                    'changes': changes,
                    '_command': (['project', 'resource', 'update', cfg.project_id, res_id, *update_flags]
                                 if update_flags else None),
                })
    return plans


def _match_live_trigger(spec: TriggerSpec, live_triggers: list[dict]) -> dict | None:
    if spec.label is not None:
        wanted = spec.label.casefold()
        matches = [
            lt for lt in live_triggers
            if lt.get('kind') == spec.kind and str(lt.get('label') or '').casefold() == wanted
        ]
        if len(matches) > 1:
            raise ProjectConfigError(f'Ambiguous duplicate trigger label on server: {spec.label!r}')
        return matches[0] if matches else None

    unlabeled = [
        lt for lt in live_triggers
        if lt.get('kind') == spec.kind and not str(lt.get('label') or '').strip()
    ]
    if not unlabeled:
        return None
    if spec.kind == 'schedule':
        exact = [
            lt for lt in unlabeled
            if ' '.join(str(lt.get('cron_expression') or lt.get('cron') or '').split()) == spec.cron
            and str(lt.get('timezone') or 'UTC') == spec.timezone
        ]
    else:
        wanted_filters = canonical_event_filters(spec.event_filters)
        exact = [
            lt for lt in unlabeled
            if canonical_event_filters(lt.get('event_filters')) == wanted_filters
        ]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1 or len(unlabeled) > 1:
        raise ProjectConfigError(
            f'Ambiguous unlabeled {spec.kind} triggers on server; assign explicit trigger labels'
        )
    return unlabeled[0]


def _plan_triggers(triggers: tuple[TriggerSpec, ...], live_triggers: list[dict]) -> list[dict]:
    planned = []
    for spec in triggers:
        existing = _match_live_trigger(spec, live_triggers)
        if existing is None:
            planned.append({
                'kind': spec.kind,
                'label': spec.label,
                'enabled': spec.enabled,
                'action': 'create',
                'trigger_id': None,
                'changes': ['create'],
                '_spec': spec,
            })
            continue
        trig_id = id_value(existing, 'trigger')
        update_flags = []
        changes = []
        needs_filters_file = False
        live_enabled = existing.get('enabled', True)
        if not isinstance(live_enabled, bool):
            raise ProjectConfigError('Unexpected non-boolean trigger enabled field in CLI response')
        if live_enabled != spec.enabled:
            update_flags.append(f'--enabled={"true" if spec.enabled else "false"}')
            changes.append(f'enabled:{live_enabled}->{spec.enabled}')
        if spec.label is not None and str(existing.get('label') or '') != spec.label:
            update_flags += ['--label', spec.label]
            changes.append('label')
        if spec.kind == 'schedule':
            live_cron = ' '.join(str(existing.get('cron_expression') or existing.get('cron') or '').split())
            if live_cron != spec.cron:
                update_flags += ['--cron', spec.cron]
                changes.append(f'cron:{live_cron}->{spec.cron}')
            live_tz = str(existing.get('timezone') or 'UTC')
            if live_tz != spec.timezone:
                update_flags += ['--timezone', spec.timezone]
                changes.append(f'timezone:{live_tz}->{spec.timezone}')
        else:
            live_filters = canonical_event_filters(existing.get('event_filters'))
            wanted_filters = canonical_event_filters(spec.event_filters)
            if live_filters != wanted_filters:
                if spec.event_filters is None:
                    update_flags.append('--clear-event-filters')
                    changes.append('clear_event_filters')
                else:
                    needs_filters_file = True
                    changes.append('event_filters')
        has_updates = bool(update_flags or needs_filters_file)
        planned.append({
            'kind': spec.kind,
            'label': spec.label,
            'enabled': spec.enabled,
            'action': 'update' if has_updates else 'noop',
            'trigger_id': trig_id,
            'changes': changes,
            '_spec': spec,
            '_update_flags': update_flags,
            '_needs_filters_file': needs_filters_file,
        })
    return planned


def _plan_autopilots(
    cfg: ProjectConfig,
    live_autopilots: list[dict],
    squad_ids: dict[str, str],
    agent_ids: dict[str, str],
) -> list[dict]:
    if any(not isinstance(item.get('title'), str) or not item.get('title') for item in live_autopilots):
        raise ProjectConfigError('Autopilot list contains an item without a title; cannot verify collisions')
    plans = []
    for spec in cfg.autopilots:
        assignee_id = (
            squad_ids[spec.assignee_name.casefold()]
            if spec.assignee_type == 'squad'
            else agent_ids[spec.assignee_name.casefold()]
        )
        assignee_flags = (
            ['--squad-id', assignee_id]
            if spec.assignee_type == 'squad'
            else ['--agent', assignee_id]
        )
        matches = [
            item for item in live_autopilots
            if str(item.get('project_id') or '') == cfg.project_id
            and item['title'].casefold() == spec.title.casefold()
        ]
        if len(matches) > 1:
            raise ProjectConfigError(f'Ambiguous duplicate autopilot title in project: {spec.title!r}')
        if not matches:
            create_cmd = [
                'autopilot', 'create',
                '--title', spec.title,
                '--mode', spec.mode,
                '--project', cfg.project_id,
                *assignee_flags,
            ]
            if spec.description is not None:
                create_cmd += ['--description', spec.description]
            if spec.issue_title_template is not None:
                create_cmd += ['--issue-title-template', spec.issue_title_template]
            for sub in spec.subscribers or ():
                create_cmd += ['--subscriber', sub]
            plans.append({
                'title': spec.title,
                'mode': spec.mode,
                'assignee_type': spec.assignee_type,
                'assignee_id': assignee_id,
                'status': spec.status,
                'action': 'create',
                'autopilot_id': None,
                'changes': ['create'],
                'triggers': _plan_triggers(spec.triggers, []),
                '_create_cmd': create_cmd,
                '_post_create_status': spec.status if spec.status != 'active' else None,
            })
            continue

        ap_id = id_value(matches[0], 'autopilot')
        detail = unwrap_autopilot(cli(cfg, ['autopilot', 'get', ap_id]))
        if id_value(detail, 'autopilot') != ap_id or str(detail.get('project_id') or '') != cfg.project_id:
            raise ProjectConfigError(f'Cannot confirm identity/project of autopilot {spec.title!r}')
        live_triggers = collection(cli(cfg, ['autopilot', 'trigger-list', ap_id]), 'triggers')

        update_flags = []
        changes = []
        if detail.get('title') != spec.title:
            update_flags += ['--title', spec.title]
            changes.append('title')
        live_mode = detail.get('execution_mode') or detail.get('mode')
        if live_mode != spec.mode:
            update_flags += ['--mode', spec.mode]
            changes.append(f'mode:{live_mode}->{spec.mode}')
        if detail.get('assignee_type') != spec.assignee_type or str(detail.get('assignee_id') or '') != assignee_id:
            update_flags += assignee_flags
            changes.append('assignee')
        live_status = str(detail.get('status') or 'active')
        if live_status != spec.status:
            update_flags += ['--status', spec.status]
            changes.append(f'status:{live_status}->{spec.status}')
        if spec.description is not None and not _descriptions_equal(detail.get('description'), spec.description):
            update_flags += ['--description', spec.description]
            changes.append('description')
        if spec.issue_title_template is not None and str(detail.get('issue_title_template') or '') != spec.issue_title_template:
            update_flags += ['--issue-title-template', spec.issue_title_template]
            changes.append('issue_title_template')
        if spec.subscribers is not None and not _subscribers_match(detail.get('subscribers'), spec.subscribers):
            if not spec.subscribers:
                update_flags.append('--clear-subscribers')
            else:
                for sub in spec.subscribers:
                    update_flags += ['--subscriber', sub]
            changes.append('subscribers')

        plans.append({
            'title': spec.title,
            'mode': spec.mode,
            'assignee_type': spec.assignee_type,
            'assignee_id': assignee_id,
            'status': spec.status,
            'action': 'update' if update_flags else 'noop',
            'autopilot_id': ap_id,
            'changes': changes,
            'triggers': _plan_triggers(spec.triggers, live_triggers),
            '_update_cmd': ['autopilot', 'update', ap_id, *update_flags] if update_flags else None,
        })
    return plans


def inspect_state(cfg: ProjectConfig) -> dict:
    validate_no_placeholders(cfg)
    supports_sparse_paths = check_cli_version() >= SPARSE_CHECKOUT_CLI_VERSION
    if not supports_sparse_paths and any(spec.sparse_paths is not None for spec in cfg.resources):
        raise ProjectConfigError('Multica CLI 0.15.0 or newer is required for github_repo.sparse_paths')
    proj = object_response(cli(cfg, ['project', 'get', cfg.project_id]), 'project')
    if id_value(proj, 'project') != cfg.project_id or (
        proj.get('workspace_id') is not None and str(proj.get('workspace_id')) != cfg.workspace_id
    ):
        raise ProjectConfigError('Project does not belong to the selected workspace')

    resolved_daemon_id = None
    if any(r.type == 'local_directory' and r.daemon_id is None for r in cfg.resources):
        daemon_resp = cli(cfg, ['daemon', 'status'])
        if not isinstance(daemon_resp, dict):
            raise ProjectConfigError('Unrecognized daemon status response')
        if daemon_resp.get('running') is False and not daemon_resp.get('daemon_id'):
            raise ProjectConfigError('Local Multica daemon is not running and no explicit daemon_id was configured')
        resolved_daemon_id = str(daemon_resp.get('daemon_id') or '').strip()
        if not resolved_daemon_id:
            raise ProjectConfigError(
                'Cannot resolve daemon_id from multica daemon status; set daemon_id explicitly in [[resources]]'
            )

    resource_plans = []
    if cfg.resources:
        live_resources = collection(cli(cfg, ['project', 'resource', 'list', cfg.project_id]), 'resources')
        resource_plans = _plan_resources(cfg, live_resources, resolved_daemon_id, supports_sparse_paths)

    autopilot_plans = []
    if cfg.autopilots:
        wanted_squads = {ap.assignee_name for ap in cfg.autopilots if ap.assignee_type == 'squad'}
        wanted_agents = {ap.assignee_name for ap in cfg.autopilots if ap.assignee_type == 'agent'}
        squad_ids = (
            resolve_named_targets(collection(cli(cfg, ['squad', 'list']), 'squads'), wanted_squads, 'Squad')
            if wanted_squads else {}
        )
        agent_ids = (
            resolve_named_targets(
                collection(cli(cfg, ['agent', 'list', '--include-archived']), 'agents'),
                wanted_agents,
                'Agent',
                reject_archived=True,
            )
            if wanted_agents else {}
        )
        live_autopilots = collection(cli(cfg, ['autopilot', 'list']), 'autopilots')
        autopilot_plans = _plan_autopilots(cfg, live_autopilots, squad_ids, agent_ids)

    return {'resources': resource_plans, 'autopilots': autopilot_plans}


def _public_plan(cfg: ProjectConfig, state: dict, apply: bool) -> dict:
    resources_out = [
        {k: v for k, v in item.items() if not k.startswith('_')}
        for item in state['resources']
    ]
    autopilots_out = []
    for ap in state['autopilots']:
        ap_copy = {k: v for k, v in ap.items() if not k.startswith('_')}
        ap_copy['triggers'] = [
            {k: v for k, v in trig.items() if not k.startswith('_')}
            for trig in ap['triggers']
        ]
        autopilots_out.append(ap_copy)
    return redact_secrets({
        'workspace_id': cfg.workspace_id,
        'project_id': cfg.project_id,
        'profile': cfg.profile,
        'apply': apply,
        'resources': resources_out,
        'autopilots': autopilots_out,
    })


def _drift_items(state: dict) -> list[str]:
    drifts = []
    for res in state['resources']:
        if res['action'] != 'noop':
            drifts.append(f"resource {res['type']}:{res['target']} ({','.join(res['changes'])})")
    for ap in state['autopilots']:
        if ap['action'] != 'noop':
            drifts.append(f"autopilot {ap['title']!r} ({','.join(ap['changes'])})")
        for trig in ap['triggers']:
            if trig['action'] != 'noop':
                t_name = trig['label'] or trig['kind']
                drifts.append(f"trigger {ap['title']!r}/{t_name} ({','.join(trig['changes'])})")
    return drifts


def _apply_trigger(cfg: ProjectConfig, autopilot_id: str, trig_plan: dict) -> None:
    spec: TriggerSpec = trig_plan['_spec']
    if trig_plan['action'] == 'create':
        cmd = ['autopilot', 'trigger-add', autopilot_id, '--kind', spec.kind]
        if spec.label is not None:
            cmd += ['--label', spec.label]
        if spec.kind == 'schedule':
            cmd += ['--cron', spec.cron, '--timezone', spec.timezone]
            created = object_response(cli(cfg, cmd), 'trigger')
        else:
            if spec.event_filters is not None:
                temp_path, rel_path = _write_event_filters_temp(spec.event_filters)
                try:
                    created = object_response(cli(cfg, [*cmd, '--event-filters-file', rel_path]), 'trigger')
                finally:
                    temp_path.unlink(missing_ok=True)
            else:
                created = object_response(cli(cfg, cmd), 'trigger')
        trig_id = id_value(created, 'trigger')
        trig_plan['trigger_id'] = trig_id
        if not spec.enabled:
            cli(cfg, ['autopilot', 'trigger-update', autopilot_id, trig_id, '--enabled=false'])
    elif trig_plan['action'] == 'update':
        trig_id = trig_plan['trigger_id']
        flags = list(trig_plan['_update_flags'])
        if trig_plan['_needs_filters_file']:
            temp_path, rel_path = _write_event_filters_temp(spec.event_filters)
            try:
                cli(cfg, ['autopilot', 'trigger-update', autopilot_id, trig_id, *flags, '--event-filters-file', rel_path])
            finally:
                temp_path.unlink(missing_ok=True)
        else:
            cli(cfg, ['autopilot', 'trigger-update', autopilot_id, trig_id, *flags])


def apply_config(cfg: ProjectConfig) -> dict:
    lock_dir = ROOT / '.multica' / 'configure-project'
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_key = hashlib.sha256(f'{cfg.profile}:{cfg.workspace_id}:{cfg.project_id}'.encode('utf-8')).hexdigest()[:20]
    with (lock_dir / f'{lock_key}.lock').open('w', encoding='utf-8') as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ProjectConfigError('Another local configure_project --apply is running for this project') from error

        state = inspect_state(cfg)
        mutated = False
        for res in state['resources']:
            if res['action'] in ('create', 'update'):
                resp = object_response(cli(cfg, res['_command']), 'resource')
                res['resource_id'] = id_value(resp, 'resource')
                mutated = True

        for ap in state['autopilots']:
            if ap['action'] == 'create':
                created_ap = unwrap_autopilot(cli(cfg, ap['_create_cmd']))
                ap_id = id_value(created_ap, 'autopilot')
                ap['autopilot_id'] = ap_id
                if ap['_post_create_status']:
                    cli(cfg, ['autopilot', 'update', ap_id, '--status', ap['_post_create_status']])
                mutated = True
            elif ap['action'] == 'update':
                cli(cfg, ap['_update_cmd'])
                mutated = True
            ap_id = ap['autopilot_id']
            for trig in ap['triggers']:
                if trig['action'] in ('create', 'update'):
                    _apply_trigger(cfg, ap_id, trig)
                    mutated = True

        if mutated:
            post_state = inspect_state(cfg)
            remaining = _drift_items(post_state)
            if remaining:
                raise ProjectConfigError(
                    'Post-apply read-back verification failed; unresolved drift: ' + '; '.join(remaining)
                )
        summary = _public_plan(cfg, state, apply=True)
        summary['read_back'] = 'verified'
        return summary


def doctor_config(cfg: ProjectConfig) -> dict:
    state = inspect_state(cfg)
    drifts = _drift_items(state)
    if drifts:
        raise ProjectConfigError('Project configuration drift detected: ' + '; '.join(drifts))
    return redact_secrets({
        'status': 'ok',
        'workspace_id': cfg.workspace_id,
        'project_id': cfg.project_id,
        'profile': cfg.profile,
        'resources_verified': len(state['resources']),
        'autopilots_verified': len(state['autopilots']),
        'triggers_verified': sum(len(ap['triggers']) for ap in state['autopilots']),
    })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True, help='Path to project TOML configuration')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--plan', action='store_true', help='Preview project resource and autopilot actions without writes')
    mode.add_argument('--apply', action='store_true', help='Create or reconcile resources, autopilots, and triggers')
    mode.add_argument('--doctor', action='store_true', help='Verify live project resources, autopilots, and triggers read-only')
    options = parser.parse_args()

    cfg = load_config(options.config)
    if options.doctor:
        print(json.dumps(doctor_config(cfg), indent=2))
        return
    if options.apply:
        print(json.dumps(apply_config(cfg), indent=2))
        return
    state = inspect_state(cfg)
    print(json.dumps(_public_plan(cfg, state, apply=False), indent=2))
    print('Plan only; no project resources or autopilots modified.')


if __name__ == '__main__':
    try:
        main()
    except (ProjectConfigError, OSError, ValueError) as error:
        raise SystemExit(str(error))
