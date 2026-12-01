#!/usr/bin/env python3
"""Offline unit tests for skills/multica-collab against a stateful 0.13.0 fake CLI."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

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
        "usage": {
            "task_count": 4,
            "terminal_task_count": 3,
            "metered_task_count": 2,
            "unreported_task_count": 1,
            "total_input_tokens": 48210,
            "total_output_tokens": 6140,
            "total_cache_read_tokens": 192000,
            "total_cache_write_tokens": 15400,
        },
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
    if thread_id:
        out = [c for c in all_comments if c.get("id") == thread_id or c.get("parent_id") == thread_id]
    else:
        out = all_comments
elif argv[:2] == ["issue", "usage"]:
    fmt = get_opt("--output", "table")
    if fmt != "json":
        sys.exit(6)
    resolve_issue(argv[2])
    out = db["usage"]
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

    def test_skill_layout_line_budget_links_and_executable_mode(self):
        skill_md = ROOT / "skills" / "multica-collab" / "SKILL.md"
        ref_md = ROOT / "skills" / "multica-collab" / "references" / "cli-primitives.md"
        self.assertTrue(skill_md.is_file())
        self.assertTrue(ref_md.is_file())
        self.assertTrue(HELPER.is_file())
        self.assertTrue(os.access(HELPER, os.X_OK), "multica_collab.py must be executable (0755)")

        lines = skill_md.read_text(encoding="utf-8").splitlines()
        self.assertGreaterEqual(len(lines), 40)
        self.assertLessEqual(len(lines), 65)
        self.assertEqual(lines[0], "---")
        self.assertIn("name: multica-collab", lines[1:4])

        # Verify prepare.py validates multica-collab UTF-8 files and frontmatter without ZIP generation.
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import prepare
            files = prepare.skill_files(ROOT, "multica-collab")
            self.assertEqual(
                set(files),
                {"SKILL.md", "references/cli-primitives.md", "scripts/multica_collab.py"},
            )
            frontmatter = prepare.parse_skill_frontmatter(
                files["SKILL.md"].decode("utf-8"), "skills/multica-collab/SKILL.md"
            )
            self.assertEqual(frontmatter["name"], "multica-collab")
            self.assertTrue(frontmatter["description"])
            self.assertTrue(files["scripts/multica_collab.py"].decode("utf-8").startswith("#!/usr/bin/env python3\n"))
        finally:
            sys.path.pop(0)

    def test_preflight_linked_worktree_sibling_task_id_truncation_and_usage_lower_bound(self):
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

        self.assertEqual(payload["usage"]["in_flight_task_count"], 1)
        self.assertEqual(payload["usage"]["unreported_task_count"], 1)
        self.assertTrue(payload["usage"]["is_lower_bound"])
        self.assertEqual(payload["usage"]["total_tokens"], 261750)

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

        # observe mode flags key_node_required=true and forbids chain-auto.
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
        self.assertIs(obs_json["key_node_required"], True)
        self.assertEqual(obs_json["metadata"]["cycle"], 1)

        writes_after_obs = self.db()["writes"]
        bad_chain_obs = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto")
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
            "chain-auto",
            "--landed-sha",
            "0011e22",
        )
        self.assertEqual(c1.returncode, 0, c1.stderr)
        c1_json = json.loads(c1.stdout)
        self.assertEqual(c1_json["metadata"]["cycle"], 2)
        self.assertEqual(c1_json["metadata"]["consecutive_autonomy_cycles"], 1)
        self.assertIs(c1_json["key_node_required"], False)

        # Cycle 2 -> chain-auto hits cap 2 -> consecutive_autonomy_cycles=2, key_node_required=true!
        c2 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto")
        self.assertEqual(c2.returncode, 0, c2.stderr)
        c2_json = json.loads(c2.stdout)
        self.assertEqual(c2_json["metadata"]["consecutive_autonomy_cycles"], 2)
        self.assertIs(c2_json["key_node_required"], True)

        # 3rd chain-auto (or manual set > 2) is rejected before writes!
        writes_at_cap = self.db()["writes"]
        c3_fail = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto")
        self.assertNotEqual(c3_fail.returncode, 0)
        set_gt2_fail = self.run_helper("state-set", "--issue", "MUL-1", "--set", "consecutive_autonomy_cycles=3")
        self.assertNotEqual(set_gt2_fail.returncode, 0)
        self.assertEqual(self.db()["writes"], writes_at_cap)

        # Record 1 no-gain, then human-steer: resets ONLY consecutive_autonomy_cycles=0 while preserving consecutive_no_gain=1!
        ng1 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "no-gain")
        self.assertEqual(ng1.returncode, 0, ng1.stderr)
        self.assertEqual(json.loads(ng1.stdout)["metadata"]["consecutive_no_gain"], 1)

        # Even human-steer cannot authorize main/release branches!
        bad_steer_branch = self.run_helper(
            "state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer", "--target-branch", "main"
        )
        self.assertNotEqual(bad_steer_branch.returncode, 0)

        steer = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer")
        self.assertEqual(steer.returncode, 0, steer.stderr)
        steer_json = json.loads(steer.stdout)
        self.assertEqual(steer_json["metadata"]["consecutive_autonomy_cycles"], 0)
        self.assertEqual(steer_json["metadata"]["consecutive_no_gain"], 1)
        self.assertIs(steer_json["key_node_required"], False)

        # Second consecutive no-gain reaches >= 2 -> key_node_required=true and blocks chain-auto, even after human-steer!
        ng2 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "no-gain")
        self.assertEqual(ng2.returncode, 0, ng2.stderr)
        ng2_json = json.loads(ng2.stdout)
        self.assertEqual(ng2_json["metadata"]["consecutive_no_gain"], 2)
        self.assertIs(ng2_json["key_node_required"], True)

        steer_preserve_ng2 = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "human-steer")
        self.assertEqual(steer_preserve_ng2.returncode, 0, steer_preserve_ng2.stderr)
        sp_json = json.loads(steer_preserve_ng2.stdout)
        self.assertEqual(sp_json["metadata"]["consecutive_autonomy_cycles"], 0)
        self.assertEqual(sp_json["metadata"]["consecutive_no_gain"], 2)
        self.assertIs(sp_json["key_node_required"], True)

        blocked_by_ng = self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", "chain-auto")
        self.assertNotEqual(blocked_by_ng.returncode, 0)

    def test_first_no_gain_holds_auto_until_human_steer(self):
        def transition(name, *extra):
            return self.run_helper("state-set", "--issue", "MUL-1", "--rsi-transition", name, *extra)

        init = transition("init", "--autonomy-mode", "auto")
        self.assertEqual(init.returncode, 0, init.stderr)
        paused = transition("no-gain")
        self.assertEqual(paused.returncode, 0, paused.stderr)
        self.assertTrue(json.loads(paused.stdout)["key_node_required"])
        note = self.run_helper("state-set", "--issue", "MUL-1", "--set", "phase=review")
        self.assertEqual(note.returncode, 0, note.stderr)
        state = self.run_helper("state-get", "--issue", "MUL-1")
        self.assertTrue(json.loads(state.stdout)["key_node_required"])
        before = self.db()["writes"]
        self.assertNotEqual(transition("chain-auto").returncode, 0)
        self.assertEqual(self.db()["writes"], before)

        resumed = transition("human-steer")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["metadata"]["consecutive_no_gain"], 1)
        gain = transition("chain-auto")
        self.assertEqual(gain.returncode, 0, gain.stderr)
        self.assertEqual(json.loads(gain.stdout)["metadata"]["consecutive_no_gain"], 0)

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
                    "content": "Conclusion: K01-K02 accepted.\nBLOCKER: none\nUNIQUE_PROSE_SHOULD_NOT_LEAK",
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


if __name__ == "__main__":
    unittest.main()
