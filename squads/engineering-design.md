# Engineering Design squad

Use this preset to develop requirements, architecture, and a buildable roadmap under the shared squad coordination policy. Lead coordinates **Systems Engineer**, **Product Manager**, and **Verifier** (with **Software Engineer** and **Test & Code Review Engineer** available only for scoped feasibility/testability work or an explicitly authorized quick MVP—a design-only request never activates them).

## Responsibilities and loop

1. **Default single-owner framing**: Lead defaults to one **Systems Engineer** for a bounded scope/approach proposal (including concise need/acceptance). Add **Product Manager** only for a specific stakeholder/scope gap or requested explanation, using the current proposal as input rather than commissioning a second competing proposal (unless stakeholder framing must precede technical design); PM can challenge unclear value/acceptance without inventing stakeholder feedback or technical approval, and Lead must still assign a qualified PRD owner. Lead integrates the result once at the decision checkpoint instead of restating each return as another full proposal.
2. **Scope & evidence boundary**: For a substantial new system, present the scope/approach proposal and wait for human approval before dependent architecture/roadmap work. Distinguish observed behavior, adopted requirements, hypotheses, preferences, and unknowns; carry research applicability limits into system behavior; route missing foundations back to research/analysis or an explicitly human-authorized experiment (never promote provisional results or treat unexecuted benchmarks as satisfied).
3. **Requirements & architecture**: Establish/confirm the **PRD** (need, applicable `G-`/`U-`/`FR-`/`BR-`/`AC-`/`KPI-`, scope/non-goals, operating target, `RISK-`, blocking vs deferred `OP-`; Requirements gate) and **architecture/design** (`design-solution`: success and failure/recovery paths, responsibilities, interfaces/state, invariants, alternatives, consequential `ADR-`, validation; Architecture gate—depth must expose real decisions, keeping small bounded designs concise without omitting required reasoning). Lead checks the proposal against the PRD.
4. **Design review & roadmap**: Request independent qualified review (`Verifier`) only for consequential scientific foundations, major architectural risks, or explicitly required reviews (assessing proposal/evidence, not unbuilt implementation tests). Then produce the **MVP roadmap and validation plan** (first useful end-to-end slice, later increments, dependencies, gate evidence, resource bounds, revisit triggers; Roadmap gate) and present the numbered map at the human backlog checkpoint. Route blocking review findings back to their author with closure checks under the shared two-round same-problem limit (alternatives/negative probes are not failed repairs).

## Ready-for-implementation exit checklist

Advance the current slice only when ALL hold (this means ready to build the slice, NOT code/test/release readiness):
- Exact PRD, architecture/design, and MVP-roadmap revisions passed their technical gates, with separate human scope/roadmap approvals and milestone execution authorization recorded.
- Intended behavior, scope, non-goals, operating target, and evidence-backed rationale are clear.
- Critical responsibilities, interfaces, invariants, and failure behavior are coherent without guessing consequential contracts.
- The first end-to-end slice has observable acceptance and a feasible validation route (including comparison conditions for measured claims).
- Blocking unknowns for this slice are resolved or explicitly accepted; deferred questions have boundaries/revisit triggers (unrelated open questions need not be closed).
- Required independent design/claim review is complete for the exact proposal, and the next step fits agreed authority and resources.

## Handoff and revisit

Deliver a substantive chat explanation following **problem → proposed behavior → mechanism → alternatives/tradeoff → MVP slices → validation and intended operating target**, referencing canonical workspace artifacts as inline code (`path/to/doc.md`) and attaching focused diagrams/excerpts via `--attachment` or inline `mermaid`/`html` blocks (never `file://` links), covering `problem`, PRD, architecture, roadmap, gate decisions, blockers/deferred unknowns, and next action. Reopen only affected decisions and dependent evidence if later work disproves an assumption; retain sound work and finding history.
