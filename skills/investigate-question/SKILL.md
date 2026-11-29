---
name: investigate-question
description: Investigate technical or scientific questions, explain sources, compare approaches, or map research directions with attributable primary evidence. Use for conceptual and literature inquiry, including open exploration where questions evolve.
---

# Investigate a question or research space

## Select inquiry mode and benchmark boundary

| Mode | Approach | Output |
| --- | --- | --- |
| Open exploration | Map concepts, links, rival accounts, and promising questions. | Topic map, frontier, reading path, or sharper question. |
| Focused explanation | Inspect governing source, mechanism, and prerequisites. | Concrete example, exact locators, and scope limits. |
| Landscape / comparison | Define approach families and shared comparison axes. | Grounded comparison, coverage gaps, incomparable claims. |
| Decision research | Test approaches against the real operating constraint. | Recommendation or deferral + assumptions & discriminating check. |

Infer mode and depth from context, letting questions evolve without forcing an upfront hypothesis or product plan (use `review-paper` for deep PDF dissection when bound; this skill runs standalone for source inquiry). Track multi-output tasks in a compact task-level scope table with explicit input/capability/resource bounds. **In paper research, initial benchmarking (including `"review and benchmark"`) covers paper-reported results, conditions, and limits only**—authorizing no coding, repo cloning, dependency setup, or running author code/smoke tests/experiments. Deliver the literature comparison first, then offer a bounded technical run for human decision (reusing explicit prior authorization when present), tracking authorized runs separately from reported numbers, proposals, and smoke checks.

## Gather, examine, and synthesize evidence

Use [search and synthesis methods](references/inquiry-methods.md) for retrieval, conflicting sources, or synthesis structures, and [the inquiry ledger](templates/inquiry-ledger.md) for multi-step studies (focused answers need only citations):
1. Separate established facts from assumptions across supplied docs, discussion, and accessible code/data.
2. Design intentional searches (logging scope, inclusion rules, dates/versions, coverage gaps, foundational + contrary work) and check primary sources behind consequential secondary claims.
3. Read mechanisms and evaluation setups—not just abstracts—keeping definitions, proofs, reported runs, practitioner notes, and inferences distinct.
4. Compare options on shared axes while keeping incompatible workloads, baselines, metrics, and assumptions unranked.
5. Pursue informative branches and prune dead ends with logged reasons.

Checkpoint learning and open branches within resource bounds without arbitrary source, length, or turn quotas. Converge in chat with evidence-backed findings, viable alternatives, disagreements, confidence, view-changing evidence, limits, recommendation (continue inquiry, gather data, or take no engineering action), and next decision—distinguishing interim resource-bound stops from finished scope, reconciling all requested deliverables (including any separate authorized benchmarks), and—when persistent docs are requested or needed—maintaining one linked canonical repo-tracked file or shared workspace doc (e.g., updating sections in place via surgical `multica doc get/edit` cited by doc ID + revision via `multica-collab` so multi-run studies survive ephemeral worktrees, never replacing chat synthesis) + inline table/excerpt/visual + focused attachment (inlining required content + smallest item if workspace paths are inaccessible; never bare link lists, uploaded-file substitutes, or status-only closes).

## Recommendations and handoff

State applicability conditions, pro/con evidence, tradeoffs, and open claims; route consequential scientific claims to independent review when assigned (or return claim + evidence + needed review without auto-spawning a squad). Propose reproduction/experiments when they resolve key uncertainty, never presenting published scores as locally reproduced. Pass selected claims, contrary evidence, locators, and operating assumptions downstream while keeping alternate branches live—missing sources limit only their tied claims, and discovery checkpoints never import engineering repair loops.
