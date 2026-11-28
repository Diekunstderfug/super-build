# Architecture and roadmap contract guide

Use when specifying critical interfaces, target-environment evidence, or an approved MVP roadmap.

## Critical boundary contracts

At component and external boundaries, specify:
- **Inputs, outputs, examples**: valid payload domain, identity, units, and numerical/workload bounds before claiming correctness or performance.
- **Validation & ordering**: invariant owner, idempotency/retry/duplicate rules, and observable rejection of unsupported input (never silently widen contracts during coding).
- **Failure, compatibility, recovery**: error/timeout semantics, backpressure, migration, and recovery/rollback across those same boundaries.

## Operational dimensions by target

Select only dimensions required by the named target (offline prototypes != live services):
- Baseline and matched comparison setup (for improvement/accuracy claims)
- Security, access, and data-protection rules
- Representative workload, capacity, and observability
- Migration, recovery, and rollback rehearsal

## Elaborating an approved roadmap

1. **Demonstrable increments**: Slice by observable user/system capability and uncertainty—never `"build API, add tests, deploy"`. State accepted inputs, failure behavior, interfaces, in/out scope, prerequisites, owner, exit verification, and next decision.
2. **Conditional follow-ons**: Sketch a short path from slice 1 to the target pilot, internal service, or production state, keeping later slices conditional on explicit revisit triggers.
3. **Phase gates**: Bind required evidence and decision owner per applicable gate (requirements accepted, design coherent/ready, behavior independently verified, target readiness shown), reusing valid existing evidence.
