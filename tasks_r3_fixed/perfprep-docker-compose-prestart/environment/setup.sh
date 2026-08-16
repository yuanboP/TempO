#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git make patch
rm -rf /var/lib/apt/lists/*

GO_VERSION=1.25.9
ARCH="$(dpkg --print-architecture)"
case "$ARCH" in
  amd64) GO_ARCH=amd64 ;;
  arm64) GO_ARCH=arm64 ;;
  *) echo "unsupported architecture: $ARCH" >&2; exit 1 ;;
esac
curl -fsSLo /tmp/go.tgz "https://go.dev/dl/go${GO_VERSION}.linux-${GO_ARCH}.tar.gz"
rm -rf /usr/local/go
tar -C /usr/local -xzf /tmp/go.tgz
rm /tmp/go.tgz
ln -sf /usr/local/go/bin/go /usr/local/bin/go
ln -sf /usr/local/go/bin/gofmt /usr/local/bin/gofmt

test "$(go version | awk '{print $3}')" = "go${GO_VERSION}"

rm -rf /workspace/compose
mkdir -p /workspace
git clone --no-tags https://github.com/docker/compose.git /workspace/compose
git -C /workspace/compose checkout --detach 943f8c929cd4783bc1d47da8305ef500939ed622
cd /workspace/compose
go mod download
make build
test -x bin/build/docker-compose
rm -rf .git
