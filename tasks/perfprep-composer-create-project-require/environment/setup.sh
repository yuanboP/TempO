#!/usr/bin/env bash
set -euo pipefail

PHP_BIN="$(command -v php || true)"
PHP_LIBRARY_PATH=""
if [[ -z "$PHP_BIN" ]]; then
    if [[ "$(id -u)" -eq 0 ]]; then
        apt-get update
        DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends php-cli
        PHP_BIN="$(command -v php)"
    else
        runtime=/tmp/nodus-run/php-runtime
        debs=/tmp/nodus-run/php-debs
        rm -rf "$runtime" "$debs"
        mkdir -p "$runtime" "$debs"
        (
            cd "$debs"
            apt-get download php8.2-cli php8.2-common php8.2-opcache php8.2-readline libxml2 libsodium23 libargon2-1 libicu72
            for deb in ./*.deb; do dpkg-deb -x "$deb" "$runtime"; done
        )
        PHP_BIN="$runtime/usr/bin/php8.2"
        PHP_LIBRARY_PATH="$runtime/usr/lib/x86_64-linux-gnu"
        mkdir -p "$runtime/ini"
        for extension in phar iconv ctype tokenizer fileinfo posix; do
            printf 'extension=%s/usr/lib/php/20220829/%s.so\n' "$runtime" "$extension"
        done > "$runtime/ini/extensions.ini"
        export PHP_INI_SCAN_DIR="$runtime/ini"
    fi
fi

missing=()
for command in git curl unzip python3; do
    command -v "$command" >/dev/null 2>&1 || missing+=("$command")
done
if ((${#missing[@]})); then
    if [[ "$(id -u)" -eq 0 ]]; then
        apt-get update
        DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates "${missing[@]}"
    elif [[ " ${missing[*]} " == *" unzip "* ]]; then
        tools=/tmp/nodus-run/tools
        rm -rf "$tools"
        mkdir -p "$tools/debs" "$tools/root"
        (cd "$tools/debs" && apt-get download unzip && dpkg-deb -x ./*.deb "$tools/root")
        export PATH="$tools/root/usr/bin:$PATH"
        for command in "${missing[@]}"; do
            command -v "$command" >/dev/null 2>&1 || { echo "missing required command: $command" >&2; exit 1; }
        done
    else
        printf 'missing required commands without install permission: %s\n' "${missing[*]}" >&2
        exit 1
    fi
fi

rm -rf /workspace/composer
git clone https://github.com/composer/composer.git /workspace/composer
cd /workspace/composer
git checkout 09a63cc31bb0fbcb051624ebf6a250905d883c10
curl -fsSL https://getcomposer.org/download/latest-stable/composer.phar -o /tmp/composer.phar
LD_LIBRARY_PATH="$PHP_LIBRARY_PATH${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" COMPOSER_ALLOW_SUPERUSER=1 "$PHP_BIN" /tmp/composer.phar install --no-interaction --prefer-dist --no-progress --no-dev
rm -f /tmp/composer.phar
rm -rf /workspace/composer/.git
