# SPDX-License-Identifier: AGPL-3.0-or-later
"""Deterministic page links and conservative paper-structure inference.

The PDF pipeline already emits ``% PDF source pdf:p<N>:b<M>`` anchors.  This
module keeps those anchors stable while improving heading levels and adding an
explicit page-to-LaTeX index.  It never calls a model and never changes the
source PDF.
"""
from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from statistics import median
from typing import Any

try:
    from ..academic_templates import GENERIC_CLASSES
except ImportError:  # direct script imports
    from academic_templates import GENERIC_CLASSES

try:
    from .reconstruct import SECTION
except ImportError:  # direct script imports
    from reconstruct import SECTION


HEADING_COMMANDS = {
    0: "chapter",
    1: "section",
    2: "subsection",
    3: "subsubsection",
    4: "paragraph",
    5: "subparagraph",
}

_NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+")
_CHAPTER = re.compile(r"^\s*Chapter\s+\d+\b", re.IGNORECASE)
_HEADING_LINE = re.compile(
    r"^\\(?:chapter|section|subsection|subsubsection|paragraph|subparagraph)\\*?\{")
_ANCHOR_LINE = re.compile(r"% PDF source (pdf:p\d+:b\d+)\s*")

_MAJOR_SECTIONS = {
    "abstract", "introduction", "background", "methods", "methodology",
    "materials and methods", "results", "results and discussion", "discussion",
    "conclusions", "conclusion", "acknowledgments", "acknowledgements",
    "funding", "references", "bibliography", "data availability",
    "supplementary material", "appendix", "appendix a",
}
_SECONDARY_SECTIONS = {
    "related work", "preliminaries", "problem formulation", "experiments",
    "evaluation", "implementation", "analysis", "results and analysis",
}


def _text(block: Any) -> str:
    return str(block.get("text") or "") if isinstance(block, dict) else str(getattr(block, "text", ""))


def _page(block: Any) -> int:
    value = block.get("page") if isinstance(block, dict) else getattr(block, "page", 0)
    return value if type(value) is int and value > 0 else 0


def _bounds(block: Any) -> tuple[float, float, float, float] | None:
    value = block.get("bounds") if isinstance(block, dict) else getattr(block, "bounds", None)
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        return None
    try:
        return tuple(float(item) for item in value)
    except (TypeError, ValueError):
        return None


def _is_heading(block: Any) -> bool:
    kind = block.get("kind") if isinstance(block, dict) else getattr(block, "kind", "")
    if kind == "heading":
        ordinary = _text(block).strip()
        return bool(ordinary) and len(ordinary) <= 240
    text = _text(block).strip()
    if not text or len(text) > 120:
        return False
    return bool(_NUMBERED.match(text) or SECTION.fullmatch(text))


def numbered_level(text: str, document_class: str = "article") -> int | None:
    """Return LaTeX heading depth, including levels below subsubsection.

    Numbering is the strongest evidence.  ``1.2.3.4`` therefore becomes a
    ``paragraph`` and ``1.2.3.4.5`` a ``subparagraph`` rather than being
    capped at subsubsection.  Chapter numbering is retained for report/book
    classes where it is meaningful.
    """
    if _CHAPTER.match(text):
        return 0 if document_class in {"report", "book"} else None
    match = _NUMBERED.match(text)
    if not match:
        return None
    parts = match.group(1).split(".")
    if document_class in {"report", "book"}:
        # In report/book classes the first number is the chapter number.
        return min(max(len(parts) - 1, 0), 5)
    return min(len(parts), 5)


def heading_command(level: int, document_class: str = "article") -> str | None:
    if level == 0:
        return "chapter" if document_class in {"report", "book"} else None
    return HEADING_COMMANDS.get(level)


def _known_level(text: str, *, seen_major: bool) -> int | None:
    key = re.sub(r"\s+", " ", text.strip().lower()).rstrip(".")
    if key in _MAJOR_SECTIONS:
        return 1
    if key in _SECONDARY_SECTIONS:
        return 2 if seen_major else 1
    return None


def infer_structure(blocks: list[Any], document_class: str = "article") -> list[dict]:
    """Infer a conservative heading outline from all pages in reading order.

    Numbered headings and standard academic section names are used first.
    Unnumbered headings are changed only when relative font/box height or a
    clear secondary-section name provides evidence.  Low-confidence headings
    remain at their existing level instead of being guessed aggressively.
    """
    normalized = []
    ordinals: dict[int, int] = {}
    for index, block in enumerate(blocks):
        item = dict(block) if isinstance(block, dict) else {
            "kind": getattr(block, "kind", ""), "text": getattr(block, "text", ""),
            "bounds": getattr(block, "bounds", None), "page": getattr(block, "page", 0),
        }
        page = _page(item)
        if page:
            ordinals[page] = ordinals.get(page, 0) + 1
            item["_ordinal"] = ordinals[page]
            if not item.get("anchor"):
                item["anchor"] = f"pdf:p{page}:b{ordinals[page]}"
        normalized.append(item)

    body_heights = []
    for item in normalized:
        if _is_heading(item):
            continue
        bounds = _bounds(item)
        if bounds:
            height = bounds[3] - bounds[1]
            if height > 0:
                body_heights.append(height)
    typical_body = median(body_heights) if body_heights else 0.0
    levels: dict[int, int] = {}
    reasons: dict[int, int] = {}

    # Numbering is global evidence.  Academic names are resolved in the
    # second pass so a secondary name cannot establish major-section context
    # before an actual major heading has been seen.
    for index, item in enumerate(normalized):
        if not _is_heading(item):
            continue
        text = _text(item).strip()
        level = numbered_level(text, document_class)
        if level is not None:
            levels[index] = level
            reasons[index] = 0  # numbered

    first_pass_major = any(level == 1 for level in levels.values()) or any(
        _known_level(_text(item).strip(), seen_major=True) == 1
        for item in normalized if _is_heading(item)
    )
    previous_level = None
    previous_x = None
    for index, item in enumerate(normalized):
        if not _is_heading(item):
            continue
        bounds = _bounds(item)
        if index in levels:
            # Numbered headings still provide context for later unnumbered
            # headings, even though they do not need rewriting.
            previous_level = levels[index]
            previous_x = bounds[0] if bounds else previous_x
            continue
        text = _text(item).strip()
        known = _known_level(text, seen_major=first_pass_major)
        if known is not None:
            levels[index] = known
            reasons[index] = 1  # known academic section name
            previous_level = known
            previous_x = bounds[0] if bounds else previous_x
            continue
        height = bounds[3] - bounds[1] if bounds else 0.0
        ratio = height / typical_body if typical_body else 0.0
        inferred = None
        reason = 2  # geometry
        if ratio >= 1.35:
            inferred = 1
        elif ratio >= 1.15:
            inferred = 2
        elif previous_level is not None and bounds and previous_x is not None:
            # Indentation and a preceding heading provide weaker evidence for
            # a deeper level.  Do not infer a level from prose alone.
            if bounds[0] > previous_x + 12:
                inferred = min(previous_level + 1, 5)
                reason = 3  # indentation/content context
            elif previous_level == 1 and len(text) <= 80:
                inferred = 2
                reason = 3
        if inferred is not None:
            levels[index] = inferred
            reasons[index] = reason
            previous_level = inferred
            previous_x = bounds[0] if bounds else previous_x

    result = []
    for index, item in enumerate(normalized):
        if index not in levels:
            continue
        level = levels[index]
        command = heading_command(level, document_class)
        if command is None:
            continue
        result.append({
            "index": index,
            "page": _page(item),
            "anchor": item.get("anchor"),
            "text": _text(item).strip(),
            "level": level,
            "command": command,
            "confidence": ("numbered" if reasons[index] == 0 else
                           "academic-name" if reasons[index] == 1 else
                           "geometry" if reasons[index] == 2 else "content-context"),
        })
    return result


def _page_path(project: Path, page: int) -> Path:
    relative = PurePosixPath(f"sections/page-{page:03d}.tex")
    path = (project / relative).resolve()
    if not path.is_relative_to(project.resolve()) or not path.is_file():
        raise ValueError(f"LaTeX page {page} is unavailable.")
    return path


def _anchor_lines(text: str) -> dict[str, int]:
    anchors: dict[str, int] = {}
    for number, line in enumerate(text.splitlines(), 1):
        match = _ANCHOR_LINE.fullmatch(line.strip())
        if match:
            # Duplicate anchors are ambiguous and must not silently link a
            # block to the wrong source region.
            anchors.pop(match.group(1), None)
            anchors[match.group(1)] = -1
    return {anchor: line for anchor, line in anchors.items() if line > 0}


def refresh_page_links(project: Path, report: dict) -> dict:
    """Refresh file/line links after edits without changing stable anchors."""
    blocks = report.get("blocks")
    if not isinstance(blocks, list):
        blocks = []
    selected = report.get("selected_pages")
    if not isinstance(selected, list) or not selected:
        selected = sorted({_page(block) for block in blocks if _page(block)})
    pages = []
    for page in selected:
        if type(page) is not int or page < 1:
            continue
        try:
            path = _page_path(project, page)
            text = path.read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            continue
        relative = path.relative_to(project.resolve()).as_posix()
        anchors = _anchor_lines(text)
        page_blocks = [block for block in blocks if _page(block) == page]
        for ordinal, block in enumerate(page_blocks, 1):
            if not isinstance(block, dict):
                continue
            anchor = block.get("anchor")
            if not anchor:
                candidate = f"pdf:p{page}:b{ordinal}"
                if candidate in anchors:
                    anchor = candidate
                    block["anchor"] = anchor
            line = anchors.get(anchor) if anchor else None
            if line is None:
                if report.get("mode") == "layout":
                    # Image-only pages have no block anchors; retain their
                    # explicit page-file link rather than inventing one.
                    block["file"] = relative
                    block["line"] = block.get("line", 1)
                else:
                    # Never leave a stale line number pointing at another
                    # block after an edit removed or moved an anchor.
                    block.pop("file", None)
                    block.pop("line", None)
                continue
            block["file"] = relative
            block["line"] = line
        pages.append({
            "page": page,
            "source": f"pdf:p{page}",
            "latex": relative,
            "anchors": sorted(anchors),
        })
    if selected:
        report["pages"] = pages
    return report


def _rewrite_headings(project: Path, report: dict, inferred: list[dict]) -> None:
    by_page: dict[int, list[dict]] = {}
    for item in inferred:
        by_page.setdefault(item["page"], []).append(item)
    for page, items in by_page.items():
        try:
            path = _page_path(project, page)
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except (OSError, ValueError):
            continue
        changed = False
        for item in items:
            anchor = item.get("anchor")
            if not anchor:
                continue
            anchor_indexes = [index for index, line in enumerate(lines)
                              if line.strip() == f"% PDF source {anchor}"]
            if len(anchor_indexes) != 1 or not anchor.startswith(f"pdf:p{page}:"):
                continue
            anchor_index = anchor_indexes[0]
            command_index = None
            for index in range(anchor_index + 1, len(lines)):
                if _ANCHOR_LINE.fullmatch(lines[index].strip()):
                    break
                if not lines[index].strip():
                    continue
                command_index = index
                break
            if command_index is None:
                continue
            line = lines[command_index]
            # A comment or an equation placeholder is not a heading target.
            if line.lstrip().startswith("%") or not _HEADING_LINE.match(line):
                continue
            heading = re.match(
                r"^\\(?:chapter|section|subsection|subsubsection|paragraph|subparagraph)(?P<star>\*)?(?=\{)",
                line)
            if heading is None:
                continue
            command = item["command"]
            updated = "\\" + command + (heading.group("star") or "") + line[heading.end():]
            if updated != line:
                lines[command_index] = updated
                changed = True
        if changed:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_report(project: Path, report: dict) -> None:
    """Atomically persist a validated source map inside a staged project."""
    path = project / "source-map.json"
    if not path.is_file() or path.is_symlink():
        raise ValueError("The staged source map is unavailable.")
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def apply_structure(project: Path, report: dict) -> dict:
    """Apply deterministic structure inference and add page/source links."""
    if report.get("mode") == "layout" or not report.get("editable_blocks"):
        refresh_page_links(project, report)
        report["structure"] = {
            "method": "not applicable to image-only layout imports",
            "headings": [],
        }
        save_report(project, report)
        return report
    document_class = report.get("document_class") or GENERIC_CLASSES.get(report.get("profile"), "article")
    inferred = infer_structure(report.get("blocks") or [], document_class)
    _rewrite_headings(project, report, inferred)
    refresh_page_links(project, report)
    report["structure"] = {
        "method": "numbered headings, academic section names, and relative heading geometry",
        "headings": inferred,
    }
    save_report(project, report)
    return report


def load_report(project: Path) -> dict:
    """Read and minimally validate a staged source map."""
    path = project / "source-map.json"
    if not path.is_file():
        raise ValueError("The staged project has no source map.")
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError("The staged source map is unreadable.") from error
    if not isinstance(report, dict):
        raise ValueError("The staged source map is invalid.")
    return report
