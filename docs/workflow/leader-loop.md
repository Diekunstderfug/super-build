# How the squad leader coordinates discovery and delivery

On every return, Lead asks what changed, which requested outcome is still missing and whether another step could change the decision. It reuses actual evidence, inspects changed premises and ends the turn when the remaining work is already underway. The rule text lives in [agents/lead.md](../../agents/lead.md#plan-from-outcomes-then-dispatch-the-ready-work), [squads/common.md](../../squads/common.md#advance-work) and the [coordination reference](../../skills/multica-collab/references/coordination.md); this page explains the loop.

The loop applies to work under a squad: the generic Lead prompt supplies coordination competence, the selected squad the transitions and stopping points. A direct specialist request has no Lead stage, and Product Manager explains only on demand. Multica supplies the execution protocol ([setup](../../integrations/multica/README.md)); the checks below are decision policy, not a scheduler or an enforced retry counter.

Platform mechanics the loop relies on (procedures in the coordination reference):

- **Direct handoff** ([ADR-5](../adr/0005-direct-handoff.md), [Multica modes](https://multica.ai/docs/squads#collaboration-mode)). Lead dispatches the first step; a member can hand one authorized next step to one teammate on the squad's issue. Authors return candidates and Lead or the workflow picks reviewers. Unaddressed replies, failures and handoff limits return to Lead.
- **Dispatch once.** Exact roster mentions, [delivery check](../../skills/multica-collab/references/coordination.md#check-comment-delivery), `multica squad activity <issue-id> action|no_action|failed --reason "..."`, exit. If only one of two reviewers received the request, fix that handoff without disturbing the first review. Follow the [workflow step](../../skills/multica-collab/references/coordination.md#follow-the-project-workflow) and check the new owner and `run_outcome`. `done` belongs to the human or authorized integration.
- **Gated children.** Use `--stage` for ordered waves and `--blocked-by` for specific dependencies. With permission to create but not start a child, use a confirmed parked status or leave it unassigned in a step with no automatic handoff. If neither is safe, keep the proposal on the parent. Check the [workspace settings](../research/multica-0.17-dispatch.md) because `backlog` can auto-start and `--no-start` covers only one write.
- **Parent callbacks.** Multica wakes the parent owner when a stage ends and the next stage needs promotion or assignment, and when all children close. A parked parent defers the wakeup. Cancellation can release a dependency without a passing verdict. An open `in_review` child keeps the stage open.
- **Other waits.** For child review, PR checks or an ordinary decision message, reuse an existing callback. Add a [bounded wakeup](../../skills/multica-collab/references/coordination.md#children-and-waits) only if the event has no return route. A [native question](../../skills/multica-collab/references/coordination.md#human-decisions) already wakes the asker on a submitted answer. After posting it, leave status unchanged and end the turn. Verify the respondent's authority and the decision before releasing a pending Key Node.

## Decide whether a loop is needed

A simple explanation, lookup or minor edit needs one specialist with self-checks. Discovery can iterate without a `PASS`/`FAIL` gate at each return and may end supported, unsupported or inconclusive; it does not run until an idea succeeds. A verification loop is needed for substantive changes, consequential scientific claims and release readiness.

Software Engineer runs normal edit/test iterations inside one assignment. The two-round counter applies only to an unsuccessful **repair followed by verification of an already identified problem**. Preserve any limits the user set.

## Coordinate open inquiry

Begin with a provisional frame: what the user is exploring, available evidence, meaningful uncertainties and resource limits. A learning checkpoint asks what changed and which direction is now useful; it does not need the final question or acceptance criteria.

For example, Scout finds conflicting explanations for a performance pattern. Lead assigns Paper Reviewer to the mechanism and Analyst to the observed interaction, compares the returns and keeps the remaining alternatives visible. It might broaden the search, inspect instrumentation, design a discriminating experiment or synthesize. These are productive iterations, not failed repairs.

Ask for steering only at a material scope or resource decision or an agreed pause ([research coordination](../../squads/research-common.md)). When evidence supports adoption, state the claim, limits, candidate behavior and required review. A provisional conclusion never enters implementation as fact.

## On each leader invocation

1. **Read state**: original deliverables and depth, gate record, changed result, candidate identity, relevant IDs. Run `multica_collab.py preflight --issue <issue-id> [--no-git]` before dispatching. Keep a minimal index (`dispatch_comment_id`, `expected_returns`, `last_processed_comment_id`) and expand only blockers, contradictions, invalidated premises or ready joins. A missing PRD, architecture or roadmap is work to do, not permission to implement.
2. **Triage returns**: check every grouped trigger for stops, human corrections and the last required result; count each required worker once; check Advisor metadata ([grouped callbacks](../../skills/multica-collab/references/coordination.md#handle-grouped-callbacks)). With nothing to do, record `no_action` and exit.
3. **Re-evaluate** against the original request. If solving an obstacle leaves the user's outcome and required checks unchanged, leave it. When unsure, find a small observation that would change the next choice, and confirm an intervention took effect before reading its feedback.
4. **Delegate**: one owner per independently ready output, with criteria IDs, exact target, stop condition and one return route. Internal returns use the [four-part delta](../../agents/common.md#internal-handoffs). There is deliberately no character cap, because rewriting to a cap costs extra worker turns; user-facing deliverables are never compressed. Individually assigned children (`--to-id`) and direct runs get no squad instructions, so specialists stay squad-agnostic and the brief carries 2–4 bullets of context.
5. **Record and stop**: save the transition and assignment in the authoritative record ([metadata](../../skills/multica-collab/references/cli-primitives.md#issue-state), [iteration](../../skills/multica-collab/references/iteration.md#mandate-and-checkpoints)). Write a final ruling **once** on the parent; follow-up children carry only what [squads/common.md](../../squads/common.md#child-issues-and-sequencing) lists. On return, reconcile the actual run and candidate. If a dispatch outcome is ambiguous, inspect runs instead of retrying.

An active-run check is advisory, not a lock. A missing return is a blocker to investigate, not proof the worker finished or permission to launch a duplicate. Concurrent leader invocations must be checked in the workspace pilot.

### One observation, different decisions

Tracing shows that queueing dominates report latency. Query tuning reduced database time without improving the end-to-end result.

- If the request was to locate the delay, deliver the diagnosis and its limits.
- If faster reports were authorized and queue policy is in scope, stop query tuning and test a queue change under matched load.
- If changing that policy needs a separate owner, pause the change. Preserve the diagnosis and finish any independent work.
- If the new policy has yet to reach the measured workers, verify rollout and repeat the observation before drawing a conclusion.

This follows [ADR-1](../adr/0001-autonomous-work.md) and the upstream [re-entry policy](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f/squads/common.md#L138-L150). Use [scenario review](../adr/0002-model-evaluation.md) for these decisions.

## Pass the convention with the work

```text
@Software Engineer: fix FINDING-1 (`AC-2` plain-text title) on candidate `v1` in `src/titles.py:42`.
Preserve passing behavior. In [SUB-01], return the relevant diff from v1 and the closure check, or explain what prevented the repair. Lead or the workflow arranges independent verification.
```

The specialist can act without knowing the squad's vocabulary; Lead keeps the counter and routes the candidate to verification. An exploratory assignment instead carries a learning question, sources, resource boundary and checkpoint, with no ACs or repair counter. A sender that routes a task to a squad stops there; if a worker cannot open a source, include sanitized evidence. A callback proves neither acceptance nor a change in authority.

## Route the result

| Result | Leader action |
| --- | --- |
| Inquiry checkpoint | Reconcile learning and open branches; continue, reframe, synthesize or conclude. No repair count or `PASS`/`FAIL`. |
| Ordinary task done | Check the output is present and close. No review stage. |
| Design proposal | Route only required consequential design review. A design pass is not code or release evidence. |
| PM explanation | Return it to its audience; it is not a technical approval. |
| Reviewable candidate | Send it with criteria to the independent Test & Code Review Engineer. |
| `PASS` | Check it against each requested output and gate. For an authorized dev/integration branch, delegate [landing the exact commit](software-review-handoff.md#default-sequence-and-stop-boundary) once checks pass. A correction `PASS` never completes missing benchmarks, accepts an unknown performance target or authorizes `main`/`master`/production. |
| `FAIL` | Return only affected work with closure conditions; keep unrelated valid evidence. |
| `BLOCKED` | Do what the team can within authority. Pause only the affected action, name the missing input, owner and resume condition, and continue independent work. No polling; the wait is not a repair. |
| Two failed repairs on one problem | Report evidence and the smallest next decision. A materially different approach is allowed within scope; the same approach needs user steering. |
| Valid negative experiment | Deliver it if it answers the inquiry; otherwise try a useful alternative and report any unmet goal. |
| Unreliable measurement | Check what ran, when it took effect and whether it covers the user's path. Keep the experiment open. |
| Comment after a verdict | Review the change; reopen only dependent conclusions. |

A parallel join advances only when every required output is accepted; repair only failed branches. Missing future roadmap features are not failures of the current slice, and review-of-review is not an automatic stage.

Multi-slice delivery stays partial until the combined workflow is demonstrated against the original request, even if every child passed. Before marking the parent ready, fill a small table: requested output → result → evidence → complete/partial/blocked → next owner. A checkpoint on a partial result says so and does not close the request. The human never reconstructs the answer from dispatch comments.

Small software tasks follow the [software review guide](software-review-handoff.md). A new blocker found by a closure check is fixed in scope without an extension request unless an explicit limit is reached.

## One repair example

Illustrative labels, not measured results.

| Event | Stored state for `FINDING-1` | Next action |
| --- | --- | --- |
| Review of `v1` finds titles rendered as HTML, violating `AC-2` | Open; failed rounds = 0 | Software Engineer fixes title rendering. |
| Repair `v2` fails closure checks | Open; failed rounds = 1 | Software Engineer repairs; reviewer rechecks it and affected regressions. |
| Repair `v3` fails | Open; failed rounds = 2 | Lead reports evidence and the next decision; no identical third attempt. |
| A different method is chosen within scope | Both failures kept; rationale and new stop condition recorded | Dispatch only the changed work. A new name or worker is not a different method. |

Store it in the issue description and metadata, a `multica doc` or a linked repo file:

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

Use [stable IDs](terminology.md) where durable references help, and never send placeholders in a dispatched assignment.

## Visual summary of the required-review path

![Leader routes evidence and bounded repairs](leader-loop.svg)

The diagram shows a review that needs Lead to reconcile the result. In [direct mode](../adr/0005-direct-handoff.md), a sole reviewer can send a confirmed, in-scope repair straight to the author. Lead checks the resulting candidate and authority before proceeding. Discovery and ordinary one-owner tasks can follow different paths. [Editable diagram source](leader-loop.mmd).
