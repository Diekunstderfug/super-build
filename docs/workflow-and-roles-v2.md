# Workflow and roles version 2

This accepted specification covers the ten roles, six squads and sixteen skills in the [catalog](../scripts/catalog.py). See [the fresh-workspace pilot guide](new-workspace-pilot.md) for setup and project configuration with `scripts/configure_project.py` and `project.example.toml`. Human checkpoints and explicit limits are prompt policies. While `Multica 0.13.0+` enforces `--stage`/`--blocked-by` sub-issue barriers and managed-worktree `HEAD` ancestry, reviewer `PASS` gates and human approvals remain explicit workflow checks.

| Role | Owns | Boundary |
| --- | --- | --- |
| Lead | Intake, routing, dependencies, approval evidence, integrated outcomes | Never replaces specialist authorship or invents human approval. |
| Scout | Topic exploration, source discovery, technical options, uncertainty | Research recommendations never start implementation. |
| Paper Reviewer | Scientific mechanism, novelty, evidence, limits, experiment proposals | Published claims, deductions, and reproduced results stay distinct. |
| Analyst | Provenance, measurement contract, calculations, comparisons, interpretation | Patterns or speed claims never authorize system changes. |
| Product Manager | Stakeholder need, behavior, acceptance, understandable explanations | Product advice != technical approval or release authority. |
| Systems Engineer | Domain model, architecture, interfaces, state ownership, consequential tradeoffs | Routine local code design stays with Software Engineer; design readiness != build start. |
| Software Engineer | Authorized implementation, developer tests, integration, repairs | Uses the accepted slice and write paths. Never self-approves. |
| Test & Code Review Engineer | Independent code inspection, meaningful assertions, adversarial/regression checks, test effectiveness | May write diagnostic tests; production fixes return to author (reviewer edits need another reviewer). |
| Verifier | Scientific claims, measurement validity, qualified design evidence, distinct readiness evidence | Never adds a second generic code review; expertise/access must match the claim. |
| Advisor | Independent pre-commitment second opinion on hypotheses, plans, architecture tradeoffs, and stop-or-continue ROI | Read-only, default silent, `"weigh, don't blindly obey"`; never edits, dispatches peers, or issues `PASS`. |

Software correctness and scientific validity are distinct: a benchmark harness can pass code review while its comparison remains invalid, so routine software uses Software Engineer + Test & Code Review Engineer while Verifier joins only for separate evidence claims. Keep one accountable owner per writable output.

| Squad | Normal route | Conditional contributors |
| --- | --- | --- |
| Research and Engineering (`Engineering Practice Squad`) | Lead selects inquiry, design, experiment, or delivery loop | All nine specialists optional; only needed roles run. |
| Open Research (`Open Research Squad`) | Lead → Scout / Paper Reviewer / Analyst → consequential evidence review → research synthesis | `"benchmark"` wording never auto-activates Analyst or code runs; substantial harnesses use explicit software handoff. |
| Analytics to Engineering (`Analytics Engineering Squad`) | Analyst → intervention decision → authorized code → independent code review + claim verification | Systems Engineer for consequential interface/model shifts; valid negative analysis can finish the task. |
| Software Delivery (`Software Delivery Squad`) | Accepted slice → Software Engineer → Test & Code Review Engineer → verified direct dev/integration landing (MR only on protection/request) → outcome + checkpoint | Systems Engineer, PM, and Verifier for distinct architecture, product, or evidence questions. |
| Engineering Design (`Engineering Design Squad`) | Scope proposal → human direction → Systems Engineer design → qualified review → numbered roadmap proposal | PM for requirements/walkthroughs; Software Engineer + Test & Code Review Engineer for feasibility/testability or authorized prototypes; Advisor for pre-commitment second opinion. |
| RSI Iteration (`RSI Iteration Squad`) | Immutable Mandate (`off`/`observe`/`auto`) → silent inner loop (`rsi-cycle`, native same-issue `@mention` first + direct landing) → Key-Node card + next-cycle proposal | Scout, Paper Reviewer, Analyst, Systems Engineer, Verifier, PM, and Advisor on demand. |

Lead chooses the route from the request. Reuse scope and authority across the following decisions. One request may cover all three.

1. **Scope and approach**: Approve intended behavior, exclusions, credible alternatives, key assumptions, and effort.
2. **Roadmap and backlog**: Approve the numbered roadmap (owners, dependencies, acceptance, decision points) before creating or restructuring live children (explicit early-draft requests permit inactive proposals only).
3. **Implementation milestone**: Activate only children covered by human execution authority, returning demo and technical evidence before the next milestone when a milestone checkpoint was requested.

Technical `PASS`, callbacks, silence, elapsed time, assignments, `autopilot` triggers, and explanation requests never substitute for human approval; record human source, artifact revision, scope, permitted next action and stop point, reusing exact prior approvals. Name packages `[MVP01]`, `[MVP01-SUB01]`, or `[SUB01]` with stable numbers alongside authoritative Multica IDs, mapping ordered barrier waves to `--parent <id> --stage <N>` and cross-slice dependencies to `--blocked-by <id>`. [Hold gated children](../skills/multica-collab/references/coordination.md#children-and-waits) in a confirmed parked status or leave them unassigned without a workflow handoff. Verify reviewer `PASS` separately.

Squads use [`--handoff-mode direct`](adr/0005-direct-handoff.md). Lead dispatches the first step. Members can hand off an authorized next step to one teammate. On squad-owned issues Multica supplies the member brief. Individually assigned children and direct specialists need the applicable constraints in their assignment. Include missing outcomes, mode, exact inputs, criteria, write boundaries, approval and return route. Keep details in children and decisions on the parent. Follow the [coordination procedure](../skills/multica-collab/references/coordination.md) for dispatch, grouped callbacks and evidence delivery.

Respect explicit limits across assignments and restarts. Consolidate findings, repair in scope and verify affected regressions. After two failed attempts at the same defect, stop repeating that approach. Try a different method within scope or ask for the missing decision.

| Method | Roles | Use |
| --- | --- | --- |
| `ub-coding` | Software Engineer; Analyst for maintained code | Meaningful behavior tests, small checked changes, root-cause repair, scoped refactoring. |
| `ub-review` | Test & Code Review Engineer | Independent inspection, counterexamples, quality-evidence interpretation, actionable closure checks. |
| `ub-design` | Systems Engineer | Domain boundaries, explicit state ownership, required idempotency, verifiable slices. |
| `rsi-cycle` | Lead; Analyst; Systems Engineer; Advisor | Key-Node RSI iteration under an Immutable Mandate (`off`/`observe`/`auto`), verified direct landing, anti-drift guardrails. |
| [multica-collab](../skills/multica-collab/SKILL.md) | All ten roles | On-demand Multica coordination, iteration state, typed metadata and Git delivery. The built-in `multica-platform` supplies native commands and permissions. |
| [team-memory](../skills/team-memory/SKILL.md) | All ten roles | Each role decides whether to consult prior lessons. Lead decides whether to record a lesson the team may share across projects. |

The adaptations of pinned upstream `ub-mode`, `ub-coding` and `ub-review` retain attribution. With `deliver-slice` and `rsi-cycle`, they permit delegated [landing of the exact reviewed commit](../skills/multica-collab/references/cli-primitives.md#commit-handoff) on explicitly authorized dev/integration branches after independent `PASS` and required checks. Follow [managed checkout rules](../skills/multica-collab/references/cli-primitives.md#managed-checkouts) and the [software review guide](software-review-handoff.md#default-sequence-and-stop-boundary). Release branches including `main` and `master`, production, cleanup and scope expansion require explicit authority.

Quality profiles scale from `quick-MVP` (demo + correctness) to `standard` (+ coverage/complexity & duplication) and `rigorous` (+ targeted mutation & failure/integration checks), reporting unavailable required tools as gaps while keeping optional hardening optional.

Host setup installs pinned Crapper, Dryer, and Mutator (with parser provisioning) plus PDF/numerical/plotting research packages; project test/coverage runners, browser/image viewers, GPUs, and robotics engines remain project/runtime setup, and Python wrapper runs never certify C/C++ or CUDA kernels. Legacy `agents/engineer.md` stays ungenerated as a migration reference: setup creates the two specialized engineering roles plus independent code reviewer without renaming or deleting live Engineer identities (active tasks transition explicitly, `--update-existing` refreshes managed profiles, and a fresh workspace is recommended for pilots). Use [the setup and new-workspace pilot guide](new-workspace-pilot.md) to provision, seed, and separate config read-back, host fixture checks, and observed managed-run behavior.
