---
name: design-solution
description: Develop or assess architecture and an MVP roadmap from inspected requirements, with alternatives, interface and failure contracts, phased demonstrations, and validation gates. Use for new systems, integrations, substantive features, architecture changes, or research-to-prototype handoffs; a corrective local fix can reuse its valid design.
---

# Design a buildable solution

## Establish the design question

Identify whether the task asks to propose a design, compare options, refine a decision, or review a proposal. Read the problem, stakeholder workflow, research/measurements, current code/interfaces, operating target, and constraints. A design-only request finishes with a usable decision and handoff—it does not require implementing the product.

Distinguish known behavior, adopted requirements, preferences, hypotheses, and unknowns. Preserve research applicability limits (workload, data, assumptions, contrary results, what was actually reproduced): a promising paper or chart does not prove a mechanism works in the target system. Clarify consequential gaps while progressing unaffected work.

Match requirements depth to the selected mode, reusing valid inspected evidence regardless of document title:
- **Quick MVP test**: Compact question/scope/assumptions/interfaces/checks/budget brief suffices.
- **Durable delivery / changed contracts, data semantics, migrations, or operating targets**: Require corresponding requirements and architecture.
- **Tiny correction**: May inherit a valid existing contract.

For substantial work, expose missing stakeholder behavior, acceptance, or quality constraints before selecting a production design. Draft a concrete scope/approach proposal (intended behavior, exclusions, credible alternatives, proposed engine/libraries or reuse, effort). Honor the caller's human checkpoints: while direction approval is pending, return that proposal before elaborating dependent architecture, ticket breakdowns, or repair loops. Technical consistency review is neither stakeholder acceptance nor implementation permission; reuse documented approvals without re-asking.

## Model behavior and compare approaches

Walk a representative scenario from trigger through result, including a failure/recovery path, mapping actors, state/data ownership, invariants, interfaces, and dependencies, and explaining how the proposed behavior improves the existing journey. Inspect affected code and callers before adding abstractions; keep responsibilities local and avoid speculative service/plugin/adapter layers.

Scale depth to the decision (sketch + interface examples for a local fix; system boundary, component/module responsibilities, state ownership, dependencies, and traversal model/diagram for substantial work—a file list is not an architecture). Consult [the architecture and roadmap guide](references/architecture-and-roadmap.md) for boundary contract checklists (inputs/outputs, units, limits, ordering, errors/retries, compatibility/recovery, observable rejection of unsupported input without silently broadening contracts).

When choices are consequential or uncertain, compare credible alternatives (including retaining current behavior or changing the workflow) across user value, correctness, scientific validity, cost, reversibility, maintainability, and compatibility—explain why the choice fits and what would reverse it without inventing options to fill a quota. Use a bounded spike, mockup, or calculation when it resolves material uncertainty within authority: state the decision-changing question first, preserve negative results, label temporary/simulated inputs, and treat a successful probe as non-production evidence without converting design/explanation tasks into delivery.

## Build a demonstrable MVP roadmap

Apply this section when the caller selected roadmap planning or durable delivery and scope/approach approval is present (a quick MVP needs only its compact brief and next decision, not a full roadmap; planning never authorizes execution). For large Multica roadmaps, first present proposed numbered work packages (dependencies, owner, acceptance/reviewer, budget, human decision points) and follow the caller's backlog approval gate and title convention before creating live children—explicit draft children stay visibly proposed and unstarted, and never claim prose rows are created issues. Keep detailed work in children and overall decisions/coverage in the parent.

Define a **useful end-to-end MVP** (distinct from a feasibility spike) with failure behavior, observable outcomes rather than task checklists, and a short conditional path to the specified target without adding unrequested commercial launch/deployment work. Use [the architecture and roadmap guide](references/architecture-and-roadmap.md) for increment structure, applicable phase gates, evidence reuse, and target-appropriate operational/measurement dimensions. Missing future implementation results are not design defects if the validation route is specified; if an acceptance threshold is unresolved, record the proposed measurement and needed owner decision—collecting a measurement alone cannot pass that gate.

Separate slice-blocking unknowns (assigning owner and next probe) from accepted temporary assumptions and later work. State a readiness assessment for the named slice (requirements basis, contracts, demonstrable scope, validation route, required reviews, accepted assumptions, missing evidence, authorized work). Resolve routine choices within authority and seek steering only where a consequential choice exceeds it; design readiness never certifies code correctness or release readiness.

## Explain and hand off the decision

Use [the architecture and MVP design brief](templates/design-brief.md) for substantial design or cross-owner handoffs (extending an existing canonical record when possible and marking genuinely inapplicable parts with a reason). Explain via need → behavior → mechanism → tradeoff → demonstrable increment → validation, preserving caller terminology/identifiers without imposing a new numbering scheme.

Maintain the authoritative design, roadmap, and gate status in one canonical local project artifact or the caller's chosen authoritative record, and post a substantive chat summary (architecture, key tradeoff, phase/gate status, next usable increment, open decisions, exact artifact/evidence links, compact table/excerpt/diagram, focused attachment only when useful—never a full-file upload substitute). Update the canonical record and report revision deltas.

Return revision, selected/rejected options, rationale, unresolved limits, implementation boundary, and validation route. Assigned reviewers assess the proposal against evidence and operating constraints and return concrete gaps with closure conditions; otherwise state needed qualified review and return to the requester without auto-dispatching a team. Revisit affected decisions when assumptions fail while retaining valid evidence (design iteration and valid negative probes are not failed repairs). This skill never selects squads or grants implementation or release authority.
