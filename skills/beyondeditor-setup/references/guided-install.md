# Guided first install

Use this workflow for a brand-new user who wants BeyondEditor installed and configured for the work they plan to do. It complements [first launch](first-launch.md) (missing Python or no terminal experience) and [feature routes](feature-routes.md) (repairing one failing feature). The user-facing wizard is `start.html` at the repository root, also served at `/first-start`; it works offline with no server.

## Collect the four decisions first

Ask only for what is unknown. Do not ask the user to run Python to answer these.

1. **Device and OS** — Windows, macOS, Ubuntu, another Linux, a remote/managed machine, or unknown. A remote machine changes where every command runs; a managed machine may block installation.
2. **AI provider** — none for now, a local or remote model server (vLLM/Ollama or any OpenAI-compatible endpoint), the VS Code Copilot bridge, OpenRouter, or ChatGPT sign-in. This mirrors the providers in `get_effective_llm_config()` in `beyondeditor/server.py`. AI is optional; never block core editing on it.
3. **Coding assistant** — VS Code with Copilot (the bridge extension also powers coding help), another agent (point it at `AGENTS.md` and the `skills/` folder), or none.
4. **Planned features** — writing/editing, PDF to LaTeX, layout preservation, compilation, read-aloud, dictation, AI assistance. These match the feature IDs in `beyondeditor/setup_support.py` and the in-app Setup & help panel.

Record the answers, then drive the wizard or the terminal steps for the chosen device.

## Drive the wizard or the terminal

- If the user can open a browser, point them at `start.html` (double-click, or `http://127.0.0.1:8765/first-start` once the server runs). The wizard covers device detection, Python, workspace, feature plans and optional AI.
- If you have terminal access and authorization, follow [first launch](first-launch.md): verify the interpreter, create `.venv`, install dependencies, copy `demo` to a disposable project, run Doctor with a temporary `BEYONDEDITOR_HOME`, then launch. Use `.venv/bin/python` on Linux/macOS and `.venv\Scripts\python.exe` on Windows.
- After creating the venv, activate it before installing: `source .venv/bin/activate` on Linux/macOS or `.venv\Scripts\Activate.ps1` on Windows PowerShell (if PowerShell blocks activation, `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, then retry). Alternatively skip activation and call the venv interpreter directly (`.venv/bin/python -m pip ...`).
- Install Python dependencies after creating the venv. The default is the full list: `python -m pip install -r requirements.txt` (PyMuPDF for layout preservation, cryptography for ChatGPT sign-in, faster-whisper and piper-tts for voice). The minimal alternative for layout preservation only is `python -m pip install "PyMuPDF>=1.26.5,<2"`. The core server and LaTeX parser need only the standard library, so a failed optional install does not block editing.
- The requirements file works on any Python >= 3.9: the voice packages carry a `python_version < "3.15"` marker because their `onnxruntime`/`av` dependencies publish no cp315 wheels yet. On Python 3.15+ pip skips them silently and Doctor reports dictation/read-aloud as missing optional features; everything else installs normally. Do not try to force-install them on 3.15+ — the source build fails with Cython errors.
- System tools are not pip packages. On Ubuntu, when PDF, compile or figure features are planned: `sudo apt update && sudo apt install -y git python3 python3-venv texlive-latex-recommended texlive-latex-extra bubblewrap poppler-utils util-linux ghostscript`. On Windows, recommend Tectonic for LaTeX compilation — it is not in winget; use the official PowerShell drop-script (`iex ((New-Object System.Net.WebClient).DownloadString('https://drop-ps1.fullyjustified.net'))`) or `scoop install tectonic`, then move `tectonic.exe` onto PATH. Note that isolated (sandboxed) compilation remains Linux-only and Tectonic's package cache and bibliography workflow are unvalidated there.
- Never trust an existing `.venv` blindly. A venv copied from another machine or operating system (for example `cp -r` from WSL into Windows) keeps its original `pyvenv.cfg` and its launcher fails with errors like `did not find executable at '/usr/bin\python.exe'` before any Python code runs. Recreate it with `python -m venv .venv --clear` (or delete it first). When copying the repository to a new machine or platform, exclude `.venv`, `__pycache__` and `.pytest_cache`.
- Keep credentials, API keys and provider tokens out of chat and commands; direct the user to the in-app AI settings for sign-in and key entry.

## Tailor the finish to the chosen features

After core launch succeeds, address only the selected features, using [feature routes](feature-routes.md) for each:

- **PDF to LaTeX / layout / compile**: Linux-only in the current build; check Poppler tools, `bwrap`/`prlimit` isolation and the TeX distribution. Never bypass isolation to make a check pass.
- **Read aloud / dictation**: `piper-tts` and `faster-whisper` plus their model downloads; confirm download size before fetching.
- **AI**: verify the effective provider configuration and run the app's connection check. A socket connection does not prove model readiness.
- **Coding assistant**: for the Copilot bridge, confirm the extension is installed and authorized; for other agents, confirm they can read `AGENTS.md` and the skills.

Verify each selected feature with a small end-to-end operation on a demo copy, then report working, partially verified, unsupported or blocked with one concrete next step. Unselected features need no setup now; point the user to Tools → Setup & help inside the app for later.
