#!/usr/bin/env bash
# SC Copilot v1 — one-shot setup.
# Installs Python deps, checks Ollama, pulls the brain model, and downloads
# the Piper voice models. Run once, then: python main.py --voice Nova
set -euo pipefail

cd "$(dirname "$0")"
PROJECT_DIR="$(pwd)"
echo "SC Copilot setup — project: $PROJECT_DIR"

# ---------------------------------------------------------------- #
# 1. Python version check (need 3.10+)
# ---------------------------------------------------------------- #
PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "ERROR: python3 not found. Install Python 3.10+ first." >&2
  exit 1
fi
PYVER="$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
PYMAJOR="$("$PY" -c 'import sys; print(sys.version_info[0])')"
PYMINOR="$("$PY" -c 'import sys; print(sys.version_info[1])')"
if [ "$PYMAJOR" -lt 3 ] || { [ "$PYMAJOR" -eq 3 ] && [ "$PYMINOR" -lt 10 ]; }; then
  echo "ERROR: Python 3.10+ required (found $PYVER)." >&2
  exit 1
fi
echo "[ok] Python $PYVER"

# ---------------------------------------------------------------- #
# 2. Python dependencies
# ---------------------------------------------------------------- #
echo "[..] Installing Python dependencies (pip install -r requirements.txt)..."
"$PY" -m pip install --upgrade pip >/dev/null
"$PY" -m pip install -r requirements.txt
echo "[ok] Python dependencies installed"

# ---------------------------------------------------------------- #
# 3. Ollama check (do NOT auto-install)
# ---------------------------------------------------------------- #
if command -v ollama >/dev/null 2>&1; then
  echo "[ok] Ollama found: $(command -v ollama)"
  if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    echo "     Ollama is installed but the server is not running."
    echo "     Start it with:  ollama serve"
  fi
else
  echo ""
  echo "=============================================================="
  echo " Ollama is NOT installed. SC Copilot needs it for the local brain."
  echo ""
  echo "   Windows:  download and run OllamaSetup.exe from"
  echo "             https://ollama.com/download/windows"
  echo "   macOS:    brew install ollama   (or download from ollama.com)"
  echo "   Linux:    curl -fsSL https://ollama.com/install.sh | sh"
  echo ""
  echo " After installing, open a new terminal and re-run this script."
  echo "=============================================================="
  exit 1
fi

# ---------------------------------------------------------------- #
# 4. Pull the brain model
# ---------------------------------------------------------------- #
MODEL="${SC_COPILOT_MODEL:-llama3.1:8b}"
echo "[..] Pulling Ollama model '$MODEL' (this can take a while)..."
if ollama list 2>/dev/null | grep -q "^${MODEL}"; then
  echo "[ok] Model '$MODEL' already present"
else
  ollama pull "$MODEL"
fi

# ---------------------------------------------------------------- #
# 5. Download Piper voice models into voices/models/
# ---------------------------------------------------------------- #
MODELS_DIR="$PROJECT_DIR/voices/models"
mkdir -p "$MODELS_DIR"

# Piper voices ship on the rhasspy/piper-voices Hugging Face repo.
# Layout: <lang>/<locale>/<name>/<quality>/<basename>.onnx (+ .onnx.json)
HF_BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main"

# basename -> lang/locale/name/quality
declare -A PIPER_PATHS=(
  ["en_GB-alba-medium"]="en/en_GB/alba/medium"
  ["en_GB-alan-medium"]="en/en_GB/alan/medium"
  ["en_US-lessac-medium"]="en/en_US/lessac/medium"
  ["en_US-amy-medium"]="en/en_US/amy/medium"
)

download_voice() {
  local base="$1"
  local rel="${PIPER_PATHS[$base]:-}"
  if [ -z "$rel" ]; then
    echo "  [skip] no known path for voice '$base'"
    return
  fi
  # Two files per voice: <base>.onnx and <base>.onnx.json
  for suffix in ".onnx" ".onnx.json"; do
    local fname="${base}${suffix}"
    local dest="$MODELS_DIR/${fname}"
    if [ -s "$dest" ]; then
      echo "  [ok] ${fname} already downloaded"
      continue
    fi
    local url="$HF_BASE/${rel}/${fname}?download=true"
    echo "  [..] downloading ${fname}"
    if command -v curl >/dev/null 2>&1; then
      curl -L -f -o "$dest" "$url"
    elif command -v wget >/dev/null 2>&1; then
      wget -O "$dest" "$url"
    else
      echo "  ERROR: need curl or wget to download voices." >&2
      exit 1
    fi
  done
}

echo "[..] Downloading Piper voice models..."
# Read the unique piper_voice basenames from the registry so setup stays in
# sync with voices/voice_registry.yaml.
VOICE_LIST="$("$PY" - <<'PYEOF'
import yaml, pathlib, sys
reg = pathlib.Path("voices/voice_registry.yaml")
data = yaml.safe_load(reg.read_text(encoding="utf-8")) or {}
seen = []
for v in data.get("voices", []):
    b = v["piper_voice"]
    if b not in seen:
        seen.append(b)
print("\n".join(seen))
PYEOF
)"
while IFS= read -r v; do
  [ -n "$v" ] && download_voice "$v"
done <<< "$VOICE_LIST"

echo "[ok] Piper voices ready in $MODELS_DIR"

# ---------------------------------------------------------------- #
# Done
# ---------------------------------------------------------------- #
echo ""
echo "=============================================================="
echo " Setup complete!"
echo ""
echo "  1. Make sure Ollama is running:   ollama serve"
echo "  2. Run the copilot:               python main.py --voice Nova"
echo "     Wake-word mode:               python main.py --wake"
echo "     List voices:                  python -m pipeline.voice_selector --list"
echo "=============================================================="
