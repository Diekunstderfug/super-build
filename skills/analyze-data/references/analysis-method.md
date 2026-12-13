# Evidence and method reference

Use only sections relevant to the current question (decision aid, not a mandatory linear template).

## Establish the evidence

Build a provenance map before interpreting derived numbers:

| Element | Establish | Risk if unclear |
| --- | --- | --- |
| Source | Dataset/query identity, revision or tool-generated checksum record, extraction time, access bound | Version mismatch; lose exact input provenance. |
| Observation | Event, interval, run, participant, device, facility, or condition | Wrong aggregation or uncertainty unit. |
| Population | Sampling/selection rule, window, operating conditions | Selection/survivorship bias; overbroad scope. |
| Schema | Types, units, keys, null meanings, timestamps/timezones, categories | Silent coercion, duplicate joins, mixed units, bad ordering. |
| Transformation | Filters, joins, dedup, imputation, normalization, derived fields | Unreconciled row counts; hidden assumptions. |
| Measurement | Resolution, warm-up, clock basis, censoring, collection overhead | Measuring the wrong boundary; invalid rankings. |

Inspect raw records alongside summaries; verify join cardinality, row-count deltas, and unique entities vs repeated observations. Separate missing-value meanings (unobserved, inapplicable, failed, zero) rather than merging them; capture transformations in a reproducible script, query, or notebook when repeatable.

For rates/ratios, specify numerator, denominator, window, weighting, and aggregation (`mean(A/B)`, `mean(A)/mean(B)`, and `sum(A)/sum(B)` differ; per-page, per-document, and corpus accuracy differ). State whether percentiles apply within groups, across group summaries, or pooled, and always define `±` (SD, SE, CI, or observed range).

## Explore before selecting an explanation

Start with a breadth pass matched to the data, deepening where material uncertainty appears (choose informative views rather than every possible plot):

| Dimension | Questions | Trap to challenge |
| --- | --- | --- |
| Completeness & failures | Which groups, periods, or cells are absent, and is absence systematic? | Dropping failed/slow runs makes survivors look healthy. |
| Distribution | Typical values, tails, modes, outliers, saturation/pile-ups? | Means hide tail latency, bimodality, or clipping. |
| Time & sequence | Warm-up, drift, bursts, seasonality, autocorrelation? | Collection-order drift misread as treatment effect. |
| Segments & scale | Does behavior shift by workload, site, device, cohort, or size? | Simpson's reversal or single-scale artifacts. |
| Relationships | Robust, nonlinear, or conditioning-sensitive associations? | Correlation presented as mechanism or causation. |
| Factors & interactions | Does an effect depend on another factor? Are key cells observed? | Single-baseline comparisons hiding interactions/missing corners. |
| Sensitivity | Do reasonable exclusions, windows, thresholds, or definitions flip the answer? | Conclusion driven by one convenient preprocessing choice. |

Track observations, candidate mechanisms, rival accounts (workload mix, instrumentation shifts, censoring, contention, bad denominators), evidence for/against, and discriminating checks without forcing a fixed hypothesis count. Plot raw points/distributions alongside summaries, time traces for drift, and interaction views for factors; never join unordered categories with trend lines, and label what error bars represent (run-to-run spread, estimation error, or cross-condition spread). Label data-driven findings exploratory; confirm high-stakes claims on fresh/held-out data, prespecified runs, or appropriate adjustments rather than retrofitting post-hoc hypotheses.

## Compare and challenge

Lock before confirmatory runs or high-stakes claims:
- **Estimand**: target quantity/difference, population, and operating conditions.
- **Units & controls**: baseline, treatment, independent sampling/experimental unit, controls, outcome rules.
- **Eligibility & censoring**: exclusions, failed/incomplete runs, warm-up, censoring handling.
- **Design**: pairing, randomization/allocation, repetitions, resource parity, measurement window.
- **Decision bar**: practical effect size and uncertainty; any acceptance threshold must come from an adopted requirement or explicit decision.

Match comparisons on material factors: analyze paired runs (shared seed/input/env) within-pair, respect clustering/temporal dependence instead of assuming independent rows, and report small-`n` limits honestly. For factorial studies, show observed cell/replicate counts before estimating effects, identify whether main effects, interactions, restricted contrasts, or only descriptive summaries hold, never silently impute missing cells or generalize from surviving corners, and state formula + neutral value for ratio-of-ratios metrics (an interaction measure, never whole-system speedup).

Keep correctness separate from performance eligibility: faster runs that drop output, alter semantics, or fail checks are invalid improvements, and timeouts belong in reliability/coverage denominators even when censored from completed-run latency. Separate statistical detectability, effect size, uncertainty, and operational relevance—profiling spots candidates, whereas causal optimization claims require a matched, behavior-preserving intervention (simultaneous date/hardware/software/workload shifts isolate nothing).

## From finding to change

Promotion to code is a checkpoint choice alongside explanations, better instrumentation, follow-up studies, or ops changes. When proposing code, trace:

| Link | Evidence carried forward |
| --- | --- |
| Observation → mechanism | Records, plots, profiles, rival accounts, confidence, open gaps. |
| Mechanism → intervention | Expected causal lever and conditions where it will not help. |
| Intervention → contract | Target behavior, invariants, operating range, unchanged baselines, caller criterion refs. |
| Contract → implementation | Candidate revision, config/deps, owner, rollback/fallback. |
| Implementation → verification | Correctness/regression checks, matched measurement, failures, uncertainty, independent review. |
| Verification → use | Supported envelope, readiness gaps, ops owner, release decision. |

Negative intervention results do not automatically refute the analysis (the mechanism may hold while intervention overhead dominates): reopen the specific hypothesis, preserve the negative evidence, and re-choose or stop. Keep claim validity and code correctness distinct (one reviewer may cover both only if qualified for each). Match readiness to target: **internal use** (reproducibility, maintainability, ordinary failures, owner), **integrated pilot** (consumer contracts, failure/recovery rehearsal), or **live industrial operation** (domain operational/safety authority—never granted by analysis alone).

## Report at two depths

Lead with the answer, evidence strength, and decision impact; link the ledger, scripts, figures, and reproduction command instead of reciting every dead end, while retaining disproven hypotheses that prevent repeat work and stating what was inspected, calculated, executed, and left untested.
