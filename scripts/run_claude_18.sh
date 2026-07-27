#!/bin/bash
# Claude family x 18 discriminative tasks, medium effort, via claude-code scaffold.
# Auth: subscription OAuth (CLAUDE_FORCE_OAUTH). We inject ONLY the accessToken as
# CLAUDE_CODE_OAUTH_TOKEN (NOT the refreshToken) -> sandboxes cannot refresh ->
# no concurrent-refresh replay -> avoids family revocation. Re-read the (host-
# refreshed) accessToken before each model job. Jobs run ONE AT A TIME, n=5 within.
# Sentinel: abort if a job returns zero verdicts (auth revoked / expired).
set -uo pipefail
cd "$(dirname "$0")/.."
export CLAUDE_FORCE_OAUTH=1
P=tasks_r4_kimi18
NCC=5
CREDS="$HOME/.claude/.credentials.json"

# user quoted Opus 5 + Sonnet 5 -> run those first so partial coverage favors them
MODELS=(claude-opus-5 claude-sonnet-5 claude-opus-4-8 claude-fable-5)

for MODEL in "${MODELS[@]}"; do
  SHORT=$(echo "$MODEL" | sed 's/claude-//')
  JOB="claude-${SHORT}-med"
  # fresh accessToken (host session keeps it refreshed)
  TOK=$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('$CREDS')))['claudeAiOauth']['accessToken'])")
  export CLAUDE_CODE_OAUTH_TOKEN="$TOK"
  echo "=== $(date +%H:%M) launching $JOB (n=$NCC) ==="
  harbor run -p "$P" -a claude-code -m "$MODEL" --ak reasoning_effort=medium \
    -e modal --n-concurrent "$NCC" --job-name "$JOB" --jobs-dir jobs \
    > "/tmp/${JOB}.log" 2>&1
  V=0
  for td in jobs/$JOB/perfprep-*__*; do
    grep -qE "PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)" "$td/verifier/test-stdout.txt" 2>/dev/null && V=$((V+1))
  done
  echo "=== $JOB done: $V/18 verdicts ==="
  if [ "$V" -eq 0 ]; then
    echo "!!! ZERO verdicts for $JOB — claude OAuth likely revoked/expired. ABORTING."
    echo "AUTH-DEAD-AT:$JOB"; break
  fi
done
echo "=== claude runner finished $(date +%H:%M) ==="
