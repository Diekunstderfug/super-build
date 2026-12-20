---
name: orca-collab
description: "Coordinate Super Build assignments on one Orca host using Bot Groups, Items, supervised workers and project records: dispatch and returns, read-only project sweeps, repair comparisons, shared evidence, waits, verified delivery, Advisor notes, RSI checkpoints and memory."
---

# Collaborate in Orca

Use the running host's `orca-cli` and `orchestration` guides for command syntax. In Super Build policies, the original request lives in its Orca conversation, an issue corresponds to an Item, and a member brief is the assignment supplied by Lead. A project owner tracks the work across sessions. A professional role describes the judgment needed on this assignment.

## Route once

- Answer a direct question at the requested depth. A request for status uses existing evidence. Do not create execution tasks, move worktrees, start tests or ask every Bot to check in. For a requested project sweep, use the operator's read-only overview (`orca_overview.py` when registered) or inspect existing Items and worktrees read-only, separate active work, deliberate waits and possible missed handoffs, report coverage gaps explicitly, and leave assignments, worktrees and notifications unchanged.
- Lead dispatches the first ready work and owns the final decision. Read the current Item, attached workers, actual candidate and latest user direction first. Reuse equivalent work. Preserve one writer per target and one integration owner for a combined outcome.
- For a peer consultation use `orchestration send --to bot:<name> --type question`. To transfer responsibility use `--type handoff`, or reassign the existing Item. Creating an Item with `bot item add --for bot:<name>` already sends the request. Choose one route. An explicit group mention can also wake a member.
- A member may hand off one settled, authorized next step to one eligible teammate if nobody else has taken it. An author does not appoint their own reviewer. Return ambiguity, blockers, combined verdicts and final results to Lead. Reply to the original message ID. A status note is not a reliable wakeup. Avoid acknowledgments and repeat mentions.

## Execute and return

Use the selected project's own instructions, methods and tools. Pass the worker the applicable Super Build brief, exact target, allowed edits, evidence, limits, stop and return route. Confirm the intended repo and worktree before any writes. A registered path or visible workspace grants no takeover rights.

Start local supervised work with `orchestration worker-start --item <n>` from the Bot chat, supplying the agent, worktree and specification. Retain Task and Dispatch IDs. End the turn after dispatch. On a return, check for newer stops or corrections, repeated events and stale candidates. Resolve uncertainty with the actual Item and Dispatch before retrying. Never poll a mailbox on someone else's behalf.

Keep author, independent review and repairs on one Item. Use a fresh qualified reviewer for the exact commit. Before returning or re-reviewing a repair on the same Item, compare the current committed tree and diff against the last reviewed commit (`git diff <last-reviewed>..HEAD` or tree check) and cite the relevant diff and closure check rather than resubmitting unchanged work. For visible UI changes, include accessible screenshots (matching before/after views, revision and viewport labels, safe sample data) in the Item return and parent conversation, or name the exact capture or access gap if unavailable. A worker can finish successfully and report a failing test. Read the verdict and coverage before starting dependent work. Verify the combined user path against the precise set of repository revisions. Keep checks, prior target, rollback plan and independently approved commit together before any authorized landing. Recheck the remote and stop on divergence.

## Wait and decide

Use `in-progress` for active workers, `waiting` for an external dependency with a verified wakeup, and `needs-you` for an owner decision. Act on the actual answer and scope. A state change, scheduled run, peer reply or quoted history cannot authorize a new action. Use the Item version when updating a record you read. If nothing needs doing, end quietly without posting a receipt.

Use the original conversation for the final answer. Keep group details shareable because a group reply is visible to peers. Advisor sends a private, non-blocking opinion to Lead when a private route exists. Report a material blocker or failed delivery promptly. For RSI, keep the accepted mandate, candidate, checks and cycle history on the same Item. Preserve the original stop conditions on resume.

## Memory

Use `team-memory` for selection and correction. Project Context points to the designated project record. Workspace Context points only to a separately authorized shared library. With no such destination keep evidence on the original Item. A Bot's private memory is for durable notes, never the source of current approvals or task state. Read back any authorized write and preserve concurrent changes.
