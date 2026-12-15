# How the skills are designed

Agent profiles define responsibility and judgment. Squads select the loop and own verification and stop conditions. Domain skills teach reusable methods. The shared working contract sends platform work to `multica-collab`. Put the version-sensitive command, flag or metadata contract there, and link the relevant procedure from its entry point. Follow native `multica-platform` behavior for routing, status transitions and delivery.

The [Multica Best Practices skill library](https://github.com/it235/multica-best-practices) informs the package structure (actionable entry points backed by focused references, traceability rules, templates, and helpers) without requiring its platform-specific pipeline. Its [MIT license](https://github.com/it235/multica-best-practices/blob/main/LICENSE) and method-level adaptation crosswalk are recorded here (source and license checked 2026-11-02; see [design.md](design.md) for broader attribution).

Skills serve both direct specialist calls and squad assignments: they honor caller references, inline code paths (never clickable `file://` links), and stop rules without embedding an ID dictionary, retry counter, or team pipeline, flagging consequential claims for independent review without self-dispatching a squad.

## What each package contains

| Layer | Purpose | How to assess it |
| --- | --- | --- |
| Name and description | Let an agent select the method for an actual request. | Identifies concrete triggers and adjacent work belonging elsewhere. |
| `SKILL.md` procedure | Orient, select mode, execute, assess evidence, and deliver/hand off. | Actionable without inventing the method; permits justified pivots. |
| `references/` | Deeper methods, judgment dimensions, worked reasoning, failure modes. | Explains key choices and what invalidates a conclusion. |
| `assets/` or `templates/` | Working state: claims, alternatives, data identity, decisions, checks, structured/visual artifacts. | Supports inquiry/handoff; irrelevant fields stay omissible. |
| Executable helpers (`scripts/`), when useful | Reproducible deterministic operations (`.py`, `.sh`). | Performs real work, validates inputs, exposes limits (no cosmetic scripts). |

The sixteen packages include fourteen domain methods and two skills shared by all ten roles. Sync each complete directory so agents can load references on demand. The entire `team-memory` skill fits in `skills/team-memory/SKILL.md`.

`scripts/prepare.py` validates `SKILL.md` (`<= 1 MiB` at root with required `name` and `description` frontmatter), Markdown-only `references/` and `templates/` (`.md`), vetted `scripts/` helpers (`.py`, `.sh`, such as `skills/multica-collab/scripts/multica_collab.py`), and text `assets/` (`.md`, `.json`, `.csv`, `.svg`) across `<= 512` non-empty UTF-8 files and `<= 8 MiB` total per skill—recording SHA-256 digests in `build/multica/bundle.json` alongside plain-text `build/multica/{agents,squads}/*.md` without intermediate `.zip` archives. Validation fails closed on secrets/`.env`, `.txt` dumps, binary files (including `.png`), dotfiles, `__pycache__`/bytecode, symlinks, path traversal, and unvetted file types. The two runnable fixtures in `examples/` demonstrate reasoning and verification. Host and project installers, quality checks and pilot runners live in `scripts/`.

## What belongs in team memory

The model chooses whether an earlier observation could change this decision and, separately, whether a new finding could help a future task. A routine request may need neither. A known issue can justify reading without writing. An unexpected, reproducible result can justify saving without first searching past tasks. Lead checks the current document when merging a lesson.

This design draws on [Letta's separate archive tools](https://docs.letta.com/v1-sdk/memory/archival-memory), [Claude Code's selective saving](https://code.claude.com/docs/en/memory#auto-memory) and [Hermes's targeted corrections](https://hermesagent.com/docs/user-guide/features/memory). The shared library holds transferable lessons. Project history retains local evidence. Each task keeps its own authority, review state and delivery record. See the [memory procedure](../skills/multica-collab/references/coordination.md#team-memory).

## Concepts carried over from the reference

| Reference method | Concept retained | Adaptation here |
| --- | --- | --- |
| `product-manager/multica-pm-requirement-spec` | User need, scope, constraints, dependencies, ambiguity, acceptance. | `frame-problem` starts from needs and rival frames; acceptance firms up on delivery commitments while inquiry keeps provisional questions. |
| `architect/multica-technical-design` | Inspect current code, components, dependencies, options, risks, verification. | `design-solution` produces buildable proposals for unbuilt work; `deliver-slice` scales design during coding (minimum diff is never a blanket goal). |
| `tester/multica-test-t1-design` and coverage/design-trace refs | Reference index; requirement-derived dimensions; acceptance-design-check traceability. | Select behavior, failure, boundary, state, integration, and ops dimensions without arbitrary test-count caps or invented requirements. |
| `tester/multica-test-t2-coverage` | Check implemented coverage against actual diff and expected behavior. | Verify what tests establish, flag material omissions, and retain valid unchanged evidence. |
| `reviewer/multica-review-backend` | Concrete review dimensions, actionable findings, blocking vs advisory split, closure checks. | Focus independent review on consequential claims/diffs with evidence + closure checks; optional polish never reopens a passed gate. |
| `leader/multica-verification` | Map acceptance to observable evidence; separate self-check from independent review. | Log reviewed candidate and transition; Lead routes evidence instead of repeating qualified review. |
| `tester/multica-test-orchestration` | Clear I/O contracts and method-vs-integration separation. | Keep Multica routing in integration/squad layers with no mandatory external doc/test platform or fixed doc chain. |

From the engineering reference, the skills incorporate domain modeling, demonstrable slices, deep modules, empirical prototypes, source-grounded research, and behavior-focused review; [problem-framing](../skills/frame-problem/references/design-methods.md) pairs divergent exploration with convergent evidence-backed choices rather than imposing uniform ceremony.

## Concrete capabilities

| Package | Detailed methods and reusable record | Evidence of usefulness in this kit |
| --- | --- | --- |
| [frame-problem](../skills/frame-problem/SKILL.md) | Stakeholder journey, problem frames, system/domain model, alternatives, tradeoffs; problem-frame + requirements-brief templates. | Study-note and article-preview examples separate initial requests from underlying needs. |
| [plan-work](../skills/plan-work/SKILL.md) | Lead turns an accepted outcome into ready actions, named dependencies, a combined check and evidence-triggered alternatives. | A planning-only request ends with a plan, not worker activation. |
| [design-solution](../skills/design-solution/SKILL.md) | Behavior/interfaces, credible options, evidenced assumptions, failure/recovery, first slice + validation; design brief. | Design-only tasks finish with buildable proposals; review targets the decision, not unbuilt code metrics. |
| [explain-work](../skills/explain-work/SKILL.md) | Audience/decision framing, artifact-grounded mechanism, concrete example, tradeoffs/fit; explanation patterns. | Concise rundowns scale to teaching follow-ups while keeping proposed, built, tested, and verified states distinct. |
| [investigate-question](../skills/investigate-question/SKILL.md) | Search strategy, provenance, contradictions, synthesis, question evolution; inquiry ledger. | Inquiry can end in understanding or a justified empirical handoff. |
| [review-paper](../skills/review-paper/SKILL.md) | Default seven-section deep review, explicit narrower modes, full paper/PDF dissection, primary-novelty comparison, claim/evidence critique, three proposed experiments; claim ledger. | Contract covers full depth + three prioritized experiments; live-paper runtime evaluation remains pending. |
| [extract-paper-pdf](../skills/extract-paper-pdf/SKILL.md) | Docling conversion, reusable Markdown/JSON with page provenance, bounded reading, full-review coverage, visual checks. | Bound to Paper Reviewer in `catalog.py`; CLI flags source-checked; runtime extraction quality and token savings unmeasured. |
| [analyze-data](../skills/analyze-data/SKILL.md) | Units, missingness, distributions, interactions, confounding, sensitivity, reproducibility; analysis ledger. | [Journey B](../examples/analytics-to-engineering.md) separates authored corpus inputs from executed parser results. |
| [run-experiment](../skills/run-experiment/SKILL.md) | Exploratory/confirmatory design, comparators, measurement validity, repetition, failures, inference, transfer; experiment record. | Journeys A/B separate valid negative results from broken execution and block unsupported speed claims. |
| [deliver-slice](../skills/deliver-slice/SKILL.md) | Code/runtime inspection, design options, behavior checks, direct verified landing, compatibility, observability, recovery, release evidence; delivery record. | [Journey C](../examples/code-to-reliable-delivery.md) reproduces article-preview defects and verifies accepted behavior. |
| [ub-coding](../skills/ub-coding/SKILL.md) / [ub-review](../skills/ub-review/SKILL.md) / [ub-design](../skills/ub-design/SKILL.md) | Scoped `ub-mode`-inspired construction, independent code/test review (`crapper`/`dryer`/`mutator`), and domain-boundary design rules. | Verified by `test_quality_check.py` and integrated into software delivery. |
| [rsi-cycle](../skills/rsi-cycle/SKILL.md) | Immutable Mandate, `off`/`observe`/`auto` autonomy modes, signal-driven hypothesis, verified direct branch landing, anti-drift guardrails; Key-Node decision card. | Bound to Lead, Analyst, Systems Engineer and Advisor in `catalog.py`; live runtime pilot pending. |
| [multica-collab](../skills/multica-collab/SKILL.md) | [Dispatch and returns](../skills/multica-collab/references/coordination.md), [Advisor and iteration state](../skills/multica-collab/references/iteration.md), [typed metadata and Git delivery](../skills/multica-collab/references/cli-primitives.md). | All ten roles share one entry point. `test_prepare.py` checks the boundary, `test_multica_collab.py` checks helper behavior, and installer tests verify complete file sync. |
| [team-memory](../skills/team-memory/SKILL.md) | Decide whether a past lesson applies and whether a new one merits sharing. | A past throughput gain under saturation can prompt a team to recheck tail latency under its own workload. |

## Validation and improvement

Follow [ADR-2](adr/0002-model-evaluation.md). Evaluate model-only changes through contrasting cases. Reserve TDD for deterministic code contracts. Keep structure and packaging checks separate from evidence of model behavior.

Validate skill directory layout, UTF-8 resource rules, and internal links first, then exercise realistic inquiry and engineering tasks (checking whether inquiry follows new evidence without inventing product plans, whether delivery meets acceptance and surfaces operational gaps, and whether authoring and review stay independent). Bundle validation or CLI sync checks never prove live runtime capability—verify resource delivery, PDF/tool access, `Multica 0.13.0` attachment/reply mechanics, handoffs, and review quality in a workspace pilot, and refine methods from observed friction. See [validation](../VALIDATION.md).
