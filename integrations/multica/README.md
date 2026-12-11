# Configure Multica

For automated host provisioning and pilot tickets, use [the setup guide](../../docs/new-workspace-pilot.md).

For a CLI-assisted installation with separate preview and apply steps, see the [installation guide](../../docs/multica-installation.md). The instructions below describe the manual alternative and the pilot workflow.

Configure the profiles and methods useful for your work. Single-owner work can go directly to a specialist; cross-specialty discovery, design, or delivery can go to the squad. Having ten available profiles does not require ten runs per task. Product Manager's explanation can be requested independently at any stage.

**Validation:** commands checked against Multica CLI **0.13.0** (`0.13.0+` recommended for `--base-revision`-guarded direct skill-file sync, Squad Member Briefs, `--handoff-mode leader`, `issue wakeup` subcommands, and workspace-shared agent flags) and official documentation on **2026-11-29**. Validate the configured prompts and callbacks with a fresh runtime pilot in your own workspace. This is configuration guidance, not an executable harness.

## Prepare and configure agents

From the repository root:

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

Authenticate with `multica login` if needed. Select `multica workspace switch <workspace-id>`. Inspect existing objects before creating duplicates. Keep account output and credentials private.

On **Agents → New agent**, choose an online runtime, then paste the appropriate generated file into **Instructions**:

| Profile | File under `build/multica/agents/` | Responsibility |
| --- | --- | --- |
| Lead | `lead.md` | Coordinate specialists and decisions |
| Scout | `scout.md` | Explore questions and evidence |
| Paper reviewer | `paper-reviewer.md` | Explain mechanisms, inspect PDF evidence, critically review and compare papers |
| Analyst | `analyst.md` | Explore data, compare explanations, and design valid experiments |
| Product Manager | `product-manager.md` | Clarify stakeholder behavior and explain work, design, and project fit on demand |
| Systems Engineer | `systems-engineer.md` | Domain models, system contracts and architecture |
| Software Engineer | `software-engineer.md` | Authorized code, developer tests and repairs |
| Test & Code Review Engineer | `test-code-review-engineer.md` | Independent software and test-quality review |
| Verifier | `verifier.md` | Independently assess scientific, measurement and design evidence |
| Advisor | `advisor.md` | Independent second opinion on hypotheses, plans and stop-or-continue ROI |

Generated files combine common evidence/ownership principles and role instructions. They contain no squad terminology dictionary, workflow sequence, or fixed repair counter. The same agent can answer direct requests and serve multiple squads. Set a supported model (`--model`), optional runtime reasoning effort (`--thinking-level`, e.g. Claude `low|medium|high|xhigh|max` or Codex catalog values), appropriate Access, and concurrency suited to independent work (`--max-concurrent-tasks` `1`–`50`, default `6`) and shared host capacity (`multica runtime concurrency <runtime-id> <limit|none> --output json`). In `Multica 0.13.0+`, these can be automated via `--model-map ROLE=MODEL`, `--thinking-map ROLE=LEVEL`, `--max-concurrent-tasks N`, and `--runtime-concurrency RUNTIME_ID=LIMIT` in `scripts/install_multica.py`, or `[model_map]`, `[thinking_map]`, `max_concurrent_tasks` under `[multica]`, and `[runtime_concurrency]` in `setup.local.toml`. `multica agent create` defaults to owner-private (`private`) access so only the creator can invoke the agent; in a shared team workspace, pass `--permission-mode public_to --public-to-workspace` on `multica agent create` or `multica agent update <agent-id>` (automated via `--public-to-workspace` in `scripts/install_multica.py` or `public_to_workspace = true` under `[multica]` in `setup.local.toml`). Description is display text; behavior belongs in Instructions. See [agent configuration](https://multica.ai/docs/agents-create).

The CLI accepts `--instructions`, without an instruction-file flag; UI paste avoids shell quoting mistakes.

## Add methods selectively

Import the relevant **whole** `skills/<name>/` folder through **Skills → New skill → Import from local**, or sync the fifteen UTF-8 skill directories directly from `skills/<name>/` via the CLI (fourteen domain/method skills plus `multica-collab`, which complements Multica's built-in `multica-platform` skill without slug collision; `scripts/prepare.py` validates `skills/<name>/` into `build/multica/bundle.json` without generating `.zip` archives). Attach the synced skills in the agent's Skills tab. Suggested bindings (`scripts/catalog.py` binds `multica-collab` across all ten profiles):

| Profile | Methods |
| --- | --- |
| Lead | `frame-problem`, `plan-work`, `rsi-cycle`, `multica-collab`; specialists own detailed execution methods. |
| Scout | `investigate-question`, `frame-problem`, `multica-collab`. |
| Paper Reviewer | `review-paper`, `extract-paper-pdf`, `multica-collab`; `investigate-question` for broader literature work. |
| Analyst | `analyze-data`, `run-experiment`, `frame-problem`, `ub-coding`, `rsi-cycle`, `multica-collab`. |
| Product Manager | `frame-problem`, `explain-work`, `multica-collab`; product framing and optional source-grounded explanations. |
| Systems Engineer | `design-solution`, `frame-problem`, `ub-design`, `rsi-cycle`, `multica-collab`. |
| Software Engineer | `deliver-slice`, `run-experiment`, `ub-coding`, `multica-collab`. |
| Test & Code Review Engineer | `deliver-slice`, `ub-review`, `multica-collab`. |
| Verifier | `design-solution`, `run-experiment`, `multica-collab`; add `analyze-data` or `review-paper` for the domain being reviewed. Bind methods appropriate to actual review competence. |
| Advisor | `frame-problem`, `plan-work`, `rsi-cycle`, `multica-collab`; independent low-frequency second opinion (`"weigh, don't blindly obey"`). |

Agents select methods from descriptions. Syncing a skill stores a workspace snapshot; repository edits do not automatically update it. Read back the synced `SKILL.md` body and supporting files with `multica skill get <skill-id> --with-content --output json`. See [skills](https://multica.ai/docs/skills) and the [method design guide](../../docs/skill-design.md).

Manual CLI sync from the repository root (satisfying `Multica 0.13.0+`'s CWD file guard without `--allow-external-file`; `scripts/install_multica.py` and `scripts/setup.py` automate full directory diffing, `--base-revision` chaining, and read-back). To create a new skill and upload its supporting UTF-8 files:

```bash
multica skill create --name multica-collab \
  --description "<description-from-SKILL.md-frontmatter>" \
  --content-file skills/multica-collab/SKILL.md --output json
multica skill files upsert <skill-id> --base-revision <rev> \
  --path references/cli-primitives.md \
  --content-file skills/multica-collab/references/cli-primitives.md --output json
multica skill files upsert <skill-id> --base-revision <next-rev> \
  --path scripts/multica_collab.py \
  --content-file skills/multica-collab/scripts/multica_collab.py --output json
multica agent skills add <agent-id> --skill-ids <skill-id> --output json
```

To refresh an existing skill safely against concurrent remote edits (skipping unchanged files and failing closed on revision drift):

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

Repeat creation and `skill files upsert` for every supporting file under `references/`, `templates/`, `assets/`, and `scripts/`, replacing `<skill-id>`, `<file-id>`, and `<rev>` with the inspected workspace IDs and integer `revision` values (`skill files delete` prints plain text and has no `--output` flag). Passing `--base-revision` causes `skill update`, `skill files upsert`, and `skill files delete` to fail closed on conflict if another operator or run saved the skill since `skill get`, rather than blindly overwriting remote changes. `agent skills add` preserves existing bindings; `set` replaces them.

Each skill directory has `SKILL.md` (`<= 1 MiB`) at its root plus UTF-8 supporting files (`references/*.md`, `templates/*.md`, `assets/*.{md,json,csv,svg}`, and `scripts/*.{py,sh}`, `<= 512` files and `<= 8 MiB` total). Running `skill create --content-file` alone without `skill files upsert` omits those linked files. `build/multica/bundle.json` is a local SHA-256 inventory of generated prompts and validated skill files, not an importable Multica configuration schema.

## Equip the Paper Reviewer

Attach `review-paper` and supply a PDF capability in the **worker's actual runtime**: searchable text extraction, page rendering, and a model/viewer able to inspect the rendered pages. Use existing PDF tools where adequate. Consider the public OpenAI PDF skill or a platform-provided PDF skill where supported; Docling's usage skill is an optional addition for structured conversion. Scans may need OCR. See [PDF capability recommendations](../../docs/pdf-capabilities.md) for concrete sources, dependency distinctions, and licensing boundaries.

Verify access to a representative digital paper, a difficult table/equation, and a scanned document if scans are in scope. An import alone does not install Poppler, OCR, libraries, or visual capability. Check page references, extracted values, claims versus observations, and the reviewer's ability to continue an exploratory follow-up without forcing an implementation proposal.

## Add coordination when needed

```bash
multica squad create --name "Engineering Practice" --leader <lead-agent-id> --output json
multica squad update <squad-id> --handoff-mode leader --instructions "$(cat build/multica/squads/research-engineering.md)" --output json
multica squad member add <squad-id> --member-id <specialist-agent-id> \
  --type agent --role "Owns data exploration and evidence analysis" --output json
multica squad briefs <squad-id> --output json
```

Choose the [preset and roster](../../README.md#squad-rosters), then repeat member addition for its specialists using their existing agent IDs. Paste or pass the complete generated `build/multica/squads/<profile>.md` into that squad's Instructions and keep `--handoff-mode leader` (default on `squad create`, pinned on `squad update` by `install_multica.py` so accidental `direct` peer handoffs cannot bypass Lead coordination). The generated file already combines shared coordination with the selected loop. `build/multica/squad.md` is a compatibility copy of the default mixed profile. Do not paste only the source preset: its shared coordination is a separate source file.

**Squad Member Briefs vs child/direct assignments (`Multica 0.13.0+`):** on **squad-assigned issues**, Multica `0.13.0+` injects a Squad Member Brief (`multica squad briefs <squad-id>`) including squad instructions into any activated member, whereas **individually assigned child issues** (`--to-id <agent-id>`) and direct specialist runs do not receive squad instructions. Do not embed the whole squad policy in every agent; keep specialists squad-agnostic and have Lead send a concise 2–4 bullet brief (relevant terminology definitions, actual criteria, inputs, stop conditions, and return route) with each assignment. Multica supplies its own leader protocol: delegate, record an evaluation (`multica squad activity <issue-id> action|no_action|failed --reason "..."`), stop after dispatch, and leave the parent `in_progress` until overall delivery reaches `in_review`. Do not duplicate that machinery with a second scheduler. See [squads](https://multica.ai/docs/squads).

Complete [project context](../../templates/project.md) in a private Multica project description or runtime-accessible file linked from each issue. Record actual agent/Lead/squad UUIDs, exact mention links, accessible workspace/evidence paths, and one return issue/thread. Direct specialists answer the requester; they can identify a useful handoff without automatically launching a squad. When coordinated work is requested, use the configured squad assignment/mention so the Lead receives its policy and roster. Calling Lead directly is suitable for framing and planning; coordination through that route also needs an explicit policy and roster. Never guess IDs or commit workspace configuration here.

For squad workers, include the actual return issue/thread and require one plain substantive result comment without a routing `@mention` so Multica wakes Lead. In `Multica 0.13.0+`, follow these CLI rules for comments, attachments, steering, wakeups, staged DAGs, metadata/usage, worktrees, and project autopilots:
- **Comment replies (`--parent`):** a comment-triggered agent run must reply under its trigger comment via `multica issue comment add <issue-id> --parent <trigger-comment-id>` (omitting `--parent` to post a top-level comment is rejected).
- **External paths (`--allow-external-file`) & attachments:** `--attachment`, `--content-file`, and `--description-file` reject paths outside the task's `CWD` unless `--allow-external-file` is passed. Attach files on Issues with `multica issue comment add <issue-id> --attachment <path>` (or `issue create`/`issue update` `--attachment <path>`), and in direct Chat tasks with `multica attachment upload <path> [--task <id>]`. Mid-run steering (`multica issue comment add <issue-id> --steer <run-id>`) requires active `can_supplement: true`, cannot carry `--attachment`, and caps at 3 messages per agent per run (10 total).
- **Issue wakeups (`issue wakeup create` / `checkin`):** register wakeups via `multica issue wakeup create <issue-id> ...` (replacing the issue's wakeup config; combine multiple events on one issue with comma-separated `--event`, e.g. `--event comment.created,issue.status_changed --filter-actor-type member --filter-actor-id <USER_ID>`). `--until-children-done [--stage <N>]` fires when sub-issues close (`done`); use `--until-issue <child-id> --until-issue-state in_review` when waiting on an unclosed child stopping at `in_review`. Register periodic checks via `multica issue wakeup create <issue-id> --kind every --every <dur>` (or `--kind cron --cron "..."`), and end no-change periodic checks silently via `multica issue wakeup checkin <issue-id> <wakeup-id> [--note "..."]`.
- **Staged sub-issues & DAG blockers (`--stage`, `--blocked-by`):** `multica issue create`/`update --parent <issue-id> --stage <N>` (`>= 1`) groups ordered barrier waves and `--blocked-by <id>` (`--remove-blocked-by`) enforces cross-slice DAG waits (`multica issue children <issue-id> --output json`). `issue create` has no `--no-start` flag—park checkpoint-gated children with `--status backlog` (and `--no-start` on `issue assign`/`issue update`), using `--status todo` only on stages approved to auto-advance (stage completion != reviewer `PASS`).
- **Issue KV metadata, usage telemetry, & sibling runs (`multica-collab`):** store scalar coordination/RSI keys via `multica issue metadata list|get|set|delete <issue-id>` (`metadata get --key <k>` outputs a bare JSON scalar; pass explicit `--type string|number|bool` on `metadata set` so hex commit SHAs never parse as floats), inspect real token/run burn via `multica issue usage <issue-id> --output json` (`>=` lower bounds when `unreported_task_count > 0`), and check in-flight overlap via `multica issue runs <issue-id> --siblings --output json` (reading `task_id`; never merge `2>&1` when parsing `--output json`). `skills/multica-collab/scripts/multica_collab.py` provides deterministic `preflight`, `state-get`/`state-set`, and `sync-dag` commands.
- **Ephemeral worktrees, `multica doc`, & Git landing:** under `local_directory --execution-mode worktree` or `multica repo checkout <url> [--ref <ref>]`, uncommitted disk files are isolated per run. Keep shared living PRDs/briefs/ledgers in repo-tracked commits, `multica doc` (`multica doc get <doc-id> --output content|json`—`table` is invalid on `doc get`—and surgical `multica doc edit <doc-id> --old/--new` or `--old-file/--new-file`), or `multica issue edit-description <issue-id> --old --new`. Inside a daemon-managed worktree, never switch `HEAD` off the daemon's task branch, rebase/reset past the turn's base SHA, or run `git stash`; `git fetch origin <target_branch>`, integrate/verify cleanly (or use a `multica repo checkout` subdirectory), and push authorized branches via `git push origin HEAD:<target_branch>` + `git ls-remote` readback.
- **Project worktree resources & Autopilots (`configure_project.py`):** copy `project.example.toml` to `project.local.toml` and run `python3 -B scripts/configure_project.py --config project.local.toml --plan|--apply|--doctor` (requiring workspace member credentials) to reconcile `multica project resource` (`local_directory` `execution_mode = "worktree"` / `github_repo`) and `rsi-loop` schedule/webhook `[[autopilots]]` (`{{date}}` is the only valid `issue_title_template` token; autopilot triggers execute bounded Mandate checks and never substitute for human Key-Node, scope, or release approval).

A leader invited onto another assignee's issue through a squad mention does not change that issue's status. The [leader loop guide](../../docs/leader-loop.md) distinguishes these callbacks from the prompt-managed repair budget.

## Run a bounded pilot

1. Read back each agent, its skill bindings, and the squad roster in the UI or with `agent get`, `agent skills list`, `squad get`, and `squad member list`, using `--output json`.
2. Create a parked `backlog` issue with the question/objective, inputs, authority, resource envelope, and learning checkpoint or delivery acceptance boundary. Explain that the two-failed-repair rule concerns an identified defect, not discovery iterations. Set ownership using `multica issue assign <issue-id> --to-id <agent-or-squad-id> --no-start`.
3. Inspect `multica issue runs <issue-id> --active --output json`. With no equivalent work active, launch the parked assignee once using `multica issue status <issue-id> todo`. Do not add a launch mention. Subsequent ownership/status bookkeeping uses `--no-start`. Assignment while still in `backlog` does not launch work. See [assignment behavior](https://multica.ai/docs/assigning-issues).
4. For squad work, send one clear handoff per owner. Members report evidence, limitations, and useful next inquiry or decision; ordinary result comments can already wake the leader. Avoid acknowledgment mentions and repeated dispatches.
5. Read back runs and results. Check useful exploration, evidence quality, design reasoning, delivery acceptance, handoff value, and unnecessary turns before expanding. A successful run status alone is not acceptance. Pilot at least an open inquiry and a consequential engineering change so brevity is not mistaken for quality.
