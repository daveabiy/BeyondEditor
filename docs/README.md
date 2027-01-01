# BeyondEditor guides and reference

Start with the [quickstart](../README.md#quickstart) for a working editor.
If you already have a project open, choose the task below.

| Task | Guide |
| --- | --- |
| Set up a machine | [Dependencies](#installation-options) · [Conda](#conda-or-mamba) · [Remote access](#remote-access-and-desy-maxwell) · [Desktop preview](desktop.md) |
| Open or create a project | [Existing LaTeX](#open-an-existing-project) · [Notebook](notebook-to-latex.md) · [PDF](#import-a-pdf) · [Templates](#reuse-an-academic-template) · [Overleaf](#overleaf-git-sync) |
| Edit and check a draft | [Workspace](#workspace-and-demo) · [PDF preview](#compile-a-preview) · [Figures](#inspect-a-figure) · [Citations](#literature--citation-engine) |
| Review evidence | [Explain](#explain-a-saved-passage) · [Writing skills](#scientific-writing-skills) · [Project review](#review-evidence-across-passages) · [Batch CLI](batch-review.md) |
| Configure optional AI | [Backends](#choose--set-up-an-ai-backend) · [Ollama](#set-up-ollama-on-linux-or-wsl2) · [Agent access](agent-environment.md) |
| Manage work | [Tasks and calendar](#plan-a-writing-session) · [Privacy and recovery](#privacy-security--backups) |
| Diagnose a problem | [Settings and launcher flags](#configuration-reference) · [Troubleshooting](#troubleshooting) |
| Develop or cite BeyondEditor | [Architecture](#system-architecture) · [Parser CLI](#standalone-latex-parser--cli) · [Tests](#running-the-test-suite) · [Citation](#citation-and-archived-versions) · [Documentation inventory](inventory.md) |

## Installation Options

For a first installation, open `start.html` from the downloaded repository; no
Python server is needed to read it. In a running session use **Tools → Setup &
help**. Review a listed command and choose **Run check** to see its output, exit
code and next step. Checks run on the server, with bounded output and a ten-second
limit. They do not install packages or run arbitrary pasted commands.

An optional **Explain this with Qwen** action uses the Qwen model already selected
under Local vLLM / Ollama in Models & Activity. Review the structured summary before
sending it. Raw logs, paths and manuscript text are excluded; advice cannot execute
commands. Diagnostics remain available if the model is offline.

### Dependencies by feature

| Use case | Software / packages | Notes |
| :--- | :--- | :--- |
| Core Studio | Python 3.9+ from a venv or Conda | Standard library |
| Launcher | Bash | Prints the active local URL |
| PDF and isolated repair | TeX Live, BibTeX, and functioning Linux bubblewrap namespaces | Install XeLaTeX, LuaLaTeX, or Biber when the manuscript needs them |
| PDF import | Poppler utilities, util-linux and bubblewrap | [Preserve Layout](#import-a-pdf) also needs PyMuPDF |
| EPS conversion | Ghostscript (executable or library) and bubblewrap | PDF figures need no EPS conversion |
| Procedural/vector figure previews | PDF prerequisites plus Poppler (`pdftoppm`) | Compiled locally for visible manuscript figures |
| Experimental ChatGPT sign-in | `cryptography` and provider authorization | Check eligibility separately |
| Other AI backends | A provider credential, authorized VS Code bridge, or compatible inference endpoint | Core editing can continue without AI |
| Voice transcription | `faster-whisper` and a transcription model | Optional |
| Read-aloud | `piper-tts` and voice files | Optional |
| Test suite | `pytest` plus the tools for each optional feature | CI reports skips |

Core editing uses the Python standard library. In an activated environment,
upgrade pip with `python -m pip install --upgrade pip` before installing optional
packages from [requirements.txt](../requirements.txt) with
`python -m pip install -r requirements.txt`. On Python 3.15 and later the file
skips both voice packages. Upgrading pip leaves the Python version unchanged.

If installing voice tools fails in `av/logging.pyx` with Cython/`noexcept` errors,
check the Python/PyAV versions, architecture and dependency constraints before
retrying. Prefer a compatible prebuilt wheel rather than editing PyAV source or
installing compilers blindly. See [PyAV installation guidance](https://github.com/PyAV-Org/PyAV/blob/master/docs/overview/installation.rst)
and the [matching reported build error](https://github.com/PyAV-Org/PyAV/issues/1177).
Voice dependencies are optional and do not provide the PDF compiler.

A TeX Live install (`pdflatex` and `bibtex`) is needed for PDF and compiled figure previews. On Ubuntu:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv \
  texlive-latex-recommended texlive-latex-extra \
  bubblewrap poppler-utils util-linux ghostscript
```

On Windows, see the [Tectonic installation guide](https://tectonic-typesetting.github.io/book/latest/installation/index.html)
or use `scoop install tectonic` with Scoop. Engine detection alone does not
establish sandbox support. Isolated compilation requires Linux. Tectonic cache
and bibliography handling remain unverified for this workflow.

### Open an existing project

From the repository root, activate the environment you created in the
[quickstart](../README.md#quickstart). Replace the example path with the folder
containing your root document.

```bash
source .venv/bin/activate
BEYONDEDITOR_PROJECT="/path/to/your/paper" ./run.sh --fg
```

In Windows PowerShell, use the same virtual environment as the quickstart.

```powershell
$env:BEYONDEDITOR_PROJECT = 'C:\path to\paper'
.\run-demo.cmd --fg
```

Check the outline and root filename before saving. If you see another project,
check the [startup settings](#configuration-reference).

`./run.sh` without `--fg` starts the server in the background; stop it with `./run.sh --stop`. If port `8765` is busy, it tries the next five ports and prints the one it chose.

### Create a virtual environment and run the server directly

Use Python 3.9 or newer for core editing. Check `python3 --version` before
creating the environment. Optional dependencies may require newer Python.
Before installing optional packages, run `python -m pip install --upgrade pip`
in the activated environment; upgrading pip does not upgrade Python.

```bash
python3 -m venv .venv &&
source .venv/bin/activate &&
export BEYONDEDITOR_PROJECT=/path/to/your/thesis &&
PYTHONPATH=beyondeditor python3 beyondeditor/server.py --port 8765
```

Activate the existing environment with `source .venv/bin/activate` and verify
it with `python -c "import sys; print(sys.executable)"`. Diagnose the demo before
launch with `python -m beyondeditor.doctor --project demo`. Doctor checks the active
environment and local tools. It leaves project files alone and only attempts
a loopback inference connection when asked with `--probe-local-ai`.

Linux is the reference environment. WSL2 is a candidate for the Bash workflow,
subject to the Doctor sandbox check. Native Windows and macOS have no verified
launcher and sandbox path here. On Debian/Ubuntu, install the system packages
`python3-venv` for environment creation, and `texlive-latex-recommended`,
`texlive-latex-extra` and `bubblewrap` for the example documents and PDF preview.
Install Ghostscript separately for EPS conversion.

For updates, stop BeyondEditor, preserve a backup of your manuscript and
`BEYONDEDITOR_HOME`, and update the code checkout separately. When a stable tag
is available, use `git clone --branch TAG https://github.com/daveabiy/beyondeditor.git`
with the tag listed by the project.

### Conda or Mamba

```bash
git clone https://github.com/daveabiy/beyondeditor.git
cd beyondeditor

mamba env create -f environment.yml
mamba activate refiner

BEYONDEDITOR_PROJECT="$PWD/demo" ./run.sh --fg
```

Open the printed URL in your browser. This environment also installs the optional voice features (`faster-whisper` for dictation, `piper-tts` for read-aloud).

> **Tip:** To keep `refiner` lightweight on machines that do not host local models, leave `vllm` uninstalled in `refiner` and point `VLLM_PYTHON` in `.env` to a separate GPU environment that has `vllm`.

### Remote access and DESY Maxwell

On a cluster with the Maxwell modules, load the environment and TeX before starting the server.

```bash
module load maxwell mamba
module load maxwell texlive
mamba activate refiner

python --version   # Must be 3.9 or newer before launching BeyondEditor.
BEYONDEDITOR_PROJECT=/path/to/your/thesis ./run.sh --fg
```

**Working on a remote machine or login node?** BeyondEditor listens by default on `127.0.0.1`. Forward port `8765` instead of exposing it publicly—either with VS Code's **Ports** panel or via SSH:

```bash
ssh -L 8765:127.0.0.1:8765 user@host
```

Then open **`http://127.0.0.1:8765`** in your local browser.

From outside DESY, including when you start BeyondEditor in a FastX4 session, you
can ask BeyondEditor to print a forwarding command through a DESY SSH jump host.
Start BeyondEditor on the node hosting your project session:

```bash
BEYONDEDITOR_PROJECT=/path/to/your/thesis ./run.sh --ssh-jump YOUR_DESY_USER@bastion.desy.de
```

Run the printed SSH command in a terminal on your own computer, keep it
running, and open the printed local browser URL. If the printed destination
hostname is unqualified, substitute the node's full hostname. Add
`--share` when you also need direct access from the trusted cluster network.
See [DESY's external access instructions](https://it.desy.de/services/uco/documentation/external_access).

## Workspace and demo

Try the [moving-average exercise](../demo/README.md) to check one claim
against its source. For other examples, see the [research and advanced
LaTeX projects](../demo/README.md#additional-projects).

In **Research workspace**, the explorer sits beside the manuscript and passage
guide on wider screens. Use the bottom bar to change the layout or palette.
Choose **Classic** for expanded controls.

See [workspace controls](workspace-v2.md) for voice, history and panels.
The [screenshot catalogue](../demo/README.md#screenshot-catalogue) and
[verification report](../demo/VERIFICATION.md) describe the captured session.

![Research workspace in Scholar Midnight](../demo/figures/palette-scholar-midnight.jpg)

### Edit a passage

The document tabs and activity rail provide **Review**, **Context**, **References**, **PDF**, and **Tools**. In Research workspace, use **•••** to reveal passage controls.
Click an active tool again to close its right-hand panel; click a different tool
to switch directly. Find passage-linked **Notes** beside **LaTeX**, **PDF**, and
**AI Review** above the manuscript, including in Focus mode.
Closing a panel retains unsaved drafts.

**LaTeX** edits the exact active passage, sharing **Edit**'s draft
and save/recovery behavior. **Show in Live Render** highlights the sentence at
the source caret. In Live Render, select text and choose **Go to LaTeX**, or
focus a sentence and press **Alt+Enter**, to select its source.

**Show passage in PDF** compiles the saved file or, for unsaved edits, a PDF
preview of just the draft block. Return from PDF with **Go to LaTeX** or
**Go to Live Render**. These buttons link the active passage, not arbitrary
positions clicked inside the PDF.

### Change the reading layout

**View → Appearance** offers Follow Light/Dark,
White, Black, Forest, Midnight and Parchment; selection persists independently
of **View → Layout → Hide/Restore side panels** (Alt+Z).

**View → Reading size** offers **Section**, **Passage**, and **Paragraph**.
Independently, **View → Layout → Two-pane** puts the next block alongside the
active block. Use **Choose block** to pin a read-only reference from any project
file, or **Follow next block** to resume sequential reading. The left pane
retains its normal edit and save controls. On narrow workspaces, the reference
stacks underneath it. Pins are kept while navigating in the current project,
not across project switches or reloads. **Restart** is a separate toolbar button.

Tables have **T** indicators and their own filter; figures retain **F**. The reading
projection supports common `tabular` and `tabularx` tables, standard columns, selected merged cells, captions, rules and inline math. Unsupported structures, custom column types and malformed drafts show a source/PDF fallback. **Show LaTeX** preserves the exact environment.
The [Tufte CSS](https://edwardtufte.github.io/tufte-css/) inspiration is limited to
reading typography and integrated evidence; no external stylesheet or fonts are
required.

Selecting a sentence or question marker opens a reading margin without closing
AI Review, LaTeX, or another open tool. The margin shares the manuscript's
scroll and appears below the sentence when space is tight. Figures and captions
stay in the main column. Select a marker to read its questions, choose **Answer**, then **Save answer**;
the saved answer folds under the question without changing the manuscript.
On desktop, drag the divider next to an open tool to adjust the manuscript width.
You can also focus it with Tab and use Left or Right. Double-click or press Enter
on the divider to restore the default. BeyondEditor remembers the split in your browser.
If AI Review already shows the answer editor, **Answer** focuses it instead of
opening a second copy. Switching tools retains the recovery draft.

Use **Previous** or **Next** above the manuscript, or open **Block N of M**
for a direct jump. **Passage details** shows the reading estimate and opens
neighboring previews on request. To suppress previews entirely, use
**View → Layout**. The upper navigation and bottom action bar stay
aligned with the manuscript as it shifts.

The passage toolbar offers **Read**, **Edit**, **AI Review**, **Grammar**,
**Tasks**, and **Context**. **Add passage** is in the bottom action bar.
Opening Context looks up related passages locally; **Compare with AI** is
separate. The block navigation row shows **Reviewed today** and **Focus
session** beside **Project review**. Click the review count to change its
default target of five blocks.

At the last block, **Next section** becomes available once all blocks in the
current file are marked reviewed. It opens the next file in outline order.
The large arrows in the bottom action bar move between sections in outline
order without waiting for review completion. The smaller chevrons move between passages.

### Compile a preview

The [bundled quickstart manuscript](../demo/README.md) opens on the rendered title
and abstract in `demo/main.tex`. **Edit title → Done** saves an exact-span edit;
**Undo** restores the preceding editing session. **PDF** opens controls
without compiling. Choose **Active block** for a draft preview, **Current file**
for the saved file with its own or inherited preamble, or **Full document / chapter**
to follow the include ancestry to its root. Check the editing and compilation
paths, then choose **Compile PDF**. File/document builds exclude unsaved drafts.
**Close PDF** restores your passage and scroll position. Failed builds do not
display an older PDF as their result; the manuscript preview stays usable without TeX.
BeyondEditor converts required EPS images in its build cache using Ghostscript
(`gs` or `libgs`), without enabling LaTeX shell escape (up to 16 images per build).

For documents in a subdirectory, previews and repairs also search beside the selected document for local classes, inputs, figures and bibliography files; the project root remains the first search location.

#### Review a repair

In **Tools → LaTeX Diagnostics**, inspect the diff before approving a validated
repair. BeyondEditor keeps snapshots from before the first and latest approved
isolated repairs. Restore the latest repair or all AI-repaired files. Restore
stops if a file has changed since the repair or last restore.

Quick AI suggestions go into the draft. Saving one manually uses the ordinary
[backup workflow](#restore-an-earlier-file) and creates no repair restore point.

Use **Install a Python package** in the diagnostics panel to review and confirm
a pip install into the server's active virtual environment or Conda environment.
Install TeX packages separately.

### Inspect a figure

Inline procedural/vector figure previews also require Poppler's `pdftoppm`
(`poppler-utils` on Debian/Ubuntu). They compile locally without an AI request;
ordinary raster images display directly. Images fill the main reading column,
with captions directly below at every screen size. No caption gutter is reserved.

**Inspect figure** or clicking the image enables zoom and pan without moving
the caption. Use **Zoom out**, **Zoom in**, **200%**, and **Fit**; drag or use
arrow keys to pan, and Ctrl+wheel to zoom about the pointer. Ordinary wheel
scrolling still scrolls the manuscript. **Open Figure Studio** opens the larger
split view; Escape returns focus and reading position to the same figure and panel.
Panel buttons use manuscript descriptions when available, otherwise filenames.
These controls do not depend on AI analysis. Source remains unchanged.

After backend updates, restart BeyondEditor as well as refreshing the browser.
If a preview reports that the running server lacks the endpoint, it is an
outdated server, not a LaTeX compilation error. Install any reported missing
dependency, then use **Refresh preview**.

For a Figure block, choose **Inspect figure → Figure & caption review**, or
**Figure review** below the caption, to open **Tools → Figures** without
calling a model. Select **Analyze Figure & Caption** to get clarifying
questions, caption checks, and suggestions for connecting the figure to the
prose. BeyondEditor labels text-only results when the image was not sent.

### Explain a saved passage

1. Choose **AI Review → Explain this passage** or **Explain with this passage**
   on a Context result. In Section view, expand **Topic map → Contains
   subsections** to select methods for comparison.
2. Use **Find Context matches** to search locally. Select up to three related
   passages and four saved review questions. A shared term suggests a comparison.
   Verify the relationship yourself.
3. Choose a depth and optionally ask a question. Select **Preview request** to
   inspect the typeset excerpts, exact TeX, provider, model and host. Check
   truncation, index coverage and omissions before choosing **Generate**.

Preview makes no model call. Its input estimate and output reservation do not
measure actual usage or credits. Explain excludes unsaved edits and review
answers. Cross-file evidence stays within the connected document. If ownership
is unclear, Explain stays in the selected file.

Choose an OpenAI-compatible endpoint, OpenRouter or an authorized ChatGPT
account. A compatible endpoint may be remote. ChatGPT uses your plan without
an enforced output cap. Cancelling stops local waiting, but billing may continue.

#### Check and reuse an explanation

Select a numbered citation to inspect the saved excerpt. Unknown citations
have no link. **Open in manuscript** requires a verified current source.
Check the model's interpretation against the evidence.

Use **Open saved explanation** for a matching result or **Library** to read
offline. A follow-up reuses the evidence and questions plus part of the last
answer. Changed or unresolved evidence blocks follow-ups and preserves the
original result. Choose **Current passage** to change the selection.

Copy or export Markdown with provenance, or choose **Return** to resume work.
The library lives in the `explanations` field of private project review state.
No migration is required. Back up that state separately before downgrading.

#### Worked Explain example — Fresnel propagation

Select a saved passage from the [appendix](example/appendix_theory.tex).
Ask which assumptions distinguish fixed polarisation, monochromaticity
and paraxial propagation. Which result establishes linearity and invertibility?

Check the answer against the selected source. Compare it with the
[model-generated example](example/fresnel-scalar-explanation.tex), which
illustrates a response and requires independent verification.

### Ask and answer review questions

**AI Review** opens with **Review questions**. Choose a built-in perspective or
select **Personalized** next to **Editor**, write what you want BeyondEditor to ask
about, and select **Generate personalized questions**. BeyondEditor sends your
prompt and passage context to the backend and model selected in **Models &
Activity**, including a configured vLLM server. Generated questions are added to
the existing question bank. Select an unmarked sentence for **Ask about this
sentence**.

Select **Project review** beside **Reviewed today** to browse saved questions
grouped by source file, with section and line locations. **Σ Questions** opens
the same list scoped to the current passage. Filter by scope or status, or
open a question's source in AI Review. Browsing does not use a model. The
toolbar count tracks saved cross-passage questions, not daily review progress.

![Project review with a question grouped under its source file](images/current-project-review.png)

This prototype places local questions only when their saved quote matches uniquely.
Insertions before the quote do not change its identity. Missing or ambiguous targets
are labelled **Passage changed**, rather than attached by guessed sentence numbers.
Reattachment controls and section-heading/document-overview placement are deferred;
section and thesis questions remain explicitly scoped in AI Review.
On narrow screens or with side panels hidden, the active note appears directly
after its sentence. Clicking the same marker or **Close** hides it.

### Scientific-writing skills

In **AI Review**, choose **Scientific writing skill** to use a bounded, advisory
route: planning, evidence, scientific review, explanation, editing, figures and
tables, or abstracts and communication. **Preview local request** estimates the
selected context without calling a provider. **Run skill** sends the preview
only after the normal provider confirmation and never persists proposed edits.
The research-integrity policy is applied as a shared guardrail rather than a
claim of automatic plagiarism or authorship detection.

### Review evidence across passages

For a targeted scientific review, select a sentence in a saved paragraph and
choose **Trace evidence** in the reading margin. BeyondEditor checks a small set of
related excerpts using your configured local endpoint, OpenRouter, or ChatGPT sign-in.
It saves at most one question in **Project review**, with a collapsed evidence
trail beside the sentence. Relationships are inferred, not proof of scientific
dependence. If the selected excerpts do not support a question, none is saved.

**Question tone** changes the framing, not the saved question or its evidence.
Neutral, Direct, Supportive, and Socratic work without a model call. **Custom
prompt… → Apply tone** sends only the instructions you enter and asks the model
to select the closest framing. Do not include manuscript excerpts in that field.

In **Project review**, record an answer with its scope and confirm, reject,
or correct the proposed relationship. A correction records your relationship
type and scope without changing the linked passages, and keeps prior decisions
and answers in **Decision history**. An answer is not manuscript verification.
If an evidence paragraph moves but can be uniquely located in the same heading
scope, its link follows it. If reviewed evidence changes or becomes ambiguous,
the old trace shows **Needs recheck** and retains its answer. Select the current
sentence and trace it again; old answers are not applied automatically to new
evidence. Symbol definitions found in the LaTeX are matched within the formula's
section or an enclosing section, not by symbol spelling across the project.

**Generation options** is optional: only **Generate questions** sends evidence
excerpts. Cross-passage questions keep both source links, and the author can
confirm or reject proposed relationships. Cross-passage generation and **Trace
evidence** work with a local OpenAI-compatible endpoint (such as Ollama or vLLM),
OpenRouter, or **Continue with ChatGPT**. On ChatGPT, confirm before sending
saved excerpts using your plan. BeyondEditor still limits input, calls, and saved
questions, but ChatGPT sign-in does not enforce an output-token cap. Custom
trace tone still requires a local endpoint or OpenRouter. The VS Code bridge
does not support cross-passage generation. BeyondEditor does not switch providers.

The run compares related claims, assumptions, and parameter choices in saved
LaTeX, including nested literal `\input`, `\include`, and `\subfile` targets.
Duplicate labels do not resolve to a unique passage, and BeyondEditor does not run
TeX to expand custom macros. If an include is missing or a file is unreadable,
the run reports partial coverage and skips reference-based comparisons. A shared
reference or a different parameter value only proposes a comparison; it does
not establish scientific support or a contradiction.

Project review allows up to 96,000 estimated input and 16,000 reserved output
tokens per run for the local endpoint, versus 32,000 and 7,200 for OpenRouter.
The default per-request context ceilings are 16,384 and 8,192 respectively.
Set `BEYONDEDITOR_THESIS_REVIEW_CONTEXT_TOKENS` to your server's actual context
window if it is smaller. Passage review is unchanged.
See the [Phase 4 evaluation protocol](scientific-review-evaluation.md) for a
controlled comparison of passage questions and evidence tracing.

### Share saved questions with Git

To share saved review questions, open **Project review → Share questions with
Git → Export now**. BeyondEditor writes `beyondeditor-questions.json` in the LaTeX
project root with questions, saved answers, and relative source locations.
**Enable auto-export** to refresh it when questions are generated or answers
are saved. Review the diff before committing and pushing, especially on a
public remote. Disabling auto-export leaves the existing file in place.
This one-way snapshot does not import questions from Git, sync review state,
or serve as input to the Phase 4 evaluator.

### Plan a writing session

Open **Writing session** in the top bar to choose a small list in
**My Day**. **Planned** (also **Tools → Tasks**) shows all project tasks, with
dated and undated work separate. The **Tasks** and **Planned** badges count
all open project tasks; **My Day** counts open tasks selected for today.
After adding a task, select **View in Planned** to jump directly to it.

![Planned with one open task, a due date, and a passage link](images/current-tasks.png)

On a narrow screen, the same counts and task actions are available.

![Narrow screen showing the task count and a Planned task card](images/current-tasks-narrow.png)

Task **Details** holds small steps, notes,
a due date, and an optional link to the current passage. Checking all steps
doesn't complete the task; use **Complete** when you're done. Completion and
deletion each offer immediate **Undo** and do not change source or review state.

My Day starts fresh at local midnight. Yesterday's unfinished selections appear
as suggestions; they aren't added automatically. Legacy passage tasks are
imported once into project data without changing manuscript files. Chapter
`TODO.md` remains read-only. If a passage link is no longer unambiguous, select
the right manuscript block and use **Details → Link to current passage**.

Your return note, review target settings, opt-in reminders, and browser
recovery remain below My Day. **Turn into a task** prefills a title for you to
review; the note itself stays in browser recovery. Click **Writing session**
again to close it without losing your draft. Review counts show marked content
blocks, not writing completeness. Desktop alerts require browser permission
and enabled reminders; BeyondEditor must remain open.

#### Start a focus timer

Open **focus** from the manuscript (or **Writing session → Focus**)
for an unassigned timer, or choose **Focus on task** from My Day or Planned.
Set writing and break lengths, then start explicitly. The manuscript button
shows the countdown and reopens the timer controls. Pause and resume work
across reloads in the same browser profile.
When writing time ends, choose a break, enter an extension, or finish. The
timer never completes a task for you. If you switch projects, you can keep the
timer with the original project, pause it, or cancel the switch. Timer-end
messages are in-app only and are not replayed after reopening the page.

![A focus started for a task, with the countdown beside manuscript navigation](images/current-focus.png)

#### Export a calendar event

Use a task's **Schedule session** to save a one-off appointment separately from
its due date. Choose a date, local start time, and duration. The preview shows
the time zone and end time and asks you to choose an offset if a clock time
occurs twice. **Download calendar event** saves the schedule and exports an
`.ics` file for manual import; it does not connect to a calendar. Re-exporting
the same saved session keeps its event ID, though calendar apps handle
reimports differently. Notes, the relative passage filename, and the calendar
reminder are excluded unless you opt in for that export.

![Calendar preview showing local start, time zone and the download button](images/current-calendar.png)

## Import a PDF

Choose **Preserve Layout** to correct text in a PDF copy. Choose an editable
mode for a new LaTeX project, or preserve page images when appearance matters
more than editing. Use an unencrypted PDF up to 48 MiB and 500 pages.
Processing limits can still prevent import.

For local extraction, install Poppler utilities (`pdfinfo`, `pdfimages`,
`pdftotext`, and `pdftoppm`), util-linux (`prlimit`), and bubblewrap (`bwrap`).
Use BeyondEditor's loopback server directly or through an SSH tunnel. If a
machine cannot run bubblewrap, `BEYONDEDITOR_TRUSTED_PDF_IMPORT=1` is available for
PDFs you trust. It runs the parser without filesystem and network isolation.
The regular BeyondEditor LaTeX toolchain handles compilation separately.

Open **Project → Import PDF**, select a PDF, and choose **Inspect PDF**.

### Preserve Layout (edit text directly)

For a Linux or WSL source install, install the optional editor in BeyondEditor's
environment with `.venv/bin/python -m pip install 'PyMuPDF>=1.26.5,<2'` and
the local PDF import tools listed below. Restart BeyondEditor. Select **Preserve
Layout → Open Preserve Layout**. No LaTeX project is generated.

Select a paragraph on the rendered page. **Smart Fit** joins soft line breaks
and wraps your replacement at word boundaries. Press Enter for a forced break.
Choose **Apply and preview** to see the fitted lines and size. Smart Fit tries
the original area, free space to the right and below, then tighter spacing.
It can reduce the font by up to 10% only if you check the option. It won't
move the next paragraph or flow to another page. If the text still doesn't
fit, shorten it or break long words. Mixed formatting can split a paragraph
into separate blocks.

**Font and style** defaults to **Automatic — regular**. It uses the original
regular font when possible and otherwise uses Helvetica Regular. Choose
**Original PDF font and style** to retain bold or italic styling, or select
Helvetica, Times or Courier in regular, bold, italic or bold italic. You can
apply a style without changing the words. The PDF preview shows the actual
result; the typing area approximates the font.

Use **Undo edit** or **Redo edit** for applied changes, or **Restore original**
to reset a block.
**Export edited PDF** prepares a separate copy with all pages. If the browser
doesn't download it automatically, click the displayed filename or use
**Save PDF as…** in supported browsers. Verify the file before closing.
The link stays available until you apply another edit or close the editor. Changes live
only in memory until export. BeyondEditor retains the uploaded original locally.

The editor starts with the original line positions, size and colour. Embedded font
subsets may lack a usable character map or glyphs. If the original font is
unavailable, select another font. Check the exported copy: spacing
within changed lines can differ. Scans and rotated pages are view-only.
Use unsigned drafts: edits invalidate digital signatures. This is not a
secure redaction tool.

### Reconstruct as a LaTeX project

For conversion without model calls, leave **Recognize display equations**
and **Ask the AI to review the first pages** unchecked. Equation recognition
can send cropped images to the configured model for transcription. The
optional review can send page content. Both can consume model credits.

1. Choose a profile, mode, column count and page range (for example, `1-3, 5`).
   Enable figure extraction if you need separate image crops.
2. Select **Generate LaTeX project**. Open the generated project and compile
   it in **PDF**.
3. Follow the report links back to the original. Check equation symbols,
   numbers, crop boundaries and reading order. Scans may remain images.
   Do not assume tables or references are editable.

After opening the project, use **Project** to find the original PDF, the
source map and an export of the current LaTeX files.

The default mode reconstructs text and infers headings and reading order.
Article, thesis, book, and report profiles select a LaTeX class. The page-size
mode also estimates the paper size. The visual mode uses page images, and the
selective mode accepts page ranges. BeyondEditor retains page images for scans
and pages flagged for visual review. The source map records detected blocks,
source page coordinates, generated files and their line numbers at import. Compare numbers,
symbols, and column order against the original before relying on them.

For the full conversion runbook — mode selection, failure signatures, the
optional AI fidelity review, and verification steps — see the
[PDF to LaTeX skill](../skills/beyondeditor-pdf-to-tex/SKILL.md) and
[beyondeditor/pdf_import/KNOWN_LIMITATIONS.md](../beyondeditor/pdf_import/KNOWN_LIMITATIONS.md).
To extend conversion itself (fonts, figures, equations, tables, bibliography)
or understand where model assistance is allowed, see the
[conversion skill map](../skills/beyondeditor-conversion/SKILL.md).

## Reuse an academic template

Open **Project → Templates** on a local BeyondEditor session. Choose a generic
article, report, book, or thesis template and optionally override the column
count. **Create project copy** applies the template to the current LaTeX root
in a separate folder. Open the copy and compile it for review. The original
project remains available through the Project menu. Use **Start a new manuscript**
to create an empty LaTeX document instead.

Under **Import a template**, choose a ZIP or a standalone `.tex`, `.cls`,
`.sty`, or `.bst` file smaller than 3 MiB. The import panel links to the
publishers' official sources. If a ZIP contains several standalone examples,
enter the example's path inside the archive. BeyondEditor retains the original
import privately and applies the detected class, supported package declarations,
and companion files. Review publisher-specific author metadata, bibliography
commands, and submission settings before compiling or submitting.

After reconstructing a PDF with selectable text, choose **Save PDF layout as
template** in its report. The resulting template reuses the measured paper
size and inferred column layout with another manuscript. It retains no
manuscript text and does not infer a publisher's formatting rules. PDF import
and the built-in Templates menu share the same generic document classes.

## Choose & Set Up an AI Backend

Choose your backend and model in **Tools → Models**. BeyondEditor sends
model-based requests to your selected backend, including a configured vLLM
server. “OpenAI-compatible” describes the API format; it does not mean
requests go to OpenAI. AI Review also links to **Tools → Models**.

| Backend | Best for | Cost / Privacy | Setup |
| :--- | :--- | :--- | :--- |
| **OpenRouter** | Choose from available hosted models | Pay per use; text is sent to OpenRouter and the model vendor | Create a key at [openrouter.ai](https://openrouter.ai) |
| **Continue with ChatGPT** | Experimental account sign-in | Eligibility unverified; inference sends prompts to OpenAI | `pip install cryptography`, then sign in |
| **GitHub Copilot Bridge** | You already use Copilot inside VS Code | Depends on your GitHub Copilot account and model limits | Install [`bridge/`](../bridge/) in VS Code and click Allow |
| **Local vLLM / Ollama / LM Studio** | Run your own model | Prompts go to the configured endpoint | Point `LLM_BASE_URL` in `.env` at your server |

### OpenRouter (Step by Step)

1. Create an account and API key at [openrouter.ai](https://openrouter.ai) (Keys page; add credit for paid models).
2. Start BeyondEditor and open the web UI (press `Ctrl+Shift+R` if you just updated BeyondEditor).
3. Open **Tools → Models**.
4. Set *Active LLM Backend* to **OpenRouter**.
5. Click **Log in with OpenRouter**, or paste your key into the password box and click **Save key**.
6. Pick a model available to your account. Check the selected model before
   sending manuscript text.

For a headless launch, set `OPENROUTER_API_KEY` in the server environment and
replace `MODEL_ID` with an available model ID.

```bash
./run.sh --fg --provider openrouter --model MODEL_ID
```

A key saved in the UI goes to
`~/.beyondeditor/<project>-<hash>/state/openrouter_key.json` by default
(mode `0600` on POSIX). Use **Log out** to remove that copy. An environment
key takes precedence and must be cleared separately.

If OAuth rejects a forwarded or nonstandard port, use the key field instead.

### Continue with ChatGPT (experimental)

This integration uses an OAuth flow implemented in BeyondEditor. Provider support for
this application and account eligibility remain unverified. A ChatGPT subscription
and OpenAI API billing are separate. [OpenAI billing documentation](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)

When this route is enabled, BeyondEditor sends inference requests to OpenAI and asks
the Responses API for `store:false`. The request flag alone establishes no broader
retention guarantee. This route surfaces authorization and usage-limit errors
instead of switching to a paid API key.

1. Install `cryptography` so BeyondEditor can verify the ID-token signature: `pip install cryptography`.
2. Open **Tools → Models**, select **Continue with ChatGPT**, click **Continue with ChatGPT**, and allow plan usage.
3. Pick a model from the list. Headless launch: `./run.sh --provider chatgpt`.

Credentials default to `~/.config/beyondeditor/chatgpt/`. The base directory
follows `XDG_CONFIG_HOME` when set. `BEYONDEDITOR_CHATGPT_DIR` overrides the
entire path. On POSIX, keep the directory at `0700` and files at `0600`.
**Sign out** attempts remote revocation and clears local tokens.

#### Sign in from a remote host

The callback goes to `http://127.0.0.1:<port>/auth/callback` on the browser's
machine. Choose one method.

- Forward the displayed port before clicking the sign-in button. For port
  1455, run `ssh -L 1455:127.0.0.1:1455 user@host`.
- Alternatively, copy `beyondeditor/chatgpt_auth.py` and
  `beyondeditor/chatgpt_login.py` to your laptop. With `cryptography` installed,
  run `python chatgpt_login.py USER@host`. The printed commands transfer
  credentials. Use only a trusted account and verify the destination first.

*Notes & limits:* The provider documents a flow for eligible open-source local apps.
[OpenAI sign-in documentation](https://developers.openai.com/siwc/token-sharing-open-source)

Temperature and max-token controls are unavailable on this route. Structured
output relies on prompting. Figure analysis requires an image-capable model.
The tests substitute provider responses. A live verification requires an
eligible account to sign in, list models, request a question, and sign out.

### GitHub Copilot Bridge

1. Install and sign in to **GitHub Copilot Chat** in the VS Code host that will
   run the bridge. In Remote WSL, use the WSL window and install the extensions
   on that side so the bridge and BeyondEditor share loopback and the home directory.
2. Open `bridge/` as a folder in the WSL VS Code window, then press **F5**
   to launch the extension in an Extension Development Host. Keep both windows
   open. For a permanent installation, package the extension as a VSIX and use
   **Extensions → ... → Install from VSIX** in the WSL window.
3. Use **Developer: Show Running Extensions** in the WSL window to verify
   **BeyondEditor Copilot Bridge** and **GitHub Copilot** run in the WSL host.
   The bridge is separate from Copilot Chat; installing Chat alone does not
   register the BeyondEditor commands. Use **BeyondEditor: Show Copilot Bridge Status**
   to see the actual loopback port (8003 by default, higher if busy).
4. When ready, run **BeyondEditor: Authorize & Test GitHub Copilot Bridge** in
that window and complete sign-in/consent. This command can send a short
live test prompt to the cheapest available supported model; just checking
status refreshes model discovery and sends no prompt.
5. Launch with `./run.sh --fg --copilot`, or choose **GitHub Copilot** in
   **Tools → Models**. BeyondEditor requests a selected model or detected lightweight fallback.
   Model access and usage limits depend on your account. If it is unavailable,
   select a model explicitly after checking your plan.

For Copilot triage, grammar, LaTeX fixes and voice polish, the `auto` routine
setting prefers detected Claude Haiku 3.5/4.5/5.5 models, then GPT-4o mini. If none are
advertised it stops without sending the prompt. This is a fixed preference,
not a live price comparison. `selected` uses your interview model instead.

**If it still shows offline:** A missing command means you should check
installation/enablement under **WSL: Installed**, reload that window, and
inspect **Output → Log (Remote Extension Host)** for activation errors.
BeyondEditor and the bridge must use the same WSL home: the extension registers
its selected port and private bearer in `~/.beyondeditor_copilot_bridge.json`.
Do not print, copy or share this file. Connection refused means there is no
listener at the attempted address; compare it with **Show Copilot Bridge Status**.
A 401 means a listener responded but rejected the credentials. Remove stale
`COPILOT_BRIDGE_URL` / `COPILOT_BRIDGE_TOKEN` overrides and use the registered
endpoint. Restart BeyondEditor if you changed its environment, then **Save & Probe**.
An authenticated empty model list means transport works but no models are
available to the bridge yet; authorize and check the account and organization
policy. A missing selected model is not a network failure: choose an advertised
model. A quota or policy rejection on a prompt is a provider error, not evidence
that a different port or bearer is needed. Ollama remains the local default.

[VS Code remote extension installation](https://code.visualstudio.com/api/advanced-topics/remote-extensions#installing-a-development-version-of-your-extension) ·
[VS Code language model consent](https://code.visualstudio.com/api/extension-guides/ai/language-model)

### Local vLLM, Ollama, or LM Studio

The default is [`qwen3:1.7b`](https://ollama.com/library/qwen3:1.7b) through Ollama on `127.0.0.1:11434`. The quantized download is approximately 1.4 GB and can run on a CPU if sufficient memory is available. Local inference does not incur provider API charges. BeyondEditor requests non-thinking mode for Qwen3 models on the default Ollama endpoint to keep responses within the output budget. Existing saved model choices and environment overrides are retained. For a smaller download, select `qwen3:0.6b` in Models. If you run BeyondEditor in WSL2,
run these commands in the same WSL distribution.

#### Set up Ollama on Linux or WSL2

On a shared cluster such as Maxwell, skip the installer below unless an
administrator has approved a system-wide install. It writes to `/usr/local`
and may request `sudo`, even inside a Python virtual environment. Check
`module avail ollama` and `command -v ollama` first. If neither finds Ollama,
ask the cluster team for a supported module or inference endpoint, or select
the Copilot bridge instead. Editing and LaTeX compilation do not require Ollama.

1. Install Ollama with the [official Linux installer](https://docs.ollama.com/linux).

   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. Check that the local API responds.

   ```bash
   curl -fsS http://127.0.0.1:11434/api/version
   ```

   If the installer just started the service, wait a few seconds and retry.
   If the connection is still refused, check `systemctl status ollama` on
   systems that use systemd. If no service is running, run `ollama serve`
   and leave that terminal open.

3. In another terminal, download the model and send a short test prompt.

   ```bash
   ollama pull qwen3:1.7b
   ollama run qwen3:1.7b "Say hello in one sentence."
   ```

   A reply such as “Hello! How can I assist you today?” confirms local
   inference is working. Run `ollama ps` after the test to see where the
   model is loaded. **100% CPU** is expected on CPU-only machines.
   [Ollama model card](https://ollama.com/library/qwen3:1.7b) · [Ollama CPU and GPU status](https://docs.ollama.com/faq#how-can-i-tell-if-my-model-was-loaded-onto-the-gpu)

4. Start BeyondEditor from the repository root.

   ```bash
   source .venv/bin/activate
   BEYONDEDITOR_PROJECT="$PWD/demo" ./run.sh --fg
   ```

   Open **Tools → Models** and select **Local model**. Click
   **Use local Ollama defaults** to fill in `http://127.0.0.1:11434/v1`
   and `qwen3:1.7b` without saving. Leave the API key field blank and
   click **Save & Probe**. This address is for Ollama running on the same
   machine as BeyondEditor. For a shared server, use its own URL and API key;
   a **401 Unauthorized** means that endpoint rejected the credentials. When the local
   model shows **Online**, select a paragraph and request a question in
   **AI Review**.

#### Connect vLLM or LM Studio

To connect an existing vLLM or LM Studio instance, set `LLM_BASE_URL` and
`LLM_MODEL` in `.env` or in the BeyondEditor UI. A default `serve_llm.sh`
instance uses `http://127.0.0.1:8001/v1`.

To serve a model yourself with vLLM on a GPU machine, use `serve_llm.sh` (requires a Python environment with `vllm`).

**Installing vLLM into `refiner` (single-environment setup on a GPU node):**

```bash
ssh user@gpu-node
mamba activate refiner
python3 -m pip install vllm
# Optional: accelerated FP8 / MoE attention kernels on Hopper/Blackwell GPUs
python3 -m pip install flashinfer-python
```

**Keeping `refiner` lightweight (separate vLLM environment):**

If `vllm` is already installed in another Python environment, leave `refiner` untouched and set `VLLM_PYTHON` in your git-ignored `.env` (or on the command line):

```bash
export VLLM_PYTHON=/path/to/vllm-env/bin/python
```

**Reusing downloaded models across users:**

```bash
./serve_llm.sh --models-dir /path/to/models --list
MODEL=Qwen/Qwen3-32B TP=2 GPU=0,1 ./serve_llm.sh --models-dir /path/to/models
# Example for a large FP8 MoE model across 4 GPUs on a custom port:
VLLM_PORT=8002 MODEL=Qwen/Qwen3-235B-A22B-Instruct-2507-FP8 TP=4 GPU=0,1,2,3 \
  ./serve_llm.sh --share --models-dir /path/to/models
```

You can also set `MODELS_DIR` or `VLLM_MODELS_DIR` in `.env`. Both Hugging Face cache layouts (`models--Org--Name/`, optionally inside `hub/`) and plain model folders containing `config.json` are detected automatically. Offline mode is on by default (`VLLM_OFFLINE=0` allows downloads). To share a models folder with a group: `chmod -R g+rX /path/to/models`.

**Sharing one vLLM server across cluster nodes:** By default `serve_llm.sh` listens by default on `127.0.0.1`. To let colleagues on other nodes of the same cluster connect without SSH access to the GPU node, start it with `--share`:

```bash
MODEL=Qwen/Qwen3-32B TP=2 GPU=0,1 ./serve_llm.sh --share
```

`--share` binds `0.0.0.0`, requires an API key, and creates or reuses a `0600` key file at `~/.beyondeditor/vllm_api_key` (never inside the repo). The key is passed via the `VLLM_API_KEY` environment variable so it stays hidden from `ps`. Colleagues point BeyondEditor at `http://<gpu-node>:8001/v1` and enter the key in **Tools → Models** (or in their git-ignored `.env` as `LLM_BASE_URL` and `LLM_API_KEY`). Never commit internal hostnames or API keys to Git.

---

## Configuration Reference

Copy `.env.example` to `.env` (git-ignored). The Bash launcher sources this file as shell code. Use only trusted settings. For direct server startup, set variables in the process environment.

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `BEYONDEDITOR_PROJECT` | See startup order below | Folder containing the root document |
| `BEYONDEDITOR_HOME` | `~/.beyondeditor` | Stores review state, backups, logs, and saved keys |
| `BEYONDEDITOR_HOST` / `BEYONDEDITOR_PORT` | `127.0.0.1` / `8765` | Server bind address and port |
| `BEYONDEDITOR_CONTACT` | `nobody@example.org` | Contact email sent to OpenAlex / Crossref polite pool |
| `TEXLIVE_BIN` | from `PATH` | Directory containing `pdflatex` and `bibtex` |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | `http://127.0.0.1:11434/v1`, `local`, `qwen3:1.7b` | Local OpenAI-compatible server settings |
| `LLM_MAX_TOKENS`, `LLM_TEMPERATURE` | `1400`, `0.25` | Response length and creativity limits |
| `OPENROUTER_API_KEY` | unset | OpenRouter key (overrides a key saved in the UI) |

`run.sh` flags: `--fg`, `--stop`, `--port N`, `--copilot`, `--vllm`, `--provider local_vllm|vscode_bridge|openrouter|chatgpt`, `--model ID`, `--base-url URL`.

The Windows `run-demo.cmd` launcher defaults to `demo`, port `18765` and
`.beyondeditor-local` in the checkout. It respects existing environment values.

To open two projects side by side, run these commands from the BeyondEditor checkout:

```bash
BEYONDEDITOR_PROJECT=/path/to/project-a ./run.sh --port 8765
BEYONDEDITOR_PROJECT=/path/to/project-b ./run.sh --port 2222
```

Open `http://127.0.0.1:8765` and `http://127.0.0.1:2222` in separate tabs. Use
`./run.sh --stop --port 2222` to stop the second server.

On a loopback-only server, starting without `BEYONDEDITOR_PROJECT` reopens the last
project used on that port. The Bash launcher falls back to the project in `.env`, then the working directory.
A `BEYONDEDITOR_PROJECT` passed to the launcher takes precedence. Opening the bundled
demo keeps the last manuscript available for the next launch.

The Project menu keeps recent folders in that browser profile for that port.
BeyondEditor stores the startup path in its private data directory outside the
manuscript. Network-shared instances skip project history.

---

## Troubleshooting

| Problem | How to fix it |
| :--- | :--- |
| Page does not open | Check the terminal output for the active URL and port. On a remote host, forward the port via SSH or VS Code. |
| `Address already in use` | A process is already listening on that port. Stop the BeyondEditor instance for that port with `./run.sh --stop --port N` or choose a free port, for example `--port 8770`. |
| The OpenRouter box is missing | Select **OpenRouter** in *Active LLM Backend* first. If the option is missing completely, restart the server and press `Ctrl+Shift+R`. |
| Local model offline | Start Ollama and pull the default model, or confirm that your configured endpoint and model are available. |
| *OpenRouter: log in* badge after saving a key | The key was rejected or has no remaining credit. Check it at [openrouter.ai](https://openrouter.ai). |
| Questions or grammar checks fail with a model error | The chosen model ID is unavailable for your current backend. Pick another model from the dropdown. |
| PDF preview says `pdflatex not found` | Install TeX Live, run `module load maxwell texlive` on Maxwell, or set `TEXLIVE_BIN` in `.env`. |
| Updates not visible after `git pull` | Restart the BeyondEditor server; Python code is loaded once at startup. |
| Python or environment command fails | Run `python3 --version`. Install a supported interpreter and its venv package, create `.venv`, then run `source .venv/bin/activate` from the repository root. |
| Outline is empty or shows a different project | Run `python -m beyondeditor.doctor --project /path/to/your/paper`, check for a root document, and relaunch with that directory in `BEYONDEDITOR_PROJECT`. |
| PDF shows earlier content | Check the editing path, compilation path and scope in **PDF**. Save edits before compiling a file/document. Recompile when the output is labelled earlier or the target changes. |
| BibTeX fails or citations stay unresolved | Check **Build log** for missing BibTeX, database or style files, invalid entries, or mismatched citation keys. |
| Bubblewrap is missing or installed but blocked | Run Doctor. Install the system package or use a Linux host that permits the required namespaces. Editing is still available. |
| Figure, class, or package missing | Read the first missing filename in the build log. Check project-relative paths and case. Install the corresponding TeX package or restore the project-local dependency. For EPS also check Ghostscript. |
| Undefined control sequence | Check the spelling and whether the selected document includes the preamble defining the command. Test **Full document / chapter** from the intended root. |
| ChatGPT authorization rejected | Review the displayed sign-in status and provider eligibility. Use local editing or configure a separate backend explicitly. |
| WSL project is unreadable or edits fail | Check ownership and write permissions. Reproduce in a copy on the Linux filesystem to distinguish Windows mount behavior from a project error. |

---

## System Architecture

BeyondEditor separates its **zero-dependency LaTeX parser** (`beyondeditor/parser/`) from the **local web app** (`beyondeditor/server.py`, `beyondeditor/index.html`, `beyondeditor/calm.js`).

```mermaid
flowchart TB
    subgraph Storage ["📁 Local Project and State"]
        TEX["📄 LaTeX<br/>(main.tex + chapters/*.tex)"]
        BIB["📚 Bibliography<br/>(references.bib)"]
        CORPUS["📑 Paper Corpus<br/>(OpenAlex CSV Exports)"]
        STATE["💾 Review State &amp; Backups<br/>(~/.beyondeditor/&lt;project&gt;-&lt;hash&gt;/)"]
    end

    subgraph Parser ["⚡ Exact-Line LaTeX Parser (beyondeditor/parser/)"]
        LEXER["Lexer &amp; Tokenizer<br/>(Nested Braces &amp; Verbatim Guard)"]
        SEGMENTER["Block Splitter<br/>(Exact Line Ranges [start, end])"]
        RESOLVER["Include Resolver<br/>(\\input Trees &amp; Cycle Guard)"]
        GRAPH["Project Graph<br/>(Labels, Refs &amp; BibTeX)"]
    end

    subgraph Studio ["🖥️ BeyondEditor Web App (http://127.0.0.1:8765)"]
        OUTLINE["📑 Outline<br/>(Chapters &amp; Progress)"]
        FOCUS["🎯 Stepping-Stone Editor<br/>(One Card at a Time)"]
        INSPECTOR["Right Panel<br/>(LaTeX, PDF, AI Review, Citations)"]
    end

    subgraph Intelligence ["🧠 Pluggable AI Backends"]
        VLLM["Local vLLM / Cluster"]
        OLLAMA["Ollama / LM Studio"]
        BRIDGE["VS Code Copilot Bridge"]
        OPENROUTER["OpenRouter / ChatGPT"]
    end

    TEX --> LEXER
    BIB --> RESOLVER
    CORPUS --> RESOLVER
    LEXER --> SEGMENTER
    SEGMENTER --> RESOLVER
    RESOLVER --> GRAPH
    GRAPH --> Studio
    Studio <--> STATE
    INSPECTOR <--> Intelligence
```

---

## Standalone LaTeX Parser & CLI

Run these commands from the repository root with your virtual environment
active. The [parser](../beyondeditor/parser/) works without the web server or
third-party packages.

### Check references and citations

```bash
python -m beyondeditor.parser.cli check demo/main.tex
```

Pass a file to choose the root explicitly. For a directory, the CLI tries
`main.tex`, `thesis.tex`, `paper.tex` and `root.tex` in order, then the first
top-level TeX file it finds. Review diagnostics by file and line. Errors give
exit status 1. Warnings alone give 0. Literal includes can be followed, but
the parser does not run TeX to expand arbitrary macros.

### Inspect source blocks

```bash
python -m beyondeditor.parser.cli blocks demo/ch2_Body/main.tex
python -m beyondeditor.parser.cli blocks demo/ch2_Body/main.tex --json
```

The table shows one-based line ranges. The editor can group headings with
opening paragraphs, so a displayed passage can cover multiple raw blocks.

### Check bibliography fields and line coverage

```bash
python -m beyondeditor.parser.cli bib-check demo/ch4_References/references.bib
python -m beyondeditor.parser.cli roundtrip demo/main.tex
```

`bib-check` reports missing `title`, `author` and `year` fields. Missing fields
alone leave the exit status at 0. `roundtrip` checks nonblank line coverage.
Use a separate byte comparison if you need to verify line endings.

For model-assisted questions or explanations, use the
[batch CLI](batch-review.md). That workflow needs a running server.

## Literature & Citation Engine

Open **References** on a passage to inspect citation keys. The local BM25
ranker compares text with bibliography entries and local OpenAlex CSV exports.
A high score indicates a text match. Read the paper before citing it.

```mermaid
graph LR
    P[Active Paragraph] --> BM25((BM25 Ranker))
    BIB[Project references.bib] -->|Titles &amp; Abstracts| BM25
    CSV[OpenAlex CSV Export] -->|Titles &amp; Abstracts| BM25
    BM25 --> SUGG[Ranked Paper Cards]
    SUGG --> CITE["Copy \\citep{key}"]
    SUGG --> ADD["+ Add to references.bib"]
```

1. **Your project bibliography (`references.bib`):** Highlights papers already in your `.bib` with a green badge and a 1-click **Copy `\citep{key}`** button.
2. **OpenAlex CSV exports:** Searches local survey exports, shows matching terms, and offers **`+ Add to references.bib`** to fetch clean BibTeX automatically.

---

## Overleaf Git Sync

Use the helper if your project has Overleaf Git access. It prompts for a Git
token and keeps the checkout outside this repository. Replace the sample ID
with the 24-character ID from your project URL.

```bash
project_id=0123456789abcdef01234567
scripts/open_overleaf.sh "$project_id" "" --fg
```

For later sessions, start with a clean working tree. Pull before editing, then
stop the server with Ctrl+C and inspect the changes before sharing them.

```bash
paper="$HOME/beyondeditor-projects/$project_id"
git -C "$paper" pull --rebase
BEYONDEDITOR_PROJECT="$paper" ./run.sh --fg
git -C "$paper" status --short
git -C "$paper" diff
```

Stage only the files you intend to publish. Substitute the actual filename
and check the staged diff before committing to the tracked branch.

```bash
git -C "$paper" add -- main.tex
git -C "$paper" diff --cached
git -C "$paper" commit -m "Refine the methods"
git -C "$paper" push
```

## Privacy, Security & Backups

### Restore an earlier file

1. Save a separate copy of any work you want to keep. Open **Tools → Backups**.
2. Match the filename and timestamp to the edit you want to undo. Restoring a
   snapshot replaces the file, including other passages in it.
3. Restore the snapshot, reopen the passage and check the surrounding text.

The default backup directory is `~/.beyondeditor/<project>-<hash>/state/backups/`.
A backup name starts with the timestamp and encodes path separators as `__`.
BeyondEditor keeps up to 50 backups per file. For manual recovery, copy the
chosen snapshot over the corresponding source file after preserving your draft.

### Check what leaves your machine

The default bind address is `127.0.0.1`. The `--share` flag exposes the server
on all IPv4 interfaces. See the [privacy notice](../PRIVACY.md) before sharing.

- **Private working state:** Review state, the question store, chat logs, and backups stay in `~/.beyondeditor/<project>-<hash>/`. The optional `beyondeditor-questions.json` export is a separate, Git-trackable project file.
- **Safe line-range saves & conflict checks:** Before saving, BeyondEditor verifies the file hasn't changed on disk since you loaded it. If it has, it asks before overwriting.
- **Where your text goes:** When you request AI assistance, BeyondEditor sends the task
  prompt to the selected backend. A prompt can include the active text, nearby
  manuscript context, previous discussion, and an image for figure analysis.
  Local inference stays on the configured host. OpenRouter and its selected
  model provider, OpenAI, or the GitHub Copilot bridge receive the request when
  selected. Online literature searches send your query to the remote index,
  Overleaf sync exchanges files with Overleaf, and the browser fetches KaTeX
  assets from jsDelivr. Local editing and bibliography lookup work without
  enabling an AI backend. **Offline questions** are generated by built-in
  rules and are labelled separately from model output.

---

## Running the Test Suite

```bash
python3 -m pip install pytest
python3 -m pytest -q
```

On DESY Maxwell:

```bash
module load maxwell mamba && mamba activate refiner
python3 -m pytest -q
```

For optional authentication tests, install `cryptography` in the same environment.
For real builds, install TeX Live, BibTeX, and the packages used by the demos.
Sandbox integration tests also need functioning bubblewrap namespaces. The
pytest summary reports which tests were skipped and why when run with
`python -m pytest -q -rs`.

## Citation and archived versions

Use [CITATION.cff](../CITATION.cff) for citation metadata and check the
[component licenses](../README.md#license-and-citation). For reproducible
analysis, record the tag or exact commit you ran. If the maintainers enable
Zenodo archiving, associate the repository with Zenodo, publish a versioned
GitHub release, then record the DOI Zenodo assigns to that version. Verify
the archived title, author, date, and licenses before adding the DOI to the
version's citation.

[← Back to main README](../README.md) · [Contributing](../CONTRIBUTING.md) · [Changelog](../CHANGELOG.md)
