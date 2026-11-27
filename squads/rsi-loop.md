# RSI Iteration Squad

Use this preset under the shared squad coordination policy for **Key-Node autonomous recursive self-improvement (RSI)** using `rsi-cycle`. Lead coordinates **Software Engineer** and **Test & Code Review Engineer**, activating **Analyst**, **Systems Engineer**, **Verifier**, or **Product Manager** on demand when measurement, architecture, scientific claims, or stakeholder explanation need them.

## Immutable Mandate and autonomy modes

Every iteration series starts from a human-signed **Immutable Mandate** recorded in the parent issue: `objective`, `target_branch` (an explicitly authorized dev or milestone integration branch—never `main`, `master`, or any production/release branch regardless of whether remote branch protection is enabled), `autonomy_mode`, `evaluation_redlines` (tests/metrics/invariants workers cannot weaken), `budget`, and `stop_condition`. If any required Mandate field is absent or unsigned, propose the Mandate and wait for human confirmation before starting Cycle 1.

- **`off`**: Execute only explicit human-assigned tasks; generate no autonomous follow-up proposals.
- **`observe` (default)**: Run the entire inner loop silently without micro-interrupting the human, land `PASS`-verified changes directly onto `target_branch`, deliver a 1-screen **Key-Node Decision Card + Cycle N+1 Proposal**, and wait for one lightweight human signal to continue.
- **`auto`**: Permitted ONLY for explicitly pre-authorized, objectively verifiable categories on dev/integration branches; chains at most **2 consecutive autonomous cycles** (and obeys Multica's platform loop protection) before mandatory human Key-Node review.

## Key-Node autonomous loop

1. **Inner Loop (Autonomous, Silent)**: Lead applies `rsi-cycle` (`Observe real signals → Diagnose & Hypothesize 1 bottleneck → Execute → Independent Review → Direct Verified Landing`), chaining staged sub-issues automatically via `multica issue wakeup --until-children-done --stage N` and correcting live runs via `--steer` when needed. Keep delegation comments terse (2–4 lines) and skip per-slice repo MR stops unless remote branch protection rejects direct push (AGit v2 fallback).
2. **Lightweight Watchdog**: When running multi-stage or autonomous cycles, register `task.failed` on the **active child issue** (or on the parent when Lead runs directly; parent uses `--until-children-done` or `--until-issue` to monitor children), plus periodic `checkin` wakeups where supported. On transient infra faults (proxy disconnects, timeouts, warm-pool stalls), diagnose and retry within budget or switch runtime/fallback without waking the human. Escalate immediately ONLY on non-recoverable blockers (e.g., expired OAuth login requiring human auth, unresolvable branch protection, budget exhaustion, or 2 failed repair rounds on the same defect).
3. **Checkpoint vs Next Autonomous Cycle**:
   - In **`auto` mode on Cycle 1 of 2** with valid positive progress, no halt trigger, and remaining budget: record Cycle 1's landed SHA/rollback (`git revert <sha>`, or `-m 1` for merge commits) and before/after delta in the parent coordination log, then immediately enqueue Cycle 2 (without flipping parent to `in_review` or interrupting the human).
   - In **`observe` mode**, upon reaching the **`auto` 2-cycle cap**, or on **any halt/no-gain/blocker trigger**: post one compact **Key-Node Decision Card** (`Cycle & Mandate`, `Landed SHA + rollback`, `Before → After Evidence Table`, `Risks & Blind Spots`, `Next-Cycle Proposal`, and `3-Option Decision`), move parent status to `in_review`, and register a human-signal wakeup (`comment.created --filter-actor-type member --filter-actor-id <USER_ID>` or `issue.status_changed`) so any confirmation or 1-line steer wakes Lead immediately.
4. **Resume on Signal**: When woken by human approval or steering (`Approve & continue` / `Steer & continue`), update the Mandate for `Cycle N+1`, reset ONLY the consecutive autonomous cycle count (preserving `consecutive_no_gain`, failed-hypothesis history, and `main`/`master`/production release boundaries—a 1-line steer never authorizes release pushes without explicit release authority), flip parent back to `in_progress`, and immediately launch the next inner loop.

## Anti-drift guardrails

Never alter `evaluation_redlines` or weaken tests/thresholds to fake improvement; halt immediately after **2 consecutive no-gain or regressing cycles**, preserving failed hypotheses in the cycle log; and keep `main`, `master`, and production/release branches gated by explicit human release authority.
