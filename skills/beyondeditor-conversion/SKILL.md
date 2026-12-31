---
name: beyondeditor-conversion
description: Use when planning, extending, or debugging scientific PDF/image-to-LaTeX conversion — choosing which sub-skill to improve (fonts, figures, equations, tables, bibliography), comparing against model-first converters, or deciding where model assistance is allowed.
---

# Scientific PDF/image → LaTeX conversion skill map

BeyondEditor converts scientific documents with a **deterministic-first,
local, source-fidelity** pipeline. This skill maps the thirteen sub-skills of
PDF/image→LaTeX conversion onto the stages that implement them (or mark them
as gaps), so extension work lands in the right place instead of overfitting
one document.

**The rule: deterministic first, model opt-in, never blocking.**
Every sub-skill below tries local, reproducible extraction first. Model calls
are opt-in, capped (budget skill), images-first (render PNGs, never send raw
PDFs), and failures degrade to diagnostics — conversion never fails because a
model was unavailable.

## The thirteen sub-skills

1. **Toolchain diagnosis** — verify Poppler, TeX Live/tectonic, bwrap/prlimit
   before conversion. Implemented by the `beyondeditor-setup` skill and
   `beyondeditor.doctor`. Extend: add new probes to `doctor.py`, not to the
   pipeline.
2. **Font identification and mapping** — `pdffonts` families → LaTeX packages
   (`newtxtext,newtxmath` / `helvet` / `lmodern` fallback). Implemented by
   `extract.py Extractor.fonts()` + `pipeline.py _font_plan`/`_font_preamble`.
   Extend: add family→package rows in `_font_plan`; unmatched families fall
   back with a diagnostic note (best-effort match + note, per decision).
3. **Text extraction and reading order** — `pdftotext -bbox-layout` gives
   positioned words; `reconstruct.py` orders blocks into columns and flow.
   Extend: column-count inference and block ordering live in `reconstruct.py`;
   do not add per-document geometry guards.
4. **Structure recovery** — headings, lists, captions, paragraphs classified
   into block kinds in `reconstruct.py`. Extend: new block kinds here, then
   emit them in `pipeline.py`.
5. **Figure extraction** — bbox-cropped page renders via
   `extract.py Extractor.figure_image()` (full-page `-scale-to 1800` render +
   pure-Python crop; pdftoppm crop flags ignore scaling), paired with captions
   by adjacency. Extend: pairing heuristics in `pipeline.py`; regions under
   40 pt are skipped by design.
6. **Equation recognition** — **PARTIAL (Phase I.1 implemented)**. Deterministic
   detection in `reconstruct.equation_regions()` proposes whole math blocks
   (content-based, not paper-specific); `pipeline.convert(equations=True)`
   crops them via `extract.Extractor.figure_image(min_size=8)` and either
   transcribes through the opt-in capped vision path
   (`server._pdf_equation_transcriber` → `call_local_llm(task="figure")`,
   `MAX_EQUATION_TRANSCRIPTIONS = 3`) or keeps the cropped image as a fallback.
   Model output is sanitized by `_equation_latex`; failures become diagnostics
   and never block import. Off by default; disabled in Preserve Layout mode.
   See `beyondeditor/pdf_import/KNOWN_LIMITATIONS.md` for accepted
   false positives/negatives and the verify-against-original requirement.
   Extend: mixed prose/math block splitting, multi-line equation grouping.
7. **Table recovery** — **GAP**. Planned: deterministic grid detection from
   bbox layout (ruled lines, column alignment), model assistance only for
   merged cells. Do not claim table fidelity today.
8. **Bibliography and citation recovery** — **GAP**. Planned: regex extraction
   of reference blocks + matching against the project's `.bib`; citation keys
   preserved where possible.
9. **Preamble and template inference** — `_font_preamble` + profile
   (`article`/`thesis`/`book`/`report`) choose packages and geometry. Extend:
   profile-specific preambles here; keep the fallback chain conservative.
10. **Compile verification** — `server.py run_pdflatex_isolated` with tectonic
    fallback; `TEXINPUTS` from `latex_repair._tex_search_dirs` so `assets/`
    resolve. Extend: parse the log for missing assets/fonts and surface them
    as diagnostics.
11. **Visual fidelity diff** — compare rendered output against the original
    (page snapshots). Practice fixtures: `.first-start-demo/How_to_write/
    snapshots/*.png`; `ultimate.png` is the hardest case (multi-color callouts,
    arrows). Extend: snapshot-based comparison tooling; keep it a checker, not
    a converter.
12. **Model-assisted review** — opt-in page/figure review via
    `_pdf_review_caller` → `call_local_llm(task="figure",
    prompt_version="pdf-import-review-v1")`. Off by default, capped pages,
    OpenAI-compatible config with no silent provider substitution, failures
    become `"AI review was unavailable: …"` diagnostics. Extend: new prompts
    get their own `prompt_version`; never make review blocking.
13. **Failure documentation** — `beyondeditor/pdf_import/KNOWN_LIMITATIONS.md`
    records accepted approximations. Extend: when a fidelity gap is found,
    check this file first; document known failures instead of adding
    document-specific guards (no-overfit rule).

## Comparison: deterministic-first vs model-first

Commercial converters (e.g. Underleaf) are model-first and cloud-hosted:
every page goes through a vision model, output quality is capped by credits
and page limits, and the source stays opaque. BeyondEditor is the opposite:
local deterministic extraction produces the editable project; models only
review or transcribe on explicit opt-in. Consequences to preserve:

- **Reproducibility**: the same PDF converts the same way without a network.
- **Cost**: no per-page model spend by default; model steps are capped.
- **Source fidelity**: users keep editable LaTeX, figures and data under
  their control; model output is advisory, never silently substituted.
- **Cheapest win first**: for arXiv/DOI papers, retrieving the original
  source beats converting the PDF — prefer source retrieval when an ID is
  available (planned, not yet implemented).

## Where to add work

- New deterministic capability → `beyondeditor/pdf_import/` (`extract.py`,
  `reconstruct.py`, `pipeline.py`) + a test in `tests/test_pdf_import.py`.
- New model capability → reuse the capped vision path and the opt-in pattern
  of sub-skill 12; honor `beyondeditor-budget`.
- Known limitation → `KNOWN_LIMITATIONS.md` first, code second.
- User-facing workflow → `skills/beyondeditor-pdf-to-tex/SKILL.md`.