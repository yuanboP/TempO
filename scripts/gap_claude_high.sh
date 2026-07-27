#!/bin/bash
# Claude R1-gap fill: opus5/sonnet5/fable5 at HIGH effort on the 11 discriminative tasks.
# Subscription OAuth: inject ONLY accessToken (no refresh in sandbox -> no revocation).
# Re-read the host-refreshed accessToken before each job. Serial jobs, n=3. Sentinel abort.
set -uo pipefail
cd "$(dirname "$0")/.."
export CLAUDE_FORCE_OAUTH=1
P=tasks_r4_disc11
NCC=3
CREDS="$HOME/.claude/.credentials.json"
MODELS=(claude-opus-5 claude-sonnet-5 claude-fable-5)
for MODEL in "${MODELS[@]}"; do
  SHORT=$(echo "$MODEL" | sed 's/claude-//')
  JOB="r4gaphi-${SHORT}-high"
  TOK=$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('$CREDS')))['claudeAiOauth']['accessToken'])")
  export CLAUDE_CODE_OAUTH_TOKEN="$TOK"
  echo "=== $(date +%H:%M) launching $JOB (n=$NCC) ==="
  harbor run -p "$P" -a claude-code -m "$MODEL" --ak reasoning_effort=high \
    -e modal --n-concurrent "$NCC" --job-name "$JOB" --jobs-dir jobs > "/tmp/${JOB}.log" 2>&1
  V=0
  for td in jobs/$JOB/perfprep-*__*; do
    grep -qE "PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)" "$td/verifier/test-stdout.txt" 2>/dev/null && V=$((V+1))
  done
  echo "=== $JOB done: $V/11 verdicts ==="
  [ "$V" -eq 0 ] && { echo "AUTH-DEAD-AT:$JOB"; break; }
done
echo "=== claude-high gap runner finished $(date +%H:%M) ==="
