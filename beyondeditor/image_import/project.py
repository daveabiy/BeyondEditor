# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build editable LaTeX output for image and scanned-document imports.

The model is optional and page-budgeted. Every selected page is represented
exactly once: either a validated LaTeX fragment or the original page image.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile

try:
    from ..academic_templates import GENERIC_CLASSES, class_declaration
    from ..pdf_import.pipeline import _latex_text
except ImportError:
    from academic_templates import GENERIC_CLASSES, class_declaration
    from pdf_import.pipeline import _latex_text

from .render import render_pages
from .transcribe import sanitize_page_transcription
from .upload import MAX_IMAGE_BYTES, MAX_PAGES

MAX_PROJECT_IMAGE_BYTES = 384 * 1024 * 1024


def _budget(value, *, transcribe: bool) -> int | None:
    if not transcribe:
        return None
    # bool is an int subclass, but is not a valid page budget.
    if type(value) is not int or not 1 <= value <= MAX_PAGES:
        raise ValueError(f"Enter a transcription budget from 1 to {MAX_PAGES} pages.")
    return value


def _asset_name(page) -> str:
    return f"page-{page.number:03d}{page.suffix}"


def _fallback_content(number: int, asset: str, prefix: str = "assets/") -> list[str]:
    return [
        f"% Original page image for page {number}; transcription was not accepted.",
        r"\begin{center}",
        rf"\includegraphics[width=\linewidth,height=.82\textheight,keepaspectratio]{{{prefix}{asset}}}",
        r"\end{center}",
        r"\clearpage",
        "",
    ]


def _accepted_content(number: int, fragment: str) -> list[str]:
    return [
        f"% OCR transcription from page {number}; review against the original image.",
        fragment,
        r"\clearpage",
        "",
    ]


def convert(directory: Path, *, title: str = "", profile: str = "article",
            selection="", transcribe: bool = False, budget=None,
            transcriber=None, trusted: bool = False) -> dict:
    """Create a private staged ``directory/project`` and return its report.

    The active LaTeX project is never read or modified. The caller must
    explicitly open or export the staged project; conversion alone has no
    manuscript side effects.

    A transcription attempt is counted immediately before the provider call.
    Failed, rejected, oversized, and over-budget pages all retain their image.
    No provider is called when ``transcribe`` is false.
    """
    if profile not in GENERIC_CLASSES:
        raise ValueError("Choose a supported document profile.")
    if not isinstance(transcribe, bool):
        raise ValueError("Transcription must be enabled or disabled explicitly.")
    budget = _budget(budget, transcribe=transcribe)
    destination = directory / "project"
    if destination.exists() or destination.is_symlink():
        raise ValueError("This import has already been generated. Its files are retained.")
    batch = render_pages(directory, selection, trusted=trusted)
    stage = None
    try:
        stage = Path(tempfile.mkdtemp(prefix="build-", dir=directory))
        (stage / "sections").mkdir()
        (stage / "assets").mkdir()
        diagnostics = []
        pages_report = []
        attempts = accepted = 0
        image_bytes = 0
        for page in batch.pages:
            asset = _asset_name(page)
            asset_path = stage / "assets" / asset
            state = "image"
            fragment = None
            if transcribe:
                if len(page.data) > MAX_IMAGE_BYTES:
                    diagnostics.append({
                        "page": page.number,
                        "message": "The original image exceeds 8 MiB; it was not sent to the provider and remains as an image.",
                    })
                elif transcriber is None:
                    diagnostics.append({
                        "page": page.number,
                        "message": "No transcription callback is configured; the original image is retained.",
                    })
                elif attempts >= budget:
                    diagnostics.append({
                        "page": page.number,
                        "page_budget": budget,
                        "message": "The page transcription budget was reached; the original image is retained.",
                    })
                else:
                    attempts += 1
                    try:
                        response = transcriber(page.number, page.data)
                        fragment = sanitize_page_transcription(response)
                        if fragment is None:
                            diagnostics.append({
                                "page": page.number,
                                "message": "The transcription was rejected as unsafe or invalid; the original image is retained.",
                            })
                        else:
                            state = "transcribed"
                            accepted += 1
                            diagnostics.append({
                                "page": page.number,
                                "message": "Transcribed by the configured provider; review the text and handwriting against the original image.",
                            })
                    except Exception as error:
                        # Provider/capability failures are diagnostics, never a
                        # reason to switch providers or block the import.
                        diagnostics.append({
                            "page": page.number,
                            "message": f"Transcription was unavailable: {error}",
                        })
            else:
                diagnostics.append({
                    "page": page.number,
                    "message": "Transcription is off; the original page image is retained.",
                })
            section_rel = f"sections/page-{page.number:03d}.tex"
            asset_rel = None
            if state == "transcribed":
                content = _accepted_content(page.number, fragment)
            else:
                # Only fallback pages need a staged copy of the original.
                asset_path.write_bytes(page.data)
                image_bytes += len(page.data)
                if image_bytes > MAX_PROJECT_IMAGE_BYTES:
                    raise ValueError("Page images exceeded the project size limit. Import a smaller page range.")
                asset_rel = f"assets/{asset}"
                content = _fallback_content(page.number, asset)
            (stage / section_rel).write_text("\n".join(content) + "\n", encoding="utf-8")
            pages_report.append({
                "page": page.number,
                "state": state,
                "section": section_rel,
                "asset": asset_rel,
                "source": batch.record["source"],
                "source_page": page.number,
            })
        includes = [rf"\input{{{entry['section']}}}" for entry in pages_report]
        declaration = class_declaration(GENERIC_CLASSES[profile])
        latex = (
            declaration + "\n" +
            r"\usepackage[utf8]{inputenc}" + "\n" +
            r"\usepackage[T1]{fontenc}" + "\n" +
            r"\usepackage{textcomp}" + "\n" +
            r"\usepackage{amsmath,amssymb,graphicx,booktabs}" + "\n" +
            "\\begin{document}\n" +
            (f"\\section*{{{_latex_text(title)}}}\n" if title else "") +
            "\n".join(includes) + "\n\\end{document}\n"
        )
        (stage / "main.tex").write_text(latex, encoding="utf-8")
        report = {
            "inspection": batch.inspection,
            "fingerprint": batch.record["sha256"],
            "selected_pages": [page.number for page in batch.pages],
            "profile": profile,
            "transcribe": transcribe,
            "budget": budget,
            "selected": len(batch.pages),
            "rendered": len(batch.pages),
            "attempted": attempts,
            "transcribed": accepted,
            "image_fallback": len(batch.pages) - accepted,
            "image_bytes": image_bytes,
            "pages": pages_report,
            "diagnostics": diagnostics,
        }
        (stage / "source-map.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(destination)
        return report
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
        batch.cleanup()
