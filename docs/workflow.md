# Working rules and decision gates

Classify whether a task needs discovery, empirical validation, software delivery, or a combination before selecting an agent route. Start open inquiry with a provisional question and learning checkpoint; start delivery from an observable acceptance boundary. Keep the active question, artifacts, and evidence in one authoritative record via [the task template](../templates/task.md).

Select the matching [squad roster](../README.md#squad-rosters) for recurring multi-agent work, or call a specialist directly (direct calls obey task scope and stop rules without starting squad coordination). Engineering handoffs apply [stable terminology](terminology.md) only where durable IDs help; Open Research keeps a natural task-specific structure. Deployable squad prompts carry this policy (`--handoff-mode leader` on `Multica 0.13.0+`, where **squad-assigned issues** inject a Squad Member Brief via `multica squad briefs <squad-id>`, while `--to-id` child issues and direct runs rely on a 2–4 bullet assignment brief); see the [leader loop](leader-loop.md) for event routing and repair accounting.

## Human-readable output and local documents

Post the substantive answer and decisive evidence in the responsible Multica thread: detailed slice work in children, integrated milestones and final synthesis on the parent (replying via `multica issue comment add <issue-id> --parent <trigger-comment-id>` on comment-triggered `@Agent` runs). Inline compact tables, code/data excerpts, and fenced `mermaid`/`html` visuals when helpful. Cite canonical workspace docs and raw evidence as inline code paths (`path/to/file.py:42`, never clickable `file://` links), and use platform attachments only for focused inspection/reuse items (`multica issue comment add <issue-id> --attachment <path>` on issues, `multica attachment upload <path> [--task <id>]` in Chat, adding `--allow-external-file` outside task `CWD`)—never uploading whole reports, datasets, raw logs, or source trees instead of explaining.

Substantial inquiry closes with a coherent research/discussion summary; substantial design closes with a human-reviewable design doc. Ordinary paper reviews deliver all seven numbered sections per paper in chat unless user-narrowed (cross-paper synthesis never replaces per-paper reviews). Progress updates stay brief; final deliverables must meet requested depth.

## Required engineering phases

When a general task's mode is ambiguous, offer **Roadmap plan** versus **Quick MVP test** once—stating a recommended first deliverable, effort, and main tradeoff—and wait before dependent builds (honoring explicit modes and prior approvals without re-asking; clear explanations, reviews, and tiny corrections skip this prompt).

A **quick MVP test** uses the [compact brief](../templates/quick-mvp.md) (question, included/excluded behavior, assumptions/interfaces, demonstration or measurement, required checks, owner, budget, stop point). It permits isolated prototype code with scoped review and stops at evidence plus the next decision—requiring no full product roadmap, and never authorizing migrations, live operational changes, or consequential external effects.

**Roadmap planning and execution** govern durable capabilities, integrations, and consequential operating changes via [three human checkpoints](../squads/common.md#human-decision-checkpoints) kept strictly separate from technical `PASS`:

1. **Scope and approach**: Present a concrete proposal—user workflow, behavior and exclusions, proposed engine/libraries or reuse, credible alternatives, key assumptions, and effort—and wait for human approval before elaborating dependent architecture, roadmaps, or repair loops.
2. **Roadmap and backlog**: Present the numbered roadmap for human approval before creating or restructuring live children (explicit early-draft requests permit `backlog` records marked proposed/awaiting approval only, without accepting design or authorizing builds).
3. **Implementation milestone**: Obtain human authorization for the named milestone, budget, and stop point before dispatch, returning demo and technical evidence at the next reserved checkpoint (multiple named milestones and total budget may be pre-authorized; reuse valid prior approvals without re-asking).

Silence, callbacks, elapsed time, assignments, explanation requests, and technical `PASS` never approve scope or execution. Record `decision | state | human source + timestamp | exact scope/revision | permitted next action | budget + stop point` in the parent. Maintain PRD, architecture, and roadmap in one [living engineering brief](../templates/engineering-brief.md) or equivalent named project docs (a dev task list never satisfies the first three phases; `squads/common.md` tracks `Research` alongside these six engineering gates):

| Phase | Required review surface | Exit evidence |
| --- | --- | --- |
| Requirements / PRD | Stakeholders/problem, goals/stories, scope/non-goals, functional requirements, domain rules, measurable acceptance + operating envelope, metrics, questions, risks. | Slice is clear; consequential unknowns carry explicit decisions, owners, or blockers; assumptions state permitted scope. |
| Architecture / design | System boundaries/components, data/control flow, interface + failure contracts, credible alternatives, rationale/decisions, feasibility limits. | Design explains accepted behavior; required independent review covers consequential claims/contracts; product and technical assumptions align. |
| MVP roadmap / implementation readiness | Demonstrable slices from learning prototype to useful MVP and operating target, each with scope, dependencies, acceptance, checks, owner, revisit trigger. | Selected slice has buildable design + feasible checks and zero blocking questions (a spike resolves named uncertainty without passing the product gate). |
| Implementation | Versioned candidate and focused checks traceable to the selected slice. | Candidate is ready for assigned independent review; code completion != release approval. |
| Independent verification | Exact candidate, assessed criteria, evidence, and findings; all requested outputs checked separately from subset correctness. | Blocking findings for the transition are closed; exclusions and gaps stay explicit. |
| Acceptance / readiness | Current deliverables, remaining roadmap, target operating evidence, accountable decision. | Scope meets the named target under existing authority; `PASS` permits non-destructive landing on authorized dev/integration branches, while `main`/`master`/production keep explicit release authority. |

Log `phase | candidate/artifact versions | gate | criteria passed/blocked | open decision + owner | next transition + owner`. Lead advances only on evidenced gates: a narrow technical `PASS` never accepts unspecified performance targets or completes unexecuted benchmarks, and requirement/design edits invalidate only affected evidence and gates.

### Child issues and bounded execution

After human map approval, roadmaps with multiple verifiable outputs, parallel owners, or milestone dependencies require linked [child issues](../templates/work-package.md) before coding (waiting for approval is an intentional pause, distinct from missing issue-creation capability; never claim a proposed map is a created backlog). Use stable two-digit `[MVP01]`, `[MVP01-SUB01]`, or flat `[SUB01]` prefixes alongside authoritative Multica IDs. Create unstarted children in `backlog` (marking requested early drafts as proposed), state `Depends on`, `Can run alongside`, and `Stage` explicitly, and verify predecessor acceptance, current interfaces, human execution authority, and remaining budget before activation (stage wakeups and closed issues never prove gate `PASS`).

Keep goal, mode, child index, milestone state, total budget, and human decisions on the parent; keep implementation, full review findings, and repairs in children, posting only milestone outcomes, blockers, and final synthesis upward. Parallel children require disjoint write targets and an integration owner; parent completion requires the integrated user workflow. Bound every implementation or quick-MVP package with a visible time/compute or run budget covering authoring, review, and repairs (tracked across partial returns and new findings, never reset by checkpoints, renames, or restarts; at the bound, report evidence and remaining work before finishing or replanning within authority). The repair counter below is an additional bound, and `user-required`, `inherited`, `provisional`, and `optional` constraint labels keep optional hardening from silently expanding scope.

### Quick corrective route

Reserve this route for tiny restorations of already specified behavior meeting **all five exclusions**: no new product scope, architecture decision, public contract change, migration/data-semantics change, or consequential operational/security effect (small diffs, single-file edits, or missing specs never qualify). Record eligibility, existing criterion, reproduced defect, affected code, focused checks, and required review; switch to the full route if inspection exposes broader design choices. For a known defect with an existing criterion and reproduction, Lead may issue one **conditional quick assignment**: the worker documents all five exclusions before editing—or stops and returns the unresolved choice—and Lead confirms eligibility on return (substantive builds still require upfront Lead gates).

### Exploration and partial completion

Open research uses learning checkpoints instead of product phases. On paper requests—including `"review and benchmark these papers"`—initial benchmarking compares **paper-reported evidence only** (citing exact locations, task/workload, hardware, baselines, metrics, and limits). That wording authorizes **no** algorithm/harness coding, repo/dependency setup, author-code runs, smoke tests, or experiments (PDF extraction/rendering and doc prep remain reading aids). Deliver the review and comparison first, then let Lead propose a bounded technical benchmark for human decision (reusing explicit prior execution authorization when present, and tracking authorized execution separately); proposed unrun benchmarks never make a completed paper review partial.

## Work modes

| Mode | Complete when | Typical owner |
| --- | --- | --- |
| Exploration / topic search | Checkpoint explains learning, competing frames, live branches, and source limits; continue or conclude as the question evolves. | Scout |
| Paper explanation / review | Requested mechanism, novelty, or evidence question is answered at appropriate depth. | Paper Reviewer |
| Analytics | Reproducible findings/calculations clarify distributions, missingness, rival explanations, units, and limits (checkpoints may open further study). | Analyst |
| Product/design explanation | Audience can follow need, mechanism, fit, tradeoffs, actual state, and uncertainty without claiming understanding unverified. | Product Manager, on demand |
| Engineering design | Slice behavior, contracts, options/rationale, and validation route cohere; blocking assumptions and required design review are resolved. | Systems Engineer; PM and Verifier when needed |
| Experiment | Bounded method yields a supported, unsupported, or inconclusive result with trustworthy evidence. | Analyst; Software Engineer if harness is substantial |
| Prototype | Chosen design/feasibility question has a credible, checked answer. | Software Engineer |
| MVP / maintenance | Narrow useful behavior meets acceptance criteria and applicable independent review. | Software Engineer; Lead routes Test & Code Review Engineer |
| RSI iteration | Bounded multi-round signal-driven improvement under an Immutable Mandate (`rsi-loop`) pauses at Key-Nodes for human steering. | Lead coordinates Analyst, Systems Engineer, Software Engineer, Test & Code Review Engineer, Verifier |
| Release preparation | Candidate carries target-environment evidence and an accountable release decision. | Software Engineer + qualified reviewer; Lead in squad mode |

Modes can run in the mixed squad or dedicated presets. Specialists handle ordinary supporting methods directly and return solo results—flagging needed expertise or independent review—without inventing team authority; Lead owns squad routing, and mode shifts altering scope, cost, authority, or promised outputs require explicit task-authority approval.

## Three kinds of loop

| Loop | What advances it | What a checkpoint means |
| --- | --- | --- |
| **Discovery and design** | New evidence, stakeholder needs, contradictions, models, or alternatives. | Summarize learning; deepen, broaden, reframe, synthesize, or conclude while keeping live branches visible (no preset success claim or iteration cap). |
| **Empirical learning** | A valid observation discriminating among explanations or testing transfer. | Judge measurement validity separately from the hypothesis; negative or inconclusive results may guide another bounded study. |
| **Defect repair** | A candidate addressing an identified blocking finding, followed by verification. | Close the finding or count one unsuccessful repair under the two-round rule below. |

Lead selects the loop matching the evidence (combining specialists in discovery when distinct angles add value) instead of forcing `PASS`/`FAIL` onto inquiry. Use [problem framing](../skills/frame-problem/SKILL.md) for needs/models/options, [investigation](../skills/investigate-question/SKILL.md) for sources, and [analysis](../skills/analyze-data/SKILL.md) for data (templates guide reasoning without dictating answer headings). Learning checkpoints are agent synthesis and next-step decisions—ask the human only when scope, material resources, authority, or an agreed pause boundary changes, while still bounding substantial inquiry execution with a resource envelope.

## Inquiry → experiment → MVP

[Research → Design → Delivery](research-design-delivery.md) separates evidence from build commitments; enter at any fitting stage (a separate design squad and Product Manager walkthrough remain optional when design is already clear). Inquiry may conclude with understanding. When commissioning an experiment, pass the question, sources and contrary evidence, assumptions, comparator, operating conditions, budget, and decision-changing observations before expensive runs—preserving raw data, executable analysis, and exclusions. Verify experimental validity independently before relying on consequential claims, repairing broken execution without treating valid negative results as defects.

When evidence justifies an MVP, hand over the claim and limits, code/data/config identity, invariants, and `AC-`s for one end-to-end slice. Build deep module boundaries around current interfaces and replaceable choices, deferring later operating items until the target requires them and retaining or replacing prototype code on fitness evidence. Pivot when hypotheses fail, operating needs shift, or a better-supported option wins—preserving valid evidence, repair history, and remaining budget (full product discovery, pricing, marketing, and GTM require explicit scope).

## Independent verification

Substantive code changes (behavior, interfaces, data integrity, concurrency, failure handling, operations—judged by impact, not diff size), consequential scientific claims (selecting methods, justifying performance/correctness, guiding deployment), and release readiness require separate qualified review. Minor edits, focused explanations, and exploratory notes finish on author self-checks; high-stakes domain judgments may require a human specialist (`Verifier` is a role, not guaranteed domain competence).

Authors supply the candidate and self-checks; Test & Code Review Engineer or Verifier returns `PASS`, `FAIL`, or `BLOCKED` for the named transition (`method`, `implementation`, `scientific conclusion`, or `release readiness`—a method `PASS` never approves adoption, and reviewers never approve their own edits). On `PASS` with authorized dev/integration branch authority, Lead delegates verified direct Git landing (`git ls-remote` readback, `git revert <sha>` or `git revert -m 1 <merge-sha>` rollback logged; AGit v2/MR fallback only on branch protection or user request; `main`/`master`/production gated by release authority). Re-verify affected changes on repair while keeping valid unchanged evidence, leave `PASS` suggestions optional rather than starting extra rounds, and cite an unmet accepted criterion plus evidence before Lead reopens a `PASS`.

## Two-round repair rule

Stored in `squads/common.md` and passed on repair assignments (never hardcoded in reusable agents or skills): initial review = `0` rounds; an attempted fix plus failed verification of that **same problem** = `1` unsuccessful round, preserved across runs, agents, and renames. Unavailable infrastructure is `BLOCKED` (not a scientific failure), and initial author edit/test loops, exploratory branches, valid negative experiments, and revised research questions never increment this counter—preserving scientific uncertainty rather than turning it into an artificial defect.

After **two unsuccessful rounds** on the same problem, halt that approach and report evidence, suspected blocker, and smallest next decision. Within agreed scope and remaining budget, Lead may select a materially different bounded approach with logged rationale and visible prior failures; repeating the halted approach or continuing with missing/exhausted budget requires user steering (agent switches or context restarts never reset budget).

## Readiness depends on the operating target

Targets name operating environments, not maturity scores; set the target and measurable acceptance upfront, and establish new evidence before promoting across targets (A and B can prepare for C, though not every project targets C):

| Target | Evidence to establish for this project | Decision owner |
| --- | --- | --- |
| **A — Internal tool or service** | Useful user path; data correctness; relevant tests; reproducible setup; suitable access controls; representative workload; observable failures; state-matched recovery/rollback; run/maintenance docs + owner. | Internal service owner accepts declared operating envelope. |
| **B — Integrated operational pilot** | Target A evidence + actual interface/compatibility checks; representative dependency failures; isolation + bounded exposure; monitoring + stop criteria; exercised recovery/rollback; pilot users, duration, success thresholds (stage/shadow before live effects). | System/integration owner authorizes bounded pilot. |
| **C — Live industrial operation** | Applicable A/B evidence + domain hazard/failure analysis; validated operating envelope; protective mechanisms + safe-state behavior; commissioning, intervention, and recovery proof; traceability + qualified operator/engineering review (identify governing standards/assurance upfront). | Accountable operational/domain authority authorizes candidate + rollout conditions. |

Match checks to actual hazards: this starter is a coordination workflow, not a safety certification, and simulations or pilots alone never certify live-equipment control. Keep evidence gaps visible (prompt `PASS` labels never clear them), prepare candidate and evidence before requesting release sign-off without re-asking for authorized checks, and never treat verification `PASS` as permission to deploy, mutate operational data, or actuate equipment.

## Keep coordination inexpensive

Keep one state and one owner per target; pass concise 2–4 bullet assignment deltas (input refs, question/acceptance boundary, checkpoint/budget, single return route); parallelize only ready disjoint work or valuable complementary angles; inspect active runs before dispatch; and avoid echoed worker reports, ack noise, per-specialty reviewers, or purposeless polish.

This guide explains the deployable squad policies (it is not uploaded by the installer, and the starter implements no durable locks, mechanical counters, or custom scheduler). Validate instruction delivery, wakeups/steering (`multica issue wakeup`, `--steer`), callbacks, and budget accounting in a live Multica pilot—tracking useful output, repair causes, extra handoffs, repeated context, and usage where available, and fixing demonstrated failures before adding roles or rules.
