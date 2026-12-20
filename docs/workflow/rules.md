# Working rules and decision gates

This page explains the route, the gates and the reasons behind them. The deployable rule text lives in [squads/common.md](../../squads/common.md), [squads/research-common.md](../../squads/research-common.md), [agents/common.md](../../agents/common.md) and [agents/lead.md](../../agents/lead.md); change them in the same edit. The installer does not upload this page.

Classify the task as discovery, empirical validation, software delivery or a mix before choosing agents. Open inquiry starts from a provisional question and a learning checkpoint; delivery starts from an observable acceptance boundary. Keep the active question, artifacts and evidence in one record ([task template](../../templates/task.md)). Use a [squad](../../README.md#squad-rosters) for recurring multi-agent work, or call a specialist directly without squad coordination. Engineering handoffs use [stable IDs](terminology.md) only where they help. Event routing and repair accounting: [leader loop](leader-loop.md).

## Human-readable output and local documents

The answer and decisive evidence go in the responsible Multica thread: slice detail in children, milestones and the final synthesis on the parent. Substantial inquiry ends with a coherent research summary, substantial design with a reviewable design document, paper reviews with the [full-review contract](../../skills/review-paper/references/full-review.md). Format and attachments: [answering the user](../../agents/common.md#answering-the-user).

**Gotcha:** isolated worktrees (`execution_mode = "worktree"`) and `multica repo checkout` drop uncommitted files between runs. Keep living PRDs, design briefs, inquiry and review records, and iteration ledgers in repo-tracked files, a shared `multica doc` (cite doc ID and revision) or surgical `multica issue edit-description` updates.

## Required engineering phases

Infer the route from the request ([route selection](../../squads/common.md#route-selection-and-intake)). Ask about roadmap versus demo only when it changes what can be delivered or authorized, and continue unaffected work meanwhile.

An explicit request to build or test a bounded demo authorizes that demo. A **quick MVP test** uses the [compact brief](../../templates/quick-mvp.md): isolated prototype code with scoped review, stopping at evidence and the next decision. It needs no roadmap and never authorizes migrations, live operational changes or consequential external effects.

For durable capabilities, check which [human decision checkpoints](../../squads/common.md#human-decision-checkpoints) the request already covers (scope and approach; roadmap and backlog; implementation milestone). One request can authorize several, so ask only about unresolved choices or reserved checkpoints. Roadmap drafts [stay inactive](../../skills/multica-collab/references/coordination.md#children-and-waits) until approved. Silence, callbacks, elapsed time, assignments, `autopilot` triggers, explanation requests and technical `PASS` never approve scope or execution. Record each decision on the parent as `decision | state | human source + timestamp | exact scope/revision | permitted next action | stop point`.

PRD, architecture and roadmap live in one [living engineering brief](../../templates/engineering-brief.md); a dev task list never satisfies them. Gate evidence is listed in [squads/common.md](../../squads/common.md#named-phases-and-gate-evidence). Exit conditions with non-obvious limits:

- **Roadmap readiness** needs a buildable design, feasible checks and no blocking questions. A spike resolves a named uncertainty but does not pass this gate.
- **Implementation** ends at a candidate ready for independent review. Code completion is not release approval.
- **Verification** checks every requested output, not just a correct subset, and keeps exclusions and gaps explicit.
- **Acceptance** meets the named target under existing authority. [Landing](#independent-verification) needs the exact approved commit; `main`/`master`/production need explicit release authority.

Log `phase | candidate/artifact versions | gate | criteria passed/blocked | open decision + owner | next transition + owner`, with scalar keys in [issue metadata](../../skills/multica-collab/references/cli-primitives.md#issue-state). Lead advances only on evidenced gates. A narrow `PASS` never accepts an unspecified performance target or completes an unrun benchmark. A requirement or design edit invalidates only the evidence and gates it affects.

Independently verifiable outcomes become [work packages](../../templates/work-package.md) under [staged execution](../../skills/multica-collab/references/coordination.md#children-and-waits) ([child rules](../../squads/common.md#child-issues-and-sequencing)). Decisions and limits stay on the parent; implementation and repair evidence stay with each deliverable. Demonstrate the integrated workflow before completion. Multica tracks usage, so never assign a default budget.

### Quick corrective route

Reuse the existing acceptance criterion for a known defect: reproduce, inspect affected contracts, test the fix. A new public contract, data semantics, architecture or operational authority must be decided before the affected work.

### Exploration and partial completion

Open research uses learning checkpoints, not product phases. "Review and benchmark these papers" compares **paper-reported evidence only** and authorizes no code, setup or runs ([working mode](../../agents/common.md#working-mode)). Lead then proposes a bounded benchmark for a human decision. An unrun proposed benchmark never makes a completed review partial.

## Work modes

| Mode | Complete when | Typical owner |
| --- | --- | --- |
| Exploration | Checkpoint explains learning, competing frames, live branches and source limits. | Scout |
| Paper review | The mechanism, novelty or evidence question is answered at the requested depth. | Paper Reviewer |
| Analytics | Reproducible findings state distributions, missingness, rival explanations and limits. | Analyst |
| Explanation | The audience can follow need, mechanism, tradeoffs, actual state and uncertainty. | Product Manager |
| Engineering design | Contracts, rationale and validation route cohere; blocking assumptions are resolved. | Systems Engineer |
| Experiment | A bounded method yields a supported, unsupported or inconclusive result. | Analyst |
| Prototype | The chosen feasibility question has a checked answer. | Software Engineer |
| MVP / maintenance | Narrow behavior meets acceptance criteria and independent review. | Software Engineer |
| RSI iteration | Bounded rounds under an Immutable Mandate, pausing at Key Nodes ([rsi-loop](../../squads/rsi-loop.md)). Autopilots never count as Key-Node approval. | Lead |
| Release preparation | Candidate has target-environment evidence and an accountable release decision. | Software Engineer + qualified reviewer |

A mode shift that changes scope, cost, authority or promised outputs needs explicit approval.

## Three kinds of loop

| Loop | What advances it | What a checkpoint means |
| --- | --- | --- |
| **Discovery and design** | New evidence, needs, contradictions or alternatives. | Deepen, broaden, reframe, synthesize or conclude. No preset success claim or iteration cap. |
| **Empirical learning** | An observation that discriminates between explanations. | Judge measurement validity apart from the hypothesis; a negative result may guide another bounded study. |
| **Defect repair** | A candidate for a blocking finding, then verification. | Close the finding or count one round under the [two-round rule](#two-round-repair-rule). |

Lead picks the loop that matches the evidence instead of forcing `PASS`/`FAIL` onto inquiry. Learning checkpoints are agent decisions; ask the human only when scope, material resources, authority or an agreed pause boundary changes, and still bound substantial inquiry with a resource envelope.

## Inquiry → experiment → MVP

[Research → Design → Delivery](research-design-delivery.md) separates evidence from build commitments. Before an expensive experiment, pass the question, sources and contrary evidence, assumptions, comparator, conditions, limits and the observations that would change the decision. Keep raw data, executable analysis and exclusions. Verify validity independently before relying on a consequential claim; a valid negative result is not a defect.

An MVP handoff carries the claim and limits, code/data/config identity, invariants and `AC-`s for one end-to-end slice. Keep or replace prototype code on fitness evidence. Product discovery, pricing, marketing and GTM need explicit scope.

## Independent verification

Separate qualified review is required for substantive code changes (judged by impact on behavior, interfaces, data, concurrency, failure handling or operations, not diff size), consequential scientific claims and release readiness. Minor edits, focused explanations and exploratory notes finish on self-checks. High-stakes domain judgments may need a human specialist; `Verifier` is a role, not guaranteed domain competence.

The reviewer returns `PASS`, `FAIL` or `BLOCKED` for a named transition (`method`, `implementation`, `scientific conclusion` or `release readiness`). A method `PASS` never approves adoption. Reviewers never approve their own edits. Lead reopens a `PASS` only by citing an unmet accepted criterion and its evidence.

After `PASS` and required checks, Lead delegates [commit handoff](../../skills/multica-collab/references/cli-primitives.md#commit-handoff) to Software Engineer for an explicitly authorized dev/integration branch. Push only the reviewed commit; if the target cannot fast-forward to it, stop. Where authorized, integrate separately; the new commit needs rerun checks and its own independent approval. See the [review sequence](software-review-handoff.md#default-sequence-and-stop-boundary).

## Two-round repair rule

The counter lives in [squads/common.md](../../squads/common.md#consolidated-software-review-and-bounded-repair-policy) and travels in repair assignments, never in reusable agents or skills. A fix that fails verification of the **same problem** counts one round, preserved across runs, agents and renames. Infrastructure outages (`BLOCKED`), initial edit/test loops, exploration, valid negative experiments and revised research questions never count, so scientific uncertainty does not become an artificial defect.

After **two unsuccessful rounds**, stop repeating that approach and try a materially different one within scope. Escalate only if no credible alternative remains, a user limit applies or the next action needs broader authority.

## Readiness depends on the operating target

Targets name operating environments, not maturity scores. Set the target and measurable acceptance up front; promoting to the next target needs new evidence. Not every project targets C. Reviewer questions: [release-evidence](../../skills/deliver-slice/references/release-evidence.md).

| Target | Evidence to establish | Decision owner |
| --- | --- | --- |
| **A: Internal tool or service** | Useful user path, data correctness, tests, reproducible setup, access controls, representative workload, observable failures, rollback, run docs and owner. | Internal service owner |
| **B: Integrated operational pilot** | A, plus real interface checks, dependency failures, bounded exposure, monitoring and stop criteria, exercised rollback, pilot users, duration and thresholds (stage or shadow before live effects). | System/integration owner |
| **C: Live industrial operation** | Applicable A/B evidence, plus hazard analysis, validated operating envelope, safe-state behavior, commissioning and recovery proof, traceability and qualified review against governing standards. | Accountable operational/domain authority |

This kit is a coordination workflow, not a safety certification. Simulations or pilots never certify live-equipment control, and evidence gaps stay visible whatever a `PASS` says. Prepare candidate and evidence before asking for sign-off, without re-asking for checks already authorized. A verification `PASS` never permits deploying, mutating operational data or actuating equipment.

## Keep coordination inexpensive

One owner per target. Hand off only missing inputs, criteria, stop conditions and the return route. Run `preflight` before overlapping work, reuse results and skip acknowledgment-only callbacks.

Multica 0.13.0+ enforces stage and dependency barriers and managed-worktree `HEAD` ancestry; human gates, `PASS` boundaries and repair decisions remain policy. Confirm instruction delivery, staged children, persistence across worktrees, wakeups and callbacks in a live pilot. Check useful output, repair causes, extra handoffs and repeated context before adding roles or rules.
