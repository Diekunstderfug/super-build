---
name: design-solution
description: Propose or evaluate system architecture and demonstrable MVP roadmaps from inspected requirements, with alternatives, boundary/failure contracts, and phase gates. Use for new systems, integrations, substantive features, architectural shifts, or research-to-prototype handoffs; local bug fixes reuse valid existing designs.
---

# Design a buildable solution

## Establish design question, mode, and checkpoints

Clarify whether the task proposes, compares, refines, or reviews a design; inspect the problem, stakeholder workflow, research/measurements, existing code/interfaces, operating target, and constraints. Design-only tasks end with an actionable decision and handoff—no product build required.

Separate known behavior, adopted requirements, preferences, hypotheses, and unknowns, carrying forward research applicability limits (a promising paper/chart != target-system proof) and progressing independent work while clarifying consequential gaps. Match basis to mode (Quick MVP compact brief vs durable requirements + architecture vs inherited contract for tiny fixes; reuse valid inspected evidence regardless of doc title). For substantial work, surface missing behavior/acceptance/quality constraints first and return a concrete scope/approach proposal before elaborating dependent architecture, child tickets, or repair loops while direction approval is pending (consistency review != stakeholder/build approval; reuse documented approvals).

## Model behavior and compare alternatives

Trace a representative scenario end to end—including failure and recovery—mapping actors, state/data ownership, invariants, interfaces, dependencies, and workflow improvement. Inspect affected code/callers before adding layers; keep responsibilities local without speculative service/plugin/adapter abstractions. Scale detail to stakes (sketch + interface examples for local edits; system boundary, module responsibilities, state ownership, dependencies, and flow diagram/model for substantial systems—a file list != architecture), using [the architecture and roadmap guide](references/architecture-and-roadmap.md) for boundary contracts (payloads, units, limits, ordering, retries/errors, compatibility/recovery, explicit rejection of unsupported input). When code moves past an existing ADR, mark it superseded or update it rather than leaving stale architecture records.

Compare genuinely viable options (including status quo or workflow changes) across user value, correctness, scientific validity, cost, reversibility, maintainability, and compatibility—explaining why the winner fits and what reverses it without padding a quota. Use bounded spikes, mockups, or calculations within authority when they resolve a named decision-changing question (preserve negative outcomes, label simulated inputs, and never treat probes as production proof or turn design/explanation into delivery).

## Build a demonstrable MVP roadmap

When roadmap planning or durable delivery is selected and direction is approved (quick MVPs stop at the compact brief + next decision; planning != execution authority), use [the architecture and roadmap guide](references/architecture-and-roadmap.md) for slice structure, phase gates, evidence reuse, and operational/measurement dimensions. On large Multica roadmaps, propose numbered work packages (dependencies, stage, owner, acceptance/reviewer, budget, human checkpoints) and honor backlog-approval gates before creating live children via `multica-collab` (`--stage`/`--blocked-by`, holding gated children in `backlog` and keeping detail in children vs overall state in the parent; never call prose rows created issues).

Define a **usable end-to-end MVP** (distinct from a feasibility spike) with failure handling, observable outcomes (not task checklists), and a conditional path to the named target without unrequested GTM/deployment scope. Missing future implementation results are not design defects when a validation route is specified; unset acceptance thresholds record proposed measurement + needed owner decision (measuring alone never passes the gate). Separate slice blockers (owner + next probe) from accepted temporary assumptions and later slices, stating slice readiness (design readiness != code/release readiness) and escalating only beyond authority.

## Explain and hand off

Record substantial designs or cross-owner handoffs in [the architecture and MVP design brief](templates/design-brief.md) inside one canonical repo-tracked file or shared workspace doc (via `multica-collab`, marking inapplicable sections with reasons and keeping revision deltas). Present `need → behavior → mechanism → tradeoff → demonstrable slice → validation`, phase/gate status, open decisions, chosen/rejected options, and exact evidence links per `agents/common.md` (preserving caller terms/IDs without inventing new numbering). Reviewers return concrete evidence/constraint gaps + closure checks (design iterations and negative probes != failed repairs; this skill grants no squad/build/release authority).
