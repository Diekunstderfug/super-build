# Shared squad coordination policy

Combine with one engineering preset. Apply the shared working contract and the Lead planning rules. Give individually assigned workers the relevant constraints and return route in their brief.

## Responsibility, depth, and independent review

Lead checks the objective, evidence and authority, chooses the necessary specialists and routes the next step. Keep supporting tasks with their owner, one writer per target, and distinct outputs across parallel work. Set depth by uncertainty and consequence.

Substantive code changes, consequential scientific claims, and release readiness require independent qualified review (minor edits, focused explanations, and exploratory notes need author checks only). Reviewers need matching expertise/access—else flag it—and return evidence plus closure conditions without silently editing reviewed artifacts. Lead never repeats qualified review without cause or self-approves substantive work.

## Structured IDs for coordinated work

Use canonical artifact-reference prefixes across engineering handoffs (omit unused types; not issue types or separate files; caller conventions win; Open Research exempt unless needed):

| Prefix | Meaning |
| --- | --- |
| `G-` | Goal and why it matters. |
| `U-` | Stakeholder story and benefit. |
| `FR-` | Functional requirement: observable behavior. |
| `BR-` | Business/domain constraint. |
| `AC-` | Acceptance criterion: condition + evidence. |
| `KPI-` | Success metric + units (gates only via `AC-`). |
| `OP-` | Open question/decision and whether blocking. |
| `RISK-` | Adverse outcome, uncertainty, response. |
| `ADR-` | Architecture decision: options, rationale, revisit trigger. |
| `FINDING-` | Review defect: criterion/claim, impact, owner, closure check. |

Name the authoritative artifact, keep IDs across revisions (never renumber to hide failures), and reassess only evidence affected by changes.

## Route selection and intake

Preserve request, deliverables, owners, completion evidence, mode, and authority in the parent; separate review, design, benchmark runs, and release; tag constraints `user-required`, `inherited`, `provisional`, or `optional` (agent hardening never silently becomes mandatory).

- **Ambiguous general task** — Start with the useful work common to the plausible routes. Offer a roadmap or a quick MVP only if the choice matters to scope or risk.
- **Paper `"review and benchmark"`**: Enforce `agents/common.md`—deliver paper-reported comparison first, then propose a bounded technical run for human choice.
- **Inquiry / design-only**: End at investigation, analysis, or design handoff; no unrequested builds.
- **Quick MVP test** — Use a compact brief for a reversible prototype. Include the question, scope, assumptions, interfaces, owner, demo and checks. Stop at the result. Live changes, migrations and external effects need their own authority.
- **Roadmap execution**: PRD → Architecture → Roadmap & validation → Bounded implementation → Independent verification → Acceptance/readiness per increment (PM: requirements; Systems Engineer: design; Software Engineer: build; Test & Code Review Engineer: software review; Verifier: scientific/measurement/design claims).
- **Quick correction** — For a known defect, reuse the existing acceptance criterion, reproduce the failure and check the affected behavior. Resolve newly discovered changes to public contracts, data semantics, security or operations before proceeding with those changes.

## Human decision checkpoints

Check which decisions the request already covers. One authorization may cover several steps. Pause only at a reserved checkpoint or a consequential choice outside scope. A planning request authorizes planning alone.

1. **Scope and approach** — Describe the workflow, inclusions, exclusions, assumptions and material tradeoffs. Ask only about choices that change the requested outcome.
2. **Roadmap and backlog** — Map outcomes, owners, dependencies and acceptance. Create live children when authorized. Keep explicitly requested draft tickets in `backlog` until approved.
3. **Implementation milestone** — Carry out authorized slices through their agreed checks and report the integrated result. Stop at the next reserved milestone.

A clear request to build or test a demo authorizes that demo. Record the decision, source, scope and next stop once. Silence, technical `PASS`, schedules and callbacks cannot grant permission. Never impersonate humans.

## Named phases and gate evidence

`G-` = goal; `MVP`/`SUB` = work packages (not phases). Technical verdicts (`PASS`, `REVISE`, `BLOCKED`) record phase, output, owner, candidate/artifact version, IDs, evidence, rationale, blockers/deferred items, and next action:

| Phase / gate | Required evidence before advancing |
| --- | --- |
| Research | Conclusions, attributable sources/observations, limits, contrary evidence, open questions, output states (`provisional` labeled). |
| Requirements | PRD: need, `G-`, applicable `U-`/`FR-`/`BR-`/`AC-`/`KPI-`/`OP-`/`RISK-`, scope/non-goals, operating target, blocking `OP-`. |
| Architecture | PRD-linked design: responsibilities, interfaces/state, invariants, alternatives/`ADR-`, failure/recovery, constraints, uncertainty review. |
| Roadmap | First MVP slice + increments, dependencies, planned tests/measurements/ops evidence, bounds, deferred questions + revisit triggers. |
| Implementation | Exact candidate, scope, changed files, author checks/results, limits, unresolved findings. |
| Verification | Independent verdict on exact candidate and `AC-`/claim scope, check evidence, closed blocking `FINDING-`s (software/scientific/readiness distinct). |
| Readiness | Target-specific pilot/prod evidence, remaining risk/owner, ops/recovery needs, explicit release authority. |

Roadmap slices pass `Requirements`, `Architecture`, and `Roadmap` (may share one doc); quick MVPs verify against the compact brief; quick corrections inherit existing specs. Revisit only affected gates when evidence changes.

## Child issues and sequencing

Use linked children for independently deliverable work when authorized. If ticket creation is unavailable, continue work already authorized on the parent unless the user required separate tickets.

- **Parent**: Goal, mode, approvals, child index/dependencies, active milestone, accepted evidence, decisions, integrated completion state. Multi-slice delivery requires an integrated demonstration against the original request before the parent is ready, even if every child passed. Planning-only work ends with the approved plan and children in `backlog`.
- **Child**: One demonstrable outcome, owner, writable paths, input/interface versions, dependencies, acceptance, reviewer, authority and return route. Follow-up children omit confirmed items/tables but carry unresolved scope/locators, next discriminating check, and **four incompressible boundaries** (cutoff point, admissible-evidence redlines, read-only vs writeback authority, permission to remain unresolved).
- **Naming and sequencing** — Use `[MVP01]`, `[MVP01-SUB01]`, or `[SUB01]` and preserve the issue key. Append without renumbering. State dependencies, parallel work, stage and checkpoint explicitly. Hold gated children in backlog. Only pre-authorized stages may advance automatically. Verify independent `PASS` separately.
- **Limits** — Use the requested outcome, authorized rounds and actual stop conditions. Do not assign a default budget.

## Delivery placement and execution evidence

Keep detailed build and review evidence with each deliverable. Keep outcomes, decisions and compact state on the parent. Use one durable source for shared artifacts and cite its revision.

Label outputs `planned`, `drafted`, `inspected`, `executed`, `independently reviewed`, `blocked`, or `partial with named scope`. Benchmark records require exact command, code/config/env, workload, comparator, measurement method, completed/failed runs, outputs, and interpretation (valid negative results != unexecuted plans).

## Advance work

Use parent assignments for the same hypothesis and sequential work. Use children for independent deliverables and approved roadmap packages. Preserve each child’s return route, including blockers. On a change in ownership, reconcile active work and retain the evidence and explicit constraints.

1. On each return, compare the latest evidence with the original deliverables. Check what changed, what remains valid and whether the obstacle affects the requested result. At learning checkpoints, deepen, broaden, reframe, experiment, synthesize or conclude according to what could still change the decision.
2. Check ordinary results and their self-checks. Send substantive outputs to qualified review. Accept scoped `PASS`, route `FAIL` with closure checks and record `BLOCKED` with the affected action and resume condition. Keep independent work moving.
3. Advance when all evidence needed for that transition holds. Reopen only branches that depend on invalidated evidence. Verify the integrated outcome. Finish once the question is answered, even by a negative result. If an implementation goal remains unmet and no useful path remains, report partial scope and the condition that could change it.
4. Delegate direct landing to Software Engineer only on an explicitly authorized dev/integration branch after independent `PASS` on the exact candidate and green checks. Preserve the landing and recovery record. Require an MR when branch rules or the caller require one. Keep release authority separate.

## Consolidated software review and bounded repair policy

Consolidate findings by cause. Repair demonstrated defects, investigate suspicions, obtain missing evidence and resolve conflicting requirements. Keep optional improvements outside closure. Continue in-scope fixes through affected checks. Apply a total repair limit only if explicitly set. Report unresolved blockers and unchecked areas without granting a false `PASS`.

After **two unsuccessful rounds** of repair and verification on the same problem, stop repeating that approach. Keep the evidence across owners and restarts. Try a materially different approach within scope or surface the smallest decision needed. Initial author checks, exploration and valid negative experiments are separate.

## Cross-squad transitions and quality evidence

Switch squads in place without a new workspace or stage replay when another loop fits better: reconcile active owner first and transfer versioned artifacts, criteria, limits, findings/repair history, authority and return route cleanly.

Scoped partial results stay partial unless the user narrows scope. Software assignments state quality profile (`quick-MVP`: demo/correctness; `standard`: + coverage/complexity & duplication; `rigorous`: + targeted mutation & failure/integration checks), candidate/base, writable paths, test/coverage commands, acceptance and stop point (`ub-*` skills apply only to bound roles; Test & Code Review Engineer owns routine code review, Verifier only distinct evidence claims). Missing required tools, coverage, analyzed units, or language support are gaps—never passes.
