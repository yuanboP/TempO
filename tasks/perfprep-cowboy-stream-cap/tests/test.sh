#!/usr/bin/env bash
# Evidence-mode wrapper. Harbor 2.0: always (re)write /logs/verifier/reward.txt.
# reward 1.0 only when the oracle prints PASS(efficient); default 0.0 for
# FAIL(regressed) / FAIL(correctness) / any error or timeout.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/cowboy
out="$(timeout 480 env REPO_DIR=/workspace/cowboy bash "$HERE/oracle.sh" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
