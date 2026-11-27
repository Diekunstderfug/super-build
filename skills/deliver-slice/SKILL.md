---
name: deliver-slice
description: Implement and verify a useful increment against inspected requirements, design, acceptance and assigned readiness gates. Use for fixes, features, MVP delivery, refactoring and release preparation, including revisiting design when implementation evidence invalidates it.
---

# Deliver a reliable increment

Develop a useful capability grounded in inspected understanding and evidence. Incremental delivery bounds commitment size without forcing shallow investigation, minimal file counts, or the first plausible design—explore when uncertain, converge on evidence, and reopen design when observations contradict it.

## Establish the problem and implementation boundary

Read the task, repo instructions, current implementation, and runtime evidence to separate the user's need from any proposed implementation. Reproduce bugs before fixing when the environment allows (otherwise state the reproduction gap); for research-derived work, carry claims, operating conditions, and evidence limits into the brief. Trace affected entry points through state, persistence, dependencies, and consumers, separating documented contracts from inferred behavior; record correctness-affecting assumptions, begin investigation before a formal requirements document exists if useful, and progress unaffected work when open questions only block dependent steps.

Before coding, verify caller-supplied requirements, design, roadmap revisions, accepted scope, upstream gates, and unresolved decisions (an existing inspected issue, design, or code contract can satisfy a gate; a document title, author "done," or wrong-scope PASS cannot). Record whether the assignment authorizes implementation, design, or a spike:
- **Human checkpoints**: Verify reserved human scope, roadmap, or milestone approval separately from technical readiness (Lead instructions, ticket assignments, or reviewer PASS never substitute). Reuse documented authority without re-asking, return missing-approval gaps via the assigned route, and stop at the next human checkpoint even when implementation passes.
- **Mode fit**: Tiny corrections inherit the accepted contract. A **quick MVP test** permits isolated prototype code under a compact brief (question, scope/non-goals, assumptions, interfaces, demo/checks, budget, stop condition) without a full PRD/roadmap—record what its evidence establishes and stop after the demo and next decision. Durable delivery, migrations, and consequential operating changes require corresponding requirements/design decisions; never upgrade a prototype to the full route merely because it adds code.
- **Missing basis & spikes**: Develop missing basis within authority or return the gap; bounded spikes test uncertain mechanisms under labeled assumptions without passing as accepted MVPs or release-ready products. Resolve routine technical choices; seek steering only outside delegated authority.

## Explore, implement, and test

When cause, interface, or design is uncertain, consult [engineering-design.md](references/engineering-design.md) to compare credible options (user value, correctness, compatibility, failure behavior, changeability, cost—a smaller diff is not automatically better). Work from the assigned roadmap increment/child or quick-MVP brief, tracking consumed and remaining budget across partial returns and preserving consequential decisions and valid evidence when replanning; agent-invented hardening or new activations never expand the assignment.

Keep contracts, invariants, failure handling, and tests aligned while exercising the changed user/system path (not just isolated helpers). Regression tests must fail on the original defect and pass on the fix without encoding incidental internals. Use [verification.md](references/verification.md) to plan coverage, updating the coverage map as states/branches change and reopening design when tests expose flawed assumptions. Reassess the design/acceptance boundary—not just tests—when a repair materially changes supported input, performance, data semantics, or recovery, and never trade away a requested quality objective for a functional PASS (report tradeoffs exceeding accepted design to the decision owner).

## Review, repair, and deliver

Before independent verification, inspect your diff and exercise changed paths, boundaries, failure modes, and regressions (keep ordinary edit/test iterations inside the author assignment; author suites are input, not independent approval; solo requests do not auto-dispatch a squad). Hand the reviewer the exact candidate, objective, criteria, meaningful executed checks, limits, unchecked areas, and prior findings. Findings specify evidence, consequence, owner, and closure check; nonblocking improvements stay outside completion.

When repairing, preserve finding identities, attempted fixes, and verification evidence across handoffs, fixing consolidated batches by shared cause and checking affected regressions. Track the assignment's **total repair-cycle allowance** separately from its same-problem repair budget and stop rule without inventing fixed counters or extra chains (**a new finding does not reset the total allowance**). Return unresolved defects and a concrete next decision at the stop boundary without claiming acceptance; ordinary edit/test loops, exploration, and valid negative experiments are not failed repairs.

For operational or release handoffs, read [release-evidence.md](references/release-evidence.md) to match evidence to internal service, integrated pilot, or live industrial targets—this skill grants no deployment or equipment-operation authority.

**Direct verified landing**: When task scope or Lead authorizes landing onto an explicitly authorized development or milestone integration branch after independent `PASS`, skip opening a repo PR/MR by default:
1. Verify exact candidate SHA matches the `PASS` review and required checks are green.
2. Integrate cleanly onto the authorized target branch (fast-forward or non-destructive merge—never `--force`; never push `main`, `master`, or any production/release branch without explicit release authority, regardless of whether remote branch protection is enabled), run a focused post-merge sanity check if merged, push, and confirm remote HEAD via `git ls-remote`; record exact landed SHA and rollback command (`git revert <sha>`, or `git revert -m 1 <merge-sha>` if landed via merge commit).
3. Open an MR ONLY when remote branch protection rejects direct push or the caller explicitly requests MR review—preferring native Git review push (e.g., Codeup AGit v2 `refs/for/<target>/<branch>`) over external MCP tools.

Maintain [the delivery record](assets/delivery-record.md) (or equivalent existing project sections) for substantive work; tiny fixes need only a concise existing issue update. Finish with a substantive chat account of what now works, actual checks, satisfied criteria/gates, landed SHA/rollback (when landed), material limits, and the next accountable decision. Reference code/file locations as inline code (`path/to/file.py:42`) and deliver charts/artifacts via inline `mermaid`/`html` blocks or platform attachments (`--attachment`) rather than runtime-local `file://` links; never upload full reports/trees/logs instead of explaining. Update one current index with revision deltas, and respect the caller's return route and workflow status ownership.
