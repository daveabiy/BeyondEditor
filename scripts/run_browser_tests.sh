#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Use CI's pinned browser tooling with a compatible base on newer Ubuntu releases.
set -euo pipefail

configure_playwright_platform() {
    local release_file=${1:-/etc/os-release}
    local architecture=${2:-$(uname -m)}
    local ID= VERSION_ID=
    [[ -z ${PLAYWRIGHT_HOST_PLATFORM_OVERRIDE:-} && -r "$release_file" ]] || return 0
    source "$release_file"
    if [[ $ID == ubuntu && $VERSION_ID =~ ^([0-9]+)\. ]] && (( 10#${BASH_REMATCH[1]} >= 24 )); then
        case "$architecture" in
            x86_64) export PLAYWRIGHT_HOST_PLATFORM_OVERRIDE=ubuntu24.04-x64 ;;
            aarch64|arm64) export PLAYWRIGHT_HOST_PLATFORM_OVERRIDE=ubuntu24.04-arm64 ;;
        esac
    fi
}

main() {
    cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
    configure_playwright_platform
    local browser_tools=${PLAYWRIGHT_TOOLS_DIR:-${RUNNER_TEMP:-${TMPDIR:-/tmp}}/beyondeditor-browser}
    npm install --prefix "$browser_tools" playwright@1.56.1 --no-audit --no-fund
    export NODE_PATH="$browser_tools/node_modules${NODE_PATH:+:$NODE_PATH}"
    # The same platform override must reach installation and test execution.
    "$browser_tools/node_modules/.bin/playwright" install "$@" chromium
    node tests/test_calm.cjs
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    main "$@"
fi
