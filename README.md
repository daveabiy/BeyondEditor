# BeyondEditor Studio

**Think critically. Write independently.**

BeyondEditor is a local workspace for writing and reviewing scientific manuscripts.
Edit your LaTeX files directly, or turn a notebook’s saved outputs into a manuscript.
Optional AI tools help you question claims and examine evidence; you control what
changes. Core editing works without an account or AI service.

[Quickstart](#quickstart) · [Demo walkthrough](demo/README.md) · [Detailed guide](docs/README.md)

<img src="demo/figures/palette-scholar-midnight.jpg" alt="BeyondEditor with the manuscript, file explorer and passage guide" width="100%"/>

## What you can do

- **Write:** edit passages beside their LaTeX source, navigate files and sections, inspect figures and citations, and compile PDFs when TeX is available.
- **Review:** use Explain, Review or Discuss to examine a passage. Trace claims through a local index of saved manuscript files and check the suggested evidence yourself.
- **Publish from notebooks:** export saved figures, tables and code into editable LaTeX without rerunning the notebook.
- **Organize research:** attach tasks to passages, plan writing sessions, and recover earlier work from history and backups.

## Quickstart

New to Python or setting up a new machine? Open **[start.html](start.html)** from
the downloaded folder in your browser. It works before Python is installed.
Once the app is running, choose **Tools → Setup & help** to review and run diagnostic commands.
Commands run on the server and show their output in the panel; they do not install software.
After a check, optionally ask the Qwen model already selected under Local vLLM / Ollama
to explain a reviewed summary. Raw logs and manuscript text are not sent.

Core editing requires **Python 3.9+** and uses only the standard library.

### Linux / macOS

Check `python3 --version`, then run:

```bash
git clone https://github.com/daveabiy/beyondeditor.git &&
cd beyondeditor &&
python3 -m venv .venv &&
source .venv/bin/activate &&
python -m beyondeditor.doctor --project demo &&
BEYONDEDITOR_PROJECT="$PWD/demo" ./run.sh --fg
```

Open the URL printed by the launcher, usually **http://127.0.0.1:8765**.
Select a passage and open **LaTeX** to edit its source; use **•••** for more writing
controls. Follow the [demo walkthrough](demo/README.md) for a guided exercise.
Stop the server with **Ctrl+C**.

To open your own manuscript, launch with:

```bash
BEYONDEDITOR_PROJECT=/path/to/your/paper ./run.sh --fg
```

### Windows (PowerShell)

Install Python from the Microsoft Store using the [Python installation guide](https://docs.python.org/3/using/windows.html).
Clone or download this repository, then open PowerShell in its root folder
(the folder containing `demo` and `beyondeditor`). Check `python --version`.
Use the following commands instead of a version-specific Python installation path:

```powershell
# Create the environment only if it does not already exist.
if (!(Test-Path .venv)) { python -m venv .venv }

# Allow activation in this PowerShell session, then activate.
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

$env:PYTHONUTF8 = "1"
$env:BEYONDEDITOR_PROJECT = "$PWD\demo"
$env:BEYONDEDITOR_HOME = "$PWD\.beyondeditor-local"
$env:BEYONDEDITOR_PORT = "18765"

python -m beyondeditor.doctor --project demo --port 18765
python -u beyondeditor\server.py --port 18765
```

After activation, the prompt normally shows `(.venv)`. If Doctor reports that
Core Studio is not ready, resolve that before starting the server. Open
**http://127.0.0.1:18765** and keep PowerShell open; **Ctrl+C** stops the server.
To use your own manuscript, set `$env:BEYONDEDITOR_PROJECT` to its folder.

For later demo sessions, run `.\run-demo.cmd` from the repository root. It uses
the existing virtual environment directly, so activation is unnecessary.

### Optional dependencies

PDF compilation needs TeX and sandbox tools; voice and some PDF features need
additional packages. Before installing optional packages, run
`python -m pip install --upgrade pip` in your environment. This updates pip,
not Python; optional packages may require a newer interpreter.
See [installation options](docs/README.md#installation-options) for dependencies,
Conda, HPC environments and SSH access.

## Optional AI

Open **Tools → Models** to configure Ollama, vLLM, LM Studio, OpenRouter,
the GitHub Copilot Bridge, or experimental ChatGPT sign-in. Review the selected
provider and material before generating: remote services receive the text you
send and may charge for use.
[Provider setup](docs/README.md#choose--set-up-an-ai-backend) · [Agent permissions](docs/agent-environment.md) · [Privacy](PRIVACY.md)

## Guides and reference

| Need | Guide |
| --- | --- |
| Learn the interface | [Workspace controls](docs/workspace-v2.md) and [demo screenshots](demo/README.md#screenshot-catalogue) |
| Export a notebook | [Notebook-to-LaTeX guide](docs/notebook-to-latex.md) |
| Configure or troubleshoot | [Configuration](docs/README.md#configuration-reference) and [troubleshooting](docs/README.md#troubleshooting) |
| Use other writing tools | [Overleaf Git sync](docs/README.md#overleaf-git-sync) and [standalone parser CLI](docs/README.md#standalone-latex-parser--cli) |
| Contribute or check progress | [Contributing and tests](CONTRIBUTING.md), [changelog](CHANGELOG.md) and [demo verification](demo/VERIFICATION.md) |

## License and citation

- **Studio:** [AGPL-3.0-or-later](LICENSE).
- **Standalone parser** (`beyondeditor/parser/`): [Apache-2.0](beyondeditor/parser/LICENSE).

See [NOTICE](NOTICE) for component boundaries, third-party notices and earlier
releases. Manuscripts retain their existing ownership and licensing.
Use [CITATION.cff](CITATION.cff) to cite BeyondEditor. Contributions follow the
[contributor agreement](CONTRIBUTOR_CLA.md).
