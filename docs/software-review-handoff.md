# Software review and human handoff

Keep small development tasks and their review in one issue so a human can decide from a single record without reconstructing run history. Independent review checks a self-tested candidate; it never replaces author diagnosis, local design, and regression testing.

## Default sequence and stop boundary

1. **Software Engineer** implements accepted behavior, self-reviews the diff, changed journey, and failure paths, and returns one candidate with executed checks and known gaps (ordinary edit/test loops stay inside this run).
2. **Test & Code Review Engineer** completes the agreed reviewable scope within budget and returns one consolidated findings batch—or, if a broken prerequisite halts testing, lists every unchecked area and resumption condition without claiming full review.
3. **Software Engineer** (when needed) repairs substantiated blockers by shared cause, checks affected behavior, and preserves finding IDs and candidate history.
4. **Test & Code Review Engineer** verifies closure and affected regressions, widening scope only for documented new evidence (recording why) and reporting serious new defects even at the allowance bound.
5. **Lead** authorizes direct Git landing onto the explicitly authorized dev or milestone integration branch once independent review returns `PASS` and required checks pass (fast-forward or non-destructive merge, never `--force`; `git ls-remote` readback; landed SHA + `git revert <sha>` or `git revert -m 1 <merge-sha>` rollback logged; MR fallback—preferring native Git review push such as Codeup AGit v2 over external MCP—ONLY on remote branch protection or explicit user request, while `main`, `master`, and production/release branches always require explicit release authority). Lead returns one integrated decision—scoped `PASS` (with landed SHA or next Key-Node proposal) or `partial`/`FAIL`/`BLOCKED` with remaining risks and next proposed action—honoring runtime evaluations and `--parent <trigger-comment-id>` replies without echoing full worker reports.

Small tasks needing independent review default to **one repair cycle** (consolidated repair batch + closure review; initial review = `0` cycles), logged alongside a time/compute or run budget before dispatch. A batch spends that cycle whether it passes, stays incomplete, or fixes prior defects while exposing a new one; larger authorized tasks may record a risk-justified ceiling upfront, and tasks needing no independent review keep their direct route.

This task-wide limit operates alongside the [same-problem failed-repair limit](../squads/common.md#bounded-repair-policy): neither history nor budget resets across new findings, workers, issues, or approaches. Lead checks remaining cycles before repair dispatch; at the bound, no automatic extra cycle follows—unresolved blockers return to the human with a proposed extension and cost unless pre-authorized (stopping never accepts defective work). These are prompt policies rather than a mechanical counter or scheduler: packaging checks never prove runtime compliance, and no unmeasured token savings are claimed.

## Classify before ordering a repair

| Classification | Treatment |
| --- | --- |
| Demonstrated defect | Cite location, evidence/reproduction, violated accepted criterion, impact, and testable closure; repair within allowance. |
| Suspected defect | Investigate or reproduce first; suspicion alone is never a mandatory blocker. |
| Evidence gap | State unproven claim, cause, owner, and resumption condition; missing required evidence blocks claim acceptance. |
| Requirement/design mismatch | Cite conflicting expectations and decision owner; resolve consequential semantics before dependent repair. |
| Optional improvement | Keep outside required closure unless authorized scope explicitly adopts it. |

Never freeze findings to hide a newly discovered defect—record it, adjust the scoped verdict, and honor the stop boundary—and never rewrite expected behavior to force a passing test.

## Current review record

Maintain one record in the development issue or linked workspace artifact (reusing existing acceptance/evidence sections so a human can assess the candidate without opening every handoff):

```text
Outcome and intended behavior:
Accepted scope/criteria and decision sources:
Candidate/base and relevant configuration:
Review scope completed:
Checks run and results; evidence links:
Unchecked areas, reason and resumption condition:
Remaining risks and unresolved contract choices:
Total resource budget: allocated / consumed / remaining
Repair cycles: allowed / consumed / remaining
Same-problem failed-repair history: linked per finding
Active owner/run and one return route:
Scoped verdict, recommendation and next human decision:
```

| Finding / class | Accepted criterion and evidence | Repair / candidate | Closure check and result | Owner / state |
| --- | --- | --- | --- | --- |

Workers return candidate deltas, updated findings, new check results, and the next decision—keeping prior evidence linked to its candidate and citing unchanged acceptance/evidence via inline workspace paths (`path/to/file.py:42`, never clickable `file://` links) plus focused attachments (`multica issue comment add <issue-id> --attachment <path>` on issues, `multica attachment upload <path> [--task <id>]` in Chat, adding `--allow-external-file` outside task `CWD`). Lead updates this record in place, keeping detail in the dev issue and posting only compact outcomes and decisions on any parent (a handoff alone never warrants a new issue).

## Live behavioral acceptance cases

Exercise fictional inputs in a configured workspace pilot to verify live behavior (expected runtime outcomes, not completed tests):

| Scenario | Expected behavior |
| --- | --- |
| Candidate contains several independent defects | Reviewer finishes agreed scope in one batch; Lead never dispatches per-finding repairs. |
| Broken entry point blocks remaining checks | Reviewer lists unchecked areas + resumption rules without claiming full review; resumed checks spend existing allowance. |
| Review yields suspicion, mismatch, and optional idea | Investigate suspicion, route contract choice, keep optional work out of closure; no automatic 3-item repair. |
| Repair fixes original defects but closure finds a new blocker | Record new blocker and return human decision at 1-cycle bound (new ID never starts another cycle). |
| Repair introduces a regression | Reviewer reports evidence; no false `PASS` or automatic allowance renewal. |
| Optional suggestion accompanies `PASS` | Finish accepted scope without another dev round. |
| User explicitly authorizes an extension | Log scope, budget, and new cycle ceiling while preserving consumed cycles + prior evidence. |
| Human opens issue after several returns | Candidate, findings/closure, checked/unchecked areas, risks, budget use, and next decision appear in one record. |

For efficiency benchmarks across equal scope and quality bars, log elapsed time, agent activations, findings per batch, total repair cycles, and separate input/output/cache tokens (distinguishing cache reads from fresh input and comparing billed cost only with provider pricing; lower token use alone never proves equal correctness).
