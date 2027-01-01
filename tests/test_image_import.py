"""Offline validation for image and scanned-document import.

Model calls are deliberately forbidden in these tests. PDF fixtures are made
with the same local TeX/Poppler tools used by the existing PDF importer.
"""
from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import threading
import time

import pytest

import server as app
from beyondeditor.image_import import inspect as image_inspect
from beyondeditor.image_import import upload
from beyondeditor.pdf_import.extract import _write_png


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("pdflatex", "pdfinfo", "pdftotext", "pdftoppm", "pdfimages", "prlimit")
requires_pdf_tools = pytest.mark.skipif(
    not all(shutil.which(tool) for tool in TOOLS),
    reason="requires TeX Live, Poppler and util-linux",
)


def png_bytes(width=2, height=2):
    return _write_png(width, height, 3, b"\xff\x00\x00" * (width * height))


def jpeg_bytes():
    # A minimal structurally valid baseline JPEG header. The importer only
    # needs bounded metadata; no decoder is used by these tests.
    app0 = b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0 = b"\xff\xc0\x00\x0b\x08\x00\x02\x00\x03\x01\x01\x11\x00"
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


def compile_pdf(root: Path, body: str) -> Path:
    (root / "main.tex").write_text(
        "\\documentclass{article}\n\\usepackage{graphicx}\n"
        "\\begin{document}\n" + body + "\n\\end{document}\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "main.tex"],
        cwd=root, capture_output=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout.decode(errors="replace")
    return root / "main.pdf"


def make_upload(tmp_path: Path, data: bytes, kind: str | None = None) -> Path:
    directory = tmp_path / "import"
    directory.parent.mkdir(parents=True, exist_ok=True)
    upload.save_upload(directory, data, title="Fixture")
    return directory


def test_image_metadata_and_upload_revalidation(tmp_path):
    directory = make_upload(tmp_path, png_bytes())
    record = upload.load_upload(directory)
    assert record["kind"] == "png"
    assert image_inspect.inspect_image(directory)["image_only_pages"] == [1]
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE((directory / "source.png").stat().st_mode) == 0o600

    (directory / "source.png").write_bytes(png_bytes() + b"changed")
    with pytest.raises(ValueError, match="changed"):
        upload.load_upload(directory)


def test_jpeg_metadata_and_malformed_images(tmp_path):
    directory = make_upload(tmp_path, jpeg_bytes())
    info = image_inspect.inspect_image(directory)
    assert info["kind"] == "jpeg"
    assert (info["width"], info["height"], info["pages"]) == (3, 2, 1)

    with pytest.raises(ValueError):
        upload.image_info(b"not an image")
    with pytest.raises(ValueError):
        upload.image_info(png_bytes()[:-4])
    with pytest.raises(ValueError):
        upload.image_info(jpeg_bytes()[:-2])


def test_upload_does_not_delete_existing_directory_on_collision(tmp_path):
    directory = tmp_path / "import"
    directory.mkdir()
    marker = directory / "keep.txt"
    marker.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        upload.save_upload(directory, png_bytes())
    assert marker.read_text(encoding="utf-8") == "keep"


def test_load_upload_rejects_symlink_source(tmp_path):
    directory = make_upload(tmp_path, png_bytes())
    source = directory / "source.png"
    outside = tmp_path / "outside.png"
    outside.write_bytes(png_bytes())
    source.unlink()
    source.symlink_to(outside)
    with pytest.raises(ValueError, match="unavailable"):
        upload.load_upload(directory)


@requires_pdf_tools
def test_pdf_inspection_reports_text_and_image_only_pages(tmp_path):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    pdf = compile_pdf(authoring, "First page text.\n\\newpage\nSecond page text.")
    directory = make_upload(tmp_path, pdf.read_bytes())
    info = image_inspect.inspect_pdf(directory, trusted=True)
    assert info["pages"] == 2
    assert info["text_pages"] == [1, 2]
    assert info["image_only_pages"] == []

    scanned_authoring = tmp_path / "scanned-authoring"
    scanned_authoring.mkdir()
    (scanned_authoring / "page.png").write_bytes(png_bytes(8, 8))
    scanned = compile_pdf(scanned_authoring, "\\thispagestyle{empty}\\includegraphics{page.png}")
    scanned_directory = make_upload(tmp_path / "scanned", scanned.read_bytes())
    scanned_info = image_inspect.inspect_pdf(scanned_directory, trusted=True)
    assert scanned_info["pages"] == 1
    assert scanned_info["text_pages"] == []
    assert scanned_info["image_only_pages"] == [1]


def test_image_import_directory_rejects_traversal_and_symlink(tmp_path, monkeypatch):
    base = tmp_path / "profile"
    base.mkdir()
    monkeypatch.setattr(app, "_DATA_BASE", base)
    handler = object.__new__(app.RefinerHandler)
    with pytest.raises(ValueError):
        handler._image_import_directory("../outside")
    with pytest.raises(ValueError):
        handler._image_import_directory("not-an-id")
    outside = tmp_path / "outside"
    outside.mkdir()
    (base / "image-imports").mkdir()
    identifier = "document-" + "0" * 32
    (base / "image-imports" / identifier).symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        handler._image_import_directory(identifier)


class ImageImportServer:
    def __init__(self, tmp_path: Path, monkeypatch):
        self.root = tmp_path / "project"
        self.root.mkdir()
        (self.root / "main.tex").write_text(
            "\\documentclass{article}\n\\begin{document}\nExisting.\n\\end{document}\n",
            encoding="utf-8",
        )
        self.profile = tmp_path / "profile"
        self.profile.mkdir()
        monkeypatch.setattr(app, "THESIS_ROOT", self.root)
        monkeypatch.setattr(app, "_DATA_BASE", self.profile)
        monkeypatch.setattr(app, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(app, "BACKUP_DIR", tmp_path / "backups")
        monkeypatch.setattr(app, "call_local_llm", lambda *args, **kwargs: pytest.fail("unexpected model call"))
        self.server = app.ThreadedHTTPServer(("127.0.0.1", 0), app.RefinerHandler)
        self.server.project_history_enabled = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def post(self, data: bytes, content_type: str, *, length: str | None = None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(data)) if length is None else length,
            "Origin": f"http://127.0.0.1:{self.server.server_port}",
            "Sec-Fetch-Site": "same-origin",
        }
        connection.request("POST", "/api/image_import/inspect?title=Fixture", body=data, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        connection.close()
        return response.status, json.loads(payload)


def test_image_upload_route_is_local_and_signature_checked(tmp_path, monkeypatch):
    fixture = ImageImportServer(tmp_path, monkeypatch)
    try:
        status, payload = fixture.post(png_bytes(), "image/png")
        assert status == 200, payload
        assert payload["kind"] == "png"
        assert payload["inspection"]["pages"] == 1
        directory = fixture.profile / "image-imports" / payload["id"]
        assert (directory / "source.png").is_file()
        assert not list((fixture.profile / "image-imports").glob("*/upload.json")) == []

        status, payload = fixture.post(png_bytes(), "application/pdf")
        assert status == 400
        assert "signature" in payload["error"]
        status, payload = fixture.post(b"not an image" * 4, "image/png")
        assert status == 400
        status, payload = fixture.post(png_bytes(), "text/plain")
        assert status == 415
        status, payload = fixture.post(png_bytes(), "image/png", length=str(upload.MAX_UPLOAD_BYTES + 1))
        assert status == 413
    finally:
        fixture.close()


def test_image_upload_route_requires_project_history(tmp_path, monkeypatch):
    fixture = ImageImportServer(tmp_path, monkeypatch)
    fixture.server.project_history_enabled = False
    try:
        status, payload = fixture.post(png_bytes(), "image/png")
        assert status == 403
        assert not (fixture.profile / "image-imports").exists()
    finally:
        fixture.close()


def test_failed_inspection_removes_only_the_new_upload(tmp_path, monkeypatch):
    fixture = ImageImportServer(tmp_path, monkeypatch)
    monkeypatch.setattr(app.image_inspect, "inspect_image", lambda directory: (_ for _ in ()).throw(ValueError("bad fixture")))
    try:
        status, payload = fixture.post(png_bytes(), "image/png")
        assert status == 400
        assert payload["error"] == "bad fixture"
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if not list((fixture.profile / "image-imports").glob("*/upload.json")):
                break
            time.sleep(0.01)
        assert not list((fixture.profile / "image-imports").glob("*/upload.json"))
    finally:
        fixture.close()
