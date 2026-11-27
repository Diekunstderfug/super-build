---
name: analyze-data
description: Explore, explain, and evaluate datasets, experiment results, or operational measurements; develop defensible findings and, when requested, translate them into testable engineering improvements.
---

# Analyze data and develop evidence

Use this skill when work depends on what data supports: exploratory analysis, measurement troubleshooting, condition comparisons, scientific claim checks, or selecting an engineering improvement. A clear explanation, useful chart, revised question, or inconclusive result can finish the task; implementation is an optional next mode.

## Establish the question without closing exploration

Identify audience, question, source material, and any decision at stake. For open requests, first map what is present, missing, and answerable, proposing a provisional direction that evolves as patterns emerge—never invent numeric acceptance thresholds merely to make inquiry look like delivery.

Select and visibly switch modes as the question develops:

| Mode | Appropriate result | Read when needed |
| --- | --- | --- |
| Orientation / explanation | Dataset map, metric definitions, supported rundown, open questions | [Evidence and method reference](references/analysis-method.md#establish-the-evidence) |
| Exploratory analysis | Distributions, relationships, segments, competing explanations, follow-ups | [Explore before selecting an explanation](references/analysis-method.md#explore-before-selecting-an-explanation) |
| Confirmatory comparison | Prespecified estimand, matched conditions, uncertainty, qualified conclusion | [Compare and challenge](references/analysis-method.md#compare-and-challenge) |
| Engineering diagnosis | Ranked mechanisms with discriminating evidence; justified change proposal | [From finding to change](references/analysis-method.md#from-finding-to-change) |

Read only the needed reference sections; use the [analysis ledger](assets/analysis-ledger.md) for substantial or resumable studies (direct answers need no extra document).

## Make the evidence trustworthy

Record source identity/version, observation unit, time basis, collection conditions, and transformations; inspect raw data before choosing a model. Reconcile totals across successful, failed, missing, excluded, and incomplete observations, keeping failure conditions visible even when excluded from performance estimates.

Define every metric by formula, denominator, unit, direction, and eligibility rule. Keep event, run, subject, and experimental-condition counts distinct (a million events from three runs are not a million independent repetitions), and label synthetic data, calculated quantities, measured values, and inferred mechanisms separately.

Choose dimensions that could change the answer—tails/distributions, subgroups, time, workload, scale, controls, interactions, missingness, sensitivity—matching coverage to consequence with no compulsory chart count or hypothesis quota; explain material omissions rather than padding a catalog.

## Iterate through inquiry checkpoints

Explore as **observe → interpret → challenge → choose the next informative inquiry**, keeping competing explanations alive while evidence is weak. At checkpoints, report changed understanding, remaining uncertainty, promising branches, and continuation cost; continue within agreed resources and seek steering for material scope or resource changes.

New hypotheses, null results, failed predictions, or uninformative analyses are not failed software repairs. Track attempts to fix actual implementation or evidence-quality defects under any assignment retry limit (e.g., fixing a broken join is repair; testing alternative explanations is exploration)—this method defines no universal retry count.

## Promote evidence deliberately

Prepare consequential scientific claims for independent qualified review via the assignment route (or return evidence and review boundary to the requester without auto-forming a squad). For engineering promotion, hand off the supported finding, alternative explanations, target behavior, operating conditions, and a validation plan distinguishing genuine improvement from workload shifts or broken correctness.

Keep new ideas as open questions/recommendations until adopted—never silently turn a statistical pattern into a requirement or broaden acceptance criteria. Map adopted improvements to caller requirements, acceptance evidence, and risks; the engineer may suggest a more effective intervention, while analysts hold neither an automatic code mandate nor final release authority.

Finish in Multica chat at requested depth with accessible evidence, reproduction steps, interpretation limits, and next decisions (never only a file link). Include compact comparison tables and charts (with population, axes, units, conditions, and supported takeaway), attaching only a focused chart or sanitized extract when useful while linking canonical raw data and analysis files.
