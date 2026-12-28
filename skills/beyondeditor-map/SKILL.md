---
name: beyondeditor-map
description: Use when planning, prototyping or implementing BeyondEditor's whole-thesis argument graph, source anchors, visualization or cross-chapter navigation.
---

Start in docs/thesis-map-plan.md. Read only the embedded graph JSON in docs/argument-map-example.html when inspecting data. Use the HTML itself for interaction tests.

1. Establish scope with the current request. For design work, show the writer a chapter overview and one evidence path before changing the application.
2. Trace the selected root through parser/resolver.py. Compare results with manuscript_review.py and thesis_review.py. Inventory existing links, inferred candidates and missing information separately.
3. Give every node a resolvable source. Check edge direction by reading subject, verb and object aloud. A citation establishes a reference. A similarity score identifies a candidate. Require evidence before labeling support.
4. Exercise demo/main.tex. Cover all four inputs, trace peak reduction to the calculation and include the accuracy limitation. Check that a table and plot cannot count as two independent experiments.
5. For integration, use jumpToThesisBlock after resolving a current anchor. Test return state, an unsaved draft, duplicate paragraphs, an edited quote, missing input, changed root and a disconnected chapter. Verify keyboard navigation and a readable list fallback.
6. Measure cold build, one-file refresh, idle CPU and rendered node count. Verify zero provider requests in offline mode. Report coverage, unresolved sources and which behavior is still simulated.

Run focused tests with `.venv/bin/python -m pytest -q tests/test_parser.py tests/test_manuscript_review.py tests/test_thesis_review.py`. Add feature-specific tests when implementing. Existing suites alone cannot certify map navigation.
