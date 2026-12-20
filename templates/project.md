# Project context

Complete once per project; link task-specific details from each issue.

- Who uses the result, what should change for them, and what should the team handle without their supervision?
- Problem frame, key unknowns, and useful stakeholder/system models (keeping provisional interpretations separate from adopted requirements).
- Authoritative repository, branch/revision convention, `project resource` bindings (`local_directory` `execution_mode` `worktree` vs `in_place`, or `github_repo` URL/ref), working directory, and runtime-accessible evidence location.
- Canonical PRD, design, roadmap or study record and artifact index. Give a tracked path or shared document ID and revision. Confirm each owner can read the evidence. Summarize decisive results in the conversation.
- Supported setup, targeted test, integration test, build, and local run commands.
- Domain terms, units, invariants, interfaces, and compatibility constraints.
- Available roles, squad and owner, active workflow and one completion route. Keep runtime IDs in local configuration. List allowed scheduled or webhook checks separately from human approvals. Direct specialists reply to the requester.
- Operating target and acceptance evidence (`internal service`, `integrated pilot`, `live industrial operation`, or undecided for exploratory studies).
- Authorized actions, agreed updates and decisions reserved for people. Name the owners of scope changes, substantial resources, PR review, merging and release where applicable.
- Data access, representative workloads, qualified reviewers and any explicit resource limits.
- Learning checkpoints, research branches, and roadmap links from evidence to prototypes/delivery (keeping questions open when evidence warrants).

Use the optional [project log](../skills/team-memory/SKILL.md) for decisions worth revisiting. Explain why a choice served the goal, link the decisive evidence and say what would change the decision. Include failed approaches or valid negative results when they could save a future owner a detour. Keep current authority and checkpoints in the active brief.

Put the log link or ID, audience and editing scope in the Project Description. Choose a designated issue in the same project for private work. A workspace document remains visible to the workspace even when linked from a private project.

> Project log — `<document or issue ID>`. Lead may record and revise decisions, tradeoffs and verification results cleared for `<audience>`. When directly assigned `<scope>`, `<named specialist>` may update that part of the log.

Omit the specialist grant unless explicitly authorized. Without a designated log, keep evidence in the original issue. Only Lead may maintain workspace lessons under a separate workspace grant. Either level can go unused.

Store credentials only in the runtime secret mechanism—never in prompts, issues, or this public repo.

Load specialist methods as needed. For Multica, follow [the collaboration skill](../skills/multica-collab/SKILL.md) for assignment, return and workflow behavior. Include missing criteria, access, depth, stop conditions and the return route in each brief. Link [readiness guidance](../docs/workflow/rules.md) when setting project-specific deployment thresholds.
