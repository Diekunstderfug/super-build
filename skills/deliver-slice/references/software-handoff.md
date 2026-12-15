## When handing off software for review

Use the existing task or conversation. For an initial review, agree on supported behavior, exclusions, required checks and exact base → candidate. For closure, carry the reviewed → repaired change, open findings with their checks, prior decisions and unfinished coverage. Include the remaining resources, stop point and one return route. Use an authorized handoff only. A missing route leaves independent review pending.

Report real failures even on rare supported paths. A failing example or a decisive trace from a supported input to a wrong result can establish a defect. Name the violated obligation, location, impact and observable closure. Keep hypotheses, missing evidence, contract choices and optional improvements separate. Preserve required checks and project protections. For extra work, ask which live uncertainty it settles and what decision could change.

Match reports by violated behavior, cause and closure. A test failure, tool warning and review comment can describe one defect. Keep one identity and all relevant examples. Separate problems that can fail independently. Record a proposed fix as awaiting review. Only independent closure evidence settles it. Reopen a settled finding under its original identity only with new evidence that contradicts the decision. Explain what changed.

Return the candidate, changed findings, checked and unchecked scope, evidence and decision. Use an existing revision or the actual patch for identity. Add digests only where they serve an integrity or reuse decision. Reuse unaffected results with their original scope. Repeated or stale comments cannot change the current verdict by themselves. When the agreed scope passes, say so and finish. Zero findings is a valid review.
