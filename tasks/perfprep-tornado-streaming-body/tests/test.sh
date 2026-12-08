#!/usr/bin/env bash
# Evidence-mode wrapper. Always (re)writes /logs/verifier/reward.txt.
# reward 1.0 only when the oracle prints PASS(efficient); 0.0 otherwise
# (FAIL(correctness) = feature broken, FAIL(regressed) = correct-but-slow).
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/tornado
out="$(timeout 480 /opt/py27/bin/python2.7 "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
