#!/usr/bin/env bash
# Extend the naming-the-invariant ablation to two more providers.
#
# tasks_loc_17 is the scored pool with one sentence appended per task stating the
# invariant the upstream fix preserves. Each arm is compared against that model's
# own Table 1 cell, so the agent, tier and oracle must match the baseline run
# exactly and only the task text differs. The pool is the 17 scored tasks, not the
# 24 the hints were written for: seven of those are excluded from every number.
#
# Kimi runs at high, not medium: kimi-code publishes low/high/max only, and an
# unlisted value is silently dropped rather than rejected, which would make the
# arm a duplicate of another tier instead of an error.
set -uo pipefail
cd "$(dirname "$0")/.."
# harbor runs from its own uv venv, so the repo root has to be on PYTHONPATH
# for -a scripts.agents.kimi_code:KimiCode to resolve; without it every trial
# dies at import with no agent log and no request to the endpoint
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
CONC=10
export CLAUDE_FORCE_OAUTH=1
claude_token() {  # host session keeps this refreshed; inject accessToken ONLY
  python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/.claude/.credentials.json')))['claudeAiOauth']['accessToken'])"
}

run() {  # name, agent-spec, model, extra args...
  local job="$1"; shift
  local done_n
  done_n=$(ls "jobs/$job"/perfprep-*__*/result.json 2>/dev/null | wc -l | tr -d ' ')
  if [ "$done_n" -ge 15 ]; then echo "skip $job ($done_n done)"; return; fi
  [ -d "jobs/$job" ] && rm -rf "jobs/$job"
  echo "=== $job"
  harbor run -p tasks_loc_17 -e modal -n "$CONC" -o jobs --job-name "$job" "$@" \
    > "jobs/$job.log" 2>&1
  echo "    -> $(ls jobs/$job/perfprep-*__*/result.json 2>/dev/null | wc -l | tr -d ' ')/24"
}

export CLAUDE_CODE_OAUTH_TOKEN=$(claude_token)
run loc-opus5-med-17 \
  -a claude-code -m claude-opus-5 \
  --ak reasoning_effort=medium \
  --ak disallowed_tools=WebSearch,WebFetch

run loc-kimi-high-17 \
  -a scripts.agents.kimi_code:KimiCode -m kimi-k3 \
  --ak reasoning_effort=high \
  --ak base_url=https://pangyuanbo--cliproxy-gemma-serve.modal.run/v1 \
  --ak api_key=sk-cliproxy-gemma
