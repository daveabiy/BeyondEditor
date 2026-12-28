---
name: beyondeditor-budget
description: Use when the user wants to stretch daily AI credits, limit coding context, avoid paid API calls in tests, or prepare a compact provider handoff for BeyondEditor.
---

# Conserve AI credits

Keep the requested outcome and verification intact. Reduce repeated reading, generated text and unnecessary model calls first.

- **Start small.** Use the current request and any recent checkpoint. For repository work check branch, HEAD and changed paths. Read only the relevant skill or code-map section. Skip the full handoff when you already have the context.
- **Locate before loading.** Search exact names or routes with line numbers, then inspect the handler, callers and focused tests. Include relevant untracked files. Avoid dumping index.html, server.py, generated bundles or entire test logs. Expand context when evidence is missing.
- **Use local checks.** Prefer deterministic scripts, demo data and stubbed AI responses. Start with the smallest reproducer, then run broader checks appropriate to the change. Inspect the first actionable failure before retrying. Never represent a stub as a live test.
- **Respect the budget.** Distinguish coding assistant credits from API charges inside BeyondEditor. Honor explicit limits. Avoid optional paid calls, duplicate agents and unsolicited model switches. If a hard spending cap cannot be verified, keep external paid operations pending and finish local work. Report costs or credit balances only from available metering. File size is not a bill.
- **Keep replies short.** Give the result, tests and remaining risk. When switching providers, give a copyable checkpoint with goal, branch/SHA, changed paths, key decision, test result and next step. Exclude secrets and manuscript text.

Example for a blank desktop editor, from the repository root:

```bash
git status -sb
git log -1 --oneline
git grep -n -E 'function (initApp|reloadCurrentFile)|/api/structure' -- beyondeditor/index.html beyondeditor/server.py | cut -c1-160
HOME="$(mktemp -d)" .venv/bin/python -m pytest -q tests/test_desktop.py -x --tb=short
```

For a chat without repository access, request the smallest relevant excerpt and failure message. Ask for additional files only to resolve a specific unanswered question.
