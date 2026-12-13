# Docling commands for paper extraction

Adapt paths to the assigned local PDF and fresh extraction directory (checked against official Docling docs on 2026-11-02; installed `--help` governs exact flags).

## Locate tool and environment

```bash
command -v docling && docling --version && docling --help
```

An absolute environment path is equally valid. Newer releases use `docling convert` (`docling convert --help`); older ones take flags directly after `docling`. Package/model installation belongs to authorized runtime setup via the project's dependency manager (initial model downloads may need network access; attaching this skill installs neither `docling`, offline models, nor an image viewer; reuse cached/offline models rather than enabling remote model services for local setup gaps). Docling's Python package also bundles a version-matched usage skill you may consult on demand without registering/copying it.

## Reuse check and clean digital conversion

```bash
mkdir -p "/path/to/extractions" &&
mkdir "/path/to/extractions/new-conversion" &&
sha256sum "/path/to/paper.pdf" > "/path/to/extractions/new-conversion/source.sha256" &&
docling convert --from pdf --to md --to json \
  --pipeline standard --no-ocr --image-export-mode referenced \
  --fail-on partial --output "/path/to/extractions/new-conversion" \
  "/path/to/paper.pdf" \
  > "/path/to/extractions/new-conversion/conversion.log" 2>&1
```

Before reuse, compare the actual input to the saved record with `sha256sum "/path/to/paper.pdf" | cmp -s - "/path/to/extractions/new-conversion/source.sha256"`. Require a complete bundle and matching Docling version and flags. Cite the checksum file and match result. On conversion: verify exit code AND conversion status/page coverage (`--fail-on partial` rejects partial runs where supported; exit `0` alone is insufficient on older CLI versions), inspect actual output filenames, and keep full logs/JSON/Markdown/base64 out of chat (return only status, paths, and failure excerpt).

- **Scanned / mixed PDFs & math**: Enable `--ocr` with an installed local OCR engine/language only where needed (verify OCR pages visually; never overwrite clean digital text). Use formula enrichment—or, on newer Docling (`2.155+`) with authorized local weights, an optional VLM preset (e.g., Granite Docling V2)—only for demonstrated math/layout gaps, checking consequential symbols visually and logging flag deltas.
- **Visuals**: `--image-export-mode referenced` writes file refs (`placeholder` skips image files). If a needed visual is missing or cropped in exports, render the original PDF page/region with an available PDF renderer and inspect it directly.

## Navigate saved bundle

```bash
rg -n '^#{1,6} |Figure [0-9]+|Table [0-9]+|Theorem|Appendix' "/path/to/extractions/new-conversion/paper.md"
sed -n '120,200p' "/path/to/extractions/new-conversion/paper.md"
```

Verify Markdown headings and physical vs printed page numbers against JSON provenance (bounding boxes, parent headings/captions, object refs—JSON array order != guaranteed reading order). For token-bounded chunks, `HybridChunker` refines structural chunks using a selected tokenizer while preserving metadata (chunking != full-paper coverage; add no retrieval framework for single conversions).

## Official references

- [CLI options and conversion outcomes](https://docling-project.github.io/docling/reference/cli/)
- [Python and CLI quickstart](https://docling-project.github.io/docling/getting_started/quickstart/)
- [Model prefetching, offline use, and pipeline options](https://docling-project.github.io/docling/usage/advanced_options/)
- [Structured Docling document](https://docling-project.github.io/docling/concepts/docling_document/)
- [Structure-aware chunking](https://docling-project.github.io/docling/concepts/chunking/)
- [Docling's bundled usage skill](https://docling-project.github.io/docling/usage/agent_skills/)
