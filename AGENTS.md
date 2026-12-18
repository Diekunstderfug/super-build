# Working on Super Build

Keep routine coordination inside the team. Between agreed checkpoints and delivery, involve the user when only they can make a decision or unblock the work.

Before changing roles, squads, skills or coordination tools, read the [project goal](docs/design.md#project-goal) and [ADR-4](docs/adr/0004-low-interruption.md). Check what the user would actually have to read, decide or relay, including automatic notifications.

For upstream behavior, the stack or skill selection, start with the [upstream reference](docs/upstream-reference.md). Reuse its pinned evidence. Recheck the relevant source when asked for current information, when versions change or when observations conflict.

For planning, follow the [development priorities](docs/design.md#development-priorities). For Multica routing, waits and inbox behavior, see the [0.17 dispatch review](docs/multica-0.17-dispatch.md).

**Every authorized squad push must set `--handoff-mode direct`** ([ADR-5](docs/adr/0005-direct-handoff.md)). Use the installer or pass that flag to `squad update` after creation and on refresh. Verify `handoff_mode=direct` on every selected squad. Keep Lead as the first dispatcher and final decision owner for the team. Preserve independent review and the user's decision rights.

Use the [human attention scenarios](docs/pilot-acceptance.md#human-attention) when a change affects handoffs. Preserve direct specialist work, open inquiry, independent verification and explicit human decisions. Follow [CONTRIBUTING.md](CONTRIBUTING.md) for scenario review, code tests and bundle checks.
