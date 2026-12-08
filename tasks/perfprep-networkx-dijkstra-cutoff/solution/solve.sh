#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/networkx
/workspace/.python2.7/bin/python2.7 "$HERE/reference_careful.py"
