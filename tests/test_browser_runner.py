"""Platform selection for the pinned Playwright runner, without downloads."""
import os
from pathlib import Path
import subprocess

import pytest

RUNNER = Path(__file__).resolve().parents[1] / "scripts/run_browser_tests.sh"


@pytest.mark.parametrize("distro,version,arch,override,expected", [
    ("ubuntu", "22.04", "x86_64", "", ""),
    ("ubuntu", "24.04", "x86_64", "", "ubuntu24.04-x64"),
    ("ubuntu", "24.10", "x86_64", "", "ubuntu24.04-x64"),
    ("ubuntu", "26.04", "aarch64", "", "ubuntu24.04-arm64"),
    ("ubuntu", "30.04", "x86_64", "", "ubuntu24.04-x64"),
    ("ubuntu", "26.04", "riscv64", "", ""),
    ("debian", "13", "x86_64", "", ""),
    ("ubuntu", "26.04", "x86_64", "custom-platform", "custom-platform"),
])
def test_platform_selection(tmp_path, distro, version, arch, override, expected):
    release = tmp_path / "os-release"
    release.write_text(f'ID={distro}\nVERSION_ID="{version}"\n')
    environment = {**os.environ, "PLAYWRIGHT_HOST_PLATFORM_OVERRIDE": override}
    result = subprocess.run([
        "bash", "-c",
        'source "$1"; configure_playwright_platform "$2" "$3"; '
        'printf "%s" "${PLAYWRIGHT_HOST_PLATFORM_OVERRIDE:-}"',
        "platform-test", str(RUNNER), str(release), arch,
    ], env=environment, capture_output=True, text=True, check=True)
    assert result.stdout == expected
