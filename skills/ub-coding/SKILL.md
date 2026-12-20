---
name: ub-coding
description: Apply scoped ub-mode-inspired coding discipline to authorized software changes or maintained analytical code, using behavior-first tests and risk-matched quality checks.
---

# Scoped software construction

Original adaptation of [ub-mode](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md) (MIT; not a claim of full upstream compliance).

Confirm accepted behavior, candidate, allowed paths, test command and quality profile. For deterministic code, write a failing behavior test, observe the failure, implement the smallest coherent fix and verify regressions. Explain any testing gap. For model-only changes skip TDD and compare decisions on representative scenarios. A prompt wording check cannot demonstrate model judgment.

Inspect the data model and boundaries first: keep state ownership explicit, validate external inputs at entry, ensure retry/idempotency safety where required, reproduce and fix root causes, and refactor in small checked steps (escalating system-model changes to the design owner).

Match profile depth using runtime `crapper`, `dryer`, `mutator`, and the repo quality runner in the configured environment (never opportunistically install project dependencies during review):
- **Quick MVP**: Verify promised demo and correctness within the compact brief.
- **Standard**: Add coverage/complexity and duplication checks on affected code, plus Ruff for Python.
- **Rigorous**: Add targeted mutation and risk-specific integration/failure checks.

Run tests and coverage with the project's interpreter. Prefer the project's Ruff (`.venv/bin/ruff`) and use the host Ruff only when absent. For the host tools, use the configured runner or toolkit directory even when the commands are missing from PATH. On hosts with command links, also check `~/.local/bin`. Never retry a failed project check with a different version to get a pass.

Missing required checks are gaps, never `PASS`. Explain what a fallback established and what remains unchecked. Manual inspection and coverage alone cannot establish a clean lint or duplicate scan. Treat metrics with judgment—preserve justified exceptions, expose unsupported languages or uncovered paths, avoid repo-wide cleanup and honor explicit stop conditions.

Return behavior, candidate (commit the candidate on the task branch before handing off to independent review so review targets a fixed commit), commands/results, review needs, and limits (keeping raw logs in child evidence). Delegated pushes of independently `PASS`-verified commits onto an explicitly authorized dev/milestone integration branch are permitted (never unverified work, never `--force`, and never `main`, `master`, or production/release branches without explicit release authority; unrelated cleanup/releases need explicit task authority).
