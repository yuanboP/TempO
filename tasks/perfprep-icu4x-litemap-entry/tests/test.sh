#!/usr/bin/env bash
# Evidence-mode verifier wrapper. Always (re)writes /logs/verifier/reward.txt.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/icu4x 2>/dev/null || true
out="$(timeout 480 bash "$HERE/oracle.sh" /workspace/icu4x 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
