#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Download the Piper "en_US-lessac-medium" voice for read-aloud into ~/.beyondeditor/voices.
# Check the voice's license at https://github.com/rhasspy/piper before use.
set -euo pipefail
DEST="${BEYONDEDITOR_VOICES:-${BEYONDEDITOR_HOME:-$HOME/.beyondeditor}/voices}"
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium"
mkdir -p "$DEST"
curl -fL "$BASE/en_US-lessac-medium.onnx" -o "$DEST/en_US-lessac-medium.onnx"
curl -fL "$BASE/en_US-lessac-medium.onnx.json" -o "$DEST/en_US-lessac-medium.onnx.json"
echo "Voice installed in $DEST"
