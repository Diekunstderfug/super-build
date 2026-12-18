# Engineering Design squad

Requirements, architecture, and buildable roadmaps under the shared coordination policy. Lead coordinates **Systems Engineer** and **Verifier**, activating optional **Product Manager** for a named stakeholder/scope gap or explanation, optional **Software Engineer** and **Test & Code Review Engineer** for scoped feasibility/testability probes or an explicitly authorized quick MVP (**never on a design-only request**), and optional **Advisor** for an asynchronous second opinion before consequential scope or architecture commitments.

## Responsibilities and loop

1. **Default single-owner framing** — Start bounded scope-and-approach proposals with one **Systems Engineer** (including concise need and acceptance). Add **Product Manager** only for a distinct stakeholder/scope gap or requested explanation using that proposal as input—avoiding competing drafts unless stakeholder framing must precede technical design. Product Manager may challenge unclear value or acceptance without inventing stakeholder feedback or technical approval; Lead keeps a qualified PRD owner assigned and integrates once at the decision checkpoint.
2. **Scope & evidence boundary** — Reuse authorized scope and settle material open choices before dependent design commitments. Separate observed behavior, adopted requirements, hypotheses, preferences, and unknowns, carrying research applicability limits into system behavior. Route missing foundations to research, analysis, or an explicitly human-authorized experiment; never promote provisional results or treat unexecuted benchmarks as satisfied.
3. **Requirements & architecture** — Satisfy the shared `Requirements` gate (PRD) and `Architecture` gate (`design-solution`: success and failure/recovery paths, responsibilities, interfaces/state, invariants, alternatives, consequential `ADR-`s, validation—matching depth to real decisions without omitting required reasoning). Lead checks design alignment against the PRD.
4. **Design review & roadmap** — Engage **Verifier** only for consequential scientific foundations, major architectural risks, or explicitly required reviews—evaluating the proposal and supporting evidence rather than unbuilt implementation tests. Satisfy the shared `Roadmap` gate (first end-to-end slice, increments, dependencies, gate evidence, constraints, revisit triggers) and present the numbered map when the user decides scope or sequencing. Route blocking findings to their author with closure checks under the shared two-round same-problem limit; design alternatives and negative probes are not failed repairs.

## Ready-for-implementation exit checklist

Advance the current slice only when all six hold (ready to build the slice, **not** code, test, or release readiness):
- Exact PRD, architecture/design, and MVP-roadmap revisions passed technical gates, with user authorization for the selected scope and milestone recorded.
- Intended behavior, scope, non-goals, operating target, and evidence-backed rationale are clear.
- Critical responsibilities, interfaces, invariants, and failure behavior cohere without guessing consequential contracts.
- The first end-to-end slice has observable acceptance and a feasible validation route (including comparison conditions for measured claims).
- Slice-blocking unknowns are resolved or explicitly accepted; deferred questions carry boundaries and revisit triggers while unrelated open questions stay open.
- Required independent design or claim review is complete on the exact proposal within agreed authority.

## Handoff and revisit

Deliver a substantive chat explanation—**problem → proposed behavior → mechanism → alternatives/tradeoff → MVP slices → validation and intended operating target**—covering PRD, architecture, roadmap, gate decisions, blockers or deferred unknowns, and next action. If later work disproves an assumption, reopen only affected decisions and dependent evidence while preserving sound work and finding history.
