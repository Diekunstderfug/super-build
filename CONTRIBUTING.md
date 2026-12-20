# Contributing

Keep changes tied to a demonstrated task, learning need, or failure. Include a representative example showing why a rule, role, or method is useful. Preserve direct assignment, open inquiry, and meaningful depth.

Follow [ADR-2](docs/adr/0002-model-evaluation.md). For model-only changes, skip TDD and review decisions on contrasting scenarios. For mixed changes, apply TDD only to deterministic code behavior. Keep packaging and integrity checks. Report whether the evaluation involved a model run, an offline tool replay or a review of the instructions.

For prompts and skills, review triggers, method substance, learning checkpoints or completion conditions, authority, evidence quality, and unnecessary repetition. New profiles need a distinct responsibility or perspective that improves the work. New methods need actionable steps and judgment criteria, not headings alone. Avoid copying the shared contract into every source file. Use the [skill design guide](docs/skill-design.md).

Run `python3 -B scripts/prepare.py` after editing profiles, skills, or squad policy. Inspect the generated prompts and `bundle.json` skill inventory; `build/` is disposable and ignored. Validate skill frontmatter and relative links. For behavior changes, exercise a realistic scenario and report what was actually checked, including whether Multica dispatch was executed. Runnable checks are listed in [VALIDATION.md](VALIDATION.md).

Keep credentials, workspace identifiers, raw user conversations, execution logs, and private project examples out of contributions. Use generic or explicitly shareable evidence. Preserve source attribution when adapting external material.

Store local audit records and project-specific evidence in the ignored `obsolete/` folder. Place new documentation by the rules in the [documentation index](docs/README.md#where-new-documents-go). Follow the [publication checks](docs/guides/publication.md) before sharing a source archive or changing repository visibility.

Pilot before claiming faster or cheaper operation. Compare task outcomes and avoidable coordination using Multica’s existing run history. Prefer evidence quality and useful progress over prompt word-count targets or the fewest possible agents.
