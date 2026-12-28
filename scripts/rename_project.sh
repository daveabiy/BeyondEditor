#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Preview by default; pass --apply to replace names and rename repository paths.
# Requires Git and Python 3. Mapping lines are literal data: OLD -> NEW.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
python_bin=.venv/bin/python
if [[ ! -x "$python_bin" ]]; then
    python_bin=python3
fi
exec "$python_bin" - "$@" <<'PY'
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser(description="Apply literal project-name mappings safely.")
parser.add_argument("--apply", action="store_true", help="apply changes (default: preview)")
parser.add_argument("--mapping", default="old_words.txt", help="UTF-8 OLD -> NEW mapping file")
args = parser.parse_args()
root = Path.cwd()
mapping_path = Path(args.mapping).resolve()
mapping = {}
for number, line in enumerate(mapping_path.read_text(encoding="utf-8").splitlines(), 1):
    if not line.strip():
        continue
    old, separator, new = line.partition(" -> ")
    if not separator or not old or not new or old in mapping:
        parser.error(f"Invalid or duplicate mapping at line {number}")
    mapping[old] = new
if not mapping:
    parser.error("The mapping file is empty")
pattern = re.compile("|".join(re.escape(key) for key in sorted(mapping, key=len, reverse=True)))

def replace(value):
    # One simultaneous pass: longer explicit mappings win over general prefixes.
    return pattern.sub(lambda match: mapping[match.group()], value)

raw = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"])
excluded = {mapping_path, root / "new_wods.txt", root / "scripts/rename_project.sh"}
files = sorted({Path(os.fsdecode(name)) for name in raw.split(b"\0") if name})
files = [path for path in files if path.is_file() and not path.is_symlink() and path.resolve() not in excluded]
changes = {}
binary = 0
directories = set()
file_moves = []
for path in files:
    directories.update(parent for parent in path.parents if parent != Path("."))
    new_name = replace(path.name)
    if new_name != path.name:
        file_moves.append((path, path.with_name(new_name)))
    original = path.read_bytes()
    try:
        if b"\0" in original:
            raise ValueError("binary")
        original_text = original.decode("utf-8")
        updated_text = replace(original_text)
        if path == Path(".gitignore"):
            marker = "\n# Keep legacy local data and build artifacts ignored.\n"
            active_text, existing_marker, legacy_text = original_text.partition(marker)
            updated_text = replace(active_text)
            legacy_rules = [line for line in active_text.splitlines()
                            if line and not line.startswith(("#", "!"))
                            and replace(line) != line]
            if existing_marker:
                legacy_rules.extend(legacy_text.splitlines())
            if legacy_rules:
                updated_text += marker + "\n".join(dict.fromkeys(legacy_rules)) + "\n"
        updated = updated_text.encode("utf-8")
    except (UnicodeDecodeError, ValueError):
        binary += 1
        continue
    if updated != original:
        changes[path] = updated

# Move leaf names first; then rename their parent directories from deepest up.
directory_moves = [(path, path.with_name(replace(path.name)))
                   for path in sorted(directories, key=lambda p: (-len(p.parts), str(p)))
                   if replace(path.name) != path.name]
moves = file_moves + directory_moves
targets = set()
for source, target in moves:
    if target.exists() or target in targets or target.name in ("", ".", ".."):
        parser.error(f"Rename collision or invalid destination: {source} -> {target}")
    targets.add(target)

print(f"{len(mapping)} mappings; {len(changes)} text files; {len(file_moves)} filenames; "
      f"{len(directory_moves)} directories; {binary} binary files left unchanged.")
for source, target in moves:
    print(f"Rename: {source} -> {target}")
if not args.apply:
    print("Preview only. Run scripts/rename_project.sh --apply to apply these changes.")
    raise SystemExit(0)
if not changes and not moves:
    print("Already applied; no changes needed.")
    raise SystemExit(0)

backup = Path(tempfile.mkdtemp(prefix="project-rename-backup-"))
for path in changes:
    destination = backup / "files" / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination)
(backup / "manifest.json").write_text(json.dumps({
    "root": str(root), "changed_files": [str(path) for path in changes],
    "moves": [[str(source), str(target)] for source, target in moves],
}, indent=2), encoding="utf-8")
shutil.copy2(mapping_path, backup / "mapping.txt")
for name, arguments in (("working-tree.patch", ["git", "diff", "--binary"]),
                        ("staged.patch", ["git", "diff", "--cached", "--binary"])):
    (backup / name).write_bytes(subprocess.check_output(arguments))
print(f"Backup: {backup}", flush=True)
completed_moves = []
try:
    for path, updated in changes.items():
        path.write_bytes(updated)
    for source, target in moves:
        source.rename(target)
        completed_moves.append((source, target))
except BaseException:
    for source, target in reversed(completed_moves):
        target.rename(source)
    for path in changes:
        shutil.copy2(backup / "files" / path, path)
    raise
print("Replacement complete. Existing Git staging was left intact.")
PY
