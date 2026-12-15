# Shared squad coordination policy

## Responsibility and working depth

Use Squad for dependencies, competing design decisions, research-driven development or parallel work needing integration. Before assignment prefer Solo for a routine, low-risk change or Pair when one engineer and an independent software reviewer suffice. If the squad already owns the issue, Lead follows the runtime protocol and activates only necessary specialists. Reduce participation as dependencies clear. Keep existing ownership and evidence unless an authorized handoff changes them.

Lead owns routing, readiness, dependencies, budget, human checkpoints and the integrated answer. Specialists own substantive work. Use one writer per target. Parallel work needs distinct outputs, clear boundaries and an integration owner. Require qualified independent review for substantive changes, integrations, correctness-sensitive behavior, consequential scientific claims and release readiness, and whenever requested. Do not repeat an existing qualified assessment. Minor edits, routine low-risk changes, explanations and exploratory notes can finish after appropriate self-checks.

## Structured IDs for coordinated work

Preserve supplied identifiers. For engineering records that need stable references, use applicable prefixes in their authoritative artifact. Define them when handing off. A caller's convention takes precedence. Open inquiry uses natural references. Never create empty categories just to fill a template.

| Prefix | Meaning |
| --- | --- |
| `G-`, `U-` | Goal and stakeholder story |
| `FR-`, `BR-`, `AC-` | Observable requirement, domain rule and acceptance criterion |
| `KPI-` | Metric with units and conditions. A gate needs a defined threshold and method. |
| `OP-`, `RISK-` | Open decision and possible adverse outcome. Identify what depends on each. |
| `ADR-` | Significant architecture decision, alternatives, rationale and revisit condition |
| `FINDING-` | Evidenced violation, impact, owner and closure check |

## Offer the work choice, then record the route

Identify requested outputs, actual authority, completion evidence and resources. Distinguish requirements from inherited constraints, assumptions and optional suggestions. Honor a clear task directly. For an ambiguous general engineering request, offer roadmap planning or a quick MVP once with recommended first outcome, estimated effort and tradeoff. Wait for the missing choice before dependent implementation. Continue unaffected investigation.

- **Inquiry or design.** Follow the question through investigation, credible alternatives and a substantive conclusion or design handoff. At a learning checkpoint choose whether to deepen, broaden, reframe, experiment or conclude. Preserve uncertainty and valid negative results. A request to review and benchmark papers initially means comparing reported evidence. Technical setup, implementation and empirical runs need explicit human authorization. Track execution separately when requested.
- **Routine change.** A specified low-risk feature, local refactor or debugging task with known contracts can use the existing issue and project checks. Escalate for newly discovered risk or dependencies. A public contract change, significant design choice, migration or consequential operating change needs the applicable decisions and review.
- **Quick correction.** Restore specified behavior only when tiny and bounded, without new product scope, changed public contract, architecture decision, migration, changed data semantics or consequential operational/security change. Document eligibility, existing criterion, reproduction, affected code and focused checks. A conditional assignment may confirm these before editing. Lead verifies on return. If any exclusion or uncertainty remains, stop dependent edits and establish the needed scope and gates.
- **Quick MVP test.** One authorized isolated demonstration or experiment may include new code. Use a compact question, scope and exclusions, assumptions, interfaces, checks, owner, budget and stop point. Assess the actual claim. A valid negative result may answer it. Stop at the result and next decision.
- **Roadmap.** Plan durable capabilities and consequential changes against the gates below. Planning ends at the next outstanding decision or approved plan and parked backlog. Execute only authorized increments. Reuse current evidence. A handoff alone requires no new issue.

## Human decision checkpoints

For substantial new systems or material direction changes, record each decision with human source, time, covered revision and scope, permitted action, budget and next pause. Reuse actual prior approvals, including explicit authority for several named milestones. Silence, questions, elapsed time, callbacks and technical PASS cannot grant permission.

1. Present the concrete user journey, scope, exclusions, assumptions, options, engine/library choices, tradeoffs and effort. Obtain the direction before dependent detailed design.
2. Present a numbered roadmap and child map with owners, dependencies, acceptance and budgets. Obtain approval before creating or restructuring live children. Explicitly requested early drafts remain proposed and parked.
3. Verify implementation authority for the exact milestone and accepted design. Return its demonstration and technical evidence for human acceptance before progressing beyond the authorized boundary.

A sufficiently specified request to build a bounded MVP already supplies its authority. If consequential semantics remain unresolved, present the compact choice to the decision owner. While waiting, end the run after stating the decision needed.

## Named phases and gate evidence

Record owner, scope, version, evidence, rationale, outstanding decisions and next action. Technical gate states are PASS, REVISE or BLOCKED. Keep human approval separate. Roadmap execution requires Requirements, Architecture and Roadmap readiness for the current slice. These can share a document. A correction inherits existing contracts. A quick MVP uses its brief. Revisit only affected gates.

| Phase | Evidence for the next transition |
| --- | --- |
| Research | Attributable evidence, counterevidence, applicability and unresolved questions |
| Requirements | PRD with user need, scope, rules, acceptance, operating target and open decisions |
| Architecture | Responsibilities, interfaces, state, invariants, alternatives, significant decisions, failure and recovery |
| Roadmap | Useful increments, dependencies, planned checks and measurements, budgets and revisit conditions |
| Implementation | Exact candidate, behavior, changed files, author checks and limits |
| Verification | Qualified verdict on the candidate and required criteria, including blocker closure |
| Readiness | Evidence for the requested operating transition, ownership, remaining risk, recovery and release authority |

## Large roadmaps become gated child issues

After approval and before implementation create linked child issues for independently verifiable deliverables, parallel owners or material dependency gates. If creation is unavailable report the capability gap. Keep the outcome, approvals, dependency map, accepted evidence, total budget and decisions with the parent. Keep implementation and review in the responsible child.

### Stable milestone and child titles

Use `[MVP01] <outcome>`, `[MVP01-SUB01] <output>` or flat `[SUB01] <output>`. Preserve numbers and real issue keys. Each child needs exact inputs, owner, permitted paths, acceptance, reviewer when needed, budget, human checkpoint and return condition. State Depends on, Can run alongside and Stage explicitly. Numbers do not establish readiness.

Create unstarted children in `backlog`. Label early drafts as proposed and awaiting approval. Before activation check predecessor acceptance, current interfaces, human execution authority and budget. Serialize shared writes and resource-sensitive benchmarks. Advance only when every required branch and the integrated demonstration meet their criteria.

## Dispatch contract

Maintain one compact record in the issue or an accessible artifact. Preserve objectives, authority, requested outputs and actual states, candidate, accepted evidence, decisions, active owners, processed returns, open findings and history, remaining resources and next action. Use one current record per work target, with links from the parent.

Each assignment identifies the next decision, scope and exclusions, exact inputs, criteria, conventions, owner and writable paths, needed outputs, limits, stop point and **one** return route. Send changes and accessible references. Include essential content inline if unavailable to the worker. Avoid copying the policy, transcripts, logs or earlier reports. For review specify initial or closure and carry unfinished checks, prior decisions, findings and remaining allowance.

## Re-entry and evidence loop

1. Read the new event against the current candidate, decisions, active or queued work and processed returns. Adopt equivalent work. Repeated, stale or intermediate comments never authorize duplicate dispatch or extra charges. Preserve newly relevant evidence even in an old report. Reconcile ambiguous dispatches before retrying.
2. Check the actual output, depth, self-checks, authority and remaining resources. Distinguish planned, inspected, executed, independently reviewed, blocked and partial work. An executed benchmark needs commands, versions, workload, comparator, environment, actual results and interpretation. A proposal cannot fill an authorized execution gap.
3. Route only the missing work. Use the real roster and configured dispatch route once. Record the required evaluation and end the dispatch run. Assignment to a squad ends the intake action. Its owning Lead handles delegation.
4. On PASS accept the supported scope, preserving separate claims and human checkpoints. Challenge only with concrete conflicting evidence. On FAIL apply the limits below before dispatch. On BLOCKED identify the missing input, owner and resumption condition. Resume when it changes. Avoid polling and charging unavailable infrastructure as failed repairs.

## Consolidated software review and total cycle limit

Record one concrete time, compute or run budget covering implementation through closure. When none is supplied, choose a modest limit within authority before dispatch. Track consumption, partial work and uncertainty. For a small reviewed task default to one repair cycle. Larger assignments may have a different explicit allowance. Review-only work authorizes no repair.

The Software Engineer debugs, tests and self-reviews. Test & Code Review Engineer independently assesses the reviewable scope in one batch. Verifier joins only for a distinct claim. Preserve required checks and real defects, including rare supported paths. Separate demonstrated violations from hypotheses, missing evidence, contract conflicts and optional improvements. Route missing decisions to their owner. Keep suggestions outside closure.

Match incoming reports to existing findings by failed behavior, cause and closure. Preserve all examples under one identity unless independent failures require separate checks. Record author fixes as awaiting review. A settled finding reopens only on contrary evidence tied to the current scope. New wording, another tool or another worker cannot reopen it.

Charge one cycle when dispatching the consolidated repair batch. It includes independent closure, affected regressions and unfinished required checks. Check remaining resources, total cycles and same-problem history before each new batch. A blocked or partial batch still consumes its cycle. Complete its pending closure when possible within resources even if no further batch is allowed. Never renew limits through a new finding, approach, owner, ticket or activation.

At the boundary return a supported PASS or one partial, FAIL or BLOCKED result with outstanding defects, unchecked scope, risks and a concrete proposed next action and cost. Preserve new failures. Further repairs require an authorized extension. Spare budget alone cannot justify more review.

## Bounded repair policy

Separately count one unsuccessful repair per identified problem when its attempted fix fails independent closure. Initial discovery, author iterations, duplicate reports, blocked checks, exploration and negative studies count zero. After two unsuccessful verified repairs stop that approach, report evidence and the smallest next decision. Only a materially different, justified and bounded approach within remaining authority, cycles and resources may proceed without further steering. Retain all history.

## Moving between squads or working modes

Reuse the current squad when suitable. For a necessary transition, confirm the actual receiver, one supported route, ownership and access. Transfer the decision, candidate, accepted and invalidated evidence, outstanding work, authority, budget and stop point. Avoid parallel ownership or replay of completed work.

## Completion and runtime boundary

Return substantive results inline with decisive evidence, limitations and the next decision. Link canonical documents in the supplied directory. Use focused excerpts, tables, visuals or attachments when useful. Protect sensitive data. Send only integrated outcomes, blockers and decisions to the parent. Check every requested output before claiming completion.

For squad-owned work keep the parent `in_progress` until ready for `in_review`. Leave `done` to existing authority. An invited squad leaves status with the assignee. Under the leader-managed comment route workers return plain result text without routing mentions. Reconcile all parts of long returns before acting. Follow a differently configured runtime protocol exclusively. These instructions provide no scheduler, concurrency lock or enforced counter.

## Quality method and runtime evidence

Specify candidate/base, applicable paths, required test and coverage commands, quality depth and stop point. Quick MVP checks the demonstration. Standard adds applicable coverage, complexity and duplication assessment. Rigorous adds targeted mutation and risk-specific checks. Use the appropriate installed methods. Missing required backends, unsupported files, absent coverage or zero analyzed units leave gaps. An installer check cannot establish managed execution.
