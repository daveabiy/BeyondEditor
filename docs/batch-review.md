# Batch questions and explanations

Use the terminal to plan and run reviews of saved LaTeX sources through the running local BeyondEditor server. The default unit is a section; choose `--unit paragraph` or `--unit passage` for smaller units. The server must have the intended project open, and an AI provider and model must be configured in BeyondEditor. Local models keep model requests local; remote providers receive the selected manuscript and any supporting context in the request.

From the repository root, for example, start BeyondEditor in one terminal:

```bash
BEYONDEDITOR_PROJECT="$PWD/demo" ./run.sh --fg
```

In another terminal, plan questions for the included thesis files:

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
