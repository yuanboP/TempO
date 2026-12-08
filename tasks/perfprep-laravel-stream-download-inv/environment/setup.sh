#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
BEFORE_SHA="33ea741d1130266f7859080066cde7aae700729d"

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq \
    ca-certificates composer git php-cli php-mbstring php-xml php-zip unzip

rm -rf "$APP_DIR"
git clone --quiet https://github.com/laravel/framework.git "$APP_DIR"
git -C "$APP_DIR" checkout --quiet "$BEFORE_SHA"

cd "$APP_DIR"
export COMPOSER_ALLOW_SUPERUSER=1
composer update \
    --no-dev \
    --prefer-dist \
    --no-interaction \
    --no-progress \
    --no-plugins \
    --no-scripts \
    --no-audit \
    --ignore-platform-reqs

rm -rf .git
