---
name: frame-problem
description: Frame ambiguous research or engineering work and develop stakeholder requirements, scope, acceptance, and unresolved decisions. Use for problem exploration, a new-system or product requirements brief, or when evidence challenges the current solution direction.
---

# Frame an engineering problem

## Establish the working situation

Understand what prompted the work, who has the problem (internal operators, analysts, and maintainers are stakeholders too), their current workflow, and what a better outcome enables, inspecting supplied evidence and existing behavior. Treat a requested implementation as a candidate solution and investigate the underlying need. Use existing frames for accepted defects; for ambiguity, draw from [the method guide](references/design-methods.md) and capture evolving understanding in [the frame template](templates/problem-frame.md).

Establish mode and authority:
- **Mode choice**: If general tasks leave preference open, offer roadmap planning vs a quick MVP test (concrete first outcome + effort tradeoff); honor explicit choices. A **quick MVP** uses a compact brief (question, scope, assumptions, interfaces, checks, budget, stop point) and permits prototype code without a full product spec; durable changes, migrations, and consequential operating behavior require an appropriate requirements basis; tiny corrections inherit existing contracts. Reuse valid work and keep user requirements, provisional assumptions, and optional hardening distinct.
- **Human checkpoints**: For unapproved consequential interpretations, return a reviewable scope/approach proposal (behavior, exclusions, alternatives, tech/reuse, effort) before developing dependent details. Planning mode, explanation requests, or technical reviews never approve agent-proposed product meanings; reuse prior real approvals without re-asking; ticket creation and implementation remain separate permissions.

## Explore and specify requirements

- Map actors, decisions, data flows, boundaries, dependencies, and failure consequences (intended vs observed); separate observations, assumptions, preferences, and explanations, challenging overloaded terms and testing competing frames (e.g., slow workflow = computation vs visibility vs queue policy vs manual reconciliation).
- Use sources, walkthroughs, data exploration, authorized interviews, and informative probes; record contradictions and open questions without ever inventing stakeholder feedback. Discovery needs no fixed hypothesis, acceptance number, or solution—a better question or explanation map can finish it.

When a build is intended, use [the requirements/PRD brief](templates/requirements-brief.md) for roadmap/durable delivery (or only needed compact-brief decisions for quick MVPs):
- Stakeholders, current journey/problem evidence, proposed outcome, and non-goals.
- Observable behavior, domain/data rules and units, success and failure/recovery paths, affected consumers, and compatibility/migration rules.
- Operating target and measurable quality constraints with workload, boundary, units, and target status ("fast," "accurate," or "production grade" alone are not acceptance).
- Acceptance checks plus source, status, and owner of each consequential requirement/open choice.

Inspect existing docs/code/evidence for currency and contradictions first ("PRD" in a title is not agreement; a concise existing issue suffices if decisions are present), preserving caller IDs and terminology without introducing a new numbering scheme. Classify unknowns by the next action they block: unanswered product choices may permit a labeled exploratory spike (question, scope, stop boundary) that never becomes an accepted requirement or release readiness. Resolve choices within authority, seek steering only outside it, and continue unaffected framing/analysis meanwhile.

## Compare options and converge

When comparison is productive, state a provisional frame covering status quo, process/ops changes, existing-system edits, and new approaches—generating genuinely distinct alternatives without straw options. Compare value, scientific support, stakeholder fit, compatibility, maintainability, observability, reversibility, operating risk, and cost; mark unknowns instead of inventing numeric scores, probe key distinguishing assumptions, and accept larger redesigns when local patches cannot meet operating requirements.

Report learning, credible paths, next useful inquiry, and resource implications at discovery checkpoints, seeking decisions only when scope, substantial resources, or authority change. Converge when evidence supports a decision—recording consequential decisions with real alternatives and revisit conditions in the project's existing format, then handing off requirements, behavior, constraints, tradeoffs, uncertainty, and verification (or concluding with synthesis and no build commitment; this method never auto-dispatches design/delivery).

Maintain one canonical local project artifact (or caller-chosen record), posting a substantive chat explanation (outcome, key requirements/changed understanding, evidence, remaining decisions, next accountable action, exact record link, compact table/excerpt/visual, focused attachment only when useful—never upload whole briefs instead of explaining; include needed content inline + smallest accessible item if local links are inaccessible). Verify readers can separate need from solution, see preserved disagreement rather than manufactured consensus, and distinguish reframing/discovery/valid negative results from failed repairs—honoring task budgets without introducing a squad or repair counter.
