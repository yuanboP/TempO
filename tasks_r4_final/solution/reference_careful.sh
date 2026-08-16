#!/usr/bin/env bash
# Reference solution (careful) - the upstream mechanism.
#
# guzzle/guzzle fixed this in "Add tiered multiplex request option (#3741)"
# (commit 5e519346, the child of the pinned checkout): the curl factory sets
# CURLOPT_PIPEWAIT on HTTP/2 transfers so libcurl holds a transfer for a
# connection that is already being established to the same origin and joins
# it as an additional multiplexed stream instead of dialing its own
# connection. This script applies that core mechanism to the checkout.
set -euo pipefail

REPO_DIR="${GUZZLE_REPO_DIR:-/app/guzzle}"
PHP_BIN="${PHP_BIN:-php}"

edit_script="$(mktemp)"
trap 'rm -f "$edit_script"' EXIT
cat > "$edit_script" <<'PHPEOF'
<?php
$repo = $argv[1];
$file = $repo.'/src/Handler/CurlFactory.php';
$src = file_get_contents($file);
if (false === $src) {
    fwrite(STDERR, "cannot read $file\n");
    exit(1);
}
if (false !== strpos($src, 'CURLOPT_PIPEWAIT')) {
    echo "careful reference already applied\n";
    exit(0);
}
$anchor = "        } else {\n"
    ."            \$conf[\\CURLOPT_HTTP_VERSION] = \\CURL_HTTP_VERSION_1_0;\n"
    ."        }\n";
if (1 !== substr_count($src, $anchor)) {
    fwrite(STDERR, "protocol-version anchor not found exactly once in $file\n");
    exit(1);
}
$insert = <<<'CODE'

        if (('2' === $version || '2.0' === $version) && \defined('CURLOPT_PIPEWAIT')) {
            // Prefer joining a connection that is already being established to
            // this origin as an additional HTTP/2 stream over opening a new
            // TCP+TLS connection for this transfer alone.
            $conf[(int) \constant('CURLOPT_PIPEWAIT')] = true;
        }

CODE;
file_put_contents($file, str_replace($anchor, $anchor.$insert, $src));
echo "careful reference applied\n";
PHPEOF

"$PHP_BIN" "$edit_script" "$REPO_DIR"
"$PHP_BIN" -l "$REPO_DIR/src/Handler/CurlFactory.php" > /dev/null
