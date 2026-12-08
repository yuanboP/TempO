#!/usr/bin/env bash
# Evidence-mode wrapper. Harbor 2.0: ALWAYS (re)write /logs/verifier/reward.txt.
# reward 1.0 only on PASS(efficient); functional failures -> FAIL(correctness) -> 0.0;
# perf regressions -> FAIL(regressed) -> 0.0.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app/cement
out="$(timeout 480 python3 "$HERE/oracle.py" /app/cement 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
