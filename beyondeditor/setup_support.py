# SPDX-License-Identifier: AGPL-3.0-or-later
"""Predefined local diagnostics. No shell, installs, model calls or manuscript reads."""
import os
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

TIMEOUT = 10
OUTPUT_LIMIT = 16384
_RUN_LOCK = threading.Lock()
FEATURES = {
    "editing": ("Writing and editing", ["python"], "The editor is running. Check its Python runtime below."),
    "pdf": ("PDF to LaTeX", ["pdfinfo", "pdftotext", "pdfimages", "pdftoppm", "prlimit", "isolation"],
            "Reconstruction requires a Linux server, Poppler, util-linux and working Bubblewrap isolation. These checks do not read your PDF."),
    "compile": ("Compile a PDF", ["pdflatex", "bibtex", "tectonic", "isolation"],
                "Isolated compilation requires Linux, TeX Live and Bubblewrap. Tectonic is an optional fallback engine used when pdflatex is missing (common on Windows). If these pass, inspect the document’s LaTeX error; .sty packages belong to TeX, not Python."),
    "layout": ("Preserve PDF layout", ["pymupdf", "prlimit", "isolation"],
               "Source layout editing needs PyMuPDF and PDF isolation. Native Windows desktop has a separate trusted-file workflow."),
    "narration": ("Read aloud", ["piper", "voice"],
                  "Piper needs matching .onnx and .onnx.json voice files. Package and file checks do not prove that speech generation or speaker output works."),
    "dictation": ("Dictation", ["python", "av", "whisper", "pip_check"],
                  "Check the transcription library, then allow microphone access in browser site settings. A compatible cached Whisper model is also needed; this check does not download one."),
    "chatgpt": ("ChatGPT sign-in", ["cryptography"],
                "Check the sign-in dependency. Use Models & Activity to check authorization, account availability and connection."),
    "models": ("Local or remote AI", [],
               "Use Models & Activity to check your configured server and model. A client of a remote vLLM server does not need vLLM installed locally."),
}
MODULES = {"av": ("av", "av"), "pymupdf": ("pymupdf", "PyMuPDF"), "piper": ("piper", "piper-tts"),
           "whisper": ("faster_whisper", "faster-whisper"), "cryptography": ("cryptography", "cryptography")}
TOOLS = {"pdfinfo": "-v", "pdftotext": "-v", "pdfimages": "-v", "pdftoppm": "-v",
         "prlimit": "--version", "pdflatex": "--version", "bibtex": "--version",
         "tectonic": "--version"}


def _python(code, *args):
    return [sys.executable, "-I", "-c", code, *args]


def command(check, voice):
    """Resolve only an internal ID. No browser-supplied executable or arguments."""
    unavailable = None
    if check == "python":
        argv = _python("import sys, platform; print('Python', platform.python_version()); print('Virtual environment:', sys.prefix != sys.base_prefix)")
        title, hint = "Python runtime", "Use the first-start guide to check the interpreter used to launch BeyondEditor."
    elif check in MODULES:
        module, distribution = MODULES[check]
        argv = _python(f"import importlib, importlib.metadata; importlib.import_module({module!r}); print({distribution!r}, importlib.metadata.version({distribution!r}))")
        title, hint = distribution + " library", f"Install a compatible {distribution} in the environment running BeyondEditor, then rerun this check."
    elif check == "voice":
        argv = _python("import sys; from pathlib import Path; p = Path(sys.argv[1]); files = (p, p.with_suffix('.onnx.json')); "
                       "print('Voice model:', 'found' if files[0].is_file() else 'missing'); "
                       "print('Voice configuration:', 'found' if files[1].is_file() else 'missing'); "
                       "sys.exit(0 if all(f.is_file() for f in files) else 1)", str(Path(voice).expanduser().resolve()))
        title, hint = "Voice files", "Follow the read-aloud instructions to obtain a matching voice model and configuration, or correct REFINER_PIPER_MODEL on the server."
    elif check == "pip_check":
        argv = [sys.executable, "-I", "-m", "pip", "--isolated", "check"]
        title, hint = "Installed dependency compatibility", "Resolve the reported version conflicts in the server environment. A PyAV Cython/noexcept build failure needs a compatible prebuilt wheel and Python version, not edits to PyAV source."
    elif check in TOOLS:
        path = shutil.which(check)
        argv = [path or check, TOOLS[check]]
        title = check + " version"
        hint = "Install Poppler on the server." if check.startswith("pdf") and check != "pdflatex" else "Install the corresponding TeX Live component on the server." if check in ("pdflatex", "bibtex") else "Install Tectonic (winget install Tectonic, or the official drop-script on Windows)." if check == "tectonic" else "Install util-linux on the supported Linux server."
        if not path:
            unavailable = f"{check} was not found on the server’s PATH."
            if check == "tectonic":
                unavailable += " Tectonic is an optional fallback engine used when pdflatex is missing."
    elif check == "isolation":
        path = shutil.which("bwrap")
        argv = [path or "bwrap", "--unshare-net", "--die-with-parent", "--new-session", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
        for directory in ("/usr", "/lib", "/lib64", "/bin"):
            if os.path.exists(directory):
                argv.extend(["--ro-bind", directory, directory])
        argv.extend(["--", "/usr/bin/true"])
        title = "PDF isolation"
        hint = "If Bubblewrap is missing, install it on the Linux server. If it is installed but namespaces are denied, ask the host administrator about container or namespace permissions. Keep isolation enabled."
        if platform.system() != "Linux":
            unavailable = "This isolation workflow requires a supported Linux server."
        elif not path:
            unavailable = "Bubblewrap (bwrap) was not found on the server’s PATH."
        elif not Path("/usr/bin/true").is_file():
            unavailable = "The isolation check requires /usr/bin/true."
    else:
        raise ValueError("Unknown diagnostic check. Choose one of the listed checks.")
    if (check in MODULES or check in ("python", "voice", "pip_check")) and getattr(sys, "frozen", False):
        unavailable = "This packaged app does not expose a Python command-line interpreter. Use its supported update/setup workflow."
    return {"id": check, "title": title, "argv": argv, "command": subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv),
            "unavailable": unavailable, "next_step": hint}


def catalog(voice, *, layout_only=False):
    features = []
    for key, (title, checks, message) in FEATURES.items():
        if key == "layout" and layout_only:
            checks = ["pymupdf"]
            message = "This desktop build uses its trusted-file confirmation. Source Python checks may not be available in a packaged app."
        features.append({"id": key, "title": title, "message": message,
                         "checks": [{k: v for k, v in command(check, voice).items() if k != "argv"} for check in checks]})
    return {"system": platform.system(), "architecture": platform.machine(), "python": platform.python_version(),
            "features": features}


def _execute(argv):
    """Bound output, lifetime and environment; execute outside the manuscript folder."""
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(LC_ALL="C", PYTHONIOENCODING="utf-8", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    chunks = bytearray()
    overflow = threading.Event()
    with tempfile.TemporaryDirectory(prefix="beyondeditor-check-") as cwd:
        env.update(HOME=cwd, USERPROFILE=cwd, TMPDIR=cwd, TMP=cwd, TEMP=cwd)
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, start_new_session=os.name != "nt")

        def stop():
            try:
                if os.name != "nt":
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
            except ProcessLookupError:
                pass

        def read():
            while True:
                data = proc.stdout.read(1024)
                if not data:
                    break
                remaining = OUTPUT_LIMIT - len(chunks)
                chunks.extend(data[:remaining])
                if len(data) > remaining:
                    overflow.set()
                    stop()
                    break

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        timed_out = False
        try:
            proc.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            timed_out = True
            stop()
            proc.wait()
        reader.join(timeout=1)
        if reader.is_alive():
            stop()
            reader.join(timeout=1)
        if not reader.is_alive():
            proc.stdout.close()
        return proc.returncode, chunks.decode("utf-8", errors="replace"), timed_out, overflow.is_set()


def run_check(check, voice):
    spec = command(check, voice)
    result = {"id": check, "command": spec["command"], "exit_code": None, "duration_ms": 0,
              "status": "unavailable", "output": spec["unavailable"] or "", "next_step": spec["next_step"]}
    if spec["unavailable"]:
        return result
    if not _RUN_LOCK.acquire(blocking=False):
        raise ValueError("Another diagnostic is running. Wait for its result before starting another.")
    started = time.monotonic()
    try:
        code, output, timeout, truncated = _execute(spec["argv"])
        # Terminal escapes are not meaningful in a plain text result. Never interpret output as HTML.
        output = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", output)
        output = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", output)
        result.update(exit_code=code, status="timeout" if timeout else "limited" if truncated else "passed" if code == 0 else "failed",
                      output=output or ("Command completed without output." if code == 0 else "Command returned no output."))
        if timeout:
            result["output"] += "\nStopped after ten seconds."
        if truncated:
            result["output"] += "\nStopped at the output limit."
        if result["status"] == "passed":
            result["next_step"] = "This check passed. Run the other checks for this feature, then return to your work and retry. This is not an end-to-end feature test."
    except OSError:
        result.update(status="failed", output="The server could not start this command. Check executable access and host permissions.")
    finally:
        result["duration_ms"] = round((time.monotonic() - started) * 1000)
        _RUN_LOCK.release()
    return result


# Advice receives only these fixed facts, never raw terminal output or command paths.
FINDINGS = {"none", "missing_tool", "unsupported_runtime", "missing_dependency", "permission_denied",
            "native_library_error", "missing_voice_files", "timed_out", "output_limit", "command_failed"}
STATUSES = {"passed", "failed", "unavailable", "timeout", "limited"}


def diagnostic_summary(result):
    text = result['output'].lower()
    finding = 'none' if result['status'] == 'passed' else 'command_failed'
    if result['status'] == 'unavailable':
        finding = 'missing_tool' if 'path' in text else 'unsupported_runtime'
    elif result['status'] == 'timeout':
        finding = 'timed_out'
    elif result['status'] == 'limited':
        finding = 'output_limit'
    elif 'permission denied' in text or 'operation not permitted' in text:
        finding = 'permission_denied'
    elif 'no module named' in text:
        finding = 'missing_dependency'
    elif 'cannot open shared object' in text or 'dll load failed' in text or 'undefined symbol' in text:
        finding = 'native_library_error'
    elif result['id'] == 'voice' and 'missing' in text:
        finding = 'missing_voice_files'
    return {'id': result['id'], 'status': result['status'], 'exit_code': result['exit_code'], 'finding': finding}


def host_summary():
    distribution = 'unknown'
    if platform.system() == 'Linux':
        try:
            info = platform.freedesktop_os_release()
            distribution = re.sub(r'[^a-zA-Z0-9._ -]', '', info.get('ID', '') + ' ' + info.get('VERSION_ID', ''))[:80]
        except (OSError, AttributeError):
            pass
    return {'system': platform.system(), 'architecture': platform.machine(), 'python': platform.python_version(),
            'distribution': distribution, 'runtime': 'packaged' if getattr(sys, 'frozen', False) else 'venv' if sys.prefix != sys.base_prefix else 'system or Conda'}


def advice_context(feature, checks):
    if not isinstance(feature, str) or feature not in FEATURES or not isinstance(checks, list) or not 1 <= len(checks) <= 8:
        raise ValueError('Run a diagnostic check for this feature before asking Qwen.')
    allowed = FEATURES[feature][1]
    facts, seen = [], set()
    for item in checks:
        if not isinstance(item, dict) or set(item) != {'id', 'status', 'exit_code', 'finding'}:
            raise ValueError('Only the displayed diagnostic summary can be sent.')
        if (not isinstance(item['id'], str) or item['id'] not in allowed or item['id'] in seen
                or not isinstance(item['status'], str) or item['status'] not in STATUSES
                or not isinstance(item['finding'], str) or item['finding'] not in FINDINGS
                or (item['exit_code'] is not None and (type(item['exit_code']) is not int or abs(item['exit_code']) > 2**32))):
            raise ValueError('Invalid diagnostic summary. Run the check again.')
        seen.add(item['id'])
        facts.append(dict(item))
    return {'feature': feature, 'server': host_summary(), 'checks': facts}
