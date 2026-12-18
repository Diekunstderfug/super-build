# Super Build

Super Build helps you delegate research, data analysis, system design, software delivery and recursive self-improvement (RSI) on Multica. **[The goal](docs/design.md#project-goal) is to let you step away while the team coordinates the work and checks the result.**

Give a clear task directly to a specialist, or assign a squad when work needs coordination. Lead plans backward from the outcome, delegates focused tasks and brings the evidence together on the parent issue. You choose the checkpoints and which decisions to keep, such as reviewing a pull request.

This repository ships reusable agent profiles, skills, squad policies, deterministic runtime helpers, fleet/project setup tools, and worked examples. **Multica and the configured runtime execute agent runs**; this repository does not include a model or a hosted agent service. Originally derived from **Multica Engineer Practices**, Super Build retains its role separation and evidence discipline while introducing a substantially evolved architecture for Multica `0.13.0+` (see [Acknowledgments](#sources-acknowledgments-and-public-release)).

[Quick overview](#quick-overview) · [Architecture](#architecture) · [Agent triggers](#who-gets-triggered) · [Role selection](#what-makes-lead-select-a-role) · [Squad rosters](#squad-rosters) · [Setup](#install-and-test-a-fresh-workspace) · [Working depth](#working-depth-and-evidence) · [Acknowledgments](#sources-acknowledgments-and-public-release)

## Quick overview

See the [development priorities](docs/design.md#development-priorities), [Multica 0.17 dispatch review (中文)](docs/multica-0.17-dispatch.md) and [upstream stack and skill guide (中文)](docs/upstream-reference.md).

| Question | Answer |
| --- | --- |
| What is it? | A Multica `0.13.0+` multi-agent engineering and autonomous RSI architecture supporting direct specialist runs and Leader-coordinated squads. |
| What work does it cover? | Open research and paper review, data analysis, engineering design, software delivery, and Key-Node autonomous RSI iteration. |
| What is included? | 10 agent roles, 6 squad presets, 16 skills (14 methods plus `multica-collab` and `team-memory`), a fail-closed plain-text bundle compiler, fleet & project configurators, and worked examples. |
| What is new in this architecture? | Planning-first Lead (`plan-work`), lossless 4-part delta returns with compact `preflight`, Key-Node RSI loops (`rsi-loop` + `rsi-cycle`) with verified direct dev-branch landing, native `0.13.0+` collaboration helpers (`multica-collab`), direct UTF-8 packaging without `.zip`, and project-ops automation (`configure_project.py`). |
| What do I need to run it? | Python 3.12+, an authenticated Multica CLI `0.13.0+`, a target workspace, and a configured runtime. See [fresh-workspace setup](docs/new-workspace-pilot.md). |
| How do I verify it? | Offline tests and `setup.py --doctor` validate packaging, scripts, and host readiness; a live workspace pilot is required to verify agent routing and behavior. See [validation limits](VALIDATION.md). |

## Architecture

[ADR-1 · 自主系统的边界、反馈与停止判断](docs/adr/0001-autonomous-work.md) explains how agents decide when to continue and when to stop.

[ADR-2 · 模型判断用场景评审，代码行为用 TDD](docs/adr/0002-model-evaluation.md) separates scenario review of model decisions from tests of deterministic code.

[ADR-3 · 个人项目可以从外层会话指挥 Multica](docs/adr/0003-personal-project-steering.md) describes how an authorized client can steer a personal project while Lead owns execution.

[ADR-4 · 全流程低打扰](docs/adr/0004-low-interruption.md) explains when a handoff needs human attention and how to check what actually reached the user.

[ADR-5 · 受管小队统一使用成员直接交接](docs/adr/0005-direct-handoff.md) sets every managed squad to `direct` on creation and refresh. Lead assigns the first step and handles exceptions and final acceptance checks.

Super Build separates agent capability, reusable methods, squad orchestration, and Multica `0.13.0+` runtime state across four explicit layers so prompts stay lean, workers stay portable, and durable state never vanishes across ephemeral worktrees.

```mermaid
flowchart TD
    subgraph L1["1. Authoring & Plain-Text Packaging"]
        SRC["agents/ (10) · squads/ (6) · skills/ (16)"]
        PREP["scripts/prepare.py · UTF-8 fail-closed validator"]
        BUNDLE["build/multica/*.md + bundle.json · SHA-256, no .zip"]
        SRC --> PREP --> BUNDLE
    end

    subgraph L2["2. Fleet & Project Provisioning"]
        SETUP["scripts/setup.py + install_multica.py · runtime/model/thinking maps · direct handoffs"]
        PROJ["scripts/configure_project.py · worktree · github_repo · Mandate autopilots"]
        BUNDLE --> SETUP
    end

    subgraph L3["3. Coordination & Autonomous RSI Layer"]
        PLAN["Planning-First Lead · plan-work outcome-backward & discriminating checks"]
        DELTA["Lossless Delta & Fast-Exit Triage · 4-part delta · no_action · single synthesis"]
        RSI["Key-Node RSI Loop · rsi-loop + rsi-cycle · Immutable Mandate · direct dev landing"]
        PLAN --> DELTA
        PLAN --> RSI
    end

    subgraph L4["4. Multica 0.13.0+ Runtime Collaboration"]
        HELPER["multica-collab · preflight · typed state-get/set · check-redlines · safe land/ledger"]
        STATE["Persistent State & Git Hygiene · multica doc · issue metadata · worktree safety"]
        HELPER --> STATE
    end

    SETUP --> L3
    PROJ --> L4
    L3 <--> L4
```

### Key architectural pillars

1. **Four-layer separation of concerns**
   - **Agents** (`agents/*.md`) define squad-agnostic specialty, judgment, and evidence standards—never hardcoding IDs, pipelines, or retry counters.
   - **Skills** (`skills/*/`) package reusable procedures, references, templates, and vetted deterministic helpers (`.py`/`.sh`).
   - **Squads** (`squads/*.md`) own use-case loops, gates, repair decisions, and dispatch/return policy, compiled from shared policies (`squads/common.md` or `squads/research-common.md`) and set to [`--handoff-mode direct`](docs/adr/0005-direct-handoff.md) during setup and refresh.
   - **Issues & Docs** hold live task scope, criteria, authorization, and durable artifacts. Because Multica `0.13.0+` injects Squad Member Briefs (`multica squad briefs <squad-id>`) on **squad-assigned issues** but not on individually assigned child issues (`--to-id`) or direct runs, specialists remain squad-agnostic and each assignment carries only the missing context.

2. **Planning-first Lead & lossless delta collaboration**
   - [`plan-work`](skills/plan-work/SKILL.md) (distilled from cross-framework planning studies in [leader planning patterns](docs/leader-planning-patterns.md)) drives Lead to work backward from observable outcomes, isolate the smallest discriminating check before choosing owners, and replan only affected branches when counterevidence arrives.
   - Validated in controlled same-model trials ([workflow simplification study](docs/research-workflow-simplification.md)), internal worker-to-Lead handoffs use a concise **4-part delta return** (`claim`, exact locators/key fields, coverage gap vs explicit counterevidence, and `BLOCKER: none|<reason>`) without rigid character caps that trigger wasteful rewrite turns—while keeping full depth on user-facing deliverables.
   - On re-entry, Lead reconciles grouped callbacks and fresh human input with the original deliverables. [Triage](skills/multica-collab/references/coordination.md#handle-grouped-callbacks) flags changed returns and pending advice. Lead keeps unaffected evidence, asks whether the obstacle matters to the goal, then continues, changes approach, waits or finishes.

3. **Key-Node autonomous RSI iteration (`rsi-loop` + `rsi-cycle`)**
   - The [RSI method](skills/rsi-cycle/SKILL.md) records the objective, target branch, verification redlines, autonomy and stop conditions in one user-authorized **Immutable Mandate**. A clear request can supply all five. Multica records usage automatically. Only explicit resource limits apply.
   - The [RSI squad](squads/rsi-loop.md) executes explicit tasks in `off`, checks with the user before another cycle in `observe` (default), and treats the requested rounds in `auto` as a ceiling (two if unspecified). Stop when the goal is met. An authorized reply such as `继续吧` can resume an ordinary [decision message](skills/rsi-cycle/templates/key-node-card.md). For a native question, submit the answer on the card. Expansion of scope needs its own authorization.
   - A valid negative result can answer the question or justify an alternative within the same window. Invalid measurements and blocked runs leave the cycle open. Respect explicit stop rules and locked evaluation redlines. Direct landing on an authorized development or integration branch requires independent `PASS` and green required checks. Production and release targets need explicit human authority. See the [iteration procedure](skills/multica-collab/references/iteration.md) and [OMP Advisor notes](docs/omp-advisor.md).

4. **Native Multica collaboration and plain-text packaging**
   - Multica supplies the roster, workflow steps, threaded callbacks and event-driven wakeups. Each role loads [`multica-collab`](skills/multica-collab/SKILL.md) on demand alongside the built-in `multica-platform`. The fourteen domain skills and six squad policies stay independent of the CLI.
   - Read [coordination](skills/multica-collab/references/coordination.md) for dispatch, grouped replies, shared evidence and waits, [iteration state](skills/multica-collab/references/iteration.md) for Advisor and human checkpoints, and [Git and CLI](skills/multica-collab/references/cli-primitives.md) for typed state, verified landing and rollback. The [helper](skills/multica-collab/scripts/multica_collab.py) runs with the Python standard library.
   - [`scripts/prepare.py`](scripts/prepare.py) compiles plain-text prompts (`build/multica/{agents,squads}/*.md`) and a deterministic SHA-256 `bundle.json` skill inventory directly from `skills/<name>/` (no intermediate `.zip` archives), failing closed on invalid UTF-8, secrets, binaries, symlinks, or Open Agent Skills size/file bounds, paired with `--base-revision`-guarded skill sync and project-ops provisioning ([`scripts/configure_project.py`](scripts/configure_project.py)).

## Who gets triggered?

This is the squad execution route. Every arrow that starts agent work is an explicit assignment, wakeup, or callback.

```mermaid
sequenceDiagram
    participant You
    participant Lead
    participant Helper as multica_collab.py
    participant Worker as Specialist
    participant Review as Reviewer

    You->>Lead: Assign ready task (or signed Mandate)
    Lead->>Helper: preflight (state · open children · siblings · git)
    Lead->>Worker: First step on the squad issue
    Worker-->>Lead: Candidate and evidence for independent review
    Lead->>Lead: Check every grouped trigger
    alt Known partial results with no blocker
        Lead-->>Lead: Record no_action and exit
    else Reconcile blockers, corrections or completed work
        Lead->>Helper: preflight
        opt Independent review required
            Lead->>Review: Pinned candidate record + scoped criteria
            opt One authorized repair with a clear owner
                Review->>Worker: Direct handoff with findings and closure checks
                Worker-->>Lead: Repaired candidate and checks
                Lead->>Review: Verify the new candidate
            end
            Review-->>Lead: Verdict and uncovered areas
        end
        Lead-->>You: Single parent synthesis or Key-Node card
    end
```

- **Member handoffs.** [`direct`](docs/adr/0005-direct-handoff.md) lets a member pass a clear next step to one teammate on the same squad issue. An unaddressed result goes back to Lead for decisions, exceptions or completion. For [gated children](skills/multica-collab/references/coordination.md#children-and-waits), verify parking or keep the issue unassigned without a workflow handoff. New 0.17 workspaces allow `backlog` to auto-start by default.
- **Focused dispatch, threaded delta returns.** A ready squad assignment wakes Lead, which uses [`plan-work`](skills/plan-work/SKILL.md) to plan from outcomes before picking owners, dispatches the first ready steps using exact roster mentions and concise briefs, records its evaluation, and exits. Workers reply via `--parent <trigger-comment-id>` on comment-triggered runs, returning a 4-part internal delta (or full deliverable depth on user-facing outputs).
- **Fast-exit triage, bounded repair, and explicit human gates.** On re-entry, Lead checks every grouped callback, fast-exits (`no_action`) on non-blocking partial returns, acts immediately on `BLOCKER:` counterevidence, and synthesizes once when ready. Blocking review findings route only affected work back to its owner for bounded repair and closure checks; human checkpoints and Key Nodes resume only on explicit human approval (scheduled/webhook `autopilots` never count as human approval). See the [leader loop guide](docs/leader-loop.md) and official [Multica squad execution rules](https://multica.ai/docs/squads).

This follows the supervisor/subagent pattern described in [LangChain's Subagents guide](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents): a coordinator selects specialists and integrates their results. Super Build implements that coordination through Multica issues, metadata, wakeups, and callbacks; worker context and session persistence follow the configured runtime.

## What makes Lead select a role?

Lead selects from the current squad's roster. The question, required output, and consequence of getting it wrong determine which expertise is needed.

| Role | Trigger for using it | Returns |
| --- | --- | --- |
| [Scout](agents/scout.md) | An unfamiliar topic, missing sources, or competing approaches. | A source map, options, and useful questions. |
| [Paper Reviewer](agents/paper-reviewer.md) | A paper or scientific mechanism needs close examination. | A full critical review, evidence limits, and proposed experiments. |
| [Analyst](agents/analyst.md) | Data or measurements need interpretation. | Reproducible analysis and qualified conclusions. |
| [Product Manager](agents/product-manager.md) | Stakeholder needs, scope, or an explanation needs attention. | Clear requirements or a grounded explanation of the work. |
| [Systems Engineer](agents/systems-engineer.md) | Behavior, architecture, interfaces, or state ownership needs a decision. | Design options, contracts, and a buildable approach. |
| [Software Engineer](agents/software-engineer.md) | A specified change, prototype, or repair is authorized. | A candidate implementation, checks, and verified branch landing when authorized. |
| [Test & Code Review Engineer](agents/test-code-review-engineer.md) | Code and test effectiveness need independent assessment. | Findings, a scoped verdict, and closure checks. |
| [Verifier](agents/verifier.md) | A scientific, measured-benefit, or consequential design claim needs independent assessment. | Evidence assessment, uncertainty, and applicability limits. |
| [Advisor](agents/advisor.md) | A committed hypothesis or Key-Node card needs an independent second opinion (one asynchronous Advisor per parent task, never awaited). | Silent `nit`/`concern` notes in parent `advisor_*` metadata; a comment only for a `blocker`. |

[Lead](agents/lead.md) owns top-level planning, routing, dependencies, stop conditions, human decisions, and the integrated answer. Product Manager's explanation is optional and can be requested at any stage. A direct specialist request returns to you without requiring a squad. Independent assignments can run in parallel when ownership, interfaces, and write boundaries are distinct.

## Squad rosters

A preset chooses the available team and its coordination policy. Start with the one that fits the task; a change of working mode can use an explicit handoff.

| Squad / preset | Team available alongside Lead |
| --- | --- |
| [Open Research Squad](squads/open-research.md) · `open-research` | Scout, Paper Reviewer, Analyst, and Verifier for questions, literature, and research evidence. Inquiry can finish with understanding or a valid negative result. |
| [Engineering Design Squad](squads/engineering-design.md) · `engineering-design` | Systems Engineer and Verifier for behavior and design decisions; Product Manager, software specialists, and optional Advisor contribute when needed. |
| [Analytics Engineering Squad](squads/analytics-engineering.md) · `analytics-engineering` | Analyst, Software Engineer, Test & Code Review Engineer, and Verifier for analysis and justified changes; Systems Engineer joins for consequential system choices. |
| [Software Delivery Squad](squads/software-delivery.md) · `software-delivery` | Software Engineer and Test & Code Review Engineer for implementation and repairs; Systems Engineer, Product Manager, and Verifier join for distinct questions. |
| [RSI Iteration Squad](squads/rsi-loop.md) · `rsi-loop` | Software Engineer and Test & Code Review Engineer for Key-Node autonomous iteration under an Immutable Mandate (`off`/`observe`/`auto`), with Scout, Paper Reviewer, Analyst, Systems Engineer, Verifier, Product Manager, and Advisor on demand. |
| [Engineering Practice Squad](squads/research-engineering.md) · `research-engineering` (default) | All nine specialists available for work that crosses research, analysis, design, and delivery. |

The same agent identities can serve several squads; runtime access and permissions still apply. Open Research uses its own [coordination policy](squads/research-common.md); engineering squads use [shared engineering coordination](squads/common.md). See [Research → Design → Delivery](docs/research-design-delivery.md) for handoffs.

## Install and test a fresh workspace

Run on the machine and account that will execute the agents. Use Python 3.12 or newer for the full dependency pack and an authenticated Multica CLI `0.13.0+` (for Squad Member Briefs, `--handoff-mode direct` pinning, `issue wakeup`, workspace-shared agent permissions, per-role model/thinking tuning, and project resources).

### 1. Discover workspace & configure fleet (`setup.local.toml`)

```bash
multica auth status
multica workspace list --full-id
multica --workspace-id WORKSPACE_UUID runtime list --output json
cp setup.example.toml setup.local.toml
```

In `setup.local.toml` (see [setup.example.toml](setup.example.toml)):
- Set `multica.workspace_id` and `multica.runtime_id` (a runtime ID is distinct from a workspace member ID). Add a runtime to `host.local_runtime_ids` only if it runs on this host.
- **Shared team workspaces**: set `public_to_workspace = true` under `[multica]` (or `--public-to-workspace` on `scripts/install_multica.py`) so teammates can invoke the installed agents.
- **Heterogeneous fleet tuning (`0.13.0+`)**: optionally configure per-role `[runtime_map]`, `[model_map]`, `[thinking_map]`, `max_concurrent_tasks`, and `[runtime_concurrency]`. For remote-only refreshes against an existing heterogeneous workspace, use `scripts/setup.py --remote-only` with `preserve_existing_runtimes = true` and `update_existing = true`.

### 2. Plan, apply, and verify workspace installation

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
python3 -B scripts/setup.py --config setup.local.toml --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

Setup compiles and validates plain-text prompts and UTF-8 skills via [`scripts/prepare.py`](scripts/prepare.py) (`build/multica/` + `bundle.json` SHA-256 inventory, no `.zip` archives), provisions pinned host tools, and syncs agents, skills, and squads with `--handoff-mode direct`. Doctor checks host and configuration readiness; observe live agent routing separately.

### 3. Optionally provision project worktrees, repos, and autopilots (`0.13.0+`)

```bash
cp project.example.toml project.local.toml
python3 -B scripts/configure_project.py --config project.local.toml --plan
python3 -B scripts/configure_project.py --config project.local.toml --apply
python3 -B scripts/configure_project.py --config project.local.toml --doctor
```

[`scripts/configure_project.py`](scripts/configure_project.py) ([project.example.toml](project.example.toml)) provisions `local_directory` (`execution_mode = "worktree"`), `github_repo` project resources, and schedule/webhook `autopilots` (e.g., nightly or CI-failure RSI Mandate checks).

Multica 0.15.0+ supports [sparse checkouts](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md#L675-L680). Set `sparse_paths` on a `github_repo` resource to manage its directory list. Omit the field to preserve existing settings. See [project configuration and version checks](docs/new-workspace-pilot.md#optional-multica-features) before enabling it.

Guides: [complete setup and generic pilot guide](docs/new-workspace-pilot.md) · [refresh and migration guide](docs/multica-installation.md) (`update_existing = true`) · [manual configuration guide](integrations/multica/README.md).

Official Multica references: [agent configuration](https://multica.ai/docs/agents-create), [skills](https://multica.ai/docs/skills), [squad setup](https://multica.ai/docs/squads), and the [complete tutorial](https://multica.ai/docs/tutorial). Architecture and setup references checked **2026-11-28**.

## Working depth and evidence

Choose the requested outcome: a research answer, design proposal, bounded prototype, accepted roadmap increment, or Mandate-governed RSI cycle. A clear request carries its scope and authority. Substantial roadmap work follows the [working rules and human checkpoints](docs/workflow.md); a quick MVP uses the [compact brief](templates/quick-mvp.md). Implementation and review detail stay with the responsible task, and Lead returns the substantive result.

### Skill catalog (16 skills)

| Domain | Skills | Role in the workflow |
| --- | --- | --- |
| Shared by all 10 roles | [`multica-collab`](skills/multica-collab/SKILL.md) · [`team-memory`](skills/team-memory/SKILL.md) | Multica coordination, state and Git delivery. Each role decides when to consult prior lessons. Lead decides whether to record lessons authorized for cross-project sharing in a designated workspace document. |
| Planning & Iteration | [`plan-work`](skills/plan-work/SKILL.md) · [`rsi-cycle`](skills/rsi-cycle/SKILL.md) | Plan from outcomes, revise plans as evidence changes and run Key-Node RSI cycles under an Immutable Mandate. |
| Discovery & Research | [`frame-problem`](skills/frame-problem/SKILL.md) · [`investigate-question`](skills/investigate-question/SKILL.md) · [`review-paper`](skills/review-paper/SKILL.md) · [`extract-paper-pdf`](skills/extract-paper-pdf/SKILL.md) | Problem framing and rival alternatives; source-grounded investigation; seven-section deep paper reviews; Docling PDF extraction with page provenance. |
| Analysis & Experimentation | [`analyze-data`](skills/analyze-data/SKILL.md) · [`run-experiment`](skills/run-experiment/SKILL.md) | Reproducible quantitative analysis and confounding/sensitivity checks; exploratory and confirmatory experiment design with valid negative results. |
| Design, Delivery & Quality | [`design-solution`](skills/design-solution/SKILL.md) · [`deliver-slice`](skills/deliver-slice/SKILL.md) · [`explain-work`](skills/explain-work/SKILL.md) · [`ub-coding`](skills/ub-coding/SKILL.md) · [`ub-review`](skills/ub-review/SKILL.md) · [`ub-design`](skills/ub-design/SKILL.md) | Buildable architecture and interfaces; end-to-end slice delivery and verified direct branch landing; audience-grounded explanations; scoped `ub-mode`-inspired coding, independent review (`crapper`/`dryer`/`mutator`), and domain-boundary design. |

See [skill design](docs/skill-design.md) for package structure and resource validation rules. Required tools must be available in the worker's runtime; see [PDF capabilities](docs/pdf-capabilities.md) and [validation limits](VALIDATION.md). Generic pilot cases are authored public examples—their presence or a successful import does not establish that managed runs have passed them.

- **Worked examples**: [research to experiment](examples/research-to-mvp.md) · [analytics to engineering](examples/analytics-to-engineering.md) · [existing code to reliable delivery](examples/code-to-reliable-delivery.md)
- **Architecture & research guides**: [leader loop](docs/leader-loop.md) · [leader planning patterns](docs/leader-planning-patterns.md) · [workflow simplification study](docs/research-workflow-simplification.md) · [OMP Advisor notes](docs/omp-advisor.md)

## Sources, acknowledgments, and public release

### Original project acknowledgment

Super Build originated as a fork of **Multica Engineer Practices** (originally authored by **White Wolf Bay / `gcgloven`** and the Multica Engineer Practices contributors, MIT-licensed — see [LICENSE](LICENSE)). We are deeply grateful to the original project for establishing the core philosophy that still anchors this repository: clean separation between squad-agnostic roles, composable method skills, selectable squad policies, independent review boundaries, and disciplined validation honesty.

Building on that foundation, Super Build introduces deep in-house architectural extensions—including planning-first Lead orchestration (`plan-work`), lossless 4-part delta collaboration and compact `preflight`, the Key-Node autonomous RSI loop (`rsi-loop` + `rsi-cycle`) with verified direct branch landing, the native Multica `0.13.0+` collaboration layer (`multica-collab`), direct plain-text UTF-8 packaging without `.zip` archives, heterogeneous fleet tuning, and project-ops provisioning (`configure_project.py`).

### Upstream inspirations & attribution

- [Multica Best Practices](https://github.com/it235/multica-best-practices) (MIT) informs the separation of agent roles, reusable skills, and squad coordination.
- [Skills For Real Engineers](https://github.com/mattpocock/skills) by Matt Pocock (MIT) informs source-based research, prototypes, domain modeling, and incremental delivery.
- [ub-mode](https://github.com/unclebob/ub-mode/tree/3da62bf3fcfd2034de41f30d920d2739e566171f) by Robert C. Martin (MIT) informs the scoped `ub-coding`, `ub-review`, and `ub-design` skills.
- Cross-framework planning and runtime advisor analyses are documented in [leader planning patterns](docs/leader-planning-patterns.md) and [OMP Advisor notes](docs/omp-advisor.md).

See [design decisions and sources](docs/design.md), the [adaptation crosswalk](docs/skill-design.md), [third-party notices](THIRD_PARTY_NOTICES.md), and [LICENSE](LICENSE).

Use the [publication checklist](docs/publication.md) for the reviewed Git file set. Local configuration, runtime records, and historical project evidence stay in ignored paths. Contributions should follow [CONTRIBUTING.md](CONTRIBUTING.md).
