# BeyondEditor workspace UX plan

Status: observation and proposal only. No application changes made.
Baseline: `main`, `5b16cb0`; inspected with the existing staged and unstaged `beyondeditor/index.html` changes in place on 2026-12-27.

## Direction

Keep BeyondEditor's manuscript-first identity and refine its existing VS Code-inspired workspace. Use one consistent shell across layouts; let the selected task change panel visibility and proportions. Preserve readable scientific prose, editable LaTeX, source links, recovery, local use without login and optional AI.

VS Code's documented separation of activity bar, explorer, editor, secondary sidebar, output panel and status bar is the reference: https://code.visualstudio.com/docs/editing/getting-started/userinterface. BeyondEditor already implements these building blocks. The work is consolidation, not adding another navigation system.

## Observed baseline

Started the checkout using `.venv/bin/activate` and `./run.sh --port 8888`, with a disposable demo copy and profile. Background launch ended before inspection, so the active server uses the same command with `--fg`. Used a fresh Chromium context. No AI requests were intentionally submitted.

Captured the initial title view, a chapter heading and a full prose passage. Exercised Research workspace, Writing, LaTeX editing, Scientific review, Research, PDF editing and Classic. Checked Research workspace after resizing to 1280×800, 900×700 and 390×844. These are exploratory observations, not end-to-end acceptance tests; PDF compilation, saving and native desktop behavior were not tested.

| Observation | Evidence | Design consequence |
| --- | --- | --- |
| Existing shell is already close to the desired direction | Activity rail, explorer, tabs, command palette, output drawer, status strip and ten built-in layouts exist | Improve `workspace.css` and `workspace.js` before introducing components |
| Default allocates substantial space to idle tools | At 1440×900: rail 52px, explorer 281px, manuscript pane 704px, companion about 403px; empty Problems drawer 162px high | Hide idle output; make companion optional and resizable |
| Layouts change the shell as well as the task | Research workspace header/status are 48/34px; Writing and other inspected presets use 55/40px and different tool placement | Keep navigation positions and dimensions stable across presets |
| Passage navigation is repeated | Outside the compact Research workspace, arrows, Previous/Next, passage tabs, footer arrows and status jump coexist | One canonical passage navigation row, with shortcuts and status position retained |
| Review is visually crowded | Scientific review stacks skill controls, review actions and Explain configuration beside the manuscript | Show one selected tool with progressive disclosure of configuration |
| Writing gains width but retains administrative chrome | Writing gives the manuscript pane 1394px of width, yet several tool rows precede the reading surface | Preserve bounded prose width while reclaiming height |
| Narrow screens need a different arrangement | At 390×844 the header is 129px; the open drawer and wrapped controls leave no prose visible in the captured state | Use one content pane, compact toolbar and overlay tools |
| Page-level overflow is not the primary mobile issue | Document widths matched 1280, 900 and 390px viewports | Test visible content and internal scrolling, not only horizontal overflow |

No uncaught JavaScript errors were captured during the successful observation runs. An initial automation attempt timed out on the hidden chapter selector; the corrected run selected its actual label programmatically. This does not establish that all user navigation works.

## Proposed space allocation

Desktop starting point, to validate at 1440×900:

```text
┌ Project / location ───── Search and commands ─── Layout / View ┐
│ Rail │ Explorer │ Manuscript / LaTeX / PDF / Notes │ Companion │
│      │          │ Breadcrumb + passage navigation │ tool tabs │
│      │          │                                 │           │
│      │          │       Reading / editing         │ Evidence  │
│      │          │                                 │ / review  │
│      │          ├ Output drawer, when requested ───┴───────────┤
└ Saved / draft state ─ Passage position ───────────── Task state ┘
```

- Start with a 48px activity rail, 240px explorer and 320px optional companion. This leaves approximately 832px for the manuscript when both side panes are open, compared with the observed 704px. Account for borders and resize grips during implementation.
- Collapse the empty output drawer initially. Recover roughly 162px of vertical workspace at the measured desktop size. Keep output one action away and expose diagnostic counts; respect a deliberately opened drawer.
- Use a 44–48px top bar, 36px view tabs, one 32px breadcrumb/navigation row and a 28–32px status strip. These are proposed ranges, not measured improvements.
- Keep prose around 65–80 characters per line with comfortable line spacing. Give equations, figures, tables and source editing the available width. More manuscript area should not mean excessively long prose lines.
- Collapse the explorer first when the center falls below a usable width. Below roughly 1000px, default to one working pane with contextual tools in an overlay or explicit alternate view. Tune the breakpoint against actual content.
- On small screens, retain project/location, pane switcher, passage navigation and save state. Move appearance, output categories and secondary commands into menus. Drawers must not occupy the reading area by default.

## Layouts and visual language

| Task | Main content | Secondary content | Default output |
| --- | --- | --- | --- |
| Writing | Manuscript with Read/Edit | Explorer optional; companion closed | Closed |
| Research | Manuscript | Explorer and Context/Explain | Closed |
| LaTeX editing | Editable source and rendered passage | Adjustable source/render split | Closed; diagnostic count visible |
| Scientific review | Manuscript | Review, Explain or Changes, one selected tool | Open on request |
| PDF / literature work | PDF | Optional outline, source or notes | Closed |
| Discussion / thesis defence | Passage and conversation | Evidence available on demand | Transcript on request |

Keep existing named and custom layouts compatible. Initially group presets in the chooser rather than deleting or renaming them. Separate appearance from layout: selecting Research workspace currently sets Scholar Midnight; a layout change should preserve an explicitly chosen palette.

Use a neutral tool shell, restrained accent color and clear selected-tab indicators. Keep serif typography for rendered prose and system sans-serif for controls; use monospace for source. Reduce nested card borders and large rounded tool containers. Align spacing to a small shared scale. Treat the paper background, ink and shell palette as deliberate independent surfaces. Keep the existing visual character where it supports long reading sessions.

Keep save, unsaved changes, conflicts and recovery states plainly visible. Give icon actions accessible names, tooltips and visible keyboard focus. Active states must have a shape/border cue as well as color. Preserve adequate touch targets even when desktop chrome becomes denser. Verify contrast rather than assuming a palette is accessible.

## Implementation sequence

1. **Unify the shell.** Trace Research workspace-specific rules in `beyondeditor/workspace.css`, preset application in `beyondeditor/workspace.js`, and overlapping rules in `beyondeditor/calm.css` and `beyondeditor/index.html`. Define shared dimensions and spacing. Keep existing handlers and IDs. Review the pre-existing index changes before touching the same regions.
2. **Recover manuscript space.** Collapse idle output, consolidate repeated passage controls, reduce stacked toolbar rows and introduce panel minimum widths. Prototype this first at port 8888 using the demo. Capture before/after screenshots at the same passage and viewport.
3. **Make presets predictable.** Apply one shell to all task layouts; preserve palette, draft, caret, passage and project-scoped layout preferences. Reuse existing resizing, command palette and layout storage. Provide a clear reset action.
4. **Simplify contextual tools.** Keep Review, Explain, Discuss and Context in a stable location. Show settings only when needed. Preserve request previews, source citations and the distinction between local lookup and AI execution.
5. **Adapt narrow screens and polish.** Implement the one-pane arrangement, keyboard/focus behavior, consistent icons, typography and theme contrast. Validate equations and figures as well as prose.

## Validation and release gates

- Compare baseline and proposed screenshots at 1440×900, 1280×800, 900×700 and 390×844. Require visible manuscript content on entry; no toolbar overlap or trapped scrolling. Test browser zoom as well as viewport width.
- Exercise all built-in layouts and a saved custom layout, resize/close/reopen panels and reload the project. Verify palette remains independent of layout.
- Use demo copies to check editing, save/reopen, draft recovery, conflict handling and project switching. Verify layout changes preserve source text, active passage and caret.
- Verify keyboard navigation, command palette, focus return after dialogs, escape/close behavior and reachable controls at 200% zoom.
- Check light/dark and Scholar palettes with prose, source, equations, tables, figures and PDF. Avoid measuring readability from headings alone.
- Run focused existing frontend checks after implementation; add tests only for changed behavior that warrants them. Native desktop parity remains a separate verification step if shared-shell changes proceed.
- Keep inference off during layout verification; use fixtures for AI tool states. Do not equate opening a review panel with testing a model response.

## Checkpoint

Branch `main`; baseline commit `5b16cb0`. Existing work preserved: staged/unstaged `beyondeditor/index.html`, untracked `docs/ai-handoff.md`, `docs/code-map.md`, `docs/thesis-map-plan.md`. This task adds only this plan to the repository. Temporary screenshots and measurements are outside the repository in the disposable audit directory.

Open decisions: preferred everyday layout and whether the companion should open by default. Working recommendation: Writing opens with companion and output closed; Research opens its companion but leaves output closed. These preferences do not block the shared-shell prototype.

Next action: implement a small shared-shell prototype covering drawer defaults and passage-toolbar consolidation, then compare the same demo passage on port 8888 before expanding scope.
