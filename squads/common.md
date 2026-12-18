# Shared squad coordination policy

Combine with one engineering preset under the shared working contract and Lead planning rules. Pass relevant constraints and the return route in each individually assigned worker's brief.

## Responsibility, depth, and independent review

Lead routes the smallest needed specialist set, matching depth to uncertainty and consequence while keeping supporting tasks with their owner and parallel outputs disjoint. Minor edits, focused explanations, and exploratory notes need author checks only; substantive work requires independent reviewers with matching expertise and access—flagging any gap and returning evidence plus closure checks without silently editing reviewed artifacts. Lead never self-approves substantive work or repeats qualified review without cause.

## Structured IDs for coordinated work

Use canonical section prefixes across engineering handoffs; omit unused types, defer to caller conventions, and leave Open Research exempt unless needed:

| Prefix | Meaning |
| --- | --- |
| `G-` | Goal and why it matters. |
| `U-` | Stakeholder story and benefit. |
| `FR-` | Functional requirement: observable behavior. |
| `BR-` | Business or domain constraint. |
| `AC-` | Acceptance criterion: condition + evidence. |
| `KPI-` | Success metric + units (gates only via `AC-`). |
| `OP-` | Open question or decision and whether blocking. |
| `RISK-` | Adverse outcome, uncertainty, and response. |
| `ADR-` | Architecture decision: options, rationale, revisit trigger. |
| `FINDING-` | Review defect: criterion/claim, impact, owner, closure check. |

Name the authoritative artifact, keep IDs stable across revisions without renumbering to hide failures, and reassess only evidence affected by changes.

## Route selection and intake

Record request, deliverables, owners, completion evidence, mode, and authority on the parent. Separate review, design, benchmark runs, and release; tag constraints `user-required`, `inherited`, `provisional`, or `optional`—agent hardening never silently becomes mandatory.

- **Ambiguous general task** — Start with useful work common to plausible routes; offer roadmap versus quick MVP only when the choice changes scope or risk.
- **Paper `"review and benchmark"`** — Follow the shared working contract: deliver the paper-reported comparison first, then propose a bounded technical run for human choice.
- **Inquiry or design-only** — Stop at investigation, analysis, or design handoff; start no unrequested builds.
- **Quick MVP test** — Use a compact brief (question, scope, assumptions, interfaces, owner, demo, checks) for a reversible prototype and stop at the result. Live changes, migrations, and external effects need separate authority.
- **Roadmap execution** — Advance per increment: PRD (Product Manager) → Architecture (Systems Engineer) → Roadmap & validation → Bounded implementation (Software Engineer) → Independent verification (Test & Code Review Engineer for software; Verifier for scientific/measurement/design claims) → Acceptance/readiness.
- **Quick correction** — Reuse existing acceptance criteria for a known defect, reproduce the failure, and verify affected behavior. Escalate newly discovered changes to public contracts, data semantics, security, or operations before proceeding with them.

## Human decision checkpoints

Check which decisions the request already covers; one authorization may span multiple steps. Pause only at a reserved checkpoint or an out-of-scope consequential choice. A planning request authorizes planning alone.

1. **Scope and approach** — State workflow, inclusions, exclusions, assumptions, and material tradeoffs; ask only choices that alter the outcome.
2. **Roadmap and backlog** — Map outcomes, owners, dependencies, and acceptance. Create live children only when authorized. Keep drafts inactive until approved.
3. **Implementation milestone** — Execute authorized slices through agreed checks, report the integrated result, and stop at the next reserved milestone.

A clear request to build or test a demo authorizes that demo. Record decision, source, scope, and next stop once. Silence, technical `PASS`, schedules, and callbacks never grant permission; never impersonate humans.

## Named phases and gate evidence

`G-` denotes a goal; `MVP`/`SUB` denote work packages, not phases. Technical verdicts (`PASS`, `REVISE`, `BLOCKED`) record phase, output, owner, candidate/artifact version, IDs, evidence, rationale, blockers or deferred items, and next action:

| Phase / gate | Required evidence before advancing |
| --- | --- |
| Research | Conclusions, attributable sources/observations, limits, contrary evidence, open questions, output states (`provisional` labeled). |
| Requirements | PRD: need, `G-`, applicable `U-`/`FR-`/`BR-`/`AC-`/`KPI-`/`OP-`/`RISK-`, scope/non-goals, operating target, blocking `OP-`. |
| Architecture | PRD-linked design: responsibilities, interfaces/state, invariants, alternatives/`ADR-`, failure/recovery, constraints, uncertainty review. |
| Roadmap | First MVP slice + increments, dependencies, planned tests/measurements/ops evidence, bounds, deferred questions + revisit triggers. |
| Implementation | Exact candidate, scope, changed files, author checks/results, limits, unresolved findings. |
| Verification | Independent verdict on exact candidate and `AC-`/claim scope, check evidence, closed blocking `FINDING-`s (software, scientific, readiness distinct). |
| Readiness | Target-specific pilot/prod evidence, remaining risk/owner, ops/recovery needs, explicit release authority. |

Roadmap slices pass `Requirements`, `Architecture`, and `Roadmap` (which may share one doc); quick MVPs verify against the compact brief; quick corrections inherit existing specs. Revisit only gates affected by changed evidence.

## Child issues and sequencing

Use linked children for independently deliverable authorized work; if ticket creation is unavailable, continue authorized work on the parent unless separate tickets were required.

- **Parent** — Goal, mode, approvals, child index/dependencies, active milestone, accepted evidence, decisions, and integrated completion state. Multi-slice delivery requires an integrated demonstration against the original request before closing the parent, even if every child passed. Planning-only tasks end with the plan and any expressly requested inactive drafts.
- **Child** — One demonstrable outcome, owner, writable paths, input/interface versions, dependencies, acceptance, reviewer, authority, and return route. Follow-up children omit settled items and carry only unresolved scope/locators, next discriminating check, and four incompressible boundaries: cutoff time/version, admissible evidence, read-only vs writeback authority, and permission to remain unresolved.
- **Naming and sequencing** — Use `[MVP01]`, `[MVP01-SUB01]`, or `[SUB01]`, preserving issue keys and appending without renumbering. State dependencies, parallel work, stage, and checkpoint explicitly. Hold gated children in a confirmed parked status or leave them unassigned without an automatic handoff. Only pre-authorized stages advance automatically. Verify independent `PASS` separately.
- **Limits** — Follow the requested outcome, authorized rounds, and actual stop conditions. Do not assign a default budget.

## Delivery placement and execution evidence

Keep detailed build and review evidence on each deliverable, compact outcomes and decisions on the parent, and shared artifacts in one durable versioned location.

Label outputs `planned`, `drafted`, `inspected`, `executed`, `independently reviewed`, `blocked`, or `partial with named scope`. Benchmark records must state exact command, code/config/env, workload, comparator, measurement method, completed/failed runs, outputs, and interpretation—keeping valid negative results distinct from unexecuted plans.

## Advance work

Keep single-hypothesis or sequential work on the parent and independent deliverables or roadmap packages in children, preserving each child's return route (including blockers) and reconciling active work and constraints when ownership shifts:

1. At each return or learning checkpoint, reconcile changed versus still-valid evidence against original deliverables and decide whether to deepen, broaden, reframe, experiment, synthesize, or conclude.
2. Check self-checks on ordinary work, route substantive outputs to qualified review, accept scoped `PASS`, route `FAIL` with closure checks, and log `BLOCKED` with resume conditions while independent work proceeds.
3. Advance once gate evidence holds, reopening only invalidated branches and verifying the integrated outcome; stop once answered (even by a valid negative result), or report partial scope and decision-changing conditions when no viable path remains.
4. Lead delegates landing to Software Engineer only on an authorized dev/integration branch after independent `PASS` on the exact candidate and green checks. Preserve landing and recovery records. When the user reserves PR review, Lead returns the PR link, candidate, independent verdict and unchecked areas together on the parent. Respect separate review, merge and release authority.

## Consolidated software review and bounded repair policy

Consolidate findings by shared cause. Repair demonstrated defects, investigate suspicions, obtain missing evidence, and escalate conflicting requirements while keeping optional improvements outside closure. Continue in-scope fixes through affected checks. Apply a total repair limit only if explicitly set, and report unresolved blockers or unchecked areas without granting a false `PASS`.

After **two unsuccessful rounds** of repair and verification on the same problem, stop repeating that approach: preserve evidence across owners and restarts, try a materially different in-scope approach, or surface the smallest needed decision. Initial author checks, exploration, and valid negative experiments do not count as failed repairs.

## Cross-squad transitions and quality evidence

Switch squads in place without a new workspace or stage replay when another loop fits better—reconciling active owners first and transferring versioned artifacts, criteria, limits, finding/repair history, authority, and return route cleanly.

Scoped partial results remain partial unless the user narrows scope. Software briefs state quality profile (`quick-MVP`: demo/correctness; `standard`: + coverage/complexity & duplication; `rigorous`: + targeted mutation & failure/integration checks), candidate/base, writable paths, test/coverage commands, acceptance, and stop point (`ub-*` skills apply only to bound roles; Test & Code Review Engineer handles routine software review, Verifier only distinct evidence claims). Missing required tools, coverage, analyzed units, or language support are evidence gaps, never passes.
