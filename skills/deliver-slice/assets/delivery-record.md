# Delivery record

Update the authoritative tracked file, shared document or issue review record. Preserve revision links, sources and IDs across working copies. For tiny fixes, keep the issue and regression evidence. Explain any inapplicable sections.

## Outcome, readiness, and increment

- User/system journey, current behavior/reproduction, agreed scope, operating target, decision owner, contract sources, and open questions:
- Inspected PRD/design revisions, accepted scope/assumptions, implementation authority, upstream gate evidence, and missing decisions (+ owner) vs unaffected work:
- Current MVP/increment, demonstrable outcome, non-goals, prerequisites, exit evidence, and next increment/transition + owner & decision condition:

## Design decision

| Credible option | Benefit | Evidence / uncertainty | Operational cost / risk |
| --- | --- | --- | --- |

- Selected approach, rationale, responsibilities, interfaces, invariants, failure behavior, and revisit trigger (+ affected requirements/slices/gates):

## Acceptance and coverage

| AC / domain rule | Implementation boundary | Precondition → trigger → expected behavior | Candidate evidence | Gap / status |
| --- | --- | --- | --- | --- |

## Candidate handoff

- Revision/diff, data/config identity, executed commands/results, and blocked/unrun checks + reason:
- Requested independent review scope, limits, ops/recovery evidence, milestone demo status (`met` / `unmet` / `unmeasured` / `blocked`), inline summary, and canonical links:

## Review, repair, and landing

| Finding / class | Criterion, evidence & consequence | Owner | Repair / candidate | Closure check & result | Attempt history / state |
| --- | --- | --- | --- | --- | --- |

- Initial review base → candidate, or previous review → repair. List any reused results and the conditions that still hold.
- Evidence invalidated by the change, checks repeated and reasons for reopening a finding, if any.
- Approach, scope, failed attempts and any explicit stop condition.
- Completed review scope vs unchecked areas/resumption rule; remaining risks & contract choices:
- **Target branch and landing record** (issue/cycle or MR link), verification outcome and plan to restore the prior target. Keep raw commit IDs and recovery commands in the tool record.
- Readiness judgment (`candidate + target + reviewer/owner + evidence`), artifact index/revision delta (linking superseded runs), and next action:

*(Classify demonstrated defects, suspicions, evidence gaps, conflicting expectations, and optional improvements separately; return deltas only; keep parent/workflow status with its owner; never treat unset quality targets as accepted; use inline code paths and focused attachments rather than `file://` links or whole-file dumps.)*
