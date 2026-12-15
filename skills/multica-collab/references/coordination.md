# Multica coordination

## Activate work

Read the triggering assignment and the supplied `## Squad Roster`, `## Project Context` and `[Project workflow]` when present. Resolve names and routing links from the roster. The built-in `multica-platform` skill covers current squad, mention, project and issue contracts. Avoid rediscovering supplied agents or reading helper source.

Check the original deliverables, accepted scope, authority, current owner and explicit stop conditions. Use `preflight --issue <id>` before dispatch. Reuse equivalent active work. A shared `in_place` directory or the same agent on one issue can serialize execution. Worktrees isolate branches but still share host resources.

Read `issue.pinned_comments` as an optional index of the first three comment IDs and revisions in thread order. Absence means unavailable. For additional pins, inspect `multica issue get <id> --output json`. Open the relevant thread and verify current evidence. Pins can change and never stand in for verdicts. Pin an existing conclusion only when authorized and useful. Pinning creates no wakeup.

Resolve response language from the user first. Persist the active tag on the parent with `state-set --issue <parent> --output-language <tag>` and update on a user switch. Pass it with child briefs. `preflight.language` covers issue and parent metadata fallback.

## Follow the project workflow

Only the authorized owner of the current `[Project workflow]` step moves the issue. Observers, guest squads and workers reporting to Lead leave parent status unchanged. On `workflow_step_moved`, reread the assignment and step. Discard the stale transition.

Follow fixed `Routes` when supplied. With **By instructions**, apply the step's guidance to the evidence. For outcomes it omits, choose the best matching listed status. References are suggestions. A defect may call for repair and a ready candidate for independent review. Report missing prerequisites and use the applicable blocked or send-back route. If neither applies, leave the step open. Preserve human decisions and release boundaries.

Lead keeps the step open until the delegated work returns for verification. Change status once the outcome warrants it. Let the workflow assign the next owner. It can start an agent or squad, including you. A member receives the assignment without a run. With no handler, continue authorized work in this run.

For status and assignment writes, use `--output json`. Check the actual owner and `run_outcome` target. A saved status or `sync-dag` action alone cannot confirm a start.

- Reuse queued or coalesced work. Report blocked runs with the reason.
- For `deferred`, check `reason_code` and the request. Preserve backlog and `--no-start` holds. Verify what an `already_active` run covers.
- For missing or unexpected receipts, inspect ownership, dependencies and runs before acting.

## Dispatch once

1. Check the [workflow](#follow-the-project-workflow) and reuse equivalent active work. Without a native handoff, prefer the squad-owned parent for one hypothesis, independent probes or a build, review and landing sequence.
2. Group ready workers in one comment with exact roster links. Members receive the squad brief on squad-owned issues. For direct runs and individually assigned children, add only missing constraints and the return route.
3. Use `multica issue comment add <id> … --output json` and [check delivery](#check-comment-delivery) this turn.
4. Keep one [dispatch index](cli-primitives.md#issue-state) per issue. Retain the original `dispatch_comment_id` and count distinct required workers excluding Advisor in `expected_returns`. Reconcile replies before replacing the index. Update `last_processed_comment_id` and `last_verdict_comment_id` only after handling the evidence.
5. On a leader turn, record `multica squad activity <current-issue> action|no_action|failed --reason "..."` and stop after dispatch. If recording fails and you haven't commented this turn, post the outcome once.

Without a workflow, keep the parent `in_progress` until ready for `in_review`. Reserve `done` for the human or authorized integration.

### Check comment delivery

Leave finished reports alone. Reuse any workflow, assignment, squad callback, run or wakeup that covers the next action. Otherwise include that action and the agreed recipient's roster link in the original message.

Check the write response immediately. A comment ID confirms storage only. Neither the comment list nor `preflight` can recover the receipt.

| Signal | Action |
| --- | --- |
| Explicit mention | Match each intended `(target_type, target_id)` in `trigger_outcomes`, using the squad ID for squads. Leave `queued`, `coalesced`, `deferred` and `steered` alone and verify the eventual result. |
| Unintended recipient | Flag the misroute and resolve overlapping ownership before dispatching again. |
| `blocked` | Check the roster first, especially for `invocation_not_allowed`. For a genuine refusal, report the affected work and `reason_code` without repeating the mention or changing permissions. If all mentions were blocked, check for fallback to Lead. |
| `no_agent_route: true` on a delegated worker's new comment | No mention or squad rule triggered an agent. A thread reply alone may not wake the delegator. If action remains, check separate wakeups and the return route. |
| Missing or unfamiliar outcome, absent flag or replay | Delivery is uncertain. Implicit squad returns have no target entry. Check the thread, runs and wakeups before acting. A new run uses a different idempotency key. |

If no route covers a required action, escalate with the comment ID and decision needed through the agreed channel. Continue unrelated work. A missed trigger alone never warrants reposting.

Fix a confirmed bad link only if the handoff is still missing. Editing can cancel active runs and retrigger every recipient. Recheck the corrected target in `trigger_outcomes`.

- If anyone else received the comment, leave it intact. Add **one** reply in the same thread with only the corrected mention.
- If the sole recipient was missed, read the current body and revision with `issue comment list <id> --thread <comment-id> --full --output json`. Fix the link with `issue comment update <comment-id> --expected-revision <n> --content-file <file> --output json`. On conflict, reread and preserve concurrent edits.

## Handle grouped callbacks

Account for **every** grouped trigger, including retry comments from earlier threads. Use the runtime's `--since` timestamp when supplied. Fetch missing IDs via `multica issue comment list <id> --thread <comment-id> --tail 30 --compact --output json`, paging back as needed. Otherwise scan `--roots-only --summary --compact` first.

Return early with one `no_action` only when every trigger is a known non-blocking partial result, required work remains active and no current correction or Advisor note needs attention. Reconcile amended verdicts, changed premises and the latest human direction before counting replies. Stop the affected action and preserve unrelated work.

Otherwise run `preflight --issue <id> --triage`, optionally with `--dispatch-comment <id> --expected-returns <N>`. It reads `--full` across the issue, including folded threads and human updates outside the dispatch. It counts one direct final reply per required worker on the indexed dispatch. A later unmarked follow-up suspends that worker's return. Review the comment and request a corrected final verdict if needed.

After correcting a mention, check the linked thread, author and candidate against the original assignment. Triage can miss nested replies or corrected UUIDs. Use verified evidence even if triage suggests waiting. Exclude unintended recipients even at full count. Keep the required count intact and investigate only gaps.

Advance the processed cursor only after addressing **all** earlier inputs. A cursor never grants approval.

| Result | Action |
| --- | --- |
| `stop_loss_now` | Inspect the blocker. Stop or correct the affected action. A disproved hypothesis can still answer a question. An unmet mandatory check still blocks landing. |
| `reassess_now` | Inspect `review_comment_ids` and current advice (`advice_pending`). Determine what changed and which evidence still holds. Honor human stops. Ordinary advice needs a decision from Lead, never an extra approval. |
| `no_action_wait` | Check for failed or missing work before waiting. Reuse native recovery. |
| `already_processed` | Leave handled work closed unless a different trigger needs action. |
| `adjudicate_now` | The returns are ready to inspect. Check actual evidence against each requested output and required independent verdict. Synthesize once. Receipt counts cannot grant acceptance or authorize landing. |

## Return work

In `leader` mode, plain replies can wake Lead. Omit peer mentions because explicit agent or squad mentions can bypass Lead. Keep acknowledgments, plans and progress off the thread. Send blockers, material corrections and decision requests immediately. For asynchronous Advisor reviews use the [Advisor procedure](iteration.md#advisor).

Send one four-part result per assigned thread. Each required reviewer posts their own final verdict as soon as it is ready. Include decisive evidence and attach long details in the same comment. End a complete, unblocked return with `BLOCKER: none`.

For a comment-triggered run use `multica issue comment add <id> --parent <trigger-comment-id> --content-file ./reply.md --output json`. [Check delivery](#check-comment-delivery) for any required next action.

For an individually assigned child, follow its workflow or return at `in_review` with a parent wait. If blocked, report the missing prerequisite and use the agreed callback to Lead or the owning squad. Never leave an isolated `blocked` child with no route back. Keep the parent status with its owner.

Keep a single durable version in a shared repo, workspace document or issue. Cite the path or document ID and revision. Use `multica doc get <id> --output content` for exact Markdown and `doc edit` or `issue edit-description` for a targeted replacement. Re-read on conflicts. Use `canonical_doc_id` for the shared document. Private documents and local worktree paths may be inaccessible to another worker.

Use `--attachment <path>` on issue comments for focused files. In direct Chat use `multica attachment upload <path> [--task <id>]`. `--content-file` supplies comment text. Use `--allow-external-file` only for a vetted path outside the task directory. Inline essential information when the recipient lacks access.

## Team memory

Use `team-memory` to judge relevance and shareability. In managed runs invoke `"$MULTICA_CLI_PATH"` for the commands below.

- **Project history.** Search with `multica issue search "<term>" --project <project-id> --include-closed --output json`. Without a verified project ID, stay within the current task and its authorized references. Check promising hits against the issue and relevant replies, including later corrections (`multica issue comment list <id> --full --output json`).
- **Shared experience.** Use the document ID designated by the owner in Workspace Context. Read it with `multica doc get <doc-id> --output json`. Verify the workspace, ID and `visibility=workspace` before use. Filter large results locally for relevant sections. A title match alone cannot designate a write target.

Document history can expose the writing task's ID even when the issue is private. If that association is restricted, keep the lesson in the project even if the text could be anonymized.

When Lead chooses to save a shareable lesson, read the current document first. Reuse the matching entry. For a targeted correction, use `multica doc edit <doc-id> --old-file <unique-passage> --new-file <replacement>`. For an addition, preserve the current body and use `multica doc update <doc-id> --base-revision <revision> --content-file <updated-doc>`. Read back the result. On conflict or uncertain delivery, reread and reconcile before retrying. An equivalent entry needs no write.

If the library is absent, inaccessible or outside the grant, keep useful evidence in the normal project deliverable. Leave the task's `canonical_doc_id` intact. Memory alone calls for no new document, comment, wakeup or change to the task's outcome.

## Children and waits

Use staged children for independently verifiable outcomes or approved work packages. Preview `sync-dag --parent <id> --spec <file>` and inspect every owner, edge and status before adding `--apply`.

```json
{"packages":[
  {"key":"contract","title":"Define contract","stage":1,"status":"todo","assignee":"Systems Engineer"},
  {"key":"delivery","title":"Deliver slice","stage":2,"status":"backlog","blocked_by":["contract"],"assignee":"Software Engineer"}
]}
```

Keys must be unique, stages positive and dependencies acyclic. Unknown fields fail before writes. Existing states beyond `backlog` and `todo` are retained. Create gated children with `--status backlog`. Use `--no-start` on assignment or update. Creation has no such flag. Only pre-authorized `todo` stages may start automatically.

Inspect `multica issue wakeup list <id> --output json` and reuse system stage and dependency rules. `create` adds a rule. `update <id> <wakeup-id>` replaces and re-enables that one rule. Use one condition per rule. Set a deadline and check creation succeeded.

- Open child stopping for review — `multica issue wakeup create <parent> --until-issue <child> --until-issue-state in_review --expires-in <duration> --on-timeout wake`. Closed-child waits count both `done` and `cancelled` through the selected stage.
- Linked GitHub PR — inspect `multica issue pull-requests <id>` first. `--until-pr checks` waits for a newly finished check on any linked PR. Recheck the intended PR, exact candidate and all required results. Use `--until-pr merged` or `--until-pr conflicts` for those events.
- Human decision — reuse the ordinary reply route. If another signal is needed, use `--event comment.created` or `--event comment.created,issue.status_changed` with `--filter-actor-type member --filter-actor-id <user-id>` for a designated user. `--parent <comment-id>` keeps the response in the thread. Verify authority separately.
- Mid-run correction — target a different eligible run with `--steer <run-id>` after checking `can_supplement` in `issue runs <id> --active --output json`. Check actual delivery before assuming it took effect. On 0.14.3+ attachments are supported.
- Scheduled checks — inside `every` or `cron` runs with nothing to report, finish with `multica issue wakeup checkin <id> <wakeup-id> --note "No change"`. Prefer a condition when an observable event can wake the owner.
