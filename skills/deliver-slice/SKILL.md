---
name: deliver-slice
description: Implement, verify, and land a bounded software increment against inspected requirements, design, and readiness gates. Use for bug fixes, features, quick MVPs, refactors, and release preparation—reopening design when implementation evidence contradicts it.
---

# Deliver a reliable increment

Bound commitment size without shallow investigation, arbitrary file-count minimization, or locking onto the first plausible design: inspect reality, converge on evidence, and reopen design when observations contradict it.

## Establish problem, mode, and gates

Inspect the task, repo instructions, code, and runtime evidence to separate underlying need from proposed solutions. Reproduce defects when possible (else record the reproduction gap), carry research claims/conditions/limits into research-derived briefs, and trace entry points through state, persistence, dependencies, and consumers—separating documented contracts from inferred behavior, recording correctness assumptions, and progressing unaffected work when open questions block only downstream steps.

Before editing, verify caller requirements, design/roadmap revisions, accepted scope, upstream gates (valid inspected issues/designs/code contracts satisfy gates; titles, author `"done"`, or wrong-scope `PASS` do not), and whether work authorizes code, design, or a spike:
- **Checkpoints & mode fit**: Honor reserved human scope/roadmap/milestone checkpoints separately from technical `PASS` (reuse documented approvals; stop at the next human checkpoint). Tiny corrections inherit valid contracts; **Quick MVP tests** run isolated prototype code under a compact brief and stop at the demo + next decision; durable changes, migrations, and consequential operating shifts require matching requirements and design. Build missing basis within authority or return the gap; keep spikes under labeled assumptions without presenting them as accepted MVPs or release-ready code.

## Explore, implement, and test

When cause, interface, or structure is uncertain, use [engineering-design.md](references/engineering-design.md) to compare credible options across user value, correctness, compatibility, failure behavior, changeability, and cost (smaller diffs are not inherently better). Before overlapping branch/path edits or budget-bound turns, run `multica-collab` preflight (`runs --siblings` + `usage` lower bounds), stay inside the assigned increment/brief, preserve valid decisions/evidence on replans, and never self-expand scope via optional hardening.

Align contracts, invariants, failure handling, and end-to-end user/system-path tests (beyond isolated helpers). Regressions must fail on the original bug and pass on the fix without locking in incidental internals. Plan checks with [verification.md](references/verification.md), updating coverage as branches/states change; reopen design/acceptance—not just tests—when tests expose flawed assumptions or alter supported inputs, performance, data semantics, or recovery, and never trade away a required quality target for functional `PASS`.

## Review, repair, and land

Self-check diff, changed paths, boundaries, failure modes, and regressions, and **commit the verified candidate on the task branch before handing off to independent review** so review targets a fixed SHA rather than a dirty tree (keep ordinary edit/test loops inside the author step; author suites != independent approval; solo requests never auto-spawn squads). Pass the reviewer exact candidate SHA, objective, criteria, executed checks, limits, unchecked areas, and prior findings. Blocking findings state evidence, consequence, owner, and closure check; non-blocking ideas stay optional.

Repair consolidated findings by shared cause, preserving finding IDs, prior attempts, and check evidence while re-running affected regressions. Track the assignment's **total repair-cycle allowance** separately from its same-problem limit and stop rule without inventing fixed counters or extra dispatch chains (**new findings never reset total allowance**; ordinary edit/test loops, exploration, and valid negative runs are exempt). At the stop bound, return unresolved defects + concrete next decision without claiming acceptance. For operational/release transitions, match evidence to Target A/B/C in [release-evidence.md](references/release-evidence.md) (this skill grants no deployment or equipment-actuation authority).

**Direct verified landing**: When task scope or Lead delegates landing onto an explicitly authorized dev or milestone integration branch after independent `PASS`, confirm exact candidate SHA matches the `PASS` review and checks are green, then push directly via Git per `multica-collab` managed-worktree safety rules (never `--force`; never `main`, `master`, or production/release branches without explicit release authority; verify remote HEAD via `git ls-remote` and log landed SHA + `git revert` rollback). Fall back to an MR (preferring native Git review push such as Codeup AGit v2 over external MCP) ONLY if branch protection rejects direct push or the caller requests MR review.

Update [the delivery record](assets/delivery-record.md) in one canonical repo-tracked file or shared workspace doc (via `multica-collab`; tiny fixes need only a concise issue update) with a revision-delta index. Return behavior, executed checks, satisfied gates, landed SHA/rollback, limits, and next decision per `agents/common.md` without usurping workflow status.
