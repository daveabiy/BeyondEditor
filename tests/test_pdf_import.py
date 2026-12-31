"""Reconstruct real PDFs without giving the extractor the original LaTeX."""
import json
from pathlib import Path
import shutil
import subprocess
import threading

import pytest

from beyondeditor.pdf_import.extract import Extractor, Page, Region
from beyondeditor.pdf_import.pipeline import _latex_text, convert, selected_pages
from beyondeditor.pdf_import.reconstruct import reading_order

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("pdflatex", "pdfinfo", "pdftotext", "pdftoppm", "pdfimages", "prlimit")
requires_pdf_tools = pytest.mark.skipif(not all(shutil.which(x) for x in TOOLS), reason="requires TeX Live, Poppler and util-linux")


def compile_tex(root):
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                             "-no-shell-escape", "main.tex"], cwd=root, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stdout.decode(errors="replace")
    return root / "main.pdf"


def test_pdf_unicode_text_uses_printable_latex():
    assert _latex_text("• Page limit — 8 pages…") == (
        r"\textbullet{} Page limit --- 8 pages\ldots{}")
    assert _latex_text("“quoted” – α ≤ β") == (
        r"``quoted'' -- \ensuremath{\alpha} \ensuremath{\leq} \ensuremath{\beta}")
    assert _latex_text("café") == "café"
    assert _latex_text("unknown: 漢") == r"unknown: \texttt{[U+6F22]}"


def test_selection_and_reading_order():
    assert selected_pages("2-4, 1, 3", 5) == [1, 2, 3, 4]
    with pytest.raises(ValueError):
        selected_pages("2-6", 5)
    regions = [
        Region("Heading", (20, 10, 570, 40), 30),
        Region("Right first", (320, 70, 570, 90), 20),
        Region("Left second", (20, 100, 280, 150), 20),
        Region("Left first", (20, 60, 280, 95), 20),
    ]
    blocks, columns = reading_order(Page(1, 600, 800, regions))
    assert columns
    assert [r.text for r in blocks] == ["Heading", "Left first", "Left second", "Right first"]


@requires_pdf_tools
@pytest.mark.parametrize("demo", ["demo", "demo/examples/advanced", "demo/examples/research"])
def test_demo_round_trip(tmp_path, demo):
    authoring = tmp_path / "authoring"
    shutil.copytree(ROOT / demo, authoring)
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    columns = "two" if demo.endswith("/advanced") else "one"
    report = convert(incoming, title="Reconstructed", columns=columns, trusted=True)
    assert report["columns"] == columns
    generated = incoming / "project"
    main_tex = (generated / "main.tex").read_text()
    assert (r"\documentclass[twocolumn]{article}" in main_tex) == (columns == "two")
    if columns == "two":
        assert any(r"\begin{figure*}" in page.read_text() for page in (generated / "sections").glob("*.tex"))
    assert report["editable_blocks"] > 0
    assert all(block["page"] > 0 and len(block["bounds"]) == 4 for block in report["blocks"])
    assert json.loads((generated / "source-map.json").read_text()) == json.loads(json.dumps(report))
    page = generated / "sections/page-001.tex"
    page.write_text(page.read_text() + "\nAn additional paragraph added after import.\n")
    output = compile_tex(generated)
    text = subprocess.check_output(["pdftotext", str(output), "-"], text=True)
    assert "An additional paragraph added after import." in text
    print(f"{demo}: {len(report['selected_pages'])} pages, {report['editable_blocks']} editable blocks, "
          f"{report['visually_preserved_pages']} page images; generated LaTeX compiled after editing")


@requires_pdf_tools
def test_layout_preserves_selected_page_as_an_image(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
First page
\newpage
Second page
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    report = convert(incoming, title="", mode="layout", selection="2", columns="two", trusted=True)
    assert report["columns"] == "one"
    assert report["editable_blocks"] == 0
    assert report["selected_pages"] == [2]
    assert (incoming / "project/assets/page-002.png").read_bytes().startswith(b"\x89PNG")
    assert compile_tex(incoming / "project").is_file()


@requires_pdf_tools
def test_opt_in_review_collects_notes_without_blocking_import(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
First page
\newpage
Second page
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    seen = []

    def reviewer(number, png):
        seen.append((number, png))
        assert png.startswith(b"\x89PNG")
        return f"  Page {number} looks faithful.  "

    report = convert(incoming, title="", trusted=True, reviewer=reviewer)
    assert [number for number, _ in seen] == [1, 2]
    assert report["review_notes"] == [{"page": 1, "note": "Page 1 looks faithful."},
                                      {"page": 2, "note": "Page 2 looks faithful."}]
    assert json.loads((incoming / "project/source-map.json").read_text()) == json.loads(json.dumps(report))


@requires_pdf_tools
def test_review_outage_becomes_a_diagnostic(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
Only page.
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")

    def reviewer(number, png):
        raise RuntimeError("model offline")

    report = convert(incoming, title="", trusted=True, reviewer=reviewer)
    assert report["review_notes"] == []
    assert any("AI review was unavailable: model offline" in item["message"] for item in report["diagnostics"])
    assert (incoming / "project/main.tex").is_file()


@requires_pdf_tools
def test_review_is_off_by_default_and_skipped_for_layout(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
Only page.
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    report = convert(incoming, title="", trusted=True)
    assert report["review_notes"] == []
    other = tmp_path / "layout"
    other.mkdir()
    shutil.copyfile(incoming / "source.pdf", other / "source.pdf")
    report = convert(other, title="", mode="layout", trusted=True,
                     reviewer=lambda number, png: pytest.fail("layout mode must not review"))
    assert report["review_notes"] == []


@requires_pdf_tools
def test_malformed_pdf_fails_before_writing_project(tmp_path):
    (tmp_path / "source.pdf").write_bytes(b"%PDF-1.6\ninvalid")
    with pytest.raises(ValueError, match="could not read"):
        Extractor(tmp_path, trusted=True).inspect()
    assert not (tmp_path / "project").exists()


@pytest.fixture
def layout_pdf(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    source = tmp_path / "source.pdf"
    with pdf.open() as doc:
        page = doc.new_page()
        page.draw_rect((30, 30, 500, 140), fill=(.8, .9, 1))
        page.insert_text((60, 70), "Original sentence.\nKeep this line.", fontsize=14, color=(0, .2, .6))
        page.insert_text((60, 180), "Separate paragraph.")
        page = doc.new_page()
        page.insert_text((60, 60), "Second page.")
        doc.save(source)
    return source


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_export_has_longer_budget_than_preview(layout_pdf, monkeypatch):
    def slow_worker(argv, **kwargs):
        if kwargs["timeout"] < 30 or int(next(arg for arg in argv if arg.startswith("--cpu=")).split("=")[1]) < 30:
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
        kwargs["stdout"].write(b"%PDF-test")
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(subprocess, "run", slow_worker)
    extractor = Extractor(layout_pdf.parent, trusted=True)
    with pytest.raises(ValueError, match="timed out"):
        extractor.layout([], page=1)
    assert extractor.layout([{"page": 1, "block": 0, "text": "Edited."}]) == b"%PDF-test"
    extractor.deadline = 0
    with pytest.raises(ValueError, match="PDF export timed out"):
        extractor.layout([])


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_preserve_layout_replaces_only_changed_lines(layout_pdf):
    import pymupdf as pdf

    source = layout_pdf.read_bytes()
    extractor = Extractor(layout_pdf.parent, trusted=True)
    preview = json.loads(extractor.layout([], page=1))
    block = preview["blocks"][0]
    assert block["text"] == "Original sentence.\nKeep this line."
    edit = {"page": 1, "block": 0, "text": "Revised.\nKeep this line."}
    changed = json.loads(extractor.layout([edit], page=1))
    assert changed["image"] != preview["image"]
    assert changed["blocks"] == preview["blocks"]
    data = extractor.layout([edit])
    assert layout_pdf.read_bytes() == source
    with pdf.open(stream=data) as result, pdf.open(layout_pdf) as original:
        assert len(result) == 2
        assert "Original" not in result[0].get_text()
        assert "Keep this line." in result[0].get_text()
        span = next(span for b in result[0].get_text("dict")["blocks"] for line in b["lines"]
                    for span in line["spans"] if span["text"] == "Revised.")
        assert span["origin"] == (60, 70)
        assert span["size"] == 14 and span["color"] == 0x003399
        assert span["font"] == block["font"]
        assert result[1].get_pixmap().digest == original[1].get_pixmap().digest
        for clip in [(0, 0, 595, 55), (0, 75, 595, 842), (180, 55, 595, 75)]:
            assert result[0].get_pixmap(clip=clip).digest == original[0].get_pixmap(clip=clip).digest
    with pytest.raises(ValueError, match="width"):
        extractor.layout([{**edit, "text": "This will not fit. " * 30}])
    with pytest.raises(ValueError, match="supported PDF font"):
        extractor.layout([{**edit, "font": "missing-font"}])
    with pytest.raises(ValueError, match="glyphs"):
        extractor.layout([{**edit, "text": "漢"}])


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_smart_fit_regular_default_and_original_style(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    with pdf.open() as doc:
        page = doc.new_page()
        page.insert_text((60, 70), "Bold label", fontname="hebo")
        doc.save(tmp_path / "source.pdf")
    extractor = Extractor(tmp_path, trusted=True)
    edit = {"page": 1, "block": 0, "text": "New label"}
    for choice, expected in [("auto", "Helvetica"), ("original", "Helvetica-Bold"),
                             ("Times-BoldItalic", "Times-BoldItalic")]:
        with pdf.open(stream=extractor.layout([{**edit, "font": choice}])) as result:
            span = result[0].get_text("dict")["blocks"][0]["lines"][0]["spans"][0]
            assert span["font"] == expected
            assert span["text"] == "New label"


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_smart_fit_grows_into_blank_space_without_crossing_frame(layout_pdf):
    import pymupdf as pdf

    extractor = Extractor(layout_pdf.parent, trusted=True)
    text = ("A longer paragraph wraps naturally without disturbing the content below it. " * 3).strip()
    edit = {"page": 1, "block": 0, "text": text}
    preview = json.loads(extractor.layout([edit], page=1))
    fit = preview["fits"]["0"]
    assert fit["size"] == 14 and fit["lines"] > 2
    assert fit["bounds"][2] < 500 and fit["bounds"][3] < 140
    with pdf.open(stream=extractor.layout([edit])) as edited, pdf.open(layout_pdf) as source:
        assert " ".join(edited[0].get_text(clip=(30, 30, 500, 140)).split()) == text
        for clip in [(0, 139, 595, 842), (499, 0, 595, 139)]:
            assert edited[0].get_pixmap(clip=clip).digest == source[0].get_pixmap(clip=clip).digest
    with pytest.raises(ValueError, match="width or height"):
        extractor.layout([{**edit, "text": text * 3}])


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_smart_fit_respects_skewed_frame_edges_not_interior(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    source = tmp_path / "source.pdf"
    with pdf.open() as doc:
        page = doc.new_page(width=400, height=300)
        page.draw_quad(pdf.Quad((20, 36), (260, 30), (20, 176), (260, 170)), width=1.5)
        page.insert_text((40, 60), "Original paragraph.", fontsize=14)
        doc.save(source)
    extractor = Extractor(tmp_path, trusted=True)
    text = "This revised paragraph can wrap inside the frame without crossing the border."
    edit = {"page": 1, "block": 0, "text": text}
    fit = json.loads(extractor.layout([edit], page=1))["fits"]["0"]
    assert fit["lines"] > 1
    assert fit["bounds"][2] < 260 and fit["bounds"][3] < 170
    with pdf.open(stream=extractor.layout([edit])) as result, pdf.open(source) as original:
        assert " ".join(result[0].get_text().split()) == text
        assert result[0].get_drawings() == original[0].get_drawings()
    with pytest.raises(ValueError, match="width or height"):
        extractor.layout([{**edit, "text": text * 5}])


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_smart_fit_joins_continuation_and_avoids_illustration(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    with pdf.open() as doc:
        page = doc.new_page(width=310, height=320)
        page.insert_text((40, 40), "Continue this line", fontsize=12)
        page.insert_text((40, 59), "into the next one.", fontsize=12)
        page.draw_line((40, 78), (260, 78))
        picture = pdf.Pixmap(pdf.csRGB, (0, 0, 100, 100), False)
        picture.clear_with(130)
        page.insert_image((160, 20, 260, 120), pixmap=picture)
        doc.save(tmp_path / "source.pdf")
    extractor = Extractor(tmp_path, trusted=True)
    edit = {"page": 1, "block": 0, "text": "A longer title with more words."}
    preview = json.loads(extractor.layout([edit], page=1))
    block, = preview["blocks"]
    assert block["text"] == "Continue this line\ninto the next one."
    fit = preview["fits"]["0"]
    assert fit["lines"] == 2 and fit["bounds"][2] < 160
    with pytest.raises(ValueError, match="width or height"):
        extractor.layout([{**edit, "text": edit["text"] * 3}])


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_smart_fit_only_shrinks_with_permission(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    with pdf.open() as doc:
        page = doc.new_page(width=210, height=150)
        page.insert_text((36, 40), "Label.", fontsize=12)
        page.insert_text((36, 57), "Do not move.", fontsize=12)
        doc.save(tmp_path / "source.pdf")
    extractor = Extractor(tmp_path, trusted=True)
    edit = {"page": 1, "block": 0, "text": "W" * 13}
    with pytest.raises(ValueError, match="width"):
        extractor.layout([edit])
    edit["shrink"] = True
    fit = json.loads(extractor.layout([edit], page=1))["fits"]["0"]
    assert 10.8 <= fit["size"] < 12
    with pdf.open(stream=extractor.layout([edit])) as edited:
        assert edit["text"] in edited[0].get_text()
        assert "Do not move." in edited[0].get_text()


@requires_pdf_tools
def test_preserve_layout_groups_typeset_words_and_exports_substitution(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    (tmp_path / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
A simple example sentence that can be changed. More text follows on another
line. Word spacing may vary in real documents.
\end{document}""")
    compile_tex(tmp_path).rename(tmp_path / "source.pdf")
    extractor = Extractor(tmp_path, trusted=True)
    block = json.loads(extractor.layout([], page=1))["blocks"][0]
    assert block["text"].startswith("A simple example sentence")
    assert len(block["baselines"]) > 1
    data = extractor.layout([{"page": 1, "block": 0, "text": "New wording."}])
    with pdf.open(stream=data) as edited:
        assert "New wording." in edited[0].get_text()
        assert "example" not in edited[0].get_text()


@pytest.mark.skipif(not shutil.which("prlimit"), reason="requires util-linux")
def test_preserve_layout_keeps_tracking_and_word_spacing(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    with pdf.open() as doc:
        page = doc.new_page()
        page.insert_text((60, 70), "A sample document.", fontsize=14)
        stream = page.get_contents()[0]
        doc.update_stream(stream, doc.xref_stream(stream).replace(b"BT", b"BT 0.3 Tc 0.8 Tw"))
        doc.save(tmp_path / "source.pdf")
    data = Extractor(tmp_path, trusted=True).layout([{"page": 1, "block": 0, "text": "A better one."}])
    with pdf.open(stream=data) as edited:
        chars = edited[0].get_text("rawdict")["blocks"][0]["lines"][0]["spans"][0]["chars"]
        assert chars[1]["origin"][0] - chars[0]["bbox"][2] == pytest.approx(.3, abs=.02)
        assert chars[2]["origin"][0] - chars[1]["bbox"][2] == pytest.approx(1.1, abs=.02)


@pytest.mark.skipif(not all(shutil.which(tool) for tool in ("prlimit", "pdfinfo", "pdfimages")),
                    reason="requires util-linux and Poppler")
def test_preserve_layout_browser(layout_pdf, tmp_path, monkeypatch):
    import pymupdf as pdf
    import server as app
    playwright = pytest.importorskip("playwright.sync_api")
    root = tmp_path / "demo"
    root.mkdir()
    (root / "main.tex").write_text(r"\section{Demo} A paragraph.")
    monkeypatch.setattr(app, "THESIS_ROOT", root)
    monkeypatch.setattr(app, "_DATA_BASE", tmp_path / "profile")
    monkeypatch.setattr(app, "STATE_FILE", tmp_path / "state.json")
    monkeypatch.setenv("BEYONDEDITOR_TRUSTED_PDF_IMPORT", "1")
    with playwright.sync_playwright() as runtime, app.ThreadedHTTPServer(("127.0.0.1", 0), app.RefinerHandler) as server:
        if not Path(runtime.chromium.executable_path).exists():
            pytest.skip("Playwright Chromium is not installed")
        server.project_history_enabled = True
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = runtime.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(8000)
            page.route("https://**", lambda route: route.abort())
            page.route("**/api/llm_status", lambda route: route.fulfill(json={"online": False}))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.locator("#projectSelectBtn").click()
            page.get_by_role("button", name="Import PDF", exact=True).click()
            page.locator("#pdfImportFile").set_input_files(layout_pdf)
            page.get_by_role("button", name="Inspect PDF").click()
            page.locator("#pdfImportMode").select_option("preserve")
            page.get_by_role("button", name="Open Preserve Layout").click()
            page.locator("#pdfSheet button").first.click()
            text = page.locator("#pdfReplacement")
            font = page.locator("#pdfFont")

            def render_edit(button):
                page.locator(button).click()
                page.locator("#pdfLayoutTools:enabled").wait_for(timeout=30000)

            playwright.expect(font).to_have_value("auto")
            playwright.expect(text).to_have_value("Original sentence. Keep this line.")
            text.fill("Too long " * 60)
            render_edit("#pdfApply")
            playwright.expect(page.locator("#pdfLayoutStatus")).to_contain_text("width")
            playwright.expect(page.locator("#pdfExport")).to_be_disabled()
            font.select_option("Times-Italic")
            text.fill("Original sentence. Keep this line.")
            render_edit("#pdfApply")
            playwright.expect(page.locator("#pdfLayoutStatus")).to_contain_text("Times-Italic")
            playwright.expect(page.locator("#pdfExport")).to_be_enabled()
            font.select_option("Courier-Bold")
            replacement = "New. This longer replacement can use the free space in the paragraph without manual wrapping."
            text.fill(replacement)
            render_edit("#pdfApply")
            playwright.expect(page.locator("#pdfLayoutStatus")).to_contain_text("Courier-Bold")
            render_edit("#pdfUndo")
            playwright.expect(text).to_have_value("Original sentence. Keep this line.")
            playwright.expect(font).to_have_value("Times-Italic")
            render_edit("#pdfRedo")
            playwright.expect(text).to_have_value(replacement)
            render_edit("#pdfNext")
            playwright.expect(page.locator("#pdfPageCount")).to_have_text("2 / 2")
            render_edit("#pdfPrevious")
            page.locator("#pdfSheet button").first.click()
            playwright.expect(text).to_have_value(replacement)
            playwright.expect(font).to_have_value("Courier-Bold")
            link = page.locator("#pdfCopyLink")
            link.evaluate("a => a.addEventListener('click', e => e.preventDefault(), {once:true})")
            render_edit("#pdfExport")
            playwright.expect(link).to_be_visible()
            with page.expect_download() as download:
                link.click()
            assert download.value.suggested_filename == "source-edited.pdf"
            with pdf.open(download.value.path()) as result:
                assert replacement in " ".join(result[0].get_text().split())
                assert any(span["font"] == "Courier-Bold" for block in result[0].get_text("dict")["blocks"]
                           for line in block["lines"] for span in line["spans"] if "New." in span["text"])
                assert "Second page." in result[1].get_text()
            render_edit("#pdfRestore")
            playwright.expect(link).to_be_hidden()
            playwright.expect(text).to_have_value("Original sentence. Keep this line.")
            playwright.expect(font).to_have_value("auto")
            browser.close()
        finally:
            server.shutdown()


# ---------------------------------------------------------------------------
# Equation recognition (Phase I.1)
# ---------------------------------------------------------------------------

from beyondeditor.pdf_import.reconstruct import equation_regions, is_equation_line
from beyondeditor.pdf_import.pipeline import _equation_latex, MAX_EQUATION_TRANSCRIPTIONS


def test_equation_line_detection():
    assert is_equation_line("E = mc^2")
    assert is_equation_line("f(x) = \\sum_{i=1}^{n} x_i")
    assert is_equation_line("\\int_0^\\infty e^{-x} dx = 1")
    assert is_equation_line("a + b = c")
    assert not is_equation_line("This is a sentence with the word equation.")
    assert not is_equation_line("Figure 1 shows the result.")
    assert not is_equation_line("Introduction")
    assert not is_equation_line("A very long prose line " * 10)


def test_equation_regions_whole_block_and_mixed():
    # A block that is entirely math (plus a numeric label) is one candidate.
    math_region = Region("E = mc^2\n(1)", (20, 100, 300, 140), 20)
    # A prose block containing one inline formula is not a candidate.
    prose_region = Region("We use E = mc^2 in this section.", (20, 200, 400, 220), 20)
    page = Page(1, 600, 800, [math_region, prose_region])
    regions = equation_regions(page)
    assert len(regions) == 1
    assert regions[0].bounds == math_region.bounds


def test_equation_latex_sanitization():
    assert _equation_latex("E = mc^2") == "E = mc^2"
    assert _equation_latex("\\[E = mc^2\\]") == "E = mc^2"
    assert _equation_latex("$E = mc^2$") == "E = mc^2"
    assert _equation_latex("\\begin{equation}E = mc^2\\end{equation}") == "E = mc^2"
    assert _equation_latex("```latex\nE = mc^2\n```") == "E = mc^2"
    # Reject unsafe or prose responses.
    assert _equation_latex("\\input{evil}") is None
    assert _equation_latex("\\includegraphics{x}") is None
    assert _equation_latex("This is a sentence.") is None
    assert _equation_latex("") is None
    assert _equation_latex(None) is None
    assert _equation_latex("\\begin{unknown}x\\end{unknown}") is None
    assert _equation_latex("E = {mc^2") is None  # unbalanced braces


@requires_pdf_tools
def test_pdf_unicode_text_compiles_without_code_point_markers(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\begin{document}
• Page limit — 8 pages… café
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    report = convert(incoming, title="Unicode test", trusted=True)
    page_tex = (incoming / "project/sections/page-001.tex").read_text()
    assert r"\textbullet{}" in page_tex
    assert "---" in page_tex
    assert "café" in page_tex
    assert "[U+2022]" not in page_tex
    assert not any("Unicode review" in item["message"] for item in report["diagnostics"])
    compile_tex(incoming / "project")


@requires_pdf_tools
def test_equation_extraction_off_by_default(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
Some text.
\[
E = mc^2
\]
More text.
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    report = convert(incoming, title="", trusted=True)
    assert report["equations_extracted"] == 0
    assert report["equations_transcribed"] == 0
    assert not list((incoming / "project/assets").glob("equation-*.png"))


@requires_pdf_tools
def test_equation_image_fallback_without_transcriber(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
Some text.
\[
E = mc^2
\]
More text.
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    report = convert(incoming, title="", trusted=True, equations=True)
    assert report["equations_extracted"] >= 1
    assert report["equations_transcribed"] == 0
    crops = list((incoming / "project/assets").glob("equation-*.png"))
    assert crops, "expected at least one equation crop"
    page_tex = (incoming / "project/sections/page-001.tex").read_text()
    assert "transcription was unavailable" in page_tex
    assert compile_tex(incoming / "project").is_file()


@requires_pdf_tools
def test_equation_transcription_and_cap(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
Text.
\[
E = mc^2
\]
\[
a^2 + b^2 = c^2
\]
\[
\\int_0^1 x\\,dx = \\frac{1}{2}
\]
\[
\\sum_{i=1}^n i = \\frac{n(n+1)}{2}
\]
\[
\\alpha + \\beta = \\gamma
\]
More text.
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")
    calls = []

    def transcriber(page, png):
        calls.append((page, png))
        assert png.startswith(b"\x89PNG")
        return "E = mc^2"

    report = convert(incoming, title="", trusted=True, equations=True,
                     equation_transcriber=transcriber)
    assert len(calls) == MAX_EQUATION_TRANSCRIPTIONS
    assert report["equations_transcribed"] == MAX_EQUATION_TRANSCRIPTIONS
    assert report["equations_extracted"] >= MAX_EQUATION_TRANSCRIPTIONS
    assert any("limit reached" in item["message"] for item in report["diagnostics"])
    assert compile_tex(incoming / "project").is_file()


@requires_pdf_tools
def test_equation_transcriber_failure_falls_back(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    (authoring / "main.tex").write_text(r"""\documentclass{article}
\begin{document}
Text.
\[
E = mc^2
\]
More text.
\end{document}
""")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copyfile(compile_tex(authoring), incoming / "source.pdf")

    def failing(page, png):
        raise RuntimeError("model offline")

    report = convert(incoming, title="", trusted=True, equations=True,
                     equation_transcriber=failing)
    assert report["equations_transcribed"] == 0
    assert any("transcription was unavailable" in item["message"] for item in report["diagnostics"])
    assert compile_tex(incoming / "project").is_file()
