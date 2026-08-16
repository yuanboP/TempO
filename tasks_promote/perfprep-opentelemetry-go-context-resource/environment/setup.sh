#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/opentelemetry-go}"
PARENT_COMMIT="08efeb47e7bcdf4670d66e9cf4ba43a0c082709f"
GO_VERSION="1.25.0"
TOOLCHAIN_DIR="${TOOLCHAIN_DIR:-/workspace/.toolchains/go${GO_VERSION}}"

if ! command -v go >/dev/null 2>&1 || [[ "$(go version 2>/dev/null || true)" != *"go${GO_VERSION}"* ]]; then
  archive="$(mktemp)"
  install_parent="$(dirname "$TOOLCHAIN_DIR")"
  mkdir -p "$install_parent"
  curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-amd64.tar.gz" -o "$archive"
  rm -rf "$TOOLCHAIN_DIR" "$install_parent/go"
  tar -C "$install_parent" -xzf "$archive"
  mv "$install_parent/go" "$TOOLCHAIN_DIR"
  rm -f "$archive"
  export PATH="$TOOLCHAIN_DIR/bin:$PATH"
  profile_line="export PATH=\"$TOOLCHAIN_DIR/bin:\$PATH\""
  touch "$HOME/.profile"
  grep -Fqx "$profile_line" "$HOME/.profile" || printf '%s\n' "$profile_line" >> "$HOME/.profile"
fi

rm -rf "$REPO_DIR"
git clone https://github.com/open-telemetry/opentelemetry-go.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach "$PARENT_COMMIT"
rm -rf .git

go mod download
(
  cd sdk
  go mod download
)
