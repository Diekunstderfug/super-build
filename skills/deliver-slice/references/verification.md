# Build evidence that can change the decision

Use to design checks, reconcile post-implementation coverage, and prepare independent review handoffs.

## Select coverage by behavior and risk

Choose checks proportional to affected risks (run project-mandated suites regardless; explain omitted material risks; high line coverage != meaningful expectations):

| Change / risk | Useful evidence | Gap to avoid |
| --- | --- | --- |
| Domain rule / state transition | Allowed & forbidden transitions, boundaries, multi-step invariants | Happy-path only; asserting private helper calls |
| Defect fix | Fails on original revision, passes on fix | Passes on both or fails from unrelated setup |
| API / schema / consumer | Contract & compatibility checks, real consumer path | Server-only checks while consumer semantics shifted |
| Persistence / migration | Representative data, interrupted/restart migration, recovery rehearsal | Empty-DB schema test only |
| Concurrency / retries | Duplicate, reordered, delayed, concurrent ops on real store/lock | Sequential in-memory fake claiming cross-process safety |
| Dependency failure | Timeout, partial payload, outage, retry/fallback bounds | Mocking every dependency to succeed |
| Analytics / algorithm | Known answers, invariants, fair comparator, numerical tolerance | Oracle computed by the same code under test |
| UI / ops journey | End-to-end visible states (empty, loading, error, recovery) | Component snapshots treated as workflow proof |
| Performance / capacity | Representative workload, stable metric, baseline, limits, uncertainty | Single best run or microbenchmark as deploy guarantee |

Specify preconditions, input/trigger, expected observable behavior, criterion, revision/env, and command; label outcomes `passed`, `failed`, `not run`, or `blocked` (planned != executed; env failure != assertion failure). Check the overall milestone envelope alongside unit assertions: report raw measurements + missing owner decision when a performance/accuracy threshold is unset (never invent a post-hoc threshold or call the target accepted), and revisit design/acceptance if a local fix alters the operating envelope.

## Reconcile design with built code

Diff actual code and contracts against criteria (`Criterion | Boundary | Evidence | Covered / gap / not delivered / blocked`), catching new states, fields, branches, or dependencies missed in initial test planning. Keep test-design reasoning separate from executed results, and treat extra design ideas as non-blocking unless they expose a real contract break or the owner updates acceptance.

## Independent verification and targeted repair

Supply task/criteria, exact revision/diff, requirements/design and gate scope, contracts, test commands/outputs, assumptions, and prior findings via canonical links + substantive chat summary + focused excerpts (never raw source trees/logs or persuasive prose alone; add domain-qualified expertise where stakes demand it—a role title alone never supplies it). Review contract quality, design fit and justified departures, failure handling, test sufficiency, and acceptance coverage. Verifiers return `PASS`, `FAIL`, or `BLOCKED` for the named candidate and transition; every blocking finding states:
- **Finding / criterion**: violated behavior or unresolved blocker (preserving caller IDs).
- **Evidence**: location, input, observed result, reproduction setup.
- **Consequence**: why it blocks this transition.
- **Owner & closure check**: repair owner and observable closure test.

Keep suggestions separate and consolidate overlapping defects. Authors repair and re-run affected checks; reviewers verify closure and plausible regressions without re-running unrelated expensive suites unless justified (a reviewer authoring a substantive production fix becomes its author and requires another qualified reviewer). Preserve per-problem repair attempts and check history across reassignments (initial review, local red/green loops, and exploration are exempt; record why the approach changed and preserve prior attempts). Implementation `PASS` neither proves scientific claims nor grants release authority—state exact judgments covered.

## Inspect the rendered interface

Capture the states that show the change during the browser or device check. For a keyboard focus fix, press Tab to reach the same control on both revisions and show the focus ring in context. Match the viewport, zoom, theme and synthetic data. For a new screen show the working state. If the baseline cannot be reproduced, label the candidate alone and leave the comparison open.

Open the images at a readable size. Check the intended state is visible and safe to share. Tie each view to its revision and refresh affected views after repairs. An independent reviewer checks the images against the candidate and criteria, reproducing uncertain states as needed. Keep interaction checks alongside the pictures. A focus ring in one frame cannot establish the full Tab order.
