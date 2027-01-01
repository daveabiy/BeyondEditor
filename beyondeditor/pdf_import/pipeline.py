# SPDX-License-Identifier: AGPL-3.0-or-later
"""Create an isolated, editable LaTeX project from selected PDF pages. """

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

try:
    from beyondeditor.notebook_to_latex import _escape_latex
except ModuleNotFoundError:
    from notebook_to_latex import _escape_latex

from .extract import Extractor
from .reconstruct import equation_regions, reading_order, reconstruct

try:
    from . import structure as pdf_structure
except ImportError:  # direct script imports
    import structure as pdf_structure

try:
    from beyondeditor.academic_templates import GENERIC_CLASSES as PROFILES, class_declaration
except ModuleNotFoundError:
    from academic_templates import GENERIC_CLASSES as PROFILES, class_declaration
MODES = {"semantic", "style", "layout", "selective"}
MAX_EQUATION_TRANSCRIPTIONS = 3

# PDF text extraction commonly produces Unicode punctuation and symbols even
# when the source used ordinary LaTeX commands. Translate the common cases to
# printable LaTeX instead of displaying their code points in the manuscript.
# Unknown characters still use the explicit [U+....] review marker below.
_PDF_TEXT_TEX = {
    "\u2022": r"\textbullet{}",  # bullet
    "\u2023": r"\textasteriskcentered{}",  # triangular bullet
    "\u2043": r"\textbullet{}",  # hyphen bullet
    "\u2013": "--",  # en dash
    "\u2014": "---",  # em dash
    "\u2018": "`", "\u2019": "'", "\u201a": ",", "\u201b": "'",
    "\u201c": "``", "\u201d": "''", "\u201e": ",,", "\u201f": "''",
    "\u2026": r"\ldots{}",  # horizontal ellipsis
    "\u2032": r"\ensuremath{\prime}",  # prime
    "\u2033": r"\ensuremath{\prime\prime}",  # double prime
    "\u00a0": "~",  # non-breaking space
    "\u2009": " ", "\u200a": " ", "\u202f": " ",  # thin spaces
    "\u00ad": "",  # soft hyphen: extraction artifact, not visible text
    "\u200b": "", "\u200c": "", "\u200d": "", "\u2060": "",  # zero-width characters
    "\u2212": r"\ensuremath{-}",  # minus sign
    "\u00d7": r"\ensuremath{\times}", "\u00f7": r"\ensuremath{\div}",
    "\u00b1": r"\ensuremath{\pm}", "\u2248": r"\ensuremath{\approx}",
    "\u2260": r"\ensuremath{\neq}", "\u2264": r"\ensuremath{\leq}",
    "\u2265": r"\ensuremath{\geq}", "\u221e": r"\ensuremath{\infty}",
    "\u2192": r"\ensuremath{\rightarrow}", "\u2190": r"\ensuremath{\leftarrow}",
    "\u2194": r"\ensuremath{\leftrightarrow}", "\u21d2": r"\ensuremath{\Rightarrow}",
    "\u2208": r"\ensuremath{\in}", "\u2209": r"\ensuremath{\notin}",
    "\u2227": r"\ensuremath{\wedge}", "\u2228": r"\ensuremath{\vee}",
    "\u00b0": r"\textdegree{}", "\u00b5": r"\textmu{}",
    "\u2122": r"\texttrademark{}", "\u00a9": r"\textcopyright{}",
    "\u00ae": r"\textregistered{}",
}

# Best-effort mapping from embedded PDF font families to LaTeX packages.
# Decorative display faces are excluded: they have no LaTeX equivalent and
# would otherwise dominate a slide deck's font list.
_FONT_FAMILIES = {
    "times": ("times", "newtxtext", "newtxmath"),
    "timesnewroman": ("times", "newtxtext", "newtxmath"),
    "liberationserif": ("times", "newtxtext", "newtxmath"),
    "nimbusromannarrow": ("times", "newtxtext", "newtxmath"),
    "arial": ("helvetica", "helvet"),
    "helvetica": ("helvetica", "helvet"),
    "helveticaneue": ("helvetica", "helvet"),
    "liberationsans": ("helvetica", "helvet"),
    "garamond": ("garamond", "tgtermes"),
    "agaramondpro": ("garamond", "tgtermes"),
    "caslon": ("caslon", "tgadventor"),
    "acaslonpro": ("caslon", "tgadventor"),
    "palatino": ("palatino", "tgpagella"),
    "bookantiqua": ("palatino", "tgpagella"),
    "charter": ("charter", "charter"),
    "bitstreamcharter": ("charter", "charter"),
    "courier": ("typewriter", "courier"),
    "couriernew": ("typewriter", "courier"),
    "lucida": ("sans", "helvet"),
    "lucidagrande": ("sans", "helvet"),
    "josefinsans": ("sans", "helvet"),
    "gillsans": ("sans", "helvet"),
    "verdana": ("sans", "helvet"),
    "trebuchet": ("sans", "helvet"),
    "calibri": ("sans", "helvet"),
    "carlito": ("sans", "helvet"),
}
_FONT_LABELS = {"times": "Times", "helvetica": "Helvetica", "garamond": "Garamond",
                "caslon": "Caslon", "palatino": "Palatino", "charter": "Charter",
                "typewriter": "Courier", "sans": "a neutral sans serif"}
_DECORATIVE = re.compile(
    r"pacifico|lobster|indieflower|shadowsintolight|comic|brush|script|handwrit|"
    r"chalk|caveat|dancing|sofia|satisfy|cookie|greatvibes|allura|daniel|bangers",
    re.I)


def _font_plan(fonts: list[dict]) -> dict:
    """Pick the dominant serif family and a sans family from embedded fonts."""
    counts: dict[str, int] = {}
    for font in fonts:
        if not font["embedded"] or _DECORATIVE.search(font["family"]):
            continue
        counts[font["family"]] = counts.get(font["family"], 0) + 1
    serif = sans = None
    for family, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        match = next((mapping for key, mapping in _FONT_FAMILIES.items() if key in family.lower()), None)
        if not match:
            continue
        if match[0] == "times" and serif is None:
            serif = match
        elif match[0] in {"helvetica", "sans"} and sans is None:
            sans = match
        if serif and sans:
            break
    plan = {"serif": None, "sans": None, "note": ""}
    if serif:
        plan["serif"] = {"kind": serif[0], "packages": list(serif[1:])}
    if sans:
        plan["sans"] = {"kind": sans[0], "packages": list(sans[1:])}
    if plan["serif"]:
        plan["note"] = ("Body text uses " + _FONT_LABELS.get(plan["serif"]["kind"], plan["serif"]["kind"]) +
                        " as the closest free match to the source document's fonts. "
                        "Decorative display faces are not reproduced.")
    else:
        plan["note"] = "No common serif or sans family was detected; LaTeX default fonts are used."
    return plan


def _font_preamble(plan: dict) -> str:
    lines = []
    serif = (plan or {}).get("serif") or {}
    sans = (plan or {}).get("sans") or {}
    if serif.get("packages"):
        lines.append(r"\usepackage{" + ",".join(serif["packages"]) + "}")
    if sans.get("packages"):
        lines.append(r"\usepackage{" + ",".join(sans["packages"]) + "}")
    if not lines:
        lines.append(r"\usepackage{lmodern}")
    if any("newtxmath" in package for package in serif.get("packages", [])):
        # newtxmath predefines \Bbbk, which amssymb would otherwise redefine.
        lines.append(r"\let\Bbbk\relax")
    return "\n".join(lines)


def selected_pages(selection: str, count: int) -> list[int]:
    if not selection.strip():
        return list(range(1, count + 1))
    result = set()
    for item in selection.split(","):
        match = re.fullmatch(r"\s*(\d{1,3})(?:\s*-\s*(\d{1,3}))?\s*", item)
        if not match:
            raise ValueError("Enter page numbers or ranges, for example 1-3, 5.")
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= count:
            raise ValueError(f"Select pages from 1 to {count}.")
        result.update(range(first, last + 1))
    return sorted(result)


def _latex_text(value: str) -> str:
    # Keep the original Unicode text in source-map.json. In the generated
    # LaTeX, use known printable equivalents and reserve the visible code-point
    # marker for characters that still need manual review.
    out = []
    for char in value:
        if char in _PDF_TEXT_TEX:
            out.append(_PDF_TEXT_TEX[char])
            continue
        tex = _escape_latex(char)
        if tex == char and not (32 <= ord(char) <= 126 or 160 <= ord(char) <= 255):
            tex = r"\texttt{[U+" + f"{ord(char):04X}" + "]}"
        out.append(tex)
    return "".join(out)


def _equation_latex(value) -> str | None:
    """Return a conservative math body, or None when a response is unsafe.

    The transcriber is asked for a math body only. Accept plain math, a
    single math wrapper, or one display environment; reject prose, document
    commands, unknown environments, and unbalanced braces so a bad model
    response falls back to the cropped image instead of breaking the project.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    text = re.sub(r"^```(?:latex|tex)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    environment = re.fullmatch(
        r"\\begin\{(equation|align|gather|multline)\*?\}(.*?)\\end\{\1\*?\}",
        text, re.DOTALL)
    if environment:
        text = environment.group(2).strip()
    elif text.startswith(r"\[") and text.endswith(r"\]"):
        text = text[2:-2].strip()
    elif text.startswith(r"\(") and text.endswith(r"\)"):
        text = text[2:-2].strip()
    elif len(text) >= 2 and text.startswith("$") and text.endswith("$"):
        text = text[1:-1].strip()
    if not text or len(text) > 2000 or "\x00" in text:
        return None
    if re.search(
            r"\\(?:input|include|includegraphics|write|immediate|def|newcommand|renewcommand|"
            r"providecommand|documentclass|usepackage|section|subsection|subsubsection|chapter|"
            r"caption|label|ref|cite|href|url|csname|endcsname|catcode|makeatletter|makeatother|"
            r"newenvironment|renewenvironment|let|expandafter|scantokens|openout|closeout)\b",
            text):
        return None
    if re.search(r"\b(?:the|and|of|is|we|this|that|with|from|where|which|for|equation|formula)\b",
                 text, re.IGNORECASE):
        return None
    if not re.search(r"[=≤≥≈≠<>+−*/^_{}]|\\[A-Za-z]+", text):
        return None
    allowed_environments = {
        "aligned", "align", "align*", "gather", "gather*", "multline", "multline*",
        "cases", "matrix", "pmatrix", "bmatrix", "vmatrix", "Vmatrix", "smallmatrix", "array",
    }
    stack = []
    for match in re.finditer(r"\\(begin|end)\{([^}]+)\}", text):
        action, name = match.groups()
        if name not in allowed_environments:
            return None
        if action == "begin":
            stack.append(name)
        elif not stack or stack.pop() != name:
            return None
    if stack:
        return None
    depth = 0
    escaped = False
    for char in text:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                return None
    return text if depth == 0 else None


def convert(directory: Path, *, title: str, profile: str = "article", mode: str = "semantic",
            selection: str = "", columns: str = "one", trusted: bool = False,
            figures: bool = False, equations: bool = False, equation_transcriber=None,
            reviewer=None) -> dict:
    if profile not in PROFILES or mode not in MODES:
        raise ValueError("Choose a supported document profile and conversion mode.")
    if columns not in {"one", "two"}:
        raise ValueError("Choose one or two output columns.")
    if mode == "layout":
        columns = "one"
    if mode == "selective" and not selection.strip():
        raise ValueError("Choose the pages to import in selective mode.")
    extractor = Extractor(directory, trusted=trusted)
    info = extractor.inspect()
    try:
        font_plan = _font_plan(extractor.fonts())
    except ValueError:
        font_plan = {"serif": None, "sans": None, "note": "Font detection was unavailable; LaTeX default fonts are used."}
    selected = selected_pages(selection, info["pages"])
    source = directory / "source.pdf"
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    fingerprint = digest.hexdigest()
    stage = Path(tempfile.mkdtemp(prefix="build-", dir=directory))
    doc_class = PROFILES[profile]
    sections = []
    diagnostics = []
    mappings = []
    image_bytes = 0
    figure_count = 0
    equation_count = 0
    equation_transcriptions = 0
    equation_attempts = 0
    review_pages = []
    try:
        (stage / "sections").mkdir()
        (stage / "assets").mkdir()
        first_page = None
        style_pages = []
        for page in extractor.pages(selected):
            if first_page is None:
                first_page = page
            blocks, warnings = reconstruct(page)
            if page.regions:
                style_pages.append({
                    "page": page.number, "width_bp": page.width, "height_bp": page.height,
                    "columns": "two" if reading_order(page)[1] else "one",
                })
            if info["tagged"] and page.number == selected[0]:
                warnings.append("Tagged structure is present. This import uses native text geometry.")
            # Equation regions are detected before the visual decision so a
            # math-only block does not also force a full-page comparison image.
            equation_bounds = {region.bounds for region in equation_regions(page)} if equations and mode != "layout" else set()
            visual = mode == "layout" or page.number in info["image_pages"] or not blocks or any(
                block.bounds not in equation_bounds and (
                    block.kind in {"caption", "scientific"} or "[U+" in _latex_text(block.text))
                for block in blocks)
            if visual:
                asset = f"assets/page-{page.number:03d}.png"
                extractor.image(page.number, f"{stage.name}/{asset}")
                image_bytes += (stage / asset).stat().st_size
                if image_bytes > 384 * 1024 * 1024:
                    raise ValueError("Page images exceeded the project size limit. Import a smaller page range.")
            # Opt-in AI review: keep a bounded set of page renders so the
            # caller can compare the reconstruction against the original.
            if reviewer is not None and mode != "layout" and len(review_pages) < 3:
                review_asset = f"assets/page-{page.number:03d}.png"
                if not (stage / review_asset).exists():
                    try:
                        extractor.image(page.number, f"{stage.name}/{review_asset}")
                    except (ValueError, OSError):
                        continue
                review_pages.append((page.number, stage / review_asset))
            content = [f"% Reconstructed from PDF page {page.number}"]
            source_file = f"sections/page-{page.number:03d}.tex"
            # Opt-in figure extraction: crop figure regions from a
            # high-resolution render and emit them as float figures placed
            # near the text they belong to. Off by default because the
            # detection is heuristic and costs extra renders per page.
            page_figures = []
            if figures and mode != "layout":
                try:
                    for position, bbox in enumerate(extractor.figure_regions(page), 1):
                        asset = f"assets/figure-p{page.number:03d}-{position}.png"
                        if extractor.figure_image(page, bbox, f"{stage.name}/{asset}"):
                            page_figures.append((position, asset))
                            figure_count += 1
                except (ValueError, OSError) as error:
                    diagnostics.append({"page": page.number,
                                        "message": f"Figure extraction was skipped: {error}"})
            # Equation recognition is opt-in and bounded. The deterministic
            # detector only proposes whole math blocks; the transcriber sees
            # a rendered PNG, never the raw PDF. A failed or invalid response
            # leaves the cropped image in place and becomes a diagnostic.
            page_equations = []
            consumed_bounds = set()
            if equations and mode != "layout":
                limit_notified = False
                try:
                    for position, region in enumerate(equation_regions(page), 1):
                        asset = f"assets/equation-p{page.number:03d}-{position}.png"
                        if not extractor.figure_image(page, region.bounds, f"{stage.name}/{asset}", min_size=8):
                            diagnostics.append({
                                "page": page.number,
                                "message": f"Equation {position} was too small to crop; its text remains in the source.",
                            })
                            continue
                        consumed_bounds.add(region.bounds)
                        equation_count += 1
                        latex = None
                        if equation_transcriber is not None and equation_attempts < MAX_EQUATION_TRANSCRIPTIONS:
                            equation_attempts += 1
                            try:
                                latex = _equation_latex(
                                    equation_transcriber(page.number, (stage / asset).read_bytes()))
                                if latex:
                                    equation_transcriptions += 1
                                else:
                                    diagnostics.append({
                                        "page": page.number,
                                        "message": f"Equation {position} transcription was rejected as unsafe or invalid; the image is kept.",
                                    })
                            except Exception as error:
                                diagnostics.append({
                                    "page": page.number,
                                    "message": f"Equation transcription was unavailable: {error}",
                                })
                        elif not limit_notified:
                            limit_notified = True
                            diagnostics.append({
                                "page": page.number,
                                "message": "Equation transcription limit reached; remaining equations use image crops.",
                            })
                        page_equations.append((position, asset, latex))
                except (ValueError, OSError) as error:
                    diagnostics.append({"page": page.number,
                                        "message": f"Equation extraction was skipped: {error}"})
            for index, block in enumerate(blocks, 1):
                state = "preserved visually" if mode == "layout" else "needs review"
                text = _latex_text(block.text)
                if "[U+" in text:
                    warning = "Some characters need Unicode review. The source map retains their extracted text."
                    if warning not in warnings:
                        warnings.append(warning)
                if mode != "layout":
                    anchor = f"pdf:p{page.number}:b{index}"
                    first_line = sum(item.count("\n") + 1 for item in content) + 1
                    content.append(f"% PDF source {anchor}")
                    if block.bounds in consumed_bounds:
                        # This region was cropped as an equation; its text is
                        # represented by the equation/image emitted below.
                        content.append("% Equation region handled separately below.")
                        content.append("")
                        location = {"file": source_file, "line": first_line, "anchor": anchor}
                    elif block.kind == "heading":
                        number = re.match(r"^(\d+(?:\.\d+)*)\b", block.text)
                        depth = number[1].count(".") if number else 0
                        command = ("section", "subsection", "subsubsection")[min(depth, 2)]
                        if doc_class in {"report", "book"} and re.match(r"^Chapter\s+\d+", block.text, re.I):
                            command = "chapter"
                        content.append(f"\\{command}*{{{text}}}")
                    elif block.kind in {"caption", "statement"}:
                        content.append(r"\noindent\textbf{" + text + r"}\par")
                    else:
                        content.append(text)
                    content.append("")
                    # An explicit end marker lets refinement replace exactly
                    # this block without consuming figures, equations, or
                    # other trailing page content.  Legacy imports without
                    # the marker are handled conservatively by refine.py.
                    content.append(f"% PDF end {anchor}")
                    location = {"file": source_file, "line": first_line, "anchor": anchor}
                else:
                    location = {"file": source_file, "line": 2}
                mappings.append({**asdict(block), "page": page.number, "state": state, **location})
            if visual:
                image = rf"\includegraphics[width=\linewidth,height=.82\textheight,keepaspectratio]{{{asset}}}"
                content.append(f"% Original page image for comparison. Page {page.number}.")
                if columns == "two":
                    content.extend([r"\begin{figure*}[p]", r"\centering", image,
                                    rf"\par Original PDF page {page.number}", r"\end{figure*}"])
                else:
                    content.extend([r"\begin{center}", image, r"\end{center}"])
            for position, asset in page_figures:
                content.append(f"% Figure region {position} cropped from PDF page {page.number}.")
                content.extend([
                    r"\begin{figure}[htbp]", r"\centering",
                    rf"\includegraphics[width=.9\linewidth,keepaspectratio]{{{asset}}}",
                    "\\caption*{Figure from PDF page " + str(page.number) + ". "
                    "Placement and cropping are approximate; compare with the original.}",
                    r"\end{figure}", ""])
            for position, asset, latex in page_equations:
                content.append(f"% Equation region {position} cropped from PDF page {page.number}.")
                if latex:
                    content.extend([r"\begin{equation}", latex, r"\end{equation}", ""])
                    diagnostics.append({
                        "page": page.number,
                        "message": f"Equation {position} was transcribed by the opt-in model; verify it against the original.",
                    })
                else:
                    content.extend([
                        r"\begin{center}",
                        rf"\includegraphics[width=.9\linewidth,keepaspectratio]{{{asset}}}",
                        r"\end{center}",
                        "% Equation transcription was unavailable; the original equation is retained as an image.",
                        ""])
                    diagnostics.append({
                        "page": page.number,
                        "message": f"Equation {position} remains an image; transcription was unavailable or invalid.",
                    })
            if mode == "layout":
                content.append(r"\clearpage")
            (stage / source_file).write_text("\n".join(content) + "\n", encoding="utf-8")
            sections.append(r"\input{" + source_file + "}")
            diagnostics.extend({"page": page.number, "message": message} for message in warnings)
            if visual:
                diagnostics.append({"page": page.number, "message": "Original page image retained for comparison."})
        geometry = ""
        if mode == "style" and first_page:
            width, height = first_page.width, first_page.height
            if 150 <= width <= 1600 and 150 <= height <= 1600:
                geometry = rf"\usepackage[paperwidth={width:.2f}bp,paperheight={height:.2f}bp,margin=0.1\paperwidth]{{geometry}}" + "\n"
            diagnostics.append({"page": selected[0], "message": "Page size is approximated from the first selected page. Typography and margins use LaTeX defaults."})
        review_notes = []
        if reviewer is not None and mode != "layout":
            # The caller supplies the model call; failures are reported as
            # diagnostics so a review outage never blocks the import.
            for number, path in review_pages:
                try:
                    note = reviewer(number, path.read_bytes())
                except Exception as error:
                    diagnostics.append({"page": number, "message": f"AI review was unavailable: {error}"})
                    continue
                if note and str(note).strip():
                    review_notes.append({"page": number, "note": str(note).strip()})
        declaration = class_declaration(doc_class, columns="two" if columns == "two" else "template")
        latex = (declaration + "\n" + r"\usepackage[utf8]{inputenc}" + "\n" +
                 r"\usepackage[T1]{fontenc}" + "\n" + r"\usepackage{textcomp}" + "\n" +
                 _font_preamble(font_plan) + "\n" +
                 r"\usepackage{amsmath,amssymb,graphicx}" + "\n" + geometry +
                 "\\begin{document}\n" +
                 (f"\\section*{{{_latex_text(title)}}}\n" if title and mode != "layout" else "") +
                 "\n".join(sections) + "\n\\end{document}\n")
        (stage / "main.tex").write_text(latex, encoding="utf-8")
        report = {"inspection": info, "fingerprint": fingerprint, "selected_pages": selected,
                  "profile": profile, "document_class": doc_class, "mode": mode,
                  "columns": columns, "font_plan": font_plan,
                  "detected_blocks": len(mappings),
                  "editable_blocks": len(mappings) if mode != "layout" else 0,
                  "figures_extracted": figure_count,
                  "equations_extracted": equation_count,
                  "equations_transcribed": equation_transcriptions,
                  "visually_preserved_pages": len(list((stage / "assets").glob("*.png"))),
                  "review_notes": review_notes,
                  "diagnostics": diagnostics, "blocks": mappings, "page_style": style_pages}
        (stage / "source-map.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        pdf_structure.apply_structure(stage, report)
        destination = directory / "project"
        stage.rename(destination)
        return report
    finally:
        if stage.exists():
            shutil.rmtree(stage)
