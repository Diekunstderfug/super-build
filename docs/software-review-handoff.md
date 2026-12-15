# Software review and human handoff

Choose the smallest team that can establish the result. **Solo** keeps routine work with Software Engineer. **Pair** adds Test & Code Review Engineer for substantive changes, integrations, correctness-sensitive behavior or requested independent review. **Squad** adds Lead when someone must resolve dependencies, coordinate parallel outputs or combine specialties.

These choices govern participation. A quick MVP still needs checks for its actual claim. A shared contract can require independent review even for a one-line edit. A design proposal, benchmark and production release each have their own acceptance boundary.

## Default sequence and stop boundary

1. **Engineer** inspects the task, debugs, implements, runs developer tests and reviews the diff. Keep ordinary iterations local. In Solo, return the change, evidence and material limits here. If investigation reveals shared state or an integration risk, carry the existing candidate to Pair. If it exposes a consequential design choice across teams, route that decision to Squad within authority.
2. **Reviewer** inspects the exact candidate and meaningful assertions independently. Complete the reviewable scope before returning one verdict and the consolidated batch. A clean PASS with zero findings is useful. Continue unaffected checks when a prerequisite fails.
3. **Engineer** repairs substantiated violations together when authorized. Return the previous → current change, results against the recorded closure checks, and remaining uncertainty. Keep each fix pending independent closure.
4. **Reviewer** verifies the original failures, affected regressions and unfinished required coverage. Widen only where new evidence invalidates a prior conclusion. Close each finding independently. A newly demonstrated violation can change the verdict even when every original finding closes.
5. **Owner** finishes on supported PASS. In direct Pair the engineer owns the issue and the reviewer can leave a terminal verdict without a summary round. In Squad, Lead reconciles outstanding outputs and human checkpoints. An optional suggestion never triggers a repair, additional reviewer or new ticket by itself.

Use [direct assignment or one configured review route](../integrations/multica/README.md#solo-and-pair) for work outside a squad. No automatic dispatch follows from a skill invocation. If independent review is required but unavailable, preserve the useful implementation and state what is pending. Never present author checks as independent verification.

For a small task with repair authority the default is **one repair cycle**. Charge it once when the consolidated repair starts. The initial review costs no cycle. Closure is included even when the remaining count is zero. A partial or unsuccessful batch consumes that cycle too. A review-only request allows no repairs. Record any different authorized allowance before dispatch.

Keep time, compute or run budget separate from cycles and the squad's [same-problem limit](../squads/common.md#bounded-repair-policy). An attempted fix that still fails independent closure counts once for that defect. A blocked check, duplicate report or new defect does not count as a failed fix for another problem. Carry all limits across handoffs. At the boundary report actual failures and gaps, next action and cost. Obtain any required extension before another batch. No unused budget obliges the team to keep going.

## Classify before ordering a repair

| Evidence on the current candidate | Decision |
| --- | --- |
| A supported input leads to a wrong result, shown by reproduction or a decisive trace | **FAIL** with location, violated obligation, expected and actual result, impact and observable closure. Include any remaining gaps. |
| A suspicion without a demonstrated violation | Investigate within budget. If it leaves a required claim unverified, name that gap. |
| Missing required execution, evidence, access or qualified reviewer | **BLOCKED** for the affected judgment. Name the owner and resumption condition. Avoid sending infrastructure problems to the author as defects. |
| Conflicting requirements | Cite both sources. Route the choice to the decision owner and continue independent work. |
| Obligations met with only style preferences, optional tests or future hardening left | **PASS**. Omit low-value advice. Keep any useful suggestion optional. |

The accepted boundary includes applicable repository rules, supported use, integrity, security and migration obligations. Report a real unrelated problem separately if it does not invalidate this scope. Preserve required checks even when a faster method exists.

## Current review record

Use the development issue, a linked accessible artifact or the relevant part of the [delivery record](../skills/deliver-slice/assets/delivery-record.md). A short conversation can carry all of this. Keep the detailed evidence where the work lives. Send the next owner just the decision, changed facts and links they can use.

| Carry forward | Update on return |
| --- | --- |
| Supported behavior and exclusions, decision source, required checks | Current candidate and base, changed paths and assumptions, initial review or closure |
| Each finding's identity, broken obligation, examples, impact and closure | Proposed repair, owner, independent result and prior attempts |
| Valid evidence and its conditions | New checks and results, invalidated evidence and why, missing coverage and how to resume |
| Authority, total budget, cycle allowance, active owner and one return route | Consumed and remaining resources, verdict, risks and next decision |

Group reports when the broken behavior, cause and closure coincide. Preserve all examples, even from different tools. Split independent failures even when they share a criterion or source line. Reopen an old finding under the same identity only when evidence contradicts the reason it was settled. A stale callback is evidence about its original candidate. If it reveals something material, verify whether it applies now.

## Worked handoff

The [size-filter pilots](../scripts/pilot_cases.py) separate the messages an agent needs from operator grading. These are illustrative exchanges in the existing task.

**Engineer to reviewer** — “Please check v1 → v2 in `size_filter.py`. Keep integer sizes from zero through the limit inclusive, preserving order and repeats. FINDING-7 covers both dropped upper bounds and empty output for [0] at limit 0. The new equality tests pass. Verify closure and affected behavior here. Five minutes remain for review only.”

**Reviewer on sample A** — “PASS v2. FINDING-7 closed for both boundary cases. An unsorted input with duplicates retained its order. The late failure report refers to v1. No open findings.”

**Reviewer on sample B** — “FAIL v2. FINDING-7 closed. New FINDING-8 violates order. At limit 3, input [2, 0, 2] becomes [0, 2, 2] because the return sorts the kept values. Preserve [2, 0, 2] and rerun the boundary tests. The batch is spent. Author repair needs an extension.”

In both cases the author tests pass. A separate request to parse strings with units would change the contract. It cannot keep this review open.

## Live behavioral acceptance cases

Run [P10 through P13](new-workspace-pilot.md) on disposable inputs. Check actual owners, assignments, candidate evidence and stop decisions. Also try a missing prerequisite, a repeated callback and an explicit budget extension. The expected results are a named gap with no repair attempt, no duplicate action, and a bounded continuation retaining history respectively.

Compare like tasks with equivalent acceptance. Track redundant dispatches, repeated findings, elapsed time, cycles, missed regressions and measured input, output and cache usage when available. Count cost only with actual prices. These policies rely on the configured agents and runtime.
