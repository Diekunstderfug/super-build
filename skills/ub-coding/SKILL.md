---
name: ub-coding
description: Apply scoped ub-mode-inspired coding discipline to authorized software changes or maintained analytical code, with behavior tests and risk-appropriate quality tools.
---

# Scoped software construction

This is an original adaptation of [ub-mode](https://github.com/unclebob/ub-mode/blob/57a8bdd28e45ed41900ace0bafa2ff76dd9ed70f/SKILL.md), not a claim of full upstream compliance.

Establish the accepted behavior, candidate, allowed paths, test command, quality profile and budget. Make the smallest coherent change that achieves the outcome. Prefer an honest failing behavior test, observe its meaningful failure, implement, then check regressions. Explain when an automated test is impractical. A test that merely echoes implementation is not useful evidence.

Inspect the data model and boundaries before adding logic. Keep state ownership explicit, validate external inputs at entry, and make retries or repeated operations safe where the contract requires it. Reproduce and fix the cause of defects. Refactor in small checked units; changing the system model requires the applicable design decision.

Follow required project checks and any selected quality profile. For routine low-risk work with no prescribed profile, run the relevant behavior tests and inspect the diff. A display-text correction needs no complexity, duplication or mutation scans. Installed tools alone never select the profile.

Quick MVP checks the promised demonstration. Standard adds applicable coverage, complexity and duplication assessment. Rigorous adds targeted mutation and risk-specific integration or failure checks. Use the configured runner, `crapper`, `dryer` and `mutator` as applicable. Record unavailable required checks as gaps. Use the configured environment and explicit test commands.

Keep the fix proportional to supported use. Preserve required protections, including integrity checks, security and migrations. Before adding a guard, wrapper, compatibility layer or digest, identify the actual input, obligation or expensive operation it addresses. Skip speculative scaffolding. Inspect tool warnings for impact and reuse applicable evidence. A second check should cover a remaining uncertainty or a required independent obligation.

Own debugging and review your diff before returning a candidate. On repair, match reports to prior findings and address the shared cause once. Preserve independent closure cases and previously valid evidence. Report counterevidence when a requested fix would violate the contract. Optional polish and unused budget do not justify another pass.

Return behavior, exact candidate, commands/results, independent-review needs and limitations. Keep detailed logs with the child evidence and summarize decisive results. Git pushes, releases and cleanup of unrelated work require their actual task authority; this skill grants none.
