# SPDX-License-Identifier: AGPL-3.0-or-later
"""Deterministic inspection for image and scanned-document imports.

No provider is called here. PDF text evidence is collected with the same
sandboxed Poppler extractor used by ordinary PDF import.
"""
from __future__ import annotations

from pathlib import Path

try:
    from ..pdf_import.extract import Extractor
except ImportError:
    from pdf_import.extract import Extractor

from .upload import MAX_PAGES, image_info, load_upload


def inspect_image(directory: Path) -> dict:
    """Return source metadata for an already validated PNG or JPEG upload."""
    record = load_upload(directory)
    if record["kind"] == "pdf":
        raise ValueError("A PDF upload requires PDF inspection.")
    source = directory / str(record["source"])
    info = image_info(source.read_bytes())
    return {
        **info,
        "title": record.get("title", "Imported image"),
        "image_pages": [1],
        "text_pages": [],
        "image_only_pages": [1],
    }


def inspect_pdf(directory: Path, *, trusted: bool = False) -> dict:
    """Inspect a PDF and identify pages with extractable text evidence.

    The image-import ceiling is deliberately lower than the general PDF
    importer's ceiling. This keeps rendering and optional page transcription
    bounded without changing ordinary PDF conversion.
    """
    record = load_upload(directory)
    if record["kind"] != "pdf":
        raise ValueError("An image upload requires image inspection.")
    extractor = Extractor(directory, trusted=trusted)
    result = extractor.inspect()
    count = result["pages"]
    if count > MAX_PAGES:
        raise ValueError(f"Image import supports 1–{MAX_PAGES} PDF pages.")
    raw = extractor.run(
        "pdftotext", "-enc", "UTF-8", "source.pdf", "-",
        max_output=32 * 1024 * 1024,
    )
    pages = raw.decode("utf-8", errors="replace").split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    if len(pages) != count:
        raise ValueError("Could not determine text evidence for every PDF page.")
    text_pages = [number for number, text in enumerate(pages, 1) if text.strip()]
    result["text_pages"] = text_pages
    result["image_only_pages"] = [number for number in range(1, count + 1)
                                  if number not in set(text_pages)]
    return result
