# Software Delivery squad

Existing-code features, refactoring, repairs, and prototypes under the shared coordination policy (squad installation never imposes full ceremony on simple tasks). Lead coordinates **Software Engineer** and **Test & Code Review Engineer**, activating optional **Systems Engineer**, **Product Manager**, or **Verifier** only for distinct architecture, stakeholder/explanation, or scientific/evidence questions.

## Delivery loop

1. **Intake and route** — Use the existing contract for a clear fix, a compact brief for a prototype, and a roadmap for dependent milestones. Stop planning-only requests at the proposed map, using authorized child issues when separate outcomes help.
2. **Inspect & implement** — Software Engineer inspects affected code, reproduces defects or gathers diagnostic evidence before fixing, implements the bounded slice, and runs author checks within scope.
3. **Independent review and repair** — Route substantive candidates, criteria, and test evidence to Test & Code Review Engineer. Consolidate findings and verify affected fixes until closure or an actual stop condition. Keep one cumulative review record on the development task (candidate, scope, checks, classified findings, closure checks, unchecked areas, verdict) and pass deltas only.
4. **Verified delivery and escalation** — Follow the shared landing and release gates. If implementation invalidates a material design assumption, return that question, new evidence, and history to the design owner or `engineering-design` without running parallel repair and redesign (retaining unaffected accepted work and routing missing empirical foundations to research or experiment). Engage Product Manager on demand for explanations, journey demos, or tradeoffs—never as technical approval or a mandatory stage. Use the shared canonical prefixes where cross-handoff durability helps, without inventing replacement names.
5. **Finish** — Return accepted scope, design rationale, gate decisions, review scope, executed checks, landing and rollback records (or MR fallback), limitations, and the release or next-slice decision—reconciling every requested output (including authorized benchmarks) independently of a narrow `PASS`.

## Readiness and operating targets

Evaluate readiness against the named target—**local prototype**, **integrated pilot**, **internal service**, or **live production operation**—across applicable **reliability, security, data handling, observability, operational ownership, rollback/recovery, and deployment evidence**. Report missing evidence explicitly rather than inferring production readiness from unit tests or technical `PASS`; rollout requires explicit release authority and adds no automatic product or GTM work.
