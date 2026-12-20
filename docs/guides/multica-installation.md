# Install or refresh Multica configuration

Use this guide to refresh or migrate the agents, skills and squads in an existing workspace. For a new host and workspace, follow [Set up and test a fresh workspace](new-workspace-pilot.md). The [catalog](../../scripts/catalog.py) defines the roles, skill bindings and squads; the [version 2 workflow](../workflow/roles-and-squads.md) explains them.

## Multiple teams in one workspace

Leave both settings out to keep the original names. For a separate team, add these keys to the existing `[multica]` section of the setup TOML.

```toml
prefix = "Research"
squad_prefix = "Lab"
```

This selects `Research-Lead` and `Lab-Software Delivery Squad`. An omitted squad prefix inherits the agent prefix. An explicit empty string keeps unprefixed squad names. The CLI options `--prefix` and `--squad-prefix` override the corresponding settings. Use the same names for setup, refresh and pilots. Custom squad names are base names, without the prefix.

For project autopilots, specify the full installed agent or squad name in [project.example.toml](../../project.example.toml), including the prefix. Project configuration uses the assignment literally.

Preview before applying. Changing a prefix selects a different set of names. To keep an existing squad ID, perform the intended rename separately and check its leader before refreshing. A mismatched Lead stops the operation before workspace writes. Agents with the same prefix are shared across squad prefixes.

Skills are shared by name across teams. A new team can reuse matching skill content and IDs. Refreshing a skill affects every agent using it. Inspect the plan before using `--update-existing`.

## Refresh prompts and skills

Use `--content-only` for routine updates to an existing workspace. For example, after changing the review instructions, you can refresh the reviewer without changing its model or moving it to the default runtime.

Run from the Super Build root. This mode defaults to `setup.local.toml` there. Pass `--config PATH` to select another file. Only `[multica]` settings `workspace_id`, `profile`, `squad_profiles`, `prefix` and `squad_prefix` are used. Set the workspace ID explicitly. Omitting `squad_profiles` selects all six presets. A smaller selection narrows squad instructions only, since agents and skills are shared.

```bash
python3 -B scripts/setup.py --content-only --plan
python3 -B scripts/setup.py --content-only --apply
python3 -B scripts/setup.py --content-only --doctor
```

The default action is a preview. Apply rebuilds the bundle, snapshots changed installations in `.multica/setup`, writes only differences and verifies the result. A second apply with identical content makes no workspace writes. Doctor checks current content without provisioning the host or starting an agent.

- Agent updates replace the managed prompt and preserve each agent's existing setup-generated runtime line. A role without one receives no local paths. Use a full host-aware refresh to change toolkit paths.
- Skills use revision-checked updates to their descriptions, entry points and supporting files. Existing bindings are preserved even if the catalog has changed. Review the preview for binding differences.
- Selected squads keep their leader and members. Every squad update includes `--handoff-mode direct`. Read-back checks the selected squads, agent settings, bindings and runtime configuration against the preflight.
- No host packages or native skills are installed. Model, runtime, thinking, access and concurrency overrides in the TOML are ignored.

Missing managed objects, a different squad leader, ambiguous runtime instructions, or a required file deletion stop the refresh before writes. For those migrations, inspect the full configuration plan separately. If an update fails partway through, inspect the snapshot and rerun the content-only preview. There is no automatic rollback.

## Refresh with setup.py

If the workspace was installed with `scripts/setup.py`, rerun it with `--update-existing` (or `update_existing = true`). Add `--remote-only` from a machine that is not the execution host; see [Remote execution hosts](new-workspace-pilot.md#remote-execution-hosts).

```bash
python3 -B scripts/setup.py --config setup.local.toml --update-existing --plan
python3 -B scripts/setup.py --config setup.local.toml --update-existing --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

## Workspace objects only: install_multica.py

The lower-level installer configures only workspace objects. It installs no host tools, injects no tool paths, creates no shared memory document and starts no issues. It needs an authenticated CLI `0.13.0+`.

```bash
multica workspace list --full-id
multica --workspace-id WORKSPACE_UUID runtime list --output json
python3 -B scripts/install_multica.py --workspace-id WORKSPACE_UUID \
  --runtime-id RUNTIME_UUID --squad-profile all
```

The default is a preview. Add `--apply` after checking it, and `--update-existing` for a deliberate refresh, in both preview and apply. A member UUID is not a runtime UUID. `--profile NAME` selects a named connection without changing the default workspace. Run `--help` for the full flag list; the main choices are:

- **Sharing.** Agents are owner-private by default. In a shared team workspace, pass `--public-to-workspace`. Without it, existing access settings are kept.
- **Runtimes.** `--runtime-map ROLE=RUNTIME_UUID` overrides one role. If the workspace already routes specialists to different runtimes, add `--preserve-existing-runtimes` with `--update-existing`, or the refresh moves every unmapped agent to `--runtime-id`.
- **Models and capacity.** `--model-map`, `--thinking-map`, `--max-concurrent-tasks` and `--runtime-concurrency` mirror the maps in [setup.example.toml](../../setup.example.toml). Omitted values are preserved on refresh.
- **Squads.** `--squad-profile` takes one preset key or `all`. `--squad-name NAME` installs one preset under a custom name and cannot be combined with `all`. Membership makes a role available; it does not mean every role runs.

## Shared skill permissions

Updates upload new and changed resources before replacing the skill entry point, then remove obsolete resources. Permission failures stop an update by default. For a full workspace refresh, add `--skip-uneditable-skills` to `--update-existing` only if the team can keep using the existing versions. A denied update can be skipped only before a successful write to that skill and after a read-back confirms unchanged content. Partial writes and other failures still stop the operation.

Check the skipped names and IDs in the report. Setup records `configured-with-skipped-skills` in its journal. Retry those updates with the appropriate access. Content-only refresh, host-only setup and doctor checks remain strict.

## Rename squads before upgrading

The installer matches squads by exact name. If an older install used other names, rename each squad to its default name from the [catalog](../../scripts/catalog.py#L20-L50) before running setup. This keeps the squad's UUID and its issue assignments.

```bash
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID squad update SQUAD_UUID \
  --name "Software Delivery Squad" --handoff-mode direct --output json
multica --workspace-id WORKSPACE_UUID squad get SQUAD_UUID --output json
```

Repeat for each preset and list again. To keep a custom name, pass it through `--squad-name` and give the pilot seeder a matching `--squad-map`.

## What a refresh changes

- **Unchanged** objects are reused with zero writes.
- **Reconciled:** managed instructions, descriptions, runtimes, skill files, skill bindings and the selected squad rosters. Skill updates chain `--base-revision` and stop if someone else changed the skill remotely, then verify the content by read-back.
- **Pinned:** every selected squad is set to `--handoff-mode direct` and read back as `handoff_mode=direct` ([ADR-5](../adr/0005-direct-handoff.md)).
- **Preserved:** unmapped model, thinking and concurrency settings, existing access settings, and human squad members.
- **Replaced:** extra skill bindings on managed agents and agent members outside the roster. This can affect other squads that share those agents.
- **Untouched:** the legacy generic Engineer is neither renamed nor deleted.

Do not use update mode on active production work in place of an explicit migration plan.

## Recover an interrupted setup

Installation is not atomic. An interrupted write can leave an object present without a returned ID. Read-only queries retry briefly; writes never retry and nothing rolls back.

For `setup.py`, progress is recorded under `.multica/setup`. Changed managed configuration is snapshotted there before updates, and replaced native skill directories move to `.multica/setup/native-backups`. Inspect the journal and the workspace, set `update_existing=true` and rerun the plan. Identical objects become no-ops.

For either installer, check every planned name before retrying:

```bash
multica --workspace-id WORKSPACE_UUID agent list --output json
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID skill list --output json
multica --workspace-id WORKSPACE_UUID skill get SKILL_UUID --with-content --output json
multica --workspace-id WORKSPACE_UUID agent skills list AGENT_UUID --output json
multica --workspace-id WORKSPACE_UUID squad member list SQUAD_UUID --output json
multica --workspace-id WORKSPACE_UUID squad briefs SQUAD_UUID --output json
```

## After a refresh

Read-back proves the configuration matches. It does not prove runtime delivery, tool access, independent review, human gates or budget adherence. Squad instructions reach only squad-assigned issues, so individually assigned children still need their own context ([details](../../integrations/multica/README.md#add-coordination-when-needed)). Run the [pilot](new-workspace-pilot.md#prepare-a-pilot-batch) and inspect actual behavior before relying on the refreshed setup.
