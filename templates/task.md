# Task brief

Direct narrow questions need only one sentence; for ambiguous general tasks, offer roadmap planning vs a quick MVP test once. Use the [quick MVP brief](quick-mvp.md) for a bounded demo, the [engineering brief](engineering-brief.md) for a roadmap, and linked [child work packages](work-package.md) before implementing large roadmaps when ticket creation is authorized and available.

Use the mandatory [ID vocabulary](../docs/terminology.md) for applicable coordinated records (skip irrelevant categories). Keep outcome, `AC-`s, and any `OP-`/`FINDING-`s together here, citing `artifact link + ID` rather than copying specs into every comment.

- **Outcome / provisional question:** trigger and current uncertainty.
- **Selected mode and checkpoint:** `roadmap plan`, `roadmap execution`, `quick MVP test`, `inquiry/explanation`, or `quick correction`; record execution authority beyond planning and preserve existing user choices.
- **Inputs:** exact source/artifact links, repo/revision, and data/config versions.
- **Requested outputs:** each deliverable's depth/format, keeping review, research synthesis, design, execution, and benchmarking distinct.
- **Working location and return:** canonical repo-tracked file paths or shared workspace `multica doc` ID + revision (`inline code`, edited surgically via `multica doc get/edit` or `multica issue edit-description` so shared state survives ephemeral worktrees; never clickable `file://` links); substantive chat result with decisive highlights, compact tables, fenced `mermaid`/`html` visuals, or focused `--attachment` artifacts (never whole-file substitutes).
- **Current state:** phase, artifact/candidate versions, gate + passed/blocked criteria, open decision + owner, and next transition + owner (quick correction: eligibility + inherited acceptance; inquiry: learning checkpoint).
- **Scope / authority:** allowed work, `user-required`/`inherited`/`provisional`/`optional` constraints, exclusions, dev/integration landing branch, and `main`/`master`/production release authority.
- **Human checkpoints:** `Scope and approach`, numbered `Roadmap and backlog`, and named `Implementation milestone` as applicable—approval source, timestamp, revision, budget, and next reserved pause recorded separately from technical readiness (pending proposals stop child creation/activation).
- **Operating target:** `internal service`, `integrated pilot`, `live industrial`, or `not applicable`.
- **Developing understanding, when useful:** observations, competing explanations/designs, key assumptions, and open branches.
- **Acceptance, when adopting a delivery or confirmatory claim:** observable behavior/evidence and decisive numeric thresholds (never invent fixed thresholds for open discovery).
- **Review boundary, when needed:** design, method, implementation (`quick-MVP`/`standard`/`rigorous`), scientific conclusion, or release transition, plus prior check coverage.
- **Resource envelope:** concrete task and total-roadmap budgets covering author work, reviews, and repairs; consumed/remaining amount including `multica issue usage <id> --output json` run/token telemetry (`>=` lower bound when `unreported_task_count > 0`) and next demo checkpoint (never reset by restarts or new findings).
- **Children and gates:** proposed numbered map first, then linked `[MVP01]`/`[MVP01-SUB01]`/`[SUB01]` outcome issues after backlog approval—explicit `--parent <id> --stage <N>` barrier waves, `--blocked-by <id>` DAG edges, parallel siblings, acceptance, owners, and human execution approval (`backlog` for unstarted, early drafts, or human/gate checkpoints; `todo` only for approved auto-advancing stages since stage completion != gate `PASS`; milestone summaries in parent, detail in children).
- **Owner / return route:** single worker, or coordinating Lead for multiple specialists.
- **Explanation, when useful:** audience and question for an optional Product Manager rundown (omit otherwise).

## Compact handoff or result

Post outcome, reasoning, decisive evidence/checks, limits, inline workspace code paths (never clickable `file://` links), and next owner/decision in chat using compact tables, excerpts, fenced `mermaid`/`html` visuals, or focused `--attachment` items (never bare paths or uploads). Compare every original requested output against evidence (`complete`, `partial`, `blocked`, or `deferred` by explicit scope decision), state review `PASS` coverage (plus landed SHA + `git revert <sha>` / `git revert -m 1 <merge-sha>` rollback on authorized dev/integration branches), and withhold overall complete/ready claims while any required work is missing.

For inquiry checkpoints, record `question as understood → new evidence & contradictions → credible interpretations/options → useful branches → next inquiry or synthesis`, linking fuller analysis without flattening uncertainty into `PASS`/`FAIL`.

For review loops, keep one durable state entry: small software tasks default to one scoped review, one consolidated repair batch (if needed), and one closure/affected-regression review (1 total repair cycle unless a different authorized allowance was recorded before dispatch; closing old findings while exposing a new one still consumes the cycle, and new findings/activations never renew it—return unresolved findings + a concrete human decision at the boundary while preserving separate same-problem history). Maintain one [software review record](../docs/software-review-handoff.md#current-review-record) here, in a shared `multica doc`, or in the linked dev issue (syncing scalar keys `phase`, `candidate_sha`, `repair_cycles_used`, `canonical_doc_id` via `multica issue metadata` + surgical `multica issue edit-description --old --new` across ephemeral worktrees: candidate/intended behavior, finding evidence + criterion, repair/closure, completed/unchecked areas, risks, consumed resources/cycles, next decision) via short deltas + linked evidence:

`problem/FINDING ID | affected AC/BR/OP | candidate/evidence | active owner/run | failed repair rounds | approach | budget remaining | next action/resumption condition`

Initial review = 0 repair rounds; an attempted fix + verification of that same problem = 1 round (preserve prior attempts across approaches). Environment failures are blockers, never invented failed-algorithm evidence; discovery, valid negative experiments, and ordinary initial edit/test cycles are never failed repair rounds.
