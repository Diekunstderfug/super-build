---
name: analyze-data
description: Explore, evaluate, and explain datasets, experiment results, or operational metrics; separate exploratory patterns from confirmatory comparisons and, when requested, frame testable engineering interventions.
---

# Analyze data and develop evidence

Apply when decisions depend on what data supports: exploratory analysis, metric troubleshooting, condition comparisons, claim checks, or selecting an engineering intervention. An explanation, chart, refined question, or inconclusive/negative result can finish the task; implementation is optional.

## Frame the question and select mode

Identify audience, question, sources, and any decision at stake. For open requests, map what is present, missing, and answerable with an evolving direction—never invent numeric acceptance thresholds to mimic delivery. Switch modes visibly as learning develops, reading only needed reference sections and using the [analysis ledger](assets/analysis-ledger.md) for substantial or resumable studies (direct answers need no extra file):

| Mode | Result | Reference |
| --- | --- | --- |
| Orientation / explanation | Dataset map, metric definitions, supported rundown, open questions | [Establish the evidence](references/analysis-method.md#establish-the-evidence) |
| Exploratory analysis | Distributions, segments, relationships, rival accounts, follow-ups | [Explore before selecting an explanation](references/analysis-method.md#explore-before-selecting-an-explanation) |
| Confirmatory comparison | Prespecified estimand, matched conditions, uncertainty, qualified claim | [Compare and challenge](references/analysis-method.md#compare-and-challenge) |
| Engineering diagnosis | Ranked mechanisms with discriminating checks; justified change proposal | [From finding to change](references/analysis-method.md#from-finding-to-change) |

## Make evidence trustworthy

Record source identity/version, observation unit, time basis, collection conditions, and transformations; inspect raw records before modeling. Reconcile totals across valid, failed, missing, excluded, and incomplete observations—keeping failures visible even when excluded from performance estimates.

Define every metric by formula, denominator, unit, direction, and eligibility. Keep event, run, subject, and condition counts distinct (1M events across 3 runs != 1M independent repetitions), and label synthetic data, calculations, measurements, and inferred mechanisms separately. Cover dimensions that could alter the conclusion (tails/distributions, subgroups, time, workload, scale, controls, interactions, missingness, sensitivity) in proportion to consequence—no chart or hypothesis quotas; explain material omissions.

## Iterate through inquiry checkpoints

Cycle **observe → interpret → challenge → next informative check**, keeping competing accounts live while evidence is weak. At checkpoints, report changed understanding, remaining uncertainty, live branches, and continuation cost; proceed within agreed bounds and seek steering for material scope/resource shifts. New hypotheses, null results, failed predictions, or uninformative cuts are exploration—only fixes to broken analysis code or evidence defects (e.g., a bad join) count against any assignment repair limit (this skill sets no fixed retry count).

## Promote and deliver

Route consequential scientific claims to independent qualified review when assigned (or return evidence and needed review to the requester without auto-forming a squad). For engineering promotion, pass the supported finding, rival accounts, target behavior, operating range, and checks separating real improvement from workload shifts or broken correctness. Keep new ideas as open questions/recommendations until adopted—never turn a statistical pattern into a requirement, broaden acceptance silently, or claim an automatic code or release mandate (engineers may propose a better intervention, mapped to caller requirements, acceptance, and risks).

Deliver the answer in chat at the requested depth. For a decision about a change, give the baseline, observed effect, relevant target and uncertainty together. Explain how the result on the user's outcome relates to changes in individual components. If an average hides a reversal in a subgroup or a worsening tail, show the affected population and how it changes the judgment.

Use a compact table for matched comparisons or a chart to show the pattern when useful. Label population, axes, units, conditions and the supported takeaway. Include reproducible steps, interpretation limits and any next decision. Cite canonical data and analysis paths as inline code and attach only focused visuals or sanitized extracts. Keep complete datasets in the authorized location.
