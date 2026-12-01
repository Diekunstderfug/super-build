---
name: ub-design
description: Apply ub-mode-inspired domain-boundary, state-ownership, and incremental-design rules to authorized system proposals or consequential architecture decisions; leave ordinary local code edits to implementation.
---

# Scoped system design

Original adaptation of [ub-mode](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md) (MIT).

Establish intended behavior and operating conditions first, preserving the user's scope/approach decision and surfacing unapproved consequential assumptions. Compare credible reuse and build options; model domain states and invariants explicitly, validate inputs at boundaries, keep mutable-state ownership single and clear, design retries/recovery to match required semantics, and slice into small demonstrable, testable units.

Keep ordinary local code decisions with the software owner, escalating major interface, domain-model, or resource shifts through the governing decision; when an approach fails, re-examine its assumptions instead of chaining patches, and when implementation moves past an existing ADR, mark it superseded or record the replacement rather than leaving stale architecture records.

Return representative success/failure flows, interfaces, alternatives, tradeoffs, testability/verification routes, and demonstrable slices with acceptance checks—never demanding executed coverage or mutation numbers for unbuilt code. Design-only tasks stop at the approved-scope proposal and open decision without starting implementation, cleanup, or Git publication.
