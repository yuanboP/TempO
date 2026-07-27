#!/bin/bash
# R4 reasoning-effort matrix on the 18 discriminative tasks (tasks_r4_sol).
# 9 configs: luna/terra {medium,xhigh,max} + sol {xhigh,max,ultra}.
# ALL share the codex OAuth family -> configs run ONE AT A TIME; within a config
# n-concurrent=15 (user-accepted family-revocation risk). Order interleaves models
# so partial coverage survives an auth death. Sentinel aborts if a config returns
# all-empty (401 empty-run = auth family revoked).
set -uo pipefail
cd "$(dirname "$0")/.."
export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"
export CODEX_FORCE_AUTH_JSON=1
COMMON="--ak web_search=disabled --ak reasoning_summary=detailed"
P="${MTX_TASKS:-tasks_r4_sol}"
PREFIX="${MTX_PREFIX:-r4mtx}"
NCC="${MTX_NCC:-15}"

# "model effort" — interleaved so each model appears early
CONFIGS=(
  "gpt-5.6-luna medium"
  "gpt-5.6-terra medium"
  "gpt-5.6-sol xhigh"
  "gpt-5.6-luna xhigh"
  "gpt-5.6-terra xhigh"
  "gpt-5.6-sol max"
  "gpt-5.6-luna max"
  "gpt-5.6-terra max"
  "gpt-5.6-sol ultra"
)

for cfg in "${CONFIGS[@]}"; do
  set -- $cfg; MODEL=$1; EFF=$2
  SHORT=$(echo "$MODEL" | sed 's/gpt-5.6-//')
  JOB="${PREFIX}-${SHORT}-${EFF}"
  echo "=== $(date +%H:%M) launching $JOB (n=$NCC) ==="
  harbor run -p "$P" -a codex -m "$MODEL" --ak reasoning_effort="$EFF" $COMMON \
    -e modal --n-concurrent "$NCC" --job-name "$JOB" --jobs-dir jobs \
    > "/tmp/${JOB}.log" 2>&1
  # sentinel: did any trial produce a real verdict?
  V=0
  for td in jobs/$JOB/perfprep-*__*; do
    grep -qE "PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)" "$td/verifier/test-stdout.txt" 2>/dev/null && V=$((V+1))
  done
  echo "=== $JOB done: $V/18 verdicts ==="
  if [ "$V" -eq 0 ]; then
    echo "!!! ZERO verdicts for $JOB — likely codex OAuth family revoked (401 empty-run). ABORTING matrix."
    echo "AUTH-DEAD-AT:$JOB"
    break
  fi
done
echo "=== matrix runner finished $(date +%H:%M) ==="
