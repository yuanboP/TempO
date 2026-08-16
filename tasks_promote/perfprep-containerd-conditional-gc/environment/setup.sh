#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  build-essential \
  ca-certificates \
  curl \
  git \
  libbtrfs-dev \
  libseccomp-dev \
  pkg-config
rm -rf /var/lib/apt/lists/*

curl -fsSLo /tmp/go.tar.gz https://go.dev/dl/go1.26.2.linux-amd64.tar.gz
rm -rf /usr/local/go
tar -C /usr/local -xzf /tmp/go.tar.gz
rm -f /tmp/go.tar.gz
ln -sf /usr/local/go/bin/go /usr/local/bin/go
ln -sf /usr/local/go/bin/gofmt /usr/local/bin/gofmt

rm -rf /workspace/containerd
git clone https://github.com/containerd/containerd.git /workspace/containerd
cd /workspace/containerd
git checkout --detach 6b245216577b720f1eed8895e1d4ad14c5437938
rm -rf .git

go mod download
go test ./core/metadata
make binaries
