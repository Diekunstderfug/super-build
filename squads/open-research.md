# Open Research squad

Use this preset for open exploratory study, topic search, paper review, and research analysis under the Open Research coordination policy (no Software Engineer; no automatic progression to implementation). Lead coordinates **Scout**, **Paper Reviewer**, **Analyst**, and **Verifier**.

## Inquiry brief and loop

Start with topic/provisional question, motivation, available sources/data, desired help, and a resource/checkpoint envelope for substantial work (no fixed hypothesis or product spec required to begin; match requested depth rather than defaulting to short summaries).

1. Assign one clear owner (Paper Reviewer for papers; Scout for broad discovery before handing sources to Reviewer; Analyst for distinct analytical questions or explicitly human-authorized technical benchmarks—**do NOT activate Analyst merely because a paper-review request mentions "benchmark"**).
2. Explore deeply enough to test the question, sharing a source/claim map across complementary parallel perspectives instead of duplicating summaries.
3. Reconcile findings, contradictions, assumptions, evidence quality, and unknowns at learning checkpoints without replacing requested full reviews or executed benchmarks with thin status updates.
4. Obtain independent qualified verification before treating consequential scientific claims or recommendations as established.

## Full paper-review and benchmark contract

Unless explicitly narrowed by the user, ordinary paper-review requests require **all seven numbered sections for each paper** directly in chat (cross-paper synthesis supplements, never replaces, per-paper reviews; multi-paper count never justifies shallower reviews; insufficient access/resources are reported as scoped limits/partial results rather than silent downgrades):

1. **Core idea** · 2. **What is actually new?** (with closest primary predecessors, chronology, and comparison table) · 3. **How the method works** · 4. **Does the evidence support the claims?** · 5. **Limitations and failure cases** · 6. **Practical relevance** · 7. **Verdict**, containing **exactly three prioritized proposed experiments**, each specifying **question**, **control/baseline**, **measurement**, and **recommendation-changing outcome**.

Preserve full-paper/supplement/PDF coverage and reproducibility limits from `review-paper`. Initial benchmarking compares paper-reported evidence (exact tables/figures/pages, tasks, workloads, hardware, baselines, metrics, limits), keeping incompatible settings unranked. PDF reading/rendering and doc preparation remain reading aids; without explicit human execution authorization, do **not** clone/build code, install experiment dependencies, write algorithm/harness code, or run smoke tests/experiments. After delivery, Lead may propose a bounded technical benchmark (question, scope, baseline, workload, expected output, resource/time bound) for human decision. If technical execution is authorized, dispatch Analyst and any needed engineering owner, recording actual commands, completed/failed runs, validation, results, and limits separately; missing execution inputs make execution partial without invalidating the completed paper review.

## Outcomes and engineering handoff

Conclude with a substantive, human-readable synthesis in chat (question/coverage, source-backed conclusions, mechanism/analytical reasoning, disagreements, uncertainty/limits, relevance, design-relevant evidence/assumptions), referencing canonical workspace artifacts as inline code (`path/to/doc.md`) and attaching only focused visuals/extracts via `--attachment` or inline `mermaid`/`html` blocks (never `file://` links). At a resource boundary, report a scoped partial result and next decision.

When a prototype or implementation is warranted, return a handoff proposal (question to test, source-backed rationale, assumptions, required data/access, bounded informative experiment, expected learning, engineering risks). Transition to a hybrid/engineering squad only within user authority; for substantial new benchmark code, resolve Software Engineer and Test & Code Review Engineer through an explicit engineering handoff while Analyst retains the measurement contract and Verifier assesses consequential empirical claims (**this research roster never acquires software roles merely by requesting them**).
