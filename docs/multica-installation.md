# Install or refresh Multica configuration

For the complete host/toolkit installation and fresh-workspace test suite, follow [Set up and test a fresh workspace](new-workspace-pilot.md). The [version 2 workflow](workflow-and-roles-v2.md) defines the nine roles and five squad routes.

The lower-level installer configures nine reusable agents, twelve complete method archives, and one or all squad presets using an authenticated Multica CLI 0.7.1 or newer. It does not install host backends or start issues. Use the unified `scripts/setup.py` when preparing a new execution host. The `extract-paper-pdf` skill supplies Docling usage instructions; Docling itself is an optional execution dependency outside the current pinned research pack.

```bash
multica workspace list --full-id
multica --workspace-id WORKSPACE_UUID runtime list --output json
python3 -B scripts/install_multica.py --workspace-id WORKSPACE_UUID \
  --runtime-id RUNTIME_UUID --squad-profile all
```

Add `--apply` after checking the target and preview. A member UUID is not a runtime UUID. Add `--profile NAME` for a named CLI connection; the installer does not change the default workspace.

Select `research-engineering`, `open-research`, `analytics-engineering`, `software-delivery`, or `engineering-design` for one preset. Use `--squad-name NAME` for one customized squad; it cannot be combined with `all`. Every preset uses the shared nine-role pool from [the registry](../scripts/catalog.py). Membership means availability, not mandatory dispatch.

Use the preset key in `squad_profiles` or `--squad-profile`. Select the full display name when assigning a Multica issue. The installation prefix applies to **every selected squad**.

| Preset key | Default display name | Display name with `--prefix team-a` |
| --- | --- | --- |
| `research-engineering` | Engineering Practice Squad | `team-a-Engineering Practice Squad` |
| `open-research` | Open Research Squad | `team-a-Open Research Squad` |
| `analytics-engineering` | Analytics Engineering Squad | `team-a-Analytics Engineering Squad` |
| `software-delivery` | Software Delivery Squad | `team-a-Software Delivery Squad` |
| `engineering-design` | Engineering Design Squad | `team-a-Engineering Design Squad` |

## Shared server prefixes

Use `prefix` for agents. Squads inherit it by default. Set `squad_prefix` to control squad names independently. Either setting accepts letters, digits and single hyphens, with an optional final hyphen. All installations in the workspace use the same skill names and archives.

```toml
[multica]
prefix = "team-a"
squad_prefix = "Platform"
# Keep your workspace_id, runtime_id and selected squad_profiles here.
```

| Target | With `prefix = "team-a"` and `squad_prefix = "Platform"` |
| --- | --- |
| Agent | `team-a-Software Engineer` |
| Squad | `Platform-Software Delivery Squad`, led by `team-a-Lead` |
| Shared skill and archive | `ub-review` and `ub-review.zip` |
| Generated bundle | `build/multica/prefixes/team-a.Platform/` |

Keep both settings consistent for plan, apply and doctor. Each CLI flag overrides the corresponding configuration value for one invocation. Supply `squad_prefix = ""` or `--squad-prefix ""` to select unprefixed squads with prefixed agents. For workspace configuration alone, preview this example and repeat with `--apply` after checking names and IDs.

```bash
python3 -B scripts/install_multica.py --workspace-id WORKSPACE_UUID \
  --runtime-id RUNTIME_UUID --prefix team-a --squad-prefix Platform \
  --squad-profile all --update-existing
```

Run `python3 -B scripts/prepare.py --prefix team-a --squad-prefix Platform` for manual import. Use both flags for pilot fixtures, seed and launch. `--squad-name` and pilot `--squad-map` take base names. For example, `--squad-name Delivery` with these flags selects `Platform-Delivery`. Different prefixes produce a directory with both values separated by a dot. An empty component is shown as `_`. Matching prefixes use one component as before.

**Upgrading an existing server.** Copy the prefixes from the installed agent and squad names. Leave both settings absent for original unprefixed names. Update mode imports missing shared skills and replaces the selected agents' old bindings with the verified shared skill IDs. It keeps previous prefixed copies so existing consumers can continue to use them. To change a squad prefix while preserving its ID, verify its ID and leader and [rename that squad explicitly](#existing-squad-names) before running the upgrade.

For prefixed or custom squad updates the existing leader must match the selected Lead ID. A mismatched owner can indicate another installation with the same display name. The pilot checks the leader against the agent prefix before assigning or launching a squad. The example above uses `team-a.Platform.v1` for `--batch v1`. The original shared-prefix configuration keeps `team-a.v1`.

**CLI compatibility.** The lower-level installer keeps `--name-prefix` as the legacy alias of `--squad-name`. Use `--squad-prefix` to set a separate squad prefix.

### Update a shared skill

Setup reuses a shared skill when its content and resource files match. A different version or a custom skill with the same name stops the update before workspace writes unless you pass `--overwrite-skills`. With that flag, setup updates the existing skill by ID and reconciles its resource files. Its ID and existing agent bindings are preserved. Run the update as the skill creator or a workspace owner or admin with skill management access. [Multica skill permissions](https://multica.ai/docs/skills)

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan --overwrite-skills
python3 -B scripts/setup.py --config setup.local.toml --apply --overwrite-skills
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

For an upgrade, keep `update_existing = true` in the configuration. Preview shows the shared skill IDs selected for update. Every agent bound to those IDs can receive the updated content, including agents from other squads. Resource edits and the main content update are separate server operations. If interrupted, review the named skill and rerun the plan to see what remains.

To continue when Multica denies permission to edit an existing shared skill, add `--skip-uneditable-skills` to both the plan and apply commands. Setup keeps that skill's current content and ID and lists it in the output and local setup journal. Agents can be bound to this older workspace version. The skip applies only when the denied update left the skill unchanged. Missing skills, other errors and partially updated packages still stop the install. A standalone `--doctor` checks for exact package contents and will flag any remaining differences.

## Existing squad names

For older custom names use the existing exact base name or deliberately rename the matching squad after verifying its ID and owner. Include the intended prefix in any manual rename. This example applies to an unprefixed installation.

```bash
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID squad update SQUAD_UUID \
  --name "Software Delivery Squad" --output json
```

Use the correct UUID and name for each preset, then inspect the list again. For intentionally customized names, retain the custom name through `--squad-name` and supply the corresponding `--squad-map` to the test-ticket utility.

For a deliberate refresh, include `--update-existing` in both preview and apply. Unchanged content is reused; changed managed instructions, descriptions, runtimes, skill bindings and selected squad rosters are reconciled. Agent model/access settings and human members are preserved. Additional agent skill bindings and out-of-roster agent memberships are replaced. This can affect other squads sharing those agents. The generic legacy Engineer is not a managed target and is neither renamed nor deleted.

Use `--reuse-existing` when adding a new squad from exactly compatible existing agents. Existing shared skills are reused whenever their contents match. Agent reuse also preserves additional bindings. Missing objects are created. Incompatible agents or an existing target squad stop reuse. Use update mode to migrate legacy agents. The lower-level installer supports combining `--update-existing` with `--overwrite-skills` for an intentional refresh of both.

The all-profile operation preflights every selected squad before its first workspace write. Installation is not atomic: interrupted writes can leave objects present without a returned ID. Inspect all planned names before retrying; the script does not blindly retry creation or automatically roll back.

```bash
multica --workspace-id WORKSPACE_UUID agent list --output json
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID skill list --output json
multica --workspace-id WORKSPACE_UUID skill get SKILL_UUID --with-content --output json
multica --workspace-id WORKSPACE_UUID agent skills list AGENT_UUID --output json
multica --workspace-id WORKSPACE_UUID squad member list SQUAD_UUID --output json
```

Generated agent files combine the shared working contract and the role. Lead and both software roles also receive the same short review handoff. Engineering squad files combine shared engineering coordination and the preset; Open Research combines its research-specific coordination policy with the preset. Skill archives retain complete linked resources. The generator manifest is a local inventory, not a Multica import schema. Tool executables remain in the host environment rather than inside Markdown-only skill archives.

Verify the active collaboration mode and [handoff route](../integrations/multica/README.md#solo-and-pair). Read-back establishes configuration. Use the [behavioral pilots](new-workspace-pilot.md) to assess routing, tool access, independent review, human checkpoints and budgets.
