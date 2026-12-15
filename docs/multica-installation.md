# Install or refresh Multica configuration

For the complete host/toolkit installation and fresh-workspace test suite, follow [Set up and test a fresh workspace](new-workspace-pilot.md). The [version 2 workflow](workflow-and-roles-v2.md) defines the ten roles and six squad routes.

The lower-level installer configures ten reusable agents, sixteen UTF-8 skills from `skills/<name>/` and one or all squad presets. The [catalog](../scripts/catalog.py) defines 49 bindings across fourteen methods and two skills shared by every role, [multica-collab](../skills/multica-collab/SKILL.md) and [team-memory](../skills/team-memory/SKILL.md). The installer creates no shared memory document.

Use an authenticated Multica CLI 0.7.1 or newer (`0.13.0+` recommended for `--base-revision`-guarded skill sync, Squad Member Briefs, `--handoff-mode leader` pinning, `issue wakeup` subcommands, staged `--stage`/`--blocked-by` sub-issues, `multica doc` / `issue metadata`, `--public-to-workspace` agent sharing, and project resource/autopilot provisioning via `scripts/configure_project.py`). The installer does not provision host tools or start issues. Use the unified `scripts/setup.py` when preparing a new execution host, and use `python3 -B scripts/configure_project.py --config project.local.toml --plan|--apply|--doctor` (copied from `project.example.toml`) on `0.13.0+` to provision project `local_directory` (`execution_mode = "worktree"`) / `github_repo` resources and `rsi-loop` schedule/webhook `[[autopilots]]`. The `extract-paper-pdf` skill supplies Docling usage instructions. Install Docling separately if needed.

```bash
multica workspace list --full-id
multica --workspace-id WORKSPACE_UUID runtime list --output json
python3 -B scripts/install_multica.py --workspace-id WORKSPACE_UUID \
  --runtime-id RUNTIME_UUID --squad-profile all
```

Add `--apply` after checking the target and preview. A member UUID is not a runtime UUID. Add `--profile NAME` for a named CLI connection; the installer does not change the default workspace. `multica agent create` defaults to owner-private (`private`) access; in a shared team workspace, add `--public-to-workspace` (or set `public_to_workspace = true` under `[multica]` in `setup.local.toml`) so `install_multica.py` passes `--permission-mode public_to --public-to-workspace` on `agent create` and `agent update` and verifies workspace-shared invocation on read-back.

For heterogeneous runtimes across roles, pass repeatable `--runtime-map ROLE=RUNTIME_UUID` overrides (for example `--runtime-map software-engineer=CODEX_RUNTIME_UUID`). When refreshing an existing workspace that already routes different specialists to different runtimes, add `--preserve-existing-runtimes` alongside `--update-existing` or `--reuse-existing` so existing agents keep their current workspace `runtime_id` unless explicitly overridden via `--runtime-map`.

On Multica `0.13.0+`, optional model, reasoning, and concurrency controls are also available (when omitted, behavior stays compatible with `0.7.1+` and preserves existing values on refresh):
- `--model-map ROLE=MODEL` (repeatable; `[model_map]` in `setup.local.toml`): passes `--model <model>` on `agent create` and `agent update` for mapped roles and verifies `model` on read-back, `--reuse-existing`, and `setup.py --doctor`.
- `--thinking-map ROLE=LEVEL` (repeatable; `[thinking_map]` in `setup.local.toml`): passes `--thinking-level <level>` (lowercase runtime/model reasoning identifier, such as Claude `low|medium|high|xhigh|max` or Codex catalog values) and verifies `thinking_level` on read-back.
- `--max-concurrent-tasks N` (`1`–`50`; `max_concurrent_tasks` under `[multica]` in `setup.local.toml`): passes `--max-concurrent-tasks <N>` on `agent create` and `agent update` and verifies `max_concurrent_tasks` on read-back.
- `--runtime-concurrency RUNTIME_UUID=LIMIT` (`1`–`50` or `none`, repeatable; `[runtime_concurrency]` in `setup.local.toml`): runs `multica runtime concurrency <runtime-id> <limit|none> --output json` to cap or clear combined concurrent runs across all agents sharing that runtime, records prior runtime values in `setup.py` `.before.json` snapshots and `--plan` output, and verifies `max_concurrent_tasks` via `runtime list` read-back.

Select `research-engineering`, `open-research`, `analytics-engineering`, `software-delivery`, `engineering-design`, or `rsi-loop` for one preset. Use `--squad-name NAME` for one customized squad; it cannot be combined with `all`. Every preset uses the shared ten-role pool from [the registry](../scripts/catalog.py). Membership means availability, not mandatory dispatch.

| Preset | Default installed name |
| --- | --- |
| `research-engineering` | Engineering Practice Squad |
| `open-research` | Open Research Squad |
| `analytics-engineering` | Analytics Engineering Squad |
| `software-delivery` | Software Delivery Squad |
| `engineering-design` | Engineering Design Squad |
| `rsi-loop` | RSI Iteration Squad |

The installer matches squads by exact name. When upgrading an existing installation with older names, rename each existing squad to its matching default before running setup. This keeps its UUID and existing issue assignments:

```bash
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID squad update SQUAD_UUID \
  --name "Software Delivery Squad" --output json
```

Use the correct UUID and name for each preset, then inspect the list again. For intentionally customized names, retain the custom name through `--squad-name` and supply the corresponding `--squad-map` to the test-ticket utility.

For a deliberate refresh, include `--update-existing` in both preview and apply. Unchanged content is reused; changed managed instructions, descriptions, runtimes, skill files, skill bindings and selected squad rosters are reconciled. Missing skills are created directly from repository CWD-relative paths via `multica skill create --name <name> --description <desc> --content-file skills/<name>/SKILL.md` plus `multica skill files upsert <id> --path <relpath> --content-file skills/<name>/<relpath>` (chaining `--base-revision` when returned, without intermediate `.zip` archives or `--allow-external-file`). On `--update-existing` (or `--overwrite-skills`), `install_multica.py` and `setup.py` inspect `multica skill get <id> --with-content --output json` first: unchanged skills perform zero writes, whereas changed skills chain `--base-revision` across `multica skill update --base-revision` (when `SKILL.md` or `description` drifted), `multica skill files upsert --base-revision` (only for added or changed supporting files), and `multica skill files delete <id> <file-id> --base-revision` (plain-text exit `0`, for removed remote files)—failing closed on concurrent remote revision changes instead of blindly overwriting, and verifying exact content via `skill get --with-content` read-back. Squads are pinned to `--handoff-mode leader` via `squad update` on creation and refresh (and verified against `handoff_mode == "leader"` on `0.13.0+` read-back and `--reuse-existing`). For decisions reserved to Lead, require [plain worker replies](leader-loop.md) without peer mentions. Unmapped agent model, thinking-level, and concurrency settings, existing access settings (unless `--public-to-workspace` is explicitly passed), and human squad members are preserved. Additional agent skill bindings and out-of-roster agent memberships are replaced. This can affect other squads sharing those agents. The generic legacy Engineer is not a managed target and is neither renamed nor deleted.

Use `--reuse-existing` when adding a new squad from exactly compatible existing profiles without changing them. Additional agent skill bindings are preserved in reuse mode. Missing objects are created; incompatible objects or an existing target squad stop reuse. Do not use reuse as a migration of old profiles. Skill updates require workspace ownership/permissions; `--overwrite-skills` is the explicit skill-only refresh option (reconciling drifted skill files with `--base-revision` protection) and cannot be combined with reuse.

The all-profile operation runs a single shared-pool preflight and shared skill/agent pass across all selected squads before creating or updating the squads. Idempotent read-only CLI queries (`list` / `get`) perform bounded transient retries, while workspace writes never retry automatically. Installation is not atomic: interrupted writes can leave objects present without a returned ID. Inspect all planned names before retrying; the script does not blindly retry creation or automatically roll back.

```bash
multica --workspace-id WORKSPACE_UUID agent list --output json
multica --workspace-id WORKSPACE_UUID squad list --output json
multica --workspace-id WORKSPACE_UUID skill list --output json
multica --workspace-id WORKSPACE_UUID skill get SKILL_UUID --with-content --output json
multica --workspace-id WORKSPACE_UUID agent skills list AGENT_UUID --output json
multica --workspace-id WORKSPACE_UUID squad member list SQUAD_UUID --output json
multica --workspace-id WORKSPACE_UUID squad briefs SQUAD_UUID --output json
```

Generated plain-text agent files (`build/multica/agents/*.md`) combine the common specialist contract and the role. Engineering squad files (`build/multica/squads/*.md`, plus `build/multica/squad.md`) combine shared engineering coordination and the preset; Open Research combines its research-specific coordination policy with the preset. `scripts/prepare.py` validates UTF-8 skill sources directly in `skills/<name>/` (`SKILL.md` <= 1 MiB at root, `.md` in `references/` and `templates/`, `.py`/`.sh` in `scripts/`, and `.md`/`.json`/`.csv`/`.svg` in `assets/`, <= 512 files and <= 8 MiB total) and records their SHA-256 inventory in `build/multica/bundle.json` without generating intermediate `.zip` archives. `bundle.json` is a local verification inventory, not a Multica import schema. Host quality toolchains remain in the host environment while synced skills retain complete linked Markdown resources, vetted text assets, and stdlib helper scripts (such as `skills/multica-collab/scripts/multica_collab.py`).

On **squad-assigned issues**, Multica `0.13.0+` appends a Squad Member Brief (`multica squad briefs <squad-id>`) including squad instructions to any activated member, whereas **individually assigned child issues** (`--to-id <agent-id>`) and direct specialist runs do not receive squad instructions. Keeping specialists squad-agnostic and passing concise assignment context (relevant criteria, exact candidate/input references, human authority and one return route) therefore remains essential. Read-back proves configuration consistency; it does not prove runtime delivery, tool access, independent review, human gates or budget adherence. Run the [ten-case pilot](new-workspace-pilot.md) and inspect actual behavior before relying on the refreshed setup.
