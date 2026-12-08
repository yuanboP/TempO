#!/usr/bin/env bash
set -euo pipefail

# Run during the ENVIRONMENT build phase with public network access.
readonly BEFORE_SHA="058f6cb934f8ba9c49ae3c14a50cf3a8c3cbaff9"
readonly REPOSITORY_URL="https://github.com/phoenixframework/phoenix_live_view.git"
readonly TARGET_DIR="${TASK_REPO_DIR:-/app/phoenix_live_view}"

if ! command -v git >/dev/null || ! command -v mix >/dev/null; then
  if [ "$(id -u)" -ne 0 ]; then
    echo "setup requires git and Elixir/Mix, or root access to install them" >&2
    exit 1
  fi

  export DEBIAN_FRONTEND=noninteractive
  apt-get update
  apt-get install -y --no-install-recommends \
    ca-certificates git build-essential elixir erlang-dev
  rm -rf /var/lib/apt/lists/*
fi

rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"
git -C "$TARGET_DIR" init -q
git -C "$TARGET_DIR" remote add origin "$REPOSITORY_URL"
git -C "$TARGET_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$TARGET_DIR" checkout -q --detach FETCH_HEAD

cd "$TARGET_DIR"
mix local.hex --force
mix local.rebar --force
mix deps.get
MIX_ENV=test mix compile

rm -rf .git
