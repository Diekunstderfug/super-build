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
- **Evaluation redlines**: baseline metrics, suites, and safety/review invariants workers MUST NOT weaken, delete, or redefine (when redline test/eval files live in the repo, lock their baseline SHA-256 on `init` via `multica_collab.py state-set --rsi-transition init --redline-path <relpath> ... --repo <dir>`; re-locking requires human-verified `human-steer`).
- **Budget & stop condition**: compute/time/run/token ceiling (tracking objective telemetry via `multica-collab` preflight, honoring `unreported_task_count > 0` as a lower bound) and halt rules.

## Six-step cycle

1. **Observe real signals**: Pull objective bottlenecks from recent logs, failed/stalled runs, sibling/autopilot run history, CI, profiling/benchmarks, review defects, or user feedback—never invent hypothetical issues when live signals exist.
2. **Diagnose & hypothesize (1 per cycle)**: Isolate root cause (infra/env, tooling/MCP, workflow/prompts, or code) and commit to **one hypothesis** with baseline metric, expected gain, verification plan, and rollback.
3. **Execute & verify independently**: Run `multica-collab` preflight before overlapping branch/path edits, build in an isolated branch/worktree, and verify unmodified Mandate redlines honestly (preserving negative/no-gain outcomes). On Multica, keep dependent landing work in `backlog` until Lead reads the independent reviewer's final verdict for the current candidate SHA (`issue get` + `issue comment list --full`); a cancelled review or stage wakeup never authorizes promotion or push.
4. **Land verified change**: After independent `PASS` and green checks, integrate and push directly onto `target_branch` per `multica-collab` managed-worktree Git safety rules (never `--force`; never `main`, `master`, or production/release branches without explicit release authority; verify remote HEAD via `git ls-remote` and log landed SHA + `git revert` rollback). Fall back to an MR (preferring native Git review push such as Codeup AGit v2 over external MCP) ONLY if branch protection rejects push or the Mandate requires MR review.
5. **Checkpoint vs chain**: Persist scalar RSI state (`cycle`, `autonomy_mode`, `consecutive_autonomy_cycles`, `consecutive_no_gain`, `landed_sha`, `canonical_doc_id`) via `multica-collab state-set` and update living Mandate/iteration docs in one canonical repo-tracked file or shared `multica doc`:
   - **`auto` Cycle 1 of 2** (positive gain, budget left, no halt trigger): record `--rsi-transition chain-auto --landed-sha <sha>` via `multica-collab`, log Cycle 1 SHA/rollback + delta, and launch Cycle 2 silently.
   - **`observe`**, **`auto` 2-cycle cap**, or **any halt/no-gain/blocker**: on positive gain record `--rsi-transition cycle-pass --landed-sha <sha>` (resetting `consecutive_no_gain = 0` while keeping `key_node_required = true` in `observe` or at the `auto` cap); on the first no-gain or regression record `--rsi-transition no-gain` with `multica-collab`; then post one [Key-Node decision card](templates/key-node-card.md) (SHA + rollback, before/after table, checks/usage burn, blind spots, Cycle N+1 signal/hypothesis/checks/budget/stop rule), set `multica issue status <parent> in_review --no-start`, and leave the next cycle unqueued.
6. **Resume on human signal**: For an explicit continue or steer on the pending decision, use `--rsi-transition human-steer` (passing `--human-comment-id <cid>` or `--verify-human` when triggered by a human comment); this resets only `consecutive_autonomy_cycles = 0`, advances `cycle` when resuming from a completed/checkpointed cycle while `consecutive_no_gain < 2`, and preserves `consecutive_no_gain`, failed hypotheses, and release gates. After two consecutive no-gain cycles the series stays halted, even after steer. Scheduled/webhook `autopilot` may observe signals or run cycles within an active signed Mandate and its cap; it cannot release a pending checkpoint, reset counters, authorize release, or start unsigned work.

## Anti-drift guardrails

- **No metric gaming**: Never drop assertions, lower coverage/quality bars, widen exclusions, or mock required checks; when `redline_paths`/`redline_digest` are locked on the parent issue, run `multica_collab.py check-redlines --issue <parent> --repo <dir>` before landing and pass `--repo <dir>` on `cycle-pass`/`chain-auto` so any modified, missing, symlinked, or added redline file fails closed.
- **Non-convergence & blocker halt**: Escalate immediately at a Key Node after **2 consecutive no-gain or regressing cycles** (or stricter Mandate bound), budget exhaustion, or unrecoverable external blockers (e.g., expired OAuth login, unresolvable branch protection).
- **Dead-end memory & release gate**: Log failed/reverted hypotheses so later cycles never repeat them; keep `main`, `master`, production rollout, and irreversible schema/data migrations strictly behind explicit human release authority (never overridden by a 1-line steer).
