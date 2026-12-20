# Task brief

Direct narrow questions need only one sentence; ask about planning versus a prototype only when it changes the outcome. Use the [quick MVP brief](quick-mvp.md) for a bounded demo, the [engineering brief](engineering-brief.md) for a roadmap, and [child work packages](work-package.md) for separately tracked outcomes when authorized.

Use the mandatory [ID vocabulary](../docs/workflow/terminology.md) for applicable coordinated records (skip irrelevant categories). Keep outcome, `AC-`s, and any `OP-`/`FINDING-`s together here, citing `artifact link + ID` rather than copying specs into every comment.

- **Outcome / provisional question:** trigger and current uncertainty.
- **Selected mode and checkpoint:** `roadmap plan`, `roadmap execution`, `quick MVP test`, `inquiry/explanation`, or `quick correction`; record execution authority beyond planning and preserve existing user choices.
- **Inputs:** exact source/artifact links, repo/revision, and data/config versions.
- **Requested outputs:** each deliverable's depth/format, keeping review, research synthesis, design, execution, and benchmarking distinct.
- **Working location and return** — Cite the authoritative tracked path or shared document ID and revision. Include decisive findings and accessible evidence in the conversation.
- **Current state:** phase, artifact/candidate versions, gate + passed/blocked criteria, open decision + owner, and next transition + owner (quick correction: eligibility + inherited acceptance; inquiry: learning checkpoint).
- **Scope / authority:** allowed work, `user-required`/`inherited`/`provisional`/`optional` constraints, exclusions, dev/integration landing branch, and `main`/`master`/production release authority.
- **Authority and checkpoints** — Cite the request or decision, what it covers and where to pause. Separate technical readiness from permission.
- **Operating target:** `internal service`, `integrated pilot`, `live industrial`, or `not applicable`.
- **Developing understanding, when useful:** observations, competing explanations/designs, key assumptions, and open branches.
- **Acceptance, when adopting a delivery or confirmatory claim:** observable behavior/evidence and decisive numeric thresholds (never invent fixed thresholds for open discovery).
- **Review boundary, when needed:** design, method, implementation (`quick-MVP`/`standard`/`rigorous`), scientific conclusion, or release transition, plus prior check coverage.
- **Stop conditions** — State the intended result and any user-specified rounds or limits.
- **Children and gates** — Propose a numbered map, then link `[MVP01]`, `[MVP01-SUB01]` or `[SUB01]` outcomes after backlog approval. Record stage, dependencies, parallel work, acceptance, owners and human execution approval. Keep drafts and gated children parked. Only approved stages advance automatically. Assess technical gates independently. Keep milestone summaries on the parent and detail in children.
- **Owner / return route:** single worker, or coordinating Lead for multiple specialists.
- **Explanation, when useful:** audience and question for an optional Product Manager rundown (omit otherwise).

## Compact handoff or result

Post outcome, reasoning, decisive evidence/checks, limits, inline workspace code paths (never clickable `file://` links), and next owner/decision in chat using compact tables, excerpts, fenced `mermaid`/`html` visuals, or focused attachments (never bare paths or uploads). Compare every original requested output against evidence (`complete`, `partial`, `blocked`, or `deferred` by explicit scope decision), state review `PASS` coverage (plus landing record and rollback plan on authorized dev/integration branches), and withhold overall complete/ready claims while any required work is missing.

For inquiry checkpoints, record `question as understood → new evidence & contradictions → credible interpretations/options → useful branches → next inquiry or synthesis`, linking fuller analysis without flattening uncertainty into `PASS`/`FAIL`.

Keep one [software review record](../docs/workflow/software-review-handoff.md#current-review-record) with the candidate, intended behavior, findings, repair history, checks, gaps and next decision. Consolidate related defects and verify the affected behavior after repair.

`problem/FINDING ID | affected AC/BR/OP | candidate/evidence | active owner/run | failed repair rounds | approach | next action/resumption condition`

Initial review = 0 repair rounds; an attempted fix + verification of that same problem = 1 round (preserve prior attempts across approaches). Environment failures are blockers, never invented failed-algorithm evidence; discovery, valid negative experiments, and ordinary initial edit/test cycles are never failed repair rounds.
