# SPDX-License-Identifier: AGPL-3.0-or-later
"""Read-only local readiness checks for BeyondEditor Studio."""

from __future__ import annotations

import argparse
import ctypes.util
import errno
import importlib.util
import os
import re
import shutil
import socket
import sys
from pathlib import Path

from .latex_env import probe_compile_sandbox


def _color_enabled() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("BEYONDEDITOR_COLOR"):
        return os.environ["BEYONDEDITOR_COLOR"].lower() not in ("0", "off", "false")
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


_COLOR = _color_enabled()


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


def _ok(text: str) -> str:
    return _c("32", text)


def _warn(text: str) -> str:
    return _c("33", text)


def _bad(text: str) -> str:
    return _c("31", text)


def _dim(text: str) -> str:
    return _c("2", text)


def _head(text: str) -> str:
    return _c("1;36", text)


def _rule() -> str:
    return _dim("─" * 62)


def _row(label: str, status: str, detail: str = "") -> str:
    line = f"  {_c('1', label):<28} {status}"
    if detail:
        line += _dim(f"  {detail}")
    return line


def find_entry_points(project: Path) -> list[Path]:
    pattern = re.compile(r"(?m)^\s*\\documentclass\b")
    preferred = {"main", "paper", "article", "thesis"}
    candidates = []
    for path in project.rglob("*.tex"):
        relative = path.relative_to(project)
        if any(part.startswith(".") for part in relative.parts):
            continue
        try:
            if not path.resolve().is_relative_to(project):
                continue
            if pattern.search(path.read_text(encoding="utf-8", errors="replace")):
                candidates.append(relative)
        except OSError:
            continue
    return sorted(candidates, key=lambda p: (len(p.parts), p.stem not in preferred, p))


def check_port(port: int) -> tuple[bool, str]:
    try:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            return False, "port is already in use. Try another --port."
        return False, "could not bind a loopback socket. Check host or container permissions."
    return True, "available on loopback"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(os.environ.get("BEYONDEDITOR_PROJECT") or "."))
    parser.add_argument("--port", type=int, default=os.environ.get("BEYONDEDITOR_PORT", "8765"))
    parser.add_argument("--probe-local-ai", action="store_true",
                        help="Check TCP connectivity to the configured loopback inference endpoint.")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    project = args.project.expanduser().resolve()
    print()
    print(_head("BeyondEditor Doctor"))
    print(_rule())

    print(_head("Environment"))
    python_ok = sys.version_info >= (3, 9)
    print(_row("Python", _ok(sys.version.split()[0]) if python_ok else _bad(sys.version.split()[0]),
               "" if python_ok else "use Python 3.9 or later"))
    print(_dim(f"  {'':<28} {sys.executable}"))
    environment = sys.prefix != sys.base_prefix or bool(os.environ.get("CONDA_PREFIX"))
    print(_row("Environment", _ok("venv or Conda active") if environment else _warn("system interpreter")))

    print()
    print(_head("Project"))
    project_ok = project.is_dir() and os.access(project, os.R_OK | os.X_OK)
    entries = find_entry_points(project) if project_ok else []
    print(_row("Directory", _ok(str(project)) if project_ok else _bad(str(project))))
    if not project_ok:
        print(_dim("  unreadable or missing; pass a readable directory with --project"))
    elif not os.access(project, os.W_OK):
        print(_warn("  directory is not writable; reading may work, check permissions before editing"))
    if entries:
        print(_row("LaTeX entry points", _ok(", ".join(map(str, entries)))))
    else:
        print(_row("LaTeX entry points", _warn("none detected"), "check the project path and root document"))

    print()
    print(_head("Storage and network"))
    data = Path(os.environ.get("BEYONDEDITOR_HOME") or Path.home() / ".beyondeditor").expanduser().resolve()
    parent = next((p for p in (data, *data.parents) if p.exists()), data)
    data_ok = parent.is_dir() and os.access(parent, os.W_OK | os.X_OK)
    print(_row("State and backups", _ok(str(data)) if data_ok else _bad(str(data))))
    if not data_ok:
        print(_dim("  choose a writable BEYONDEDITOR_HOME"))
    port_ok, port_status = check_port(args.port)
    print(_row(f"Port {args.port}", _ok(port_status) if port_ok else _bad(port_status)))

    print()
    print(_head("LaTeX toolchain"))
    for name in ("pdflatex", "bibtex", "xelatex", "lualatex", "biber"):
        found = shutil.which(name)
        print(_row(name, _ok("available") if found else _warn("missing"),
                   "" if found else "install the corresponding TeX Live package if needed"))
    sandbox_ok, message = probe_compile_sandbox()
    print(_row("Sandbox", _ok(message) if sandbox_ok else _warn(message)))
    gs_ok = bool(shutil.which("gs") or ctypes.util.find_library("gs"))
    print(_row("Ghostscript", _ok("available") if gs_ok else _warn("optional"),
               "" if gs_ok else "install Ghostscript for EPS conversion"))

    print()
    print(_head("Optional features"))
    for package, feature in (("cryptography", "experimental ChatGPT sign-in"),
                             ("faster_whisper", "dictation"), ("piper", "read-aloud")):
        found = importlib.util.find_spec(package) is not None
        print(_row(feature, _ok("dependency available") if found else _warn("optional dependency missing"),
                   "" if found else "see the installation guide"))

    print()
    print(_head("AI backend"))
    provider = os.environ.get("LLM_PROVIDER", "local_vllm")
    recognized = provider in ("local_vllm", "vscode_bridge", "openrouter", "chatgpt")
    # Only echo the provider name when it is a known value; never print
    # arbitrary environment contents (they may carry secrets).
    print(_row("Provider (process environment)",
               _ok(provider) if recognized else _bad("unrecognized")))
    if not recognized:
        print(_dim("  unrecognized provider; check LLM_PROVIDER"))
    print(_dim("  Saved UI settings, credentials, and provider eligibility were not checked."))
    if args.probe_local_ai:
        from urllib.parse import urlsplit

        try:
            endpoint = urlsplit(os.environ.get("LLM_BASE_URL", "http://127.0.0.1:11434/v1"))
            if endpoint.scheme not in ("http", "https") or endpoint.hostname not in ("localhost", "127.0.0.1", "::1"):
                print(_row("Local AI", _bad("unreachable"), "use a loopback HTTP(S) endpoint for this probe"))
            else:
                host = "127.0.0.1" if endpoint.hostname == "localhost" else endpoint.hostname
                port = endpoint.port or (443 if endpoint.scheme == "https" else 80)
                with socket.create_connection((host, port), timeout=2):
                    print(_row("Local AI", _ok("TCP connection established"), "model readiness is untested"))
        except (ValueError, OSError):
            print(_row("Local AI", _bad("connection unavailable"), "check the local inference server"))

    print()
    print(_rule())
    core_ok = python_ok and project_ok and data_ok and port_ok
    if core_ok:
        print(_head(_ok("Core Studio: ready")))
    else:
        print(_head(_bad("Core Studio: check configuration above")))
    if not shutil.which("bibtex"):
        print(_warn("  Bibliographies: install BibTeX to resolve citations in PDF previews."))
    if entries and sandbox_ok and shutil.which("pdflatex"):
        print(_row("PDF preview", _ok("prerequisites available")))
    else:
        print(_row("PDF preview", _warn("blocked"), "under the default isolation policy; editing can continue"))
    print()
    return 0 if core_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
