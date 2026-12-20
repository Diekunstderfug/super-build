---
name: frame-problem
description: Frame ambiguous research or engineering problems and specify stakeholder needs, scope, measurable acceptance, and open decisions. Use for discovery, new-system/product PRDs, or revisiting direction when evidence challenges a proposed solution.
---

# Frame an engineering problem

## Establish situation, mode, and checkpoints

Inspect supplied evidence and current behavior to identify the trigger, affected stakeholders (internal operators, analysts, and maintainers count too), current workflow, and desired outcome—treating requested implementations as candidate solutions and probing the underlying need. Reuse accepted frames for known defects; for ambiguity, use [the method guide](references/design-methods.md) and [the frame template](templates/problem-frame.md).

- **Mode and checkpoints** — Use the requested outcome to choose the route. If a decision affects scope or risk, explain the choices and resolve only what is missing. Reuse existing authorization. Separate requested work, assumptions and optional hardening. Planning alone grants no implementation or backlog authority.

## Explore and specify requirements

Map actors, decisions, data flows, boundaries, dependencies, and failure consequences (intended vs observed); separate observations, assumptions, preferences, and explanations, disambiguating overloaded terms and testing rival frames (e.g., slow workflow = compute vs visibility vs queue policy vs manual reconciliation). Use sources, walkthroughs, data exploration, authorized interviews, and probes—never inventing stakeholder feedback. Discovery needs no fixed hypothesis, acceptance threshold, or build plan; a sharper question or explanation map can finish it.

When a build is intended, inspect existing repo docs, shared workspace docs, code, and evidence for currency and contradictions first (`"PRD"` in a title != agreement; a concise existing issue suffices when decisions are present; preserve caller IDs/terms without inventing new numbering), then capture in [the requirements/PRD brief](templates/requirements-brief.md) (or compact-brief subset for quick MVPs):
- Stakeholders, current journey/evidence, target outcome, and non-goals.
- Observable behavior, domain/data rules & units, success and failure/recovery paths, consumers, and compatibility/migration rules.
- Operating target, measurable quality bounds (workload, boundary, units, target status) and existing behaviors and metrics to preserve. "Fast", "accurate" or "production grade" alone are insufficient.
- Acceptance checks plus source, status, and owner of each consequential requirement or open choice.

Group unknowns by the action they block: unresolved product choices may justify a labeled exploratory spike (question, scope, stop rule) without turning the spike into an accepted requirement or release pass. Resolve routine choices locally and progress unaffected work while awaiting out-of-authority steering.

## Compare options and converge

When comparing paths, cover status quo, process/ops shifts, existing-system edits, and new builds using genuinely viable options (no strawmen) across value, scientific support, stakeholder fit, compatibility, maintainability, observability, reversibility, ops risk, and cost—flagging unknowns instead of inventing numeric scores, probing distinguishing assumptions, and accepting larger redesigns when local patches fail operating bounds.

Checkpoint learning, viable paths, next inquiry, and resource cost—escalating only when scope, substantial resources, or authority shift. Converge when evidence supports a choice, logging consequential decisions, alternatives, and revisit triggers in one canonical repo-tracked file or shared workspace doc and handing off requirements, behavior, constraints, tradeoffs, uncertainty, and checks (or finishing with synthesis and no build; never auto-dispatching design/delivery). Return a substantive summary per your shared working contract separating need from solution, preserving real disagreement, and distinguishing discovery/reframing/negative findings from failed repairs without adding a squad or retry counter.
