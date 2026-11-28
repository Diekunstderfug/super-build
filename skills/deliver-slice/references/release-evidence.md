# Prepare a release decision for the actual environment

Use when handing a candidate to maintainers, piloting across systems, or evaluating live operation: select the target (`A`/`B`/`C`), operating envelope, and accountable decision owner against project requirements.

## Evidence to assemble

Record exact candidate, config, compatible dependencies, setup/run commands, demonstrated vs missing roadmap/quality criteria, and owned limits/risks (specify exact semantics—e.g., whether `"handles retries"` covers sequential duplicates, concurrent delivery, restart recovery, or all three). Define health vs silent-failure signals (rejected transitions, stalled work, queue age, error rates, dependency health) with units, thresholds, and responders while excluding secrets/unneeded PII from logs. Specify and rehearse operational recovery: halt new effects, isolate affected work/data, restore a compatible build, reconcile state, and verify recovery (binary rollback alone rarely undoes external/data side effects).

## Match the transition target

| Target | Required readiness questions |
| --- | --- |
| **A — Internal use** | Can another maintainer set up and run it? Are state lifetime, failures, data correctness, access, ownership, and recovery clear? |
| **B — Integrated pilot** | Are real consumer contracts and representative failures tested? Are exposure, users, duration, monitoring, stop rules, fallback, and stateful recovery rehearsed? |
| **C — Live industrial operation** | Has the governing engineering/ops authority verified hazards, assurance rules, protective bounds, safe-state behavior, intervention, and commissioning evidence? |

Never paper over gaps with generic checklists or an earlier target's `PASS`—mark `not demonstrated` with owner and next test (lab fixtures != deployed resilience; workflow checks != equipment safety certification). Complete authorized local checks while release approval is pending, then deliver a single updated readiness record and substantive chat summary (accepted scope, unmet criteria, operating instructions, recovery/ownership, compact evidence table/visual, canonical links, next decision—never attachment piles or test counts alone) to the decision owner; deployment, live mutation, or equipment actuation requires explicit operational authority, and post-release observations feed back into the roadmap (justifying expansion, rollback, redesign, or a narrower operating envelope).
