#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN="${GH_TOKEN:-}"

rm -rf /workspace/openid-client /workspace/.node10 /tmp/openid-client.tar.gz /tmp/gh-bin
mkdir -p /tmp/gh-bin /workspace/openid-client

cat > /tmp/gh-bin/gh <<'SH'
#!/usr/bin/env bash
set -euo pipefail
[[ "${1:-}" == "api" ]] || { echo "only gh api is supported" >&2; exit 2; }
shift
headers=()
method=GET
endpoint=""
while (($#)); do
  case "$1" in
    -H) headers+=(-H "$2"); shift 2 ;;
    -X|--method) method="$2"; shift 2 ;;
    *) endpoint="$1"; shift ;;
  esac
done
auth=()
if [[ -n "${GH_TOKEN:-}" ]]; then
  auth=(-H "Authorization: Bearer ${GH_TOKEN}")
fi
exec curl -fsSL -X "$method" "${auth[@]}" \
  -H "X-GitHub-Api-Version: 2022-11-28" "${headers[@]}" \
  "https://api.github.com/${endpoint}"
SH
chmod +x /tmp/gh-bin/gh
export PATH="/tmp/gh-bin:${PATH}"

gh api -H "Accept: application/vnd.github+json" \
  repos/panva/openid-client/tarball/83d3d3cb7b3243e0e8711ae8535e58bf0397fe56 \
  > /tmp/openid-client.tar.gz

tar -xzf /tmp/openid-client.tar.gz -C /workspace/openid-client --strip-components=1
rm -rf /workspace/openid-client/.git

npm install --prefix /workspace/.node10 --no-audit --no-fund \
  node@10.24.1 npm@6.14.12

NODE10=/workspace/.node10/node_modules/node/bin/node
NPM6=/workspace/.node10/node_modules/npm/bin/npm-cli.js
export PATH="/workspace/.node10/node_modules/node/bin:${PATH}"
cd /workspace/openid-client
"$NODE10" "$NPM6" install --scripts-prepend-node-path=true --no-audit --no-fund
"$NODE10" "$NPM6" install --scripts-prepend-node-path=true --no-save --no-audit --no-fund object-hash@1.3.1
"$NODE10" "$NPM6" test --scripts-prepend-node-path=true
"$NODE10" "$NPM6" run lint --scripts-prepend-node-path=true
rm -f package-lock.json
