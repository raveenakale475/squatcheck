#!/usr/bin/env bash
# macOS / Linux. Needs Python 3.10-3.12 and ffmpeg on PATH.
set -euo pipefail
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first (brew install ffmpeg / sudo apt install ffmpeg)"; exit 1; }
PY="${PYTHON:-python3}"
"$PY" -c 'import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,12))' || { echo "Need Python 3.10-3.12. Set PYTHON=python3.12"; exit 1; }
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt
echo "Open http://127.0.0.1:8000"
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
