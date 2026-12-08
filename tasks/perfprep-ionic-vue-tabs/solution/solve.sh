#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${IONIC_REPO:-/workspace/ionic-framework}"
bash "$HERE/reference_careful.sh"
