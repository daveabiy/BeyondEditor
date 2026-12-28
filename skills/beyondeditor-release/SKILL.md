---
name: beyondeditor-release
description: Use to diagnose skipped BeyondEditor GitHub Actions jobs, locate installers, assess signing readiness or plan an authorized desktop prerelease.
---

Read docs/desktop.md, CODE_SIGNING.md and docs/releases/windows-0.4.1.dev0.md. Check the actual workflow at the target commit.

1. Record branch, SHA, event, job condition and first failing step. Distinguish skipped jobs, runtime warnings, packaging errors and GUI timeouts. Inspect .github/workflows/ci.yml, desktop-build.yml and windows-preview.yml separately.
2. The historical windows-preview job checks github.event.created. Later pushes can skip it. desktop-build produces candidate artifacts for configured branches, tags or manual dispatch. Find downloads on the specific run summary. Publishing a release is separate.
3. Trace scripts/build_desktop.py, packaging/requirements.txt, packaging/windows/beyondeditor.iss and packaging/linux/build.sh. Check static assets and smoke tests before blaming missing installers. Verify installation, update, uninstall and offline launch on a clean target when available.
4. The [first Windows preview](https://github.com/daveabiy/beyondeditor/releases/tag/v0.4.1.dev0) was unsigned, built from 3e92fe5 in run 49572870339. Preserve its checksums and pinned one-time scripts/publish_windows_preview.sh. Use a fresh version for changed binaries. Windows PDF compilation lacks the Linux sandbox.
5. For a signed build verify signing authorization, sign and timestamp the inner executable, package, sign and timestamp the installer, verify signatures and compute SHA-256 over final assets. Clearly label unsigned artifacts. Never advise bypassing institutional controls. Update docs/releases/usage-evidence.md only with dated, verifiable evidence.
6. Return the target SHA, asset list, verification status, limitations and proposed next step. Obtain explicit authorization before external publication or signing requests.
