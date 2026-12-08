#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
GO_VERSION="1.23.0"
GO_ROOT="${GO_ROOT:-/usr/local/go}"

install_go() {
  local archive="/tmp/go${GO_VERSION}.linux-amd64.tar.gz"
  curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-amd64.tar.gz" -o "$archive"
  rm -rf "$GO_ROOT"
  mkdir -p "$(dirname "$GO_ROOT")"
  tar -C "$(dirname "$GO_ROOT")" -xzf "$archive"
  rm -f "$archive"
}

if ! command -v go >/dev/null 2>&1; then
  install_go
else
  current="$(go env GOVERSION 2>/dev/null || true)"
  case "$current" in
    go1.23.*|go1.2[4-9].*|go1.[3-9][0-9].*) ;;
    *) install_go ;;
  esac
fi
export PATH="$GO_ROOT/bin:$PATH"

rm -rf "$APP_DIR"
mkdir -p "$APP_DIR"
git -C "$APP_DIR" init -q
git -C "$APP_DIR" remote add origin https://github.com/caddyserver/caddy.git
git -C "$APP_DIR" fetch -q --depth 1 origin 792f1c7ed759b97ee6dc80246cf2de054c09a12f
git -C "$APP_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$APP_DIR/.git"

cd "$APP_DIR"
go mod download all
(
  cd cmd/caddy
  go build
)
chmod -R a+rwX "$APP_DIR"
