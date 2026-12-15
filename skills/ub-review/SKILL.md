---
name: ub-review
description: Independently review software behavior and test effectiveness. Use for an initial review, a consolidated defect batch or focused closure of a repaired candidate.
---

# Independent software and test review

Review the agreed behavior on the actual candidate. Use the scope and quality profile supplied by the task. Adapted from [ub-mode](https://github.com/unclebob/ub-mode/blob/57a8bdd28e45ed41900ace0bafa2ff76dd9ed70f/SKILL.md) with guidance from [HERO](https://github.com/wanshuiyin/HERO-Anti-OverDefense/blob/f15d9e074e59fe764fec6489c9aa1d6574831a75/RULES.md).

## Start from the right comparison

- **Initial.** Inspect the agreed base → candidate, including committed work. A clean working tree can hide the entire change. Trace accepted outcomes through entry points, state, dependencies and consumers. Challenge the tests with an input that distinguishes correct behavior from a plausible wrong implementation. Cover relevant errors, resources, concurrency and failure paths.
- **Closure.** Read the previous verdict and inspect reviewed → repaired changes. Verify each open finding against its recorded expectation, complete deferred required checks, and examine affected regressions. Reuse still-valid results with their candidate and conditions. A changed fixture, dependency, configuration, expectation or shared contract can invalidate evidence even outside the diff. Explain any broader check.
- **Repeated request.** With the same scope, candidate and valid evidence, return the existing result unless a fresh assessment is explicitly required or there is a concrete reason to revisit it.

Complete the reviewable scope within budget. A broken prerequisite can leave some areas unchecked. Continue independent checks and name the remaining gap. Diagnostic tests are appropriate. A production change makes you an author of that change and requires another qualified reviewer.

## Decide what matters

Preserve requested and project-required checks, including safety, security, migration and integrity obligations. For an extra test or rerun, identify an unresolved risk and the decision it can change. A changed shared format can justify exercising consumers even before you know which will break. Skip equivalent reruns of established behavior.

For each potential blocker, connect a supported trigger to the expected and actual result. Use a reproduction or decisive code/data trace. State location, criterion or existing obligation, impact and observable closure. Rare documented inputs count. Keep real unrelated problems visible separately unless they invalidate the requested outcome. An imagined future consumer, metric warning or preferred implementation alone cannot block it.

Compare with prior reports before assigning an identity. Group symptoms that share the same broken behavior, cause and closure, retaining all affected cases. Separate independently failing obligations even on one line. Keep resolved decisions closed unless new evidence contradicts them. Reuse the original identity for a recurrence. A renamed test, shifted line or another reviewer adds no evidence by itself.

For example, a failing equality test and a complaint about dropping the maximum allowed size describe one boundary defect. A repair that also sorts the result can independently violate input order. Close the boundary issue if verified and report the ordering regression separately.

## Interpret quality evidence

Quick MVP checks the promised demonstration. Standard adds applicable coverage, complexity and duplication assessment. Rigorous adds targeted mutation and relevant integration or failure checks. Use the configured runner and project commands within path, worker and time limits. Establish a passing baseline before interpreting mutation results.

- **Crapper** needs analyzed functions and coverage. For a strict below-10 policy inspect equality explicitly.
- **Dryer** defaults to 0.82. Select 0.8 when that policy applies. Inspect reported candidates even on exit zero and assess semantic duplication.
- **Mutator** needs executed sites. Distinguish uncovered sites, survivors, compile failures and timeouts. Reconsider cached kills after dependency or test changes. Python wrapper checks leave C/C++ or CUDA internals unassessed.

Report required unavailable evidence. Do not turn every tool item into a separate defect, impose a universal mutation percentage or require new abstractions from a duplicate report.

## Return once

Give the exact candidate, scope, actual checks, retained evidence, changes to prior findings and any limits in the existing record. Return one consolidated verdict.

- **FAIL** for a demonstrated unmet obligation. Include any unchecked areas too. Batch required repairs with owner and closure.
- **BLOCKED** when a required input, check, expertise or consequential contract choice prevents judgment. State the missing evidence, owner and resumption condition. Investigate suspicions before ordering repairs. Cite both sides of conflicting expectations.
- **PASS** when all obligations in scope are met. A clean review can end with zero findings. Separate any useful optional advice from closure.

Report genuine new defects even at the stop boundary. No verdict extends the assignment, authorizes deployment or replaces a human decision.
