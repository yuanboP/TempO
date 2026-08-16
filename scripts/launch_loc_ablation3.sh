#!/usr/bin/env bash
# Terra arm of the naming-the-invariant ablation (Sonnet has its own launcher,
# so the two run in parallel).
#
# tasks_loc_17 is the scored pool with one sentence per task naming the invariant
# the upstream fix preserves. Each arm must match its own Table 1 cell in agent,
# tier and oracle so that only the task text differs.
#
# Not the same experiment as terra-med-h1/h2/h3: those appended a task-agnostic
# suffix asking the agent to derive its own budget. That arm moved one
# configuration and not two others and no longer appears in the paper.
set -uo pipefail
cd "$(dirname "$0")/.."
CONC=10
# codex needs the ChatGPT OAuth file: the ambient OPENAI_API_KEY is a Kimi key
# and gives 401 on every request, which the harness records as a task failure
export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"
export CLAUDE_FORCE_OAUTH=1
claude_token() {
  python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/.claude/.credentials.json')))['claudeAiOauth']['accessToken'])"
}

run() {
  local job="$1"; shift
  local n; n=$(ls "jobs/$job"/perfprep-*__*/result.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" -ge 15 ] && { echo "skip $job ($n done)"; return; }
  [ -d "jobs/$job" ] && rm -rf "jobs/$job"
  echo "=== $job"
  harbor run -p tasks_loc_17 -e modal -n "$CONC" -o jobs --job-name "$job" "$@" \
    > "jobs/$job.log" 2>&1
  echo "    -> $(ls jobs/$job/perfprep-*__*/result.json 2>/dev/null | wc -l | tr -d ' ')/17"
}

run loc-terra-med-17 \
  -a codex -m gpt-5.6-terra \
  --ak reasoning_effort=medium --ak reasoning_summary=detailed --ak web_search=disabled
