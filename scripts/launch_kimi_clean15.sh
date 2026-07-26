#!/bin/bash
# Launch kimi-k2.6-nvfp4 (Modal hosted endpoint) on the clean15 leaderboard set,
# codex scaffold via the CODEX_EXTRA_CONFIG harbor patch (custom provider +
# Modal proxy-auth headers).
#
# Usage: KIMI_URL=https://25hackmit--....modal.run ./scripts/launch_kimi_clean15.sh
set -euo pipefail
: "${KIMI_URL:?set KIMI_URL to the Modal endpoint base URL (no /v1 suffix)}"

HOST="${KIMI_URL#*://}"; HOST="${HOST%%/*}"
MODAL_KEY=$(python3 -c "import json;print(json.load(open('$HOME/.modal-proxy-token.json'))['Modal-Key'])")
MODAL_SECRET=$(python3 -c "import json;print(json.load(open('$HOME/.modal-proxy-token.json'))['Modal-Secret'])")

# 1) sanity: endpoint answers with proxy auth
echo "== probing $KIMI_URL/v1/models"
curl -sf -m 20 -H "Modal-Key: $MODAL_KEY" -H "Modal-Secret: $MODAL_SECRET" \
  "$KIMI_URL/v1/models" | head -c 300; echo

# 2) ensure endpoint host is in every clean15 task allowlist
cd "$(dirname "$0")/.."
python3 - "$HOST" <<'EOF'
import sys, re, glob
host = sys.argv[1]
n = 0
for f in glob.glob("tasks/perfprep-*/task.toml"):
    s = open(f).read()
    if "allowed_hosts" in s and host not in s:
        s2 = re.sub(r'allowed_hosts = \[', f'allowed_hosts = ["{host}", ', s, count=1)
        open(f, "w").write(s2); n += 1
print(f"allowlist updated in {n} task.toml files (+{host})")
EOF

# 3) launch
export CODEX_EXTRA_CONFIG="model_provider = \"modalkimi\"

[model_providers.modalkimi]
name = \"modalkimi\"
base_url = \"$KIMI_URL/v1\"
wire_api = \"responses\"
env_key = \"OPENAI_API_KEY\"
http_headers = { \"Modal-Key\" = \"$MODAL_KEY\", \"Modal-Secret\" = \"$MODAL_SECRET\" }"

exec harbor run -c jobs/kimi26_clean15.json
