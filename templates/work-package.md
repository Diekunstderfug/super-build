# Roadmap child issue

Use one child per independently verifiable outcome (never per doc or comment): the parent keeps roadmap/milestone decisions; this thread holds implementation, evidence, and review.

- Title: `[MVP01-SUB01] <output>` (approved MVP grouping) or `[SUB01] <output>` (flat backlog); preserve number and Multica issue key (numbers never imply dependencies):
- Parent and milestone:
- Proposal/approval state and human scope/roadmap approval ref:
- Demonstrable output and exclusions:
- Owner, integration owner, and write boundaries (check `multica issue runs <id> --siblings --output json` before overlapping branch/path edits):
- Exact input/interface versions and dependency issue IDs (`--blocked-by` / `--remove-blocked-by`):
- Depends on / can run alongside / stage (`--parent <id> --stage <N>` ordered barrier wave; `todo` auto-advances after earlier stages close, `backlog` holds for human/gate checkpoints):
- Acceptance criteria and observable checks:
- Technical reviewer and human decision owner:
- Concrete work budget (implementation, review, and repairs):
- Consumed/remaining budget (including `multica issue usage <id> --output json` run/token telemetry; `>=` lower bound if unreported runs > 0) and next checkpoint:
- Human execution approval (source, timestamp, revision/milestone, budget, stop point; stays `backlog` until this plus dependency/technical gates pass):
- Stop condition and return route:

Obtain parent roadmap/map approval before live creation unless the user explicitly requested early draft children—mark drafts `"Proposed; awaiting human scope/roadmap approval"` and keep them unstarted (technical `PASS` never approves product scope or activation).

## Current state

Update surgically across ephemeral worktrees via `multica issue edit-description --old --new` and scalar `multica issue metadata` (`candidate_sha`, `repair_cycles_used`, `canonical_doc_id`):

| Candidate | Checks / review evidence | Blocking findings and repair history | Active owner/run | Next decision |
| --- | --- | --- | --- | --- |
| Exact version / SHA | Actual results & scope | Preserved history across returns | Actual state | Owner & resumption condition |

## Milestone return to parent

Summarize demonstrated outcome, acceptance evidence, material gaps, and next dependency decision, linking this child while keeping full logs and repair exchanges here. Completed runs or closed issues never prove milestone gate `PASS`.
