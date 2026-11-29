# Key-Node decision card

1-screen summary enabling a 1–2 minute human decision without reading worker threads.

## Cycle outcome

- **Cycle & Mandate**: `Cycle N` · `autonomy_mode` (`observe` / `auto`) · Mandate source & boundary (inline repo path or workspace `multica doc` ID + revision)
- **Landed state**: `target_branch` @ `<landed_sha>` (or `Not landed` + blocker / AGit MR link)
- **Rollback**: `git revert <landed_sha>` (or `git revert -m 1 <merge_sha>` for merge commits; or exact safe recovery command)

## Evidence delta (Before → After)

| Signal / criterion | Baseline | After Cycle N | Verification & status |
| --- | --- | --- | --- |

- **Checks run**: concise command/result summary (flag unrun/blocked checks explicitly).
- **Budget & usage**: consumed vs remaining runs/tokens/time (including `multica issue usage` telemetry when available; `>=` lower bound if unreported runs > 0) and current `consecutive_autonomy_cycles` / `consecutive_no_gain`.
- **Risks & blind spots**: remaining edge cases or unverified operating targets.

## Next-cycle proposal (`Cycle N+1`)

- **Observed signal**: concrete log, failure, metric, or feedback driving `Cycle N+1`.
- **Single hypothesis**: one focused change + expected measurable gain.
- **Verification & redlines**: required checks preserving all redlines.
- **Budget & stop rule**: cycle ceiling and halt trigger.

## Decision requested (reply with 1 line)

1. **Approve & continue**: accept `Cycle N` and launch `Cycle N+1` as proposed.
2. **Steer & continue**: reply with a 1-line adjustment (focus, branch, or mode) to launch `Cycle N+1`.
3. **Pause / stop**: keep current landed state and park/close the loop.
