---
name: rsi-cycle
description: Run bounded, key-node recursive self-improvement (RSI) cycles under a human-signed Immutable Mandate using real operational signals, independent verification, and verified dev/integration branch landing. Use for multi-cycle self-improvement of workflows, tooling, tests, or authorized codebases with Key-Node human continuation; use deliver-slice for one-off slice delivery.
---

# Run a bounded RSI iteration cycle

Maximize verified progress per unit of human attention (**Attention Budget**: speak only when human judgment is needed): inside a signed Mandate, observe real signals, test one hypothesis, verify independently against redlines, land directly onto the authorized dev/integration branch, and report a 1-screen Key-Node card + next-cycle proposal.

## Require a signed Immutable Mandate

Never start Cycle 1 until the human signs an **Immutable Mandate** defining (propose and wait if any field is missing/unsigned; workers may never alter `evaluation_redlines` or `target_branch` without human re-signing):
- **Objective & scope**: authorized improvement domain (system, workflow, tooling, tests, or codebase).
- **Target branch**: explicitly authorized dev or milestone integration branch (never `main`, `master`, or production/release branches without explicit release authority, regardless of remote branch protection).
- **Autonomy mode**:
  - `off`: run only explicit human-assigned tasks; propose no autonomous follow-ups.
  - `observe` *(default)*: run the inner loop silently, land `PASS`-verified changes on `target_branch`, post [the Key-Node decision card](templates/key-node-card.md) + Cycle N+1 proposal, and wait for human signal (`Approve & Continue` / `Steer & Continue` / `Pause/Stop`).
  - `auto`: allowed ONLY for explicitly pre-authorized, objectively verifiable categories on dev/integration branches; chains at most **2 consecutive autonomous cycles** (or any stricter Mandate/platform ceiling) before mandatory human Key-Node review.
- **Evaluation redlines**: baseline metrics, suites, and safety/review invariants workers MUST NOT weaken, delete, or redefine.
- **Budget & stop condition**: compute/time/run/token ceiling (tracking objective telemetry such as `multica issue usage --output json` when available, honoring `unreported_task_count > 0` as a lower bound) and halt rules.

## Six-step cycle

1. **Observe real signals**: Pull objective bottlenecks from recent logs, failed/stalled runs, sibling/autopilot run history, CI, profiling/benchmarks, review defects, or user feedback—never invent hypothetical issues when live signals exist.
2. **Diagnose & hypothesize (1 per cycle)**: Isolate root cause (infra/env, tooling/MCP, workflow/prompts, or code) and commit to **one hypothesis** with baseline metric, expected gain, verification plan, and rollback.
3. **Execute & verify independently**: Check active sibling runs (`multica issue runs <id> --siblings --output json` via `multica-collab` when coordinated) before overlapping branch/path edits, and build in an isolated git branch/worktree or `multica repo checkout` subdirectory using required engineering/review skills; independent `PASS` MUST check unmodified Mandate redlines and compare before/after honestly (preserving negative/no-gain outcomes).
   On Multica, keep dependent landing work in `backlog` until Lead reads the independent reviewer's final verdict for the current candidate SHA (`multica issue get <review> --output json` and `multica issue comment list <review> --full --output json`). A cancelled review or stage wakeup does not authorize promotion or push.
4. **Land verified change**: After independent `PASS` and green checks, fetch `git fetch origin <target_branch>` and integrate cleanly onto `target_branch` via Git (never `--force`; never `main`, `master`, or production/release branches without explicit release authority regardless of remote branch protection): in a Multica-managed task worktree (`execution_mode=worktree`), keep `HEAD` on the daemon-assigned task branch without rebasing/resetting past the turn's base SHA or running `git stash`, integrate/verify cleanly on the task branch (or inside a `multica repo checkout` subdirectory), and push via `git push origin HEAD:<target_branch>`; in standard checkouts, fast-forward or non-destructive merge onto `target_branch` (running a post-merge sanity check if merged) and push. Verify remote HEAD (`git ls-remote`), and log landed SHA + rollback (`git revert <sha>`, or `git revert -m 1 <merge-sha>` for merge commits). Fall back to an MR (preferring native Git review push such as Codeup AGit v2 over external MCP) ONLY if remote branch protection rejects push or the Mandate requires MR review.
5. **Checkpoint vs chain**: Persist scalar cycle state (`cycle`, `autonomy_mode`, `consecutive_autonomy_cycles`, `consecutive_no_gain`, `landed_sha`, `canonical_doc_id`) in the canonical iteration record or `multica issue metadata` (`multica-collab` when bound), updating living Mandate/iteration docs surgically in one canonical repo-tracked file or shared workspace doc (`multica doc get/edit` cited by doc ID + revision, or `multica issue edit-description`—never stranding uncommitted state in an ephemeral worktree):
   - **`auto` Cycle 1 of 2** (positive gain, budget left, no halt trigger): log Cycle 1 SHA/rollback + delta in the iteration record/metadata and launch Cycle 2 silently.
   - **`observe`**, **`auto` 2-cycle cap**, or **any halt/no-gain/blocker**: post one [Key-Node decision card](templates/key-node-card.md) (SHA + rollback, before/after table, checks/usage burn, blind spots, Cycle N+1 signal/hypothesis/checks/budget/stop rule). On the first no-gain or regression, record `--rsi-transition no-gain` with `multica-collab`, set `multica issue status <parent> in_review --no-start`, and leave the next cycle unqueued.
6. **Resume on human signal**: For an explicit continue or steer on the pending decision, use `--rsi-transition human-steer`; preserve `consecutive_no_gain`, failed hypotheses and release gates. After two consecutive no-gain cycles the series stays halted, even after steer. Scheduled/webhook `autopilot` may observe signals or run cycles within an active signed Mandate and its cap; it cannot release a pending checkpoint, reset counters, authorize release, or start unsigned work.

## Anti-drift guardrails

- **No metric gaming**: Never drop assertions, lower coverage/quality bars, widen exclusions, or mock required checks.
- **Non-convergence & blocker halt**: Escalate immediately at a Key Node after **2 consecutive no-gain or regressing cycles** (or stricter Mandate bound), budget exhaustion, or unrecoverable external blockers (e.g., expired OAuth login, unresolvable branch protection).
- **Dead-end memory & release gate**: Log failed/reverted hypotheses so later cycles never repeat them; keep `main`, `master`, production rollout, and irreversible schema/data migrations strictly behind explicit human release authority (never overridden by a 1-line steer).
