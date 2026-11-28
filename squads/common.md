# Shared squad coordination policy

Combine with one squad preset. On **squad-assigned issues**, any squad member receives a Squad Member Brief (`multica squad briefs <squad-id>`) containing squad instructions, whereas specialists on **individually assigned child issues** (`--to-id <agent-id>`) or direct specialist tasks do not—keep specialist prompts reusable without embedded squad rules, never paste this policy wholesale into comments, and pass the 2–4 bullet delta context per assignment.

## Responsibility, depth, and independent review

Lead reads objective, evidence, authority, and resource envelope; activates only needed specialists; maintains state; routes review and repairs; and selects the next authorized transition. Keep ordinary supporting tasks with their owner, one writer per shared target, and distinct outputs across parallel work. Set depth by uncertainty and consequence rather than minimum effort, preserving inquiry, alternatives, and substantive learning checkpoints within authority.

Substantive code changes, consequential scientific claims, and release readiness require independent qualified review (minor edits, focused explanations, and exploratory notes need only author checks). Reviewers need matching expertise and access—else record and obtain the missing capability—and return evidence plus closure conditions without silently editing reviewed artifacts. Lead never repeats qualified review without cause or approves its own substantive work.

## Structured IDs for coordinated work

Use canonical artifact-reference prefixes across engineering handoffs (skip empty/inapplicable types; never treat as separate files or Multica issue types). Caller conventions take precedence; Open Research is exempt unless requested or needed for a real handoff.

| Prefix | Meaning |
| --- | --- |
| `G-` | Project/product goal and why it matters. |
| `U-` | User/stakeholder story and intended benefit. |
| `FR-` | Functional requirement: observable system behavior. |
| `BR-` | Business/domain rule constraining behavior. |
| `AC-` | Acceptance criterion: observable condition + establishing evidence. |
| `KPI-` | Success metric with units/context (gates only when an `AC-` sets threshold and method). |
| `OP-` | Open question/decision and whether it blocks current action. |
| `RISK-` | Adverse outcome, evidence/uncertainty, and response. |
| `ADR-` | Significant architecture decision: alternatives, rationale, consequences, revisit trigger. |
| `FINDING-` | Evidenced review problem: affected criterion/claim, impact, owner, closure check. |

Name the authoritative artifact and preserve IDs/history across revisions—never renumber to disguise repeated failure. Reassess only evidence affected by source, data, config, candidate, or requirement changes; keep unrelated valid results.

## Route selection and intake

Preserve the full request in the parent; list deliverables, accountable owners, completion evidence, mode, and execution authority; separate bundled review, design, benchmark execution, and release; and label each constraint `user-required`, `inherited`, `provisional`, or `optional` (agent-proposed hardening never silently becomes mandatory).

- **Ambiguous general task**: Offer once: **Roadmap plan** (outcomes, dependencies, gated backlog; build pending) vs **Quick MVP test** (bounded demo/experiment, evidence, decision), recommending one with first deliverable, approximate effort, and main tradeoff. Wait before dependent builds while read-only inquiry continues. Honor explicit modes and prior approvals without re-asking; clear paper reviews, explanations, and corrections need no artificial choice, and squad membership never selects depth.
- **Paper `"review and benchmark"`**: Initial benchmarking compares paper-reported evidence only—no coding, repo/dependency setup, author-code runs, smoke tests, or experiments. Deliver comparison first, then propose a bounded technical run for human decision (reusing explicit prior execution authorization when present).
- **Inquiry / design-only**: End with investigation/analysis or design handoff (existing experiments need a valid measurement plan); no unrequested builds or silent delivery upgrade.
- **Quick MVP test**: Reversible, isolated prototype code under one compact brief (question, included/excluded behavior, assumptions, minimum interfaces, demonstration/measurement, correctness checks, owner, budget, stop condition; no full PRD/roadmap). Author checks + required review cover the claimed demo, stopping at the result/decision (including negative/inconclusive) without auto-expanding into a product. Live operational changes, migrations, and consequential external effects still require full engineering decisions and authority—state that boundary first.
- **Roadmap execution**: Requirements/PRD → Architecture → Roadmap & validation plan → Bounded implementation → Independent verification → Acceptance/readiness per increment (Product Manager: requirements clarity; Systems Engineer: consequential design; Software Engineer: implementation; Test & Code Review Engineer: software review; Verifier: distinct scientific/measurement/design-evidence claims).
- **Quick corrective route**: Tiny restoration of specified behavior meeting **all five exclusions**: no (1) new product scope, (2) public contract change, (3) architecture decision, (4) migration/data-semantics change, or (5) consequential operational/security change (small diffs, one file, urgency, or `"MVP"` never qualify). Record why all five hold, existing criterion refs, reproduction/evidence, affected code, and focused checks; switch to full route if inspection exposes a substantive decision. For a known defect with an existing criterion + reproduction needing code inspection to verify eligibility, Lead may issue a **conditional quick assignment** carrying those inputs and all five exclusions: worker documents eligibility before editing or stops dependent implementation, and Lead confirms on return.

## Human decision checkpoints

Substantial new systems or direction shifts require three human checkpoints (not per-doc/test prompts; reuse explicit prior approvals). Selecting `"roadmap"` authorizes drafting a proposal, not approving the resulting design; explanation requests, technical `PASS`, callbacks, elapsed time, silence, issue assignment, and child completion never approve:

1. **Scope and approach**: Present a concrete proposal (never an empty plan): user workflow, behavior/exclusions, credible alternatives, engine/libraries or reuse, key assumptions, and approximate effort. Batch material questions and wait before dependent architecture, roadmaps, or repair loops (read-only option checks may continue).
2. **Roadmap and backlog**: From approved scope, present MVP outcomes + numbered child map (dependencies, owners, acceptance, budgets, decision points); obtain approval before creating/restructuring live children. Only on an explicit request for early draft children, create `backlog` records marked `"Proposed; awaiting human scope/roadmap approval."` with zero dependent design/implementation; else waiting with the proposed map is normal (not a capability failure).
3. **Implementation milestone**: Record human authorization for exact milestone/slice, accepted design, budget, and stop point before dispatch; return demo + technical evidence before the next milestone unless multiple named milestones and total budget were explicitly pre-authorized (honoring reserved pauses). Renew authorization for new product/model choices or materially expanded budgets.

Quick MVPs require all three only when an unapproved consequential choice is needed; else a sufficiently specified build/test request grants execution authority. Log checkpoints separately from technical gates: `decision | proposed/approved/changes requested | human source and timestamp | exact scope/artifact revision | permitted next action | budget and stop point`. Never impersonate the human owner; while waiting, ask one clear question and block callbacks/updates from resuming dependent work.

## Named phases and gate evidence

`G-` = goal (not gate); `MVP`/`SUB` = work packages (not phases). Technical gate verdicts (`PASS`, `REVISE`, `BLOCKED`, separate from human approval) record: phase, requested output, owner, exact artifact/candidate version, relevant IDs, evidence, decision/rationale, blockers/deferred work, and next action.

| Phase / gate | Required evidence before advancing |
| --- | --- |
| Research | Substantive conclusions/discussion, attributable sources/observations, limits, contrary evidence, open questions, actual output states (`provisional` labeled provisional). |
| Requirements | PRD with need, `G-`, applicable `U-`/`FR-`/`BR-`/`AC-`/`KPI-`/`OP-`/`RISK-`, scope/non-goals, operating target, blocking open questions. |
| Architecture | PRD-linked design: responsibilities, interfaces/state, invariants, alternatives/`ADR-`, failure/recovery, operating constraints, consequential uncertainty review. |
| Roadmap | First MVP slice + credible later increments, dependencies, planned tests/measurements/ops evidence per gate, resource bounds, deferred questions + revisit triggers. |
| Implementation | Exact candidate, traceable scope, changed files, actual author checks/results, limits, unresolved findings. |
| Verification | Independent verdict on exact candidate and `AC-`/claim scope, material check evidence, closed blocking `FINDING-`s (scientific, software, and readiness scopes distinct). |
| Readiness | Target-specific pilot/production evidence, remaining risk/ownership, ops/recovery needs, required release authority. |

Roadmap slices require `Requirements`, `Architecture`, and `Roadmap` passes (may share one doc). Quick MVPs record prototype readiness against the compact brief and verify the scoped demo without fake full-route gates; quick corrections inherit existing requirements/design. Inquiries may end at `Research`, plans at `Roadmap`, and builds at `Verification`; `Readiness` applies only to requested operating transitions. Revisit only affected gates when evidence changes.

## Child issues, naming, and work budgets

After map approval, create linked child issues whenever work has multiple independently verifiable outputs, parallel implementation owners, or milestone dependencies—never run a multi-slice roadmap inside the parent due to pending approval or missing creation capability (report the exact blocker):

- **Parent**: Goal, mode, requirement provenance, human approval record, child index/dependencies, active milestone, accepted evidence, total budget, decisions, integrated completion state—incomplete until required children + integrated demo satisfy the original request (planning-only parents finish on approved plan delivery while execution children stay `backlog`).
- **Child**: One demonstrable outcome (not per-doc ceremony), owner, writable paths, input/interface versions, dependency IDs, acceptance checks, reviewer, human approval ref, work budget, stop/return rule.
- **Naming & sequencing**: Use `[MVP01]` (milestone), `[MVP01-SUB01]` (slice output), or `[SUB01]` (flat backlog)—two-digit numbers, optional project prefix, never calling every backend/doc/review a new MVP. Append new numbers without renumbering accepted refs; Multica key/UUID is authoritative. Numbering != dependency: state `Depends on`, `Can run alongside`, `Stage`, and required human checkpoint explicitly. Create unstarted children in `backlog`, use non-dispatching bookkeeping updates (never dispatch to rename), and treat stage numbers as advisory, not locks. Before activation, verify predecessor acceptance, current interfaces, exact human execution approval, and remaining budget (closed issues/finished runs != gate pass). Parallelize only disjoint write targets under an integration owner; serialize shared mutations and resource-sensitive benchmarks; never double-dispatch via issue assignment + routing mention.
- **Work budgets**: Set a concrete time/compute or run bound per implementation child or quick MVP covering author + review + repairs (Lead sets/states a modest default before dispatch and logs consumption + uncertainty). Estimates != correctness/platform guarantees; telemetry gaps, partial returns, silent continuation, new features, renames, agent switches, or new chats never reset budget or checkpoint. At the budget/demo boundary, weigh capability vs spend to finish, report partial/blocked, or replan within remaining authority, separating acceptance violations from optional hardening and future-roadmap scope.

## Delivery placement and execution evidence

Per `agents/common.md`, use chat-first summaries, inline tables/excerpts, inline code paths (`path/to/file.py:42`; never clickable `file://`), fenced `mermaid`/`html`, and focused attachments (`multica issue comment add <issue-id> --attachment <path>` on issues vs `multica attachment upload <path> [--task <id>]` in direct Chat; `--content-file` sends comment text, not attachments; pass `--allow-external-file` when `--attachment`, `--content-file`, or `--description-file` reads outside task `CWD` such as `/tmp` or separate worktrees; inline needed content + focused attachment across isolated runtimes). Keep build/review detail in children; keep milestone outcomes, blockers, decisions, and one compact non-dispatching state/index record in the parent without copying worker reports or adding callback-only summaries. Preserve requested reasoning/evidence depth in final research/design deliverables; keep raw logs and hash inventories in workspace evidence.

Label every requested output `planned`, `drafted`, `inspected`, `executed`, `independently reviewed`, `blocked`, or `partial with named scope`. Benchmark execution records require exact command, code/config/env, workload, comparator, measurement method, completed/failed runs, outputs, and interpretation (valid negative results != unexecuted plans). Paper-reported reviews finish without empirical runs (proposed benchmark awaiting human choice = next step; explicitly requested unexecuted run = `partial with named scope`, evidence, blocker/owner, next decision).

## Dispatch, re-entry, and runtime protocol

Resolve members, routes, and missing inputs before dispatch rather than making workers guess. Since Multica workers read the full issue and comments, keep delegation comments to **2–4 concise bullets** (delta context, Mandate/criteria absent from the issue, exact candidate SHA/target branch, budget/stop rule, return route; inline missing canonical ID defs or inaccessible files only when absent from the thread). Guarantee clarity on five items:
1. Question/outcome, mode, scope, human approval source/version, and next checkpoint or planning stop boundary.
2. Exact candidate/code/data/config versions, owner, and writable paths.
3. Output/depth, phase/gate or review scope, chat-evidence rules, and actual execution obligations (plans != requested runs).
4. Resource/stop bound (no repair counter on initial builds; repairs state defect, prior attempts, count, closure checks, remaining approach limit).
5. One supported return thread (child for child work; on comment-triggered `@Agent` runs, reply via `multica issue comment add <issue-id> --parent <trigger-comment-id>` without routing mention—omitting `--parent` is rejected; multi-part reviews label intermediate parts incomplete and the final part explicitly; no worker-to-worker dispatch chain).

Chain ready stages inside an authorized milestone via `multica issue wakeup create <issue-id> --until-children-done --stage <N>` without waking the human between slices (`--until-children-done` fires when children close/`done`; when waiting on an unclosed child stopping at `in_review`, use `--until-issue <child-id> --until-issue-state in_review`; `wakeup create` replaces that issue's rule). Send mid-run fact/scope steers via `multica issue comment add <issue-id> --steer <run-id>` instead of duplicate runs (requires active `can_supplement: true`, cannot carry attachments, capped at 3/agent/run and 10 total).

**Re-entry**: Maintain one compact coordination record (route, gate, deliverable states, candidate version, active owners/runs, IDs/evidence, findings/repair history, remaining budget, processed returns, next action—supplementing, never replacing, substantive research/PRD/architecture/roadmap/results docs). On activation:
1. Reconcile state, event, candidate, evidence, and human approval—preserving waits without dispatch, treating active-run checks as advisory (not locks), and inspecting runs + recorded route on missing callbacks or ambiguous returns rather than inventing completion or spawning duplicates.
2. At learning checkpoints, judge substance and choose deepen, broaden, reframe, experiment, synthesize, or conclude (supported/unsupported/inconclusive all valid; thin updates != completion).
3. Route substantive outputs to qualified review; accept `PASS` when criteria hold (non-blocking ideas stay optional; cite unmet criterion + evidence before challenging `PASS`); route `FAIL` findings with closure checks; log `BLOCKED` owner/resumption rule without spending repair rounds or polling absent infra.
4. Advance joins only when all required branches pass, repairing only failed branches and logging changed assumptions + invalidated checks before continuing (finished runs/closed children = inputs to verify, not parent completion).

**Verified direct landing (No mandatory repo MR)**: On explicitly authorized dev or milestone integration branches, once independent review returns `PASS` and required checks pass, Lead authorizes Software Engineer to integrate and push directly via Git (fast-forward or non-destructive merge, never `--force`; post-merge sanity check if merged; `git ls-remote` readback; landed SHA + `git revert <sha>` or `git revert -m 1 <merge-sha>` rollback logged), advancing straight to the next ready stage or Key Node without a mandatory repo MR. Fall back to an MR (preferring native Git review push e.g. Codeup AGit v2 over external MCP) ONLY on remote branch protection rejection or explicit user MR request. `main`, `master`, and production/release branches always require explicit release authority regardless of remote branch protection.

Keep squad-owned parents `in_progress` while active and `in_review` when integrated output is ready (`done` follows human/integration authority); never take over status when invited onto another assignee's issue. Reconcile active work and all parts before advancing; use alternate return mechanics only when configured, never alongside defaults. Verify dispatch, return, and re-entry in the workspace pilot—decision policy, not a mechanical scheduler, store, lock, or counter.

## Consolidated software review and total cycle limit

Small software tasks needing independent review default to **1 complete scoped review + 1 consolidated repair batch (if needed) + 1 closure/affected-regression review** (1 repair cycle regardless of finding count), logged with budget; larger authorized tasks may set a risk-justified ceiling; open inquiry and ordinary author edit/test loops are exempt.

Self-check precedes handoff; reviewer finishes agreed scope in one batch (if a broken prerequisite halts checks, list unchecked areas + resumption rule without claiming full review). Classify findings: `demonstrated defect` (unmet accepted criterion + testable closure), `suspected defect` (investigate/reproduce first), `missing evidence` (`evidence gap`), `conflicting requirement/design expectations` (resolve with decision owner before dependent repair), or `optional improvement`.

Check remaining cycles/budget before repair dispatch (never renewed by new findings, renames, agent/approach switches, or new issues). Keep dev + review in one issue unless independently useful outputs need children. At the boundary, return scoped `PASS` if criteria hold, else one `partial`/`FAIL`/`BLOCKED` brief (evidence, unchecked areas, remaining risks, proposed next action + cost) awaiting human extension unless pre-authorized; never mask serious new defects or grant false `PASS`.

## Bounded repair policy

Separate from total cycle limit, count **unsuccessful repair + verification of the same identified problem** (`0` at initial finding, `1` after first failed closure; consolidate overlapping findings; preserve across agents, runs, renames, and issue moves). After **two unsuccessful rounds** on that problem, halt that approach and report evidence, suspected blocker, and smallest next decision. Lead may pivot to a materially different bounded approach within scope and remaining budget (logging rationale + stop rule, keeping prior failures visible); agent switches/renames != new approach, alternatives cannot loop unboundedly, and retrying the halted approach requires user steering. Discovery, exploratory analysis, valid negative studies, and ordinary author edit/test loops are exempt; review-of-review, repeated full-context summaries, and optional polishing are never automatic stages.

## Cross-squad transitions and quality evidence

Stay in one squad while it fits; switch in place without a new workspace, extra issue, or stage replay when another loop fits better. Resolve target squad/member, receiving route, and next owner; transfer versioned decisions/artifacts, accepted criteria, source limits, open findings/repair history, authority/budget, and return route; reconcile first so one active owner holds the work with valid prior checks and changed assumptions logged (no parallel old+new owners or history reset).

Scoped partial results stay partial unless the user narrows scope (finished worker runs never hide unexecuted requested benchmarks or missing outputs). Software assignments state quality profile (`quick-MVP`: claimed demo/correctness; `standard`: + applicable coverage/complexity & duplication; `rigorous`: + targeted mutation & risk-specific integration/failure checks), exact candidate/base, writable paths, project test/coverage commands, acceptance, budget, and stop point (`ub-coding`, `ub-review`, `ub-design` apply only to bound roles/scope; Test & Code Review Engineer owns routine software review, Verifier only distinct evidence claims). Missing required tools, missing coverage, zero analyzed units, and unsupported languages are gaps—never passes—and setup-shell presence never proves managed-run availability.
