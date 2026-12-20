# Validation

The public package contains ten agent profiles, six squad presets and seventeen skills. The generated bundle is a plain-text prompt package (`build/multica/{agents,squads}/*.md` plus `squad.md`) and a `bundle.json` SHA-256 inventory validated directly against `skills/<name>/` without intermediate `.zip` archives. It does not implement a separate agent runtime. Historical results below retain the counts of the package checked on their stated date.

## Reproduce local checks

Run from the repository root with Python 3.12 or newer. These offline tests use temporary directories, authored fixtures and a simulated Multica CLI; they do not create live workspace objects.

```bash
python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
python3 -B -m unittest discover -s examples/analytics-to-engineering -p 'test_*.py' -v
python3 -B -m unittest discover -s examples/code-to-reliable-delivery -p 'test_*.py' -v
python3 -B scripts/prepare.py
```

The same offline checks run in the [GitHub Actions validation workflow](.github/workflows/validation.yml) for pull requests targeting `main` and pushes to `main`.

The checks cover UTF-8 skill source validation, deterministic plain-text bundle generation without `.zip` archives, unsafe-path rejection, `--base-revision`-guarded direct skill-file reconciliation, setup and project configuration, runtime collaboration helpers, ticket seeding and launch safeguards, and quality-evidence interpretation. The teaching examples cover cookbook quantity parsing and an offline article-preview compiler using fictional inputs.

## Local verification — 2026-12-20

The offline run passed 134 script tests and both example suites (10 analytics and 12 delivery tests). The generated bundle matched the source for 10 roles, 6 squads and 47 files across 17 skills. All 18 skill entry points, including Orca's separate collaboration skill, parsed with PyYAML and matched the local compiler's names and descriptions.

With the simulated CLI, a full project audit found pending cards on unassigned drafts and in paused and archived projects. An incomplete history produced a partial report and a nonzero exit while preserving other results. Two offline model scenarios checked direct review and squad decisions with supplied evidence. Both kept a required check open when the same failure appeared on the baseline and candidate. These checks did not exercise live dispatch or inbox delivery.

## Local verification — 2026-11-29

| Check | Observed result |
| --- | --- |
| Offline script suite | 108 tests passed. |
| Quantity-analysis example | 10 tests passed. |
| Article-preview example | 12 tests passed. |
| Generated package | Nine agent prompts, six squad policies (`squad.md` default alias) and `bundle.json` SHA-256 inventory across fourteen validated UTF-8 skill directories (no `.zip` archives). |

These results apply to the local source and offline fixtures. Live workspace acceptance remains a separate check below.

## Host and runtime checks

Follow the [setup and test guide](docs/guides/new-workspace-pilot.md) to provision tools and check a real execution host. With the configured tools environment, run the disposable known-success and known-failure fixtures:

```bash
TOOL_BIN="/absolute/path/to/tools/venv/bin"
"$TOOL_BIN/python" -B scripts/test_toolkit_smoke.py --bin "$TOOL_BIN"
```

A successful host check establishes tool behavior under that account and environment. Managed-agent access, instruction delivery, callbacks, independent review, explicit limits and human decision boundaries require the [behavioral acceptance cases](docs/workflow/pilot-acceptance.md). Record the actual environment and observed evidence in your private workspace.

For [`plan-work`](skills/plan-work/SKILL.md), compare planning-only issues on the same Lead before and after binding the skill. Keep the wording fixed except for whether the evidence can be joined; never name the skill or prescribe parallelism. In the 2026-11-30 pilot, both post-install runs read the skill and distinguished parallel preparation from dependent conclusions. Neither dispatched workers. Both the baseline and post-install shared-ID plans overstated missing observations as confirmed loss. A passing invocation is not a passing inference: require an independent latency bound or terminal evidence before accepting a loss claim. The two matched pairs do not establish speedup or response to a later callback. Keep per-issue identifiers, timings and trace evidence private under the [publication policy](docs/guides/publication.md).

In a separate live trial on 2026-12-01, an Analyst's threaded reply disproved the premise for a parked queue investigation. Multica attributed the Lead's callback to that reply; the run started two seconds later. Lead revised the parent plan and cancelled the unassigned child, which recorded zero runs. The initial plan already anticipated this outcome. This verifies execution of a conditional plan, not invention of a new route after unforeseen evidence.

In a later trial the Lead anticipated split shipments before seeing any source records, so that result did not count as unforeseen. An additional source audit invalidated a receipt the Lead had already accepted: it came from training replay, not the live ledger. After the worker returned raw fields without a recommendation, the Lead retracted the earlier count, preserved separately authenticated evidence and revised the existing child to check both destinations against live sources. No implementation was launched. This is one observed response to unforeseen evidence, not an estimated success rate.

A two-worker trial distinguished a missing production reference from a contradictory receipt. The Lead waited on the first callback, accepted independently authenticated receipts where the ledger lacked coverage, and held only the boxes that two valid final records explicitly disagreed on. The existing, unassigned child was narrowed to those boxes and did not run. The brief supplied the business acceptance rule; the traces did not show an explicit planner skill file read in this trial, so the result is not an isolated measure of the skill's effect.

## Evidence limits

Passing bundle-validation and simulated-CLI tests establishes local behavior under those fixtures. A completed agent run is not automatically a behavioral pass. Instruction-based gates depend on the configured runtime and agents; the installer does not mechanically enforce them. No performance, cost, scientific reproduction or production-readiness claim follows from these checks.

The research journey is illustrative. The analytics and delivery examples use authored teaching inputs; their results do not establish broad data coverage or production integration. Validate PDF extraction, rendering and interpretation in the actual worker runtime using the [PDF capability checklist](docs/guides/pdf-capabilities.md#check-the-configured-worker-before-relying-on-it).

For publication checks and the boundary between source files and local evidence, see [publishing this repository](docs/guides/publication.md).
