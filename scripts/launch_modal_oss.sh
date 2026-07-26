#!/bin/bash
# Launch an open-source model hosted on a Modal endpoint against R4 tasks, via
# the terminus-2 scaffold (host-side LiteLLM -> Modal OpenAI-compatible /v1,
# proxy-auth headers). See scripts/agents/modal_terminus.py.
#
# Usage:
#   MODAL_LLM_URL=https://data-daclub--....modal.run \
#     ./scripts/launch_modal_oss.sh [TASK_DIR] [N_CONCURRENT] [JOB_NAME]
# Defaults: TASK_DIR=tasks_r4_eval  N_CONCURRENT=1  JOB_NAME=r4-<model>-smoke
set -euo pipefail
: "${MODAL_LLM_URL:?set MODAL_LLM_URL to the Modal endpoint base URL (no /v1 suffix)}"
cd "$(dirname "$0")/.."

TASK_DIR="${1:-tasks_r4_eval}"
NCC="${2:-1}"
URL="${MODAL_LLM_URL%/}"

export MODAL_KEY="${MODAL_KEY:-$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/.modal-proxy-token.json')))['Modal-Key'])")}"
export MODAL_SECRET="${MODAL_SECRET:-$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/.modal-proxy-token.json')))['Modal-Secret'])")}"

# 1) probe /v1/models with proxy auth -> resolve the served model id
echo "== probing $URL/v1/models"
MODELS_JSON=$(curl -sf -m 30 -H "Modal-Key: $MODAL_KEY" -H "Modal-Secret: $MODAL_SECRET" "$URL/v1/models") \
  || { echo "PROBE FAILED (endpoint not ready or auth wrong)"; exit 1; }
MODEL_ID=$(python3 -c "import sys,json;d=json.load(sys.stdin);print(d['data'][0]['id'])" <<<"$MODELS_JSON")
echo "served model id: $MODEL_ID"

MODEL="openai/$MODEL_ID"
JOB_NAME="${3:-r4-$(echo "$MODEL_ID" | tr '/.' '--' | cut -c1-24)-smoke}"

export MODAL_LLM_URL="$URL"
export PYTHONPATH="$PWD"

echo "== launching terminus-2 :: $MODEL on $TASK_DIR (n=$NCC) job=$JOB_NAME"
exec harbor run -p "$TASK_DIR" \
  -a scripts.agents.modal_terminus:ModalTerminus \
  -m "$MODEL" \
  -e modal --n-concurrent "$NCC" \
  --job-name "$JOB_NAME" --jobs-dir jobs
