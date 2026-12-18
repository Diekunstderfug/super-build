# Multica coordination

## Activate work

Read the triggering assignment and the supplied `## Squad Roster`, `## Project Context` and `[Project workflow]` when present. Resolve names and routing links from the roster. The built-in `multica-platform` skill covers current squad, mention, project and issue contracts. Avoid rediscovering supplied agents or reading helper source.

Check the original deliverables, accepted scope, authority, current owner and explicit stop conditions. Use `preflight --issue <id>` before dispatch. Reuse equivalent active work. A shared `in_place` directory or the same agent on one issue can serialize execution. Worktrees isolate branches but still share host resources.

Read `issue.pinned_comments` as an optional index of the first three comment IDs and revisions in thread order. Absence means unavailable. For additional pins, inspect `multica issue get <id> --output json`. Open the relevant thread and verify current evidence. Pins can change and never stand in for verdicts. Pin an existing conclusion only when authorized and useful. Pinning creates no wakeup.

Resolve response language from the user first. Persist the active tag on the parent with `state-set --issue <parent> --set output_language=<tag>` when helpful and pass it with child briefs.

## Follow the project workflow

Only the authorized owner of the current `[Project workflow]` step moves the issue. Observers, guest squads and workers reporting to Lead leave parent status unchanged. On `workflow_step_moved`, reread the assignment and step. Discard the stale transition.

Follow fixed `Routes` when supplied. With **By instructions**, apply the step's guidance to the evidence. For outcomes it omits, choose the best matching listed status. References are suggestions. A defect may call for repair and a ready candidate for independent review. Report missing prerequisites and use the applicable blocked or send-back route. If neither applies, leave the step open. Preserve human decisions and release boundaries.

Lead keeps the step open until the delegated work returns for verification. Change status once the outcome warrants it. Let the workflow assign the next owner. It can start an agent or squad, including you. A member receives the assignment without a run. With no handler, continue authorized work in this run.

For status and assignment writes, use `--output json`. Check the actual owner and `run_outcome` target. A saved status alone cannot confirm a start.

- Reuse queued or coalesced work. Report blocked runs with the reason.
- For `deferred`, check `reason_code` and the request. Respect parked statuses and deliberate start suppression. Verify what an `already_active` run covers.
- For missing or unexpected receipts, inspect ownership, dependencies and runs before acting.

## Dispatch once

1. Check the [workflow](#follow-the-project-workflow) and reuse equivalent active work. Without a native handoff, prefer the squad-owned parent for one hypothesis, independent probes or a build, review and landing sequence.
2. Lead groups the first ready steps of independent assignments in one comment with exact roster links. Members follow the [return and handoff rules](#return-work) in the squad's own issue. For direct runs and individually assigned children, add only missing constraints and the return route.
3. Use `multica issue comment add <id> … --output json` and [check delivery](#check-comment-delivery) this turn.
4. Lead owns the [dispatch index](cli-primitives.md#issue-state) for this issue (`dispatch_comment_id`, `expected_returns`, `last_processed_comment_id`). Preserve the original dispatch through direct handoffs. Count distinct required workers excluding Advisor. Trace nested replies and changed owners before replacing the index. Advance the cursor only after processing the evidence.
5. On a leader turn, record `multica squad activity <current-issue> action|no_action|failed --reason "..."` and stop after dispatch. If recording fails and you haven't commented this turn, post the outcome once.

Without a workflow, keep the parent `in_progress` until ready for `in_review`. Reserve `done` for the human or authorized integration.

### Check comment delivery

Leave finished reports alone. Reuse any workflow, assignment, squad callback, run or wakeup that covers the next action. Otherwise include that action and the agreed recipient's roster link in the original message.

Check the write response immediately. A comment ID confirms storage only. Neither the comment list nor `preflight` can recover the receipt.

| Signal | Action |
| --- | --- |
| Explicit mention | Match each intended `(target_type, target_id)` in `trigger_outcomes`, using the squad ID for squads. Leave `queued`, `coalesced`, `deferred` and `steered` alone and verify the eventual result. |
| Unintended recipient | Flag the misroute and resolve overlapping ownership before dispatching again. |
| `blocked` with `handed_to_leader` | A handoff limit redirected the request. Check the Lead route and runs. Leave the comment intact. |
| `blocked` | Check the roster first, especially for `invocation_not_allowed`. For a genuine refusal, report the affected work and `reason_code` without repeating the mention or changing permissions. If all mentions were blocked, check for fallback to Lead. |
| `no_agent_route: true` on a delegated worker's new comment | No mention or squad rule triggered an agent. A thread reply alone may not wake the delegator. If action remains, check separate wakeups and the return route. |
| Missing or unfamiliar outcome, absent flag or replay | Delivery is uncertain. Implicit squad returns have no target entry. Check the thread, runs and wakeups before acting. A new run uses a different idempotency key. |

If no route covers a required action, escalate with the comment ID and decision needed through the agreed channel. Continue unrelated work. A missed trigger alone never warrants reposting.

Fix a confirmed bad link only if the handoff is still missing. Editing can cancel active runs and retrigger every recipient. Recheck the corrected target in `trigger_outcomes`.

- If anyone else received the comment, leave it intact. Add **one** reply in the same thread with only the corrected mention.
- Only edit a sole missed target after ruling out implicit delivery, including fallback to Lead. Read the current body and revision with `issue comment list <id> --thread <comment-id> --full --output json`. Fix the link with `issue comment update <comment-id> --expected-revision <n> --content-file <file> --output json`. On conflict, reread and preserve concurrent edits.

## Handle grouped callbacks

Account for **every** grouped trigger, including retry comments from earlier threads. Use the runtime's `--since` timestamp when supplied. Fetch missing threads via `multica issue comment list <id> --thread <comment-id> --tail 30 --compact --output json`, paging back as needed. Otherwise scan `--roots-only --summary --compact` first and check active runs via `multica issue runs <id> --active --output json`.

Return early with one `no_action` only when every trigger is a known non-blocking partial result, required work remains active, and no human correction, blocker, or Advisor note needs attention. Reconcile amended verdicts, changed premises, and the latest human direction before counting replies. Stop the affected action and preserve unrelated work.

Use `preflight --issue <id> [--no-git]` for current metadata (including `advisor_severity`), open children, and sibling overlap. Advance `last_processed_comment_id` only after addressing **all** earlier inputs. A cursor or reply count never grants acceptance or authorizes landing—verify actual evidence and required independent verdicts before synthesizing once.

## Return work

Follow the current member brief. On the squad's own issue in `direct` mode, use one result reply for both evidence and routing.

- For one clear authorized next step, check the workflow, thread and active runs. If nobody has taken it, include exactly one teammate's roster link, the next action, evidence location and limits. Check the receipt and stop. Leave the dispatch index with Lead.
- A reviewer can return confirmed in-scope defects directly to the author for repair when no other verdict or decision is pending. Preserve the finding, attempt count and closure check. Authors return candidates without requesting their own review. Lead or the workflow arranges independent verification.
- For a blocker, uncertain ownership, parallel results needing reconciliation, a reserved decision or completion, reply without mentions so Lead can act. In `leader` mode, return to Lead the same way. A human-only mention in `direct` mode can leave the team waiting for that person. Reserve it for an agreed human handoff.

Keep acknowledgments, plans and progress off the thread. Send blockers, material corrections and decision requests immediately. For asynchronous Advisor reviews use the [Advisor procedure](iteration.md#advisor).

Send one four-part result per assigned thread. Each required reviewer posts their own final verdict as soon as it is ready. Include decisive evidence and attach long details in the same comment. End a complete, unblocked return with `BLOCKER: none`.

For a comment-triggered run use `multica issue comment add <id> --parent <trigger-comment-id> --content-file ./reply.md --output json`. [Check delivery](#check-comment-delivery) for any required next action.

For an individually assigned child, follow its workflow or return at `in_review` with a parent wait. If blocked, report the missing prerequisite and use the agreed callback to Lead or the owning squad. Never leave an isolated `blocked` child with no route back. Keep the parent status with its owner.

Keep a single durable version in a shared repo, workspace document or issue. Cite the path or document ID and revision. Use `multica doc get <id> --output content` for exact Markdown and `doc edit` or `issue edit-description` for a targeted replacement. Re-read on conflicts. Use `canonical_doc_id` for the shared document. Private documents and local worktree paths may be inaccessible to another worker.

Use `--attachment <path>` on issue comments for focused files. In direct Chat use `multica attachment upload <path> [--task <id>]`. `--content-file` supplies comment text. Use `--allow-external-file` only for a vetted path outside the task directory. Inline essential information when the recipient lacks access.

## Team memory

Use `team-memory` to judge relevance and shareability. In managed runs invoke `"$MULTICA_CLI_PATH"` for the commands below.

- **Project log.** Follow the owner's log reference and editing scope in the active Project Description (Project Context). Confirm the project ID, workspace and current visibility with `multica project get <project-id> --output json`. Lead may maintain the log within the grant. A directly assigned specialist also needs explicit permission for that scope. For a private project use only a designated issue in that project.
- **Project history.** Search with `multica issue search "<term>" --project <project-id> --include-closed --output json`. Without a verified project ID, stay within the current task and its authorized references. Check promising hits against the issue and relevant replies, including later corrections (`multica issue comment list <id> --full --output json`).
- **Shared experience.** Use the library ID and sharing scope designated by the owner in Workspace Context. Only Lead updates this library. A title match or a link inside a past record cannot designate a write target.

**Document targets.** Open the designated log or library with `multica doc get <doc-id> --output json`. Verify the workspace, ID and `visibility=workspace`. A linked document remains visible across the workspace. History can expose the writing task's ID even when the issue is private. If the content or association is restricted, keep it in the original issue. Filter large results locally.

For discovery, `multica doc search "<terms>" --scope workspace --output json` matches words anywhere in a document. Open the authorized result and filter locally by heading path and entry text. Include parent headings, stop at the next peer or higher heading, and verify the terms belong together before relying on a hit.

Read the current document before writing. Reuse a matching entry. For a targeted correction use `multica doc edit <doc-id> --old-file <unique-passage> --new-file <replacement> --message "<reason>"`. For an addition preserve the current body and use `multica doc update <doc-id> --base-revision <revision> --content-file <updated-doc> --message "<reason>"`. Keep the history message safe for the same audience. Read back the result. On conflict or uncertain delivery, reread and reconcile before retrying. An equivalent entry needs no write.

**Issue targets.** Verify the designated issue's workspace and project with `multica issue get <id> --output json`. Read its full comments before adding a distinct entry. Prefer the normal return on the current issue. For a separate authorized log issue, use `multica issue comment add <id> --content-file <entry>` with `/note` as the first word and no mentions. This skips normal agent routing. Event subscriptions can still fire. Respect reply rules. Read back the entry in the designated issue. If delivery is uncertain, reread the full comments and retry only if the entry is absent.

If a destination is absent, inaccessible or outside the grant, keep evidence in the normal deliverable. Leave `canonical_doc_id` intact. Avoid extra dispatches or wakeups for memory. Continue unrelated work and distinguish an unconfirmed save from a successful one.

## Children and waits

Keep one delivery, its review and repairs on one issue. Split authorized, independently verifiable outputs and explain why they are independent. Use `--parent <id> --stage <N>` for ordered waves, `--blocked-by <id>` for a specific dependency. Keep dependencies acyclic. A cancellation can release work without a passing verdict. An open `in_review` child keeps the stage open.

Check the brief's parked statuses and the project workflow. New 0.17 workspaces auto-start assigned `backlog` work by default. For gated children use a confirmed parked status or keep them unassigned in a step with no automatic handoff. If neither is possible, keep the proposal on the parent. On 0.17 `issue create --no-start` suppresses just that write. Later unblocks can still start assigned work. Read back ownership, status, receipts and active runs. On approval promote the parked child or assign the unassigned child once.

Inspect `multica issue wakeup list <id> --output json` and reuse system stage and dependency rules. `create` adds a rule. `update <id> <wakeup-id>` replaces and re-enables that one rule. Use one condition per rule. Set a deadline and check creation succeeded.

- Open child stopping for review — `multica issue wakeup create <parent> --until-issue <child> --until-issue-state in_review --expires-in <duration> --on-timeout wake`. Closed-child waits count both `done` and `cancelled` through the selected stage.
- Linked GitHub PR — inspect `multica issue pull-requests <id>` first. `--until-pr checks` waits for a newly finished check on any linked PR. Recheck the intended PR, exact candidate and all required results. Use `--until-pr merged` or `--until-pr conflicts` for those events.
- Human decision — when the brief offers `issue question ask`, use it for a material decision only the person can make. Use the same `--parent` as the reply. A successful question is the reply. Leave status unchanged and end the turn without another comment, wait or poll. Only a submitted answer resumes the question. Verify the respondent's authority and scope. For ordinary decision messages, reuse the reply route. If a separate wakeup is needed, bound it and use `--event comment.created --filter-actor-type member --filter-actor-id <user-id>` for the designated user.
- Mid-run correction — target a different eligible run with `--steer <run-id>` after checking `can_supplement` in `issue runs <id> --active --output json`. Check actual delivery before assuming it took effect. On 0.14.3+ attachments are supported.
- Scheduled checks — inside `every` or `cron` runs with nothing to report, finish with `multica issue wakeup checkin <id> <wakeup-id> --note "No change"`. Prefer a condition when an observable event can wake the owner.
