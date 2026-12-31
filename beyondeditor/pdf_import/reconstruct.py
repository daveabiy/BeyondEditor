# SPDX-License-Identifier: AGPL-3.0-or-later
"""Conservative layout classification and reading order for academic PDFs."""
from dataclasses import dataclass
import re
from statistics import median

from .extract import Page, Region


@dataclass(frozen=True)
class Block:
    kind: str
    text: str
    bounds: tuple[float, float, float, float]


SECTION = re.compile(
    r"(?:(?:\d+(?:\.\d+)*\.?|[IVX]+\.)\s+)?"
    r"(?:Abstract|Keywords|Introduction|Background|(?:Materials and )?Methods|Methodology|"
    r"Results(?: and Discussion)?|Discussion|Conclusions?|Acknowledg[e]?ments|Funding|"
    r"References|Bibliography|Data Availability|Supplementary Material|Appendix(?: [A-Z])?)",
    re.IGNORECASE,
)
CAPTION = re.compile(r"^(Figure|Fig\.|Table)\s+([A-Z]?\d+(?:\.\d+)*)\b", re.IGNORECASE)
STATEMENT = re.compile(r"^(Theorem|Lemma|Proposition|Corollary|Definition|Proof|Remark|Example|Assumption)\b")
# Math-heavy markers shared by the scientific classification and the
# display-equation detector, so both stay in sync.
MATH_SYMBOLS = re.compile(r"[∑∫√∂∇…]|(?:^|\s)[=≤≥≈](?:\s|$)")
MATH_RELATION = re.compile(r"[=≤≥≈≠<>±×÷∑∏∫√∂∇∞∈∉⊂⊃⊆⊇∪∩∀∃→⇒]")
EQUATION_SCRIPT = re.compile(r"[A-Za-zα-ωΑ-Ω][_^]\S|[α-ωΑ-Ω]")
EQUATION_FUNCTION = re.compile(
    r"\b(?:sin|cos|tan|log|ln|exp|max|min|lim|sup|inf|arg|det|dim|mod)\b")
# A display equation is a short line dominated by math tokens: operators,
# relations, Greek letters, superscripts/subscripts or a trailing "=" sign.
# The token test is content-based, so it generalizes across documents
# instead of encoding one paper's equation geometry.
EQUATION_TOKEN = re.compile(
    r"[=≤≥≈≠<>±×÷∑∏∫√∂∇∞∈∉⊂⊃⊆⊇∪∩∀∃→⇒⟨⟩{}+−*/]"
    r"|[A-Za-zα-ωΑ-Ω](?:_\{[^}]*\}|\^\{[^}]*\}|[_^]\S)"
    r"|\b(?:sin|cos|tan|log|ln|exp|max|min|lim|sup|inf|arg|det|dim|mod)\b")
PROSE_WORD = re.compile(
    r"\b(?:the|and|of|is|we|this|that|with|from|where|which|for|equation|formula)\b",
    re.IGNORECASE)


def is_equation_line(text: str) -> bool:
    """True when a short text line looks like a display equation.

    A relation is enough for a compact expression such as ``E = mc2``.
    Otherwise require multiple math tokens and a script, function, Greek
    letter, or math symbol. Sentence-like words and structural headings are
    rejected so ordinary prose is not sent to the vision transcriber.
    """
    text = " ".join(text.split())
    if not text or len(text) > 120 or "\n" in text:
        return False
    if CAPTION.match(text) or SECTION.fullmatch(text) or STATEMENT.match(text):
        return False
    if PROSE_WORD.search(text):
        return False
    if MATH_RELATION.search(text) and re.search(r"[A-Za-z0-9]", text):
        return True
    tokens = EQUATION_TOKEN.findall(text)
    return len(tokens) >= 2 and bool(
        EQUATION_SCRIPT.search(text) or EQUATION_FUNCTION.search(text) or MATH_SYMBOLS.search(text))


def equation_regions(page: Page) -> list[Region]:
    """Return display-math candidates as whole croppable regions.

    ``pdftotext -bbox-layout`` usually keeps a display equation in its own
    block. A block is a candidate only when every non-empty line looks
    mathematical (numeric equation labels such as ``(1)`` are allowed), so a
    paragraph that merely contains one inline formula is never cropped.
    Returning whole regions keeps the crop aligned with the text that the
    pipeline will suppress, avoiding duplicated equation content.
    """
    candidates = []
    for region in page.regions:
        lines = [" ".join(line.split()) for line in region.text.splitlines() if line.strip()]
        if not lines:
            continue
        mathematical = [is_equation_line(line) for line in lines]
        if not any(mathematical):
            continue
        if all(is_equation or re.fullmatch(r"\(?\d{1,3}\)?", line)
               for line, is_equation in zip(lines, mathematical)):
            candidates.append(region)
    return candidates


def reading_order(page: Page) -> tuple[list[Region], bool]:
    middle = page.width / 2
    left = [r for r in page.regions if r.bounds[2] <= middle]
    right = [r for r in page.regions if r.bounds[0] >= middle]
    spanning = sorted((r for r in page.regions if r.bounds[0] < middle < r.bounds[2]),
                      key=lambda r: r.bounds[1])
    by_position = lambda r: (r.bounds[1], r.bounds[0])
    if not left or not right or not any(a.bounds[1] < b.bounds[3] and b.bounds[1] < a.bounds[3]
                                      for a in left for b in right):
        return sorted(page.regions, key=by_position), False
    ordered = []
    top = -1.0
    for separator in [*spanning, None]:
        bottom = separator.bounds[1] if separator else float("inf")
        for column in (left, right):
            ordered.extend(sorted((r for r in column if top <= r.bounds[1] < bottom), key=by_position))
        if separator:
            ordered.append(separator)
        top = bottom
    return ordered, True


def reconstruct(page: Page) -> tuple[list[Block], list[str]]:
    ordered, columns = reading_order(page)
    warnings = ["Inferred two-column reading order. Compare it with the original page."] if columns else []
    typical_height = median(r.line_height for r in ordered) if ordered else 0
    blocks = []
    for region in ordered:
        text = " ".join(region.text.split())
        if not text:
            continue
        if CAPTION.match(text):
            kind = "caption"
        elif SECTION.fullmatch(text) or (len(text) <= 95 and "\n" not in region.text
                                         and region.line_height > 1.3 * typical_height):
            kind = "heading"
        elif STATEMENT.match(text):
            kind = "statement"
        elif MATH_SYMBOLS.search(text):
            kind = "scientific"
        else:
            kind = "paragraph"
        blocks.append(Block(kind, text, region.bounds))
    if not blocks:
        warnings.append("No selectable text. The page was preserved visually.")
    if any(item.kind == "scientific" for item in blocks):
        warnings.append("Check scientific symbols, grouping, and numerical values against the original.")
    if any(item.kind == "caption" for item in blocks):
        warnings.append("Caption detected. The page image preserves nearby figures and tables for review.")
    return blocks, warnings
