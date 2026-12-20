---
name: plan-work
description: Plan work when the first useful action depends on an unverified assumption, multiple outcomes have dependencies, or new evidence invalidates the current sequence. Return an executable plan; planning does not authorize dispatch.
---

# Plan work before choosing owners

Start from the accepted outcome and constraints. If the outcome itself is disputed, use `frame-problem` first. If one owner can deliver an already clear outcome and check it directly, give that next action and stop.

1. **Identify the decision**
   - State what the user should observe, what is known now, and which unknown could change the route.
   - Separate supplied evidence from evidence to collect.
   - When several causes fit, pick the smallest discriminating check and state what each result changes.
   - *Example:* Export latency doubled after deploy (SQL locks vs cold cache). Check query time and cache hits on one trace: slow SQL routes to locks/indexing; fast SQL with misses routes to cache warm-up.
   - Ask the decision owner only when evidence cannot settle a material choice.
2. **Work backward from acceptance**
   - For each separately acceptable outcome, name the output, consumer, and consumer check.
   - Keep a shared cause or inseparable change with one owner.
   - Explain each ordering constraint as a missing input, decision, approval, or shared mutable resource.
   - Start independent work together only when outputs can be reconciled and the handoff earns its cost. Name the evidence making outputs comparable. If missing, establish it before combining conclusions; independent preparation may proceed.
   - **Alternative proofs** — State common requirements once and minimum evidence per route separately. Check each route alone, then when none holds. A missing field fails only routes requiring it. An invalid artifact never invalidates a separate authenticated proof. Reconcile conflicting admissible records on the same fact instead of picking by arrival order. Missing source coverage is neither counterevidence nor a backfill/remediation mandate unless an independent rule requires that record.
3. **Hand off a decision, not a roster**
   - State the first ready action and why, what waits and for what, and how combined evidence demonstrates the user's outcome.
   - Name the accountable owner if known, or the needed capability otherwise. Leave local implementation choices local.
   - Verify a new owner can locate inputs, start without guessing cross-team decisions, and tell success from an inconclusive result.
   - Write the synthesis once in the parent. Pass follow-up children only unresolved scope/locators, next discriminating check, and four incompressible boundaries: cutoff/time point, admissible-evidence redlines, read-only vs writeback authority, and permission to remain unresolved.
   - Keep the plan in the existing record unless a separate artifact is requested or needed for handoff.
4. **Replan on evidence**
   - Compare the original request with what now holds. Name the changed assumption and affected actions.
   - Set aside new difficulties leaving the user's outcome unchanged unless a required check depends on them.
   - Continue only when the next observation could change a decision or the next action closes a real gap.
   - Preserve independent results. A planning request ends at the plan.
