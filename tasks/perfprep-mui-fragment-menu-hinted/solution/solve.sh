#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/material-ui
patch -p1 < "$HERE/reference_careful.patch"
