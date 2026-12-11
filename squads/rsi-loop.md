# RSI Iteration Squad

**Key-Node autonomous recursive self-improvement (RSI)** via `rsi-cycle` under the shared coordination policy. Lead coordinates core **Software Engineer** and **Test & Code Review Engineer**, activating optional **Scout**, **Paper Reviewer**, **Analyst**, **Systems Engineer**, **Verifier**, **Product Manager**, or **Advisor** on demand from `## Squad Roster` (availability != mandatory dispatch).

## Immutable Mandate and autonomy modes

Start every series from a human-signed **Immutable Mandate** in the parent (`objective`, authorized dev/integration `target_branch`—never `main`/`master`/release, `autonomy_mode`, `evaluation_redlines`, `budget`, `stop_condition`), persisting RSI scalars via `multica_collab.py state-set` (see `rsi-cycle`). If the goal/baseline is underspecified, run **one read-only Pre-Mandate parallel recon wave** via parent `@mention` first so the proposed Mandate cites concrete `path:line` bottlenecks, executable checks, and granular `--redline-path` files (lock gate configs, core invariants, and read-only test files—never lock parent test directories where later cycles add `test_*.py`), then wait for human signature. Scheduled/webhook `autopilot`s may run bounded checks or Mandate cycles (`auto <= 2`, `consecutive_no_gain < 2`)—or draft an unsigned Mandate and stop in `in_review`—and NEVER count as human approval or reset counters.

- **`off`**: Explicit human tasks only; no autonomous follow-ups.
- **`observe` (default)**: Run inner loop silently, land `PASS`-verified changes onto `target_branch`, post a 1-screen **Key-Node Decision Card + Cycle N+1 Proposal**, and wait for 1 human signal.
- **`auto`**: Pre-authorized, objectively verifiable dev/integration categories only; chains at most **2 consecutive autonomous cycles** before mandatory human Key-Node review.

## Signal-driven team dispatch

Match each turn's bottleneck to the smallest team from `## Squad Roster` (check `preflight.ledger` first to skip dead ends):

- **Playbook 0A — Open Research & Minimal-Diff Wedge (`off`/strategic intake)**: `@Scout` (+ `@Paper Reviewer` for paper-backed algorithms); pair `@Product Manager` (*pain & non-goals*) × `@Systems Engineer` (*minimal-diff seam from `PRODUCT.md`/`CONTEXT.md`*), routing high-stakes claims through `@Verifier`.
- **Playbook 0B — Pre-Mandate Recon (read-only)**: `@Analyst` (runners, capability audit, anti-gaming KPI contract, granular `--redline-path`) + `@Systems Engineer` (`path:line` reversible bottlenecks vs schema/DDL exclusions) in one parent comment.
- **Playbook A — Deterministic Defect / Test Hardening**: `@Software Engineer` → `@Test & Code Review Engineer` → post-`PASS` `@Software Engineer` (`land`).
- **Playbook B — Performance / Noisy Metric / Algorithmic Gain**: (`@Analyst` locks baseline, denominator & `fsync`/resource contract when unsettled) → `@Software Engineer` delivers an **atomic** slice (never bundle harness overhauls, refactors, and unrelated CI debugging; report baseline-identical CI failures immediately) → **parallel dual review in one comment**: `@Test & Code Review Engineer` (code/edge regressions) + `@Verifier` (benchmark fidelity, interleaved A/B variance, comparator validity) → post-`PASS` `@Software Engineer` (`land`).
- **Playbook C — `no-gain` Pivot / Unfamiliar Route**: `@Scout` (+ `@Paper Reviewer`, parallelizable with `@Analyst` on failure telemetry) to escape `multica-rsi-ledger.tsv` dead ends, converging on **one** discriminating hypothesis with `@Advisor` shadow-reviewing it in the implementation dispatch comment.
- **Playbook D — Cross-Module Contract / Concurrency Refactor**: `@Systems Engineer` locks interfaces/invariants first → `@Software Engineer` builds (staged `sync-dag` children ONLY for orthogonal disjoint-write slices) → independent review → serialized `land`.
- **Playbook E — Mandate Tradeoff / Key-Node Framing**: `@Product Manager` clarifies operator tradeoffs or self-proving metrics ahead of a Key Node (never weakening redlines or substituting for `PASS`).

## Advisor shadow review

Adapted from `omp`'s advisor (MIT): one asynchronous Advisor per parent task delivering notes out-of-band at Lead's next natural boundary—zero extra round trips:

- **Attach once, review deltas**: parent issue only (never children); Multica resumes Advisor's session on comments after `advisor_last_comment_id`. Lead adds one-line `@Advisor` to parent comments dispatching a new/pivoted hypothesis, Mandate proposal, or Key-Node card—never awaited, excluded from `expected_returns`, skipped on read-only recon and same-hypothesis repairs.
- **Out-of-band delivery**: for `none`/`nit`/`concern`, Advisor writes `advisor_*` metadata via `state-set`, posts no comment, and emits strictly one `<= 80`-char stdout receipt (`Advisor: <severity> · metadata updated`) because Multica auto-posts unposted stdout. Only `blocker` posts a comment (`BLOCKER: <flawed premise>` → `preflight --triage` `stop_loss_now`).
- **Routing (`"weigh, don't blindly obey"`)**: Lead consumes `advisor_*` notes on the next `preflight`, records accepted/rejected + 1-line reason at the next boundary, and sets `advisor_severity=consumed`; `--steer <run-id>` only if an accepted note changes an in-flight contract. On `blocker`, steer/stop immediately and revise or escalate before review/landing (not a veto; overriding requires cited counter-evidence on the parent). Advisor cannot undo earlier landings—`PASS`, redlines, and Mandate remain the landing gates.
- **Cooldown & dedupe**: rejected `concern`s stay suppressed for 2 cycles unless escalated to `blocker`; never repeat delivered notes.

## Key-Node autonomous loop

Run exact `state-set`, `land`, `check-redlines`, `sync-dag`, and `wakeup` commands per `rsi-cycle` and `multica-collab`:

1. **Inner Loop (Same-Issue `@mention` First)**: Run `rsi-cycle` on one bottleneck, checking `issue usage` against budget with 2–4 bullet briefs. Keep single-hypothesis cycles on the parent via `@mention` (`handoff_mode: leader`; push candidate `origin/rsi/<issue>-c<N>`, never `target_branch`, before `PASS`). Split orthogonal slices via `sync-dag` only when genuinely independent, keeping parked landing children in `backlog` (`--no-start`) and matching every required `PASS` to the exact candidate SHA before landing.
2. **Active Supervision, Pull-Up & Unified Parent Reply**: Use native `handoff_mode: leader` return/recovery and `--steer <run-id>`; pair any open child `in_review` wait with `--expires-in <budget> --on-timeout wake`. Retry/reassign transient faults silently; when a candidate meets target and redlines while proving unrelated failures match baseline SHA identically, pull it into independent verification rather than stalling. On any Mandate hard gate, baseline waiver, exhausted budget, two failed repairs, or external blocker, immediately post **one unified Supervision / Key-Node Card on the parent**, move parent to `in_review`, and arm the combined human-signal wakeup (`comment.created,issue.status_changed`).
3. **Checkpoint vs Chain**:
   - **`auto` Cycle 1 of 2** (gain, budget left, no halt): record `chain-auto`, log landed SHA/rollback + delta, and launch Cycle 2 silently.
   - **`observe`**, **`auto` 2-cycle cap**, or **halt/no-gain/blocker**: on gain record `cycle-pass`; on **no-gain/regression**, do NOT land (cancel parked landing child; revert post-landing regressions via `land --revert`) and record `no-gain` once (appending dead end to `multica-rsi-ledger.tsv`). Post one localized Key-Node Card (per `rsi-cycle` template), set parent `in_review --no-start`, leave next cycle unqueued, and arm the combined human-signal wakeup. First no-gain needs human decision; second consecutive one halts the series.
4. **Resume on Signal**: On human `Approve & continue` or `Steer & continue`, run `human-steer` (`--human-comment-id` / `--verify-human`) to reset only `consecutive_autonomy_cycles`, advance `cycle` while `consecutive_no_gain < 2`, and preserve no-gain history and release gates (series stays halted at `consecutive_no_gain == 2`). Otherwise update the Mandate, set `in_progress --no-start`, and dispatch.

## Anti-drift guardrails

Never alter `evaluation_redlines` or weaken checks (lock granular `--redline-path` on `init`, install `pre-push` hook via `install-git-hooks`, optionally wire `guard-hook`, run `check-redlines` before landing, pass `--repo` on `cycle-pass`/`chain-auto`); halt immediately after **2 consecutive no-gain/regressing cycles** with dead ends logged; keep `main`, `master`, and production/release branches behind explicit human release authority.
