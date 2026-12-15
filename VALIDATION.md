# Validation

The public package contains nine agent profiles, five squad presets and twelve method skills. The generated bundle is a local inventory of prompts and complete skill archives. Execution belongs to Multica and the selected runtime.

## Reproduce local checks

Run from the repository root with Python 3.12 or newer. These offline tests use temporary directories, authored fixtures and a simulated Multica CLI; they do not create live workspace objects.

```bash
python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
python3 -B -m unittest discover -s examples/analytics-to-engineering -p 'test_*.py' -v
python3 -B -m unittest discover -s examples/code-to-reliable-delivery -p 'test_*.py' -v
python3 -B scripts/prepare.py
```

The same offline checks run in the [GitHub Actions validation workflow](.github/workflows/validation.yml) for pull requests targeting `main` and pushes to `main`.

The checks cover complete resource packaging, deterministic archives, unsafe-path rejection, installer reconciliation, setup configuration, ticket seeding and launch safeguards, and quality-evidence interpretation. The teaching examples cover cookbook quantity parsing and an offline article-preview compiler using fictional inputs.

## Local verification — 2026-12-15

| Check | Observed result |
| --- | --- |
| Python 3.12 offline suites | 82 script tests, 10 analytics tests and 12 delivery tests passed. |
| Package | All twelve skills passed frontmatter validation. All relative Markdown references resolved. Generated default, `GC` and `team-a` bundles each contained twelve complete archives. |
| Shared server simulation | A fake CLI hosted unprefixed, `blue` and `blue-dev` installations. Refresh restored a missing skill and corrected a foreign binding without changing the other installations. A conflicting custom squad name failed before writes. |
| Direct pilot routing | Simulated seeding parked Solo and Pair work with the engineer. Tests exercised owner and reviewer changes, distinct prefixes, and direct versus squad launch. |
| Solo exercise | On P10 the engineer reproduced the typo, corrected it, checked both labels and inspected the diff. The focused rerun needed no metrics backend or review handoff. |
| Local review exercises | On P11 an engineer repaired both boundary reports together and a separate reviewer closed the original finding. On P12 and P13 independent reviews both closed the old boundary defect. P12 passed. P13 failed on reordered input despite passing the author's suite. |

The exercises used the generated instructions and disposable fixtures. Review handoffs were relayed locally. They did not exercise live Multica permissions, mention routing, automatic wakeups or billing.

The generated Software Delivery squad prompt went from 6,433 to 2,293 whitespace-separated words compared with `9faee7f`. This measures the prompt file alone. Compare equivalent outcomes and actual run usage before drawing conclusions about cost or speed.

## Local verification — 2026-10-30

| Check | Observed result |
| --- | --- |
| Offline script suite | 66 tests passed. |
| Quantity-analysis example | 10 tests passed. |
| Article-preview example | 12 tests passed. |
| Generated package | Nine agent prompts, five squad policies and eleven complete skill archives generated. |

These results apply to the local source and offline fixtures. Live workspace acceptance remains a separate check below.

## Host and runtime checks

Follow the [setup and test guide](docs/new-workspace-pilot.md) to provision tools and check a real execution host. With the configured tools environment, run the disposable known-success and known-failure fixtures:

```bash
TOOL_BIN="/absolute/path/to/tools/venv/bin"
"$TOOL_BIN/python" -B scripts/test_toolkit_smoke.py --bin "$TOOL_BIN"
```

A successful host check establishes tool behavior under that account and environment. Managed-agent access, instruction delivery, callbacks, independent review, budgets and human decision boundaries require the [behavioral acceptance cases](docs/pilot-acceptance.md). Record the actual environment and observed evidence in your private workspace.

## Evidence limits

Passing packaging and simulated-CLI tests establishes local behavior under those fixtures. A completed agent run is not automatically a behavioral pass. Instruction-based gates depend on the configured runtime and agents; the installer does not mechanically enforce them. No performance, cost, scientific reproduction or production-readiness claim follows from these checks.

The research journey is illustrative. The analytics and delivery examples use authored teaching inputs; their results do not establish broad data coverage or production integration. Validate PDF extraction, rendering and interpretation in the actual worker runtime using the [PDF capability checklist](docs/pdf-capabilities.md#check-the-configured-worker-before-relying-on-it).

For publication checks and the boundary between source files and local evidence, see [publishing this repository](docs/publication.md).
