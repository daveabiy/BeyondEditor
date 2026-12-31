---
name: beyondeditor-pdf-to-tex
description: Use when converting a PDF into an editable LaTeX project with BeyondEditor, choosing import modes and figure options, diagnosing missing assets, font mismatch, or sandbox failures, or running the optional AI fidelity review.
---

# PDF to LaTeX conversion

Convert a PDF into an editable LaTeX project that stays under the user's control.
Prefer deterministic local extraction; use model review only when the user opts in.
Read `beyondeditor/pdf_import/KNOWN_LIMITATIONS.md` before chasing a fidelity gap —
many approximations are documented and accepted, not bugs to overfit.

## Prerequisites

- Poppler utilities: `pdfinfo`, `pdftotext`, `pdftoppm`, `pdfimages`, `pdffonts`.
- TeX Live (`pdflatex`) or tectonic for compiling the generated project.
- util-linux (`prlimit`) and bubblewrap (`bwrap`) for the import sandbox.
- `.venv/bin/python` on Linux; verify it is the running backend's interpreter.

Diagnose missing tools with the `beyondeditor-setup` skill and
`.venv/bin/python -m beyondeditor.doctor --project <demo-copy>`. Do not disable
PDF/TeX isolation to make a probe pass.

## Runbook

1. **Inspect.** Upload via `POST /api/pdf_import/inspect` (raw `application/pdf`
   body, `title` query param) or use **Project → Import PDF → Inspect PDF**.
   The response reports pages, image pages, fonts, page size, tagging and form
   fields. Decide mode from this evidence, not from the filename.
2. **Configure.** Choose profile (`article`, `thesis`, `book`, `report`), mode
   (`semantic` default, `style`, `layout`, `selective`), columns, page range, and
   figure handling (`extract` default, `page-images`, `off`).
3. **Convert.** `POST /api/pdf_import/convert` with `{id, title, profile, mode,
   pages, columns, figures, review}`. One conversion runs at a time
   (`_PDF_IMPORT_WORKER`); a second request gets HTTP 409.
4. **Open and compile.** The project lands in
   `~/.beyondeditor/pdf-imports/<id>/project/` with `main.tex`, `sections/`,
   `assets/` and `source-map.json`. Open it as the project root and compile with
   the regular PDF pane; `TEXINPUTS` from `latex_repair._tex_search_dirs` covers
   the project root so `assets/*.png` resolve.
5. **Compare.** Check numbers, symbols, column order and figures against the
   original. The report's page links and diagnostics list detected issues.

Limits: unencrypted PDFs up to 48 MiB and 500 pages, 120 s export timeout.
Scans and pages with no extractable text are preserved as page images.

## Failure signatures

- **Missing assets in compile** (`! LaTeX Error: File 'assets/...' not found`):
  the project was not opened as root, or the wrapper compiled from the build
  directory. Reopen the project root; check `latex_repair._tex_search_dirs`.
- **Font mismatch** (Computer Modern output from a Times PDF): compare
  `pdffonts source.pdf` against the preamble emitted by `_font_plan` in
  `pipeline.py`. Unmatched families fall back to `lmodern` with a diagnostic
  note; exact typographic fidelity is not attempted.
- **Over-eager page-image fallback**: a whole page rasterized despite having
  text. Check the visual trigger in `pipeline.py`; the escape hatch is
  re-importing the page range in `layout` mode.
- **Sandbox errors** ("PDF import requires bubblewrap…"): install `bwrap`, or
  set `BEYONDEDITOR_TRUSTED_PDF_IMPORT=1` only for PDFs the user trusts. This
  runs the parser without filesystem and network isolation.
- **Crop or figure oddities**: pdftoppm crop flags ignore scaling options; the
  extractor renders at `-scale-to 1800` and crops in pure Python. Regions under
  40 pt are skipped. See `KNOWN_LIMITATIONS.md` before adding guards.

## Model-assisted review (opt-in)

- **Images first.** Always render page or figure PNGs before any provider call
  (`Extractor.image()` / `figure_image()`); vision models read images, not raw
  PDFs. Never send the PDF itself.
- The **review** checkbox on the import form (or `review: true` in the API body)
  sends up to three page renders through `_pdf_review_caller` →
  `call_local_llm(task="figure", prompt_version="pdf-import-review-v1")` using
  the effective OpenAI-compatible config. Do not silently substitute a provider.
- Review is **off by default**, disabled in Preserve Layout mode, and never
  blocks the import: failures become `"AI review was unavailable: …"`
  diagnostics. Notes appear under `review_notes` in the report and the UI.
- The chatgpt provider serializes multimodal content as JSON text, so image
  review degrades to text there. This is documented, not fixed.
- Honor the `beyondeditor-budget` skill: capped calls, no duplicate agents,
  report costs only from available metering.

## Verification checklist

- `pdffonts` families match the generated preamble packages.
- Compile log has no missing-asset errors; figures appear cropped with captions.
- `source-map.json` page links resolve to the right source pages.
- `.venv/bin/python -m pytest tests/test_pdf_import.py -q` is green (toolchain
  tests skip cleanly without Poppler/TeX Live).
- Manual: import through the UI on the local server, open the project, compile
  the preview, and eyeball it against the original.

## Not yet implemented

- Markdown (`.md`) export mode — possible via pandoc or model assistance; do not
  claim it exists.
- OCR, equation/table-grid/bibliography recovery, and tagged reading order.