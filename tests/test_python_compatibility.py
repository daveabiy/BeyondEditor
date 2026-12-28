"""Exercise clean launcher imports with the interpreter selected by the test matrix."""
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_clean_checkout_launcher_and_eps_import(tmp_path):
    if os.name != "posix":
        import pytest
        pytest.skip("Bash launcher is for POSIX systems")
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    shutil.copy2(ROOT / "run.sh", checkout / "run.sh")
    (checkout / "beyondeditor").symlink_to(ROOT / "beyondeditor", target_is_directory=True)
    project = tmp_path / "demo"
    project.mkdir()
    (project / "main.tex").write_text(r"\documentclass{article}\begin{document}Demo\end{document}")
    environment = {**os.environ, "BEYONDEDITOR_HOME": str(tmp_path / "profile"),
                   "BEYONDEDITOR_PROJECT": str(project), "BEYONDEDITOR_PYTHON": sys.executable}
    environment.pop("PYTHONPATH", None)
    launched = subprocess.run(["bash", str(checkout / "run.sh"), "--fg", "--port", "8765", "--help"],
                              cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=30)
    assert launched.returncode == 0, launched.stderr
    assert "usage:" in launched.stdout.lower()
    converted = subprocess.run([sys.executable, str(ROOT / "beyondeditor/eps_to_pdf.py"), "--help"],
                               cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=30)
    assert converted.returncode == 0, converted.stderr
