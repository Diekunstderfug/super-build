---
name: run-experiment
description: Design, implement, and interpret empirical experiments, reproductions, benchmarks, and behavioral prototypes. Use when observation or a working demonstration can develop understanding or test a claim, separating exploratory and confirmatory work.
---

# Design and run an informative experiment

## Select the empirical mode

Separate **exploration** (patterns, parameter ranges, design possibilities), **confirmation** (testing claims under declared methods/criteria), **reproduction** (matching reported conditions), and **behavioral prototypes** (interaction/feasibility), labeling mode transitions—exploratory tuning is never independent confirmation. Read [design and validity methods](references/experimental-design.md) for comparisons/scientific claims and [the experiment record](templates/experiment-record.md) for methods/deviations; targets may emerge during exploration, while decisive acceptance criteria are locked before confirmatory runs.

## Form the measurement contract and validate before scale

Specify the question, intended decision, experimental unit, inputs, variables, controls, comparators, invariants, and metrics (units, denominators, windows, failed/incomplete-run handling), linking code, data, config, environment, seeds, and commands. Cover representative conditions and confounders/interactions (one-factor-at-a-time runs miss mechanisms), choosing repetitions, randomization, blocking, held-out splits, uncertainty, and sensitivity checks to fit variability without imposing universal run counts.

Verify instrumentation and execution on a manageable case first (units, clocks/windows, invariants, baseline parity, edge cases), inspecting raw traces where aggregates could hide invalid execution—fast invalid results are not performance evidence. Set resource bounds before substantial runs and track consumption across retries:
- **Quick MVP test**: Isolated experiment code under a compact brief runs only its named demonstration and returns evidence + next decision (never silently expand workload, harden for production, or launch a roadmap).
- **Larger study**: Use assigned work packages, account for missing cells, preserve raw results/failures/exclusions/analysis code, and keep informative follow-ups within budget and checkpoint boundaries.

## Interpret, review, and transfer

Compare like with like and report uncertainty, separating measured effects, calculations, plausible mechanisms, and causal conclusions, and testing sensitivity to workload, environment, model assumptions, and analysis choices (missing/failed design points can invalidate a factorial claim rather than merely shrinking `n`). Return **supported**, **unsupported**, or **inconclusive** outcomes (valid negative results are scientific progress; exploration may finish with patterns/probes).

Prepare consequential code changes and scientific conclusions for independent qualified review via the assignment route (or return to the requester without auto-dispatching a squad), keeping implementation correctness, measurement validity, and adoption scope distinct with reproducible evidence. When adopting, transfer supported behavior, limits, invariants, risks, and checks, assess prototype reuse fitness, and preserve the target roadmap—lab success never qualifies deployment. Track actual implementation/evidence-quality defect repairs under the assignment's stop rule (research cycles and valid negative results are exempt); report evidence and needed decisions if stalled instead of repeating unchanged runs. This method sets no universal retry count and grants no new execution or deployment authority.
