---
name: extract-paper-pdf
description: Use Docling to extract scientific PDFs into reusable Markdown and structured JSON for paper review, preserving page provenance and reducing repeated raw-text reads. Apply when preparing or revisiting PDF evidence; scientific critique and benchmark execution remain separate tasks.
---

# Extract paper evidence with Docling

Prepare a faithful, reusable reading bundle. Docling is the extraction tool; this skill governs source identity, reuse, bounded reading, and extraction verification without altering requested scientific review depth.

## Choose the execution path

- Reuse supplied local papers and valid existing extractions matching source SHA-256, Docling version, and material pipeline/OCR options before re-downloading or re-converting (a new scientific question alone requires no reconversion).
- Locate Docling in the worker environment and record its version—a registered skill is not an installed tool. Consult [Docling commands](references/docling-commands.md) for CLI invocation, OCR/formula enrichment flags, model caching, and navigation commands.
- Prefer local standard-pipeline conversion (`--no-ocr` for clean digital text; OCR for scanned/mixed pages; formula enrichment only for a demonstrated math gap within budget). Model files may require an initial download under environment authority. If Docling or its models are unavailable, state the capability gap and use an available PDF extractor/renderer—never attribute fallback output to Docling.

## Convert once and retain the bundle

Keep the original PDF unchanged; write each new conversion into a fresh project subdirectory keyed by source SHA-256 and settings, checking completion and required outputs before reuse and preserving any prior valid extraction if conversion fails. Prefer focused repair of a bad object/page over restarting all papers, keeping changed settings and affected pages identifiable. Retain:
- **Markdown** for reading/search with external image references or placeholders (never inline base64 payloads).
- **Structured JSON** with page/bounding-box provenance kept on disk (never printed into context).
- **Compact conversion record**: source hash/identity, tool version, options, output paths, completion/partial/failure status (never mark partial complete), and extraction problems.
- **Section/page index & coverage notes** inside the existing evidence record rather than creating an extra report.

## Read with bounded context and check consequential objects

1. Inspect the outline and page/object map, then read coherent section-sized excerpts in document order (covering the full paper and relevant appendices/supplements for deep reviews, recording unread/inaccessible portions and limited conclusions; passage retrieval alone does not establish full coverage). Keep table headings/units/footnotes and equation definitions intact; if output truncates, fetch the missing range explicitly, distinguishing a shortened trace display from truncated model input.
2. Record concise notes with exact section/page/object locations; on follow-ups, query the saved bundle instead of replaying the PDF or full history, revisiting source passages only for specific uncertainty or changed claims.
3. Keep one accountable extraction owner per source version, sharing paths, identity, and locations with other specialists (Lead takes the review and decisive refs; independent reviewers open original evidence as needed). Docling structure-aware chunking or ordinary local search suffices without building embeddings or a vector service; treat token limits as transport bounds rather than scientific boundaries.
4. Visually verify consequential figures, tables, equations, algorithms, multi-column reading order, units, signs, subscripts, headers, legends, and footnotes against rendered PDF pages using an image-capable viewer (saved images alone are not visual inspection). Derive physical PDF pages from JSON provenance separately from printed labels (Markdown line numbers are navigation aids, not PDF citations; text proximity never proves figure/table association). Keep unresolved extraction ambiguities scoped to the affected claim—clean conversion proves neither full reading nor scientific correctness.

## Return

Return bundle location, source/version, conversion status, reading coverage, decisive evidence locations, and extraction gaps, keeping diagnostics short and delivering scientific review via its assigned route. PDF conversion/rendering are reading aids only: this skill authorizes no implementation cloning, benchmark coding, experiment runs, or agent/squad config changes; preserve any explicit human execution authorization separately, and report token savings only when measured on comparable reviews with equal coverage.
