#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/cement}"
BEFORE_SHA="16eb53d496a9799d4f283ece8929fb24d0d9852a"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

mkdir -p "$TMP_DIR/bin"
cat > "$TMP_DIR/bin/gh" <<'PY'
#!/usr/bin/env python3
import os
import sys
import urllib.request

if len(sys.argv) < 3 or sys.argv[1] != 'api':
    raise SystemExit('usage: gh api ENDPOINT')

args = sys.argv[2:]
headers = {
    'Accept': 'application/vnd.github+json',
    'X-GitHub-Api-Version': '2022-11-28',
    'User-Agent': 'harbor-cement-setup',
}
endpoint = None
index = 0
while index < len(args):
    if args[index] in ('-H', '--header'):
        key, value = args[index + 1].split(':', 1)
        headers[key.strip()] = value.strip()
        index += 2
    elif args[index].startswith('-'):
        raise SystemExit(f'unsupported gh api option: {args[index]}')
    else:
        endpoint = args[index]
        index += 1

if endpoint is None:
    raise SystemExit('missing endpoint')
token = os.environ.get('GH_TOKEN')
if token:
    headers['Authorization'] = f'Bearer {token}'
url = endpoint if endpoint.startswith('http') else f'https://api.github.com/{endpoint.lstrip("/")}'
request = urllib.request.Request(url, headers=headers)
with urllib.request.urlopen(request) as response:
    sys.stdout.buffer.write(response.read())
PY
chmod +x "$TMP_DIR/bin/gh"
export PATH="$TMP_DIR/bin:$PATH"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
gh api -H 'Accept: application/vnd.github+json' \
    "repos/datafolklabs/cement/tarball/$BEFORE_SHA" > "$TMP_DIR/cement.tar.gz"
tar -xzf "$TMP_DIR/cement.tar.gz" -C "$REPO_DIR" --strip-components=1
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
mkdir -p "$TMP_DIR/home" "$TMP_DIR/pip-cache"
export HOME="$TMP_DIR/home" PIP_CACHE_DIR="$TMP_DIR/pip-cache"
python -m venv .venv
. .venv/bin/activate
python -I -m pip install -U pip build wheel
python -I -m pip install -U 'setuptools<80' 'pdm-backend<2.5'
python -I -m pip install --no-build-isolation -e '.[generate,jinja2]' pytest pytest-cov
python -I -m build --no-isolation
python -I -m pytest -q --override-ini addopts='' tests/ext/test_ext_generate.py || test $? -eq 1
