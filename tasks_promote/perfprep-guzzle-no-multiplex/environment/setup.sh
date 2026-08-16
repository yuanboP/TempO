#!/usr/bin/env bash
set -euo pipefail

target_dir="${1:-/app}"
parent_commit="c124a5ade393fa9694289a8a0e25654aee9b2824"

rm -rf "$target_dir"
git clone --quiet https://github.com/guzzle/guzzle.git "$target_dir"
cd "$target_dir"
git checkout --quiet "$parent_commit"
rm -rf .git

COMPOSER_ROOT_VERSION=7.15.x-dev composer install \
    --no-interaction \
    --prefer-dist \
    --no-progress

test -f vendor/autoload.php
php -r 'if (!extension_loaded("curl")) { fwrite(STDERR, "ext-curl is required\n"); exit(1); }'
