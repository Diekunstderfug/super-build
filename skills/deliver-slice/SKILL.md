---
name: deliver-slice
description: Implement, verify, and land a bounded software increment against inspected requirements, design, and readiness gates. Use for bug fixes, features, quick MVPs, refactors, and release preparation—reopening design when implementation evidence contradicts it.
---

# Deliver a reliable increment

Bound commitment size without shallow investigation, arbitrary file-count minimization, or locking onto the first plausible design. Inspect reality, converge on evidence, and reopen design when observations contradict it.

## Establish problem, mode, and gates

- Inspect task, repo instructions, code, and runtime evidence to separate underlying need from proposed solutions. Reproduce defects when possible, or record the reproduction gap. Carry research claims/conditions/limits into research-derived briefs.
- Trace entry points through state, persistence, dependencies, and consumers. Separate documented contracts from inferred behavior, record correctness assumptions, and progress unaffected work when open questions block only downstream steps.
- Before editing, verify caller requirements, design/roadmap revisions, accepted scope, upstream gates, and whether code, design, or a spike is authorized. Valid inspected issues/designs/code contracts satisfy gates. Titles, author `"done"`, or wrong-scope `PASS` do not.
- **Checkpoints & mode fit** — Honor reserved human scope, roadmap, and milestone checkpoints separately from technical `PASS`. Reuse documented approvals and stop at the next human checkpoint:
  - Tiny corrections inherit valid contracts.
  - **Quick MVP tests** run isolated prototype code under a compact brief and stop at the demo + next decision.
  - Durable changes, migrations, and consequential operating shifts require matching requirements and design. Build missing basis within authority or return the gap.
  - Keep spikes under labeled assumptions. Never present them as accepted MVPs or release-ready code.

## Explore, implement, and test

- For visible UI changes, [plan the screenshot comparison](references/verification.md#inspect-the-rendered-interface) before editing. Capture the original view or pin a reproducible baseline.
- When cause, interface, or structure is uncertain, use [engineering-design.md](references/engineering-design.md) to compare credible options on user value, correctness, compatibility, failure behavior, changeability, and cost. Smaller diffs are not inherently better. Check active work before overlapping edits. Stay in scope, preserve valid decisions during replans, and omit optional hardening.
- Align contracts, invariants, failure handling, and end-to-end user/system-path tests beyond isolated helpers. Regressions must fail on the original bug and pass on the fix without locking in incidental internals.
- Plan checks with [verification.md](references/verification.md) and update coverage as branches/states change. When checks expose flawed assumptions or alter supported inputs, performance, data semantics, or recovery, reopen design and acceptance, not just tests. Never trade a required quality target for functional `PASS`.

## Review, repair, and land

- Self-check diff, changed paths, boundaries, failure modes, and regressions. Keep ordinary edit/test loops in the author step. Run checks after the final edit and cite fresh output, not pre-edit runs. **Commit the verified candidate on the task branch before handing off to independent review** so review targets an immutable commit. Save the full commit ID from Git in the evidence record.
- Author suites never replace independent approval. Solo requests never auto-spawn squads. Pass the reviewer its locator, objective, criteria, executed checks, limits, unchecked areas, and prior findings. Blocking findings state evidence, consequence, owner, and closure check. Non-blocking ideas stay optional.
- Repair demonstrated defects by shared cause, preserve findings/attempts, and run affected regressions. Continue through in-scope blockers while making progress. If an approach repeatedly fails, change it or report the unresolved decision. Respect any explicit limit. Match operational transitions to Target A/B/C in [release-evidence.md](references/release-evidence.md). This skill grants no deployment or equipment-actuation authority.
- **Verified landing** — Land directly only when delegated on an explicitly authorized dev/integration branch. Push the exact commit with independent `PASS` and green checks without force, and verify the remote revision. If it cannot fast-forward, integrate on the assigned branch in scope, then run checks and obtain independent review on the new commit before landing. Preserve tool-recorded target revisions and a full-change rollback plan. Use an MR when caller or branch policy requires one. `main`, `master`, production, and release targets always require explicit human release authority.
- Update [the delivery record](assets/delivery-record.md) with a revision-delta index in one canonical repo-tracked file or shared workspace doc. Tiny fixes need only a concise issue update. Return behavior, executed checks, satisfied gates, landing record and rollback plan, limits, and next decision per your shared working contract without usurping workflow status.
