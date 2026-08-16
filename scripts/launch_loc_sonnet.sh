#!/usr/bin/env bash
# Sonnet 5 arm of the naming-the-invariant ablation, run alongside Terra rather
# than after it. Claude needs the OAuth accessToken injected: without it the
# agent exits in under a second with "Not logged in" and every task is recorded
# as a correctness failure, which reads as a model result rather than a setup bug.
set -uo pipefail
cd "$(dirname "$0")/.."
export CLAUDE_FORCE_OAUTH=1
export CLAUDE_CODE_OAUTH_TOKEN=$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/.claude/.credentials.json')))['claudeAiOauth']['accessToken'])")
job=loc-sonnet5-med-17
n=$(ls "jobs/$job"/perfprep-*__*/result.json 2>/dev/null | wc -l | tr -d ' ')
[ "$n" -ge 15 ] && { echo "skip $job ($n done)"; exit 0; }
[ -d "jobs/$job" ] && rm -rf "jobs/$job"
harbor run -p tasks_loc_17 -e modal -n 10 -o jobs --job-name "$job" \
  -a claude-code -m claude-sonnet-5 \
  --ak reasoning_effort=medium --ak disallowed_tools=WebSearch,WebFetch \
  > "jobs/$job.log" 2>&1
echo "-> $(ls jobs/$job/perfprep-*__*/result.json 2>/dev/null | wc -l | tr -d ' ')/17"
