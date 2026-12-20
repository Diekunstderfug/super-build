# Configure Multica

This guide configures Super Build by hand, without the installer. For the installer, see [Set up and test a fresh workspace](../../docs/guides/new-workspace-pilot.md) or, for an existing workspace, [Install or refresh Multica configuration](../../docs/guides/multica-installation.md).

Configure only the roles and methods your work needs. Send single-owner work straight to a specialist and cross-specialty work to a squad. Ten profiles do not mean ten runs per task. The baseline is Multica CLI 0.13.0+; see the [0.17 dispatch review](../../docs/research/multica-0.17-dispatch.md) for version-specific behavior.

## Prepare and configure agents

```bash
python3 -B scripts/prepare.py
multica version
multica auth status
multica workspace list --output json
multica runtime list --output json
multica agent list --output json
multica squad list --output json
multica skill list --output json
```

Authenticate with `multica login` if needed and select the workspace with `multica workspace switch <workspace-id>`. Inspect existing objects before creating duplicates. Keep account output and credentials private.

For each role, open **Agents → New agent**, choose an online runtime and paste `build/multica/agents/<role>.md` into **Instructions** (`lead.md`, `scout.md`, `paper-reviewer.md`, `analyst.md`, `product-manager.md`, `systems-engineer.md`, `software-engineer.md`, `test-code-review-engineer.md`, `verifier.md`, `advisor.md`). The CLI accepts only inline `--instructions`, so pasting avoids shell-quoting mistakes. Description is display text; behavior belongs in Instructions. The same agent can answer direct requests and serve several squads.

Then set, in the UI or with `multica agent create`/`agent update` ([reference](https://multica.ai/docs/agents-create)):

- a supported `--model` and optional `--thinking-level` (for example Claude `low|medium|high|xhigh|max`);
- `--max-concurrent-tasks` (`1`–`50`, default 6), and a shared host cap with `multica runtime concurrency <runtime-id> <limit|none> --output json`;
- access: agents are owner-private by default, so in a shared team workspace pass `--permission-mode public_to --public-to-workspace`.

## Add methods selectively

Import each complete `skills/<name>/` folder through **Skills → New skill → Import from local**, or create it with the CLI. Attach `multica-collab`, `team-memory` and `check-host-resources` to every agent, then the methods bound to that role in the [catalog](../../scripts/catalog.py#L3-L16). Agents choose methods by description.

A synced skill is a workspace snapshot; repository edits do not update it. With the CLI, create each skill from its own `SKILL.md` frontmatter description, then upsert every supporting file, chaining the revision each call returns. `skill create --content-file` alone omits the supporting files. `team-memory` has only `SKILL.md`. For `multica-collab`, upsert each file under `references/` and `scripts/`.

```bash
multica skill create --name check-host-resources \
  --description "<description-from-SKILL.md-frontmatter>" \
  --content-file skills/check-host-resources/SKILL.md --output json
multica skill files upsert <skill-id> --base-revision <rev> \
  --path scripts/snapshot.py \
  --content-file skills/check-host-resources/scripts/snapshot.py --output json

multica agent skills add <agent-id> --skill-ids <skill-id> --output json
```

`agent skills add` keeps existing bindings; `agent skills set` replaces them. To refresh a skill, read it, then update only what changed:

```bash
multica skill get <skill-id> --with-content --output json
multica skill update <skill-id> --base-revision <rev> \
  --description "<description-from-SKILL.md-frontmatter>" \
  --content-file skills/multica-collab/SKILL.md --output json
multica skill files upsert <skill-id> --base-revision <next-rev> \
  --path references/cli-primitives.md \
  --content-file skills/multica-collab/references/cli-primitives.md --output json
multica skill files delete <skill-id> <obsolete-file-id> --base-revision <next-rev>
```

`--base-revision` makes each write stop on a conflicting remote edit. `skill files delete` prints plain text and has no `--output` flag. Package limits are in the [skill design guide](../../docs/skill-design.md); see also [Multica skills](https://multica.ai/docs/skills).

## Equip the Paper Reviewer

Attach `review-paper` and give the worker's actual runtime text extraction, page rendering and a model or viewer that can inspect rendered pages; scans may need OCR. Importing a skill installs no Poppler, OCR, libraries or visual capability. Choose tools and check the worker with [PDF capabilities](../../docs/guides/pdf-capabilities.md).

## Add coordination when needed

```bash
multica squad create --name "Engineering Practice" --leader <lead-agent-id> --output json
multica squad update <squad-id> --handoff-mode direct --instructions "$(cat build/multica/squads/research-engineering.md)" --output json
multica squad member add <squad-id> --member-id <specialist-agent-id> \
  --type agent --role "Owns data exploration and evidence analysis" --output json
multica squad get <squad-id> --output json
multica squad briefs <squad-id> --output json
```

Choose the [preset and roster](../../README.md#squad-rosters) and add each specialist by its existing agent ID. Use the complete generated `build/multica/squads/<profile>.md`, not the source preset, because shared coordination lives in a separate source file. Keep `--handoff-mode direct` on every `squad update`, at creation and on refresh, and read back `handoff_mode=direct` and the intended `leader_id`.

**Squad Member Briefs.** Multica appends squad instructions only on squad-assigned issues. Children assigned to one agent (`--to-id`) and direct specialist runs get none. Keep specialists squad-agnostic and have Lead send each assignment the context it needs: relevant terms, criteria, inputs, stop conditions and one return route. Multica also supplies the leader protocol: delegate, record `multica squad activity <issue-id> action|no_action|failed --reason "..."`, stop after dispatch and leave the parent `in_progress` until delivery reaches `in_review`. Do not add a second scheduler. See [squads](https://multica.ai/docs/squads).

**Project context.** Fill in the [project template](../../templates/project.md) in a private project description or a runtime-accessible file linked from each issue: real agent, Lead and squad UUIDs, exact mention links, accessible paths and one return thread. Never guess IDs or commit workspace configuration here. Direct specialists answer the requester and may suggest a handoff without launching a squad. For coordinated work, assign or mention the squad so Lead receives its policy and roster; calling Lead directly suits framing and planning.

**Team memory.** To share [team memory](../../skills/multica-collab/references/team-memory.md) across projects, pick one workspace document approved for that. Put its ID and Lead's editing scope in **Workspace Context**, and keep the live ID out of this repository. The team reserves updates for Lead, but other workspace members can still read and edit the document, even when a private project links to it.

**Collaboration skill.** All roles share [multica-collab](../../skills/multica-collab/SKILL.md); a standalone import needs all its files. The built-in `multica-platform` skill covers current platform commands. Operators configure the project; task agents work within it. Before assigning a specialist, check the issue's current workflow step: a native status handoff plus an explicit mention can assign the work twice. Optional features and project resources are in [Optional Multica features](../../docs/guides/new-workspace-pilot.md#optional-multica-features).

## Run a bounded pilot

1. Read back each agent, its skill bindings and the squad roster (`agent get`, `agent skills list`, `squad get`, `squad member list`, all with `--output json`).
2. State the objective, inputs, authority, resource envelope and checkpoint. For gated work, use a confirmed parked status, or leave the ticket unassigned with no workflow handoff. Verify the saved owner, status and active runs. On 0.17, `--no-start` suppresses only the current write.
3. Once authorized, check `multica issue runs <issue-id> --active --output json`. If nothing equivalent is running, promote the parked assignee to an auto-start step or assign the unassigned ticket once. Inspect `run_outcome`, owner and runs before trying another route. See [assignment behavior](https://multica.ai/docs/assigning-issues).
4. After Lead dispatches the first step, a member can [hand off](../../skills/multica-collab/references/coordination.md#return-work) to one teammate in the same result comment. Decisions, exceptions and completion return to Lead without mentions.
5. Read back runs and results against the [acceptance scenarios](../../docs/workflow/pilot-acceptance.md). A successful run status is not acceptance. Pilot at least one open inquiry and one consequential engineering change, so brevity is not mistaken for quality.
