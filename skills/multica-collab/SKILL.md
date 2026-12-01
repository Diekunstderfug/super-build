---
name: multica-collab
description: Persist shared artifacts across ephemeral Multica worktrees, sequence staged or DAG sub-issues, track per-issue KV state and token/run telemetry, and land verified Git changes safely on managed task branches. Use when running on Multica with workspace docs, sub-issue stages/blockers, sibling overlap checks, RSI/delivery metadata, wakeups, or managed worktrees—complementing multica-platform.
---

# Collaborate safely on Multica 0.13.0+

Complement `multica-platform` with ephemeral-worktree artifact persistence, staged/DAG child gating, per-issue KV metadata and telemetry, and managed task-branch Git landing. Consult [references/cli-primitives.md](references/cli-primitives.md) for exact JSON schemas and edge cases, and prefer [scripts/multica_collab.py](scripts/multica_collab.py) over ad-hoc shell glue.

## Artifact persistence & primitive selection

| Need | Multica `0.13.0` primitive | Persistence & safety rule |
| --- | --- | --- |
| Living shared PRD, Mandate, design brief, or inquiry/review ledger | `multica doc get <id> --output content` + `multica doc edit <id> --old-file ... --new-file ...` | Survives isolated worktrees; cite `<doc-id>` + `revision` and store `canonical_doc_id` in metadata (`--output table` is invalid on `doc get`; `doc edit` strips `content` from JSON stdout). |
| Code, tests, scripts, benchmarks, or repo-versioned docs | Committed & pushed Git files | Uncommitted files in `--execution-mode worktree` or `multica repo checkout` vanish across specialist runs; daemon `Finalize` sets aside uncommitted files whenever commits exist. |
| Human-readable issue state table or checklist | `multica issue edit-description <id> --old ... --new ...` (`--old-file` / `--new-file`) | Live-safe partial replacement; avoid full-body `issue update --description-file` unless reconciled with `--description-base-revision`. |
| Machine-readable coordination & RSI scalars | `multica issue metadata` via [scripts/multica_collab.py](scripts/multica_collab.py) | Always pass `--type string\|number\|bool` (`metadata get` emits a bare JSON scalar; omitting `--type` float-sniffs hex SHAs like `0123e45`). |
| Ordered child waves vs cross-slice prerequisites | `--parent <id> --stage <N>` (`N >= 1`) vs `--blocked-by <id>` / `--remove-blocked-by <id>` | `--stage` builds ordered barrier waves; `--blocked-by` enforces cross-slice DAG edges (`issue update --no-start` updates blockers without starting runs). |

## Sequencing, telemetry, and wakeup guardrails

- **Checkpoint hold vs auto-advance**: `--status todo` auto-starts Stage `N+1` when Stage `N` closes; `--status backlog` holds children behind human, scope, or Lead `PASS` review (`issue create` has **no** `--no-start`—create parked children in `backlog`, then run `multica issue assign <id> --to-id <uuid> --no-start`). **Stage/blocker closure sequences execution (`in_review`/`done`), never independent reviewer `PASS`.**
- **Autopilot boundary**: Scheduled or webhook `autopilot` triggers execute bounded Mandate observations or pre-authorized cycles (`auto <= 2`, `no_gain < 2`) and never count as human Key-Node, scope, or release approval.
- **Sibling overlap & token telemetry**: Before mutating shared paths or branches, inspect `multica issue runs <id> --siblings --output json` (advisory 20-row cap; run UUID field is `task_id`; truncation warns on `stderr`—never merge `2>&1` into `--output json`). Track burn via `multica issue usage <id> --output json`, treating token totals as `>=` lower bounds whenever `unreported_task_count > 0`.
- **Replies, external files, & wakeups**: Comment-triggered runs must reply under `--parent <trigger-comment-id>`; pass `--allow-external-file` only for vetted paths outside `CWD`; pass `--steer <task_id>` only when `can_supplement: true` in `issue runs <id> --active --output json` (no attachments). `multica issue wakeup create` replaces the **entire** wakeup rule on that issue (check `wakeup list` first); end no-op `every`/`cron` checks silently via `multica issue wakeup checkin <issue-id> <wakeup-id> --note "..."`.

## Managed worktree Git safety

- In `local_directory --execution-mode worktree` (`verifyDeliveryPoint`), keep `HEAD` on the daemon-assigned task branch containing the turn's start SHA: **never** checkout/switch branches (`main` or `<target_branch>`), detach `HEAD`, rebase/reset/squash past the base SHA, or run `git stash` / `git stash pop` (the stash list is shared across worktrees; use a commit or `git stash create` + `git stash apply <sha>`).
- For authorized direct verified landing onto a dev/integration `<target_branch>` (never `main`, `master`, `prod*`, or `release/*` without explicit release authority): run `git fetch origin <target_branch>`, merge and verify `origin/<target_branch>` cleanly on the task branch without rewriting past the base SHA, push with `git push origin HEAD:<target_branch>`, and verify remote `HEAD` via `git ls-remote origin refs/heads/<target_branch>`—or operate inside a `multica repo checkout <url> [--ref <target_branch>]` subdirectory (never `--fresh` over unpushed commits).

## Deterministic helper (`scripts/multica_collab.py`)

Run [scripts/multica_collab.py](scripts/multica_collab.py) (`--workspace-id <id>` and `--profile <name>` optional when daemon env is active):
- **Standard metadata keys**:
  - Delivery, review & callback index: `phase` (`string`), `candidate_sha` (`string`), `repair_cycles_used` (`number`), `canonical_doc_id` (`string`), `dispatch_comment_id` (`string`), `expected_returns` (`number`), `last_processed_comment_id` (`string`), `last_verdict_comment_id` (`string`).
  - RSI loop: `autonomy_mode` (`off|observe|auto`), `target_branch` (`string`), `cycle` (`number`), `consecutive_autonomy_cycles` (`number`, `<= 2` in `auto`), `consecutive_no_gain` (`number`), `landed_sha` (`string`), `key_node_required` (`bool`).
- **Preflight**: `python3 -B <skill_dir>/scripts/multica_collab.py preflight --issue <id> [--repo <dir> | --no-git] [--triage [--dispatch-comment <id>] [--expected-returns <N>]]` — concurrently reads issue status, metadata, `children` summary, `runs --siblings` overlap (`task_id` + truncation), `usage` lower-bound telemetry, local Git hygiene (skipped with `--no-git`), and optional `--triage` callback summary (`no_action_wait|stop_loss_now|adjudicate_now|already_processed` without dumping full comment prose).
- **Read state**: `python3 -B <skill_dir>/scripts/multica_collab.py state-get --issue <id> [--key <key>]` — reads the flat metadata map or a single typed scalar.
- **Write / transition state**: `python3 -B <skill_dir>/scripts/multica_collab.py state-set --issue <id> [--set key=val ...] [--rsi-transition init|chain-auto|key-node|human-steer|no-gain] [--autonomy-mode off|observe|auto] [--target-branch <br>] [--landed-sha <sha>] [--canonical-doc-id <id>] [--dry-run]` — enforces `--type`, rejects protected `target_branch` names (`main`, `master`, `prod*`, `production*`, `release/*`), caps `auto <= 2`, sets `key_node_required`, and on `human-steer` resets only `consecutive_autonomy_cycles = 0` while preserving `consecutive_no_gain`.
- **Sync staged/DAG sub-issues**: `python3 -B <skill_dir>/scripts/multica_collab.py sync-dag --parent <id> --spec <json-file> [--apply]` — validates unique keys, `stage >= 1`, `status in {backlog, todo}`, and acyclic `blocked_by` (`--dry-run` default), then idempotently creates/updates children and wires resolved `--blocked-by <uuid> --no-start` edges:
  ```json
  {
    "packages": [
      {"key": "wp-1", "title": "[WP-1] Define contract", "stage": 1, "status": "todo", "assignee_id": "<uuid>"},
      {"key": "wp-2", "title": "[WP-2] Deliver slice", "stage": 2, "status": "backlog", "blocked_by": ["wp-1"], "assignee": "Software Engineer"}
    ]
  }
  ```
  Unknown spec or package fields reject the entire plan before any writes. For matched children, only live `backlog` and `todo` statuses can be changed; preview and apply report the retained status for other workflow states.
