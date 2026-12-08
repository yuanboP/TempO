#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/jinja
.venv/bin/python "$HERE/reference_careful.py"
