#!/usr/bin/env bash
set -euo pipefail

SHA=af16d8ef8af31b9cc2cfa19416d6a5aa27f872eb
ROOT=/workspace
REPO="$ROOT/crossplane"
TOOLS="$ROOT/.perfprep-tools"
mkdir -p "$TOOLS" /tmp/perfprep-setup

if ! command -v gh >/dev/null 2>&1; then
  # `gh` is not in the Debian apt repos, so provide a minimal `gh api` shim
  # (python3 + urllib) instead of `apt download gh`. Honors GH_TOKEN for
  # authenticated (5000/hr) GitHub API access when available.
  mkdir -p "$TOOLS/bin"
  cat > "$TOOLS/bin/gh" <<'PY'
#!/usr/bin/env python3
import os, sys, urllib.request
if len(sys.argv) < 3 or sys.argv[1] != "api":
    raise SystemExit("only gh api is supported")
headers = {"X-GitHub-Api-Version": "2022-11-28"}
args = sys.argv[2:]
endpoint = None
i = 0
while i < len(args):
    if args[i] == "-H":
        key, value = args[i + 1].split(":", 1)
        headers[key.strip()] = value.strip()
        i += 2
    else:
        endpoint = args[i]
        i += 1
if not endpoint:
    raise SystemExit("missing endpoint")
token = os.environ.get("GH_TOKEN")
if token:
    headers["Authorization"] = "Bearer " + token
request = urllib.request.Request("https://api.github.com/" + endpoint, headers=headers)
with urllib.request.urlopen(request) as response:
    sys.stdout.buffer.write(response.read())
PY
  chmod +x "$TOOLS/bin/gh"
  export PATH="$TOOLS/bin:$PATH"
fi

rm -rf "$REPO"
gh api -H 'Accept: application/vnd.github+json' \
  "repos/crossplane/crossplane/tarball/$SHA" > /tmp/perfprep-setup/crossplane.tar.gz
mkdir -p "$REPO"
tar -xzf /tmp/perfprep-setup/crossplane.tar.gz -C "$REPO" --strip-components=1
rm -rf "$REPO/.git"

if [ ! -x "$TOOLS/go/bin/go" ]; then
  curl -fsSLo /tmp/perfprep-setup/go.tar.gz https://go.dev/dl/go1.25.9.linux-amd64.tar.gz
  rm -rf "$TOOLS/go"
  tar -xzf /tmp/perfprep-setup/go.tar.gz -C "$TOOLS"
fi

mkdir -p "$TOOLS/envtest"
if [ ! -x "$TOOLS/envtest/kube-apiserver" ]; then
  curl -fsSLo "$TOOLS/envtest/kube-apiserver" https://dl.k8s.io/v1.35.0/bin/linux/amd64/kube-apiserver
  curl -fsSLo "$TOOLS/envtest/kubectl" https://dl.k8s.io/v1.35.0/bin/linux/amd64/kubectl
  cd /tmp/perfprep-setup
  apt download etcd-server >/dev/null
  rm -rf etcd-root
  mkdir etcd-root
  dpkg-deb -x etcd-server_*.deb etcd-root
  cp etcd-root/usr/bin/etcd "$TOOLS/envtest/etcd"
  chmod +x "$TOOLS/envtest/kube-apiserver" "$TOOLS/envtest/kubectl" "$TOOLS/envtest/etcd"
fi

cd "$REPO"
export PATH="$TOOLS/go/bin:$PATH"
export GOTOOLCHAIN=local
export CGO_ENABLED=0
go mod download
go test ./internal/engine ./internal/controller/apiextensions/managed
go build ./cmd/crossplane
cat > "$ROOT/.perfprep-env" <<ENV
export PATH="$TOOLS/go/bin:\$PATH"
export GOTOOLCHAIN=local
export CGO_ENABLED=0
export PERFPREP_ASSETS="$TOOLS/envtest"
ENV
