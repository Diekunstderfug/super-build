#!/usr/bin/env python3
"""Deterministic Multica 0.13.0+ collaboration helper for agent runs.

Provides focused primitives:
- preflight: issue + non-self sibling overlap + metadata + open children + 2-call Git + redline/ledger summary
- project-audit: read-only project sweep of quiet issues, visible runs and waits (0.17+)
- state-get / state-set: explicit-type issue metadata KV (hex-SHA safe) + protected-branch & redline locking
- check-redlines: deterministic SHA-256 verification of locked Mandate redline paths
- land: serialized fast-forward landing of the reviewed commit or tree-verified rollback
- ledger: append-only cross-worktree RSI experiment history (multica-rsi-ledger.tsv)
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import time

sys.dont_write_bytecode = True

METADATA_KEY_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_.-]{0,63}$")
STRICT_NUMBER_RE = re.compile(r"^-?(?:0|[1-9]\d*)(?:\.\d+)?$")
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
TERMINAL_CATEGORIES = ("done", "cancelled", "closed")

AUTONOMY_MODES = ("off", "observe", "auto")

STRING_METADATA_KEYS = {
    "autonomy_mode",
    "target_branch",
    "landed_sha",
    "candidate_sha",
    "reviewed_sha",
    "canonical_doc_id",
    "phase",
    "dispatch_comment_id",
    "last_processed_comment_id",
    "redline_paths",
    "redline_digest",
    "output_language",
    "advisor_severity",
    "advisor_last_comment_id",
    "advisor_recommend",
    "advisor_notes",
}
STRING_KEY_SUFFIXES = ("_sha", "_id", "_branch", "_mode", "_ref", "_path", "_url")
INT_METADATA_KEYS = {
    "cycle",
    "auto_cycle_limit",
    "repair_cycles_used",
    "expected_returns",
}
BOOL_METADATA_KEYS = {"key_node_required"}

READ_ONLY_PREFIXES = (
    ("project", "get"),
    ("issue", "list"),
    ("issue", "wakeup", "list"),
    ("issue", "comment", "list"),
    ("issue", "get"),
    ("issue", "runs"),
    ("issue", "metadata", "list"),
    ("issue", "metadata", "get"),
    ("issue", "children"),
)
READ_RETRY_DELAYS = (0.15, 0.45)

IGNORED_REDLINE_DIRS = {"__pycache__"}
IGNORED_REDLINE_SUFFIXES = (".pyc", ".pyo")

LEDGER_COLUMNS = (
    "ts",
    "issue",
    "cycle",
    "status",
    "candidate_sha",
    "landed_sha",
    "metric_delta",
    "hypothesis",
    "note",
    "target_branch",
    "previous_target_sha",
)
LEDGER_STATUSES = ("keep", "no-gain", "invalid", "blocked", "failed", "conflict", "reverted")
DEFAULT_LEDGER_FILENAME = "multica-rsi-ledger.tsv"
DEFAULT_LAND_LOCK_FILENAME = "multica-land.lock"


class CollabError(Exception):
    """Deterministic validation or CLI execution failure."""


def validate_metadata_key(key):
    if not isinstance(key, str) or not METADATA_KEY_RE.fullmatch(key):
        raise CollabError(f"Invalid issue metadata key: {key!r}")
    return key


def normalize_branch_for_policy(branch):
    if not isinstance(branch, str) or not branch.strip() or any(c.isspace() for c in branch.strip()):
        raise CollabError(f"Invalid target_branch: {branch!r}")
    raw = branch.strip()
    cleaned = raw
    for prefix in ("refs/heads/", "refs/remotes/origin/", "origin/"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix):]
    cleaned = cleaned.strip("/")
    if not cleaned:
        raise CollabError(f"Invalid target_branch: {branch!r}")
    low = cleaned.casefold()
    if (
        low in {"main", "master", "head"}
        or low.startswith("prod")
        or low == "release"
        or low.startswith("release/")
    ):
        raise CollabError(
            f"Forbidden target_branch {raw!r}: main, master, prod*, production*, and release/* require explicit human release authority"
        )
    return raw


def infer_typed_value(key, raw_value, explicit_type=None):
    """Return (python_value, multica_type_flag) with hex-SHA float protection."""
    validate_metadata_key(key)
    if explicit_type is not None and explicit_type not in ("string", "number", "bool"):
        raise CollabError(f"Unsupported metadata type {explicit_type!r} for key {key!r}")

    if explicit_type == "string" or (
        explicit_type is None
        and (key in STRING_METADATA_KEYS or key.endswith(STRING_KEY_SUFFIXES))
    ):
        return str(raw_value), "string"

    if explicit_type == "bool" or (explicit_type is None and key in BOOL_METADATA_KEYS):
        if isinstance(raw_value, bool):
            return raw_value, "bool"
        low = str(raw_value).strip().lower()
        if low == "true":
            return True, "bool"
        if low == "false":
            return False, "bool"
        raise CollabError(f"Expected bool ('true' or 'false') for key {key!r}, got {raw_value!r}")

    if key in INT_METADATA_KEYS:
        if isinstance(raw_value, bool):
            raise CollabError(f"Expected non-negative integer for key {key!r}, got bool")
        try:
            text = str(raw_value).strip()
            if not re.fullmatch(r"-?\d+", text):
                raise ValueError(text)
            val = int(text)
        except ValueError as error:
            raise CollabError(f"Expected integer for key {key!r}, got {raw_value!r}") from error
        if val < 0:
            raise CollabError(f"Metadata counter {key!r} cannot be negative ({val})")
        return val, "number"

    if explicit_type == "number":
        if isinstance(raw_value, bool):
            raise CollabError(f"Expected number for key {key!r}, got bool")
        text = str(raw_value).strip()
        if not STRICT_NUMBER_RE.fullmatch(text):
            raise CollabError(f"Invalid decimal number for key {key!r}: {raw_value!r}")
        return (int(text) if "." not in text else float(text)), "number"

    # Generic auto-detection for custom keys: never scientific-sniff hex SHAs like 0123e45.
    if isinstance(raw_value, bool):
        return raw_value, "bool"
    if isinstance(raw_value, (int, float)):
        return raw_value, "number"

    text = str(raw_value)
    if text in ("true", "false"):
        return (text == "true"), "bool"
    if STRICT_NUMBER_RE.fullmatch(text):
        return (int(text) if "." not in text else float(text)), "number"
    return text, "string"


def scalar_type_name(value):
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    return type(value).__name__


def format_metadata_cli_value(value, value_type):
    if value_type == "bool":
        return "true" if bool(value) else "false"
    return str(value)


def parse_set_entry(entry):
    if not isinstance(entry, str) or "=" not in entry:
        raise CollabError(f"Invalid --set entry (expected KEY=VALUE or KEY:TYPE=VALUE): {entry!r}")
    lhs, rhs = entry.split("=", 1)
    if ":" in lhs:
        key, explicit_type = lhs.rsplit(":", 1)
    else:
        key, explicit_type = lhs, None
    key = key.strip()
    value, resolved_type = infer_typed_value(key, rhs, explicit_type=explicit_type)
    return key, value, resolved_type


class MulticaClient:
    def __init__(self, workspace_id=None, profile=None, binary="multica", cwd=None):
        self.binary = binary
        self.prefix = [binary]
        if profile:
            self.prefix += ["--profile", profile]
        if workspace_id:
            self.prefix += ["--workspace-id", workspace_id]
        self.cwd = Path(cwd) if cwd else None

    @staticmethod
    def _is_read_only(command):
        cmd_tuple = tuple(command)
        return any(cmd_tuple[: len(prefix)] == prefix for prefix in READ_ONLY_PREFIXES)

    def run_json(self, command):
        full_cmd = self.prefix + list(command)
        if "--output" not in command:
            full_cmd += ["--output", "json"]
        attempts = 1 + len(READ_RETRY_DELAYS) if self._is_read_only(command) else 1
        for attempt in range(attempts):
            try:
                proc = subprocess.run(
                    full_cmd,
                    cwd=self.cwd,
                    capture_output=True,
                    text=True,
                    timeout=90,
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                if attempt + 1 < attempts:
                    time.sleep(READ_RETRY_DELAYS[attempt])
                    continue
                raise CollabError(
                    f"Cannot execute {' '.join(command[:3])}: {type(error).__name__}"
                ) from error
            if proc.returncode != 0:
                if attempt + 1 < attempts:
                    time.sleep(READ_RETRY_DELAYS[attempt])
                    continue
                raise CollabError(
                    f"Multica command {' '.join(command[:3])} failed (exit {proc.returncode})"
                )
            try:
                data = json.loads(proc.stdout)
            except ValueError as error:
                raise CollabError(
                    f"Non-JSON stdout from {' '.join(command[:3])}"
                ) from error
            return data, proc.stderr
        raise CollabError(f"Exhausted retries for {' '.join(command[:3])}")


def unwrap_issue(data):
    if isinstance(data, dict):
        if isinstance(data.get("id"), str) and data["id"]:
            return data
        for key in ("issue", "data", "result"):
            inner = data.get(key)
            if isinstance(inner, dict) and isinstance(inner.get("id"), str) and inner["id"]:
                return inner
    raise CollabError("Unrecognized issue JSON response")


def inspect_git_repo(repo_path):
    """Inspect local Git state in at most 2 subprocesses."""
    repo = Path(repo_path)
    if not repo.exists() or not repo.is_dir():
        raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
    repo = repo.resolve()

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=15,
        )

    try:
        meta_proc = git("rev-parse", "--is-inside-work-tree", "--git-dir", "--git-common-dir")
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CollabError(f"Cannot run git in {repo}: {type(error).__name__}") from error

    meta_lines = meta_proc.stdout.splitlines()
    if meta_proc.returncode != 0 or len(meta_lines) < 3 or meta_lines[0].strip() != "true":
        return {
            "repo": str(repo),
            "is_git_repo": False,
            "branch": None,
            "head_sha": None,
            "detached_head": False,
            "is_linked_worktree": False,
            "dirty": False,
            "dirty_count": 0,
            "untracked_count": 0,
            "git_common_dir": None,
        }

    git_dir = (repo / meta_lines[1].strip()).resolve()
    common_dir = (repo / meta_lines[2].strip()).resolve()
    is_linked_worktree = git_dir != common_dir

    status_proc = git("status", "--porcelain=v2", "--branch", "-uall")
    head_sha = None
    branch = None
    detached = False
    dirty_lines = []
    if status_proc.returncode == 0:
        for line in status_proc.stdout.splitlines():
            if not line:
                continue
            if line.startswith("# branch.oid "):
                oid = line[len("# branch.oid "):].strip()
                head_sha = None if oid == "(initial)" else oid
            elif line.startswith("# branch.head "):
                head = line[len("# branch.head "):].strip()
                if head == "(detached)":
                    branch = None
                    detached = True
                else:
                    branch = head
                    detached = False
            elif not line.startswith("# "):
                dirty_lines.append(line)

    untracked = sum(1 for line in dirty_lines if line.startswith("? "))
    return {
        "repo": str(repo),
        "is_git_repo": True,
        "branch": branch,
        "head_sha": head_sha,
        "detached_head": detached and head_sha is not None,
        "is_linked_worktree": is_linked_worktree,
        "dirty": bool(dirty_lines),
        "dirty_count": len(dirty_lines),
        "untracked_count": untracked,
        "git_common_dir": str(common_dir),
    }


def normalize_redline_paths(raw_paths):
    if not isinstance(raw_paths, (list, tuple)) or not raw_paths:
        raise CollabError("Redline paths must be a non-empty list of repository-relative paths")
    normalized = []
    seen = set()
    for raw in raw_paths:
        if not isinstance(raw, str) or not raw.strip():
            raise CollabError(f"Invalid redline path: {raw!r}")
        cleaned = raw.strip().replace("\\", "/")
        if cleaned.startswith("/") or re.match(r"^[a-zA-Z]:", cleaned):
            raise CollabError(f"Redline path must be repository-relative, not absolute: {raw!r}")
        parts = [p for p in PurePosixPath(cleaned).parts if p not in ("", ".")]
        if not parts or any(p == ".." for p in parts):
            raise CollabError(f"Invalid or escaping redline path: {raw!r}")
        rel = "/".join(parts)
        if rel not in seen:
            seen.add(rel)
            normalized.append(rel)
    normalized.sort()
    return normalized


def _assert_no_symlink_components(repo_root, rel_posix):
    cursor = repo_root
    for part in PurePosixPath(rel_posix).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise CollabError(f"Refusing symlink in redline path: {rel_posix!r}")
    return cursor


def compute_redline_fingerprint(repo_path, raw_paths):
    repo = Path(repo_path)
    if not repo.exists() or not repo.is_dir():
        raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
    repo = repo.resolve()
    paths = normalize_redline_paths(raw_paths)

    files = {}
    for rel in paths:
        target = _assert_no_symlink_components(repo, rel)
        if not target.exists():
            raise CollabError(f"Locked redline path is missing: {rel!r}")
        if target.is_file():
            resolved = target.resolve()
            if repo not in resolved.parents:
                raise CollabError(f"Redline path escapes repository root: {rel!r}")
            data = target.read_bytes()
            files[rel] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        elif target.is_dir():
            dir_file_count = 0
            for root_str, dirnames, filenames in os.walk(target, followlinks=False):
                root_path = Path(root_str)
                kept_dirs = []
                for dname in sorted(dirnames):
                    dpath = root_path / dname
                    if dpath.is_symlink():
                        rel_d = dpath.relative_to(repo).as_posix()
                        raise CollabError(f"Refusing symlink inside redline directory: {rel_d!r}")
                    if dname in IGNORED_REDLINE_DIRS:
                        continue
                    kept_dirs.append(dname)
                dirnames[:] = kept_dirs
                for fname in sorted(filenames):
                    fpath = root_path / fname
                    rel_f = fpath.relative_to(repo).as_posix()
                    if fpath.is_symlink():
                        raise CollabError(f"Refusing symlink inside redline directory: {rel_f!r}")
                    if fname.endswith(IGNORED_REDLINE_SUFFIXES):
                        continue
                    if not fpath.is_file():
                        raise CollabError(f"Unsupported non-regular file in redline directory: {rel_f!r}")
                    data = fpath.read_bytes()
                    files[rel_f] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                    dir_file_count += 1
            if dir_file_count == 0:
                raise CollabError(f"Locked redline directory contains no regular files: {rel!r}")
        else:
            raise CollabError(f"Unsupported non-regular redline path: {rel!r}")

    canonical_rows = [[k, files[k]["bytes"], files[k]["sha256"]] for k in sorted(files)]
    digest = hashlib.sha256(
        json.dumps(canonical_rows, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "paths": paths,
        "paths_json": json.dumps(paths, separators=(",", ":"), ensure_ascii=False),
        "digest": digest,
        "file_count": len(files),
        "files": {k: files[k] for k in sorted(files)},
    }


def parse_locked_redlines(meta):
    has_paths = "redline_paths" in meta and meta.get("redline_paths") is not None
    has_digest = "redline_digest" in meta and meta.get("redline_digest") is not None
    if not has_paths and not has_digest:
        return None, None
    if has_paths != has_digest:
        raise CollabError("Corrupt redline metadata: both redline_paths and redline_digest must be set together")
    raw_paths = meta["redline_paths"]
    raw_digest = meta["redline_digest"]
    if not isinstance(raw_paths, str):
        raise CollabError(f"Corrupt redline_paths metadata: expected JSON string, got {type(raw_paths).__name__}")
    try:
        parsed_paths = json.loads(raw_paths)
    except ValueError as error:
        raise CollabError(f"Corrupt redline_paths JSON: {raw_paths!r}") from error
    paths = normalize_redline_paths(parsed_paths)
    if not isinstance(raw_digest, str) or not SHA256_HEX_RE.fullmatch(raw_digest):
        raise CollabError(f"Corrupt redline_digest metadata: {raw_digest!r}")
    return paths, raw_digest


def verify_redlines_against_metadata(meta, repo_path, require_configured=False, verbose=False):
    paths, expected_digest = parse_locked_redlines(meta)
    if paths is None:
        if require_configured:
            raise CollabError("No locked redlines configured on issue (missing redline_paths/redline_digest)")
        report = {
            "configured": False,
            "intact": None,
            "paths": [],
            "expected_digest": None,
            "actual_digest": None,
            "file_count": 0,
        }
        if verbose:
            report["files"] = {}
        return report
    fp = compute_redline_fingerprint(repo_path, paths)
    if fp["digest"] != expected_digest:
        raise CollabError(
            f"Redline integrity check failed for {paths}: "
            f"expected digest {expected_digest}, got {fp['digest']}"
        )
    report = {
        "configured": True,
        "intact": True,
        "paths": paths,
        "expected_digest": expected_digest,
        "actual_digest": fp["digest"],
        "file_count": fp["file_count"],
    }
    if verbose:
        report["files"] = fp["files"]
    return report


def _fetch_issue_meta(client, issue_ref):
    meta_raw, _ = client.run_json(["issue", "metadata", "list", issue_ref])
    if not isinstance(meta_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")
    return meta_raw


def resolve_effective_redlines_metadata(client, issue_ref, meta_raw=None, issue_obj=None):
    if meta_raw is None:
        meta_raw = _fetch_issue_meta(client, issue_ref)
    if parse_locked_redlines(meta_raw)[0] is not None:
        return meta_raw, issue_ref, False

    if issue_obj is None:
        issue_raw, _ = client.run_json(["issue", "get", issue_ref])
        issue_obj = unwrap_issue(issue_raw)

    parent_id = issue_obj.get("parent_issue_id")
    if isinstance(parent_id, str) and parent_id.strip() and parent_id.strip() != issue_obj.get("id"):
        parent_ref = parent_id.strip()
        parent_meta = _fetch_issue_meta(client, parent_ref)
        if parse_locked_redlines(parent_meta)[0] is not None:
            return parent_meta, parent_ref, True
    return meta_raw, issue_ref, False


def _check_advisor_blocker(client, issue_ref):
    meta_raw = _fetch_issue_meta(client, issue_ref)
    if meta_raw.get("advisor_severity") == "blocker":
        raise CollabError(
            "Resolve the Advisor blocker before landing (mark advisor_severity=consumed after addressing it)"
        )
    issue_raw, _ = client.run_json(["issue", "get", issue_ref])
    issue_obj = unwrap_issue(issue_raw)
    parent_id = issue_obj.get("parent_issue_id")
    if isinstance(parent_id, str) and parent_id.strip() and parent_id.strip() != issue_obj.get("id"):
        parent_ref = parent_id.strip()
        parent_meta = _fetch_issue_meta(client, parent_ref)
        if parent_meta.get("advisor_severity") == "blocker":
            raise CollabError(
                f"Resolve the Advisor blocker on parent issue {parent_ref} before landing "
                "(mark advisor_severity=consumed after addressing it)"
            )


def cmd_check_redlines(client, args):
    effective_meta, source_issue, inherited = resolve_effective_redlines_metadata(client, args.issue)
    repo_dir = args.repo or os.getcwd()
    report = verify_redlines_against_metadata(
        effective_meta,
        repo_dir,
        require_configured=bool(getattr(args, "require_configured", False)),
        verbose=bool(getattr(args, "verbose", False)),
    )
    return {
        "issue_id": args.issue,
        "redline_source_issue": source_issue if report["configured"] else None,
        "inherited_from_parent": inherited if report["configured"] else False,
        "repo": str(Path(repo_dir).resolve()),
        **report,
    }


def resolve_git_common_dir(repo_path):
    repo = Path(repo_path)
    if not repo.exists() or not repo.is_dir():
        raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
    repo = repo.resolve()
    proc = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise CollabError(f"Not a Git repository or cannot resolve git common dir: {repo}")
    return (repo / proc.stdout.strip()).resolve()


@contextmanager
def _repo_file_lock(lock_path, timeout=60.0):
    lock_file = Path(lock_path)
    if lock_file.exists() and lock_file.is_symlink():
        raise CollabError(f"Refusing symlink lock file: {lock_file}")
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_file), os.O_CREAT | os.O_RDWR, 0o644)
    try:
        if fcntl is not None:
            deadline = time.monotonic() + max(0.0, float(timeout))
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise CollabError(
                            f"Timed out after {timeout}s waiting for repository lock {lock_file}"
                        )
                    time.sleep(0.05)
        yield lock_file
    finally:
        if fcntl is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def _sanitize_tsv_field(value):
    if value is None:
        return ""
    return re.sub(r"[\t\r\n]+", " ", str(value)).strip()


def resolve_ledger_path(repo_path=None, explicit_ledger=None, *, git_common_dir=None):
    if explicit_ledger:
        path = Path(explicit_ledger).expanduser().resolve()
    elif git_common_dir:
        path = (Path(git_common_dir) / DEFAULT_LEDGER_FILENAME).resolve()
    else:
        common_dir = resolve_git_common_dir(repo_path or os.getcwd())
        path = (common_dir / DEFAULT_LEDGER_FILENAME).resolve()
    if path.exists() and path.is_symlink():
        raise CollabError(f"Refusing symlink ledger path: {path}")
    return path


def append_ledger_entry(
    ledger_path,
    *,
    status,
    hypothesis="",
    issue="",
    cycle="",
    candidate_sha="",
    landed_sha="",
    metric_delta="",
    note="",
    target_branch="",
    previous_target_sha="",
    ts=None,
    lock_timeout=30.0,
):
    if status not in LEDGER_STATUSES:
        raise CollabError(f"Invalid ledger status {status!r}; expected one of {LEDGER_STATUSES}")
    path = Path(ledger_path)
    if path.exists() and path.is_symlink():
        raise CollabError(f"Refusing symlink ledger path: {path}")
    entry = {
        "ts": _sanitize_tsv_field(ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
        "issue": _sanitize_tsv_field(issue),
        "cycle": _sanitize_tsv_field(cycle),
        "status": status,
        "candidate_sha": _sanitize_tsv_field(candidate_sha),
        "landed_sha": _sanitize_tsv_field(landed_sha),
        "metric_delta": _sanitize_tsv_field(metric_delta),
        "hypothesis": _sanitize_tsv_field(hypothesis),
        "note": _sanitize_tsv_field(note),
        "target_branch": _sanitize_tsv_field(target_branch),
        "previous_target_sha": _sanitize_tsv_field(previous_target_sha),
    }
    lock_file = path.with_name(path.name + ".lock")
    with _repo_file_lock(lock_file, timeout=lock_timeout):
        path.parent.mkdir(parents=True, exist_ok=True)
        needs_header = (not path.exists()) or (path.stat().st_size == 0)
        with path.open("a", encoding="utf-8") as fh:
            if needs_header:
                fh.write("\t".join(LEDGER_COLUMNS) + "\n")
            fh.write("\t".join(entry[col] for col in LEDGER_COLUMNS) + "\n")
            fh.flush()
    return entry


def read_ledger_entries(ledger_path, limit=10, status_filter=None, issue_refs=None):
    path = Path(ledger_path)
    if not path.exists():
        return {
            "path": str(path),
            "exists": False,
            "total_entries": 0,
            "dead_end_count": 0,
            "recent_dead_ends": [],
            "recent_entries": [],
        }
    if path.is_symlink():
        raise CollabError(f"Refusing symlink ledger path: {path}")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    entries = []
    active = {}
    for idx, line in enumerate(lines):
        if not line.strip():
            continue
        parts = line.split("\t")
        if idx == 0 and parts == list(LEDGER_COLUMNS[: len(parts)]):
            continue
        while len(parts) < len(LEDGER_COLUMNS):
            parts.append("")
        row = dict(zip(LEDGER_COLUMNS, parts[: len(LEDGER_COLUMNS)]))
        if issue_refs is not None and row["issue"] not in issue_refs:
            continue
        entries.append(row)
        key = (row["issue"] if issue_refs is None else None, row["hypothesis"])
        if row["status"] == "keep":
            active.pop(key, None)
        elif row["status"] == "no-gain" and row["hypothesis"].strip() and row["metric_delta"].strip():
            active.pop(key, None)
            active[key] = row

    dead_ends = list(active.values())
    filtered = [row for row in entries if row.get("status") == status_filter] if status_filter else entries
    cap = max(0, int(limit)) if limit is not None else len(filtered)
    return {
        "path": str(path),
        "exists": True,
        "total_entries": len(entries),
        "dead_end_count": len(dead_ends),
        "recent_dead_ends": dead_ends[-cap:] if cap > 0 else [],
        "recent_entries": filtered[-cap:] if cap > 0 else [],
    }


def cmd_ledger(args):
    action = args.ledger_action
    ledger_path = resolve_ledger_path(getattr(args, "repo", None), getattr(args, "ledger", None))
    if action == "list":
        return read_ledger_entries(
            ledger_path,
            limit=getattr(args, "limit", 10),
            status_filter=getattr(args, "status", None),
        )
    if action == "add":
        entry = append_ledger_entry(
            ledger_path,
            status=args.status,
            hypothesis=args.hypothesis or "",
            issue=args.issue or "",
            cycle=args.cycle if args.cycle is not None else "",
            candidate_sha=args.candidate_sha or "",
            landed_sha=args.landed_sha or "",
            metric_delta=args.metric_delta or "",
            note=args.note or "",
        )
        return {"path": str(ledger_path), "entry": entry}
    raise CollabError(f"Unknown ledger action: {action!r}")


def _git_run(repo, *git_args, timeout=60):
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *git_args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CollabError(f"Cannot run git {' '.join(git_args[:2])}: {type(error).__name__}") from error


def _remote_tip(repo, remote_ref):
    check = _git_run(repo, "ls-remote", "--heads", "origin", remote_ref)
    if check.returncode:
        raise CollabError(f"Failed to query origin for {remote_ref}: {check.stderr.strip()}")
    return check.stdout.split()[0] if check.stdout.strip() else None


def _check_landing_target(repo, remote_ref, candidate, *, reverting):
    tip = _remote_tip(repo, remote_ref)
    if reverting:
        if tip != candidate:
            raise CollabError("Target is no longer at the requested landing. Review subsequent changes manually.")
    elif tip:
        ancestry = _git_run(repo, "merge-base", "--is-ancestor", tip, candidate)
        if ancestry.returncode == 1:
            raise CollabError("Target cannot fast-forward to the reviewed commit. Integrate and review a new candidate.")
        if ancestry.returncode:
            raise CollabError("Cannot verify a fast-forward. Fetch the target and check the candidate's history.")
    return tip


def _previous_push_target(output, remote_ref, landed_sha):
    """Use Git's push receipt for rollback if another writer raced the last ls-remote."""
    for line in output.splitlines():
        fields = line.split("\t")
        if len(fields) != 3 or fields[1].partition(":")[2] != remote_ref:
            continue
        flag, _, summary = fields
        if flag == "*":
            return None
        if flag == "=":
            return landed_sha
        old, _, new = summary.partition("..")
        if flag == " " and new == landed_sha and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", old):
            return old
    raise CollabError("Push succeeded but the previous target is unknown. Reconcile the remote before retrying.")


def _rollback_base(repo, ledger_path, branch, landed_sha):
    entries = read_ledger_entries(ledger_path, limit=None)["recent_entries"]
    bases = {
        row["previous_target_sha"] for row in entries
        if row["landed_sha"] == landed_sha and row["target_branch"] == branch
        and row["status"] in ("keep", "reverted") and row["previous_target_sha"] != landed_sha
    }
    if len(bases) != 1:
        raise CollabError("Cannot identify a unique prior target in the landing ledger. Review manually.")
    base = bases.pop()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base) or _git_run(
        repo, "merge-base", "--is-ancestor", base, landed_sha
    ).returncode:
        raise CollabError("Invalid or missing prior target. Review the landing manually.")
    return base


def _current_commit(repo):
    result = _git_run(repo, "rev-parse", "--verify", "HEAD^{commit}")
    revision = result.stdout.strip()
    if result.returncode or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
        raise CollabError("Cannot identify the current HEAD commit")
    return revision


def _tail_output(text, max_lines=40, max_chars=2000):
    lines = [line for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return ""
    tail = "\n".join(lines[-max_lines:])
    if len(tail) > max_chars:
        tail = tail[-max_chars:]
    return tail


def _run_verify_cmd(repo, verify_cmd, ledger_path, *, issue_ref, cycle_val, candidate_sha, metric_delta, hypothesis):
    try:
        vproc = subprocess.run(
            verify_cmd,
            shell=True,
            cwd=str(repo),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
    except OSError as error:
        raise CollabError(f"Landing verification command error: {type(error).__name__}") from error
    if vproc.returncode != 0:
        append_ledger_entry(
            ledger_path,
            status="failed",
            issue=issue_ref or "",
            cycle=cycle_val if cycle_val is not None else "",
            candidate_sha=candidate_sha,
            metric_delta=metric_delta,
            hypothesis=hypothesis,
            note=f"verify-cmd exited {vproc.returncode}",
        )
        tail = _tail_output(vproc.stdout)
        detail = f"\n{tail}" if tail else ""
        raise CollabError(f"Landing verification failed (exit {vproc.returncode}){detail}")


def cmd_land(client, args):
    repo = Path(args.repo or os.getcwd())
    if not repo.exists() or not repo.is_dir():
        raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
    repo = repo.resolve()

    target_branch = normalize_branch_for_policy(args.target_branch)
    clean_branch = target_branch
    for prefix in ("refs/heads/", "refs/remotes/origin/", "origin/"):
        if clean_branch.lower().startswith(prefix):
            clean_branch = clean_branch[len(prefix):]
    clean_branch = clean_branch.strip("/")

    git_state = inspect_git_repo(repo)
    if not git_state["is_git_repo"]:
        raise CollabError(f"Not a Git repository: {repo}")
    if git_state["detached_head"] or not git_state["branch"]:
        raise CollabError("Refusing to land from detached HEAD; stay on the assigned task branch")
    if git_state["dirty"]:
        raise CollabError(
            f"Working tree has {git_state['dirty_count']} uncommitted change(s); commit or clean before landing"
        )

    candidate_sha = git_state["head_sha"]
    revert_sha = getattr(args, "revert_sha", None)
    expected_sha = getattr(args, "expected_candidate_sha", None)
    for option, value in (("--expected-candidate-sha", expected_sha), ("--revert", revert_sha)):
        if value is None:
            continue
        if not re.fullmatch(r"[0-9a-fA-F]{7,64}", value):
            raise CollabError(f"{option} requires a commit ID from the review or landing record")
        matches = _git_run(repo, "rev-parse", f"--disambiguate={value.lower()}")
        if matches.returncode or matches.stdout.splitlines() != [candidate_sha]:
            raise CollabError(f"{option} must uniquely identify the current HEAD")

    issue_ref = getattr(args, "issue", None) or os.environ.get("MULTICA_ISSUE_ID") or None
    effective_meta = None
    redline_source = None
    redline_inherited = False
    if issue_ref:
        if not revert_sha:
            _check_advisor_blocker(client, issue_ref)
        effective_meta, redline_source, redline_inherited = resolve_effective_redlines_metadata(client, issue_ref)
        verify_redlines_against_metadata(effective_meta, repo, require_configured=False)

    common_dir = Path(git_state["git_common_dir"])
    ledger_path = resolve_ledger_path(repo, getattr(args, "ledger", None), git_common_dir=common_dir)
    lock_path = common_dir / DEFAULT_LAND_LOCK_FILENAME
    verify_cmd = getattr(args, "verify_cmd", None)
    mode = "revert" if revert_sha else "land"

    remote_ref = f"refs/heads/{clean_branch}"
    rollback_base = _rollback_base(repo, ledger_path, clean_branch, candidate_sha) if revert_sha else None

    if getattr(args, "dry_run", False):
        _check_landing_target(repo, remote_ref, candidate_sha, reverting=bool(rollback_base))
        return {
            "dry_run": True,
            "mode": mode,
            "rollback_base_sha": rollback_base,
            "repo": str(repo),
            "branch": git_state["branch"],
            "head_sha": candidate_sha,
            "target_branch": clean_branch,
            "revert_sha": revert_sha,
            "verify_cmd": verify_cmd,
            "issue": issue_ref,
            "lock_path": str(lock_path),
            "ledger_path": str(ledger_path),
        }

    lock_timeout = float(getattr(args, "lock_timeout", 60.0))
    cycle_val = getattr(args, "cycle", None)
    if cycle_val is None and isinstance(effective_meta, dict) and effective_meta.get("cycle") is not None:
        cycle_val = effective_meta.get("cycle")
    hypothesis = getattr(args, "hypothesis", None) or (f"Revert {revert_sha}" if revert_sha else "")
    metric_delta = getattr(args, "metric_delta", None) or ""

    # For forward landings, run --verify-cmd BEFORE acquiring the repo lock so sibling worktrees are not blocked.
    if verify_cmd and not rollback_base:
        _check_landing_target(repo, remote_ref, candidate_sha, reverting=False)
        _run_verify_cmd(
            repo, verify_cmd, ledger_path,
            issue_ref=issue_ref, cycle_val=cycle_val,
            candidate_sha=candidate_sha, metric_delta=metric_delta, hypothesis=hypothesis,
        )

    with _repo_file_lock(lock_path, timeout=lock_timeout):
        if _current_commit(repo) != candidate_sha:
            raise CollabError("Task HEAD changed before landing could push")

        try:
            remote_tip = _check_landing_target(repo, remote_ref, candidate_sha, reverting=bool(rollback_base))
        except CollabError:
            append_ledger_entry(
                ledger_path, status="blocked", issue=issue_ref or "",
                cycle=cycle_val if cycle_val is not None else "", candidate_sha=candidate_sha,
                target_branch=clean_branch, hypothesis=hypothesis, note="Could not confirm the landing target",
            )
            raise

        landed_sha = candidate_sha
        if rollback_base:
            status = _git_run(repo, "status", "--porcelain")
            if status.returncode or status.stdout:
                raise CollabError("Cannot confirm a clean worktree under the rollback lock")
            restore = _git_run(repo, "read-tree", "-m", "-u", candidate_sha, rollback_base)
            if restore.returncode:
                raise CollabError(f"Cannot restore the prior target tree: {restore.stderr.strip()}")
            commit = _git_run(repo, "commit", "-m", f"Revert landing {candidate_sha} to {rollback_base}")
            if commit.returncode:
                undo = _git_run(repo, "read-tree", "-m", "-u", rollback_base, candidate_sha)
                if undo.returncode:
                    raise CollabError(f"Rollback commit failed. Inspect the local index: {undo.stderr.strip()}")
                raise CollabError(f"Cannot commit the rollback: {commit.stderr.strip()}")
            landed_sha = _current_commit(repo)

        try:
            if verify_cmd and rollback_base:
                _run_verify_cmd(
                    repo, verify_cmd, ledger_path,
                    issue_ref=issue_ref, cycle_val=cycle_val,
                    candidate_sha=candidate_sha, metric_delta=metric_delta, hypothesis=hypothesis,
                )

            redline_report = None
            if effective_meta is not None:
                if not revert_sha:
                    _check_advisor_blocker(client, issue_ref)
                    fresh, source, _ = resolve_effective_redlines_metadata(client, issue_ref)
                    if source != redline_source or parse_locked_redlines(fresh) != parse_locked_redlines(effective_meta):
                        raise CollabError("The redline lock changed during landing. Recheck the approved candidate.")
                redline_report = verify_redlines_against_metadata(effective_meta, repo, require_configured=False)

            if _current_commit(repo) != landed_sha:
                raise CollabError("HEAD changed during verification. Check the new commit before retrying.")
            if rollback_base:
                trees = _git_run(repo, "rev-parse", f"{rollback_base}^{{tree}}", f"{landed_sha}^{{tree}}")
                ids = trees.stdout.splitlines()
                if trees.returncode or len(ids) != 2 or ids[0] != ids[1]:
                    raise CollabError("Rollback did not restore the complete previous target tree")
            if _remote_tip(repo, remote_ref) != remote_tip:
                raise CollabError("Target changed during verification. Recheck the candidate against the new target.")

            push = _git_run(
                repo, "-c", f"core.abbrev={len(landed_sha)}", "push", "--porcelain",
                "origin", f"{landed_sha}^{{commit}}:{remote_ref}", timeout=120,
            )
            if push.returncode != 0:
                raise CollabError(
                    f"git push to origin/{clean_branch} failed: {(push.stderr or push.stdout).strip()}"
                )
        except CollabError:
            if rollback_base and _current_commit(repo) == landed_sha:
                restored = _git_run(repo, "reset", "--keep", candidate_sha)
                if restored.returncode:
                    raise CollabError("Could not discard the local rollback. Check the worktree and remote.")
            raise

        readback = _git_run(repo, "ls-remote", "origin", f"refs/heads/{clean_branch}")
        if readback.returncode != 0 or not readback.stdout.strip():
            raise CollabError(f"Remote readback failed for refs/heads/{clean_branch}")
        remote_sha = readback.stdout.strip().split()[0]
        if remote_sha != landed_sha:
            raise CollabError(
                f"Remote readback mismatch for {clean_branch}: expected {landed_sha}, observed {remote_sha}"
            )

        remote_tip = _previous_push_target(push.stdout, remote_ref, landed_sha)
        rollback_cmd = None
        if remote_tip and remote_tip != landed_sha:
            rollback_args = [
                "python3", "-B", str(Path(__file__).resolve()), "land",
                "--target-branch", clean_branch, "--revert", landed_sha,
            ]
            if issue_ref:
                rollback_args.extend(["--issue", issue_ref])
            if args.ledger:
                rollback_args.extend(["--ledger", str(ledger_path)])
            rollback_cmd = shlex.join(rollback_args)
        ledger_entry = append_ledger_entry(
            ledger_path,
            status="reverted" if revert_sha else "keep",
            issue=issue_ref or "",
            cycle=cycle_val if cycle_val is not None else "",
            candidate_sha=candidate_sha,
            landed_sha=landed_sha,
            target_branch=clean_branch,
            previous_target_sha=remote_tip,
            metric_delta=metric_delta,
            hypothesis=hypothesis,
            note=rollback_cmd,
        )

    return {
        "ok": True,
        "mode": mode,
        "repo": str(repo),
        "branch": git_state["branch"],
        "target_branch": clean_branch,
        "candidate_sha": candidate_sha,
        "landed_sha": landed_sha,
        "previous_target_sha": remote_tip,
        "remote_verified": True,
        "rollback_cmd": rollback_cmd,
        "issue": issue_ref,
        "redline_source_issue": redline_source if (redline_report and redline_report["configured"]) else None,
        "inherited_from_parent": redline_inherited if (redline_report and redline_report["configured"]) else False,
        "redlines": redline_report,
        "ledger_path": str(ledger_path),
        "ledger_entry": ledger_entry,
    }


def _child_rows(response):
    if isinstance(response, list):
        return response
    if (not isinstance(response, dict) or not isinstance(response.get("stages"), list)
            or not isinstance(response.get("unstaged"), list)):
        raise CollabError("Unrecognized issue children response")
    rows = []
    for group in response["stages"]:
        if not isinstance(group, dict) or not isinstance(group.get("issues"), list):
            raise CollabError("Invalid issue children stage")
        if type(group.get("total")) is not int or group["total"] != len(group["issues"]):
            raise CollabError("Incomplete issue children stage")
        rows.extend(group["issues"])
    rows.extend(response["unstaged"])
    if type(response.get("total")) is not int or response["total"] != len(rows):
        raise CollabError("Incomplete issue children response")
    return rows


def _summarize_children(children_raw):
    children = _child_rows(children_raw)
    status_counts = {}
    open_items = []
    seen = set()
    for child in children:
        child_id = child.get("id") if isinstance(child, dict) else None
        if not isinstance(child_id, str) or not child_id.strip() or child_id in seen:
            raise CollabError("Invalid or duplicate ID in issue children")
        seen.add(child_id)
        status = child.get("status") or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        if (child.get("status_category") or status) not in TERMINAL_CATEGORIES:
            open_items.append(
                {
                    "id": child_id,
                    "identifier": child.get("identifier"),
                    "title": child.get("title"),
                    "status": status,
                    "stage": child.get("stage"),
                    "assignee_id": child.get("assignee_id"),
                }
            )
    return {
        "total": len(children),
        "status_counts": status_counts,
        "open_items": open_items,
    }


PROJECT_FIELDS = ("id,identifier,workspace_id,project_id,parent_issue_id,status,status_category,"
                  "assignee_type,assignee_id,blocked_count,last_activity_at,updated_at")


def _project_inventory(client, project):
    """Walk the 0.17 list envelope. Finish the inventory before inspecting individual issues."""
    issues = {}
    total = None
    while True:
        offset = len(issues)
        page, _ = client.run_json([
            "issue", "list", "--workspace-id", project["workspace_id"], "--project", project["id"], "--fields", PROJECT_FIELDS,
            "--sort", "created_at", "--direction", "asc", "--limit", "100", "--offset", str(offset),
        ])
        if (not isinstance(page, dict) or not isinstance(page.get("issues"), list)
                or type(page.get("has_more")) is not bool or type(page.get("total")) is not int
                or page.get("offset") != offset or page.get("limit") != 100
                or len(page["issues"]) > 100 or (total is not None and total != page["total"])):
            raise CollabError("Incomplete or changing project inventory")
        total = page["total"]
        for row in page["issues"]:
            key = row.get("id") if isinstance(row, dict) else None
            if (not isinstance(key, str) or not UUID_RE.fullmatch(key) or key in issues
                    or row.get("project_id") != project["id"] or row.get("workspace_id") != project["workspace_id"]):
                raise CollabError("Invalid, duplicate or out-of-scope project issue")
            if row.get("parent_issue_id") is not None and not isinstance(row["parent_issue_id"], str):
                raise CollabError("Invalid parent reference in project inventory")
            issues[key] = row
        if not page["has_more"]:
            if len(issues) != total:
                raise CollabError("Incomplete project inventory")
            return issues.values()
        # The CLI may probe an empty tail after an exactly full first page.
        if not page["issues"] or len(issues) > total:
            raise CollabError("Inconsistent project pagination")


def _audit_time(value):
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else None
    except ValueError:
        stamp = None
    if stamp is None or stamp.tzinfo is None:
        raise CollabError("Missing or invalid timestamp")
    return stamp


def _audit_rows(client, issue_id, *command):
    rows, diagnostics = client.run_json(list(command))
    if (not isinstance(rows, list) or "truncat" in diagnostics.lower() or " cursor:" in diagnostics.lower()
            or any(not isinstance(r, dict) or not r.get("id") or r.get("issue_id") != issue_id for r in rows)):
        raise CollabError(f"Incomplete or unrelated {command[1]} data")
    return rows


def _open_question_ids(client, issue_id):
    # In 0.17 --recent drops question fields. The default newest window can
    # omit whole threads. --since retains the fields and caps individual rows.
    comments = _audit_rows(client, issue_id, "issue", "comment", "list", issue_id,
                           "--full", "--summary", "--since", "1970-01-01T00:00:00Z")
    if len(comments) >= 2000:  # The CLI does not forward X-Comments-Truncated.
        raise CollabError("Comment history may be truncated")
    ids = [c["id"] for c in comments]
    if not all(isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
        raise CollabError("Invalid or duplicate comment IDs")
    return [c["id"] for c in comments if c.get("question") and not c.get("deleted_at")
            and not c.get("question_answered_at") and not c.get("question_answer_comment_id")]


def _audit_signal(client, issue, entry, now, idle_seconds, open_children):
    """Report observations only. An absent signal never authorizes a retry."""
    key = issue["id"]
    if type(issue.get("blocked_count")) is not int or issue["blocked_count"] < 0:
        raise CollabError("Missing blocker count")
    if issue["blocked_count"]:
        entry["blocked_count"] = issue["blocked_count"]
        return "dependency"
    if issue["status"] == "blocked":
        return "blocked"
    if issue.get("assignee_type") == "member":
        return "member"

    runs = _audit_rows(client, key, "issue", "runs", key, "--active")
    if runs:
        entry["runs"] = []
        long_running = False
        for run in runs:
            if run.get("status") not in ("queued", "dispatched", "running", "waiting_local_directory"):
                raise CollabError("Unexpected active run status")
            entry["runs"].append({k: run.get(k) for k in ("id", "status", "started_at")})
            if run["status"] == "running":
                started = _audit_time(run.get("started_at") or run.get("created_at"))
                long_running |= (now - started).total_seconds() >= idle_seconds
        return "check_progress" if long_running else "in_flight"

    if entry.get("question_ids"):
        return "question"

    wakeups = _audit_rows(client, key, "issue", "wakeup", "list", key)
    for rule in wakeups:
        if type(rule.get("enabled")) is not bool:
            raise CollabError("Unknown wakeup state")
        if not rule["enabled"] or rule.get("paused_reason") or rule.get("timed_out_at"):
            continue
        if rule.get("expires_at") is not None and _audit_time(rule["expires_at"]) <= now:
            continue
        entry.setdefault("wakeup_ids", []).append(rule["id"])
        if rule.get("last_error"):
            entry["wakeup_error"] = True
    if entry.get("wakeup_ids"):
        return "check_wakeup" if entry.get("wakeup_error") else "wakeup"
    if open_children:
        entry["open_children"] = open_children
        return "check_children"
    if not issue.get("assignee_id"):
        return "unassigned"
    if issue["status"] == "in_review":
        return "check_review"
    return "check_handoff" if issue["status"] in ("in_progress", "todo") else "check_workflow"


def cmd_project_audit(client, args):
    # Short IDs cause the CLI to enumerate other projects before resolving the prefix.
    if not UUID_RE.fullmatch(args.project) or args.idle_hours < 0:
        raise CollabError("Supply a full project UUID and non-negative --idle-hours")
    workspace = getattr(args, "workspace_id", None) or os.getenv("MULTICA_WORKSPACE_ID")
    project, _ = client.run_json(["project", "get", args.project.lower()])
    if (not isinstance(project, dict) or project.get("id") != args.project.lower()
            or not isinstance(project.get("workspace_id"), str) or not UUID_RE.fullmatch(project["workspace_id"])
            or not project.get("status")
            or (workspace and project["workspace_id"] != workspace)):
        raise CollabError("Cannot verify project and workspace")
    now = datetime.now(timezone.utc)
    idle_seconds = args.idle_hours * 3600
    inactive = project.get("archived_at") or project["status"] in ("paused", "cancelled", "completed")
    rows = _project_inventory(client, project)
    children = Counter(i["parent_issue_id"] for i in rows if i.get("parent_issue_id")
                       and i.get("status_category") not in TERMINAL_CATEGORIES)
    counts = Counter()
    details = []
    for issue in rows:
        category = issue.get("status_category")
        if category in TERMINAL_CATEGORIES:
            counts["terminal"] += 1
            continue
        draft = issue.get("status") == "backlog" and not issue.get("assignee_id")
        if draft and idle_seconds:
            counts["backlog"] += 1
            continue
        entry = {k: issue.get(k) for k in ("id", "identifier", "status", "assignee_type", "assignee_id")}
        try:
            if not category or not issue.get("status"):
                raise CollabError("Missing issue status or category")
            field = "last_activity_at" if issue.get("last_activity_at") is not None else "updated_at"
            stamp = _audit_time(issue.get(field))
            if idle_seconds and (now - stamp).total_seconds() < idle_seconds:
                counts["recent"] += 1
                continue
            entry[field] = issue[field]
            # A full sweep checks cards even where execution is deliberately parked.
            if not inactive or idle_seconds == 0:
                questions = _open_question_ids(client, issue["id"])
                if questions:
                    entry["question_ids"] = questions
            if inactive:
                signal = "inactive_project"
            elif draft:
                signal = "backlog"
            else:
                signal = _audit_signal(client, issue, entry, now, idle_seconds, children[issue["id"]])
        except CollabError as error:
            signal = "unknown"
            entry["error"] = str(error)
        entry["signal"] = signal
        counts[signal] += 1
        details.append(entry)
    return {"project_id": project["id"], "workspace_id": project["workspace_id"],
            "project_status": project["status"], "archived": bool(project.get("archived_at")),
            "as_of": now.isoformat(), "idle_hours": args.idle_hours,
            "complete": not counts["unknown"], "listed": len(rows), "counts": counts, "issues": details}


def _compare_repair(git_state, previous):
    """Describe a committed delta. Whether it addresses a finding needs independent evidence."""
    candidate = git_state and git_state.get("head_sha")
    if not candidate or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", previous):
        raise CollabError("Repair comparison needs a full previous candidate commit ID and a local HEAD")
    repo = git_state["repo"]
    ref = _git_run(repo, "--no-replace-objects", "rev-parse", "--verify", previous + "^{commit}")
    if ref.returncode or ref.stdout.strip() != previous:
        raise CollabError("Cannot verify the previous candidate commit")
    diff = _git_run(repo, "--no-replace-objects", "-c", "core.quotePath=true", "diff",
                    "--no-relative", "--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=none",
                    "--name-only", previous, candidate, "--")
    if diff.returncode:
        raise CollabError("Cannot compare candidate commits")
    paths = diff.stdout.splitlines()
    return {"previous_sha": previous, "candidate_sha": candidate, "same_commit": previous == candidate,
            "same_tree": not paths, "changed_files": len(paths), "paths": paths[:20]}


def cmd_preflight(client, args):
    skip_git = bool(getattr(args, "no_git", False))
    repo_arg = args.repo or os.getcwd()

    with ThreadPoolExecutor(max_workers=5) as pool:
        f_issue = pool.submit(client.run_json, ["issue", "get", args.issue])
        f_siblings = pool.submit(client.run_json, ["issue", "runs", args.issue, "--siblings"])
        f_meta = pool.submit(client.run_json, ["issue", "metadata", "list", args.issue])
        f_children = pool.submit(client.run_json, ["issue", "children", args.issue])
        f_git = None if skip_git else pool.submit(inspect_git_repo, repo_arg)

        issue_raw, _ = f_issue.result()
        siblings_raw, siblings_stderr = f_siblings.result()
        meta_raw, _ = f_meta.result()
        children_raw, _ = f_children.result()
        git_state = None if f_git is None else f_git.result()

    issue = unwrap_issue(issue_raw)
    issue_uuid = issue["id"]
    issue_ident = issue.get("identifier")

    if not isinstance(siblings_raw, list):
        raise CollabError("Expected JSON array from issue runs --siblings")

    current_task_id = os.environ.get("MULTICA_TASK_ID")
    other_runs = []
    for row in siblings_raw:
        if not isinstance(row, dict):
            continue
        task_id = row.get("task_id") or row.get("id")
        if current_task_id and task_id == current_task_id:
            continue
        other_runs.append(
            {
                "task_id": task_id,
                "issue_id": row.get("issue_id"),
                "issue_identifier": row.get("issue_identifier"),
                "issue_title": row.get("issue_title"),
                "agent_id": row.get("agent_id"),
                "status": row.get("status"),
            }
        )

    stderr_note = siblings_stderr.strip()
    truncated = ("truncat" in stderr_note.lower()) or (len(siblings_raw) >= 20 and bool(stderr_note))

    if not isinstance(meta_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")

    redline_paths, redline_source, redline_inherited, redline_error = [], None, False, None
    try:
        effective_meta, src, inherited = resolve_effective_redlines_metadata(
            client, args.issue, meta_raw=meta_raw, issue_obj=issue
        )
        paths, _ = parse_locked_redlines(effective_meta)
        if paths is not None:
            redline_paths = paths
            redline_source = src
            redline_inherited = inherited
    except CollabError as error:
        redline_error = str(error)

    redlines_summary = {
        "configured": bool(redline_paths) or redline_error is not None,
        "paths": redline_paths,
        "source_issue": redline_source,
        "inherited_from_parent": redline_inherited,
    }
    if redline_error:
        redlines_summary["error"] = redline_error

    common_dir = git_state.get("git_common_dir") if isinstance(git_state, dict) else None
    if common_dir:
        try:
            ledger_path = resolve_ledger_path(git_common_dir=common_dir)
            ledger_summary = read_ledger_entries(
                ledger_path, limit=5, issue_refs={args.issue, issue_uuid, issue_ident} - {None, ""}
            )
        except CollabError:
            ledger_summary = {"exists": False, "total_entries": 0, "dead_end_count": 0, "recent_dead_ends": [], "recent_entries": []}
    else:
        ledger_summary = {"exists": False, "total_entries": 0, "dead_end_count": 0, "recent_dead_ends": [], "recent_entries": []}

    public_git = None if git_state is None else {k: v for k, v in git_state.items() if k != "git_common_dir"}

    result = {
        "issue": {
            "id": issue_uuid,
            "identifier": issue_ident,
            "title": issue.get("title"),
            "status": issue.get("status"),
            "priority": issue.get("priority"),
            "assignee_type": issue.get("assignee_type"),
            "assignee_id": issue.get("assignee_id"),
            "parent_issue_id": issue.get("parent_issue_id"),
            "project_id": issue.get("project_id"),
            "stage": issue.get("stage"),
            "description_revision": issue.get("description_revision"),
        },
        "metadata": meta_raw,
        "children": _summarize_children(children_raw),
        "sibling_runs": {
            "count": len(other_runs),
            "overlap_risk": bool(other_runs),
            "truncated": truncated,
            "warning": stderr_note if truncated else None,
            "runs": other_runs,
        },
        "git": public_git,
        "redlines": redlines_summary,
        "ledger": ledger_summary,
    }

    if getattr(args, "previous_candidate", None) is not None:
        result["repair"] = _compare_repair(git_state, args.previous_candidate)

    pins = issue.get("pinned_comments")
    if isinstance(pins, list):
        items = [
            {"id": pin["id"], "revision": pin.get("revision")}
            for pin in pins[:3] if isinstance(pin, dict) and pin.get("id")
        ]
        result["issue"]["pinned_comments"] = {
            "total": len(pins), "items": items, "truncated": len(items) < len(pins),
        }

    return result


def cmd_state_get(client, args):
    if args.key:
        validate_metadata_key(args.key)
        try:
            value, _ = client.run_json(["issue", "metadata", "get", args.issue, "--key", args.key])
        except CollabError:
            meta_raw, _ = client.run_json(["issue", "metadata", "list", args.issue])
            if isinstance(meta_raw, dict) and args.key not in meta_raw:
                return {"issue_id": args.issue, "key": args.key, "present": False, "value": None, "type": None}
            raise
        return {
            "issue_id": args.issue,
            "key": args.key,
            "present": True,
            "value": value,
            "type": scalar_type_name(value),
        }

    meta_raw, _ = client.run_json(["issue", "metadata", "list", args.issue])
    if not isinstance(meta_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")
    return {"issue_id": args.issue, "metadata": meta_raw}


def cmd_state_set(client, args):
    staged = {}
    for entry in args.set_items or []:
        key, val, vtype = parse_set_entry(entry)
        staged[key] = (val, vtype)

    for key in ("redline_paths", "redline_digest"):
        if key in staged:
            raise CollabError(
                f"Direct --set for {key!r} is not allowed; use --redline-path with --repo "
                "(and --allow-redline-update when updating locked redlines)"
            )

    if args.autonomy_mode is not None:
        staged["autonomy_mode"] = (args.autonomy_mode, "string")
    if args.target_branch is not None:
        normalize_branch_for_policy(args.target_branch)
        staged["target_branch"] = (args.target_branch.strip(), "string")
    if args.landed_sha is not None:
        cleaned = args.landed_sha.strip()
        if not cleaned or any(c.isspace() for c in cleaned):
            raise CollabError("Invalid --landed-sha: expected non-empty commit SHA without whitespace")
        staged["landed_sha"] = (cleaned, "string")
    if args.canonical_doc_id is not None:
        cleaned = args.canonical_doc_id.strip()
        if not cleaned or any(c.isspace() for c in cleaned):
            raise CollabError("Invalid --canonical-doc-id: expected non-empty document ID")
        staged["canonical_doc_id"] = (cleaned, "string")

    if "target_branch" in staged:
        normalize_branch_for_policy(staged["target_branch"][0])
    if "autonomy_mode" in staged and staged["autonomy_mode"][0] not in AUTONOMY_MODES:
        raise CollabError(f"Invalid autonomy_mode: {staged['autonomy_mode'][0]!r}")

    redline_paths_arg = list(getattr(args, "redline_paths", None) or [])
    if redline_paths_arg:
        current_raw, _ = client.run_json(["issue", "metadata", "list", args.issue])
        if not isinstance(current_raw, dict):
            raise CollabError("Expected flat JSON object from issue metadata list")
        has_existing_redlines = any(
            current_raw.get(k) not in (None, "") for k in ("redline_paths", "redline_digest")
        )
        if has_existing_redlines and not getattr(args, "allow_redline_update", False):
            raise CollabError(
                "Redlines are already locked on this issue; pass --allow-redline-update after explicit human approval"
            )
        fp = compute_redline_fingerprint(args.repo or os.getcwd(), redline_paths_arg)
        staged["redline_paths"] = (fp["paths_json"], "string")
        staged["redline_digest"] = (fp["digest"], "string")

    if not staged:
        raise CollabError("state-set requires at least one --set, field option, or --redline-path")

    updates_summary = [{"key": k, "value": v, "type": t} for k, (v, t) in staged.items()]
    if args.dry_run:
        return {
            "issue_id": args.issue,
            "dry_run": True,
            "updates": updates_summary,
            "metadata": {k: v for k, (v, _) in staged.items()},
        }

    latest_map = {}
    for key, (val, vtype) in staged.items():
        resp, _ = client.run_json(
            [
                "issue", "metadata", "set", args.issue,
                "--key", key,
                "--value", format_metadata_cli_value(val, vtype),
                "--type", vtype,
            ]
        )
        if isinstance(resp, dict):
            latest_map = resp

    return {
        "issue_id": args.issue,
        "dry_run": False,
        "updates": updates_summary,
        "metadata": latest_map,
    }


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace-id", dest="workspace_id", default=argparse.SUPPRESS, help="Multica workspace ID")
    common.add_argument("--profile", dest="profile", default=argparse.SUPPRESS, help="Multica CLI profile")
    common.add_argument("--pretty", action="store_true", default=argparse.SUPPRESS, help="Pretty-print JSON output")

    parser = argparse.ArgumentParser(
        prog="multica_collab.py",
        description="Multica collaboration helper (preflight, project audit, typed state, redlines, land, ledger).",
        parents=[common],
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    p_pre = subparsers.add_parser("preflight", parents=[common], help="Read issue, open children, non-self sibling runs, metadata, Git state, and redline/ledger summary")
    p_pre.add_argument("--issue", required=True, help="Issue UUID or identifier (e.g. MUL-42)")
    p_pre.add_argument("--repo", default=None, help="Local Git worktree/repository directory (default: CWD)")
    p_pre.add_argument("--no-git", action="store_true", help="Skip local Git inspection for non-code/research issues")
    p_pre.add_argument("--previous-candidate", help="Compare the last examined full commit ID with the checkout's committed HEAD")

    audit = subparsers.add_parser("project-audit", parents=[common], help="Read quiet project issues and check runs and waits (0.17+)")
    audit.add_argument("--project", required=True, help="Exact Multica project ID")
    audit.add_argument("--idle-hours", type=int, default=24,
                       help="Minimum hours since activity (default 24). Use 0 to check question cards on all visible nonterminal issues.")

    p_get = subparsers.add_parser("state-get", parents=[common], help="Read issue metadata map or a single typed key")
    p_get.add_argument("--issue", required=True, help="Issue UUID or identifier")
    p_get.add_argument("--key", default=None, help="Optional single metadata key to read via metadata get")

    p_set = subparsers.add_parser("state-set", parents=[common], help="Write explicit-type issue metadata with protected-branch and redline-lock checks")
    p_set.add_argument("--issue", required=True, help="Issue UUID or identifier")
    p_set.add_argument("--set", dest="set_items", action="append", default=[], metavar="KEY=VAL", help="Typed key=val (or key:type=val) assignment")
    p_set.add_argument("--autonomy-mode", choices=AUTONOMY_MODES, default=None, help="Set RSI autonomy_mode")
    p_set.add_argument("--target-branch", default=None, help="Set authorized dev/integration target_branch")
    p_set.add_argument("--landed-sha", default=None, help="Set landed commit SHA (--type string)")
    p_set.add_argument("--canonical-doc-id", default=None, help="Set shared multica doc UUID (--type string)")
    p_set.add_argument("--redline-path", dest="redline_paths", action="append", default=[], metavar="RELPATH", help="Repository-relative redline file or directory to fingerprint-lock")
    p_set.add_argument("--allow-redline-update", action="store_true", help="Allow replacing already-locked redlines after explicit human approval")
    p_set.add_argument("--repo", default=None, help="Local Git worktree/repository directory for --redline-path locking")
    p_set.add_argument("--dry-run", action="store_true", help="Validate and preview updates without writing to Multica")

    p_red = subparsers.add_parser("check-redlines", parents=[common], help="Verify locked Mandate redline paths against their stored SHA-256 digest")
    p_red.add_argument("--issue", required=True, help="Issue UUID or identifier")
    p_red.add_argument("--repo", default=None, help="Local Git worktree/repository directory (default: CWD)")
    p_red.add_argument("--require-configured", action="store_true", help="Fail closed if redline_paths/redline_digest are not configured on the issue")
    p_red.add_argument("--verbose", action="store_true", help="Include per-file byte counts and SHA-256 hashes in output")

    p_ledger = subparsers.add_parser("ledger", parents=[common], help="Read or append cross-worktree RSI experiment history (TSV)")
    ledger_sub = p_ledger.add_subparsers(dest="ledger_action", required=True)
    p_ledger_list = ledger_sub.add_parser("list", parents=[common], help="Read repository history and outstanding measured no-gain results")
    p_ledger_list.add_argument("--repo", default=None, help="Local Git repository/worktree root (default: CWD)")
    p_ledger_list.add_argument("--ledger", default=None, help="Optional explicit ledger TSV path (default: <git-common-dir>/multica-rsi-ledger.tsv)")
    p_ledger_list.add_argument("--limit", type=int, default=10, help="Maximum recent entries to return (default: 10)")
    p_ledger_list.add_argument("--status", choices=LEDGER_STATUSES, default=None, help="Filter entries by status")

    p_ledger_add = ledger_sub.add_parser("add", parents=[common], help="Append one entry to the RSI ledger")
    p_ledger_add.add_argument("--status", choices=LEDGER_STATUSES, required=True, help="Use no-gain only for a valid, comparable measurement")
    p_ledger_add.add_argument("--hypothesis", required=True, help="Concise description of the tested hypothesis")
    p_ledger_add.add_argument("--issue", default=None, help="Optional Multica issue ID")
    p_ledger_add.add_argument("--cycle", type=int, default=None, help="Optional RSI cycle number")
    p_ledger_add.add_argument("--candidate-sha", default=None, help="Candidate commit SHA")
    p_ledger_add.add_argument("--landed-sha", default=None, help="Landed commit SHA (if kept/reverted)")
    p_ledger_add.add_argument("--metric-delta", default=None, help="Observed before->after metric delta")
    p_ledger_add.add_argument("--note", default=None, help="Reason, blocker, or rollback command")
    p_ledger_add.add_argument("--repo", default=None, help="Local Git repository/worktree root (default: CWD)")
    p_ledger_add.add_argument("--ledger", default=None, help="Optional explicit ledger TSV path")

    p_land = subparsers.add_parser("land", parents=[common], help="Land or roll back a recorded change on an authorized dev/integration branch")
    p_land.add_argument("--target-branch", required=True, help="Authorized non-protected target branch on origin")
    p_land.add_argument("--repo", default=None, help="Local Git worktree/repository root (default: CWD)")
    p_land.add_argument("--issue", default=None, help="Optional Multica issue ID for redline verification (falls back to MULTICA_ISSUE_ID)")
    revision = p_land.add_mutually_exclusive_group(required=True)
    revision.add_argument("--expected-candidate-sha", help="Push only this independently reviewed commit at HEAD")
    revision.add_argument("--revert", dest="revert_sha", help="Undo a recorded landing at the current target tip in one new commit")
    p_land.add_argument("--verify-cmd", help="Shell verification command executed before pushing")
    p_land.add_argument("--cycle", type=int, default=None, help="Optional RSI cycle number for ledger logging")
    p_land.add_argument("--hypothesis", default=None, help="Concise hypothesis summary for ledger logging")
    p_land.add_argument("--metric-delta", default=None, help="Before->after metric delta for ledger logging")
    p_land.add_argument("--ledger", default=None, help="Optional explicit RSI ledger TSV path")
    p_land.add_argument("--lock-timeout", type=float, default=60.0, help="Seconds to wait for the repository landing mutex (default: 60)")
    p_land.add_argument("--dry-run", action="store_true", help="Validate branch, cleanliness, candidate SHA, and redlines without modifying Git")

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    client = MulticaClient(
        workspace_id=getattr(args, "workspace_id", None),
        profile=getattr(args, "profile", None),
    )
    try:
        if args.subcommand == "preflight":
            result = cmd_preflight(client, args)
        elif args.subcommand == "project-audit":
            result = cmd_project_audit(client, args)
        elif args.subcommand == "state-get":
            result = cmd_state_get(client, args)
        elif args.subcommand == "state-set":
            result = cmd_state_set(client, args)
        elif args.subcommand == "check-redlines":
            result = cmd_check_redlines(client, args)
        elif args.subcommand == "ledger":
            result = cmd_ledger(args)
        elif args.subcommand == "land":
            result = cmd_land(client, args)
        else:
            raise CollabError(f"Unknown subcommand: {args.subcommand}")
    except CollabError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if getattr(args, "pretty", False):
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 1 if args.subcommand == "project-audit" and not result["complete"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
