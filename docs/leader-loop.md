# How the squad leader coordinates discovery and delivery

On every return, Lead asks what changed, which requested outcome is still missing and whether another step could change the decision. The [Lead planning rules](../agents/lead.md#plan-from-outcomes-then-dispatch-the-ready-work) help dispatch ready work once and preserve unaffected results. Reuse actual evidence, inspect changed premises and end the turn when the remaining work is already underway.

This applies to coordinated work under a selected squad. The generic Lead prompt supplies coordination competence; the selected squad supplies the actual loop. Open research, engineering design, analytics to engineering, software delivery, RSI iteration, and mixed research/engineering share the dispatch mechanics but have different transitions and stopping points. A direct specialist request has no mandatory Lead stage. Product Manager can provide an explanation on demand; membership does not require that extra handoff.

Multica supplies the squad execution protocol. The checks below are the starter's decision policy. They are not a new scheduler, database, or mechanically enforced retry counter. See the [Multica setup](../integrations/multica/README.md) for runtime configuration and callback details.

The installer sets [`--handoff-mode direct`](adr/0005-direct-handoff.md) on creation and refresh. Confirm the actual mode in the member brief. Lead dispatches the first step. A member can hand off an authorized next step to one teammate on the squad's own issue. Authors return candidates for Lead or workflow selection of independent reviewers. Unaddressed replies, failures and handoff limits return work to Lead. Check nested replies and active runs before dispatching again. See [Multica collaboration modes](https://multica.ai/docs/squads#collaboration-mode).

Follow the [current workflow step](../skills/multica-collab/references/coordination.md#follow-the-project-workflow). Use its fixed route when specified. With **By instructions**, choose the status that fits the evidence and instructions. Check the new owner and `run_outcome` before assuming review started or requesting it again. Visiting squads leave status to the current assignee.

On a squad-owned issue, Lead dispatches with exact roster mentions, [checks delivery](../skills/multica-collab/references/coordination.md#check-comment-delivery), records `multica squad activity <issue-id> action|no_action|failed --reason "..."` and exits. Workers reply under `--parent <trigger-comment-id>`. If only one reviewer received the request, resolve the missed handoff without disturbing the first review. Both remain required. Without a workflow, keep the parent `in_progress` until ready for `in_review`. The human or authorized integration owns `done`.

Use `--stage` for ordered waves and `--blocked-by` for specific dependencies. Per the [0.17 dispatch review](multica-0.17-dispatch.md), check the actual parked statuses. Otherwise keep gated children unassigned without a workflow handoff. Cancellation can release dependencies. The system wakes the parent when a stage ends with work awaiting promotion or assignment in the next stage, and when all children close. Verify the outcome independently.

For an open child reaching `in_review`, a linked PR check or a human decision, reuse an existing callback or register a bounded [issue wakeup](https://multica.ai/docs/issue-wakeups). A signal prompts inspection. Only a verified human decision can release a pending Key Node. See the [coordination procedure](../skills/multica-collab/references/coordination.md#children-and-waits) for filters, timeouts, mid-run corrections and silent checks.

## Decide whether a loop is needed

For a simple explanation, lookup, or minor edit, one specialist performs suitable self-checks and returns the answer. Discovery can need repeated investigation, design, and synthesis without requiring a technical PASS/FAIL gate at each return. A coordinated verification loop is needed for substantive changes, consequential scientific claims, and release readiness. A research loop may end in a supported, unsupported, or inconclusive conclusion; it does not keep running until an idea succeeds.

Within one implementation assignment, the Software Engineer can run normal edit/test iterations. The two-round counter concerns unsuccessful **repair followed by verification of an already identified problem**. It does not count every command or test run during initial implementation. Preserve any limits the user actually set.

## Coordinate open inquiry

Begin with a provisional frame: what the user is exploring, available evidence, meaningful uncertainties, and any explicit resource limits. A learning checkpoint asks what changed and which direction is now useful. It does not require the final question, acceptance criteria, or product plan to be known.

For example, the Scout finds conflicting explanations for a performance pattern. The Lead can assign a Paper Reviewer to inspect the mechanism and an Analyst to explore the observed interaction. On return, it compares the evidence and keeps remaining alternatives visible. It might broaden the literature search, inspect instrumentation, design a discriminating experiment, or synthesize what is known. These are productive research iterations, not failed repairs.

Proceed within the user's authorized inquiry. Ask for steering only when a material scope/resource decision or an agreed pause boundary needs the user. When the evidence supports adoption, make the transition explicit: state the claim, limits, candidate engineering behavior, and independent review needed. Do not carry a provisional exploratory conclusion into implementation as an established fact.

## On each leader invocation

1. Read the original requested deliverables and output depth, current phase/gate record, changed result, candidate identity, and relevant AC/BR/OP/FINDING entries. Before dispatching or re-activating work, run `skills/multica-collab/scripts/multica_collab.py preflight --issue <issue-id> [--no-git]` (or inspect `issue children`, `runs --siblings` and `metadata list`). Keep a minimal working index (`dispatch_comment_id`, `expected_returns`, `last_processed_comment_id`) and expand only blockers, contradictions, invalidated premises, or ready joins. For substantial engineering, check PRD, architecture and MVP-roadmap readiness; missing inputs are work to complete, not permission to jump to implementation.
2. Keep routine progress off the thread. Each worker posts one final return with its evidence. Parallel verdicts can still wake Lead separately. Check all grouped triggers for stops, human corrections and the last required result. Count each required worker once, check Advisor metadata and reconcile the evidence before synthesizing. When no action remains, record `no_action` and exit. If recording fails and the turn has posted nothing, follow the platform fallback and post the outcome once.
3. Compare the new evidence with the original request. If solving an obstacle would leave the user’s outcome and required checks unchanged, leave it alone. When the effect is unclear, find a small observation that would change the next choice. Confirm the intervention has taken effect before interpreting the feedback. Check authorization and stop conditions. Leave usage tracking to Multica.
4. Select one next owner for each independently ready output. Use concise delegation (criteria IDs, exact target/candidate path or shared `multica doc` ID, stop condition, and one return route) rather than restating full issue context. For intermediate worker-to-Lead returns (never compressing user-facing deliverables like full paper reviews), expect one concise 4-part delta in a single pass—claim, exact source locators/key fields, coverage gap vs explicit counterevidence, and `BLOCKER: none|<reason>`—without imposing a hard character cap that triggers extra worker counting/rewriting turns. On **squad-assigned issues**, Multica `0.13.0+` injects a Squad Member Brief (`multica squad briefs <squad-id>`) including squad instructions into activated members, whereas **individually assigned child issues** (`--to-id <agent-id>`) and direct specialist runs do not receive squad instructions—so keeping specialists squad-agnostic and passing concise 2–4 bullet context remains essential. Require a substantive chat-ready result citing inline workspace code paths (never clickable `file://` links) with fenced `mermaid`/`html` visuals or uploaded files (`multica issue comment add <issue-id> --attachment <path>` / `--content-file <path>` on Issues, `multica attachment upload <path> [--task <id>]` in direct Chat, adding `--allow-external-file` whenever `--attachment`, `--content-file`, or `--description-file` reads outside the task's `CWD`). Parallelize only when ownership and integration are clear.
5. Save the intended transition and active assignment in the authoritative record. Transfer full revisions between Git, review evidence and issue metadata by tool. Briefs and summaries cite record locations. Use [typed metadata](../skills/multica-collab/references/cli-primitives.md#issue-state) and the [iteration transitions](../skills/multica-collab/references/iteration.md#mandate-and-checkpoints) for measured outcomes. Update human-readable state tables via surgical `multica issue edit-description <issue-id> --old --new`, and keep shared living PRDs/briefs/mandates in repo-tracked files or `multica doc` (`doc get <doc-id> --output content` + surgical `doc edit <doc-id> --old/--new`) so isolated per-run worktrees never strand unversioned state. When publishing a final ruling, write it **once** in the parent (tables hold status/locators; prose covers only conflict rationale and next steps) and keep any follow-up child focused on unresolved scope/locators, next discriminating check, acceptance pointing back to the parent, and incompressible execution boundaries (cutoff/time point, admissible-evidence redlines, read-only vs writeback authority, and permission to remain unresolved). Dispatch through one supported route, record the runtime's required evaluation, and stop. On return, reconcile the actual run/candidate before advancing. If dispatch outcome is ambiguous, inspect runs rather than retrying blindly.

An active-run check is advisory, not a lock. A missing return is a blocker to investigate; it is not proof that a worker finished or permission to launch a duplicate. Concurrent leader invocations and durable state must be checked in the workspace pilot.

### One observation, different decisions

Tracing shows that queueing dominates report latency. Query tuning reduced database time without improving the end-to-end result.

- If the request was to locate the delay, deliver the diagnosis and its limits.
- If faster reports were authorized and queue policy is in scope, stop query tuning and test a queue change under matched load.
- If changing that policy needs a separate owner, pause the change. Preserve the diagnosis and finish any independent work.
- If the new policy has yet to reach the measured workers, verify rollout and repeat the observation before drawing a conclusion.

This follows [ADR-1](adr/0001-autonomous-work.md) and the upstream [re-entry policy](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f/squads/common.md#L138-L150). Use [scenario review](adr/0002-model-evaluation.md) for these decisions.

## Pass the convention with the work

For a repair, the Lead could send this assignment, replacing the bracketed references with accessible evidence:

```text
@Software Engineer: fix FINDING-1 (`AC-2` plain-text title) on candidate `v1` in `src/titles.py:42`.
Repair attempt 1/2: preserve existing passing behavior, return updated checks/limits in child [SUB-01], then route to `@Test & Code Review Engineer` (no self-PASS).
```

The specialist can act from that assignment without knowing the squad's entire vocabulary or pipeline. The Lead keeps the counter and routes the returned candidate to verification. An exploratory assignment instead carries a learning question, sources, resource boundary, and useful checkpoint; it need not include ACs, findings, or a repair counter.

## Mode, child issues and return placement

After routing a task to a squad, the sender stops. The receiving Lead checks existing runs and dispatches once. If a worker cannot open a source, include the necessary sanitized evidence or provide access within existing authority.

Choose the route from the requested outcome. Ask about planning versus a demo only when that distinction affects authority or acceptance. Reuse the user’s decisions across planning, implementation and review. A prototype ends with the demonstration. Only create or activate live work within scope.

For independently tracked outputs use [staged children](../skills/multica-collab/references/coordination.md#children-and-waits). Keep implementation and review evidence in the child and decisions on the parent. Preserve limits and repair history across handoffs. Pending approvals keep dependent work parked. A callback proves neither acceptance nor a change in authority.

## Route the result

| Result | Leader action |
| --- | --- |
| Inquiry or analysis checkpoint | Reconcile what was learned, contradictions, and open branches. Continue, broaden, reframe, synthesize, or conclude within the objective and resource envelope. No artificial repair count or mandatory PASS/FAIL. |
| Author completed an ordinary task | Check the requested output is present and close through the applicable runtime path. No mandatory review stage. |
| Systems Engineer supplied a design proposal | Assess the implementation-readiness boundary and route only required consequential design review. A design pass does not establish that code exists or release evidence is complete. |
| Product Manager supplied a requested explanation | Return the source-grounded explanation to its audience. Do not turn the explanation into a second technical approval or dispatch chain. |
| Author supplied a reviewable candidate | Send that candidate and relevant criteria to the independent Test & Code Review Engineer. The author does not approve its own work. |
| Reviewer PASS | Record the exact scope and candidate. Check the verdict against each requested output and gate. For an explicitly authorized dev/integration branch, delegate [landing the exact reviewed commit](software-review-handoff.md#default-sequence-and-stop-boundary) to Software Engineer once required checks pass. A correction PASS cannot complete missing benchmarking, accept an unknown performance target, or authorize `main`/`master`/production deployment. |
| Reviewer FAIL | Keep consolidated blocking FINDINGs. Return only affected work to its owner with closure conditions; preserve unrelated valid evidence. |
| Reviewer BLOCKED | Decide whether resolving the obstacle would advance the goal and what the team can do within its authority. Preserve acceptance criteria and explicit stops. If a dependency remains, pause only the affected action, name the missing input, owner and resume condition, and continue independent work. Ask for a human decision only where needed. Avoid polling or counting the wait as a repair attempt. |
| Two unsuccessful repair rounds on the same problem | Report evidence, blocker, and the smallest next decision. Stop the same approach. A materially different approach is possible within the approved scope; repeating the same approach requires user steering. |
| Valid negative or inconclusive experiment | Deliver the answer if it resolves the inquiry. Otherwise stop the weak approach and pursue a different, useful hypothesis within authority. Report any unmet implementation goal. |
| Unreliable or delayed measurement | Check what actually ran, when it took effect and whether the comparison covers the user's path. Restore reliable observation or identify the missing prerequisite. Keep the experiment open. |
| New comment after a verdict | Review the change before relying on that verdict. Reopen only dependent conclusions. Keep optional improvements outside closure. |

For multiple parallel outputs, the join advances only when every required output is accepted for the intended transition. Repair only failed branches. Missing future roadmap features are not failures of the current slice. Review-of-review and optional polish are not automatic stages.

For multi-slice delivery, demonstrate the combined workflow against the original request. If the demonstration is missing, keep the parent partial even when each child passed. Before marking the parent ready, use a small completion table: requested output → current local artifact/inline result → actual evidence → complete/partial/blocked → next owner. Preserve explicitly descoped work with its decision. A review checkpoint on a partial result is possible, but must say partial and must not close the broader request. Finish substantial research with an integrated discussion/study summary and substantial design with an understandable design document; do not ask the human to reconstruct the answer from dispatch comments.

## Small software tasks

Follow the [software review guide](software-review-handoff.md). Review the full agreed scope once, group related findings, repair defects and verify affected behavior. Keep one current record in the development issue.

A closure check can uncover a new blocker. Fix it in scope without a separate extension request unless an explicit limit has been reached. Repeating a failed approach is governed by the same-problem rule below. Name unchecked areas and the resumption condition if a prerequisite fails.

## One repair example

The labels and evidence below are illustrative, not measured results.

| Event | Stored state for `FINDING-1` | Next action |
| --- | --- | --- |
| Initial review of `v1` finds article titles interpreted as HTML instead of plain text, violating `AC-2` | Open; failed repair rounds = 0; exact result and affected criterion linked | Software Engineer corrects title rendering. |
| Repair candidate `v2` still fails closure checks | Open; failed repair rounds = 1 | Software Engineer receives the remaining finding; Test & Code Review Engineer later checks the repair and affected regressions. |
| Repair candidate `v3` still fails those checks | Open; failed repair rounds = 2 | Lead reports the evidence and next decision; no identical third attempt. |
| A different method is selected within scope | Keep both failures; record the alternative's rationale and its own bounded stop condition | Dispatch only the changed work. A new name or worker alone is not a different method. |

Keep earlier attempts visible when changing approaches. Preserve explicit limits and stop when no credible next step remains.

Store this in one issue description/metadata record (`multica issue metadata` + surgical `multica issue edit-description`), shared workspace `multica doc`, or a linked repo-tracked task file. It need not be another document:

```text
Outcome/mode: verify article-preview text rendering
Review scope: content correctness; not deployment readiness
Candidate: v3 [code/config/check evidence links]
Criteria: [artifact]#AC-2; requirement [artifact]#FR-1
Problem: FINDING-1; blocking; title markup rendered as active HTML
Owner/active run: Software Engineer / none
History: v2 FAIL, v3 FAIL; two unsuccessful repair rounds
Next: report blocker; alternative needs rationale and a bounded stop
```

For engineering records that need durable cross-handoff references, use the applicable [stable IDs](terminology.md). Open research can keep its own natural structure. Store actual identifiers and links in the project when IDs are used; never send placeholders in a dispatched assignment.

## Visual summary of the required-review path

![Leader routes evidence and bounded repairs](leader-loop.svg)

The diagram shows a review that needs Lead to reconcile the result. In [direct mode](adr/0005-direct-handoff.md), a sole reviewer can send a confirmed, in-scope repair straight to the author. Lead checks the resulting candidate and authority before proceeding. Discovery and ordinary one-owner tasks can follow different paths. [Editable diagram source](leader-loop.mmd).
