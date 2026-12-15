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

| Preset | Default installed name |
| --- | --- |
| `research-engineering` | Engineering Practice Squad |
| `open-research` | Open Research Squad |
| `analytics-engineering` | Analytics Engineering Squad |
| `software-delivery` | Software Delivery Squad |
| `engineering-design` | Engineering Design Squad |

## Shared server prefixes

Choose one unique prefix per installation in a shared workspace. Use letters, digits and single hyphens. A final hyphen is optional. The longest generated skill name must fit 64 characters. Prefixes differing only by case share lowercase skill names, so reserve them as one team name. Use the same spelling for every operation.

```toml
[multica]
prefix = "team-a"
# Keep your workspace_id, runtime_id and selected squad_profiles here.
```

| Target | With `team-a` |
| --- | --- |
| Agent | `team-a-Software Engineer` |
| Squad | `team-a-Software Delivery Squad` |
| Skill and archive | `team-a-ub-review` and `team-a-ub-review.zip` |
| Generated bundle | `build/multica/prefixes/team-a/` |

Set `prefix` in the configuration used for plan, apply and doctor. A command-line `--prefix` overrides that value for one invocation. For workspace configuration alone, preview this example and repeat with `--apply` after checking names and IDs.

```bash
python3 -B scripts/install_multica.py --workspace-id WORKSPACE_UUID \
  --runtime-id RUNTIME_UUID --prefix team-a --squad-profile all --update-existing
```

Use `python3 -B scripts/prepare.py --prefix team-a` for manual import. Use the same `--prefix` for pilot fixtures, seed and launch. The pilot scopes batch names and resolves the direct assignee, reviewer and squad in that installation. `--squad-name` and pilot `--squad-map` take **base names**. For example, `--squad-name Delivery` produces `team-a-Delivery`. Local profile keys, runtime overrides and native CLI skill directories remain unchanged. Workspace permissions still control access.

**Upgrading an existing server.** Omit the prefix to retain original unprefixed names. If only your agents and squads already have a prefix, supply it during update. The installer creates missing prefixed skills, verifies their content and binds those IDs to your agents. Global skills and other teams' objects remain in place. There is no fallback by suffix. A different prefix selects different targets and does not rename or transfer live work. Review the preview for unintended new objects.

For prefixed or custom squad updates the existing leader must match the selected Lead ID. A mismatched owner can indicate another installation with the same display name. Inspect the squad, profile and prefix before retrying. The pilot checks the prefixed leader too. For example, `--prefix team-a --batch v1` uses `team-a.v1` as the directory and ticket identity, distinct from the unprefixed batch `team-a-v1`.

**CLI compatibility.** The lower-level installer keeps `--name-prefix` as the legacy alias of `--squad-name`. It only sets the squad's base name. Use `--prefix` to scope all three object types. Multica restricts [overwrites through skill import](https://multica.ai/docs/skills) to the skill creator. Run upgrades under the account that owns the prefixed skills.

## Existing squad names

For older custom names use the existing exact base name or deliberately rename the matching squad after verifying its ID and owner. Include the intended prefix in any manual rename. This example applies to an unprefixed installation.

```bash
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID squad update SQUAD_UUID \
  --name "Software Delivery Squad" --output json
```

Use the correct UUID and name for each preset, then inspect the list again. For intentionally customized names, retain the custom name through `--squad-name` and supply the corresponding `--squad-map` to the test-ticket utility.

For a deliberate refresh, include `--update-existing` in both preview and apply. Unchanged content is reused; changed managed instructions, descriptions, runtimes, skill bindings and selected squad rosters are reconciled. Agent model/access settings and human members are preserved. Additional agent skill bindings and out-of-roster agent memberships are replaced. This can affect other squads sharing those agents. The generic legacy Engineer is not a managed target and is neither renamed nor deleted.

Use `--reuse-existing` when adding a new squad from exactly compatible existing profiles without changing them. Additional agent skill bindings are preserved in reuse mode. Missing objects are created; incompatible objects or an existing target squad stop reuse. Do not use reuse as a migration of old profiles. Skill overwrite requires workspace ownership/permissions; `--overwrite-skills` is the explicit skill-only conflict option and cannot be combined with reuse.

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
