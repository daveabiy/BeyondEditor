# Documentation inventory

Use this audit when deciding where a change belongs. It covers the checkout
based on `06e0667`, including local work in progress. Status describes the role
of each file at review time. It does not certify a release or a live service.

## Reading paths

- Start at the [project README](../README.md), then try the [demo](../demo/README.md).
- Put task instructions and exact settings in the [guide](README.md) or one of its linked pages.
- Use the [code map](code-map.md) to locate implementation details. Keep interface contracts near the source.
- Keep release evidence separate from operating instructions. Check plans and prompts against the code before reusing them.

The tables cover all 54 Markdown files present before this inventory. No
reStructuredText files were tracked. Related assets and source files are grouped
by purpose below.

## Entry points

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`README.md`](../README.md) | Authors | First launch | Overlapping | Revise |
| [`demo/README.md`](../demo/README.md) | Authors | Guided claim check | Overlapping | Revise |
| [`docs/README.md`](README.md) | Authors | Task index and reference | Overlapping | Revise |

## Task guides

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`docs/agent-environment.md`](agent-environment.md) | Authors | Agent permissions | Current | Revise |
| [`docs/batch-review.md`](batch-review.md) | Authors | Batch CLI | Current | Revise |
| [`docs/notebook-to-latex.md`](notebook-to-latex.md) | Authors | Notebook export | Current | Revise |
| [`docs/workspace-v2.md`](workspace-v2.md) | Authors | Navigation and voice | Current | Revise |
| [`docs/desktop.md`](desktop.md) | Authors | Desktop preview | Current | Revise |
| [`skills/beyondeditor-scientific-writing/README.md`](../skills/beyondeditor-scientific-writing/README.md) | Authors | Writing request preview | Current | Revise |

## Development and evaluation

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`CONTRIBUTING.md`](../CONTRIBUTING.md) | Contributors | Setup and contribution rules | Current | Revise |
| [`docs/code-map.md`](code-map.md) | Contributors | Runtime architecture | Current | Revise |
| [`docs/images/README.md`](images/README.md) | Contributors | Select screenshots | Current | Revise |
| [`tests/fixtures/knowledge-demo/README.md`](../tests/fixtures/knowledge-demo/README.md) | Contributors | Frozen retrieval inputs | Current | Revise |
| [`docs/scientific-review-evaluation.md`](scientific-review-evaluation.md) | Contributors | Paired study protocol | Current | Revise |
| [`beyondeditor/parser/ast.py`](../beyondeditor/parser/ast.py) | Contributors | Block serialization | Current | Revise |
| [`beyondeditor/parser/resolver.py`](../beyondeditor/parser/resolver.py) | Contributors | Source spans and graph traversal | Current | Revise |
| [`beyondeditor/scientific_skills.py`](../beyondeditor/scientific_skills.py) | Contributors | Skill request and response contracts | Current | Revise |

## Policy and attribution

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`SECURITY.md`](../SECURITY.md) | Users and maintainers | Vulnerability reporting | Authoritative | Keep |
| [`PRIVACY.md`](../PRIVACY.md) | Users and maintainers | Data handling | Authoritative | Keep |
| [`CONTRIBUTOR_CLA.md`](../CONTRIBUTOR_CLA.md) | Users and maintainers | Contribution terms | Authoritative | Keep |
| [`CODE_SIGNING.md`](../CODE_SIGNING.md) | Users and maintainers | Signing policy | Authoritative | Keep |
| [`LICENSE`](../LICENSE) | Users and maintainers | Studio license | Authoritative | Keep |
| [`NOTICE`](../NOTICE) | Users and maintainers | Attribution and component boundaries | Authoritative | Keep |
| [`CITATION.cff`](../CITATION.cff) | Users and maintainers | Software citation | Authoritative | Keep |
| [`beyondeditor/parser/LICENSE`](../beyondeditor/parser/LICENSE) | Users and maintainers | Parser license | Authoritative | Keep |
| [`LICENSES/`](../LICENSES/) | Users and maintainers | License texts | Authoritative | Keep |
| [`beyondeditor/fonts/Lora-OFL.txt`](../beyondeditor/fonts/Lora-OFL.txt) | Users and maintainers | Font license | Authoritative | Keep |
| [`beyondeditor/vendor/explain/`](../beyondeditor/vendor/explain/) | Users and maintainers | Bundled library licenses | Authoritative | Keep |

## Release and support

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md) | Maintainers | Release checks | Current reference | Keep |
| [`AGENTS.md`](../AGENTS.md) | Maintainers | Repository instructions | Current reference | Keep |
| [`start.html`](../start.html) | Maintainers | Pre-install setup | Current reference | Keep |
| [`docs/first-time-tester-checklist.html`](first-time-tester-checklist.html) | Maintainers | First-run feedback | Current reference | Keep |
| [`requirements.txt`](../requirements.txt) | Maintainers | Optional dependencies | Current reference | Keep |
| [`environment.yml`](../environment.yml) | Maintainers | Conda environment | Current reference | Keep |
| [`packaging/requirements.txt`](../packaging/requirements.txt) | Maintainers | Desktop dependencies | Current reference | Keep |
| [`.env.example`](../.env.example) | Maintainers | Launcher settings | Current reference | Keep |

## Records and generated examples

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`CHANGELOG.md`](../CHANGELOG.md) | Maintainers | Release history | Historical | Keep |
| [`docs/releases/usage-evidence.md`](releases/usage-evidence.md) | Maintainers | Dated usage search | Historical | Keep |
| [`docs/releases/windows-0.4.1.dev0.md`](releases/windows-0.4.1.dev0.md) | Maintainers | Version-specific Windows preview | Historical | Keep |
| [`docs/releases/SHA256SUMS`](releases/SHA256SUMS) | Maintainers | Artifact checksums | Historical | Keep |
| [`demo/VERIFICATION.md`](../demo/VERIFICATION.md) | Maintainers | Observed demo results | Historical | Keep |
| [`demo/explanations.md`](../demo/explanations.md) | Maintainers | Generated batch output | Historical | Keep |

## Implementation-sensitive notes

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`beyondeditor/pdf_import/KNOWN_LIMITATIONS.md`](../beyondeditor/pdf_import/KNOWN_LIMITATIONS.md) | Maintainers | Conversion failure cases | May lag checkout | Review |
| [`docs/ai-handoff.md`](ai-handoff.md) | Maintainers | Earlier decisions and pending work | May lag checkout | Review |
| [`docs/presentation-film-script.md`](presentation-film-script.md) | Maintainers | Presentation narrative | May lag checkout | Review |

## Design history

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`docs/graphrag-feasibility.md`](graphrag-feasibility.md) | Developers | graphrag feasibility | Proposal or prototype | Keep separate |
| [`docs/graphrag-implementation-plan.md`](graphrag-implementation-plan.md) | Developers | graphrag implementation plan | Proposal or prototype | Keep separate |
| [`docs/manuscript-first-plan.md`](manuscript-first-plan.md) | Developers | manuscript first plan | Proposal or prototype | Keep separate |
| [`docs/notebook-to-latex-implementation-prompt.md`](notebook-to-latex-implementation-prompt.md) | Developers | notebook to latex implementation prompt | Proposal or prototype | Keep separate |
| [`docs/task-counts-and-screenshot-plan.md`](task-counts-and-screenshot-plan.md) | Developers | task counts and screenshot plan | Proposal or prototype | Keep separate |
| [`docs/thesis-map-plan.md`](thesis-map-plan.md) | Developers | thesis map plan | Proposal or prototype | Keep separate |
| [`docs/thesis-review-prompt.md`](thesis-review-prompt.md) | Developers | thesis review prompt | Proposal or prototype | Keep separate |
| [`docs/workspace-tools-and-tables-prompt.md`](workspace-tools-and-tables-prompt.md) | Developers | workspace tools and tables prompt | Proposal or prototype | Keep separate |
| [`docs/workspace-ux-plan.md`](workspace-ux-plan.md) | Developers | workspace ux plan | Proposal or prototype | Keep separate |
| [`docs/writing-session-planner-prompt.md`](writing-session-planner-prompt.md) | Developers | writing session planner prompt | Proposal or prototype | Keep separate |
| [`RELEASE_PROMPT.txt`](../RELEASE_PROMPT.txt) | Developers | Release prompt | Proposal or prototype | Keep separate |
| [`docs/argument-map-example.html`](argument-map-example.html) | Developers | Map example | Proposal or prototype | Keep separate |
| [`docs/research-graph.html`](research-graph.html) | Developers | Graph illustration | Proposal or prototype | Keep separate |
| [`docs/workspace-v2-prototype.html`](workspace-v2-prototype.html) | Developers | Layout mock-up | Proposal or prototype | Keep separate |
| [`design/beyondeditor-workspace.html`](../design/beyondeditor-workspace.html) | Developers | Workspace design | Proposal or prototype | Keep separate |

## Automation instructions

| Path | Audience | Purpose | Audit status | Action |
| --- | --- | --- | --- | --- |
| [`.github/skills/beyondeditor-explanation/SKILL.md`](../.github/skills/beyondeditor-explanation/SKILL.md) | Agents and maintainers | explanation | Task-specific | Keep |
| [`.github/skills/beyondeditor-graphrag-context/SKILL.md`](../.github/skills/beyondeditor-graphrag-context/SKILL.md) | Agents and maintainers | graphrag context | Task-specific | Keep |
| [`.github/skills/beyondeditor-question-graph/SKILL.md`](../.github/skills/beyondeditor-question-graph/SKILL.md) | Agents and maintainers | question graph | Task-specific | Keep |
| [`.github/skills/beyondeditor-scientific-writing/SKILL.md`](../.github/skills/beyondeditor-scientific-writing/SKILL.md) | Agents and maintainers | scientific writing | Task-specific | Keep |
| [`skills/beyondeditor-budget/SKILL.md`](../skills/beyondeditor-budget/SKILL.md) | Agents and maintainers | budget | Task-specific | Keep |
| [`skills/beyondeditor-conversion/SKILL.md`](../skills/beyondeditor-conversion/SKILL.md) | Agents and maintainers | conversion | Task-specific | Keep |
| [`skills/beyondeditor-map/SKILL.md`](../skills/beyondeditor-map/SKILL.md) | Agents and maintainers | map | Task-specific | Keep |
| [`skills/beyondeditor-parity/SKILL.md`](../skills/beyondeditor-parity/SKILL.md) | Agents and maintainers | parity | Task-specific | Keep |
| [`skills/beyondeditor-pdf-to-tex/SKILL.md`](../skills/beyondeditor-pdf-to-tex/SKILL.md) | Agents and maintainers | pdf to tex | Task-specific | Keep |
| [`skills/beyondeditor-release/SKILL.md`](../skills/beyondeditor-release/SKILL.md) | Agents and maintainers | release | Task-specific | Keep |
| [`skills/beyondeditor-review/SKILL.md`](../skills/beyondeditor-review/SKILL.md) | Agents and maintainers | review | Task-specific | Keep |
| [`skills/beyondeditor-scientific-writing/SKILL.md`](../skills/beyondeditor-scientific-writing/SKILL.md) | Agents and maintainers | scientific writing | Task-specific | Keep |
| [`skills/beyondeditor-setup/SKILL.md`](../skills/beyondeditor-setup/SKILL.md) | Agents and maintainers | setup | Task-specific | Keep |
| [`skills/beyondeditor-setup/references/feature-routes.md`](../skills/beyondeditor-setup/references/feature-routes.md) | Agents and maintainers | feature routes | Task-specific | Keep |
| [`skills/beyondeditor-setup/references/first-launch.md`](../skills/beyondeditor-setup/references/first-launch.md) | Agents and maintainers | first launch | Task-specific | Keep |
| [`skills/beyondeditor-setup/references/guided-install.md`](../skills/beyondeditor-setup/references/guided-install.md) | Agents and maintainers | guided install | Task-specific | Keep |

## Assets and source documentation

| Path or group | Audience | Purpose | Status and action |
| --- | --- | --- | --- |
| [Demo chapters and notebook](../demo/) | Authors | Editable tutorial inputs | Current, keep separate from the benchmark |
| [Demo JPEGs](../demo/figures/) | Authors | Captured UI states | Historical, retain for the illustrated guide |
| [Guide PNGs](images/) and [workspace image](research-workspace.png) | Editors | Screen examples and prototypes | Mixed dates, verify labels before reuse |
| [Fresnel sources](example/) | Authors | Public Explain example | Keep as sample text |
| [Mermaid diagrams](README.md#system-architecture) | Developers | Architecture and ranking | Keep with the relevant explanations |
| [Parser exports](../beyondeditor/parser/__init__.py) | Integrators | Public Python surface | Keep beside parser docstrings |
| [Server](../beyondeditor/server.py) and [browser UI](../beyondeditor/index.html) | Developers | Endpoint comments and control labels | Check against local edits before release |
| [PDF](../beyondeditor/pdf_import/) and [image](../beyondeditor/image_import/) modules | Developers | Conversion contracts and limits | Review after pending work lands |

## Items for human review

- The [graph implementation plan](graphrag-implementation-plan.md) mixes a live network description with proposals and skips a heading level. Verify the current behavior before promoting any section into a guide.
- Reconcile conversion notes with the version being released. The working tree includes optional equation transcription and page review. The presence of a control does not establish provider availability.
- Preserve the dated desktop and demo observations until a new verification record exists. Live ChatGPT eligibility, native sandbox support and successful PDF display cannot be inferred from those records.
- Treat the handoff, film script and implementation prompts as background. Confirm ownership and currency before archiving or moving them.
