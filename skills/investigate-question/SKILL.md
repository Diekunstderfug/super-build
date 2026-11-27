---
name: investigate-question
description: Explore a technical or scientific topic, explain supplied sources, compare approaches, or develop a research direction using attributable evidence. Use for conceptual and literature investigation, including open-ended inquiry whose question may evolve.
---

# Investigate a question or research space

## Select the inquiry mode

| Mode | Working approach | Useful output |
| --- | --- | --- |
| Open exploration | Discover concepts, connections, competing explanations, and promising questions. | Topic map, frontier, annotated reading path, or better question. |
| Focused explanation | Inspect relevant source/mechanism and prerequisites. | Answer with concrete example, source locations, and limits. |
| Landscape / comparison | Establish approach families and comparison dimensions. | Evidence-based comparison, coverage gaps, incomparable claims. |
| Decision research | Evaluate approaches against the actual operating problem. | Recommendation or deferral with assumptions and discriminating follow-up. |

Infer mode and depth from the conversation and allow the question to evolve without forcing a product choice or hypothesis upfront (use a paper-review method for deep PDF dissection when available; this skill works standalone for source-based inquiry).

Track multi-output requests with a compact scope record in the existing task, making input, capability, or resource limitations explicit. **In paper research, initial benchmarking compares papers' reported results, conditions, and limitations only**—it authorizes no implementation, repo cloning, dependency setup, or running author code/smoke tests/experiments. Deliver the comparison first, then offer a bounded technical benchmark for human decision (reusing explicit prior execution authorization when present), and track authorized empirical work separately from reported values, proposals, and smoke checks.

## Build, examine, and synthesize evidence

Consult [search and synthesis methods](references/inquiry-methods.md) for search design or conflicting sources, and use the [inquiry ledger](templates/inquiry-ledger.md) for continuing studies (focused answers need only source links).

1. Separate known facts from assumptions across supplied materials, prior discussion, and accessible code/data.
2. Design searches intentionally (recording scope, inclusion rationale, dates/versions, coverage gaps, foundational and contrary sources) and inspect primary evidence behind consequential secondary claims.
3. Read mechanisms and evaluation conditions—not only abstracts/headlines—keeping definitions, proofs, reported experiments, practitioner notes, and inferences distinct.
4. Compare alternatives across shared dimensions while preserving incompatible workloads, baselines, metrics, and assumptions instead of forcing a single ranking.
5. Follow branches that advance understanding or reveal key gaps, summarizing contributions and pruning dead ends with recorded reasons.

Explain relationships, disagreements, confidence, and what would shift the conclusion at the depth the question merits. At discovery checkpoints, report learning and useful directions within resource bounds without imposing arbitrary source counts, lengths, or turn limits. Converge with a substantive chat synthesis (evidence-backed findings, credible alternatives, unresolved limits, recommendation—including continuing inquiry, seeking evidence, or taking no engineering action—and next decision; a run end, link list, uploaded file, or status note is insufficient; distinguish useful interim conclusions at resource bounds from completing outstanding work).

When local documentation is requested or needed, maintain one canonical doc linked from chat, adding a concise source/claim table, excerpt, or chart inline and attaching only focused visuals/extracts (if local files are inaccessible, include needed content inline plus the smallest accessible item). Reconcile all requested deliverables (including any separate authorized benchmarks) before concluding.

## Recommendations and transfer

For adoption advice, state conditions, supporting/contrary evidence, tradeoffs, and unresolved claims; flag consequential scientific conclusions for qualified independent review via the supplied route (or return the claim, evidence, and needed review without auto-dispatching a team). Recommend reproduction or experimentation when it resolves material uncertainty, and never present published results as locally reproduced. Pass selected claims, contrary evidence, source locations, and operating assumptions downstream while keeping other branches open; unavailable material limits only its associated claim, and discovery iterations follow task checkpoints without importing an engineering repair loop.
