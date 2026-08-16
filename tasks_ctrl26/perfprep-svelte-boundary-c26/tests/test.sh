#!/usr/bin/env bash
# Evidence-mode wrapper. Never aborts before recording a reward; always exit 0.
# The oracle drops correctness+performance vitest samples into the repo, runs
# them via corepack pnpm, prints a metric_ms_median line plus exactly one of
# PASS(efficient) / FAIL(regressed) / FAIL(correctness).
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app/svelte
out="$(VERIFIER_LOG_DIR=/logs/verifier timeout 540 bash "$HERE/oracle.sh" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; else echo "0.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
