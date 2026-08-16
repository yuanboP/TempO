#!/bin/bash
set -euo pipefail
export GH_TOKEN=

TARGET="${TASKFLOW_WORKDIR:-/app}"

if [[ $(id -u) -eq 0 ]] && command -v apt-get >/dev/null 2>&1; then
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
    build-essential ca-certificates cmake git python3
  rm -rf /var/lib/apt/lists/*
fi

rm -rf "$TARGET"
mkdir -p "$(dirname "$TARGET")"
git clone --quiet --no-checkout https://github.com/taskflow/taskflow.git "$TARGET"
git -C "$TARGET" checkout --quiet 46a9c1ab260950dcc1c50dd9ae8b1398929d370f
rm -rf "$TARGET/.git"

if id agent >/dev/null 2>&1; then
  chown -R agent:agent "$TARGET"
fi
