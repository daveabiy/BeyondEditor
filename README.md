# BeyondEditor Studio

BeyondEditor is a local editor for researchers writing and reviewing scientific
manuscripts in LaTeX. Select a passage, compare the rendered text with its
source, and save the revision directly to your project. You can check a
citation or leave a question beside a sentence without changing the manuscript.

Editing works without a login or AI service. PDF compilation needs a separate
TeX installation and sandbox tools. If your work starts in a notebook, you can
[export saved results to LaTeX](docs/notebook-to-latex.md) without running the code again.

![Manuscript between the file explorer and passage guide](demo/figures/palette-scholar-midnight.jpg)

## Quickstart

Use **Python 3.9 or newer** for core editing. If you need help installing
Python, download and unpack the repository and open [start.html](start.html)
locally in your browser.

If you prefer Git, clone the repository once.

```bash
git clone https://github.com/daveabiy/beyondeditor.git
cd beyondeditor
```

Run the commands for your platform from the folder containing `demo` and
`beyondeditor`. Both examples create a temporary practice copy.

### Linux or macOS with Bash

Linux is the reference environment. For WSL2 or macOS, check the
[platform limits](docs/README.md#installation-options) before planning a PDF build.

```bash
python3 -m venv .venv
source .venv/bin/activate
practice_dir=$(mktemp -d) &&
cp -R demo/. "$practice_dir" &&
python -m beyondeditor.doctor --project "$practice_dir" &&
BEYONDEDITOR_PROJECT="$practice_dir" ./run.sh --fg
```

### Windows with PowerShell

Use the [Windows Python guide](https://docs.python.org/3/using/windows.html)
if `python --version` fails. The launcher uses the virtual environment directly.

```powershell
if (!(Test-Path .venv)) { python -m venv .venv }
$env:PYTHONUTF8 = "1"
$env:BEYONDEDITOR_PROJECT = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
Copy-Item -Recurse .\demo $env:BEYONDEDITOR_PROJECT
.\.venv\Scripts\python.exe -m beyondeditor.doctor --project $env:BEYONDEDITOR_PROJECT --port 18765
if ($LASTEXITCODE -eq 0) { .\run-demo.cmd --fg }
```

### Make your first edit

Check Doctor's **Core Studio** result. If it reports a problem, follow
[troubleshooting](docs/README.md#troubleshooting). Missing optional tools can wait.

1. Open the printed URL, usually `http://127.0.0.1:8765` in Bash or
   `http://127.0.0.1:18765` in PowerShell.
2. In the practice copy, choose **Edit title**, change “Worked Example” and
   select **Done**. Check the rendered title, then try **Undo**.
3. Follow the [demo walkthrough](demo/README.md#2-open-the-manuscript-and-inspect-the-evidence)
   to check a claim against the data and restore a backup.

Keep the terminal open while editing. Press **Ctrl+C** to stop the server.
To edit your own files, [open an existing project](docs/README.md#open-an-existing-project).

## Find a guide

| I want to… | Start here |
| --- | --- |
| Install optional tools or fix a failed check | [Installation](docs/README.md#installation-options) · [Settings](docs/README.md#configuration-reference) |
| Work from a PDF or template | [PDF import](docs/README.md#import-a-pdf) · [Templates](docs/README.md#reuse-an-academic-template) |
| Navigate, plan work or recover an edit | [Workspace](docs/workspace-v2.md) · [Writing sessions](docs/README.md#plan-a-writing-session) · [Backups](docs/README.md#privacy-security--backups) |
| Review a claim across chapters | [Explain](docs/README.md#explain-a-saved-passage) · [Batch review](docs/batch-review.md) |
| Connect an optional model | [Provider setup](docs/README.md#choose--set-up-an-ai-backend) · [Agent permissions](docs/agent-environment.md) · [Privacy](PRIVACY.md) |
| Work with other tools | [Overleaf Git](docs/README.md#overleaf-git-sync) · [Parser CLI](docs/README.md#standalone-latex-parser--cli) |
| Understand or improve the editor | [Architecture](docs/code-map.md) · [Contributing and reporting issues](CONTRIBUTING.md) · [Security](SECURITY.md) |
| Check release status | [Desktop preview](docs/desktop.md) · [Changelog](CHANGELOG.md) · [Demo verification](demo/VERIFICATION.md) |

Before requesting AI assistance, check the destination in **Tools → Models**.
Remote providers receive the submitted context and may charge for use.

[All guides and reference](docs/README.md)

## License and citation

- **Studio:** [AGPL-3.0-or-later](LICENSE).
- **Standalone parser** (`beyondeditor/parser/`): [Apache-2.0](beyondeditor/parser/LICENSE).

See [NOTICE](NOTICE) for component boundaries, third-party notices and earlier
releases. Manuscripts retain their existing ownership and licensing.
Use [CITATION.cff](CITATION.cff) to cite BeyondEditor. Contributions follow the
[contributor agreement](CONTRIBUTOR_CLA.md).
