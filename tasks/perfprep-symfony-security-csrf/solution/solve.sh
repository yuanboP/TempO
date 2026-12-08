#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
bash "$HERE/reference_careful.sh" "${SYMFONY_REPO:-/workspace/symfony}"
