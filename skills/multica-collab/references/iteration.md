# Iteration state on Multica

Use `rsi-cycle` for evidence, authority and stopping decisions. The commands here implement those decisions on the parent issue. See [issue state](cli-primitives.md#issue-state) for typed values and [commit handoff](cli-primitives.md#commit-handoff) for verified delivery.

## Advisor

Use one asynchronous Advisor on the squad-owned parent when it is in the roster. Lead includes its exact mention on a new or pivoted hypothesis dispatch, Mandate proposal or decision card. Skip read-only reconnaissance, same-hypothesis repairs and child issues. Do not wait for Advisor or count it in `expected_returns`.

Advisor uses `preflight --issue <parent> --no-git`, the runtime comment delta, and `advisor_last_comment_id` to avoid repeats. Check grouped triggers even on a resumed run. Read the ledger when prior measurements matter. Save the last comment actually reviewed, even when no advice is needed.

- For `none` set only `advisor_severity=none` and `advisor_last_comment_id` via `state-set`. For `nit` or `concern` also set `advisor_recommend` (`PROCEED`, `PIVOT` or `STOP & HARVEST`) and `advisor_notes:string` (up to three notes, 600 characters total). Never overwrite a pending blocker with routine advice.
- For a non-blocking review triggered by Lead's comment, read back the saved fields with `state-get`. If they match, post no issue comment and return exactly `done` as the entire run output. Multica can turn other output into a fallback comment. If delivery cannot be confirmed, report the failure and advice in the triggering thread. Direct consultations receive a full answer.
- For `blocker` set severity and cursor. Even if that write fails, immediately post one reply with `--parent <trigger-comment-id>`, no peer mentions. Start with `Advisory: blocker · Recommend: <PIVOT|STOP & HARVEST>` and end with `BLOCKER: <reason>`. Confirm both before reporting success.
- Lead checks `advisor_severity` on preflight. Only consume notes belonging to the current review. A blocker interrupts the affected work before review or landing. Record the decision and reason on the next dispatch or card and mark `advisor_severity=consumed`. Use [live steering](coordination.md#children-and-waits) only when an accepted note changes work in progress. A rejected concern stays suppressed for two cycles unless new evidence escalates it to a blocker.

## Mandate and checkpoints

Keep the authorized Mandate and evidence in one durable location. Lead serializes decisions on the parent. Run `python3 -B "$helper" state-set --issue "$parent" --rsi-transition <transition>` with the options below. Check current feedback first. Respect all existing Mandate terms, including any specific no-gain stop. The helper cannot infer them from prose.

For a measured result, pass `--cycle "$cycle"` from the **original experiment** and `--repo "$repo"`. A stale or already settled cycle is rejected. Never substitute the latest cycle number for an old result. Shared worktrees serialize measured results through the ledger's lock. The ledger and Multica are separate writes. If interrupted, reconcile `state-get`, the ledger and the remote. A recorded negative can be reused when no state was written. If some metadata changed, resolve the inconsistency before resuming. Do not reset counters or repeat a push.

| Transition | When and how |
| --- | --- |
| `init` | Record the authorized mode (`--autonomy-mode observe` by default), `--target-branch <dev-branch>` and `--repo <dir>`. For `auto`, pass `--set auto_cycle_limit=N` for the requested consecutive rounds (default two). Repeat `--redline-path <relative-file>` for each fixed gate or invariant. Lock individual files when later cycles need to add tests. |
| `chain-auto` | Record a verified landed gain and choose to continue in `auto`. Read the landing ID from the saved record. |
| `cycle-pass` | Record a verified landed gain at a checkpoint or before finishing. Both positive transitions use the saved `landed_sha` or a tool-supplied `--landed-sha`. Only a new gain clears the no-gain count. |
| `no-gain` | Record a matched negative result at a checkpoint or before finishing. Use `--hypothesis "$label" --metric-delta "$delta" --note "$conditions"`. Cancel parked landing work. For a post-landing regression, use the matching [recovery record](cli-primitives.md#recovery). |
| `pivot` | Record the same kind of measured negative result with the same arguments and choose a different, justified hypothesis in authorized `auto`. Use this **instead of** `no-gain` for that cycle. |
| `key-node` | Pause an unfinished cycle for a necessary human decision. Capture the pause before publishing the card. A prerequisite that can be restored within authority needs no human checkpoint. |
| `human-steer` | Verify the latest decision using `--human-comment-id <id>` or `--verify-human`. For owner instructions relayed by an external client, follow [personal project steering](#personal-project-steering). An interruption resumes the same cycle and window. A completed checkpoint advances one cycle and starts the newly authorized window. Preserve no-gain history. Change `auto_cycle_limit` only when authorized. |
| `finish` | End the series when the goal is met, the question is answered or no useful path remains. If a measurement settled the cycle, record it once with `cycle-pass` or `no-gain` first. Ending alone changes no counters and grants no PASS or release authority. |

Older `key-node` records without `last_settled_cycle` can mean either an interruption or a completed round. On verified `human-steer` only, check the existing decision card and ledger. Supply `--set cycle=N` for the unfinished round or its successor if already completed. Resolve conflicting evidence before resuming. Current records need no override.

Both automatic transitions count a completed cycle against the same window. Read back the state before dispatch. When `finished` is true or `last_transition=finish`, deliver the result without another cycle or continuation request. Otherwise, when `key_node_required` is true, leave the next cycle unqueued. Only dispatch the returned cycle if the Mandate still permits it and a useful step remains.

Before landing, run `check-redlines --issue <id> --repo <dir> --require-configured` for a locked Mandate. Children inherit the parent lock. Missing, changed, symlinked or extra files under locked paths fail verification. All measured outcomes check locked redlines. Resolve pending blockers and inspect new replies before settling a cycle or landing. A missing check cannot support a gain.

On a pause, post one localized card to the parent. Unless the active workflow sets a different review step, use `multica issue status <parent> in_review --no-start`. Leave the next cycle unqueued. Confirm a [human reply route](coordination.md#children-and-waits). An autopilot may only perform signed work within its bounds. An unsigned proposal ends at review.

Check the decision maker's identity and scope against the pending card. The helper checks the full history for the latest member reply after the checkpoint and previous approval. An external source needs the personal project procedure below. Never infer consent from a pin, status change, scheduled run, task credential or webhook. A newer pause or conflict supersedes earlier approval.

- Accept clear continuation in the user’s own words, such as `继续吧`, `按计划继续` or `Please continue`. Do not prescribe a password. Check the complete reply before acting. A question, pause, condition or conflicting instruction needs resolution. A routine continuation cannot expand an existing limit, target or release permission.
- To change a locked redline require a separately approved change and `Approve redline update & continue` or `批准更新红线并继续`. Supply the full updated set of `--redline-path` arguments and `--repo` on `human-steer`.

## Personal project steering

An owner can authorize an external session such as Codex to steer a specific personal project. The external session checks the original issue, active runs, current evidence and latest direction. Lead owns execution. If the existing work is on track, leave it running. When action is needed, send one scoped instruction on the original issue and confirm its delivery, resulting run and eventual outcome. Reconcile uncertain delivery before retrying. Only change a Mandate term the owner explicitly changed, then read it back before requesting continuation.

For a delegated continuation, match the owner’s designation to the project ID. Use `state-set --issue "$parent" --rsi-transition human-steer --personal-project "$project_id" --human-comment-id "$comment_id"`. The helper verifies the project and issue belong together, the project is active, and the latest member author is the sole workspace owner. It accepts an owner comment via MCP or an unmarked member channel. Older clients can omit origin, so keep the relay source clear in the decision record. Never copy credentials into an issue or brief.

This route only resumes work within the current terms. It cannot change redlines, target, autonomy, authorized window or release authority. A legacy checkpoint can still specify the confirmed resume cycle. The same comment cannot count again through another route. For a shared workspace, a different owner or unverifiable scope, leave the checkpoint with the authorized decision maker. Keep all human-only platform actions with their owner.

## Measurements

For a verified RSI gain, use the parent issue for both the measurement and the [landing record](cli-primitives.md#commit-handoff). Add `--cycle "$cycle" --hypothesis "$label" --metric-delta "$delta"` to the `land` command. Use the same stable hypothesis label across attempts and record the observed change separately. Check the resulting `keep` entry before advancing.

Use `preflight.ledger` for this issue and `ledger list --repo <dir>` for repository history. The shared ledger lives in the Git common directory. Only a named `no-gain` with a measured delta enters `recent_dead_ends`. A later `keep` for the same issue and hypothesis retires that warning without deleting history.

For an invalid measurement, missing input or implementation failure, use `ledger add --issue <id> --repo <dir> --hypothesis "<label>" --status <invalid|blocked|failed> --note "<reason>"`. Conflicts and reversions are separate operational events. None consume a no-gain cycle.
