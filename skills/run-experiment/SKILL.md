---
name: run-experiment
description: Design, execute, and interpret empirical experiments, reproductions, benchmarks, and behavioral prototypes—separating exploratory probes from confirmatory tests and measurement validity from code correctness.
---

# Design and run an informative experiment

## Select empirical mode

Label modes and transitions explicitly—exploratory tuning is never independent confirmation: **exploration** (patterns, ranges, options), **confirmation** (testing claims under locked pre-declared criteria), **reproduction** (matching published setups), and **behavioral prototypes** (interaction/feasibility). Use [experimental-design.md](references/experimental-design.md) for comparative/scientific validity and [the experiment record](templates/experiment-record.md) for methods and deviations; explore freely to discover targets, then lock decisive criteria before confirmatory runs.

## Lock measurement contract and validate before scale

Define question, decision, experimental unit, inputs, variables, controls, comparators, invariants, and metrics (units, denominators, windows, failed/incomplete-run rules), pinning code, data, config, env, seeds, and commands. Span representative conditions, confounders, and interactions (one-factor-at-a-time runs miss couplings), choosing repetitions, randomization, blocking, held-out splits, uncertainty, and sensitivity checks proportional to variance without universal run quotas.

Isolate competing measurement workloads in time or on separate resources unless testing contention. Sanity-check instrumentation on a small case first (units, clocks/windows, invariants, baseline parity, edge cases), inspecting raw traces where aggregates hide broken runs—fast invalid runs prove nothing. Check that the intervention has taken effect and the observation window covers the outcome the user cares about. Restore a trustworthy comparison before interpreting delayed or noisy feedback. Honor explicit limits across retries.

- **Quick MVP test**: Isolated code under a compact brief runs only its named demo and returns evidence + next decision—never expanding workloads, hardening for prod, or launching a roadmap.
- **Larger study**: Follow assigned work packages, expose missing cells, retain raw outputs/failures/exclusions/analysis scripts, and keep follow-ups within the approved study scope and any explicit limits.

## Interpret, review, and transfer

Compare matched setups with uncertainty—separating measured effects, calculations, plausible mechanisms, and causal claims, and checking sensitivity to workload, env, model assumptions, and preprocessing (missing/failed factorial cells can invalidate main/interaction claims rather than just shrinking `n`). Report **supported**, **unsupported**, or **inconclusive** verdicts (valid negative results are progress; exploration may end with patterns/probes).

Route consequential code or scientific claims to independent review when assigned (or return to the requester without auto-spawning a squad), keeping code correctness, measurement validity, and adoption readiness distinct. On adoption, hand off supported behavior, limits, invariants, risks, checks, and prototype-reuse fitness while preserving target roadmaps (lab success != deployment authority). Count only broken-code or evidence-defect fixes against assignment stop rules (research cycles and valid negative runs are exempt), reporting blockers + decisions when stalled rather than repeating identical runs; this skill sets no fixed retry count and grants no execution or release authority.
