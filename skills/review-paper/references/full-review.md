# Full critical review contract

Default contract for `"review this paper"` / `"review critically"` (narrower triage, explanation, or synthesis requests use their chosen mode; focused follow-ups need not repeat all seven sections).

Read the identifiable paper (recording version) plus relevant appendices/supplements, directly inspecting consequential figures, tables, equations, algorithms, and proofs against the source and stating unread/unavailable material + affected claims (when intended use is omitted, evaluate both research and implementation value). Check novelty against primary predecessors beyond author-selected baselines and inspect official code/configs/artifacts when available within scope (distinguishing availability, inspection, executed checks, and reproduction—without running heavy compute, installs, or deployments).

Deliver **all seven numbered sections per paper** directly in chat or issue comments. Use one comment per paper when helpful. If a document is requested, also maintain a canonical repo-tracked file or shared workspace document and cite its revision. Keep the full review in the conversation. Attach only focused figures or evidence excerpts.

Link inspected primary papers beside the claims and comparison rows they support when links are available. Identify the work and version and point to the particular section, equation, figure, table, appendix or page. For a novelty claim, show the relevant passage, assumption or step in the predecessor alongside the proposed change. If the source is unavailable, identify the precise comparison that remains unverified.

## Depth check

Headings alone fail this contract: a reader must be able to trace the mechanism (`inputs → operative steps → assumptions → worked example`), see consequential differences against **actually inspected** primary predecessor passages/objects (qualifying novelty if unread), and link every major claim and proof/guarantee check to specific evidence, inspected assumptions, unread dependencies, and concrete limits (blanket disclaimers never replace claim-level analysis; never pad for word count).

## 1. Core idea

Plain-language problem, proposed solution, main result, one concrete behavioral example (label invented toy examples illustrative), and any gap between broad motivation and the narrower problem actually solved.

## 2. What is actually new?

Closest primary predecessor(s) (retaining ties), separating author novelty claims from source-checked assessment and predating work from later developments. Pinpoint exact formulation, algorithm, assumption, or guarantee deltas (conceptual advance, engineering adaptation, combination, or empirical finding—complexity != novelty) in a compact table (never fabricate citations/findings; state exact search/access gaps):

| Work & relation / date | Mechanism | Assumptions | Guarantees / evidence | Consequential delta |
| --- | --- | --- | --- | --- |
| Reviewed paper | | | | |
| Closest predecessor (source) | | | | |

## 3. How the method works

Step-by-step mechanism (equations/pseudocode where helpful): notation, inputs/outputs, inherited vs new components, why each is needed, and how the worked example transforms state/conclusions (component lists or abstract paraphrases fail). State governing assumptions/guarantee conditions and inspect derivations/proofs—separating intuition, verified steps, assumptions, your labeled reformulations, and open gaps while preserving quantifiers, units, boundaries, and step order.

## 4. Does the evidence support the claims?

Evaluate baseline strength, implementation parity, tuning/compute/data budgets, splits/leakage, metrics, ablations, sample sizes, seeds, variability, and uncertainty as applicable (mark missing details **unreported**; judge theoretical papers on their actual claims plus any empirical assertions). Separate theory from empirical results and statistical detectability from practical significance; label major claims **established within the stated scope**, **partially supported**, or **untested** with citations/reasons (reported result != reproduction or universal guarantee; missing uncertainty bounds conclusions without disproving effects; surface contrary data, demonstrated errors, and confounders explicitly).

## 5. Limitations and failure cases

Restrictive assumptions, observed failures, plausible failure modes (labeled as hypotheses), scaling bounds, and missing checks—explaining mechanisms with citations and separating method flaws, evaluation gaps, extraction ambiguities, and code mismatches (noting when a sharper definition, reanalysis, narrower claim, or source check beats a new experiment).

## 6. Practical relevance

Implementation and reproducibility needs from inspected code/data/configs/artifacts, verified license text, dependencies, hardware/runtime/memory, and deployment constraints (reported numbers vs your estimates vs unknowns; repo presence != paper match or reproduction). **For robotics papers** (only when applicable), assess motion/dynamics bounds, collision checking, continuous execution, replanning, sensing/localization uncertainty, comm delays, sim-to-real gaps, and documented vs proposed ROS 2 / Isaac Sim integration. Tie to the user's goal (or separate research vs implementation value) without inventing a product roadmap.

## 7. Verdict

Strongest contribution, biggest weakness, and clear recommendation—**skim**, **study deeply**, **reproduce**, or **consider adopting**—tied to intended use, conditions, and qualitative confidence (research vs implementation advice may differ). Propose **exactly three prioritized experiments per paper** (ordered by uncertainty-reduction value; non-redundant; preserving negative/inconclusive outcomes):
1. **Question**: targeted claim, mechanism, or transfer assumption.
2. **Control or baseline**: comparator and matched conditions.
3. **Measurement**: observable metric/units or outcome rule.
4. **Recommendation-changing outcome**: result that strengthens, weakens, or reverses advice.

*(Proposals grant no execution permission; if empirical work was already human-authorized in this task, execute its feasible scope and report runs separately rather than requiring a new ticket.)*
