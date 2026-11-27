---
name: rsi-cycle
description: Execute bounded, key-node recursive self-improvement (RSI) cycles anchored to an immutable human Mandate, real operational signals, independent verification, and direct verified branch landing. Use for iterative self-improvement of workflows, tooling, tests, or authorized codebases where the human reviews Key Nodes and triggers continuation.
---

# Run a bounded RSI iteration cycle

Maximize useful verified progress per unit of human attention (**Attention Budget**: speak only when human judgment is required). Inside a signed Mandate, agents observe signals, form one focused hypothesis, implement, verify independently, land directly onto the authorized dev/integration branch, and return a 1-screen Key-Node decision card with a concrete next-cycle proposal.

## Anchor to an Immutable Mandate and autonomy mode

Never start an iteration cycle without an explicit human-signed **Immutable Mandate** specifying:
- **Objective & scope**: what class of system, workflow, or codebase improvements is authorized.
- **Target branch**: explicitly authorized development or milestone integration branch (never `main`, `master`, or any production/release branch without explicit release authority, regardless of whether remote branch protection is enabled).
- **Autonomy mode**:
  - `off`: execute only explicit human-assigned tasks; propose no autonomous follow-up cycles.
  - `observe` *(default)*: complete the inner loop autonomously, land verified work onto `target_branch`, pause at the Key Node with [the Key-Node decision card](templates/key-node-card.md) + next-cycle proposal, and wait for human signal (`Approve & Continue` / `Steer & Continue` / `Pause/Stop`).
  - `auto`: permitted ONLY for explicitly pre-authorized, objectively verifiable categories on dev/integration branches; may chain at most **2 consecutive autonomous cycles** (or any stricter Mandate/runtime loop-protection ceiling) before mandatory human Key-Node review.
- **Evaluation redlines**: baseline metrics, test suites, and safety/review invariants that workers MUST NOT weaken, delete, or redefine.
- **Budget & stop condition**: compute/time/run ceiling and explicit halt criteria.

If any Mandate field is absent or unsigned, propose the Mandate and wait for human sign-off before Cycle 1. Workers cannot alter `evaluation_redlines` or `target_branch`; any change requires human re-signing.

## Six-step iteration cycle

1. **Observe (real operational signals)**: Gather objective bottlenecks from recent run logs, failed/stalled tasks, CI results, benchmark/profiling data, review defect history, or user feedback. Never invent hypothetical problems when real signals exist.
2. **Diagnose & Hypothesize (one bottleneck per cycle)**: Isolate root cause (environment/infra vs tooling/MCP vs workflow/prompts vs target code). Commit to **one concrete hypothesis** per cycle with baseline measurement, expected improvement, verification plan, and rollback strategy.
3. **Execute & Independently Verify**: Implement inside an isolated branch/worktree using the required engineering/review methods. Independent verification (`PASS`) MUST evaluate against the Mandate's unmodified redlines and compare before/after measurements honestly (valid negative or no-gain results are preserved, never disguised).
4. **Land Verified Change**: Once independent `PASS` is recorded and checks pass, land cleanly onto the authorized `target_branch` via Git (fast-forward or non-destructive merge, never `--force`), run a post-merge sanity check if merged, push, and read back remote HEAD (`git ls-remote`). Record the exact landed SHA and rollback command (`git revert <sha>`, or `git revert -m 1 <merge-sha>` if landed via merge commit). Fall back to creating an MR (preferring native Git review push such as Codeup AGit v2 over external MCP) ONLY if remote branch protection rejects direct push or the Mandate requires MR review.
5. **Checkpoint vs Next Autonomous Cycle**:
   - In **`auto` mode on Cycle 1 of 2** with positive progress, remaining budget, and no halt trigger: record Cycle 1's landed SHA/rollback and evidence delta in the iteration log and proceed directly to Cycle 2 without interrupting the human.
   - In **`observe` mode**, upon reaching the **`auto` 2-cycle cap**, or on **any halt/no-gain/blocker trigger**: post one concise [Key-Node decision card](templates/key-node-card.md) containing landed SHA + rollback, before/after evidence, remaining risks/blind spots, and **Cycle N+1 Proposal** (signal, single hypothesis, verification method, budget, stop rule). Keep internal step chatter out of the Key-Node card.
6. **Continue on Human Signal**: At a Key Node, wait silently for one human confirmation or short steering note (`Approve` / 1-line steer / `Stop`). Incorporate any steer into Cycle N+1's Mandate, resetting ONLY the consecutive autonomous cycle count (preserving no-gain history, failed hypotheses, and `main`/`master`/production release boundaries), and resume immediately without requesting a fresh specification.

## Anti-drift and safety guardrails

- **No metric gaming**: Never delete failing assertions, lower quality/coverage thresholds, widen exclusions, or substitute mock passes for required checks to fake improvement.
- **Halt on non-convergence**: Stop immediately and escalate at a Key Node after **2 consecutive no-gain or regressing cycles** (or any stricter Mandate stop condition), budget exhaustion, or any unrecoverable external blocker (e.g., expired OAuth login, unresolvable branch protection).
- **Preserve negative evidence**: Record failed hypotheses and reverted experiments in the cycle index so later cycles do not repeat dead ends.
- **Release boundary stays human**: Direct landing applies strictly to authorized dev/integration branches; `main`, `master`, production rollout, and irreversible schema/data migrations remain gated by explicit human release authority (a 1-line steer never overrides this without explicit release authorization).
