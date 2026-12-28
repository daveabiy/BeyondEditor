---
name: beyondeditor-parity
description: Use for BeyondEditor editor changes, blank documents, project selection, storage failures and testing run.sh against the native desktop launcher.
---

Read docs/desktop.md. Use disposable profiles and demo copies. The shell can load a sibling .env and defaults to port 8765. Desktop sets project and profile paths before importing the server and uses a dynamic loopback port. Preserve ticket, cookie, host and Origin checks.

1. Reproduce in the relevant client. In the native picker select a project directory containing the root .tex. Verify the selected project, chapter, file and active block. A folder label alone can conceal failed initialization.
2. Trace desktop/setup.js, /api/project/open, /api/structure, /api/file and index.html initApp. Check the first JS error, storage exceptions, blocked assets and response status. Test with localStorage unavailable. Avoid eval-based probes and preserve CSP.
3. Exercise navigation, editing, save and reopen, recovery, Focus, Notes, empty state and project switching. Check stale saves and cross-project isolation. For new JS check route allowlists, packaging and tests/test_calm.cjs.
4. Use the following Linux checks with GTK, WebKit, Xvfb and Playwright Chromium installed. See .github/workflows/ci.yml for JS dependencies.

```bash
HOME="$(mktemp -d)" .venv/bin/python -m pytest -q tests/test_desktop.py tests/test_project_api.py
PYTHONPATH=/usr/lib/python3/dist-packages timeout 90 xvfb-run -a .venv/bin/python beyondeditor/desktop/launcher.py --gui-smoke
PYTHONPATH=/usr/lib/python3/dist-packages timeout 180 xvfb-run -a .venv/bin/python scripts/check_launcher_parity.py
```

Report each platform and check as passed, failed or untested. Separate simulated chooser and fixture AI tests from manual Windows, live services and installer validation. Keep memory-only draft loss visible to users.

For the browser-only Explain milestone, run `tests/test_explanation.py` with Playwright Chromium available. Open AI Review's passage inspector or hand a selected Context match to it. Check the estimated preview, scoped evidence, citation inspection, export, draft/caret return, library reopen and narrow viewport. Context lookup must not invoke inference. Windows and Linux production pipelines are paused; do not run native parity, build installers or claim native export verification for this milestone. Resume native verification only when explicitly requested.
