---
name: ub-review
description: Independently review software correctness and test effectiveness via scoped ub-mode-inspired inspection, adversarial counterexamples, and profile-matched complexity, duplication, and mutation checks.
---

# Independent software and test review

Original adaptation of [ub-mode](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md) (MIT).

Inspect the exact accepted candidate, base-to-candidate diff, criteria, and affected contracts (never rely solely on working-tree `--changed` flags for committed candidates). Trace acceptance rules to observable assertions; examine failure paths, boundaries, state, resources, and concurrency; construct counterexamples and challenge vacuous tests that pass when behavior breaks. Reuse valid unchanged evidence and run missing material checks.

For a follow-up review, compare the last reviewed revision with the repair. Check each open finding against its original expectation and finish any deferred checks. Reuse a result only while its inputs, fixtures, dependencies, configuration and contracts still match. Record the change that invalidated earlier evidence, even if the relevant code lies outside the diff.

Merge reports only when the broken behavior, cause and closure check agree. Preserve distinct examples. If a fix restores a filter boundary but starts sorting the results, close the boundary finding and record the order regression separately. Reopen a settled finding under its original ID when new evidence contradicts the previous verdict. Repeated comments alone leave that verdict unchanged.

Apply assigned profile depth (`quick-MVP`, `standard` + complexity/coverage & duplication, `rigorous` + targeted mutation & integration/failure checks; require a green baseline before mutation). Use configured quality/project commands with bounded paths, workers, and wall time—tools supply evidence, not verdicts, and unavailable required checks are `BLOCKED` or partial (never invent mutation-score quotas or demand future roadmap features):
- **Python**: For standard and rigorous checks, use the project's Ruff (`.venv/bin/ruff`) or the host Ruff if absent. Keep tests and coverage in the project environment. Before declaring a tool unavailable, check the configured runner, toolkit directory and any host links in `~/.local/bin`. A manual review cannot close a missing required scan.
- **Crapper**: Missing coverage or zero analyzed functions != pass; upstream `< 10` is strict whereas CLI threshold `10` permits equality.
- **Dryer**: Pass `0.8` explicitly when using that policy (default is `0.82`; candidate hits can still exit `0`); judge semantic duplication and keep justified exceptions.
- **Mutator**: Separate survivors, uncovered sites, zero executed sites, compile errors, and timeouts; invalidate cached kills after test/dependency edits; Python wrapper runs never certify C/C++ or CUDA kernels.

Complete the reviewable scope in one consolidated batch (if a broken prerequisite halts testing, name unchecked areas + resumption rule). Classify items as `demonstrated defects`, `suspicions` (investigate first), `evidence gaps`, `conflicting requirement/design expectations` (escalate to decision owner before repair), or `optional improvements` (never redefine acceptance), recording location, evidence, violated criterion, impact, and closure check for every blocker. Author diagnostic tests freely, returning production fixes to the author (if a reviewer edits production code, another qualified reviewer must approve it).

Update the existing review record with candidate, scope, executed checks, findings, and limits; re-review only repairs and affected regressions unless new evidence warrants broadening, and report serious new defects even when an explicit stop applies. Technical `PASS` clears the gate for delegated dev/integration landing while granting no human scope approval, `main`/`master`/production release, or broader authority.
