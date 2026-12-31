# PDF import — known limitations and documented failures

This file records failures and approximations that are **known and accepted**.
They are intentionally not "fixed" with per-document special cases; the goal is
general, content-based behavior. If you hit one of these, check here first
before adding a guard.

## Extraction and layout

- **Slide-deck PDFs (e.g. Keynote/Quartz exports at 1024×768 pt)** produce
  unusual page geometry. Text regions are extracted correctly, but the
  reconstructed LaTeX uses article-class geometry, so slide-like pages will not
  visually match the original. This is accepted; the semantic content survives.
- **Reading order is heuristic.** `reconstruct.reading_order` infers column and
  block order from bounding boxes. Multi-column layouts with interleaved
  figures, sidebars, or floating captions can be ordered incorrectly.
- **Figure placement is approximate.** Figure regions are detected from image
  XObjects and ink coverage (`_region_has_ink`), then cropped from a
  `-scale-to 1800` render. Crops may include surrounding whitespace or clip
  anti-aliased edges. Regions smaller than 40 pt in either dimension are
  skipped entirely.
- **pdftoppm crop flags ignore scaling options.** When `-x -y -W -H` are
  passed, all `-scale-to`/`-r` flags are silently ignored by poppler. The
  extractor works around this by rendering the full page at high resolution
  and cropping the PNG in pure Python (`_read_png`/`_write_png`). This is
  slower than native cropping but correct.
- **No PIL/numpy dependency.** PNG decode/encode is pure Python; very large
  renders (near the 32 MB output cap) can take noticeable time.

## Fonts

- **Font matching is family-level.** `pdffonts` names are stripped of subset
  prefixes and mapped to the closest LaTeX package in `_FONT_FAMILIES`.
  Unmatched families fall back to `lmodern`. Exact typographic fidelity
  (e.g. custom or proprietary fonts) is not attempted.
- **newtxmath + `\mathbb` conflicts** are patched with `\let\Bbbk\relax`, but
  other math-symbol clashes in exotic font combinations may still break
  compilation; `latex_repair` handles the common cases.

## AI review (opt-in, Phase F)

- **Review is capped at 3 pages** per import to bound model credits and
  latency. Later pages are not reviewed.
- **Review never blocks the import.** Any reviewer failure becomes a
  diagnostic (`"AI review was unavailable: …"`) and the conversion completes.
- **The chatgpt provider cannot see images.** `chatgpt_auth.messages_to_responses`
  serializes non-string content as JSON text, so multimodal image content
  degrades to text on that provider. The OpenAI-compatible path
  (`call_local_llm` → `_call_llm_core`) passes image content through correctly.
  This is documented in `_pdf_review_caller`'s docstring rather than fixed,
  per the no-overfit policy.
- **Review adds latency and model credits.** It is off by default and disabled
  in Preserve Layout mode.

## Equation recognition (opt-in, Phase I.1)

- **Detection is heuristic and content-based.** `reconstruct.equation_regions`
  proposes a region only when every non-empty line in a text block looks like
  display math (relations, scripts, Greek letters, math functions) and any
  other lines are numeric labels such as `(1)`. A paragraph that merely
  contains one inline formula is not cropped. False positives (a math-heavy
  prose block) and false negatives (an equation merged with prose in one
  block, or a multi-line block with non-math labels) are accepted.
- **Placement is approximate.** Crops come from the same high-resolution
  render as figures and are emitted near the surrounding text; they are not
  typeset at the original position. Regions smaller than 8 pt in either
  dimension are skipped and their text remains in the source.
- **Transcription is capped at 3 calls** per import (`MAX_EQUATION_TRANSCRIPTIONS`).
  Later equations keep their cropped image. The cap is enforced in the
  pipeline, not the server.
- **Image fallback is the default when no transcriber is supplied.** With
  `equations=True` but no `equation_transcriber`, equations are cropped and
  embedded as images; no model call is made. This lets the feature work
  offline.
- **Model output is sanitized conservatively.** `_equation_latex` accepts only
  a plain math body, a single math wrapper, or one display environment; it
  rejects prose, document commands (`\input`, `\includegraphics`, `\section`,
  …), unknown environments, and unbalanced braces. A rejected or failed
  response leaves the cropped image in place and becomes a diagnostic.
- **Verify transcribed equations.** The pipeline emits a diagnostic for every
  transcribed equation telling the user to verify it against the original.
  The transcriber sees only the cropped PNG, never the raw PDF.
- **No silent provider substitution.** The server transcriber uses the same
  configured LLM path as AI review (`call_local_llm`, `task="figure"`); if the
  provider cannot see images, transcription degrades to a diagnostic and the
  image fallback, rather than silently switching providers.

## Sandbox and limits

- Imports require **bubblewrap** (or `trusted=True`); network is unshared and
  memory/file sizes are capped via `prlimit` (`--as=1GB --fsize=64MB`).
- Hard limits: 48 MB input, 500 pages, 120 s export timeout, 180 s extractor
  deadline. PDFs exceeding these fail with a clear error rather than partial
  output.
- Only one conversion runs at a time server-side (`_PDF_IMPORT_WORKER`
  semaphore).