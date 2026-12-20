# Design decisions and sources

## Project goal

**A user should be able to describe the outcome and boundaries, step away, and return to a result they can assess without reconstructing the team's work.** This applies from the first research question through delivery and autonomous iteration.

The team owns routine coordination, investigation, independent checks and repairs within its authority. Ask for the user's attention at agreed checkpoints, when a decision or unresolved blocker needs their help, and when delivering the result. Respect requests for closer involvement. A specialist answers directly. For squad work, Lead brings the outcome, decisive evidence, remaining uncertainty and any decision together on the parent.

Judge [low interruption](adr/0004-low-interruption.md) by what actually reaches the user, including automatic notifications. Preserve the depth requested, the search for contrary evidence, independent review and human authority. A well-supported negative result can finish an inquiry.

## Decision records

Decisions with lasting tradeoffs are recorded as ADRs (written in Chinese). Each one states when to revisit it.

| ADR | Decision |
| --- | --- |
| [ADR-1](adr/0001-autonomous-work.md) | The user sets the outcome and boundaries. RSI and unattended tasks act autonomously inside them and use feedback to continue, change course, pause or finish. |
| [ADR-2](adr/0002-model-evaluation.md) | Review model judgment on contrasting scenarios. Apply TDD only to deterministic code behavior. |
| [ADR-3](adr/0003-personal-project-steering.md) | An owner's external session can steer a personal project's Multica execution loop within delegated scope. |
| [ADR-4](adr/0004-low-interruption.md) | Judge low interruption by what actually reaches the user in direct, squad and autonomous work. |
| [ADR-5](adr/0005-direct-handoff.md) | Every authorized squad push sets `--handoff-mode direct`. Lead still dispatches first and owns final decisions. |

## Development priorities

Build a team the user can trust with an open question or a delivery goal. The user sets the outcome, risk limits and review points. The execution platform schedules work. Lead decides what evidence would change the plan. Specialists own the depth of their work, independent reviewers test the claims, and Advisor raises consequential objections without holding up routine work. Use Python for checks with a definite answer, including candidate identity, recorded authority and state transitions.

| Order | Improve | Evidence of progress |
| --- | --- | --- |
| P0 | Restore [reliable dispatch on Multica 0.17](research/multica-0.17-dispatch.md) and safe resumption. | Pending work stays idle through dependency changes. Each authorized assignment reaches the intended owner once. Retries respect pauses, current evidence and the exact candidate under review. |
| P1 | Reduce interruptions throughout the task. | One deliverable stays on one issue through implementation, review and repair. The user gets the requested PR handoff and any real decision in time. Check both unnecessary alerts and missed decisions in the [inbox scenarios](workflow/pilot-acceptance.md#human-attention). |
| P2 | Improve Lead's judgment on each return. | Lead can explain which unmet outcome warrants another step, reuse unaffected evidence, change a failing approach or finish with a supported negative result. |
| P3 | Preserve the reasons behind decisions. | A later task can find the evidence, failed approaches and conditions for revisiting a decision in the project log. Only authorized, reusable lessons reach workspace memory. |
| P4 | Improve methods where work repeatedly falls short. | Try an [existing method](research/upstream-reference.md) on a representative failure and a contrasting case. Keep it if it improves the result without weakening expert depth or review. |
| P5 | Tune runtime cost and latency. | Compare equivalent tasks using Multica run history. Remove repeated reads, duplicate runs and avoidable waits while preserving quality and independent checks. |

P0 is partly done. Squad sync and dispatch preflight are fixed and replayed offline against the 0.17.0 CLI. Collaboration rules cover parking, returns and human decisions. Pilot scripts still assume the old start behavior, and no live workspace dispatch has been run. See the [0.17 dispatch review](research/multica-0.17-dispatch.md).

Review changes against five outcomes together. Did the result meet the request? How much did the user have to read, decide or relay? Did the team correct its own course? Can someone verify the decisive evidence? Could the next task reuse what was learned? Start with existing issues, documents, skills and run history. Add infrastructure only when a recurring failure demonstrates a need.

## Scope

The kit serves engineers who research, analyze data, run experiments and deliver software for internal stakeholders, from open-ended learning to live industrial deployments.

- **Platform.** The first release targets Multica. [Orca Bots](../integrations/orca/README.md) can run the same roles, squads and methods locally through `orca-collab`, but no Orca squad has been deployed and the [acceptance scenarios](workflow/pilot-acceptance.md) cover Multica only.
- **Examples.** Three worked journeys in `examples/` cover research → experiment → MVP, analytics → engineering, and existing code → reliable delivery. The latter two have runnable teaching fixtures.
- **Not in this version.** Codex and Claude adapters wait until a Multica pilot shows useful behavior. There is no model API framework, custom scheduler or automatic cross-squad pipeline. Full product/GTM work is an optional scope expansion.
- **Authority.** Independent verification is reserved for substantive code changes, consequential scientific claims and release readiness. Scope changes, substantial resources and release boundaries stay with the user.

## Principles adapted from the references

We adapt principles, not a starter pipeline: fixed reviewer rosters, mandatory document chains, maximum parallelism and a generic research-to-product progression do not fit every task. Choices that are not obvious:

- A clear task needs no compulsory interview. Clarify only consequential unknowns.
- Inquiry can end in understanding, and learning checkpoints do not impose delivery gates on research. Scientific experiments still need stronger measurement discipline than a disposable UI sketch.
- Team size follows expertise, uncertainty and consequence, not available roles.
- Count failed repairs only against an identified defect. A valid negative experiment is a result.
- Efficiency is judged over the whole task: wrong framing, weak measurements and costly redesign are waste too, so a deeper study can be the efficient choice.

Method-level adaptations are in the [skill design crosswalk](skill-design.md#concepts-carried-over-from-the-reference).

## Reusable agents, selectable loops

From the [Multica Best Practices templates](https://github.com/it235/multica-best-practices) we take one pattern: squads such as `software-development` and `bug-fix` reuse the same roles and change only the loop. Routing lives in the squad, because copying the workflow into each agent breeds contradictions. Unlike the reference agents, ours assume no Leader, IDs or fixed review rounds, so they also work standalone.

| Configuration layer | Owns | Does not prescribe |
| --- | --- | --- |
| Agent instructions | Specialty, judgment, evidence standards, direct versus assigned return behavior. | An ID dictionary, a particular squad's sequence, or a fixed retry count. |
| Installed skill | A reusable procedure and supporting methods/records. | Squad membership, routing, or an automatic research-to-product pipeline. |
| Platform collaboration skill | Dispatch, replies, state and receipts on one platform (`multica-collab` or `orca-collab`). | Role judgment, a squad's loop or its handoff policy. |
| Squad instructions | Use-case loop, roles to engage, gates, terminology, repair decisions, dispatch and return policy. | Every domain method or project-specific acceptance value. |
| Project/work item | Actual objective, sources, candidate, acceptance, scope, permissions, and accessible return destination, held in a Multica issue or an Orca Item. | New standing policy for unrelated tasks. |

Source composition is in [AGENTS.md](../AGENTS.md#where-things-live). A worker assigned outside a squad brief still needs scope, evidence and return route from Lead. Use one mixed squad when continuity matters and distinct presets when a repeated use case needs a different loop. Sharing an agent across squads also shares its runtime and bindings, and squad membership is not a security boundary, so separate contexts and access explicitly where needed. See [installation](guides/multica-installation.md) for reuse and migration.

## Roles and review surfaces

Product perspective (Product Manager), consequential architecture (Systems Engineer) and implementation (Software Engineer) are separate roles, and Lead coordinates without replacing their authorship. See [roles and squads](workflow/roles-and-squads.md) and [research, design and delivery](workflow/research-design-delivery.md).

Efficiency removes repeated coordination, not the reasoning a decision needs. Substantial engineering goes through PRD, architecture and MVP roadmap gates before implementation; a quick correction inherits its existing contract, and a new feature does not become a correction because its code is short. The gates, state records and document locations are in the [working rules](workflow/rules.md). Paper reviews follow the [full-review contract](../skills/review-paper/references/full-review.md).

## Sources and attribution

- **Skills For Real Engineers**, Matt Pocock, MIT: [upstream repository](https://github.com/mattpocock/skills). Concepts include source-based research, prototypes, domain modeling, review, incremental delivery and writing useful agent instructions.
- **Multica Best Practices**, MIT, copyright Multica Squad Playbook Contributors: [upstream repository](https://github.com/it235/multica-best-practices), [license](https://github.com/it235/multica-best-practices/blob/main/LICENSE), checked 2026-11-28. Concepts include requirement framing, technical design, test coverage, verification evidence and separating role instructions from reusable methods. Adaptations are in the [skill design crosswalk](skill-design.md).
- LangChain's [Subagents guide](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents), checked 2026-11-28, is the reference for the README's supervisor/specialist comparison. The kit applies centralized delegation through Multica issues and callbacks; it imports no LangChain code or worker-state semantics.
- **Multica.** The installer and collaboration helpers require Multica CLI 0.13.0+. Dispatch and handoff guidance is checked against v0.17.0 in the [0.17 dispatch review](research/multica-0.17-dispatch.md). Later behavior: [changelog](https://multica.ai/changelog), [workflow guide](https://multica.ai/docs/workflows), [issue wakeups](https://multica.ai/docs/issue-wakeups), [0.15.0 CLI reference](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md). Check [optional features](guides/new-workspace-pilot.md#optional-multica-features) before enabling them.
- Design Council's [Framework for Innovation](https://www.designcouncil.org.uk/resources/framework-for-innovation/) informs the divergent/convergent distinction. It is credited under its stated CC BY 4.0 terms; no source diagram is reproduced.
- External PDF skills and tools are linked in [PDF capabilities](guides/pdf-capabilities.md). They are recommendations, not bundled dependencies, and keep their own licenses.

The wording in this kit is newly authored. Upstream MIT notices are retained in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). No performance improvement is claimed from prompt size alone.
