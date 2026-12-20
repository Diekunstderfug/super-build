# Iteration state on Multica

Use `rsi-cycle` for evidence, authority and stopping decisions. The commands here record typed state, locked redlines, and experiment history on the parent issue. See [issue state](cli-primitives.md#issue-state) for typed values and [commit handoff](cli-primitives.md#commit-handoff) for verified delivery.

## Advisor

Use one asynchronous Advisor on the squad-owned parent when it is in the roster. Lead includes its exact mention on a new or pivoted hypothesis dispatch, Mandate proposal or ordinary Key-Node decision comment. For a native question, request any applicable review in the preceding team dispatch. Keep the human card free of peer mentions and send no extra review ping. Skip read-only reconnaissance, same-hypothesis repairs and child issues. Do not wait for Advisor or count it in `expected_returns`.

Advisor uses `preflight --issue <parent> --no-git`, the runtime comment delta, and `advisor_last_comment_id` to avoid repeats. Check grouped triggers even on a resumed run. Read the ledger when prior measurements matter. Save the last comment actually reviewed, even when no advice is needed.

- For `none` set only `advisor_severity=none` and `advisor_last_comment_id` via `state-set`. For `nit` or `concern` also set `advisor_recommend` (`PROCEED`, `PIVOT` or `STOP & HARVEST`) and `advisor_notes` (up to three notes, 600 characters total). Never overwrite a pending blocker with routine advice.
- For a non-blocking review triggered by Lead's comment, read back the saved fields with `state-get`. If they match, post no issue comment and return exactly `done` as the entire run output. Multica can turn other output into a fallback comment. If delivery cannot be confirmed, report the failure and advice in the triggering thread. Direct consultations receive a full answer.
- For `blocker` set severity and cursor. Even if that write fails, immediately post one reply with `--parent <trigger-comment-id>`, no peer mentions. Start with `Advisory: blocker · Recommend: <PIVOT|STOP & HARVEST>` and end with `BLOCKER: <reason>`. Confirm both before reporting success.
- Lead checks `advisor_severity` on preflight. Only consume notes belonging to the current review. A blocker interrupts the affected work before review or landing. Record the decision and reason on the next dispatch or card and mark `advisor_severity=consumed`. Use [live steering](coordination.md#children-and-waits) only when an accepted note changes work in progress. A rejected concern stays suppressed for two cycles unless new evidence escalates it to a blocker.

## Mandate and checkpoints

Keep the authorized Mandate and evidence in one durable location. Lead records key Mandate state on the parent with `python3 -B "$helper" state-set --issue "$parent"`:

- **Initialize**: pass `--autonomy-mode observe|auto|off`, `--target-branch <dev-branch>`, `--set cycle=1`, and for `auto`, `--set auto_cycle_limit=N` (default 2). Repeat `--redline-path <relative-file>` with `--repo <dir>` to lock fixed evaluation gates or invariants.
- **Advance or pause**: update `cycle`, `landed_sha`, or `key_node_required` via `state-set` as outcomes are verified. Respect all existing Mandate terms, explicit round ceilings, and earlier stop conditions.
- **Check redlines**: before landing on a locked Mandate, run `check-redlines --issue <id> --repo <dir> --require-configured`. Children inherit the parent lock. Missing, changed, symlinked or extra files under locked paths fail verification.
- **Update locked redlines**: only after explicit human approval of the redline change, pass `--allow-redline-update` with the full updated set of `--redline-path` arguments and `--repo`.

On a pause, leave the next cycle unqueued. Use one localized card on the parent. For a [native question](coordination.md#human-decisions), include the decision context in the question, leave status unchanged and resume only on a submitted answer. For an ordinary Key-Node comment, confirm the human reply route and use `multica issue status <parent> in_review --no-start` unless the active workflow sets another review step. An autopilot may only perform signed work within its bounds.

Judge continuation from the decision maker's identity (`author_type=member`), timing, and full answer. On the ordinary comment route, accept clear continuation in ordinary language (such as `继续吧`, `按计划继续`, or `Go ahead and try option B`). Questions, pauses, scheduled runs, webhooks, pins, and ambiguous replies leave work parked. A routine continuation never expands limits, target branch, or release authority.

## Personal project steering

An owner can authorize an external session such as Codex to steer a specific personal project. The external session checks the original issue, active runs, current evidence and latest direction. Lead owns execution. If the existing work is on track, leave it running. When action is needed, send one scoped instruction on the original issue and confirm its delivery, resulting run and eventual outcome. Reconcile uncertain delivery before retrying. Only change a Mandate term the owner explicitly changed, then read it back before requesting continuation. Keep the relay source clear in the decision record and never copy credentials into an issue or brief.

## Measurements

For a verified RSI gain, use the parent issue for both the measurement and the [landing record](cli-primitives.md#commit-handoff). Add `--cycle "$cycle" --hypothesis "$label" --metric-delta "$delta"` to the `land` command. Use the same stable hypothesis label across attempts and record the observed change separately. Check the resulting `keep` entry before advancing.

Use `preflight.ledger` for this issue and `ledger list --repo <dir>` for repository history. The shared ledger lives in the Git common directory. Only a named `no-gain` with a measured delta enters `recent_dead_ends`. A later `keep` for the same issue and hypothesis retires that warning without deleting history.

For a measured no-gain, invalid measurement, missing input, or implementation failure, record it once with `ledger add --issue <id> --repo <dir> --cycle "$cycle" --hypothesis "<label>" --status <no-gain|invalid|blocked|failed> [--metric-delta "<delta>"] --note "<reason>"`. Conflicts and reversions are separate operational events.
