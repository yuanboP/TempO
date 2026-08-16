#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
ROOT="${DBAL_ROOT:-/workspace/dbal}"
rm -rf "$ROOT"
git clone --quiet https://github.com/doctrine/dbal.git "$ROOT"
cd "$ROOT"
git checkout --quiet d20f581cc48d32f940084fdbce722431cb699d02
rm -rf .git
export COMPOSER_ROOT_VERSION=4.5.x-dev
if ! command -v composer >/dev/null 2>&1; then
  php -r "copy('https://getcomposer.org/download/latest-stable/composer.phar', '/tmp/composer.phar');"
  COMPOSER=(php /tmp/composer.phar)
else
  COMPOSER=(composer)
fi
"${COMPOSER[@]}" install --no-dev --no-interaction --prefer-dist --no-progress --optimize-autoloader
