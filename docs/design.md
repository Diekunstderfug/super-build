# Design decisions and sources

## Project goal

**A user should be able to describe the outcome and boundaries, step away, and return to a result they can assess without reconstructing the team's work.** This applies from the first research question through delivery and autonomous iteration.

The team owns routine coordination, investigation, independent checks and repairs within its authority. Ask for the user's attention at agreed checkpoints, when a decision or unresolved blocker needs their help, and when delivering the result. Respect requests for closer involvement. A specialist answers directly. For squad work, Lead brings the outcome, decisive evidence, remaining uncertainty and any decision together on the parent.

Judge [low interruption](adr/0004-low-interruption.md) by what actually reaches the user, including automatic notifications. Preserve the depth requested, the search for contrary evidence, independent review and human authority. A well-supported negative result can finish an inquiry.

[ADR-1 · 自主系统的边界、反馈与停止判断](adr/0001-autonomous-work.md) records how RSI and unattended tasks use feedback to continue, change course, pause or finish.

[ADR-2](adr/0002-model-evaluation.md) separates review of model decisions from code tests. [ADR-3](adr/0003-personal-project-steering.md) defines the boundary between the owner's external session and the Multica execution loop.

## Development priorities

Build a team the user can trust with an open question or a delivery goal. The user sets the outcome, risk limits and review points. Multica schedules work. Lead decides what evidence would change the plan. Specialists own the depth of their work, independent reviewers test the claims, and Advisor raises consequential objections without holding up routine work. Use Python for checks with a definite answer, including candidate identity, recorded authority and state transitions.

| Order | Improve | Evidence of progress |
| --- | --- | --- |
| P0 | Restore [reliable dispatch on Multica 0.17](multica-0.17-dispatch.md) and safe resumption. | Pending work stays idle through dependency changes. Each authorized assignment reaches the intended owner once. Retries respect pauses, current evidence and the exact candidate under review. |
| P1 | Reduce interruptions throughout the task. | One deliverable stays on one issue through implementation, review and repair. The user gets the requested PR handoff and any real decision in time. Check both unnecessary alerts and missed decisions in the [inbox scenarios](pilot-acceptance.md#human-attention). |
| P2 | Improve Lead's judgment on each return. | Lead can explain which unmet outcome warrants another step, reuse unaffected evidence, change a failing approach or finish with a supported negative result. |
| P3 | Preserve the reasons behind decisions. | A later task can find the evidence, failed approaches and conditions for revisiting a decision in the project log. Only authorized, reusable lessons reach workspace memory. |
| P4 | Improve methods where work repeatedly falls short. | Try an [existing method](upstream-reference.md) on a representative failure and a contrasting case. Keep it if it improves the result without weakening expert depth or review. |
| P5 | Tune runtime cost and latency. | Compare equivalent tasks using Multica run history. Remove repeated reads, duplicate runs and avoidable waits while preserving quality and independent checks. |

Review changes against five outcomes together. Did the result meet the request? How much did the user have to read, decide or relay? Did the team correct its own course? Can someone verify the decisive evidence? Could the next task reuse what was learned? Start with existing issues, documents, skills and run history. Add infrastructure only when a recurring failure demonstrates a need.

## Intended users and first release

This kit serves engineers who also investigate research, interpret data, build experiments, and deliver software for internal stakeholders. It supports open-ended learning as well as a roadmap from small useful MVPs to internal services, operational pilots, and live industrial deployments.

The first release targets Multica. Direct specialist assignment and a coordinated squad are both supported. A specialist handles ordinary supporting tasks; a lead coordinates distinct specialists. Independent verification is reserved for substantive code changes, consequential scientific claims, and release readiness. Scope changes, substantial resources, and release boundaries remain explicit decisions under the user's authority.

Three worked journeys cover research → experiment → MVP, analytics → engineering, and existing code → reliable delivery. The latter two include runnable local teaching fixtures. Full product/GTM work is an optional scope expansion. Codex and Claude adapters are deferred until a Multica pilot demonstrates useful behavior. A CLI installer provisions configuration and supports explicit updates; this version has no model API framework, custom scheduler, or automatic execution of a cross-squad pipeline.

## Concepts adapted from the references

| Concept | Application here |
| --- | --- |
| Substantive, composable methods | Sixteen skills cover fourteen domain methods and two shared practices. All roles can use `multica-collab` for platform operations and `team-memory` for reusable lessons. |
| Clarification and shared terminology | Clarify consequential unknowns; keep project terms and units with project context. A clear task needs no compulsory interview. |
| Small working increments and feedback loops | Build one observable slice; test behavior and measurement validity at meaningful boundaries. |
| Source-based research and cheap prototypes | Inquiry can end in understanding. Experiments preserve scientific validity even when implementation is temporary. |
| Deep modules / narrow interfaces | Encapsulate current complexity and replaceable decisions; avoid speculative layers. |
| Separate roles, methods, coordination, and task context | Agent profiles, skills, squad policy, and a compact issue brief have different responsibilities. |
| Capability-driven teams and routing | Profiles are available capabilities. Direct assignment and coordinated specialist work are first-class paths; team size follows expertise, uncertainty, and consequence. |
| Concrete evidence handoffs and bounded repair | The squad preserves candidate identity, decisive evidence, findings, and its repair history; assignments carry the relevant stop condition. |
| Progressive disclosure | Each agent receives shared evidence/ownership principles plus its specialty. Squad terminology and loops stay with the squad; assignments pass only the applicable conventions. |
| Divergent and convergent problem solving | Discovery can broaden or reframe; design compares credible alternatives. Learning checkpoints do not force delivery gates onto research. |
| Distinct learning and repair loops | Preserve exploratory analysis and valid negative experiments. Count failed repairs only against an identified defect and verification boundary. |

We adapt the principles rather than reproducing a full starter pipeline. Fixed reviewer rosters, mandatory document chains, maximum parallelism, and generic research-to-product progression do not fit every task. Scientific experiments also need stronger measurement discipline than a disposable UI sketch.

Efficiency means avoiding waste across the whole task, including incorrect framing, premature convergence, weak measurements, and costly redesign. A deeper study, additional perspective, or larger architectural change can be the appropriate choice. See the [skill design crosswalk](skill-design.md) for the reference methods used.

## Reusable agents, selectable loops

The English [Multica Best Practices templates](https://github.com/it235/multica-best-practices) show the useful pattern: `software-development`, `software-development-reviewed`, and `bug-fix` reuse roles while changing the squad's sequence and review loop. Its software-development README explicitly puts routing in the squad and warns that copying the full workflow into each agent creates redundancy and contradictions. Its squad instructions define the artifact vocabulary and advancement rules.

We adopt that separation, with six workflows: open research, engineering design, analytics to engineering, software delivery, RSI iteration, and a mixed research/engineering squad. We do not copy every reference restriction: some reference agents still assume a Leader, embed IDs, or hardcode review rounds. Those assumptions would make standalone research and specialist calls unnecessarily dependent on a particular team.

| Configuration layer | Owns | Does not prescribe |
| --- | --- | --- |
| Agent instructions | Specialty, judgment, evidence standards, direct versus assigned return behavior. | An ID dictionary, a particular squad's sequence, or a fixed retry count. |
| Installed skill | A reusable procedure and supporting methods/records. | Squad membership, routing, or an automatic research-to-product pipeline. |
| Squad instructions | Use-case loop, roles to engage, gates, terminology, repair decisions, dispatch and return policy. | Every domain method or project-specific acceptance value. |
| Project/issue | Actual objective, sources, candidate, acceptance, scope, permissions, and accessible return destination. | New standing policy for unrelated tasks. |

The generator composes each role with `agents/common.md` and each squad preset with `squads/common.md` or `squads/research-common.md`. The shared agent contract names [multica-collab](../skills/multica-collab/SKILL.md) once. The skill supplies only the procedure relevant to the current action. Multica supplies its own platform instructions, roster and member brief. A worker assigned individually still needs the applicable scope, evidence and return route from Lead.

Use one mixed squad when continuity matters; use distinct presets when a repeated use case needs a different loop. Share compatible agent identities and method packages across squads. Separate contexts and access explicitly where needed: sharing an agent also shares its configured runtime and bindings, and squad membership is not a security boundary. See [installation](multica-installation.md) for explicit reuse and existing-install migration.

## Product understanding and engineering design

The reference Product Manager separates stakeholder needs, behavior, scope, and acceptance from the Architect's technical options, affected code, interfaces, and implementation risks. Here Product Manager is an independent role for that product perspective and optional explanations. The accepted version 2 setup separates Systems Engineer for consequential domain/architecture decisions from Software Engineer for implementation. Test & Code Review Engineer independently assesses code and test effectiveness; Verifier retains distinct evidence questions. Ordinary code-level design stays with the software owner. Lead coordinates these contributions and does not replace their authorship.

The engineering reference's teaching guidance distinguishes sustained learning from an explanation in passing. `explain-work` adopts audience grounding, concrete examples, and optional feedback without creating course files or quizzes for a quick rundown. Product explanation is not a technical verification gate and does not turn an internal research project into GTM work.

An explicit Engineering Design squad provides a place to decide behavior, compare mechanisms, define interfaces, and prepare the first useful slice. Its acceptance boundary is implementation readiness; delivery still requires evidence about the built candidate. Clear changes can be designed locally in Software Delivery. See [Research → Design → Delivery](research-design-delivery.md) for entry points, optional explanations, and versioned handoffs.

## Sources and attribution

- **Skills For Real Engineers**, Matt Pocock, MIT: [upstream repository](https://github.com/mattpocock/skills). Concepts include source-based research, prototypes, domain modeling, review, incremental delivery, and writing useful agent instructions.
- **Multica Best Practices**, MIT, copyright Multica Squad Playbook Contributors: [upstream repository](https://github.com/it235/multica-best-practices), [license](https://github.com/it235/multica-best-practices/blob/main/LICENSE), checked 2026-11-28. Concepts include requirement framing, technical design, test coverage, verification evidence, and separating role instructions from reusable methods. The [skill design crosswalk](skill-design.md) explains the adaptations; the copyright notice is retained in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
- LangChain's [Subagents guide](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents) is the coordination-pattern reference for the README's supervisor/specialist comparison, checked 2026-11-28. This kit applies centralized delegation and result integration through Multica's issue and callback runtime; it does not import LangChain code or establish LangChain's default worker-state semantics.
- The core installer and collaboration helpers require Multica CLI 0.13.0+. Later behavior is documented in the [official changelog](https://multica.ai/changelog), [workflow guide](https://multica.ai/docs/workflows), [issue wakeups guide](https://multica.ai/docs/issue-wakeups) and [0.15.0 CLI reference](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md). See [optional feature checks](new-workspace-pilot.md#optional-multica-features) before enabling them.
- Design Council's [Framework for Innovation](https://www.designcouncil.org.uk/resources/framework-for-innovation/) informs the distinction between divergent and convergent discovery and design. The linked source is credited under its stated CC BY 4.0 terms; no source diagram is reproduced.
- External PDF skills and tools are source-linked in [PDF capabilities](pdf-capabilities.md). They are recommendations, not bundled dependencies, and retain their respective license terms.

The wording in this kit is newly authored. Upstream MIT notices are retained in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) for attribution and reuse clarity. No performance improvement is claimed from prompt size alone.

## Required review surfaces

Efficiency removes repeated coordination, not the reasoning needed for a decision. Substantial engineering requires a PRD, architecture and MVP roadmap with evidence-backed phase gates before implementation. These can share the [living engineering brief](../templates/engineering-brief.md). A narrowly eligible correction inherits its existing contract; a new feature does not become a correction because its code is short. The [workflow](workflow.md) defines the route and state requirements.

Substantial research concludes with a developed study/discussion result; ordinary paper reviews preserve all seven sections per paper. The Lead checks the complete user request separately from each scoped technical verdict. Canonical documents live in repo-tracked files or shared workspace docs (`multica doc`) so they survive ephemeral per-run worktrees, and agents explain them inline. These requirements address observed failure modes without requiring every available role or an automatic dispatch chain.
