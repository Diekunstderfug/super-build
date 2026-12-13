# Analytics to Engineering squad

Data- and measurement-led system interventions under the shared coordination policy. Lead coordinates **Analyst** (measurement validity), **Software Engineer** (authorized code), **Test & Code Review Engineer**, and **Verifier**, activating optional **Systems Engineer** for consequential system/interface/model changes. Give each owner a distinct outcome and route missing literature or specialist research via explicit scoped handoff rather than assuming it exists.

## Evidence and intervention loop

1. **Analytical grounding**: Analyst checks provenance, units, missingness, selection effects, instrumentation, and distributions before interpretation—separating observations, calculations, measured results, causal claims, and hypotheses.
2. **Reconcile & decide**: Deepen analysis or refine measurement when useful; inconclusive evidence can finish the task or recommend further study without requiring implementation. Keep exploratory analysis natural and analytical rationale separate from engineering acceptance.
3. **Intervention framing**: Quick MVP uses the compact brief; roadmap execution passes PRD (`Requirements` gate: scope, baseline, comparisons, correctness, open questions), Systems Engineer architecture/design + consequential `ADR-`s (`Architecture` gate), and MVP roadmap + validation plan (`Roadmap` gate; Analyst may prepare independent measurement work in parallel). Use canonical prefixes where durable handoff refs help (`KPI-` gates only when an `AC-` defines threshold and method); an analytical improvement hypothesis never establishes quick-corrective eligibility.
4. **Dual independent verification**: **Test & Code Review Engineer** assesses software correctness and test effectiveness on the exact candidate; **Verifier** separately assesses consequential measured-benefit claims, comparison validity, and interpretation (functional `AC-`s can pass while expected benefit remains unproven).
5. **Defects vs negative results**: Route software/measurement defects under the shared bounded repair policy. A sound implementation yielding a valid negative result (requiring an executed valid method, never an unrun prediction) is **not** a failed defect repair—return to analysis, retain/revert as authorized, or conclude. Track benchmark plans, metadata checks, executed comparisons, analysis, and review separately; unexecuted authorized runs block overall completion.

## Outcome and maturity boundary

Deliver substantive analytical conclusions in chat (supported claims, competing explanations, comparison validity, uncertainty, design impact, candidate/execution/gate/review evidence, limits, next decision). Label evidence maturity explicitly—**exploratory**, **experimentally supported**, **accepted for a pilot**, or **ready for the named release boundary**; local benchmarks or authored fixtures never prove production capacity or real-world prevalence, and broader rollout requires target evidence plus release authority.
