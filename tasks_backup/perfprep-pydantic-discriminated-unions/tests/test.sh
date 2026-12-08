#!/usr/bin/env bash
# Evidence-mode verifier wrapper. Always (re)writes /logs/verifier/reward.txt.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app 2>/dev/null || true
PY=/app/.venv/bin/python
[ -x "$PY" ] || PY=python3
out="$(timeout 300 "$PY" "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
