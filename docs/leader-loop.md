# How the squad leader coordinates discovery and delivery

On each invocation the leader reads the requested outputs, current evidence, authority and gates. It uses the [Lead planning rules](../agents/lead.md#plan-from-outcomes-then-dispatch-the-ready-work) to dispatch each ready outcome once, not just one owner per turn. It records its evaluation and exits. On a return it revisits only affected dependencies; it neither polls workers nor repeats their implementation or independent review.

This applies to coordinated work under a selected squad. The generic Lead prompt supplies coordination competence; the selected squad supplies the actual loop. Open research, engineering design, analytics to engineering, software delivery, RSI iteration, and mixed research/engineering share the dispatch mechanics but have different transitions and stopping points. A direct specialist request has no mandatory Lead stage. Product Manager can provide an explanation on demand; membership does not require that extra handoff.

Multica supplies the squad execution protocol. The checks below are the starter's decision policy. They are not a new scheduler, database, or mechanically enforced retry counter. See the [Multica setup](../integrations/multica/README.md) for runtime configuration and callback details.

The installed squad's actual handoff mode, not the preset name, determines how a result routes. Check it before relying on a callback. In `direct` mode a member's peer mention can bypass Lead; for a decision reserved to Lead, request a plain return to its delegation thread rather than a peer handoff. [Multica collaboration modes](https://multica.ai/docs/squads#collaboration-mode).

Squads in this kit pin `--handoff-mode leader` (set via `squad update` by `install_multica.py` on creation and refresh so accidental `direct` peer handoffs do not bypass Lead coordination). For a squad-owned issue, the documented sequence is: the leader dispatches using the roster's exact mention, records an evaluation (`multica squad activity <issue-id> action|no_action|failed --reason "..."`), and ends its run; the worker posts its result as a plain comment without another routing mention—passing `--parent <trigger-comment-id>` on `multica issue comment add <issue-id>` when replying in a comment-triggered run (omitting `--parent` to post a top-level comment is rejected in `Multica 0.13.0+`)—and that return wakes the leader. To supplement an in-progress run instead of queueing a follow-up turn, use `multica issue comment add <issue-id> --steer <run-id>` (or `--steer-active`) only when `multica issue runs <issue-id> --active --output json` shows `can_supplement: true` (steering cannot carry `--attachment` and caps at 3 messages per agent per run, 10 total). Keep the parent `in_progress` while work remains, then `in_review` when the overall outcome is ready. `done` belongs to the human or existing integration. A leader invited by a squad mention onto another assignee's issue does not take over its status. Validate these behaviors in your configured runtime using the behavioral acceptance cases. [Multica squad execution](https://multica.ai/docs/squads).

For staged sub-issues, DAG blockers, child watchdogs, and Key-Node waits in `Multica 0.13.0+`, pass `--parent <issue-id> --stage <N>` (`>= 1`) on `multica issue create`/`update` for ordered stage barriers and `--blocked-by <id>` (`--remove-blocked-by`) for cross-slice DAG waits (`multica issue children <issue-id> --output json`). Keep unapproved or gate-dependent sub-issues in `--status backlog` (`issue assign`/`update --no-start`) so they hold for Lead/human review, and set `--status todo` only on stages approved to auto-advance when earlier stages close—stage completion sequences execution, never proving independent reviewer `PASS`. Register wakeups with `multica issue wakeup create <issue-id> ...` (inspect existing rules with `multica issue wakeup list <issue-id>` first; `wakeup create` replaces an issue's complete wakeup configuration, so combine multiple events on one issue with comma-separated `--event`, e.g. `--event comment.created,issue.status_changed --filter-actor-type member --filter-actor-id <USER_ID>`). `--until-children-done [--stage <N>]` fires only when sub-issues close (`done`); when waiting on an unclosed child that stops at `in_review`, use `--until-issue <child-id> --until-issue-state in_review` (and `--event task.failed` on active children where needed). Register periodic checks with `multica issue wakeup create <issue-id> --kind every --every <dur>` (or `--kind cron --cron "..."`); inside a scheduled `every`/`cron` turn that finds nothing needing a reply, run `multica issue wakeup checkin <issue-id> <wakeup-id> [--note "..."]` to record a timeline note and exit without posting a comment. Scheduled or webhook `autopilot` triggers run bounded Mandate checks (`auto <= 2`, `no_gain < 2`) and never count as human Key-Node, scope, or release approval. A child that is closed or cancelled still requires outcome assessment before the next gate advances, and a run finishing is not the same as its issue being accepted. [Issue wakeups](https://multica.ai/docs/issue-wakeups), [assignment behavior](https://multica.ai/docs/assigning-issues).

## Decide whether a loop is needed

For a simple explanation, lookup, or minor edit, one specialist performs suitable self-checks and returns the answer. Discovery can need repeated investigation, design, and synthesis without requiring a technical PASS/FAIL gate at each return. A coordinated verification loop is needed for substantive changes, consequential scientific claims, and release readiness. A research loop may end in a supported, unsupported, or inconclusive conclusion; it does not keep running until an idea succeeds.

Within one implementation assignment, the Software Engineer can run normal edit/test iterations. The two-round counter concerns unsuccessful **repair followed by verification of an already identified problem**. It does not count every command or test run during initial implementation. All work remains within the task budget.

## Coordinate open inquiry

Begin with a provisional frame: what the user is exploring, available evidence, meaningful uncertainties, and a resource envelope for substantial work. A learning checkpoint asks what changed and which direction is now useful. It does not require the final question, acceptance criteria, or product plan to be known.

For example, the Scout finds conflicting explanations for a performance pattern. The Lead can assign a Paper Reviewer to inspect the mechanism and an Analyst to explore the observed interaction. On return, it compares the evidence and keeps remaining alternatives visible. It might broaden the literature search, inspect instrumentation, design a discriminating experiment, or synthesize what is known. These are productive research iterations, not failed repairs.

Proceed within the user's authorized inquiry. Ask for steering only when a material scope/resource decision or an agreed pause boundary needs the user. When the evidence supports adoption, make the transition explicit: state the claim, limits, candidate engineering behavior, and independent review needed. Do not carry a provisional exploratory conclusion into implementation as an established fact.

## On each leader invocation

1. Read the original requested deliverables and output depth, current phase/gate record, changed result, candidate identity, and relevant AC/BR/OP/FINDING entries. Before dispatching or re-activating work, run `skills/multica-collab/scripts/multica_collab.py preflight --issue <issue-id> [--no-git] [--triage]` (or inspect `issue children`, `runs --siblings`, `usage` treating totals as `>=` lower bounds when `unreported_task_count > 0`, and `metadata list`). Keep a minimal working index (`dispatch_comment_id`, `expected_returns`, `last_processed_comment_id`, `last_verdict_comment_id`) and expand only blockers, contradictions, invalidated premises, or ready joins. For substantial engineering, check PRD, architecture and MVP-roadmap readiness; missing inputs are work to complete, not permission to jump to implementation.
2. If work is already active, this result has already been handled (`already_processed`), or required returns are incomplete (`1/2`) and the new return carries `BLOCKER: none` (no stop-loss counterevidence), do not read extra issues, edit parent/child, start another run, or post a comment—fast-exit by recording the runtime-required `no_action` evaluation. If a return carries `BLOCKER:` (disproved premise or unsafe branch), act on affected branches immediately without waiting. If all required returns are already present on inspection, synthesize in one pass.
3. Check whether the next action is within scope, authority, and remaining budget. Resolve only the missing consequential decision.
4. Select one next owner for each independently ready output. Use terse 2–4 line delta delegation (criteria IDs, exact target/candidate path or shared `multica doc` ID, budget/stop condition, and one return route) rather than restating full issue context. For intermediate worker-to-Lead returns (never compressing user-facing deliverables like full paper reviews), expect one concise 4-part delta in a single pass—claim, exact source locators/key fields, coverage gap vs explicit counterevidence, and `BLOCKER: none|<reason>`—without imposing a hard character cap that triggers extra worker counting/rewriting turns. On **squad-assigned issues**, Multica `0.13.0+` injects a Squad Member Brief (`multica squad briefs <squad-id>`) including squad instructions into activated members, whereas **individually assigned child issues** (`--to-id <agent-id>`) and direct specialist runs do not receive squad instructions—so keeping specialists squad-agnostic and passing concise 2–4 bullet context remains essential. Require a substantive chat-ready result citing inline workspace code paths (never clickable `file://` links) with fenced `mermaid`/`html` visuals or uploaded files (`multica issue comment add <issue-id> --attachment <path>` / `--content-file <path>` on Issues, `multica attachment upload <path> [--task <id>]` in direct Chat, adding `--allow-external-file` whenever `--attachment`, `--content-file`, or `--description-file` reads outside the task's `CWD`). Parallelize only when ownership and integration are clear.
5. Save the intended transition and active assignment in the authoritative record: persist scalar coordination/RSI keys (`phase`, `candidate_sha`, `repair_cycles_used`, `canonical_doc_id`, `dispatch_comment_id`, `expected_returns`, `last_processed_comment_id`, `last_verdict_comment_id`, `cycle`, `autonomy_mode`, `consecutive_autonomy_cycles`, `consecutive_no_gain`, `landed_sha`) via `multica issue metadata set` with explicit `--type string|number|bool` (`multica_collab.py state-set`), update human-readable state tables via surgical `multica issue edit-description <issue-id> --old --new`, and keep shared living PRDs/briefs/mandates in repo-tracked files or `multica doc` (`doc get <doc-id> --output content` + surgical `doc edit <doc-id> --old/--new`) so isolated per-run worktrees never strand unversioned state. When publishing a final ruling, write it **once** in the parent (tables hold status/locators; prose covers only conflict rationale and next steps) and keep any follow-up child focused on unresolved scope/locators, next discriminating check, acceptance pointing back to the parent, and incompressible execution boundaries (cutoff/time point, admissible-evidence redlines, read-only vs writeback authority, and permission to remain unresolved). Dispatch through one supported route, record the runtime's required evaluation, and stop. On return, reconcile the actual run/candidate before advancing. If dispatch outcome is ambiguous, inspect runs rather than retrying blindly.

An active-run check is advisory, not a lock. A missing return is a blocker to investigate; it is not proof that a worker finished or permission to launch a duplicate. Concurrent leader invocations and durable state must be checked in the workspace pilot.

## Pass the convention with the work

For a repair, the Lead could send this assignment, replacing the bracketed references with accessible evidence:

```text
@Software Engineer: fix FINDING-1 (`AC-2` plain-text title) on candidate `v1` in `src/titles.py:42`.
Repair attempt 1/2: preserve existing passing behavior, return updated checks/limits in child [SUB-01], then route to `@Test & Code Review Engineer` (no self-PASS).
```

The specialist can act from that assignment without knowing the squad's entire vocabulary or pipeline. The Lead keeps the counter and routes the returned candidate to verification. An exploratory assignment instead carries a learning question, sources, resource boundary, and useful checkpoint; it need not include ACs, findings, or a repair counter.

## Mode, child issues and return placement

An ambiguous general task gets one concrete choice between roadmap planning and a quick MVP test; explicit choices are followed directly. New substantial planning first returns a concrete scope/approach proposal for human approval, then a numbered roadmap for approval before backlog creation. Explicit early-draft requests permit proposed parked children only. A quick MVP test uses a compact brief and returns its bounded demonstration before further implementation. The [working rules](workflow.md#required-engineering-phases) define the routes and human checkpoints.

Large work uses one child per independently verifiable outcome, with stable MVP/SUB titles, explicit dependencies/parallel siblings (`--parent <id> --stage <N>` ordered barriers and `--blocked-by <id>` cross-slice blockers, synced deterministically with `multica_collab.py sync-dag` when useful), owner/write targets, acceptance/reviewer and budget. Keep implementation and review detail in the child; the parent stores the child index and human approval record and receives milestones, material blockers and decisions. Park unapproved or checkpoint-gated children in `backlog` (`issue create --status backlog`, `issue assign`/`update --no-start`), using `todo` only on stages already authorized to auto-advance. Before activation, check dependency acceptance and the actual human authorization for the named milestone. A technical PASS, stage auto-advance, or callback cannot satisfy a missing human checkpoint; preserve the wait without dispatching. Before continuing a partial return, check consumed and remaining work budget (`multica issue usage <id> --output json`) as well as the defect-repair count. A new callback does not grant a new allocation.

## Route the result

| Result | Leader action |
| --- | --- |
| Inquiry or analysis checkpoint | Reconcile what was learned, contradictions, and open branches. Continue, broaden, reframe, synthesize, or conclude within the objective and resource envelope. No artificial repair count or mandatory PASS/FAIL. |
| Author completed an ordinary task | Check the requested output is present and close through the applicable runtime path. No mandatory review stage. |
| Systems Engineer supplied a design proposal | Assess the implementation-readiness boundary and route only required consequential design review. A design pass does not establish that code exists or release evidence is complete. |
| Product Manager supplied a requested explanation | Return the source-grounded explanation to its audience. Do not turn the explanation into a second technical approval or dispatch chain. |
| Author supplied a reviewable candidate | Send that candidate and relevant criteria to the independent Test & Code Review Engineer. The author does not approve its own work. |
| Reviewer PASS | Record the exact review scope and candidate, then reconcile every required output and gate. Advance only the transition that evidence supports: on explicitly authorized dev/integration branches, authorize Software Engineer to land directly via Git (`git fetch origin <target_branch>`, clean merge/verify, `git push origin HEAD:<target_branch>` + `git ls-remote` readback without switching `HEAD` off the daemon's task branch or running `git stash` in `execution_mode = "worktree"`, plus rollback recorded; MR only on branch protection or explicit request). A correction PASS cannot complete missing benchmarking, accept an unknown performance target, or authorize `main`/`master`/production deployment. |
| Reviewer FAIL | Keep consolidated blocking FINDINGs. Return only affected work to its owner with closure conditions; preserve unrelated valid evidence. |
| Reviewer BLOCKED | Record the missing input, access, environment, or qualified judgment, its owner, and resumption condition. Resume when that condition changes. Do not spend repair attempts on absent infrastructure or repeatedly poll. |
| Two unsuccessful repair rounds on the same problem | Report evidence, blocker, and the smallest next decision. Stop the same approach. A materially different approach is possible within existing scope and remaining budget; repeating the same approach requires user steering. |
| Valid negative or inconclusive experiment | Finish the question or propose the next scoped decision. This is not a verification failure merely because the hypothesis was unsuccessful. |

For multiple parallel outputs, the join advances only when every required output is accepted for the intended transition. Repair only failed branches. Missing future roadmap features are not failures of the current slice. Review-of-review and optional polish are not automatic stages.

Before marking the parent ready, use a small completion table: requested output → current local artifact/inline result → actual evidence → complete/partial/blocked → next owner. Preserve explicitly descoped work with its decision. A review checkpoint on a partial result is possible, but must say partial and must not close the broader request. Finish substantial research with an integrated discussion/study summary and substantial design with an understandable design document; do not ask the human to reconstruct the answer from dispatch comments.

## Small software tasks: batch findings and stop the whole loop

Use the [software review and handoff guide](software-review-handoff.md) for a small task's default: author implementation and self-checks, one complete scoped review, one consolidated repair batch if needed, then closure checks and affected regressions. Lead still follows the configured dispatch/callback protocol, but does not repeat each worker's full report or add review-of-review. Update one current record in the development issue.

Count the batch plus closure review as one repair cycle, independently of unsuccessful repairs of the same defect. Lead checks the total allowance before routing a FAIL; the table's same-problem alternative-approach option does not override that allowance. At the default boundary, unresolved or newly discovered blockers return as one concrete human decision; do not dispatch another cycle without an authorized extension. A larger task may have an explicit different allowance established before dispatch. Budget expiry never turns a defect into PASS. A prerequisite that prevents completing review requires named unchecked areas and a resumption condition.

## One repair example

The labels and evidence below are illustrative, not measured results.

| Event | Stored state for `FINDING-1` | Next action |
| --- | --- | --- |
| Initial review of `v1` finds article titles interpreted as HTML instead of plain text, violating `AC-2` | Open; failed repair rounds = 0; exact result and affected criterion linked | Software Engineer corrects title rendering. |
| Repair candidate `v2` still fails closure checks | Open; failed repair rounds = 1 | Software Engineer receives the remaining finding; Test & Code Review Engineer later checks the repair and affected regressions. |
| Repair candidate `v3` still fails those checks | Open; failed repair rounds = 2 | Lead reports the evidence and next decision; no identical third attempt. |
| A different method is selected within scope and budget | Keep both failures; record the alternative's rationale and its own bounded stop condition | Dispatch only the changed work. A new name or worker alone is not a different method. |

After an alternative is chosen, do not silently zero the problem's total history. Budget and explicit approach boundaries still apply. Repeated alternatives cannot create an unlimited loop.

Store this in one issue description/metadata record (`multica issue metadata` + surgical `multica issue edit-description`), shared workspace `multica doc`, or a linked repo-tracked task file. It need not be another document:

```text
Outcome/mode: verify article-preview text rendering
Review scope: content correctness; not deployment readiness
Candidate: v3 [code/config/check evidence links]
Criteria: [artifact]#AC-2; requirement [artifact]#FR-1
Problem: FINDING-1; blocking; title markup rendered as active HTML
Owner/active run: Software Engineer / none
History: v2 FAIL, v3 FAIL; two unsuccessful repair rounds
Budget: actual remaining authorized time/compute
Next: report blocker; alternative needs rationale and a bounded stop
```

For engineering records that need durable cross-handoff references, use the applicable [stable IDs](terminology.md). Open research can keep its own natural structure. Store actual identifiers and links in the project when IDs are used; never send placeholders in a dispatched assignment.

## Visual summary of the required-review path

![Leader routes evidence and bounded repairs](leader-loop.svg)

The picture covers a candidate requiring independent review; it does not describe discovery or impose a linear research pipeline. It also omits ordinary one-owner tasks, which can finish without independent review. The repair branch returns to affected verification; every return goes through the leader's state and budget checks. Each arrow between owners is a handoff/return event, not a continuously running leader. [Editable diagram source](leader-loop.mmd).
