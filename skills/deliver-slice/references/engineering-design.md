# Investigate, frame, explore, decide

Use for substantive features, uncertain defects, integrations, or design changes. Reuse valid inspected requirements/architecture without recreating phases for ceremony; conversely, never treat new contracts, scope, data semantics, or migrations as tiny corrections just because the diff is short.

## Frame in operating context

Trace `actor → trigger → expected behavior → current outcome → consequence` (actors include scripts, analysts, operators, or upstream services), separating observations, assumptions, preferences, and constraints—even a failing test's expected value needs a defensible contract.
- **Defects**: Capture reproducible input, actual vs expected output, revision, and config; separate symptom from causal hypothesis and separate rival explanations with a trace, failing regression, or probe instead of blind line edits.
- **Features**: Inspect the live workflow before adopting a requested mechanism (e.g., stalled-work visibility may need status + recovery controls, not another dashboard), returning to stakeholders if evidence reshapes the need.

## Trace contracts and responsibilities

Map applicable boundaries when multiple components or owners interact (skip inapplicable rows; label inferred contracts explicitly without promoting them to agreed requirements):

| Boundary | Inspect | Record |
| --- | --- | --- |
| Entry | Caller, payload, auth, validation | Accepted inputs & observable rejection |
| State | Transitions, ordering, concurrency, retries | Invariants, authoritative state & owner |
| Data | Units, identity, persistence, schema evolution | Compatibility, retention, migration/recovery |
| Dependency | Timeouts, partial failure, backpressure, owner | Failure contract & retry/idempotency rules |
| Consumer | API/UI/report or downstream actuator | Field semantics, readiness signals, errors |

## Compare credible alternatives

For consequential choices, compare only genuinely viable options (including status quo or operational workarounds):

| Option | Fit | Evidence needed | Cost / risk | Revisit condition |
| --- | --- | --- | --- | --- |
| Local component fix | Responsibility & interface still fit | Reproduced bug; coherent contract | May preserve a flawed assumption | Repeat bugs expose a missing boundary |
| Explicit domain boundary | Shared invariant across callers | Call-site map; ownership/interface | Migration/compatibility effort | Boundary stays unused or leaky |
| Replace mechanism | Current model cannot express behavior | Comparative spike or constraint proof | Higher transition & rollback cost | Gain vanishes on realistic workloads |

Weigh user value, correctness, uncertainty, failure modes, changeability, and cost—preferring clear ownership and replaceable decisions while avoiding speculative abstraction without rejecting needed structure merely to save files. Design for the next credible need (recording what would justify broader generalization), using bounded spikes to test mechanisms (recording refined questions/rejected options/clearer contracts, remaining assumptions, and reusable vs disposable code).

## Converge on a delivery plan

Bind scope to observable criteria (preserving caller IDs without turning preferences into blockers) and explain architecture via component responsibilities, state/data ownership, critical interfaces, and failure/recovery rather than file/task lists. Order increments by dependency and uncertainty: end-to-end usable behavior → integration → target operating evidence (keeping labeled feasibility spikes distinct from product readiness, using adapters/staged migrations where needed, and designing monitoring/recovery upfront). Each slice states demo, in/out scope, prerequisites, exit evidence, owner, and next decision.

Verify upstream gates and record accepted assumptions alongside unknowns (unresolved quality/performance thresholds allow measurement, never auto-acceptance of whatever number emerges). Reopen the canonical record if a core assumption fails, stakeholders reject behavior, targets shift, or critical risks appear—recording invalidated evidence and investigating within scope before escalating.
