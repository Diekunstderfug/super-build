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

When cause, interface, or structure is uncertain, use [engineering-design.md](references/engineering-design.md) to compare credible options across user value, correctness, compatibility, failure behavior, changeability, and cost (smaller diffs are not inherently better). Check active work before overlapping edits. Stay within the assignment, preserve valid decisions during replans and leave optional hardening out of scope.

Align contracts, invariants, failure handling, and end-to-end user/system-path tests (beyond isolated helpers). Regressions must fail on the original bug and pass on the fix without locking in incidental internals. Plan checks with [verification.md](references/verification.md), updating coverage as branches/states change; reopen design/acceptance—not just tests—when tests expose flawed assumptions or alter supported inputs, performance, data semantics, or recovery, and never trade away a required quality target for functional `PASS`.

## Review, repair, and land

Self-check diff, changed paths, boundaries, failure modes, and regressions, and **commit the verified candidate on the task branch before handing off to independent review** so review targets an immutable commit (keep ordinary edit/test loops inside the author step; author suites != independent approval; solo requests never auto-spawn squads). Save the full commit ID directly from Git in the evidence record. Pass the reviewer its locator, objective, criteria, executed checks, limits, unchecked areas, and prior findings. Blocking findings state evidence, consequence, owner, and closure check; non-blocking ideas stay optional.

Repair demonstrated defects by shared cause. Preserve findings and prior attempts, then run affected regressions. Continue through in-scope blockers while making progress. If an approach repeatedly fails, change it or report the unresolved decision. Respect any explicit limit. For operational transitions match evidence to Target A/B/C in [release-evidence.md](references/release-evidence.md). This skill grants no deployment or equipment-actuation authority.

**Verified landing** — Land directly only when delegated on an explicitly authorized development or integration branch. Push the exact commit with independent `PASS` and green checks. If the target cannot fast-forward to it, integrate on the assigned branch within scope and submit the new candidate for checks and independent review before landing. Push without force and verify the remote revision. Preserve tool-recorded target revisions and a rollback plan for the complete change. Use an MR when the caller or branch policy requires one. `main`, `master` and production or release targets always require explicit human release authority.

Update [the delivery record](assets/delivery-record.md) in one canonical repo-tracked file or shared workspace doc (tiny fixes need only a concise issue update) with a revision-delta index. Return behavior, executed checks, satisfied gates, landing record and rollback plan, limits, and next decision per `agents/common.md` without usurping workflow status.
