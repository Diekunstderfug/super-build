#!/usr/bin/env python3
"""Preview or install this kit using an already authenticated Multica CLI.

Select one or all squad workflows while keeping specialists reusable. Existing
agents and skills can be reused after compatibility checks, or explicitly
updated in place. Failed writes are not automatically rolled back; inspect
partial objects before retrying.
"""
import argparse
import copy
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import prepare

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'build' / 'multica'
from catalog import SPECS
SKILLS = prepare.SKILLS

READ_ONLY_COMMANDS = (
    ('runtime', 'list'),
    ('skill', 'list'),
    ('skill', 'get'),
    ('agent', 'list'),
    ('agent', 'get'),
    ('agent', 'skills', 'list'),
    ('squad', 'list'),
    ('squad', 'get'),
    ('squad', 'member', 'list'),
)
READ_RETRY_DELAYS = (0.25, 0.75)
THINKING_LEVEL_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,63}$')
MAX_CONCURRENT_TASKS_RANGE = (1, 50)


class InstallError(Exception):
    pass


def is_read_only(command):
    return any(tuple(command[:len(prefix)]) == prefix for prefix in READ_ONLY_COMMANDS)


def cli(args, command, json_output=True):
    cmd = ['multica']
    if args.profile:
        cmd += ['--profile', args.profile]
    cmd += ['--workspace-id', args.workspace_id] + command
    if json_output:
        cmd += ['--output', 'json']
    label = ' '.join(command[:3] if command[:2] == ['skill', 'files'] else command[:2])
    attempts = 1 + len(READ_RETRY_DELAYS) if is_read_only(command) else 1
    for attempt in range(attempts):
        try:
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as error:
            if attempt + 1 < attempts:
                time.sleep(READ_RETRY_DELAYS[attempt])
                continue
            raise InstallError(f"Cannot run Multica CLI for {label}: {type(error).__name__}") from error
        if result.returncode:
            if attempt + 1 < attempts:
                time.sleep(READ_RETRY_DELAYS[attempt])
                continue
            # CLI errors can contain account details or provider secrets. Do not print them.
            raise InstallError(f"Multica command {label} failed (exit {result.returncode}); inspect it separately with the CLI if needed")
        if not json_output:
            return result.stdout
        try:
            return json.loads(result.stdout)
        except ValueError as error:
            raise InstallError(f"Unexpected non-JSON response from {label}") from error


def object_response(value, kind):
    if isinstance(value, dict):
        if isinstance(value.get('id'), (str, int)) and str(value['id']):
            return value
        for key in (kind, 'data', 'result'):
            if key in value:
                try:
                    return object_response(value[key], kind)
                except InstallError:
                    pass
    raise InstallError(f'Unrecognized {kind} response: missing object ID')


def collection(value, kind):
    if isinstance(value, list) and all(isinstance(item, dict) for item in value):
        return value
    if isinstance(value, dict):
        # Refuse paginated or ambiguous responses rather than assuming absence.
        if value.get('next_cursor') or value.get('nextCursor') or value.get('has_more') or value.get('hasMore'):
            raise InstallError(f'Cannot safely inspect paginated {kind} list')
        matches = [value[k] for k in (kind, 'items', 'data', 'results') if k in value]
        if len(matches) == 1:
            return collection(matches[0], kind)
    raise InstallError(f'Unrecognized {kind} list response; cannot verify workspace state')


def named(items, label):
    if any(not isinstance(item.get('name'), str) or not item.get('name') for item in items):
        raise InstallError(f'{label} list contains an item without a name; cannot check collisions')
    return {item['name'].casefold() for item in items}


def matching_objects(items, wanted, label):
    """Index only planned names, refusing ambiguous case-insensitive matches."""
    named(items, label)
    wanted = {name.casefold() for name in wanted}
    matches = {}
    for item in items:
        key = item['name'].casefold()
        if key not in wanted:
            continue
        if key in matches:
            raise InstallError(f'Ambiguous existing {label.lower()} name: {item["name"]}')
        matches[key] = item
    return matches


def id_value(item):
    value = item.get('id')
    if not isinstance(value, (str, int)) or not str(value):
        raise InstallError('Expected a nonempty object ID in CLI response')
    return str(value)


def prepare_bundle():
    # Rebuild from current checked sources, so stale prompts or unvalidated skills cannot be installed.
    prepare.prepare(ROOT)
    manifest = json.loads((BUNDLE / 'bundle.json').read_text(encoding='utf-8'))
    return manifest


def parse_runtime_map(raw):
    """Parse runtime overrides from either a role->id dict or CLI ROLE=ID list."""
    if raw is None:
        return {}
    if isinstance(raw, dict):
        result = {}
        for role, runtime_id in raw.items():
            if role not in SPECS:
                raise InstallError(f'Unknown role in runtime_map: {role}')
            if not isinstance(runtime_id, str) or not runtime_id.strip():
                raise InstallError(f'Runtime ID for role {role} must be a nonempty string')
            result[role] = runtime_id.strip()
        return result
    if isinstance(raw, list):
        result = {}
        for entry in raw:
            if not isinstance(entry, str) or '=' not in entry:
                raise InstallError(f'Invalid --runtime-map entry (expected ROLE=RUNTIME_ID): {entry}')
            role, runtime_id = entry.split('=', 1)
            role, runtime_id = role.strip(), runtime_id.strip()
            if role not in SPECS:
                raise InstallError(f'Unknown role in --runtime-map: {role}')
            if not runtime_id:
                raise InstallError(f'Empty runtime ID in --runtime-map for {role}')
            if role in result:
                raise InstallError(f'Duplicate role in --runtime-map: {role}')
            result[role] = runtime_id
        return result
    raise InstallError('Unsupported runtime_map format')


def parse_model_map(raw):
    """Parse per-role model overrides from either a role->model dict or CLI ROLE=MODEL list."""
    if raw is None:
        return {}
    if isinstance(raw, dict):
        result = {}
        for role, model in raw.items():
            if role not in SPECS:
                raise InstallError(f'Unknown role in model_map: {role}')
            if not isinstance(model, str) or not model.strip() or any(ch.isspace() or ord(ch) < 32 for ch in model.strip()):
                raise InstallError(f'Model for role {role} must be a nonempty identifier without whitespace')
            result[role] = model.strip()
        return result
    if isinstance(raw, list):
        result = {}
        for entry in raw:
            if not isinstance(entry, str) or '=' not in entry:
                raise InstallError(f'Invalid --model-map entry (expected ROLE=MODEL): {entry}')
            role, model = entry.split('=', 1)
            role, model = role.strip(), model.strip()
            if role not in SPECS:
                raise InstallError(f'Unknown role in --model-map: {role}')
            if not model or any(ch.isspace() or ord(ch) < 32 for ch in model):
                raise InstallError(f'Invalid or empty model in --model-map for {role}')
            if role in result:
                raise InstallError(f'Duplicate role in --model-map: {role}')
            result[role] = model
        return result
    raise InstallError('Unsupported model_map format')


def parse_thinking_map(raw):
    """Parse per-role thinking-level overrides from a role->level dict or CLI ROLE=LEVEL list."""
    if raw is None:
        return {}
    if isinstance(raw, dict):
        result = {}
        for role, level in raw.items():
            if role not in SPECS:
                raise InstallError(f'Unknown role in thinking_map: {role}')
            if not isinstance(level, str) or not THINKING_LEVEL_RE.fullmatch(level.strip()):
                raise InstallError(
                    f'Invalid thinking level for role {role}: expected lowercase runtime identifier (e.g. low|medium|high|xhigh|max)'
                )
            result[role] = level.strip()
        return result
    if isinstance(raw, list):
        result = {}
        for entry in raw:
            if not isinstance(entry, str) or '=' not in entry:
                raise InstallError(f'Invalid --thinking-map entry (expected ROLE=LEVEL): {entry}')
            role, level = entry.split('=', 1)
            role, level = role.strip(), level.strip()
            if role not in SPECS:
                raise InstallError(f'Unknown role in --thinking-map: {role}')
            if not THINKING_LEVEL_RE.fullmatch(level):
                raise InstallError(
                    f'Invalid thinking level in --thinking-map for {role}: {level!r} (expected lowercase runtime identifier such as low|medium|high|xhigh|max)'
                )
            if role in result:
                raise InstallError(f'Duplicate role in --thinking-map: {role}')
            result[role] = level
        return result
    raise InstallError('Unsupported thinking_map format')


def parse_max_concurrent_tasks(raw):
    """Validate optional agent max_concurrent_tasks (integer 1..50 per Multica 0.13.0)."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        raise InstallError('max_concurrent_tasks must be an integer between 1 and 50')
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str) and re.fullmatch(r'-?\d+', raw.strip()):
        value = int(raw.strip())
    else:
        raise InstallError('max_concurrent_tasks must be an integer between 1 and 50')
    lo, hi = MAX_CONCURRENT_TASKS_RANGE
    if not (lo <= value <= hi):
        raise InstallError(f'max_concurrent_tasks must be between {lo} and {hi} (got {value})')
    return value


def _parse_runtime_limit(raw, label):
    lo, hi = MAX_CONCURRENT_TASKS_RANGE
    if isinstance(raw, bool):
        raise InstallError(f'Runtime concurrency limit for {label} must be "none" or an integer between {lo} and {hi}')
    if isinstance(raw, int):
        if not (lo <= raw <= hi):
            raise InstallError(f'Runtime concurrency limit for {label} must be "none" or an integer between {lo} and {hi} (got {raw})')
        return raw
    if isinstance(raw, str):
        token = raw.strip()
        if token.casefold() == 'none':
            return 'none'
        if re.fullmatch(r'-?\d+', token):
            value = int(token)
            if lo <= value <= hi:
                return value
    raise InstallError(f'Runtime concurrency limit for {label} must be "none" or an integer between {lo} and {hi}')


def parse_runtime_concurrency(raw):
    """Parse runtime concurrency caps from a runtime_id->limit dict or CLI RUNTIME_ID=LIMIT|none list."""
    if raw is None:
        return {}
    if isinstance(raw, dict):
        result = {}
        for runtime_id, limit in raw.items():
            if not isinstance(runtime_id, str) or not runtime_id.strip():
                raise InstallError('Runtime ID in runtime_concurrency must be a nonempty string')
            key = runtime_id.strip()
            if key in result:
                raise InstallError(f'Duplicate runtime ID in runtime_concurrency: {key}')
            result[key] = _parse_runtime_limit(limit, key)
        return result
    if isinstance(raw, list):
        result = {}
        for entry in raw:
            if not isinstance(entry, str) or '=' not in entry:
                raise InstallError(f'Invalid --runtime-concurrency entry (expected RUNTIME_ID=LIMIT|none): {entry}')
            runtime_id, limit = entry.split('=', 1)
            runtime_id = runtime_id.strip()
            if not runtime_id:
                raise InstallError('Empty runtime ID in --runtime-concurrency')
            if runtime_id in result:
                raise InstallError(f'Duplicate runtime ID in --runtime-concurrency: {runtime_id}')
            result[runtime_id] = _parse_runtime_limit(limit, runtime_id)
        return result
    raise InstallError('Unsupported runtime_concurrency format')


def check_cli_version(args):
    try:
        version = subprocess.run(['multica', 'version'], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise InstallError('Cannot run multica version') from error
    match = re.search(r'\bmultica\s+(\d+)\.(\d+)\.(\d+)', version.stdout)
    if version.returncode or not match or tuple(map(int, match.groups())) < (0, 7, 1):
        raise InstallError('Multica CLI 0.7.1 or newer is required')
    cli_version = tuple(map(int, match.groups()))
    v13_flags = []
    if getattr(args, 'public_to_workspace', False):
        v13_flags.append('--public-to-workspace')
    if getattr(args, 'model_map', None):
        v13_flags.append('--model-map')
    if getattr(args, 'thinking_map', None):
        v13_flags.append('--thinking-map')
    if getattr(args, 'max_concurrent_tasks', None) is not None:
        v13_flags.append('--max-concurrent-tasks')
    if getattr(args, 'runtime_concurrency', None):
        v13_flags.append('--runtime-concurrency')
    if v13_flags and cli_version < (0, 13, 0):
        raise InstallError(f'{", ".join(v13_flags)} requires Multica CLI 0.13.0 or newer')
    return cli_version


def resolve_runtimes(args, existing_agents, valid_runtime_ids):
    """Validate default/override runtimes and optionally preserve live agent runtimes."""
    overrides = parse_runtime_map(getattr(args, 'runtime_map', None))
    if args.runtime_id.strip() not in valid_runtime_ids or any(rt not in valid_runtime_ids for rt in overrides.values()):
        raise InstallError('Runtime ID not found in the selected workspace')
    if getattr(args, 'preserve_existing_runtimes', False):
        for stem, (label, _, _) in SPECS.items():
            if stem in overrides:
                continue
            item = existing_agents.get(label.casefold())
            if item is None:
                continue
            existing_rt = item.get('runtime_id')
            if existing_rt is None:
                fetched = object_response(cli(args, ['agent', 'get', id_value(item)]), 'agent')
                existing_rt = fetched.get('runtime_id')
            existing_rt = str(existing_rt or '').strip()
            if not existing_rt or existing_rt not in valid_runtime_ids:
                raise InstallError(f'Cannot preserve unknown or missing runtime ID for {label}; pass an explicit runtime')
            overrides[stem] = existing_rt
    return overrides


def _extract_revision(item, name):
    if not isinstance(item, dict) or 'revision' not in item or item['revision'] is None:
        return None
    rev = item['revision']
    if isinstance(rev, bool) or not isinstance(rev, int) or rev <= 0:
        raise InstallError(f'Invalid skill revision for {name}: {rev!r}')
    return rev


def _advance_revision(current_rev, response=None):
    if isinstance(response, dict) and 'revision' in response and response['revision'] is not None:
        rev = response['revision']
        if isinstance(rev, bool) or not isinstance(rev, int) or rev <= 0:
            raise InstallError(f'Invalid skill revision in CLI response: {rev!r}')
        return rev
    return (current_rev + 1) if current_rev is not None else None


def _base_revision_flags(args, rev):
    if rev is not None and getattr(args, '_cli_version', (0, 13, 0)) >= (0, 13, 0):
        return ['--base-revision', str(rev)]
    return []


def local_skill_source(name, manifest=None):
    raw_files = prepare.skill_files(ROOT, name)
    if manifest is not None and name in manifest.get('skills', {}):
        expected = manifest['skills'][name]['files']
        actual = {
            path: {'sha256': prepare.digest(content), 'bytes': len(content)}
            for path, content in raw_files.items()
        }
        if actual != expected:
            raise InstallError(f'Local skill source {name} changed after bundle preparation')
    decoded = {path: content.decode('utf-8') for path, content in raw_files.items()}
    entrypoint = decoded.pop('SKILL.md')
    frontmatter = prepare.parse_skill_frontmatter(entrypoint, f'skills/{name}/SKILL.md')
    return frontmatter['description'], entrypoint, decoded


def inspect_skill_diff(args, name, skill_id, manifest=None, require_delete_ids=True):
    description, entrypoint, local_files = local_skill_source(name, manifest)
    info = object_response(cli(args, ['skill', 'get', skill_id, '--with-content']), 'skill')
    if (id_value(info) != skill_id or info.get('name') != name
            or not isinstance(info.get('content'), str) or not isinstance(info.get('files'), list)):
        raise InstallError(f'Cannot verify skill {name}: content or file list absent')
    if 'description' in info and info['description'] is not None and not isinstance(info['description'], str):
        raise InstallError(f'Cannot verify skill {name}: unexpected description format')
    rev = _extract_revision(info, name)
    remote_files = {}
    for item in info['files']:
        if not isinstance(item, dict) or not isinstance(item.get('path'), str) or not isinstance(item.get('content'), str):
            raise InstallError(f'Cannot verify skill {name}: unexpected file format')
        path = item['path']
        if path in remote_files:
            raise InstallError(f'Cannot verify skill {name}: duplicate file paths')
        remote_files[path] = item
    desc_mismatch = ('description' in info and info['description'] is not None and info['description'] != description)
    needs_skill_update = (info['content'] != entrypoint) or desc_mismatch
    files_to_upsert = [
        relpath for relpath in sorted(local_files)
        if relpath not in remote_files or remote_files[relpath]['content'] != local_files[relpath]
    ]
    files_to_delete = [
        (relpath, id_value(remote_files[relpath]) if require_delete_ids else remote_files[relpath].get('id'))
        for relpath in sorted(remote_files)
        if relpath not in local_files
    ]
    return {
        'revision': rev,
        'description': description,
        'needs_skill_update': needs_skill_update,
        'files_to_upsert': files_to_upsert,
        'files_to_delete': files_to_delete,
    }


def verify_skill(args, name, skill_id, manifest=None):
    diff = inspect_skill_diff(args, name, skill_id, manifest, require_delete_ids=False)
    if diff['needs_skill_update'] or diff['files_to_upsert'] or diff['files_to_delete']:
        raise InstallError(f'Skill {name} contents differ from the local skill source')


def _create_skill(args, name, manifest):
    description, _, local_files = local_skill_source(name, manifest)
    entrypoint_rel = f'skills/{name}/SKILL.md'
    prepare.checked_path(ROOT, entrypoint_rel)
    created = object_response(
        cli(args, [
            'skill', 'create',
            '--name', name,
            '--description', description,
            '--content-file', entrypoint_rel,
        ]),
        'skill',
    )
    skill_id = id_value(created)
    rev = _extract_revision(created, name)
    for relpath in sorted(local_files):
        file_rel = f'skills/{name}/{relpath}'
        prepare.checked_path(ROOT, file_rel)
        upserted = object_response(
            cli(args, [
                'skill', 'files', 'upsert', skill_id,
                '--path', relpath,
                '--content-file', file_rel,
                *_base_revision_flags(args, rev),
            ]),
            'file',
        )
        rev = _advance_revision(rev, upserted)
    return skill_id


def _apply_skill_diff(args, name, skill_id, diff):
    rev = diff['revision']
    if diff['needs_skill_update']:
        entrypoint_rel = f'skills/{name}/SKILL.md'
        prepare.checked_path(ROOT, entrypoint_rel)
        updated = object_response(
            cli(args, [
                'skill', 'update', skill_id,
                '--description', diff['description'],
                '--content-file', entrypoint_rel,
                *_base_revision_flags(args, rev),
            ]),
            'skill',
        )
        if id_value(updated) != skill_id:
            raise InstallError(f'Overwritten skill {name} returned a different ID; inspect existing bindings')
        rev = _advance_revision(rev, updated)
    for relpath in diff['files_to_upsert']:
        file_rel = f'skills/{name}/{relpath}'
        prepare.checked_path(ROOT, file_rel)
        upserted = object_response(
            cli(args, [
                'skill', 'files', 'upsert', skill_id,
                '--path', relpath,
                '--content-file', file_rel,
                *_base_revision_flags(args, rev),
            ]),
            'file',
        )
        rev = _advance_revision(rev, upserted)
    for _relpath, file_id in diff['files_to_delete']:
        cli(
            args,
            ['skill', 'files', 'delete', skill_id, file_id, *_base_revision_flags(args, rev)],
            json_output=False,
        )
        rev = _advance_revision(rev)


def ids_from_bindings(items):
    ids = set()
    for item in items:
        # Different CLI versions can return a skill itself or a binding.
        value = item.get('skill_id', item.get('id'))
        if not isinstance(value, (str, int)) or not str(value):
            raise InstallError('Cannot identify an attached skill in read-back')
        ids.add(str(value))
    return ids


def verify_agent(args, stem, agent_id, skill_ids, allow_additional=False, check_description=False):
    label, skills, description = SPECS[stem]
    prompt = prompt_for(args, stem)
    details = object_response(cli(args, ['agent', 'get', agent_id]), 'agent')
    if (id_value(details) != agent_id or details.get('name') != label or details.get('instructions') != prompt
            or str(details.get('runtime_id', '')) != runtime_for(args, stem)):
        raise InstallError(f'Cannot verify name, instructions and runtime for {label}; refresh incompatible agents explicitly before reuse')
    if check_description and details.get('description') != description:
        raise InstallError(f'Cannot verify description for {label}')
    if details.get('archived') or details.get('is_archived') or details.get('archived_at'):
        raise InstallError(f'Cannot reuse archived agent {label}')
    verify_agent_options(args, details, stem, label)
    if any(skill not in skill_ids for skill in skills):
        raise InstallError(f'Cannot reuse {label}: a required skill is missing from the workspace')
    actual = ids_from_bindings(collection(cli(args, ['agent', 'skills', 'list', agent_id]), 'skills'))
    required = {skill_ids[skill] for skill in skills}
    if not (required <= actual if allow_additional else required == actual):
        raise InstallError(f'Unexpected skill bindings for {label}')
    return actual


def _workspace_target_present(targets):
    return isinstance(targets, list) and any(
        isinstance(item, dict) and item.get('target_type') == 'workspace' for item in targets
    )


def agent_is_public_to_workspace(details):
    mode = details.get('permission_mode')
    targets = details.get('invocation_targets')
    flag = details.get('public_to_workspace')
    visibility = details.get('visibility')
    if mode is not None and mode != 'public_to':
        return False
    if flag is not None and flag is not True:
        return False
    if targets is not None and not _workspace_target_present(targets):
        return False
    if mode is None and flag is None and targets is None:
        return visibility == 'workspace'
    if visibility is not None and visibility != 'workspace' and targets is None and flag is None:
        return False
    return True


def verify_agent_permissions(args, details, label):
    if not getattr(args, 'public_to_workspace', False):
        return
    present = any(
        details.get(key) is not None
        for key in ('permission_mode', 'invocation_targets', 'public_to_workspace', 'visibility')
    )
    if present and not agent_is_public_to_workspace(details):
        raise InstallError(
            f'Cannot verify workspace invocation permissions for {label}; refresh incompatible agents explicitly before reuse'
        )


def model_for(args, role):
    raw = getattr(args, 'model_map', None)
    mapping = raw if isinstance(raw, dict) else parse_model_map(raw)
    return mapping.get(role)


def thinking_for(args, role):
    raw = getattr(args, 'thinking_map', None)
    mapping = raw if isinstance(raw, dict) else parse_thinking_map(raw)
    return mapping.get(role)


def max_concurrent_tasks_for(args):
    raw = getattr(args, 'max_concurrent_tasks', None)
    return raw if (raw is None or (isinstance(raw, int) and not isinstance(raw, bool))) else parse_max_concurrent_tasks(raw)


def verify_agent_options(args, details, stem, label):
    verify_agent_permissions(args, details, label)
    expected_model = model_for(args, stem)
    if expected_model is not None and details.get('model') != expected_model:
        raise InstallError(
            f'Cannot verify model for {label} (expected {expected_model!r}, got {details.get("model")!r}); refresh incompatible agents explicitly before reuse'
        )
    expected_thinking = thinking_for(args, stem)
    if expected_thinking is not None and details.get('thinking_level') != expected_thinking:
        raise InstallError(
            f'Cannot verify thinking_level for {label} (expected {expected_thinking!r}, got {details.get("thinking_level")!r}); refresh incompatible agents explicitly before reuse'
        )
    expected_tasks = max_concurrent_tasks_for(args)
    actual_tasks = details.get('max_concurrent_tasks')
    if expected_tasks is not None and (isinstance(actual_tasks, bool) or actual_tasks != expected_tasks):
        raise InstallError(
            f'Cannot verify max_concurrent_tasks for {label} (expected {expected_tasks}, got {actual_tasks!r}); refresh incompatible agents explicitly before reuse'
        )


def agent_options_match(args, details, stem):
    if getattr(args, 'public_to_workspace', False) and not agent_is_public_to_workspace(details):
        return False
    expected_model = model_for(args, stem)
    if expected_model is not None and details.get('model') != expected_model:
        return False
    expected_thinking = thinking_for(args, stem)
    if expected_thinking is not None and details.get('thinking_level') != expected_thinking:
        return False
    expected_tasks = max_concurrent_tasks_for(args)
    actual_tasks = details.get('max_concurrent_tasks')
    if expected_tasks is not None and (isinstance(actual_tasks, bool) or actual_tasks != expected_tasks):
        return False
    return True


def agent_permission_flags(args):
    if getattr(args, 'public_to_workspace', False):
        return ['--permission-mode', 'public_to', '--public-to-workspace']
    return []


def agent_option_flags(args, stem):
    flags = list(agent_permission_flags(args))
    model = model_for(args, stem)
    if model is not None:
        flags += ['--model', model]
    thinking = thinking_for(args, stem)
    if thinking is not None:
        flags += ['--thinking-level', thinking]
    max_tasks = max_concurrent_tasks_for(args)
    if max_tasks is not None:
        flags += ['--max-concurrent-tasks', str(max_tasks)]
    return flags


def runtime_concurrency_matches(runtime_item, expected):
    actual = runtime_item.get('max_concurrent_tasks')
    if expected == 'none':
        return actual is None
    return not isinstance(actual, bool) and actual == expected


def verify_runtime_concurrency(runtimes, runtime_concurrency):
    if not runtime_concurrency:
        return
    by_id = {id_value(item): item for item in runtimes}
    for runtime_id, expected in runtime_concurrency.items():
        item = by_id.get(runtime_id)
        if item is None:
            raise InstallError(f'Runtime ID not found in workspace read-back: {runtime_id}')
        if not runtime_concurrency_matches(item, expected):
            raise InstallError(
                f'Cannot verify runtime concurrency for {runtime_id} (expected {expected}, got {item.get("max_concurrent_tasks")!r})'
            )


def verify_squad_handoff_mode(detail, label):
    if detail.get('handoff_mode') not in (None, 'leader'):
        raise InstallError(
            f'Squad {label} handoff_mode is {detail.get("handoff_mode")!r} (expected "leader"); reconcile with --update-existing'
        )


def prompt_for(args, role):
    base = (BUNDLE / 'agents' / (role + '.md')).read_text(encoding='utf-8')
    context = getattr(args, 'runtime_context', {}).get(runtime_for(args, role), '')
    return base + ('\n' + context + '\n' if context else '')


def runtime_for(args, role):
    return getattr(args, 'runtime_map', {}).get(role, args.runtime_id)


def _inspect_squad(args, target_name, existing_squads):
    if not (args.update_existing and target_name.casefold() in existing_squads):
        return None, None, []
    item = existing_squads[target_name.casefold()]
    if item['name'] != target_name:
        raise InstallError(f'Existing squad name differs in case: {item["name"]}; cannot safely update {target_name}')
    squad_id = id_value(item)
    squad_detail = object_response(cli(args, ['squad', 'get', squad_id]), 'squad')
    if id_value(squad_detail) != squad_id or squad_detail.get('name') != target_name:
        raise InstallError(f'Cannot confirm identity of existing squad {target_name}')
    current_members = collection(cli(args, ['squad', 'member', 'list', squad_id]), 'members')
    agent_ids, human_ids = [], []
    for member in current_members:
        if member.get('member_type') not in ('agent', 'member'):
            raise InstallError('Cannot safely update squad with unknown member type')
        member_id = member.get('member_id')
        if not isinstance(member_id, (str, int)) or not str(member_id):
            raise InstallError('Cannot safely identify squad member')
        if member['member_type'] == 'agent':
            agent_ids.append(str(member_id))
        else:
            if not isinstance(member.get('role'), str):
                raise InstallError('Cannot safely verify existing human squad member role')
            human_ids.append(str(member_id))
    if len(set(agent_ids)) != len(agent_ids):
        raise InstallError('Cannot safely update squad with duplicate agent members')
    if len(set(human_ids)) != len(human_ids):
        raise InstallError('Cannot safely update squad with duplicate human members')
    return squad_id, squad_detail, current_members


def _sync_squad(args, profile_key, target_name, plan, agents, manifest):
    squad_id, squad_detail, current_members = plan
    profile = prepare.SQUADS[profile_key]
    updating_squad = squad_id is not None
    if not updating_squad:
        squad = object_response(cli(args, ['squad', 'create', '--name', target_name, '--leader', agents['lead']]), 'squad')
        squad_id = id_value(squad)
        print(f'Created squad {target_name}: {squad_id}', flush=True)
    instructions = (BUNDLE / manifest['squads'][profile_key]['instructions']).read_text(encoding='utf-8')
    supports_v13 = getattr(args, '_cli_version', (0, 13, 0)) >= (0, 13, 0)
    update_command = ['squad', 'update', squad_id, '--instructions', instructions]
    if supports_v13:
        update_command += ['--handoff-mode', 'leader']
    if updating_squad:
        update_command += ['--name', target_name, '--leader', agents['lead']]
    needs_handoff_sync = (
        squad_detail.get('handoff_mode') != 'leader'
        if (updating_squad and supports_v13)
        else (squad_detail.get('handoff_mode') not in (None, 'leader') if updating_squad else False)
    )
    if (not updating_squad
            or any(squad_detail.get(key) != value for key, value in (('instructions', instructions), ('name', target_name), ('leader_id', agents['lead'])))
            or needs_handoff_sync):
        cli(args, update_command)
    if updating_squad:
        # The leader may appear in the member list; preserve it if present.
        selected_ids = {agents[stem] for stem in ('lead', *profile['members'])}
        for member in current_members:
            member_id = str(member['member_id'])
            if member['member_type'] == 'agent' and member_id not in selected_ids:
                cli(args, ['squad', 'member', 'remove', squad_id, '--member-id', member_id, '--type', 'agent'])
    for stem in profile['members']:
        role = SPECS[stem][2]
        existing = next((m for m in current_members if m.get('member_type') == 'agent' and str(m.get('member_id', '')) == agents[stem]), None)
        if existing is None:
            cli(args, ['squad', 'member', 'add', squad_id, '--member-id', agents[stem], '--type', 'agent', '--role', role])
        elif existing.get('role') != role:
            cli(args, ['squad', 'member', 'set-role', squad_id, '--member-id', agents[stem], '--member-type', 'agent', '--role', role])
    detail = object_response(cli(args, ['squad', 'get', squad_id]), 'squad')
    if (id_value(detail) != squad_id or detail.get('name') != target_name or detail.get('instructions') != instructions
            or str(detail.get('leader_id', '')) != agents['lead']):
        raise InstallError('Cannot verify squad identity, name, instructions and leader')
    verify_squad_handoff_mode(detail, target_name)
    members = collection(cli(args, ['squad', 'member', 'list', squad_id]), 'members')
    agent_members = [m for m in members if m.get('member_type') == 'agent']
    for stem in profile['members']:
        role = SPECS[stem][2]
        matches = [m for m in agent_members if str(m.get('member_id', '')) == agents[stem]]
        if len(matches) != 1 or matches[0].get('role') != role:
            raise InstallError(f'Squad member or role read-back failed for {stem}')
    selected_ids = {agents[stem] for stem in ('lead', *profile['members'])}
    if any(str(m.get('member_id', '')) not in selected_ids for m in agent_members):
        raise InstallError('Unexpected squad agent in read-back')
    if updating_squad:
        before_humans = {(str(m['member_id']), m['role']) for m in current_members if m['member_type'] == 'member'}
        after_humans = [(str(m.get('member_id', '')), m.get('role')) for m in members if m['member_type'] == 'member']
        if any(not member_id or not isinstance(role, str) for member_id, role in after_humans):
            raise InstallError('Cannot verify human squad members or their roles')
        if len(after_humans) != len(before_humans) or set(after_humans) != before_humans:
            raise InstallError('Human squad members or their roles changed during installation')


def sync_profiles(args, profiles):
    """Preflight and optionally install/update shared skills, agents, and one or more squads in a single pass."""
    if not profiles or not all(p in prepare.SQUADS for p in profiles) or len(profiles) != len(set(profiles)):
        raise InstallError('Squad profiles must name unique known presets')
    if len(profiles) > 1 and args.squad_name is not None:
        raise InstallError('--squad-name cannot be combined with multiple profiles')
    squad_targets = [
        (p, args.squad_name if (len(profiles) == 1 and args.squad_name is not None) else prepare.SQUADS[p]['name'])
        for p in profiles
    ]
    if not args.workspace_id.strip() or not args.runtime_id.strip() or any(not name.strip() for _, name in squad_targets):
        raise InstallError('Workspace ID, runtime ID, and squad name must be nonempty')
    if args.reuse_existing and args.overwrite_skills:
        raise InstallError('--reuse-existing and --overwrite-skills cannot be combined; inspect and update existing skills separately')
    if args.update_existing and args.reuse_existing:
        raise InstallError('--update-existing and --reuse-existing cannot be combined')
    if getattr(args, 'preserve_existing_runtimes', False) and not (args.update_existing or args.reuse_existing):
        raise InstallError('--preserve-existing-runtimes requires --update-existing or --reuse-existing')
    parse_runtime_map(getattr(args, 'runtime_map', None))
    model_map = parse_model_map(getattr(args, 'model_map', None))
    thinking_map = parse_thinking_map(getattr(args, 'thinking_map', None))
    max_concurrent_tasks = parse_max_concurrent_tasks(getattr(args, 'max_concurrent_tasks', None))
    runtime_concurrency = parse_runtime_concurrency(getattr(args, 'runtime_concurrency', None))
    work_args = copy.copy(args)
    work_args.runtime_id = args.runtime_id.strip()
    work_args.model_map = model_map
    work_args.thinking_map = thinking_map
    work_args.max_concurrent_tasks = max_concurrent_tasks
    work_args.runtime_concurrency = runtime_concurrency
    cli_version = check_cli_version(work_args)
    manifest = prepare_bundle()
    runtimes = collection(cli(args, ['runtime', 'list']), 'runtimes')
    runtimes_by_id = {id_value(item): item for item in runtimes}
    valid_runtime_ids = set(runtimes_by_id)
    if any(rt_id not in valid_runtime_ids for rt_id in runtime_concurrency):
        raise InstallError('Runtime ID in runtime_concurrency not found in the selected workspace')
    existing_agents = matching_objects(
        collection(cli(args, ['agent', 'list', '--include-archived']), 'agents'),
        [label for label, _, _ in SPECS.values()], 'Agent',
    )
    all_squads = collection(cli(args, ['squad', 'list']), 'squads')
    existing_squads = matching_objects(
        all_squads,
        [name for _, name in squad_targets], 'Squad',
    )
    existing_skills = matching_objects(collection(cli(args, ['skill', 'list']), 'skills'), SKILLS, 'Skill')
    effective_map = resolve_runtimes(args, existing_agents, valid_runtime_ids)
    work_args.runtime_map = effective_map
    work_args._cli_version = cli_version
    collisions = [f'agent: {label}' for label, _, _ in SPECS.values()
                  if label.casefold() in existing_agents and not work_args.reuse_existing and not work_args.update_existing]
    for _, target_name in squad_targets:
        if target_name.casefold() in existing_squads and not work_args.update_existing:
            collisions.append('squad: ' + target_name)
    collisions += [f'skill: {name}' for name in SKILLS if name.casefold() in existing_skills
                   and not work_args.overwrite_skills and not work_args.reuse_existing and not work_args.update_existing]
    if collisions:
        raise InstallError('Existing names found; no workspace changes made: ' + ', '.join(collisions))
    if work_args.reuse_existing:
        verify_runtime_concurrency(runtimes, runtime_concurrency)
        managed_squads = matching_objects(all_squads, [s['name'] for s in prepare.SQUADS.values()], 'Squad')
        for squad_item in managed_squads.values():
            squad_detail = object_response(cli(work_args, ['squad', 'get', id_value(squad_item)]), 'squad')
            verify_squad_handoff_mode(squad_detail, squad_item['name'])
    overwrite_targets = {}
    skill_diffs = {}
    reuse_skills = {}
    for name in SKILLS:
        item = existing_skills.get(name.casefold())
        if item is not None:
            if item['name'] != name:
                raise InstallError(f'Existing skill name differs in case: {item["name"]}; cannot safely use {name}')
            skill_id = id_value(item)
            if work_args.reuse_existing:
                reuse_skills[name] = skill_id
                verify_skill(work_args, name, skill_id, manifest)
            else:
                diff = inspect_skill_diff(work_args, name, skill_id, manifest)
                if not diff['needs_skill_update'] and not diff['files_to_upsert'] and not diff['files_to_delete']:
                    reuse_skills[name] = skill_id
                else:
                    overwrite_targets[name] = skill_id
                    skill_diffs[name] = diff
    reuse_agents = {}
    unchanged_agents = set()
    original_bindings = {}
    if work_args.reuse_existing or work_args.update_existing:
        for stem, (label, _, _) in SPECS.items():
            item = existing_agents.get(label.casefold())
            if item is None:
                continue
            if item['name'] != label:
                raise InstallError(f'Existing agent name differs in case: {item["name"]}; cannot safely reuse {label}')
            reuse_agents[stem] = id_value(item)
            if work_args.reuse_existing:
                original_bindings[stem] = verify_agent(work_args, stem, reuse_agents[stem], reuse_skills, allow_additional=True)
            else:
                detail = object_response(cli(work_args, ['agent', 'get', reuse_agents[stem]]), 'agent')
                if id_value(detail) != reuse_agents[stem] or detail.get('name') != label:
                    raise InstallError(f'Cannot confirm identity of existing agent {label}')
                if detail.get('archived') or detail.get('is_archived') or detail.get('archived_at'):
                    raise InstallError(f'Cannot update archived agent {label}')
                original_bindings[stem] = ids_from_bindings(collection(cli(work_args, ['agent', 'skills', 'list', reuse_agents[stem]]), 'skills'))
                prompt = prompt_for(work_args, stem)
                required = {reuse_skills[name] for name in SPECS[stem][1] if name in reuse_skills}
                if (detail.get('instructions') == prompt and detail.get('description') == SPECS[stem][2]
                        and str(detail.get('runtime_id', '')) == runtime_for(work_args, stem)
                        and agent_options_match(work_args, detail, stem)
                        and all(name in reuse_skills for name in SPECS[stem][1])
                        and original_bindings[stem] == required):
                    unchanged_agents.add(stem)
        if len(set(reuse_agents.values())) != len(reuse_agents):
            raise InstallError('Different agent names resolved to the same ID; cannot safely reuse')
    squad_plans = [(p, name, _inspect_squad(work_args, name, existing_squads)) for p, name in squad_targets]
    print(f'Profile: {work_args.profile or "CLI default"}\nWorkspace: {work_args.workspace_id}\nRuntime: {work_args.runtime_id}')
    non_default = {stem: runtime_for(work_args, stem) for stem in SPECS if runtime_for(work_args, stem) != work_args.runtime_id}
    if non_default:
        print('Runtime overrides: ' + ', '.join(f'{SPECS[s][0]}={rt}' for s, rt in non_default.items()))
    if model_map:
        print('Model overrides: ' + ', '.join(f'{SPECS[s][0]}={model_map[s]}' for s in SPECS if s in model_map))
    if thinking_map:
        print('Thinking overrides: ' + ', '.join(f'{SPECS[s][0]}={thinking_map[s]}' for s in SPECS if s in thinking_map))
    if max_concurrent_tasks is not None:
        print(f'Agent max concurrent tasks: {max_concurrent_tasks}')
    if runtime_concurrency:
        print('Runtime concurrency: ' + ', '.join(f'{rt}={limit}' for rt, limit in runtime_concurrency.items()))
    if getattr(work_args, 'public_to_workspace', False):
        print('Agent permissions: public_to (--public-to-workspace)')
    if len(squad_targets) == 1:
        profile_key, target_name = squad_targets[0]
        print(f'Squad: {target_name}\nSquad workflow: {profile_key}')
    else:
        print('Squads: ' + ', '.join(f'{name} ({key})' for key, name in squad_targets))
    if cli_version >= (0, 13, 0):
        print('Squad handoff mode: leader')
    print('Verify the effective server and account separately with multica config show and multica auth status.')
    print('Agents: ' + ', '.join(x[0] for x in SPECS.values()))
    print('Skills: ' + ', '.join(SKILLS))
    for profile_key, target_name in squad_targets:
        profile = prepare.SQUADS[profile_key]
        prefix = 'Squad members' if len(squad_targets) == 1 else f'Squad members ({target_name})'
        print(prefix + ': Lead, ' + ', '.join(
            SPECS[stem][0] + (' (optional dispatch)' if stem in profile.get('optional_members', ()) else '')
            for stem in profile['members']
        ))
    if work_args.reuse_existing and (reuse_agents or reuse_skills):
        print('Reuse verified agents: ' + (', '.join(SPECS[stem][0] for stem in reuse_agents) or 'none'))
        print('Reuse verified skills: ' + (', '.join(reuse_skills) or 'none'))
    if overwrite_targets:
        print('Existing skills to overwrite (shared bindings may be affected): ' +
              ', '.join(f'{name} ({skill_id})' for name, skill_id in overwrite_targets.items()))
    if work_args.update_existing:
        print('Update existing objects in place; shared agents and skills may affect other squads.')
        updated_fields = ['name', 'description', 'instructions', 'runtime']
        if model_map:
            updated_fields.append('mapped models (--model-map)')
        if thinking_map:
            updated_fields.append('mapped thinking levels (--thinking-map)')
        if max_concurrent_tasks is not None:
            updated_fields.append('max concurrent tasks (--max-concurrent-tasks)')
        if getattr(work_args, 'public_to_workspace', False):
            updated_fields.append('workspace invocation permissions (--public-to-workspace)')
        print(f'Agent {", ".join(updated_fields)} and skill bindings will be updated; other agent settings are preserved.')
        for stem, agent_id in reuse_agents.items():
            print(f'  Update agent {SPECS[stem][0]} ({agent_id}); runtime: {runtime_for(work_args, stem)}; current skill IDs: {", ".join(sorted(original_bindings[stem])) or "none"}; desired skills: {", ".join(SPECS[stem][1])}')
        for profile_key, target_name, (squad_id, _, current_members) in squad_plans:
            if squad_id:
                desired_ids = {reuse_agents[stem] for stem in ('lead', *prepare.SQUADS[profile_key]['members']) if stem in reuse_agents}
                removed = [str(m['member_id']) for m in current_members if m['member_type'] == 'agent' and str(m['member_id']) not in desired_ids]
                print(f'  Update squad {target_name} ({squad_id}): leader, handoff mode (leader), instructions and agent roster/roles; human members and other squad settings are preserved.')
                print('  Current squad agents: ' + (', '.join(f'{m["member_id"]} ({m.get("role", "unknown role")})' for m in current_members if m['member_type'] == 'agent') or 'none'))
                print('  Squad agent IDs to remove: ' + (', '.join(removed) or 'none'))
    for label, skills, _ in SPECS.values():
        print(f'  {label}: {", ".join(skills)}')
    if not work_args.apply:
        print('Preview only: no Multica workspace changes. Add --apply to install.')
        return
    print('Installing; completed objects are listed below for recovery if interrupted.', flush=True)
    skill_ids = dict(reuse_skills)
    for name in SKILLS:
        if name in reuse_skills:
            continue
        if name in overwrite_targets:
            skill_id = overwrite_targets[name]
            _apply_skill_diff(work_args, name, skill_id, skill_diffs[name])
            skill_ids[name] = skill_id
            print(f'Overwrote skill {name}: {skill_id}', flush=True)
        else:
            skill_id = _create_skill(work_args, name, manifest)
            skill_ids[name] = skill_id
            print(f'Created skill {name}: {skill_id}', flush=True)
        verify_skill(work_args, name, skill_ids[name], manifest)
    agents = dict(reuse_agents)
    for stem, (label, skills, description) in SPECS.items():
        prompt = prompt_for(work_args, stem)
        if stem in reuse_agents:
            if work_args.update_existing and stem not in unchanged_agents:
                agent_id = agents[stem]
                cli(work_args, ['agent', 'update', agent_id, '--name', label, '--runtime-id', runtime_for(work_args, stem), '--description', description, '--instructions', prompt, *agent_option_flags(work_args, stem)])
                print(f'Updated agent {label}: {agent_id}', flush=True)
                cli(work_args, ['agent', 'skills', 'set', agent_id, '--skill-ids', ','.join(skill_ids[s] for s in skills)])
                verify_agent(work_args, stem, agent_id, skill_ids, check_description=True)
            continue
        obj = object_response(cli(work_args, ['agent', 'create', '--name', label, '--runtime-id', runtime_for(work_args, stem), '--description', description, '--instructions', prompt, *agent_option_flags(work_args, stem)]), 'agent')
        agent_id = agents[stem] = id_value(obj)
        print(f'Created agent {label}: {agent_id}', flush=True)
        cli(work_args, ['agent', 'skills', 'add', agent_id, '--skill-ids', ','.join(skill_ids[s] for s in skills)])
        verify_agent(work_args, stem, agent_id, skill_ids)
    if runtime_concurrency:
        if not work_args.reuse_existing:
            for rt_id, limit in runtime_concurrency.items():
                if work_args.update_existing and runtime_concurrency_matches(runtimes_by_id[rt_id], limit):
                    continue
                updated_rt = object_response(cli(work_args, ['runtime', 'concurrency', rt_id, str(limit)]), 'runtime')
                if id_value(updated_rt) != rt_id:
                    raise InstallError(f'Runtime concurrency update for {rt_id} returned unexpected ID')
                print(f'Updated runtime concurrency {rt_id}: {limit}', flush=True)
        verify_runtime_concurrency(collection(cli(work_args, ['runtime', 'list']), 'runtimes'), runtime_concurrency)
    # Check reused objects again before attaching them; never edit their bindings.
    for name, skill_id in reuse_skills.items():
        verify_skill(work_args, name, skill_id, manifest)
    if work_args.reuse_existing:
        for stem, agent_id in reuse_agents.items():
            if verify_agent(work_args, stem, agent_id, skill_ids, allow_additional=True) != original_bindings[stem]:
                raise InstallError(f'Skill bindings changed during installation for {SPECS[stem][0]}')
    for profile_key, target_name, plan in squad_plans:
        _sync_squad(work_args, profile_key, target_name, plan, agents, manifest)
    print('Installation read-back passed. Test an actual pilot task before relying on agent behavior.')


def main(args):
    return sync_profiles(args, [args.squad_profile])


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace-id', required=True, help='Explicit target workspace ID')
    parser.add_argument('--runtime-id', required=True, help='Default runtime ID for reusable agents')
    parser.add_argument('--runtime-map', action='append', default=[], metavar='ROLE=RUNTIME_ID', help='Override runtime ID for a specific role (repeatable)')
    parser.add_argument('--preserve-existing-runtimes', action='store_true', help='Keep existing managed agents current workspace runtime IDs unless overridden via --runtime-map; requires --update-existing or --reuse-existing')
    parser.add_argument('--model-map', action='append', default=[], metavar='ROLE=MODEL', help='Override model identifier for a specific role (--model on agent create/update; repeatable, requires Multica 0.13.0+)')
    parser.add_argument('--thinking-map', action='append', default=[], metavar='ROLE=LEVEL', help='Override reasoning/thinking level for a specific role (--thinking-level on agent create/update, e.g. low|medium|high|xhigh|max; repeatable, requires Multica 0.13.0+)')
    parser.add_argument('--max-concurrent-tasks', metavar='N', help='Set max concurrent runs per managed agent (1-50 via --max-concurrent-tasks on agent create/update; requires Multica 0.13.0+)')
    parser.add_argument('--runtime-concurrency', action='append', default=[], metavar='RUNTIME_ID=LIMIT', help='Set or clear a runtime-wide concurrency cap (1-50 or none via multica runtime concurrency; repeatable, requires Multica 0.13.0+)')
    parser.add_argument('--public-to-workspace', action='store_true', help='Grant all workspace members invocation permission on managed agents (--permission-mode public_to --public-to-workspace; requires Multica 0.13.0+)')
    parser.add_argument('--profile', help='Configured Multica CLI profile')
    parser.add_argument('--squad-profile', choices=(*prepare.SQUADS, 'all'), default='research-engineering', help='Workflow policy and squad membership')
    parser.add_argument('--squad-name', '--name-prefix', dest='squad_name', help='Squad display name (default depends on profile; --name-prefix is a compatibility alias)')
    parser.add_argument('--apply', action='store_true', help='Create objects after read-only preflight (default is preview)')
    parser.add_argument('--overwrite-skills', action='store_true', help='Allow existing matching skills to be overwritten during --apply')
    parser.add_argument('--reuse-existing', action='store_true', help='Reuse exactly compatible existing agents and skills; preserve additional agent skill bindings')
    parser.add_argument('--update-existing', action='store_true', help='Update matching agents, skills and squads in place, replacing managed skill bindings and squad agent rosters')
    return parser.parse_args()


def run(args):
    if args.squad_profile != 'all':
        return main(args)
    return sync_profiles(args, list(prepare.SQUADS))


if __name__ == '__main__':
    try:
        run(parse_args())
    except (InstallError, OSError, ValueError, KeyError) as error:
        print(f'Installation stopped: {error}', file=sys.stderr)
        print('If --apply was used, inspect the target workspace by all planned names before retrying: an interrupted write may have succeeded without returning an ID. Overwritten skills and other changes are not automatically rolled back.', file=sys.stderr)
        raise SystemExit(1) from error
