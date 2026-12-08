#!/bin/bash
set -euxo pipefail

APP_DIR="${APP_DIR:-/app}"
BEFORE_SHA="f26830ae8436c2eee421460faa40afae06f4fba1"

if [[ "$(node --version)" != "v24.16.0" ]]; then
    echo "Node.js 24.16.0 is required; found $(node --version)" >&2
    exit 1
fi

rm -rf "$APP_DIR"
git clone https://github.com/mobxjs/mobx.git "$APP_DIR"
cd "$APP_DIR"
git checkout --detach "$BEFORE_SHA"
rm -rf .git
npm ci
npm run build
