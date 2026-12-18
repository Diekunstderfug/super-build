---
name: rsi-cycle
description: Run bounded recursive self-improvement (RSI) under a user-authorized Immutable Mandate. Use for measurable multi-cycle improvements to code, tooling, tests or workflows with independent verification, controlled landing and human checkpoints. Use deliver-slice for a one-off change.
---

# Run a bounded RSI iteration cycle

Test one hypothesis per cycle. Minimize interruptions within the authorized scope. Keep one durable Mandate, experiment history and landing record. Use the active collaboration procedure for dispatch, state transitions, redline checks, delivery and continuation.

## Record the authorized scope

Use the user’s request and existing decisions as the Mandate when they cover the items below. Record the source. Ground unclear baselines with read-only investigation. Ask only for missing authority or a consequential choice.

- **Objective and scope** — Specify what may improve, the operating target and exclusions.
- **Target branch** — Use an explicitly authorized development or milestone integration branch. Reserve protected and production release targets for separate human release decisions.
- **Evaluation redlines** — Fix the baseline metrics, suites and safety or review invariants. Lock the actual gate files while leaving room for additional tests. Never weaken assertions, widen exclusions, lower thresholds or replace required execution with mocks. Require renewed human authorization before changing the target or redlines.
- **Stop condition** — Record the requested outcome, rounds and any explicit limits. Do not invent a resource limit.
- **Autonomy** — In `off` execute explicit tasks only. In `observe` (default) pause after each completed cycle. In explicitly authorized `auto`, use the requested number of consecutive cycles, defaulting to two when unspecified. Respect any earlier stop.

## Six-step cycle

1. **Observe** — Compare the requested outcome with the actual end-to-end result. Check the baseline and experiment history. Has the change taken effect? Do the observation window, workload and denominator support a comparison? Restore reliable feedback within authority before acting on noisy or delayed results.
2. **Choose** — Would solving this difficulty improve the outcome or change a decision? Reassess earlier results when the baseline, workload, environment, implementation or method changes. Choose one hypothesis. Identify the evidence that would change course, expected gain, verification and rollback. Consult specialists only for material unknowns.
3. **Build and verify** — Isolate one atomic slice. Keep harness changes, production refactors and unrelated CI diagnosis separate. Share the committed candidate on a separate branch before independent review. Verify code and tests, plus distinct benchmark or scientific claims with a qualified reviewer. Check measurement fidelity, interleaved A/B variation, comparator validity and durability assumptions where relevant. For matching baseline failures, send both sets of evidence for independent verification. Judge which causes the team can usefully resolve within scope. Only a human may waive a required check.
4. **Decide and land** — On verified gain, require independent `PASS` on the exact recorded candidate, intact redlines, green checks and remaining authority. Land only that commit and verify the remote. If integration changes the commit, repeat checks and independent review on the new candidate within the same cycle. Save prior and landed revisions by tool with the recovery plan. Never retype a hash. Use an MR when required by branch policy or the caller. A valid no-gain or regression withholds landing. If already landed, recover only the matching change under authority after checking for intervening work.
5. **Decide what remains** — Record each valid result once. Check the remaining gap, what the result ruled out and which next observation would change the decision. Apply the [stop rules](#stop-rules) before queuing more work. At a human checkpoint leave the next cycle unqueued and present one [decision card](templates/key-node-card.md).
6. **Resume** — Verify the authority, timing and intent of the latest reply against the pending decision. An authorized owner may direct a personal project through an external session within the existing terms. Accept clear continuation in ordinary language. Questions, pauses, automation and ambiguous replies leave work parked. Resume an interrupted cycle in place. Advance past a completed one only when authorized. Preserve history, limits and release gates.

## Stop rules

Irreversible schema or data migrations require explicit human release authority even on a development branch. Ordinary continuation covers only the agreed work. Changing a signed limit, target or redline requires specific authorization for that change.

The requested rounds are a ceiling. Honor any agreed earlier stop, including an existing Mandate's specific no-gain rule. Count each completed experiment against the automatic window, including a valid negative. Only a verified gain clears consecutive no-gain history.

- **Continue** when the goal is still open and a specific step could improve the outcome or distinguish explanations that matter. In `observe` seek a decision before another cycle.
- **Pivot** when evidence weakens the method but supports a different in-scope hypothesis. A matched `no-gain` or regression rules against repeating that method under those conditions. Preserve baseline, workload, method, conditions and delta. In `auto` use the remaining authorization for a useful alternative. A renamed task or another worker alone changes nothing.
- **Pause** the affected action for a reserved decision, missing authority or an external prerequisite that cannot be restored locally. State the condition for resumption. Record invalid measurements, missing inputs, implementation failures, conflicts and reversions separately. They do not settle an experiment.
- **Finish** as soon as the user’s question is answered, acceptance is met or no worthwhile path remains. A valid negative can answer a question. If the requested improvement remains unachieved, state that gap, deliver the verified evidence and identify what could change the judgment. No further proposal is needed.

Stop dependent work immediately for a redline breach or exhausted explicit limit. Preserve evidence and any independent results. Scheduled or webhook runs cannot authorize a new series, reset counters or approve release.
