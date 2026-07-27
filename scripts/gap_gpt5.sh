#!/bin/bash
# GPT-5.6 R1-gap fill on the 11 discriminative tasks: high (all 3) + ultra (luna/terra).
# codex OAuth, serial jobs, n=5 within. Sentinel aborts on zero-verdict (auth dead).
set -uo pipefail
cd "$(dirname "$0")/.."
export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"
export CODEX_FORCE_AUTH_JSON=1
COMMON="--ak web_search=disabled --ak reasoning_summary=detailed"
P=tasks_r4_disc11
NCC=5
CONFIGS=(
  "gpt-5.6-sol high"
  "gpt-5.6-luna high"
  "gpt-5.6-terra high"
  "gpt-5.6-luna ultra"
  "gpt-5.6-terra ultra"
)
for cfg in "${CONFIGS[@]}"; do
  set -- $cfg; MODEL=$1; EFF=$2
  SHORT=$(echo "$MODEL" | sed 's/gpt-5.6-//')
  JOB="r4gap-${SHORT}-${EFF}"
  echo "=== $(date +%H:%M) launching $JOB (n=$NCC) ==="
  harbor run -p "$P" -a codex -m "$MODEL" --ak reasoning_effort="$EFF" $COMMON \
    -e modal --n-concurrent "$NCC" --job-name "$JOB" --jobs-dir jobs > "/tmp/${JOB}.log" 2>&1
  V=0
  for td in jobs/$JOB/perfprep-*__*; do
    grep -qE "PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)" "$td/verifier/test-stdout.txt" 2>/dev/null && V=$((V+1))
  done
  echo "=== $JOB done: $V/11 verdicts ==="
  [ "$V" -eq 0 ] && { echo "AUTH-DEAD-AT:$JOB"; break; }
done
echo "=== gpt5 gap runner finished $(date +%H:%M) ==="
