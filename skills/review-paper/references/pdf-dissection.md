# PDF dissection and source integrity

Use when working from PDFs or derived bundles to preserve layout, math, tables, and visual truth.

## Establish source identity and page map

Verify title, authors, DOI/arXiv ID, version/date, origin, and page count from title/landing pages (PDF metadata lags); save SHA-256 checksums of local originals to a file for durable reviews and keep OCR/repaired copies separate. Map **1-based physical PDF pages** to **printed labels** explicitly (offsets shift across covers, proceedings, and appendices; convert 0-based tool indices; cite `"PDF p. 5, printed p. 4, Algorithm 1"` where needed, or note unpaginated HTML):

| Physical PDF page (1-based) | Printed label | Content |
| --- | --- | --- |
| 1 / 5 / 12 | unnumbered / 4 / A-1 | Title & abstract / Algorithm 1 / Supplement |

## Two complementary views

Prefer `extract-paper-pdf` (Docling) when bound and installed, reusing valid bundles and reading bounded sections with provenance. When Docling is absent, use an available extractor + page renderer without duplicating already valid conversions:

```bash
pdfinfo "/path/to/paper.pdf" && sha256sum "/path/to/paper.pdf" > "/path/to/work/paper.sha256"
pdftotext -layout "/path/to/paper.pdf" "/path/to/work/paper-layout.txt"
pdftoppm -f 5 -l 5 -r 160 -png "/path/to/paper.pdf" "/path/to/work/paper-page"
```

Use text for search/locators and **actually view rendered page images** to verify reading order and visual objects (saving PNGs without viewing != inspection; cover full paper + supplements/proofs in deep review, or label sampled triage reads).

## Symptom routing

| Symptom | Action | Preserve |
| --- | --- | --- |
| Interleaved columns / captions | View page image; run block/column crop extraction. | Page locator & true reading order. |
| Missing/garbled scan text | Run local OCR on a copy (matching language); check key terms/numbers visually. | OCR tool, pages, remaining uncertainty. |
| Flattened table numbers | Use table-aware extractor/crop + compare against page image. | Header hierarchy, units, caption, footnotes, merges. |
| Dropped math signs/subscripts/quantifiers | View zoomed page + definitions (or legitimate source TeX/HTML). | Verified formula & unresolved symbols. |
| Cropped axes/legend/caption | Re-crop wider or inspect full page before interpreting. | Scales, units, legend, caption, error-bar meaning. |
| Missing supplement / code | Review accessible paper; bound dependent claims. | Exact missing artifact & limited claims. |

*(Never OCR clean digital text unnecessarily, assume clean prose implies accurate tables/math, or hide cross-tool discrepancies.)*

## Scientific object checks & local uncertainty

- **Figures**: Axes, log/truncated scales, normalization, curve type (measured/simulated/theoretical), error bars, cherry-picked examples; label visual reads approximate (seek tables/data for exact numbers).
- **Tables**: Units, `n`, direction, dashes/timeouts vs `0`, bold meaning (best vs significant vs emphasis); never average incomparable workloads or invent raw rows from means.
- **Equations & algorithms**: Symbol domains/units/initial conditions, quantifiers, pseudocode-to-claim link, small + boundary trace (illustrative trace != theorem proof or benchmark).
- **Proofs**: Check full implication chains, quantifiers, regularity/feasibility assumptions, boundary cases, and PDF symbols—separating verified steps, uninspected cited lemmas, intuitive sketches, and gaps.
- **Appendices & supplements**: Check qualifying exclusions, proofs, hyperparameters (appendix-only != missing assumption), and code/data version match.
- **Actionable ambiguity**: Log `object + locator + attempted read + bounded impact` (e.g., `"Table 2, PDF p. 8: scan blurs 0.8 vs 0.6 for B; B-vs-C rank unresolved; method text unaffected"`) alongside reusable source/page maps rather than dumping every page image.
