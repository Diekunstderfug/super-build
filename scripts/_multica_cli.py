"""Shared Multica 0.13.0+ CLI transport, JSON unwrapping, locking, and safety helpers."""

from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
MIN_CLI_VERSION = (0, 13, 0)
READ_RETRY_DELAYS = (0.25, 0.75)
SECRET_KEYS = frozenset({'webhook_token', 'webhook_url', 'webhook_path'})
# A local "open /path: permission denied" or an incidental 403 is inconclusive.
_DENIED = re.compile(
    r'(?:\bhttp(?: status)?|^(?:error:\s*)?status(?: code)?)(?:\s*[:=]\s*|\s+)403\b'
    r'|\bonly the skill creator\b'
    r'|^\s*(?:error:\s*)?(?:403\s+)?(?:forbidden|permission denied)(?:$|:|\s+to\b)',
    re.IGNORECASE,
)

_SECRET_TEXT_PATTERNS = (
    (re.compile(r'(?i)(authorization\s*:\s*bearer\s+)\S+'), r'\1[REDACTED]'),
    (re.compile(r'(?i)\b(bearer\s+)\S+'), r'\1[REDACTED]'),
    (re.compile(r'(?i)\b((?:webhook_)?(?:token|secret|password|api[_-]?key)\s*[:=]\s*)\S+'), r'\1[REDACTED]'),
    (re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr|whsec)_[A-Za-z0-9_]{8,}\b'), '[REDACTED]'),
    (re.compile(r'\b(?:sk|mc)_[A-Za-z0-9_-]{16,}\b'), '[REDACTED]'),
    (re.compile(r'(?i)(https?://[^\s]*webhook[^\s]*?[/?&])[^\s"\']+'), r'\1[REDACTED]'),
)


def redact_secrets(value):
    if isinstance(value, dict):
        return {k: redact_secrets(v) for k, v in value.items() if k not in SECRET_KEYS}
    if isinstance(value, list):
        return [redact_secrets(v) for v in value]
    return value


def redact_text(text, max_lines=4, max_chars=400):
    if not text:
        return ''
    cleaned = str(text)
    for pattern, repl in _SECRET_TEXT_PATTERNS:
        cleaned = pattern.sub(repl, cleaned)
    lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
    if not lines:
        return ''
    tail = ' | '.join(lines[-max_lines:])
    return tail[-max_chars:] if len(tail) > max_chars else tail


def check_cli_version(min_version=MIN_CLI_VERSION, *, error_cls=RuntimeError):
    try:
        result = subprocess.run(['multica', 'version'], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise error_cls('Cannot run multica version') from error
    match = re.search(r'\bmultica\s+(\d+)\.(\d+)\.(\d+)', result.stdout)
    ver_str = '.'.join(str(x) for x in min_version)
    if result.returncode or not match:
        raise error_cls(f'Multica CLI {ver_str} or newer is required')
    version = tuple(map(int, match.groups()))
    if version < min_version:
        raise error_cls(
            f'Multica CLI {ver_str} or newer is required (found {version[0]}.{version[1]}.{version[2]})'
        )
    return version


def run_cli(
    command,
    *,
    workspace_id=None,
    profile=None,
    json_output=True,
    read_only=False,
    cwd=ROOT,
    timeout=120,
    redact_json=False,
    error_cls=RuntimeError,
    permission_error_cls=None,
):
    cmd = ['multica']
    if profile:
        cmd += ['--profile', profile]
    if workspace_id:
        cmd += ['--workspace-id', workspace_id]
    cmd += list(command)
    if json_output:
        cmd += ['--output', 'json']
    label = ' '.join(command[:3] if command[:2] in (['skill', 'files'], ['project', 'resource']) else command[:2])
    attempts = 1 + len(READ_RETRY_DELAYS) if read_only else 1
    for attempt in range(attempts):
        try:
            result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as error:
            if attempt + 1 < attempts:
                time.sleep(READ_RETRY_DELAYS[attempt])
                continue
            raise error_cls(f'Cannot run Multica CLI for {label}: {type(error).__name__}') from error
        if result.returncode:
            if attempt + 1 < attempts:
                time.sleep(READ_RETRY_DELAYS[attempt])
                continue
            if permission_error_cls and _DENIED.search(result.stderr.strip()):
                raise permission_error_cls(f'Multica denied permission for {label} (exit {result.returncode})')
            detail = redact_text(result.stderr or result.stdout)
            suffix = f': {detail}' if detail else ''
            raise error_cls(f'Multica command {label} failed (exit {result.returncode}){suffix}')
        if not json_output:
            return result.stdout
        try:
            parsed = json.loads(result.stdout)
        except ValueError as error:
            raise error_cls(f'Unexpected non-JSON response from {label}') from error
        return redact_secrets(parsed) if redact_json else parsed
    raise error_cls(f'Exhausted retries for {label}')


def discover_workspace_id(profile=None, *, cwd=ROOT):
    """Best-effort discovery of default workspace_id from `multica config show`."""
    cmd = ['multica'] + (['--profile', profile] if profile else []) + ['config', 'show', '--output', 'json']
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode or not result.stdout.strip():
        return None
    try:
        data = json.loads(result.stdout)
    except ValueError:
        match = re.search(r'(?i)\bworkspace[_ -]?id\s*[:=]\s*([A-Za-z0-9_-]+)', result.stdout)
        return match.group(1) if match else None
    if isinstance(data, dict):
        for key in ('workspace_id', 'default_workspace_id', 'workspaceId'):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def discover_daemon_status(workspace_id=None, profile=None, *, cwd=ROOT, error_cls=RuntimeError):
    resp = run_cli(
        ['daemon', 'status'],
        workspace_id=workspace_id,
        profile=profile,
        json_output=True,
        read_only=True,
        cwd=cwd,
        timeout=30,
        error_cls=error_cls,
    )
    if not isinstance(resp, dict):
        raise error_cls('Unrecognized daemon status response')
    return resp


def id_value(item, kind='object', *, error_cls=RuntimeError):
    value = item.get('id') if isinstance(item, dict) else None
    if not isinstance(value, (str, int)) or not str(value):
        raise error_cls(f'Expected a nonempty {kind} ID in CLI response')
    return str(value)


def object_response(value, kind, *, error_cls=RuntimeError):
    if isinstance(value, dict):
        if isinstance(value.get('id'), (str, int)) and str(value['id']):
            return value
        for key in (kind, 'data', 'result'):
            if key in value:
                try:
                    return object_response(value[key], kind, error_cls=error_cls)
                except error_cls:
                    pass
    raise error_cls(f'Unrecognized {kind} response: missing object ID')


def collection(value, kind, *, error_cls=RuntimeError):
    if isinstance(value, list) and all(isinstance(item, dict) for item in value):
        return value
    if isinstance(value, dict):
        if value.get('next_cursor') or value.get('nextCursor') or value.get('has_more') or value.get('hasMore'):
            raise error_cls(f'Cannot safely inspect paginated {kind} list')
        matches = [value[k] for k in (kind, 'items', 'data', 'results') if k in value]
        if len(matches) == 1:
            return collection(matches[0], kind, error_cls=error_cls)
    raise error_cls(f'Unrecognized {kind} list response; cannot verify workspace state')


def matching_objects(items, wanted, label, *, error_cls=RuntimeError):
    if any(not isinstance(item.get('name'), str) or not item.get('name') for item in items):
        raise error_cls(f'{label} list contains an item without a name; cannot check collisions')
    wanted_fold = {name.casefold() for name in wanted}
    matches = {}
    for item in items:
        key = item['name'].casefold()
        if key not in wanted_fold:
            continue
        if key in matches:
            raise error_cls(f'Ambiguous existing {label.lower()} name: {item["name"]}')
        matches[key] = item
    return matches


def descriptions_equal(actual, expected):
    if not isinstance(actual, str) or not isinstance(expected, str):
        return False
    return actual.replace('\r\n', '\n').rstrip('\n') == expected.replace('\r\n', '\n').rstrip('\n')


@contextmanager
def file_lock(lock_path, busy_message, *, error_cls=RuntimeError):
    path = Path(lock_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as lock_fp:
        try:
            fcntl.flock(lock_fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise error_cls(busy_message) from error
        yield path


def reject_symlinks(path, label='path', *, error_cls=RuntimeError):
    target = Path(path).expanduser().absolute()
    for part in (target, *target.parents):
        if part.is_symlink():
            raise error_cls(f'Refusing symlink in {label}: {part}')
    return target
