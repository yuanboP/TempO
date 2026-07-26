#!/usr/bin/env bash
# Evaluate a graduated R4 task dir with the three approved models, serially,
# each with the correct OAuth path + auth sentinel. Usage:
#   bash scripts/eval_r4.sh <tasks_dir> <job_prefix>
# Models: Luna-High, Terra-High (codex OAuth), Grok-Medium (grok OAuth agent).
set -uo pipefail
TASKS_DIR="${1:?tasks dir}"; PREFIX="${2:?job prefix}"
cd "$(dirname "$0")/.."

# --- auth: gpt family via codex OAuth; grok via ~/.grok/auth.json JWT ---
export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"
export CODEX_FORCE_AUTH_JSON=1
export XAI_API_KEY="$(python3 -c "import json,os;a=json.load(open(os.path.expanduser('~/.grok/auth.json')));print(a['https://auth.x.ai::b1a00492-073a-47ea-816f-4c329264a828']['key'])" 2>/dev/null)"
export GROK_AUTH_JSON_PATH="$HOME/.grok/auth.json"
export PYTHONPATH="$PWD"

sentinel() {  # $1 = job dir ; returns 1 if auth failure detected
  local bad
  bad=$(grep -rl "invalid_api_key\|token_invalidated\|revoked\|no session key" \
        "jobs/$1"/perfprep-*/agent/*.txt 2>/dev/null | head -1)
  [ -n "$bad" ] && { echo "  AUTH-FAIL in $1: $bad"; return 1; }
  return 0
}

run_model() {  # $1 agent, $2 model, $3 effort_kwargs, $4 job
  echo "=== $(date +%H:%M) launching $4"
  harbor run -p "$TASKS_DIR" -a "$1" -m "$2" $3 -e modal --n-concurrent 1 \
    --job-name "$4" --jobs-dir jobs > "/tmp/$4.log" 2>&1
  local r; r=$(find "jobs/$4" -name reward.txt 2>/dev/null | wc -l | tr -d ' ')
  sentinel "$4"; local ok=$?
  echo "=== $4 done: rewarded=$r  auth_ok=$([ $ok -eq 0 ] && echo yes || echo NO)"
}

run_model "codex" "gpt-5.6-luna"  "--ak reasoning_effort=high --ak web_search=disabled --ak reasoning_summary=detailed" "${PREFIX}-luna-high"
run_model "codex" "gpt-5.6-terra" "--ak reasoning_effort=high --ak web_search=disabled --ak reasoning_summary=detailed" "${PREFIX}-terra-high"
run_model "scripts.agents.grok_oauth:GrokOAuth" "grok-4.5" "--ak reasoning_effort=medium" "${PREFIX}-grok-med"
echo "ALL-THREE-DONE"
