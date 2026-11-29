# Architecture and MVP design brief

Use for substantial designs and build handoffs—extending one canonical repo-tracked file or shared workspace doc (e.g., surgical `multica doc get/edit` cited by doc ID + revision, or `multica issue edit-description`) rather than recreating docs or stranding untracked files in ephemeral worktrees (tiny fixes record only local decision + checks; caller owns workflow progression and approvals).

## Decision summary & basis

- Revision, current decision, audience, operating target, phase, and requested next decision:
- Concrete success & failure journey, main architectural choice, and why it fits:
- Authoritative PRD/requirements revision, accepted scope, stakeholder/domain/data/quality constraints, inspected code/research/measurements + applicability limits:
- Assumptions (`accepted for slice` / `proposed` / `blocked` / `deferred`), owner, and revisit trigger:

## Architecture and behavior

Show system boundary and end-to-end flow (diagram or prose) including failure/recovery and state ownership (not mere file lists or tech stacks), separating settled rules from proposals (identity, units, bounds, ordering, timeouts/retries, access, migration):

| Component / module | Responsibility & state/data owner | Inputs, outputs, dependencies | Enforced invariant |
| --- | --- | --- | --- |

| Critical interface / transition | Accepted input & meaning | Success & failure behavior | Compatibility / recovery | Verification route |
| --- | --- | --- | --- | --- |

## Alternatives and tradeoffs

| Viable approach | Evidence & benefit | Cost / risk / limit | Selection or rejection rationale |
| --- | --- | --- | --- |

- Reversibility, revisit trigger, discriminating probe (if needed), and impact on correctness/performance/ops/changeability:

## MVP roadmap and phase gates

| Increment | Observable user/system outcome & scope | Prerequisites / decisions | Exit verification | Owner & next decision |
| --- | --- | --- | --- | --- |

*(Keep feasibility spikes separate from a usable end-to-end MVP with failure handling; keep later slices conditional; never list `"write code"` / `"add tests"` as milestones.)*

| Scope / transition | Needed criteria & evidence | Inspected evidence | Gap / blocker | Decision owner / status |
| --- | --- | --- | --- | --- |

*(Cover applicable requirements/design, behavior, and operating-readiness transitions, reusing valid evidence while keeping design review, planned checks, executed checks, independent verification, and release authority distinct; for performance/accuracy claims, state baseline, workload, boundary, threshold status, and comparator.)*

## Ready-for-implementation & communication

- Named slice, authorized build boundary, ready contracts/assumptions, required design/claim review scope, blockers (+ owner) vs unaffected work, budget/stop rule, handoff owner, and return route:
- Canonical/superseded links (inline repo paths or workspace `multica doc` ID + revision), phase/gate status, open decisions/findings, next accountable action, and chat summary (behavior, architecture, key tradeoff, next demo, compact table/visual):
