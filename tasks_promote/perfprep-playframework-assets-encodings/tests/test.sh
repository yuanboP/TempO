#!/usr/bin/env bash
# Evidence-mode wrapper. Never aborts before recording a reward; always exit 0.
# The oracle emits a `METRIC compressed_sibling_probes=` line and exactly one
# VERDICT line: PASS(efficient) / FAIL(regressed) / FAIL(correctness) /
# FAIL(verifier-error).
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/playframework
out="$(PLAY_REPO=/workspace/playframework timeout 540 bash "$HERE/oracle.sh" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
