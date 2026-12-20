#!/usr/bin/env python3
"""Offline tests for skills/multica-collab with legacy and grouped CLI responses."""

from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timezone
import fcntl
from io import StringIO
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "skills" / "multica-collab" / "scripts" / "multica_collab.py"

FAKE_MULTICA = r'''#!/usr/bin/env python3
import fcntl, json, math, os, pathlib, re, sys

db_path = pathlib.Path(os.environ["FAKE_COLLAB_DB"])
lock_path = pathlib.Path(str(db_path) + ".lock")
lock_fp = open(lock_path, "a+", encoding="utf-8")
fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX)
if db_path.exists():
    db = json.loads(db_path.read_text(encoding="utf-8"))
else:
    db = {
        "issues": {
            "00000000-0000-0000-0000-000000000001": {
                "id": "00000000-0000-0000-0000-000000000001",
                "identifier": "MUL-1",
                "workspace_id": "workspace-1",
                "title": "Parent Issue",
                "description": "Coordinate work.",
                "description_revision": 1,
                "status": "in_progress",
                "priority": "high",
                "assignee_type": "agent",
                "assignee_id": "agent-lead",
                "parent_issue_id": None,
                "project_id": "proj-1",
                "stage": None,
                "metadata": {},
            }
        },
        "sibling_runs": [],
        "writes": 0,
        "calls": [],
        "read_failures": {},
    }

argv = sys.argv[1:]
if argv[:1] == ["--profile"]:
    argv = argv[2:]
workspace = os.getenv("MULTICA_WORKSPACE_ID")
if argv[:1] == ["--workspace-id"]:
    workspace = argv[1]
    argv = argv[2:]
db["calls"].append(argv)

def resolve_issue(ref):
    if ref in db["issues"]:
        return db["issues"][ref]
    for issue in db["issues"].values():
        if issue.get("identifier") == ref:
            return issue
    sys.stderr.write(f"issue {ref} not found\n")
    sys.exit(4)

def get_opt(flag, default=None):
    if flag not in argv:
        return default
    return argv[argv.index(flag) + 1]

cmd_key = " ".join(argv[:3] if argv[:2] == ["issue", "metadata"] else argv[:2])
fail_target = os.getenv("FAIL_READ_CMD")
if fail_target and cmd_key == fail_target:
    used = db["read_failures"].get(cmd_key, 0)
    if used < int(os.getenv("FAIL_READ_TIMES", "0")):
        db["read_failures"][cmd_key] = used + 1
        db_path.write_text(json.dumps(db), encoding="utf-8")
        sys.stderr.write("transient read error\n")
        sys.exit(2)

if cmd_key == "issue metadata set":
    db["writes"] += 1
    if os.getenv("FAIL_WRITE_AT") == str(db["writes"]):
        db_path.write_text(json.dumps(db), encoding="utf-8")
        sys.stderr.write("write failed\n")
        sys.exit(7)

# Emit stderr on every call to verify caller never merges stderr into JSON stdout.
sys.stderr.write(f"[multica-stderr] {cmd_key}\n")

KEY_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_.-]{0,63}$")

if argv[:2] == ["project", "get"]:
    out = db["project"]
elif argv[:2] == ["issue", "list"]:
    if (get_opt("--project") != db["project"]["id"] or get_opt("--output") != "json"
            or get_opt("--workspace-id", workspace) != db["project"]["workspace_id"]):
        sys.exit(6)
    offset = int(get_opt("--offset"))
    limit = int(get_opt("--limit"))
    issues = list(db["issues"].values())
    rows = issues[offset:offset + limit]
    out = {"issues": rows, "total": len(issues), "limit": limit, "offset": offset,
           "has_more": len(rows) == limit}
    out.update(db.get("override_page", {}).get(str(offset), {}))
elif argv[:3] == ["issue", "wakeup", "list"]:
    out = resolve_issue(argv[3]).get("wakeups", [])
elif argv[:3] == ["issue", "comment", "list"]:
    if "--full" not in argv or "--summary" not in argv or get_opt("--recent") not in (None, "2000"):
        sys.exit(6)
    issue = resolve_issue(argv[3])
    out = issue.get("comments", [])
    if "--recent" in argv:
        # 0.17 returns thread rows without the native question fields.
        out = [{k: v for k, v in c.items() if not k.startswith("question")} for c in out]
    elif "--since" in argv:
        out = [c for c in out if c.get("created_at", "2020-01-01T00:00:00Z") > get_opt("--since")][:2000]
    else:
        # The newest window can omit an entire thread without a CLI warning.
        out = issue.get("newest_comments", out)
    if issue.get("more_comments"):
        sys.stderr.write("Next thread cursor: --before ... --before-id ...\n")
elif argv[:2] == ["issue", "get"]:
    out = resolve_issue(argv[2])
elif argv[:3] == ["issue", "metadata", "list"]:
    if get_opt("--output", "table") != "json":
        sys.exit(6)
    out = dict(resolve_issue(argv[3]).get("metadata", {}))
elif argv[:3] == ["issue", "metadata", "get"]:
    issue = resolve_issue(argv[3])
    key = get_opt("--key")
    if not key or not KEY_RE.fullmatch(key):
        sys.exit(5)
    meta = issue.get("metadata", {})
    if key not in meta:
        sys.stderr.write(f'key "{key}" not found on issue\n')
        sys.exit(3)
    out = meta[key]
elif argv[:3] == ["issue", "metadata", "set"]:
    if get_opt("--output", "table") != "json":
        sys.exit(6)
    issue = resolve_issue(argv[3])
    key = get_opt("--key")
    raw_val = get_opt("--value")
    vtype = get_opt("--type")
    if not key or not KEY_RE.fullmatch(key) or raw_val is None:
        sys.exit(5)
    if vtype == "string":
        typed = raw_val
    elif vtype == "number":
        typed = int(raw_val) if "." not in raw_val else float(raw_val)
    elif vtype == "bool":
        if raw_val not in ("true", "false"):
            sys.exit(5)
        typed = (raw_val == "true")
    elif vtype is None:
        try:
            typed = json.loads(raw_val)
            if isinstance(typed, float) and math.isinf(typed):
                sys.exit(9)
        except Exception:
            typed = raw_val
    else:
        sys.exit(5)
    issue.setdefault("metadata", {})[key] = typed
    out = dict(issue["metadata"])
elif argv[:2] == ["issue", "runs"]:
    if get_opt("--output", "table") != "json":
        sys.exit(6)
    resolve_issue(argv[2])
    if "--siblings" in argv and os.getenv("TRUNCATE_SIBLINGS") == "1":
        sys.stderr.write("Warning: active sibling runs truncated to 20 rows\n")
    out = resolve_issue(argv[2]).get("runs", []) if "--active" in argv else db["sibling_runs"]
elif argv[:2] == ["issue", "children"]:
    if get_opt("--output", "table") != "json":
        sys.exit(6)
    parent = resolve_issue(argv[2])
    out = db.get("children_response", [i for i in db["issues"].values() if i.get("parent_issue_id") == parent["id"]])
else:
    sys.stderr.write(f"unsupported fake command: {argv}\n")
    sys.exit(11)

db_path.write_text(json.dumps(db), encoding="utf-8")
print(json.dumps(out))
'''


class MulticaCollabTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.bin_dir = self.folder / "bin"
        self.bin_dir.mkdir()
        fake = self.bin_dir / "multica"
        fake.write_text(FAKE_MULTICA, encoding="utf-8")
        fake.chmod(0o755)
        self.db_path = self.folder / "db.json"
        self.env_patch = patch.dict(
            os.environ,
            {
                "PATH": str(self.bin_dir) + os.pathsep + os.environ["PATH"],
                "FAKE_COLLAB_DB": str(self.db_path),
                "MULTICA_WORKSPACE_ID": "",
            },
        )
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.mod = runpy.run_path(str(HELPER))

    def _run_helper(self, *argv, env_extra=None):
        env = os.environ.copy()
        if env_extra:
            env.update(env_extra)
        proc = subprocess.run(
            [sys.executable, "-B", str(HELPER), *argv],
            capture_output=True,
            text=True,
            env=env,
        )
        parsed = None
        if proc.stdout.strip():
            parsed = json.loads(proc.stdout)
        return proc, parsed

    def _read_db(self):
        return json.loads(self.db_path.read_text(encoding="utf-8"))

    def _write_db(self, data):
        self.db_path.write_text(json.dumps(data), encoding="utf-8")

    def _git(self, repo, *args):
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def _init_git_repo(self, name="repo", *, with_commit=True):
        repo = self.folder / name
        repo.mkdir(parents=True, exist_ok=True)
        self._git(repo, "init", "-b", "feat/task-1")
        self._git(repo, "config", "user.email", "test@example.com")
        self._git(repo, "config", "user.name", "Test User")
        if with_commit:
            (repo / "README.md").write_text("hello\n", encoding="utf-8")
            self._git(repo, "add", "README.md")
            self._git(repo, "commit", "-m", "init")
        return repo

    def _init_remote_and_worktree(self, name="land-repo", dev_branch="dev/rsi"):
        bare = self.folder / f"{name}-origin.git"
        bare.mkdir()
        self._git(bare, "init", "--bare")

        repo = self._init_git_repo(name)
        self._git(repo, "remote", "add", "origin", str(bare))
        self._git(repo, "push", "origin", f"HEAD:refs/heads/{dev_branch}")
        base_sha = self._git(repo, "rev-parse", "HEAD")

        wt = self.folder / f"{name}-wt"
        self._git(repo, "worktree", "add", "-b", "task/cycle-1", str(wt), base_sha)
        return bare, repo, wt, base_sha

    def _seed_parent_and_child(self):
        parent_id = "00000000-0000-0000-0000-000000000001"
        child_id = "00000000-0000-0000-0000-000000000002"
        done_id = "00000000-0000-0000-0000-000000000003"
        self._write_db(
            {
                "issues": {
                    parent_id: {
                        "id": parent_id,
                        "identifier": "MUL-1",
                        "workspace_id": "workspace-1",
                        "title": "Parent Issue",
                        "description": "Coordinate work.",
                        "description_revision": 2,
                        "status": "in_progress",
                        "priority": "high",
                        "assignee_type": "agent",
                        "assignee_id": "agent-lead",
                        "parent_issue_id": None,
                        "project_id": "proj-1",
                        "stage": None,
                        "metadata": {},
                        "pinned_comments": [
                            {"id": "c-1", "revision": 1},
                            {"id": "c-2", "revision": 2},
                            {"id": "c-3", "revision": 1},
                            {"id": "c-4", "revision": 1},
                        ],
                    },
                    child_id: {
                        "id": child_id,
                        "identifier": "MUL-2",
                        "workspace_id": "workspace-1",
                        "title": "Open Child",
                        "description": "Slice",
                        "status": "in_progress",
                        "priority": "medium",
                        "assignee_type": "agent",
                        "assignee_id": "agent-se",
                        "parent_issue_id": parent_id,
                        "project_id": "proj-1",
                        "stage": 1,
                        "metadata": {},
                    },
                    done_id: {
                        "id": done_id,
                        "identifier": "MUL-3",
                        "workspace_id": "workspace-1",
                        "title": "Closed Child",
                        "description": "Done",
                        "status": "done",
                        "priority": "low",
                        "assignee_type": "agent",
                        "assignee_id": "agent-se",
                        "parent_issue_id": parent_id,
                        "project_id": "proj-1",
                        "stage": 1,
                        "metadata": {},
                    },
                },
                "sibling_runs": [
                    {
                        "task_id": "run-self",
                        "issue_id": parent_id,
                        "issue_identifier": "MUL-1",
                        "issue_title": "Parent Issue",
                        "agent_id": "agent-lead",
                        "status": "running",
                    },
                    {
                        "task_id": "run-other",
                        "issue_id": child_id,
                        "issue_identifier": "MUL-2",
                        "issue_title": "Open Child",
                        "agent_id": "agent-se",
                        "status": "running",
                    },
                ],
                "writes": 0,
                "calls": [],
                "read_failures": {},
            }
        )
        return parent_id, child_id

    project_id = "10101010-1111-4111-8111-111111111111"
    workspace_id = "70707070-1111-4111-8111-111111111111"

    @staticmethod
    def _audit_id(i):
        return f"30000000-0000-4000-8000-{i:012d}"

    def _seed_project(self, *rows):
        issues = {}
        for i, row in enumerate(rows, 1):
            key = self._audit_id(i)
            issues[key] = dict({
                "id": key, "identifier": f"MUL-{i}", "project_id": self.project_id, "workspace_id": self.workspace_id,
                "status": "in_progress", "status_category": "in_progress", "blocked_count": 0,
                "assignee_type": "squad", "assignee_id": "owner", "title": "PRIVATE",
                "updated_at": "2020-01-01T00:00:00Z", "last_activity_at": None,
            }, **row)
        data = {"project": {"id": self.project_id, "workspace_id": self.workspace_id, "status": "in_progress"},
                "issues": issues, "calls": [], "writes": 0}
        self._write_db(data)
        return data

    def test_project_audit_checks_individual_issues_and_distinguishes_waits(self):
        self._seed_project(
            {},
            {"runs": [{"id": "self", "issue_id": self._audit_id(2), "status": "waiting_local_directory"}]},
            {"blocked_count": 1},
            {"assignee_type": "member"},
            {"wakeups": [{"id": "w", "issue_id": self._audit_id(5), "enabled": True, "instruction": "PRIVATE"}]},
            {"wakeups": [{"id": "old", "issue_id": self._audit_id(6), "enabled": True,
                          "expires_at": "2020-02-01T00:00:00Z"}]},
            {"comments": [{"id": "q", "issue_id": self._audit_id(7), "question": {"questions": ["PRIVATE"]}}]},
            {"comments": [{"id": "q", "issue_id": self._audit_id(8), "question": {"questions": ["PRIVATE"]},
                           "question_answered_at": "2021-02-01T00:00:00Z"}]},
            {"status": "in_review", "status_category": "in_review"},
            {"status": "backlog", "status_category": "backlog", "assignee_id": None, "assignee_type": None},
            {"status": "shipped", "status_category": "done"},
            {"status": "removed", "status_category": "cancelled"},
            {"assignee_type": None, "assignee_id": None},
            {"status": "custom_hold"},
            {"parent_issue_id": self._audit_id(16), "status": "blocked", "status_category": "blocked"},
            {},
            {"runs": [{"id": "working", "issue_id": self._audit_id(17), "status": "running",
                       "started_at": "2020-01-02T00:00:00Z", "result": "PRIVATE"}]},
            {"wakeups": [{"id": "w", "issue_id": self._audit_id(18), "enabled": False}]},
        )
        proc, data = self._run_helper("--workspace-id", self.workspace_id, "project-audit", "--project", self.project_id,
                                      "--idle-hours", "12", env_extra={"MULTICA_TASK_ID": "self"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(data["complete"])
        self.assertEqual(data["listed"], 18)
        self.assertEqual(sum(data["counts"].values()), 18)
        self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)
        self.assertEqual({row["identifier"]: row["signal"] for row in data["issues"]}, {
            "MUL-1": "check_handoff", "MUL-2": "in_flight", "MUL-3": "dependency", "MUL-4": "member",
            "MUL-5": "wakeup", "MUL-6": "check_handoff", "MUL-7": "question",
            "MUL-8": "check_handoff", "MUL-9": "check_review", "MUL-13": "unassigned",
            "MUL-14": "check_workflow", "MUL-15": "blocked", "MUL-16": "check_children",
            "MUL-17": "check_progress", "MUL-18": "check_handoff",
        })
        calls = self._read_db()["calls"]
        self.assertEqual({tuple(c[:2]) for c in calls}, {
            ("project", "get"), ("issue", "list"), ("issue", "runs"),
            ("issue", "wakeup"), ("issue", "comment")})
        self.assertTrue(all("--active" in c and "--siblings" not in c for c in calls if c[1] == "runs"))
        self.assertTrue(all(c[2] == "list" for c in calls if c[1] in ("wakeup", "comment")))
        self.assertEqual(self._read_db()["writes"], 0)

    def test_project_audit_pages_and_ignores_recent_issues(self):
        now = datetime.now(timezone.utc).isoformat()
        for n in (0, 100, 101):
            with self.subTest(n=n):
                self._seed_project(*[{"last_activity_at": now}] * n)
                proc, report = self._run_helper("project-audit", "--project", self.project_id)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(report["listed"], n)
                self.assertEqual(report["issues"], [])
                self.assertEqual(report["counts"].get("recent", 0), n)
                calls = self._read_db()["calls"]
                self.assertEqual([c[c.index("--offset") + 1] for c in calls[1:]],
                                 ["0", "100"] if n else ["0"])

    def test_project_audit_rejects_incomplete_or_unrelated_inventory(self):
        db = self._seed_project({"status": "done", "status_category": "done"})
        item = db["issues"][self._audit_id(1)]
        for page in ({"total": 2}, {"offset": 1}, {"has_more": None}, {"has_more": True, "issues": []},
                     {"total": 2, "issues": [item, item]}, {"issues": [dict(item, project_id="other")]},
                     {"issues": [dict(item, workspace_id="other")]}):
            with self.subTest(page=page):
                self._write_db(dict(db, override_page={"0": page}))
                proc, data = self._run_helper("project-audit", "--project", self.project_id)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIsNone(data)
                self.assertNotIn("Traceback", proc.stderr)
        for args in (["--project", self._audit_id(30)], ["--project", self.project_id, "--workspace-id", "other"],
                     ["--project", self.project_id, "--idle-hours", "-1"]):
            self._write_db(db)
            proc, _ = self._run_helper("project-audit", *args)
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(any(c[0] == "issue" for c in self._read_db()["calls"]))

    def test_project_audit_rejects_prefix_before_cli_can_list_other_projects(self):
        self._seed_project()
        proc, data = self._run_helper("project-audit", "--project", self.project_id[:8])
        self.assertNotEqual(proc.returncode, 0)
        self.assertIsNone(data)
        self.assertEqual(self._read_db()["calls"], [])

    def test_project_audit_finds_open_cards_in_replies_and_skips_settled_cards(self):
        q = {"issue_id": self._audit_id(1), "question": {"questions": ["PRIVATE", "PRIVATE"]}}
        notes = [
            {"id": "root", "issue_id": self._audit_id(1)},
            dict(q, id="ask", parent_id="root"),
            {"id": "reply", "issue_id": self._audit_id(1), "parent_id": "ask", "content": "PRIVATE"},
            dict(q, id="answered", question_answer_comment_id="answer"),
            dict(q, id="gone", deleted_at="2026-01-01T00:00:00Z"),
            dict(q, id="other"),
        ]
        self._seed_project({"comments": notes, "newest_comments": notes[-1:],
                            "last_activity_at": datetime.now(timezone.utc).isoformat(),
                            "wakeups": [{"id": "w", "issue_id": self._audit_id(1), "enabled": True}]})
        proc, report = self._run_helper("project-audit", "--project", self.project_id, "--idle-hours", "0")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(report["counts"], {"question": 1})
        self.assertCountEqual(report["issues"][0]["question_ids"], ["ask", "other"])
        self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)
        self.assertEqual(self._read_db()["writes"], 0)

    def test_project_audit_keeps_question_ids_alongside_other_owners(self):
        def pending(i, **fields):
            return dict(comments=[{"issue_id": self._audit_id(i), "id": f"card-{i}",
                                   "question": {"questions": ["PRIVATE"]}}], **fields)

        self._seed_project(pending(1, blocked_count=1), pending(2, status="blocked"),
                           pending(3, assignee_type="member"),
                           pending(4, runs=[{"id": "active", "issue_id": self._audit_id(4), "status": "queued"}]))
        proc, report = self._run_helper("project-audit", "--project", self.project_id)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual([(r["signal"], r.get("question_ids")) for r in report["issues"]], [
            ("dependency", ["card-1"]), ("blocked", ["card-2"]),
            ("member", ["card-3"]), ("in_flight", ["card-4"])])
        self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)

    def test_full_audit_reads_cards_without_activating_drafts_or_inactive_projects(self):
        draft = {"status": "backlog", "status_category": "backlog", "assignee_id": None, "assignee_type": None}
        for project, fields, expected in (
            ({}, draft, "backlog"),
            ({"status": "paused"}, {}, "inactive_project"),
            ({"archived_at": "2026-01-10T00:00:00Z"}, draft, "inactive_project"),
        ):
            with self.subTest(project=project, fields=fields):
                note = {"id": "open", "issue_id": self._audit_id(1), "question": {"questions": ["PRIVATE"]}}
                db = self._seed_project(dict(fields, comments=[note]), dict(fields, comments=[]),
                                        {"status": "done", "status_category": "done"})
                db["project"].update(project)
                self._write_db(db)
                proc, report = self._run_helper("project-audit", "--project", self.project_id, "--idle-hours", "0")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(report["complete"])
                self.assertEqual(report["counts"], {expected: 2, "terminal": 1})
                self.assertEqual([(r["id"], r["signal"], r.get("question_ids")) for r in report["issues"]],
                                 [(self._audit_id(1), expected, ["open"]), (self._audit_id(2), expected, None)])
                calls = self._read_db()["calls"]
                self.assertEqual([c[:4] for c in calls[2:]],
                                 [["issue", "comment", "list", self._audit_id(i)] for i in (1, 2)])
                self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)
                self.assertEqual(self._read_db()["writes"], 0)

    def test_full_audit_reports_incomplete_card_history_on_paused_project(self):
        db = self._seed_project({"more_comments": True},
                                {"comments": [{"id": "open", "issue_id": self._audit_id(2),
                                               "question": {"questions": ["PRIVATE"]}}]})
        db["project"]["status"] = "paused"
        self._write_db(db)
        proc, report = self._run_helper("project-audit", "--project", self.project_id, "--idle-hours", "0")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(report["complete"])
        self.assertEqual(report["counts"], {"unknown": 1, "inactive_project": 1})
        self.assertEqual(report["issues"][0]["signal"], "unknown")
        self.assertEqual(report["issues"][1]["question_ids"], ["open"])
        self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)
        self.assertEqual(self._read_db()["writes"], 0)

    def test_project_audit_rejects_duplicate_and_unrelated_comments(self):
        note = {"id": "q", "issue_id": self._audit_id(1), "question": {"questions": ["PRIVATE"]}}
        self._seed_project({"comments": [note, note]}, {"comments": [note]}, {})
        proc, report = self._run_helper("project-audit", "--project", self.project_id)
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(report["complete"])
        self.assertEqual(report["counts"], {"unknown": 2, "check_handoff": 1})
        self.assertEqual([r["id"] for r in report["issues"] if r["signal"] == "unknown"],
                         [self._audit_id(1), self._audit_id(2)])
        self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)

    def test_project_audit_does_not_clear_a_truncated_question_history(self):
        def history(i, count):
            notes = [{"id": str(n), "issue_id": self._audit_id(i)} for n in range(count)]
            notes[-1]["question"] = {"questions": ["PRIVATE"]}
            return {"comments": notes, "newest_comments": notes[-1:]}

        self._seed_project({"more_comments": True}, history(2, 2000), history(3, 2001), history(4, 1999))
        proc, report = self._run_helper("project-audit", "--project", self.project_id)
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(report["complete"])
        self.assertEqual(report["counts"], {"unknown": 3, "question": 1})
        self.assertEqual(report["issues"][-1]["question_ids"], ["1998"])
        self.assertFalse(any(c[:2] == ["issue", "wakeup"] for c in self._read_db()["calls"]))

    def test_project_audit_unknown_evidence_keeps_other_results_and_fails(self):
        self._seed_project({"runs": [{"id": "r", "status": "running", "issue_id": "elsewhere"}]},
                           {"wakeups": None}, {"updated_at": "yesterday"}, {"comments": [{}]}, {})
        proc, data = self._run_helper("project-audit", "--project", self.project_id)
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse(data["complete"])
        self.assertEqual(data["counts"], {"unknown": 4, "check_handoff": 1})
        self.assertEqual([r["id"] for r in data["issues"] if r["signal"] == "unknown"],
                         [self._audit_id(1), self._audit_id(2), self._audit_id(3), self._audit_id(4)])

    def test_project_audit_checks_assigned_backlog_and_respects_archived_projects(self):
        backlog = {"status": "backlog", "status_category": "backlog"}
        db = self._seed_project(backlog, dict(backlog, runs=[
            {"id": "queued", "issue_id": self._audit_id(2), "status": "queued"}]),
            {"wakeups": [{"id": "errored", "issue_id": self._audit_id(3), "enabled": True, "last_error": "PRIVATE"}]})
        proc, data = self._run_helper("project-audit", "--project", self.project_id, "--idle-hours", "0")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(data["counts"], {"check_workflow": 1, "in_flight": 1, "check_wakeup": 1})
        self.assertNotIn("PRIVATE", proc.stdout)
        db["project"]["archived_at"] = "2026-01-10T00:00:00Z"
        self._write_db(db)
        proc, data = self._run_helper("project-audit", "--project", self.project_id)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(data["counts"], {"inactive_project": 3})
        self.assertEqual(len(self._read_db()["calls"]), 2)

    def test_preflight_repair_in_subdirectory_includes_changes_elsewhere(self):
        self._seed_parent_and_child()
        repo = self._init_git_repo()
        previous = self._git(repo, "rev-parse", "HEAD")
        subdir = repo / "sub"
        subdir.mkdir()
        self._git(repo, "config", "diff.relative", "true")
        (repo / "README.md").write_text("changed", encoding="utf-8")
        self._git(repo, "commit", "-am", "edit outside subdirectory")
        proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--repo", str(subdir),
                                      "--previous-candidate", previous)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(data["repair"]["same_tree"])
        self.assertEqual(data["repair"]["paths"], ["README.md"])

    def test_preflight_compares_committed_repair_against_last_examined_candidate(self):
        self._seed_parent_and_child()
        repo = self._init_git_repo()
        original = self._git(repo, "rev-parse", "HEAD")
        args = ("preflight", "--issue", "MUL-1", "--repo", str(repo), "--previous-candidate", original)
        file = repo / "README.md"
        file.write_text("local only", encoding="utf-8")
        proc, data = self._run_helper(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(data["git"]["dirty"])
        self.assertTrue(data["repair"]["same_commit"])
        self.assertTrue(data["repair"]["same_tree"])
        self._git(repo, "commit", "--allow-empty", "-m", "retry without a fix")
        proc, data = self._run_helper(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(data["repair"]["same_commit"])
        self.assertTrue(data["repair"]["same_tree"])
        self._git(repo, "commit", "-am", "edit documentation")
        proc, data = self._run_helper(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(data["repair"], {
            "previous_sha": original, "candidate_sha": self._git(repo, "rev-parse", "HEAD"),
            "same_commit": False, "same_tree": False, "changed_files": 1, "paths": ["README.md"],
        })
        self.assertEqual(self._read_db()["writes"], 0)

    def test_preflight_refuses_unverifiable_repair_comparisons(self):
        self._seed_parent_and_child()
        repo = self._init_git_repo()
        original = self._git(repo, "rev-parse", "HEAD")
        for tail in (["HEAD"], ["0" * 40], [self._git(repo, "rev-parse", "HEAD^{tree}")],
                     [original, "--no-git"]):
            with self.subTest(tail=tail):
                proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--repo", str(repo),
                                              "--previous-candidate", *tail)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIsNone(data)
                self.assertIn("candidate", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)

    def test_preflight_compact_git_siblings_open_children_and_pins(self):
        parent_id, _ = self._seed_parent_and_child()
        repo = self._init_git_repo("pf-repo")
        (repo / "untracked.txt").write_text("x\n", encoding="utf-8")

        proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--repo", str(repo),
                                      env_extra={"MULTICA_TASK_ID": "run-self"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        # Compact single-line JSON by default
        self.assertEqual(len(proc.stdout.strip().splitlines()), 1)
        self.assertEqual(data["issue"]["id"], parent_id)
        self.assertEqual(data["issue"]["pinned_comments"]["total"], 4)
        self.assertEqual(len(data["issue"]["pinned_comments"]["items"]), 3)
        self.assertTrue(data["issue"]["pinned_comments"]["truncated"])
        # Self run filtered out from sibling_runs
        self.assertEqual(data["sibling_runs"]["count"], 1)
        self.assertTrue(data["sibling_runs"]["overlap_risk"])
        self.assertEqual(data["sibling_runs"]["runs"][0]["task_id"], "run-other")
        # Only open children listed in open_items
        self.assertEqual(data["children"]["total"], 2)
        self.assertEqual(data["children"]["status_counts"], {"in_progress": 1, "done": 1})
        self.assertEqual([c["identifier"] for c in data["children"]["open_items"]], ["MUL-2"])
        # Git state
        self.assertTrue(data["git"]["is_git_repo"])
        self.assertEqual(data["git"]["branch"], "feat/task-1")
        self.assertTrue(data["git"]["dirty"])
        self.assertEqual(data["git"]["untracked_count"], 1)
        self.assertNotIn("git_common_dir", data["git"])
        self.assertNotIn("language", data)
        self.assertNotIn("triage", data)

    def test_preflight_keeps_other_runs_on_the_same_issue(self):
        self._seed_parent_and_child()
        db = self._read_db()
        db["sibling_runs"].append({**db["sibling_runs"][0], "task_id": "run-peer", "agent_id": "agent-peer"})
        self._write_db(db)
        for current in ("run-self", ""):
            with self.subTest(current=current):
                proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--no-git",
                                              env_extra={"MULTICA_TASK_ID": current})
                self.assertEqual(proc.returncode, 0, proc.stderr)
                expected = ["run-self", "run-other", "run-peer"] if not current else ["run-other", "run-peer"]
                self.assertEqual([r["task_id"] for r in data["sibling_runs"]["runs"]], expected)

    def test_preflight_grouped_children_and_custom_terminal_statuses(self):
        self._seed_parent_and_child()
        db = self._read_db()
        db["children_response"] = {
            "total": 4,
            "stages": [{"stage": 1, "total": 2, "done": 1, "issues": [
                {"id": "a", "stage": 1, "status": "in_review"},
                {"id": "b", "stage": 1, "status": "shipped", "status_category": "done"},
            ]}],
            "unstaged": [
                {"id": "c", "status": "retired", "status_category": "cancelled"},
                {"id": "d", "status": "todo"},
            ],
        }
        self._write_db(db)
        proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--no-git")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(data["children"]["total"], 4)
        self.assertEqual(data["children"]["status_counts"], {"in_review": 1, "shipped": 1, "retired": 1, "todo": 1})
        self.assertEqual([(c["id"], c["stage"]) for c in data["children"]["open_items"]], [("a", 1), ("d", None)])

        db["children_response"] = {"total": 0, "stages": [], "unstaged": []}
        self._write_db(db)
        proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--no-git")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(data["children"], {"total": 0, "status_counts": {}, "open_items": []})

    def test_preflight_rejects_incomplete_or_ambiguous_children(self):
        self._seed_parent_and_child()
        db = self._read_db()
        for malformed in [
            {},
            {"total": 1, "stages": [], "unstaged": []},
            {"total": 0, "stages": [{}], "unstaged": []},
            {"total": 1, "stages": [{"stage": 2, "total": 2, "issues": [{"id": "a"}]}], "unstaged": []},
            {"total": 2, "stages": [], "unstaged": [{"id": "a"}, {"id": "a"}]},
            [None],
            [{"id": ""}],
        ]:
            with self.subTest(response=malformed):
                db["children_response"] = malformed
                self._write_db(db)
                proc, data = self._run_helper("preflight", "--issue", "MUL-1", "--no-git")
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertIn("issue children", proc.stderr)
                self.assertIsNone(data)

    def test_preflight_unborn_detached_non_git_and_read_retry(self):
        unborn = self._init_git_repo("unborn-repo", with_commit=False)
        state = self.mod["inspect_git_repo"](unborn)
        self.assertTrue(state["is_git_repo"])
        self.assertEqual(state["branch"], "feat/task-1")
        self.assertIsNone(state["head_sha"])
        self.assertFalse(state["detached_head"])

        detached = self._init_git_repo("detached-repo", with_commit=True)
        sha = self._git(detached, "rev-parse", "HEAD")
        self._git(detached, "checkout", "--detach", sha)
        dstate = self.mod["inspect_git_repo"](detached)
        self.assertTrue(dstate["detached_head"])
        self.assertIsNone(dstate["branch"])
        self.assertEqual(dstate["head_sha"], sha)

        non_git = self.folder / "plain"
        non_git.mkdir()
        self.assertFalse(self.mod["inspect_git_repo"](non_git)["is_git_repo"])

        proc, data = self._run_helper(
            "preflight", "--issue", "MUL-1", "--no-git",
            env_extra={"FAIL_READ_CMD": "issue get", "FAIL_READ_TIMES": "1", "TRUNCATE_SIBLINGS": "1"},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIsNone(data["git"])
        self.assertTrue(data["sibling_runs"]["truncated"])

    def test_state_get_and_set_hex_sha_advisor_keys_and_branch_guard(self):
        proc, data = self._run_helper(
            "state-set", "--issue", "MUL-1",
            "--set", "candidate_sha=0123e45",
            "--set", "reviewed_sha=0123e45",
            "--set", "output_language=zh-CN",
            "--set", "advisor_severity=nit",
            "--set", "advisor_notes=Check edge case",
            "--set", "cycle=2",
            "--set", "key_node_required=true",
            "--autonomy-mode", "auto",
            "--target-branch", "dev/rsi",
            "--landed-sha", "0000e99",
            "--canonical-doc-id", "doc-123",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        meta = data["metadata"]
        self.assertEqual(meta["candidate_sha"], "0123e45")
        self.assertIsInstance(meta["candidate_sha"], str)
        self.assertEqual(meta["landed_sha"], "0000e99")
        self.assertEqual(meta["output_language"], "zh-CN")
        self.assertEqual(meta["advisor_notes"], "Check edge case")
        self.assertEqual(meta["cycle"], 2)
        self.assertIs(meta["key_node_required"], True)

        proc_get, got = self._run_helper("state-get", "--issue", "MUL-1", "--key", "candidate_sha")
        self.assertEqual(proc_get.returncode, 0, proc_get.stderr)
        self.assertTrue(got["present"])
        self.assertEqual(got["value"], "0123e45")
        self.assertEqual(got["type"], "string")

        proc_missing, missing = self._run_helper("state-get", "--issue", "MUL-1", "--key", "nonexistent_key")
        self.assertEqual(proc_missing.returncode, 0)
        self.assertFalse(missing["present"])

        for bad_branch in ("main", "master", "HEAD", "prod", "production-1", "release", "release/v1", "refs/heads/main"):
            proc_bad, _ = self._run_helper("state-set", "--issue", "MUL-1", "--target-branch", bad_branch)
            self.assertNotEqual(proc_bad.returncode, 0, bad_branch)

        # Dry run performs zero writes
        writes_before = self._read_db()["writes"]
        proc_dry, dry = self._run_helper("state-set", "--issue", "MUL-1", "--set", "phase=verify", "--dry-run")
        self.assertEqual(proc_dry.returncode, 0)
        self.assertTrue(dry["dry_run"])
        self.assertEqual(self._read_db()["writes"], writes_before)

    def test_redlines_lock_verify_inherit_symlink_and_explicit_update(self):
        parent_id, child_id = self._seed_parent_and_child()
        repo = self._init_git_repo("redline-repo")
        (repo / "eval").mkdir()
        (repo / "eval" / "gate.py").write_text("assert True\n", encoding="utf-8")
        (repo / "eval" / "__pycache__").mkdir()
        (repo / "eval" / "__pycache__" / "gate.cpython-312.pyc").write_bytes(b"\x00\x01")

        # Lock on parent
        proc, _ = self._run_helper("state-set", "--issue", parent_id, "--repo", str(repo), "--redline-path", "eval")
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # Refuses accidental overwrite without --allow-redline-update
        proc_deny, _ = self._run_helper("state-set", "--issue", parent_id, "--repo", str(repo), "--redline-path", "eval/gate.py")
        self.assertNotEqual(proc_deny.returncode, 0)
        self.assertIn("--allow-redline-update", proc_deny.stderr)

        # Child inherits parent redline; default output omits per-file map, --verbose includes it
        proc_chk, chk = self._run_helper("check-redlines", "--issue", child_id, "--repo", str(repo), "--require-configured")
        self.assertEqual(proc_chk.returncode, 0, proc_chk.stderr)
        self.assertTrue(chk["configured"])
        self.assertTrue(chk["intact"])
        self.assertTrue(chk["inherited_from_parent"])
        self.assertEqual(chk["file_count"], 1)
        self.assertNotIn("files", chk)

        proc_v, chkv = self._run_helper("check-redlines", "--issue", child_id, "--repo", str(repo), "--verbose")
        self.assertEqual(proc_v.returncode, 0)
        self.assertIn("eval/gate.py", chkv["files"])

        # Tampering fails verification
        (repo / "eval" / "gate.py").write_text("assert False\n", encoding="utf-8")
        proc_fail, _ = self._run_helper("check-redlines", "--issue", child_id, "--repo", str(repo))
        self.assertNotEqual(proc_fail.returncode, 0)

        # Explicit update succeeds with --allow-redline-update
        proc_upd, _ = self._run_helper(
            "state-set", "--issue", parent_id, "--repo", str(repo),
            "--redline-path", "eval/gate.py", "--allow-redline-update",
        )
        self.assertEqual(proc_upd.returncode, 0, proc_upd.stderr)

        # Symlink inside redline fails closed
        sym = repo / "eval" / "link.py"
        sym.symlink_to(repo / "README.md")
        proc_sym, _ = self._run_helper(
            "state-set", "--issue", parent_id, "--repo", str(repo),
            "--redline-path", "eval", "--allow-redline-update",
        )
        self.assertNotEqual(proc_sym.returncode, 0)

    def test_land_verify_before_lock_captures_failure_output_and_reverts_cleanly(self):
        _, _, wt, base_sha = self._init_remote_and_worktree("land-ok")
        (wt / "feature.py").write_text("x = 1\n", encoding="utf-8")
        self._git(wt, "add", "feature.py")
        self._git(wt, "commit", "-m", "feat: add feature")
        cand_sha = self._git(wt, "rev-parse", "HEAD")

        # Failing verify-cmd surfaces command output instead of DEVNULL and records failed ledger entry
        proc_fail, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha,
            "--verify-cmd", "echo 'ASSERTION_DETAIL_42' >&2; exit 3",
            "--issue", "MUL-1", "--cycle", "1", "--hypothesis", "h1",
        )
        self.assertNotEqual(proc_fail.returncode, 0)
        self.assertIn("ASSERTION_DETAIL_42", proc_fail.stderr)
        # Remote untouched
        self.assertEqual(self._git(wt, "ls-remote", "--heads", "origin", "refs/heads/dev/rsi").split()[0], base_sha)

        # Forward landing succeeds, verifies remote, logs keep entry
        proc_ok, landed = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha,
            "--verify-cmd", "echo ok",
            "--issue", "MUL-1", "--cycle", "1", "--hypothesis", "h1", "--metric-delta", "+5%",
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)
        self.assertTrue(landed["ok"])
        self.assertEqual(landed["landed_sha"], cand_sha)
        self.assertEqual(landed["previous_target_sha"], base_sha)
        self.assertEqual(self._git(wt, "ls-remote", "--heads", "origin", "refs/heads/dev/rsi").split()[0], cand_sha)

        # Rollback restores exact prior tree in a new commit
        proc_rev, rev = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--revert", cand_sha, "--verify-cmd", "test ! -f feature.py",
            "--issue", "MUL-1",
        )
        self.assertEqual(proc_rev.returncode, 0, proc_rev.stderr)
        self.assertEqual(rev["mode"], "revert")
        self.assertEqual(
            self._git(wt, "rev-parse", f"{base_sha}^{{tree}}"),
            self._git(wt, "rev-parse", f"{rev['landed_sha']}^{{tree}}"),
        )
        self.assertEqual(self._git(wt, "ls-remote", "--heads", "origin", "refs/heads/dev/rsi").split()[0], rev["landed_sha"])

    def test_land_rejects_non_fast_forward_and_protected_branch(self):
        bare, repo, wt, _ = self._init_remote_and_worktree("land-nff")
        # Advance origin/dev/rsi independently so wt cannot fast-forward
        self._git(repo, "checkout", "-b", "other", "HEAD")
        (repo / "other.txt").write_text("other\n", encoding="utf-8")
        self._git(repo, "add", "other.txt")
        self._git(repo, "commit", "-m", "other")
        self._git(repo, "push", "origin", "HEAD:refs/heads/dev/rsi")

        (wt / "wt.txt").write_text("wt\n", encoding="utf-8")
        self._git(wt, "add", "wt.txt")
        self._git(wt, "commit", "-m", "wt change")
        wt_sha = self._git(wt, "rev-parse", "HEAD")

        proc_nff, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", wt_sha,
        )
        self.assertNotEqual(proc_nff.returncode, 0)
        self.assertIn("fast-forward", proc_nff.stderr)

        proc_main, _ = self._run_helper(
            "land", "--target-branch", "main", "--repo", str(wt),
            "--expected-candidate-sha", wt_sha,
        )
        self.assertNotEqual(proc_main.returncode, 0)

    def test_ledger_add_list_and_dead_end_retirement(self):
        repo = self._init_git_repo("ledger-repo")
        proc1, _ = self._run_helper(
            "ledger", "add", "--repo", str(repo),
            "--issue", "MUL-1", "--cycle", "1", "--status", "no-gain",
            "--hypothesis", "batch-64", "--metric-delta", "0%", "--note", "same latency",
        )
        self.assertEqual(proc1.returncode, 0, proc1.stderr)
        _, listed = self._run_helper("ledger", "list", "--repo", str(repo))
        self.assertEqual(listed["dead_end_count"], 1)

        # Later keep retires the dead-end warning without deleting history
        proc2, _ = self._run_helper(
            "ledger", "add", "--repo", str(repo),
            "--issue", "MUL-1", "--cycle", "2", "--status", "keep",
            "--hypothesis", "batch-64", "--metric-delta", "+12%",
        )
        self.assertEqual(proc2.returncode, 0)
        _, listed2 = self._run_helper("ledger", "list", "--repo", str(repo))
        self.assertEqual(listed2["total_entries"], 2)
        self.assertEqual(listed2["dead_end_count"], 0)

    def test_state_set_rejects_direct_redline_set_and_write_does_not_retry(self):
        for entry in ("redline_paths=[\"eval\"]", "redline_digest=deadbeef"):
            for extra in ([], ["--allow-redline-update"]):
                proc, _ = self._run_helper("state-set", "--issue", "MUL-1", "--set", entry, *extra)
                self.assertNotEqual(proc.returncode, 0, (entry, extra))
                self.assertIn("--redline-path", proc.stderr)

        proc_fail, _ = self._run_helper(
            "state-set", "--issue", "MUL-1", "--set", "phase=verify",
            env_extra={"FAIL_WRITE_AT": "1"},
        )
        self.assertNotEqual(proc_fail.returncode, 0)
        self.assertEqual(self._read_db()["writes"], 1)

    def test_land_rechecks_redlines_without_verify_cmd_and_rejects_dirty_or_locked(self):
        parent_id, _ = self._seed_parent_and_child()
        _, repo, wt, _ = self._init_remote_and_worktree("land-guard")
        (wt / "eval").mkdir()
        (wt / "eval" / "gate.py").write_text("assert True\n", encoding="utf-8")
        self._git(wt, "add", "eval/gate.py")
        self._git(wt, "commit", "-m", "add gate")
        cand_sha = self._git(wt, "rev-parse", "HEAD")

        proc_lock, _ = self._run_helper("state-set", "--issue", parent_id, "--repo", str(wt), "--redline-path", "eval/gate.py")
        self.assertEqual(proc_lock.returncode, 0, proc_lock.stderr)

        # Dirty worktree fails before landing
        (wt / "dirty.txt").write_text("uncommitted\n", encoding="utf-8")
        proc_dirty, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha, "--issue", parent_id,
        )
        self.assertNotEqual(proc_dirty.returncode, 0)
        self.assertIn("uncommitted", proc_dirty.stderr)
        (wt / "dirty.txt").unlink()

        # Held repo lock triggers lock timeout
        common_dir = Path(self._git(wt, "rev-parse", "--git-common-dir"))
        if not common_dir.is_absolute():
            common_dir = (wt / common_dir).resolve()
        lock_file = common_dir / "multica-land.lock"
        with lock_file.open("a+", encoding="utf-8") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            proc_busy, _ = self._run_helper(
                "land", "--target-branch", "dev/rsi", "--repo", str(wt),
                "--expected-candidate-sha", cand_sha, "--issue", parent_id, "--lock-timeout", "0.05",
            )
            self.assertNotEqual(proc_busy.returncode, 0)
            self.assertIn("lock", proc_busy.stderr.lower())

        # Mutating redline lock while waiting for the repo lock must fail even when --verify-cmd is omitted
        orig_lock = self.mod["_repo_file_lock"]
        @contextmanager
        def mutating_lock(path, timeout=60.0):
            with orig_lock(path, timeout=timeout):
                db = self._read_db()
                db["issues"][parent_id]["metadata"]["redline_digest"] = "0" * 64
                self._write_db(db)
                yield path

        client = self.mod["MulticaClient"]()
        ns = self.mod["build_parser"]().parse_args([
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha, "--issue", parent_id,
        ])
        with patch.dict(self.mod["cmd_land"].__globals__, {"_repo_file_lock": mutating_lock}):
            with self.assertRaisesRegex(self.mod["CollabError"], "redline lock changed"):
                self.mod["cmd_land"](client, ns)

    def test_land_revert_rejects_unknown_stale_ambiguous_and_recovers_on_push_failure(self):
        bare, _, wt, base_sha = self._init_remote_and_worktree("land-rev")
        (wt / "feature.py").write_text("x = 1\n", encoding="utf-8")
        self._git(wt, "add", "feature.py")
        self._git(wt, "commit", "-m", "feat")
        cand_sha = self._git(wt, "rev-parse", "HEAD")

        proc_ok, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha, "--issue", "MUL-1",
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)

        # Unknown SHA
        proc_unk, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--revert", "deadbeef1234", "--issue", "MUL-1",
        )
        self.assertNotEqual(proc_unk.returncode, 0)

        # Push failure on bare remote restores HEAD via git reset --keep
        hook = bare / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\necho 'hook rejected' >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        proc_push_fail, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--revert", cand_sha, "--issue", "MUL-1",
        )
        self.assertNotEqual(proc_push_fail.returncode, 0)
        self.assertEqual(self._git(wt, "rev-parse", "HEAD"), cand_sha)
        self.assertEqual(self._git(wt, "status", "--porcelain"), "")
        hook.unlink()

        # Stale target (origin moved ahead of cand_sha)
        (wt / "later.py").write_text("y = 2\n", encoding="utf-8")
        self._git(wt, "add", "later.py")
        self._git(wt, "commit", "-m", "later")
        self._git(wt, "push", "origin", "HEAD:refs/heads/dev/rsi")
        self._git(wt, "checkout", "--detach", cand_sha)
        self._git(wt, "branch", "-f", "task/cycle-1", cand_sha)
        self._git(wt, "checkout", "task/cycle-1")
        proc_stale, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--revert", cand_sha, "--issue", "MUL-1",
        )
        self.assertNotEqual(proc_stale.returncode, 0)
        self.assertIn("no longer at the requested landing", proc_stale.stderr)

        # Ambiguous ledger entries for the same landed_sha
        ledger_path = Path(self._git(wt, "rev-parse", "--git-common-dir"))
        if not ledger_path.is_absolute():
            ledger_path = (wt / ledger_path).resolve()
        ledger_file = ledger_path / "multica-rsi-ledger.tsv"
        with ledger_file.open("a", encoding="utf-8") as fh:
            fh.write(f"2026-12-18T00:00:00Z\tMUL-1\t1\tkeep\t{cand_sha}\t{cand_sha}\t\th2\t\tdev/rsi\t{'0'*40}\n")
        proc_ambig, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--revert", cand_sha, "--issue", "MUL-1",
        )
        self.assertNotEqual(proc_ambig.returncode, 0)
        self.assertIn("unique prior target", proc_ambig.stderr)

    def test_preflight_linked_worktree_and_helper_executable_mode(self):
        self.assertTrue(os.access(HELPER, os.X_OK))
        _, _, wt, _ = self._init_remote_and_worktree("pf-wt")
        self.assertTrue((wt / ".git").is_file())
        proc_add, _ = self._run_helper(
            "ledger", "add", "--repo", str(wt), "--issue", "MUL-1", "--cycle", "1",
            "--status", "no-gain", "--hypothesis", "wt-probe", "--metric-delta", "0%",
        )
        self.assertEqual(proc_add.returncode, 0, proc_add.stderr)

        proc_pf, data = self._run_helper("preflight", "--issue", "MUL-1", "--repo", str(wt))
        self.assertEqual(proc_pf.returncode, 0, proc_pf.stderr)
        self.assertTrue(data["git"]["is_git_repo"])
        self.assertEqual(data["git"]["branch"], "task/cycle-1")
        self.assertNotIn("git_common_dir", data["git"])
        self.assertTrue(data["ledger"]["exists"])
        self.assertEqual(data["ledger"]["dead_end_count"], 1)

    def test_land_blocks_unconsumed_advisor_blocker_on_issue_or_parent(self):
        parent_id, child_id = self._seed_parent_and_child()
        _, _, wt, base_sha = self._init_remote_and_worktree("land-adv")
        (wt / "feature.py").write_text("x = 1\n", encoding="utf-8")
        self._git(wt, "add", "feature.py")
        self._git(wt, "commit", "-m", "feat")
        cand_sha = self._git(wt, "rev-parse", "HEAD")

        # Parent blocker prevents landing from child issue
        self._run_helper("state-set", "--issue", parent_id, "--set", "advisor_severity=blocker")
        proc_parent_blk, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha, "--issue", child_id,
        )
        self.assertNotEqual(proc_parent_blk.returncode, 0)
        self.assertIn("Advisor blocker on parent", proc_parent_blk.stderr)

        # Consuming parent blocker still blocks if child itself has a blocker
        self._run_helper("state-set", "--issue", parent_id, "--set", "advisor_severity=consumed")
        self._run_helper("state-set", "--issue", child_id, "--set", "advisor_severity=blocker")
        proc_child_blk, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha, "--issue", child_id,
        )
        self.assertNotEqual(proc_child_blk.returncode, 0)
        self.assertIn("Advisor blocker before landing", proc_child_blk.stderr)
        self.assertEqual(self._git(wt, "ls-remote", "--heads", "origin", "refs/heads/dev/rsi").split()[0], base_sha)

        # Consuming child blocker allows landing; later blocker never prevents --revert
        self._run_helper("state-set", "--issue", child_id, "--set", "advisor_severity=consumed")
        proc_ok, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--expected-candidate-sha", cand_sha, "--issue", child_id,
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)

        self._run_helper("state-set", "--issue", child_id, "--set", "advisor_severity=blocker")
        proc_rev, _ = self._run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt),
            "--revert", cand_sha, "--issue", child_id,
        )
        self.assertEqual(proc_rev.returncode, 0, proc_rev.stderr)


if __name__ == "__main__":
    unittest.main()
