# Workflow and roles version 2

Accepted specification for the nine-role, six-squad, thirteen-skill workflow paired with [catalog.py](../scripts/catalog.py) and [the fresh-workspace pilot guide](new-workspace-pilot.md). Human checkpoints and budgets are prompt policies; these scripts do not enforce a platform-wide scheduler or block separately authorized tools.

| Role | Owns | Boundary |
| --- | --- | --- |
| Lead | Intake, routing, dependencies, approval evidence, remaining budget, integrated outcomes | Never replaces specialist authorship or invents human approval. |
| Scout | Topic exploration, source discovery, technical options, uncertainty | Research recommendations never start implementation. |
| Paper Reviewer | Scientific mechanism, novelty, evidence, limits, experiment proposals | Published claims, deductions, and reproduced results stay distinct. |
| Analyst | Provenance, measurement contract, calculations, comparisons, interpretation | Patterns or speed claims never authorize system changes. |
| Product Manager | Stakeholder need, behavior, acceptance, understandable explanations | Product advice != technical approval or release authority. |
| Systems Engineer | Domain model, architecture, interfaces, state ownership, consequential tradeoffs | Routine local code design stays with Software Engineer; design readiness != build start. |
| Software Engineer | Authorized implementation, developer tests, integration, repairs | Bound to accepted slice, write paths, and budget; never self-approves. |
| Test & Code Review Engineer | Independent code inspection, meaningful assertions, adversarial/regression checks, test effectiveness | May write diagnostic tests; production fixes return to author (reviewer edits need another reviewer). |
| Verifier | Scientific claims, measurement validity, qualified design evidence, distinct readiness evidence | Never adds a second generic code review; expertise/access must match the claim. |

Software correctness and scientific validity are distinct: a benchmark harness can pass code review while its comparison remains invalid, so routine software uses Software Engineer + Test & Code Review Engineer while Verifier joins only for separate evidence claims. Keep one accountable owner per writable output.

| Squad | Normal route | Conditional contributors |
| --- | --- | --- |
| Research and Engineering (`Engineering Practice Squad`) | Lead selects inquiry, design, experiment, or delivery loop | All eight specialists optional; only needed roles run. |
| Open Research (`Open Research Squad`) | Lead → Scout / Paper Reviewer / Analyst → consequential evidence review → research synthesis | `"benchmark"` wording never auto-activates Analyst or code runs; substantial harnesses use explicit software handoff. |
| Analytics to Engineering (`Analytics Engineering Squad`) | Analyst → intervention decision → authorized code → independent code review + claim verification | Systems Engineer for consequential interface/model shifts; valid negative analysis can finish the task. |
| Software Delivery (`Software Delivery Squad`) | Accepted slice → Software Engineer → Test & Code Review Engineer → verified direct dev/integration landing (MR only on protection/request) → outcome + checkpoint | Systems Engineer, PM, and Verifier for distinct architecture, product, or evidence questions. |
| Engineering Design (`Engineering Design Squad`) | Scope proposal → human direction → Systems Engineer design → qualified review → numbered roadmap proposal | PM for requirements/walkthroughs; Software Engineer + Test & Code Review Engineer for feasibility/testability or authorized prototypes. |
| RSI Iteration (`RSI Iteration Squad`) | Immutable Mandate (`off`/`observe`/`auto`) → silent inner loop (`rsi-cycle` + direct landing + wakeup chaining) → Key-Node card + next-cycle proposal | Analyst, Systems Engineer, Verifier, and PM on demand. |

Lead checks requested outputs and existing authority first: offer roadmap planning versus a bounded quick MVP once on ambiguous general tasks, follow explicit quick-MVP build requests directly without redundant ceremony, and keep direct routes for clear reviews, explanations, and tiny corrections. Substantial roadmaps require three human checkpoints:

1. **Scope and approach**: Approve intended behavior, exclusions, credible alternatives, key assumptions, and effort.
2. **Roadmap and backlog**: Approve the numbered roadmap (owners, dependencies, acceptance, budgets, decision points) before creating or restructuring live children (explicit early-draft requests permit proposed `backlog` records only).
3. **Implementation milestone**: Activate only `backlog` children covered by human execution authority, returning demo and technical evidence before the next milestone unless multiple named milestones and total budget were pre-authorized.

Technical `PASS`, callbacks, silence, elapsed time, assignments, and explanation requests never substitute for human approval; record human source, artifact revision, scope, permitted next action, budget, and stop point, reusing exact prior approvals. Name packages `[MVP01]`, `[MVP01-SUB01]`, or `[SUB01]` with stable numbers alongside authoritative Multica IDs, stating `Depends on`, `Stage`, and parallel siblings explicitly.

Squads pin `--handoff-mode leader`. On `Multica 0.13.0+`, **squad-assigned issues** inject Squad Member Briefs (`multica squad briefs <squad-id>`), whereas `--to-id` child issues and direct runs do not—pass a concise 2–4 bullet brief (outcome, mode, exact candidate/inputs, criteria/quality profile, allowed paths, approval, budget, return route) per dispatch. Keep detail in children and milestones/blockers/synthesis on the parent; reply to comment-triggered `@Agent` runs with `--parent <trigger-comment-id>`, steer active runs via `--steer <run-id>`, chain ready stages via `multica issue wakeup`, cite inline workspace paths (never clickable `file://`), and attach focused files via `multica issue comment add <issue-id> --attachment <path>` or `multica attachment upload <path> [--task <id>]` (`--allow-external-file` outside task `CWD`). One callback triggers one decision.

Track authoring, review, and repairs against one budget (defaulting small software tasks to one consolidated review/repair cycle). After **two unsuccessful repair-and-verification rounds** on the same defect, halt that approach and surface evidence plus the smallest next decision; a materially different bounded approach may proceed within scope and budget with logged rationale, and renames, agent switches, or new chats never reset counts or budget.

| Method | Roles | Required behavior |
| --- | --- | --- |
| `ub-coding` | Software Engineer; Analyst for maintained code | Meaningful behavior tests, small checked changes, root-cause repair, scoped refactoring. |
| `ub-review` | Test & Code Review Engineer | Independent inspection, counterexamples, quality-evidence interpretation, actionable closure checks. |
| `ub-design` | Systems Engineer | Domain boundaries, explicit state ownership, required idempotency, verifiable slices. |
| `rsi-cycle` | Lead; Analyst; Systems Engineer | Key-Node RSI iteration under an Immutable Mandate (`off`/`observe`/`auto`), verified direct landing, anti-drift guardrails. |

Adapted with attribution to pinned upstream `ub-mode`, `ub-coding` and `ub-review` (with `deliver-slice` and `rsi-cycle`) permit delegated post-`PASS` Git landing onto explicitly authorized dev/integration branches (`git ls-remote` readback, `git revert <sha>` or `git revert -m 1 <merge-sha>` rollback, AGit v2/MR fallback only on branch protection or user request) while keeping `main`/`master`/production branches, cleanup, and scope expansion behind explicit authority. Quality profiles scale from `quick-MVP` (demo + correctness) to `standard` (+ coverage/complexity & duplication) and `rigorous` (+ targeted mutation & failure/integration checks), reporting unavailable required tools as gaps while keeping optional hardening optional.

Host setup installs pinned Crapper, Dryer, and Mutator (with parser provisioning) plus PDF/numerical/plotting research packages; project test/coverage runners, browser/image viewers, GPUs, and robotics engines remain project/runtime setup, and Python wrapper runs never certify C/C++ or CUDA kernels. Legacy `agents/engineer.md` stays ungenerated as a migration reference: setup creates the two specialized engineering roles plus independent code reviewer without renaming or deleting live Engineer identities (active tasks transition explicitly, `--update-existing` refreshes managed profiles, and a fresh workspace is recommended for pilots). Use [the setup and new-workspace pilot guide](new-workspace-pilot.md) to provision, seed, and separate config read-back, host fixture checks, and observed managed-run behavior.
