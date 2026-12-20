# Check a project for stalled work

For an authorized project check on Multica 0.17+, run once for each named project. Use the full ID from Project Context. Choose a quiet period that fits the project. The default is 24 hours. Pass `--idle-hours 0` to include recent issues.

```bash
python3 -B "$helper" --workspace-id "$workspace" project-audit --project "$project" --idle-hours 24
```

The helper pages through visible issues. `listed` includes completed issues returned by the CLI. Cancelled and custom closed issues are normally hidden. Terminal issues only contribute to counts. With a positive idle threshold, the helper also skips recent issues and unassigned backlog drafts and leaves inactive projects' comments unread. Check assigned backlog issues against the workspace's [auto-start settings](coordination.md#children-and-waits). Quiet time uses `last_activity_at`, falling back to `updated_at`. A busy thread can still hide stalled work. A long quiet period alone proves no failure.

For pending decisions, use `--idle-hours 0` to read cards on all visible nonterminal issues. Inspect `question_ids` even when a dependency, blocked status, human owner or active run takes priority in `signal`. For unassigned drafts (`backlog`) and inactive projects (`inactive_project`), this mode checks comments only. Leave work parked.

Each ID identifies one open card, which may contain several questions. Read the original card before reporting a decision. The 0.17 CLI's `--recent` thread view omits native question fields. For a manual check use `multica issue comment list <id> --full --summary --since 1970-01-01T00:00:00Z --output json`. Treat a capped or incomplete history as unknown. A routine sweep never reposts a card.

| Signal | What to check |
| --- | --- |
| `check_handoff`, `check_review`, `check_workflow`, `unassigned` | No active run, open question card or enabled wait was observed. Check the latest result, current workflow, parked statuses, approvals and owner on the original issue. An unassigned draft or a delivered PR awaiting review may be intentional. |
| `check_progress`, `in_flight` | A long-running task warrants comparing the latest artifact or meaningful execution event with the expected work. Queued, dispatched, directory waits and newer runs also have an owner. Never start a second writer. |
| `check_children`, `dependency`, `blocked` | Inspect open children visible in this project, unmet prerequisites and the return route. A child at review can need a callback before it closes. |
| `member`, `question`, `wakeup`, `check_wakeup` | Identify whose decision or which event is pending. Check that a rule covers this step and investigate any error. Preserve pauses. |
| `unknown` | The detail read failed or could not be verified, including a comment cursor or 2,000 comments. The helper returns partial JSON and exits nonzero. A failed inventory stops the scan. Keep any missing coverage explicit. |

Report the time, scope, relevant changes, evidence, gaps and next owner to the requester. Group routine waits. Check visibility before sharing any identifiers. `complete` covers the visible reads only. Plain-language holds, hidden work and changes during the scan need separate confirmation. A read-only sweep sends no reminders, edits no issues and starts no work. If recovery is separately authorized, recheck the current owner, actual runs, waiting conditions and latest human direction on the affected issue before using the existing route.
