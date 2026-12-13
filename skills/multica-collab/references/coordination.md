# Multica coordination

## Activate work

Read the triggering assignment and the supplied `## Squad Roster`, `## Project Context` and `[Project workflow]` when present. Resolve names and routing links from the roster. The built-in `multica-platform` skill covers current squad, mention, project and issue contracts. Avoid rediscovering supplied agents or reading helper source.

Check the original deliverables, accepted scope, authority, current owner and explicit stop conditions. Use `preflight --issue <id>` before dispatch. Reuse equivalent active work. A shared `in_place` directory or the same agent on one issue can serialize execution. Worktrees isolate branches but still share host resources.

Read `issue.pinned_comments` as an optional index of the first three comment IDs and revisions in thread order. Absence means unavailable. For additional pins, inspect `multica issue get <id> --output json`. Open the relevant thread and verify current evidence. Pins can change and never stand in for verdicts. Pin an existing conclusion only when authorized and useful. Pinning creates no wakeup.

Resolve response language from the user first. Persist the active tag on the parent with `state-set --issue <parent> --output-language <tag>` and update on a user switch. Pass it with child briefs. `preflight.language` covers issue and parent metadata fallback.

## Dispatch once

1. Follow the supplied workflow step. If changing status already assigns or starts a handler, omit the manual mention or reassignment. A finished run alone does not move a step. On `workflow_step_moved` inspect the new owner and state, leave the stale step alone and surface any required handoff. Keep approval gates even when a step has a handler.
2. Without a workflow handoff, prefer the squad-owned parent for one hypothesis, independent probes or a build, review and landing sequence. Group ready workers in one comment with the exact roster links. Use `leader` mode and plain returns. An explicit agent or squad mention can skip Lead even in this mode.
3. On squad-owned issues, members receive the squad brief. Direct runs and individually assigned children need the applicable constraints in the brief. Include only the assignment’s missing information. Never paste the full policy. Use a single active dispatch index per issue. Reconcile outstanding replies before replacing it.
4. Record `dispatch_comment_id` from the posted comment and `expected_returns` from distinct required workers, excluding Advisor. Save `last_processed_comment_id` and `last_verdict_comment_id` only after handling their evidence. Use the [typed state commands](cli-primitives.md#issue-state). On uncertain delivery, check the thread before resending. The CLI derives an idempotency key within a run. A new run gets a different key.
5. Record `multica squad activity <current-issue> action|no_action|failed --reason "..."` on a leader turn and stop after dispatch. If recording fails and this turn has not commented, post the outcome once. Keep an owned parent `in_progress` until ready for `in_review` unless a workflow specifies the steps. Reserve `done` for the human or authorized integration.

## Handle grouped callbacks

Account for **every** grouped trigger, including retry comments from earlier threads. Use the runtime's `--since` timestamp when supplied. Fetch missing IDs via `multica issue comment list <id> --thread <comment-id> --tail 30 --compact --output json`, paging back as needed. Otherwise scan `--roots-only --summary --compact` first.

Return early with one `no_action` only when every trigger is a known non-blocking partial result, required work remains active and no current correction or Advisor note needs attention. Reconcile amended verdicts, changed premises and the latest human direction before counting replies. Stop the affected action and preserve unrelated work.

Otherwise use `preflight --issue <id> --triage`, optionally with `--dispatch-comment <id> --expected-returns <N>`. It reads `--full` across the issue so folded threads and human updates outside the dispatch stay visible. It counts only the current dispatch's final returns, once per required worker. A later unmarked follow-up suspends that worker's earlier return for review. Check the underlying comment and seek a corrected final verdict if needed. Advance the processed cursor only after addressing **all** earlier inputs. A cursor never grants approval.

| Result | Action |
| --- | --- |
| `stop_loss_now` | Inspect the blocker. Stop or correct the affected action. A disproved hypothesis can still answer a question. An unmet mandatory check still blocks landing. |
| `reassess_now` | Inspect `review_comment_ids` and current advice (`advice_pending`). Determine what changed and which evidence still holds. Honor human stops. Ordinary advice needs a decision from Lead, never an extra approval. |
| `no_action_wait` | Check for failed or missing work before waiting. Reuse native recovery. |
| `already_processed` | Leave handled work closed unless a different trigger needs action. |
| `adjudicate_now` | The returns are ready to inspect. Check actual evidence against each requested output and required independent verdict. Synthesize once. Receipt counts cannot grant acceptance or authorize landing. |

## Return work

Every plain worker comment can wake Lead. Keep acknowledgments, plans and progress out of the issue thread. Send blockers, material corrections and requests for a decision immediately. For asynchronous Advisor reviews use the [Advisor procedure](iteration.md#advisor).

Send one four-part result per assigned thread. Each required reviewer posts their own final verdict as soon as it is ready. Include the decisive evidence and attach long details in the same comment. End a complete, unblocked return with `BLOCKER: none`. For a comment-triggered run use `multica issue comment add <id> --parent <trigger-comment-id> --content-file ./reply.md` without peer mentions. Reconcile uncertain delivery before retrying.

For an individually assigned child, follow its workflow or return at `in_review` with a parent wait. If blocked, report the missing prerequisite and use the agreed callback to Lead or the owning squad. Never leave an isolated `blocked` child with no route back. Keep the parent status with its owner.

Keep a single durable version in a shared repo, workspace document or issue. Cite the path or document ID and revision. Use `multica doc get <id> --output content` for exact Markdown and `doc edit` or `issue edit-description` for a targeted replacement. Re-read on conflicts. Use `canonical_doc_id` for the shared document. Private documents and local worktree paths may be inaccessible to another worker.

Use `--attachment <path>` on issue comments for focused files. In direct Chat use `multica attachment upload <path> [--task <id>]`. `--content-file` supplies comment text. Use `--allow-external-file` only for a vetted path outside the task directory. Inline essential information when the recipient lacks access.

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
