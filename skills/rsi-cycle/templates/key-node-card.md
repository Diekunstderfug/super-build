# Key-Node decision card

Deliver this compact 1-screen card at each Key Node so the human reviewer can decide in 1–2 minutes without reconstructing worker threads.

## Cycle outcome

- **Cycle & Mandate**: `Cycle N` · `autonomy_mode` (`observe` / `auto`) · Mandate source & boundary
- **Landed state**: `target_branch` @ `<landed_sha>` (or `Not landed` + blocker / AGit MR link)
- **Rollback**: `git revert <landed_sha>` (or `git revert -m 1 <merge_sha>` for merge commits; or exact safe recovery command)

## Evidence delta (Before → After)

| Signal / criterion | Baseline | After Cycle N | Verification & status |
| --- | --- | --- | --- |

- **Checks actually run**: concise command/result summary (mark unexecuted/blocked areas explicitly).
- **Risks & blind spots**: remaining edge cases or unverified operating targets.

## Next-cycle proposal (`Cycle N+1`)

- **Observed signal**: concrete log, failure, metric, or feedback motivating the next cycle.
- **Single hypothesis**: one focused change and expected measurable gain.
- **Verification & redlines**: checks that must pass without weakening existing criteria.
- **Budget & stop rule**: cycle ceiling and halt condition.

## Decision requested (reply with 1 line)

1. **Approve & continue**: confirm Cycle N and launch `Cycle N+1` under the proposal above.
2. **Steer & continue**: reply with a 1-line adjustment (e.g., new focus, branch, or mode) to launch `Cycle N+1`.
3. **Pause / stop**: keep current landed state and close/park the iteration loop.
