# Contributing to BeyondEditor

Start with a disposable manuscript and reproduce the behavior you want to change. Keep core editing and parsing usable with the Python standard library. Check that a passage save preserves the surrounding source.

## Set up and test

```bash
git clone https://github.com/daveabiy/beyondeditor && cd beyondeditor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest cryptography
python -m pytest -q -rs
```

Use the [quickstart](README.md#quickstart) to launch a temporary demo copy. Open the printed URL in a temporary browser profile.

Run the browser regression with `bash scripts/run_browser_tests.sh`. Add
`--with-deps` to install Chromium's system dependencies (this may require sudo).
The runner uses CI's pinned Playwright version and selects its Ubuntu 24.04
browser build on Ubuntu 24.x and newer, for x86-64 and ARM64. This avoids
rejecting an OS release just because it is newer than Playwright's platform
list; system library compatibility is still required. Other distributions keep
Playwright's default detection. An explicit `PLAYWRIGHT_HOST_PLATFORM_OVERRIDE`
takes precedence. `PLAYWRIGHT_TOOLS_DIR` can select an existing temporary tools
directory, and `PLAYWRIGHT_BROWSERS_PATH` controls the browser cache.

## Ground rules

- **No new runtime dependencies** for `beyondeditor/server.py` or `beyondeditor/parser/`. Optional features may use extra packages, but must degrade cleanly when missing.
- **Lossless edits.** Saves must change only the selected line span and keep CRLF and the final newline. Add a test for any new write path.
- **Block ids.** A block id is `<file>::block_<raw parser chunk index>`; `index` is the card position. Never use the id number as a list position.
- **Keep `kind` stable** (`heading`, `figure`, `table`, `algorithm`, `comment`, `paragraph`). Add finer distinctions as a separate `role`.
- Add or update a test with every behaviour change, and run the whole suite before opening a pull request.

## Reporting a parser mistake

Use the "Parser mis-split a block" issue template. A minimal `.tex` snippet that reproduces the problem is the most useful thing you can attach; remove anything private first.

## Pull requests

Keep them small and focused, explain what changed and why, and mention how you checked it (tests, and a browser check for UI changes).

## Licensing & Contributor Agreement

BeyondEditor Studio uses a hybrid open-source license:

- `beyondeditor/parser/` is licensed under **Apache-2.0** (`SPDX-License-Identifier: Apache-2.0`).
- The rest of BeyondEditor Studio (`beyondeditor/`, `bridge/`, `scripts/`, launcher scripts) is licensed under **AGPL-3.0-or-later** (`SPDX-License-Identifier: AGPL-3.0-or-later`).

For substantive pull requests, please include this line in your PR description or a PR comment (you retain full copyright ownership):

> `I have read and agree to the BeyondEditor Studio Contributor License Agreement (CONTRIBUTOR_CLA.md).`

## Find a contribution

- **Documentation** and **good first issue** suit first-use walkthroughs and fixes to commands.
- **Parser** and **scientific writing** suit small LaTeX examples that reveal segmentation or citation issues.
- **User experience**, **testing**, and **reproducibility** suit preview, UI, and regression work.

For a PDF bug, include the selected source, preview mode, Doctor summary,
and the first compiler error. For a UI bug, include browser, mode, click
sequence, and the expected and observed behavior. Use a copy of the demo
or a minimal shareable project. Report vulnerabilities through [SECURITY.md](SECURITY.md).

Trivial fixes are exempt from CLA acceptance. The agreement grants relicensing
rights for substantive contributions, including commercial and dual licensing.
[Contributor License Agreement](CONTRIBUTOR_CLA.md)
