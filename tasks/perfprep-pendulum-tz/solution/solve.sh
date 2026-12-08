#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/pendulum
PYTHON=.venv/bin/python bash "$HERE/reference_careful.sh"
