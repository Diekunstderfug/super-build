# Optional IDs for requirements, decisions, and evidence

Coordinated engineering squads use these canonical prefixes across artifacts and handoffs whenever durable cross-step traceability helps—skipping inapplicable categories, deferring to explicit caller/project conventions, and keeping Open Research, exploratory notes, and direct specialist calls in a natural task-specific structure unless requested or needed for an engineering handoff. IDs live inside the authoritative issue or workspace document rather than spawning separate files or Multica issue types, and reusable agent prompts and skills never hardcode them (Lead passes only relevant criteria and accessible references per assignment):

| Prefix | Meaning | Use it when | Example |
| --- | --- | --- | --- |
| `G-` | Product or project goal | Outcome explains why the work matters (internal R&D included). | `G-1`: Help readers apply a concept to a new question. |
| `U-` | User story | Stakeholder workflow or benefit needs clarity. | `U-1`: As a note author, add a worked example beside a definition. |
| `FR-` | Functional requirement | Observable behavior the system must provide. | `FR-1`: Save and display an optional worked-example section. |
| `BR-` | Business or domain rule | Policy or invariant constraining valid behavior (non-commercial included). | `BR-1`: A validation error must preserve the author's existing draft. |
| `AC-` | Acceptance criterion | Observable evidence required to accept current scope. | `AC-1`: An invalid replacement leaves the saved draft unchanged. |
| `KPI-` | Success metric | Measures whether capability achieves the intended outcome. | `KPI-1`: Correct answers on predefined unseen questions, reporting missing responses. |
| `OP-` | Open question / unresolved decision | Uncertainty with an owner and any action it blocks. | `OP-1`: Would clearer definitions help more than worked examples? |
| `RISK-` | Risk item | Plausible adverse outcome needing owner, mitigation, or acceptance. | `RISK-1`: Longer notes may raise reading effort without improving application. |
| `ADR-` | Architecture decision record | Consequential design choice needing rationale, options, and revisit trigger. | `ADR-1`: Make worked examples optional so existing notes stay readable. |
| `FINDING-` | Review finding | Observed problem needing evidence, owner, and testable closure check. | `FINDING-1`: Saving an invalid example overwrites the previous draft. |

`G-` always denotes a goal—name gates descriptively (`experiment accepted`, `pilot ready`) rather than `G-1`.

## Important distinctions

- **FR versus BR versus AC:** `FR-` states required capability; `BR-` constrains valid behavior; `AC-` defines observable acceptance evidence (many-to-many across rules and criteria).
- **KPI versus AC:** `KPI-` specifies unit, population, window, baseline, and conditions; it gates acceptance only when an `AC-` cites it with a threshold and evaluation method (never silently turn monitored metrics into blockers).
- **OP versus RISK versus FINDING:** `OP-` tracks unresolved questions/choices (marking which action it blocks; unrelated `OP-`s stay open, an authorized experiment may resolve one, and `"inconclusive on available evidence"` is a valid answer); `RISK-` tracks plausible adverse outcomes; `FINDING-` records an observed review defect.
- **ADR versus plan:** Reserve `ADR-` for consequential tradeoffs or hard-to-reverse choices rather than routine local code edits.

## Use the convention when it helps

- **Coordinated engineering:** Apply relevant `G-`/`U-`/`FR-`/`BR-`/`AC-`/`KPI-`/`OP-`/`RISK-`/`ADR-`/`FINDING-` prefixes and omit unused categories.
- **Open research:** Use natural questions, source maps, competing explanations, and learning checkpoints with zero canonical ID prefixes required.
- **Quick MVP:** Assign IDs only to behavior, evidence, decisions, and risks needing stable cross-handoff refs.

Co-locate entries in the issue or canonical workspace doc (splitting files only when ownership, size, or reuse warrants, and never creating one ticket per ID).

## Linking and revision

Trace chains such as `G-1 → FR-1 + BR-1 → AC-1 → check result @ candidate v2`, with `FINDING-1` citing the violated `AC-`/`BR-`, evidence, impact, owner, and closure check (`KPI-` may feed `AC-`; research `OP-`s resolve directly to evidence without an `FR-`). Keep IDs stable within their authoritative artifact—never renumbering for neatness or reusing retired IDs—and cite across tasks via inline workspace code path (`path/to/doc.md#AC-1`, never clickable `file://` links) or explicit task namespace.

When an entry's meaning changes, log the revision and reassess only dependent evidence and gates (a prior `PASS` never auto-survives changed requirements, data, code, or measurement conditions) while retaining superseded decisions/findings that explain history. Blocking findings carry a stable problem identity for the [repair loop](leader-loop.md), preserving failed-repair counts across duplicate merges or issue moves; keep optional improvements nonblocking, resolve missing acceptance criteria with the decision owner rather than inventing requirements to fail a candidate, honor strict project ID mandates when supplied, and let nonblocking inquiry evolve without turning every question into a requirement.
