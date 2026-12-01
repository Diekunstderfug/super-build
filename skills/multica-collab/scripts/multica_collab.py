#!/usr/bin/env python3
"""Deterministic Multica 0.13.0+ collaboration helper for agent runs.

Provides:
- preflight: issue + sibling overlap + token usage + metadata + worktree Git summary
- state-get / state-set: explicit-type issue metadata KV + RSI guardrail state machine
- sync-dag: offline validation + idempotent staged/DAG child synchronization
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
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
RSI_TRANSITIONS = ("init", "chain-auto", "key-node", "human-steer", "no-gain")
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
}
STRING_KEY_SUFFIXES = ("_sha", "_id", "_branch", "_mode", "_ref", "_path", "_url")
INT_METADATA_KEYS = {
    "cycle",
    "consecutive_autonomy_cycles",
    "consecutive_no_gain",
    "repair_cycles_used",
    "expected_returns",
}
BOOL_METADATA_KEYS = {"key_node_required"}
RSI_STATE_KEYS = {
    "autonomy_mode",
    "target_branch",
    "cycle",
    "consecutive_autonomy_cycles",
    "consecutive_no_gain",
    "key_node_required",
}

READ_ONLY_PREFIXES = (
    ("issue", "get"),
    ("issue", "runs"),
    ("issue", "usage"),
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


def _has_stop_signal(content):
    if not isinstance(content, str) or not content:
        return False
    for line in content.splitlines():
        match = BLOCKER_LINE_RE.match(line)
        if not match:
            continue
        cleaned = re.sub(r"[`*_~]+", "", match.group(1)).strip().lower()
        if cleaned not in EMPTY_BLOCKER_VALUES:
            return True
    return False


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

    if dispatch_id and dispatch_id in comments_by_id:
        disp = comments_by_id[dispatch_id]
        disp_run = run_by_id.get(disp.get("source_task_id"), {})
        disp_agent = disp_run.get("agent_id") or disp.get("author_id")
        if disp_agent:
            lead_agent_ids.add(disp_agent)

    if not lead_agent_ids and issue_obj.get("assignee_type") == "agent" and issue_obj.get("assignee_id"):
        lead_agent_ids.add(issue_obj["assignee_id"])

    sorted_comments = sorted(
        (c for c in comments if isinstance(c, dict) and c.get("id")),
        key=lambda c: (c.get("created_at") or "", c.get("id") or ""),
    )

    worker_returns = []
    for c in sorted_comments:
        cid = c["id"]
        if dispatch_id:
            if cid == dispatch_id or c.get("parent_id") != dispatch_id:
                continue
        else:
            if not c.get("parent_id"):
                continue
        if c.get("author_type") == "member":
            continue
        run = run_by_id.get(c.get("source_task_id"), {})
        if run.get("is_leader_task") is True:
            continue
        agent_id = run.get("agent_id") or c.get("author_id")
        if agent_id and agent_id in lead_agent_ids:
            continue
        content = c.get("content") or ""
        worker_returns.append(
            {
                "comment_id": cid,
                "agent_id": agent_id,
                "source_task_id": c.get("source_task_id"),
                "created_at": c.get("created_at"),
                "char_len": len(content),
                "has_blocker": _has_stop_signal(content),
            }
        )

    last_processed = meta_raw.get("last_processed_comment_id")
    if isinstance(last_processed, str):
        last_processed = last_processed.strip() or None
    else:
        last_processed = None

    if last_processed:
        idx = next((i for i, r in enumerate(worker_returns) if r["comment_id"] == last_processed), None)
        if idx is not None:
            unprocessed = worker_returns[idx + 1:]
        elif last_processed in comments_by_id:
            cutoff_ts = comments_by_id[last_processed].get("created_at") or ""
            unprocessed = [r for r in worker_returns if (r["created_at"] or "") > cutoff_ts]
        else:
            unprocessed = list(worker_returns)
    else:
        unprocessed = list(worker_returns)

    if expected_override is not None:
        if expected_override < 0:
            raise CollabError(f"--expected-returns cannot be negative ({expected_override})")
        expected_returns = expected_override
    else:
        expected_returns = _read_int_field(meta_raw, "expected_returns", 0)

    received_returns = len(worker_returns)
    has_stop_signal = any(r["has_blocker"] for r in unprocessed)

    if last_processed and not unprocessed:
        recommended_action = "already_processed"
    elif has_stop_signal:
        recommended_action = "stop_loss_now"
    elif expected_returns > 0 and received_returns < expected_returns:
        recommended_action = "no_action_wait"
    elif received_returns > 0:
        recommended_action = "adjudicate_now"
    else:
        recommended_action = "no_action_wait"

    return {
        "dispatch_comment_id": dispatch_id,
        "last_processed_comment_id": last_processed,
        "last_verdict_comment_id": meta_raw.get("last_verdict_comment_id"),
        "expected_returns": expected_returns,
        "received_returns": received_returns,
        "distinct_worker_agents": len({r["agent_id"] for r in worker_returns if r["agent_id"]}),
        "missing_returns": max(0, expected_returns - received_returns) if expected_returns > 0 else 0,
        "has_stop_signal": has_stop_signal,
        "unprocessed_returns": unprocessed,
        "recommended_action": recommended_action,
    }


def cmd_preflight(client, args):
    include_triage = bool(getattr(args, "triage", False))
    skip_git = bool(getattr(args, "no_git", False))
    dispatch_override = getattr(args, "dispatch_comment", None)
    expected_override = getattr(args, "expected_returns", None)

    with ThreadPoolExecutor(max_workers=7) as pool:
        f_issue = pool.submit(client.run_json, ["issue", "get", args.issue])
        f_siblings = pool.submit(client.run_json, ["issue", "runs", args.issue, "--siblings"])
        f_usage = pool.submit(client.run_json, ["issue", "usage", args.issue])
        f_meta = pool.submit(client.run_json, ["issue", "metadata", "list", args.issue])
        f_children = pool.submit(client.run_json, ["issue", "children", args.issue])
        f_git = None if skip_git else pool.submit(inspect_git_repo, args.repo or os.getcwd())
        f_runs = pool.submit(client.run_json, ["issue", "runs", args.issue]) if include_triage else None

        issue_raw, _ = f_issue.result()
        siblings_raw, siblings_stderr = f_siblings.result()
        usage_raw, _ = f_usage.result()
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

    if not isinstance(usage_raw, dict):
        raise CollabError("Expected JSON object from issue usage")

    task_count = int(usage_raw.get("task_count", 0))
    terminal_count = int(usage_raw.get("terminal_task_count", 0))
    metered_count = int(usage_raw.get("metered_task_count", 0))
    unreported_count = int(usage_raw.get("unreported_task_count", 0))
    in_tok = int(usage_raw.get("total_input_tokens", 0))
    out_tok = int(usage_raw.get("total_output_tokens", 0))
    cache_read_tok = int(usage_raw.get("total_cache_read_tokens", 0))
    cache_write_tok = int(usage_raw.get("total_cache_write_tokens", 0))

    if not isinstance(meta_raw, dict):
        raise CollabError("Expected flat JSON object from issue metadata list")

    children_summary = _summarize_children(children_raw)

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
        "children": children_summary,
        "sibling_runs": {
            "count": len(runs),
            "other_issue_count": other_issue_count,
            "overlap_risk": other_issue_count > 0,
            "truncated": truncated,
            "warning": stderr_note if truncated else None,
            "runs": runs,
        },
        "usage": {
            "task_count": task_count,
            "terminal_task_count": terminal_count,
            "in_flight_task_count": max(0, task_count - terminal_count),
            "metered_task_count": metered_count,
            "unreported_task_count": unreported_count,
            "is_lower_bound": unreported_count > 0,
            "total_input_tokens": in_tok,
            "total_output_tokens": out_tok,
            "total_cache_read_tokens": cache_read_tok,
            "total_cache_write_tokens": cache_write_tok,
            "total_tokens": in_tok + out_tok + cache_read_tok + cache_write_tok,
        },
        "git": git_state,
    }

    if include_triage:
        dispatch_id = dispatch_override or meta_raw.get("dispatch_comment_id")
        comment_cmd = ["issue", "comment", "list", args.issue]
        if isinstance(dispatch_id, str) and dispatch_id.strip():
            comment_cmd += ["--thread", dispatch_id.strip()]
        comments_raw, _ = client.run_json(comment_cmd)
        result["triage"] = _compute_triage(
            comments_raw,
            runs_raw,
            meta_raw,
            issue,
            dispatch_override=dispatch_override,
            expected_override=expected_override,
        )

    return result


def evaluate_rsi_flags(state):
    mode = state.get("autonomy_mode")
    if mode is not None and mode not in AUTONOMY_MODES:
        raise CollabError(f"Invalid autonomy_mode {mode!r}; expected one of {AUTONOMY_MODES}")

    if "target_branch" in state and state["target_branch"] is not None:
        normalize_branch_for_policy(state["target_branch"])

    auto_cycles = int(state.get("consecutive_autonomy_cycles", 0))
    no_gain = int(state.get("consecutive_no_gain", 0))
    if auto_cycles < 0 or no_gain < 0:
        raise CollabError("RSI cycle counters cannot be negative")
    if mode == "auto" and auto_cycles > 2:
        raise CollabError(
            f"consecutive_autonomy_cycles ({auto_cycles}) exceeds cap of 2 in 'auto' mode; human Key-Node steer required"
        )

    reasons = []
    if mode == "observe":
        reasons.append("autonomy_mode=observe")
    if mode == "auto" and auto_cycles >= 2:
        reasons.append("consecutive_autonomy_cycles==2")
    if no_gain >= 2:
        reasons.append("consecutive_no_gain>=2")
    elif no_gain == 1 and state.get("last_transition") != "human-steer":
        reasons.append("no gain pending human decision")
    if state.get("last_transition") == "key-node":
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


def cmd_state_set(client, args):
    explicit_updates = {}

    for entry in args.set_items or []:
        key, val, vtype = parse_set_entry(entry)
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

    merged = dict(current_raw)
    ordered_writes = {}

    def stage_write(key, value, value_type):
        validate_metadata_key(key)
        merged[key] = value
        ordered_writes[key] = (value, value_type)

    # Apply explicit mode/branch/doc/sha/custom updates first, then compute transition rules,
    # while allowing explicit --set overrides on non-transition fields.
    for key, (val, vtype) in explicit_updates.items():
        stage_write(key, val, vtype)

    transition = args.rsi_transition
    rsi_active = bool(transition) or any(
        k in explicit_updates or k in current_raw
        for k in ("autonomy_mode", "cycle", "consecutive_autonomy_cycles", "consecutive_no_gain")
    )

    if transition:
        mode = merged.get("autonomy_mode", "observe")
        if mode not in AUTONOMY_MODES:
            raise CollabError(f"Invalid autonomy_mode: {mode!r}")
        if "autonomy_mode" not in merged:
            stage_write("autonomy_mode", mode, "string")

        prev_cycle = _read_int_field(current_raw, "cycle", 0)
        prev_auto = _read_int_field(current_raw, "consecutive_autonomy_cycles", 0)
        prev_no_gain = _read_int_field(current_raw, "consecutive_no_gain", 0)

        if transition == "init":
            cycle_val = explicit_updates["cycle"][0] if "cycle" in explicit_updates else 1
            stage_write("cycle", cycle_val, "number")
            stage_write("consecutive_autonomy_cycles", 0, "number")
            stage_write("consecutive_no_gain", 0, "number")
        elif transition == "chain-auto":
            if mode != "auto":
                raise CollabError(
                    f"Cannot run --rsi-transition chain-auto when autonomy_mode is {mode!r} (requires 'auto')"
                )
            blocked, reasons = evaluate_rsi_flags(current_raw)
            if blocked:
                raise CollabError(f"Cannot chain autonomous cycle: {', '.join(reasons)}")
            next_cycle = explicit_updates["cycle"][0] if "cycle" in explicit_updates else (max(1, prev_cycle) + 1 if prev_cycle >= 1 else 1)
            stage_write("cycle", next_cycle, "number")
            stage_write("consecutive_autonomy_cycles", prev_auto + 1, "number")
            if "consecutive_no_gain" not in explicit_updates:
                stage_write("consecutive_no_gain", 0, "number")
        elif transition == "no-gain":
            next_no_gain = prev_no_gain + 1
            if prev_cycle == 0 and "cycle" not in explicit_updates:
                stage_write("cycle", 1, "number")
            stage_write("consecutive_no_gain", next_no_gain, "number")
            if "consecutive_autonomy_cycles" not in merged:
                stage_write("consecutive_autonomy_cycles", prev_auto, "number")
        elif transition == "key-node":
            if prev_cycle == 0 and "cycle" not in explicit_updates:
                stage_write("cycle", 1, "number")
            if "consecutive_autonomy_cycles" not in merged:
                stage_write("consecutive_autonomy_cycles", prev_auto, "number")
            if "consecutive_no_gain" not in merged:
                stage_write("consecutive_no_gain", prev_no_gain, "number")
        elif transition == "human-steer":
            # Reset ONLY consecutive_autonomy_cycles = 0 while preserving consecutive_no_gain!
            stage_write("consecutive_autonomy_cycles", 0, "number")
            stage_write("consecutive_no_gain", prev_no_gain, "number")
            if prev_cycle > 0 and "cycle" not in explicit_updates:
                stage_write("cycle", prev_cycle, "number")
        stage_write("last_transition", transition, "string")

    key_node_required = None
    key_node_reasons = []
    if rsi_active or "target_branch" in merged:
        key_node_required, key_node_reasons = evaluate_rsi_flags(merged)
        if rsi_active:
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
            "key_node_required": merged.get("key_node_required", key_node_required),
            "key_node_reasons": key_node_reasons,
        }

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

    return {
        "issue_id": args.issue,
        "dry_run": False,
        "updates": updates_summary,
        "metadata": latest_map,
        "key_node_required": latest_map.get("key_node_required", key_node_required),
        "key_node_reasons": key_node_reasons,
    }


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

    p_pre = subparsers.add_parser("preflight", parents=[common], help="Read issue, children, sibling runs, usage, metadata, Git state, and optional callback triage")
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
    p_set.add_argument("--autonomy-mode", choices=AUTONOMY_MODES, default=None, help="Set RSI autonomy_mode")
    p_set.add_argument("--target-branch", default=None, help="Set authorized dev/integration target_branch")
    p_set.add_argument("--landed-sha", default=None, help="Set landed commit SHA (--type string)")
    p_set.add_argument("--canonical-doc-id", default=None, help="Set shared multica doc UUID (--type string)")
    p_set.add_argument("--dry-run", action="store_true", help="Validate and compute updates without writing to Multica")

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
        elif args.subcommand == "sync-dag":
            result = cmd_sync_dag(client, args)
        else:
            raise CollabError(f"Unknown subcommand: {args.subcommand}")
    except CollabError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
