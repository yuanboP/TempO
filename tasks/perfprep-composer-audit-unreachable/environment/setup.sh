#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ] && command -v apt-get >/dev/null 2>&1; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates curl git unzip
    rm -rf /var/lib/apt/lists/*
fi

rm -rf /workspace/composer
git clone https://github.com/composer/composer.git /workspace/composer
cd /workspace/composer
git checkout 0e9a50512e202107cafdcde57c58a8740dac8cc7
rm -rf .git

curl -fsSL https://getcomposer.org/installer -o /tmp/composer-setup.php
php /tmp/composer-setup.php --version=2.10.2 --install-dir=/tmp --filename=composer
rm /tmp/composer-setup.php
php /tmp/composer install --no-dev --no-interaction --prefer-source
rm /tmp/composer
