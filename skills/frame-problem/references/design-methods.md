# Selecting a framing method

Combine or revisit methods as understanding evolves:

| Situation | Method | Artifact / check |
| --- | --- | --- |
| Solution requested, purpose unclear | Trace concrete stakeholder task: trigger, inputs, steps, decisions, pain, workaround, target outcome. | Journey & opportunity statement separating observation from assumption. |
| Overloaded terms across roles | Build domain model with examples/counterexamples (entities, events, states, units, invariants vs code/data). | Shared glossary & state/context diagram preserving open disputes. |
| Cross-service / cross-team symptoms | Map boundaries and ownership; trace one real work unit end to end. | Candidate failure sites & measurement gaps (diagram != bottleneck proof). |
| Multiple causes fit evidence | Contrast explanations, predicted signals, pro/con evidence, and discriminating probes. | High-information probes; plausible stories stay hypotheses. |
| Premature design convergence | Compare operational, algorithmic, interface, and architectural options (including status quo / better telemetry). | Unbiased tradeoffs & open assumptions. |
| Abstract idea hard to judge | Sketch workflow/UI, enact a scenario, or run a behavioral prototype to refine need + design. | Interaction evidence naming actual evaluators. |
| Choice must survive handoff | Log decision, alternatives, rationale, evidence, consequences, reversibility, and revisit trigger. | ADR for consequential choices; task note for routine ones. |

## Divergence, convergence, and traps

Use the [Design Council Framework for Innovation](https://www.designcouncil.org.uk/resources/framework-for-innovation/) (Double Diamond: discover, define, develop, deliver, looping back when needed) as a thinking aid—never four mandatory docs or gates—paired with technical models, measurements, contracts, and ops bounds (design thinking != numerical/experimental rigor; green tests != solving the right user problem).

Guard against:
- **Premature criteria**: mark early numbers as provisional; lock decisive acceptance before adoption runs.
- **Minimal-diff fixation**: weigh lifecycle cost and ops fit, not line count—patches can entrench root causes.
- **Framework theater**: keep only artifacts aiding reasoning or handoff.
- **Endless divergence**: checkpoint learning, prune disproven branches, and weigh continuation value.
- **Fabricated consensus**: preserve real conflicts/authority; never invent interviews, metrics, or approvals.
