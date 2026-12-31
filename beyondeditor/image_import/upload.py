# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bounded, signature-checked uploads for image and scanned-PDF import.

The server owns the upload stream and private directory. This module only
validates bytes and records the source; it never executes document content.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import struct

MAX_UPLOAD_BYTES = 48 * 1024 * 1024
MAX_PAGES = 100
MAX_TRANSCRIPTIONS = 3
MAX_IMAGE_BYTES = 8 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURES = (b"\xff\xd8\xff",)


def detect_type(data: bytes) -> str:
    """Return ``png``, ``jpeg`` or ``pdf`` from the file signature, not its name."""
    if data.startswith(PNG_SIGNATURE):
        return "png"
    if data.startswith(JPEG_SIGNATURES):
        return "jpeg"
    if data.startswith(b"%PDF-"):
        return "pdf"
    raise ValueError("Choose a PNG, JPEG, or PDF document.")


def validate_image(data: bytes) -> str:
    """Validate the small set of image headers needed for safe preservation."""
    kind = detect_type(data)
    if kind == "pdf":
        raise ValueError("A PDF upload is required for this operation.")
    if len(data) < 32:
        raise ValueError("The image file is incomplete.")
    if kind == "png":
        if data[12:16] != b"IHDR":
            raise ValueError("The PNG header is invalid.")
        width, height = struct.unpack(">II", data[16:24])
        if not (1 <= width <= 20000 and 1 <= height <= 20000):
            raise ValueError("The image dimensions are outside the supported range.")
        if data[24] != 8:
            raise ValueError("Only 8-bit PNG images are supported.")
        if data[28] != 0:
            raise ValueError("Interlaced PNG images are not supported.")
    else:
        # A JPEG must contain a start-of-frame marker and an end-of-image marker.
        # This is deliberately a structural check, not a full decoder.
        if not data.endswith(b"\xff\xd9") or b"\xff\xc0" not in data and b"\xff\xc2" not in data:
            raise ValueError("The JPEG file is incomplete or uses an unsupported encoding.")
    return kind


def save_upload(directory: Path, data: bytes, *, title: str = "") -> dict:
    """Save one validated upload and return its private, non-sensitive metadata."""
    if not 32 <= len(data) <= MAX_UPLOAD_BYTES:
        raise ValueError(f"Select a document up to {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB.")
    kind = detect_type(data)
    if kind in {"png", "jpeg"}:
        validate_image(data)
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    suffix = {"png": ".png", "jpeg": ".jpg", "pdf": ".pdf"}[kind]
    source = directory / ("source" + suffix)
    source.write_bytes(data)
    try:
        source.chmod(0o600)
    except OSError:
        pass
    clean_title = re.sub(r"[\x00-\x1f\x7f]", "", str(title)).strip()[:180]
    record = {
        "kind": kind,
        "title": clean_title or "Imported image",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "source": source.name,
    }
    (directory / "upload.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def load_upload(directory: Path) -> dict:
    """Load and revalidate an upload before rendering or transcription."""
    record = json.loads((directory / "upload.json").read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("kind") not in {"png", "jpeg", "pdf"}:
        raise ValueError("The image import record is invalid.")
    source = directory / str(record.get("source") or "")
    if source.parent != directory or not source.is_file() or source.is_symlink():
        raise ValueError("The uploaded source is unavailable.")
    data = source.read_bytes()
    if len(data) > MAX_UPLOAD_BYTES or hashlib.sha256(data).hexdigest() != record.get("sha256"):
        raise ValueError("The uploaded source changed or is incomplete.")
    if detect_type(data) != record["kind"]:
        raise ValueError("The uploaded source type changed.")
    if record["kind"] in {"png", "jpeg"}:
        validate_image(data)
    return record
