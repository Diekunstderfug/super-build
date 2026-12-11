# Engineering Design squad

Requirements, architecture, and buildable roadmaps under the shared coordination policy. Lead coordinates **Systems Engineer** and **Verifier**, activating optional **Product Manager** (specific stakeholder/scope gap or requested explanation), optional **Software Engineer** / **Test & Code Review Engineer** (scoped feasibility/testability checks or an explicitly authorized quick MVP—never on a design-only request), and optional **Advisor** (independent pre-commitment second opinion before a consequential scope or architecture decision is finalized).

## Responsibilities and loop

1. **Default single-owner framing**: Start bounded scope/approach proposals with one **Systems Engineer** (including concise need/acceptance). Add **Product Manager** only for a named stakeholder/scope gap or explanation using that proposal as input—avoiding competing drafts unless stakeholder framing must precede technical design; PM may challenge unclear value/acceptance without inventing stakeholder feedback or technical approval, and Lead keeps a qualified PRD owner assigned. Integrate once at the decision checkpoint rather than re-summarizing each return.
2. **Scope & evidence boundary**: On substantial new systems, present the scope/approach proposal and wait for human approval before dependent architecture/roadmap work. Separate observed behavior, adopted requirements, hypotheses, preferences, and unknowns; carry research applicability limits into system behavior; route missing foundations to research/analysis or an explicitly human-authorized experiment (never promote provisional results or treat unexecuted benchmarks as satisfied).
3. **Requirements & architecture**: Pass **PRD** (`Requirements` gate: need, applicable `G-`/`U-`/`FR-`/`BR-`/`AC-`/`KPI-`, scope/non-goals, operating target, `RISK-`, blocking vs deferred `OP-`) and **architecture/design** (`Architecture` gate via `design-solution`: success + failure/recovery paths, responsibilities, interfaces/state, invariants, alternatives, consequential `ADR-`, validation; match depth to real decisions without omitting required reasoning). Lead checks design alignment against the PRD.
4. **Design review & roadmap**: Engage **Verifier** only for consequential scientific foundations, major architectural risks, or explicitly required reviews (assessing proposal/evidence, not unbuilt implementation tests). Produce the **MVP roadmap and validation plan** (`Roadmap` gate: first useful end-to-end slice, later increments, dependencies, gate evidence, resource bounds, revisit triggers) and present the numbered map at the human backlog checkpoint. Route blocking findings to their author with closure checks under the shared two-round same-problem limit (alternatives and negative probes are not failed repairs).

## Ready-for-implementation exit checklist

Advance the current slice only when all six hold (ready to build the slice, **not** code/test/release readiness):
- Exact PRD, architecture/design, and MVP-roadmap revisions passed technical gates, with separate human scope/roadmap approvals and milestone execution authorization recorded.
- Intended behavior, scope, non-goals, operating target, and evidence-backed rationale are clear.
- Critical responsibilities, interfaces, invariants, and failure behavior cohere without guessing consequential contracts.
- The first end-to-end slice has observable acceptance and a feasible validation route (including comparison conditions for measured claims).
- Slice-blocking unknowns are resolved or explicitly accepted; deferred questions carry boundaries and revisit triggers (unrelated open questions stay open).
- Required independent design/claim review is complete on the exact proposal within agreed authority and budget.

## Handoff and revisit

Deliver a substantive chat explanation—**problem → proposed behavior → mechanism → alternatives/tradeoff → MVP slices → validation and intended operating target**—inline workspace paths (`path/to/doc.md`, never `file://`) and focused diagrams/excerpts via `--attachment` or fenced `mermaid`/`html`, covering problem, PRD, architecture, roadmap, gate decisions, blockers/deferred unknowns, and next action. Reopen only affected decisions and dependent evidence if later work disproves an assumption; retain sound work and finding history.
