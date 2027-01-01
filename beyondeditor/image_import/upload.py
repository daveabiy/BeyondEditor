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
import shutil
import struct

MAX_UPLOAD_BYTES = 48 * 1024 * 1024
MAX_PAGES = 100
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


def image_info(data: bytes) -> dict:
    """Return bounded structural metadata for a PNG or JPEG upload."""
    kind = validate_image(data)
    if kind == "png":
        width, height = struct.unpack(">II", data[16:24])
        return {"kind": kind, "width": width, "height": height, "pages": 1}
    # Walk JPEG segments instead of searching arbitrary compressed bytes. This
    # also rejects truncated segment lengths and unsupported arithmetic coding.
    position = 2
    width = height = None
    while position + 4 <= len(data):
        if data[position] != 0xFF:
            raise ValueError("The JPEG segment structure is invalid.")
        while position < len(data) and data[position] == 0xFF:
            position += 1
        if position >= len(data):
            break
        marker = data[position]
        position += 1
        if marker == 0xD9:
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            continue
        if position + 2 > len(data):
            raise ValueError("The JPEG file is incomplete.")
        length = struct.unpack(">H", data[position:position + 2])[0]
        if length < 2 or position + length > len(data):
            raise ValueError("The JPEG segment is incomplete.")
        if marker in {0xC0, 0xC1, 0xC2}:
            if length < 8:
                raise ValueError("The JPEG frame header is invalid.")
            height, width = struct.unpack(">HH", data[position + 3:position + 7])
            if not (1 <= width <= 20000 and 1 <= height <= 20000):
                raise ValueError("The image dimensions are outside the supported range.")
            break
        if marker in {0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            raise ValueError("The JPEG encoding is not supported.")
        if marker == 0xDA:
            break
        position += length
    if not width or not height:
        raise ValueError("The JPEG frame header is missing or unsupported.")
    return {"kind": kind, "width": width, "height": height, "pages": 1}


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
        if not data.endswith(b"IEND\xaeB`\x82"):
            raise ValueError("The PNG file is incomplete.")
    else:
        # image_info() performs the authoritative segment walk. Keep the quick
        # check limited to the same baseline/extended/progressive SOF markers.
        if not data.endswith(b"\xff\xd9") or not any(
                marker in data for marker in (b"\xff\xc0", b"\xff\xc1", b"\xff\xc2")):
            raise ValueError("The JPEG file is incomplete or uses an unsupported encoding.")
    return kind


def save_upload(directory: Path, data: bytes, *, title: str = "") -> dict:
    """Save one validated upload and return its private, non-sensitive metadata."""
    if not 32 <= len(data) <= MAX_UPLOAD_BYTES:
        raise ValueError(f"Select a document up to {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB.")
    kind = detect_type(data)
    if kind in {"png", "jpeg"}:
        image_info(data)
    created = False
    try:
        directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        created = True
        suffix = {"png": ".png", "jpeg": ".jpg", "pdf": ".pdf"}[kind]
        source = directory / ("source" + suffix)
        with source.open("xb") as output:
            output.write(data)
        source.chmod(0o600)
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
    except Exception:
        # Remove only a directory created by this call. An existing import
        # directory must never be deleted because of a UUID collision.
        if created:
            shutil.rmtree(directory, ignore_errors=True)
        raise


def load_upload(directory: Path) -> dict:
    """Load and revalidate an upload before rendering or transcription."""
    record = json.loads((directory / "upload.json").read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("kind") not in {"png", "jpeg", "pdf"}:
        raise ValueError("The image import record is invalid.")
    source = directory / str(record.get("source") or "")
    if source.parent != directory or not source.is_file() or source.is_symlink():
        raise ValueError("The uploaded source is unavailable.")
    data = source.read_bytes()
    if (not 32 <= len(data) <= MAX_UPLOAD_BYTES
            or hashlib.sha256(data).hexdigest() != record.get("sha256")):
        raise ValueError("The uploaded source changed or is incomplete.")
    if detect_type(data) != record["kind"]:
        raise ValueError("The uploaded source type changed.")
    if record["kind"] in {"png", "jpeg"}:
        image_info(data)
    return record
