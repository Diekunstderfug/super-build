# Review methods by purpose

Selectable modes—ordinary review requests default to **Deep review**; use narrower modes only when explicitly requested, shifting modes as inquiry evolves.

## Triage: decide what deserves attention

Read abstract, intro, method overview, representative results, and limitations; classify contribution type (formulation, theorem, algorithm, system, dataset, empirical finding, synthesis) and separate core mechanism from domain wrapper. Return likely relevance (comparing plausible uses if intent is open, e.g., printed-scan cleanup vs handwriting/layout), best reason to read further, main caveat, next sections to inspect, and an explicit sampled-reading label (abstract/skim != novelty, correctness, reproducibility, or superiority proof).

## Focused explanation: reconstruct the mechanism

Locate governing definitions, assumptions, theorem/algorithm, and text for the exact question; restate operative conditions, trace a small state-transition example plus a boundary case, and reuse earlier maps/definitions without re-running a full review. Separate intuition, derivation, and step-verified proof checking; for figures, explain axes/encoding before supported claims without extrapolating whole-paper validity from one panel. Surface consequential inconsistencies without turning them into an unrequested build.

## Deep review: assess argument and evidence

Read full paper + relevant appendices/supplements (logging version + coverage gaps) and deliver [the seven-section full-review contract](full-review.md) per paper in chat (multi-paper prompts still get per-paper deep reviews unless narrowed), backed by [evidence-and-recommendations.md](evidence-and-recommendations.md) and [the claim ledger](../assets/claim-ledger.md). Trace `problem & stakes (motivated vs evaluated) → mechanism & assumptions → directness of evidence → rival explanations & limits → transfer implications`, scaling statistical vs theoretical rigor to the paper across six axes:

| Dimension | Core questions |
| --- | --- |
| Novelty | Which closest primary predecessors (beyond author citations) predate vs follow this work, and is the delta conceptual, empirical, integrative, or implementation-specific? |
| Internal validity | Do controls, repetitions, exclusions, and uncertainty isolate the mechanism? |
| Comparison fairness | Are metrics, constraints, data, budgets, hardware, tuning, and timeout/failure rules matched? |
| Applicability | Which assumptions hold, fail, or remain untested in the target setting? |
| Reproducibility | Do inspected code, data, configs, and versions match the paper (availability != reproduction)? |
| Failure behavior | How are hard, OOD, degraded, or boundary cases handled—counted or dropped? |

## Synthesis & research checkpoints

- **Synthesis**: Define scope, versions, search provenance/citations, and gaps (retaining foundational works, not just recent ones; systematic reviews require an explicit retrieval/selection protocol). Align formulations and assumptions before scores in a mechanism/guarantee/setting/strengths/limits matrix, separating incompatible setups rather than manufacturing a leaderboard; preserve rival interpretations or state explicit ranking criteria—a landscape map or sharper question is a complete result.
- **Checkpoints**: Summarize learning delta, backing evidence, live branches, and next high-value reads within agreed bounds—escalating before material scope/resource shifts and never treating informative negative findings as failed delivery repairs.
