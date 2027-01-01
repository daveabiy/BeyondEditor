"""Offline tests for bounded, staged LaTeX style proposals.

No provider is called and no active manuscript is modified by these tests.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

import pytest

from beyondeditor import style_update as style


ROOT = """\\documentclass[11pt]{article}
\\usepackage{amsmath}
\\bibliographystyle{plain}
\\begin{document}
\\section{Existing}
Text with 100\\% and \\% escaped percent.
\\end{document}
"""


def proposal(**changes):
    value = {
        "document_class": "article",
        "class_options": "11pt",
        "font": "times",
        "arrangement": "a4",
        "columns": "one",
        "reference_style": "keep",
        "bibliography_style": "keep",
        "notes": "Review the copied layout.",
    }
    value.update(changes)
    return value


def manuscript(tmp_path: Path) -> Path:
    source = tmp_path / "source"
    source.mkdir()
    (source / "main.tex").write_text(ROOT, encoding="utf-8")
    (source / "sections").mkdir()
    (source / "sections" / "body.tex").write_text("Body stays unchanged.", encoding="utf-8")
    return source


def image_uri(data: bytes = b"png fixture") -> str:
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def test_page_selection_is_explicit_and_bounded():
    assert style.page_selection("1-3", 8) == [1, 2, 3]
    assert style.page_selection("1,3", 8) == [1, 3]
    with pytest.raises(ValueError, match="blank"):
        style.page_selection("", 8)
    with pytest.raises(ValueError, match="at most 3"):
        style.page_selection("1-4", 8)
    with pytest.raises(ValueError, match="1 to 8"):
        style.page_selection("9", 8)


def test_reference_text_is_bounded_and_rejects_executable_primitives():
    assert style.reference_text("@article{x, title={A title}}") == "@article{x, title={A title}}"
    for value in (r"\input{secret}", r"\usepackage{xcolor}", r"\newcommand{\x}{y}",
                  r"\begin{document}", r"\immediate\write18{id}"):
        with pytest.raises(ValueError):
            style.reference_text(value)
    with pytest.raises(ValueError, match="24,000"):
        style.reference_text("x" * (style.MAX_REFERENCE_TEXT + 1))


def test_proposal_validation_returns_allowlisted_keys():
    value = style.validate_proposal(proposal(bibliography_style="apa"))
    assert value["document_class"] == "article"
    assert value["bibliography_style"] == "apa"
    assert value["font"] == "times"
    assert "bibliography_style" not in proposal() or proposal()["bibliography_style"] == "keep"
    assert style.validate_proposal({key: val for key, val in proposal().items()
                                    if key != "bibliography_style"})["bibliography_style"] == "keep"
    with pytest.raises(ValueError, match="unsupported fields"):
        style.validate_proposal(proposal(extra="\\input{x}"))
    with pytest.raises(ValueError, match="supported document class"):
        style.validate_proposal(proposal(document_class="article}{bad"))
    with pytest.raises(ValueError, match="supported font"):
        style.validate_proposal(proposal(font="Comic Sans"))
    with pytest.raises(ValueError, match="duplicates"):
        style.validate_proposal(proposal(class_options="11pt,11pt"))


def test_parse_proposal_accepts_only_bounded_json():
    text = "```json\n" + json.dumps(proposal()) + "\n```"
    assert style.parse_proposal(text)["arrangement"] == "a4"
    with pytest.raises(ValueError, match="JSON style proposal"):
        style.parse_proposal("not json")
    with pytest.raises(ValueError, match="too large"):
        style.parse_proposal("x" * (style.MAX_PROPOSAL_BYTES + 1))


def test_prompt_contains_images_not_raw_pdf_or_duplicate_base64():
    source = [{"page": 1, "data_uri": image_uri()}]
    reference = {"kind": "pdf", "pages": [{"page": 2, "data_uri": image_uri(b"reference")}]}
    messages = style.proposal_messages(source, reference, {"class": "article"})
    parts = messages[1]["content"]
    assert len([part for part in parts if part["type"] == "image_url"]) == 2
    evidence = json.loads(parts[1]["text"])
    assert evidence["source_pages"] == [{"page": 1, "kind": "source_snapshot"}]
    assert evidence["reference"] == {"kind": "pdf", "pages": [{"page": 2}]}
    assert "base64" not in parts[1]["text"]
    with pytest.raises(ValueError, match="one to three"):
        style.proposal_messages([], {"kind": "none"}, {})
    with pytest.raises(ValueError, match="one to three"):
        style.proposal_messages(source, {"kind": "pdf", "pages": []}, {})
    with pytest.raises(ValueError, match="invalid"):
        style.proposal_messages(source, {"kind": "raw_pdf", "data": "%PDF-"}, {})


def test_apply_proposal_copies_project_and_resolves_layout_conflicts(tmp_path):
    source = manuscript(tmp_path)
    original = (source / "main.tex").read_bytes()
    result = style.apply_proposal(
        source, tmp_path / "staged", proposal(arrangement="two-column-wide", columns="one"),
        root_file="main.tex", expected_project="project-id",
        expected_root_hash=hashlib.sha256(original).hexdigest(),
    )
    copied = Path(result["project_path"])
    text = (copied / "main.tex").read_text(encoding="utf-8")
    assert r"\documentclass[11pt,onecolumn]{article}" in text
    assert "twocolumn" not in text
    assert r"\usepackage[margin=20mm]{geometry}" in text
    assert r"\usepackage{newtxtext,newtxmath}" in text
    assert "100\\% and \\% escaped percent" in text
    assert (copied / "sections" / "body.tex").read_text() == "Body stays unchanged."
    assert (source / "main.tex").read_bytes() == original
    assert (copied / ".beyondeditor-style.json").is_file()


def test_existing_geometry_is_reported_not_silently_replaced(tmp_path):
    source = manuscript(tmp_path)
    (source / "main.tex").write_text(ROOT.replace("\\usepackage{amsmath}",
        "\\usepackage{amsmath}\n\\usepackage[letterpaper]{geometry}"), encoding="utf-8")
    original = (source / "main.tex").read_bytes()
    result = style.apply_proposal(
        source, tmp_path / "staged", proposal(arrangement="a4"),
        root_file="main.tex", expected_project="project-id",
        expected_root_hash=hashlib.sha256(original).hexdigest(),
    )
    text = (Path(result["project_path"]) / "main.tex").read_text()
    assert text.count(r"\usepackage[letterpaper]{geometry}") == 1
    assert r"\usepackage[a4paper]{geometry}" not in text
    assert any("was not added" in warning for warning in result["warnings"])


def test_bibliography_style_adds_required_package_and_replaces_style(tmp_path):
    source = manuscript(tmp_path)
    original = (source / "main.tex").read_bytes()
    result = style.apply_proposal(
        source, tmp_path / "staged", proposal(bibliography_style="apa"),
        root_file="main.tex", expected_project="project-id",
        expected_root_hash=hashlib.sha256(original).hexdigest(),
    )
    text = (Path(result["project_path"]) / "main.tex").read_text()
    assert r"\usepackage{apacite}" in text
    assert r"\bibliographystyle{apacite}" in text
    assert r"\bibliographystyle{plain}" not in text


def test_apply_proposal_rejects_changed_root_and_unsafe_staging(tmp_path):
    source = manuscript(tmp_path)
    original = (source / "main.tex").read_bytes()
    with pytest.raises(ValueError, match="root changed"):
        style.apply_proposal(source, tmp_path / "staged", proposal(), root_file="main.tex",
                             expected_project="project-id", expected_root_hash="0" * 64)
    with pytest.raises(ValueError, match="outside the active project"):
        style.apply_proposal(source, source / "staged", proposal(), root_file="main.tex",
                             expected_project="project-id",
                             expected_root_hash=hashlib.sha256(original).hexdigest())
    assert not (source / "staged").exists()
    assert (source / "main.tex").read_bytes() == original


def test_saved_record_is_bounded_and_validated_on_reload(tmp_path):
    directory = tmp_path / "job"
    record = {
        "version": 1, "project": "project-id", "root_file": "main.tex",
        "root_sha256": "a" * 64, "source": {"id": "source"},
        "reference": {"kind": "none"}, "proposal": proposal(),
    }
    style.save_proposal(directory, record)
    loaded = style.load_proposal(directory)
    assert loaded["project"] == "project-id"
    assert loaded["proposal"]["font"] == "times"
    with pytest.raises(ValueError, match="already been generated"):
        style.save_proposal(directory, record)
    (directory / "proposal.json").write_text(json.dumps({"proposal": proposal()}))
    with pytest.raises(ValueError, match="record is invalid"):
        style.load_proposal(directory)
    (directory / "proposal.json").write_text(json.dumps(record | {"notes": "x" * style.MAX_RECORD_BYTES}))
    with pytest.raises(ValueError, match="64 KiB"):
        style.load_proposal(directory)
