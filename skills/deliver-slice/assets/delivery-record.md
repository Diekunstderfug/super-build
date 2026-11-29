# Delivery record

Extend one canonical repo-tracked file, shared workspace doc (e.g., surgical `multica doc get/edit` cited by doc ID + revision), or issue review record (`multica issue edit-description` + scalar `multica issue metadata`), keeping source links and IDs so delivery state survives ephemeral per-run worktrees (tiny fixes need only the issue + regression proof; mark inapplicable sections with a reason).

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

- Approach, scope, remaining budget (including `multica issue usage` run/token telemetry when available; `>=` lower bound if unreported runs > 0), and **total repair-cycle allowance** (total vs consumed vs remaining—tracked separately from same-finding attempts and synced to `multica issue metadata` when coordinated):
- Completed review scope vs unchecked areas/resumption rule; remaining risks & contract choices:
- **Landed SHA & target branch** (or MR fallback reason/link) + **rollback** (`git revert <sha>`, or `git revert -m 1 <merge-sha>` for merge commits):
- Readiness judgment (`candidate + target + reviewer/owner + evidence`), artifact index/revision delta (linking superseded runs), and next action:

*(Classify demonstrated defects, suspicions, evidence gaps, conflicting expectations, and optional improvements separately; return deltas only; keep parent/workflow status with its owner; never treat unset quality targets as accepted; use inline code paths and focused `--attachment` items rather than `file://` links or whole-file dumps.)*
