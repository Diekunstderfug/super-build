# Super Build

Super Build helps you delegate research, data analysis, system design, software delivery and recursive self-improvement (RSI) to a team of agents on Multica. **[The goal](docs/design.md#project-goal) is to let you step away while the team coordinates the work and checks the result.**

Give a clear task directly to a specialist, or assign a squad when the work needs coordination. Lead plans backward from the outcome, delegates focused tasks and brings the evidence together on the parent issue. You choose the checkpoints and which decisions to keep, such as reviewing a pull request.

This repository ships agent profiles, skills, squad policies, setup tools and worked examples. Multica and the configured runtime execute the runs; there is no model or hosted service here. Guides, workflow rules and research notes are listed in the [documentation index](docs/README.md).

| | |
| --- | --- |
| Covers | Open research and paper review, data analysis, engineering design, software delivery and Key-Node RSI iteration. |
| Includes | 10 roles, 6 squad presets, 17 skills, a plain-text bundle compiler, fleet and project configurators, and three worked examples. |
| Requires | Python 3.12+, an authenticated Multica CLI `0.13.0+` (dispatch guidance is checked against `0.17.0`), a workspace and a configured runtime. |
| Verified by | Offline tests and `setup.py --doctor` for packaging and host readiness. Agent routing and behavior need a live pilot; see [validation limits](VALIDATION.md). |

## Quick install

Written so an agent can install on the user's behalf. Run on the machine and account that run the Multica daemon.

```bash
git clone https://github.com/Diekunstderfug/super-build && cd super-build
multica auth status                # not signed in: ask the user to run `multica setup`, then stop
multica workspace list --full-id   # several workspaces: ask the user which one
cat > setup.local.toml <<'EOF'
[multica]
workspace_id = "WORKSPACE_UUID"
EOF
python3 -B scripts/setup.py --config setup.local.toml --plan \
  && python3 -B scripts/setup.py --config setup.local.toml --apply \
  && python3 -B scripts/setup.py --config setup.local.toml --doctor
```

- **Defaults.** This minimal config installs all six squads, the research tool pack and every skill. Setup discovers the runtime when exactly one runs on this host. Otherwise it stops and asks for `runtime_id`; list candidates with `multica --workspace-id WORKSPACE_UUID runtime list --output json`. A runtime ID is not a workspace member ID.
- **Routine prompt and skill updates.** With the workspace in `setup.local.toml`, preview with `python3 -B scripts/setup.py --content-only` and sync with `python3 -B scripts/setup.py --content-only --apply`. This preserves each agent's model, runtime, tool paths and skill bindings. See [what gets updated](docs/guides/multica-installation.md#refresh-prompts-and-skills).
- **Full configuration changes.** A normal install stops on existing names. For changes to runtime assignments, bindings or membership, follow the [full refresh guide](docs/guides/multica-installation.md#refresh-with-setuppy) and confirm the scope before using `--update-existing`.
- **Done means** `--doctor` passes. Report its output. Doctor checks host and configuration readiness, not routing; offer the [generic pilot](docs/guides/new-workspace-pilot.md) to observe real runs.

## Choosing a review path

- **Solo.** Ask one specialist to explain an observed failure and return the evidence when no implementation or independent sign-off is needed.
- **Pair.** For a bounded fix with an authorized review route, have the engineer submit the tested change to a separate reviewer. Keep the findings and verification on the same issue.
- **Squad.** For a change spanning several owners, Lead dispatches the initial work and makes the final decision. Members can hand off a clear next step directly.

## Architecture

Four layers keep prompts lean and workers portable:

- **Agents** (`agents/*.md`) define a specialty, judgment and evidence standards. They hold no IDs, pipelines or retry counts, so the same role works directly or in any squad.
- **Skills** (`skills/*/`) package reusable methods with references, templates and small helpers.
- **Squads** (`squads/*.md`) own a use case's loop, gates, repairs and dispatch policy. Setup pushes them with `--handoff-mode direct`.
- **Issues and docs** hold the live scope, criteria, authority and durable artifacts. Multica adds a Squad Member Brief only on squad-assigned issues, so every individual assignment carries the context it is missing.

[`scripts/prepare.py`](scripts/prepare.py) compiles the sources into plain-text prompts under `build/multica/` and a SHA-256 `bundle.json` skill inventory. It checks each skill against the [package rules](docs/skill-design.md#what-each-package-contains).

### Who gets triggered?

Every arrow that starts agent work is an explicit assignment, wakeup or callback.

```mermaid
sequenceDiagram
    participant You
    participant Lead
    participant Worker as Specialist
    participant Review as Reviewer

    You->>Lead: Assign a ready task or authorize a Mandate
    Lead->>Worker: First step on the squad issue
    Worker-->>Lead: Result and evidence
    Lead->>Lead: Check every grouped trigger, human update and Advisor note
    alt Only known non-blocking partial results while required work runs
        Lead-->>Lead: Record no_action and exit
    else Blocker, correction or completed work
        Lead->>Lead: Reconcile changes and pause affected work as needed
        opt Independent review required and candidate ready
            Lead->>Review: Pinned candidate and scoped criteria
            opt Authorized repair with one owner and no other verdict or decision pending
                Review->>Worker: Direct handoff with findings and closure checks
                Worker-->>Lead: Repaired candidate and checks
                Lead->>Review: Verify the new candidate and affected regressions
            end
            Review-->>Lead: Verdict and uncovered areas
        end
        opt Delivery, agreed checkpoint or human decision due
            Lead-->>You: One synthesis on the parent or a Key-Node card
        end
    end
```

- **Planning.** Lead uses [`plan-work`](skills/plan-work/SKILL.md) to plan from outcomes, dispatches each ready step once with an exact roster mention and exits.
- **Returns.** Workers reply in the triggering thread. Internal handoffs use a short delta (claim, locators, gaps, `BLOCKER`); user-facing deliverables keep full depth.
- **Handoffs.** In [`direct` mode](skills/multica-collab/references/coordination.md#return-work) a member can pass a clear, authorized next step to one teammate on the same issue. Anything needing a decision, an exception or final acceptance goes back to Lead.
- **Human gates.** Scope, release and agreed checkpoints resume only on explicit human approval. Scheduled or webhook autopilots never count as approval.

This is the supervisor/specialist pattern from [LangChain's Subagents guide](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents), implemented through Multica issues, metadata, wakeups and callbacks. See the [leader loop](docs/workflow/leader-loop.md) for the full routing.

**RSI.** The [RSI squad](squads/rsi-loop.md) iterates under one user-authorized Immutable Mandate (objective, target branch, redlines, autonomy, stop conditions). With a complete Mandate, `observe` mode (default) runs the first authorized cycle and asks before starting another. In `auto`, the requested rounds set a ceiling. Both modes stop when the goal is met. In `off`, the team executes only explicit tasks. Landing on an authorized development branch needs an independent `PASS` and green checks. Release branches need explicit authority. See [`rsi-cycle`](skills/rsi-cycle/SKILL.md).

## What makes Lead select a role?

Lead picks from the current squad's roster by the question, the required output and the cost of getting it wrong.

| Role | Use it when | Returns |
| --- | --- | --- |
| [Scout](agents/scout.md) | A topic is unfamiliar, sources are missing or approaches compete. | Source map, options, questions. |
| [Paper Reviewer](agents/paper-reviewer.md) | A paper or mechanism needs close examination. | Critical review, evidence limits, proposed experiments. |
| [Analyst](agents/analyst.md) | Data or measurements need interpretation. | Reproducible analysis, qualified conclusions. |
| [Product Manager](agents/product-manager.md) | Stakeholder needs, scope or an explanation need attention. | Requirements or a grounded explanation. |
| [Systems Engineer](agents/systems-engineer.md) | Behavior, architecture, interfaces or state ownership need a decision. | Design options, contracts, a buildable approach. |
| [Software Engineer](agents/software-engineer.md) | A specified change, prototype or repair is authorized. | Candidate implementation, checks, landing when authorized. |
| [Test & Code Review Engineer](agents/test-code-review-engineer.md) | Code and tests need independent assessment. | Findings, scoped verdict, closure checks. |
| [Verifier](agents/verifier.md) | A scientific, measured or consequential design claim needs independent assessment. | Evidence assessment and limits. |
| [Advisor](agents/advisor.md) | A committed hypothesis or Key-Node card needs a second opinion. Asynchronous, never awaited. | Silent notes in parent metadata; a comment only for a blocker. |

[Lead](agents/lead.md) owns planning, routing, stop conditions, human decisions and the integrated answer. A direct specialist request returns to you without a squad.

## Squad rosters

| Squad / preset | Team alongside Lead |
| --- | --- |
| [Open Research](squads/open-research.md) · `open-research` | Scout, Paper Reviewer, Analyst, Verifier. An inquiry can end with understanding or a valid negative result. |
| [Engineering Design](squads/engineering-design.md) · `engineering-design` | Systems Engineer and Verifier; Product Manager, software roles and Advisor when needed. |
| [Analytics Engineering](squads/analytics-engineering.md) · `analytics-engineering` | Analyst, Software Engineer, Test & Code Review Engineer, Verifier; Systems Engineer for consequential system choices. |
| [Software Delivery](squads/software-delivery.md) · `software-delivery` | Software Engineer and Test & Code Review Engineer; Systems Engineer, Product Manager and Verifier for distinct questions. |
| [RSI Iteration](squads/rsi-loop.md) · `rsi-loop` | Software Engineer and Test & Code Review Engineer; other specialists and Advisor on demand. |
| [Engineering Practice](squads/research-engineering.md) · `research-engineering` (default) | All nine specialists, for work that crosses research, analysis, design and delivery. |

One agent identity can serve several squads. See [Research → Design → Delivery](docs/workflow/research-design-delivery.md) for handoffs between them.

## Skills

| Domain | Skills |
| --- | --- |
| Shared by all roles | [`multica-collab`](skills/multica-collab/SKILL.md) (coordination, state, Git delivery) · [`team-memory`](skills/team-memory/SKILL.md) (reusable lessons) · [`check-host-resources`](skills/check-host-resources/SKILL.md) (concurrency limits) |
| Planning and iteration | [`plan-work`](skills/plan-work/SKILL.md) · [`rsi-cycle`](skills/rsi-cycle/SKILL.md) |
| Discovery and research | [`frame-problem`](skills/frame-problem/SKILL.md) · [`investigate-question`](skills/investigate-question/SKILL.md) · [`review-paper`](skills/review-paper/SKILL.md) · [`extract-paper-pdf`](skills/extract-paper-pdf/SKILL.md) |
| Analysis and experiments | [`analyze-data`](skills/analyze-data/SKILL.md) · [`run-experiment`](skills/run-experiment/SKILL.md) |
| Design, delivery and quality | [`design-solution`](skills/design-solution/SKILL.md) · [`deliver-slice`](skills/deliver-slice/SKILL.md) · [`explain-work`](skills/explain-work/SKILL.md) · [`ub-coding`](skills/ub-coding/SKILL.md) · [`ub-review`](skills/ub-review/SKILL.md) · [`ub-design`](skills/ub-design/SKILL.md) |

Worked examples: [research to experiment](examples/research-to-mvp.md) · [analytics to engineering](examples/analytics-to-engineering.md) · [existing code to reliable delivery](examples/code-to-reliable-delivery.md).

## Install options

[setup.example.toml](setup.example.toml) documents the optional settings: sharing agents with teammates, selected squads, per-role runtime, model and thinking maps, and concurrency limits. Setup compiles the bundle, installs pinned host tools and syncs agents, skills and squads.

To provision project worktrees, repositories and RSI autopilots, copy [project.example.toml](project.example.toml) to `project.local.toml` and run [`scripts/configure_project.py`](scripts/configure_project.py) with `--plan`, `--apply` and `--doctor`.

Two optional features are off by default. Use [team prefixes](docs/guides/multica-installation.md#multiple-teams-in-one-workspace) to share a workspace, or preview [PDF dependencies](docs/guides/pdf-capabilities.md) with `python3 -B scripts/install_skill_dependencies.py --poppler --plan`. Routine setup never runs this PDF installer.

- [Fresh workspace setup and pilot](docs/guides/new-workspace-pilot.md)
- [Refresh or migrate an existing install](docs/guides/multica-installation.md)
- [Manual configuration without the installer](integrations/multica/README.md)
- [Run the same team in Orca (中文)](integrations/orca/README.md)

## License

Original contributions by Diekunstderfug in this project are licensed under [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). The upstream work from [gcgloven/multiagent-engineer-practices](https://github.com/gcgloven/multiagent-engineer-practices/tree/9faee7f83c634db6c05ec5efb54c0e2b69c5a835) remains under MIT.

<details>
<summary>Upstream MIT license and copyright notice</summary>

```text
MIT License

Copyright (c) 2026 Multica Engineer Practices contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

</details>

## Sources and acknowledgments

The [upstream integration notes](docs/research/upstream-reference.md#2026-12-20) describe the later changes adapted through [d1faad2](https://github.com/gcgloven/multiagent-engineer-practices/tree/d1faad2f173967dff30b3863eff3d004a46d35d1), also covered by the upstream MIT notice above.

Super Build began as a fork of **Multica Engineer Practices** by White Wolf Bay / `gcgloven` and contributors. It keeps that project's core ideas: squad-agnostic roles, composable method skills, selectable squad policies, independent review and honest validation.

- [Multica Best Practices](https://github.com/it235/multica-best-practices) (MIT) informs the separation of roles, skills and squad coordination.
- [Skills For Real Engineers](https://github.com/mattpocock/skills) by Matt Pocock (MIT) informs source-based research, prototypes, domain modeling and incremental delivery.
- [ub-mode](https://github.com/unclebob/ub-mode/tree/3da62bf3fcfd2034de41f30d920d2739e566171f) by Robert C. Martin (MIT) informs `ub-coding`, `ub-review` and `ub-design`.

See [design decisions and sources](docs/design.md), [third-party notices](THIRD_PARTY_NOTICES.md), the [publication checklist](docs/guides/publication.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
