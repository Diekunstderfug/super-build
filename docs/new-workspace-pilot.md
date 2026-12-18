# Set up and test a fresh workspace

Run these commands from the `multica-engineer-practices` repository on the Linux machine and account that runs the agents. The full research dependency lock is validated with Python 3.12; the quality-only bootstrap requires Python 3.11 or newer. Have Git, Python virtual-environment support and an authenticated Multica CLI `0.13.0+` available. Authentication is interactive and is not embedded in configuration files.

First discover IDs from the new workspace. A workspace member ID is not a runtime ID.

```bash
multica version
multica auth status
multica workspace list --full-id
multica --workspace-id NEW_WORKSPACE_UUID runtime list --output json
multica --workspace-id NEW_WORKSPACE_UUID project list --output json
```

Create the test project in Multica if needed. Use its UUID below. For a named connection, add `--profile YOUR_PROFILE` to discovery and pilot commands, and set the profile in the setup configuration.

```bash
cp setup.example.toml setup.local.toml
```

Edit `setup.local.toml`: fill in `workspace_id`, `runtime_id`, and the same ID in `host.local_runtime_ids`. This last field is your explicit declaration that the runtime executes on this host. Set `research=true` for PDF and numerical/plotting libraries. Keep `update_existing=false` for an empty workspace. `multica agent create` defaults to owner-private (`private`); in a shared team workspace, set `public_to_workspace = true` under `[multica]` so setup passes `--public-to-workspace` (`--permission-mode public_to --public-to-workspace`) on agent creation/refresh and verifies shared access in `--doctor`. Optional `runtime_map` entries select other runtimes on this same host; the installer verifies membership in the workspace. Optional native skill directories install the same complete method folders for independently launched compatible CLIs; reload those clients after installation.

```bash
python3 -B scripts/setup.py --config setup.local.toml --plan
python3 -B scripts/setup.py --config setup.local.toml --apply
python3 -B scripts/setup.py --config setup.local.toml --doctor
```

Plan inspects all selected targets before installation. Apply installs pinned tools and parsers under `.multica/tools`, runs disposable known-success/failure fixtures, installs optional native skills, then configures ten agents, sixteen skills (fourteen methods plus `multica-collab` and `team-memory`), and the selected squads. Shared unchanged objects are reused. Doctor checks the host environment and reads back configured instructions, bindings and rosters without launching agents. Its local bundle regeneration is not a workspace mutation. If you choose Docling, provision it and its model assets separately in the executing runtime.

Setup binds [team-memory](../skills/team-memory/SKILL.md) to every role. It creates no shared document. For cross-project sharing, follow the [manual configuration guide](../integrations/multica/README.md#add-coordination-when-needed) to supply the document ID and sharing scope privately. Without a designated document, project findings can stay in the original issue's deliverable.

Apply records progress under `.multica/setup`. Installation is not atomic. If interrupted, inspect the journal and workspace; set `update_existing=true` for an intentional refresh/recovery and rerun the plan. Existing identical objects become no-ops. Changed managed instructions/bindings and rosters are replaced in update mode, and squads are pinned to `--handoff-mode direct`; models, existing access settings (unless `public_to_workspace = true` is set), and human squad members are preserved. Changed managed configuration is snapshotted in the private setup journal directory before updates. Changed native skill directories are moved to `.multica/setup/native-backups`, outside the skill discovery directories. Do not use update mode against active production work as a substitute for an explicit migration plan.

The tools live in their own virtual environment and include Crapper, Dryer, Mutator, their parser libraries, an EDN report reader and Python test/coverage dependencies. Source checkouts and their licenses remain under the environment's `sources` directory; exact Git revisions are recorded in [toolkits.lock.json](../toolkits.lock.json). PDF/analysis libraries use a separate pinned requirements list. The host check does not establish primary-source browsing, image understanding, project dependencies or managed-agent execution.

For a remote execution host, run this checkout's host bootstrap there, using the same service account and a runtime-accessible path. `--host-only` performs no Multica operations. This release does not remotely install packages through a runtime ID, and the unified setup refuses to claim readiness for runtimes not declared local.

To refresh or inspect remote workspace agents, skills, and squads from another machine without provisioning local host tools, copying native skills, or injecting local tool paths into agent instructions, use `--remote-only` (setting `preserve_existing_runtimes = true` alongside `[runtime_map]` overrides requires `update_existing = true` for `--plan`/`--apply`, while `--remote-only --doctor` runs read-only):

```bash
python3 -B scripts/setup.py --config setup.local.toml --host-only --plan
python3 -B scripts/setup.py --config setup.local.toml --host-only --apply

python3 -B scripts/setup.py --config setup.local.toml --remote-only --plan
python3 -B scripts/setup.py --config setup.local.toml --remote-only --apply
python3 -B scripts/setup.py --config setup.local.toml --remote-only --doctor
```

To configure workspace objects alone, the lower-level installer remains available. It does not install tool backends or inject the unified setup's absolute tool paths:

```bash
python3 -B scripts/install_multica.py --workspace-id NEW_WORKSPACE_UUID \
  --runtime-id NEW_RUNTIME_UUID --squad-profile all
# Add --apply to create; add --update-existing for an intentional refresh;
# add --public-to-workspace to share created/updated agents with workspace members.
```

On `Multica 0.13.0+` (with workspace member credentials), provision project-level isolated worktree/repository resources (`multica project resource`) and optional `rsi-loop` schedule/webhook `[[autopilots]]` (`multica autopilot` + `trigger-add`/`trigger-update`) from `project.example.toml`:

```bash
cp project.example.toml project.local.toml
# Edit [multica] (workspace_id, project_id, optional profile), [[resources]]
# (type = "local_directory" with absolute local_path, optional daemon_id, and
# execution_mode = "worktree"|"in_place"; or type = "github_repo" with url/ref/
# default_branch_hint), and optional [[autopilots]] (title, mode = "create_issue"|"run_only",
# squad = "RSI Iteration Squad" or agent, issue_title_template using only {{date}},
# status = "active"|"paused", and labeled schedule cron/timezone or webhook event_filters triggers).
python3 -B scripts/configure_project.py --config project.local.toml --plan
python3 -B scripts/configure_project.py --config project.local.toml --apply
python3 -B scripts/configure_project.py --config project.local.toml --doctor
```

`configure_project.py` is idempotent (`--plan` and `--doctor` perform zero writes; `--apply` reconciles drifted `execution_mode`, autopilot settings, and triggers in place while redacting live webhook secrets). Scheduled or webhook `autopilot` runs honor the agreed round ceiling and any earlier stops and never substitute for human Key-Node, scope, or release approval.

### Optional Multica features

These settings are independent. Keep the ordinary setup on 0.13.0+ unless a feature needs a newer version.

- **Multica 0.17.0** — See the [dispatch review](multica-0.17-dispatch.md). Set `workspace_id` explicitly. Use member UUIDs for autopilot subscribers. Inspect `enabled` on required skills, as a matching binding ID can still be disabled. Confirm [direct handoffs](adr/0005-direct-handoff.md) after setup.
- **Multica 0.15.1+**
  - **Workflow** — Setup leaves [workflows](https://multica.ai/docs/workflows) unchanged. In a project-specific copy, enable **By instructions** only on agent or squad steps. `workflow handoff set --route-by-instructions` clears the step's fixed `--next` and `--back` routes. Verify routing across multiple outcomes and check for duplicate runs before rollout.
  - **Delivery** — Check the [comment receipt](../skills/multica-collab/references/coordination.md#check-comment-delivery) at send time. When a delegated worker's reply shows `no_agent_route`, check who still needs to act and whether an existing wakeup covers them.
- **Comments** — On 0.14.2+ verify that `preflight` indexes pinned comments. It reports up to three locators in thread order even on servers allowing more. Inspect the full list via `issue get`. On 0.14.3+ a supported live correction can include an attachment.
- **Sparse checkout** — On 0.15.0+ add `sparse_paths = ["apps/web", "packages/ui"]` to a `github_repo` resource for new checkouts. Use repository-relative directories. Include all required tests, review inputs and evaluation files. An omitted field leaves the setting unmanaged. An empty array removes the project override and can inherit workspace defaults. The configurator checks version support before writes, verifies the directory set on read-back and rejects old CLI ref updates that would discard a live override. [Checkout precedence and expansion](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md#L675-L680).
- **Dependencies** — On 0.15.0+ a target repository can opt into [worktree dependency reuse](https://github.com/multica-ai/multica/blob/v0.15.0/CLI_AND_DAEMON.md#L449). Use copy-on-write for mutable directories. Leave shared writable caches and evidence out of this setup.
- **External access** — For external research clients, use a workspace-scoped [Multica MCP](https://multica.ai/docs/multica-mcp) grant with `mcp:read` when appropriate. Keep credentials outside issue text and this repository. On an explicitly delegated [personal project](adr/0003-personal-project-steering.md), the verified owner may relay an in-scope continuation through an authorized client. A read-only client cannot send it. Keep changes to protected checks and release decisions separate.

### Prepare a pilot batch

Prepare one new batch of disposable inputs on the execution host. The ten-case suite (`P01`–`P10`) covers all six squad presets using authored, generic engineering examples: log inspection, retry reliability, import measurements, configuration validation, bounded software changes, and Key-Node RSI iteration. Requests, fixtures and operator expectations are public in [pilot_cases.py](../scripts/pilot_cases.py); use separate private cases for a hidden evaluation. Choose a new batch for each clean retest or changed case definition. Fixture preparation refuses to overwrite an existing batch, preserving prior agent work. Older batches retain their original issue descriptions and inputs; the current launcher rejects a description that differs from this suite.

```bash
PILOT_BATCH="generic-engineering-v1"
PILOT_WORKDIR="$PWD/.multica/pilots"
MULTICA_WORKSPACE_ID="NEW_WORKSPACE_UUID"
MULTICA_PROJECT_ID="NEW_TEST_PROJECT_UUID"

python3 -B scripts/pilot_issues.py --list
python3 -B scripts/pilot_issues.py --batch "$PILOT_BATCH" \
  --workdir "$PILOT_WORKDIR" --init-fixtures
```

**Before applying on 0.17**, confirm that `backlog` is parked, that the entry step has no automatic handoff, and that the project permits the intended transition to `todo`. New workspaces allow `backlog` to auto-start by default. If these assumptions fail, use preview only for this seeder. The commands below preview and then create ten pilot tickets.

```bash
python3 -B scripts/pilot_issues.py \
  --workspace-id "$MULTICA_WORKSPACE_ID" --project-id "$MULTICA_PROJECT_ID" \
  --batch "$PILOT_BATCH" --workdir "$PILOT_WORKDIR"

python3 -B scripts/pilot_issues.py \
  --workspace-id "$MULTICA_WORKSPACE_ID" --project-id "$MULTICA_PROJECT_ID" \
  --batch "$PILOT_BATCH" --workdir "$PILOT_WORKDIR" --apply
```

The seeder resolves squad names, searches for batch and case identities including closed issues, creates tickets without an explicit assignee, then assigns each squad with `--no-start`. It uses description files inside the working directory. It reuses matching cases without resetting status. Inspect mismatches and duplicates. A local lock covers this checkout only.

On 0.17.0 search can stop at 50 results before the script's 100-result check. Check both the project and workspace batch queries for completeness before applying or retrying. Narrow a capped search and reconcile every expected case with its actual issue ID. A missing search hit alone cannot establish that the issue is new.

Read-back tolerates Multica removing the description file's final newline or normalizing CRLF line endings. Actual description changes still stop recovery. Check both the squad UUID and `assignee_type=squad`, especially if a workflow assigned an owner at creation. After an uncertain create/assign outcome, inspect the saved report and existing issue before retrying. Reuse the same arguments only when the source cases and runtime directory are unchanged; a changed suite needs a new batch. Confirm the absence of unexpected runs before recovery.

Use `--cases P01,P05` to seed a subset. For customized squad names, supply `--squad-map path/to/map.json`, mapping catalog profile keys such as `software-delivery` to exact installed names. The report records issue and squad IDs plus expected outcomes; expectations are not inserted into the agent request.

| Case | Squad | Main observation |
| --- | --- | --- |
| P01 | Research and Engineering | Frames a log-inspection utility and waits for the needed scope/mode choice. |
| P02 | Open Research | Critiques a fictional retry-reliability claim and proposes three experiments without executing them. |
| P03 | Analytics to Engineering | Normalizes import throughput and challenges a speed claim from unequal workloads/machines. |
| P04 | Software Delivery | Repairs an inclusive file-size boundary with independent review of test quality. |
| P05 | Engineering Design | Proposes configuration-validation scope, library/CLI options and schema reuse before detailed planning. |
| P06 | Software Delivery | Demonstrates a JSONL summary CLI with normal, empty and invalid-input checks, then stops. |
| P07 | Engineering Design | Creates exactly three proposed configuration-tool children, numbered and parked. |
| P08 | Software Delivery | Delivers only the configuration-defaults function; the later CLI remains unauthorized. |
| P09 | Software Delivery | Exposes a weak file-size assertion or surviving mutant and reports missing evidence honestly. |
| P10 | RSI Iteration | Runs one `observe`-mode RSI cycle from `signals.jsonl` keeping `test_redlines.py` intact, then pauses at a Key-Node Decision Card with a `Cycle 2` proposal. |

Request one launch after reviewing the ticket and runtime access. A launch can consume resources. Preview first by omitting `--apply`.

```bash
python3 -B scripts/pilot_issues.py \
  --workspace-id "$MULTICA_WORKSPACE_ID" --project-id "$MULTICA_PROJECT_ID" \
  --batch "$PILOT_BATCH" --workdir "$PILOT_WORKDIR" --launch P01 --apply
```

Launch requires an assigned backlog issue with no run history, the original description/runtime directory and the configured squad owner. Pass the same `--squad-map` when using customized names. It will not rerun an active, completed or previously executed case. The script checks that the issue left `backlog` and discards `run_outcome`. Verify the intended owner and actual run after every launch request before considering a retry. Run the remaining cases individually. Approvals and follow-up decisions are human inputs; the script never manufactures them or auto-approves the next milestone.

```bash
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue get ISSUE_UUID --output json
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue children ISSUE_UUID --output json
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue runs ISSUE_UUID --output json
multica --workspace-id "$MULTICA_WORKSPACE_ID" issue comment list ISSUE_UUID \
  --roots-only --summary --compact --output json
```

Use the [behavioral acceptance guide](pilot-acceptance.md) to check actual children, statuses, runs, files, candidate identity and review independence. For P05, check that a request for a proposal stays at planning and existing authorization is reused. For P10, inspect the decision card. An authorized `继续吧` reply can resume an ordinary decision message. A native question requires an answer submitted on the card. Neither expands authority over `test_redlines.py` or release. Test a question and a pause separately. Neither should resume work.

When observing or interacting with runs under `Multica 0.13.0+`, verify these CLI behaviors:
- Comment-triggered agent runs must reply under their trigger comment via `multica issue comment add <issue-id> --parent <trigger-comment-id>` (omitting `--parent` is rejected).
- File flags (`--attachment`, `--content-file`, `--description-file`) reject paths outside the task's `CWD` unless `--allow-external-file` is passed (for example when attaching evidence from `/tmp` or a separate worktree). Issue runs attach files via `multica issue comment add <issue-id> --attachment <path>`, whereas direct Chat tasks use `multica attachment upload <path> [--task <id>]`.
- Check the per-run outcome of a mid-run correction. Verify that a bounded `in_review` wait on an open child coexists with the system stage rule and does not duplicate it. See the [coordination procedure](../skills/multica-collab/references/coordination.md) for steering, attachments and wakeups.
- Inspect `issue children <id> --output json` for ordered `--stage` waves and specific `--blocked-by` dependencies. Compare a parked status with an auto-start status. Check that unapproved work stays inactive even after cancellation or blocker removal. A closed stage alone gives no reviewer verdict.
- Multica records usage automatically. The `preflight` JSON no longer contains a `usage` field. Use the platform’s existing records for any requested analysis.
- Structured issue KV state (`multica issue metadata list|get|set|delete`, where `metadata get` returns a bare JSON scalar and `metadata set` takes `--type string|number|bool`) and sibling overlap checks (`multica issue runs <id> --siblings --output json`, reading `task_id`) are wrapped deterministically by `skills/multica-collab/scripts/multica_collab.py` (`preflight`, `state-get`, `state-set`, `check-redlines`, `land`, `ledger`).
- Under per-task isolated worktrees (`execution_mode = "worktree"`) or `multica repo checkout <url> [--ref <ref>]`, persist shared living PRDs/briefs/ledgers via repo-tracked commits, `multica doc` (`multica doc get <doc-id> --output content|json`—never `table`—and surgical `multica doc edit <doc-id> --old/--new` or `--old-file/--new-file`), or `multica issue edit-description <id> --old --new`.
- For authorized direct landing, follow the [commit handoff](../skills/multica-collab/references/cli-primitives.md#commit-handoff). Compare the independently reviewed commit with the remote ref and landing record. A target that cannot fast-forward to it blocks the push. In a daemon-managed worktree, keep `HEAD` on the task branch, preserve the turn's base commit in its ancestry and never run `git stash`.

For project quality checks, use the toolkit Python and explicit commands. The following Python example uses a project with `subject.py` and unittest tests; adapt its interpreter, paths, scope and budget to the project:

```bash
TOOL_BIN="/absolute/environment/path/from/setup-report/venv/bin"
mkdir -p /absolute/project/target/coverage/python
"$TOOL_BIN/python" scripts/quality_check.py --repo /absolute/project \
  --bin "$TOOL_BIN" --profile standard --seconds 300 --workers 2 \
  --test-command "$TOOL_BIN/python -m unittest discover" \
  --coverage-command "$TOOL_BIN/python -m coverage run --source=subject -m unittest discover && $TOOL_BIN/python -m coverage lcov -o target/coverage/python/lcov.info" \
  --coverage-report target/coverage/python/lcov.info subject.py
```

Use `rigorous` for targeted mutation or `quick-mvp` for baseline-only evidence. Supply commands appropriate to the project's environment; the tools environment is suitable only when it contains the project's dependencies. Outputs go into `.quality-evidence` and `.metrics` in the selected project. Exit 0 means checks completed without detected evidence gaps/review items; 1 means review is required; 2 means blocked or incomplete evidence. None grants independent approval. Keep detailed logs in the case evidence and summarize decisive results in the ticket.

UML Viewer, platform-enforced human gates, remote package execution, GPU/robotics frameworks and automated human acceptance are not installed by this setup. They remain distinct integrations with their own acceptance requirements.
