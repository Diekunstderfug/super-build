# Working on Super Build

Super Build is a kit of agent prompts (roles, squads, skills) and Python setup tools for Multica, with an Orca integration.

Keep routine coordination inside the team. Between agreed checkpoints and delivery, involve the user when only they can make a decision or unblock the work.

## Commands

- `python3 -B scripts/prepare.py` rebuilds `build/multica/` after any edit to `agents/`, `squads/` or `skills/`. Read the generated prompts for the roles you changed.
- `python3 -B -m unittest discover -s scripts -p 'test_*.py'` runs the script suite (about 90 s). CI also runs the two example suites in [VALIDATION.md](VALIDATION.md).
- Against a Multica workspace, `--plan` and `--doctor` only read. `--apply`, `squad update` and other `multica` create, update or delete commands write to a live workspace: run them only when the user has authorized that change for this task.

## Changing prompts and handoffs

Before changing roles, squads, skills or coordination tools, read the [project goal](docs/design.md#project-goal) and [ADR-4](docs/adr/0004-low-interruption.md). Check what the user would actually have to read, decide or relay, including automatic notifications. Use the [human attention scenarios](docs/workflow/pilot-acceptance.md#human-attention) when a change affects handoffs.

**Preserve the quality of the delivered answer when editing prompts.** Shorten instructions only where they serve the same purpose for the same reader under the same conditions. Check that every affected role still receives the guidance in both direct and squad use. Keep examples, exceptions and reasoning that change a decision or help a reader inspect the evidence. Compare [contrasting delivery scenarios](docs/workflow/pilot-acceptance.md#delivery-quality) before removing such guidance. Brevity for internal handoffs never limits the depth requested by the user.

Preserve direct specialist work, open inquiry, independent verification and explicit human decisions. Follow [CONTRIBUTING.md](CONTRIBUTING.md) for scenario review, code tests and bundle checks, and report whether a check was a model run, an offline replay or a review of the instructions.

## Multica

**Every authorized squad push must set `--handoff-mode direct`** ([ADR-5](docs/adr/0005-direct-handoff.md)). Use the installer or pass that flag to `squad update` after creation and on refresh. Verify `handoff_mode=direct` on every selected squad. Keep Lead as the first dispatcher and final decision owner for the team. Preserve independent review and the user's decision rights.

For upstream behavior, the stack or skill selection, start with the [upstream reference](docs/research/upstream-reference.md). Reuse its pinned evidence. Recheck the relevant source when asked for current information, when versions change or when observations conflict.

For planning, follow the [development priorities](docs/design.md#development-priorities). For Multica routing, waits and inbox behavior, see the [0.17 dispatch review](docs/research/multica-0.17-dispatch.md).

## Where things live

- `agents/`, `squads/` and `skills/` are the prompt sources. `scripts/prepare.py` composes each role with `agents/common.md` and each squad with `squads/common.md` or `squads/research-common.md` into the disposable `build/multica/`. Edit the sources. `agents/engineer.md` is a legacy migration reference and is not generated.
- `scripts/catalog.py` defines the roles, squads and skill bindings. Platform commands stay in one collaboration skill per platform: `skills/multica-collab/` for Multica and `integrations/orca/skills/orca-collab/` for Orca.
- `docs/` is indexed in [docs/README.md](docs/README.md), which also says where a new document goes.
- `obsolete/`, `.multica/` and `*.local.toml` are ignored and hold local evidence, setup records and workspace IDs. Keep workspace IDs, credentials, conversations and run logs there, out of tracked files. Keep `obsolete/` paths stable because local links point into it.
