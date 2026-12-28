import sys
from pathlib import Path

# Add repository root and beyondeditor source directory to sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
BEYONDEDITOR_DIR = REPO_ROOT / "beyondeditor"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(BEYONDEDITOR_DIR) not in sys.path:
    sys.path.insert(0, str(BEYONDEDITOR_DIR))
