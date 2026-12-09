# Multica 0.13.0 CLI Primitives & JSON Schemas

Compiler-verified CLI flags, JSON response shapes, and operational gotchas for `Multica 0.13.0` commands omitted or abbreviated in the default issue brief. Paired with [../SKILL.md](../SKILL.md) and [../scripts/multica_collab.py](../scripts/multica_collab.py).

## 1. Subprocess & `--output json` Discipline

- **Never merge `stderr` into `stdout` (`2>&1`)**: Confirmations (`Uploaded ...`, `Autopilot created: ...`) and warnings (`X-Active-Runs-Truncated`) write to `stderr` while `--output json` writes pure JSON to `stdout`. Always capture `stdout` and `stderr` on separate streams.
- **Retry reads, never writes**: Transient transport retries are safe only on read-only commands (`issue get`, `issue children`, `issue runs`, `issue usage`, `issue metadata list|get`, `doc get|list|search`). Never auto-retry mutating commands.
- **Explicit `--output json` where default is `table`**: `issue metadata list|set|delete`, `issue usage`, `issue runs`, `issue children`, `issue status`, `doc list`, and `doc search` default to `table`—always pass `--output json` in scripts.

## 2. Per-Issue KV Metadata (`multica issue metadata`)

- **Key constraint**: Keys must match `^[a-zA-Z_][a-zA-Z0-9_.-]{0,63}$`.
- **`multica issue metadata list <issue-id> --output json`** *(default: `table`)*:
  - Returns a **flat JSON object** (never wrapped in `{"metadata": ...}`; HTTP 404 returns `{}`):
    ```json
    {"autonomy_mode": "auto", "cycle": 2, "consecutive_autonomy_cycles": 1, "landed_sha": "0123e45"}
    ```
- **`multica issue metadata get <issue-id> --key <key> --output json`** *(default: `json`)*:
  - **Bare scalar gotcha**: Prints the **bare JSON scalar** directly (`"auto"`, `2`, `3.14`, `true`, `false`), NOT `{"key": ..., "value": ...}`. Exits non-zero (`key "<k>" not found on issue`) when absent.
- **`multica issue metadata set <issue-id> --key <key> --value <val> --type <string|number|bool> --output json`** *(default: `table`)*:
  - **Type-sniffing gotcha**: Without `--type`, the CLI auto-parses `--value` as JSON bool/number/string—so hex SHAs like `0123e45` or `1234e56` parse as scientific-notation floats (`Infinity`), and numeric IDs parse as numbers. Always pass explicit `--type string|number|bool`.
  - Returns the full updated flat metadata map `{...}`.
- **`multica issue metadata delete <issue-id> --key <key> --output json`** *(default: `table`)*:
  - Returns the remaining flat metadata map `{...}` (or fallback `{"deleted": true}` only if the follow-up read fails).

### Standard Super-Build Metadata Keys

| Domain | Keys & explicit `--type` |
| --- | --- |
| Slice / squad coordination | `phase` (`string`), `output_language` (`string`, e.g. `zh-CN` / `en`, inherited by child issues), `candidate_sha` (`string`), `repair_cycles_used` (`number`), `canonical_doc_id` (`string`), `dispatch_comment_id` (`string`), `expected_returns` (`number`), `last_processed_comment_id` (`string`), `last_verdict_comment_id` (`string`) |
| RSI Mandate & loop state | `autonomy_mode` (`string`: `off\|observe\|auto`), `target_branch` (`string`), `cycle` (`number`), `consecutive_autonomy_cycles` (`number`, `<= 2` in `auto`), `consecutive_no_gain` (`number`), `landed_sha` (`string`), `key_node_required` (`bool`), `last_transition` (`string`), `last_human_steer_comment_id` (`string`), `redline_paths` (`string` JSON array), `redline_digest` (`string` SHA-256) |

## 3. Sibling Overlap & Token Telemetry (`issue runs`, `issue usage`)

- **`multica issue runs <issue-id> --siblings --output json`** *(default: `table`)*:
  - `--siblings` implies `--active`, querying in-flight runs across the parent issue and all its child issues (`queued`, `dispatched`, `running`, `waiting_local_directory`), ordered running-first then newest-first, capped at **20 rows**.
  - When truncated by the 20-row cap (`X-Active-Runs-Truncated`), the CLI emits a warning on `stderr` while keeping `stdout` a valid JSON array. Advisory visibility only—does not reserve files or branches.
  - **`task_id` vs `id` gotcha**: `--siblings` rows key the run UUID as **`"task_id"`**, whereas non-`--siblings` `multica issue runs <id> [--active] --output json` keys the run UUID as **`"id"`** (and adds `"can_supplement"`, `"completed_at"`, `"error"`). Always read `row.get("task_id") or row.get("id")`:
    ```json
    [
      {
        "task_id": "<run-uuid>",
        "issue_id": "<issue-uuid>",
        "issue_identifier": "MUL-43",
        "issue_title": "[WP-2] Implement parser",
        "agent_id": "<agent-uuid>",
        "status": "running",
        "created_at": "2026-11-29T04:00:00Z",
        "started_at": "2026-11-29T04:00:02Z"
      }
    ]
    ```
- **`multica issue usage <issue-id> --output json`** *(default: `table`)*:
  - Returns aggregated issue telemetry:
    ```json
    {
      "task_count": 4,
      "terminal_task_count": 3,
      "metered_task_count": 3,
      "unreported_task_count": 0,
      "total_input_tokens": 48210,
      "total_output_tokens": 6140,
      "total_cache_read_tokens": 192000,
      "total_cache_write_tokens": 15400
    }
    ```
  - `task_count - terminal_task_count` = non-terminal runs. When `unreported_task_count > 0`, one or more terminal runs omitted telemetry, so all token totals are **lower bounds** (`>=`).

## 4. Sub-Issue Stages, Blockers, & Parking (`create`, `update`, `assign`, `status`, `children`)

- **`multica issue create`** *(default: `json`)*:
  - Key flags: `--title <str>`, `--description <str> | --description-file <cwd-path> | --description-stdin`, `--allow-external-file`, `--status <backlog|todo|...>`, `--priority <urgent|high|medium|low|none>`, `--assignee <name> | --assignee-id <uuid>`, `--parent <issue-id>`, `--stage <int >= 1>`, `--blocked-by <issue-id-or-identifier>` (repeatable), `--project <project-id>`.
  - **No `--no-start` on `create`**: Passing `--status todo` with an agent assignee starts execution immediately. Create parked or multi-node DAG children with `--status backlog` (omitting assignee on create), wire all `--blocked-by` UUIDs via `issue update --no-start`, assign via `issue assign --no-start`, and promote authorized auto-starting children to `todo` last.
- **`multica issue update <id>`** *(default: `json`)*:
  - Key flags: `--no-start` (`"suppress_run": true`), `--stage <int >= 1>`, `--parent <id|"">`, `--blocked-by <id>` (repeatable), `--remove-blocked-by <id>` (repeatable), `--description-file <path> [--description-base-revision <int64>]`.
  - Prefer `multica issue edit-description <id> --old/--old-file ... --new/--new-file ... [--replace-all]` for partial description edits.
- **`multica issue assign <id> (--to <name> | --to-id <uuid> | --unassign) [--no-start] [--output json]`** *(default: `json`)*.
- **`multica issue status <id> <status> [--no-start] [--duplicate-of <original-id>] --output json`** *(default: `table`; `--duplicate-of` requires `<status> == cancelled`)*.
- **`multica issue children <id> --output json`** *(default: `table`)*:
  ```json
  {
    "total": 3,
    "stages": [{"stage": 1, "total": 2, "done": 1, "issues": [{"id": "...", "title": "...", "status": "in_review", "stage": 1}]}],
    "unstaged": [{"id": "...", "title": "...", "status": "backlog"}]
  }
  ```

## 5. Shared Workspace Docs (`multica doc`)

- **`multica doc get <doc-id> --output <content|json>`** *(default: `json`; **`--output table` is NOT supported and exits non-zero!**)*:
  - `--output content`: Writes exact raw Markdown bytes to `stdout` (copy `--old-file` slices from here).
  - `--output json`: `{"id", "title", "folder_id", "content", "revision", "version_count", "updated_at"}`.
- **`multica doc edit <doc-id> --old/--old-file <...> --new/--new-file <...> [--replace-all] [--message <str>] --output json`** *(default: `json`)*:
  - Atomic server-side replacement; fails (`doc_edit_failed`) with nothing written if `--old` matches 0 times or >1 time without `--replace-all`.
  - **`content`-stripped response gotcha**: `doc edit` removes `"content"` from its JSON output to keep `stdout` compact, returning `{"id", "title", "folder_id", "revision", "version_count", "updated_at"}`.
- **`multica doc create --title <str> [--content-file <path>] [--folder <id>] [--message <str>] --output json`** *(default: `json`)*.
- **`multica doc list --output json`** *(default: `table`)* -> `{"folders": [...], "docs": [...]}`.
- **`multica doc search <query> [--limit 1..50] --output json`** *(default: `table`)* -> `{"docs": [...]}`.

## 6. Comments, External Files, Wakeups, & Managed Worktrees

- **`multica issue comment add <issue-id> --content-file ./reply.md [--parent <comment-id>] [--attachment <path>] [--allow-external-file] [--steer <run-id> | --steer-active] [--output json|table]`**:
  - **Required `--parent` on replies**: Comment-triggered runs must pass `--parent <trigger-comment-id>`; top-level replies are rejected.
  - **`--allow-external-file`**: Required whenever `--content-file`, `--description-file`, or `--attachment` points outside `CWD` (off by default to prevent cross-run file leakage).
  - **Live steering (`--steer`)**: Works only on active runs advertising `can_supplement: true` (`issue runs <id> --active --output json`), never on your own run, max 3 steers/run per agent (10 total), and cannot include `--attachment`.
- **`multica issue wakeup <list|get|create|update|disable|delete|checkin>`**:
  - **Full-rule replacement gotcha**: `wakeup create <issue-id>` replaces the complete wakeup configuration on that issue—always inspect `wakeup list <issue-id> --output json` first, and bound event/periodic rules with `--expires-in` / `--expires-at` (`--on-timeout end|wake`).
  - **Silent `checkin`**: Inside `every` or `cron` wakeup runs where nothing actionable changed, call `multica issue wakeup checkin <issue-id> <wakeup-id> --note "CI still running"` (<= 500 chars) so the run records timeline state and exits without posting comment noise.
- **Managed worktrees (`buildWorktreeBranchBlock` / `verifyDeliveryPoint`) & `multica repo checkout`**:
  - When a project resource uses `local_directory --execution-mode worktree`, daemon `Finalize` verifies that `HEAD` stays on the daemon-assigned task branch with the turn's base SHA in its ancestry, and sets aside uncommitted files if commits were made.
  - Never switch branches, detach `HEAD`, rebase/reset past the base SHA, or run `git stash` / `git stash pop` (shared across worktrees; use `git stash create` + `git stash apply <sha>`). Push target-branch landings via `git fetch origin <target_branch>` + task-branch merge/verify + `git push origin HEAD:<target_branch>`.
  - **Cross-runtime guardrail hooks**: Run `multica_collab.py install-git-hooks --repo <repo>` to install a self-contained `pre-push` hook + bundled `multica_collab.py` copy (resolved via `dirname "$0"`, zero hardcoded external paths) inside native `<git-common-dir>/hooks` without touching `core.hooksPath` (fails closed if a conflicting custom `core.hooksPath` is already set; inherited automatically by all linked `local_directory` worktrees across Claude/Codex/Gemini/OMP/bash), or `install-git-hooks --global` on the daemon host so `github_repo` `.repos` checkouts inherit the same guardrail. `pre-push-check` blocks protected branches (`main`/`master`/`prod*`/`release/*`), non-fast-forward pushes, and tampered locked redlines (`$MULTICA_ISSUE_ID`, automatically inheriting parent redline locks when running on a child issue). For runtimes supporting `PreToolUse` (Claude Code, Codex, OpenHands), point `PreToolUse` at `multica_collab.py guard-hook` (returns `hookSpecificOutput.permissionDecision="deny"` + exit `2` on `--no-verify`, force-push, worktree `git stash`, or `Write`/`Edit` to locked `redline_paths`).
  - **Cross-worktree RSI ledger & serialized Refinery landing**: `multica_collab.py ledger list|add` maintains an `flock`-serialized TSV ledger at `<git-common-dir>/multica-rsi-ledger.tsv` (`ts`, `issue`, `cycle`, `status`, `candidate_sha`, `landed_sha`, `metric_delta`, `hypothesis`, `note`), surfaced automatically in `preflight.ledger` so fresh runs and new `autopilot` issues immediately see prior `no-gain`/`reverted` dead ends. `multica_collab.py land --target-branch <br> --repo <dir>` serializes concurrent worktree landings via `<git-common-dir>/multica-land.lock`, runs `fetch` + clean merge (auto `merge --abort` on conflict) + `--verify-cmd` + `check-redlines` + non-force push + `ls-remote` readback (or clean `git revert [-m 1]` via `--revert <sha>`), and logs `keep`/`reverted` to the ledger.
  - `multica repo checkout <url> [--ref <branch-or-sha>] [--fresh]` checks out from the daemon's bare cache into a repo-named subdirectory; re-running without `--fresh` preserves local changes/commits and fetches remote refs.
- **Host-only operator boundaries** *(managed via host `scripts/configure_project.py`, never mutated by task agents)*: `project resource remove` outputs plain text even with `--output json`; `autopilot` mutations require member credentials, allow only `{{date}}` in `--issue-title-template`, omit `--output` on `autopilot delete` / `trigger-delete`, and redact live `webhook_token`/`webhook_url` on `autopilot get` unless `--show-secrets` is set.
