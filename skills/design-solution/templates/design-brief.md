# Architecture and MVP design brief

Use for substantial design and implementation handoff. Extend an existing canonical record and link inspected valid sections rather than recreating documents; tiny corrective changes can retain existing requirements/design and record only the local decision and affected checks. The caller owns workflow progression and approvals.

## Decision summary

- Revision, current decision, audience and intended operating target:
- Need and proposed behavior in a concrete successful/failure journey:
- Main architectural choice and why it fits:
- Current phase and requested next decision:

## Requirements and evidence basis

- Authoritative requirements/PRD revision and accepted scope:
- Stakeholder, domain/data and quality constraints affecting this design:
- Relevant inspected code, research or measurements and applicability limits:
- Assumptions: accepted for this slice, proposed, blocked or deferred; owner and revisit condition:

## Architecture and behavior

Show the system boundary and a representative flow (diagram or concrete prose model), including failure and recovery across those boundaries. Explain behavior and state ownership, not merely file lists or tech stacks.

| Component or module | Responsibility and state/data owner | Inputs, outputs and dependencies | Invariant enforced here |
| --- | --- | --- | --- |

| Critical interface / state transition | Accepted input and meaning | Success and failure behavior | Compatibility / recovery | Verification route |
| --- | --- | --- | --- | --- |

Record identity, units, numerical/workload bounds, ordering, timeout/retry, access rules, and migration needs, separating established decisions from proposals.

## Alternatives and tradeoffs

| Viable approach | Evidence and benefit | Cost / risk / limitation | Selection rationale or rejection reason |
| --- | --- | --- | --- |

- Consequential choice, reversibility and revisit trigger:
- Probe needed where evidence cannot yet distinguish options:
- Impact of the choice on correctness, performance, operations and future change:

## MVP and subsequent increments

| Increment | Demonstrable user/system outcome and scope | Prerequisites / decisions | Verification and exit evidence | Owner and next decision |
| --- | --- | --- | --- | --- |

Separate a feasibility spike from a usable end-to-end MVP (with meaningful failure behavior); keep later increments conditional. Milestones describe demonstrable outcomes, not `"write code"` or `"add tests"`.

## Validation and phase gates

| Named scope / transition | Criteria and evidence needed | Evidence already inspected | Gap or blocker | Decision owner / status |
| --- | --- | --- | --- | --- |

Cover applicable transitions (requirements/design readiness, implemented behavior, operating readiness), reusing valid evidence and keeping design review, planned checks, executed checks, independent verification, and release authority distinct. For performance/accuracy claims, record baseline, workload, measurement boundary, threshold status, and comparison method.

## Ready-for-implementation assessment

- Named slice and authorized implementation boundary:
- Requirements, contracts and assumptions ready to build against:
- Required design/claim review and its exact scope:
- Blocking choices/evidence, responsible owner and useful unaffected work:
- Resources, stopping boundary, handoff owner and supplied return route:

## Current record and communication

- Canonical artifact and evidence links; superseded revision references:
- Current phase, accepted outcomes, unresolved decisions/findings, and next accountable action:
- Chat summary (proposed behavior/architecture, decisive tradeoff, next demo, gate status, remaining decision, compact table/visual):
