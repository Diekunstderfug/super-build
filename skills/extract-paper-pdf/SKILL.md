---
name: extract-paper-pdf
description: Extract scientific PDFs via Docling into reusable Markdown and page-provenance JSON for bounded reading and visual object verification. Use when preparing or revisiting PDF evidence; scientific critique and benchmark execution stay separate.
---

# Extract paper evidence with Docling

Prepare a faithful, reusable reading bundle without altering requested review depth.

## Select execution path

- **Reuse first**: Reuse supplied PDFs and complete existing bundles matching source SHA-256, Docling version, and material pipeline/OCR flags (new scientific questions alone need no reconversion).
- **Locate tool**: Check `docling` and its version in the worker runtime (skill binding != installed binary); see [Docling commands](references/docling-commands.md) for CLI flags, OCR/formula enrichment, model cache, and navigation.
- **Pipeline**: Default to local standard pipeline (`--no-ocr` for clean digital text; `--ocr` for scanned/mixed pages; formula enrichment only for demonstrated math gaps within the authorized scope; initial model downloads follow environment authority). If Docling/models are unavailable, report the gap and use an available PDF extractor/renderer—never attribute fallback output to Docling.

## Convert once and retain bundle

Leave the source PDF untouched; save the source checksum and settings by tool inside a fresh conversion directory, verifying completion/outputs before reuse and keeping prior valid bundles on failure. Repair bad pages/objects locally rather than reconverting all papers, logging changed flags and affected pages. Retain:
- **Markdown**: external image refs or placeholders (never inline base64).
- **Structured JSON**: page/bbox provenance kept on disk (never dumped into context).
- **Compact conversion record**: checksum file path or source ID, tool version, flags, output paths, `complete` / `partial` / `failed` status (never mark partial complete), and extraction defects.
- **Section/page index & coverage notes**: stored inside the existing evidence record (no extra report).

## Read bounded sections and verify visual objects

1. Read outline and page/object map first, then coherent section excerpts in order (covering full paper + relevant appendices/supplements for deep reviews and logging unread/inaccessible parts + limited claims; snippet search != full coverage). Keep table headers/units/footnotes and equation definitions intact; fetch truncated ranges explicitly (distinguishing trace-display truncation from model-input truncation).
2. Log concise notes with section/page/object locators; query the saved bundle on follow-ups rather than replaying raw PDFs/history, re-opening source passages only on uncertainty or changed claims.
3. Keep one extraction owner per source version, sharing paths/locators across specialists (in coordinated runs, Lead takes review + decisive refs; reviewers open source evidence as needed). Local search or Docling structural chunking suffices—build no vector/embedding service, and treat token caps as transport bounds rather than scientific scope cuts.
4. Visually check consequential figures, tables, equations, algorithms, multi-column order, units, signs, subscripts, headers, legends, and footnotes on rendered PDF pages in an image viewer (saved image files alone != visual check). Track 1-based physical PDF pages via JSON provenance separately from printed labels (Markdown line numbers are navigation aids, not citations; text proximity != figure/table linkage). Scope unresolved extraction ambiguities to affected claims—clean conversion proves neither full reading nor scientific truth.

## Return

Return bundle path, source/version, conversion status, reading coverage, decisive locators, and extraction gaps concisely, delivering scientific critique via its assigned route. Extraction/rendering are reading aids only (authorizing no repo cloning, benchmark coding, experiment runs, or agent/squad edits; preserve explicit human execution authorization separately, and claim token savings only when measured across equal-coverage reviews).
