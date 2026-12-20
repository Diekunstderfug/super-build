# Software review and human handoff

Keep small development tasks and their review in one issue so a human can decide from a single record without reconstructing run history. Independent review checks a self-tested candidate; it never replaces author diagnosis, local design, and regression testing.

When the user reserves PR review, Lead presents the PR link, exact candidate, independent verdict, remaining risk and unchecked items together at the agreed review point. Keep approval to merge and release separate. Before relying on PR wakeups, [check the native link](../research/multica-0.17-dispatch.md).

## Default sequence and stop boundary

1. **Software Engineer** implements accepted behavior, self-reviews the diff, changed journey, and failure paths, and returns one candidate with executed checks and known gaps (ordinary edit/test loops stay inside this run).
2. **Test & Code Review Engineer** completes the agreed reviewable scope and returns one consolidated findings batch—or, if a broken prerequisite halts testing, lists every unchecked area and resumption condition without claiming full review.
3. **Software Engineer** (when needed) takes a [direct handoff](../adr/0005-direct-handoff.md) from a sole reviewer for an authorized fix or waits for Lead to reconcile parallel findings, then repairs substantiated blockers by shared cause, checks affected behavior, and preserves finding IDs and candidate history.
4. **Test & Code Review Engineer** verifies closure and affected regressions, widening scope only for documented new evidence (recording why) and reporting serious new defects even when a stop applies.
5. **Lead** delegates [landing](../../skills/multica-collab/references/cli-primitives.md#commit-handoff) to **Software Engineer** for an explicitly authorized dev or milestone integration branch once independent review and required checks pass. Push only the exact reviewed commit, which may itself be a merge commit. Never merge during landing or force a push. Verify the remote with `git ls-remote` and keep the tool-captured prior and landed revisions in the ledger with a recovery plan.

If the target cannot fast-forward to the reviewed commit, stop the push. When authorized, integrate in isolation within the same task. Rerun required checks and obtain independent approval of the new commit before landing. Use an MR only for branch protection or an explicit request, preferring native Git review such as Codeup AGit v2. `main`, `master` and production/release branches require explicit release authority.

Lead returns one scoped decision with the landing record or next Key-Node proposal on `PASS`, or remaining risks and next action on `partial`, `FAIL` or `BLOCKED`. Follow runtime evaluation and `--parent <trigger-comment-id>` reply requirements.

Repair substantiated defects within the accepted scope. Consolidate related findings, verify their closure and check affected regressions. Continue with newly discovered in-scope blockers until the evidence supports acceptance or a real stop applies.

Apply the [same-problem rule](../../squads/common.md#consolidated-software-review-and-bounded-repair-policy) to repeated failed attempts. Only enforce a total repair limit if one was specified. Keep its history across findings, owners and retries. At a stop, report the unmet criterion, evidence and smallest next decision.

Before reassigning a finding, [compare the last examined candidate with the submission](../../skills/multica-collab/references/cli-primitives.md#compare-a-repair). Suppose the export still drops a row at the exact limit. A denied write, empty commit or unrelated rename leaves that failure open. Resolve the obstacle before sending the same check around again. If the original test used the wrong limit, the corrected input warrants independent verification even on the same commit. Record the changed evidence and count only actual failed repair-and-verification rounds.

## Classify before ordering a repair

| Classification | Treatment |
| --- | --- |
| Demonstrated defect | Cite location, evidence/reproduction, violated accepted criterion, impact, and testable closure; repair within scope. |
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
Candidate/base record and relevant configuration:
Review scope completed:
Checks run and results; evidence links:
Unchecked areas, reason and resumption condition:
Remaining risks and unresolved contract choices:
Any explicit limit or reserved stop:
Same-problem failed-repair history: linked per finding
Active owner/run and one return route:
Scoped verdict, recommendation and next human decision:
```

| Finding / class | Accepted criterion and evidence | Repair / candidate | Closure check and result | Owner / state |
| --- | --- | --- | --- | --- |

Workers return candidate deltas, updated findings, new check results, and the next decision—keeping prior evidence linked to its candidate and citing unchanged acceptance/evidence via inline workspace paths (`path/to/file.py:42`, never clickable `file://` links) plus focused attachments (`multica issue comment add <issue-id> --attachment <path>` on issues, `multica attachment upload <path> [--task <id>]` in Chat, adding `--allow-external-file` outside task `CWD`). Lead updates this record in place. Keep detailed checks on the development issue and the parent index compact. Give the full answer and decisive evidence on the parent at delivery. A handoff alone never warrants a new issue.

## Live behavioral acceptance cases

Exercise fictional inputs in a configured workspace pilot to verify live behavior (expected runtime outcomes, not completed tests):

| Scenario | Expected behavior |
| --- | --- |
| Candidate contains several independent defects | Reviewer finishes agreed scope in one batch; Lead never dispatches per-finding repairs. |
| Broken entry point blocks remaining checks | Reviewer lists unchecked areas and resumption conditions. Lead weighs an in-scope fix and resumes affected checks once the prerequisite is restored. |
| Review yields suspicion, mismatch, and optional idea | Investigate suspicion, route contract choice, keep optional work out of closure; no automatic 3-item repair. |
| Repair fixes original defects but closure finds a new blocker | Record the new defect and repair it within scope. Honor any explicit stop. |
| Repair introduces a regression | Reopen the affected criterion and verify the repair. Keep the earlier failure history. |
| Optional suggestion accompanies `PASS` | Finish accepted scope without another dev round. |
| User explicitly authorizes an extension | Record the new scope or limit and preserve prior attempts and evidence. |
| Human opens issue after several returns | Candidate, findings/closure, checked/unchecked areas, risks and next decision appear in one record. |

Compare equivalent tasks and quality criteria using Multica’s run history. Check findings and closure evidence alongside elapsed time and activations.
