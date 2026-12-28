---
name: beyondeditor-review
description: Use for scientific question quality, evidence retrieval, claim tracing, provider context budgets and regression evaluation in BeyondEditor.
---

Read docs/scientific-review-evaluation.md. Locate thesis_review.py and manuscript_review.py under beyondeditor/ and search server.py for _run_thesis_review and trace_scientific_claim.
For scientific-writing intent routing, use the compact [BeyondEditor Scientific Writing](../../.github/skills/beyondeditor-scientific-writing/SKILL.md) registry before composing a provider prompt. Use only the selected route and bounded local evidence.

1. Pick a public demo claim. Record its quoted source, the evidence needed to assess it, a counterexample or limitation and what the writer has already addressed.
2. Compare existing retrieval and proposed retrieval on identical inputs. Log source IDs, missed qualifications, duplicates and budget exclusions. Keep blind evaluation material separate from prompts.
3. Follow budget and estimated_tokens. Distinguish conservative byte estimates from provider-reported input and output tokens. Trim redundant context first. If necessary evidence cannot fit, flag the gap.
4. Use a deterministic stub by default. Check accepted against allowed source pairs. Reject invented IDs. Exercise reattach with shifted lines, duplicate passages, edited claims and retained author answers.
5. Evaluate whether the question is specific, grounded, answerable and genuinely new. For the demo, lower peak height is observed. Greater accuracy needs an independent reference. Preserve the author's acknowledgement of uncertainty.
6. Before live use, verify the chosen endpoint and preview the outbound content with the user. Protect private manuscripts and credentials. Report quality regressions alongside measured cost.

Run `.venv/bin/python -m pytest -q tests/test_thesis_review.py tests/test_manuscript_review.py tests/test_review_evaluation.py`. Report fixture results separately from live provider results.
