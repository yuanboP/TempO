#!/usr/bin/env bash
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/shapely
PY=/workspace/shapely/.venv/bin/python
[ -x "$PY" ] || PY=python3
out="$(timeout 480 "$PY" "$HERE/oracle.py" --repo /workspace/shapely 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
