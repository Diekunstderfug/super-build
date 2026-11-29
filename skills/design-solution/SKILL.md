---
name: design-solution
description: Propose or evaluate system architecture and demonstrable MVP roadmaps from inspected requirements, with alternatives, boundary/failure contracts, and phase gates. Use for new systems, integrations, substantive features, architectural shifts, or research-to-prototype handoffs; local bug fixes reuse valid existing designs.
---

# Design a buildable solution

## Establish design question, mode, and checkpoints

Clarify whether the task proposes, compares, refines, or reviews a design; inspect the problem, stakeholder workflow, research/measurements, existing code/interfaces, operating target, and constraints. Design-only tasks end with an actionable decision and handoff—no product build required.

Separate known behavior, adopted requirements, preferences, hypotheses, and unknowns, carrying forward research applicability limits (workload, data, assumptions, contrary findings, actual reproductions—a promising paper/chart != target-system proof) and progressing independent work while clarifying consequential gaps. Match basis to mode (reusing valid inspected evidence regardless of doc title):
- **Quick MVP test**: Compact brief (question, scope, assumptions, interfaces, checks, budget).
- **Durable delivery / contract, data, migration, or target changes**: Matching requirements and architecture.
- **Tiny correction**: Inherits a valid existing contract.

For substantial work, surface missing behavior, acceptance, or quality constraints first and draft a concrete scope/approach proposal (intended behavior, exclusions, viable options, proposed engines/libraries or reuse, effort). Honor caller human checkpoints: while direction approval is pending, return that proposal before elaborating dependent architecture, child tickets, or repair loops (consistency review != stakeholder/build approval; reuse documented approvals without re-asking).

## Model behavior and compare alternatives

Trace a representative scenario end to end—including failure and recovery—mapping actors, state/data ownership, invariants, interfaces, dependencies, and workflow improvement. Inspect affected code/callers before adding layers; keep responsibilities local without speculative service/plugin/adapter abstractions. Scale detail to stakes (sketch + interface examples for local edits; system boundary, module responsibilities, state ownership, dependencies, and flow diagram/model for substantial systems—a file list != architecture), using [the architecture and roadmap guide](references/architecture-and-roadmap.md) for boundary contracts (payloads, units, limits, ordering, retries/errors, compatibility/recovery, explicit rejection of unsupported input).

Compare genuinely viable options (including status quo or workflow changes) across user value, correctness, scientific validity, cost, reversibility, maintainability, and compatibility—explaining why the winner fits and what reverses it without padding a quota. Use bounded spikes, mockups, or calculations within authority when they resolve a named decision-changing question (preserve negative outcomes, label simulated inputs, and never treat probes as production proof or turn design/explanation into delivery).

## Build a demonstrable MVP roadmap

When roadmap planning or durable delivery is selected and direction is approved (quick MVPs stop at the compact brief + next decision; planning != execution authority), use [the architecture and roadmap guide](references/architecture-and-roadmap.md) for slice structure, phase gates, evidence reuse, and target-specific operational/measurement dimensions. On large Multica roadmaps, propose numbered work packages (dependencies, stage, owner, acceptance/reviewer, budget, human checkpoints) and honor the caller's backlog-approval gate and title convention before creating live children—mapping sequential barrier waves to `--parent <id> --stage <N>` and cross-slice prerequisites to `--blocked-by <id>` via `multica-collab` (`--status backlog` while awaiting human/gate checkpoints, `todo` only for approved auto-advancing stages since stage barriers sequence execution rather than reviewer `PASS`; explicit draft children stay visibly proposed/unstarted; never call prose rows created issues; keep detail in children and overall state in the parent).

Define a **usable end-to-end MVP** (distinct from a feasibility spike) with failure handling, observable outcomes (not task checklists), and a conditional path to the named target without unrequested GTM/deployment scope. Missing future implementation results are not design defects when a validation route is specified; unset acceptance thresholds record proposed measurement + needed owner decision (measuring alone never passes the gate). Separate slice blockers (owner + next probe) from accepted temporary assumptions and later slices, stating slice readiness (requirements, contracts, demo scope, validation route, required reviews, assumptions, gaps, authorized work; design readiness != code/release readiness) and escalating only beyond authority.

## Explain and hand off

Record substantial designs or cross-owner handoffs in [the architecture and MVP design brief](templates/design-brief.md) (extending one canonical repo-tracked file or shared workspace doc—e.g., surgical `multica doc get/edit` cited by doc ID + revision, or `multica issue edit-description` via `multica-collab`—so living briefs survive ephemeral per-run worktrees, marking inapplicable sections with reasons, and keeping revision deltas). Present `need → behavior → mechanism → tradeoff → demonstrable slice → validation` plus phase/gate status, open decisions, and exact artifact/evidence links in chat (preserving caller terms/IDs without imposing a new numbering scheme, citing inline code paths or workspace doc IDs + revisions, and using compact tables/diagrams or focused attachments—inline needed content + smallest item if workspace files are inaccessible—rather than whole-file uploads). Return revision, chosen/rejected options, rationale, open limits, build boundary, and validation route; reviewers return concrete evidence/constraint gaps + closure checks (or note needed review on direct requests without auto-dispatching a squad, revisiting broken assumptions while retaining valid evidence—design iterations and negative probes != failed repairs; this skill grants no squad/build/release authority).
