# Plan and run batch questions or explanations

Preview the exact passages a batch job will send before you spend model credits. Planning uses saved LaTeX through the local BeyondEditor server.

The default unit is a section; choose `--unit paragraph` or `--unit passage` for smaller units. The server must have the intended project open, and an AI provider and model must be configured in BeyondEditor. Requests go to the configured endpoint, which may be on another machine. Remote providers receive the selected manuscript and any supporting context in the request.

From the repository root, for example, start BeyondEditor in one terminal:

```bash
BEYONDEDITOR_PROJECT="$PWD/demo" ./run.sh --fg
```

In another terminal, plan questions for the demo manuscript:

```bash
.venv/bin/python -m beyondeditor.batch_cli questions types
.venv/bin/python -m beyondeditor.batch_cli questions plan --project "$PWD/demo" --root main.tex --types advisor,critic
```

Planning makes no model calls. It prints a job ID, individual item IDs and source spans, the model and endpoint host, estimated input and reserved output tokens, missing includes, and the number of calls. An include that cannot be found is reported and omitted. Set `--url http://127.0.0.1:PORT` before `questions` if the server uses another port. The CLI connects only to a local HTTP server; use the browser/source server for this workflow.

Inspect an exact request before sending it, then run the saved plan:

```bash
.venv/bin/python -m beyondeditor.batch_cli questions preview JOB_ID ITEM_ID
.venv/bin/python -m beyondeditor.batch_cli questions run JOB_ID
.venv/bin/python -m beyondeditor.batch_cli questions status JOB_ID
```

Preview prints manuscript content to the terminal. `run` asks for confirmation; `--yes` permits unattended operation. Use `--max-calls N` and `--max-output-tokens N` to refuse a plan exceeding those limits. Input tokens are estimates, not a price quote. ChatGPT requires `--allow-chatgpt`; its output limit cannot be enforced, so `--max-output-tokens` cannot be used with it. Wider review types may include related thesis passages, chapter notes and saved answers. Review the exact preview before using a remote provider.

Limit a plan to a saved file, section, line or block. File paths are relative to the project and must be reachable from the selected root. The section title must match uniquely within the file. A line selects the unit containing it.

```bash
.venv/bin/python -m beyondeditor.batch_cli questions plan --project "$PWD/demo" --file ch2_Body/main.tex --unit paragraph --types reader,critic
.venv/bin/python -m beyondeditor.batch_cli questions plan --project "$PWD/demo" --file ch2_Body/main.tex --line 40 --unit paragraph --types advisor
.venv/bin/python -m beyondeditor.batch_cli explain plan --project "$PWD/demo" --file ch2_Body/main.tex --section "Methods" --depth Mathematical
```

Replace `Methods` with a section title in your document. Explain jobs use the same `preview`, `run`, `status`, `cancel`, `resume`, and `retry` operations. To build the local knowledge graph separately, or explicitly request a build while planning:

```bash
.venv/bin/python -m beyondeditor.batch_cli graph build --project "$PWD/demo"
.venv/bin/python -m beyondeditor.batch_cli explain plan --project "$PWD/demo" --graph build-if-needed
```

Graph building is local and does not itself call an AI model. The explanation request uses BeyondEditor's existing source-scoped grounding; building a graph does not mean every graph relationship is sent to the model.

Long sections that exceed the request budget are split into paragraph items and marked in the plan. Items still too large, or explanations whose source would be truncated, are marked `oversized` and are not sent. Use a smaller selection or revise the source/model configuration and make a new plan. A saved source, supporting context, model or endpoint change invalidates affected planned requests; replan before continuing. Batch jobs work on saved files, so save editor drafts before planning.

Generated questions are added to BeyondEditor's Review state and do not replace existing answers. Explanations are saved in the Explain library. Results do not modify the manuscript. Return to the relevant passage in BeyondEditor to inspect them; save any unsaved editor work before reloading. They are model-generated suggestions and should be checked against the source.

`cancel JOB_ID` pauses after the current request, which may still finish. Use `resume JOB_ID` to continue; `retry JOB_ID` resets failed items. If an interrupted request has an `uncertain` outcome, inspect Review or Explain first; `retry JOB_ID --uncertain` explicitly permits another request and can incur another charge. Jobs and review state are stored in BeyondEditor's local profile, not in the LaTeX files.

PDF page selection is not supported: page boundaries require a trustworthy source-to-PDF mapping from the exact compiled revision. Select a section, source line or paragraph instead. Plans use the selected root's LaTeX include tree and do not analyze unsaved editor changes.

## Command reference

Every invocation has the form:

```bash
.venv/bin/python -m beyondeditor.batch_cli [--url URL] KIND SUBCOMMAND [options]
```

`KIND` is positional and required: `questions` (review lenses) or `explain` (source-scoped explanations). `--url` defaults to `http://127.0.0.1:8765` and must be a local loopback HTTP origin; the CLI verifies that the running server has the intended project open before planning. Set it before `KIND`, for example `--url http://127.0.0.1:2222 questions types`.

### Subcommands

| Subcommand | Purpose | Options |
| --- | --- | --- |
| `types` | List the built-in question lenses with descriptions | none |
| `graph build` | Build or reuse the local knowledge graph (no model calls) | `--project PATH` (required), `--root FILE` (default `main.tex`), `--rebuild` |
| `plan` | Create a job plan without calling a model | see below |
| `status ID` | Show job progress, item statuses and token estimates | none |
| `preview ID ITEM_ID` | Print the exact request for one item | none |
| `run [ID]` | Execute a plan item by item | `--plan JOB_ID`, `--yes`, `--max-calls N`, `--max-output-tokens N`, `--allow-chatgpt` |
| `resume [ID]` | Continue a paused job | same as `run` |
| `cancel ID` | Pause after the current request finishes | none |
| `retry ID` | Reset failed items | `--uncertain` (also reset uncertain items after checking Review) |
| export ID | Save every question or explanation the job generated to a file | --out PATH (default stdout), --format json\|md\|csv |

### `plan` options

| Option | Values | Default | Notes |
| --- | --- | --- | --- |
| `--project` | path | required | Must match the project open in the running server |
| `--root` | file | `main.tex` | Include-tree root, relative to the project |
| `--scope` | `thesis` | `thesis` | Only value currently supported |
| `--file` | path | all files under root | Relative to the project |
| `--section` | title | — | Must match uniquely within the file |
| `--line` | integer | — | Selects the unit containing this line |
| `--block-id` | id | — | Selects one parsed block |
| `--unit` | `section`, `passage`, `paragraph` | `section` | Request granularity |
| `--types` | comma-separated lenses | `all` | See `types` for the list |
| `--prompt` | text ≤2000 chars | empty | Instructions for `personalized`; required for it |
| `--depth` | `Quick`, `Intuitive`, `Mathematical`, `Deep`, `Research-level` | `Mathematical` | Explain depth |
| `--question` | text | empty | Optional explanation emphasis |
| `--graph` | `none`, `build-if-needed` | `none` | Optionally build the local graph first |

### Review lenses

`all`, `advisor`, `critic`, `appreciation`, `reader`, `student`, `editor`, `physics`, `section_arc`, `thesis_holistic`, `holistic`, `personalized`. The broader lenses (`section_arc`, `thesis_holistic`, `holistic`) may include related thesis excerpts, chapter notes and saved answers in the request.

### Behavior notes

- Planning pins the provider, model and endpoint hash. Changing any of them in BeyondEditor invalidates planned requests; make a new plan.
- Jobs are stored in BeyondEditor's local profile under `state/batch-jobs/` with owner-only permissions, not in the LaTeX files.
- `run` and `resume` refuse plans exceeding `--max-calls` or `--max-output-tokens`; ChatGPT plans require `--allow-chatgpt` and cannot use `--max-output-tokens`.
- `run` and `resume` accept a job ID argument or `--plan JOB_ID`; other subcommands require the ID as a positional argument.
- Exit code is `1` when any item ended `failed`, `stale`, `oversized` or `uncertain`, so the CLI can gate scripts and CI steps.
- `export` is read-only and never calls a model. Generated question texts live in the project review state (tagged with the job's item IDs), and explain results live in the Explain library, neither in the job file — so export them to keep a durable, portable copy. For explain jobs the export includes every completed explanation (file, line range, section, status and full Markdown content). The output format defaults to `json` and is inferred from the `--out` suffix (`.md`/`.markdown` → Markdown, `.csv` → CSV) when `--format` is not given. The private prompt is never included in exports.
