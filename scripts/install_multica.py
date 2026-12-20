"""Preview or install this kit using an already authenticated Multica 0.13.0+ CLI.

Select one or all squad workflows while keeping specialists reusable. With
--update-existing, unchanged objects perform zero writes and changed managed
objects are reconciled in place with read-back verification.
"""
import argparse
import copy
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import _multica_cli as mcli
import prepare
from catalog import Catalog, SPECS, SQUAD_HANDOFF_MODE, add_prefix_options

ROOT = Path(__file__).resolve().parents[1]
SKILLS = prepare.SKILLS
RUNTIME_CONTEXT_PREFIX = 'Runtime tools provisioned for this configured host: '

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
THINKING_LEVEL_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,63}$')
MAX_CONCURRENT_TASKS_RANGE = (1, 50)


class InstallError(Exception):
    pass


class PermissionDenied(InstallError):
    pass


def is_read_only(command):
    return any(tuple(command[:len(prefix)]) == prefix for prefix in READ_ONLY_COMMANDS)


def cli(args, command, json_output=True):
    return mcli.run_cli(
        command,
        workspace_id=args.workspace_id,
        profile=args.profile,
        json_output=json_output,
        read_only=is_read_only(command),
        cwd=ROOT,
        error_cls=InstallError,
        permission_error_cls=PermissionDenied,
    )


def object_response(value, kind):
    return mcli.object_response(value, kind, error_cls=InstallError)


def collection(value, kind):
    return mcli.collection(value, kind, error_cls=InstallError)


def matching_objects(items, wanted, label):
    return mcli.matching_objects(items, wanted, label, error_cls=InstallError)


def id_value(item):
    return mcli.id_value(item, error_cls=InstallError)


def prepare_bundle(args):
    return prepare.prepare(ROOT, args.catalog)


def _parse_kv_map(raw, *, name, flag_hint, validate_key, validate_value):
    if raw is None:
        return {}
    result = {}
    if isinstance(raw, dict):
        items = raw.items()
    elif isinstance(raw, list):
        items = []
        for entry in raw:
            if not isinstance(entry, str) or '=' not in entry:
                raise InstallError(f'Invalid {flag_hint} entry: {entry}')
            k, v = entry.split('=', 1)
            items.append((k, v))
    else:
        raise InstallError(f'Unsupported {name} format')
    for raw_k, raw_v in items:
        key = validate_key(raw_k)
        if key in result:
            raise InstallError(f'Duplicate key in {name}: {key}')
        result[key] = validate_value(key, raw_v)
    return result


def _validate_role_key(name):
    def _check(raw_key):
        key = raw_key.strip() if isinstance(raw_key, str) else raw_key
        if key not in SPECS:
            raise InstallError(f'Unknown role in {name}: {key}')
        return key
    return _check


def _validate_nonempty_id(name):
    def _check(raw_key):
        if not isinstance(raw_key, str) or not raw_key.strip():
            raise InstallError(f'Key in {name} must be a nonempty string')
        return raw_key.strip()
    return _check


def _validate_runtime_val(role, value):
    if not isinstance(value, str) or not value.strip():
        raise InstallError(f'Runtime ID for role {role} must be a nonempty string')
    return value.strip()


def _validate_model_val(role, value):
    if not isinstance(value, str) or not value.strip() or any(ch.isspace() or ord(ch) < 32 for ch in value.strip()):
        raise InstallError(f'Model for role {role} must be a nonempty identifier without whitespace')
    return value.strip()


def _validate_thinking_val(role, value):
    if not isinstance(value, str) or not THINKING_LEVEL_RE.fullmatch(value.strip()):
        raise InstallError(
            f'Invalid thinking level for role {role}: expected lowercase runtime identifier (e.g. low|medium|high|xhigh|max)'
        )
    return value.strip()


def _parse_runtime_limit(label, raw):
    lo, hi = MAX_CONCURRENT_TASKS_RANGE
    if isinstance(raw, bool):
        raise InstallError(f'Runtime concurrency limit for {label} must be "none" or an integer between {lo} and {hi}')
    if isinstance(raw, int):
        if lo <= raw <= hi:
            return raw
    elif isinstance(raw, str):
        token = raw.strip()
        if token.casefold() == 'none':
            return 'none'
        if re.fullmatch(r'-?\d+', token) and lo <= int(token) <= hi:
            return int(token)
    raise InstallError(f'Runtime concurrency limit for {label} must be "none" or an integer between {lo} and {hi}')


def parse_runtime_map(raw):
    return _parse_kv_map(raw, name='runtime_map', flag_hint='--runtime-map (ROLE=RUNTIME_ID)',
                         validate_key=_validate_role_key('runtime_map'), validate_value=_validate_runtime_val)


def parse_model_map(raw):
    return _parse_kv_map(raw, name='model_map', flag_hint='--model-map (ROLE=MODEL)',
                         validate_key=_validate_role_key('model_map'), validate_value=_validate_model_val)


def parse_thinking_map(raw):
    return _parse_kv_map(raw, name='thinking_map', flag_hint='--thinking-map (ROLE=LEVEL)',
                         validate_key=_validate_role_key('thinking_map'), validate_value=_validate_thinking_val)


def parse_runtime_concurrency(raw):
    return _parse_kv_map(raw, name='runtime_concurrency', flag_hint='--runtime-concurrency (RUNTIME_ID=LIMIT|none)',
                         validate_key=_validate_nonempty_id('runtime_concurrency'), validate_value=_parse_runtime_limit)


def parse_max_concurrent_tasks(raw):
    if raw is None:
        return None
    lo, hi = MAX_CONCURRENT_TASKS_RANGE
    if isinstance(raw, bool):
        raise InstallError(f'max_concurrent_tasks must be an integer between {lo} and {hi}')
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str) and re.fullmatch(r'-?\d+', raw.strip()):
        value = int(raw.strip())
    else:
        raise InstallError(f'max_concurrent_tasks must be an integer between {lo} and {hi}')
    if not (lo <= value <= hi):
        raise InstallError(f'max_concurrent_tasks must be between {lo} and {hi} (got {value})')
    return value


def check_cli_version(args=None):
    return mcli.check_cli_version(mcli.MIN_CLI_VERSION, error_cls=InstallError)


def resolve_runtimes(args, existing_agents, valid_runtime_ids):
    overrides = parse_runtime_map(getattr(args, 'runtime_map', None))
    if args.runtime_id.strip() not in valid_runtime_ids or any(rt not in valid_runtime_ids for rt in overrides.values()):
        raise InstallError('Runtime ID not found in the selected workspace')
    if getattr(args, 'preserve_existing_runtimes', False):
        for stem, (label, _, _) in args.catalog.agents.items():
            if stem in overrides:
                continue
            item = existing_agents.get(label.casefold())
            if item is None:
                continue
            existing_rt = item.get('runtime_id')
            if existing_rt is None:
                existing_rt = object_response(cli(args, ['agent', 'get', id_value(item)]), 'agent').get('runtime_id')
            existing_rt = str(existing_rt or '').strip()
            if not existing_rt or existing_rt not in valid_runtime_ids:
                raise InstallError(f'Cannot preserve unknown or missing runtime ID for {label}; pass an explicit runtime')
            overrides[stem] = existing_rt
    return overrides


def _extract_revision(item, name):
    if not isinstance(item, dict) or item.get('revision') is None:
        return None
    rev = item['revision']
    if isinstance(rev, bool) or not isinstance(rev, int) or rev <= 0:
        raise InstallError(f'Invalid skill revision for {name}: {rev!r}')
    return rev


def _advance_revision(current_rev, response=None):
    if isinstance(response, dict) and response.get('revision') is not None:
        rev = response['revision']
        if isinstance(rev, bool) or not isinstance(rev, int) or rev <= 0:
            raise InstallError(f'Invalid skill revision in CLI response: {rev!r}')
        return rev
    return (current_rev + 1) if current_rev is not None else None


def local_skill_source(name, manifest=None):
    raw_files = prepare.skill_files(ROOT, name)
    if manifest is not None and name in manifest.get('skills', {}):
        expected = manifest['skills'][name]['files']
        actual = {p: {'sha256': prepare.digest(c), 'bytes': len(c)} for p, c in raw_files.items()}
        if actual != expected:
            raise InstallError(f'Local skill source {name} changed after bundle preparation')
    decoded = {p: c.decode('utf-8') for p, c in raw_files.items()}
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
        if item['path'] in remote_files:
            raise InstallError(f'Cannot verify skill {name}: duplicate file paths')
        remote_files[item['path']] = item
    desc_mismatch = ('description' in info and info['description'] is not None and info['description'] != description)
    needs_skill_update = (info['content'] != entrypoint) or desc_mismatch
    files_to_upsert = [
        p for p in sorted(local_files)
        if p not in remote_files or remote_files[p]['content'] != local_files[p]
    ]
    files_to_delete = [
        (p, id_value(remote_files[p]) if require_delete_ids else remote_files[p].get('id'))
        for p in sorted(remote_files)
        if p not in local_files
    ]
    return {
        'info': info,
        'revision': rev,
        'description': description,
        'needs_skill_update': needs_skill_update,
        'files_to_upsert': files_to_upsert,
        'files_to_delete': files_to_delete,
    }


def _skill_version(info):
    # inspect_skill_diff has validated each file and rejected duplicate paths.
    return {**info, 'files': {item['path']: item for item in info['files']}}


def verify_skill(args, name, skill_id, manifest=None):
    diff = inspect_skill_diff(args, name, skill_id, manifest, require_delete_ids=False)
    if diff['needs_skill_update'] or diff['files_to_upsert'] or diff['files_to_delete']:
        raise InstallError(f'Skill {name} contents differ from the local skill source')


def _create_skill(args, name, manifest):
    description, _, local_files = local_skill_source(name, manifest)
    entrypoint_rel = f'skills/{name}/SKILL.md'
    prepare.checked_path(ROOT, entrypoint_rel)
    created = object_response(
        cli(args, ['skill', 'create', '--name', name, '--description', description, '--content-file', entrypoint_rel]),
        'skill',
    )
    skill_id = id_value(created)
    rev = _extract_revision(created, name)
    for relpath in sorted(local_files):
        file_rel = f'skills/{name}/{relpath}'
        prepare.checked_path(ROOT, file_rel)
        cmd = ['skill', 'files', 'upsert', skill_id, '--path', relpath, '--content-file', file_rel]
        if rev is not None:
            cmd += ['--base-revision', str(rev)]
        rev = _advance_revision(rev, object_response(cli(args, cmd), 'file'))
    return skill_id


def _apply_skill_diff(args, name, skill_id, diff):
    rev = diff['revision']
    changed = False

    def write(cmd, json_output=True):
        nonlocal changed
        if rev is not None:
            cmd += ['--base-revision', str(rev)]
        try:
            response = cli(args, cmd, json_output=json_output)
        except PermissionDenied as error:
            if changed:
                raise InstallError(f'Shared skill {name} ({skill_id}) partially updated. '
                                   f'Inspect it before retrying. {error}') from error
            raise
        changed = True
        return response

    # Publish resources before instructions that depend on them. Retire old files last.
    for relpath in diff['files_to_upsert']:
        file_rel = f'skills/{name}/{relpath}'
        prepare.checked_path(ROOT, file_rel)
        cmd = ['skill', 'files', 'upsert', skill_id, '--path', relpath, '--content-file', file_rel]
        rev = _advance_revision(rev, object_response(write(cmd), 'file'))
    if diff['needs_skill_update']:
        entrypoint_rel = f'skills/{name}/SKILL.md'
        prepare.checked_path(ROOT, entrypoint_rel)
        cmd = ['skill', 'update', skill_id, '--description', diff['description'], '--content-file', entrypoint_rel]
        updated = object_response(write(cmd), 'skill')
        if id_value(updated) != skill_id:
            raise InstallError(f'Overwritten skill {name} returned a different ID; inspect existing bindings')
        rev = _advance_revision(rev, updated)
    for _relpath, file_id in diff['files_to_delete']:
        write(['skill', 'files', 'delete', skill_id, file_id], json_output=False)
        rev = _advance_revision(rev)


def id_value_for_binding(item):
    value = item.get('skill_id', item.get('id'))
    if not isinstance(value, (str, int)) or not str(value):
        raise InstallError('Cannot identify an attached skill in read-back')
    return str(value)


def ids_from_bindings(items):
    return {id_value_for_binding(item) for item in items}


def agent_is_public_to_workspace(details):
    mode = details.get('permission_mode')
    targets = details.get('invocation_targets')
    flag = details.get('public_to_workspace')
    visibility = details.get('visibility')
    if mode is not None and mode != 'public_to':
        return False
    if flag is not None and flag is not True:
        return False
    if targets is not None and not (
        isinstance(targets, list) and any(isinstance(i, dict) and i.get('target_type') == 'workspace' for i in targets)
    ):
        return False
    if mode is None and flag is None and targets is None:
        return visibility == 'workspace'
    return not (visibility is not None and visibility != 'workspace' and targets is None and flag is None)


def runtime_for(args, role):
    return getattr(args, 'runtime_map', {}).get(role, args.runtime_id)


def model_for(args, role):
    raw = getattr(args, 'model_map', None)
    return (raw if isinstance(raw, dict) else parse_model_map(raw)).get(role)


def thinking_for(args, role):
    raw = getattr(args, 'thinking_map', None)
    return (raw if isinstance(raw, dict) else parse_thinking_map(raw)).get(role)


def max_concurrent_tasks_for(args):
    raw = getattr(args, 'max_concurrent_tasks', None)
    return raw if (raw is None or (isinstance(raw, int) and not isinstance(raw, bool))) else parse_max_concurrent_tasks(raw)


def agent_option_mismatches(args, details, stem, label):
    mismatches = []
    if getattr(args, 'public_to_workspace', False) and not agent_is_public_to_workspace(details):
        mismatches.append(f'workspace invocation permissions for {label}')
    expected_model = model_for(args, stem)
    if expected_model is not None and details.get('model') != expected_model:
        mismatches.append(f'model for {label} (expected {expected_model!r}, got {details.get("model")!r})')
    expected_thinking = thinking_for(args, stem)
    if expected_thinking is not None and details.get('thinking_level') != expected_thinking:
        mismatches.append(f'thinking_level for {label} (expected {expected_thinking!r}, got {details.get("thinking_level")!r})')
    expected_tasks = max_concurrent_tasks_for(args)
    actual_tasks = details.get('max_concurrent_tasks')
    if expected_tasks is not None and (isinstance(actual_tasks, bool) or actual_tasks != expected_tasks):
        mismatches.append(f'max_concurrent_tasks for {label} (expected {expected_tasks}, got {actual_tasks!r})')
    return mismatches


def agent_option_flags(args, stem):
    flags = ['--permission-mode', 'public_to', '--public-to-workspace'] if getattr(args, 'public_to_workspace', False) else []
    if (model := model_for(args, stem)) is not None:
        flags += ['--model', model]
    if (thinking := thinking_for(args, stem)) is not None:
        flags += ['--thinking-level', thinking]
    if (max_tasks := max_concurrent_tasks_for(args)) is not None:
        flags += ['--max-concurrent-tasks', str(max_tasks)]
    return flags


def prompt_for(args, role):
    base = (ROOT / args.catalog.output / 'agents' / (role + '.md')).read_text(encoding='utf-8')
    context = getattr(args, 'runtime_context', {}).get(runtime_for(args, role), '')
    return base + ('\n' + context + '\n' if context else '')


def runtime_footer(instructions):
    """Keep setup's final host-specific line attached to the same remote agent."""
    if RUNTIME_CONTEXT_PREFIX not in instructions:
        return ''
    prefix, marker, suffix = instructions.partition('\n' + RUNTIME_CONTEXT_PREFIX)
    if not marker or RUNTIME_CONTEXT_PREFIX in prefix + suffix or '\n' in suffix.rstrip('\n'):
        raise InstallError('Ambiguous runtime context in the existing agent instructions')
    return marker + suffix


def verify_preserved(before, after):
    for name in sorted(before.keys() | after.keys()):
        if before.get(name) != after.get(name):
            raise InstallError(f'Protected configuration changed during content refresh for {name}')


def verify_agent(args, stem, agent_id, skill_ids, check_description=True):
    label, skills, description = args.catalog.agents[stem]
    prompt = prompt_for(args, stem)
    details = object_response(cli(args, ['agent', 'get', agent_id]), 'agent')
    if (id_value(details) != agent_id or details.get('name') != label or details.get('instructions') != prompt
            or str(details.get('runtime_id', '')) != runtime_for(args, stem)):
        raise InstallError(f'Cannot verify name, instructions and runtime for {label}')
    if check_description and details.get('description') != description:
        raise InstallError(f'Cannot verify description for {label}')
    if details.get('archived') or details.get('is_archived') or details.get('archived_at'):
        raise InstallError(f'Cannot use archived agent {label}')
    mismatches = agent_option_mismatches(args, details, stem, label)
    if mismatches:
        raise InstallError('Cannot verify ' + '; '.join(mismatches))
    actual = ids_from_bindings(collection(cli(args, ['agent', 'skills', 'list', agent_id]), 'skills'))
    if actual != {skill_ids[s] for s in skills}:
        raise InstallError(f'Unexpected skill bindings for {label}')
    return actual


def runtime_concurrency_matches(runtime_item, expected):
    actual = runtime_item.get('max_concurrent_tasks')
    return (actual is None) if expected == 'none' else (not isinstance(actual, bool) and actual == expected)


def _verify_squad_owner(detail, squad_id, target_name, lead_id):
    if id_value(detail) != squad_id or detail.get('name') != target_name:
        raise InstallError(f'Cannot confirm identity of existing squad {target_name}')
    if detail.get('archived_at') or detail.get('archived') or detail.get('is_archived'):
        raise InstallError(f'Cannot update archived squad {target_name}')
    if not lead_id or str(detail.get('leader_id', '')) != lead_id:
        raise InstallError(f'Cannot update {target_name}: its leader does not match the selected Lead. '
                           'Check both prefixes and verify any intended leader migration separately.')


def _inspect_squad(args, target_name, existing_squads, lead_id):
    if target_name.casefold() not in existing_squads:
        return None, None, []
    item = existing_squads[target_name.casefold()]
    if item['name'] != target_name:
        raise InstallError(f'Existing squad name differs in case: {item["name"]}; cannot safely update {target_name}')
    squad_id = id_value(item)
    detail = object_response(cli(args, ['squad', 'get', squad_id]), 'squad')
    _verify_squad_owner(detail, squad_id, target_name, lead_id)
    members = collection(cli(args, ['squad', 'member', 'list', squad_id]), 'members')
    agent_ids, human_ids = [], []
    for member in members:
        if member.get('member_type') not in ('agent', 'member'):
            raise InstallError('Cannot safely update squad with unknown member type')
        mid = member.get('member_id')
        if not isinstance(mid, (str, int)) or not str(mid):
            raise InstallError('Cannot safely identify squad member')
        if member['member_type'] == 'agent':
            agent_ids.append(str(mid))
        else:
            if not isinstance(member.get('role'), str):
                raise InstallError('Cannot safely verify existing human squad member role')
            human_ids.append(str(mid))
    if len(set(agent_ids)) != len(agent_ids):
        raise InstallError('Cannot safely update squad with duplicate agent members')
    if len(set(human_ids)) != len(human_ids):
        raise InstallError('Cannot safely update squad with duplicate human members')
    return squad_id, detail, members


def _squad_needs_update(profile_key, target_name, squad_detail, current_members, agent_ids, instructions):
    profile = prepare.SQUADS[profile_key]
    lead_id = agent_ids.get('lead')
    if not lead_id or any(stem not in agent_ids for stem in profile['members']):
        return True
    if (squad_detail.get('instructions') != instructions or squad_detail.get('name') != target_name
            or str(squad_detail.get('leader_id', '')) != lead_id or squad_detail.get('handoff_mode') != SQUAD_HANDOFF_MODE):
        return True
    selected_ids = {agent_ids[stem] for stem in ('lead', *profile['members'])}
    agent_members = [m for m in current_members if m.get('member_type') == 'agent']
    if any(str(m.get('member_id', '')) not in selected_ids for m in agent_members):
        return True
    for stem in profile['members']:
        role = SPECS[stem][2]
        matches = [m for m in agent_members if str(m.get('member_id', '')) == agent_ids[stem]]
        if len(matches) != 1 or matches[0].get('role') != role:
            return True
    return False


def _sync_squad(args, profile_key, target_name, squad_entry, agents, instructions):
    squad_id, squad_detail, current_members = squad_entry
    profile = prepare.SQUADS[profile_key]
    updating = squad_id is not None
    if not updating:
        squad = object_response(cli(args, ['squad', 'create', '--name', target_name, '--leader', agents['lead']]), 'squad')
        squad_id = id_value(squad)
        print(f'Created squad {target_name}: {squad_id}', flush=True)
    update_cmd = ['squad', 'update', squad_id, '--instructions', instructions, '--handoff-mode', SQUAD_HANDOFF_MODE]
    if updating:
        # Provisioning may take time. Never reassign a squad that moved to another team.
        live = object_response(cli(args, ['squad', 'get', squad_id]), 'squad')
        _verify_squad_owner(live, squad_id, target_name, agents['lead'])
    if (not updating
            or instructions != squad_detail.get('instructions')
            or squad_detail.get('handoff_mode') != SQUAD_HANDOFF_MODE):
        cli(args, update_cmd)
    if updating:
        selected_ids = {agents[stem] for stem in ('lead', *profile['members'])}
        for member in current_members:
            mid = str(member['member_id'])
            if member['member_type'] == 'agent' and mid not in selected_ids:
                cli(args, ['squad', 'member', 'remove', squad_id, '--member-id', mid, '--type', 'agent'])
    for stem in profile['members']:
        role = SPECS[stem][2]
        existing = next((m for m in current_members if m.get('member_type') == 'agent' and str(m.get('member_id', '')) == agents[stem]), None)
        if existing is None:
            cli(args, ['squad', 'member', 'add', squad_id, '--member-id', agents[stem], '--type', 'agent', '--role', role])
        elif existing.get('role') != role:
            cli(args, ['squad', 'member', 'set-role', squad_id, '--member-id', agents[stem], '--member-type', 'agent', '--role', role])
    detail = object_response(cli(args, ['squad', 'get', squad_id]), 'squad')
    if (id_value(detail) != squad_id or detail.get('name') != target_name or detail.get('instructions') != instructions
            or str(detail.get('leader_id', '')) != agents['lead'] or detail.get('handoff_mode') != SQUAD_HANDOFF_MODE):
        raise InstallError(f'Cannot verify squad {target_name} identity, instructions, leader, and handoff_mode')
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
    if updating:
        before_humans = {(str(m['member_id']), m['role']) for m in current_members if m['member_type'] == 'member'}
        after_humans = [(str(m.get('member_id', '')), m.get('role')) for m in members if m['member_type'] == 'member']
        if any(not mid or not isinstance(role, str) for mid, role in after_humans):
            raise InstallError('Cannot verify human squad members or their roles')
        if len(after_humans) != len(before_humans) or set(after_humans) != before_humans:
            raise InstallError('Human squad members or their roles changed during installation')


def plan_workspace(args, profiles, *, manifest=None, check_only=False):
    """Single-pass read-only preflight returning diffs, snapshot data, and drift checks."""
    content_only = getattr(args, 'content_only', False)
    if getattr(args, 'skip_uneditable_skills', False):
        if content_only or check_only:
            raise InstallError('--skip-uneditable-skills cannot be used with --content-only or --doctor')
        if not args.update_existing:
            raise InstallError('--skip-uneditable-skills requires --update-existing')
    if not profiles or not all(p in prepare.SQUADS for p in profiles) or len(profiles) != len(set(profiles)):
        raise InstallError('Squad profiles must name unique known presets')
    if len(profiles) > 1 and getattr(args, 'squad_name', None) is not None:
        raise InstallError('--squad-name cannot be combined with multiple profiles')
    catalog = args.catalog
    squad_targets = [(p, catalog.squad_name(p, args.squad_name)) for p in profiles]
    if not args.workspace_id.strip() or (not content_only and not args.runtime_id.strip()):
        raise InstallError('Workspace and runtime IDs must be nonempty')
    if getattr(args, 'preserve_existing_runtimes', False) and not (args.update_existing or check_only):
        raise InstallError('--preserve-existing-runtimes requires --update-existing')

    work_args = copy.copy(args)
    work_args.runtime_id = args.runtime_id.strip()
    work_args.model_map = parse_model_map(getattr(args, 'model_map', None))
    work_args.thinking_map = parse_thinking_map(getattr(args, 'thinking_map', None))
    work_args.max_concurrent_tasks = parse_max_concurrent_tasks(getattr(args, 'max_concurrent_tasks', None))
    work_args.runtime_concurrency = parse_runtime_concurrency(getattr(args, 'runtime_concurrency', None))
    parse_runtime_map(getattr(args, 'runtime_map', None))

    check_cli_version(work_args)
    if manifest is None:
        manifest = prepare_bundle(work_args)

    runtimes = collection(cli(work_args, ['runtime', 'list']), 'runtimes')
    runtimes_by_id = {id_value(item): item for item in runtimes}
    valid_runtime_ids = set(runtimes_by_id)
    if any(rt_id not in valid_runtime_ids for rt_id in work_args.runtime_concurrency):
        raise InstallError('Runtime ID in runtime_concurrency not found in the selected workspace')

    existing_agents = matching_objects(
        collection(cli(work_args, ['agent', 'list', '--include-archived']), 'agents'),
        [label for label, _, _ in catalog.agents.values()], 'Agent',
    )
    existing_squads = matching_objects(
        collection(cli(work_args, ['squad', 'list']), 'squads'),
        [name for _, name in squad_targets], 'Squad',
    )
    existing_skills = matching_objects(collection(cli(work_args, ['skill', 'list']), 'skills'), SKILLS, 'Skill')
    if content_only:
        work_args.runtime_map = {}
    else:
        work_args.runtime_map = resolve_runtimes(work_args, existing_agents, valid_runtime_ids)

    if not work_args.update_existing and not check_only:
        collisions = [f'agent: {label}' for label, _, _ in catalog.agents.values() if label.casefold() in existing_agents]
        collisions += [f'squad: {name}' for _, name in squad_targets if name.casefold() in existing_squads]
        if collisions:
            raise InstallError('Existing names found; no workspace changes made: ' + ', '.join(collisions))

    snapshot = {'workspace': work_args.workspace_id, 'prefix': catalog.prefix, 'squad_prefix': catalog.squad_prefix,
                'agents': [], 'skills': [], 'squads': [], 'runtimes': []}
    drifts = []
    protected, prompts, notices = {}, {}, []

    skills_to_create, skills_to_update, skills_unchanged = [], {}, {}
    skill_diffs = {}
    for name in SKILLS:
        item = existing_skills.get(name.casefold())
        if item is None:
            skills_to_create.append(name)
            drifts.append(f'Missing skill: {name}')
            continue
        if item['name'] != name:
            raise InstallError(f'Existing skill name differs in case: {item["name"]}; cannot safely use {name}')
        skill_id = id_value(item)
        diff = inspect_skill_diff(work_args, name, skill_id, manifest, require_delete_ids=not check_only)
        info = diff['info']
        if content_only:
            protected[f'skill:{name}'] = skill_id
            if diff['files_to_delete']:
                paths = ', '.join(path for path, _ in diff['files_to_delete'])
                raise InstallError(f'Content-only refresh cannot delete remote files from {name}: {paths}')
            if diff['revision'] is None and (diff['needs_skill_update'] or diff['files_to_upsert']):
                raise InstallError(f'Missing base revision for skill {name}')
        snapshot['skills'].append({k: info[k] for k in ('id', 'name', 'description', 'revision', 'content', 'files') if k in info})
        if diff['needs_skill_update'] or diff['files_to_upsert'] or diff['files_to_delete']:
            if not work_args.update_existing and not check_only:
                raise InstallError(f'Existing shared skill {name} differs. Review the workspace-wide impact '
                                   'before using --update-existing.')
            skills_to_update[name] = skill_id
            skill_diffs[name] = diff
            drifts.append(f'Skill {name} contents differ from the local skill source')
        else:
            skills_unchanged[name] = skill_id

    existing_skill_ids = {**skills_unchanged, **skills_to_update}
    agents_to_create, agents_to_update, agents_unchanged = [], {}, {}
    original_bindings = {}
    for stem, (label, req_skills, description) in catalog.agents.items():
        item = existing_agents.get(label.casefold())
        if item is None:
            agents_to_create.append(stem)
            drifts.append(f'Missing role: {label}')
            continue
        if item['name'] != label:
            raise InstallError(f'Existing agent name differs in case: {item["name"]}; cannot safely reuse {label}')
        agent_id = id_value(item)
        detail = object_response(cli(work_args, ['agent', 'get', agent_id]), 'agent')
        if id_value(detail) != agent_id or detail.get('name') != label:
            raise InstallError(f'Cannot confirm identity of existing agent {label}')
        if detail.get('archived') or detail.get('is_archived') or detail.get('archived_at'):
            raise InstallError(f'Cannot update archived agent {label}')
        raw_bindings = cli(work_args, ['agent', 'skills', 'list', agent_id])
        bindings = collection(raw_bindings, 'skills')
        original_bindings[stem] = ids_from_bindings(bindings)
        saved = {k: detail[k] for k in ('id', 'name', 'description', 'instructions', 'runtime_id', 'model',
                                        'thinking_level', 'max_concurrent_tasks', 'permission_mode',
                                        'invocation_targets', 'visibility') if k in detail}
        saved['skills'] = raw_bindings
        snapshot['agents'].append(saved)

        prompt = prompt_for(work_args, stem)
        required_ids = {existing_skill_ids[s] for s in req_skills if s in existing_skill_ids}
        bindings_ok = (len(required_ids) == len(req_skills)) and (original_bindings[stem] == required_ids)
        if content_only:
            footer = runtime_footer(detail.get('instructions') or '')
            prompts[stem] = prompt + footer
            protected[f'agent:{label}'] = {
                **{k: detail.get(k) for k in (
                    'id', 'description', 'model', 'runtime_id', 'runtime_config', 'runtime_mode',
                    'runtime_bound', 'custom_args', 'thinking_level', 'service_tier', 'max_concurrent_tasks',
                    'permission_mode', 'visibility', 'public_to_workspace', 'invocation_targets',
                    'disabled_runtime_skills', 'has_custom_env', 'custom_env_key_count',
                )},
                'footer': footer,
                'bindings': sorted((id_value_for_binding(b), b.get('enabled', True)) for b in bindings),
            }
            if not bindings_ok or any(b.get('enabled') is False for b in bindings):
                notices.append(f'Preserving non-catalog skill bindings for {label}')
            if detail.get('instructions') == prompts[stem]:
                agents_unchanged[stem] = agent_id
            else:
                agents_to_update[stem] = agent_id
                drifts.append(f'Agent instructions differ: {label}')
            continue
        mismatches = agent_option_mismatches(work_args, detail, stem, label)
        if (detail.get('instructions') == prompt and detail.get('description') == description
                and str(detail.get('runtime_id', '')) == runtime_for(work_args, stem)
                and not mismatches and bindings_ok):
            agents_unchanged[stem] = agent_id
        else:
            agents_to_update[stem] = agent_id
            if mismatches:
                drifts.append('Cannot verify ' + '; '.join(mismatches))
            else:
                drifts.append(f'Agent configuration differs: {label}')

    all_existing_agents = {**agents_unchanged, **agents_to_update}
    if len(set(all_existing_agents.values())) != len(all_existing_agents):
        raise InstallError('Different agent names resolved to the same ID; cannot safely reuse')

    runtime_concurrency_to_update = {}
    for rt_id, limit in work_args.runtime_concurrency.items():
        if not runtime_concurrency_matches(runtimes_by_id[rt_id], limit):
            runtime_concurrency_to_update[rt_id] = limit
            drifts.append(f'Runtime concurrency differs for {rt_id}')

    if content_only:
        runtime_targets = {str(a['runtime_id']) for a in snapshot['agents'] if a.get('runtime_id')}
    else:
        runtime_targets = {runtime_for(work_args, r).strip() for r in SPECS} | set(work_args.runtime_concurrency)
    for rt_id in sorted(runtime_targets & valid_runtime_ids):
        rt = runtimes_by_id[rt_id]
        saved_rt = {k: rt[k] for k in ('id', 'name') if k in rt}
        saved_rt['max_concurrent_tasks'] = rt.get('max_concurrent_tasks')
        snapshot['runtimes'].append(saved_rt)
        if content_only:
            protected[f'runtime:{rt_id}'] = {k: rt.get(k) for k in (
                'name', 'provider', 'daemon_id', 'runtime_mode', 'profile_id', 'max_concurrent_tasks', 'visibility',
            )}

    squads_to_create, squads_to_update, squads_unchanged = [], [], []
    for profile_key, target_name in squad_targets:
        instructions = (ROOT / catalog.output / manifest['squads'][profile_key]['instructions']).read_text(encoding='utf-8')
        prompts[profile_key] = instructions
        squad_id, detail, members = _inspect_squad(
            work_args, target_name, existing_squads, all_existing_agents.get('lead'))
        if squad_id is None:
            squads_to_create.append((profile_key, target_name, (None, None, [])))
            drifts.append(f'Missing squad: {target_name}')
            continue
        saved_sq = {k: detail[k] for k in ('id', 'name', 'instructions', 'leader_id', 'handoff_mode') if k in detail}
        saved_sq['members'] = members
        snapshot['squads'].append(saved_sq)
        if content_only:
            protected[f'squad:{target_name}'] = {
                'id': squad_id, 'leader_id': detail['leader_id'],
                'members': sorted((m['member_type'], str(m['member_id']), m.get('role')) for m in members),
            }
            needs_update = detail.get('instructions') != instructions or detail.get('handoff_mode') != SQUAD_HANDOFF_MODE
        else:
            needs_update = _squad_needs_update(profile_key, target_name, detail, members, all_existing_agents, instructions)
        if needs_update:
            squads_to_update.append((profile_key, target_name, (squad_id, detail, members)))
            drift = f'Squad configuration differs: {target_name}'
            if detail.get('handoff_mode') != SQUAD_HANDOFF_MODE:
                drift += f' (handoff_mode={detail.get("handoff_mode")!r}, expected {SQUAD_HANDOFF_MODE})'
            drifts.append(drift)
        else:
            squads_unchanged.append((profile_key, target_name, (squad_id, detail, members)))

    if content_only and (skills_to_create or agents_to_create or squads_to_create):
        missing = [*skills_to_create, *(catalog.agents[role][0] for role in agents_to_create),
                   *(name for _, name, _ in squads_to_create)]
        raise InstallError('Content-only refresh requires existing objects. Missing: ' + ', '.join(missing))
    has_mutations = bool(
        skills_to_create or skills_to_update or agents_to_create or agents_to_update
        or runtime_concurrency_to_update or squads_to_create or squads_to_update
    )
    return {
        'args': work_args,
        'protected': protected,
        'prompts': prompts,
        'notices': notices,
        'profiles': list(profiles),
        'squad_targets': squad_targets,
        'manifest': manifest,
        'skills_to_create': skills_to_create,
        'skills_to_update': skills_to_update,
        'skills_unchanged': skills_unchanged,
        'skill_diffs': skill_diffs,
        'skipped_skills': {},
        'agents_to_create': agents_to_create,
        'agents_to_update': agents_to_update,
        'agents_unchanged': agents_unchanged,
        'original_bindings': original_bindings,
        'runtime_concurrency_to_update': runtime_concurrency_to_update,
        'squads_to_create': squads_to_create,
        'squads_to_update': squads_to_update,
        'squads_unchanged': squads_unchanged,
        'snapshot': snapshot,
        'drifts': drifts,
        'has_mutations': has_mutations,
    }


def print_plan(plan):
    args = plan['args']
    print(f'Profile: {args.profile or "CLI default"}\nWorkspace: {args.workspace_id}')
    specs = args.catalog.agents
    print(f'Agent prefix: {args.catalog.prefix or "(none)"}')
    print(f'Squad prefix: {args.catalog.squad_prefix or "(none)"}')
    if plan['skills_to_update']:
        print('Shared skill updates affect all teams using them: ' + ', '.join(plan['skills_to_update']))
    if getattr(args, 'content_only', False):
        print('Content only. Keeping models, runtimes, bindings, access and membership.')
        for notice in plan['notices']:
            print(notice)
        print('agents to update: ' + (', '.join(specs[role][0] for role in plan['agents_to_update']) or 'none'))
        print('Squads to update (direct): ' + (', '.join(name for _, name, _ in plan['squads_to_update']) or 'none'))
    else:
        print(f'Runtime: {args.runtime_id}')
        non_default = {s: runtime_for(args, s) for s in SPECS if runtime_for(args, s) != args.runtime_id}
        if non_default:
            print('Runtime overrides: ' + ', '.join(f'{specs[s][0]}={rt}' for s, rt in non_default.items()))
        if args.model_map:
            print('Model overrides: ' + ', '.join(f'{specs[s][0]}={args.model_map[s]}' for s in SPECS if s in args.model_map))
        if args.thinking_map:
            print('Thinking overrides: ' + ', '.join(f'{specs[s][0]}={args.thinking_map[s]}' for s in SPECS if s in args.thinking_map))
        if args.max_concurrent_tasks is not None:
            print(f'Agent max concurrent tasks: {args.max_concurrent_tasks}')
        if args.runtime_concurrency:
            print('Runtime concurrency: ' + ', '.join(f'{rt}={lim}' for rt, lim in args.runtime_concurrency.items()))
        if getattr(args, 'public_to_workspace', False):
            print('Agent permissions: public_to (--public-to-workspace)')
    print('Squads: ' + ', '.join(f'{name} ({key})' for key, name in plan['squad_targets']))
    print(f'Squad handoff mode: {SQUAD_HANDOFF_MODE}')
    if getattr(args, 'skip_uneditable_skills', False):
        print('On update permission denial, keep the existing shared skill only if read-back confirms no change.')
    print(
        f'Plan summary: skills create={len(plan["skills_to_create"])} update={len(plan["skills_to_update"])} unchanged={len(plan["skills_unchanged"])}; '
        f'agents create={len(plan["agents_to_create"])} update={len(plan["agents_to_update"])} unchanged={len(plan["agents_unchanged"])}; '
        f'squads create={len(plan["squads_to_create"])} update={len(plan["squads_to_update"])} unchanged={len(plan["squads_unchanged"])}'
    )


def _apply_content(plan):
    args = plan['args']
    for name, skill_id in plan['skills_to_update'].items():
        local_skill_source(name, plan['manifest'])
        _apply_skill_diff(args, name, skill_id, plan['skill_diffs'][name])
        print(f'Updated skill {name}', flush=True)

    for kind, updates in (
        ('agent', plan['agents_to_update'].items()),
        ('squad', ((key, entry[0]) for key, _, entry in plan['squads_to_update'])),
    ):
        originals = {id_value(obj): obj for obj in plan['snapshot'][kind + 's']}
        for key, object_id in updates:
            original = originals[object_id]
            live = object_response(cli(args, [kind, 'get', object_id]), kind)
            if any(live.get(k) != original.get(k) for k in ('id', 'name', 'instructions', 'leader_id', 'runtime_id')):
                raise InstallError(f'{kind} {key} changed after preflight')
            command = [kind, 'update', object_id, '--instructions', plan['prompts'][key]]
            if kind == 'squad':
                command += ['--handoff-mode', SQUAD_HANDOFF_MODE]
            cli(args, command)
            print(f'Updated {kind} instructions for {key}', flush=True)

    after = plan_workspace(args, plan['profiles'], manifest=plan['manifest'], check_only=True)
    verify_preserved(plan['protected'], after['protected'])
    if after['drifts'] or after['prompts'] != plan['prompts']:
        raise InstallError('Content read-back failed: ' + '; '.join(after['drifts']))
    print('Content read-back passed. Models, runtimes, bindings and rosters preserved.')


def apply_workspace(plan):
    args = plan['args']
    manifest = plan['manifest']
    if not plan['has_mutations']:
        print('Workspace already up to date; zero changes applied.')
        return
    if getattr(args, 'content_only', False):
        return _apply_content(plan)

    print('Installing; completed objects are listed below for recovery if interrupted.', flush=True)
    skill_ids = dict(plan['skills_unchanged'])
    for name in plan['skills_to_create']:
        skill_id = _create_skill(args, name, manifest)
        skill_ids[name] = skill_id
        print(f'Created skill {name}: {skill_id}', flush=True)
        verify_skill(args, name, skill_id, manifest)
    for name, skill_id in plan['skills_to_update'].items():
        diff = plan['skill_diffs'][name]
        skill_ids[name] = skill_id
        try:
            _apply_skill_diff(args, name, skill_id, diff)
        except PermissionDenied as error:
            if not getattr(args, 'skip_uneditable_skills', False):
                raise InstallError(f'Could not update shared skill {name} ({skill_id}). {error}') from error
            after = inspect_skill_diff(args, name, skill_id, manifest)['info']
            if _skill_version(after) != _skill_version(diff['info']):
                raise InstallError(f'Shared skill {name} ({skill_id}) changed after preflight. '
                                   'Inspect it before retrying.') from error
            plan['skipped_skills'][name] = {'id': skill_id, 'reason': 'update permission denied'}
            print(f'Skipped shared skill {name} ({skill_id}): update permission denied. '
                  'Agents will use the existing content.', flush=True)
            continue
        print(f'Updated skill {name}: {skill_id}', flush=True)
        verify_skill(args, name, skill_id, manifest)

    agents = dict(plan['agents_unchanged'])
    for stem in plan['agents_to_create']:
        label, skills, description = args.catalog.agents[stem]
        prompt = prompt_for(args, stem)
        obj = object_response(
            cli(args, ['agent', 'create', '--name', label, '--runtime-id', runtime_for(args, stem),
                       '--description', description, '--instructions', prompt, *agent_option_flags(args, stem)]),
            'agent',
        )
        agent_id = agents[stem] = id_value(obj)
        print(f'Created agent {label}: {agent_id}', flush=True)
        cli(args, ['agent', 'skills', 'add', agent_id, '--skill-ids', ','.join(skill_ids[s] for s in skills)])
        verify_agent(args, stem, agent_id, skill_ids)
    for stem, agent_id in plan['agents_to_update'].items():
        label, skills, description = args.catalog.agents[stem]
        prompt = prompt_for(args, stem)
        cli(args, ['agent', 'update', agent_id, '--name', label, '--runtime-id', runtime_for(args, stem),
                   '--description', description, '--instructions', prompt, *agent_option_flags(args, stem)])
        print(f'Updated agent {label}: {agent_id}', flush=True)
        cli(args, ['agent', 'skills', 'set', agent_id, '--skill-ids', ','.join(skill_ids[s] for s in skills)])
        agents[stem] = agent_id
        verify_agent(args, stem, agent_id, skill_ids)

    if plan['runtime_concurrency_to_update']:
        for rt_id, limit in plan['runtime_concurrency_to_update'].items():
            updated_rt = object_response(cli(args, ['runtime', 'concurrency', rt_id, str(limit)]), 'runtime')
            if id_value(updated_rt) != rt_id:
                raise InstallError(f'Runtime concurrency update for {rt_id} returned unexpected ID')
            print(f'Updated runtime concurrency {rt_id}: {limit}', flush=True)
        live_rts = {id_value(r): r for r in collection(cli(args, ['runtime', 'list']), 'runtimes')}
        for rt_id, limit in plan['runtime_concurrency_to_update'].items():
            if rt_id not in live_rts or not runtime_concurrency_matches(live_rts[rt_id], limit):
                raise InstallError(f'Cannot verify runtime concurrency for {rt_id}')

    for profile_key, target_name, squad_entry in (*plan['squads_to_create'], *plan['squads_to_update']):
        _sync_squad(args, profile_key, target_name, squad_entry, agents, plan['prompts'][profile_key])

    if plan['skipped_skills']:
        print('Installation finished with skipped skill updates. Existing versions retained for '
              + ', '.join(plan['skipped_skills']) + '.')
    else:
        print('Installation read-back passed. Test an actual pilot task before relying on agent behavior.')


def sync_profiles(args, profiles):
    plan = plan_workspace(args, profiles)
    print_plan(plan)
    if not getattr(args, 'apply', False):
        print('Preview only: no Multica workspace changes. Add --apply to install.')
        return plan
    apply_workspace(plan)
    return plan


def main(args):
    return sync_profiles(args, [args.squad_profile])


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace-id', required=True, help='Explicit target workspace ID')
    parser.add_argument('--runtime-id', required=True, help='Default runtime ID for reusable agents')
    parser.add_argument('--runtime-map', action='append', default=[], metavar='ROLE=RUNTIME_ID', help='Override runtime ID for a specific role (repeatable)')
    parser.add_argument('--preserve-existing-runtimes', action='store_true', help='Keep existing managed agents current workspace runtime IDs unless overridden via --runtime-map; requires --update-existing')
    parser.add_argument('--model-map', action='append', default=[], metavar='ROLE=MODEL', help='Override model identifier for a specific role (repeatable)')
    parser.add_argument('--thinking-map', action='append', default=[], metavar='ROLE=LEVEL', help='Override reasoning/thinking level for a specific role (repeatable)')
    parser.add_argument('--max-concurrent-tasks', metavar='N', help='Set max concurrent runs per managed agent (1-50)')
    parser.add_argument('--runtime-concurrency', action='append', default=[], metavar='RUNTIME_ID=LIMIT', help='Set or clear a runtime-wide concurrency cap (1-50 or none; repeatable)')
    parser.add_argument('--public-to-workspace', action='store_true', help='Grant all workspace members invocation permission on managed agents')
    parser.add_argument('--profile', help='Configured Multica CLI profile')
    parser.add_argument('--squad-profile', choices=(*prepare.SQUADS, 'all'), default='research-engineering', help='Workflow policy and squad membership')
    add_prefix_options(parser)
    parser.add_argument('--squad-name', help='Custom squad base name, without the squad prefix')
    parser.add_argument('--apply', action='store_true', help='Create or update objects after read-only preflight (default is preview)')
    parser.add_argument('--update-existing', action='store_true', help='Update matching agents, skills and squads in place (unchanged objects perform zero writes)')
    parser.add_argument('--skip-uneditable-skills', action='store_true',
                        help='Keep a shared skill unchanged on update permission denial. Requires --update-existing.')
    args = parser.parse_args()
    args.catalog = Catalog(args.prefix, args.squad_prefix)
    return args


def run(args):
    if args.squad_profile != 'all':
        return main(args)
    return sync_profiles(args, list(prepare.SQUADS))


if __name__ == '__main__':
    try:
        run(parse_args())
    except (InstallError, OSError, ValueError, KeyError) as error:
        print(f'Installation stopped: {error}', file=sys.stderr)
        raise SystemExit(1) from error
