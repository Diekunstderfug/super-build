# Project context

Complete once per project; link task-specific details from each issue.

- Purpose and internal users/stakeholders.
- Problem frame, key unknowns, and useful stakeholder/system models (keeping provisional interpretations separate from adopted requirements).
- Authoritative repository, branch/revision convention, `project resource` bindings (`local_directory` `execution_mode` `worktree` vs `in_place`, or `github_repo` URL/ref), working directory, and runtime-accessible evidence location.
- Canonical PRD/design/roadmap or study-summary location (repo-tracked path or shared workspace `multica doc` ID + revision) and artifact index: keep code/raw evidence in the workspace and shared living docs in repo-tracked files or `multica doc` (`doc get/edit` so docs survive ephemeral worktrees), posting substantive Multica chat explanations citing inline workspace code paths or doc IDs + revisions (never clickable `file://` links), evidence highlights, compact tables/snippets, fenced `mermaid`/`html` visuals, or focused `--attachment` files (never full-file upload substitutes).
- Supported setup, targeted test, integration test, build, and local run commands.
- Domain terms, units, invariants, interfaces, and compatibility constraints.
- Available profiles and real Multica IDs (in local config): selected squad workflow + single completion route for coordinated work (plus any configured `autopilot` IDs/triggers—which execute bounded Mandate/signal checks only and never substitute for human Key-Node, scope, or release approval), or direct return to requester for specialist requests.
- Operating target and acceptance evidence (`internal service`, `integrated pilot`, `live industrial operation`, or undecided for exploratory studies).
- Authorized actions and named owners for scope changes, substantial resources, and release decisions.
- Experiment budget, data access, representative workloads, and qualified reviewers.
- Learning checkpoints, research branches, and roadmap links from evidence to prototypes/delivery (keeping questions open when evidence warrants).

Store credentials only in the runtime secret mechanism—never in prompts, issues, or this public repo.

Load methods on demand: generated agents hold reusable specialty/evidence guidance, while the selected squad holds coordination rules and conventions (canonical IDs for traceable engineering; natural structure for Open Research). On **squad-assigned issues**, any squad member receives a Squad Member Brief (`multica squad briefs <squad-id>`) containing squad instructions, whereas specialists on **individually assigned child issues** (`--to-id <agent-id>`) or direct specialist tasks do not (and workers never see this repo automatically)—keep specialists reusable without embedded squad rules, and have Lead pass the 2–4 bullet delta context (criteria, source access, output depth, stop conditions, return route) per assignment. Link [readiness guidance](../docs/workflow.md) when setting project-specific deployment thresholds.
