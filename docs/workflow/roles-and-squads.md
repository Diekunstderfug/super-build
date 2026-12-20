# Workflow and roles version 2

This accepted specification states what each role owns and how each squad routes work. Roles, squads and skill bindings are defined in [scripts/catalog.py](../../scripts/catalog.py); members and presets are listed in the [README](../../README.md#squad-rosters). Setup: [new-workspace pilot guide](../guides/new-workspace-pilot.md).

| Role | Owns | Boundary |
| --- | --- | --- |
| Lead | Intake, routing, dependencies, approval evidence, integrated outcome | Never replaces specialist authorship or invents human approval. |
| Scout | Exploration, sources, technical options, uncertainty | Recommendations never start implementation. |
| Paper Reviewer | Mechanism, novelty, evidence, limits, experiment proposals | Published claims, deductions and reproduced results stay distinct. |
| Analyst | Provenance, measurement contract, calculations, interpretation | Patterns or speed claims never authorize system changes. |
| Product Manager | Stakeholder need, behavior, acceptance, explanations | Product advice is not technical approval or release authority. |
| Systems Engineer | Domain model, architecture, interfaces, state ownership | Routine local code design stays with Software Engineer. Design readiness is not a build start. |
| Software Engineer | Authorized implementation, developer tests, integration, repairs | Stays within the accepted slice and write paths. Never self-approves. |
| Test & Code Review Engineer | Independent code inspection, regression checks, test effectiveness | May write diagnostic tests; production fixes go back to the author, and reviewer edits need another reviewer. |
| Verifier | Scientific claims, measurement validity, qualified design and readiness evidence | Never a second generic code review; expertise and access must match the claim. |
| Advisor | Pre-commitment second opinion on hypotheses, plans, tradeoffs and stop-or-continue ROI | Read-only, silent by default ("weigh, don't blindly obey"). Never edits, dispatches or issues `PASS`. |

Software correctness and scientific validity are separate questions: a benchmark harness can pass code review while its comparison is invalid. Routine software uses Software Engineer and Test & Code Review Engineer; Verifier joins only for a separate evidence claim. Each writable output has one accountable owner.

| Squad | Normal route | Conditional contributors |
| --- | --- | --- |
| Engineering Practice (default) | Lead selects an inquiry, design, experiment or delivery loop. | Any specialist; only needed roles run. |
| Open Research | Lead → Scout / Paper Reviewer / Analyst → consequential evidence review → synthesis | "Benchmark" wording never activates Analyst or code runs; a substantial harness needs an explicit software handoff. |
| Analytics Engineering | Analyst → intervention decision → authorized code → code review and claim verification | Systems Engineer for consequential interface shifts. A valid negative analysis can finish the task. |
| Software Delivery | Accepted slice → Software Engineer → Test & Code Review Engineer → verified direct dev/integration landing (MR only when protected or requested) → checkpoint | Systems Engineer, PM, Verifier for distinct questions. |
| Engineering Design | Scope proposal → human direction → Systems Engineer design → qualified review → numbered roadmap proposal | PM for requirements; software roles for feasibility or authorized prototypes; Advisor. |
| RSI Iteration | Immutable Mandate (`off`/`observe`/`auto`) → silent `rsi-cycle` loop with direct landing → Key-Node card | Other specialists and Advisor on demand. |

Human checkpoints, package naming and staged children follow [the rules](rules.md#required-engineering-phases) and [squads/common.md](../../squads/common.md#child-issues-and-sequencing); handoffs follow [ADR-5](../adr/0005-direct-handoff.md); repairs follow the [two-round rule](rules.md#two-round-repair-rule). Multica enforces only stage and dependency barriers and worktree `HEAD` ancestry; human approvals and `PASS` gates are prompt policy.

## Skill bindings

Every role gets `multica-collab`, `team-memory` (only Lead records shared lessons) and `check-host-resources`. The narrow method bindings:

| Skill | Roles |
| --- | --- |
| `ub-coding` | Software Engineer; Analyst for maintained code |
| `ub-review` | Test & Code Review Engineer |
| `ub-design` | Systems Engineer |
| `rsi-cycle` | Lead, Analyst, Systems Engineer, Advisor |

The `ub-*` skills adapt pinned upstream sources with attribution ([skill design](../skill-design.md)). With `deliver-slice` and `rsi-cycle` they allow delegated [landing of the exact reviewed commit](../../skills/multica-collab/references/cli-primitives.md#commit-handoff) on an explicitly authorized dev/integration branch after independent `PASS` and required checks. `main`, `master` and other release branches, production, cleanup and scope expansion need explicit authority. Quality profiles: [squads/common.md](../../squads/common.md#cross-squad-transitions-and-quality-evidence).

## Host and migration notes

Host setup installs pinned Ruff, Crapper, Dryer and Mutator in an isolated environment. The optional research pack adds PDF, numerical and plotting packages. The runner prefers project Ruff when available. Project tests and coverage use the project interpreter. Browsers, GPUs and robotics engines remain project setup. Python wrapper runs never certify C/C++ or CUDA kernels.

`agents/engineer.md` is a legacy migration reference and is not generated. Setup adds the specialized engineering roles and the code reviewer without renaming or deleting live Engineer identities. Move active tasks explicitly, refresh managed profiles with `--update-existing`, and prefer a fresh workspace for pilots.
