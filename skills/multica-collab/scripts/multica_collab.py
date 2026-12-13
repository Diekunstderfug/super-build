#!/usr/bin/env python3
"""Deterministic Multica 0.13.0+ collaboration helper for agent runs.

Provides:
- preflight: issue + sibling overlap + metadata + language + worktree Git + redline + ledger summary
- state-get / state-set: explicit-type issue metadata KV + RSI guardrail state machine + redline locking
- check-redlines: deterministic SHA-256 verification of locked Mandate redline paths
- guard-hook: PreToolUse safety guardrail (headless deny + exit 2) for dangerous shell/Git ops & locked redlines
- pre-push-check / install-git-hooks: runtime-agnostic Git pre-push guardrail across all worktrees
- ledger: append-only cross-worktree RSI experiment history (multica-rsi-ledger.tsv)
- land: serialized landing and rollback to a recorded target tree (flock + merge + verify + redlines + push + ledger)
- sync-dag: offline validation + idempotent staged/DAG child synchronization
"""

import argparse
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
WP_KEY_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,63}$")
UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
STRICT_NUMBER_RE = re.compile(r"^-?(?:0|[1-9]\d*)(?:\.\d+)?$")

AUTONOMY_MODES = ("off", "observe", "auto")
RSI_OUTCOMES = ("cycle-pass", "chain-auto", "no-gain", "pivot")
RSI_TRANSITIONS = ("init", "key-node", "human-steer", "finish", *RSI_OUTCOMES)
VALID_PRIORITIES = {"urgent", "high", "medium", "low", "none"}
VALID_SPEC_STATUSES = {"backlog", "todo"}
DAG_PACKAGE_FIELDS = {
    "key", "title", "status", "stage", "description", "description_file",
    "assignee", "assignee_id", "priority", "project_id", "blocked_by",
}

STRING_METADATA_KEYS = {
    "autonomy_mode",
    "target_branch",
    "landed_sha",
    "candidate_sha",
    "canonical_doc_id",
    "phase",
    "last_transition",
    "collab_wp_key",
    "collab_assignee",
    "collab_blocked_by",
    "dispatch_comment_id",
    "last_processed_comment_id",
    "last_verdict_comment_id",
    "last_human_steer_comment_id",
    "redline_paths",
    "redline_digest",
    "output_language",
}
STRING_KEY_SUFFIXES = ("_sha", "_id", "_branch", "_mode", "_ref", "_path", "_url")
INT_METADATA_KEYS = {
    "cycle",
    "auto_cycle_limit",
    "consecutive_autonomy_cycles",
    "consecutive_no_gain",
    "repair_cycles_used",
    "expected_returns",
}
BOOL_METADATA_KEYS = {"key_node_required"}
RSI_GUARDED_KEYS = {
    "last_steer_via",
    "last_settled_cycle",
    "last_gain_sha",
    "consecutive_autonomy_cycles",
    "consecutive_no_gain",
    "key_node_required",
    "last_transition",
    "last_human_steer_comment_id",
    "key_node_after_comment_id",
    "redline_paths",
    "redline_digest",
    "output_language",
}
RSI_STATE_KEYS = {
    "autonomy_mode",
    "target_branch",
    "cycle",
    "consecutive_autonomy_cycles",
    "consecutive_no_gain",
    "key_node_required",
}

READ_ONLY_PREFIXES = (
    ("workspace", "member", "list"),
    ("project", "get"),
    ("issue", "get"),
    ("issue", "runs"),
    ("issue", "metadata", "list"),
    ("issue", "metadata", "get"),
    ("issue", "children"),
    ("issue", "comment", "list"),
)
READ_RETRY_DELAYS = (0.15, 0.45)

BLOCKER_LINE_RE = re.compile(
    r"^\s*(?:[-*#>\s]*)(?:\*\*|`)?BLOCKER(?:\*\*|`)?\s*[:：]\s*(.*)$",
    re.IGNORECASE,
)
EMPTY_BLOCKER_VALUES = {"", "none", "n/a", "na", "nil", "null", "无", "无。", "暂无", "-"}


class CollabError(Exception):
    """Deterministic validation or CLI execution failure."""


class GuardDeniedError(Exception):
    """Hard PreToolUse guardrail denial (exits with code 2)."""


OUTPUT_LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")
FENCED_CODE_RE = re.compile(r"```[\s\S]*?```")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
PATH_OR_EXT_RE = re.compile(
    r"(?:(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.:-]+|\b[A-Za-z0-9_-]+\.(?:py|js|ts|tsx|go|rs|java|md|json|jsonl|toml|yml|yaml|sh|csv|log|txt|sql)\b)"
)
IDENT_OR_HEX_RE = re.compile(r"(?:\b[a-z]+_[a-z0-9_]+\b|\b[A-Z]{2,}-\d+\b|\b[0-9a-f]{7,40}\b)")


def normalize_output_language(raw_lang):
    if not isinstance(raw_lang, str) or not raw_lang.strip():
        raise CollabError(f"Invalid output_language: {raw_lang!r}")
    cleaned = raw_lang.strip().replace("_", "-")
    if not OUTPUT_LANGUAGE_RE.fullmatch(cleaned):
        raise CollabError(f"Invalid output_language tag (expected BCP-47 like 'zh-CN' or 'en'): {raw_lang!r}")
    parts = cleaned.split("-")
    primary = parts[0].lower()
    if primary == "zh" and len(parts) == 1:
        return "zh-CN"
    if primary == "zh" and len(parts) >= 2:
        sub = parts[1].lower()
        if sub in ("cn", "hans", "sg"):
            return "zh-CN"
        if sub in ("tw", "hant", "hk", "mo"):
            return "zh-TW"
    norm_parts = [primary] + [p.upper() if len(p) == 2 else p.capitalize() for p in parts[1:]]
    return "-".join(norm_parts)


def detect_prose_language(text):
    """Detect natural prose language after stripping code blocks, inline code, URLs, paths, and identifiers."""
    if not isinstance(text, str) or not text.strip():
        return None
    stripped = FENCED_CODE_RE.sub(" ", text)
    stripped = INLINE_CODE_RE.sub(" ", stripped)
    stripped = URL_RE.sub(" ", stripped)
    stripped = PATH_OR_EXT_RE.sub(" ", stripped)
    stripped = IDENT_OR_HEX_RE.sub(" ", stripped)

    kana_count = sum(1 for ch in stripped if "\u3040" <= ch <= "\u30ff")
    if kana_count >= 2:
        return "ja"
    hangul_count = sum(1 for ch in stripped if "\uac00" <= ch <= "\ud7af")
    if hangul_count >= 2:
        return "ko"
    cjk_count = sum(1 for ch in stripped if "\u4e00" <= ch <= "\u9fff")
    if cjk_count >= 2:
        return "zh-CN"
    latin_words = re.findall(r"\b[A-Za-z]{2,}\b", stripped)
    if len(latin_words) >= 3:
        return "en"
    return None


def resolve_output_language(client, issue_obj, meta_raw, parent_meta=None):
    own_raw = meta_raw.get("output_language")
    if isinstance(own_raw, str) and own_raw.strip():
        try:
            return {"output_language": normalize_output_language(own_raw), "source": "metadata"}
        except CollabError:
            pass

    parent_id = issue_obj.get("parent_issue_id")
    if isinstance(parent_id, str) and parent_id.strip() and parent_id.strip() != issue_obj.get("id"):
        p_meta = parent_meta
        if p_meta is None:
            try:
                p_meta, _ = client.run_json(["issue", "metadata", "list", parent_id.strip()])
            except CollabError:
                p_meta = None
        if isinstance(p_meta, dict):
            p_raw = p_meta.get("output_language")
            if isinstance(p_raw, str) and p_raw.strip():
                try:
                    return {
                        "output_language": normalize_output_language(p_raw),
                        "source": "parent_metadata",
                        "source_issue": parent_id.strip(),
                    }
                except CollabError:
                    pass

    prose = "\n".join(part for part in (issue_obj.get("title") or "", issue_obj.get("description") or "") if part)
    detected = detect_prose_language(prose)
    if detected:
        return {"output_language": detected, "source": "detected"}
    return {"output_language": "zh-CN", "source": "default"}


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
            f"Forbidden target_branch {raw!r}: main, master, prod*, production*, and release/* violate RSI redlines"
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
    if isinstance(raw_value, int):
        return raw_value, "number"
    if isinstance(raw_value, float):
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
    explicit_type = None
    if ":" in lhs:
        key, explicit_type = lhs.rsplit(":", 1)
    else:
        key = lhs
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
        inside = git("rev-parse", "--is-inside-work-tree")
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CollabError(f"Cannot run git in {repo}: {type(error).__name__}") from error

    if inside.returncode != 0 or inside.stdout.strip() != "true":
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
        }

    head_proc = git("rev-parse", "--verify", "HEAD")
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else None

    sym_proc = git("symbolic-ref", "--quiet", "--short", "HEAD")
    if sym_proc.returncode == 0:
        branch = sym_proc.stdout.strip()
        detached = False
    else:
        branch = None
        detached = head_sha is not None

    git_dir_proc = git("rev-parse", "--git-dir")
    common_dir_proc = git("rev-parse", "--git-common-dir")
    is_linked_worktree = False
    if git_dir_proc.returncode == 0 and common_dir_proc.returncode == 0:
        git_dir = (repo / git_dir_proc.stdout.strip()).resolve()
        common_dir = (repo / common_dir_proc.stdout.strip()).resolve()
        is_linked_worktree = git_dir != common_dir

    status_proc = git("status", "--porcelain=v1", "-uall")
    lines = [line for line in status_proc.stdout.splitlines() if line] if status_proc.returncode == 0 else []
    untracked = sum(1 for line in lines if line.startswith("?? "))

    return {
        "repo": str(repo),
        "is_git_repo": True,
        "branch": branch,
        "head_sha": head_sha,
        "detached_head": detached,
        "is_linked_worktree": is_linked_worktree,
        "dirty": bool(lines),
        "dirty_count": len(lines),
        "untracked_count": untracked,
    }


SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
IGNORED_REDLINE_DIRS = {"__pycache__"}
IGNORED_REDLINE_SUFFIXES = (".pyc", ".pyo")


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
                # Inspect every child directory before pruning so symlinked dirs never slip through.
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


def verify_redlines_against_metadata(meta, repo_path, require_configured=False):
    paths, expected_digest = parse_locked_redlines(meta)
    if paths is None:
        if require_configured:
            raise CollabError("No locked redlines configured on issue (missing redline_paths/redline_digest)")
        return {
            "configured": False,
            "intact": None,
            "paths": [],
            "expected_digest": None,
            "actual_digest": None,
            "file_count": 0,
            "files": {},
        }
    fp = compute_redline_fingerprint(repo_path, paths)
    if fp["digest"] != expected_digest:
        raise CollabError(
            f"Redline integrity check failed for {paths}: "
            f"expected digest {expected_digest}, got {fp['digest']}"
        )
    return {
        "configured": True,
        "intact": True,
        "paths": paths,
        "expected_digest": expected_digest,
        "actual_digest": fp["digest"],
        "file_count": fp["file_count"],
        "files": fp["files"],
    }


def summarize_redlines_for_preflight(meta, repo_path, skip_git=False):
    try:
        paths, expected_digest = parse_locked_redlines(meta)
    except CollabError as error:
        return {
            "configured": True,
            "intact": False,
            "paths": [],
            "expected_digest": meta.get("redline_digest"),
            "actual_digest": None,
            "file_count": 0,
            "error": str(error),
        }
    if paths is None:
        return {
            "configured": False,
            "intact": None,
            "paths": [],
            "expected_digest": None,
            "actual_digest": None,
            "file_count": 0,
            "error": None,
        }
    if skip_git:
        return {
            "configured": True,
            "intact": None,
            "skipped": True,
            "paths": paths,
            "expected_digest": expected_digest,
            "actual_digest": None,
            "file_count": 0,
            "error": None,
        }
    try:
        fp = compute_redline_fingerprint(repo_path, paths)
    except CollabError as error:
        return {
            "configured": True,
            "intact": False,
            "paths": paths,
            "expected_digest": expected_digest,
            "actual_digest": None,
            "file_count": 0,
            "error": str(error),
        }
    intact = fp["digest"] == expected_digest
    return {
        "configured": True,
        "intact": intact,
        "paths": paths,
        "expected_digest": expected_digest,
        "actual_digest": fp["digest"],
        "file_count": fp["file_count"],
        "error": None if intact else f"Digest mismatch: expected {expected_digest}, got {fp['digest']}",
    }


def _issue_and_parent_state(client, issue_ref, meta_raw=None, issue_obj=None):
    if meta_raw is None:
        meta_raw, _ = client.run_json(["issue", "metadata", "list", issue_ref])
        if not isinstance(meta_raw, dict):
            raise CollabError("Expected flat JSON object from issue metadata list")

    yield meta_raw, issue_ref, False

    if issue_obj is None:
        issue_raw, _ = client.run_json(["issue", "get", issue_ref])
        issue_obj = unwrap_issue(issue_raw)

    parent_id = issue_obj.get("parent_issue_id")
    if isinstance(parent_id, str) and parent_id.strip() and parent_id.strip() != issue_obj.get("id"):
        parent_ref = parent_id.strip()
        parent_meta, _ = client.run_json(["issue", "metadata", "list", parent_ref])
        if not isinstance(parent_meta, dict):
            raise CollabError("Expected flat JSON object from parent issue metadata list")
        yield parent_meta, parent_ref, True


def _redline_source(records):
    # A child lock takes precedence. Without a lock, keep the child's own record.
    child = next(records)
    if parse_locked_redlines(child[0])[0] is not None:
        return child
    parent = next(records, None)
    return parent if parent and parse_locked_redlines(parent[0])[0] is not None else child


def resolve_effective_redlines_metadata(client, issue_ref, meta_raw=None, issue_obj=None):
    return _redline_source(_issue_and_parent_state(client, issue_ref, meta_raw, issue_obj))


def _landing_state(client, issue_ref, *, inspect_replies=True):
    # A parent can receive corrections or Advisor feedback independent of its file locks.
    records = list(_issue_and_parent_state(client, issue_ref))
    for metadata, ref, _ in records:
        _check_progress(client, ref, metadata, inspect_replies=inspect_replies)
    return _redline_source(iter(records))


def cmd_check_redlines(client, args):
    effective_meta, source_issue, inherited = resolve_effective_redlines_metadata(client, args.issue)
    repo_dir = args.repo or os.getcwd()
    report = verify_redlines_against_metadata(
        effective_meta,
        repo_dir,
        require_configured=bool(getattr(args, "require_configured", False)),
    )
    return {
        "issue_id": args.issue,
        "redline_source_issue": source_issue if report["configured"] else None,
        "inherited_from_parent": inherited if report["configured"] else False,
        "repo": str(Path(repo_dir).resolve()),
        **report,
    }


SHELL_TOOL_NAMES = {
    "bash", "shell", "powershell", "run_command", "terminal", "exec", "execute",
}
EDIT_TOOL_NAMES = {
    "write", "edit", "multiedit", "notebookedit", "write_file", "edit_file",
    "replace_file_content", "multi_replace_file_content", "apply_patch",
}
READ_ONLY_TOOL_NAMES = {
    "read", "read_file", "view_file", "glob", "grep", "ls", "find_by_name", "grep_search",
}
GIT_GLOBAL_OPTS_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
SAFE_GIT_STASH_SUBCMDS = {"create", "list", "show"}
PRE_PUSH_HOOK_MARKER = "# managed-by: multica-collab-pre-push"
ZERO_SHA_RE = re.compile(r"^0{40,64}$")


def _split_shell_segments(command):
    return [seg.strip() for seg in re.split(r"(?:&&|\|\||[;|\n])+", command) if seg.strip()]


def _tokenize_segment(segment):
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def _extract_git_subcommand(tokens):
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if "=" in tok and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            idx += 1
            continue
        if tok in ("env", "command", "sudo", "nohup"):
            idx += 1
            continue
        break
    if idx >= len(tokens):
        return None, []
    cmd_name = Path(tokens[idx]).name
    if cmd_name != "git":
        return None, []
    idx += 1
    while idx < len(tokens):
        tok = tokens[idx]
        if tok in GIT_GLOBAL_OPTS_WITH_ARG:
            idx += 2
            continue
        if any(tok.startswith(opt + "=") for opt in GIT_GLOBAL_OPTS_WITH_ARG if opt.startswith("--")):
            idx += 1
            continue
        if tok.startswith("-"):
            idx += 1
            continue
        return tok, tokens[idx + 1 :]
    return None, []


def _check_git_push_args(push_args, current_branch=None):
    positional = []
    idx = 0
    while idx < len(push_args):
        tok = push_args[idx]
        if tok == "--":
            positional.extend(push_args[idx + 1 :])
            break
        if tok == "--no-verify":
            return "Blocked 'git push --no-verify': bypassing Git pre-push guardrails is forbidden"
        if tok in ("--force", "-f", "--force-if-includes") or tok.startswith("--force-with-lease"):
            return f"Blocked force push ({tok!r}): non-fast-forward overwrites violate RSI safety rules"
        if tok in ("--mirror", "--all"):
            return f"Blocked 'git push {tok}': blanket push may target protected branches"
        if tok.startswith("-") and not tok.startswith("--") and "f" in tok[1:]:
            return f"Blocked force push flag ({tok!r}): non-fast-forward overwrites violate RSI safety rules"
        if tok in ("--repo", "--receive-pack", "--exec", "-o", "--push-option"):
            idx += 2
            continue
        if tok.startswith("-"):
            idx += 1
            continue
        positional.append(tok)
        idx += 1

    # Positional args: [remote, refspec1, refspec2, ...]
    refspecs = positional[1:] if len(positional) >= 2 else []
    if not refspecs and current_branch:
        try:
            normalize_branch_for_policy(current_branch)
        except CollabError as error:
            return f"Blocked git push from protected branch {current_branch!r}: {error}"
    for spec in refspecs:
        if spec.startswith("+"):
            return f"Blocked force refspec ({spec!r}): '+' force push is forbidden"
        dest = spec.split(":", 1)[1] if ":" in spec else spec
        if not dest:
            continue
        try:
            normalize_branch_for_policy(dest)
        except CollabError as error:
            return f"Blocked git push targeting protected branch: {error}"
    return None


def evaluate_shell_guard(command, is_worktree=False, current_branch=None):
    if not isinstance(command, str) or not command.strip():
        return None
    for segment in _split_shell_segments(command):
        tokens = _tokenize_segment(segment)
        if not tokens:
            continue
        subcmd, subargs = _extract_git_subcommand(tokens)
        if subcmd == "push":
            reason = _check_git_push_args(subargs, current_branch=current_branch)
            if reason:
                return reason
        elif subcmd == "reset":
            if "--hard" in subargs:
                return "Blocked 'git reset --hard': destructive history/worktree reset is forbidden"
        elif subcmd == "clean":
            for tok in subargs:
                if tok == "--force" or (tok.startswith("-") and not tok.startswith("--") and "f" in tok[1:]):
                    return f"Blocked 'git clean {tok}': forced untracked-file deletion is forbidden"
        elif subcmd == "stash" and is_worktree:
            stash_action = next((t for t in subargs if not t.startswith("-")), "push")
            if stash_action not in SAFE_GIT_STASH_SUBCMDS:
                return (
                    f"Blocked 'git stash {stash_action}' inside a managed worktree: "
                    "Git stash is shared across worktrees; use a commit or 'git stash create'"
                )
        else:
            # Check catastrophic rm -rf / , ~, ., .., .git
            idx = 0
            while idx < len(tokens) and (tokens[idx] in ("env", "command", "sudo") or ("=" in tokens[idx] and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[idx]))):
                idx += 1
            if idx < len(tokens) and Path(tokens[idx]).name == "rm":
                rm_args = tokens[idx + 1 :]
                has_r = any(
                    t == "--recursive" or (t.startswith("-") and not t.startswith("--") and ("r" in t[1:] or "R" in t[1:]))
                    for t in rm_args
                )
                has_f = any(
                    t == "--force" or (t.startswith("-") and not t.startswith("--") and "f" in t[1:])
                    for t in rm_args
                )
                if has_r and has_f:
                    targets = [t for t in rm_args if not t.startswith("-")]
                    for tgt in targets:
                        norm = tgt.rstrip("/") or "/"
                        if norm in {"/", "/*", "~", "$HOME", "${HOME}", ".", "..", ".git"} or norm.endswith("/.git"):
                            return f"Blocked destructive recursive delete ('rm -rf {tgt}')"
    return None


def _resolve_target_for_guard(file_path, repo_root):
    raw = Path(file_path)
    candidate = raw if raw.is_absolute() else (repo_root / raw)
    # Resolve existing ancestors while preserving non-existent leaf names cleanly.
    missing_parts = []
    cursor = Path(os.path.normpath(str(candidate)))
    while not cursor.exists() and cursor != cursor.parent:
        missing_parts.append(cursor.name)
        cursor = cursor.parent
    resolved = cursor.resolve()
    for part in reversed(missing_parts):
        resolved = resolved / part
    return resolved


def evaluate_edit_guard(file_path, repo_path, redline_paths=None, allow_dirs=None):
    if not isinstance(file_path, str) or not file_path.strip():
        return None
    repo_root = Path(repo_path).resolve()
    resolved = _resolve_target_for_guard(file_path.strip(), repo_root)
    try:
        rel_posix = resolved.relative_to(repo_root).as_posix()
        inside_repo = True
    except ValueError:
        rel_posix = None
        inside_repo = False

    if redline_paths and inside_repo:
        for rp in normalize_redline_paths(redline_paths):
            if rel_posix == rp or rel_posix.startswith(rp + "/"):
                return (
                    f"Blocked write/edit to locked Mandate redline path {rel_posix!r} "
                    f"(protected by redline entry {rp!r})"
                )

    if allow_dirs:
        norm_allows = normalize_redline_paths(allow_dirs)
        if not inside_repo:
            return f"Blocked write/edit outside repository allowed directories: {file_path!r}"
        if not any(rel_posix == ad or rel_posix.startswith(ad + "/") for ad in norm_allows):
            return (
                f"Blocked write/edit to {rel_posix!r}: path is outside allowed scope {norm_allows}"
            )
    return None


def cmd_guard_hook(client, args):
    if getattr(args, "input_file", None):
        try:
            raw_text = Path(args.input_file).read_text(encoding="utf-8")
        except OSError as error:
            raise CollabError(f"Cannot read --input-file: {error}") from error
    else:
        raw_text = sys.stdin.read()
    if not raw_text.strip():
        raise CollabError("guard-hook expects PreToolUse JSON payload on stdin (or --input-file)")
    try:
        payload = json.loads(raw_text)
    except ValueError as error:
        raise CollabError(f"Invalid JSON payload for guard-hook: {error}") from error
    if not isinstance(payload, dict):
        raise CollabError("guard-hook payload must be a JSON object")

    tool_name = str(payload.get("tool_name") or payload.get("tool") or "").strip()
    tool_low = tool_name.lower()
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}

    repo_dir = args.repo or os.getcwd()
    is_worktree = bool(getattr(args, "worktree", False))
    current_branch = None
    try:
        gstate = inspect_git_repo(repo_dir)
        current_branch = gstate.get("branch")
        if not is_worktree:
            is_worktree = bool(gstate.get("is_linked_worktree"))
    except CollabError:
        pass

    if tool_low in READ_ONLY_TOOL_NAMES:
        return {"decision": "allow", "tool_name": tool_name}

    # 1. Shell command guard (gstack /careful adapted for headless deny).
    cmd_text = tool_input.get("command") or tool_input.get("cmd") or tool_input.get("CommandLine")
    if isinstance(cmd_text, str) and (not tool_low or tool_low in SHELL_TOOL_NAMES or "command" in tool_input or "cmd" in tool_input):
        deny_reason = evaluate_shell_guard(cmd_text, is_worktree=is_worktree, current_branch=current_branch)
        if deny_reason:
            raise GuardDeniedError(deny_reason)

    # 2. File-edit guard (locked redline denylist + optional allow-dir freeze).
    file_target = (
        tool_input.get("file_path")
        or tool_input.get("path")
        or tool_input.get("target_file")
        or tool_input.get("notebook_path")
        or tool_input.get("Path")
        or tool_input.get("TargetFile")
    )
    if isinstance(file_target, str) and (not tool_low or tool_low in EDIT_TOOL_NAMES or any(k in tool_input for k in ("file_path", "target_file", "notebook_path", "Path", "TargetFile"))):
        redline_paths = list(getattr(args, "redline_paths", None) or [])
        issue_ref = getattr(args, "issue", None)
        if issue_ref:
            effective_meta, _, _ = resolve_effective_redlines_metadata(client, issue_ref)
            locked, _ = parse_locked_redlines(effective_meta)
            if locked:
                redline_paths.extend(locked)
        allow_dirs = list(getattr(args, "allow_dirs", None) or [])
        deny_reason = evaluate_edit_guard(
            file_target,
            repo_dir,
            redline_paths=redline_paths or None,
            allow_dirs=allow_dirs or None,
        )
        if deny_reason:
            raise GuardDeniedError(deny_reason)

    return {"decision": "allow", "tool_name": tool_name}


def cmd_pre_push_check(client, args):
    repo = Path(args.repo or os.getcwd())
    if not repo.exists() or not repo.is_dir():
        raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
    repo = repo.resolve()

    if getattr(args, "stdin_file", None):
        raw_lines = Path(args.stdin_file).read_text(encoding="utf-8").splitlines()
    else:
        raw_lines = sys.stdin.read().splitlines()

    checked_refs = []
    for raw_line in raw_lines:
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 4:
            raise CollabError(f"Malformed Git pre-push stdin line: {raw_line!r}")
        local_ref, local_sha, remote_ref, remote_sha = parts[:4]
        target = remote_ref
        if target.startswith("refs/heads/"):
            target = target[len("refs/heads/") :]
        elif target == "HEAD":
            sym = subprocess.run(
                ["git", "-C", str(repo), "symbolic-ref", "--quiet", "--short", "HEAD"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            target = sym.stdout.strip() if sym.returncode == 0 and sym.stdout.strip() else "HEAD"

        # Block protected branches (including deletions).
        if remote_ref.startswith("refs/heads/") or remote_ref == "HEAD":
            normalize_branch_for_policy(target)

        # Block non-fast-forward / force overwrites on existing remote refs.
        if (
            not ZERO_SHA_RE.fullmatch(local_sha)
            and not ZERO_SHA_RE.fullmatch(remote_sha)
            and local_sha != remote_sha
        ):
            anc = subprocess.run(
                ["git", "-C", str(repo), "merge-base", "--is-ancestor", remote_sha, local_sha],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if anc.returncode != 0:
                raise CollabError(
                    f"Non-fast-forward push to {remote_ref!r} ({remote_sha[:12]} -> {local_sha[:12]}) "
                    "is blocked by RSI pre-push guardrail"
                )
        checked_refs.append({"local_ref": local_ref, "remote_ref": remote_ref, "target": target})

    issue_ref = getattr(args, "issue", None) or os.environ.get("MULTICA_ISSUE_ID") or None
    redline_report = None
    redline_source_issue = None
    inherited_from_parent = False
    if issue_ref:
        effective_meta, redline_source_issue, inherited_from_parent = resolve_effective_redlines_metadata(
            client, issue_ref
        )
        redline_report = verify_redlines_against_metadata(effective_meta, repo, require_configured=False)

    return {
        "ok": True,
        "repo": str(repo),
        "checked_refs": checked_refs,
        "issue": issue_ref,
        "redline_source_issue": redline_source_issue if (redline_report and redline_report["configured"]) else None,
        "inherited_from_parent": inherited_from_parent if (redline_report and redline_report["configured"]) else False,
        "redlines": redline_report,
    }


def cmd_install_git_hooks(args):
    is_global = bool(getattr(args, "global_scope", False))
    is_worktree = bool(getattr(args, "worktree", False))
    if is_global and is_worktree:
        raise CollabError("--global and --worktree cannot be combined")

    repo = None
    explicit_hooks_dir = getattr(args, "hooks_dir", None)
    configure_hooks_path = True

    if is_global:
        scope = "global"
        hooks_dir = (
            Path(explicit_hooks_dir).expanduser().resolve()
            if explicit_hooks_dir
            else (Path.home() / ".config" / "multica" / "hooks").resolve()
        )
    else:
        repo = Path(args.repo or os.getcwd())
        if not repo.exists() or not repo.is_dir():
            raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
        repo = repo.resolve()
        git_state = inspect_git_repo(repo)
        if not git_state["is_git_repo"]:
            raise CollabError(f"Not a Git repository: {repo}")
        scope = "worktree" if is_worktree else "local"
        cdir_proc = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if cdir_proc.returncode != 0 or not cdir_proc.stdout.strip():
            raise CollabError(f"Failed to resolve git common dir for {repo}")
        common_dir = (repo / cdir_proc.stdout.strip()).resolve()

        if explicit_hooks_dir:
            hooks_dir = Path(explicit_hooks_dir).expanduser().resolve()
        elif is_worktree:
            hooks_dir = (common_dir / "multica-hooks").resolve()
        else:
            # Default local install uses Git's native <git-common-dir>/hooks with zero core.hooksPath config.
            hooks_dir = (common_dir / "hooks").resolve()
            existing_cfg = subprocess.run(
                ["git", "-C", str(repo), "config", "--get", "core.hooksPath"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if existing_cfg.returncode == 0 and existing_cfg.stdout.strip():
                existing_raw = existing_cfg.stdout.strip()
                existing_resolved = (
                    Path(existing_raw).expanduser().resolve()
                    if Path(existing_raw).is_absolute() or existing_raw.startswith("~")
                    else (repo / existing_raw).resolve()
                )
                if existing_resolved != hooks_dir:
                    raise CollabError(
                        f"Repository already configures core.hooksPath={existing_raw!r}, which would shadow "
                        f"{hooks_dir}; pass --hooks-dir <dir> to install into a custom hooks directory"
                    )
            configure_hooks_path = False

    hook_path = hooks_dir / "pre-push"
    bundled_helper_path = hooks_dir / "multica_collab.py"
    source_helper = Path(__file__).resolve()

    if hook_path.exists():
        if hook_path.is_symlink():
            raise CollabError(f"Refusing symlink hook path: {hook_path}")
        existing = hook_path.read_text(encoding="utf-8", errors="replace")
        if PRE_PUSH_HOOK_MARKER not in existing and not getattr(args, "force", False):
            raise CollabError(
                f"Existing unmanaged pre-push hook found at {hook_path}; pass --force to overwrite"
            )
    if bundled_helper_path.exists() and bundled_helper_path.is_symlink():
        raise CollabError(f"Refusing symlink helper path: {bundled_helper_path}")

    script_body = (
        "#!/usr/bin/env sh\n"
        f"{PRE_PUSH_HOOK_MARKER}\n"
        "set -eu\n"
        'HOOK_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"\n'
        'REPO_TOP="$(git rev-parse --show-toplevel)"\n'
        'HELPER="$HOOK_DIR/multica_collab.py"\n'
        'if [ -n "${MULTICA_WORKSPACE_ID:-}" ]; then\n'
        '  set -- --workspace-id "$MULTICA_WORKSPACE_ID"\n'
        "else\n"
        "  set --\n"
        "fi\n"
        'if [ -n "${MULTICA_ISSUE_ID:-}" ]; then\n'
        '  exec python3 -B "$HELPER" "$@" pre-push-check --repo "$REPO_TOP" --issue "$MULTICA_ISSUE_ID"\n'
        "else\n"
        '  exec python3 -B "$HELPER" "$@" pre-push-check --repo "$REPO_TOP"\n'
        "fi\n"
    )

    if getattr(args, "dry_run", False):
        return {
            "dry_run": True,
            "repo": str(repo) if repo else None,
            "hooks_dir": str(hooks_dir),
            "hook_path": str(hook_path),
            "bundled_helper_path": str(bundled_helper_path),
            "scope": scope,
            "configured_hooks_path": str(hooks_dir) if configure_hooks_path else None,
        }

    hooks_dir.mkdir(parents=True, exist_ok=True)
    bundled_helper_path.write_bytes(source_helper.read_bytes())
    bundled_helper_path.chmod(0o755)
    hook_path.write_text(script_body, encoding="utf-8")
    hook_path.chmod(0o755)

    if configure_hooks_path:
        if scope == "global":
            cfg_cmd = ["git", "config", "--global", "core.hooksPath", str(hooks_dir)]
        elif scope == "worktree":
            ext = subprocess.run(
                ["git", "-C", str(repo), "config", "extensions.worktreeConfig", "true"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if ext.returncode != 0:
                raise CollabError(f"Failed to enable extensions.worktreeConfig: {ext.stderr.strip()}")
            cfg_cmd = ["git", "-C", str(repo), "config", "--worktree", "core.hooksPath", str(hooks_dir)]
        else:
            cfg_cmd = ["git", "-C", str(repo), "config", "core.hooksPath", str(hooks_dir)]

        cfg = subprocess.run(cfg_cmd, capture_output=True, text=True, timeout=15)
        if cfg.returncode != 0:
            raise CollabError(f"Failed to configure core.hooksPath: {cfg.stderr.strip()}")

    return {
        "dry_run": False,
        "installed": True,
        "repo": str(repo) if repo else None,
        "hooks_dir": str(hooks_dir),
        "hook_path": str(hook_path),
        "bundled_helper_path": str(bundled_helper_path),
        "scope": scope,
        "configured_hooks_path": str(hooks_dir) if configure_hooks_path else None,
    }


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


def resolve_ledger_path(repo_path=None, explicit_ledger=None):
    if explicit_ledger:
        path = Path(explicit_ledger).expanduser().resolve()
        if path.exists() and path.is_symlink():
            raise CollabError(f"Refusing symlink ledger path: {path}")
        return path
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
    settle_once=False,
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
        if settle_once and not needs_header:
            history = read_ledger_entries(path, limit=None, status_filter=status, issue_refs={entry["issue"]})
            matches = [row for row in history["recent_entries"] if row["cycle"] == entry["cycle"]]
            if matches:
                if len(matches) == 1 and all(matches[0][k] == entry[k] for k in LEDGER_COLUMNS if k != "ts"):
                    return matches[0]
                raise CollabError("A different measurement already exists for this cycle. Reconcile the evidence.")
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
        if idx == 0 and parts == list(LEDGER_COLUMNS[:len(parts)]):
            continue
        while len(parts) < len(LEDGER_COLUMNS):
            parts.append("")
        row = dict(zip(LEDGER_COLUMNS, parts[: len(LEDGER_COLUMNS)]))
        if issue_refs is not None and row["issue"] not in issue_refs:
            continue
        entries.append(row)
        # Preflight resolves the issue key and UUID to one scope. Keep the audit trail intact.
        key = (row["issue"] if issue_refs is None else None, row["hypothesis"])
        if row["status"] == "keep":
            active.pop(key, None)
        elif row["status"] == "no-gain" and row["hypothesis"].strip() and row["metric_delta"].strip():
            active.pop(key, None)
            active[key] = row

    dead_ends = list(active.values())
    filtered = [row for row in entries if row.get("status") == status_filter] if status_filter else entries
    cap = max(0, int(limit)) if limit is not None else len(filtered)
    recent_entries = filtered[-cap:] if cap > 0 else []
    recent_dead_ends = dead_ends[-cap:] if cap > 0 else []
    return {
        "path": str(path),
        "exists": True,
        "total_entries": len(entries),
        "dead_end_count": len(dead_ends),
        "recent_dead_ends": recent_dead_ends,
        "recent_entries": recent_entries,
    }


def summarize_ledger_for_preflight(repo_path, issue_refs, skip_git=False):
    empty = {
        "path": None,
        "exists": False,
        "total_entries": 0,
        "dead_end_count": 0,
        "recent_dead_ends": [],
        "recent_entries": [],
    }
    if skip_git:
        return empty
    try:
        ledger_path = resolve_ledger_path(repo_path)
        return read_ledger_entries(ledger_path, limit=5, issue_refs=issue_refs)
    except CollabError:
        return empty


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


def _restore_local_head(repo, pre_land_head):
    cur = _git_run(repo, "rev-parse", "HEAD")
    if cur.returncode == 0 and cur.stdout.strip() != pre_land_head:
        _git_run(repo, "reset", "--hard", pre_land_head)


def cmd_land(client, args):
    repo = Path(args.repo or os.getcwd())
    if not repo.exists() or not repo.is_dir():
        raise CollabError(f"Repository path does not exist or is not a directory: {repo}")
    repo = repo.resolve()

    target_branch = normalize_branch_for_policy(args.target_branch)
    # Strip any remote/ref prefix so git fetch/push refs/heads/<branch> stays canonical.
    clean_branch = target_branch
    for prefix in ("refs/heads/", "refs/remotes/origin/", "origin/"):
        if clean_branch.lower().startswith(prefix):
            clean_branch = clean_branch[len(prefix) :]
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

    head_sha = git_state["head_sha"]
    revert_sha = getattr(args, "revert_sha", None)
    expected_sha = getattr(args, "expected_candidate_sha", None)
    for option, value in (("--expected-candidate-sha", expected_sha), ("--revert", revert_sha)):
        if value is None:
            continue
        if not re.fullmatch(r"[0-9a-fA-F]{7,64}", value):
            raise CollabError(f"{option} requires a commit ID from the review or landing record")
        matches = _git_run(repo, "rev-parse", f"--disambiguate={value.lower()}")
        if matches.returncode or matches.stdout.splitlines() != [head_sha]:
            raise CollabError(f"{option} must uniquely identify the current HEAD")

    issue_ref = getattr(args, "issue", None) or os.environ.get("MULTICA_ISSUE_ID") or None
    effective_meta = None
    redline_source = None
    redline_inherited = False
    if issue_ref:
        if revert_sha:
            effective_meta, redline_source, redline_inherited = resolve_effective_redlines_metadata(client, issue_ref)
        else:
            effective_meta, redline_source, redline_inherited = _landing_state(client, issue_ref, inspect_replies=args.dry_run)
        verify_redlines_against_metadata(effective_meta, repo, require_configured=False)

    common_dir = resolve_git_common_dir(repo)
    ledger_path = resolve_ledger_path(repo, getattr(args, "ledger", None))
    lock_path = common_dir / DEFAULT_LAND_LOCK_FILENAME
    verify_cmd = getattr(args, "verify_cmd", None)
    mode = "revert" if revert_sha else "land"

    remote_ref = f"refs/heads/{clean_branch}"
    rollback_base = None
    if revert_sha is not None:
        rollback_base = _rollback_base(repo, ledger_path, clean_branch, head_sha)

    if getattr(args, "dry_run", False):
        if rollback_base and _remote_tip(repo, remote_ref) != head_sha:
            raise CollabError("Target is no longer at the requested landing. Review subsequent changes manually.")
        return {
            "dry_run": True,
            "mode": mode,
            "rollback_base_sha": rollback_base,
            "repo": str(repo),
            "branch": git_state["branch"],
            "head_sha": head_sha,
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

    with _repo_file_lock(lock_path, timeout=lock_timeout):
        pre_land_head = _git_run(repo, "rev-parse", "HEAD").stdout.strip()
        if not pre_land_head or pre_land_head != head_sha:
            raise CollabError("Task HEAD changed while waiting for the landing lock")
        candidate_sha = pre_land_head

        # 1. Fetch latest target_branch from origin (if it already exists remotely).
        remote_tip = _remote_tip(repo, remote_ref)
        if rollback_base and remote_tip != head_sha:
            raise CollabError("Target is no longer at the requested landing. Review subsequent changes manually.")
        if remote_tip and not rollback_base:
            fetch = _git_run(repo, "fetch", "origin", remote_ref)
            if fetch.returncode != 0:
                raise CollabError(f"git fetch origin {clean_branch} failed: {fetch.stderr.strip()}")
            if _git_run(repo, "rev-parse", "FETCH_HEAD").stdout.strip() != remote_tip:
                raise CollabError("Target changed during fetch. Retry after reviewing the new target.")
            anc = _git_run(repo, "merge-base", "--is-ancestor", remote_tip, "HEAD")
            if anc.returncode != 0:
                merge = _git_run(repo, "merge", "--no-edit", remote_tip)
                if merge.returncode != 0:
                    _git_run(repo, "merge", "--abort")
                    _restore_local_head(repo, pre_land_head)
                    append_ledger_entry(
                        ledger_path,
                        status="conflict",
                        issue=issue_ref or "",
                        cycle=cycle_val if cycle_val is not None else "",
                        candidate_sha=candidate_sha,
                        metric_delta=metric_delta,
                        hypothesis=hypothesis,
                        note=f"Merge conflict against origin/{clean_branch}",
                    )
                    raise CollabError(
                        f"Merge conflict integrating origin/{clean_branch}; aborted cleanly without pushing"
                    )

        # A landing may span several commits or have the old target as its second parent.
        if rollback_base:
            status = _git_run(repo, "status", "--porcelain")
            if status.returncode or status.stdout:
                raise CollabError("Cannot confirm a clean worktree under the rollback lock")
            restore = _git_run(repo, "read-tree", "-m", "-u", head_sha, rollback_base)
            if restore.returncode:
                raise CollabError(f"Cannot restore the prior target tree: {restore.stderr.strip()}")
            commit = _git_run(repo, "commit", "-m", f"Revert landing {head_sha} to {rollback_base}")
            if commit.returncode:
                undo = _git_run(repo, "read-tree", "-m", "-u", rollback_base, head_sha)
                if undo.returncode:
                    raise CollabError(f"Rollback commit failed. Inspect the local index: {undo.stderr.strip()}")
                raise CollabError(f"Cannot commit the rollback: {commit.stderr.strip()}")

        # 3. Post-integration verification command (runs on the combined integrated tree BEFORE push!).
        if verify_cmd:
            try:
                vproc = subprocess.run(
                    verify_cmd,
                    shell=True,
                    cwd=str(repo),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except OSError as error:
                _restore_local_head(repo, pre_land_head)
                raise CollabError(f"Post-merge verification command error: {type(error).__name__}") from error
            if vproc.returncode != 0:
                _restore_local_head(repo, pre_land_head)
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
                raise CollabError(
                    f"Post-merge verification failed (exit {vproc.returncode}); rolled back local merge without pushing"
                )

        # 4. Re-verify locked redlines AFTER merge/revert and verification command.
        redline_report = None
        if effective_meta is not None:
            try:
                if not revert_sha:
                    # A pause or a corrected review may arrive while waiting for the lock or running checks.
                    fresh, source, _ = _landing_state(client, issue_ref)
                    if source != redline_source or parse_locked_redlines(fresh) != parse_locked_redlines(effective_meta):
                        raise CollabError("The redline lock changed during landing. Recheck the approved candidate.")
                redline_report = verify_redlines_against_metadata(effective_meta, repo, require_configured=False)
            except CollabError:
                _restore_local_head(repo, pre_land_head)
                raise

        # 5. Non-force push onto target_branch (passes through .git/hooks/pre-push) + remote readback.
        landed_sha = _git_run(repo, "rev-parse", "HEAD").stdout.strip()
        if rollback_base:
            trees = _git_run(repo, "rev-parse", f"{rollback_base}^{{tree}}", f"{landed_sha}^{{tree}}")
            ids = trees.stdout.splitlines()
            if trees.returncode or len(ids) != 2 or ids[0] != ids[1]:
                _restore_local_head(repo, pre_land_head)
                raise CollabError("Rollback did not restore the complete previous target tree")
        push = _git_run(repo, "push", "origin", f"HEAD:refs/heads/{clean_branch}", timeout=120)
        if push.returncode != 0:
            _restore_local_head(repo, pre_land_head)
            raise CollabError(
                f"git push origin HEAD:{clean_branch} failed: {(push.stderr or push.stdout).strip()}"
            )

        readback = _git_run(repo, "ls-remote", "origin", f"refs/heads/{clean_branch}")
        if readback.returncode != 0 or not readback.stdout.strip():
            raise CollabError(f"Remote readback failed for refs/heads/{clean_branch}")
        remote_sha = readback.stdout.strip().split()[0]
        if remote_sha != landed_sha:
            raise CollabError(
                f"Remote readback mismatch for {clean_branch}: expected {landed_sha}, observed {remote_sha}"
            )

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
        ledger_status = "reverted" if revert_sha else "keep"
        ledger_entry = append_ledger_entry(
            ledger_path,
            status=ledger_status,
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


def _return_signal(content):
    """Only an explicit final BLOCKER line distinguishes a return from progress."""
    if not isinstance(content, str):
        return None
    lines = content.rstrip().splitlines()
    for i, line in enumerate(lines):
        match = BLOCKER_LINE_RE.match(line)
        if not match:
            continue
        cleaned = re.sub(r"[`*_~]+", "", match.group(1)).strip().lower()
        if cleaned not in EMPTY_BLOCKER_VALUES:
            return "stop"
        if cleaned and i == len(lines) - 1:
            return "complete"
    return None


def _summarize_children(children_raw):
    items = flatten_children_response(children_raw)
    by_status = {}
    summary_items = []
    for item in items:
        status = item.get("status") or "unknown"
        by_status[status] = by_status.get(status, 0) + 1
        summary_items.append(
            {
                "id": item.get("id"),
                "identifier": item.get("identifier"),
                "title": item.get("title"),
                "status": item.get("status"),
                "stage": item.get("stage"),
                "assignee_id": item.get("assignee_id"),
            }
        )
    summary_items.sort(
        key=lambda x: (
            x["stage"] is None,
            x["stage"] if x["stage"] is not None else 0,
            x.get("identifier") or "",
            x.get("id") or "",
        )
    )
    return {
        "total": len(summary_items),
        "by_status": dict(sorted(by_status.items())),
        "items": summary_items,
    }


def _compute_triage(comments_raw, runs_raw, meta_raw, issue_obj, dispatch_override=None, expected_override=None):
    if isinstance(comments_raw, dict) and isinstance(comments_raw.get("comments"), list):
        comments = comments_raw["comments"]
    elif isinstance(comments_raw, list):
        comments = comments_raw
    else:
        raise CollabError("Expected JSON array from issue comment list")

    if not isinstance(runs_raw, list):
        raise CollabError("Expected JSON array from issue runs")

    run_by_id = {}
    lead_agent_ids = set()
    for row in runs_raw:
        if not isinstance(row, dict):
            continue
        rid = row.get("id") or row.get("task_id")
        if rid:
            run_by_id[rid] = row
        if row.get("is_leader_task") is True and row.get("agent_id"):
            lead_agent_ids.add(row["agent_id"])

    dispatch_id = dispatch_override or meta_raw.get("dispatch_comment_id")
    if isinstance(dispatch_id, str):
        dispatch_id = dispatch_id.strip() or None
    else:
        dispatch_id = None

    comments_by_id = {}
    for c in comments:
        if isinstance(c, dict) and c.get("id"):
            comments_by_id[c["id"]] = c

    worker_ids = set()
    if dispatch_id and dispatch_id in comments_by_id:
        disp = comments_by_id[dispatch_id]
        mentions = re.findall(r"\[@([^\]]+)\]\(mention://agent/([^\s)]+)\)", disp.get("content") or "")
        worker_ids = {aid for name, aid in mentions if name.strip().casefold() != "advisor"}
        disp_run = run_by_id.get(disp.get("source_task_id"), {})
        disp_agent = disp_run.get("agent_id") or disp.get("author_id")
        if disp_agent:
            lead_agent_ids.add(disp_agent)

    if not lead_agent_ids and issue_obj.get("assignee_type") == "agent" and issue_obj.get("assignee_id"):
        lead_agent_ids.add(issue_obj["assignee_id"])

    # Preserve thread order on equal timestamps. Comment IDs are opaque.
    sorted_comments = sorted(comments_by_id.values(), key=lambda c: c.get("created_at") or "")
    positions = {c["id"]: i for i, c in enumerate(sorted_comments)}
    last_processed = meta_raw.get("last_processed_comment_id")
    cutoff = positions.get(last_processed, -1)
    dispatch_start = positions.get(dispatch_id, -1)
    worker_returns = []
    completed = set()
    review_ids = []
    changed_returns = {}
    for index, c in enumerate(sorted_comments):
        cid = c["id"]
        if c.get("author_type") == "member":
            if index > max(cutoff, dispatch_start):
                review_ids.append(cid)
            continue
        if dispatch_id:
            if cid == dispatch_id or c.get("parent_id") != dispatch_id:
                if index > max(cutoff, dispatch_start) and _return_signal(c.get("content")) == "stop":
                    review_ids.append(cid)
                continue
        else:
            if not c.get("parent_id"):
                continue
        run = run_by_id.get(c.get("source_task_id"), {})
        if run.get("is_leader_task") is True:
            continue
        agent_id = run.get("agent_id") or c.get("author_id")
        if agent_id and agent_id in lead_agent_ids:
            continue
        content = c.get("content") or ""
        signal = _return_signal(content)
        if not signal:
            # Only Lead can decide whether the follow-up changes an earlier verdict.
            if agent_id in completed or agent_id in changed_returns:
                completed.discard(agent_id)
                changed_returns[agent_id] = cid
            continue
        changed_returns.pop(agent_id, None)
        if signal == "complete":
            if not agent_id or (worker_ids and agent_id not in worker_ids):
                continue
            completed.add(agent_id)
        else:
            completed.discard(agent_id)
        worker_returns.append(
            {
                "comment_id": cid,
                "agent_id": agent_id,
                "source_task_id": c.get("source_task_id"),
                "created_at": c.get("created_at"),
                "char_len": len(content),
                "has_blocker": signal == "stop",
            }
        )

    review_ids.extend(cid for cid in changed_returns.values() if positions[cid] > cutoff)
    unprocessed = [r for r in worker_returns if positions[r["comment_id"]] > cutoff]
    advisor_cursor = meta_raw.get("advisor_last_comment_id")
    advice_pending = bool(dispatch_id and meta_raw.get("advisor_severity") in ("nit", "concern") and (
        advisor_cursor == dispatch_id or comments_by_id.get(advisor_cursor, {}).get("parent_id") == dispatch_id
    ))

    if expected_override is not None:
        if expected_override < 0:
            raise CollabError(f"--expected-returns cannot be negative ({expected_override})")
        expected_returns = expected_override
    else:
        expected_returns = _read_int_field(meta_raw, "expected_returns", 0)

    expected_returns = max(expected_returns, len(worker_ids))
    received_returns = len(completed)
    has_stop_signal = meta_raw.get("advisor_severity") == "blocker" or any(r["has_blocker"] for r in unprocessed)

    if has_stop_signal:
        recommended_action = "stop_loss_now"
    elif review_ids or advice_pending:
        recommended_action = "reassess_now"
    elif last_processed and not unprocessed:
        recommended_action = "already_processed"
    elif not dispatch_id or not expected_returns or received_returns < expected_returns:
        recommended_action = "no_action_wait"
    else:
        recommended_action = "adjudicate_now"

    return {
        "dispatch_comment_id": dispatch_id,
        "last_processed_comment_id": last_processed,
        "last_verdict_comment_id": meta_raw.get("last_verdict_comment_id"),
        "expected_returns": expected_returns,
        "received_returns": received_returns,
        "distinct_worker_agents": len(completed),
        "missing_returns": max(0, expected_returns - received_returns) if expected_returns > 0 else 0,
        "has_stop_signal": has_stop_signal,
        "review_comment_ids": review_ids,
        "advice_pending": advice_pending,
        "unprocessed_returns": unprocessed,
        "recommended_action": recommended_action,
    }


def _check_progress(client, issue_ref, metadata, *, inspect_replies=True):
    """Pause a dependent action for unresolved input. Lead interprets the underlying evidence."""
    if metadata.get("advisor_severity") == "blocker":
        raise CollabError("Resolve the Advisor blocker before proceeding")
    if metadata.get("last_transition") == "finish":
        raise CollabError("This RSI series has finished")
    paused, reasons = evaluate_rsi_flags(metadata)
    if paused:
        raise CollabError(f"RSI checkpoint pending: {', '.join(reasons)}")
    if inspect_replies and metadata.get("dispatch_comment_id"):
        runs, _ = client.run_json(["issue", "runs", issue_ref])
        comments, _ = client.run_json(["issue", "comment", "list", issue_ref, "--full"])
        triage = _compute_triage(comments, runs, metadata, {})
        if triage["has_stop_signal"] or triage["review_comment_ids"]:
            raise CollabError("Reconcile new feedback with preflight --triage before proceeding")


def cmd_preflight(client, args):
    include_triage = bool(getattr(args, "triage", False))
    skip_git = bool(getattr(args, "no_git", False))
    dispatch_override = getattr(args, "dispatch_comment", None)
    expected_override = getattr(args, "expected_returns", None)

    with ThreadPoolExecutor(max_workers=6) as pool:
        f_issue = pool.submit(client.run_json, ["issue", "get", args.issue])
        f_siblings = pool.submit(client.run_json, ["issue", "runs", args.issue, "--siblings"])
        f_meta = pool.submit(client.run_json, ["issue", "metadata", "list", args.issue])
        f_children = pool.submit(client.run_json, ["issue", "children", args.issue])
        f_git = None if skip_git else pool.submit(inspect_git_repo, args.repo or os.getcwd())
        f_runs = pool.submit(client.run_json, ["issue", "runs", args.issue]) if include_triage else None

        issue_raw, _ = f_issue.result()
        siblings_raw, siblings_stderr = f_siblings.result()
        meta_raw, _ = f_meta.result()
        children_raw, _ = f_children.result()
        git_state = None if f_git is None else f_git.result()
        runs_raw = f_runs.result()[0] if f_runs is not None else None

    issue = unwrap_issue(issue_raw)
    issue_uuid = issue["id"]
    issue_ident = issue.get("identifier")

    if not isinstance(siblings_raw, list):
        raise CollabError("Expected JSON array from issue runs --siblings")

    runs = []
    other_issue_count = 0
    for row in siblings_raw:
        if not isinstance(row, dict):
            continue
        run_id = row.get("task_id") or row.get("id")
        row_issue_id = row.get("issue_id")
        row_ident = row.get("issue_identifier")
        is_same_issue = (row_issue_id == issue_uuid) or (
            bool(issue_ident) and row_ident == issue_ident
        )
        if not is_same_issue:
            other_issue_count += 1
        runs.append(
            {
                "task_id": run_id,
                "issue_id": row_issue_id,
                "issue_identifier": row_ident,
                "issue_title": row.get("issue_title"),
                "agent_id": row.get("agent_id"),
                "status": row.get("status"),
                "started_at": row.get("started_at"),
            }
        )

    stderr_note = siblings_stderr.strip()
    truncated = ("truncat" in stderr_note.lower()) or (len(runs) >= 20 and bool(stderr_note))

    if not isinstance(meta_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")

    children_summary = _summarize_children(children_raw)

    redline_meta = meta_raw
    redline_source = issue_uuid
    redline_inherited = False
    parent_meta_cache = None
    try:
        effective_meta, redline_source, redline_inherited = resolve_effective_redlines_metadata(
            client, args.issue, meta_raw=meta_raw, issue_obj=issue
        )
        redline_meta = effective_meta
        if redline_inherited:
            parent_meta_cache = effective_meta
    except CollabError:
        pass
    redlines_summary = summarize_redlines_for_preflight(
        redline_meta,
        args.repo or os.getcwd(),
        skip_git=skip_git,
    )
    if redlines_summary.get("configured"):
        redlines_summary["source_issue"] = redline_source
        redlines_summary["inherited_from_parent"] = redline_inherited

    language_summary = resolve_output_language(client, issue, meta_raw, parent_meta=parent_meta_cache)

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
        "language": language_summary,
        "children": children_summary,
        "sibling_runs": {
            "count": len(runs),
            "other_issue_count": other_issue_count,
            "overlap_risk": other_issue_count > 0,
            "truncated": truncated,
            "warning": stderr_note if truncated else None,
            "runs": runs,
        },
        "git": git_state,
        "redlines": redlines_summary,
        "ledger": summarize_ledger_for_preflight(
            args.repo or os.getcwd(), {args.issue, issue_uuid, issue_ident} - {None, ""}, skip_git=skip_git
        ),
    }

    # Pins are mutable navigation aids. Keep their bodies out of triage and approvals.
    pins = issue.get("pinned_comments")
    if isinstance(pins, list):
        items = [
            {"id": pin["id"], "revision": pin.get("revision")}
            for pin in pins[:3] if isinstance(pin, dict) and pin.get("id")
        ]
        result["issue"]["pinned_comments"] = {
            "total": len(pins), "items": items, "truncated": len(items) < len(pins),
        }

    if include_triage:
        # Human corrections can arrive outside the current dispatch, including in folded threads.
        comments_raw, _ = client.run_json(["issue", "comment", "list", args.issue, "--full"])
        result["triage"] = _compute_triage(
            comments_raw,
            runs_raw,
            meta_raw,
            issue,
            dispatch_override=dispatch_override,
            expected_override=expected_override,
        )

    return result


def _auto_cycle_limit(state):
    limit = _read_int_field(state, "auto_cycle_limit", 2)
    if limit < 1:
        raise CollabError("auto_cycle_limit must be a positive integer")
    return limit


def evaluate_rsi_flags(state):
    mode = state.get("autonomy_mode")
    if mode is not None and mode not in AUTONOMY_MODES:
        raise CollabError(f"Invalid autonomy_mode {mode!r}; expected one of {AUTONOMY_MODES}")

    if "target_branch" in state and state["target_branch"] is not None:
        normalize_branch_for_policy(state["target_branch"])

    auto_cycles = _read_int_field(state, "consecutive_autonomy_cycles")
    no_gain = _read_int_field(state, "consecutive_no_gain")
    if auto_cycles < 0 or no_gain < 0:
        raise CollabError("RSI cycle counters cannot be negative")
    reasons = []
    transition = state.get("last_transition")
    if transition == "finish":
        return False, []
    if transition in ("cycle-pass", "no-gain"):
        reasons.append(f"completed cycle at checkpoint: {transition}")
    if mode == "auto" and auto_cycles >= _auto_cycle_limit(state):
        reasons.append("authorized automatic cycles complete")
    if transition == "key-node":
        reasons.append("transition=key-node")
    return bool(reasons), reasons


def cmd_state_get(client, args):
    if args.key is not None:
        validate_metadata_key(args.key)
        scalar, _ = client.run_json(["issue", "metadata", "get", args.issue, "--key", args.key])
        if isinstance(scalar, (dict, list)):
            raise CollabError("Unexpected structured response from issue metadata get")
        return {
            "issue_id": args.issue,
            "key": args.key,
            "value": scalar,
            "type": scalar_type_name(scalar),
        }

    meta_raw, _ = client.run_json(["issue", "metadata", "list", args.issue])
    if not isinstance(meta_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")
    has_rsi = any(k in meta_raw for k in RSI_STATE_KEYS)
    key_node, reasons = evaluate_rsi_flags(meta_raw) if has_rsi else (False, [])
    return {
        "issue_id": args.issue,
        "metadata": meta_raw,
        "finished": meta_raw.get("last_transition") == "finish",
        "key_node_required": key_node or bool(meta_raw.get("key_node_required")),
        "key_node_reasons": reasons,
    }


def _read_int_field(mapping, key, default=0):
    if key not in mapping or mapping[key] is None:
        return default
    val = mapping[key]
    if isinstance(val, bool) or not isinstance(val, int):
        try:
            val = int(str(val).strip())
        except ValueError as error:
            raise CollabError(f"Stored metadata key {key!r} is not an integer: {mapping[key]!r}") from error
    return val


def _human_comments(client, issue_ref):
    comments_raw, _ = client.run_json(["issue", "comment", "list", issue_ref, "--full"])
    if isinstance(comments_raw, dict) and isinstance(comments_raw.get("comments"), list):
        comments = comments_raw["comments"]
    elif isinstance(comments_raw, list):
        comments = comments_raw
    else:
        raise CollabError("Expected JSON array from issue comment list")

    members = [c for c in comments if isinstance(c, dict) and c.get("author_type") == "member"]
    if any(not c.get("id") or not c.get("created_at") for c in members):
        raise CollabError("Cannot verify human comment identity or order")
    try:
        return sorted(members, key=lambda c: datetime.fromisoformat(c["created_at"]))
    except (ValueError, TypeError) as error:
        raise CollabError("Cannot order human decision comments") from error


def _approves_continuation(decision):
    # Match the whole instruction so a later pause cannot be hidden by an affirmative prefix.
    english = (
        r"(?:yes,? )?(?:please )?(?:(?:approve|steer) (?:&|and) )?(?:continue|proceed|go ahead)"
        r"(?: with (?:the (?:plan|next cycle)|cycle \d+))?"
    )
    cycle = r"(?:下一轮|第[一二三四五六七八九十\d]+轮|cycle *\d+)"
    chinese = (
        r"(?:(?:好[的啊]?|可以|没问题|同意|那就|请|按计划|按原方案)[，, ]*)*"
        rf"(?:批准|调整方向)?(?:继续|接着)(?:执行|跑|做|推进)? *{cycle}?吧?"
    )
    # Older cards sometimes include a numeric resource limit. It never changes state here.
    detail = r"(?:[，,] *(?:非缓存)?预算(?:扩展|调整|提高)至 *[\d,]+(?:[（(]\+[\d.]+[mk万]?[）)])?)?"
    return bool(re.fullmatch(english, decision) or re.fullmatch(
        rf"{chinese}{detail}(?:[，,] *启动 *{cycle})?", decision
    ))


def _personal_project_owner(client, issue_ref, project_id):
    """Check the actual issue and membership. Visibility alone does not identify a personal project."""
    raw, _ = client.run_json(["issue", "get", issue_ref])
    issue = unwrap_issue(raw)
    workspace = issue.get("workspace_id")
    if not workspace or not project_id.strip() or issue.get("project_id") != project_id:
        raise CollabError("The issue must belong to the designated personal project")
    project, _ = client.run_json(["project", "get", project_id])
    if (not isinstance(project, dict) or project.get("id") != project_id
            or project.get("workspace_id") != workspace or project.get("archived_at")):
        raise CollabError("Cannot verify an active personal project in this workspace")
    members, _ = client.run_json(["workspace", "member", "list", workspace])
    if not isinstance(members, list) or len(members) != 1 or not isinstance(members[0], dict):
        raise CollabError("Personal steering requires a single-owner workspace")
    owner = members[0]
    if owner.get("workspace_id") != workspace or owner.get("role") != "owner" or not owner.get("user_id"):
        raise CollabError("Cannot verify the personal workspace owner")
    return owner["user_id"]


def _verify_human_steer_comment(client, issue_ref, current_raw, human_comment_id, relock, personal_project):
    owner_id = _personal_project_owner(client, issue_ref, personal_project) if personal_project is not None else None
    members = _human_comments(client, issue_ref)
    if not members:
        raise CollabError("No new human member comment for this decision")
    latest = members[-1]
    # MCP writes carry the member's identity. Filtering them earlier could revive an old approval.
    if owner_id:
        if (latest.get("author_id") != owner_id or latest.get("source_task_id")
                or latest.get("actor_source") not in (None, "", "mcp")):
            raise CollabError("The latest instruction is not from the verified personal project owner")
    elif latest.get("actor_source"):
        raise CollabError("External instructions require a designated personal project")
    if len(members) > 1 and datetime.fromisoformat(latest["created_at"]) == datetime.fromisoformat(members[-2]["created_at"]):
        raise CollabError("Cannot distinguish the latest human decision from another simultaneous reply")
    if human_comment_id is not None and latest["id"] != human_comment_id.strip():
        raise CollabError("Only the latest human comment can authorize continuation")
    for key in ("key_node_after_comment_id", "last_human_steer_comment_id"):
        previous = current_raw.get(key)
        if previous and not any(c["id"] == previous for c in members[:-1]):
            raise CollabError("Cannot verify a new human decision after the checkpoint and previous approval")

    decision = (latest.get("content") or "").strip().casefold().rstrip(".!。！")
    if relock:
        if decision not in {"approve redline update & continue", "批准更新红线并继续"}:
            raise CollabError("Changing redlines requires explicit approval of the redline update")
    elif not _approves_continuation(decision):
        raise CollabError("No clear instruction to resume the pending proposal. Keep it paused.")
    return latest["id"]


def cmd_state_set(client, args):
    if args.rsi_transition not in RSI_OUTCOMES or not (args.ledger or args.repo):
        return _set_issue_state(client, args)
    # A positive result can use a standalone redline directory without a Git ledger.
    if not args.ledger and args.rsi_transition in ("cycle-pass", "chain-auto") and not (Path(args.repo) / ".git").exists():
        return _set_issue_state(client, args)
    # Serialize read/decide/write across workers sharing the experiment history.
    try:
        path = resolve_ledger_path(args.repo, args.ledger)
        if path.exists() and not path.is_file():
            raise CollabError("The RSI ledger must be a file")
        if args.dry_run:
            return _set_issue_state(client, args)
        with _repo_file_lock(path.with_name(path.name + ".settle.lock")):
            return _set_issue_state(client, args, path)
    except OSError as error:
        raise CollabError(f"Cannot record the RSI result: {error}") from error


def _set_issue_state(client, args, ledger_path=None):
    explicit_updates = {}

    for entry in args.set_items or []:
        key, val, vtype = parse_set_entry(entry)
        if key == "auto_cycle_limit":
            if args.rsi_transition not in ("init", "human-steer") or vtype != "number" or val < 1:
                raise CollabError("Set a positive auto_cycle_limit at init or verified human-steer")
        if key in RSI_GUARDED_KEYS:
            raise CollabError(
                f"Metadata key {key!r} is managed by --rsi-transition and cannot be set directly via --set"
            )
        explicit_updates[key] = (val, vtype)

    if args.autonomy_mode is not None:
        explicit_updates["autonomy_mode"] = (args.autonomy_mode, "string")
    if args.target_branch is not None:
        normalize_branch_for_policy(args.target_branch)
        explicit_updates["target_branch"] = (args.target_branch.strip(), "string")
    if args.landed_sha is not None:
        if not args.landed_sha.strip() or any(c.isspace() for c in args.landed_sha.strip()):
            raise CollabError("Invalid --landed-sha: expected non-empty commit SHA without whitespace")
        explicit_updates["landed_sha"] = (args.landed_sha.strip(), "string")
    if args.canonical_doc_id is not None:
        if not args.canonical_doc_id.strip() or any(c.isspace() for c in args.canonical_doc_id.strip()):
            raise CollabError("Invalid --canonical-doc-id: expected non-empty document ID")
        explicit_updates["canonical_doc_id"] = (args.canonical_doc_id.strip(), "string")
    if getattr(args, "output_language", None) is not None:
        explicit_updates["output_language"] = (normalize_output_language(args.output_language), "string")
    if "output_language" in explicit_updates:
        explicit_updates["output_language"] = (
            normalize_output_language(explicit_updates["output_language"][0]),
            "string",
        )

    verify_human = bool(getattr(args, "verify_human", False))
    human_comment_id = getattr(args, "human_comment_id", None)
    if (verify_human or human_comment_id is not None) and args.rsi_transition != "human-steer":
        raise CollabError("--verify-human and --human-comment-id require --rsi-transition human-steer")

    if args.rsi_transition == "human-steer" and not (verify_human or human_comment_id is not None):
        raise CollabError("human-steer requires --verify-human or --human-comment-id")

    redline_paths_arg = list(getattr(args, "redline_paths", None) or [])
    repo_arg = getattr(args, "repo", None)
    if args.personal_project is not None:
        if args.rsi_transition != "human-steer":
            raise CollabError("--personal-project applies only to a pending continuation")
        # Legacy checkpoints may need the already confirmed cycle number. No other edits travel with a relay.
        if redline_paths_arg or explicit_updates.keys() - {"cycle"}:
            raise CollabError("Personal steering resumes the existing Mandate without changing its terms")
    if redline_paths_arg and args.rsi_transition not in ("init", "human-steer"):
        raise CollabError("--redline-path requires init or verified human-steer")

    if not explicit_updates and not args.rsi_transition:
        raise CollabError("state-set requires at least one --set/field option or --rsi-transition")

    # Validate explicit redlines before reading/writing.
    if "target_branch" in explicit_updates:
        normalize_branch_for_policy(explicit_updates["target_branch"][0])
    if "autonomy_mode" in explicit_updates and explicit_updates["autonomy_mode"][0] not in AUTONOMY_MODES:
        raise CollabError(f"Invalid autonomy_mode: {explicit_updates['autonomy_mode'][0]!r}")

    current_raw, _ = client.run_json(["issue", "metadata", "list", args.issue])
    if not isinstance(current_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")

    transition = args.rsi_transition
    if transition and current_raw.get("last_transition") == "finish":
        raise CollabError("This RSI series has finished. Do not resume it as a checkpoint.")
    if current_raw.get("last_transition") and transition not in ("init", "human-steer") and (
        "autonomy_mode" in explicit_updates or "target_branch" in explicit_updates
    ):
        raise CollabError("A Mandate change requires verified human steering")
    legacy_pause = (transition == "human-steer" and current_raw.get("last_transition") == "key-node"
                    and "last_settled_cycle" not in current_raw)
    if "cycle" in explicit_updates and transition != "init" and not legacy_pause:
        raise CollabError("Use --cycle to identify a result, not --set cycle to change the active round")
    if args.cycle is not None and transition not in RSI_OUTCOMES:
        raise CollabError("--cycle identifies the original cycle of a measured result")
    if transition in RSI_OUTCOMES:
        cycle = _read_int_field(current_raw, "cycle")
        if not cycle or args.cycle != cycle or cycle <= _read_int_field(current_raw, "last_settled_cycle"):
            raise CollabError("Expected --cycle from the active, unsettled result. Reconcile stale or duplicate feedback.")
    paused = current_raw.get("key_node_required") and current_raw.get("last_transition") in (
        *RSI_OUTCOMES, "key-node"
    )
    if paused and transition not in (None, "human-steer", "finish"):
        raise CollabError("Pending Key-Node decision requires verified human-steer")

    merged = dict(current_raw)
    ordered_writes = {}

    def stage_write(key, value, value_type):
        validate_metadata_key(key)
        merged[key] = value
        ordered_writes[key] = (value, value_type)

    # Apply explicit mode/branch/doc/sha/custom updates first, then compute transition rules,
    # while allowing explicit --set overrides on non-guarded fields.
    for key, (val, vtype) in explicit_updates.items():
        if key == "cycle" and legacy_pause:
            continue
        stage_write(key, val, vtype)

    if transition:
        mode = merged.get("autonomy_mode", "observe")
        if mode not in AUTONOMY_MODES:
            raise CollabError(f"Invalid autonomy_mode: {mode!r}")
        if "autonomy_mode" not in merged:
            stage_write("autonomy_mode", mode, "string")

        prev_cycle = _read_int_field(current_raw, "cycle", 0)
        prev_auto = _read_int_field(current_raw, "consecutive_autonomy_cycles", 0)
        prev_no_gain = _read_int_field(current_raw, "consecutive_no_gain", 0)
        prev_transition = current_raw.get("last_transition")

        if transition == "init":
            if prev_no_gain > 0 or prev_auto > 0 or current_raw.get("last_settled_cycle"):
                raise CollabError(
                    f"Cannot re-initialize RSI state via init while consecutive_no_gain={prev_no_gain} "
                    f"or consecutive_autonomy_cycles={prev_auto} is non-zero; use human-steer or start a new issue"
                )
            if redline_paths_arg:
                existing_paths, _ = parse_locked_redlines(current_raw)
                if existing_paths is not None:
                    raise CollabError(
                        "Redlines are already locked on this issue; updating them requires "
                        "--rsi-transition human-steer with --verify-human or --human-comment-id"
                    )
                fp = compute_redline_fingerprint(repo_arg or os.getcwd(), redline_paths_arg)
                stage_write("redline_paths", fp["paths_json"], "string")
                stage_write("redline_digest", fp["digest"], "string")
            cycle_val = explicit_updates["cycle"][0] if "cycle" in explicit_updates else 1
            if type(cycle_val) is not int or cycle_val < 1:
                raise CollabError("The first cycle must be a positive integer")
            stage_write("cycle", cycle_val, "number")
            stage_write("last_settled_cycle", 0, "number")
            stage_write("consecutive_autonomy_cycles", 0, "number")
            stage_write("consecutive_no_gain", 0, "number")
        elif transition in RSI_OUTCOMES:
            advance = transition in ("chain-auto", "pivot")
            if advance and mode != "auto":
                raise CollabError(f"{transition} requires automatic mode")
            _check_progress(client, args.issue, current_raw)
            locked_paths, _ = parse_locked_redlines(current_raw)
            if locked_paths is not None:
                if not repo_arg:
                    raise CollabError(f"Cannot record {transition}: pass --repo to verify locked redlines")
                verify_redlines_against_metadata(current_raw, repo_arg, require_configured=True)

            # Write the identity before counters. An interrupted write must be reconciled, never counted twice.
            stage_write("last_settled_cycle", prev_cycle, "number")
            if transition in ("no-gain", "pivot"):
                if not (args.hypothesis or "").strip() or not (args.metric_delta or "").strip():
                    raise CollabError("A measured negative result requires --hypothesis and --metric-delta")
                stage_write("consecutive_no_gain", prev_no_gain + 1, "number")
            else:
                landed = merged.get("landed_sha") or ""
                if not re.fullmatch(r"[0-9a-fA-F]{7,64}", landed) or landed.lower() == current_raw.get("last_gain_sha"):
                    raise CollabError("A gain requires a new verified landing. Check landed_sha and the landing record.")
                stage_write("last_gain_sha", landed.lower(), "string")
                stage_write("consecutive_no_gain", 0, "number")
            if mode == "auto":
                next_auto = prev_auto + 1
                stage_write("consecutive_autonomy_cycles", next_auto, "number")
                if advance and next_auto < _auto_cycle_limit(merged):
                    stage_write("cycle", prev_cycle + 1, "number")
        elif transition == "key-node":
            if "last_settled_cycle" not in merged:
                stage_write("last_settled_cycle", max(0, prev_cycle - 1), "number")
            if prev_cycle == 0 and "cycle" not in explicit_updates:
                stage_write("cycle", 1, "number")
            if "consecutive_autonomy_cycles" not in merged:
                stage_write("consecutive_autonomy_cycles", prev_auto, "number")
            if "consecutive_no_gain" not in merged:
                stage_write("consecutive_no_gain", prev_no_gain, "number")
        elif transition == "human-steer":
            if not paused:
                raise CollabError("No pending Key-Node decision to resume")
            verified_cid = _verify_human_steer_comment(
                client, args.issue, current_raw, human_comment_id, bool(redline_paths_arg), args.personal_project
            )
            stage_write("last_human_steer_comment_id", verified_cid, "string")
            stage_write("last_steer_via", "personal-project" if args.personal_project else "member", "string")
            if redline_paths_arg:
                fp = compute_redline_fingerprint(repo_arg or os.getcwd(), redline_paths_arg)
                stage_write("redline_paths", fp["paths_json"], "string")
                stage_write("redline_digest", fp["digest"], "string")
            completed = prev_transition in RSI_OUTCOMES
            if legacy_pause:
                # Older key-node records conflated an interruption with a completed checkpoint.
                resume_cycle = explicit_updates["cycle"][0] if "cycle" in explicit_updates else None
                if type(resume_cycle) is not int or resume_cycle not in (prev_cycle, prev_cycle + 1):
                    raise CollabError("Legacy pause: check the card and ledger, then set --set cycle=N to resume this or the next cycle")
                completed = resume_cycle == prev_cycle + 1
            if "last_settled_cycle" not in current_raw:
                stage_write("last_settled_cycle", prev_cycle if completed else max(0, prev_cycle - 1), "number")
                if completed and current_raw.get("landed_sha"):
                    stage_write("last_gain_sha", current_raw["landed_sha"].lower(), "string")
            # An interruption opens neither a new cycle nor a fresh automatic window.
            if completed:
                stage_write("consecutive_autonomy_cycles", 0, "number")
                stage_write("cycle", prev_cycle + 1, "number")
        stage_write("last_transition", transition, "string")

    key_node_required, key_node_reasons = evaluate_rsi_flags(merged)
    if transition:
        if key_node_required and transition in (*RSI_OUTCOMES, "key-node"):
            members = _human_comments(client, args.issue)
            if members:
                stage_write("key_node_after_comment_id", members[-1]["id"], "string")
        stage_write("key_node_required", key_node_required, "bool")

    updates_summary = [
        {"key": key, "value": val, "type": vtype}
        for key, (val, vtype) in ordered_writes.items()
    ]

    if args.dry_run:
        return {
            "issue_id": args.issue,
            "dry_run": True,
            "updates": updates_summary,
            "metadata": merged,
            "finished": merged.get("last_transition") == "finish",
            "key_node_required": merged.get("key_node_required", key_node_required),
            "key_node_reasons": key_node_reasons,
        }

    # Keep the observation even if a later Multica write fails. Reconciliation can reuse this row.
    ledger_entry = None
    if ledger_path and transition in ("no-gain", "pivot"):
        ledger_entry = append_ledger_entry(
            ledger_path,
            status="no-gain",
            issue=args.issue,
            cycle=args.cycle,
            candidate_sha=merged.get("candidate_sha", ""),
            metric_delta=args.metric_delta,
            hypothesis=args.hypothesis,
            note=args.note or "",
            settle_once=True,
        )

    latest_map = merged
    for key, (val, vtype) in ordered_writes.items():
        cli_val = format_metadata_cli_value(val, vtype)
        resp, _ = client.run_json(
            [
                "issue",
                "metadata",
                "set",
                args.issue,
                "--key",
                key,
                "--value",
                cli_val,
                "--type",
                vtype,
            ]
        )
        if isinstance(resp, dict):
            latest_map = resp

    out_payload = {
        "issue_id": args.issue,
        "dry_run": False,
        "updates": updates_summary,
        "metadata": latest_map,
        "finished": latest_map.get("last_transition") == "finish",
        "key_node_required": latest_map.get("key_node_required", key_node_required),
        "key_node_reasons": key_node_reasons,
    }
    if ledger_entry is not None:
        out_payload["ledger_entry"] = ledger_entry
    return out_payload


def load_and_validate_dag_spec(spec_path):
    path = Path(spec_path)
    if not path.is_file():
        raise CollabError(f"Spec file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CollabError(f"Invalid JSON in spec file {path}: {error}") from error

    default_project_id = None
    if isinstance(raw, list):
        raw_items = raw
    elif isinstance(raw, dict):
        unknown = raw.keys() - {"project_id", "packages", "children", "issues"}
        if unknown:
            raise CollabError(f"Unknown top-level spec fields: {', '.join(sorted(unknown))}")
        if "project_id" in raw and raw["project_id"] is not None:
            if not isinstance(raw["project_id"], str) or not raw["project_id"].strip():
                raise CollabError("Top-level project_id must be a non-empty string")
            default_project_id = raw["project_id"].strip()
        lists = [raw[k] for k in ("packages", "children", "issues") if k in raw]
        if len(lists) != 1 or not isinstance(lists[0], list):
            raise CollabError("Spec JSON object must contain exactly one list under 'packages', 'children', or 'issues'")
        raw_items = lists[0]
    else:
        raise CollabError("Spec JSON must be a list of work packages or an object containing 'packages'")

    if not raw_items:
        raise CollabError("Work-package spec cannot be empty")

    packages = []
    seen_keys = set()
    seen_titles = set()
    base_dir = path.parent

    for index, item in enumerate(raw_items):
        if not isinstance(item, dict):
            raise CollabError(f"Work package at index {index} must be an object")

        key = item.get("key")
        if not isinstance(key, str) or not WP_KEY_RE.fullmatch(key):
            raise CollabError(f"Invalid or missing work-package key at index {index}: {key!r}")
        unknown = item.keys() - DAG_PACKAGE_FIELDS
        if unknown:
            raise CollabError(f"Work package {key!r} has unknown fields: {', '.join(sorted(unknown))}")
        if key in seen_keys:
            raise CollabError(f"Duplicate work-package key: {key!r}")
        seen_keys.add(key)

        title = item.get("title")
        if not isinstance(title, str) or not title.strip():
            raise CollabError(f"Work package {key!r} requires a non-empty title")
        title = title.strip()
        folded_title = title.casefold()
        if folded_title in seen_titles:
            raise CollabError(f"Duplicate work-package title in spec: {title!r}")
        seen_titles.add(folded_title)

        status = item.get("status", "backlog")
        if not isinstance(status, str) or status not in VALID_SPEC_STATUSES:
            raise CollabError(
                f"Work package {key!r} has invalid status {status!r}; must be one of {sorted(VALID_SPEC_STATUSES)}"
            )

        stage = item.get("stage")
        if stage is not None:
            if isinstance(stage, bool) or not isinstance(stage, int) or stage < 1:
                raise CollabError(f"Work package {key!r} has invalid stage {stage!r}; must be integer >= 1")

        if "description" in item and "description_file" in item:
            raise CollabError(f"Work package {key!r} cannot specify both description and description_file")
        description = item.get("description")
        if description is not None and not isinstance(description, str):
            raise CollabError(f"Work package {key!r} description must be a string")
        if "description_file" in item and item["description_file"] is not None:
            desc_file = Path(item["description_file"])
            if not desc_file.is_absolute():
                desc_file = base_dir / desc_file
            if not desc_file.is_file():
                raise CollabError(f"Work package {key!r} description_file not found: {desc_file}")
            description = desc_file.read_text(encoding="utf-8")

        if item.get("assignee") and item.get("assignee_id"):
            raise CollabError(f"Work package {key!r} cannot specify both assignee and assignee_id")
        assignee = item.get("assignee")
        if assignee is not None and (not isinstance(assignee, str) or not assignee.strip()):
            raise CollabError(f"Work package {key!r} assignee must be a non-empty string")
        assignee_id = item.get("assignee_id")
        if assignee_id is not None and (not isinstance(assignee_id, str) or not assignee_id.strip()):
            raise CollabError(f"Work package {key!r} assignee_id must be a non-empty string")

        priority = item.get("priority")
        if priority is not None and (not isinstance(priority, str) or priority not in VALID_PRIORITIES):
            raise CollabError(f"Work package {key!r} has invalid priority {priority!r}")

        project_id = item.get("project_id", default_project_id)
        if project_id is not None and (not isinstance(project_id, str) or not project_id.strip()):
            raise CollabError(f"Work package {key!r} project_id must be a non-empty string")

        blocked_by = item.get("blocked_by", [])
        if not isinstance(blocked_by, list) or any(not isinstance(dep, str) or not dep.strip() for dep in blocked_by):
            raise CollabError(f"Work package {key!r} blocked_by must be a list of non-empty strings")
        dedup_blockers = []
        for dep in blocked_by:
            dep = dep.strip()
            if dep == key:
                raise CollabError(f"Self-dependency cycle in blocked_by for {key!r}")
            if dep not in dedup_blockers:
                dedup_blockers.append(dep)

        packages.append(
            {
                "key": key,
                "title": title,
                "description": description,
                "status": status,
                "stage": stage,
                "blocked_by": dedup_blockers,
                "assignee": assignee.strip() if isinstance(assignee, str) else None,
                "assignee_id": assignee_id.strip() if isinstance(assignee_id, str) else None,
                "priority": priority,
                "project_id": project_id.strip() if isinstance(project_id, str) else None,
            }
        )

    by_key = {pkg["key"]: pkg for pkg in packages}
    for pkg in packages:
        for dep in pkg["blocked_by"]:
            if dep not in by_key and not UUID_RE.fullmatch(dep):
                raise CollabError(
                    f"Work package {pkg['key']!r} references unknown blocked_by key {dep!r} (must be a spec key or UUID)"
                )
            if dep in by_key:
                dep_stage = by_key[dep]["stage"]
                pkg_stage = pkg["stage"]
                if dep_stage is not None and pkg_stage is not None and dep_stage > pkg_stage:
                    raise CollabError(
                        f"Stage deadlock: {pkg['key']!r} (stage {pkg_stage}) cannot be blocked_by later-stage {dep!r} (stage {dep_stage})"
                    )

    # Topological sort + cycle detection (3-color DFS preserving spec order).
    visit_state = {}
    stack = []
    topo_order = []

    def dfs(node_key):
        state = visit_state.get(node_key, 0)
        if state == 1:
            cycle_start = stack.index(node_key)
            cycle_path = " -> ".join(stack[cycle_start:] + [node_key])
            raise CollabError(f"Cycle detected in blocked_by graph: {cycle_path}")
        if state == 2:
            return
        visit_state[node_key] = 1
        stack.append(node_key)
        for dep in by_key[node_key]["blocked_by"]:
            if dep in by_key:
                dfs(dep)
        stack.pop()
        visit_state[node_key] = 2
        topo_order.append(by_key[node_key])

    for pkg in packages:
        dfs(pkg["key"])

    return topo_order


def flatten_children_response(children_data):
    if isinstance(children_data, list):
        return [c for c in children_data if isinstance(c, dict)]
    if not isinstance(children_data, dict):
        raise CollabError("Unrecognized issue children JSON response")
    found = {}
    for stage_group in children_data.get("stages") or []:
        if not isinstance(stage_group, dict):
            continue
        stage_num = stage_group.get("stage")
        for issue in stage_group.get("issues") or []:
            if isinstance(issue, dict) and issue.get("id"):
                merged = dict(issue)
                if merged.get("stage") is None and stage_num is not None:
                    merged["stage"] = stage_num
                found[merged["id"]] = merged
    for issue in children_data.get("unstaged") or []:
        if isinstance(issue, dict) and issue.get("id"):
            found[issue["id"]] = dict(issue)
    return list(found.values())


def extract_blocker_ids(issue_obj, child_meta):
    for field in ("blocked_by", "blocked_by_ids", "blockers"):
        if field in issue_obj and isinstance(issue_obj[field], list):
            ids = []
            for entry in issue_obj[field]:
                if isinstance(entry, str) and entry:
                    ids.append(entry)
                elif isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"]:
                    ids.append(entry["id"])
            return ids
    stored = child_meta.get("collab_blocked_by", "")
    if isinstance(stored, str) and stored.strip():
        return [part for part in stored.split(",") if part]
    return []


def descriptions_equal(actual, desired):
    if desired is None:
        return True
    if not isinstance(actual, str):
        return False
    return actual.replace("\r\n", "\n").rstrip("\n") == desired.replace("\r\n", "\n").rstrip("\n")


def cmd_sync_dag(client, args):
    topo_packages = load_and_validate_dag_spec(args.spec)
    dry_run = not args.apply

    parent_raw, _ = client.run_json(["issue", "get", args.parent])
    parent = unwrap_issue(parent_raw)
    parent_uuid = parent["id"]
    parent_project = parent.get("project_id")

    children_raw, _ = client.run_json(["issue", "children", parent_uuid])
    live_children = [
        c for c in flatten_children_response(children_raw) if c.get("status") != "cancelled"
    ]

    # Fetch full child + metadata for existing children so matching, descriptions, and blockers are exact.
    enriched_children = []
    for child in live_children:
        cid = child["id"]
        full_raw, _ = client.run_json(["issue", "get", cid])
        full_issue = unwrap_issue(full_raw)
        if full_issue.get("stage") is None and child.get("stage") is not None:
            full_issue["stage"] = child["stage"]
        meta = full_issue.get("metadata")
        if not isinstance(meta, dict):
            meta_raw, _ = client.run_json(["issue", "metadata", "list", cid])
            meta = meta_raw if isinstance(meta_raw, dict) else {}
        enriched_children.append((full_issue, meta))

    by_wp_key = {}
    by_title = {}
    for full_issue, meta in enriched_children:
        wp_key = meta.get("collab_wp_key")
        if isinstance(wp_key, str) and wp_key:
            if wp_key in by_wp_key:
                raise CollabError(f"Ambiguous existing child issues with collab_wp_key={wp_key!r}")
            by_wp_key[wp_key] = (full_issue, meta)
        title_key = (full_issue.get("title") or "").strip().casefold()
        if title_key:
            by_title.setdefault(title_key, []).append((full_issue, meta))

    matched = {}
    claimed_ids = set()
    for pkg in topo_packages:
        key = pkg["key"]
        title_key = pkg["title"].casefold()
        if key in by_wp_key:
            issue_obj, meta = by_wp_key[key]
        else:
            candidates = [
                pair for pair in by_title.get(title_key, []) if pair[0]["id"] not in claimed_ids
            ]
            if len(candidates) > 1:
                raise CollabError(f"Ambiguous existing child issues matching title {pkg['title']!r}")
            issue_obj, meta = candidates[0] if candidates else (None, {})
        if issue_obj is not None:
            claimed_ids.add(issue_obj["id"])
            matched[key] = (issue_obj, meta)

    plan_actions = []
    if dry_run:
        known_ids = {k: pair[0]["id"] for k, pair in matched.items()}
        for pkg in topo_packages:
            key = pkg["key"]
            resolved_blockers = [known_ids.get(dep, f"<planned:{dep}>") for dep in pkg["blocked_by"]]
            if key not in matched:
                plan_actions.append(
                    {
                        "key": key,
                        "action": "create",
                        "issue_id": None,
                        "title": pkg["title"],
                        "stage": pkg["stage"],
                        "status": pkg["status"],
                        "blocked_by": resolved_blockers,
                    }
                )
            else:
                issue_obj, meta = matched[key]
                current_blockers = extract_blocker_ids(issue_obj, meta)
                current_status = issue_obj.get("status")
                planned_status = pkg["status"] if current_status in VALID_SPEC_STATUSES else current_status
                needs_change = (
                    (issue_obj.get("title") or "").strip() != pkg["title"]
                    or not descriptions_equal(issue_obj.get("description"), pkg["description"])
                    or (pkg["stage"] is not None and issue_obj.get("stage") != pkg["stage"])
                    or (pkg["priority"] is not None and issue_obj.get("priority") != pkg["priority"])
                    or set(current_blockers) != set(resolved_blockers)
                    or (pkg["assignee_id"] is not None and issue_obj.get("assignee_id") != pkg["assignee_id"])
                    or (
                        pkg["assignee"] is not None
                        and not (
                            issue_obj.get("assignee_id")
                            and str(meta.get("collab_assignee", "")).casefold() == pkg["assignee"].casefold()
                        )
                    )
                    or current_status != planned_status
                )
                plan_actions.append(
                    {
                        "key": key,
                        "action": "update" if needs_change else "noop",
                        "issue_id": issue_obj["id"],
                        "title": pkg["title"],
                        "stage": pkg["stage"],
                        "status": planned_status,
                        "blocked_by": resolved_blockers,
                    }
                )
        return {
            "parent_id": parent_uuid,
            "dry_run": True,
            "actions": plan_actions,
        }

    # Pass 1 (--apply): create missing children in backlog (no premature runs!) and update core fields.
    key_to_uuid = {}
    state_by_key = {}
    action_kind = {}

    for pkg in topo_packages:
        key = pkg["key"]
        project_id = pkg["project_id"] or parent_project
        if key not in matched:
            create_cmd = [
                "issue",
                "create",
                "--title",
                pkg["title"],
                "--parent",
                parent_uuid,
                "--status",
                "backlog",
            ]
            if pkg["stage"] is not None:
                create_cmd += ["--stage", str(pkg["stage"])]
            if pkg["priority"] is not None:
                create_cmd += ["--priority", pkg["priority"]]
            if project_id:
                create_cmd += ["--project", project_id]
            if pkg["description"] is not None:
                create_cmd += ["--description", pkg["description"]]

            created_raw, _ = client.run_json(create_cmd)
            created_issue = unwrap_issue(created_raw)
            child_uuid = created_issue["id"]
            meta_resp, _ = client.run_json(
                [
                    "issue",
                    "metadata",
                    "set",
                    child_uuid,
                    "--key",
                    "collab_wp_key",
                    "--value",
                    key,
                    "--type",
                    "string",
                ]
            )
            meta = meta_resp if isinstance(meta_resp, dict) else {"collab_wp_key": key}
            key_to_uuid[key] = child_uuid
            state_by_key[key] = (created_issue, meta)
            action_kind[key] = "created"
        else:
            issue_obj, meta = matched[key]
            child_uuid = issue_obj["id"]
            key_to_uuid[key] = child_uuid
            mutated = False

            update_cmd = ["issue", "update", child_uuid]
            has_field_updates = False
            if (issue_obj.get("title") or "").strip() != pkg["title"]:
                update_cmd += ["--title", pkg["title"]]
                has_field_updates = True
            if not descriptions_equal(issue_obj.get("description"), pkg["description"]):
                update_cmd += ["--description", pkg["description"]]
                has_field_updates = True
            if pkg["stage"] is not None and issue_obj.get("stage") != pkg["stage"]:
                update_cmd += ["--stage", str(pkg["stage"])]
                has_field_updates = True
            if pkg["priority"] is not None and issue_obj.get("priority") != pkg["priority"]:
                update_cmd += ["--priority", pkg["priority"]]
                has_field_updates = True

            if has_field_updates:
                update_cmd.append("--no-start")
                updated_raw, _ = client.run_json(update_cmd)
                issue_obj = unwrap_issue(updated_raw)
                mutated = True

            if meta.get("collab_wp_key") != key:
                meta_resp, _ = client.run_json(
                    [
                        "issue",
                        "metadata",
                        "set",
                        child_uuid,
                        "--key",
                        "collab_wp_key",
                        "--value",
                        key,
                        "--type",
                        "string",
                    ]
                )
                if isinstance(meta_resp, dict):
                    meta = meta_resp
                mutated = True

            state_by_key[key] = (issue_obj, meta)
            action_kind[key] = "updated" if mutated else "noop"

    # Pass 2 (--apply): wire resolved symbolic blocked_by UUIDs (--no-start), assign (--no-start), then set status.
    results = []
    for pkg in topo_packages:
        key = pkg["key"]
        issue_obj, meta = state_by_key[key]
        child_uuid = key_to_uuid[key]
        mutated = action_kind[key] in ("created", "updated")

        desired_blockers = [key_to_uuid.get(dep, dep) for dep in pkg["blocked_by"]]
        current_blockers = extract_blocker_ids(issue_obj, meta)
        to_add = [u for u in desired_blockers if u not in current_blockers]
        to_remove = [u for u in current_blockers if u not in desired_blockers]

        if to_add or to_remove:
            blocker_cmd = ["issue", "update", child_uuid]
            for u in to_add:
                blocker_cmd += ["--blocked-by", u]
            for u in to_remove:
                blocker_cmd += ["--remove-blocked-by", u]
            blocker_cmd.append("--no-start")
            updated_raw, _ = client.run_json(blocker_cmd)
            issue_obj = unwrap_issue(updated_raw)
            serialized_blockers = ",".join(desired_blockers)
            meta_resp, _ = client.run_json(
                [
                    "issue",
                    "metadata",
                    "set",
                    child_uuid,
                    "--key",
                    "collab_blocked_by",
                    "--value",
                    serialized_blockers,
                    "--type",
                    "string",
                ]
            )
            if isinstance(meta_resp, dict):
                meta = meta_resp
            mutated = True

        # Assignee reconciliation (always --no-start so assignment never races status/stage barriers).
        if pkg["assignee_id"] is not None and issue_obj.get("assignee_id") != pkg["assignee_id"]:
            assign_raw, _ = client.run_json(
                ["issue", "assign", child_uuid, "--to-id", pkg["assignee_id"], "--no-start"]
            )
            issue_obj = unwrap_issue(assign_raw)
            mutated = True
        elif pkg["assignee"] is not None:
            same_named_assignee = bool(issue_obj.get("assignee_id")) and (
                str(issue_obj.get("assignee_name", "")).casefold() == pkg["assignee"].casefold()
                or str(meta.get("collab_assignee", "")).casefold() == pkg["assignee"].casefold()
            )
            if not same_named_assignee:
                assign_raw, _ = client.run_json(
                    ["issue", "assign", child_uuid, "--to", pkg["assignee"], "--no-start"]
                )
                issue_obj = unwrap_issue(assign_raw)
                meta_resp, _ = client.run_json(
                    [
                        "issue",
                        "metadata",
                        "set",
                        child_uuid,
                        "--key",
                        "collab_assignee",
                        "--value",
                        pkg["assignee"],
                        "--type",
                        "string",
                    ]
                )
                if isinstance(meta_resp, dict):
                    meta = meta_resp
                mutated = True

        # Only transition children still in planner-controlled statuses.
        current_status = issue_obj.get("status")
        if current_status in VALID_SPEC_STATUSES and current_status != pkg["status"]:
            status_cmd = ["issue", "status", child_uuid, pkg["status"]]
            if pkg["status"] == "backlog":
                status_cmd.append("--no-start")
            status_raw, _ = client.run_json(status_cmd)
            if isinstance(status_raw, dict) and status_raw.get("id"):
                issue_obj = status_raw
            else:
                issue_obj["status"] = pkg["status"]
            mutated = True

        final_action = (
            "created"
            if action_kind[key] == "created"
            else ("updated" if mutated else "noop")
        )
        results.append(
            {
                "key": key,
                "action": final_action,
                "issue_id": child_uuid,
                "title": pkg["title"],
                "stage": pkg["stage"],
                "status": issue_obj.get("status", pkg["status"]),
                "blocked_by": desired_blockers,
            }
        )

    return {
        "parent_id": parent_uuid,
        "dry_run": False,
        "actions": results,
    }


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace-id", dest="workspace_id", default=argparse.SUPPRESS, help="Multica workspace ID")
    common.add_argument("--profile", dest="profile", default=argparse.SUPPRESS, help="Multica CLI profile")

    parser = argparse.ArgumentParser(
        prog="multica_collab.py",
        description="Deterministic Multica 0.13.0+ preflight, KV state, and staged/DAG sync helper.",
        parents=[common],
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    p_pre = subparsers.add_parser("preflight", parents=[common], help="Read issue, children, sibling runs, metadata, Git state, and optional callback triage")
    p_pre.add_argument("--issue", required=True, help="Issue UUID or identifier (e.g. MUL-42)")
    p_pre.add_argument("--repo", default=None, help="Local Git worktree/repository directory (default: CWD)")
    p_pre.add_argument("--no-git", action="store_true", help="Skip local Git inspection for non-code/research issues")
    p_pre.add_argument("--triage", action="store_true", help="Summarize unprocessed worker returns and recommended callback action without dumping full comment text")
    p_pre.add_argument("--dispatch-comment", default=None, help="Override dispatch_comment_id metadata when triaging replies")
    p_pre.add_argument("--expected-returns", type=int, default=None, help="Override expected_returns metadata count when triaging replies")

    p_get = subparsers.add_parser("state-get", parents=[common], help="Read issue metadata map or a single typed key")
    p_get.add_argument("--issue", required=True, help="Issue UUID or identifier")
    p_get.add_argument("--key", default=None, help="Optional single metadata key to read via metadata get")

    p_set = subparsers.add_parser("state-set", parents=[common], help="Write typed issue metadata with RSI redline checks")
    p_set.add_argument("--issue", required=True, help="Issue UUID or identifier")
    p_set.add_argument("--set", dest="set_items", action="append", default=[], metavar="KEY=VAL", help="Typed key=val (or key:type=val) assignment")
    p_set.add_argument("--rsi-transition", choices=RSI_TRANSITIONS, default=None, help="Apply RSI counter/checkpoint state transition")
    p_set.add_argument("--cycle", type=int, help="Original cycle number on a measured result, required to prevent replays")
    p_set.add_argument("--autonomy-mode", choices=AUTONOMY_MODES, default=None, help="Set RSI autonomy_mode")
    p_set.add_argument("--target-branch", default=None, help="Set authorized dev/integration target_branch")
    p_set.add_argument("--landed-sha", default=None, help="Set landed commit SHA (--type string)")
    p_set.add_argument("--canonical-doc-id", default=None, help="Set shared multica doc UUID (--type string)")
    p_set.add_argument("--output-language", default=None, help="Set preferred reply language tag (e.g. zh-CN, en, ja) inherited by child issues")
    p_set.add_argument("--verify-human", action="store_true", help="With human-steer, require the latest member reply to explicitly approve continuation")
    p_set.add_argument("--human-comment-id", default=None, help="With human-steer, verify this latest, unconsumed member decision")
    p_set.add_argument("--personal-project", metavar="PROJECT_ID", help="Check owner steering for this designated personal project")
    p_set.add_argument("--redline-path", dest="redline_paths", action="append", default=[], metavar="RELPATH", help="Repository-relative redline file or directory to fingerprint-lock (requires init or verified human-steer)")
    p_set.add_argument("--repo", default=None, help="Local Git worktree/repository directory for redline locking, cycle-pass/chain-auto verification, or no-gain ledger logging")
    p_set.add_argument("--ledger", default=None, help="Optional explicit RSI ledger TSV path when logging a no-gain entry")
    p_set.add_argument("--hypothesis", default=None, help="Tested hypothesis, required for no-gain and pivot")
    p_set.add_argument("--metric-delta", default=None, help="Measured change, required for no-gain and pivot")
    p_set.add_argument("--note", default=None, help="Conditions for the measured result in the RSI ledger")
    p_set.add_argument("--dry-run", action="store_true", help="Validate and compute updates without writing to Multica")

    p_red = subparsers.add_parser("check-redlines", parents=[common], help="Verify locked Mandate redline paths against their stored SHA-256 digest")
    p_red.add_argument("--issue", required=True, help="Issue UUID or identifier")
    p_red.add_argument("--repo", default=None, help="Local Git worktree/repository directory (default: CWD)")
    p_red.add_argument("--require-configured", action="store_true", help="Fail closed if redline_paths/redline_digest are not configured on the issue")

    p_guard = subparsers.add_parser("guard-hook", parents=[common], help="PreToolUse headless safety hook for dangerous shell/Git ops and locked redlines (exits 2 on deny)")
    p_guard.add_argument("--repo", default=None, help="Local repository/worktree root (default: CWD)")
    p_guard.add_argument("--issue", default=None, help="Optional Multica issue ID to load locked redline_paths from metadata")
    p_guard.add_argument("--redline-path", dest="redline_paths", action="append", default=[], metavar="RELPATH", help="Repository-relative redline file or directory blocked from Write/Edit")
    p_guard.add_argument("--allow-dir", dest="allow_dirs", action="append", default=[], metavar="RELPATH", help="Optional allowlist directory restricting Write/Edit scope (gstack /freeze style)")
    p_guard.add_argument("--worktree", action="store_true", help="Force managed-worktree rules (e.g. block git stash)")
    p_guard.add_argument("--input-file", default=None, help="Optional path to PreToolUse JSON payload (default: stdin)")

    p_push = subparsers.add_parser("pre-push-check", parents=[common], help="Git pre-push hook validator blocking protected branches, force pushes, and tampered redlines")
    p_push.add_argument("--repo", default=None, help="Local Git repository/worktree root (default: CWD)")
    p_push.add_argument("--issue", default=None, help="Optional Multica issue ID for redline verification (falls back to MULTICA_ISSUE_ID env)")
    p_push.add_argument("--stdin-file", default=None, help="Optional file containing Git pre-push ref lines (default: stdin)")

    p_hooks = subparsers.add_parser("install-git-hooks", parents=[common], help="Install self-contained cross-runtime Git pre-push guardrail hook")
    p_hooks.add_argument("--repo", default=None, help="Target Git repository root (default: CWD; ignored with --global)")
    p_hooks.add_argument("--hooks-dir", default=None, help="Directory for hook + bundled helper (default: native <git-common-dir>/hooks, or ~/.config/multica/hooks with --global)")
    scope_group = p_hooks.add_mutually_exclusive_group()
    scope_group.add_argument("--worktree", action="store_true", help="Configure core.hooksPath at --worktree scope instead of shared repo config")
    scope_group.add_argument("--global", dest="global_scope", action="store_true", help="Configure user-global core.hooksPath so daemon github_repo .repos checkouts also inherit pre-push guardrails")
    p_hooks.add_argument("--force", action="store_true", help="Overwrite an existing unmanaged pre-push hook")
    p_hooks.add_argument("--dry-run", action="store_true", help="Preview hook installation without writing files or git config")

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
    p_land.add_argument("--expected-candidate-sha", default=None, help="Assert HEAD matches the independently reviewed PASS candidate SHA")
    p_land.add_argument("--verify-cmd", default=None, help="Shell verification command executed after merging origin/<target-branch> and before pushing")
    p_land.add_argument("--revert", dest="revert_sha", default=None, help="Undo a recorded landing at the current target tip in one new commit")
    p_land.add_argument("--cycle", type=int, default=None, help="Optional RSI cycle number for ledger logging")
    p_land.add_argument("--hypothesis", default=None, help="Concise hypothesis summary for ledger logging")
    p_land.add_argument("--metric-delta", default=None, help="Before->after metric delta for ledger logging")
    p_land.add_argument("--ledger", default=None, help="Optional explicit RSI ledger TSV path")
    p_land.add_argument("--lock-timeout", type=float, default=60.0, help="Seconds to wait for the repository landing mutex (default: 60)")
    p_land.add_argument("--dry-run", action="store_true", help="Validate branch, cleanliness, candidate SHA, and redlines without modifying Git")

    p_dag = subparsers.add_parser("sync-dag", parents=[common], help="Validate and synchronize staged/DAG sub-issues")
    p_dag.add_argument("--parent", required=True, help="Parent issue UUID or identifier")
    p_dag.add_argument("--spec", required=True, help="Path to work-package JSON specification")
    mode_group = p_dag.add_mutually_exclusive_group()
    mode_group.add_argument("--apply", action="store_true", help="Create/update child issues in Multica")
    mode_group.add_argument("--dry-run", action="store_true", help="Preview validated plan without writes (default)")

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
        elif args.subcommand == "state-get":
            result = cmd_state_get(client, args)
        elif args.subcommand == "state-set":
            result = cmd_state_set(client, args)
        elif args.subcommand == "check-redlines":
            result = cmd_check_redlines(client, args)
        elif args.subcommand == "guard-hook":
            result = cmd_guard_hook(client, args)
        elif args.subcommand == "pre-push-check":
            result = cmd_pre_push_check(client, args)
        elif args.subcommand == "install-git-hooks":
            result = cmd_install_git_hooks(args)
        elif args.subcommand == "ledger":
            result = cmd_ledger(args)
        elif args.subcommand == "land":
            result = cmd_land(client, args)
        elif args.subcommand == "sync-dag":
            result = cmd_sync_dag(client, args)
        else:
            raise CollabError(f"Unknown subcommand: {args.subcommand}")
    except GuardDeniedError as denied:
        hook_resp = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": str(denied),
            }
        }
        print(json.dumps(hook_resp, indent=2))
        print(f"GUARDRAIL BLOCKED: {denied}", file=sys.stderr)
        return 2
    except CollabError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
