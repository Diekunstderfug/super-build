# Key-Node decision card

Use the parts relevant to the decision. In the user's language, explain what the evidence changed, how far the result is from the goal and which action should continue, change, wait or end. Keep paths, commands and verdict markers intact.

## Cycle outcome

- **Cycle & Mandate**: `Cycle N` · `autonomy_mode` (`observe` / `auto`) · Mandate source & boundary (inline repo path or shared document ID + revision)
- **Landed state**: target branch, remote verification result and landing record (issue/cycle or MR link). For unlanded work, explain why the candidate was withheld.
- **Rollback**: cite the matching ledger entry and describe recovery. Keep hashes and raw commands in the ledger. If the target moved or history is missing, explain the manual plan.

## Evidence delta (Before → After)

| Signal / criterion | Baseline | After Cycle N | Verification & status |
| --- | --- | --- | --- |

- **Checks run**: concise command/result summary (flag unrun/blocked checks explicitly).
- **Advisor review** — Include the disposition and reason when advice was received.
- **Progress** — Completed and remaining authorized rounds, consecutive no-gain results and any explicit limit relevant to the decision.
- **Risks & blind spots**: remaining edge cases or unverified operating targets.

## Decision and reason

- **Finish** — State the answer, any unmet criteria and what new evidence could change it. End here if no decision remains.
- **Interrupted cycle** — Name the missing prerequisite, its owner and the condition for resuming this cycle.
- **Useful next cycle** — Only when another experiment is warranted, name one hypothesis, expected effect, a check that could change the decision and the applicable redlines.
- **Stop rule** — Carry forward the agreed limits and any earlier stopping condition.

## When human input is needed

Ask only for the decision that would unblock work. Accept a clear reply such as `继续吧` or `Please continue`. State any proposed change of scope, limits or redlines separately and obtain explicit agreement. Never infer consent from a question or silence.
