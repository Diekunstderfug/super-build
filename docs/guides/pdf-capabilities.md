# Paper review and PDF capabilities

Paper Reviewer pairs a scientific reading method with PDF tools. The method, review modes and output contract live in [review-paper](../../skills/review-paper/SKILL.md); extraction lives in [extract-paper-pdf](../../skills/extract-paper-pdf/SKILL.md). This page covers what to install in the worker runtime and how to check it.

Binding a skill installs no tools and does not prove that a remote Multica worker can read or render a PDF. Skills are Markdown; Python libraries, CLIs, models and image viewers are runtime dependencies you provide.

## Recommended configuration

Equip Paper Reviewer with:

1. **`review-paper`** for scientific reading, novelty checks and critique.
2. **`extract-paper-pdf` plus Docling in the runtime**, a PDF renderer and a vision-capable viewer for visual checks. Without Docling the skill falls back to whatever extractor and renderer are available.
3. **Primary-source browsing** when novelty, baselines, access or recency need external checks.
4. **Extra tools matched to the workload**: OCR for scans, table-aware parsers for numerical comparisons, structured parsers for paper collections.

## Actual skill options

External skills are linked here, never bundled or auto-installed.

| Option | Capability | Recommendation and boundary |
| --- | --- | --- |
| **This repository: `review-paper`** | Scientific critique, PDF evidence checks, comparisons, empirical handoffs. | Bind with the full folder (references and template). |
| **This repository: `extract-paper-pdf`** | Docling conversion with page provenance and reuse. | Bound alongside `review-paper` in `scripts/catalog.py`. Docling and its models are runtime setup, not part of the research pack. |
| **OpenAI curated `pdf` skill** | Reading, rendering, visual checks, creation and extraction. | Candidate for Codex-compatible runtimes once its dependencies are verified. Apache-2.0. [Source](https://github.com/openai/skills/tree/main/skills/.curated/pdf), [license](https://github.com/openai/skills/blob/main/skills/.curated/pdf/LICENSE.txt). |
| **Platform-provided Codex PDF skill** | Page rendering, text/table inspection, authoring, forms. | Use where supplied. Presence in one Codex session proves neither Multica worker availability nor identity with the public curated skill. |
| **Docling `docling` usage skill** | Routes Docling conversion, extraction and export tasks. | Optional for difficult PDFs or corpora. Ships in Docling's Python package; register it manually where the runtime does not discover it. [Documentation](https://docling-project.github.io/docling/usage/agent_skills/). |
| **Anthropic `pdf` skill** | Processing, text/table extraction, OCR. | Only inside permitted Claude environments. Proprietary license with redistribution limits: never copy it into this MIT repo. [Source](https://github.com/anthropics/skills/tree/main/skills/pdf), [license](https://github.com/anthropics/skills/blob/main/skills/pdf/LICENSE.txt). |

## Tool capabilities to select when needed

| Tool | When it earns its place | Limits |
| --- | --- | --- |
| [Poppler](https://poppler.freedesktop.org/) | Page metadata, searchable text, page rendering. | Extracted text may lose layout; check critical objects visually. |
| [pdfplumber](https://github.com/jsvine/pdfplumber) | Text geometry, cropping, tables in machine-generated PDFs. | No OCR. Check cells, headers and footnotes against rendered pages. |
| [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/) | Rendering, text regions and image extraction in one library. | AGPL or commercial [license](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright): review before embedding or distributing. |
| [OCRmyPDF](https://ocrmypdf.readthedocs.io/en/latest/) | Scanned or mixed PDFs. | Keep the original. OCR text is derived; verify consequential values, signs and notation visually. |
| [Docling](https://docling-project.github.io/docling/) | Layout-aware conversion and table/figure export for complex PDFs or corpora. | Validate on representative papers and log models and flags. Formulas and tables are not guaranteed exact. |
| [GROBID](https://grobid.readthedocs.io/en/latest/Introduction/) | Bibliography, references and citation contexts across collections. | Navigation aid, not scientific review. |

Match tools to the workload rather than minimizing their number. A scanned math paper may need OCR, high-resolution rendering and manual transcription; a clean digital PDF often needs only extraction and page inspection.

## Check the configured worker before relying on it

Test the actual runtime on representative PDFs:

- **Digital, multi-column paper:** locate a claim, keep reading order, inspect the supporting figure or table with its caption, and cite physical and printed page numbers correctly.
- **Scanned or mixed PDF:** identify extraction uncertainty, use OCR only where needed, visually verify a consequential value or symbol, and keep the original.
- **Equation- or appendix-dependent paper:** explain assumptions and mechanism, trace the appendix, and keep explanation separate from proof checking or reproduction.
- **Cross-paper comparison:** refuse a shared leaderboard when metrics or workloads differ, explain why, and offer a fair comparison route.
- **Exploratory follow-up:** reuse the paper map and pursue the question without forcing an implementation plan.

Log tool versions, inspected pages and objects, remaining uncertainty, and whether the run was a configuration check or a scientific evaluation.

This guide was written without installing external skills, changing live Multica agents or benchmarking real papers. External links were checked on 2026-10-29; recheck them when pinning versions.
