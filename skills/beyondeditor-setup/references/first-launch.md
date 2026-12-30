# First launch when Python is missing

Start from the user's knowledge, including no experience with terminals. Explain Python as the program that runs BeyondEditor's server, and a virtual environment as a project-specific place for its libraries. Do not require the user to understand those terms before helping.

## Discover without Python

Use available host metadata or native shell commands. On Linux, inspect `/etc/os-release`, `uname -m`, and `command -v python3`. On macOS, use `sw_vers`, `uname -m`, and `command -v python3`. On Windows PowerShell, use `Get-Command python,py -ErrorAction SilentlyContinue` and OS information from the host. A command or Store alias existing is not proof of a working interpreter: check its version and a small print command.

When no device access exists, ask which operating system they use and whether BeyondEditor will run on that device or on a remote server. If they do not know, explain where to find system information. Do not ask them to run Python to identify a machine that has no Python.

Check whether the chosen distribution of BeyondEditor bundles a runtime before installing a separate interpreter. For a source checkout, read its current README and requirements. This revision requires Python 3.9+ for core editing; select a currently supported stable version compatible with the intended optional feature rather than a prerelease or an obsolete minimum.

## Install for this device

Verify current instructions for the detected OS/version and architecture before offering a concrete installer or command:

- Linux: use the distribution's supported Python packages and its venv package when separately supplied. Consult the distribution package catalog and [Python's Unix guidance](https://docs.python.org/3/using/unix.html). Do not replace the OS-managed Python or use system-wide pip as a bootstrap.
- Windows: use the supported installation route in [Python's Windows guide](https://docs.python.org/3/using/windows.html). Explain installer clicks and opening PowerShell when needed. If a command opens the Store or is still missing, diagnose aliases/PATH and reopen the terminal before reinstalling.
- macOS: use the supported installer described in [Python's macOS guide](https://docs.python.org/3/using/mac.html), matching the OS version and architecture. Do not assume the development-tools interpreter is suitable or install an additional package manager solely as a prerequisite to Python.
- Managed machine or no administrator access: check approved user-level installation or an existing environment/module. Explain any administrator action specifically; do not bypass device controls.

Provide one actionable step at a time for an unfamiliar user: where to click or type, the exact action, expected result and what to report if it differs. Do not present commands for every OS at once. If tools permit authorized installation, do it and check the result; request required execution permission immediately before the concrete change. Never request a password in chat.

## Create the project environment and start

1. Verify the installed interpreter with its version and a harmless print command. Resolve the actual executable when multiple interpreters exist.
2. Locate the existing repository. Do not clone again or install Git just because the user downloaded a ZIP. Explain how to open a terminal in the folder containing `beyondeditor` and `demo`.
3. If `.venv` is absent, create it using the verified interpreter with `-m venv .venv`. If creation fails because venv/ensurepip is missing, install the distribution's corresponding component and retry; do not assume pip can repair this. Preserve an existing environment and diagnose it before replacing anything.
4. Use `.venv/bin/python` on Linux/macOS or `.venv\Scripts\python.exe` on Windows directly for subsequent commands. This avoids activation confusion and unnecessary PowerShell execution-policy changes. Verify the new interpreter before invoking `-m pip` for any optional dependency.
5. Core editing uses the standard library, so the app starts before any pip install. When the user wants optional features, install from the repository's `requirements.txt` (the source of truth for optional libraries): `python -m pip install -r requirements.txt`. For layout preservation only, `python -m pip install "PyMuPDF>=1.26.5,<2"` is enough. Voice tools are the largest downloads; confirm before fetching.
6. Run Doctor on a demo copy with a temporary `BEYONDEDITOR_HOME`, interpret feature warnings separately from core readiness, and launch using this checkout's supported launcher or server command. On Linux, the repository's instruction to use `.venv/bin/python` applies once bootstrap has created it.
7. Confirm the local URL responds and the demo opens. Explain keeping the server terminal open, how to stop it, and how to start it again. Report HTTP readiness separately from visual verification when no browser inspection is available.
8. Continue with the setup skill's feature routes only for the function the user wants next. TeX, voice models and AI login are not prerequisites for core editing.

For validation, use a temporary environment and demo profile. Do not uninstall a working Python to simulate a beginner's machine. State clearly whether a missing-Python scenario was reviewed, simulated or actually exercised; a successful existing-runtime test does not validate installers on other operating systems.
