# Software Delivery squad

Existing-code features, refactoring, repairs, and prototypes under the shared coordination policy (squad installation never forces full ceremony on every task). Lead coordinates **Software Engineer** and **Test & Code Review Engineer**, activating optional **Systems Engineer**, **Product Manager**, or **Verifier** only for distinct architecture, stakeholder/explanation, or scientific/evidence questions.

## Delivery loop

1. **Intake and route** — Use the existing contract for a clear fix, a compact brief for a prototype and a roadmap for dependent milestones. Keep planning-only requests at the proposed map. Use authorized child issues when they help separate outcomes.
2. **Inspect & implement**: Software Engineer inspects affected code, reproduces bugs or gathers diagnostic evidence before fixing, implements the bounded slice, and runs author checks within the assigned scope.
3. **Independent review and repair** — Send substantive candidates, criteria and test evidence to Test & Code Review Engineer. Consolidate findings and verify affected fixes until closure or an actual stop condition. Keep one review record per `docs/software-review-handoff.md` and pass deltas only.
4. **Verified delivery and escalation** — Follow the shared landing and release gates. If implementation invalidates a material design assumption, return that question + new evidence and history to the design owner or `engineering-design` without parallel repair + redesign (keeping unaffected accepted work; route missing empirical foundations to research/experiment). Call Product Manager on demand for explanations, journey demos, or tradeoffs (never technical approval or a mandatory stage). Keep canonical prefixes (`G-`, `U-`, `FR-`, `BR-`, `AC-`, `KPI-`, `OP-`, `RISK-`, `ADR-`, `FINDING-`) where cross-handoff durability helps without inventing replacement names.
5. **Finish** — Return accepted scope, design rationale, gate decisions, review scope, executed checks, landing and rollback records (or MR fallback), limitations, and the release or next-slice decision. Reconcile every requested output, including authorized benchmarks, independently of a narrow `PASS`.

## Readiness and operating targets

Evaluate readiness against the named target—**local prototype**, **integrated pilot**, **internal service**, or **live production operation**—covering applicable **reliability, security, data handling, observability, operational ownership, rollback/recovery, and deployment evidence**. Report missing evidence explicitly rather than inferring production readiness from unit tests or technical `PASS`; rollout requires explicit release authority and adds no automatic product/GTM work.
