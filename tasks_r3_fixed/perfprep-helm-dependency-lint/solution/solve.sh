#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# reference_careful.sh writes the new lint rule files relative to the current
# directory, so run it from the repo root.
cd "${HELM_REPO:-/app}"
bash "$HERE/reference_careful.sh"
