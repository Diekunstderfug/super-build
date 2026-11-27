# Architecture and roadmap contract guide

Use this reference when designing critical system interfaces, specifying operational-target evidence, or elaborating an approved MVP roadmap.

## Critical boundary contracts

Specify contracts where components or external dependencies meet:
- **Inputs, outputs, and examples**: valid payload domain, identity, units, and numerical/workload limits before making correctness or performance claims.
- **Validation and ordering**: which component enforces each invariant, idempotency/retry/duplicate handling, and observable rejection behavior for unsupported input (never silently broaden contracts during implementation).
- **Failure, compatibility, and recovery**: error/timeout behavior, backpressure, migration, and recovery/rollback paths across the same system boundaries.

## Operational dimensions by target

Apply only the dimensions relevant to the named operating target (an offline prototype and a live service need different evidence):
- Baseline and matched comparison conditions (when measuring improvement or accuracy)
- Security, access, and data protection constraints
- Representative workload, capacity, and observability
- Migration, recovery, and rollback rehearsal

## Elaborating an approved roadmap

1. **Demonstrable increments**: Group slices by observable user/system capability and uncertainty—never an implementation checklist like "build API, add tests, deploy." Include accepted inputs, meaningful failure behavior, affected interfaces, included/excluded scope, prerequisite decisions, responsible owner, verification evidence/exit condition, and next authorized decision.
2. **Conditional follow-ons**: Show a concise path from the first usable slice to the target pilot, internal service, or production system, keeping later increments conditional with explicit revisit triggers.
3. **Phase gates**: Name required evidence and decision ownership per applicable gate (requirements accepted, design coherent/ready, behavior independently verified, target readiness demonstrated), reusing existing valid evidence rather than recreating it.
