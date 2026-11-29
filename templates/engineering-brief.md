# Living engineering brief

Keep in one canonical repo-tracked file or shared workspace doc (surgical `multica doc get/edit` cited by doc ID + revision, synced with parent `multica issue metadata` keys `phase`, `candidate_sha`, `repair_cycles_used`, `canonical_doc_id` so living specs survive ephemeral per-run worktrees) to combine PRD, architecture, and roadmap in one canonical doc or index authoritative docs. Replace placeholders with real decisions/evidence, assign stable squad IDs only where applicable (skip empty categories), and use implementation task lists as a supplement—not a substitute.

## Current state and review index

- Current phase and intended transition:
- Brief/candidate/repository revisions:
- Current PRD, design, roadmap, and verification links:
- Gate: passed / blocked / not assessed, with criteria and evidence:
- Unresolved decision, owner, and consequence:
- Next action, owner, and authority:
- Selected mode and execution authority: roadmap plan or roadmap execution (use [quick MVP brief](quick-mvp.md) for an isolated demo):
- Parent issue, total budget, and current milestone/child links:

## Human decisions

Present a concrete scope/approach proposal (intended behavior, exclusions, engine/libraries or reuse, alternatives, assumptions, effort) before dependent detailed design, then the numbered roadmap before live child creation. Record technical `PASS` separately from human approval and reuse explicit approvals without re-asking.

| Decision | State | Human source and timestamp | Exact scope/revision | Permitted next action, budget and stop point |
| --- | --- | --- | --- | --- |
| Scope and approach | Proposed / approved / changes requested | Actual user instruction | Proposed behavior & approach | Detailed design in direction |
| Roadmap and backlog | Proposed / approved / changes requested | Actual user instruction | Numbered map & dependencies | Approved backlog (early drafts only if explicitly requested) |
| Implementation milestone | Proposed / approved / changes requested | Actual user instruction | Named MVP/children & design | Bounded execution, then reserved human review |

Use `[MVP01]` for demonstrable milestones and `[MVP01-SUB01]` for child outcomes (or `[SUB01]` for a flat map), stating explicit dependencies, stage, and parallel siblings—stable title numbers never replace issue IDs or dependency gates.

## PRD — problem and expected behavior

State the stakeholder problem, desired outcome, scope/non-goals, and operating target in plain language, separating observed needs, user instructions, and assumptions.

| Record | Statement | Provenance | Evidence or rationale | Priority / scope |
| --- | --- | --- | --- | --- |
| G-… / U-… | Goal or stakeholder story | user-required / inherited / provisional | Source of need | Current or later |
| FR-… / BR-… | Required behavior or domain rule | user-required / inherited / provisional / optional | Dependent outcome | Current or later |

| Criterion | Related requirement/rule | Observable check and acceptance threshold | Environment / data | Evidence status |
| --- | --- | --- | --- | --- |
| AC-… | Relevant IDs | Normal and consequential failure behavior | Defined scope | Planned / observed / independently checked |

Specify consequential units, workload, concurrency, accuracy, latency/throughput, resource, and compatibility bounds; record unknown values as open decisions rather than invented acceptance. `KPI-…` defines unit, population, window, and baseline (decisive thresholds belong in `AC-…`). Bounded learning prototypes may probe unknowns without claiming acceptance.

## Architecture — how the behavior will work

Define system boundary, component responsibilities, data/control flow (with a diagram when helpful), interfaces, schemas, units, invariants, state ownership, failure/recovery, and integration/operating constraints, tracing key choices to the PRD.

| Decision | Credible alternatives | Selected approach and evidence | Costs / limits / revisit condition |
| --- | --- | --- | --- |
| ADR-… | Viable options (plus simpler existing option) | Tradeoff rationale & evidence | What changes the decision |

Trace a representative scenario input-to-output plus a consequential failure path, separating supported claims, spike needs, and claims requiring independent qualified review (author checks never verify a design).

## MVP roadmap — demonstrable increments

Each increment delivers useful behavior or resolves a named uncertainty (never a module-coding list), starting from a bounded slice toward the intended operating target with revisable later scope.

| Increment | Outcome and scope | Dependencies / owner | Exit criteria and verification | Next decision / revisit trigger |
| --- | --- | --- | --- | --- |
| Learning prototype, if needed | Named uncertainty | Inputs & resources | Valid observation resolving/bounding it | Continue / redesign / stop |
| Useful MVP | End-to-end stakeholder behavior | Accepted requirements/design | Applicable `AC-`s + independent checks | Accept scope / next increment |
| Intended operating target | Maintenance/integration/rollout | Env & accountable owner | Representative ops, observability, recovery, target proof | Authorized rollout or gap |

Replace inapplicable sample rows with actual increments (no implied commercial/GTM expansion); select a slice, implementation plan, and permitted resources only once readiness criteria pass.

For multiple verifiable outcomes, parallel owners, or milestone dependencies, create real [child issues](work-package.md) under available authority before implementation—mapping sequential barrier waves to `--parent <id> --stage <N>` and cross-slice prerequisites to `--blocked-by <id>` (`backlog` when planning-only or awaiting human/gate checkpoints, `todo` only for approved auto-advancing stages; record real keys, never placeholders):

| Child issue link | Output / owner | Dependencies and stage (`--stage` / `--blocked-by`) | Acceptance / reviewer | Work budget / remaining (`issue usage`) | Gate decision and evidence |
| --- | --- | --- | --- | --- | --- |

Activate only ready, authorized children: keep implementation/review detail there, post milestones/blockers/decisions on the parent, and verify integrated acceptance before completion.

## Questions, risks and review findings

| Record | Evidence / question | Blocks which action? | Owner and resolution / closure condition |
| --- | --- | --- | --- |
| OP-… | Unresolved choice or missing knowledge | Named gate or nonblocking | Decision/evidence needed |
| RISK-… | Plausible adverse outcome + mechanism | Current or later scope | Mitigation or accepted exposure |
| FINDING-… | Observed problem, candidate, reproduction | Violated criterion + impact | Repair, independent closure proof, attempt history |

Keep accepted assumptions with justification, scope, and revisit trigger. Renames or approach switches never erase repair history; `FINDING-`s are observed problems (not speculative `RISK-`s), and nonblocking `OP-`s never stall unrelated work.

## Gate and deliverable record

| Phase / transition | Exact artifacts and criteria | Passed / blocked / not assessed | Evidence and decision owner | Next owner |
| --- | --- | --- | --- | --- |
| Requirements ready | PRD revision + relevant IDs | Actual state | Evidence | Owner |
| Design ready | Architecture + consequential decisions | Actual state | Review scope | Owner |
| Slice ready to build | Roadmap increment + validation plan | Actual state | Decision + remaining limits | Owner |
| Candidate verified | Candidate + applicable criteria | Actual state | Independent result | Owner |
| Named target accepted | All requested outputs + readiness scope | Actual state | Accountable decision | Owner |

Account for each requested deliverable separately before final handoff: planned runs != measurements, smoke checks != comparative benchmarks, and narrow repair `PASS` != unreviewed criteria. Keep missing required outputs `partial`/`blocked` until resolved or explicitly descoped; `PASS` permits verified direct landing on authorized dev/integration branches (landed SHA + `git revert <sha>` / `git revert -m 1 <merge-sha>` rollback), while `main`/`master`/production branches require explicit release authority.

## Human review summary

Post a self-contained ticket/chat summary—understandable without reconstructing run history—covering the problem, design fit, mechanism, what was built/tested, strongest evidence, limits, and current decision. Cite inline workspace code paths or `multica doc` IDs + revisions (never clickable `file://` links) to this brief and evidence, adding compact tables, excerpts, `--attachment` items, or fenced `mermaid`/`html` visuals when helpful (never full-file uploads instead of explanation).
