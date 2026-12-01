# Multica Engineer Practices

A reusable **Multica multi-agent workflow starter** with **nine agent roles, six squad presets, and fifteen skills** for research, data analysis, system design, software delivery, and Key-Node autonomous RSI iteration.

Give a clear task directly to a specialist, or use a squad when work needs coordination: **Lead chooses who works next, sends a focused brief, and evaluates what comes back.** Specialists contribute to a defined part of the task.

This repository provides reusable agent, skill, and squad configuration plus setup tools and examples. **Multica and the selected runtime execute agent runs**; this repository does not include a model or a hosted agent service.

[Quick overview](#quick-overview) · [Agent triggers](#who-gets-triggered) · [Role selection](#what-makes-lead-select-a-role) · [Squad rosters](#squad-rosters) · [Setup](#install-and-test-a-fresh-workspace)

## Quick overview

| Question | Answer |
| --- | --- |
| What is it? | A Multica starter kit for coordinating AI agent work through individual specialists or reusable squads. |
| What work does it cover? | Research and paper review, data analysis, engineering design, software delivery, and Key-Node RSI iteration. |
| What is included? | Nine agent roles, six squad presets, fifteen skills (fourteen domain/method skills plus `multica-collab`), setup and project-ops tools, and worked examples. |
| What do I need to run it? | An authenticated Multica CLI, a selected workspace, and a configured runtime. See [fresh-workspace setup](docs/new-workspace-pilot.md). |
| How do I verify it? | Setup checks configuration; a live pilot is needed to verify actual agent routing and behavior. See [validation limits](VALIDATION.md). |

## Who gets triggered?

This is the squad route. Each arrow that starts work is an explicit assignment or callback.

```mermaid
sequenceDiagram
    participant You
    participant Lead
    participant Worker as Specialist
    participant Review as Reviewer

    You->>Lead: Assign a ready task
    Lead->>Worker: Roster mention + brief
    Worker-->>Lead: Result comment wakes Lead
    opt Independent review needed
        Lead->>Review: Candidate + review scope
        Review-->>Lead: Verdict comment wakes Lead
    end
    Lead-->>You: Result or next decision
```

**Backlog parks work.** Squads run with `--handoff-mode leader` (pinned during setup and refresh so accidental `direct` peer handoffs do not bypass Lead coordination). A ready squad assignment wakes Lead, which uses [`plan-work`](skills/plan-work/SKILL.md) to plan ready work from outcomes before choosing owners, dispatches each ready specialist with its exact roster mention, records its decision, and exits. Workers post substantive results through the supplied return route (using `--parent <trigger-comment-id>` on comment-triggered runs)—using a concise 4-part internal delta return (`claim`, exact locators/key fields, coverage gap vs explicit counterevidence, and `BLOCKER: none|<reason>`, without rigid character caps that waste extra passes) for intermediate handoffs to Lead while preserving full depth on user-facing deliverables. On **squad-assigned issues**, Multica `0.13.0+` injects a Squad Member Brief (`multica squad briefs <squad-id>`) including squad instructions into any activated member, whereas **individually assigned child issues** (`--to-id <agent-id>`) and direct specialist runs do not receive squad instructions—so keeping specialists squad-agnostic and passing a concise 2–4 bullet brief on every assignment remains essential. See the official [squad execution and callback rules](https://multica.ai/docs/squads).

On re-entry, Lead uses [`multica_collab.py preflight --triage`](skills/multica-collab/SKILL.md) (or issue metadata/children/runs) to fast-exit with `no_action` when required returns are incomplete and non-blocking (`BLOCKER: none`), act immediately on stop-loss `BLOCKER:` returns, and synthesize **once** in the parent when ready—carrying only unresolved scope, the next discriminating check, and **incompressible execution boundaries** (cutoff/time point, admissible-evidence redlines, read-only vs writeback authority, and permission to remain unresolved) into any follow-up child. Blocking review findings send affected work back to its owner for repair and a focused recheck; human checkpoints resume only when explicit approval is present. See [leader loop guide](docs/leader-loop.md), [leader planning patterns](docs/leader-planning-patterns.md), and [workflow simplification study](docs/research-workflow-simplification.md).

This follows the supervisor/subagent pattern described in [LangChain's Subagents guide](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents): a coordinator selects specialists and integrates their results. This kit implements that coordination through Multica issues and agent runs; worker context and session persistence follow the configured runtime.

## What makes Lead select a role?

Lead selects from the current squad's roster. The question, required output, and consequence of getting it wrong determine which expertise is needed.

| Role | Trigger for using it | Returns |
| --- | --- | --- |
| [Scout](agents/scout.md) | An unfamiliar topic, missing sources, or competing approaches. | A source map, options, and useful questions. |
| [Paper Reviewer](agents/paper-reviewer.md) | A paper or scientific mechanism needs close examination. | A full critical review, evidence limits, and proposed experiments. |
| [Analyst](agents/analyst.md) | Data or measurements need interpretation. | Reproducible analysis and qualified conclusions. |
| [Product Manager](agents/product-manager.md) | Stakeholder needs, scope, or an explanation needs attention. | Clear requirements or a grounded explanation of the work. |
| [Systems Engineer](agents/systems-engineer.md) | Behavior, architecture, interfaces, or state ownership needs a decision. | Design options, contracts, and a buildable approach. |
| [Software Engineer](agents/software-engineer.md) | A specified change, prototype, or repair is authorized. | A candidate implementation and its checks. |
| [Test & Code Review Engineer](agents/test-code-review-engineer.md) | Code and test effectiveness need independent assessment. | Findings, a scoped verdict, and closure checks. |
| [Verifier](agents/verifier.md) | A scientific, measured-benefit, or consequential design claim needs independent assessment. | Evidence assessment, uncertainty, and applicability limits. |

[Lead](agents/lead.md) owns routing, dependencies, the remaining budget, human decisions, and the integrated answer. Product Manager's explanation is optional and can be requested at any stage. A direct specialist request returns to you without requiring a squad. Independent assignments can run in parallel when ownership and outputs are distinct.

## Squad rosters

A preset chooses the available team and its coordination policy. Start with the one that fits the task; a change of working mode can use an explicit handoff.

| Squad / preset | Team available alongside Lead |
| --- | --- |
| [Open Research Squad](squads/open-research.md) · `open-research` | Scout, Paper Reviewer, Analyst, and Verifier for questions, literature, and research evidence. Inquiry can finish with understanding or a valid negative result. |
| [Engineering Design Squad](squads/engineering-design.md) · `engineering-design` | Systems Engineer and Verifier for behavior and design decisions; Product Manager and software specialists contribute when needed. |
| [Analytics Engineering Squad](squads/analytics-engineering.md) · `analytics-engineering` | Analyst, Software Engineer, Test & Code Review Engineer, and Verifier for analysis and justified changes; Systems Engineer joins for consequential system choices. |
| [Software Delivery Squad](squads/software-delivery.md) · `software-delivery` | Software Engineer and Test & Code Review Engineer for implementation and repairs; Systems Engineer, Product Manager, and Verifier join for distinct questions. |
| [RSI Iteration Squad](squads/rsi-loop.md) · `rsi-loop` | Software Engineer and Test & Code Review Engineer for Key-Node autonomous iteration under an Immutable Mandate (`off`/`observe`/`auto`), with Analyst, Systems Engineer, Verifier, and Product Manager on demand. |
| [Engineering Practice Squad](squads/research-engineering.md) · `research-engineering` (default) | All eight specialists available for work that crosses research, analysis, design, and delivery. |

The same agent identities can serve several squads. Runtime access and permissions still apply. Open Research uses its own [coordination policy](squads/research-common.md); engineering squads use [shared engineering coordination](squads/common.md). See [Research → Design → Delivery](docs/research-design-delivery.md) for handoffs.

## Install and test a fresh workspace

Run on the machine and account that will execute the agents. Use Python 3.12 or newer for the full dependency pack and an authenticated Multica CLI 0.7.1 or newer (`0.13.0+` recommended for Squad Member Briefs, `--handoff-mode leader` pinning, `issue wakeup` subcommands, and workspace-shared agent permissions).

```bash
multica auth status
multica workspace list --full-id
multica --workspace-id WORKSPACE_UUID runtime list --output json
cp setup.example.toml setup.local.toml
```

Replace `WORKSPACE_UUID` with the selected workspace ID. In `setup.local.toml`, set `multica.workspace_id` and `multica.runtime_id`. Add that runtime to `host.local_runtime_ids` only if it runs on this host. A workspace member ID is different from a runtime ID. `multica agent create` defaults to owner-private (`private`); in a shared team workspace, set `public_to_workspace = true` under `[multica]` in `setup.local.toml` (or pass `--public-to-workspace` to `scripts/install_multica.py`, which sets `--permission-mode public_to --public-to-workspace`) so workspace teammates can invoke the installed agents. For a named CLI connection, use the same profile for discovery and configuration.

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
python3 -B scripts/setup.py --config setup.local.toml --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

Setup validates UTF-8 skill sources and plain-text prompt bundles (`scripts/prepare.py`, generating `build/multica/` + `bundle.json` SHA-256 inventory without intermediate `.zip` archives), provisions pinned host tools, and syncs agents, skills, and squads; `scripts/configure_project.py` (`project.example.toml`) optionally provisions `Multica 0.13.0+` project worktree/repository resources and `rsi-loop` autopilots. Doctor checks host/configuration readiness; observe actual agent routing separately. Follow the [complete setup and generic pilot guide](docs/new-workspace-pilot.md). For an existing installation, use the [refresh guide](docs/multica-installation.md); a deliberate refresh needs `update_existing=true`. The [manual configuration guide](integrations/multica/README.md) is also available.

Official Multica references: [agent configuration](https://multica.ai/docs/agents-create), [skills](https://multica.ai/docs/skills), [squad setup](https://multica.ai/docs/squads), and the [complete tutorial](https://multica.ai/docs/tutorial). Architecture and setup references checked **2026-11-28**.

## Working depth and evidence

Choose the requested outcome: a research answer, design proposal, bounded prototype, or accepted roadmap increment. A clear request carries its scope and authority. Substantial roadmap work follows the [working rules and human checkpoints](docs/workflow.md); a quick MVP uses the [compact brief](templates/quick-mvp.md). Implementation and review detail stay with the responsible task, and Lead returns the substantive result.

Fifteen [skills](docs/skill-design.md)—fourteen domain/method skills plus `multica-collab`—support the roles with procedures, runtime collaboration helpers, and working resources: [`plan-work`](skills/plan-work/SKILL.md) plans dependencies, discriminating checks, and evidence-triggered replans before owner selection; [`rsi-cycle`](skills/rsi-cycle/SKILL.md) adds Key-Node autonomous RSI iteration and verified direct branch landing (see also [OMP Advisor notes](docs/omp-advisor.md)); and [`multica-collab`](skills/multica-collab/SKILL.md) adds `Multica 0.13.0+` concurrent `preflight --triage --no-git`, staged/DAG sub-issues, issue metadata/usage/sibling telemetry, `multica doc` persistence, and managed-worktree Git safety. Tools must be available in the worker's runtime; see [PDF capabilities](docs/pdf-capabilities.md) and [validation limits](VALIDATION.md). Generic pilot cases are authored public examples. Their presence, or a successful import, does not establish that managed runs have passed them.

Worked examples: [research to experiment](examples/research-to-mvp.md), [analytics to engineering](examples/analytics-to-engineering.md), and [existing code to reliable delivery](examples/code-to-reliable-delivery.md). Operational & research guides: [leader loop](docs/leader-loop.md), [leader planning patterns](docs/leader-planning-patterns.md), [workflow simplification](docs/research-workflow-simplification.md), and [OMP Advisor](docs/omp-advisor.md).

## Sources and public release

[Multica Best Practices](https://github.com/it235/multica-best-practices) informs the separation of agent roles, reusable skills, and squad coordination. See [design decisions and sources](docs/design.md), the [adaptation crosswalk](docs/skill-design.md), [third-party notices](THIRD_PARTY_NOTICES.md), and [LICENSE](LICENSE).

Use the [publication checklist](docs/publication.md) for the reviewed Git file set. Local configuration, runtime records, and historical project evidence stay in ignored paths. Contributions should follow [CONTRIBUTING.md](CONTRIBUTING.md).
