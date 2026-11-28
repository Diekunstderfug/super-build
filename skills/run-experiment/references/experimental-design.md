# Experimental design and validity

## Match design to claim

| Claim / uncertainty | Design essentials | Invalidating trap |
| --- | --- | --- |
| Metric improvement | Matched workload, baseline, resources, window, correctness; paired inputs where valid. | Small optimized workload vs large unoptimized baseline. |
| Causal parameter effect | Control/randomize confounders, define unit, apply matched intervention. | Calling observational correlation causal. |
| Factor interaction | Cover needed cells, separate balanced cells from failed/missing ones, state interaction scale. | Inferring coupling from disconnected aggregate endpoints. |
| Behavioral correctness | Domain invariants, boundary/adversarial inputs, differential/reference oracle. | Treating clean parsing as proof of output accuracy. |
| Generalization | Representative regimes, sensitivity, env spread, held-out splits. | Extrapolating one synthetic trace to all operations. |
| Published reproduction | Original code/data/config/version & tolerance; log substitutions/deltas. | Calling a conceptual rewrite an exact reproduction. |
| Interaction utility | Representative tasks & real target-user feedback when available. | Reporting agent opinion as user validation. |

## Measurement, analysis, and review checks

Specify numerator, denominator, unit, aggregation, window (noting whether setup/reading/review time is included), population, and failed/censored-run handling (success-only numbers describe survivors, not the population). For speedups, verify workload + correctness parity, replication units, and observation independence (1,000 correlated events in 1 run != 1,000 runs); separate exploratory cuts from confirmatory tests and account for selection/multiple testing in proportion to stakes.

Inspect distributions, boundaries, interactions, failed cells (separating instrumentation bugs, code bugs, and valid negative results), and alternate exclusions/transforms. Before concluding, verify: reproducible calculations, traceable transforms, explicit untested scope, claim-within-design fit, no post-hoc cherry-picking disguised as preplanned, and robustness across reasonable metric definitions (matching rigor to prototype vs scientific-benchmark stakes).
