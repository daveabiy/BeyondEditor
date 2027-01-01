# Check a scientific claim in the BeyondEditor demo

Does lowering a peak make a measurement more accurate? Use the synthetic
measurements in the demo to check the arithmetic, revise the claim and
restore the original file. You can finish the exercise without TeX or AI.

The original demo sources are licensed under AGPL-3.0-or-later.

## 1. Launch a practice copy

Follow the [quickstart](../README.md#quickstart) for Bash or PowerShell.
It starts the server on a temporary copy. If the demo is already open from
that step, continue here. Keep the terminal open until you finish.

## 2. Open the manuscript and inspect the evidence

1. The root `main.tex` opens automatically on its rendered title and abstract.
   Choose **Edit title** and change "Worked Example" to "My First Draft".
   The exact title command appears below its rendered result. **Done** saves
   through the normal source/backup workflow; **Undo** restores the previous
   edit in this session. Recovery drafts remain in **Return notes, writing
   reminders & recovery**. Setup and license text remain inspectable.
2. Select `ch2_Body/main.tex` from the
   outline and find **Practice with a synthetic example**. Switch between
   **View → Reading size → Section** for wider groupings and **Paragraph** to focus on one block.
3. Inspect the typeset equation and choose **Show LaTeX** beneath it. At sample 3 the average
   is $(2 + 7 + 3) / 3 = 4$. Compare that with the raw peak of 7 in the
   results table. Its stepping stone is **T**, distinct from the neighboring **F**
   figure. **Show LaTeX** beneath the table reveals its exact source.
4. Choose the paragraph containing `\cite{savitzky1964}` and open
   **References** on the activity rail, or click the citation in the manuscript.
   The key should resolve to Savitzky and Golay's paper on
   polynomial smoothing. This exercise uses a simpler moving average.
   Citation details come from `ch4_References/references.bib`.

![Read view with the outline, manuscript navigation, and Project review](figures/live-research-workspace.jpg)

Select **••• → Edit** to work on the current passage. Choose **View** for
reading controls and **Two-pane**. Change the layout and palette in the bottom bar.

![LaTeX source alongside the rendered passage](figures/live-source.jpg)

Open **LaTeX** to edit the active passage beside the rendered
manuscript. It shares the **Edit** draft and normal Save/Undo/recovery path.
Open **Context** from the passage toolbar to look up related manuscript
passages locally. It does not search external papers or call AI automatically.

![Citations showing the bibliography entry for the selected passage](figures/live-references.jpg)

*Citations checks keys against your BibTeX file. The panel also shows
paper suggestions and lets you copy a citation command.*

## 3. Revise the discussion and restore a backup

1. Open `ch3_Conclusion/main.tex` and select the paragraph that claims
   smoothing made the measurements more accurate. Ask what reference would
   establish accuracy and what repeated measurements would tell you.
2. Replace the claim with a statement supported by the example, such as
   “Smoothing reduced the observed peak from 7 to 4. We would need a known
   reference signal to assess accuracy.” Click **Save** and reopen the
   card to confirm the revision.
3. Open **Tools → Backups**. Find the snapshot for the edited file
   and check its timestamp before restoring it. Reopen the card and confirm
   that the original claim is back.
   [Backup and restore guide](../docs/README.md#privacy-security--backups)

## 4. Preview the PDF

This optional step requires [PDF build tools](../docs/README.md#dependencies-by-feature).
After restoring the backup, expect the original claim. To preview your revision,
apply it again and save first.

Choose **PDF → Full document / chapter → Compile PDF**.
The control identifies both the editing file and compilation target. For an
included demo chapter, the full-document target is the root `main.tex`.
Opening PDF does not start compilation. **Close PDF** returns to the active
passage and reading position.
Inspect the abstract, exercise, discussion and bibliography in the resulting PDF when the viewer is available. Use **Current file** for the selected saved source or **Active block**
for a short preview of its current draft. File/document builds use saved source,
so save your edits first. Earlier output is labelled when you change target,
passage, scope or loaded source. If preview fails, open the
**Build log** and check the first reported error. A blocked Bubblewrap
sandbox prevents BeyondEditor's default PDF build while editing stays
available. [PDF prerequisites](../docs/README.md#installation-options)

In the PDF, compare the solid and outlined bars at sample 3, then find the
accuracy claim in the discussion.

In Bash, to build the trusted starter directly from your practice directory with
pdfLaTeX and BibTeX, run the following in a terminal where
`practice_dir` is still set.

```bash
(
  cd "$practice_dir" &&
  pdflatex -no-shell-escape -halt-on-error main.tex &&
  bibtex main &&
  pdflatex -no-shell-escape -halt-on-error main.tex &&
  pdflatex -no-shell-escape -halt-on-error main.tex
)
```

The resulting `main.pdf` is in the practice directory.
It assembles the LaTeX chapters into an illustrated user guide with a
table of contents. The screenshots used by the guide are bundled in
[figures/](figures/) so the PDF can be built from the practice copy without
access to the repository's documentation directory.

## Optional exercises

### Plan the next revision

Use the ¶ passage field in the bottom bar for direct navigation or **Passage details** to preview
neighboring text without leaving the active block. Open **Writing session** to
leave a next-step note, change reminder settings, or inspect browser recovery.

Try adding **Explain the comparison in Results** in **My Day**. Open the task's
**Details**, add a step, or link it to the Results passage. After adding, choose
**View in Planned** to jump directly to the task. The toolbar's **Tasks** button
counts open work across the project. Completing a task won't mark a passage reviewed.

![Planned shows one open, dated task with a link to the relevant passage](../docs/images/current-tasks.png)

Choose **Focus on task** and set a short writing interval to try pause, resume,
and an optional break. A break never starts on its own. Choose **Schedule
session** on the same task, set a start time and duration, and choose **Preview
calendar event**. **Download calendar event** creates an `.ics` file for you to
import, with no manuscript reference or notes unless you choose to include them.

### Trace a claim across the manuscript

Open **Knowledge graph** on the activity rail and build the index for the root `main.tex`. Select the synthetic example and choose **Trace claim**. Open a candidate passage and inspect its source before drawing a conclusion. Shared terms suggest a connection for review.

![Knowledge graph built from the saved demo](figures/live-graph-built.jpg)

Use **Explain** to preview a question, its selected saved evidence and the provider before requesting an answer. The documented local Qwen request was cancelled before it returned an answer.

![Explain request preview](figures/live-explain-preview.jpg)

### Try a question beside the manuscript

In `ch2_Body/main.tex`, select **Example question** beside the sentence about
stepping stones. This explicitly saves a labelled teaching question without
calling an AI model. Choose **Answer**, type a response, and **Save answer**.
The response folds under the question; the manuscript is unchanged.

Select another sentence for **Ask about this sentence**, or use **AI Review**
to generate questions with a chosen lens. Click the marker again or **Close**
to release the question margin. On narrow screens, the note opens inline
beneath its anchor.

![A saved sentence question and answer beside the manuscript](figures/live-reading-margin.jpg)

Select **Project review** to see saved questions grouped by file. The list
shows each question's source location and whether it has been answered.

![Project review groups saved questions by file and shows section and line information](../docs/images/current-project-review.png)

### Inspect a figure

Figures remain in the main column, with captions underneath. The **Inspect a
figure** lesson supplies two existing screenshots for practising panel selection,
**200%**, dragging or arrow-key panning, and **Fit**. **Open Figure Studio**
provides a larger view; Escape returns to the same figure and panel.

![An inspected figure with panel controls and its caption below](figures/live-figure-zoom.jpg)

### Request a review

To try the optional AI workflow, select the accuracy claim in the discussion and open
**AI Review**. Compare the questions with the evidence in
the manuscript. Use a configured local model if you want to keep inference
on your machine. [Ollama setup](../docs/README.md#set-up-ollama-on-linux-or-wsl2)

![Model selector and connection settings](figures/live-models.jpg)

Use **Tools → Models** to choose a backend and check its connection before
requesting questions.

![AI Review showing the Personalized prompt field and a saved question](figures/live-review.jpg)

*AI Review links questions to specific sentences, shows reviewer personas,
and keeps your answers available when you return to the card.*

To inspect a request without contacting a provider, try the
[scientific-writing preview](../skills/beyondeditor-scientific-writing/README.md).
For a second example, use the [public Fresnel passages](../docs/README.md#worked-explain-example--fresnel-propagation).
Keep private manuscript text and topic names out of screenshots and recordings.

## Find the source file

| File | Role |
| --- | --- |
| [main.tex](main.tex) | Document entry point, title, abstract, and inputs |
| [ch1_Intro/main.tex](ch1_Intro/main.tex) | Installation, launch, and notebook conversion |
| [ch2_Body/main.tex](ch2_Body/main.tex) | Navigation, equation, citation, table, and figure |
| [ch3_Conclusion/main.tex](ch3_Conclusion/main.tex) | Review, editing, and PDF preview |
| [ch4_References/main.tex](ch4_References/main.tex) | Bibliography configuration |
| [ch4_References/references.bib](ch4_References/references.bib) | BibTeX entries |

## Additional projects

Each example has its own `main.tex`. Stop the starter server first, then
in the Bash quickstart terminal, launch one project from your practice copy.

| Project | Exercise |
| --- | --- |
| [Research workflow](examples/research/main.tex) | Inspect the inverse problem in [methods.tex](examples/research/sections/methods.tex). In [results.tex](examples/research/sections/results.tex), test the claim about noisy measurements by considering a negative perturbation. |
| [Advanced LaTeX](examples/advanced/main.tex) | Follow the theorem and proof in [theory.tex](examples/advanced/sections/theory.tex) into [comparison.tex](examples/advanced/sections/comparison.tex), then inspect the table, subfigures, and verbatim text. The PDF requires the TeX Live `subcaption` package. |

```bash
BEYONDEDITOR_PROJECT="$practice_dir/examples/research" ./run.sh --fg
# Or, after stopping the research server:
BEYONDEDITOR_PROJECT="$practice_dir/examples/advanced" ./run.sh --fg
```

To try a custom review, select the Methods paragraph that sets `\lambda=0.01`
and open **AI Review → Personalized**. Ask the selected model to focus on how a
reader could reproduce the choice of ridge penalty, then select **Generate
personalized questions**.

For either example, choose **PDF → Full document / chapter → Compile PDF**.
Check the full source path displayed beside the control.


## Screenshot catalogue

The 51 JPEGs in [figures](figures/) were captured in a live browser session on 23 December 2026. They document the interface at that time. The screenshots include a blank PDF viewer after a successful compilation and a cancelled local explanation request. See [verification](VERIFICATION.md) for the observed results and limits.

### Workspace presets

[classic](figures/layout-classic.jpg) · [discussion](figures/layout-discussion.jpg) · [latex editing](figures/layout-latex-editing.jpg) · [literature review](figures/layout-literature-review.jpg) · [pdf editing](figures/layout-pdf-editing.jpg) · [research workspace](figures/layout-research-workspace.jpg) · [research](figures/layout-research.jpg) · [scientific review](figures/layout-scientific-review.jpg) · [thesis defence](figures/layout-thesis-defence.jpg) · [writing](figures/layout-writing.jpg)

### Palettes

[black](figures/palette-black.jpg) · [follow light dark](figures/palette-follow-light-dark.jpg) · [forest](figures/palette-forest.jpg) · [scholar midnight](figures/palette-scholar-midnight.jpg) · [scholar parchment](figures/palette-scholar-parchment.jpg) · [white](figures/palette-white.jpg)

### Bottom panels

[activity](figures/panel-activity.jpg) · [changes](figures/panel-changes.jpg) · [history](figures/panel-history.jpg) · [output](figures/panel-output.jpg) · [problems](figures/panel-problems.jpg) · [tasks](figures/panel-tasks.jpg) · [transcript](figures/panel-transcript.jpg)

### Live feature captures

[advanced example](figures/live-advanced-example.jpg) · [agent](figures/live-agent.jpg) · [commands](figures/live-commands.jpg) · [compiled guide](figures/live-compiled-guide.jpg) · [context](figures/live-context.jpg) · [diagnostics](figures/live-diagnostics.jpg) · [discuss](figures/live-discuss.jpg) · [equation](figures/live-equation.jpg) · [explain local cancelled](figures/live-explain-local-cancelled.jpg) · [explain preview](figures/live-explain-preview.jpg) · [figure panel b](figures/live-figure-panel-b.jpg) · [figure zoom](figures/live-figure-zoom.jpg) · [figures](figures/live-figures.jpg) · [focus](figures/live-focus.jpg) · [graph built](figures/live-graph-built.jpg) · [graph trace](figures/live-graph-trace.jpg) · [graph](figures/live-graph.jpg) · [history](figures/live-history.jpg) · [models](figures/live-models.jpg) · [pdf](figures/live-pdf.jpg) · [reading margin](figures/live-reading-margin.jpg) · [references](figures/live-references.jpg) · [research example](figures/live-research-example.jpg) · [research workspace](figures/live-research-workspace.jpg) · [review](figures/live-review.jpg) · [search](figures/live-search.jpg) · [settings](figures/live-settings.jpg) · [source](figures/live-source.jpg)
