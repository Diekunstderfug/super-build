---
name: deliver-slice
description: Implement, verify, and land a bounded software increment against inspected requirements, design, and readiness gates. Use for bug fixes, features, quick MVPs, refactors, and release preparation—reopening design when implementation evidence contradicts it.
---

# Deliver a reliable increment

Bound commitment size without shallow investigation, arbitrary file-count minimization, or locking onto the first plausible design: inspect reality, converge on evidence, and reopen design when observations contradict it.

## Establish problem, mode, and gates

Inspect the task, repo instructions, code, and runtime evidence to separate the underlying need from proposed solutions. Reproduce defects when possible (else record the reproduction gap), carry research claims/conditions/limits into research-derived briefs, and trace entry points through state, persistence, dependencies, and consumers—separating documented contracts from inferred behavior, recording correctness assumptions, starting investigation before formal requirements exist when useful, and progressing unaffected work when open questions block only downstream steps.

Before editing, verify caller requirements, design, roadmap revisions, accepted scope, upstream gates, and open decisions (valid inspected issues/designs/code contracts satisfy gates; titles, author `"done"`, or wrong-scope `PASS` do not), plus whether work authorizes code, design, or a spike:
- **Human checkpoints**: Verify reserved human scope, roadmap, and milestone approvals separately from technical readiness (Lead prompts, assignments, or reviewer `PASS` never substitute); reuse documented approvals, report missing-approval gaps via the assigned route, and stop at the next human checkpoint even after technical `PASS`.
- **Mode fit**: Tiny corrections inherit existing contracts. **Quick MVP tests** allow isolated prototype code under a compact brief (question, scope/non-goals, assumptions, interfaces, demo/checks, budget, stop rule) without a full PRD/roadmap—report what the demo establishes + next decision and stop, never upgrading to full delivery merely because code exists. Durable delivery, migrations, and consequential operating changes require matching requirements and design decisions.
- **Missing basis & spikes**: Build missing basis within authority or return the gap; keep exploratory spikes under labeled assumptions without presenting them as accepted MVPs or release-ready code; resolve routine choices locally and escalate only beyond authority.

## Explore, implement, and test

When cause, interface, or structure is uncertain, use [engineering-design.md](references/engineering-design.md) to compare credible options across user value, correctness, compatibility, failure behavior, changeability, and cost (smaller diffs are not inherently better). Stay inside the assigned child/increment or quick-MVP brief, tracking consumed/remaining budget across partial returns and preserving valid decisions/evidence on replans—never self-expand scope via optional hardening or extra activations.

Align contracts, invariants, failure handling, and end-to-end user/system-path tests (beyond isolated helpers). Regressions must fail on the original bug and pass on the fix without locking in incidental internals. Plan checks with [verification.md](references/verification.md), updating coverage as branches/states change; reopen design/acceptance—not just tests—when tests expose flawed assumptions or a fix alters supported inputs, performance, data semantics, or recovery, and never trade away a required quality target for functional `PASS` (escalate exceeded tradeoffs to the decision owner).

## Review, repair, and land

Self-check diff, changed paths, boundaries, failure modes, and regressions before independent review (keep ordinary edit/test loops inside the author step; author suites != independent approval; solo requests never auto-spawn squads). Pass the reviewer exact candidate, objective, criteria, executed checks, limits, unchecked areas, and prior findings. Blocking findings state evidence, consequence, owner, and closure check; non-blocking ideas stay optional.

Repair consolidated findings by shared cause, preserving finding IDs, prior attempts, and check evidence while re-running affected regressions. Track the assignment's **total repair-cycle allowance** separately from its same-problem limit and stop rule without inventing fixed counters or extra dispatch chains (**new findings never reset total allowance**; ordinary edit/test loops, exploration, and valid negative runs are exempt). At the stop bound, return unresolved defects + concrete next decision without claiming acceptance. For operational/release transitions, match evidence to Target A/B/C in [release-evidence.md](references/release-evidence.md) (this skill grants no deployment or equipment-actuation authority).

**Direct verified landing**: When task scope or Lead delegates landing onto an explicitly authorized dev or milestone integration branch after independent `PASS`, skip opening a repo PR/MR by default:
1. Confirm exact candidate SHA matches the `PASS` review and required checks are green.
2. Integrate cleanly onto the authorized branch (fast-forward or non-destructive merge—never `--force`; never push `main`, `master`, or production/release branches without explicit release authority regardless of remote branch protection), run a post-merge sanity check if merged, push, confirm remote HEAD via `git ls-remote`, and record landed SHA + rollback (`git revert <sha>`, or `git revert -m 1 <merge-sha>` for merge commits).
3. Open an MR ONLY if remote branch protection rejects direct push or the caller requests MR review—preferring native Git review push (e.g., Codeup AGit v2 `refs/for/<target>/<branch>`) over external MCP tools.

Update [the delivery record](assets/delivery-record.md) (or existing project sections; tiny fixes need only a concise issue update) and one revision-delta index. Deliver a substantive chat summary (working behavior, executed checks, satisfied gates, landed SHA/rollback, limits, next decision) using inline code paths (`path/to/file.py:42`) and fenced `mermaid`/`html` or `--attachment` for focused artifacts—never runtime-local `file://` links or whole-repo/log uploads, and respect the caller's return route without usurping workflow status.
