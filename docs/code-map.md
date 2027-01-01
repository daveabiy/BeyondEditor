# Code graph | BeyondEditor Studio

To trace a change from the launcher to a manuscript file, start with the client you use. Arrows mean “starts”, “calls” or “uses data from”. The two clients share an editor and backend. Open in a Mermaid-capable Markdown viewer or use the lookup tables below.

```mermaid
flowchart TD
  Shell["run.sh --fg"] --> S["beyondeditor/server.py · RefinerHandler"]
  Native["desktop/launcher.py + runtime.py"] --> S
  Native --> Webview["pywebview + desktop/setup.js"]
  Webview --> UI["beyondeditor/index.html"]
  Browser["Local browser"] --> UI
  UI --> UX["calm.js · drafts and recovery"]
  UI --> Plan["writing-planner.js · writing-focus.js · writing-calendar.js"]
  UI --> Review["thesis-review.js"]
  UI --> Explain["explanation.js: passage inspector and topic map"]
  Explain -->|private POST /api/explain| S
  S --> Teaching["explanation.py: bounded evidence and versioned prompt"]
  UI -->|HTTP| S
  Plan -->|writing_tasks| S
  Review -->|thesis_review| S
  S --> Files["Project selection · structure · blocks · guarded saves"]
  Files --> Tex["LaTeX project on disk"]
  S --> Parser["parser/resolver.py → ast.DocumentGraph"]
  S --> Similar["find_similar_blocks_across_thesis"]
  S --> Facts["manuscript_review.py · definitions and issues"]
  S --> Trace["thesis_review.py · candidates and trace packets"]
  S --> AI["Optional provider calls · llm_diag.py"]
  S --> PDF["latex_env.py · isolated compiler · latex_repair.py"]
  S --> Import["notebook_to_latex.py · pdf_import/"]
  Parser -.-> Map["Proposed thesis-wide view"]
  Facts -.-> Map
  Trace -.-> Map
  Map -.->|jumpToThesisBlock| UI
```

Dotted edges are proposed. This drawing maps software. The [argument map](thesis-map-plan.md) maps a researcher's reasoning.

## Trace a request

Paths below are relative to beyondeditor/ unless marked root. Start in [index.html](../beyondeditor/index.html) and [server.py](../beyondeditor/server.py). Both are large. Search by function or literal route.

| Operation | Entry and route | Implementation or invariant |
|---|---|---|
| Open a project | desktop/setup.js or project controls → /api/project/open and /api/project | set_project_root changes global THESIS_ROOT. Use repository_id and project-scoped state. |
| Read | initApp → onChapterChange → onFileChange → reloadCurrentFile → renderAll | /api/structure and /api/file use discover_thesis_structure and parse_tex_into_blocks. journal_blocks.py handles grouping. |
| Edit | getActiveBlock → saveCurrentBlock → /api/save_block | Preserve block_id, expected_source_hash, backups and conflict handling. Keep state_transaction and _resolve_within checks. |
| Navigate | jumpToThesisBlock, openFullTextMapModal, /api/project/search | Resolve current file and block before jumping. A block index can change after edits. |
| Find related passages | runPartnerSimilarSearch → POST /api/find_similar | find_similar_blocks_across_thesis scans candidates for a single target. |
| Inspect LaTeX structure | GET /api/project/graph | parser/resolver.py build_document_graph, parser/ast.py DocumentGraph, tokenizer, segmenter and bibliography logic. Includes, labels, references and diagnostics. |
| Review facts | POST /api/graph_review → graph_review_request | manuscript_review.py index_file, build, scoped_definitions and issues. Distinguish inferred and explicit facts. |
| Review a thesis | thesis-review.js WholeThesisReview → POST /api/thesis_review | thesis_review_request, _run_thesis_review, trace_scientific_claim and _refresh_trace in server.py. thesis_review.py handles index, candidates, trace_packets, budget, accepted and reattach. |
| Configure AI | get_effective_llm_config, call_local_llm | llm_diag.py, chatgpt_auth.py, root bridge/. Check selected provider and text exposure before live requests. |
| Explain a saved passage | AI Review inspector `explain`, Context result `useContextMatch`, explanation.js, POST /api/explain | `_explain_document` bounds the literal include tree and reuses `thesis_review.index`. `explanation.ground/prepare` rank scoped facts and label targets; Context candidates and saved questions are explicit selections. Preview pins alias mappings, hashes, budget and model. Follow-ups inherit evidence, `get` checks every source, `locate` allows only a current saved alias. No model call for lookup, preview or reopen. ChatGPT still requires plan consent. |
| Compile | run_pdflatex_isolated | latex_env.py, latex_repair.py, eps_to_pdf.py. Keep isolation and path checks. |
| Import | root notebook_to_latex.py and beyondeditor/notebook_to_latex.py | Use saved notebook outputs. PDF extraction lives in pdf_import/extract.py and pipeline.py. Also see academic_templates.py and paper_suggest.py. |

## Development shortcuts

Explain lazy-loads markdown-it 14.1.1 and, if KaTeX is unavailable, bundled KaTeX 0.16.33 from `beyondeditor/vendor/explain`. MathML uses the platform renderer; model HTML, links and images are disabled. Keep the vendor licenses, server asset allowlist and desktop data list together. `tests/test_explanation.py` covers the service and optional offline Chromium workflow; `scripts/launcher_checks.js` exercises the reader with a fixture model in both launchers.

```bash
git grep -n -E 'function (jumpToThesisBlock|runPartnerSimilarSearch)|def find_similar_blocks_across_thesis' -- beyondeditor/index.html beyondeditor/server.py
git grep -n -E '/api/(project/graph|graph_review|thesis_review)' -- beyondeditor
HOME="$(mktemp -d)" .venv/bin/python -m pytest -q tests/test_parser.py tests/test_project_api.py tests/test_security.py
```

For new browser assets check the server's static allowlist, index script order, tests/test_calm.cjs fixtures, scripts/build_desktop.py packaging and offline startup. For test dependencies and exact CI entry points see .github/workflows/ci.yml. Use [the parity guide](../skills/beyondeditor-parity/SKILL.md) for native changes.
