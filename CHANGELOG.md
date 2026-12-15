# Changelog

## Unreleased

- `--overwrite-skills` updates an existing shared skill and its resources by ID. The skill creator or an authorized workspace owner or admin can apply the update. Agents already bound to that ID keep their assignments.
- `--skip-uneditable-skills` keeps the existing workspace version when Multica denies an update before the skill changes. Setup reports the skipped skill and continues with the remaining skills and squads.

## v1.2.1

### Changed

- **One skill library per workspace.** Agents and squads keep their configured prefixes. All teams use shared skills such as `ub-review` and `deliver-slice`. New installs reuse matching skill IDs and import missing skills under their common names.
- **Upgrade existing installations in place.** With `update_existing = true`, setup keeps the selected agent and squad IDs and binds those agents to the shared library. Legacy prefixed skill copies remain available for agents that still use them.
- **Shared skill updates are explicit.** If an existing skill with a common name has different content, setup stops before workspace writes. The skill creator can preview and approve a replacement with `--overwrite-skills`.

### Upgrade from v1.2.0

Keep the existing `prefix` and `squad_prefix` values. Set `update_existing = true` and run a plan before applying. Check the displayed squad name, Lead and shared skill IDs. [Installation and shared skill upgrades](https://github.com/gcgloven/multiagent-engineer-practices/blob/v1.2.1/docs/multica-installation.md#shared-server-prefixes)

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
```

Offline validation covered migration from v1.2.0, a second team reusing the same skill IDs and a conflicting shared skill stopping the upgrade before writes. [Full diff from v1.2.0](https://github.com/gcgloven/multiagent-engineer-practices/compare/v1.2.0...v1.2.1)

## v1.2.0

### Added

- **Separate squad prefixes.** Set `prefix = "GC"` for agents and skills and `squad_prefix = "Platform"` for squads. This produces `GC-Lead`, `gc-ub-review` and `Platform-Software Delivery Squad`. Omit `squad_prefix` to inherit `prefix`, or set it to `""` for unprefixed squads.
- **Optional PDF dependency installer for Windows, Ubuntu and macOS.** Select Docling in a private Python environment, model prefetching, Poppler or Tesseract with English OCR data. The installer previews selections by default. Use `--apply` to install and `--doctor` to check the worker host. [Dependency guide](https://github.com/gcgloven/multiagent-engineer-practices/blob/v1.2.0/docs/skill-dependencies.md)

### Changed

- Setup, bundle generation, installation and pilots resolve both prefixes. Setup reports the exact squad names. Before updating a prefixed squad or routing a pilot to it, the scripts check that its leader matches the Lead selected by the agent prefix.
- The README puts Solo, Pair and Squad examples alongside review decisions and gives separate steps for new installations and upgrades. The manual guide uses the generated squad display name and its corresponding Lead ID.

### Removed

- The requirement for prefixed squads to share the agent prefix. Shared naming remains the default.

### Upgrade from v1.1.0

Keep your existing workspace, runtime and agent prefix in `setup.local.toml`. Set `squad_prefix` to match the existing squad names if they use a separate prefix. Set `update_existing = true` and run the plan before applying. Selecting a different squad name targets a different object. To preserve the squad ID during a rename, verify the existing ID and Lead first, then follow the upgrade guide. [Shared-server upgrade guide](https://github.com/gcgloven/multiagent-engineer-practices/blob/v1.2.0/docs/multica-installation.md#shared-server-prefixes)

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
```

### Verification

Offline tests cover inherited, explicit, separate and empty prefixes, as well as wrong-leader rejection during upgrades and pilot routing. The optional installer was checked with the existing Ubuntu Poppler and Tesseract tools. Docling wheels resolved for Windows x86-64, Ubuntu x86-64 and both macOS architectures. Those checks cover package availability. Full Docling installs, model downloads and live Multica routing require worker-host validation.

The release includes a source archive, SHA-256 checksum and downloadable patch. [Full diff from v1.1.0](https://github.com/gcgloven/multiagent-engineer-practices/compare/v1.1.0...v1.2.0)

## Earlier releases

- [v1.1.0](https://github.com/gcgloven/multiagent-engineer-practices/releases/tag/v1.1.0) introduced Solo, Pair and Squad workflows, focused review closure and shared installation prefixes.
- [v1.0.0](https://github.com/gcgloven/multiagent-engineer-practices/releases/tag/v1.0.0) was the initial public release.
