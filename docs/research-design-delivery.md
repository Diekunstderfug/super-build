# Work across research, design, and delivery

Separate research, design, and delivery squads when distinct loops clarify thinking and handoffs; enter at the stage matching actual uncertainty, revisit earlier evidence when needed, and activate only required specialists from each roster:

| Stage | Question it answers | Useful result | What may happen next |
| --- | --- | --- | --- |
| Open research | What do we understand, and what does evidence support? | Human-reviewable study/discussion summary (findings, mechanisms, alternatives, limits, recommendation); full seven-section review per paper with empirical runs tracked separately. | Deeper inquiry, justified conclusion, experiment, or design handoff. |
| Engineering design | What should we build, why, and how will increments work? | PRD, architecture/decisions, MVP roadmap + exit evidence, readiness gate, and remaining assumptions (may share one living doc). | Focused investigation, bounded spike, delivery, or decision not to build. |
| Software delivery | Can we implement and verify that slice under target conditions? | Validated upstream PRD/design/roadmap, exact candidate, executed checks, scoped independent review, ops evidence, and limits. | Repair, revisit disproven design, next slice, or authorized release. |

The mixed Research and Engineering (`Engineering Practice`) squad preserves single-task continuity, Analytics to Engineering (`Analytics Engineering`) handles measurement-led changes, and RSI Iteration (`rsi-loop`) runs bounded multi-round improvement under an Immutable Mandate—all sharing the same nine specialists and thirteen skills.

Before routing an ambiguous general task, offer roadmap planning versus a quick MVP test once (changing squads is optional). Roadmap execution follows the [phase and human checkpoint rules](workflow.md#required-engineering-phases): approve concrete scope/approach, approve the numbered roadmap before creating live backlog, and authorize each named implementation milestone (reusing explicit prior approvals). Quick MVPs use a compact brief; tiny corrections inherit existing contracts; large roadmaps use approved gated children (keeping requested early drafts as proposed `backlog` records, detailed work in children, and milestones/decisions on the parent).

## Give explanation its own owner

Call **Product Manager** at any stage—including internal R&D without commercial/GTM scope—to tie work to stakeholder needs, explain behavior and tradeoffs with concrete examples, and separate what is known, designed, built, tested, or still uncertain:

| Role | Owns |
| --- | --- |
| Product Manager | Why work matters, affected workflow, product scope/acceptance perspective, and clear explanation of evidence/design/progress. |
| Systems Engineer | Domain model, system design, interfaces, and consequential tradeoffs. |
| Software Engineer | Authorized implementation, experiments, and developer tests. |
| Test & Code Review Engineer | Independent software correctness and test effectiveness. |
| Verifier | Independent assessment of the assigned design, scientific, measurement, or readiness-evidence claim. |
| Lead | Selecting the next needed contribution, maintaining task state, routing handoffs, and verifying transition evidence. |

Product Manager may challenge unclear scope or unsupported claims, but persuasive explanation never verifies technical claims or grants authority to rewrite or approve Systems Engineer's design for production. Available in Engineering Design, Software Delivery, RSI Iteration, and the mixed squad, engage PM on walkthrough requests, stakeholder/scope ambiguity, or decision framing—leaving routine bug fixes and ordinary worker returns unburdened.

## Make design explicit without freezing the roadmap

Engineering Design starts bounded scope/approach proposals with one **Systems Engineer** (including concise need and acceptance). Engage **Product Manager** only for a named stakeholder/scope gap or requested walkthrough using that proposal as input—resolving stakeholder framing first only when it must precede technical design—and return one integrated checkpoint proposal without parallel drafts or repeated Lead paraphrases; add **Verifier** only for distinct consequential uncertainty.

Before handing a slice to delivery, establish:

- Intended stakeholder/system outcome and end-to-end slice scope.
- Selected approach, credible alternatives, rationale, interfaces, and invariants.
- Observable acceptance and a feasible validation route.
- Evidence backing consequential assumptions, applicable review, and remaining limits.
- Blocking unknowns versus accepted assumptions and later-increment items.
- Receiving owner, exact input refs, budget, authority, and return route.

Keep these decisions in the [living engineering brief](../templates/engineering-brief.md) or named project PRD/design/roadmap sections (supported by the [design brief](../skills/design-solution/templates/design-brief.md)). Store canonical docs in the workspace and explain the design substantively in chat using inline workspace code paths (`path/to/doc.md`, never clickable `file://` links), decisive excerpts, fenced `mermaid`/`html` visuals, or focused attachments (`multica issue comment add <issue-id> --attachment <path>` on issues, `multica attachment upload <path> [--task <id>]` in Chat, adding `--allow-external-file` outside task `CWD`)—task lists or attachment inventories never replace the review surface, and `"Ready to implement"` certifies proposal readiness, not verified code or release readiness.

Aim increments at the intended operating environment, reopening affected decisions whenever evidence disproves a premise or shifts the objective while preserving valid evidence and repair history.

## Choose where to start

- **Understand a paper, mechanism, or topic:** call Paper Reviewer or Scout directly; use Open Research for coordinated inquiry.
- **Explain the current project or design:** call Product Manager directly to inspect artifacts and answer without launching a new design project.
- **A promising idea with unresolved behavior or architecture:** use Engineering Design from research evidence, user need, or existing code.
- **A known defect or accepted feature:** use Software Delivery (quick route for qualifying corrections; full PRD/design/roadmap gates for substantive features; RSI Iteration for signal-driven multi-cycle mandates).
- **A substantial design whose purpose or assumptions change during delivery:** return the affected decision to design/research while preserving unaffected work.

## Carry evidence across squads

Squad switches are explicit handoffs, never automatic runtime chains: the outgoing Lead logs current result/revision, evidence and limits, decisions/criteria, blocking questions, repair history, and next scoped objective; the receiving Lead verifies access and schedules only remaining work.

Dispatch via one destination and one supported route after checking active runs—reusing the current issue when ownership and context fit, or linking a new issue under existing user authority without resetting evidence or repair history (resolve missing callbacks explicitly; setup never auto-chains squads). After creating or assigning a squad issue (`--handoff-mode leader`), stop so the owning Lead checks prior comments and active/queued runs before delegating (on `Multica 0.13.0+`, **squad-assigned issues** receive Squad Member Briefs, whereas `--to-id` child issues and direct runs require concise 2–4 bullet context, and comment-triggered `@Agent` replies require `--parent <trigger-comment-id>`).

## Example requests

**Direct explanation:** “Product Manager, give me a quick rundown of this design: what user problem it addresses, how it works in one concrete scenario, why this approach, what is already implemented, and the main unresolved decision. Use the linked design and code; do not start other agents.”

**Design assignment:** “Engineering Design: use these findings and the current repository to propose the first useful slice. Explain its project fit, compare credible approaches, define the important interfaces and acceptance checks, and identify blockers. Return a buildable proposal; implementation is a later assignment.”

**Delivery assignment:** “Software Delivery: implement the accepted slice from this design revision. Reuse its rationale and criteria, inspect the current code, and obtain independent verification of the substantive change. If a key design assumption fails, report the affected decision and evidence rather than silently changing scope. Request Product Manager's rundown only if it would resolve a comprehension or scope gap.”

Exercise all three request types plus one cross-squad handoff in a live pilot to verify task adherence and optional explanation boundaries (this guide specifies intended behavior, not completed runtime proof).
