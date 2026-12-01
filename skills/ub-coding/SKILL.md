---
name: ub-coding
description: Apply scoped ub-mode-inspired coding discipline to authorized software changes or maintained analytical code, using behavior-first tests and risk-matched quality checks.
---

# Scoped software construction

Original adaptation of [ub-mode](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md) (MIT; not a claim of full upstream compliance).

Confirm accepted behavior, candidate, allowed paths, test command, quality profile, and budget. Make the smallest coherent change achieving the outcome: write an honest failing behavior test, observe meaningful failure, implement, and verify regressions (explain when automated tests are impractical; implementation-mirroring tests are not evidence).

Inspect the data model and boundaries first: keep state ownership explicit, validate external inputs at entry, ensure retry/idempotency safety where required, reproduce and fix root causes, and refactor in small checked steps (escalating system-model changes to the design owner).

Match profile depth using runtime `crapper`, `dryer`, `mutator`, and the repo quality runner in the configured environment (never opportunistically install project dependencies during review):
- **Quick MVP**: Verify promised demo and correctness within the compact brief.
- **Standard**: Add coverage/complexity and duplication checks on affected code.
- **Rigorous**: Add targeted mutation and risk-specific integration/failure checks.

Missing required checks are gaps, never `PASS`. Treat metrics with judgment—preserve justified exceptions, expose unsupported languages or uncovered paths, avoid repo-wide cleanup, and never treat re-activation of an exhausted budget as fresh budget.

Return behavior, candidate (commit the candidate on the task branch before handing off to independent review so review targets a fixed SHA rather than a dirty tree), commands/results, review needs, and limits (keeping raw logs in child evidence). Delegated pushes of independently `PASS`-verified commits onto an explicitly authorized dev/milestone integration branch are permitted (never unverified work, never `--force`, and never `main`, `master`, or production/release branches without explicit release authority; unrelated cleanup/releases need explicit task authority).
