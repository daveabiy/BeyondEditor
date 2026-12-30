"""Run from the checkout root in a native build environment."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))
from beyondeditor.desktop import __version__ as version

cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--windowed",
       "--name", "BeyondEditor", "--paths", "beyondeditor", "--collect-data", "webview"]
for package in ("playwright", "faster_whisper", "piper", "torch", "numpy", "pytest", "IPython", "matplotlib", "scipy"):
    cmd.extend(["--exclude-module", package])
for path in ("start.html", "beyondeditor/*.js", "beyondeditor/*.css", "beyondeditor/index.html", "beyondeditor/desktop/setup.js",
             "beyondeditor/fonts", "beyondeditor/vendor/explain", "demo", "LICENSE", "LICENSES", "NOTICE"):
    target = path if Path(path).is_dir() else str(Path(path).parent)
    cmd.extend(["--add-data", f"{path}:{target}"])
if sys.platform == "linux":
    import gi
    cmd.extend(["--collect-submodules", "gi.overrides", "--hidden-import", "gi._gi"])
elif sys.platform == "win32":
    cmd.extend(["--collect-all", "pymupdf", "--copy-metadata", "PyMuPDF"])
subprocess.run(cmd + ["beyondeditor/desktop/launcher.py"], check=True)
bundle = root / "dist/BeyondEditor"
with tempfile.TemporaryDirectory() as home:
    env = dict(os.environ, HOME=home, LOCALAPPDATA=home, APPDATA=home)
    for key in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"):
        env.pop(key, None)
    subprocess.run([bundle / ("BeyondEditor.exe" if os.name == "nt" else "BeyondEditor"), "--smoke"],
                   env=env, cwd=home, check=True, timeout=30)
if os.name == "nt":
    shutil.make_archive(f"dist/BeyondEditor-Studio-{version}-Windows-x64-Portable", "zip", "dist", "BeyondEditor")
    subprocess.run(["iscc", f"/DVersion={version}", "packaging/windows/beyondeditor.iss"], check=True)
else:
    subprocess.run(["bash", "packaging/linux/build.sh", version], check=True)
