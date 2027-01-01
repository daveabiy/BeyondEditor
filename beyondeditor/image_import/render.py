# SPDX-License-Identifier: AGPL-3.0-or-later
"""Deterministic page rendering for image and scanned-PDF imports.

Rendering never calls a provider. PDF pages are rendered through the existing
sandboxed Poppler extractor; standalone images keep their original bytes so
an image fallback never depends on a lossy normalization step.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import tempfile

try:
    from ..pdf_import.extract import Extractor
    from ..pdf_import.pipeline import selected_pages
except ImportError:
    from pdf_import.extract import Extractor
    from pdf_import.pipeline import selected_pages

from . import inspect as image_inspect
from .upload import MAX_IMAGE_BYTES, load_upload


@dataclass(frozen=True)
class RenderedPage:
    """One selected source page and the bytes used for fallback/transcription."""

    number: int
    path: Path
    data: bytes
    kind: str
    original: bool

    @property
    def suffix(self) -> str:
        return ".jpg" if self.kind == "jpeg" else ".png"


@dataclass
class RenderBatch:
    """A validated upload, its inspection, and exactly the selected pages."""

    directory: Path
    record: dict
    inspection: dict
    pages: list[RenderedPage]
    render_dir: Path | None = None

    def cleanup(self) -> None:
        """Remove only temporary PDF renders created by this batch."""
        if self.render_dir is not None and self.render_dir.exists():
            shutil.rmtree(self.render_dir, ignore_errors=True)


def _selection_text(selection) -> str:
    if selection is None:
        return ""
    if isinstance(selection, str):
        if len(selection) > 2000:
            raise ValueError("The page selection is too long.")
        return selection
    if isinstance(selection, (list, tuple)):
        if not selection or any(type(page) is not int for page in selection):
            raise ValueError("Select pages as numbers or a page-range string.")
        return ",".join(str(page) for page in selection)
    raise ValueError("Select pages as numbers or a page-range string.")


def render_pages(directory: Path, selection="", *, trusted: bool = False) -> RenderBatch:
    """Inspect and render the selected pages without making a model call.

    PDF renders are kept in a private temporary directory until the output
    project or section has been written. The original upload remains untouched.
    """
    record = load_upload(directory)
    if record["kind"] == "pdf":
        inspection = image_inspect.inspect_pdf(directory, trusted=trusted)
        count = inspection["pages"]
        selected = selected_pages(_selection_text(selection), count)
        extractor = Extractor(directory, trusted=trusted)
        render_dir = Path(tempfile.mkdtemp(prefix="render-", dir=directory))
        try:
            pages = []
            for number in selected:
                relative = f"render-{number:03d}.png"
                target = render_dir / relative
                # The directory is newly created and private. Refuse an
                # unexpected link rather than following it during rendering.
                if target.exists() or target.is_symlink():
                    raise ValueError("The page render path is unavailable.")
                extractor.image(number, str(target.relative_to(directory)), max_output=MAX_IMAGE_BYTES)
                data = target.read_bytes()
                if len(data) > MAX_IMAGE_BYTES:
                    raise ValueError(f"Page {number} render exceeds the 8 MiB image limit.")
                # Validate the actual rendered bytes, not just the Poppler
                # signature, before they can be sent to a provider or copied.
                from .upload import image_info
                image_info(data)
                pages.append(RenderedPage(number, target, data, "png", False))
            return RenderBatch(directory, record, inspection, pages, render_dir)
        except Exception:
            shutil.rmtree(render_dir, ignore_errors=True)
            raise

    inspection = image_inspect.inspect_image(directory)
    selected = selected_pages(_selection_text(selection), 1)
    source = directory / str(record["source"])
    data = source.read_bytes()
    # A large original image is still preserved as a fallback, but it is not
    # sent to a provider. The conversion layer reports that limitation.
    pages = [RenderedPage(1, source, data, record["kind"], True)]
    return RenderBatch(directory, record, inspection, pages)
