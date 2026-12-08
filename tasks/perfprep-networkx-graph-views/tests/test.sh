#!/usr/bin/env bash
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/networkx
export NETWORKX_REPO="${NETWORKX_REPO:-/workspace/networkx}"
export NETWORKX_BASE_ARCHIVE="${NETWORKX_BASE_ARCHIVE:-/opt/networkx-before.tar.gz}"
out="$(timeout 480 .venv/bin/python "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
