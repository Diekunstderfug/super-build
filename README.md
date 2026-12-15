# Multica Engineer Practices

A starter kit for engineering, research and analysis in Multica. Assign a fix to one engineer, add an independent reviewer or coordinate specialists across teams. The kit includes **9 agent roles, 12 method skills and 5 squad presets**. Multica runs the agents on your chosen runtime.

[Install](#install-and-test-a-fresh-workspace) · [Upgrade](#upgrade-an-existing-installation) · [Try a task](#try-a-task) · [Review decisions](#review-decisions) · [Squad rosters](#squad-rosters) · [Download v1.1.0](https://github.com/gcgloven/multiagent-engineer-practices/releases/tag/v1.1.0) · [What changed](docs/releases/v1.1.0.md)

## Quick overview

**Start with the smallest team that can meet the acceptance criteria.** You can begin in any mode. The arrows show when to bring in more people.

```mermaid
flowchart LR
    S["Solo<br/>Software Engineer"] -->|Independent check needed| P["Pair<br/>Engineer + reviewer"]
    P -->|Coordination needed| Q["Squad<br/>Lead + specialists"]
```

| Mode | When to use it | Assign the issue to | Who owns the result |
| --- | --- | --- | --- |
| **Solo** | Routine features, debugging, local refactors and small fixes | Software Engineer | The engineer implements, tests, reviews the diff and finishes. |
| **Pair** | Substantive changes, integrations, correctness-sensitive behavior or requested review | Software Engineer | The engineer owns the issue. An independent Test & Code Review Engineer gives the verdict. |
| **Squad** | Architecture, research dependencies or parallel work that needs coordination | A [squad preset](#squad-rosters) | Lead selects specialists, resolves dependencies and combines their results. |

When you change modes, carry forward the patch, accepted evidence, finding IDs and remaining budget. Step back down when the dependency clears. Changing modes grants no new authority.

## Try a task

Paste one of these examples into a Multica issue. On a shared server, choose the [prefixed assignee](#shared-servers) from your workspace.

### Solo

Assign **Software Engineer**.

> Correct the typo in the empty preview label. Keep nonempty labels unchanged. Check both cases and report the diff and test results.

### Pair

Assign **Software Engineer** and give the engineer the exact reviewer ID or a configured review route.

> Fix the size filter so it keeps values equal to the limit, including zero. Preserve input order and duplicates. Add boundary tests and request independent review on this issue. Allow one batch of repairs and a final check within 15 minutes.

### Squad

Assign **Engineering Design Squad**.

> The API and import worker interpret file size limits differently. Have the owners agree on one rule, identify compatibility risks and propose a rollout with acceptance tests. Return the design for approval before implementation.

### Who gets triggered?

A ready Solo or Pair issue starts the engineer. In Pair, the engineer sends the candidate once through the [configured handoff or an authorized reviewer mention](integrations/multica/README.md#solo-and-pair). A name in plain text cannot dispatch a reviewer.

A ready Squad issue starts Lead. In the [leader-managed workflow](docs/leader-loop.md), Lead mentions a specialist and ends the run. The result comment wakes Lead for the next decision. Backlog keeps work parked. Check your [Multica collaboration settings](https://multica.ai/docs/squads).

## Review decisions

**Zero findings is a valid PASS.** The reviewer checks the agreed behavior on the exact candidate and returns one verdict.

| Verdict | What happens next |
| --- | --- |
| **PASS** | The evidence covers the required behavior. Finish the review. Optional polish and hypothetical future requirements stay out of the repair cycle. |
| **FAIL** | Show the violated requirement, evidence, impact and a check that would demonstrate the fix. Group reports of the same defect under one finding ID. |
| **BLOCKED** | Name the missing evidence, access or prerequisite, who can provide it and when the check can resume. A blocked check consumes no repair attempt. |

For a small task with repair authority, allow **one consolidated repair batch** by default. The included final review covers the fixes, affected regressions and unfinished checks. Reuse accepted evidence unless new facts invalidate it. If a failure remains, report it and obtain any required extension before another batch.

In the [worked example](docs/software-review-handoff.md#worked-handoff), two patches fix the same boundary bug. One passes. The other sorts the results. The reviewer closes the original finding on both and flags the new order regression on the second.

## Install and test a fresh workspace

Already installed? Go to [Upgrade](#upgrade-an-existing-installation).

On the Linux host that runs the agents, sign in as the runtime account and open the extracted [release](https://github.com/gcgloven/multiagent-engineer-practices/releases/tag/v1.1.0) or repository root. Use Git, Python 3.12+ with virtual environment support and an authenticated Multica CLI 0.7.1+.

### Find the workspace and runtime

```bash
multica auth status
multica workspace list --full-id
```

Replace `WORKSPACE_UUID` with the chosen workspace ID. Use the same CLI profile throughout if you have a named connection.

```bash
multica --workspace-id WORKSPACE_UUID runtime list --output json
cp -i setup.example.toml setup.local.toml
```

In `setup.local.toml`, fill in `workspace_id` and `runtime_id` under `[multica]`. Under `[host]`, put the same runtime ID in `local_runtime_ids` only if it runs on this host. See the [setup guide](docs/new-workspace-pilot.md) for remote hosts and profiles.

### Shared servers

Before planning, edit these two settings under the existing `[multica]` section. Choose your team's prefix or use `prefix = ""` for the original names.

```toml
prefix = "team-a"
update_existing = false
```

| With `team-a` | Example |
| --- | --- |
| Agent | `team-a-Software Engineer` |
| Squad | `team-a-Software Delivery Squad` |
| Skill | `team-a-ub-review` |

Reserve one unique prefix per team. Skill names are lowercase, so `Team-A` and `team-a` share skill names. Reuse the same spelling for every operation. The installer, bundle generator and pilot tools accept `--prefix team-a`. The legacy `--name-prefix` option sets only a custom squad name.

### Preview and install

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
```

Check the workspace, runtime and planned names. Once they match, install the host tools and workspace configuration, then verify them.

```bash
python3 -B scripts/setup.py --config setup.local.toml --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

Doctor checks the host and reads back the configuration. To test actual dispatch, start with [pilot P10](docs/new-workspace-pilot.md#pilot-solo-pair-and-squad) on disposable inputs. Use your prefix on every pilot command.

## Upgrade an existing installation

Use the updated source with your **existing** `setup.local.toml`. Keep the workspace, runtime and selected squads. Run as the owner of the installed skills. Edit these settings under `[multica]` for a deliberate refresh.

```toml
prefix = "team-a"
update_existing = true
```

Replace `team-a` with the installed prefix. **Keep `prefix = ""` for an unprefixed installation.** A different prefix selects a separate installation and leaves existing names in place.

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
```

Check the target IDs, Lead, skill bindings and squad membership before applying. Refresh can replace extra skill bindings and agent memberships. If only your agents and squads were prefixed, the update creates missing prefixed skills and binds their IDs. It never falls back to a global skill.

```bash
python3 -B scripts/setup.py --config setup.local.toml --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

See the [upgrade guide](docs/multica-installation.md#shared-server-prefixes) for custom squad names and skill ownership. For manual setup, use the [Multica integration guide](integrations/multica/README.md).

## What makes Lead select a role?

[Lead](agents/lead.md) selects from the squad's roster based on the question and the evidence needed. You can also assign any specialist directly.

| Specialist | Bring them in to |
| --- | --- |
| [Scout](agents/scout.md) | Map unfamiliar topics, sources and competing approaches. |
| [Paper Reviewer](agents/paper-reviewer.md) | Assess a paper's methods, claims and limits. |
| [Analyst](agents/analyst.md) | Interpret data and reproduce measurements. |
| [Product Manager](agents/product-manager.md) | Clarify scope, user needs and success criteria. |
| [Systems Engineer](agents/systems-engineer.md) | Decide architecture, interfaces and state ownership. |
| [Software Engineer](agents/software-engineer.md) | Implement, debug, test and self-review a change. |
| [Test & Code Review Engineer](agents/test-code-review-engineer.md) | Check code and test quality independently and verify repairs. |
| [Verifier](agents/verifier.md) | Assess scientific, measurement or design evidence independently. |

## Squad rosters

Each preset includes Lead, who calls only the specialists needed for the task.

| Squad and setup key | Best for | Available specialists |
| --- | --- | --- |
| [Software Delivery Squad](squads/software-delivery.md) · `software-delivery` | Implementation and repairs | Software Engineer, Test & Code Review Engineer, Systems Engineer, Product Manager, Verifier |
| [Engineering Design Squad](squads/engineering-design.md) · `engineering-design` | Architecture and interface decisions | Systems Engineer, Product Manager, Verifier, Software Engineer, Test & Code Review Engineer |
| [Analytics Engineering Squad](squads/analytics-engineering.md) · `analytics-engineering` | Changes driven by measurements | Analyst, Software Engineer, Test & Code Review Engineer, Verifier, Systems Engineer |
| [Open Research Squad](squads/open-research.md) · `open-research` | Literature and research questions | Scout, Paper Reviewer, Analyst, Verifier |
| [Engineering Practice Squad](squads/research-engineering.md) · `research-engineering` | Work across disciplines | All eight specialists |

Open Research uses its own [inquiry policy](squads/research-common.md). The other presets share the [engineering policy](squads/common.md).

## Working depth and evidence

A research answer, a design proposal and a production change need different evidence. Follow the [workflow and human checkpoints](docs/workflow.md) for roadmap work or use a [compact brief](templates/quick-mvp.md) for a bounded prototype. The engineer owns Solo and Pair delivery. Lead integrates Squad results.

- **Methods** — [Skill design](docs/skill-design.md), [PDF capabilities](docs/pdf-capabilities.md) and [research-to-delivery handoffs](docs/research-design-delivery.md).
- **Examples** — [Research to experiment](examples/research-to-mvp.md), [analytics to engineering](examples/analytics-to-engineering.md) and [existing code to reliable delivery](examples/code-to-reliable-delivery.md).
- **Validation** — [Offline checks and limits](VALIDATION.md) and [live pilot acceptance](docs/pilot-acceptance.md).

## Sources and public release

[Multica Best Practices](https://github.com/it235/multica-best-practices) informs the separation of roles, skills and coordination. Lead uses the [supervisor and specialist pattern](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents) through Multica issues and callbacks. [HERO-Anti-OverDefense](https://github.com/wanshuiyin/HERO-Anti-OverDefense/blob/f15d9e074e59fe764fec6489c9aa1d6574831a75/RULES.md) informs the distinction between real defects and speculative work. See [design decisions](docs/design.md), the [adaptation crosswalk](docs/skill-design.md), [third-party notices](THIRD_PARTY_NOTICES.md) and [LICENSE](LICENSE).

Use the [publication checklist](docs/publication.md) for the reviewed Git file set. Local configuration, runtime records, and historical project evidence stay in ignored paths. Contributions should follow [CONTRIBUTING.md](CONTRIBUTING.md).
