#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${COMPOSE_REPO:-/workspace/compose}"
bash "$HERE/reference_careful.sh"
