# Documentation

Start with the [README](../README.md) for what Super Build does and how to install it. This index lists everything under `docs/` by the question it answers. Documents marked 中文 are written in Chinese.

## Guides

One operator task per page.

| Document | Use it to |
| --- | --- |
| [Set up and test a fresh workspace](guides/new-workspace-pilot.md) | Prepare an execution host, install into a new Multica workspace and run the generic pilot. |
| [Install or refresh Multica configuration](guides/multica-installation.md) | Refresh or migrate an existing install with the lower-level installer. |
| [Orca Bots for several local projects](guides/orca-bots.md) (中文) | Plan a Bot Group that runs the same roles and squads in Orca. Setup steps are in the [Orca integration](../integrations/orca/README.md). |
| [Paper review and PDF capabilities](guides/pdf-capabilities.md) | Equip Paper Reviewer with PDF tools and check their license limits. |
| [Publishing this repository](guides/publication.md) | Review the public file set and export a source archive. |

## How the team works

Standing rules that roles, squads and reviewers follow. Change these together with the prompts they describe.

| Document | Covers |
| --- | --- |
| [Working rules and decision gates](workflow/rules.md) | Route selection, human checkpoints, engineering phase gates and where durable documents live. |
| [Roles and squads (version 2)](workflow/roles-and-squads.md) | What each of the ten roles owns, the six squad routes and the skill bindings. |
| [Leader loop](workflow/leader-loop.md) | How Lead handles each return: dispatch, triage, bounded repair and stopping. |
| [Research, design and delivery](workflow/research-design-delivery.md) | Entry points and versioned handoffs between research, design and delivery squads. |
| [Software review and human handoff](workflow/software-review-handoff.md) | The review record, repair limits and what reaches the user at a PR checkpoint. |
| [Optional IDs](workflow/terminology.md) | Prefixes such as `FR-`, `AC-` and `FINDING-` for traceable engineering handoffs. |
| [Pilot acceptance scenarios](workflow/pilot-acceptance.md) | Contrasting cases for delivery quality, human attention and direct handoffs. Use them before changing prompts or handoffs. |

## Design records

| Document | Covers |
| --- | --- |
| [Design decisions and sources](design.md) | Project goal, development priorities, scope, configuration layers and attribution. |
| [Decision records](adr/) (中文) | ADR-1 to ADR-5, indexed in [design.md](design.md#decision-records). |
| [How the skills are designed](skill-design.md) | Skill package structure, validation rules and the upstream adaptation crosswalk. |

## Research notes

Dated studies of upstream projects, the Multica platform and community practice. Each states when its sources were checked. Recheck the source when versions change or observations conflict. A note's recommendations apply only after they are adopted into the rules, prompts or skills above.

| Document | Question | Checked | Status |
| --- | --- | --- | --- |
| [Multica 0.17 dispatch review](research/multica-0.17-dispatch.md) (中文) | Does dispatch, handoff and inbox behavior hold on Multica 0.17? | 2026-12-19 | Partly adopted; tracks P0 |
| [Upstream stack and skill guide](research/upstream-reference.md) (中文) | What did the original project decide, and which skill suite fits a task? | 2026-12-19 | Reference |
| [Community prompt review](research/multica-prompt-review.md) (中文) | Which judgments from public Multica prompts are worth borrowing? | 2026-12-19 | Partly adopted in software review and `frame-problem` |
| [Tuning existing Multica workflows](research/multica-workflow-pilot.md) (中文) | How to reduce drift without adding stages to an existing board | 2026-12-19 | Recommendations |
| [Lead planning patterns](research/leader-planning-patterns.md) (中文) | What three upstream prompts teach about how Lead forms a plan | 2026-12-02 | Adopted into `plan-work` |
| [Research workflow simplification](research/research-workflow-simplification.md) (中文) | Which coordination steps change a research decision? | 2026-12-02 | Adopted into Lead and squad prompts |
| [OMP Advisor and RSI](research/omp-advisor.md) | How OMP's advisor works and what the Advisor role borrows | 2026-12-13 | Adopted into Advisor |

## Where new documents go

- A procedure an operator follows goes in `guides/`.
- A rule the team must follow goes in `workflow/`, and the prompt or skill that enforces it changes in the same edit.
- A decision with lasting tradeoffs becomes an ADR in `adr/` and a row in [design.md](design.md#decision-records).
- A dated investigation goes in `research/` with its check date and status, and gets a row above.
- Run records, audits and project evidence stay in the ignored `obsolete/` folder (see [CONTRIBUTING.md](../CONTRIBUTING.md)).
