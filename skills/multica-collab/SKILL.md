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
  - Delivery, review & callback index: `phase` (`string`), `output_language` (`string`, e.g. `zh-CN`/`en`, inherited by child issues), `candidate_sha` (`string`), `repair_cycles_used` (`number`), `canonical_doc_id` (`string`), `dispatch_comment_id` (`string`), `expected_returns` (`number`), `last_processed_comment_id` (`string`), `last_verdict_comment_id` (`string`).
  - RSI loop: `autonomy_mode` (`off|observe|auto`), `target_branch` (`string`), `cycle` (`number`), `consecutive_autonomy_cycles` (`number`, `<= 2` in `auto`), `consecutive_no_gain` (`number`), `landed_sha` (`string`), `key_node_required` (`bool`), `last_transition` (`string`), `last_human_steer_comment_id` (`string`), `redline_paths` (`string` JSON array), `redline_digest` (`string` SHA-256).
- **Preflight**: `python3 -B <skill_dir>/scripts/multica_collab.py preflight --issue <id> [--repo <dir> | --no-git] [--triage [--dispatch-comment <id>] [--expected-returns <N>]]` — concurrently reads issue status, metadata, adaptive `language` (`output_language` from metadata, parent inheritance, code-stripped prose detection, or `zh-CN` default), `children` summary, `runs --siblings` overlap (`task_id` + truncation), `usage` lower-bound telemetry, local Git hygiene and locked-redline status (skipped with `--no-git`), and optional `--triage` callback summary (`no_action_wait|stop_loss_now|adjudicate_now|already_processed` without dumping full comment prose).
- **Read state**: `python3 -B <skill_dir>/scripts/multica_collab.py state-get --issue <id> [--key <key>]` — reads the flat metadata map or a single typed scalar.
- **Write / transition state**: `python3 -B <skill_dir>/scripts/multica_collab.py state-set --issue <id> [--set key=val ...] [--rsi-transition init|cycle-pass|chain-auto|key-node|human-steer|no-gain] [--autonomy-mode off|observe|auto] [--target-branch <br>] [--landed-sha <sha>] [--canonical-doc-id <id>] [--output-language <tag>] [--verify-human | --human-comment-id <cid>] [--redline-path <relpath> ...] [--repo <dir>] [--dry-run]` — enforces `--type`, rejects protected `target_branch` names (`main`, `master`, `prod*`, `production*`, `release/*`), blocks direct `--set` or `init` resets of guarded RSI counters/redlines, caps `auto <= 2`, locks `--redline-path` SHA-256 digests on `init` (re-lock requires `human-steer` + `--verify-human`/`--human-comment-id`), requires intact `--repo` redlines on `cycle-pass`/`chain-auto` when locked, resets `consecutive_no_gain = 0` only on verified positive-gain `cycle-pass`/`chain-auto`, and resets only `consecutive_autonomy_cycles = 0` on `human-steer`.
- **Verify locked redlines**: `python3 -B <skill_dir>/scripts/multica_collab.py check-redlines --issue <id> [--repo <dir>] [--require-configured]` — fails closed on modified, missing, symlinked, or extra files under locked `redline_paths` (child issues automatically inherit locked redlines from `parent_issue_id`).
- **Guardrail hooks (headless `PreToolUse` + Git `pre-push`)**: `python3 -B <skill_dir>/scripts/multica_collab.py guard-hook [--repo <dir>] [--issue <id>] [--redline-path <relpath> ...] [--allow-dir <relpath> ...] [--worktree]` — reads `PreToolUse` JSON on `stdin` and hard-denies (`permissionDecision: "deny"`, exit `2`) dangerous shell/Git commands (`--no-verify`, force-push, protected branches, `git reset --hard`, `git clean -f`, worktree `git stash`, catastrophic `rm -rf`) and edits to locked redlines (inheriting from `parent_issue_id`) or outside `--allow-dir`. Run `install-git-hooks --repo <dir>` (bundles `multica_collab.py` beside `pre-push` in native `<git-common-dir>/hooks` using `dirname "$0"`—zero hardcoded paths, zero `core.hooksPath` edits, zero untracked files) or `install-git-hooks --global` (for daemon hosts using `github_repo` `.repos` checkouts) to install the cross-runtime Git `pre-push` guardrail (`pre-push-check`).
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
