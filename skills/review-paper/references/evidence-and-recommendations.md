# Evidence, critique, and recommendations

## Claim-evidence-baseline matrix

Log one row per distinct material claim (e.g., split `"faster and safer"` into speed + safety) in [the claim ledger](../assets/claim-ledger.md), pairing **evidential basis** with a separate **support judgment** (**established within the stated scope**, **partially supported**, or **untested**—where `untested` marks an evidence gap, not falsity, and contrary evidence/errors are stated explicitly):

| Basis | Establishes | Overreach to reject |
| --- | --- | --- |
| Formal argument | Property under checked definitions & assumptions. | Treating idealized theorem assumptions as field truth. |
| Reported experiment | Observation under the paper's exact setup. | Universal superiority, uncontrolled causality, or reproduction. |
| Ablation / intervention | Component effect under tested controls. | Extrapolating across untested interactions/workloads. |
| Example / demo | Single-case feasibility or illustration. | Reliability, statistical generality, or worst-case bounds. |
| Reviewer calculation | Derived number from stated inputs/assumptions. | Presenting derived math as a new empirical measurement. |
| Local reproduction | Executed run with logged code/data/config & parity rules. | Calling partial/failed runs confirmation or automatic refutation. |

## Comparison fairness, novelty, and optional code inspection

- **Comparisons & stats**: Check baseline version, task, workload/dataset, metric/unit/aggregation (selected-example vs corpus accuracy; measured vs input-estimated cost), constraints, compute/tuning parity, hardware/parallelism/warm-up, seeds/repeats, failure/timeout handling, error-bar meaning (never eyeball `p`-values from plots), leakage, selection bias, dependence, missingness, and exploratory-vs-confirmatory data reuse.
- **Primary-source novelty**: Search beyond author baselines into original papers/backward citations (keeping tied predecessors; separating predating priority from later improvements that affect current utility) to populate [full-review.md](full-review.md)'s comparison table, scoping claims (`"among examined methods"`, `"under this workload"`) and logging any access gaps.
- **Code/artifact inspection**: Default reviews use paper-reported setup/artifact refs without cloning or running repos. When the human explicitly requests code inspection, check entrypoints, defaults, preprocessing, versions, result files, and actual `LICENSE` text against the paper—never running README commands, installing packages, or spending compute without explicit human execution authority.

## Constructive critique, recommendations, and authorized execution

- **Falsifiable critique**: State affected claim, locator, mechanism, impact, and resolution (observed error vs open question vs optional polish)—matching the remedy (sharper definition, source check, reanalysis, narrower scope, or targeted test; e.g., clean-page Table 3 vs unreadable low-res scans in Appendix B → bound claim to clean pages rather than counting omitted scans as correct).
- **Proportional advice**: Full reviews include a verdict + three prioritized experiments per [full-review.md](full-review.md); narrower modes advise when helpful (read more, retain idea, compare, bounded trial, adapt, or decline), stating **action & rationale**, **applicability/mismatches**, **inspected limits** (no undefined numeric confidence), and **change-of-mind evidence** (e.g., evaluate the paper's spelling corrector on held-out fictional catalog entries matching its target error class; unfamiliar names remain untested; compare accuracy and unwanted edits against the current baseline before adopting).
- **Human-authorized runs**: Deliver paper-reported comparisons first, then propose scope, comparator, workload, known resource constraints, and expected output for human approval (reusing clear existing execution requests; `"benchmark"` in a review prompt or agent proposals != authorization). Once authorized, specify target (`exact reproduction` / `replication` / `transfer`), carry claim/locator/baseline/controls/config/explicit limits/failure rules, and track run completion separately from the review (durable raw results + validation; log unrun cases + blockers as partial execution rather than completed benchmarks, and never count smoke checks/proposals as reproductions; route high-stakes adoption claims to independent verification—neither reviews nor benchmarks certify live industrial readiness). Preserve rival accounts and negative outcomes in handoffs: exploratory runs generate hypotheses while confirmatory thresholds lock before inspecting confirming results, the receiving engineer/analyst may refine executable design with the reviewer, and provisional exploratory interpretations need not block the conversation.
