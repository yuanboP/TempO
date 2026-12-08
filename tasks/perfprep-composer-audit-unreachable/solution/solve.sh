#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/composer
patch -p1 < "$HERE/reference_careful.py"
