# Shared squad coordination policy

Combine with one squad preset. Multica injects a Squad Member Brief (`multica squad briefs <squad-id>`) on **squad-assigned issues**, not on `--to-id` child issues or direct runs—keep specialist prompts squad-agnostic, never paste this policy into comments, and send 2–4 bullet delta briefs per dispatch.

## Responsibility, depth, and independent review

Lead reads objective, evidence, authority, and budget; activates only needed specialists; maintains state; routes review/repairs; and selects the next authorized transition. Keep supporting tasks with their owner, one writer per target, and distinct outputs across parallel work. Set depth by uncertainty and consequence.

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

- **Ambiguous general task**: Offer once: **Roadmap plan** (outcomes, dependencies, gated backlog; build pending) vs **Quick MVP test** (bounded demo/experiment, evidence, decision), recommending one with first outcome, effort, and tradeoff. Wait before dependent builds while read-only inquiry continues. Reuse explicit modes/approvals.
- **Paper `"review and benchmark"`**: Enforce `agents/common.md`—deliver paper-reported comparison first, then propose a bounded technical run for human choice.
- **Inquiry / design-only**: End at investigation, analysis, or design handoff; no unrequested builds.
- **Quick MVP test**: Reversible isolated prototype under one compact brief (question, scope/exclusions, assumptions, minimum interfaces, demo/measurement, checks, owner, budget, stop condition; no full PRD/roadmap). Stop at result/decision; live ops, migrations, and external effects still require full authority.
- **Roadmap execution**: PRD → Architecture → Roadmap & validation → Bounded implementation → Independent verification → Acceptance/readiness per increment (PM: requirements; Systems Engineer: design; Software Engineer: build; Test & Code Review Engineer: software review; Verifier: scientific/measurement/design claims).
- **Quick corrective route**: Tiny restoration of specified behavior meeting **all five exclusions**—no (1) new product scope, (2) public contract change, (3) architecture decision, (4) migration/data-semantics change, or (5) consequential ops/security change (small diff/urgency/`"MVP"` never qualify). Record eligibility, criterion refs, reproduction, affected code, and checks; escalate if inspection reveals a substantive decision. Conditional quick assignments carry all five exclusions so the worker confirms eligibility before editing.

## Human decision checkpoints

Substantial new systems or direction shifts require three human checkpoints (reuse explicit prior approvals; `"roadmap"` authorizes drafting only; `PASS`, callbacks, silence, elapsed time, assignments, `autopilot`s, and child completion never approve):

1. **Scope and approach**: Concrete proposal (workflow, scope/exclusions, alternatives, stack/reuse, assumptions, effort); wait before dependent architecture/roadmaps.
2. **Roadmap and backlog**: MVP outcomes + numbered child map (dependencies, owners, acceptance, budgets, decision points); obtain approval before creating live children (explicit early-draft requests permit `backlog` records marked `"Proposed; awaiting human scope/roadmap approval."` with zero dependent work).
3. **Implementation milestone**: Record human authorization for exact slice/milestone, accepted design, budget, and stop point before dispatch; return demo + evidence before the next milestone unless multiple named milestones and total budget were pre-authorized.

Quick MVPs need all three only for unapproved consequential choices. Log checkpoints separately from technical gates (`decision | status | human source & timestamp | scope/revision | permitted next action | budget & stop point`). Never impersonate humans; while waiting, ask one clear question and block dependent resumption.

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

## Child issues, naming, and work budgets

After map approval, create linked children only for independently verifiable outputs, parallel disjoint-write owners, or milestone dependencies:

- **Parent**: Goal, mode, approvals, child index/dependencies, active milestone, accepted evidence, total budget, decisions, integrated completion state (planning-only parents finish on approved plan delivery while execution children stay `backlog`).
- **Child**: One demonstrable outcome, owner, writable paths, input/interface versions, dependencies, acceptance, reviewer, approval ref, budget, stop/return rule. Follow-up children omit confirmed items/tables but carry unresolved scope/locators, next discriminating check, and **four incompressible boundaries** (cutoff point, admissible-evidence redlines, read-only vs writeback authority, permission to remain unresolved).
- **Naming & sequencing**: Use `[MVP01]`, `[MVP01-SUB01]`, or `[SUB01]` (append without renumbering; Multica ID is authoritative). State `Depends on`, `Can run alongside`, `Stage`, and checkpoint explicitly. Map barrier waves to `--parent <id> --stage <N>` (`todo` auto-advances stages; `backlog` holds gate checkpoints—stage barriers sequence execution, not reviewer `PASS`) and prerequisites to `--blocked-by <id>`. Use `--status backlog` / `--no-start` for bookkeeping, check `issue runs --siblings` before overlapping edits, parallelize only disjoint writes under an integrator, and never double-dispatch via assignment + mention.
- **Work budgets**: Set a run/time/token bound per slice covering author + review + repairs, tracked via `multica issue usage` (`>=` lower bound when `unreported_task_count > 0`). Gaps, renames, agent switches, or new chats never reset budgets or checkpoints.

## Delivery placement and execution evidence

Follow `agents/common.md` and `multica-collab` for chat-first summaries, inline `path:line` / `multica doc` IDs (never `file://`), focused attachments, and durable docs across worktrees. Keep build/review detail in children and outcomes/decisions/compact state in the parent.

Label outputs `planned`, `drafted`, `inspected`, `executed`, `independently reviewed`, `blocked`, or `partial with named scope`. Benchmark records require exact command, code/config/env, workload, comparator, measurement method, completed/failed runs, outputs, and interpretation (valid negative results != unexecuted plans).

## Dispatch, re-entry, and runtime protocol

Keep delegation comments to **2–4 concise bullets** covering: (1) outcome, mode, scope, human approval ref, stop boundary; (2) candidate/versions, owner, writable paths; (3) depth, `output_language`, gate/review scope, execution obligations; (4) budget/stop rule (repairs add defect, attempt count, closure checks, remaining limit); (5) return thread (`--parent <trigger-comment-id>` without peer mentions; no worker-to-worker chains).

Prefer same-issue `@mention` (`handoff_mode: leader`) for single-hypothesis cycles and sequential build→review→land loops; split sub-issues (`sync-dag`) only for orthogonal parallel deliverables. Rely on Multica's built-in stage wakeup (inspect `wakeup list` first; never duplicate). On open child `in_review` waits, register `multica issue wakeup create <parent> --until-issue <child> --until-issue-state in_review --expires-in <budget> --on-timeout wake` on the squad-owned parent (workers hand back `BLOCKER:` via `in_review` or `@Squad`/`@Lead`, never stranding in `blocked`). Wakeups trigger inspection, not approval. Use `--steer <run-id>` for mid-run corrections.

**Re-entry**: Persist coordination scalars in `multica issue metadata` (`multica-collab`) and update status surgically via `edit-description`. On activation:
1. If the triggering partial worker reply carries `BLOCKER: none` and the comment thread already confirms required parallel returns remain missing (with no `advisor_severity=blocker`), skip `preflight` and call `multica squad activity` (`no_action`) in **1 tool call** and exit. Otherwise run `multica_collab.py preflight --issue <id> [--triage]`; act immediately on `BLOCKER:` stop-loss; inspect runs on missing callbacks without duplicating work.
2. Judge substance at learning checkpoints (deepen, broaden, reframe, experiment, synthesize, conclude).
3. Route substantive outputs to qualified review; accept scoped `PASS` (cite unmet criterion + evidence before reopening); route `FAIL` with closure checks; log `BLOCKED` without burning repair rounds.
4. Advance joins only when all required branches pass, repairing only failed branches and logging invalidated assumptions.

**Verified direct landing**: On explicitly authorized dev/integration branches after independent `PASS` on the exact candidate SHA and green checks, Lead authorizes Software Engineer to land directly via `multica_collab.py land` (or non-force Git fetch/merge/verify/push + `ls-remote` readback, honoring worktree `HEAD` rules and logging `git revert` rollback) without a mandatory MR. Fall back to an MR (preferring native Git review push like Codeup AGit v2 over external MCP) ONLY on branch-protection rejection or user request. `main`, `master`, and release branches always require explicit human release authority.

Keep squad-owned parents `in_progress` while active and `in_review` when ready (`done` follows human/integration authority); never alter status on another assignee's issue.

## Consolidated software review and bounded repair policy

Small software tasks default to **1 scoped review + 1 consolidated repair batch (if needed) + 1 closure/regression review** (1 repair cycle regardless of finding count); larger authorized tasks may set a higher ceiling. Classify findings as `demonstrated defect`, `suspected defect`, `missing evidence`, `conflicting expectations`, or `optional improvement`. Check remaining budget before repairs; never mask serious defects or grant false `PASS`.

Separately count **unsuccessful repair + verification of the same identified problem** (`0` at initial finding, `1` after first failed closure; consolidate overlaps; preserve across agents, runs, renames, and moves). After **two unsuccessful rounds** on that problem, halt that approach and surface evidence, suspected blocker, and smallest next decision. Lead may pivot to a materially different bounded approach within scope and budget (retaining prior failures); retrying the halted approach requires user steering. Discovery, analysis, valid negative studies, and author edit/test loops are exempt.

## Cross-squad transitions and quality evidence

Switch squads in place without a new workspace or stage replay when another loop fits better: reconcile active owner first and transfer versioned artifacts, criteria, limits, findings/repair history, authority, budget, and return route cleanly.

Scoped partial results stay partial unless the user narrows scope. Software assignments state quality profile (`quick-MVP`: demo/correctness; `standard`: + coverage/complexity & duplication; `rigorous`: + targeted mutation & failure/integration checks), candidate/base, writable paths, test/coverage commands, acceptance, budget, and stop point (`ub-*` skills apply only to bound roles; Test & Code Review Engineer owns routine code review, Verifier only distinct evidence claims). Missing required tools, coverage, analyzed units, or language support are gaps—never passes.
