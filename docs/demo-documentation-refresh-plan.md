# Rebuild the BeyondEditor demo and documentation images

The README should take a new researcher from first launch to one checked edit.
The demo should let that researcher repeat the task in a disposable project.
Use this plan to recapture the interface, revise the illustrated LaTeX guide,
and make each screenshot support a specific instruction.

The [browser and desktop parity skill](../skills/beyondeditor-parity/SKILL.md)
supplies the isolation rules for capture sessions. The earlier
[screenshot plan](task-counts-and-screenshot-plan.md) records the intended
task, focus, calendar and review states. Use this plan for the complete
documentation pass.

## 1. Fix the reader journey before capturing

| Reader question | Primary page | Evidence to show |
| --- | --- | --- |
| What does BeyondEditor do? | [Root README](../README.md) | One current workspace view and a short explanation of source editing |
| Can I start without a model? | Root README quickstart | Doctor result, opened demo and a saved title edit |
| How do I check a claim? | [Demo walkthrough](../demo/README.md) | Equation, table, data figure, citation, revised claim and backup |
| What else can I try? | Demo optional exercises | Context, graph, question margin, figure inspection and provider preview |
| How do I configure a feature? | [Guides and reference](README.md) | A focused procedure and a screenshot only where a control is hard to locate |
| What did the team actually verify? | [Demo verification](../demo/VERIFICATION.md) | Dated results, platform, build and service limits |

Keep the root README short. Put the complete first exercise in the demo
walkthrough, exact settings in the reference, and the same sequence in the
illustrated [LaTeX guide](../demo/main.tex). Cross-link these pages instead
of repeating long setup procedures.

## 2. Establish one reproducible capture session

1. Record the Git commit, operating system, browser version, viewport,
   device scale, application port and capture date in a new section of
   `demo/VERIFICATION.md`. Note which optional services are configured.
2. Make a fresh copy of `demo/` in a temporary directory. Give the server
   a temporary `BEYONDEDITOR_HOME` and a free loopback port. Use a fresh
   browser profile. Confirm the title, root file and active chapter in the
   editor before the first capture. Avoid a shared or private manuscript.
3. Use a fixed desktop viewport for the core set and a 390 px viewport for
   narrow layouts. Keep browser zoom and device scale constant. Choose one
   layout and palette for the main journey; vary them only for the layout
   catalogue. Wait for fonts, images, indexes and UI state to settle.
4. Seed only synthetic demo tasks, answers and review questions. Keep tokens,
   hostnames, user names, logs and private paths outside the frame. Show a
   model request preview before any optional inference. Record an actual
   result only when the selected service returns one.
5. Capture browser images directly from the running app. Keep the original
   full frames until captions and crops are approved. Do not treat a blank
   PDF viewer, a cancelled request or a seeded question as a completed result.

The README's Bash and PowerShell commands create practice copies. For the
capture run, use those commands with a temporary home and explicit port so
the session has isolated review state as well as isolated LaTeX files.
The [demo verification guide](../demo/VERIFICATION.md) documents the PDF
build sequence.

## 3. Capture the main task in reader order

Capture the following states first. A frame should show the named control
and the result of using it. Use concise alt text that describes the visible
state, then put the action in the surrounding prose.

| Order | Action and visible result | Primary destination |
| --- | --- | --- |
| 1 | Open `main.tex` in Research workspace; show outline, title and passage controls | README hero, demo introduction, LaTeX `fig:studio` |
| 2 | Change the title in the practice copy, save, reopen and undo | Demo first edit; add an image only if the save or undo state needs clarification |
| 3 | Open the synthetic example; show Equation `eq:moving-average`, its source and the selected citation | Demo evidence steps; LaTeX source and citation figures |
| 4 | Show the table and `fig:peak` at a readable scale; verify 2, 7, 3 against 3, 4, 10/3 | Demo claim check; no UI screenshot is needed if the LaTeX figure is clear |
| 5 | Open the accuracy claim, make the narrower edit and show the saved text | Demo revision; screenshot only if it clarifies the edit control |
| 6 | Open Backups, select the correct file and timestamp, restore and reopen | Demo recovery procedure |
| 7 | Compile the saved root in PDF, then inspect an actual rendered page and bibliography | Demo PDF step and verification report |

The original accuracy overstatement is an exercise input in
`demo/ch3_Conclusion/main.tex`. Preserve it until the walkthrough and
screenshots have been verified against the revised practice copy. The new
opening in `demo/main.tex` distinguishes the editor screenshots from the
moving-average data figure.

## 4. Capture optional workflows in small groups

| Group | Minimum states | Where to document |
| --- | --- | --- |
| Reading and navigation | Section or paragraph size, two-pane view, command search | Demo optional exercises; workspace guide |
| Evidence and citations | Context result with exact source, citation resolution, graph built, claim trace with opened candidate | Demo; reference for limits |
| Questions and review | Built-in question open, answer saved, Project review by file, local skill preview, model connection view | Demo; review and provider guides |
| Figures | Figure inspection at 200%, second panel fitted, caption still visible | Demo and LaTeX figure lesson |
| Planning | Task linked to Results, My Day count, focus timer, calendar preview, narrow task view | Writing-session guide and demo |
| Output and diagnostics | PDF scope and compilation target, build log when relevant, Problems and History panels | Demo and troubleshooting |
| Other projects | Research example and advanced LaTeX example with correct project root | Demo additional projects |

The old catalogue also has ten layout, six palette and seven bottom-panel
views. Recreate a catalogue view only when the option is still present and
the image helps readers compare choices. Document any removed or renamed
control in the capture manifest. Treat the 51 JPEGs from December 2026 as
historical records until each replacement is verified. Include the PNGs in
`docs/images/` in the same review.

## 5. Maintain an image manifest

Create a table in `demo/VERIFICATION.md` or a nearby Markdown file with one
row per approved image. Use these columns.

| Field | Record |
| --- | --- |
| ID and filename | Stable descriptive name, for example `workspace-research.jpg` |
| Source state | Project, file, passage, layout, palette, viewport and selected control |
| Capture | Commit, date, browser, operating system and whether the state was seeded |
| Verification | Visible result checked, caption checked, reviewer and status |
| Uses | README, demo, reference guide or LaTeX figure label |

Search all Markdown and TeX references before changing a filename. The
LaTeX chapters use `\includegraphics` paths under `demo/figures/`; the
README and demo use images from both `demo/figures/` and `docs/images/`.
Keep a historical file under a distinct name when it documents an older
state. Give a new capture a new filename if replacing the old path would
make an existing caption or figure claim false.

## 6. Rewrite the pages against approved images

1. Update the [root README](../README.md). Check the first-launch commands,
   hero image, first edit and links. Keep optional AI and PDF prerequisites
   visible at the step where they matter.
2. Update the [demo walkthrough](../demo/README.md) in the order of the main
   task, then optional exercises. For each screenshot, write the action,
   expected result and one limit the reader needs at that point.
3. Update the included LaTeX chapters in `demo/` and their captions. Keep
   equation, table, figure labels and citation key aligned with the exercise.
   Recheck the root `main.tex` introduction after any change to the example.
4. Update focused pages in [docs](README.md) only where the new capture
   changes a control name, procedure, result or limitation. Update
   [docs/images/README.md](images/README.md) as an asset index.
5. Date and replace the observed-results section in
   [demo/VERIFICATION.md](../demo/VERIFICATION.md). Report browser PDF
   viewing, native builds, voice and model requests separately. Retain the
   December 2026 session as historical evidence.
6. Review [the presentation script](presentation-film-script.md) only if it
   will be reused. It points at older `current-*.png` files and should not
   silently determine the new product story.

Preserve the synthetic scientific result. A moving average lowers the
central value from 7 to 4, and the neighboring averages rise. The sequence
alone does not establish accuracy. Explain-generated text in
`demo/explanations.md` answered one repeated figure question across many
passages. Use source, captions, equation and table to check any claim before
including it in the guide.

## 7. Check the finished set

- Walk through the README and demo in a fresh temporary profile. Confirm
  every action, control label and expected result in the current app.
- Check all Markdown links, anchors, image paths and alt text. Check every
  LaTeX `\includegraphics` path and figure reference.
- Build each standalone demo root in a temporary copy with shell escape
  disabled. Run BibTeX for roots that need it, resolve references, and inspect
  the resulting pages at reading size. Record any viewer issue separately
  from successful compilation.
- Compare the root README, demo, LaTeX guide and focused reference pages for
  conflicting names, prerequisites, provider behavior and screenshot dates.
- Confirm that captures contain no credentials, private text or local paths.
  Record failed or untested flows honestly in the verification report.

The refresh is complete when a new reader can follow the README into a
working practice copy, complete the claim check and restore, and match each
illustrated step to a current capture. Every retained catalogue image should
have a documented purpose and verified state.
