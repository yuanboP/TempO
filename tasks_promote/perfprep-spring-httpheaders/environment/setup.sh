#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/app}"
BEFORE_SHA="4ef2b429e02381a0f543093c4c74825a79ae7811"

if ! command -v git >/dev/null || ! command -v python3 >/dev/null || ! command -v patch >/dev/null; then
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git python3 patch ca-certificates
  rm -rf /var/lib/apt/lists/*
fi

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git init "$REPO_DIR"
git -C "$REPO_DIR" remote add origin https://github.com/spring-projects/spring-framework.git
git -C "$REPO_DIR" fetch --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
./gradlew --no-daemon --console=plain :spring-web:test --tests org.springframework.http.HttpHeadersTests
./gradlew --no-daemon --console=plain :spring-web:jmhJar
