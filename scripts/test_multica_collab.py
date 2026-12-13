#!/usr/bin/env python3
"""Offline unit tests for skills/multica-collab against a stateful 0.13.0 fake CLI."""

from contextlib import redirect_stdout
from io import StringIO
import json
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
                "title": "Parent Roadmap Issue",
                "description": "Coordinate Part-3 work.",
                "description_revision": 1,
                "status": "in_progress",
                "priority": "high",
                "assignee_type": "agent",
                "assignee_id": "agent-lead",
                "parent_issue_id": None,
                "project_id": "proj-1",
                "stage": None,
                "metadata": {},
                "blocked_by": [],
            }
        },
        "sibling_runs": [],
        "issue_runs": [],
        "comments": [],
        "writes": 0,
        "auto_started_runs": 0,
        "calls": [],
        "read_failures": {},
    }

argv = sys.argv[1:]
if argv[:1] == ["--profile"]:
    argv = argv[2:]
if argv[:1] == ["--workspace-id"]:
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
    idx = argv.index(flag)
    return argv[idx + 1]

def get_all(flag):
    vals = []
    i = 0
    while i < len(argv):
        if argv[i] == flag:
            vals.append(argv[i + 1])
            i += 2
        else:
            i += 1
    return vals

cmd_key = " ".join(argv[:3] if argv[:2] == ["issue", "metadata"] else argv[:2])
fail_target = os.getenv("FAIL_READ_CMD")
if fail_target and cmd_key == fail_target:
    used = db["read_failures"].get(cmd_key, 0)
    if used < int(os.getenv("FAIL_READ_TIMES", "0")):
        db["read_failures"][cmd_key] = used + 1
        db_path.write_text(json.dumps(db), encoding="utf-8")
        sys.stderr.write("transient read error\n")
        sys.exit(2)

is_write = cmd_key in (
    "issue metadata set",
    "issue metadata delete",
    "issue create",
    "issue update",
    "issue assign",
    "issue status",
)
if is_write:
    db["writes"] += 1
    if os.getenv("FAIL_WRITE_AT") == str(db["writes"]):
        db_path.write_text(json.dumps(db), encoding="utf-8")
        sys.stderr.write("write failed\n")
        sys.exit(7)

# Emit a diagnostic line on stderr on every command to ensure caller never merges 2>&1!
sys.stderr.write(f"[multica-stderr] {cmd_key}\n")

KEY_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_.-]{0,63}$")

if argv[:2] == ["issue", "get"]:
    fmt = get_opt("--output", "json")
    issue = resolve_issue(argv[2])
    out = issue
elif argv[:3] == ["workspace", "member", "list"]:
    out = db.get("workspace_members", [])
elif argv[:2] == ["project", "get"]:
    out = db.get("project", {})
elif argv[:3] == ["issue", "metadata", "list"]:
    fmt = get_opt("--output", "table")
    if fmt != "json":
        db_path.write_text(json.dumps(db), encoding="utf-8")
        print("KEY\tVALUE")
        sys.exit(0)
    issue = resolve_issue(argv[3])
    out = dict(issue.get("metadata", {}))
elif argv[:3] == ["issue", "metadata", "get"]:
    fmt = get_opt("--output", "json")
    issue = resolve_issue(argv[3])
    key = get_opt("--key")
    if not key or not KEY_RE.fullmatch(key):
        sys.exit(5)
    meta = issue.get("metadata", {})
    if key not in meta:
        sys.stderr.write(f'key "{key}" not found on issue\n')
        sys.exit(3)
    # 0.13.0 bare JSON scalar!
    out = meta[key]
elif argv[:3] == ["issue", "metadata", "set"]:
    fmt = get_opt("--output", "table")
    if fmt != "json":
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
        # Simulate 0.13.0 unforced JSON sniffing (hex SHA "0123e45" -> float inf!)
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
    fmt = get_opt("--output", "table")
    if fmt != "json":
        sys.exit(6)
    resolve_issue(argv[2])
    if "--siblings" in argv:
        if os.getenv("TRUNCATE_SIBLINGS") == "1":
            sys.stderr.write("Warning: active sibling runs truncated to 20 rows\n")
        out = db["sibling_runs"]
    else:
        if db.get("issue_runs"):
            out = db["issue_runs"]
        else:
            out = [{"id": r["task_id"], **r} for r in db["sibling_runs"]]
elif argv[:3] == ["issue", "comment", "list"]:
    fmt = get_opt("--output", "table")
    if fmt != "json":
        sys.exit(6)
    resolve_issue(argv[3])
    thread_id = get_opt("--thread")
    all_comments = db.get("comments", [])
    # Default Multica reads omit replies when the root itself was resolved.
    if "--full" not in argv:
        resolved = {c["id"] for c in all_comments if not c.get("parent_id") and c.get("resolved_at")}
        all_comments = [c for c in all_comments if c.get("parent_id") not in resolved]
    if thread_id:
        out = [c for c in all_comments if c.get("id") == thread_id or c.get("parent_id") == thread_id]
    else:
        out = all_comments
elif argv[:2] == ["issue", "children"]:
    fmt = get_opt("--output", "table")
    if fmt != "json":
        sys.exit(6)
    parent = resolve_issue(argv[2])
    children = [i for i in db["issues"].values() if i.get("parent_issue_id") == parent["id"]]
    staged_map = {}
    unstaged = []
    for ch in children:
        summary = {
            "id": ch["id"],
            "identifier": ch["identifier"],
            "title": ch["title"],
            "status": ch["status"],
            "stage": ch.get("stage"),
            "assignee_id": ch.get("assignee_id"),
        }
        if ch.get("stage") is not None:
            staged_map.setdefault(ch["stage"], []).append(summary)
        else:
            unstaged.append(summary)
    stages = [
        {
            "stage": st,
            "total": len(items),
            "done": sum(1 for x in items if x["status"] == "done"),
            "issues": items,
        }
        for st, items in sorted(staged_map.items())
    ]
    out = {"total": len(children), "stages": stages, "unstaged": unstaged}
elif argv[:2] == ["issue", "create"]:
    if "--no-start" in argv:
        # 0.13.0 issue create has NO --no-start flag!
        sys.stderr.write("unknown flag: --no-start\n")
        sys.exit(5)
    fmt = get_opt("--output", "json")
    title = get_opt("--title")
    if not title:
        sys.exit(5)
    stage_raw = get_opt("--stage")
    stage = int(stage_raw) if stage_raw is not None else None
    if stage is not None and stage < 1:
        sys.exit(5)
    parent_ref = get_opt("--parent")
    parent_id = resolve_issue(parent_ref)["id"] if parent_ref else None
    status = get_opt("--status", "todo")
    assignee = get_opt("--assignee")
    assignee_id = get_opt("--assignee-id")
    if status == "todo" and (assignee or assignee_id):
        db["auto_started_runs"] += 1
    idx = len(db["issues"]) + 1
    new_uuid = f"00000000-0000-0000-0000-{idx:012d}"
    blockers = [resolve_issue(b)["id"] for b in get_all("--blocked-by")]
    issue_obj = {
        "id": new_uuid,
        "identifier": f"MUL-{idx}",
        "workspace_id": "workspace-1",
        "title": title,
        "description": get_opt("--description", ""),
        "description_revision": 1,
        "status": status,
        "priority": get_opt("--priority", "medium"),
        "assignee_type": "agent" if (assignee or assignee_id) else None,
        "assignee_id": assignee_id or (f"id-for-{assignee}" if assignee else None),
        "parent_issue_id": parent_id,
        "project_id": get_opt("--project"),
        "stage": stage,
        "metadata": {},
        "blocked_by": blockers,
    }
    db["issues"][new_uuid] = issue_obj
    out = issue_obj
elif argv[:2] == ["issue", "update"]:
    fmt = get_opt("--output", "json")
    issue = resolve_issue(argv[2])
    if "--title" in argv:
        issue["title"] = get_opt("--title")
    if "--description" in argv:
        issue["description"] = get_opt("--description")
        issue["description_revision"] += 1
    if "--stage" in argv:
        st = int(get_opt("--stage"))
        if st < 1:
            sys.exit(5)
        issue["stage"] = st
    if "--priority" in argv:
        issue["priority"] = get_opt("--priority")
    cur_blockers = list(issue.get("blocked_by", []))
    for b in get_all("--blocked-by"):
        bu = resolve_issue(b)["id"]
        if bu not in cur_blockers:
            cur_blockers.append(bu)
    for rb in get_all("--remove-blocked-by"):
        rbu = resolve_issue(rb)["id"]
        cur_blockers = [x for x in cur_blockers if x != rbu]
    issue["blocked_by"] = cur_blockers
    out = issue
elif argv[:2] == ["issue", "assign"]:
    fmt = get_opt("--output", "json")
    issue = resolve_issue(argv[2])
    no_start = "--no-start" in argv
    if "--unassign" in argv:
        issue["assignee_id"] = None
        issue["assignee_type"] = None
    elif "--to-id" in argv:
        issue["assignee_id"] = get_opt("--to-id")
        issue["assignee_type"] = "agent"
    elif "--to" in argv:
        name = get_opt("--to")
        issue["assignee_id"] = f"resolved-{name.lower().replace(' ', '-')}"
        issue["assignee_type"] = "agent"
    else:
        sys.exit(5)
    if issue["status"] == "todo" and issue["assignee_id"] and not no_start:
        db["auto_started_runs"] += 1
    out = issue
elif argv[:2] == ["issue", "status"]:
    fmt = get_opt("--output", "table")
    if fmt != "json":
        sys.exit(6)
    issue = resolve_issue(argv[2])
    new_status = argv[3]
    no_start = "--no-start" in argv
    issue["status"] = new_status
    if new_status == "todo" and issue.get("assignee_id") and not no_start and not issue.get("blocked_by"):
        db["auto_started_runs"] += 1
    out = issue
else:
    db_path.write_text(json.dumps(db), encoding="utf-8")
    sys.stderr.write(f"unsupported fake command: {argv}\n")
    sys.exit(6)

db_path.write_text(json.dumps(db), encoding="utf-8")
print(json.dumps(out))
'''


class MulticaCollabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        fake_bin = self.folder / "multica"
        fake_bin.write_text(FAKE_MULTICA, encoding="utf-8")
        fake_bin.chmod(0o755)
        self.db_path = self.folder / "collab_db.json"
        self.env = {
            **os.environ,
            "PATH": str(self.folder) + os.pathsep + os.environ["PATH"],
            "FAKE_COLLAB_DB": str(self.db_path),
        }

    def run_helper(self, *args, **extra_env):
        return subprocess.run(
            [sys.executable, "-B", str(HELPER), "--workspace-id", "workspace-1", *args],
            cwd=self.folder,
            env={**self.env, **extra_env},
            capture_output=True,
            text=True,
            check=False,
        )

    def db(self):
        return json.loads(self.db_path.read_text(encoding="utf-8"))

    def seed_db(self, mutate_fn):
        # Trigger initial creation or load existing.
        if not self.db_path.exists():
            res = self.run_helper("state-get", "--issue", "MUL-1")
            self.assertEqual(res.returncode, 0, res.stderr)
        data = self.db()
        mutate_fn(data)
        self.db_path.write_text(json.dumps(data), encoding="utf-8")

    def member_reply(self, content):
        def add(data):
            number = len(data["comments"]) + 1
            data["comments"].append({
                "id": f"member-{number}", "author_type": "member", "author_id": "user-1",
                "created_at": f"2026-12-05T04:00:{number:02d}Z", "content": content,
            })
        self.seed_db(add)

    def test_skill_layout_links_and_executable_mode(self):
        skill_md = ROOT / "skills" / "multica-collab" / "SKILL.md"
        ref_md = ROOT / "skills" / "multica-collab" / "references" / "cli-primitives.md"
        self.assertTrue(skill_md.is_file())
        self.assertTrue(ref_md.is_file())
        self.assertTrue(HELPER.is_file())
        self.assertTrue(os.access(HELPER, os.X_OK), "multica_collab.py must be executable (0755)")

        lines = skill_md.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "---")
        self.assertIn("name: multica-collab", lines[1:4])

        # Verify prepare.py validates multica-collab UTF-8 files and frontmatter without ZIP generation.
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import prepare
            files = prepare.skill_files(ROOT, "multica-collab")
            self.assertEqual(
                set(files),
                {"SKILL.md", "references/cli-primitives.md", "references/coordination.md",
                 "references/iteration.md", "scripts/multica_collab.py"},
            )
            links = re.findall(r"\]\(([^#)]+)(?:#[^)]+)?\)", files["SKILL.md"].decode("utf-8"))
            self.assertEqual(set(links), set(files) - {"SKILL.md"})
            frontmatter = prepare.parse_skill_frontmatter(
                files["SKILL.md"].decode("utf-8"), "skills/multica-collab/SKILL.md"
            )
            self.assertEqual(frontmatter["name"], "multica-collab")
            self.assertTrue(frontmatter["description"])
            self.assertTrue(files["scripts/multica_collab.py"].decode("utf-8").startswith("#!/usr/bin/env python3\n"))
        finally:
            sys.path.pop(0)

    def test_preflight_indexes_pins_without_reading_them_as_decisions(self):
        def read():
            result = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["triage"]["recommended_action"], "no_action_wait")
            return data["issue"].get("pinned_comments")

        self.assertIsNone(read())  # Older servers omit the field.
        pins = [{"id": f"c{i}", "revision": i, "content": "BLOCKER: stale", "actor_source": "mcp"}
                for i in range(1, 6)]
        for size in (0, 2, 5):
            with self.subTest(size=size):
                self.seed_db(lambda db: next(iter(db["issues"].values())).update(pinned_comments=pins[:size]))
                self.assertEqual(read(), {
                    "total": size,
                    "items": [{"id": p["id"], "revision": p["revision"]} for p in pins[:size][:3]],
                    "truncated": size > 3,
                })
        self.assertEqual(self.db()["writes"], 0)

    def test_preflight_leaves_usage_to_multica(self):
        for flags in ((), ("--triage",)):
            result = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertNotIn("usage", report)
            if flags:
                self.assertEqual(report["triage"]["recommended_action"], "no_action_wait")
        calls = [cmd[:2] for cmd in self.db()["calls"]]
        self.assertIn(["issue", "runs"], calls)
        self.assertNotIn(["issue", "usage"], calls)
        self.assertEqual(self.db()["writes"], 0)

    def test_preflight_linked_worktree_sibling_task_id_and_truncation(self):
        # Create a base git repo and a linked worktree to mirror Multica's execution_mode=worktree.
        origin_repo = self.folder / "origin_repo"
        origin_repo.mkdir()
        subprocess.run(["git", "init", "-b", "main"], cwd=origin_repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "bot@example.com"], cwd=origin_repo, check=True)
        subprocess.run(["git", "config", "user.name", "Bot"], cwd=origin_repo, check=True)
        (origin_repo / "README.md").write_text("hello\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=origin_repo, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=origin_repo, check=True, capture_output=True)

        wt_dir = self.folder / "managed_wt"
        subprocess.run(
            ["git", "worktree", "add", "-b", "multica/mul-1-task", str(wt_dir), "HEAD"],
            cwd=origin_repo,
            check=True,
            capture_output=True,
        )
        (wt_dir / "scratch.md").write_text("uncommitted\n", encoding="utf-8")

        def add_siblings(data):
            data["issues"]["00000000-0000-0000-0000-000000000001"]["metadata"] = {
                "phase": "implement",
                "canonical_doc_id": "doc-123",
            }
            data["sibling_runs"] = [
                {
                    "task_id": "run-uuid-self",
                    "issue_id": "00000000-0000-0000-0000-000000000001",
                    "issue_identifier": "MUL-1",
                    "issue_title": "Parent Roadmap Issue",
                    "agent_id": "agent-lead",
                    "status": "running",
                    "started_at": "2026-11-29T04:10:00Z",
                },
                {
                    "task_id": "run-uuid-sibling",
                    "issue_id": "00000000-0000-0000-0000-000000000099",
                    "issue_identifier": "MUL-99",
                    "issue_title": "[WP-2] Parallel slice",
                    "agent_id": "agent-swe",
                    "status": "running",
                    "started_at": "2026-11-29T04:11:00Z",
                },
            ]

        self.seed_db(add_siblings)

        res = self.run_helper("preflight", "--issue", "MUL-1", "--repo", str(wt_dir), TRUNCATE_SIBLINGS="1")
        self.assertEqual(res.returncode, 0, res.stderr)
        payload = json.loads(res.stdout)

        self.assertEqual(payload["issue"]["identifier"], "MUL-1")
        self.assertEqual(payload["metadata"]["canonical_doc_id"], "doc-123")
        self.assertEqual(payload["sibling_runs"]["count"], 2)
        self.assertEqual(payload["sibling_runs"]["other_issue_count"], 1)
        self.assertTrue(payload["sibling_runs"]["overlap_risk"])
        self.assertTrue(payload["sibling_runs"]["truncated"])
        self.assertIn("truncated", payload["sibling_runs"]["warning"])
        self.assertEqual(
            [r["task_id"] for r in payload["sibling_runs"]["runs"]],
            ["run-uuid-self", "run-uuid-sibling"],
        )

        self.assertTrue(payload["git"]["is_git_repo"])
        self.assertEqual(payload["git"]["branch"], "multica/mul-1-task")
        self.assertFalse(payload["git"]["detached_head"])
        self.assertTrue(payload["git"]["is_linked_worktree"])
        self.assertTrue(payload["git"]["dirty"])
        self.assertEqual(payload["git"]["untracked_count"], 1)

        # Non-git directory is handled gracefully; missing path fails closed.
        plain_dir = self.folder / "plain"
        plain_dir.mkdir()
        res_plain = self.run_helper("preflight", "--issue", "MUL-1", "--repo", str(plain_dir))
        self.assertEqual(res_plain.returncode, 0, res_plain.stderr)
        self.assertFalse(json.loads(res_plain.stdout)["git"]["is_git_repo"])

        res_missing = self.run_helper("preflight", "--issue", "MUL-1", "--repo", str(self.folder / "nope"))
        self.assertNotEqual(res_missing.returncode, 0)

    def test_state_set_and_get_explicit_types_bare_scalar_and_hex_sha_safety(self):
        # Dry-run performs zero writes.
        dry = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--landed-sha",
            "0123e45",
            "--canonical-doc-id",
            "0099e88",
            "--set",
            "repair_cycles_used=2",
            "--dry-run",
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertEqual(self.db()["writes"], 0)
        self.assertTrue(json.loads(dry.stdout)["dry_run"])

        # Live write with scientific-looking hex SHAs ("0123e45", "1234e56"), numbers, bools, and explicit :string override.
        live = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--landed-sha",
            "0123e45",
            "--canonical-doc-id",
            "doc-uuid-1",
            "--set",
            "candidate_sha=1234e56",
            "--set",
            "custom_hex=0123e45",
            "--set",
            "numeric_label:string=42",
            "--set",
            "repair_cycles_used=2",
            "--set",
            "gate_checked=true",
        )
        self.assertEqual(live.returncode, 0, live.stderr)
        out = json.loads(live.stdout)
        self.assertEqual(out["metadata"]["landed_sha"], "0123e45")
        self.assertEqual(out["metadata"]["candidate_sha"], "1234e56")
        self.assertEqual(out["metadata"]["custom_hex"], "0123e45")
        self.assertEqual(out["metadata"]["numeric_label"], "42")
        self.assertEqual(out["metadata"]["repair_cycles_used"], 2)
        self.assertIs(out["metadata"]["gate_checked"], True)

        # Verify EVERY issue metadata set call passed explicit --type!
        set_calls = [c for c in self.db()["calls"] if "metadata" in c and "set" in c]
        self.assertEqual(len(set_calls), 7)
        for call in set_calls:
            self.assertIn("--type", call, f"Missing --type in {call}")
            tval = call[call.index("--type") + 1]
            self.assertIn(tval, ("string", "number", "bool"))

        # Verify state-get --key parses 0.13.0 bare JSON scalars accurately.
        g_sha = self.run_helper("state-get", "--issue", "MUL-1", "--key", "landed_sha")
        self.assertEqual(g_sha.returncode, 0, g_sha.stderr)
        self.assertEqual(json.loads(g_sha.stdout), {"issue_id": "MUL-1", "key": "landed_sha", "value": "0123e45", "type": "string"})

        g_num = self.run_helper("state-get", "--issue", "MUL-1", "--key", "repair_cycles_used")
        self.assertEqual(json.loads(g_num.stdout)["value"], 2)
        self.assertEqual(json.loads(g_num.stdout)["type"], "number")

        g_bool = self.run_helper("state-get", "--issue", "MUL-1", "--key", "gate_checked")
        self.assertIs(json.loads(g_bool.stdout)["value"], True)
        self.assertEqual(json.loads(g_bool.stdout)["type"], "bool")

        # Missing key & invalid key name fail closed.
        missing = self.run_helper("state-get", "--issue", "MUL-1", "--key", "absent_key")
        self.assertNotEqual(missing.returncode, 0)

        writes_before = self.db()["writes"]
        for bad_set in ("1bad=x", "bad space=x", "-dash=1", "repair_cycles_used=-1", "repair_cycles_used=abc"):
            bad = self.run_helper("state-set", "--issue", "MUL-1", "--set", bad_set)
            self.assertNotEqual(bad.returncode, 0, bad_set)
        self.assertEqual(self.db()["writes"], writes_before)

    def test_rsi_target_branch_redlines_and_counter_state_machine(self):
        # Protected branches must fail closed before any write.
        for forbidden in (
            "main",
            "master",
            "MAIN",
            "prod",
            "prod-eu",
            "production",
            "production-us",
            "release",
            "release/1.4.0",
            "refs/heads/main",
            "origin/release/2026",
        ):
            with self.subTest(branch=forbidden):
                bad = self.run_helper(
                    "state-set",
                    "--issue",
                    "MUL-1",
                    "--rsi-transition",
                    "init",
                    "--target-branch",
                    forbidden,
                )
                self.assertNotEqual(bad.returncode, 0)
                if self.db_path.exists():
                    self.assertEqual(self.db()["writes"], 0)

        # Observe starts active, but cannot automatically chain cycles.
        obs = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "init",
            "--autonomy-mode",
            "observe",
            "--target-branch",
            "rsi/metric-rollup",
        )
        self.assertEqual(obs.returncode, 0, obs.stderr)
        obs_json = json.loads(obs.stdout)
        self.assertIs(obs_json["key_node_required"], False)
        self.assertEqual(obs_json["metadata"]["cycle"], 1)

        writes_after_obs = self.db()["writes"]
        bad_chain_obs = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto",
                                        "--cycle", "1", "--landed-sha", "abc9999")
        self.assertNotEqual(bad_chain_obs.returncode, 0)
        self.assertEqual(self.db()["writes"], writes_after_obs)

        # Switch to auto mode via init -> consecutive_autonomy_cycles=0, key_node_required=false.
        auto_init = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "init",
            "--autonomy-mode",
            "auto",
            "--target-branch",
            "dev/integration",
        )
        self.assertEqual(auto_init.returncode, 0, auto_init.stderr)
        self.assertIs(json.loads(auto_init.stdout)["key_node_required"], False)

        # Cycle 1 -> chain-auto -> consecutive_autonomy_cycles=1, cycle=2, key_node_required=false.
        c1 = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "chain-auto", "--cycle", "1",
            "--landed-sha",
            "0011e22",
        )
        self.assertEqual(c1.returncode, 0, c1.stderr)
        c1_json = json.loads(c1.stdout)
        self.assertEqual(c1_json["metadata"]["cycle"], 2)
        self.assertEqual(c1_json["metadata"]["consecutive_autonomy_cycles"], 1)
        self.assertIs(c1_json["key_node_required"], False)

        # Cycle 2 -> chain-auto hits cap 2 -> consecutive_autonomy_cycles=2, cycle stays 2 (not 3 before approval), key_node_required=true!
        c2 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto",
                             "--cycle", "2", "--landed-sha", "0022e33")
        self.assertEqual(c2.returncode, 0, c2.stderr)
        c2_json = json.loads(c2.stdout)
        self.assertEqual(c2_json["metadata"]["cycle"], 2)
        self.assertEqual(c2_json["metadata"]["consecutive_autonomy_cycles"], 2)
        self.assertIs(c2_json["key_node_required"], True)

        # 3rd chain-auto, cycle-pass at cap, init reset, or manual --set on guarded keys are rejected before writes!
        writes_at_cap = self.db()["writes"]
        c3_fail = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto",
                                  "--cycle", "2", "--landed-sha", "abc9999")
        self.assertNotEqual(c3_fail.returncode, 0)
        cp_cap_fail = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "cycle-pass",
                                      "--cycle", "2", "--landed-sha", "abc9999")
        self.assertNotEqual(cp_cap_fail.returncode, 0)
        init_reset_fail = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "init")
        self.assertNotEqual(init_reset_fail.returncode, 0)
        set_gt2_fail = self.run_helper("state-set", "--issue", "MUL-1", "--set", "consecutive_autonomy_cycles=3")
        self.assertNotEqual(set_gt2_fail.returncode, 0)
        self.assertEqual(self.db()["writes"], writes_at_cap)

        # A checkpoint cannot be counted again as a negative observation.
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        duplicate = self.run_helper(*cmd, "no-gain", "--cycle", "2", "--hypothesis", "batch",
                                    "--metric-delta", "p95 unchanged")
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertEqual(self.db()["writes"], writes_at_cap)
        self.member_reply("Approve & continue")
        bad_target = self.run_helper(*cmd, "human-steer", "--verify-human", "--target-branch", "main")
        self.assertNotEqual(bad_target.returncode, 0)
        steer = self.run_helper(*cmd, "human-steer", "--verify-human")
        self.assertEqual(steer.returncode, 0, steer.stderr)
        steer_json = json.loads(steer.stdout)
        self.assertEqual(steer_json["metadata"]["cycle"], 3)
        self.assertEqual(steer_json["metadata"]["consecutive_autonomy_cycles"], 0)
        self.assertEqual(steer_json["metadata"]["consecutive_no_gain"], 0)
        self.assertIs(steer_json["key_node_required"], False)

    def test_resume_advances_a_completed_window_but_not_an_interrupted_cycle(self):
        def step(name, *flags):
            result = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", name, *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            meta = data["metadata"]
            return meta["cycle"], meta["consecutive_autonomy_cycles"], data["key_node_required"]

        self.assertEqual(step("init", "--autonomy-mode", "auto", "--set", "auto_cycle_limit=1"), (1, 0, False))
        self.assertEqual(step("chain-auto", "--cycle", "1", "--landed-sha", "aa01234"), (1, 1, True))
        self.member_reply("继续吧")
        self.assertEqual(step("human-steer", "--verify-human", "--set", "auto_cycle_limit=3"), (2, 0, False))
        self.assertEqual(step("chain-auto", "--cycle", "2", "--landed-sha", "bb01234"), (3, 1, False))
        self.assertEqual(step("key-node"), (3, 1, True))
        self.member_reply("继续吧")
        self.assertEqual(step("human-steer", "--verify-human"), (3, 1, False))
        self.assertEqual(step("cycle-pass", "--cycle", "3", "--landed-sha", "cc01234"), (3, 2, True))

    def test_requested_auto_window_takes_precedence_over_the_default(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        for invalid in ("0", "-1", "2.5", "four"):
            result = self.run_helper(*cmd, "init", "--autonomy-mode", "auto",
                                     "--set", f"auto_cycle_limit={invalid}")
            self.assertNotEqual(result.returncode, 0, invalid)
        init = self.run_helper(*cmd, "init", "--autonomy-mode", "auto", "--set", "auto_cycle_limit=4")
        self.assertEqual(init.returncode, 0, init.stderr)
        for number in range(1, 5):
            result = self.run_helper(*cmd, "chain-auto", "--cycle", str(number), "--landed-sha", f"abc{number:04d}")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["metadata"]["cycle"], min(number + 1, 4))
            self.assertEqual(data["metadata"]["consecutive_autonomy_cycles"], number)
            self.assertEqual(data["key_node_required"], number == 4)
        before = self.db()["writes"]
        self.assertNotEqual(self.run_helper(*cmd, "chain-auto", "--cycle", "4", "--landed-sha", "abc9999").returncode, 0)
        self.assertNotEqual(self.run_helper(*cmd, "cycle-pass", "--cycle", "4", "--landed-sha", "abc9999").returncode, 0)
        self.assertNotEqual(self.run_helper("state-set", "--issue", "MUL-1",
                                            "--set", "auto_cycle_limit=5").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

    def test_legacy_key_node_resumes_only_the_confirmed_current_or_next_cycle(self):
        def seed(data):
            next(iter(data["issues"].values()))["metadata"] = dict(
                autonomy_mode="auto", cycle=1, consecutive_autonomy_cycles=1, consecutive_no_gain=0,
                landed_sha="a123456", last_transition="key-node", key_node_required=True,
            )
        self.seed_db(seed)
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--verify-human")
        self.assertNotEqual(self.run_helper(*cmd, "--set", "cycle=2").returncode, 0)
        self.member_reply("继续吧")
        for flags in ((), ("--set", "cycle=0"), ("--set", "cycle=3")):
            self.assertNotEqual(self.run_helper(*cmd, *flags).returncode, 0)
        self.assertEqual(self.db()["writes"], 0)
        same = self.run_helper(*cmd, "--set", "cycle=1", "--dry-run")
        self.assertEqual(same.returncode, 0, same.stderr)
        self.assertEqual(json.loads(same.stdout)["metadata"]["consecutive_autonomy_cycles"], 1)
        after = self.run_helper(*cmd, "--set", "cycle=2")
        self.assertEqual(after.returncode, 0, after.stderr)
        meta = json.loads(after.stdout)["metadata"]
        self.assertEqual((meta["cycle"], meta["last_settled_cycle"], meta["consecutive_autonomy_cycles"]), (2, 1, 0))
        self.assertEqual(meta["last_gain_sha"], "a123456")

    def test_a_result_needs_evidence_and_cannot_settle_another_cycle_on_replay(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto").returncode, 0)
        before = self.db()["writes"]
        for flags in ((), ("--hypothesis", "batch"), ("--metric-delta", "unchanged"),
                      ("--hypothesis", "batch", "--metric-delta", "  ")):
            self.assertNotEqual(self.run_helper(*cmd, "no-gain", "--cycle", "1", *flags).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        first = ("chain-auto", "--cycle", "1", "--landed-sha", "abc1234")
        self.assertEqual(self.run_helper(*cmd, *first).returncode, 0)
        before = self.db()["writes"]
        for flags in (first, ("cycle-pass", "--cycle", "2", "--landed-sha", "abc1234"),
                      ("chain-auto", "--cycle", "1", "--landed-sha", "def5678"),
                      ("chain-auto", "--cycle", "2"), ("key-node", "--set", "cycle=4")):
            self.assertNotEqual(self.run_helper(*cmd, *flags).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        ledger = self.folder / "outcomes.tsv"
        measured = ("no-gain", "--cycle", "2", "--hypothesis", "batch", "--metric-delta", "p95 unchanged", "--ledger", str(ledger))
        result = self.run_helper(*cmd, *measured)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["ledger_entry"]["cycle"], "2")
        before = self.db()["writes"]
        self.assertNotEqual(self.run_helper(*cmd, *measured).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        self.assertEqual(len(ledger.read_text().splitlines()), 2)

    def test_concurrent_measurements_settle_one_result_on_the_shared_ledger(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto").returncode, 0)
        ledger = self.folder / "shared.tsv"
        flags = (*cmd, "pivot", "--cycle", "1", "--hypothesis", "prefetch",
                 "--metric-delta", "0 ms", "--ledger", str(ledger))
        calls = [subprocess.Popen([sys.executable, "-B", str(HELPER), "--workspace-id", "workspace-1", *flags],
                                  cwd=self.folder, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
        answers = [process.communicate(timeout=30) for process in calls]
        self.assertEqual(sorted(p.returncode for p in calls), [0, 1], answers)
        self.assertEqual(len(ledger.read_text().splitlines()), 2)
        meta = next(iter(self.db()["issues"].values()))["metadata"]
        self.assertEqual((meta["cycle"], meta["consecutive_autonomy_cycles"], meta["consecutive_no_gain"]), (2, 1, 1))

    def test_unwritable_ledger_leaves_the_measurement_open(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto").returncode, 0)
        before = self.db()["writes"]
        directory = self.folder / "invalid.tsv"
        directory.mkdir()
        result = self.run_helper(*cmd, "pivot", "--cycle", "1", "--hypothesis", "batch",
                                 "--metric-delta", "0 ms", "--ledger", str(directory))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        self.assertNotIn("Traceback", result.stderr)

    def test_measurement_survives_a_failed_first_metadata_write_without_duplicate_rows(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto").returncode, 0)
        ledger = self.folder / "measure.tsv"
        options = (*cmd, "no-gain", "--cycle", "1", "--ledger", str(ledger), "--hypothesis", "batch",
                   "--metric-delta")
        first = self.run_helper(*options, "0 ms", FAIL_WRITE_AT=str(self.db()["writes"] + 1))
        self.assertNotEqual(first.returncode, 0)
        self.assertTrue(ledger.exists())
        recorded = ledger.read_text()
        self.assertEqual(len(recorded.splitlines()), 2)
        before = self.db()["writes"]
        self.assertNotEqual(self.run_helper(*options, "3 ms").returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        retry = self.run_helper(*options, "0 ms")
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertEqual(ledger.read_text(), recorded)
        self.assertEqual(json.loads(retry.stdout)["metadata"]["consecutive_no_gain"], 1)

    def test_measured_pivot_uses_the_same_window_and_the_experiment_cycle(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto",
                                         "--set", "auto_cycle_limit=3").returncode, 0)
        ledger = self.folder / "pivot.tsv"
        for n, hypothesis in enumerate(("parse", "batch", "queue"), 1):
            flags = ("pivot", "--cycle", str(n), "--hypothesis", hypothesis,
                     "--metric-delta", "p95 unchanged", "--ledger", str(ledger))
            result = self.run_helper(*cmd, *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            meta = data["metadata"]
            self.assertEqual(meta["consecutive_no_gain"], n)
            self.assertEqual(meta["consecutive_autonomy_cycles"], n)
            self.assertEqual(meta["cycle"], min(n + 1, 3))
            self.assertEqual(data["ledger_entry"]["cycle"], str(n))
            self.assertEqual(data["key_node_required"], n == 3)
            before = self.db()["writes"]
            self.assertNotEqual(self.run_helper(*cmd, *flags).returncode, 0)
            self.assertEqual(self.db()["writes"], before)
        self.assertEqual(len(ledger.read_text().splitlines()), 4)
        self.member_reply("继续吧")
        resumed = self.run_helper(*cmd, "human-steer", "--verify-human")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["cycle"], 4)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["consecutive_no_gain"], 3)
        self.assertFalse(json.loads(resumed.stdout)["key_node_required"])

    def test_unresolved_feedback_stops_progress_before_counting_a_result(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto").returncode, 0)
        def seed(data):
            next(iter(data["issues"].values()))["metadata"].update(dispatch_comment_id="d",
                                                                    advisor_severity="blocker")
            data["comments"] = [{"id": "d", "author_type": "agent", "author_id": "lead",
                                 "content": "[@A](mention://agent/a)"}]
        self.seed_db(seed)
        before = self.db()["writes"]
        gain = ("chain-auto", "--cycle", "1", "--landed-sha", "abc1234")
        for flags in (gain, ("cycle-pass", *gain[1:]),
                      ("pivot", "--cycle", "1", "--hypothesis", "cache", "--metric-delta", "0 ms")):
            self.assertNotEqual(self.run_helper(*cmd, *flags).returncode, 0)
        self.seed_db(lambda data: next(iter(data["issues"].values()))["metadata"].update(advisor_severity="consumed"))
        self.member_reply("先暂停，确认样本。")
        self.assertNotEqual(self.run_helper(*cmd, *gain).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        self.member_reply("样本已确认，继续吧。")
        self.seed_db(lambda data: next(iter(data["issues"].values()))["metadata"].update(
            last_processed_comment_id="member-3", advisor_severity="concern", advisor_last_comment_id="d"))
        result = self.run_helper(*cmd, *gain)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_finish_keeps_the_outcome_and_cannot_be_resumed_as_a_pause(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto",
                                         "--set", "auto_cycle_limit=4").returncode, 0)
        one = self.run_helper(*cmd, "cycle-pass", "--cycle", "1", "--landed-sha", "1234567")
        self.assertEqual(one.returncode, 0, one.stderr)
        finished = self.run_helper(*cmd, "finish")
        self.assertEqual(finished.returncode, 0, finished.stderr)
        self.assertFalse(json.loads(finished.stdout)["key_node_required"])
        self.member_reply("继续吧")
        before = self.db()["writes"]
        for flags in (("init",), ("human-steer", "--verify-human"), ("key-node",),
                      ("chain-auto", "--cycle", "2", "--landed-sha", "2345678")):
            self.assertNotEqual(self.run_helper(*cmd, *flags).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        result = self.run_helper("state-get", "--issue", "MUL-1")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["finished"])
        self.assertFalse(data["key_node_required"])
        self.assertEqual(data["metadata"]["cycle"], 1)
        self.assertEqual(data["metadata"]["consecutive_autonomy_cycles"], 1)

    def test_no_gain_checkpoint_holds_auto_until_human_steer(self):
        def transition(name, *extra):
            return self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", name, *extra)

        init = transition("init", "--autonomy-mode", "auto")
        self.assertEqual(init.returncode, 0, init.stderr)
        paused = transition("no-gain", "--cycle", "1", "--hypothesis", "cache", "--metric-delta", "0 ms")
        self.assertEqual(paused.returncode, 0, paused.stderr)
        self.assertTrue(json.loads(paused.stdout)["key_node_required"])
        note = self.run_helper("state-set", "--issue", "MUL-1", "--set", "phase=review")
        self.assertEqual(note.returncode, 0, note.stderr)
        state = self.run_helper("state-get", "--issue", "MUL-1")
        self.assertTrue(json.loads(state.stdout)["key_node_required"])
        before = self.db()["writes"]
        self.assertNotEqual(transition("chain-auto", "--cycle", "1", "--landed-sha", "ab12345").returncode, 0)
        self.assertNotEqual(transition("cycle-pass", "--cycle", "1", "--landed-sha", "ab12345").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

        self.member_reply("批准继续")
        resumed = transition("human-steer", "--verify-human")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["consecutive_no_gain"], 1)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["cycle"], 2)
        gain = transition("chain-auto", "--cycle", "2", "--landed-sha", "abc1234")
        self.assertEqual(gain.returncode, 0, gain.stderr)
        self.assertEqual(json.loads(gain.stdout)["metadata"]["consecutive_no_gain"], 0)

    def test_observe_cycle_pass_resets_no_gain_and_blocks_guarded_direct_sets(self):
        def transition(name, *extra):
            return self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", name, *extra)

        init = transition("init", "--autonomy-mode", "observe", "--target-branch", "rsi/obs")
        self.assertEqual(init.returncode, 0, init.stderr)
        self.assertEqual(json.loads(init.stdout)["metadata"]["cycle"], 1)

        # Direct --set mutations of guarded RSI keys must fail closed with zero writes.
        writes_before = self.db()["writes"]
        for guarded in (
            "consecutive_no_gain=0",
            "consecutive_autonomy_cycles=0",
            "key_node_required=false",
            "last_transition=human-steer",
            "last_settled_cycle=8",
            "last_gain_sha=abcd123",
            "last_human_steer_comment_id=c-fake",
        ):
            bad = self.run_helper("state-set", "--issue", "MUL-1", "--set", guarded)
            self.assertNotEqual(bad.returncode, 0, guarded)
        self.assertEqual(self.db()["writes"], writes_before)

        # Cycle 1 no-gain -> cycle-pass blocked until human-steer.
        ng1 = transition("no-gain", "--cycle", "1", "--hypothesis", "cache", "--metric-delta", "0 ms")
        self.assertEqual(ng1.returncode, 0, ng1.stderr)
        self.assertEqual(json.loads(ng1.stdout)["metadata"]["consecutive_no_gain"], 1)
        self.assertNotEqual(transition("cycle-pass", "--cycle", "1", "--landed-sha", "ab12345").returncode, 0)

        # Human steers -> Cycle 2 starts (cycle=2, no_gain preserved at 1).
        self.member_reply("Approve & continue")
        st1 = transition("human-steer", "--verify-human")
        self.assertEqual(st1.returncode, 0, st1.stderr)
        st1_json = json.loads(st1.stdout)
        self.assertEqual(st1_json["metadata"]["cycle"], 2)
        self.assertEqual(st1_json["metadata"]["consecutive_no_gain"], 1)

        # Cycle 2 succeeds with positive gain -> cycle-pass clears consecutive_no_gain=0 and holds Key-Node!
        cp2 = transition("cycle-pass", "--cycle", "2", "--landed-sha", "0123e45")
        self.assertEqual(cp2.returncode, 0, cp2.stderr)
        cp2_json = json.loads(cp2.stdout)
        self.assertEqual(cp2_json["metadata"]["cycle"], 2)
        self.assertEqual(cp2_json["metadata"]["consecutive_no_gain"], 0)
        self.assertEqual(cp2_json["metadata"]["landed_sha"], "0123e45")
        self.assertIs(cp2_json["key_node_required"], True)

        # Second consecutive cycle-pass in observe mode without human-steer is blocked.
        writes_after_cp2 = self.db()["writes"]
        self.assertNotEqual(transition("cycle-pass", "--cycle", "2", "--landed-sha", "ab12345").returncode, 0)
        self.assertEqual(self.db()["writes"], writes_after_cp2)

        # A verified gain clears no-gain history for Cycle 3.
        self.member_reply("批准继续")
        st2 = transition("human-steer", "--verify-human")
        self.assertEqual(st2.returncode, 0, st2.stderr)
        self.assertEqual(json.loads(st2.stdout)["metadata"]["cycle"], 3)
        ng_after_pass = transition("no-gain", "--cycle", "3", "--hypothesis", "cache", "--metric-delta", "0 ms")
        self.assertEqual(ng_after_pass.returncode, 0, ng_after_pass.stderr)
        self.assertEqual(json.loads(ng_after_pass.stdout)["metadata"]["consecutive_no_gain"], 1)

        # Explicit key-node pause also blocks cycle-pass until human-steer.
        self.member_reply("调整方向继续")
        st3 = transition("human-steer", "--verify-human")
        self.assertEqual(st3.returncode, 0, st3.stderr)
        kn = transition("key-node")
        self.assertEqual(kn.returncode, 0, kn.stderr)
        self.assertNotEqual(transition("cycle-pass", "--cycle", "4", "--landed-sha", "ab12345").returncode, 0)

    def test_plain_language_continuation_for_the_pending_proposal(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "observe").returncode, 0)
        self.assertEqual(self.run_helper(*cmd, "cycle-pass", "--cycle", "1", "--landed-sha", "a123456").returncode, 0)
        for text in ("继续吧", "好，继续下一轮", "按计划继续", "继续跑第二轮吧", "没问题，继续吧",
                     "批准继续，非缓存预算扩展至 5,300,000（+1.8M），启动 Cycle 2",
                     "Please continue.", "Go ahead", "Proceed with cycle 2"):
            with self.subTest(text=text):
                self.member_reply(text)
                decision = self.db()["comments"][-1]["id"]
                result = self.run_helper(*cmd, "human-steer", "--human-comment-id", decision, "--dry-run")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["metadata"]["cycle"], 2)
        before = self.db()["writes"]
        self.member_reply("继续吧")
        relock = self.run_helper(*cmd, "human-steer", "--verify-human",
                                 "--redline-path", "test.py", "--repo", str(self.folder))
        self.assertNotEqual(relock.returncode, 0)
        self.assertIn("redline update", relock.stderr)
        self.assertEqual(self.db()["writes"], before)
        result = self.run_helper(*cmd, "human-steer", "--verify-human")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_human_steer_requires_explicit_current_decision_and_respects_later_pause(self):
        def transition(name, *extra):
            return self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", name, *extra)

        self.assertEqual(transition("init", "--autonomy-mode", "auto").returncode, 0)
        self.member_reply("Approve & continue")
        self.assertEqual(transition("key-node").returncode, 0)
        before = self.db()["writes"]
        self.assertNotEqual(transition("init", "--autonomy-mode", "auto").returncode, 0)
        self.assertNotEqual(transition("human-steer", "--verify-human").returncode, 0)
        self.member_reply("Approve & continue")
        self.member_reply("请先解释为什么，暂时不要继续。")
        for flags in ((), ("--verify-human",), ("--human-comment-id", "member-2"),
                      ("--human-comment-id", "member-3"), ("--verify-human", "--dry-run")):
            with self.subTest(flags=flags):
                self.assertNotEqual(transition("human-steer", *flags).returncode, 0)
        for text in ("Pause / stop", "Approve & continue?", "Do not approve & continue",
                     "Approve & continue\nActually wait.", "批准继续？", "先别继续", "继续吗",
                     "继续吧，先别执行", "继续讨论", "继续等待", "他说“继续吧”", "如果通过就继续",
                     "继续吧，先等我的确认", "继续吧，算了", "继续吧。撤回", "继续吧，批准发版",
                     "Continue, but wait for approval", "Go ahead?", "Continue if it passes", "Continue, later"):
            self.member_reply(text)
            self.assertNotEqual(transition("human-steer", "--verify-human").returncode, 0, text)
        self.member_reply("Approve & continue")
        self.seed_db(lambda d: d["comments"][-1].update(created_at=d["comments"][-2]["created_at"]))
        self.assertNotEqual(transition("human-steer", "--verify-human").returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        self.member_reply("批准继续下一轮。")
        self.assertNotEqual(transition("human-steer").returncode, 0)
        resumed = transition("human-steer", "--verify-human")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["cycle"], 1)

    def test_human_steer_respects_pause_in_resolved_thread(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "observe").returncode, 0)
        self.assertEqual(self.run_helper(*cmd, "key-node").returncode, 0)
        self.member_reply("Approve & continue")
        self.member_reply("Pause / stop")

        def resolve(data):
            root, pause = data["comments"]
            pause["parent_id"] = root["id"]
            root["resolved_at"] = "2026-12-05T04:00:03Z"

        self.seed_db(resolve)
        before = self.db()["writes"]
        self.assertNotEqual(self.run_helper(*cmd, "human-steer", "--verify-human").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

    def test_personal_project_owner_can_steer_once_from_an_external_client(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "observe").returncode, 0)
        self.assertEqual(self.run_helper(*cmd, "cycle-pass", "--cycle", "1", "--landed-sha", "abc1234").returncode, 0)
        self.member_reply("继续吧")
        def personal(db):
            db["project"] = {"id": "proj-1", "workspace_id": "workspace-1", "visibility": "workspace"}
            db["workspace_members"] = [{"workspace_id": "workspace-1", "user_id": "user-1", "role": "owner"}]
            db["comments"][-1]["actor_source"] = "mcp"
        self.seed_db(personal)
        steer = (*cmd, "human-steer", "--human-comment-id", "member-1")
        before = self.db()["writes"]
        self.assertNotEqual(self.run_helper(*steer).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        result = self.run_helper(*steer, "--personal-project", "proj-1")
        self.assertEqual(result.returncode, 0, result.stderr)
        meta = json.loads(result.stdout)["metadata"]
        self.assertEqual(meta["cycle"], 2)
        self.assertEqual(meta["last_human_steer_comment_id"], "member-1")
        self.assertEqual(meta["last_steer_via"], "personal-project")
        self.assertEqual(self.run_helper(*cmd, "key-node").returncode, 0)
        before = self.db()["writes"]
        self.assertNotEqual(self.run_helper(*steer, "--personal-project", "proj-1").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

    def test_personal_steering_checks_live_membership_project_and_latest_source(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "auto").returncode, 0)
        self.assertEqual(self.run_helper(*cmd, "key-node").returncode, 0)
        self.member_reply("继续吧")
        steer = (*cmd, "human-steer", "--verify-human", "--personal-project")
        owner = {"workspace_id": "workspace-1", "user_id": "user-1", "role": "owner"}
        project = {"id": "proj-1", "workspace_id": "workspace-1"}
        before = self.db()["writes"]
        for members, info, fields, project_id in (
            ([], project, {}, "proj-1"),
            ([owner, dict(owner, user_id="other")], project, {}, "proj-1"),
            ([dict(owner, role="member")], project, {}, "proj-1"),
            ([dict(owner, workspace_id="other")], project, {}, "proj-1"),
            ([owner], project, {}, "proj-2"),
            ([owner], dict(project, workspace_id="other"), {}, "proj-1"),
            ([owner], dict(project, archived_at="2026-12-01"), {}, "proj-1"),
            ([owner], project, {"author_id": "other"}, "proj-1"),
            ([owner], project, {"actor_source": "task_token"}, "proj-1"),
            ([owner], project, {"source_task_id": "agent-task"}, "proj-1"),
        ):
            def seed(db):
                db.update(workspace_members=members, project=info)
                db["comments"][-1].update({"author_id": "user-1", "actor_source": "mcp", "source_task_id": None}, **fields)
            self.seed_db(seed)
            self.assertNotEqual(self.run_helper(*steer, project_id).returncode, 0, (members, info, fields))
        self.member_reply("按计划继续")
        # A CLI member comment can lack an actor_source field.
        preview = self.run_helper(*steer, "proj-1", "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.member_reply("先等等")
        self.assertNotEqual(self.run_helper(*steer, "proj-1").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

    def test_personal_steering_cannot_expand_authority_or_change_redlines(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "observe").returncode, 0)
        self.assertEqual(self.run_helper(*cmd, "key-node").returncode, 0)
        self.member_reply("继续吧")
        self.seed_db(lambda db: db.update(
            project={"id": "proj-1", "workspace_id": "workspace-1"},
            workspace_members=[{"workspace_id": "workspace-1", "user_id": "user-1", "role": "owner"}]))
        before = self.db()["writes"]
        steer = (*cmd, "human-steer", "--verify-human", "--personal-project", "proj-1")
        for flags in (("--autonomy-mode", "auto"), ("--target-branch", "dev/other"),
                      ("--set", "auto_cycle_limit=7"), ("--set", "last_steer_via=member")):
            self.assertNotEqual(self.run_helper(*steer, *flags).returncode, 0, flags)
        self.member_reply("批准更新红线并继续")
        (self.folder / "gate").write_text("original")
        self.assertNotEqual(self.run_helper(*steer, "--repo", str(self.folder), "--redline-path", "gate").returncode, 0)
        self.assertNotEqual(self.run_helper(*cmd, "finish", "--personal-project", "proj-1").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

    def test_human_steer_does_not_accept_mcp_or_fall_back_to_older_approval(self):
        cmd = ("state-set", "--issue", "MUL-1", "--rsi-transition")
        self.assertEqual(self.run_helper(*cmd, "init", "--autonomy-mode", "observe").returncode, 0)
        self.assertEqual(self.run_helper(*cmd, "key-node").returncode, 0)
        self.member_reply("批准继续")
        self.member_reply("批准继续")
        self.seed_db(lambda data: data["comments"][-1].update(actor_source="mcp"))
        before = self.db()["writes"]
        for flags in (("--verify-human",), ("--human-comment-id", "member-2"), ("--human-comment-id", "member-1")):
            with self.subTest(flags=flags):
                self.assertNotEqual(self.run_helper(*cmd, "human-steer", *flags).returncode, 0)
        self.assertEqual(self.db()["writes"], before)
        self.member_reply("批准继续")
        resumed = self.run_helper(*cmd, "human-steer", "--verify-human")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["last_human_steer_comment_id"], "member-3")

    def test_human_steer_member_comment_verification_and_replay_protection(self):
        init = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "init", "--autonomy-mode", "observe")
        self.assertEqual(init.returncode, 0, init.stderr)
        cp1 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "cycle-pass",
                              "--cycle", "1", "--landed-sha", "abc1234")
        self.assertEqual(cp1.returncode, 0, cp1.stderr)

        # --verify-human / --human-comment-id rejected outside human-steer.
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "key-node", "--verify-human").returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--set", "phase=dev", "--human-comment-id", "c-1").returncode,
            0,
        )

        # Seed only an agent comment -> --verify-human and --human-comment-id must reject!
        self.seed_db(
            lambda data: data.update(
                {
                    "comments": [
                        {
                            "id": "c-agent-1",
                            "author_type": "agent",
                            "author_id": "lead-agent",
                            "created_at": "2026-12-05T01:00:00Z",
                            "content": "Approve & continue",
                        }
                    ]
                }
            )
        )
        writes_before = self.db()["writes"]
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--verify-human").returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper(
                "state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--human-comment-id", "c-agent-1"
            ).returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper(
                "state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--human-comment-id", "c-missing"
            ).returncode,
            0,
        )
        self.assertEqual(self.db()["writes"], writes_before)

        # Add two member comments (c-human-old, c-human-1); consume c-human-1 explicitly.
        self.seed_db(
            lambda data: data["comments"].extend(
                [
                    {
                        "id": "c-human-old",
                        "author_type": "member",
                        "author_id": "user-1",
                        "created_at": "2026-12-05T01:01:00Z",
                        "content": "Initial note",
                    },
                    {
                        "id": "c-human-1",
                        "author_type": "member",
                        "author_id": "user-1",
                        "created_at": "2026-12-05T01:05:00Z",
                        "content": "Approve & continue",
                    },
                ]
            )
        )
        ok1 = self.run_helper(
            "state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--human-comment-id", "c-human-1"
        )
        self.assertEqual(ok1.returncode, 0, ok1.stderr)
        ok1_json = json.loads(ok1.stdout)
        self.assertEqual(ok1_json["metadata"]["last_human_steer_comment_id"], "c-human-1")
        self.assertEqual(ok1_json["metadata"]["cycle"], 2)

        # Replay of c-human-1, older c-human-old, or --verify-human without a newer member comment must all fail!
        writes_after_ok1 = self.db()["writes"]
        self.assertNotEqual(
            self.run_helper(
                "state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--human-comment-id", "c-human-1"
            ).returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper(
                "state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--human-comment-id", "c-human-old"
            ).returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--verify-human").returncode,
            0,
        )
        self.assertEqual(self.db()["writes"], writes_after_ok1)

        # Complete Cycle 2, add a newer member comment c-human-2, and verify --verify-human picks it up!
        self.assertEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "cycle-pass",
                            "--cycle", "2", "--landed-sha", "def5678").returncode,
            0,
        )
        self.seed_db(
            lambda data: data["comments"].append(
                {
                    "id": "c-human-2",
                    "author_type": "member",
                    "author_id": "user-1",
                    "created_at": "2026-12-05T02:00:00Z",
                    "content": "Steer & continue",
                }
            )
        )
        ok2 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--verify-human")
        self.assertEqual(ok2.returncode, 0, ok2.stderr)
        ok2_json = json.loads(ok2.stdout)
        self.assertEqual(ok2_json["metadata"]["last_human_steer_comment_id"], "c-human-2")
        self.assertEqual(ok2_json["metadata"]["cycle"], 3)

    def test_sync_dag_rejects_cycles_invalid_stages_statuses_and_duplicates(self):
        bad_specs = [
            # 3-node cycle
            [
                {"key": "wp-1", "title": "A", "blocked_by": ["wp-3"]},
                {"key": "wp-2", "title": "B", "blocked_by": ["wp-1"]},
                {"key": "wp-3", "title": "C", "blocked_by": ["wp-2"]},
            ],
            # Self cycle
            [{"key": "wp-1", "title": "Self", "blocked_by": ["wp-1"]}],
            # Unknown symbolic blocker
            [{"key": "wp-1", "title": "Missing", "blocked_by": ["wp-ghost"]}],
            # Duplicate key
            [{"key": "wp-1", "title": "One"}, {"key": "wp-1", "title": "Two"}],
            # Duplicate title
            [{"key": "wp-1", "title": "Same"}, {"key": "wp-2", "title": "same"}],
            # Invalid stage < 1 or bool
            [{"key": "wp-1", "title": "Zero stage", "stage": 0}],
            [{"key": "wp-1", "title": "Bool stage", "stage": True}],
            # Invalid status
            [{"key": "wp-1", "title": "In progress", "status": "in_progress"}],
            # Stage deadlock (stage 1 blocked by stage 2)
            [
                {"key": "wp-1", "title": "Early", "stage": 1, "blocked_by": ["wp-2"]},
                {"key": "wp-2", "title": "Late", "stage": 2},
            ],
        ]
        for idx, spec_obj in enumerate(bad_specs):
            with self.subTest(case=idx):
                spec_file = self.folder / f"bad_{idx}.json"
                spec_file.write_text(json.dumps({"packages": spec_obj}), encoding="utf-8")
                res = self.run_helper("sync-dag", "--parent", "MUL-1", "--spec", str(spec_file), "--apply")
                self.assertNotEqual(res.returncode, 0)
                if self.db_path.exists():
                    self.assertEqual(self.db()["writes"], 0)

    def test_sync_dag_unknown_fields_reject_the_whole_spec_before_writes(self):
        packages = [
            {"key": "a", "title": "Contract", "assignee_id": "agent-sys", "status": "todo"},
            {"key": "b", "title": "Build", "status": "todo", "assignee_id": "agent-dev"},
        ]
        path = self.folder / "dag.json"
        for spec, field, location in (
            ({"packages": [packages[0], dict(packages[1], blockedBy=["a"])]}, "blockedBy", "'b'"),
            ({"packages": packages, "projectId": "other"}, "projectId", "top-level"),
        ):
            path.write_text(json.dumps(spec), encoding="utf-8")
            for mode in ("--dry-run", "--apply"):
                with self.subTest(field=field, mode=mode):
                    result = self.run_helper("sync-dag", "--parent", "MUL-1", "--spec", str(path), mode)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(field, result.stderr)
                    self.assertIn(location, result.stderr)
                    if self.db_path.exists():
                        self.assertEqual(self.db()["writes"], 0)

    def test_sync_dag_preserves_custom_status_without_restarting(self):
        path = self.folder / "dag.json"
        pkg = {"key": "b", "title": "Build", "status": "backlog", "assignee_id": "agent-dev"}
        path.write_text(json.dumps([pkg]), encoding="utf-8")
        args = ("sync-dag", "--parent", "MUL-1", "--spec", str(path))
        created = self.run_helper(*args, "--apply")
        self.assertEqual(created.returncode, 0, created.stderr)
        child = json.loads(created.stdout)["actions"][0]["issue_id"]
        self.seed_db(lambda data: data["issues"][child].update(status="verified"))
        before = self.db()
        for requested in ("todo", "backlog"):
            pkg["status"] = requested
            path.write_text(json.dumps([pkg]), encoding="utf-8")
            for mode in ("--dry-run", "--apply"):
                with self.subTest(requested=requested, mode=mode):
                    result = self.run_helper(*args, mode)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    action = json.loads(result.stdout)["actions"][0]
                    self.assertEqual((action["action"], action["status"]), ("noop", "verified"))
                    state = self.db()
                    self.assertEqual(state["issues"][child]["status"], "verified")
                    self.assertEqual(state["writes"], before["writes"])
                    self.assertEqual(state["auto_started_runs"], 0)

    def test_sync_dag_dry_run_idempotent_apply_no_start_parking_and_blocker_updates(self):
        spec_path = self.folder / "dag.json"
        initial_spec = {
            "packages": [
                {
                    "key": "wp-1",
                    "title": "[WP-1] Core domain contract",
                    "description": "Define schema and invariants.",
                    "stage": 1,
                    "status": "todo",
                    "assignee_id": "agent-sys",
                    "priority": "high",
                },
                {
                    "key": "wp-2",
                    "title": "[WP-2] Implement slice",
                    "description": "Build verified increment.",
                    "stage": 2,
                    "status": "todo",
                    "blocked_by": ["wp-1"],
                    "assignee": "Software Engineer",
                },
                {
                    "key": "wp-3",
                    "title": "[WP-3] Human release gate",
                    "description": "Awaits milestone sign-off.",
                    "stage": 3,
                    "status": "backlog",
                    "blocked_by": ["wp-2"],
                    "assignee_id": "agent-verifier",
                },
            ]
        }
        spec_path.write_text(json.dumps(initial_spec), encoding="utf-8")

        # Default mode is --dry-run (zero writes).
        preview = self.run_helper("sync-dag", "--parent", "MUL-1", "--spec", str(spec_path))
        self.assertEqual(preview.returncode, 0, preview.stderr)
        preview_json = json.loads(preview.stdout)
        self.assertTrue(preview_json["dry_run"])
        self.assertEqual([a["action"] for a in preview_json["actions"]], ["create", "create", "create"])
        self.assertEqual(self.db()["writes"], 0)

        # --apply creates all 3 children, wires symbolic blocked_by UUIDs with --no-start, and parks wp-3 in backlog without starting a run.
        applied = self.run_helper("sync-dag", "--parent", "MUL-1", "--spec", str(spec_path), "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        applied_json = json.loads(applied.stdout)
        self.assertFalse(applied_json["dry_run"])
        by_key = {a["key"]: a for a in applied_json["actions"]}
        self.assertEqual([a["action"] for a in applied_json["actions"]], ["created", "created", "created"])
        self.assertEqual(by_key["wp-2"]["blocked_by"], [by_key["wp-1"]["issue_id"]])
        self.assertEqual(by_key["wp-3"]["blocked_by"], [by_key["wp-2"]["issue_id"]])
        self.assertEqual(by_key["wp-3"]["status"], "backlog")

        state1 = self.db()
        # Only wp-1 (unblocked todo) starts; wp-2 has a blocker wired BEFORE status=todo, and wp-3 is backlog with --no-start!
        self.assertEqual(state1["auto_started_runs"], 1)
        assign_calls = [c for c in state1["calls"] if c[:2] == ["issue", "assign"]]
        self.assertTrue(all("--no-start" in c for c in assign_calls))
        blocker_updates = [c for c in state1["calls"] if c[:2] == ["issue", "update"] and "--blocked-by" in c]
        self.assertEqual(len(blocker_updates), 2)
        self.assertTrue(all("--no-start" in c for c in blocker_updates))

        # Second --apply with identical spec makes ZERO additional writes!
        writes_after_first = state1["writes"]
        repeat = self.run_helper("sync-dag", "--parent", "MUL-1", "--spec", str(spec_path), "--apply")
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        repeat_json = json.loads(repeat.stdout)
        self.assertEqual([a["action"] for a in repeat_json["actions"]], ["noop", "noop", "noop"])
        self.assertEqual(self.db()["writes"], writes_after_first)

        # Advance wp-1 to in_review on the server and modify spec (rewire wp-3 directly to wp-1, promote wp-3 to todo).
        def progress_wp1(data):
            data["issues"][by_key["wp-1"]["issue_id"]]["status"] = "in_review"

        self.seed_db(progress_wp1)
        updated_spec = json.loads(json.dumps(initial_spec))
        updated_spec["packages"][2]["blocked_by"] = ["wp-1"]
        updated_spec["packages"][2]["status"] = "todo"
        updated_spec["packages"][2]["description"] = "Gate approved; run verification."
        spec_path.write_text(json.dumps(updated_spec), encoding="utf-8")

        reconciled = self.run_helper("sync-dag", "--parent", "MUL-1", "--spec", str(spec_path), "--apply")
        self.assertEqual(reconciled.returncode, 0, reconciled.stderr)
        rec_by_key = {a["key"]: a for a in json.loads(reconciled.stdout)["actions"]}
        self.assertEqual(rec_by_key["wp-1"]["action"], "noop")
        self.assertEqual(rec_by_key["wp-1"]["status"], "in_review")  # Progressed status preserved!
        self.assertEqual(rec_by_key["wp-2"]["action"], "noop")
        self.assertEqual(rec_by_key["wp-3"]["action"], "updated")
        self.assertEqual(rec_by_key["wp-3"]["issue_id"], by_key["wp-3"]["issue_id"])  # Same UUID updated in place!
        self.assertEqual(rec_by_key["wp-3"]["blocked_by"], [by_key["wp-1"]["issue_id"]])
        self.assertEqual(rec_by_key["wp-3"]["status"], "todo")

    def test_preflight_children_no_git_and_callback_triage_states(self):
        # Register callback index metadata keys with strict type safety.
        meta_res = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--set",
            "dispatch_comment_id=0123e45",
            "--set",
            "expected_returns=2",
        )
        self.assertEqual(meta_res.returncode, 0, meta_res.stderr)
        meta_out = json.loads(meta_res.stdout)["metadata"]
        self.assertEqual(meta_out["dispatch_comment_id"], "0123e45")
        self.assertEqual(meta_out["expected_returns"], 2)

        def seed_children_and_one_return(data):
            data["issues"]["00000000-0000-0000-0000-000000000002"] = {
                "id": "00000000-0000-0000-0000-000000000002",
                "identifier": "MUL-2",
                "workspace_id": "workspace-1",
                "title": "Candidate Child",
                "description": "Unassigned candidate.",
                "description_revision": 1,
                "status": "backlog",
                "priority": "medium",
                "assignee_type": None,
                "assignee_id": None,
                "parent_issue_id": "00000000-0000-0000-0000-000000000001",
                "project_id": "proj-1",
                "stage": None,
                "metadata": {},
                "blocked_by": [],
            }
            data["issue_runs"] = [
                {"id": "run-lead-1", "agent_id": "agent-lead", "is_leader_task": True, "status": "completed"},
                {"id": "run-w1", "agent_id": "agent-scout", "is_leader_task": False, "status": "completed"},
                {"id": "run-w2", "agent_id": "agent-analyst", "is_leader_task": False, "status": "completed"},
            ]
            data["comments"] = [
                {
                    "id": "0123e45",
                    "parent_id": None,
                    "source_task_id": "run-lead-1",
                    "author_type": "agent",
                    "created_at": "2026-12-01T10:00:00Z",
                    "content": "Dispatch @Scout and @Analyst",
                },
                {
                    "id": "ret-1",
                    "parent_id": "0123e45",
                    "source_task_id": "run-w1",
                    "author_type": "agent",
                    "created_at": "2026-12-01T10:01:00Z",
                    "content": "Conclusion: K01-K02 accepted.\nUNIQUE_PROSE_SHOULD_NOT_LEAK\nBLOCKER: none",
                },
            ]

        self.seed_db(seed_children_and_one_return)

        # 1/2 returns with BLOCKER: none -> no_action_wait, children summarized, git skipped, no prose leak.
        r1 = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertNotIn("UNIQUE_PROSE_SHOULD_NOT_LEAK", r1.stdout)
        p1 = json.loads(r1.stdout)
        self.assertIsNone(p1["git"])
        self.assertEqual(p1["children"]["total"], 1)
        self.assertEqual(p1["children"]["by_status"], {"backlog": 1})
        self.assertEqual(p1["children"]["items"][0]["identifier"], "MUL-2")
        self.assertEqual(p1["triage"]["received_returns"], 1)
        self.assertEqual(p1["triage"]["missing_returns"], 1)
        self.assertFalse(p1["triage"]["has_stop_signal"])
        self.assertEqual(p1["triage"]["recommended_action"], "no_action_wait")

        # 1/2 returns with active BLOCKER: -> stop_loss_now.
        def add_blocker_signal(data):
            data["comments"][1]["content"] = "Conclusion: premise disproved.\nBLOCKER: training replay source invalidated receipt"

        self.seed_db(add_blocker_signal)
        r_stop = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
        self.assertEqual(r_stop.returncode, 0, r_stop.stderr)
        p_stop = json.loads(r_stop.stdout)
        self.assertTrue(p_stop["triage"]["has_stop_signal"])
        self.assertEqual(p_stop["triage"]["recommended_action"], "stop_loss_now")

        # 2/2 returns without blocker -> adjudicate_now.
        def add_second_return(data):
            data["comments"][1]["content"] = "Conclusion: K01-K02 ok.\nBLOCKER: none"
            data["comments"].append(
                {
                    "id": "ret-2",
                    "parent_id": "0123e45",
                    "source_task_id": "run-w2",
                    "author_type": "agent",
                    "created_at": "2026-12-01T10:01:20Z",
                    "content": "Conclusion: K01-K05 WMS accepted.\nBLOCKER: none",
                }
            )

        self.seed_db(add_second_return)
        r2 = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        p2 = json.loads(r2.stdout)
        self.assertEqual(p2["triage"]["received_returns"], 2)
        self.assertEqual(p2["triage"]["distinct_worker_agents"], 2)
        self.assertEqual(p2["triage"]["missing_returns"], 0)
        self.assertEqual(p2["triage"]["recommended_action"], "adjudicate_now")

        # Mark last_processed_comment_id=ret-2 -> duplicate wakeup yields already_processed.
        mark = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--set",
            "last_processed_comment_id=ret-2",
            "--set",
            "last_verdict_comment_id=verdict-99",
        )
        self.assertEqual(mark.returncode, 0, mark.stderr)
        r3 = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
        self.assertEqual(r3.returncode, 0, r3.stderr)
        p3 = json.loads(r3.stdout)
        self.assertEqual(p3["triage"]["unprocessed_returns"], [])
        self.assertEqual(p3["triage"]["last_verdict_comment_id"], "verdict-99")
        self.assertEqual(p3["triage"]["recommended_action"], "already_processed")
        self.seed_db(lambda data: next(iter(data["issues"].values()))["metadata"].update(advisor_severity="blocker"))
        interrupted = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
        self.assertEqual(interrupted.returncode, 0, interrupted.stderr)
        self.assertEqual(json.loads(interrupted.stdout)["triage"]["recommended_action"], "stop_loss_now")

    def test_triage_surfaces_new_input_and_reconsiders_only_the_changed_return(self):
        def seed(data):
            next(iter(data["issues"].values()))["metadata"] = {"dispatch_comment_id": "d"}
            data["comments"] = [
                {"id": "old", "author_type": "member", "content": "old request"},
                {"id": "d", "author_type": "agent", "author_id": "lead",
                 "content": "[@A](mention://agent/a) [@B](mention://agent/b)"},
            ]
        self.seed_db(seed)

        def reply(author, body, thread="d"):
            self.seed_db(lambda db: db["comments"].append({
                "id": str(len(db["comments"])), "parent_id": thread, "author_id": author,
                "author_type": "member" if author == "person" else "agent",
                "created_at": f"2026-12-05T04:00:{len(db['comments']):02d}Z", "content": body,
            }))

        def check(action, count, review_ids):
            result = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
            self.assertEqual(result.returncode, 0, result.stderr)
            triage = json.loads(result.stdout)["triage"]
            self.assertEqual(triage["recommended_action"], action)
            self.assertEqual(triage["received_returns"], count)
            self.assertEqual(triage["review_comment_ids"], review_ids)
            self.assertNotIn("PRIVATE", result.stdout)

        reply("a", "PASS\nBLOCKER: none")
        reply("b", "PASS\nBLOCKER: none")
        reply("a", "PRIVATE correction in free text")
        check("reassess_now", 1, ["4"])
        reply("a", "New comparison\nBLOCKER: none")
        check("adjudicate_now", 2, [])
        reply("person", "PRIVATE update outside this thread", None)
        check("reassess_now", 2, ["6"])
        self.seed_db(lambda db: next(iter(db["issues"].values()))["metadata"].update(last_processed_comment_id="6"))
        check("already_processed", 2, [])
        reply("person", "PRIVATE question in the dispatch")
        check("reassess_now", 2, ["7"])
        reply("b", "BLOCKER: independent check no longer holds")
        check("stop_loss_now", 1, ["7"])

    def test_triage_resurfaces_current_advice_after_worker_returns_were_processed(self):
        def seed(data):
            meta = next(iter(data["issues"].values()))["metadata"]
            meta.update(dispatch_comment_id="d", last_processed_comment_id="r")
            data["comments"] = [
                {"id": "d", "author_type": "agent", "author_id": "lead", "content": "[@A](mention://agent/a)"},
                {"id": "r", "parent_id": "d", "author_type": "agent", "author_id": "a", "content": "BLOCKER: none"},
            ]
        self.seed_db(seed)
        for severity, cursor, expected in (("concern", "d", "reassess_now"), ("nit", "r", "reassess_now"),
                                           ("consumed", "d", "already_processed"), ("concern", "old", "already_processed"),
                                           ("blocker", "d", "stop_loss_now")):
            self.seed_db(lambda db: next(iter(db["issues"].values()))["metadata"].update(
                advisor_severity=severity, advisor_last_comment_id=cursor))
            result = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
            self.assertEqual(result.returncode, 0, result.stderr)
            triage = json.loads(result.stdout)["triage"]
            self.assertEqual(triage["recommended_action"], expected, (severity, cursor))
            self.assertEqual(triage["received_returns"], 1)
            self.assertEqual(triage["has_stop_signal"], severity == "blocker")

    def test_triage_counts_returns_in_resolved_dispatch_thread(self):
        def seed(data):
            next(iter(data["issues"].values()))["metadata"] = {"dispatch_comment_id": "d"}
            data["comments"] = [
                {"id": "d", "author_type": "agent", "author_id": "lead", "resolved_at": "2026-12-05T04:00:03Z",
                 "content": "[@A](mention://agent/a) [@B](mention://agent/b)"},
                {"id": "1", "parent_id": "d", "author_type": "agent", "author_id": "a", "content": "BLOCKER: none"},
                {"id": "2", "parent_id": "d", "author_type": "agent", "author_id": "b", "content": "BLOCKER: none"},
            ]

        self.seed_db(seed)
        result = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
        self.assertEqual(result.returncode, 0, result.stderr)
        triage = json.loads(result.stdout)["triage"]
        self.assertEqual(triage["received_returns"], 2)
        self.assertEqual(triage["recommended_action"], "adjudicate_now")

    def test_triage_counts_final_worker_returns_once_and_preserves_advisor_stops(self):
        def seed(data):
            next(iter(data["issues"].values()))["metadata"] = {"dispatch_comment_id": "d", "expected_returns": 2}
            data["comments"] = [
                {"id": "d", "author_type": "agent", "author_id": "lead",
                 "content": "[@Reviewer](mention://agent/reviewer) [@Analyst](mention://agent/analyst) [@Advisor](mention://agent/shadow)"}
            ]

        self.seed_db(seed)

        def reply(author, text, action, count):
            self.seed_db(lambda data: data["comments"].append({
                "id": str(len(data["comments"])), "parent_id": "d", "author_id": author,
                "author_type": "agent", "content": text,
            }))
            result = self.run_helper("preflight", "--issue", "MUL-1", "--no-git", "--triage")
            self.assertEqual(result.returncode, 0, result.stderr)
            triage = json.loads(result.stdout)["triage"]
            self.assertEqual(triage["recommended_action"], action)
            self.assertEqual(triage["received_returns"], count)
            self.assertEqual(triage["missing_returns"], 2 - count)

        reply("reviewer", "Part 1/2, more to follow", "no_action_wait", 0)
        reply("reviewer", "BLOCKER: none\nMore to follow", "no_action_wait", 0)
        reply("reviewer", "Part 2/2, complete\nBLOCKER: none", "no_action_wait", 1)
        reply("reviewer", "Corrected citation\nBLOCKER: none", "no_action_wait", 1)
        reply("shadow", "done", "no_action_wait", 1)
        reply("shadow", "Advisor: none · metadata updated", "no_action_wait", 1)
        reply("other", "Unassigned follow-up\nBLOCKER: none", "no_action_wait", 1)
        reply("analyst", "Comparison complete\nBLOCKER: none", "adjudicate_now", 2)
        reply("shadow", "Advisory: blocker\nBLOCKER: invalid premise", "stop_loss_now", 2)

    def test_transient_read_retries_while_write_fails_closed_without_retry(self):
        ok_read = self.run_helper(
            "state-get",
            "--issue",
            "MUL-1",
            FAIL_READ_CMD="issue metadata list",
            FAIL_READ_TIMES="2",
        )
        self.assertEqual(ok_read.returncode, 0, ok_read.stderr)
        self.assertEqual(self.db()["read_failures"]["issue metadata list"], 2)

        fail_write = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--set",
            "phase=review",
            FAIL_WRITE_AT="1",
        )
        self.assertNotEqual(fail_write.returncode, 0)
        self.assertEqual(self.db()["writes"], 1)

    def test_redline_fingerprint_lock_check_preflight_and_state_machine_gating(self):
        repo = self.folder / "rsi_repo"
        (repo / "eval").mkdir(parents=True)
        (repo / "empty_dir").mkdir()
        redline_test = repo / "test_redlines.py"
        eval_bench = repo / "eval" / "bench.py"
        redline_test.write_text("assert True\n", encoding="utf-8")
        eval_bench.write_text("THRESHOLD = 0.95\n", encoding="utf-8")

        outside = self.folder / "outside.py"
        outside.write_text("secret\n", encoding="utf-8")
        sym_file = repo / "sym_redline.py"
        sym_file.symlink_to(outside)

        # Unconfigured issue: check-redlines succeeds with configured=false, fails with --require-configured.
        unconf = self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo))
        self.assertEqual(unconf.returncode, 0, unconf.stderr)
        self.assertIs(json.loads(unconf.stdout)["configured"], False)
        self.assertNotEqual(
            self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo), "--require-configured").returncode,
            0,
        )

        # Invalid redline paths (traversal, absolute, root '.', missing, empty dir, symlink) fail closed with 0 writes.
        writes_before = self.db()["writes"]
        for bad_path in ("../outside.py", "/etc/hosts", ".", "missing.py", "empty_dir", "sym_redline.py"):
            bad = self.run_helper(
                "state-set",
                "--issue",
                "MUL-1",
                "--rsi-transition",
                "init",
                "--autonomy-mode",
                "auto",
                "--target-branch",
                "rsi/redline-test",
                "--redline-path",
                bad_path,
                "--repo",
                str(repo),
            )
            self.assertNotEqual(bad.returncode, 0, bad_path)
        self.assertEqual(self.db()["writes"], writes_before)

        # Lock file + directory redlines on init.
        locked = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "init",
            "--autonomy-mode",
            "auto",
            "--target-branch",
            "rsi/redline-test",
            "--redline-path",
            "test_redlines.py",
            "--redline-path",
            "eval",
            "--repo",
            str(repo),
        )
        self.assertEqual(locked.returncode, 0, locked.stderr)
        locked_meta = json.loads(locked.stdout)["metadata"]
        self.assertEqual(json.loads(locked_meta["redline_paths"]), ["eval", "test_redlines.py"])
        orig_digest = locked_meta["redline_digest"]
        self.assertRegex(orig_digest, r"^[0-9a-f]{64}$")

        # __pycache__/*.pyc inside a locked directory must not trigger false-positive violations.
        pycache = repo / "eval" / "__pycache__"
        pycache.mkdir()
        (pycache / "bench.cpython-312.pyc").write_bytes(b"\x00\x01")
        chk_ok = self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo), "--require-configured")
        self.assertEqual(chk_ok.returncode, 0, chk_ok.stderr)
        chk_payload = json.loads(chk_ok.stdout)
        self.assertIs(chk_payload["intact"], True)
        self.assertEqual(chk_payload["file_count"], 2)
        self.assertEqual(chk_payload["actual_digest"], orig_digest)

        # preflight reports redlines.intact=True with --repo and skipped=True with --no-git.
        pf_ok = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--repo", str(repo)).stdout)
        self.assertIs(pf_ok["redlines"]["configured"], True)
        self.assertIs(pf_ok["redlines"]["intact"], True)
        pf_nogit = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--no-git").stdout)
        self.assertIs(pf_nogit["redlines"]["configured"], True)
        self.assertIs(pf_nogit["redlines"]["skipped"], True)

        # Guarded keys and re-locking via init or unverified human-steer must fail closed with 0 writes.
        writes_locked = self.db()["writes"]
        for illegal in (
            ("state-set", "--issue", "MUL-1", "--set", f"redline_digest={'0' * 64}"),
            ("state-set", "--issue", "MUL-1", "--set", 'redline_paths=["test_redlines.py"]'),
            ("state-set", "--issue", "MUL-1", "--rsi-transition", "init", "--redline-path", "test_redlines.py", "--repo", str(repo)),
            ("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--redline-path", "test_redlines.py", "--repo", str(repo)),
            ("state-set", "--issue", "MUL-1", "--rsi-transition", "cycle-pass", "--redline-path", "test_redlines.py", "--repo", str(repo)),
        ):
            self.assertNotEqual(self.run_helper(*illegal).returncode, 0, illegal)
        # cycle-pass and chain-auto WITHOUT --repo must also fail closed when redlines are locked!
        self.assertNotEqual(self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto", "--cycle", "1", "--landed-sha", "abc1234").returncode, 0)
        self.assertNotEqual(self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "cycle-pass", "--cycle", "1", "--landed-sha", "abc1234").returncode, 0)
        self.assertEqual(self.db()["writes"], writes_locked)

        # Tamper 1 byte in test_redlines.py -> check-redlines fails, preflight flags intact=False, chain-auto/cycle-pass fail with 0 writes!
        redline_test.write_text("assert True # weakened\n", encoding="utf-8")
        self.assertNotEqual(self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo)).returncode, 0)
        pf_bad = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--repo", str(repo)).stdout)
        self.assertIs(pf_bad["redlines"]["intact"], False)
        self.assertTrue(pf_bad["redlines"]["error"])
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto", "--cycle", "1", "--landed-sha", "abc1234", "--repo", str(repo)).returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "cycle-pass", "--cycle", "1", "--landed-sha", "abc1234", "--repo", str(repo)).returncode,
            0,
        )
        self.assertEqual(self.db()["writes"], writes_locked)

        # Extra file added in locked dir or symlink replacement also fails check-redlines.
        redline_test.write_text("assert True\n", encoding="utf-8")
        extra_eval = repo / "eval" / "override.py"
        extra_eval.write_text("THRESHOLD = 0.0\n", encoding="utf-8")
        self.assertNotEqual(self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo)).returncode, 0)
        extra_eval.unlink()

        redline_test.unlink()
        redline_test.symlink_to(outside)
        self.assertNotEqual(self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo)).returncode, 0)
        redline_test.unlink()
        redline_test.write_text("assert True\n", encoding="utf-8")

        # Restored redlines -> chain-auto with --repo succeeds!
        chained = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto", "--cycle", "1", "--landed-sha", "abc1234", "--repo", str(repo))
        self.assertEqual(chained.returncode, 0, chained.stderr)
        self.assertEqual(json.loads(chained.stdout)["metadata"]["cycle"], 2)

        # Legitimate human-authorized redline update via human-steer + --human-comment-id updates digest cleanly.
        paused = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "key-node")
        self.assertEqual(paused.returncode, 0, paused.stderr)
        redline_test.write_text("assert True\nassert 1 + 1 == 2\n", encoding="utf-8")
        self.seed_db(
            lambda data: data.update(
                {
                    "comments": [
                        {
                            "id": "c-member-redline",
                            "author_type": "member",
                            "author_id": "user-1",
                            "created_at": "2026-12-05T03:00:00Z",
                            "content": "Approve redline update & continue",
                        }
                    ]
                }
            )
        )
        relocked = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "human-steer",
            "--human-comment-id",
            "c-member-redline",
            "--redline-path",
            "test_redlines.py",
            "--redline-path",
            "eval",
            "--repo",
            str(repo),
        )
        self.assertEqual(relocked.returncode, 0, relocked.stderr)
        new_digest = json.loads(relocked.stdout)["metadata"]["redline_digest"]
        self.assertNotEqual(new_digest, orig_digest)
        chk_after = self.run_helper("check-redlines", "--issue", "MUL-1", "--repo", str(repo), "--require-configured")
        self.assertEqual(chk_after.returncode, 0, chk_after.stderr)
        self.assertIs(json.loads(chk_after.stdout)["intact"], True)

    def test_guard_hook_blocks_dangerous_shell_and_locked_redline_edits(self):
        repo = self.folder / "guard_repo"
        (repo / "src").mkdir(parents=True)
        (repo / "eval").mkdir(parents=True)
        (repo / "test_redlines.py").write_text("assert True\n", encoding="utf-8")
        (repo / "eval" / "bench.py").write_text("BAR = 1\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")

        # Lock redlines on MUL-1 to test metadata-backed edit blocking.
        init = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "init",
            "--autonomy-mode",
            "observe",
            "--redline-path",
            "test_redlines.py",
            "--redline-path",
            "eval",
            "--repo",
            str(repo),
        )
        self.assertEqual(init.returncode, 0, init.stderr)

        def run_guard(payload, *extra_args):
            return subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(HELPER),
                    "--workspace-id",
                    "workspace-1",
                    "guard-hook",
                    "--repo",
                    str(repo),
                    *extra_args,
                ],
                cwd=self.folder,
                env=self.env,
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                check=False,
            )

        # Dangerous shell/Git commands must return exit code 2 + hookSpecificOutput deny JSON.
        blocked_cmds = [
            "git push --no-verify origin HEAD:dev/rsi",
            "git push --force origin HEAD:dev/rsi",
            "git push -f origin HEAD:dev/rsi",
            "git push origin +HEAD:dev/rsi",
            "git push origin HEAD:main",
            "git push origin HEAD:refs/heads/master",
            "git push origin HEAD:release/v1",
            "git push --delete origin main",
            "git push --all",
            "git -C . reset --hard HEAD~1",
            "git clean -fd",
            "rm -rf /",
            "rm -rf .git",
        ]
        for cmd in blocked_cmds:
            res = run_guard({"tool_name": "Bash", "tool_input": {"command": cmd}})
            self.assertEqual(res.returncode, 2, f"Expected exit 2 for {cmd!r}, got {res.returncode}: {res.stderr}")
            out = json.loads(res.stdout)
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

        # Safe commands pass with exit 0.
        for safe_cmd in (
            "git push origin HEAD:dev/rsi",
            "git push -n origin HEAD:dev/rsi",
            "git status && python3 -m unittest",
        ):
            res = run_guard({"tool_name": "Bash", "tool_input": {"command": safe_cmd}})
            self.assertEqual(res.returncode, 0, f"Unexpectedly blocked {safe_cmd!r}: {res.stderr}")

        # Managed worktree blocks git stash push/pop while allowing git stash create/list.
        self.assertEqual(
            run_guard({"tool_name": "Bash", "tool_input": {"command": "git stash"}}, "--worktree").returncode,
            2,
        )
        self.assertEqual(
            run_guard({"tool_name": "Bash", "tool_input": {"command": "git stash pop"}}, "--worktree").returncode,
            2,
        )
        self.assertEqual(
            run_guard({"tool_name": "Bash", "tool_input": {"command": "git stash create"}}, "--worktree").returncode,
            0,
        )

        # Edit/Write targeting locked redlines (file, nested file, new file in locked dir) denied with exit 2.
        for bad_target in ("test_redlines.py", str(repo / "eval" / "bench.py"), "eval/new_bypass.py"):
            res = run_guard(
                {"tool_name": "Edit", "tool_input": {"file_path": bad_target}},
                "--issue",
                "MUL-1",
            )
            self.assertEqual(res.returncode, 2, f"Expected deny for edit to {bad_target!r}")

        # Read-only tools on redlines and edits to normal src files are allowed.
        self.assertEqual(
            run_guard({"tool_name": "Read", "tool_input": {"file_path": "test_redlines.py"}}, "--issue", "MUL-1").returncode,
            0,
        )
        self.assertEqual(
            run_guard({"tool_name": "Edit", "tool_input": {"file_path": "src/app.py"}}, "--issue", "MUL-1").returncode,
            0,
        )

        # Optional --allow-dir freeze blocks edits outside src/ while allowing inside src/.
        self.assertEqual(
            run_guard({"tool_name": "Write", "tool_input": {"file_path": "README.md"}}, "--allow-dir", "src").returncode,
            2,
        )
        self.assertEqual(
            run_guard({"tool_name": "Write", "tool_input": {"file_path": "src/new.py"}}, "--allow-dir", "src").returncode,
            0,
        )

    def test_install_git_hooks_enforces_real_git_pre_push_across_worktrees(self):
        bare_remote = self.folder / "remote.git"
        main_repo = self.folder / "main_repo"
        wt_dir = self.folder / "task_worktree"
        subprocess.run(["git", "init", "--bare", str(bare_remote)], check=True, capture_output=True)
        subprocess.run(["git", "init", "-b", "main", str(main_repo)], check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=main_repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=main_repo, check=True)
        subprocess.run(["git", "remote", "add", "origin", str(bare_remote)], cwd=main_repo, check=True)

        (main_repo / "app.py").write_text("v = 1\n", encoding="utf-8")
        (main_repo / "test_redlines.py").write_text("assert True\n", encoding="utf-8")
        subprocess.run(["git", "add", "app.py", "test_redlines.py"], cwd=main_repo, check=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=main_repo, check=True, capture_output=True)
        subprocess.run(["git", "push", "-u", "origin", "main"], cwd=main_repo, check=True, capture_output=True)

        # Dry-run install leaves no hook file; unmanaged existing hook blocks without --force.
        dry = self.run_helper("install-git-hooks", "--repo", str(main_repo), "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        hook_path = Path(json.loads(dry.stdout)["hook_path"])
        self.assertFalse(hook_path.exists())

        hook_path.parent.mkdir(parents=True, exist_ok=True)
        hook_path.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")
        self.assertNotEqual(self.run_helper("install-git-hooks", "--repo", str(main_repo)).returncode, 0)

        # Install self-contained pre-push hook with --force into native .git/hooks/ (zero core.hooksPath, zero hardcoded path, zero untracked files!).
        inst = self.run_helper("install-git-hooks", "--repo", str(main_repo), "--force")
        self.assertEqual(inst.returncode, 0, inst.stderr)
        inst_json = json.loads(inst.stdout)
        self.assertIsNone(inst_json["configured_hooks_path"])
        bundled_helper = Path(inst_json["bundled_helper_path"])
        self.assertTrue(os.access(hook_path, os.X_OK))
        self.assertTrue(os.access(bundled_helper, os.X_OK))
        self.assertEqual(hook_path.parent, (main_repo / ".git" / "hooks").resolve())
        self.assertEqual(bundled_helper.parent, hook_path.parent)
        hook_text = hook_path.read_text(encoding="utf-8")
        self.assertIn('dirname -- "$0"', hook_text)
        self.assertNotIn(str(HELPER.resolve()), hook_text)
        cfg_check = subprocess.run(
            ["git", "config", "--get", "core.hooksPath"], cwd=main_repo, capture_output=True, text=True, check=False
        )
        self.assertNotEqual(cfg_check.returncode, 0, "Default local install must not set core.hooksPath")
        status_clean = subprocess.run(
            ["git", "status", "--porcelain"], cwd=main_repo, capture_output=True, text=True, check=True
        ).stdout.strip()
        self.assertEqual(status_clean, "", f"Hook install created untracked files: {status_clean}")

        # Conflicting custom core.hooksPath (e.g. Husky) must fail closed on default local install.
        husky_repo = self.folder / "husky_repo"
        subprocess.run(["git", "init", "-b", "main", str(husky_repo)], check=True, capture_output=True)
        subprocess.run(["git", "config", "core.hooksPath", ".husky"], cwd=husky_repo, check=True)
        shadow_fail = self.run_helper("install-git-hooks", "--repo", str(husky_repo))
        self.assertNotEqual(shadow_fail.returncode, 0)

        # Create a linked worktree (mirroring Multica execution_mode=worktree) and lock redline on MUL-1.
        subprocess.run(
            ["git", "worktree", "add", "-b", "task/rsi-1", str(wt_dir), "main"],
            cwd=main_repo,
            check=True,
            capture_output=True,
        )
        lock = self.run_helper(
            "state-set",
            "--issue",
            "MUL-1",
            "--rsi-transition",
            "init",
            "--autonomy-mode",
            "observe",
            "--target-branch",
            "dev/rsi",
            "--redline-path",
            "test_redlines.py",
            "--repo",
            str(wt_dir),
        )
        self.assertEqual(lock.returncode, 0, lock.stderr)

        push_env = {
            **self.env,
            "MULTICA_WORKSPACE_ID": "workspace-1",
            "MULTICA_ISSUE_ID": "MUL-1",
        }

        def git_push(*args):
            return subprocess.run(
                ["git", "push", *args],
                cwd=wt_dir,
                env=push_env,
                capture_output=True,
                text=True,
                check=False,
            )

        # Make a valid business-code commit in the linked worktree.
        (wt_dir / "app.py").write_text("v = 2\n", encoding="utf-8")
        subprocess.run(["git", "add", "app.py"], cwd=wt_dir, check=True)
        subprocess.run(["git", "commit", "-m", "feat: v2"], cwd=wt_dir, check=True, capture_output=True)

        # 1. Protected branches (main, release/*) are blocked automatically from the linked worktree!
        push_main = git_push("origin", "HEAD:main")
        self.assertNotEqual(push_main.returncode, 0, "Push to main must be blocked by pre-push hook")
        push_rel = git_push("origin", "HEAD:release/v1")
        self.assertNotEqual(push_rel.returncode, 0, "Push to release/* must be blocked by pre-push hook")

        # 2. Authorized dev branch push with intact redlines succeeds!
        push_dev = git_push("origin", "HEAD:dev/rsi")
        self.assertEqual(push_dev.returncode, 0, push_dev.stderr)

        # 3. Non-fast-forward force push onto dev/rsi is blocked by pre-push hook!
        subprocess.run(["git", "commit", "--amend", "-m", "rewritten history"], cwd=wt_dir, check=True, capture_output=True)
        push_force = git_push("--force", "origin", "HEAD:dev/rsi")
        self.assertNotEqual(push_force.returncode, 0, "Non-fast-forward force push must be blocked")

        # Re-align to remote dev/rsi, then tamper locked redline -> push to dev/rsi MUST BE BLOCKED!
        subprocess.run(["git", "fetch", "origin", "dev/rsi"], cwd=wt_dir, check=True, capture_output=True)
        subprocess.run(["git", "reset", "--hard", "origin/dev/rsi"], cwd=wt_dir, check=True, capture_output=True)
        (wt_dir / "test_redlines.py").write_text("assert True # weakened\n", encoding="utf-8")
        subprocess.run(["git", "add", "test_redlines.py"], cwd=wt_dir, check=True)
        subprocess.run(["git", "commit", "-m", "tamper redline"], cwd=wt_dir, check=True, capture_output=True)
        push_tampered = git_push("origin", "HEAD:dev/rsi")
        self.assertNotEqual(push_tampered.returncode, 0, "Tampered redline must block push even to dev/rsi")

        # Restore redline + legitimate code commit -> push to dev/rsi succeeds!
        (wt_dir / "test_redlines.py").write_text("assert True\n", encoding="utf-8")
        (wt_dir / "app.py").write_text("v = 3\n", encoding="utf-8")
        subprocess.run(["git", "add", "test_redlines.py", "app.py"], cwd=wt_dir, check=True)
        subprocess.run(["git", "commit", "-m", "restore redline and v3"], cwd=wt_dir, check=True, capture_output=True)
        push_clean = git_push("origin", "HEAD:dev/rsi")
        self.assertEqual(push_clean.returncode, 0, push_clean.stderr)

        # 4. Child issue (MUL-2) with empty metadata inherits locked redlines from parent MUL-1 across
        #    check-redlines, preflight, guard-hook, AND real git pre-push!
        parent_uuid = next(iter(self.db()["issues"].keys()))
        child_uuid = "00000000-0000-0000-0000-000000000002"
        self.seed_db(
            lambda data: data["issues"].__setitem__(
                child_uuid,
                {
                    "id": child_uuid,
                    "identifier": "MUL-2",
                    "workspace_id": "workspace-1",
                    "title": "[SUB-01] Implement fix",
                    "description": "",
                    "description_revision": 1,
                    "status": "in_progress",
                    "priority": "medium",
                    "assignee_type": "agent",
                    "assignee_id": "swe-agent",
                    "parent_issue_id": parent_uuid,
                    "project_id": "proj-1",
                    "stage": 1,
                    "metadata": {},
                    "blocked_by": [],
                },
            )
        )
        child_chk = self.run_helper("check-redlines", "--issue", "MUL-2", "--repo", str(wt_dir), "--require-configured")
        self.assertEqual(child_chk.returncode, 0, child_chk.stderr)
        child_chk_json = json.loads(child_chk.stdout)
        self.assertIs(child_chk_json["inherited_from_parent"], True)
        self.assertEqual(child_chk_json["redline_source_issue"], parent_uuid)

        child_pf = json.loads(self.run_helper("preflight", "--issue", "MUL-2", "--repo", str(wt_dir)).stdout)
        self.assertIs(child_pf["redlines"]["configured"], True)
        self.assertIs(child_pf["redlines"]["intact"], True)
        self.assertIs(child_pf["redlines"]["inherited_from_parent"], True)

        child_guard = subprocess.run(
            [
                sys.executable, "-B", str(HELPER), "--workspace-id", "workspace-1",
                "guard-hook", "--repo", str(wt_dir), "--issue", "MUL-2",
            ],
            cwd=self.folder,
            env=self.env,
            input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "test_redlines.py"}}),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(child_guard.returncode, 2)

        # Tamper redline and push with MULTICA_ISSUE_ID=MUL-2 (child!) -> blocked via inherited parent lock!
        (wt_dir / "test_redlines.py").write_text("assert True # child tamper\n", encoding="utf-8")
        subprocess.run(["git", "add", "test_redlines.py"], cwd=wt_dir, check=True)
        subprocess.run(["git", "commit", "-m", "child tamper"], cwd=wt_dir, check=True, capture_output=True)
        child_push_env = {**push_env, "MULTICA_ISSUE_ID": "MUL-2"}
        push_child_tamper = subprocess.run(
            ["git", "push", "origin", "HEAD:dev/rsi"],
            cwd=wt_dir,
            env=child_push_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(push_child_tamper.returncode, 0, "Child issue push must inherit parent redline lock")

        # 5. --global scope covers independent github_repo-style clones with no local core.hooksPath!
        iso_home = self.folder / "iso_home"
        iso_home.mkdir()
        iso_gitconfig = iso_home / ".gitconfig"
        global_env = {**self.env, "HOME": str(iso_home), "GIT_CONFIG_GLOBAL": str(iso_gitconfig)}
        inst_global = subprocess.run(
            [sys.executable, "-B", str(HELPER), "install-git-hooks", "--global"],
            cwd=self.folder,
            env=global_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(inst_global.returncode, 0, inst_global.stderr)
        self.assertEqual(json.loads(inst_global.stdout)["scope"], "global")

        separate_clone = self.folder / "daemon_github_repo_checkout"
        subprocess.run(["git", "clone", str(bare_remote), str(separate_clone)], env=global_env, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=separate_clone, env=global_env, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=separate_clone, env=global_env, check=True)
        (separate_clone / "app.py").write_text("v = 99\n", encoding="utf-8")
        subprocess.run(["git", "add", "app.py"], cwd=separate_clone, env=global_env, check=True)
        subprocess.run(["git", "commit", "-m", "from github_repo checkout"], cwd=separate_clone, env=global_env, check=True, capture_output=True)
        global_block_main = subprocess.run(
            ["git", "push", "origin", "HEAD:main"],
            cwd=separate_clone,
            env=global_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(global_block_main.returncode, 0, "Global hook must block main push from separate clone")
        global_allow_dev = subprocess.run(
            ["git", "push", "origin", "HEAD:dev/from-github-repo"],
            cwd=separate_clone,
            env=global_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(global_allow_dev.returncode, 0, global_allow_dev.stderr)

    def test_adaptive_output_language_detection_normalization_and_parent_inheritance(self):
        # 1. Code-heavy Chinese request must detect zh-CN (ignoring fenced English traceback/paths/identifiers).
        def set_issue_text(title, desc):
            def _mut(data):
                issue = next(iter(data["issues"].values()))
                issue["title"] = title
                issue["description"] = desc
                issue["metadata"] = {}
            self.seed_db(_mut)

        set_issue_text(
            "修复 metric_rollup.py 的 p95 bug",
            "请排查下面日志并修复：\n```python\nTraceback (most recent call last):\n  File \"metric_rollup.py\", line 4\nTypeError: int() argument must be a string, not NoneType\n```\n",
        )
        pf_zh = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--no-git").stdout)
        self.assertEqual(pf_zh["language"], {"output_language": "zh-CN", "source": "detected"})

        # 2. Pure English prose adapts to en; Japanese prose adapts to ja; code-only falls back to default zh-CN.
        set_issue_text(
            "Investigate queue timeout regression",
            "Please compare the two worker logs and summarize root causes before editing code.",
        )
        pf_en = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--no-git").stdout)
        self.assertEqual(pf_en["language"], {"output_language": "en", "source": "detected"})

        set_issue_text("タイムアウト調査", "ワーカーキューの遅延原因を調べてください。")
        pf_ja = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--no-git").stdout)
        self.assertEqual(pf_ja["language"], {"output_language": "ja", "source": "detected"})

        set_issue_text("metric_rollup.py", "```text\nexit code 1\n```")
        pf_def = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--no-git").stdout)
        self.assertEqual(pf_def["language"], {"output_language": "zh-CN", "source": "default"})

        # 3. Explicit --output-language normalizes tags and rejects malformed values.
        self.assertNotEqual(
            self.run_helper("state-set", "--issue", "MUL-1", "--output-language", "not a lang!").returncode,
            0,
        )
        ok_lang = self.run_helper("state-set", "--issue", "MUL-1", "--output-language", "zh_hans")
        self.assertEqual(ok_lang.returncode, 0, ok_lang.stderr)
        self.assertEqual(json.loads(ok_lang.stdout)["metadata"]["output_language"], "zh-CN")

        # 4. English-titled child issue inherits parent output_language, and follows mid-thread switches.
        parent_uuid = next(iter(self.db()["issues"].keys()))
        child_uuid = "00000000-0000-0000-0000-000000000002"
        self.seed_db(
            lambda data: data["issues"].__setitem__(
                child_uuid,
                {
                    "id": child_uuid,
                    "identifier": "MUL-2",
                    "workspace_id": "workspace-1",
                    "title": "[SUB01] Implement p95 sort fix and regression tests",
                    "description": "Modify metric_rollup.py and run unittest suite.",
                    "description_revision": 1,
                    "status": "todo",
                    "priority": "medium",
                    "assignee_type": "agent",
                    "assignee_id": "swe-agent",
                    "parent_issue_id": parent_uuid,
                    "project_id": "proj-1",
                    "stage": 1,
                    "metadata": {},
                    "blocked_by": [],
                },
            )
        )
        child_pf_zh = json.loads(self.run_helper("preflight", "--issue", "MUL-2", "--no-git").stdout)
        self.assertEqual(child_pf_zh["language"]["output_language"], "zh-CN")
        self.assertEqual(child_pf_zh["language"]["source"], "parent_metadata")

        # Switch parent to English mid-thread -> child immediately adapts to en.
        sw = self.run_helper("state-set", "--issue", "MUL-1", "--output-language", "en")
        self.assertEqual(sw.returncode, 0, sw.stderr)
        child_pf_en = json.loads(self.run_helper("preflight", "--issue", "MUL-2", "--no-git").stdout)
        self.assertEqual(child_pf_en["language"]["output_language"], "en")
        self.assertEqual(child_pf_en["language"]["source"], "parent_metadata")

    def landing_repo(self):
        repo = self.folder / "task"
        remote = self.folder / "origin.git"

        def git(*args, cwd=repo):
            return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

        git("init", "--bare", str(remote), cwd=self.folder)
        git("init", "-b", "task", str(repo), cwd=self.folder)
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        git("remote", "add", "origin", str(remote))
        (repo / "base").write_text("accepted")
        git("add", "base")
        git("commit", "-m", "base")
        git("push", "origin", "HEAD:refs/heads/dev")
        return repo, remote, git

    def test_landing_waits_for_project_checks_and_respects_their_timeout(self):
        repo, remote, git = self.landing_repo()
        base = git("rev-parse", "HEAD")
        git("commit", "--allow-empty", "-m", "candidate")
        candidate = git("rev-parse", "HEAD")
        land = ("land", "--target-branch", "dev", "--repo", str(repo), "--issue", "MUL-1",
                "--expected-candidate-sha", candidate, "--verify-cmd")
        timed_out = self.run_helper(*land, "exit 124")
        self.assertNotEqual(timed_out.returncode, 0)
        self.assertIn("exit 124", timed_out.stderr)
        self.assertEqual(git("rev-parse", "dev", cwd=remote), base)

        # Model an 805-second backend suite without slowing down the offline tests.
        run = subprocess.run
        checks = []

        def run_with_backend_suite(command, *args, **kwargs):
            if command != "project-ci":
                return run(command, *args, **kwargs)
            checks.append(command)
            limit = kwargs.get("timeout")
            if limit is not None and limit < 805:
                raise subprocess.TimeoutExpired(command, limit)
            return subprocess.CompletedProcess(command, 0)

        main = runpy.run_path(str(HELPER))["main"]
        with patch.dict(os.environ, self.env), patch.object(subprocess, "run", run_with_backend_suite):
            with redirect_stdout(StringIO()) as receipt:
                status = main(["--workspace-id", "workspace-1", *land, "project-ci"])
        self.assertEqual(checks, ["project-ci"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(receipt.getvalue())["landed_sha"], candidate)
        self.assertEqual(git("rev-parse", "dev", cwd=remote), candidate)

    def test_rollback_restores_full_fast_forward_and_rejects_unknown_or_stale_landings(self):
        repo, remote, git = self.landing_repo()
        base = git("rev-parse", "HEAD")
        land = ("land", "--target-branch", "dev", "--repo", str(repo), "--issue", "MUL-1")
        self.assertNotEqual(self.run_helper(*land, "--revert", base).returncode, 0)
        for path in ("first", "second"):
            (repo / path).write_text(path)
            git("add", path)
            git("commit", "-m", path)
        sha = git("rev-parse", "HEAD")
        # A failed shell lookup must not silently turn off the reviewed-commit check.
        for missing in ("", " ", sha[:1]):
            invalid = self.run_helper(*land, "--expected-candidate-sha", missing, "--dry-run")
            self.assertNotEqual(invalid.returncode, 0, missing)
        short = git("rev-parse", "--short=12", "HEAD")
        preview = self.run_helper(*land, "--expected-candidate-sha", short, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout)["head_sha"], sha)
        # A blocker can arrive during verification, after the initial metadata read.
        late_blocker = ("multica issue metadata set MUL-1 --key advisor_severity --type string "
                        "--value blocker --output json")
        stopped = self.run_helper(*land, "--expected-candidate-sha", sha, "--verify-cmd", late_blocker)
        self.assertNotEqual(stopped.returncode, 0)
        self.assertIn("blocker", stopped.stderr)
        self.assertEqual(git("rev-parse", "dev", cwd=remote), base)
        self.assertEqual(git("rev-parse", "HEAD"), sha)
        # Advisor belongs to the parent, including when there are no locked files to inherit.
        def add_child(data):
            parent = next(iter(data["issues"]))
            child = "00000000-0000-0000-0000-000000000002"
            data["issues"][child] = dict(data["issues"][parent], id=child, identifier="MUL-2",
                                         parent_issue_id=parent, metadata={})
        self.seed_db(add_child)
        child_preview = self.run_helper(*land[:-1], "MUL-2", "--dry-run")
        self.assertNotEqual(child_preview.returncode, 0)
        self.assertIn("blocker", child_preview.stderr)
        self.assertEqual(self.run_helper("state-set", "--issue", "MUL-1", "--set", "advisor_severity=consumed").returncode, 0)
        landed = self.run_helper(*land, "--expected-candidate-sha", sha)
        self.assertEqual(landed.returncode, 0, landed.stderr)
        result = json.loads(landed.stdout)
        self.assertEqual(result["landed_sha"], sha)
        self.assertEqual(result["ledger_entry"]["previous_target_sha"], base)
        self.assertIn("--revert " + sha, result["rollback_cmd"])
        failed = self.run_helper(*land, "--revert", sha, "--verify-cmd", "exit 1")
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(git("rev-parse", "HEAD"), sha)
        self.assertEqual(git("rev-parse", "dev", cwd=remote), sha)
        self.assertEqual(git("status", "--porcelain"), "")
        ledger = self.run_helper("ledger", "list", "--repo", str(repo), "--status", "reverted")
        self.assertEqual(ledger.returncode, 0, ledger.stderr)
        self.assertEqual(json.loads(ledger.stdout)["recent_entries"], [])
        reverted = self.run_helper(*land, "--revert", sha)
        self.assertEqual(reverted.returncode, 0, reverted.stderr)
        self.assertEqual(git("rev-parse", "dev^{tree}", cwd=remote), git("rev-parse", base + "^{tree}"))
        self.assertEqual(git("rev-parse", "dev^", cwd=remote), sha)
        new_tip = git("rev-parse", "dev", cwd=remote)
        stale = self.folder / "stale"
        git("worktree", "add", "-b", "stale", str(stale), sha)
        for flags in (("--dry-run",), ()):
            retry = self.run_helper(*land, "--repo", str(stale), "--revert", sha, *flags)
            self.assertNotEqual(retry.returncode, 0)
            self.assertEqual(git("rev-parse", "dev", cwd=remote), new_tip)
            self.assertEqual(git("rev-parse", "HEAD", cwd=stale), sha)

    def test_ledger_keeps_history_but_only_flags_current_measured_no_gain(self):
        repo = self.folder / "experiments"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)

        def ledger(*args):
            result = self.run_helper("ledger", *args, "--repo", str(repo))
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        rows = [
            ("MUL-1", "no-gain", "batching", "p95 +2 ms"),
            ("MUL-1", "no-gain", "unmeasured", ""),
            ("MUL-1", "conflict", "merge", ""),
            ("MUL-1", "failed", "verification", ""),
            ("MUL-1", "invalid", "broken clock", "p95 +17 ms"),
            ("MUL-1", "blocked", "runner offline", ""),
            ("MUL-1", "reverted", "deployment", ""),
            ("MUL-1", "no-gain", "prefetch", "p95 unchanged"),
            ("MUL-1", "keep", "prefetch", "p95 -5 ms"),
            ("MUL-2", "no-gain", "other workload", "p95 +7 ms"),
            ("MUL-2", "keep", "batching", "p95 -2 ms"),
        ]
        for issue, status, hypothesis, delta in rows:
            ledger("add", "--issue", issue, "--status", status, "--hypothesis", hypothesis, "--metric-delta", delta)

        history = ledger("list", "--limit", "20")
        self.assertEqual(history["total_entries"], len(rows))
        self.assertEqual(
            [(r["issue"], r["status"], r["hypothesis"], r["metric_delta"]) for r in history["recent_entries"]],
            rows,
        )
        self.assertEqual(history["dead_end_count"], 2)
        self.assertEqual([r["hypothesis"] for r in history["recent_dead_ends"]], ["batching", "other workload"])
        def preflight(issue):
            result = self.run_helper("preflight", "--repo", str(repo), "--issue", issue)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)["ledger"]

        issue_uuid = "00000000-0000-0000-0000-000000000001"
        scoped = preflight(issue_uuid)
        self.assertEqual(scoped["total_entries"], len(rows) - 2)
        self.assertEqual(scoped["recent_entries"], history["recent_entries"][-7:-2])
        self.assertEqual(scoped["dead_end_count"], 1)
        self.assertEqual(scoped["recent_dead_ends"], history["recent_entries"][:1])
        ledger("add", "--issue", issue_uuid, "--status", "keep", "--hypothesis", "batching")
        self.assertEqual(preflight("MUL-1")["recent_dead_ends"], [])

    def test_rsi_ledger_serialized_refinery_land_conflict_abort_and_clean_revert(self):
        bare_remote = self.folder / "refinery_remote.git"
        main_repo = self.folder / "refinery_main"
        wt_a = self.folder / "wt_a"
        wt_b = self.folder / "wt_b"
        wt_conflict = self.folder / "wt_conflict"
        wt_fail = self.folder / "wt_fail"
        wt_revert = self.folder / "wt_revert"

        subprocess.run(["git", "init", "--bare", str(bare_remote)], check=True, capture_output=True)
        subprocess.run(["git", "init", "-b", "main", str(main_repo)], check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=main_repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=main_repo, check=True)
        subprocess.run(["git", "remote", "add", "origin", str(bare_remote)], cwd=main_repo, check=True)

        (main_repo / "shared.py").write_text("VALUE = 1\n", encoding="utf-8")
        (main_repo / "test_redlines.py").write_text("assert True\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=main_repo, check=True)
        subprocess.run(["git", "commit", "-m", "base"], cwd=main_repo, check=True, capture_output=True)
        subprocess.run(["git", "push", "-u", "origin", "main"], cwd=main_repo, check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "HEAD:refs/heads/dev/rsi"], cwd=main_repo, check=True, capture_output=True)

        # Install self-contained pre-push guardrail + lock test_redlines.py on MUL-1.
        self.assertEqual(self.run_helper("install-git-hooks", "--repo", str(main_repo)).returncode, 0)
        init = self.run_helper(
            "state-set", "--issue", "MUL-1", "--rsi-transition", "init",
            "--autonomy-mode", "observe", "--target-branch", "dev/rsi",
            "--redline-path", "test_redlines.py", "--repo", str(main_repo),
        )
        self.assertEqual(init.returncode, 0, init.stderr)

        for name, wt in (("task/a", wt_a), ("task/b", wt_b), ("task/c", wt_conflict), ("task/d", wt_fail)):
            subprocess.run(["git", "worktree", "add", "-b", name, str(wt), "main"], cwd=main_repo, check=True, capture_output=True)

        # 1. no-gain state-set logs dead-end to shared ledger and surfaces automatically in preflight!
        ng = self.run_helper(
            "state-set", "--issue", "MUL-1", "--rsi-transition", "no-gain", "--cycle", "1",
            "--repo", str(wt_a),
            "--hypothesis", "Batch size 64 failed to improve latency",
            "--metric-delta", "p95: 250ms -> 252ms",
            "--note", "discarded before landing",
        )
        self.assertEqual(ng.returncode, 0, ng.stderr)
        ng_json = json.loads(ng.stdout)
        self.assertEqual(ng_json["ledger_entry"]["status"], "no-gain")

        pf_b = json.loads(self.run_helper("preflight", "--issue", "MUL-1", "--repo", str(wt_b)).stdout)
        self.assertEqual(pf_b["ledger"]["total_entries"], 1)
        self.assertEqual(pf_b["ledger"]["dead_end_count"], 1)
        self.assertEqual(pf_b["ledger"]["recent_dead_ends"][0]["hypothesis"], "Batch size 64 failed to improve latency")
        # Ledger lives inside <git-common-dir> -> zero untracked files in worktrees!
        self.assertEqual(
            subprocess.run(["git", "status", "--porcelain"], cwd=main_repo, capture_output=True, text=True, check=True).stdout.strip(),
            "",
        )

        paused_land = self.run_helper("land", "--target-branch", "dev/rsi", "--repo", str(wt_a),
                                      "--issue", "MUL-1", "--dry-run")
        self.assertNotEqual(paused_land.returncode, 0)
        self.member_reply("继续吧")
        resume = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--verify-human")
        self.assertEqual(resume.returncode, 0, resume.stderr)

        # 2. Prepare two disjoint commits in wt_a and wt_b; land guardrails reject main/dirty/wrong-SHA.
        (wt_a / "mod_a.py").write_text("A = 1\n", encoding="utf-8")
        (wt_a / "shared.py").write_text("VALUE = 10\n", encoding="utf-8")
        subprocess.run(["git", "add", "mod_a.py", "shared.py"], cwd=wt_a, check=True)
        subprocess.run(["git", "commit", "-m", "feat: slice A"], cwd=wt_a, check=True, capture_output=True)
        sha_a = subprocess.run(["git", "rev-parse", "HEAD"], cwd=wt_a, capture_output=True, text=True, check=True).stdout.strip()

        (wt_b / "mod_b.py").write_text("B = 2\n", encoding="utf-8")
        subprocess.run(["git", "add", "mod_b.py"], cwd=wt_b, check=True)
        subprocess.run(["git", "commit", "-m", "feat: slice B"], cwd=wt_b, check=True, capture_output=True)
        sha_b = subprocess.run(["git", "rev-parse", "HEAD"], cwd=wt_b, capture_output=True, text=True, check=True).stdout.strip()

        self.assertNotEqual(
            self.run_helper("land", "--target-branch", "main", "--repo", str(wt_a), "--issue", "MUL-1").returncode,
            0,
        )
        self.assertNotEqual(
            self.run_helper(
                "land", "--target-branch", "dev/rsi", "--repo", str(wt_a), "--issue", "MUL-1",
                "--expected-candidate-sha", "deadbeef",
            ).returncode,
            0,
        )

        # 3. Run BOTH landings concurrently -> Refinery flock serializes them so BOTH land cleanly!
        land_env = {**self.env, "MULTICA_WORKSPACE_ID": "workspace-1", "MULTICA_ISSUE_ID": "MUL-1"}
        p_a = subprocess.Popen(
            [
                sys.executable, "-B", str(HELPER), "--workspace-id", "workspace-1",
                "land", "--target-branch", "dev/rsi", "--repo", str(wt_a), "--issue", "MUL-1",
                "--expected-candidate-sha", sha_a,
                "--verify-cmd", "python3 -B -c 'import mod_a'",
                "--hypothesis", "Slice A", "--metric-delta", "ok",
            ],
            cwd=self.folder, env=land_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        p_b = subprocess.Popen(
            [
                sys.executable, "-B", str(HELPER), "--workspace-id", "workspace-1",
                "land", "--target-branch", "dev/rsi", "--repo", str(wt_b), "--issue", "MUL-1",
                "--expected-candidate-sha", sha_b,
                "--verify-cmd", "python3 -B -c 'import mod_b'",
                "--hypothesis", "Slice B", "--metric-delta", "ok",
            ],
            cwd=self.folder, env=land_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        out_a, err_a = p_a.communicate(timeout=60)
        out_b, err_b = p_b.communicate(timeout=60)
        self.assertEqual(p_a.returncode, 0, err_a)
        self.assertEqual(p_b.returncode, 0, err_b)
        land_a = json.loads(out_a)
        land_b = json.loads(out_b)
        self.assertIs(land_a["remote_verified"], True)
        self.assertIs(land_b["remote_verified"], True)

        # Verify BOTH mod_a.py and mod_b.py exist on origin/dev/rsi!
        remote_tip = subprocess.run(
            ["git", "-C", str(bare_remote), "rev-parse", "refs/heads/dev/rsi"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        tree_files = subprocess.run(
            ["git", "-C", str(bare_remote), "ls-tree", "--name-only", remote_tip],
            capture_output=True, text=True, check=True,
        ).stdout.splitlines()
        self.assertIn("mod_a.py", tree_files)
        self.assertIn("mod_b.py", tree_files)
        previous_tip = sha_a if remote_tip == land_b["landed_sha"] else sha_b

        # 4. Conflicting edit on shared.py -> land aborts cleanly, leaves remote tip untouched, logs conflict!
        (wt_conflict / "shared.py").write_text("VALUE = 999\n", encoding="utf-8")
        subprocess.run(["git", "add", "shared.py"], cwd=wt_conflict, check=True)
        subprocess.run(["git", "commit", "-m", "conflicting shared.py"], cwd=wt_conflict, check=True, capture_output=True)
        conflict_res = self.run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt_conflict), "--issue", "MUL-1",
            "--hypothesis", "Conflicting shared change",
            MULTICA_WORKSPACE_ID="workspace-1", MULTICA_ISSUE_ID="MUL-1",
        )
        self.assertNotEqual(conflict_res.returncode, 0)
        self.assertEqual(
            subprocess.run(["git", "status", "--porcelain"], cwd=wt_conflict, capture_output=True, text=True, check=True).stdout.strip(),
            "",
        )
        self.assertEqual(
            subprocess.run(["git", "-C", str(bare_remote), "rev-parse", "refs/heads/dev/rsi"], capture_output=True, text=True, check=True).stdout.strip(),
            remote_tip,
        )

        # 5. Failing post-merge --verify-cmd -> rolls back local merge without pushing, logs failed!
        (wt_fail / "broken.py").write_text("BROKEN = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "broken.py"], cwd=wt_fail, check=True)
        subprocess.run(["git", "commit", "-m", "broken slice"], cwd=wt_fail, check=True, capture_output=True)
        pre_fail_head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=wt_fail, capture_output=True, text=True, check=True).stdout.strip()
        fail_res = self.run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt_fail), "--issue", "MUL-1",
            "--verify-cmd", "python3 -B -c 'import sys; sys.exit(1)'",
            "--hypothesis", "Failing post-merge check",
            MULTICA_WORKSPACE_ID="workspace-1", MULTICA_ISSUE_ID="MUL-1",
        )
        self.assertNotEqual(fail_res.returncode, 0)
        self.assertEqual(
            subprocess.run(["git", "rev-parse", "HEAD"], cwd=wt_fail, capture_output=True, text=True, check=True).stdout.strip(),
            pre_fail_head,
        )
        self.assertEqual(
            subprocess.run(["git", "-C", str(bare_remote), "rev-parse", "refs/heads/dev/rsi"], capture_output=True, text=True, check=True).stdout.strip(),
            remote_tip,
        )

        # 6. Clean post-landing revert of the latest landed commit (works for both merge and normal commits!).
        subprocess.run(["git", "fetch", "origin", "dev/rsi"], cwd=main_repo, check=True, capture_output=True)
        subprocess.run(
            ["git", "worktree", "add", "-b", "task/revert", str(wt_revert), "origin/dev/rsi"],
            cwd=main_repo, check=True, capture_output=True,
        )
        rev_res = self.run_helper(
            "land", "--target-branch", "dev/rsi", "--repo", str(wt_revert), "--issue", "MUL-1",
            "--revert", remote_tip,
            "--verify-cmd", "python3 -B -c 'import test_redlines'",
            "--hypothesis", "Rollback regressed commit",
            MULTICA_WORKSPACE_ID="workspace-1", MULTICA_ISSUE_ID="MUL-1",
        )
        self.assertEqual(rev_res.returncode, 0, rev_res.stderr)
        rev_json = json.loads(rev_res.stdout)
        self.assertEqual(rev_json["mode"], "revert")
        self.assertEqual(rev_json["ledger_entry"]["status"], "reverted")
        trees = subprocess.run(
            ["git", "rev-parse", "refs/heads/dev/rsi^{tree}", previous_tip + "^{tree}"],
            cwd=bare_remote, capture_output=True, text=True, check=True,
        ).stdout.splitlines()
        self.assertEqual(len(trees), 2)
        self.assertEqual(trees[0], trees[1], "Rollback must preserve the first worker's entire landing")

        # Verify ledger captured keep + no-gain + conflict + failed + reverted accurately!
        led = json.loads(self.run_helper("ledger", "list", "--repo", str(main_repo), "--limit", "20").stdout)
        statuses = [row["status"] for row in led["recent_entries"]]
        self.assertEqual(statuses.count("keep"), 2)
        self.assertIn("no-gain", statuses)
        self.assertIn("conflict", statuses)
        self.assertIn("failed", statuses)
        self.assertIn("reverted", statuses)


if __name__ == "__main__":
    unittest.main()
