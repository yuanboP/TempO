#!/usr/bin/env bash
set -euo pipefail

REPO_SHA="8e86732f0a47357769d69e82bde352051e20f837"
RSC_VERSION="0.0.0-experimental-7670501b-20241124"
ROOT="${1:-/workspace/relay}"

if ! command -v gh >/dev/null 2>&1; then
  mkdir -p /tmp/perfprep-bin
  cat >/tmp/perfprep-bin/gh <<'PY'
#!/usr/bin/env python3
import os
import sys
import urllib.request

arguments = sys.argv[1:]
if not arguments or arguments[0] != 'api':
    raise SystemExit('This bootstrap supports only gh api.')
headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'gh-api-bootstrap'}
token = os.environ.get('GH_TOKEN')
if token:
    headers['Authorization'] = 'Bearer ' + token
endpoint = None
index = 1
while index < len(arguments):
    if arguments[index] in ('-H', '--header'):
        key, value = arguments[index + 1].split(':', 1)
        headers[key.strip()] = value.strip()
        index += 2
    else:
        endpoint = arguments[index]
        index += 1
if endpoint is None:
    raise SystemExit('Missing API endpoint.')
url = 'https://api.github.com/' + endpoint.lstrip('/')
with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as response:
    sys.stdout.buffer.write(response.read())
PY
  chmod +x /tmp/perfprep-bin/gh
  export PATH="/tmp/perfprep-bin:$PATH"
fi

rm -rf "$ROOT"
mkdir -p "$ROOT"
archive="$(mktemp)"
gh api -H 'Accept: application/vnd.github+json' \
  "repos/facebook/relay/tarball/$REPO_SHA" >"$archive"
tar -xzf "$archive" --strip-components=1 -C "$ROOT"
rm -f "$archive"
rm -rf "$ROOT/.git"

cd "$ROOT"
corepack yarn install --frozen-lockfile --ignore-scripts
corepack yarn add --dev --ignore-scripts "react-server-dom-webpack@$RSC_VERSION"
corepack yarn build
