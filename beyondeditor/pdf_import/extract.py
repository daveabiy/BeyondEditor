# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bounded Poppler extraction into a source-coordinate model."""
from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time
import tempfile
import zlib
from xml.etree import ElementTree

MAX_BYTES = 48 * 1024 * 1024
MAX_PAGES = 500
EXPORT_TIMEOUT = 120
RENDER_WIDTH = 1800


@dataclass(frozen=True)
class Region:
    text: str
    bounds: tuple[float, float, float, float]
    line_height: float
    line_bounds: tuple[tuple[float, float, float, float], ...] = ()


@dataclass(frozen=True)
class Page:
    number: int
    width: float
    height: float
    regions: list[Region]


class Extractor:
    def __init__(self, directory: Path, *, trusted: bool = False):
        self.directory = directory.resolve()
        self.deadline = time.monotonic() + 180
        self.sandbox = None if trusted else shutil.which("bwrap")
        if not trusted and not self.sandbox:
            raise ValueError("PDF import requires bubblewrap. Install it and run BeyondEditor Doctor.")

    def _comparison_pdf(self, pdf: Path) -> Path:
        """Resolve a regular PDF inside this import directory, never a link."""
        root = self.directory
        candidate = Path(pdf)
        if not candidate.is_absolute():
            candidate = root / candidate
        # Normalize ``..`` lexically before checking containment.  Only path
        # components below the import root need symlink checks; unrelated
        # ancestors such as /tmp may legitimately be links on some systems.
        candidate = Path(os.path.abspath(candidate))
        try:
            relative = candidate.relative_to(root)
        except ValueError as error:
            raise ValueError("Comparison PDF is outside the import directory.") from error
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Comparison PDF must not contain symbolic links.")
        if not candidate.is_file():
            raise ValueError("Comparison PDF is unavailable.")
        resolved = candidate.resolve()
        try:
            resolved.relative_to(root)
        except ValueError as error:
            raise ValueError("Comparison PDF is outside the import directory.") from error
        return resolved

    def run(self, tool: str, *args: str, max_output: int = 8 * 1024 * 1024,
            pdf: Path | None = None) -> bytes:
        program = shutil.which(tool)
        if not program:
            raise ValueError(f"PDF import requires {tool} from Poppler.")
        if pdf is not None and not self.sandbox:
            # The sandboxed runner mounts the selected PDF as source.pdf.  In
            # trusted mode use its absolute path instead of the import's
            # original source.pdf.
            source = self._comparison_pdf(pdf)
            args = tuple(str(source) if arg == "source.pdf" else arg for arg in args)
        return self._run(tool, [program, *args], max_output=max_output, pdf=pdf)

    def layout(self, edits: list, *, page: int | None = None) -> bytes:
        spec = importlib.util.find_spec("pymupdf")
        if not spec or not spec.origin or getattr(sys, "frozen", False):
            raise ValueError("Preserve Layout requires BeyondEditor from source with PyMuPDF installed.")
        if not (self.directory / "source.pdf").is_file():
            raise ValueError("Upload a PDF first.")
        worker = Path(__file__).with_name("layout.py").resolve()
        package = Path(spec.origin).resolve().parent
        mounts = []
        if self.sandbox:
            mounts = ["--ro-bind", str(worker), "/worker/layout.py",
                      "--ro-bind", str(package), "/worker/pymupdf"]
            worker = Path("/worker/layout.py")
            package = Path("/worker/pymupdf")
        argv = [str(Path(sys.executable).resolve()), "-I", "-S", str(worker), str(package.parent)]
        request = json.dumps({"page": page, "edits": edits}).encode()
        data = self._run("Preserve Layout", argv, mounts=mounts, request=request,
                         export=page is None,
                         max_output=(16 if page is not None else 64) * 1024 * 1024)
        return layout_result(data, export=page is None)

    def _run(self, tool: str, argv: list[str], *, mounts=(), request=None, export=False,
             max_output: int = 8 * 1024 * 1024, pdf: Path | None = None) -> bytes:
        limit = shutil.which("prlimit")
        if not limit:
            raise ValueError("PDF import requires prlimit from util-linux.")
        source = self._comparison_pdf(pdf if pdf is not None else self.directory / "source.pdf")
        if self.sandbox:
            system = [part for path in ("/usr", "/lib", "/lib64", "/bin", "/etc/fonts",
                                       "/etc/localtime", "/var/cache/fontconfig", "/opt", "/software")
                      if Path(path).exists() for part in ("--ro-bind", path, path)]
            argv = [self.sandbox, "--unshare-net", "--die-with-parent", "--new-session",
                    "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", *system, *mounts,
                    "--ro-bind", str(source), "/work/source.pdf", "--chdir", "/work", "--", *argv]
        seconds = EXPORT_TIMEOUT if export else 25
        argv = [limit, "--as=1073741824", "--fsize=67108864", f"--cpu={seconds}", "--core=0", "--", *argv]
        try:
            timeout = min(seconds, self.deadline - time.monotonic())
            if timeout <= 0:
                raise TimeoutError
            # Regular files keep parser diagnostics out of unbounded Python pipes.
            with tempfile.TemporaryFile() as output:
                proc = subprocess.run(argv, cwd=self.directory, input=request,
                                      stdin=subprocess.DEVNULL if request is None else None,
                                      stdout=output, stderr=subprocess.DEVNULL, timeout=timeout,
                                      env={"PATH": os.defpath, "LC_ALL": "C", "HOME": "/tmp"})
                if proc.returncode:
                    raise ValueError(f"{tool} could not read this PDF. Check the file, access restrictions, and sandbox setup.")
                output.seek(0)
                data = output.read(max_output + 1)
                if len(data) > max_output:
                    raise ValueError("PDF extraction exceeded the per-step output limit.")
                return data
        except (subprocess.TimeoutExpired, TimeoutError) as error:
            if export:
                raise ValueError("PDF export timed out. Keep the editor open; your edits are still available. Retry export.") from error
            raise ValueError("PDF processing timed out. Try importing a smaller selection.") from error

    def inspect(self) -> dict:
        if not (self.directory / "source.pdf").is_file():
            raise ValueError("Upload a PDF first.")
        raw = self.run("pdfinfo", "source.pdf").decode("utf-8", errors="replace")
        fields = dict(re.findall(r"^([^:\n]+):[ \t]*(.*)$", raw, re.MULTILINE))
        count = int(fields.get("Pages", "0"))
        if not 1 <= count <= MAX_PAGES:
            raise ValueError(f"PDF import supports 1–{MAX_PAGES} pages.")
        if fields.get("Encrypted", "").startswith("yes"):
            raise ValueError("This PDF is encrypted. Use a copy that you are authorized to import without encryption.")
        images = self.run("pdfimages", "-list", "source.pdf").decode("utf-8", errors="replace")
        image_pages = sorted({int(m[1]) for m in re.finditer(r"^\s*(\d+)\s+\d+\s+image\b", images, re.M)})
        return {"pages": count, "image_pages": image_pages, "title": fields.get("Title", ""), "tagged": fields.get("Tagged") == "yes",
                "page_size": fields.get("Page size", ""), "form": fields.get("Form", ""),
                "creator": fields.get("Creator", "")}

    def pages(self, selection: list[int]):
        for number in selection:
            raw = self.run("pdftotext", "-f", str(number), "-l", str(number),
                           "-enc", "UTF-8", "-bbox-layout", "source.pdf", "-")
            root = ElementTree.fromstring(raw)
            page = root.find(".//{*}page")
            if page is None:
                raise ValueError(f"No layout information for page {number}.")
            regions = []
            for block in page.findall(".//{*}block"):
                lines = []
                for line in block.findall("{*}line"):
                    words = ["".join(word.itertext()) for word in line.findall("{*}word")]
                    if words:
                        lines.append(" ".join(words))
                if lines:
                    bounds = tuple(float(block.attrib[key]) for key in ("xMin", "yMin", "xMax", "yMax"))
                    line_bounds = []
                    for line in block.findall("{*}line"):
                        words = line.findall("{*}word")
                        if not words:
                            continue
                        line_bounds.append((
                            min(float(word.attrib["xMin"]) for word in words),
                            min(float(word.attrib["yMin"]) for word in words),
                            max(float(word.attrib["xMax"]) for word in words),
                            max(float(word.attrib["yMax"]) for word in words),
                        ))
                    regions.append(Region("\n".join(lines), bounds, (bounds[3] - bounds[1]) / len(lines),
                                          tuple(line_bounds)))
            yield Page(number, float(page.attrib["width"]), float(page.attrib["height"]), regions)

    def image(self, page: int, relative_path: str, *, max_output: int = 8 * 1024 * 1024) -> None:
        png = self.run("pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", str(RENDER_WIDTH),
                       "-png", "-singlefile", "source.pdf", max_output=max_output)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Could not preserve the page {page} image.")
        (self.directory / relative_path).write_bytes(png)

    def comparison_image(self, pdf: Path, page: int, *, width: int = 320) -> bytes:
        """Render one bounded, fixed-width page for deterministic comparison.

        The caller supplies a PDF inside this import directory.  Rendering is
        deliberately separate from ``image()`` so comparison snapshots do not
        become manuscript assets or model-sized images.
        """
        if type(page) is not int or page < 1 or type(width) is not int or not 64 <= width <= 640:
            raise ValueError("Invalid comparison page or render width.")
        source = self._comparison_pdf(pdf)
        png = self.run("pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", str(width),
                       "-png", "-singlefile", "source.pdf", max_output=4 * 1024 * 1024,
                       pdf=source)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Could not render comparison page {page}.")
        return png

    def page_count(self, pdf: Path) -> int:
        """Read a PDF page count through the same bounded sandbox as renders."""
        source = self._comparison_pdf(pdf)
        raw = self.run("pdfinfo", "source.pdf", pdf=source).decode("utf-8", errors="replace")
        match = re.search(r"^Pages:\s+(\d+)\s*$", raw, re.MULTILINE)
        if not match:
            raise ValueError("Could not determine the PDF page count.")
        return int(match.group(1))

    def figure_image(self, page: int | Page, bbox: tuple[float, float, float, float],
                     relative_path: str, *, min_size: float = 40) -> bool:
        """Crop a figure region (points, top-left origin) from a high-resolution render.

        pdftoppm ignores every scaling option when crop flags are present, so the
        page is rendered scaled and the region is cropped in-process instead.
        Returns False when the region is smaller than min_size in either
        dimension (40pt by default; equation crops use a smaller floor).
        """
        page = page.number if isinstance(page, Page) else page
        x_min, y_min, x_max, y_max = bbox
        if x_max - x_min < min_size or y_max - y_min < min_size:
            return False
        png = self.run("pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", str(RENDER_WIDTH),
                       "-png", "-singlefile", "source.pdf", max_output=32 * 1024 * 1024)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Could not preserve the page {page} image.")
        width, height, channels, pixels = _read_png(png)
        scale = width / self._page_width_pt(page)
        left = max(0, min(width - 1, int(x_min * scale)))
        top = max(0, min(height - 1, int(y_min * scale)))
        right = max(left + 1, min(width, int(x_max * scale)))
        bottom = max(top + 1, min(height, int(y_max * scale)))
        stride = width * channels
        rows = [pixels[(top + y) * stride + left * channels:(top + y) * stride + right * channels]
                for y in range(bottom - top)]
        cropped = _write_png(right - left, bottom - top, channels, b"".join(rows))
        (self.directory / relative_path).write_bytes(cropped)
        return True

    def _region_has_ink(self, page: int, bbox: tuple[float, float, float, float],
                        min_fraction: float = 0.02) -> bool:
        """True when a candidate region contains at least min_fraction non-white pixels.

        Layout gaps between the title and body text are large but empty;
        real figures carry ink. Samples a coarse grid of the rendered page
        so the check costs one render regardless of region size.
        """
        try:
            png = self.run("pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", "256",
                           "-png", "-singlefile", "source.pdf", max_output=8 * 1024 * 1024)
            if not png.startswith(b"\x89PNG\r\n\x1a\n"):
                return True
            width, height, channels, pixels = _read_png(png)
        except (ValueError, OSError):
            return True  # Never reject a candidate because the check failed.
        page_width = self._page_width_pt(page)
        scale = width / page_width
        x_min, y_min, x_max, y_max = bbox
        left = max(0, min(width - 1, int(x_min * scale)))
        top = max(0, min(height - 1, int(y_min * scale)))
        right = max(left + 1, min(width, int(x_max * scale)))
        bottom = max(top + 1, min(height, int(y_max * scale)))
        total = 0
        ink = 0
        stride = width * channels
        for y in range(top, bottom, 2):
            row = (y) * stride
            for x in range(left, right, 2):
                offset = row + x * channels
                total += 1
                if pixels[offset] < 245 or pixels[offset + 1] < 245 or pixels[offset + 2] < 245:
                    ink += 1
        return total == 0 or ink / total >= min_fraction

    def _region_is_empty_gap(self, page: Page, bbox: tuple[float, float, float, float]) -> bool:
        """True when a candidate is the blank layout gap between two text blocks.

        A gap qualifies when text sits directly above and below it and the
        gap itself holds no text. This is a structural check on the text
        layout, so it generalizes to any deck rather than encoding one
        deck's title geometry.
        """
        boxes = [region.bounds for region in page.regions]
        above = any(box[3] <= bbox[1] + 2 for box in boxes)
        below = any(box[1] >= bbox[3] - 2 for box in boxes)
        # A candidate that contains a text block is a real figure whose
        # labels happen to sit inside it, not a layout gap.
        contains_text = any(box[1] >= bbox[1] - 2 and box[3] <= bbox[3] + 2 and
                            box[0] >= bbox[0] - 2 and box[2] <= bbox[2] + 2 for box in boxes)
        # A candidate that is mostly empty space is a layout gap, not a
        # figure: real figures carry ink (raster content, vector art or
        # dense text). This is a content-based check, so it generalizes to
        # any deck layout instead of encoding one deck's title geometry.
        has_ink = self._region_has_ink(page.number, bbox, min_fraction=0.25)
        # A candidate that spans most of the page width is a full-width
        # figure band; a blank gap that wide is rare compared with a
        # figure that spans the slide.
        spans_width = (bbox[2] - bbox[0]) >= 0.8 * page.width
        # A candidate that is tall relative to the page is a full-height
        # figure band; a blank gap that tall is rare compared with a
        # figure that spans the slide.
        spans_height = (bbox[3] - bbox[1]) >= 0.4 * page.height
        return above and below and not contains_text and not (has_ink and not (spans_width or spans_height))

    def _page_width_pt(self, page: int) -> float:
        raw = self.run("pdfinfo", "source.pdf").decode("utf-8", errors="replace")
        match = re.search(r"^Page\s+size:\s*([\d.]+)\s*x\s*([\d.]+)", raw, re.MULTILINE)
        if not match:
            raise ValueError(f"Could not determine the size of page {page}.")
        return float(match[1])

    def figure_regions(self, page: Page) -> list[tuple[float, float, float, float]]:
        """Find figure candidates: large text-free rectangles on the page.

        Rasterized figures and diagrams leave no text blocks, so gaps between
        text blocks are the reliable candidates. A gap qualifies when it is
        large and enclosed by text on at least two sides. Slide decks put a
        figure between a title and a caption, so a wide band is accepted when
        text sits above and below it; narrow gaps still need the width limit
        so ordinary paragraph gaps are not mistaken for figures.
        """
        if not page.regions:
            return []
        boxes = [region.bounds for region in page.regions]
        page_area = page.width * page.height
        regions = []
        y_cuts = sorted({0.0, page.height, *(max(0.0, min(page.height, box[3])) for box in boxes),
                         *(max(0.0, min(page.height, box[1])) for box in boxes)})
        for top, bottom in zip(y_cuts, y_cuts[1:]):
            if bottom - top < 60:
                continue
            band = [box for box in boxes if box[1] < bottom - 1 and box[3] > top + 1]
            above = any(box[3] <= top + 2 for box in boxes)
            below = any(box[1] >= bottom - 2 for box in boxes)
            # The figure spans the full text column when text sits above and
            # below it (title/caption pattern), even if a text block intrudes
            # into the band from one side (e.g. a bullet list beside a chart).
            # The band must be tall enough that the intrusion cannot be the
            # whole figure.
            if above and below and bottom - top >= 0.25 * page.height:
                left = min((box[0] for box in boxes), default=0.0)
                right = max((box[2] for box in boxes), default=page.width)
                if right - left >= 60 and (right - left) * (bottom - top) >= 0.06 * page_area:
                    regions.append((left, top, right, bottom))
                # Do not fall through to the cell-splitting path: the band
                # already matched the title/caption pattern, and splitting it
                # would resurrect the empty-gap false positives.
                continue
            x_cuts = sorted({0.0, page.width, *(max(0.0, min(page.width, box[2])) for box in band),
                             *(max(0.0, min(page.width, box[0])) for box in band)})
            for left, right in zip(x_cuts, x_cuts[1:]):
                if right - left < 60:
                    continue
                covered = any(box[0] < right - 1 and box[2] > left + 1 and
                              box[1] < bottom - 1 and box[3] > top + 1 for box in band)
                if covered:
                    continue
                area = (right - left) * (bottom - top)
                if area < 0.06 * page_area:
                    continue
                # Must be enclosed by text on at least two sides. The
                # above/below terms must consider every block, not just the
                # ones overlapping the band, or the boundary blocks never
                # count as enclosing text.
                above_count = sum(box[3] <= top + 2 for box in boxes)
                below_count = sum(box[1] >= bottom - 2 for box in boxes)
                left_count = sum(box[2] <= left + 2 for box in band)
                right_count = sum(box[0] >= right - 2 for box in band)
                # Two blocks on the same side only count as one enclosing
                # side, so a title split into two blocks cannot pair with a
                # caption to "enclose" an ordinary paragraph gap.
                sides = sum(count > 0 for count in (above_count, below_count,
                                                    left_count, right_count))
                if sides < 2:
                    continue
                # A gap that spans the full page width is a layout gutter
                # between columns, not a figure.
                if right - left > 0.95 * page.width:
                    continue
                # A gap that touches any page edge is a background column
                # beside the text, not a figure.
                if left <= 1 or right >= page.width - 1:
                    continue
                if top <= 1 or bottom >= page.height - 1:
                    continue
                # A wide band is only a figure when text sits above and below
                # it; otherwise it is a paragraph gap.
                if right - left > 0.85 * page.width:
                    continue
                regions.append((left, top, right, bottom))
        # Diagrams are annotated with small text labels, so their gaps are
        # fragmented. Merge candidates that share a row or column before the
        # final size checks.
        regions = _merge_regions(regions, tolerance=24.0)
        # A candidate sandwiched between two text blocks with no text of
        # its own and no ink is the blank gap between them, not a figure.
        regions = [region for region in regions
                   if not self._region_is_empty_gap(page, region)]
        regions = [region for region in regions
                   if (region[2] - region[0]) * (region[3] - region[1]) >= 0.06 * page_area]
        # A diagram page has many small text labels; the figure is the area
        # they annotate. When the page is label-dense and no single gap
        # qualified, take the bounding box of the labels below the title.
        if not regions and len(boxes) >= 6:
            labels = [box for box in boxes if box[3] - box[1] < 0.12 * page.height]
            if len(labels) >= 6:
                # Drop the slide title: the widest label touching the top of
                # the label cloud is a heading, not an annotation.
                top_edge = min(box[1] for box in labels)
                labels = [box for box in labels
                          if not (box[1] <= top_edge + 2
                                  and (box[2] - box[0]) > 0.5 * page.width)]
            if len(labels) >= 6:
                top = min(box[1] for box in labels)
                bottom = max(box[3] for box in labels)
                left = min(box[0] for box in labels)
                right = max(box[2] for box in labels)
                if (bottom - top) * (right - left) >= 0.15 * page_area:
                    regions.append((left, top, right, bottom))
        return regions

    def fonts(self) -> list[dict]:
        """List embedded fonts with usage counts, for best-effort LaTeX font matching."""
        raw = self.run("pdffonts", "source.pdf").decode("utf-8", errors="replace")
        fonts = []
        for line in raw.splitlines()[2:]:
            parts = line.split()
            if len(parts) < 5:
                continue
            name = parts[0]
            # Strip the six-letter subset prefix pdffonts adds (e.g. "RSKZJQ+Pacifico-Regular").
            family = re.sub(r"^[A-Z0-9]{6}\+", "", name)
            fonts.append({"name": name, "family": family, "type": parts[1],
                          "embedded": parts[3] == "yes"})
        return fonts


def _merge_regions(regions: list[tuple[float, float, float, float]],
                   tolerance: float = 12.0) -> list[tuple[float, float, float, float]]:
    """Merge figure candidates separated by thin text-free slivers."""
    changed = True
    regions = list(regions)
    while changed and len(regions) > 1:
        changed = False
        for index, first in enumerate(regions):
            for other_index in range(index + 1, len(regions)):
                second = regions[other_index]
                left = max(first[0], second[0]) - tolerance
                right = min(first[2], second[2]) + tolerance
                top = max(first[1], second[1]) - tolerance
                bottom = min(first[3], second[3]) + tolerance
                if left < right and top < bottom:
                    merged = (min(first[0], second[0]), min(first[1], second[1]),
                              max(first[2], second[2]), max(first[3], second[3]))
                    regions = [region for position, region in enumerate(regions)
                               if position not in (index, other_index)]
                    regions.append(merged)
                    changed = True
                    break
            if changed:
                break
    return regions


def _read_png(data: bytes) -> tuple[int, int, int, bytes]:
    """Decode a non-interlaced 8-bit PNG into raw RGB/RGBA pixels (no Pillow)."""
    position = 8
    idat = bytearray()
    width = height = None
    color_type = None
    while position + 8 <= len(data):
        length = struct.unpack(">I", data[position:position + 4])[0]
        kind = data[position + 4:position + 8]
        chunk = data[position + 8:position + 8 + length]
        if kind == b"IHDR":
            width, height, depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk[:13])
            if depth != 8 or interlace:
                raise ValueError("Unsupported PNG encoding.")
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        position += 12 + length
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    if len(raw) < (stride + 1) * height:
        raise ValueError("Truncated PNG image.")
    out = bytearray()
    previous = bytearray(stride)
    offset = 0
    for _ in range(height):
        filter_type = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        if filter_type == 1:
            for index in range(channels, stride):
                line[index] = (line[index] + line[index - channels]) & 255
        elif filter_type == 2:
            for index in range(stride):
                line[index] = (line[index] + previous[index]) & 255
        elif filter_type == 3:
            for index in range(stride):
                left = line[index - channels] if index >= channels else 0
                line[index] = (line[index] + ((left + previous[index]) >> 1)) & 255
        elif filter_type == 4:
            for index in range(stride):
                left = line[index - channels] if index >= channels else 0
                up = previous[index]
                corner = previous[index - channels] if index >= channels else 0
                estimate = left + up - corner
                pa, pb, pc = abs(estimate - left), abs(estimate - up), abs(estimate - corner)
                predictor = left if (pa <= pb and pa <= pc) else (up if pb <= pc else corner)
                line[index] = (line[index] + predictor) & 255
        elif filter_type:
            raise ValueError("Unsupported PNG filter.")
        out += line
        previous = line
    return width, height, channels, bytes(out)


def _write_png(width: int, height: int, channels: int, pixels: bytes) -> bytes:
    """Encode raw pixels as a non-interlaced 8-bit PNG."""
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload +
                struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    color_types = {1: 0, 2: 4, 3: 2, 4: 6}
    header = struct.pack(">IIBBBBB", width, height, 8, color_types[channels], 0, 0, 0)
    stride = width * channels
    raw = b"".join(b"\x00" + pixels[y * stride:(y + 1) * stride] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def layout_result(data, *, export):
    if not data.startswith(b"%PDF-"):
        result = json.loads(data)
        if "error" in result:
            raise ValueError(result["error"])
        if export:
            raise ValueError("Unable to export the edited PDF.")
    return data


def _windows_worker(source, request, output):
    from .layout import run
    with output:
        output.send_bytes(run(source, request))


def windows_layout(directory, request):
    """Run only after native confirmation. Process separation is not a sandbox."""
    import multiprocessing

    context = multiprocessing.get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    worker = context.Process(target=_windows_worker, args=(directory / "source.pdf", request, writer))
    export = request is not None and request["page"] is None
    with reader, writer:
        worker.start()
        writer.close()
        try:
            if not reader.poll(25):
                raise ValueError("PDF processing timed out.")
            data = reader.recv_bytes((64 if export else 16) * 1024 * 1024)
        except (EOFError, OSError) as error:
            raise ValueError("The Windows PDF worker failed or exceeded its output limit.") from error
        finally:
            worker.join(timeout=1)
            if worker.is_alive():
                worker.terminate()
                worker.join()
            worker.close()
    return layout_result(data, export=export)
