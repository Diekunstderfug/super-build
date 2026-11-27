---
name: explain-work
description: Explain research, analysis, technical design, or implemented work in terms of stakeholder need, mechanism, tradeoffs, evidence, and project fit. Use for a quick rundown, design walkthrough, stakeholder explanation, or an optional teaching conversation; it does not automatically create a specification or course.
---

# Explain the work and its purpose

## Choose the explanation the reader needs

Identify what the reader wants to understand or decide and their baseline context; ask a focused question only when a missing distinction materially changes the explanation. Keep quick rundowns quick, and if an explanation did not land, change framing or example rather than repeating the same terms at greater length. Select only needed parts of this method—use [explanation patterns](references/explanation-patterns.md) for deeper walkthroughs or contrasting audiences.

## Establish what the artifacts support

Inspect the source backing the explanation (task, paper, data/result, design, code/diff, test output, or product brief), preserving candidate/source identity and surfacing any doc-vs-code discrepancies. Keep **proposed**, **implemented**, **inspected**, **tested**, **measured**, and **verified** claims distinct (local tests establish neither adoption, production readiness, nor business benefit). Cite decisive artifacts near each claim, flag missing evidence, and explain unbuilt designs as proposals without reconstructing fictional implementations.

## Connect purpose, mechanism, and fit

Open with the useful outcome and stakeholder situation, then trace one concrete case (trigger → decisions/transformations → output → consequence), defining unfamiliar terms on first use while preserving established project vocabulary. Explain why the design fits—its decisive tradeoff (separating recorded rationale from interpretation), relevant failure conditions/counterexamples, and clarifying diagrams or worked examples without decorative architecture sprawl.

Link work to project outcomes only along supported steps: capability changes behavior → changed behavior may improve an outcome → evidence must support each claim. Surface dependencies and operating assumptions without turning plausible benefits into established fit or research results into feature mandates.

## Explain interactively when useful

For teaching, explain one coherent idea, walk through an example, and offer a small application or teach-back prompt—targeting specific misconceptions. Keep participation optional: never quiz before answering a simple question, claim mastery without a response, or turn follow-ups into a course or mandatory loop.

## Finish at the requested depth

Deliver a usable explanation with material uncertainty and a next decision only when needed. Persistent notes or formal deliverables require explicit workflow/request scope; this skill never initiates implementation, dispatches agents, approves technical work, or adds gates, terminology, or retry counters.
