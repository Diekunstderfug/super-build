# Delivery record

Extend the authoritative task or project artifact. Use only applicable sections. Solo can finish with the outcome, candidate, checks and material limits. For Pair use the existing task for the [handoff](../references/software-handoff.md). For Squad keep dependency and milestone decisions in the parent and code review with its owner.

## Outcome and context

- User/system journey and intended improvement:
- Current behavior and evidence/reproduction:
- Agreed scope, operating target, and decision owner:
- Contract sources and consequential open questions:

## Upstream readiness and current increment

- Requirements/PRD and design revisions inspected; accepted scope and assumptions:
- Assigned implementation authority, upstream gates and their evidence/status:
- Missing decisions, responsible owner, and unaffected work that can continue:
- Current MVP/roadmap increment and demonstrable outcome:
- Scope/non-goals, prerequisite decisions and exit evidence:
- Next increment or operating transition, its owner and decision condition:

## Design decision

| Credible option | Benefit | Evidence/uncertainty | Operational cost/risk |
| --- | --- | --- | --- |

- Selected approach and rationale:
- Responsibilities, interfaces, invariants, and failure behavior:
- Revisit condition and affected requirements, roadmap increments or gate evidence:

## Acceptance and coverage

| AC / domain rule | Implementation boundary | Case: precondition → trigger → expected behavior | Evidence at candidate | Gap/status |
| --- | --- | --- | --- | --- |

## Candidate handoff

- Initial base → candidate or previous review → repair, relevant data and configuration:
- Changed behavior and assumptions, evidence still valid and checks invalidated:
- Run/check commands and observed results:
- Not run or blocked, with reason:
- Independent review requested for:
- Known limits, operating instructions, and recovery evidence:
- Milestone demonstration and acceptance: met, unmet, unmeasured or blocked:
- Substantive inline summary and canonical evidence links:

## Review and repair

| Stable finding / related reports | Violated criterion, evidence and impact | Owner | Proposed fix / candidate | Independent closure check and result | History / state / reason to reopen |
| --- | --- | --- | --- | --- | --- |

- Scoped verdict and current candidate, remaining budget and one return route:
- Total repair-cycle allowance, consumed cycles and remaining cycles (separate from failed repairs of the same finding):
- Review scope completed; unchecked areas, reason and resumption condition:
- Remaining risks and consequential contract decisions:
- Next action or decision:
- Readiness judgment: candidate + target + reviewer/decision owner + evidence links:
- Current artifact index and revision delta; superseded evidence retained by reference:

Use this as the current human-readable record in the development issue or its linked accessible artifact; do not create a duplicate ledger. Classify demonstrated defects, suspicions requiring investigation, evidence gaps, conflicting expectations and optional improvements separately. Preserve prior candidate evidence by link, and return only changed evidence and decisions at each handoff. At the assigned total-cycle boundary, report unresolved defects and a concrete next decision without claiming acceptance or silently extending the allowance.

Keep workflow status with the owner assigned by the caller. Do not advance a parent phase or issue solely because this implementation/review step finished, and do not treat unspecified quality targets as accepted. Link the current record and explain decisive results in the chat. Add a focused code/data excerpt, summary table, or visual when it makes the evidence easier to assess; do not attach a full log or report instead of the explanation.
