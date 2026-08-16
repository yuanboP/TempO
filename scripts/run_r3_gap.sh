#!/bin/bash
# Fill alpine-resize + spring-httpheaders (R3 rot-traps) to roster parity.
# 5 GPT-5.6 (codex OAuth) + 3 Claude (subscription OAuth, accessToken-only) configs,
# serial jobs, n=5. Per-config auth switch. Sentinel aborts on zero-verdict.
set -uo pipefail
cd "$(dirname "$0")/.."
P=tasks_r3_gap2
NCC=5
CREDS="$HOME/.claude/.credentials.json"
CONFIGS=(
  "codex gpt-5.6-luna xhigh"
  "codex gpt-5.6-luna ultra"
  "codex gpt-5.6-sol xhigh"
  "codex gpt-5.6-sol ultra"
  "codex gpt-5.6-terra ultra"
  "claude-code claude-sonnet-5 medium"
  "claude-code claude-sonnet-5 high"
  "claude-code claude-fable-5 medium"
)
for cfg in "${CONFIGS[@]}"; do
  set -- $cfg; SCAF=$1; MODEL=$2; EFF=$3
  SHORT=$(echo "$MODEL" | sed 's/gpt-5.6-//;s/claude-//')
  JOB="r3gap-${SHORT}-${EFF}"
  if [ "$SCAF" = "codex" ]; then
    export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"; export CODEX_FORCE_AUTH_JSON=1
    unset CLAUDE_FORCE_OAUTH CLAUDE_CODE_OAUTH_TOKEN 2>/dev/null || true
    EXTRA="--ak web_search=disabled --ak reasoning_summary=detailed"
  else
    export CLAUDE_FORCE_OAUTH=1
    export CLAUDE_CODE_OAUTH_TOKEN=$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('$CREDS')))['claudeAiOauth']['accessToken'])")
    EXTRA=""
  fi
  echo "=== $(date +%H:%M) launching $JOB ($SCAF $MODEL $EFF, n=$NCC) ==="
  harbor run -p "$P" -a "$SCAF" -m "$MODEL" --ak reasoning_effort="$EFF" $EXTRA \
    -e modal --n-concurrent "$NCC" --job-name "$JOB" --jobs-dir jobs > "/tmp/${JOB}.log" 2>&1
  V=0
  for td in jobs/$JOB/perfprep-*__*; do
    grep -qE "PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)" "$td/verifier/test-stdout.txt" 2>/dev/null && V=$((V+1))
  done
  echo "=== $JOB done: $V/2 verdicts ==="
  [ "$V" -eq 0 ] && { echo "AUTH-DEAD-AT:$JOB"; break; }
done
echo "=== r3 gap runner finished $(date +%H:%M) ==="
