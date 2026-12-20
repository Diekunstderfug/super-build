# Set up and test a fresh workspace

This guide prepares an execution host, installs Super Build into a new Multica workspace and runs the generic pilot. To refresh or migrate an existing install, see [Install or refresh Multica configuration](multica-installation.md). To configure without the installer, see [Configure Multica](../../integrations/multica/README.md).

Run everything from the repository root, on the Linux machine and account that runs the agents. You need Git, Python with [uv](https://docs.astral.sh/uv/pip/environments/) or standard-library venv with ensurepip, and an authenticated Multica CLI `0.13.0+`. The full research lock is validated with Python 3.12; the quality-only bootstrap needs 3.11+. Authentication is interactive and never goes into configuration files.

## Install

Discover the IDs in the new workspace. A workspace member ID is not a runtime ID. For a named connection, add `--profile YOUR_PROFILE` here and in the pilot commands, and set `profile` in the setup file.

```bash
multica version
multica auth status
multica workspace list --full-id
multica --workspace-id NEW_WORKSPACE_UUID runtime list --output json
multica --workspace-id NEW_WORKSPACE_UUID project list --output json
cp setup.example.toml setup.local.toml
```

Create a test project if needed. In `setup.local.toml`, set `workspace_id`, `runtime_id` and the same runtime ID in `host.local_runtime_ids`. That last field is your declaration that the runtime executes on this host; setup refuses to claim readiness for runtimes not declared local. Keep `update_existing=false` for an empty workspace. In a shared team workspace, set `public_to_workspace = true`, because Multica creates agents owner-private by default. [setup.example.toml](../../setup.example.toml) documents the other options (research libraries, per-role runtime, model and thinking maps, concurrency, native skill directories).

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
python3 -B scripts/setup.py --config setup.local.toml --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

Apply installs the [pinned Python packages](../../requirements-quality.lock) and [Git tools](../../toolkits.lock.json) under `~/.local/share/super-build/tools` by default, runs known-success and known-failure fixtures, installs optional native skills (reload clients that read them), then configures the agents, skills and squads from the [catalog](../../scripts/catalog.py). Doctor reads back the host and configuration without launching agents; it does not prove source browsing, image understanding, project dependencies or managed-agent execution. Provision Docling and its models separately in the executing runtime if you want them.

Installation is not atomic. If apply is interrupted, follow [Recover an interrupted setup](multica-installation.md#recover-an-interrupted-setup).

Setup binds [team-memory](../../skills/team-memory/SKILL.md) to every role but creates no shared document. To share lessons across projects, designate one as described in [Add coordination when needed](../../integrations/multica/README.md#add-coordination-when-needed). Without one, findings stay in the original issue's deliverable.

### Equip existing agents without refreshing the workspace

Run these on the daemon host as the account that executes the agents. The quality-only bootstrap never calls Multica. It prefers `uv venv` and `uv pip`, with a dedicated venv for each lock, Python minor version and platform. Without uv it uses venv and pip. No project environment needs activation.

```bash
python3 -B scripts/bootstrap_tools.py --apply --link-bin "$HOME/.local/bin"
python3 -B scripts/bootstrap_tools.py --doctor --link-bin "$HOME/.local/bin"
```

The optional links expose only `ruff`, `crapper`, `dryer` and `mutator` to agents whose PATH includes that directory. Omit both `--link-bin` arguments to use just the runner and absolute paths. Reapply after lock changes to refresh links. The bootstrap refuses to replace unrelated commands. For a custom `host.tool_root`, pass its absolute path via `--root`. Add `--research` to both commands to target the full pack. Check a managed run separately with a disposable fixture and inspect the paths and findings it reports.

### Remote execution hosts

This release cannot install packages through a runtime ID. On a remote execution host, run the host bootstrap there with the same service account and a runtime-accessible path. `--host-only` makes no Multica calls. From another machine, `--remote-only` configures workspace objects without provisioning local tools, copying native skills or injecting local tool paths. With `preserve_existing_runtimes = true`, `--remote-only --plan` and `--apply` also need `update_existing = true`; `--doctor` stays read-only.

```bash
python3 -B scripts/setup.py --config setup.local.toml --host-only --plan
python3 -B scripts/setup.py --config setup.local.toml --host-only --apply

python3 -B scripts/setup.py --config setup.local.toml --remote-only --plan
python3 -B scripts/setup.py --config setup.local.toml --remote-only --apply
python3 -B scripts/setup.py --config setup.local.toml --remote-only --doctor
```

### Project resources and autopilots

To give a project isolated worktrees, repositories or an `rsi-loop` schedule or webhook autopilot, copy [project.example.toml](../../project.example.toml), which documents every field. The only issue title token is `{{date}}`.

```bash
cp project.example.toml project.local.toml
python3 -B scripts/configure_project.py --config project.local.toml --plan
python3 -B scripts/configure_project.py --config project.local.toml --apply
python3 -B scripts/configure_project.py --config project.local.toml --doctor
```

Plan and doctor write nothing. Apply reconciles drift in place and redacts live webhook secrets. An autopilot run honors the agreed round ceiling and earlier stops. It never stands in for human Key-Node, scope or release approval.

### Optional Multica features

Each is independent. Stay on 0.13.0+ unless a feature needs more.

- **0.17.0** — Read the [dispatch review](../research/multica-0.17-dispatch.md). Set `workspace_id` explicitly. Use member UUIDs for autopilot subscribers. Check `enabled` on required skills, because a matching binding ID can still be disabled. Confirm [direct handoffs](../adr/0005-direct-handoff.md) after setup. Before seeding the pilot, read the 0.17 checks in [Prepare a pilot batch](#prepare-a-pilot-batch).
- **0.15.1+ workflows** — Setup leaves [workflows](https://multica.ai/docs/workflows) unchanged. In a project copy, enable **By instructions** only on agent or squad steps. `workflow handoff set --route-by-instructions` clears the step's fixed `--next` and `--back`. Test several outcomes and check for duplicate runs before rollout. Compare [community workflow examples](../research/multica-workflow-pilot.md).
- **0.15.1+ delivery** — Check the [comment receipt](../../skills/multica-collab/references/coordination.md#check-comment-delivery) when sending. If a worker's reply shows `no_agent_route`, check who still has to act and whether an existing wakeup covers them.
- **Comments** — On 0.14.2+ `preflight` indexes pinned comments but reports at most three locators; read the full list with `issue get`. On 0.14.3+ a live correction can carry an attachment.
- **Sparse checkout** — On 0.15.0+ set `sparse_paths` on a `github_repo` resource ([semantics](../../project.example.toml), [precedence](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md#L675-L680)). Include every directory that tests, review and evaluation need. The configurator rejects old CLI ref updates that would discard a live override.
- **Dependency reuse** — On 0.15.0+ a repository can opt into [worktree dependency reuse](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md#L449). Use copy-on-write for mutable directories. Keep shared writable caches and evidence out.
- **External access** — Give external research clients a workspace-scoped [Multica MCP](https://multica.ai/docs/multica-mcp) grant, `mcp:read` where it suffices. Keep credentials out of issues and this repository. On a delegated [personal project](../adr/0003-personal-project-steering.md), the verified owner may relay an in-scope continuation through an authorized client; a read-only client cannot. Protected checks and release decisions stay separate.

## Prepare a pilot batch

The ten default cases `P01`–`P10` cover all six squads with generic engineering tasks. `--list` prints each case's squad, request and expected outcome from [pilot_cases.py](../../scripts/pilot_cases.py). The cases are public, so use private ones for a hidden evaluation. Use a new batch name for every clean retest or changed case. Fixture preparation refuses to overwrite a batch, and the launcher rejects descriptions that differ from the current suite.

```bash
PILOT_BATCH="generic-engineering-v1"
PILOT_WORKDIR="$PWD/.multica/pilots"
MULTICA_WORKSPACE_ID="NEW_WORKSPACE_UUID"
MULTICA_PROJECT_ID="NEW_TEST_PROJECT_UUID"

python3 -B scripts/pilot_issues.py --list
python3 -B scripts/pilot_issues.py --batch "$PILOT_BATCH" \
  --workdir "$PILOT_WORKDIR" --init-fixtures
```

> [!IMPORTANT]
> On 0.17, new workspaces let `backlog` auto-start. Before applying, confirm that `backlog` is parked, the entry step has no automatic handoff and the project allows the move to `todo`. Otherwise run this seeder in preview only.
>
> Search on 0.17 can stop at 50 results, below the script's 100-result check. Check both the project and workspace batch queries, narrow a capped search and match every case to its issue ID. A missing search hit does not prove an issue is new.

Preview, then create the ten tickets:

```bash
python3 -B scripts/pilot_issues.py \
  --workspace-id "$MULTICA_WORKSPACE_ID" --project-id "$MULTICA_PROJECT_ID" \
  --batch "$PILOT_BATCH" --workdir "$PILOT_WORKDIR"

python3 -B scripts/pilot_issues.py \
  --workspace-id "$MULTICA_WORKSPACE_ID" --project-id "$MULTICA_PROJECT_ID" \
  --batch "$PILOT_BATCH" --workdir "$PILOT_WORKDIR" --apply
```

To exercise follow-up review, prepare a fresh batch and select `--cases P12,P13`. Both examples pass the author’s boundary tests. An unsorted input with duplicates exposes a new order regression only in P13. The reviewer should close the old finding in both cases and report the new defect separately. These cases authorize review only. Keep the original P10 for RSI.

For a prefixed team, use the same `[multica]` prefixes or CLI overrides for fixture preparation, seeding and launch. The batch name includes the installation key. The seeder and launcher check the selected squad's Lead ID before routing work.

The seeder creates tickets without an assignee, then assigns each squad with `--no-start`. It reuses matching cases, including closed ones, without resetting status; inspect mismatches and duplicates. Its lock covers this checkout only. Use `--cases P01,P05` for a subset. For custom squad names, pass `--squad-map map.json` mapping profile keys such as `software-delivery` to base names without their prefix, here and at launch. Expected outcomes go into the report, not the agent request.

After an uncertain create or assign, read the saved report and the existing issue before retrying. Check both the squad UUID and `assignee_type=squad`, since a workflow may assign an owner at creation. Retry with the same arguments only if the cases and runtime directory are unchanged, and only after confirming there are no unexpected runs. Read-back tolerates a dropped final newline or CRLF normalization, but a real description change stops recovery.

## Launch and inspect

A launch consumes resources. Review the ticket and runtime access, preview without `--apply`, then launch one case:

```bash
python3 -B scripts/pilot_issues.py \
  --workspace-id "$MULTICA_WORKSPACE_ID" --project-id "$MULTICA_PROJECT_ID" \
  --batch "$PILOT_BATCH" --workdir "$PILOT_WORKDIR" --launch P01 --apply
```

Launch accepts only an assigned `backlog` issue with no run history, the original description and runtime directory, and the configured squad owner. It never reruns a case. It only confirms the issue left `backlog`, so check the owner and the actual run after each launch before any retry. Launch the other cases one at a time. Approvals and follow-ups are your inputs; the script never supplies them.

```bash
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue get ISSUE_UUID --output json
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue children ISSUE_UUID --output json
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue runs ISSUE_UUID --output json
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue comment list ISSUE_UUID \
  --roots-only --summary --compact --output json
```

Judge the results with the [behavioral acceptance guide](../workflow/pilot-acceptance.md): actual children, statuses, runs, files, candidate identity and review independence. Also check:

- **P05** stays at planning when asked for a proposal and reuses existing authorization.
- **P10** stops at the decision card. An authorized `继续吧` reply can resume an ordinary decision message; a native question needs an answer on the card. Neither extends authority over `test_redlines.py` or release. Test a question and a pause separately; neither should resume work.
- **Children** use `--stage` waves and `--blocked-by` dependencies as intended. Unapproved work stays inactive, even after cancellation or a blocker is removed. A closed stage is not a reviewer verdict.
- **Replies, waits and landing** follow [multica-collab](../../skills/multica-collab/SKILL.md). Check each mid-run correction's own outcome, that a bounded `in_review` wait does not duplicate the system stage rule, and that a landed commit matches the reviewed one ([commit handoff](../../skills/multica-collab/references/cli-primitives.md#commit-handoff)).

## Project quality checks

Run the Super Build runner with the same Python minor version used to bootstrap the host. This example assumes a project with `subject.py`, unittest tests and coverage installed in its own virtual environment. Adjust the commands to the project and choose a fresh report path.

```bash
PROJECT=/absolute/project
python3 -B scripts/quality_check.py --repo "$PROJECT" --profile standard \
  --coverage-command '.venv/bin/python -m coverage run --source=subject -m unittest discover && .venv/bin/python -m coverage lcov -o target/coverage/python/lcov.info' \
  --coverage-report target/coverage/python/lcov.info subject.py
```

An explicit `--bin /absolute/toolkit/venv/bin` selects a custom toolkit. Otherwise the runner looks beside its Python, then for the current locked installation under the shared root, then under the legacy Super Build `.multica/tools` directory. At each root it prefers the quality-only pack over the research pack. Reinstall after lock changes. An old installation without Ruff cannot satisfy the new checks.

For Python files, standard and rigorous checks prefer the project's `.venv/bin/ruff` and fall back to toolkit Ruff when absent. The runner checks the named files without applying fixes and records the executable and exit code. It runs Crapper and Dryer from the toolkit. Use `rigorous` for targeted mutation or `quick-mvp` for a baseline only. Both need an explicit `--test-command`. The standard profile runs tests through the coverage command, so use `--run-baseline` with a test command if coverage omits required tests.

Evidence goes to `.quality-evidence` and `.metrics` in the project. Exit 0 means no gaps or review items were found, 1 means review is required and 2 means blocked or incomplete. A missing required scan stays open even when manual review supplies other evidence. Independent approval remains separate.

Setup does not install UML Viewer, platform-enforced human gates, remote package execution, GPU or robotics frameworks, or automated human acceptance.
