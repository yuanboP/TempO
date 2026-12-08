#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

# php:8.0-cli is a bullseye image and bullseye is end-of-life. deb.debian.org
# still serves a bullseye-security index that advertises package versions whose
# files are gone, so `apt-get install` fails with a 404 on libpython3.9-minimal
# and the image stops building -- it built when the paper's grid ran. The frozen
# archive has the matching files and, being frozen, keeps building the same way.
cat > /etc/apt/sources.list <<'SOURCES'
deb http://archive.debian.org/debian bullseye main
deb http://archive.debian.org/debian-security bullseye-security main
SOURCES
apt-get -o Acquire::Check-Valid-Until=false update
apt-get install -y --no-install-recommends git curl unzip python3 libicu-dev libzip-dev zlib1g-dev
docker-php-ext-install -j"$(nproc)" intl zip
rm -rf /var/lib/apt/lists/*

curl -fsSL https://getcomposer.org/download/latest-2.2.x/composer.phar -o /usr/local/bin/composer
chmod +x /usr/local/bin/composer

rm -rf /app/composer
mkdir -p /app
git clone https://github.com/composer/composer.git /app/composer
git -C /app/composer checkout a4a89f1508e7c3c91e6656177b6e0823239dc27c
rm -rf /app/composer/.git

cd /app/composer
composer install --ansi --no-interaction --no-progress --prefer-dist
cp composer.json /tmp/composer.json.baseline
cp composer.lock /tmp/composer.lock.baseline
composer config platform --unset
composer require --no-update --dev "symfony/phpunit-bridge:~5.2"
composer update --ansi --no-interaction --no-progress --prefer-dist symfony/phpunit-bridge phpspec/prophecy phpdocumentor/reflection-docblock sebastian/comparator sebastian/diff sebastian/exporter sebastian/recursion-context doctrine/instantiator
php bin/composer validate
# Warm the phpunit cache / build vendor bins. A handful of Composer's own baseline
# tests (solver-problem format-description assertions, HHVM/ext-zip "risky" tests) are
# environment-sensitive and can fail here; they are unrelated to this task, and the
# oracle performs its own functional checks, so do not let them abort image provisioning.
php vendor/bin/simple-phpunit --verbose || echo "warn: baseline simple-phpunit reported failures (ignored during provisioning)"
cp /tmp/composer.json.baseline composer.json
cp /tmp/composer.lock.baseline composer.lock
