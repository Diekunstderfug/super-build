---
name: explain-work
description: Explain research, analysis, design, or code in terms of stakeholder need, mechanism, tradeoffs, evidence, and project fit. Use for quick rundowns, design walkthroughs, stakeholder briefings, or optional teaching—without creating unrequested specs or courses.
---

# Explain the work and its purpose

## Match reader, depth, and artifacts

Identify what the reader needs to understand or decide and their baseline context. Ask a question only when a missing distinction materially alters the explanation. Keep quick rundowns brief. If an explanation misses, use the reader's reply to change the framing or example. Consult [explanation patterns](references/explanation-patterns.md) for walkthroughs, different audiences, teaching follow-ups and inconclusive results.

Inspect the backing artifact (task, paper, data/result, design, code/diff, test output, brief), preserving source/candidate identity and surfacing doc-vs-code mismatches. Keep **proposed**, **implemented**, **inspected**, **tested**, **measured**, and **verified** claims distinct (local tests prove neither adoption, production readiness, nor business impact); cite artifacts beside claims, flag evidence gaps, and present unbuilt designs as proposals rather than fictional builds.

## Connect purpose, mechanism, and project fit

Lead with the stakeholder situation and useful outcome, then trace one concrete case (`trigger → decisions/transformations → output → consequence`), defining new terms on first use while keeping project vocabulary. State the decisive tradeoff (recorded rationale vs your interpretation), relevant failure/counterexample cases, and a clarifying example or diagram without decorative architecture sprawl.

Chain project impact only as far as evidence reaches (`capability → behavior change → outcome improvement`), surfacing dependencies and operating assumptions without turning plausible benefits into proven fit or research findings into feature mandates.

## Optional teaching and clean finish

When teaching, cover one coherent idea + concrete example and offer an optional application or teach-back prompt targeting likely misconceptions—never quiz before answering a direct question, claim mastery without a reply, or turn follow-ups into a course/loop. Close at requested depth with material uncertainty and any needed next decision; persistent notes/specs require explicit request scope, and this skill never starts builds, dispatches agents, grants technical approval, or adds gates/IDs/retry counters.
