#!/usr/bin/env bash
set -euo pipefail

readonly REPO_URL="https://github.com/cockroachdb/cockroach.git"
readonly REVISION="c93af9d072677ad5022d1772a9cff540402d30bf"
readonly WORKDIR="/app"
readonly BAZELISK_VERSION="1.26.0"
readonly BAZELISK_SHA256="6539c12842ad76966f3d493e8f80d67caa84ec4a000e220d5459833c967c12bc"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates \
  curl \
  git \
  build-essential \
  bison \
  python3 \
  pkg-config
rm -rf /var/lib/apt/lists/*

curl -fsSL \
  "https://github.com/bazelbuild/bazelisk/releases/download/v${BAZELISK_VERSION}/bazelisk-linux-amd64" \
  -o /usr/local/bin/bazel
printf '%s  %s\n' "$BAZELISK_SHA256" /usr/local/bin/bazel | sha256sum -c -
chmod 0755 /usr/local/bin/bazel

rm -rf "$WORKDIR"
mkdir -p "$WORKDIR"
git -C "$WORKDIR" init
git -C "$WORKDIR" remote add origin "$REPO_URL"
git -C "$WORKDIR" fetch --depth=1 origin "$REVISION"
git -C "$WORKDIR" checkout --detach FETCH_HEAD

git -C "$WORKDIR" submodule update --init --depth=1

cd "$WORKDIR"
bazel build //pkg/cmd/cockroach-short \
  --remote_cache= \
  --spawn_strategy=local \
  --strategy=Genrule=local

rm -rf "$WORKDIR/.git"
find "$WORKDIR" -name .git -type d -prune -exec rm -rf {} +
chmod -R a+rwX "$WORKDIR"
