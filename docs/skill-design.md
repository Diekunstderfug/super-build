# How the skills are designed

Agent profiles define responsibility and judgment, squads select the loop and stop conditions, and domain skills teach reusable methods ([configuration layers](design.md#reusable-agents-selectable-loops)). Keep version-sensitive commands, flags and metadata in the runtime's collaboration skill: `multica-collab` on Multica, `orca-collab` in the [Orca integration](../integrations/orca/README.md).

The package structure follows the [Multica Best Practices skill library](https://github.com/it235/multica-best-practices) ([MIT license](https://github.com/it235/multica-best-practices/blob/main/LICENSE); source and license checked 2026-11-02): actionable entry points backed by focused references, traceability rules, templates and helpers, without its platform-specific pipeline. The method-level crosswalk is [below](#concepts-carried-over-from-the-reference); broader attribution is in [design.md](design.md#sources-and-attribution).

A skill must work for a direct specialist call and a squad assignment alike. It honors caller references and stop rules, cites code paths inline (never clickable `file://` links), and flags consequential claims for independent review. It never embeds an ID dictionary, retry counter or team pipeline, and never dispatches a squad itself.

## What each package contains

| Layer | Purpose | Good when |
| --- | --- | --- |
| YAML frontmatter | Let an agent select the method for a real request. | Names concrete triggers and the adjacent work that belongs elsewhere. |
| `SKILL.md` | Orient, select mode, execute, assess evidence, deliver or hand off. | Gives enough detail to act and allows justified pivots. |
| `references/` (`.md`) | Deeper methods, judgment dimensions, worked reasoning, failure modes. | Explains key choices and what invalidates a conclusion. |
| `templates/` (`.md`) | Working records for claims, alternatives, data identity, decisions and checks. | Irrelevant fields can be omitted. |
| `assets/` (`.md`, `.json`, `.csv`, `.svg`) | Supporting records, structured data and diagrams. | The procedure explains when to use them. |
| `scripts/` (`.py`, `.sh`) | Reproducible deterministic operations. | Does real work, validates inputs, states limits. No cosmetic scripts. |

[`scripts/prepare.py`](../scripts/prepare.py) requires a root `SKILL.md` of at most **1 MiB** with nonempty `name` and `description` in its YAML frontmatter. The name must match the skill directory. Quote descriptions containing a colon followed by a space, or use a folded YAML block. Each package, including the entry point, may contain at most **512 nonempty UTF-8 files** totaling **8 MiB** or less uncompressed. Only the resource types above are allowed. The compiler rejects dotfiles, hidden directories, `__pycache__` and symlinks.

Keep secrets out of all files. Sync each complete directory so agents can load references on demand. Skill bindings per role are in [`scripts/catalog.py`](../scripts/catalog.py).

## What belongs in team memory

The model makes two separate choices: could an earlier observation change this decision, and could a new finding help a future task? A routine request may need neither. A known issue can justify reading without writing; an unexpected, reproducible result can justify saving without searching first. Lead checks the current document when merging a lesson.

The shared library holds transferable lessons. Project history keeps local evidence, and each task keeps its own authority, review state and delivery record. Follow the [Multica](../skills/multica-collab/references/team-memory.md) or [Orca](../integrations/orca/skills/orca-collab/SKILL.md#memory) procedure. The design draws on [Letta's separate archive tools](https://docs.letta.com/v1-sdk/memory/archival-memory), [Claude Code's selective saving](https://code.claude.com/docs/en/memory#auto-memory) and [Hermes's targeted corrections](https://hermesagent.com/docs/user-guide/features/memory).

## Concepts carried over from the reference

| Reference method | Concept retained | Adaptation here |
| --- | --- | --- |
| `product-manager/multica-pm-requirement-spec` | User need, scope, constraints, dependencies, ambiguity, acceptance. | `frame-problem` starts from needs and rival frames. Acceptance firms up for delivery; inquiry keeps provisional questions. |
| `architect/multica-technical-design` | Current code, components, dependencies, options, risks, verification. | `design-solution` proposes unbuilt work; `deliver-slice` scales design during coding. Minimum diff is never a blanket goal. |
| `tester/multica-test-t1-design` and coverage/design-trace refs | Requirement-derived test dimensions; acceptance-design-check traceability. | Select behavior, failure, boundary, state, integration and ops dimensions without test-count caps or invented requirements. |
| `tester/multica-test-t2-coverage` | Check coverage against the actual diff and expected behavior. | Verify what tests establish, flag material omissions, keep valid unchanged evidence. |
| `reviewer/multica-review-backend` | Review dimensions, actionable findings, blocking vs advisory, closure checks. | Independent review targets consequential claims and diffs; optional polish never reopens a passed gate. |
| `leader/multica-verification` | Map acceptance to observable evidence; separate self-check from independent review. | Log the reviewed candidate and transition; Lead routes evidence instead of repeating review. |
| `tester/multica-test-orchestration` | Clear I/O contracts; method separate from integration. | Multica routing stays in collaboration and squad layers, with no mandatory external platform or fixed document chain. |

From [Skills For Real Engineers](https://github.com/mattpocock/skills) the skills take domain modeling, demonstrable slices, deep modules, empirical prototypes, source-grounded research and behavior-focused review. [Problem framing](../skills/frame-problem/references/design-methods.md) pairs divergent exploration with convergent, evidence-backed choices.

## Evidence status

Each package's `SKILL.md` description says what it does. Tests cover packaging and the collaboration boundary (`test_prepare.py`), helper behavior (`test_multica_collab.py`), the `ub-*` skills (`test_quality_check.py`) and complete file sync (installer tests), and the `examples/` journeys exercise `analyze-data`, `run-experiment` and `deliver-slice`. Not yet shown in a live runtime:

- `review-paper` on real papers, and `extract-paper-pdf` extraction quality and token savings (Docling CLI flags are source-checked only).
- `rsi-cycle` in a live pilot.

## Validation and improvement

Follow [ADR-2](adr/0002-model-evaluation.md): evaluate model-only changes on contrasting cases and reserve TDD for deterministic code. Check layout, resource rules and links first, then run realistic tasks. Does inquiry follow new evidence without inventing product plans? Does delivery meet acceptance and surface operational gaps? Do authoring and review stay independent?

Bundle validation and sync checks never prove runtime capability. Verify resource delivery, PDF and tool access, attachment and reply mechanics, handoffs and review quality in a workspace pilot. See [VALIDATION.md](../VALIDATION.md).
