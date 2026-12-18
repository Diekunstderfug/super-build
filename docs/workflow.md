# Working rules and decision gates

Classify whether a task needs discovery, empirical validation, software delivery, or a combination before selecting an agent route. Start open inquiry with a provisional question and learning checkpoint; start delivery from an observable acceptance boundary. Keep the active question, artifacts, and evidence in one authoritative record via [the task template](../templates/task.md).

Select the matching [squad roster](../README.md#squad-rosters) for recurring multi-agent work, or call a specialist directly (direct calls obey task scope and stop rules without starting squad coordination). Engineering handoffs apply [stable terminology](terminology.md) only where durable IDs help; Open Research keeps a natural task-specific structure. Deployable squad prompts carry this policy (`--handoff-mode direct` on `Multica 0.13.0+`, where **squad-assigned issues** inject a Squad Member Brief via `multica squad briefs <squad-id>`, while `--to-id` child issues and direct runs rely on a concise assignment brief); see the [leader loop](leader-loop.md) for event routing and repair accounting.

## Human-readable output and local documents

Post the substantive answer and decisive evidence in the responsible Multica thread: detailed slice work in children, integrated milestones and final synthesis on the parent (replying via `multica issue comment add <issue-id> --parent <trigger-comment-id>` on comment-triggered `@Agent` runs). Inline compact tables, code/data excerpts, and fenced `mermaid`/`html` visuals when helpful. Under isolated per-task worktrees (`execution_mode = "worktree"`) or `multica repo checkout`, uncommitted disk files vanish across runs—persist shared living PRDs, design briefs, inquiry/review records, and iteration ledgers in repo-tracked files, shared workspace docs (`multica doc get <doc-id> --output content` + surgical `multica doc edit <doc-id> --old/--new`, cited by doc ID + revision), or surgical `multica issue edit-description <issue-id> --old --new`. Cite canonical repo files as inline code paths (`path/to/file.py:42`, never clickable `file://` links), and use platform attachments only for focused inspection/reuse items (`multica issue comment add <issue-id> --attachment <path>` on issues, `multica attachment upload <path> [--task <id>]` in Chat, adding `--allow-external-file` outside task `CWD`)—never uploading whole reports, datasets, raw logs, or source trees instead of explaining.

Substantial inquiry closes with a coherent research/discussion summary; substantial design closes with a human-reviewable design doc. Ordinary paper reviews deliver all seven numbered sections per paper in chat unless user-narrowed (cross-paper synthesis never replaces per-paper reviews). Progress updates stay brief; final deliverables must meet requested depth.

## Required engineering phases

Infer the route from the user’s request. Ask about roadmap planning versus a demo only when it changes what can be delivered or authorized. Continue unaffected work.

An explicit request to build or test a bounded demo authorizes that demo. A **quick MVP test** uses the [compact brief](../templates/quick-mvp.md) (question, included/excluded behavior, assumptions/interfaces, demonstration or measurement, required checks, owner and stop point). It permits isolated prototype code with scoped review and stops at evidence plus the next decision—requiring no full product roadmap, and never authorizing migrations, live operational changes, or consequential external effects.

For durable capabilities and integrations, check the [decisions that apply](../squads/common.md#human-decision-checkpoints). One request can authorize several steps. Ask only about unresolved choices or reserved checkpoints.

1. **Scope and approach** — Explain the intended workflow, tradeoffs and exclusions. Resolve material ambiguities before committing to a direction.
2. **Roadmap and backlog** — Use a numbered map for dependent milestones. Create live issues only when authorized. [Keep drafts inactive](../skills/multica-collab/references/coordination.md#children-and-waits) until approved.
3. **Implementation milestone** — Execute authorized work through its checks. Bring the integrated evidence to the next requested checkpoint.

Silence, callbacks, elapsed time, assignments, `autopilot` triggers, explanation requests, and technical `PASS` never approve scope or execution. Record `decision | state | human source + timestamp | exact scope/revision | permitted next action | stop point` in the parent. Maintain PRD, architecture, and roadmap in one [living engineering brief](../templates/engineering-brief.md) stored as a repo-tracked doc or shared workspace `multica doc` (`doc get`/`doc edit`, cited by doc ID + revision; a dev task list never satisfies the first three phases, and `squads/common.md` tracks `Research` alongside these six engineering gates):

| Phase | Required review surface | Exit evidence |
| --- | --- | --- |
| Requirements / PRD | Stakeholders/problem, goals/stories, scope/non-goals, functional requirements, domain rules, measurable acceptance + operating envelope, metrics, questions, risks. | Slice is clear; consequential unknowns carry explicit decisions, owners, or blockers; assumptions state permitted scope. |
| Architecture / design | System boundaries/components, data/control flow, interface + failure contracts, credible alternatives, rationale/decisions, feasibility limits. | Design explains accepted behavior; required independent review covers consequential claims/contracts; product and technical assumptions align. |
| MVP roadmap / implementation readiness | Demonstrable slices from learning prototype to useful MVP and operating target, each with scope, dependencies, acceptance, checks, owner, revisit trigger. | Selected slice has buildable design + feasible checks and zero blocking questions (a spike resolves named uncertainty without passing the product gate). |
| Implementation | Versioned candidate and focused checks traceable to the selected slice. | Candidate is ready for assigned independent review; code completion != release approval. |
| Independent verification | Exact candidate, assessed criteria, evidence, and findings; all requested outputs checked separately from subset correctness. | Blocking findings for the transition are closed; exclusions and gaps stay explicit. |
| Acceptance / readiness | Current deliverables, remaining roadmap, target operating evidence, accountable decision. | Scope meets the named target under existing authority. [Landing](#independent-verification) requires the exact approved commit. `main`/`master`/production require explicit release authority. |

Log `phase | candidate/artifact versions | gate | criteria passed/blocked | open decision + owner | next transition + owner` (persisting scalar coordination/RSI keys in `multica issue metadata` via `skills/multica-collab/scripts/multica_collab.py state-set` alongside surgical `issue edit-description` updates). Lead advances only on evidenced gates: a narrow technical `PASS` never accepts unspecified performance targets or completes unexecuted benchmarks, and requirement/design edits invalidate only affected evidence and gates.

### Child issues and bounded execution

For independently verifiable outcomes, use [linked work packages](../templates/work-package.md) and [staged execution](../skills/multica-collab/references/coordination.md#children-and-waits) when authorized. Preserve real issue IDs, owners and dependencies. Ticket creation is only a prerequisite if required by the project or request. Verify acceptance before advancing a dependency.

Keep decisions, milestones and explicit limits on the parent. Keep implementation, findings and repair evidence with each deliverable. Isolate parallel writes and serialize measurements that share resources. Demonstrate the integrated user workflow before completion. Multica tracks usage automatically. Never allocate a default budget to an owner, slice or cycle.

### Quick corrective route

Use the existing acceptance criterion for a known defect. Reproduce the failure, inspect affected contracts and test the fix. If the change needs a new public contract, data semantics, architecture or operational authority, resolve that decision before the affected work.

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
| RSI iteration | Bounded multi-round signal-driven improvement under an Immutable Mandate (`rsi-loop`) runs same-issue `@mention` cycles by default and pauses at Key-Nodes for human steering (optional schedule/webhook `[[autopilots]]` respect the signed Mandate, the authorized round ceiling and any earlier stop and never count as human Key-Node approval). | Lead coordinates Software Engineer & Test & Code Review Engineer, with Scout, Paper Reviewer, Analyst, Systems Engineer, Verifier, and PM on demand |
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

[Research → Design → Delivery](research-design-delivery.md) separates evidence from build commitments; enter at any fitting stage (a separate design squad and Product Manager walkthrough remain optional when design is already clear). Inquiry may conclude with understanding. When commissioning an experiment, pass the question, sources and contrary evidence, assumptions, comparator, operating conditions, explicit limits and decision-changing observations before expensive runs—preserving raw data, executable analysis, and exclusions. Verify experimental validity independently before relying on consequential claims, repairing broken execution without treating valid negative results as defects.

When evidence justifies an MVP, hand over the claim and limits, code/data/config identity, invariants, and `AC-`s for one end-to-end slice. Build deep module boundaries around current interfaces and replaceable choices, deferring later operating items until the target requires them and retaining or replacing prototype code on fitness evidence. Pivot when hypotheses fail, operating needs shift, or a better-supported option wins—preserving valid evidence, repair history and explicit limits (full product discovery, pricing, marketing, and GTM require explicit scope).

## Independent verification

Substantive code changes (behavior, interfaces, data integrity, concurrency, failure handling, operations—judged by impact, not diff size), consequential scientific claims (selecting methods, justifying performance/correctness, guiding deployment), and release readiness require separate qualified review. Minor edits, focused explanations, and exploratory notes finish on author self-checks; high-stakes domain judgments may require a human specialist (`Verifier` is a role, not guaranteed domain competence).

Authors supply the candidate and self-checks. Test & Code Review Engineer or Verifier returns `PASS`, `FAIL`, or `BLOCKED` for the named transition (`method`, `implementation`, `scientific conclusion`, or `release readiness`). A method `PASS` never approves adoption. Reviewers never approve their own edits. Recheck affected behavior after repairs and retain valid evidence. Suggestions on a `PASS` remain optional. Lead must cite an unmet accepted criterion and evidence to reopen a `PASS`.

After independent `PASS` and required checks, Lead delegates [commit handoff](../skills/multica-collab/references/cli-primitives.md#commit-handoff) to Software Engineer for an explicitly authorized dev/integration branch. Push only the reviewed commit. If the target cannot fast-forward to it, stop the push. Where authorized, integrate separately in the same task, rerun checks and obtain independent approval of the new commit. Follow [managed checkout rules](../skills/multica-collab/references/cli-primitives.md#managed-checkouts) and the [review and recovery requirements](software-review-handoff.md#default-sequence-and-stop-boundary).

## Two-round repair rule

Stored in `squads/common.md` and passed on repair assignments (never hardcoded in reusable agents or skills): initial review = `0` rounds; an attempted fix plus failed verification of that **same problem** = `1` unsuccessful round, preserved across runs, agents, and renames. Unavailable infrastructure is `BLOCKED` (not a scientific failure), and initial author edit/test loops, exploratory branches, valid negative experiments, and revised research questions never increment this counter—preserving scientific uncertainty rather than turning it into an artificial defect.

After **two unsuccessful rounds** on the same problem, stop repeating that approach. Record the evidence and try a materially different approach within scope. Escalate only if no credible alternative remains, a user limit applies or the next action needs broader authority.

## Readiness depends on the operating target

Targets name operating environments, not maturity scores; set the target and measurable acceptance upfront, and establish new evidence before promoting across targets (A and B can prepare for C, though not every project targets C):

| Target | Evidence to establish for this project | Decision owner |
| --- | --- | --- |
| **A — Internal tool or service** | Useful user path; data correctness; relevant tests; reproducible setup; suitable access controls; representative workload; observable failures; state-matched recovery/rollback; run/maintenance docs + owner. | Internal service owner accepts declared operating envelope. |
| **B — Integrated operational pilot** | Target A evidence + actual interface/compatibility checks; representative dependency failures; isolation + bounded exposure; monitoring + stop criteria; exercised recovery/rollback; pilot users, duration, success thresholds (stage/shadow before live effects). | System/integration owner authorizes bounded pilot. |
| **C — Live industrial operation** | Applicable A/B evidence + domain hazard/failure analysis; validated operating envelope; protective mechanisms + safe-state behavior; commissioning, intervention, and recovery proof; traceability + qualified operator/engineering review (identify governing standards/assurance upfront). | Accountable operational/domain authority authorizes candidate + rollout conditions. |

Match checks to actual hazards: this starter is a coordination workflow, not a safety certification, and simulations or pilots alone never certify live-equipment control. Keep evidence gaps visible (prompt `PASS` labels never clear them), prepare candidate and evidence before requesting release sign-off without re-asking for authorized checks, and never treat verification `PASS` as permission to deploy, mutate operational data, or actuate equipment.

## Keep coordination inexpensive

Use one owner per target. Hand off only missing inputs, criteria, stop conditions and the return route. Check active siblings with `preflight` before overlapping work. Reuse existing results and avoid acknowledgment-only callbacks.

This guide explains the deployable squad policies (it is not uploaded by the installer; while `Multica 0.13.0+` enforces `--stage`/`--blocked-by` execution barriers and managed-worktree `HEAD` ancestry, human gates, reviewer `PASS` boundaries, and repair decisions remain policy-governed with deterministic helpers in `multica_collab.py`). Validate instruction delivery, staged child DAGs (`--stage`, `--blocked-by`), `multica doc` / `issue metadata` persistence across isolated worktrees, `configure_project.py` resources/autopilots, wakeups/steering (`multica issue wakeup`, `--steer`), and callbacks in a live Multica pilot. Check useful output, repair causes, extra handoffs and repeated context before adding roles or rules.
