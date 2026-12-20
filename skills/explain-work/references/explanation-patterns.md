# Patterns for explaining work

Select only patterns aiding the reader's question (choices, not mandatory ordered sections).

## Quick engineering rundown

Answer in plain prose: what changed, why it matters, what evidence backs it, and any decision-relevant limit—using only actual task evidence (state if untested or proposed; never inflate a small fix into an adoption/readiness claim).
> *Example*: The preview now escapes angle brackets before rendering so literal titles never inject markup. Unit tests cover escaping; browser rendering and saved-file output remain unchecked.

## Technical design walkthrough

Trace one representative input across the caller-facing contract: required input, key internal transformation, return value, and governing error/ordering rule (emphasize what callers can rely on, not file/layer counts). Contrast one real tradeoff under actual constraints (e.g., fast local check vs consistent shared validator), stating guaranteed behavior vs accepted cost—labeling proposed designs and their still-needed validation clearly, and never treating a summary as independent verification.

## Product or project fit

Check each link's evidence boundary without skipping steps (e.g., note retrieval proves search works, not faster study or retention, without demanding a user study unless learning impact is in scope):

| Link | Question | Evidence boundary |
| --- | --- | --- |
| Need → capability | Who has the problem and what changes for them? | State assumed vs observed stakeholder need. |
| Capability → workflow | Which action, delay, error, or choice shifts? | Inspectable or testable in built code. |
| Workflow → outcome | Why should that shift improve the goal? | Hypothesis until empirically evaluated. |
| Outcome → adoption | Under what operating conditions is it worth running? | Local tests != ops fit or user adoption. |

## Optional teaching & inconclusive results

- **Teaching** — Start with a concrete mechanism from the reader's context before introducing shorthand. Explain where any analogy breaks down. If the reader wants practice, offer one optional application. Use their reply to locate the step that needs clarification and change the example accordingly. If they think a rejected input was saved, trace that input to the rejection point and compare the stored state before and after. Answer directly when they prefer. Avoid unrequested course files, repeated quizzes and claims of mastery.
- **Inconclusive / negative results**: Separate question, observed evidence, open uncertainty, and current decision impact—preserving valid negative findings instead of inventing benefits, requirements, or extra loops.
