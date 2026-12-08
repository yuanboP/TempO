#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
COMPOSER_REPO=/app/composer bash "$HERE/reference_careful.sh"
