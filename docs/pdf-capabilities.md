# Paper review and PDF capabilities

Paper Reviewer pairs a scientific reading method with PDF inspection tools: mechanism reconstruction, evidence critique, primary-literature comparison, and conditional recommendations require scientific judgment beyond format conversion.

The [review-paper skill](../skills/review-paper/SKILL.md) covers triage, focused explanation, deep review, and multi-paper synthesis—defaulting ordinary `"review this paper"` requests to a full **seven-section critical review** with **exactly three prioritized experiment proposals** per paper unless explicitly narrowed. Supporting resources include [PDF dissection](../skills/review-paper/references/pdf-dissection.md), [claim and baseline analysis](../skills/review-paper/references/evidence-and-recommendations.md), and [the claim ledger](../skills/review-paper/assets/claim-ledger.md). Open exploration is valid, intended use is optional, and experiment proposals or `"review and benchmark"` prompts never authorize running code or adopting the method without explicit human execution approval.

## Recommended configuration

Equip Paper Reviewer with:

1. **`review-paper`** for scientific reading, novelty checks, and critique.
2. **`extract-paper-pdf` plus runtime Docling** for reusable Markdown/JSON conversion with page provenance, paired with a PDF renderer and vision-capable viewer for direct visual checks (falling back to an available extractor/renderer when Docling is absent).
3. **Primary-source browsing** when novelty, baselines, access, or recency require external verification.
4. **Workload-matched extraction tools**—OCR for scans, table-aware parsers for numerical comparisons, or structured parsers for paper collections.

Skills are Markdown instruction packages, whereas Python libraries, CLIs, models, and image viewers are runtime dependencies: binding a skill neither installs tools nor proves a remote Multica worker can read or render the PDF.

## Actual skill options

| Option | Useful capability | Recommendation and boundary |
| --- | --- | --- |
| **This repository: `review-paper`** | Scientific critique, PDF evidence checks, comparisons, conditional recommendations, empirical handoffs. | Bind to Paper Reviewer with full folder (references + template); portable and vendor-neutral. |
| **This repository: [`extract-paper-pdf`](../skills/extract-paper-pdf/SKILL.md)** | Docling conversion, hash/settings reuse, bounded reading, page provenance, extraction checks. | Bound alongside `review-paper`; Markdown packaged locally while Docling/models stay runtime setup; preserves deep-review coverage without authorizing benchmarks. |
| **OpenAI curated `pdf` skill** | PDF reading, rendering, visual checks, and creation/extraction workflows. | Public candidate for Codex-compatible runtimes; pair with `review-paper` after verifying runtime dependencies. Apache-2.0 licensed (separate from this repo's MIT). [Skill source](https://github.com/openai/skills/tree/main/skills/.curated/pdf), [license](https://github.com/openai/skills/blob/main/skills/.curated/pdf/LICENSE.txt). |
| **Platform-provided Codex PDF skill** | Local page rendering, text/table inspection, PDF authoring, and forms. | Use where platform-supplied; presence in one Codex session neither proves Multica worker availability nor byte-identity with the public curated skill. |
| **Docling `docling` usage skill** | Routes Docling conversion, extraction, and export tasks to references. | Optional for difficult PDFs/corpora; bundled in Docling's Python package with manual registration for runtimes that do not auto-discover it (distinct from the CLI dependency). [Official skill documentation](https://docling-project.github.io/docling/usage/agent_skills/). |
| **Anthropic `pdf` skill** | PDF processing, text/table extraction, and OCR workflows. | Option inside permitted Claude environments—never copy into this MIT repo (proprietary skill license with redistribution restrictions; verify terms + availability). [Skill source](https://github.com/anthropics/skills/tree/main/skills/pdf), [skill license](https://github.com/anthropics/skills/blob/main/skills/pdf/LICENSE.txt). |

External skills are linked (never bundled or auto-installed), and live Multica quality requires pilot verification. Locally, `extract-paper-pdf` binds to Paper Reviewer and drives Docling's CLI without executable archive scripts—reusing conversions by source SHA-256 and settings, reading Markdown in bounded sections while keeping JSON/images on disk, and tracking conversion status separately from reading coverage (without adding Docling to the pinned research pack or mutating live Multica objects).

## Tool capabilities to select when needed

| Tool or library | When it earns its place | Limits and review obligation |
| --- | --- | --- |
| **Poppler utilities** | Page metadata, searchable text extraction, page rendering for visual checks. | Renderer does not interpret images and extracted text may lose layout; verify critical objects visually. [Poppler project](https://poppler.freedesktop.org/). |
| **pdfplumber** | Text geometry, region cropping, and table extraction on machine-generated PDFs. | Best on machine-generated PDFs with no built-in OCR; verify cells, headers, and footnotes against rendered pages. [Project documentation](https://github.com/jsvine/pdfplumber). |
| **PyMuPDF** | Page rendering, text regions, image extraction, and inspection in one library. | Optional alternative; review AGPL/commercial licensing before embedding or distributing. [Documentation](https://pymupdf.readthedocs.io/en/latest/), [license information](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright). |
| **OCRmyPDF** | Scanned or mixed PDFs needing searchable OCR text. | Retain original PDF; treat OCR as derived text and visually verify consequential values, signs, and notation. [Official documentation](https://ocrmypdf.readthedocs.io/en/latest/). |
| **Docling** | Layout-aware structured conversion and table/figure export for complex PDFs or corpora. | Validate pipeline on representative papers and log models/flags; never assume every formula/table is exact. [Official documentation](https://docling-project.github.io/docling/). |
| **GROBID** | Scholarly structure, bibliography, references, and citation contexts across collections. | Aids corpus navigation/linking, not critical scientific review or guaranteed interpretation. [Official introduction](https://grobid.readthedocs.io/en/latest/Introduction/). |

Start with installed runtime tools and add capabilities by workload: scanned math papers may justify OCR, high-resolution rendering, and careful manual transcription, whereas clean digital PDFs often need only extraction plus page inspection (match workload rather than minimizing tool count).

## What the agent should produce

Focused explanations deliver a faithful mechanism walkthrough, worked example, and exact source locators. Deep reviews cover the full paper and relevant supplements across all seven sections, a compact closest-prior-work comparison, qualified claim judgments, and three prioritized experiments specifying question, control/baseline, measurement, and recommendation-changing outcome. Syntheses align formulations and evaluation setups before ranking, keeping scientifically useful unknowns open and bounding conclusions on missing evidence rather than inventing numbers or locators (citing workspace artifacts via inline code paths, never clickable `file://` links, and using `--attachment` or `multica attachment upload` with `--allow-external-file` outside task `CWD` only for focused extracts).

Tie recommendations to conditions and change-of-mind evidence: idealized theorems do not guarantee physical behavior, promising benchmarks justify transfer experiments rather than production rollout, and narrower or exploratory modes require no fixed section or experiment count.

## Check the configured worker before relying on it

Verify actual runtime capability on representative PDFs rather than trusting skill import alone:

- **Digital, multi-column paper:** locate a claim, preserve reading order, inspect the supporting figure/table and caption, and cite physical and printed page numbering correctly.
- **Scanned or mixed PDF:** identify extraction uncertainty; use OCR only where needed; visually verify a consequential value or symbol and keep the original available.
- **Equation/appendix-dependent paper:** explain the assumptions and mechanism, trace the supporting appendix, and distinguish explanation from proof verification or reproduction.
- **Cross-paper comparison:** refuse an unsupported shared leaderboard when metrics or workloads differ; explain the differences and offer a fair comparison route.
- **Exploratory follow-up:** reuse the paper map, pursue a worthwhile question, and avoid forcing an implementation plan when the user is seeking understanding.

Log installed tool versions, inspected pages/objects, remaining uncertainty, and whether the run was a configuration check or scientific evaluation. No external skills were installed, no live Multica agents were modified, and no real-paper benchmark was executed in authoring this guide; external source links were checked on 2026-10-29 and should be re-verified when pinning versions.
