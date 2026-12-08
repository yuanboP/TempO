#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export COMPOSER_ALLOW_SUPERUSER=1
export COMPOSER_NO_INTERACTION=1
export COMPOSER_PROCESS_TIMEOUT=1200
export COMPOSER_ROOT_VERSION=7.2.x-dev

apt-get update
apt-get install -y --no-install-recommends \
    ca-certificates curl git patch unzip xz-utils \
    libicu-dev libonig-dev libxslt1-dev libzip-dev
rm -rf /var/lib/apt/lists/*

# xmlreader includes "ext/dom/dom_ce.h", which lives in the extracted PHP
# source tree but is not on the default include path, so the build fails with
# "ext/dom/dom_ce.h: No such file or directory". Point the compiler at the
# source root so the dom header resolves regardless of parallel build order.
export CPPFLAGS="${CPPFLAGS:-} -I/usr/src/php"
export CFLAGS="${CFLAGS:-} -I/usr/src/php"
docker-php-ext-install -j"$(nproc)" dom intl mbstring simplexml xml xmlreader xmlwriter xsl zip

curl -fsSL https://getcomposer.org/installer -o /tmp/composer-setup.php
php /tmp/composer-setup.php --install-dir=/usr/local/bin --filename=composer
rm -f /tmp/composer-setup.php
composer --version

repo=/workspace/symfony
rm -rf "$repo"
mkdir -p "$repo"
cd "$repo"
git init
git remote add origin https://github.com/symfony/symfony.git
git fetch --depth=1 origin 6864dbe5a6f578cb5b9d9a830fe8bb31b504f55d
git checkout --detach FETCH_HEAD

composer update --no-progress --ignore-platform-req=php+
./phpunit install

rm -rf .git
chmod -R a+rwX "$repo"
