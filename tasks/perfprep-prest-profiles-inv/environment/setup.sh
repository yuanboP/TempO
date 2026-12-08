#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git postgresql postgresql-client
rm -rf /var/lib/apt/lists/*

if ! command -v go >/dev/null 2>&1 || [[ "$(go env GOVERSION 2>/dev/null || true)" != "go1.26.0" ]]; then
  curl -fsSL https://go.dev/dl/go1.26.0.linux-amd64.tar.gz -o /tmp/go.tar.gz
  rm -rf /usr/local/go
  tar -C /usr/local -xzf /tmp/go.tar.gz
  rm -f /tmp/go.tar.gz
  export PATH="/usr/local/go/bin:$PATH"
fi

export TASK_REPO="${TASK_REPO:-/app/prest}"
export GOMODCACHE="${GOMODCACHE:-/opt/go/pkg/mod}"
export GOCACHE="${GOCACHE:-/opt/go/build-cache}"
mkdir -p "$TASK_REPO" "$GOMODCACHE" "$GOCACHE"

git init "$TASK_REPO"
git -C "$TASK_REPO" remote add origin https://github.com/prest/prest.git
git -C "$TASK_REPO" fetch --depth 1 origin 31a9854f1af0f81de4c7f3692e9b08cfd6b393ad
git -C "$TASK_REPO" checkout --detach FETCH_HEAD

cd "$TASK_REPO"
go mod download
go build -o /tmp/prestd-baseline ./cmd/prestd
rm -f /tmp/prestd-baseline
rm -rf .git

cat > /root/AGENTS.md <<'AGENTS'
Work in /app/prest. The environment is offline during the agent phase; Go modules are already cached.
AGENTS
