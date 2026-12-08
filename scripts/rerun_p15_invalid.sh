#!/bin/bash
# Re-run the 57 p15 cells whose verdict was never a measurement.
#
# Fifty-seven of 364 cells recorded a verdict with no agent behind it: 36 ended on
# "You've hit your session limit", 17 have no agent log at all, two produced zero
# output tokens, two lost the network. Twenty of them were recorded as rot.
#
# The Claude jobs run ONE AT A TIME. The limit that killed them is account-level, so
# five concurrent jobs would walk into it again -- that is what produced 36 dead cells
# in a single 2:10pm UTC window.
#
# Credentials, each family its own way and none of them interchangeable:
#   claude-code  CLAUDE_CODE_OAUTH_TOKEN, access token only -- the refresh token stays
#                on this machine, since a leaked access token expires in hours
#   codex/luna   CODEX_AUTH_JSON_PATH pointing at the ChatGPT OAuth file; the ambient
#                OPENAI_API_KEY is the kindle key and answers 401 for luna
#   grok         the local grok OAuth JWT as XAI_API_KEY
set -u
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD"

claude_token() {
  python3 -c "import json;print(json.load(open('$HOME/.claude/.credentials.json'))['claudeAiOauth']['accessToken'])"
}
grok_key() {
  python3 -c "
import json
d = json.load(open('$HOME/.grok/auth.json'))
for v in d.values():
    if isinstance(v, dict) and v.get('key'):
        print(v['key']); break"
}

run() {   # run <config> <family>
  # One assignment per line: under `set -u`, a `local a=$1 b=$(f "$a")` chain read
  # back as "cfg: unbound variable" and the harbor redirect lost its log file.
  local cfg=$1
  local fam=$2
  local log
  log=/tmp/rr_$(basename "$cfg" .json).log
  case $fam in
    claude) export CLAUDE_CODE_OAUTH_TOKEN=$(claude_token) ;;
    codex)  export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"; unset OPENAI_API_KEY ;;
    grok)   export GROK_AUTH_JSON_PATH="$HOME/.grok/auth.json"; export XAI_API_KEY=$(grok_key) ;;
  esac
  echo "[$(date +%H:%M)] $cfg ($fam)"
  caffeinate -i harbor run -c "$cfg" --jobs-dir jobs >>"$log" 2>&1
  echo "[$(date +%H:%M)] done $cfg"
}

# Claude first and strictly serial: the account limit is shared across these five.
for c in rr_opus-5-medium rr_opus-5-high rr_fable-5-medium rr_fable-5-high \
         rr_sonnet-5-medium rr_sonnet-5-high; do
  [ -f "jobs/$c.json" ] && run "jobs/$c.json" claude
done

# The other families do not share a limit with each other, but Modal's gRPC client
# gives out above roughly a dozen concurrent trials, so they still go one job at a time.
for c in rr_luna-medium rr_luna-ultra rr_sol-ultra rr_terra-medium rr_terra-ultra; do
  [ -f "jobs/$c.json" ] && run "jobs/$c.json" codex
done
for c in rr_grok46-medium rr_p17_grok46-high rr_p17_grok46-medium; do
  [ -f "jobs/$c.json" ] && run "jobs/$c.json" grok
done

echo "[$(date +%H:%M)] all rerun jobs finished"
