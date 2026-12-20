#!/usr/bin/env python3
"""Provision or verify Multica 0.13.0+ project resources and autopilots from TOML.

Supports read-only preview (`--plan`), idempotent create/in-place update with
post-write read-back (`--apply`), and fail-closed drift checks (`--doctor`).
Accepts standalone `project.local.toml` or a unified `setup.local.toml`.
Live webhook tokens and URLs are redacted and never echoed to stdout/stderr.
"""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib
import urllib.parse

sys.dont_write_bytecode = True

import _multica_cli as mcli

ROOT = Path(__file__).resolve().parents[1]
SPARSE_CHECKOUT_CLI_VERSION = (0, 15, 0)
CRON_FIELD_RE = re.compile(
    r'^(?:\*(?:/[1-9]\d*)?|[A-Za-z0-9]+(?:-[A-Za-z0-9]+)?(?:/[1-9]\d*)?)'
    r'(?:,(?:\*(?:/[1-9]\d*)?|[A-Za-z0-9]+(?:-[A-Za-z0-9]+)?(?:/[1-9]\d*)?))*$'
)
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
SETUP_TOP_TABLES = frozenset({'host', 'runtime_map', 'model_map', 'thinking_map', 'runtime_concurrency', 'native'})
SETUP_MULTICA_KEYS = frozenset({
    'runtime_id', 'squad_profiles', 'update_existing', 'prefix', 'squad_prefix',
    'public_to_workspace', 'preserve_existing_runtimes', 'max_concurrent_tasks',
})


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


def _require_token(raw, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip() or any(ch.isspace() or ord(ch) < 32 for ch in raw.strip()):
        raise ProjectConfigError(f'{field} must be a non-empty identifier without whitespace')
    return raw.strip()


def _require_str(raw, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip() or any(ord(ch) < 32 for ch in raw):
        raise ProjectConfigError(f'{field} must be a non-empty single-line string')
    return raw.strip()


def _optional_str(raw, field: str, allow_empty: bool = True) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str) or any(ord(ch) < 32 for ch in raw):
        raise ProjectConfigError(f'{field} must be a single-line string')
    if not allow_empty and not raw.strip():
        raise ProjectConfigError(f'{field} must not be empty when specified')
    return raw.strip() if not allow_empty else raw


def normalize_repo_url(raw: str) -> str:
    url = _require_token(raw, 'github_repo.url')
    scp = re.fullmatch(r'(?:[^@/\s]+@)?([A-Za-z0-9.-]+):([^\s]+)', url)
    if scp and '://' not in url:
        host, path = scp.group(1).casefold(), scp.group(2).strip('/')
    else:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme.casefold() not in ('https', 'http', 'ssh', 'git') or not parsed.hostname:
            raise ProjectConfigError(f'Invalid github_repo url: {url!r}')
        host = f'{parsed.hostname.casefold()}:{parsed.port}' if parsed.port else parsed.hostname.casefold()
        path = parsed.path.strip('/')
    if path.casefold().endswith('.git'):
        path = path[:-4].rstrip('/')
    parts = [seg for seg in path.split('/') if seg]
    if len(parts) < 2 or any(seg in ('.', '..') for seg in parts):
        raise ProjectConfigError(f'Invalid github_repo url (expected owner/repo path): {url!r}')
    return f'{host}/{"/".join(parts).casefold()}'


def validate_issue_title_template(raw) -> str | None:
    template = _optional_str(raw, 'issue_title_template')
    if template is None:
        return None
    cleaned = template.replace('{{date}}', '')
    if '{{' in cleaned or '}}' in cleaned:
        raise ProjectConfigError('issue_title_template only supports the {{date}} placeholder')
    return template


def validate_cron(raw) -> str:
    if not isinstance(raw, str) or any(ord(c) < 32 for c in raw):
        raise ProjectConfigError('schedule trigger cron must be a 5-field cron string')
    fields = raw.strip().split()
    if len(fields) != 5 or any(not CRON_FIELD_RE.fullmatch(field) for field in fields):
        raise ProjectConfigError(f'schedule trigger cron must be a valid 5-field cron expression: {raw!r}')
    return ' '.join(fields)


def _validate_scalar_value(val, field: str):
    if not isinstance(val, (str, int, float, bool)) or (isinstance(val, str) and any(ord(c) < 32 for c in val)):
        raise ProjectConfigError(f'{field} must be a JSON scalar')
    return val


def normalize_event_filters(raw, *, from_config: bool = False) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list) or (from_config and not raw):
        raise ProjectConfigError('webhook trigger event_filters must be a non-empty list when specified')
    out = []
    for idx, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ProjectConfigError(f'event_filters entry #{idx} must be a table')
        if from_config:
            unknown = set(item) - {'event', 'actions', 'conditions'}
            if unknown:
                raise ProjectConfigError(f'Unknown keys in event_filters entry #{idx}: {", ".join(sorted(unknown))}')
        event = _require_token(item.get('event'), f'event_filters[{idx}].event')
        entry = {'event': event}
        actions = item.get('actions')
        if actions is not None:
            if not isinstance(actions, list) or (from_config and not actions):
                raise ProjectConfigError(f'event_filters[{idx}].actions must be a non-empty list of strings')
            if actions:
                entry['actions'] = [
                    _require_token(a, f'event_filters[{idx}].actions') if from_config else str(a)
                    for a in actions
                ]
        conditions = item.get('conditions')
        if conditions is not None:
            if not isinstance(conditions, list) or (from_config and not conditions):
                raise ProjectConfigError(f'event_filters[{idx}].conditions must be a non-empty list')
            norm_conds = []
            for c_idx, cond in enumerate(conditions, start=1):
                if not isinstance(cond, dict):
                    raise ProjectConfigError(f'event_filters condition #{c_idx} must be a table')
                if from_config:
                    unknown_c = set(cond) - {'path', 'op', 'value', 'values', 'ignore_case'}
                    if unknown_c:
                        raise ProjectConfigError(f'Unknown keys in event_filters condition: {", ".join(sorted(unknown_c))}')
                    if 'value' in cond and 'values' in cond:
                        raise ProjectConfigError('condition cannot specify both value and values')
                c_out = {
                    'path': _require_str(cond.get('path'), 'condition.path') if from_config else str(cond.get('path', '')),
                    'op': _require_token(cond.get('op'), 'condition.op') if from_config else str(cond.get('op', '')),
                }
                if 'value' in cond:
                    if from_config:
                        c_out['value'] = _validate_scalar_value(cond['value'], 'condition.value')
                    elif cond['value'] is not None:
                        c_out['value'] = cond['value']
                if 'values' in cond:
                    vals = cond['values']
                    if from_config:
                        if not isinstance(vals, list) or not vals:
                            raise ProjectConfigError('condition.values must be a non-empty list of JSON scalars')
                        c_out['values'] = [_validate_scalar_value(v, 'condition.values') for v in vals]
                    elif vals:
                        if not isinstance(vals, list):
                            raise ProjectConfigError('condition.values must be a list')
                        c_out['values'] = list(vals)
                ignore_case = cond.get('ignore_case', False)
                if not isinstance(ignore_case, bool):
                    raise ProjectConfigError('condition.ignore_case must be a boolean')
                c_out['ignore_case'] = ignore_case
                norm_conds.append(c_out)
            if norm_conds:
                entry['conditions'] = norm_conds
        out.append(entry)
    return out


def _parse_sparse_paths(raw, field: str) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise ProjectConfigError(f'{field} must be an array of repository-relative directories')
    paths = {}
    for entry in raw:
        value = _require_str(entry, field)
        normalized = value.replace('\\', '/').rstrip('/')
        if value.startswith(('/', '\\')) or value[1:2] == ':' or any(
            part in ('', '.', '..', '.git') for part in normalized.split('/')
        ):
            raise ProjectConfigError(f'{field} contains an invalid repository-relative directory: {entry!r}')
        paths[normalized] = None
    return tuple(paths)


def _sparse_paths_option(paths: tuple[str, ...]) -> list[str]:
    buf = io.StringIO()
    csv.writer(buf, lineterminator='').writerow(paths)
    return ['--sparse-paths', buf.getvalue()]


def _parse_resource(raw, index: int) -> ResourceSpec:
    if not isinstance(raw, dict):
        raise ProjectConfigError(f'resources[{index}] must be a table')
    rtype = raw.get('type')
    if rtype == 'local_directory':
        unknown = set(raw) - {'type', 'local_path', 'daemon_id', 'execution_mode', 'label', 'ref_label'}
        if unknown:
            raise ProjectConfigError(f'Unknown or unsupported keys on local_directory resource: {", ".join(sorted(unknown))}')
        raw_path = raw.get('local_path')
        if not isinstance(raw_path, str) or raw_path != raw_path.strip() or not os.path.isabs(raw_path) or any(ord(c) < 32 for c in raw_path):
            raise ProjectConfigError(f'local_directory local_path must be an absolute path (got {raw_path!r})')
        daemon_id = _require_token(raw['daemon_id'], 'daemon_id') if raw.get('daemon_id') is not None else None
        execution_mode = raw.get('execution_mode', 'worktree')
        if execution_mode not in ('in_place', 'worktree'):
            raise ProjectConfigError(f'execution_mode must be "in_place" or "worktree" (got {execution_mode!r})')
        return ResourceSpec(
            type='local_directory',
            local_path=os.path.normpath(raw_path),
            daemon_id=daemon_id,
            execution_mode=execution_mode,
            label=_optional_str(raw.get('label'), 'resources.label'),
            ref_label=_optional_str(raw.get('ref_label'), 'resources.ref_label'),
        )
    if rtype == 'github_repo':
        unknown = set(raw) - {'type', 'url', 'ref', 'default_branch_hint', 'label', 'sparse_paths'}
        if unknown:
            raise ProjectConfigError(f'Unknown or unsupported keys on github_repo resource: {", ".join(sorted(unknown))}')
        url = _require_token(raw.get('url'), 'github_repo.url')
        ref = _optional_str(raw.get('ref'), 'github_repo.ref')
        if ref is not None and any(ch.isspace() for ch in ref):
            raise ProjectConfigError('github_repo.ref must not contain whitespace')
        hint = _optional_str(raw.get('default_branch_hint'), 'github_repo.default_branch_hint')
        if hint is not None and any(ch.isspace() for ch in hint):
            raise ProjectConfigError('github_repo.default_branch_hint must not contain whitespace')
        return ResourceSpec(
            type='github_repo',
            url=url,
            normalized_url=normalize_repo_url(url),
            ref=ref,
            default_branch_hint=hint,
            label=_optional_str(raw.get('label'), 'resources.label'),
            sparse_paths=_parse_sparse_paths(raw['sparse_paths'], 'github_repo.sparse_paths') if 'sparse_paths' in raw else None,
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
        cron = validate_cron(raw.get('cron'))
        timezone = _require_token(raw.get('timezone', 'UTC'), 'schedule.timezone')
        return TriggerSpec(kind='schedule', label=label, enabled=enabled, cron=cron, timezone=timezone)
    if kind == 'webhook':
        if 'cron' in raw or 'timezone' in raw:
            raise ProjectConfigError(f'webhook trigger on {ap_title!r} cannot specify cron or timezone')
        unknown = set(raw) - {'kind', 'label', 'enabled', 'event_filters'}
        if unknown:
            raise ProjectConfigError(f'Unknown keys on webhook trigger: {", ".join(sorted(unknown))}')
        event_filters = normalize_event_filters(raw['event_filters'], from_config=True) if 'event_filters' in raw else None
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
    title = _require_str(raw.get('title'), f'autopilots[{index}].title')
    mode = raw.get('mode')
    if mode not in ('create_issue', 'run_only'):
        raise ProjectConfigError(f'autopilot {title!r} mode must be "create_issue" or "run_only" (got {mode!r})')
    has_squad, has_agent = raw.get('squad') is not None, raw.get('agent') is not None
    if has_squad == has_agent:
        raise ProjectConfigError(f'autopilot {title!r} must specify exactly one of squad or agent')
    assignee_type = 'squad' if has_squad else 'agent'
    assignee_name = _require_str(raw[assignee_type], f'autopilot {title!r} {assignee_type}')
    if 'description' in raw and 'description_file' in raw:
        raise ProjectConfigError(f'autopilot {title!r} cannot specify both description and description_file')
    description = None
    if 'description' in raw:
        if not isinstance(raw['description'], str):
            raise ProjectConfigError(f'autopilot {title!r} description must be a string')
        description = raw['description']
    elif 'description_file' in raw:
        rel = _require_str(raw['description_file'], f'autopilot {title!r} description_file')
        desc_path = Path(rel).expanduser()
        if not desc_path.is_absolute():
            desc_path = config_dir / desc_path
        mcli.reject_symlinks(desc_path, label=f'description_file for {title!r}', error_cls=ProjectConfigError)
        if not desc_path.is_file():
            raise ProjectConfigError(f'Autopilot description_file not found for {title!r}: {desc_path}')
        description = desc_path.read_text(encoding='utf-8')
    issue_title_template = validate_issue_title_template(raw.get('issue_title_template'))
    if mode == 'run_only' and issue_title_template:
        raise ProjectConfigError(f'autopilot {title!r} cannot set issue_title_template when mode is "run_only"')
    status = raw.get('status', 'active')
    if status not in ('active', 'paused'):
        raise ProjectConfigError(f'autopilot {title!r} status must be "active" or "paused" (got {status!r})')
    subscribers = None
    if raw.get('subscribers') is not None:
        if not isinstance(raw['subscribers'], list):
            raise ProjectConfigError(f'autopilot {title!r} subscribers must be a list of strings')
        seen_subs, parsed_subs = set(), []
        for sub in raw['subscribers']:
            s_val = _require_str(sub, f'autopilot {title!r} subscriber')
            if s_val.casefold() in seen_subs:
                raise ProjectConfigError(f'Duplicate subscriber on autopilot {title!r}: {s_val!r}')
            seen_subs.add(s_val.casefold())
            parsed_subs.append(s_val)
        subscribers = tuple(parsed_subs)
    raw_triggers = raw.get('triggers', [])
    if not isinstance(raw_triggers, list):
        raise ProjectConfigError(f'autopilot {title!r} triggers must be a list of tables')
    triggers, seen_labels, unlabeled_kinds = [], set(), set()
    for t_idx, raw_trig in enumerate(raw_triggers, start=1):
        trig = _parse_trigger(raw_trig, title, t_idx)
        if trig.label is not None:
            if trig.label.casefold() in seen_labels:
                raise ProjectConfigError(f'Duplicate trigger label on autopilot {title!r}: {trig.label!r}')
            seen_labels.add(trig.label.casefold())
        else:
            if trig.kind in unlabeled_kinds:
                raise ProjectConfigError(f'Multiple unlabeled {trig.kind} triggers on autopilot {title!r}; set unique trigger labels')
            unlabeled_kinds.add(trig.kind)
        triggers.append(trig)
    return AutopilotSpec(
        title=title, mode=mode, assignee_type=assignee_type, assignee_name=assignee_name,
        description=description, issue_title_template=issue_title_template,
        status=status, subscribers=subscribers, triggers=tuple(triggers),
    )


def load_config(path: Path) -> ProjectConfig:
    try:
        data = tomllib.loads(path.read_text(encoding='utf-8'))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ProjectConfigError(f'Cannot parse TOML config {path}: {error}') from error
    unknown_top = set(data) - {'multica', 'resources', 'autopilots'} - SETUP_TOP_TABLES
    if unknown_top:
        raise ProjectConfigError(f'Unknown top-level table(s): {", ".join(sorted(unknown_top))}')
    multica = data.get('multica')
    if not isinstance(multica, dict):
        raise ProjectConfigError('[multica] table is required')
    unknown_multica = set(multica) - {'workspace_id', 'project_id', 'profile'} - SETUP_MULTICA_KEYS
    if unknown_multica:
        raise ProjectConfigError(f'Unknown [multica] keys: {", ".join(sorted(unknown_multica))}')
    profile = _require_token(multica['profile'], 'multica.profile') if multica.get('profile') is not None else None
    raw_ws = multica.get('workspace_id')
    workspace_id = _require_token(raw_ws, 'multica.workspace_id') if raw_ws is not None else ''
    project_id = _require_token(multica.get('project_id'), 'multica.project_id')

    raw_resources = data.get('resources', [])
    if not isinstance(raw_resources, list):
        raise ProjectConfigError('resources must be an array of tables ([[resources]])')
    resources = tuple(_parse_resource(item, idx) for idx, item in enumerate(raw_resources, start=1))
    seen_local, seen_repos = set(), set()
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
    autopilots, seen_titles = [], set()
    for idx, raw_ap in enumerate(raw_autopilots, start=1):
        ap = _parse_autopilot(raw_ap, config_dir, idx)
        if ap.title.casefold() in seen_titles:
            raise ProjectConfigError(f'Duplicate autopilot title in config: {ap.title!r}')
        seen_titles.add(ap.title.casefold())
        autopilots.append(ap)

    return ProjectConfig(workspace_id=workspace_id, project_id=project_id, profile=profile,
                         resources=resources, autopilots=tuple(autopilots))


def validate_no_placeholders(cfg: ProjectConfig) -> None:
    tokens = [cfg.workspace_id, cfg.project_id]
    for res in cfg.resources:
        tokens.extend(t for t in (res.local_path, res.daemon_id, res.url) if t)
    for ap in cfg.autopilots:
        tokens.extend(ap.subscribers or ())
    if any('REPLACE' in token for token in tokens):
        raise ProjectConfigError('Replace placeholder REPLACE-* values in the TOML configuration before running')


def is_read_only(command: list[str]) -> bool:
    return any(tuple(command[:len(prefix)]) == prefix for prefix in READ_ONLY_COMMANDS)


def cli(cfg: ProjectConfig, command: list[str], expect_json: bool = True):
    return mcli.run_cli(
        command,
        workspace_id=cfg.workspace_id,
        profile=cfg.profile,
        json_output=expect_json,
        read_only=is_read_only(command),
        cwd=ROOT,
        redact_json=True,
        error_cls=ProjectConfigError,
    )


def id_value(item: dict, kind: str = 'object') -> str:
    return mcli.id_value(item, kind, error_cls=ProjectConfigError)


def object_response(value, kind: str) -> dict:
    return mcli.object_response(value, kind, error_cls=ProjectConfigError)


def collection(value, kind: str) -> list[dict]:
    return mcli.collection(value, kind, error_cls=ProjectConfigError)


def unwrap_autopilot_with_triggers(value) -> tuple[dict, list[dict] | None]:
    if isinstance(value, dict) and isinstance(value.get('autopilot'), dict):
        triggers = value.get('triggers') if isinstance(value.get('triggers'), list) else None
        return object_response(value['autopilot'], 'autopilot'), triggers
    return object_response(value, 'autopilot'), None


def resolve_named_targets(items: list[dict], wanted_names: set[str], label: str, reject_archived: bool = False) -> dict[str, str]:
    matched = mcli.matching_objects(items, wanted_names, label, error_cls=ProjectConfigError)
    resolved = {}
    for name in wanted_names:
        key = name.casefold()
        if key not in matched:
            raise ProjectConfigError(f'{label} not found in workspace: {name}')
        target = matched[key]
        if reject_archived and (target.get('archived') or target.get('is_archived') or target.get('archived_at')):
            raise ProjectConfigError(f'Cannot assign autopilot to archived {label.lower()}: {target["name"]}')
        resolved[key] = id_value(target, label.lower())
    return resolved


def _subscribers_match(live_subscribers, expected: tuple[str, ...]) -> bool:
    live_list = live_subscribers if isinstance(live_subscribers, list) else []
    if len(live_list) != len(expected):
        return False
    remaining = list(live_list)
    for wanted in expected:
        wf = wanted.casefold()
        idx = next((
            i for i, e in enumerate(remaining)
            if (isinstance(e, str) and e.casefold() == wf)
            or (isinstance(e, dict) and wf in {str(e[k]).casefold() for k in ('user_id', 'id', 'member_id', 'name') if e.get(k)})
        ), None)
        if idx is None:
            return False
        remaining.pop(idx)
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


def _plan_resources(cfg: ProjectConfig, live_resources: list[dict], resolved_daemon_id: str | None, supports_sparse_paths: bool) -> list[dict]:
    effective_local, plans = set(), []
    for spec in cfg.resources:
        if spec.type == 'local_directory':
            daemon_id = spec.daemon_id or resolved_daemon_id
            if not daemon_id:
                raise ProjectConfigError('Cannot resolve daemon_id for local_directory resource')
            dedup_key = (daemon_id, spec.local_path)
            if dedup_key in effective_local:
                raise ProjectConfigError(f'Duplicate local_directory resource after resolving daemon_id: {spec.local_path} ({daemon_id})')
            effective_local.add(dedup_key)
            matches = [
                item for item in live_resources
                if item.get('resource_type') == 'local_directory'
                and isinstance(item.get('resource_ref'), dict)
                and str(item['resource_ref'].get('daemon_id') or '') == daemon_id
                and str(item['resource_ref'].get('local_path') or '').strip()
                and os.path.normpath(str(item['resource_ref']['local_path']).strip()) == spec.local_path
            ]
            if len(matches) > 1:
                raise ProjectConfigError(f'Ambiguous duplicate local_directory resources on server for {spec.local_path} ({daemon_id})')
            if not matches:
                cmd = ['project', 'resource', 'add', cfg.project_id, '--type', 'local_directory',
                       '--local-path', spec.local_path, '--daemon-id', daemon_id, '--execution-mode', spec.execution_mode]
                if spec.label:
                    cmd += ['--label', spec.label]
                if spec.ref_label:
                    cmd += ['--ref-label', spec.ref_label]
                plans.append({'type': 'local_directory', 'target': spec.local_path, 'daemon_id': daemon_id,
                              'execution_mode': spec.execution_mode, 'action': 'create', 'resource_id': None,
                              'changes': ['create'], '_command': cmd})
            else:
                existing = matches[0]
                res_id, ref = id_value(existing, 'resource'), existing['resource_ref']
                live_mode = str(ref.get('execution_mode') or 'in_place')
                flags, changes = [], []
                if live_mode != spec.execution_mode:
                    flags += ['--execution-mode', spec.execution_mode]
                    changes.append(f'execution_mode:{live_mode}->{spec.execution_mode}')
                if spec.label is not None and str(existing.get('label') or '') != spec.label:
                    flags += ['--clear-label'] if spec.label == '' else ['--label', spec.label]
                    changes.append('label')
                if spec.ref_label is not None and str(ref.get('label') or '') != spec.ref_label:
                    flags += ['--ref-label', spec.ref_label]
                    changes.append('ref_label')
                plans.append({'type': 'local_directory', 'target': spec.local_path, 'daemon_id': daemon_id,
                              'execution_mode': spec.execution_mode, 'action': 'update' if flags else 'noop',
                              'resource_id': res_id, 'changes': changes,
                              '_command': ['project', 'resource', 'update', cfg.project_id, res_id, *flags] if flags else None})
        else:
            sparse_cfg = {'sparse_paths': list(spec.sparse_paths)} if spec.sparse_paths is not None else {}
            matches = [
                item for item in live_resources
                if item.get('resource_type') == 'github_repo'
                and isinstance(item.get('resource_ref'), dict)
                and str(item['resource_ref'].get('url') or '').strip()
                and normalize_repo_url(str(item['resource_ref']['url']).strip()) == spec.normalized_url
            ]
            if len(matches) > 1:
                raise ProjectConfigError(f'Ambiguous duplicate github_repo resources on server for {spec.url}')
            if not matches:
                cmd = ['project', 'resource', 'add', cfg.project_id, '--type', 'github_repo', '--url', spec.url]
                if spec.ref:
                    cmd += ['--ref', spec.ref]
                if spec.default_branch_hint:
                    cmd += ['--default-branch-hint', spec.default_branch_hint]
                if spec.label:
                    cmd += ['--label', spec.label]
                if spec.sparse_paths:
                    cmd += _sparse_paths_option(spec.sparse_paths)
                plans.append({'type': 'github_repo', 'target': spec.url, **sparse_cfg, 'action': 'create',
                              'resource_id': None, 'changes': ['create'], '_command': cmd})
            else:
                existing = matches[0]
                res_id, ref = id_value(existing, 'resource'), existing['resource_ref']
                flags, changes = [], []
                if spec.ref is not None and str(ref.get('ref') or '') != spec.ref:
                    flags += ['--ref', spec.ref]
                    changes.append('ref')
                if spec.default_branch_hint is not None and str(ref.get('default_branch_hint') or '') != spec.default_branch_hint:
                    flags += ['--default-branch-hint', spec.default_branch_hint]
                    changes.append('default_branch_hint')
                if flags and not supports_sparse_paths and ref.get('sparse_paths'):
                    raise ProjectConfigError('Multica CLI 0.15.0 or newer is required to preserve existing sparse_paths when changing the repository ref')
                if spec.sparse_paths is not None:
                    live_paths = ref.get('sparse_paths')
                    current = _parse_sparse_paths([] if live_paths is None else live_paths, 'resource_ref.sparse_paths')
                    if set(current) != set(spec.sparse_paths):
                        flags += _sparse_paths_option(spec.sparse_paths) if spec.sparse_paths else ['--clear-sparse-paths']
                        changes.append('sparse_paths')
                if spec.label is not None and str(existing.get('label') or '') != spec.label:
                    flags += ['--clear-label'] if spec.label == '' else ['--label', spec.label]
                    changes.append('label')
                plans.append({'type': 'github_repo', 'target': spec.url, **sparse_cfg,
                              'action': 'update' if flags else 'noop', 'resource_id': res_id, 'changes': changes,
                              '_command': ['project', 'resource', 'update', cfg.project_id, res_id, *flags] if flags else None})
    return plans


def _match_live_trigger(spec: TriggerSpec, live_triggers: list[dict]) -> dict | None:
    if spec.label is not None:
        wanted = spec.label.casefold()
        matches = [lt for lt in live_triggers if lt.get('kind') == spec.kind and str(lt.get('label') or '').casefold() == wanted]
        if len(matches) > 1:
            raise ProjectConfigError(f'Ambiguous duplicate trigger label on server: {spec.label!r}')
        return matches[0] if matches else None
    unlabeled = [lt for lt in live_triggers if lt.get('kind') == spec.kind and not str(lt.get('label') or '').strip()]
    if len(unlabeled) > 1:
        raise ProjectConfigError(f'Ambiguous unlabeled {spec.kind} triggers on server; assign explicit trigger labels')
    return unlabeled[0] if unlabeled else None


def _plan_triggers(triggers: tuple[TriggerSpec, ...], live_triggers: list[dict]) -> list[dict]:
    planned = []
    for spec in triggers:
        existing = _match_live_trigger(spec, live_triggers)
        if existing is None:
            planned.append({'kind': spec.kind, 'label': spec.label, 'enabled': spec.enabled,
                            'action': 'create', 'trigger_id': None, 'changes': ['create'], '_spec': spec})
            continue
        trig_id = id_value(existing, 'trigger')
        flags, changes, needs_filters_file = [], [], False
        live_enabled = existing.get('enabled', True)
        if not isinstance(live_enabled, bool):
            raise ProjectConfigError('Unexpected non-boolean trigger enabled field in CLI response')
        if live_enabled != spec.enabled:
            flags.append(f'--enabled={"true" if spec.enabled else "false"}')
            changes.append(f'enabled:{live_enabled}->{spec.enabled}')
        if spec.label is not None and str(existing.get('label') or '') != spec.label:
            flags += ['--label', spec.label]
            changes.append('label')
        if spec.kind == 'schedule':
            live_cron = ' '.join(str(existing.get('cron_expression') or existing.get('cron') or '').split())
            if live_cron != spec.cron:
                flags += ['--cron', spec.cron]
                changes.append(f'cron:{live_cron}->{spec.cron}')
            live_tz = str(existing.get('timezone') or 'UTC')
            if live_tz != spec.timezone:
                flags += ['--timezone', spec.timezone]
                changes.append(f'timezone:{live_tz}->{spec.timezone}')
        else:
            if normalize_event_filters(existing.get('event_filters')) != normalize_event_filters(spec.event_filters):
                if spec.event_filters is None:
                    flags.append('--clear-event-filters')
                    changes.append('clear_event_filters')
                else:
                    needs_filters_file = True
                    changes.append('event_filters')
        planned.append({'kind': spec.kind, 'label': spec.label, 'enabled': spec.enabled,
                        'action': 'update' if (flags or needs_filters_file) else 'noop',
                        'trigger_id': trig_id, 'changes': changes, '_spec': spec,
                        '_update_flags': flags, '_needs_filters_file': needs_filters_file})
    return planned


def _plan_autopilots(cfg: ProjectConfig, live_autopilots: list[dict], squad_ids: dict[str, str], agent_ids: dict[str, str]) -> list[dict]:
    if any(not isinstance(item.get('title'), str) or not item.get('title') for item in live_autopilots):
        raise ProjectConfigError('Autopilot list contains an item without a title; cannot verify collisions')
    plans = []
    for spec in cfg.autopilots:
        assignee_id = squad_ids[spec.assignee_name.casefold()] if spec.assignee_type == 'squad' else agent_ids[spec.assignee_name.casefold()]
        assignee_flags = ['--squad-id', assignee_id] if spec.assignee_type == 'squad' else ['--agent', assignee_id]
        matches = [
            item for item in live_autopilots
            if str(item.get('project_id') or '') == cfg.project_id and item['title'].casefold() == spec.title.casefold()
        ]
        if len(matches) > 1:
            raise ProjectConfigError(f'Ambiguous duplicate autopilot title in project: {spec.title!r}')
        if not matches:
            cmd = ['autopilot', 'create', '--title', spec.title, '--mode', spec.mode, '--project', cfg.project_id, *assignee_flags]
            if spec.description is not None:
                cmd += ['--description', spec.description]
            if spec.issue_title_template is not None:
                cmd += ['--issue-title-template', spec.issue_title_template]
            for sub in spec.subscribers or ():
                cmd += ['--subscriber', sub]
            plans.append({
                'title': spec.title, 'mode': spec.mode, 'assignee_type': spec.assignee_type, 'assignee_id': assignee_id,
                'status': spec.status, 'action': 'create', 'autopilot_id': None, 'changes': ['create'],
                'triggers': _plan_triggers(spec.triggers, []), '_create_cmd': cmd,
                '_post_create_status': spec.status if spec.status != 'active' else None,
            })
            continue

        ap_id = id_value(matches[0], 'autopilot')
        detail, embedded_triggers = unwrap_autopilot_with_triggers(cli(cfg, ['autopilot', 'get', ap_id]))
        if id_value(detail, 'autopilot') != ap_id or str(detail.get('project_id') or '') != cfg.project_id:
            raise ProjectConfigError(f'Cannot confirm identity/project of autopilot {spec.title!r}')
        live_triggers = embedded_triggers if embedded_triggers is not None else collection(cli(cfg, ['autopilot', 'trigger-list', ap_id]), 'triggers')

        flags, changes = [], []
        if detail.get('title') != spec.title:
            flags += ['--title', spec.title]
            changes.append('title')
        live_mode = detail.get('execution_mode') or detail.get('mode')
        if live_mode != spec.mode:
            flags += ['--mode', spec.mode]
            changes.append(f'mode:{live_mode}->{spec.mode}')
        if detail.get('assignee_type') != spec.assignee_type or str(detail.get('assignee_id') or '') != assignee_id:
            flags += assignee_flags
            changes.append('assignee')
        live_status = str(detail.get('status') or 'active')
        if live_status != spec.status:
            flags += ['--status', spec.status]
            changes.append(f'status:{live_status}->{spec.status}')
        if spec.description is not None and not mcli.descriptions_equal(detail.get('description') or '', spec.description):
            flags += ['--description', spec.description]
            changes.append('description')
        if spec.issue_title_template is not None and str(detail.get('issue_title_template') or '') != spec.issue_title_template:
            flags += ['--issue-title-template', spec.issue_title_template]
            changes.append('issue_title_template')
        if spec.subscribers is not None and not _subscribers_match(detail.get('subscribers'), spec.subscribers):
            flags += ['--clear-subscribers'] if not spec.subscribers else [x for sub in spec.subscribers for x in ('--subscriber', sub)]
            changes.append('subscribers')
        plans.append({
            'title': spec.title, 'mode': spec.mode, 'assignee_type': spec.assignee_type, 'assignee_id': assignee_id,
            'status': spec.status, 'action': 'update' if flags else 'noop', 'autopilot_id': ap_id, 'changes': changes,
            'triggers': _plan_triggers(spec.triggers, live_triggers),
            '_update_cmd': ['autopilot', 'update', ap_id, *flags] if flags else None,
        })
    return plans


def _resolve_workspace(cfg: ProjectConfig) -> ProjectConfig:
    if cfg.workspace_id:
        return cfg
    discovered = mcli.discover_workspace_id(cfg.profile, cwd=ROOT)
    if not discovered:
        raise ProjectConfigError('multica.workspace_id not set and could not be discovered from `multica config show`')
    return ProjectConfig(
        workspace_id=discovered, project_id=cfg.project_id, profile=cfg.profile,
        resources=cfg.resources, autopilots=cfg.autopilots,
    )


def inspect_state(cfg: ProjectConfig) -> dict:
    validate_no_placeholders(cfg)
    cfg = _resolve_workspace(cfg)
    supports_sparse_paths = mcli.check_cli_version(mcli.MIN_CLI_VERSION, error_cls=ProjectConfigError) >= SPARSE_CHECKOUT_CLI_VERSION
    if not supports_sparse_paths and any(spec.sparse_paths is not None for spec in cfg.resources):
        raise ProjectConfigError('Multica CLI 0.15.0 or newer is required for github_repo.sparse_paths')
    proj = object_response(cli(cfg, ['project', 'get', cfg.project_id]), 'project')
    if id_value(proj, 'project') != cfg.project_id or (proj.get('workspace_id') is not None and str(proj.get('workspace_id')) != cfg.workspace_id):
        raise ProjectConfigError('Project does not belong to the selected workspace')

    resolved_daemon_id = None
    if any(r.type == 'local_directory' and r.daemon_id is None for r in cfg.resources):
        daemon_resp = cli(cfg, ['daemon', 'status'])
        if not isinstance(daemon_resp, dict) or not str(daemon_resp.get('daemon_id') or '').strip():
            raise ProjectConfigError('Cannot resolve daemon_id from multica daemon status; set daemon_id explicitly in [[resources]]')
        resolved_daemon_id = str(daemon_resp['daemon_id']).strip()

    resource_plans = []
    if cfg.resources:
        live_resources = collection(cli(cfg, ['project', 'resource', 'list', cfg.project_id]), 'resources')
        resource_plans = _plan_resources(cfg, live_resources, resolved_daemon_id, supports_sparse_paths)

    autopilot_plans = []
    if cfg.autopilots:
        wanted_squads = {ap.assignee_name for ap in cfg.autopilots if ap.assignee_type == 'squad'}
        wanted_agents = {ap.assignee_name for ap in cfg.autopilots if ap.assignee_type == 'agent'}
        squad_ids = resolve_named_targets(collection(cli(cfg, ['squad', 'list']), 'squads'), wanted_squads, 'Squad') if wanted_squads else {}
        agent_ids = resolve_named_targets(collection(cli(cfg, ['agent', 'list', '--include-archived']), 'agents'), wanted_agents, 'Agent', reject_archived=True) if wanted_agents else {}
        live_autopilots = collection(cli(cfg, ['autopilot', 'list']), 'autopilots')
        autopilot_plans = _plan_autopilots(cfg, live_autopilots, squad_ids, agent_ids)

    return {'cfg': cfg, 'resources': resource_plans, 'autopilots': autopilot_plans}


def _public_plan(cfg: ProjectConfig, state: dict, apply: bool) -> dict:
    return mcli.redact_secrets({
        'workspace_id': state['cfg'].workspace_id,
        'project_id': cfg.project_id,
        'profile': cfg.profile,
        'apply': apply,
        'resources': [{k: v for k, v in item.items() if not k.startswith('_')} for item in state['resources']],
        'autopilots': [
            {**{k: v for k, v in ap.items() if not k.startswith('_')},
             'triggers': [{k: v for k, v in t.items() if not k.startswith('_')} for t in ap['triggers']]}
            for ap in state['autopilots']
        ],
    })


def _drift_items(state: dict) -> list[str]:
    drifts = [f"resource {r['type']}:{r['target']} ({','.join(r['changes'])})" for r in state['resources'] if r['action'] != 'noop']
    for ap in state['autopilots']:
        if ap['action'] != 'noop':
            drifts.append(f"autopilot {ap['title']!r} ({','.join(ap['changes'])})")
        for trig in ap['triggers']:
            if trig['action'] != 'noop':
                drifts.append(f"trigger {ap['title']!r}/{trig['label'] or trig['kind']} ({','.join(trig['changes'])})")
    return drifts


def _apply_trigger(cfg: ProjectConfig, autopilot_id: str, trig_plan: dict) -> None:
    spec: TriggerSpec = trig_plan['_spec']
    if trig_plan['action'] == 'create':
        cmd = ['autopilot', 'trigger-add', autopilot_id, '--kind', spec.kind]
        if spec.label is not None:
            cmd += ['--label', spec.label]
        if spec.kind == 'schedule':
            created = object_response(cli(cfg, [*cmd, '--cron', spec.cron, '--timezone', spec.timezone]), 'trigger')
        elif spec.event_filters is not None:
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
        trig_id, flags = trig_plan['trigger_id'], list(trig_plan['_update_flags'])
        if trig_plan['_needs_filters_file']:
            temp_path, rel_path = _write_event_filters_temp(spec.event_filters)
            try:
                cli(cfg, ['autopilot', 'trigger-update', autopilot_id, trig_id, *flags, '--event-filters-file', rel_path])
            finally:
                temp_path.unlink(missing_ok=True)
        else:
            cli(cfg, ['autopilot', 'trigger-update', autopilot_id, trig_id, *flags])


def apply_config(cfg: ProjectConfig) -> dict:
    validate_no_placeholders(cfg)
    cfg = _resolve_workspace(cfg)
    lock_key = hashlib.sha256(f'{cfg.profile}:{cfg.workspace_id}:{cfg.project_id}'.encode('utf-8')).hexdigest()[:20]
    with mcli.file_lock(
        ROOT / '.multica' / 'configure-project' / f'{lock_key}.lock',
        'Another local configure_project --apply is running for this project',
        error_cls=ProjectConfigError,
    ):
        state = inspect_state(cfg)
        mutated = False
        for res in state['resources']:
            if res['action'] in ('create', 'update'):
                res['resource_id'] = id_value(object_response(cli(cfg, res['_command']), 'resource'), 'resource')
                mutated = True
        for ap in state['autopilots']:
            if ap['action'] == 'create':
                created_ap, _ = unwrap_autopilot_with_triggers(cli(cfg, ap['_create_cmd']))
                ap_id = id_value(created_ap, 'autopilot')
                ap['autopilot_id'] = ap_id
                if ap['_post_create_status']:
                    cli(cfg, ['autopilot', 'update', ap_id, '--status', ap['_post_create_status']])
                mutated = True
            elif ap['action'] == 'update':
                cli(cfg, ap['_update_cmd'])
                mutated = True
            for trig in ap['triggers']:
                if trig['action'] in ('create', 'update'):
                    _apply_trigger(cfg, ap['autopilot_id'], trig)
                    mutated = True
        if mutated:
            remaining = _drift_items(inspect_state(cfg))
            if remaining:
                raise ProjectConfigError('Post-apply read-back verification failed; unresolved drift: ' + '; '.join(remaining))
        summary = _public_plan(cfg, state, apply=True)
        summary['read_back'] = 'verified'
        return summary


def doctor_config(cfg: ProjectConfig) -> dict:
    state = inspect_state(cfg)
    drifts = _drift_items(state)
    if drifts:
        raise ProjectConfigError('Project configuration drift detected: ' + '; '.join(drifts))
    return mcli.redact_secrets({
        'status': 'ok',
        'workspace_id': state['cfg'].workspace_id,
        'project_id': cfg.project_id,
        'profile': cfg.profile,
        'resources_verified': len(state['resources']),
        'autopilots_verified': len(state['autopilots']),
        'triggers_verified': sum(len(ap['triggers']) for ap in state['autopilots']),
    })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True, help='Path to project (or unified setup) TOML configuration')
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
