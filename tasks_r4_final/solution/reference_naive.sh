#!/usr/bin/env bash
# Reference solution (naive) - the obvious implementation that skips the
# cheap mechanism.
#
# Instead of asking libcurl to hold transfers for an in-flight connection
# (CURLOPT_PIPEWAIT), this version tries to make the per-request connections
# cheaper: every HTTP/2 transfer is attached to a shared curl share handle so
# TLS sessions and DNS lookups are reused across the batch. That is real,
# functionally correct code - every response is byte-identical - but each
# request in a concurrent batch still dials its own TCP connection, so the
# batch pays one connection per request instead of multiplexing streams over
# one.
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
if (false !== strpos($src, 'h2SessionShareHandle')) {
    echo "naive reference already applied\n";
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

        if (('2' === $version || '2.0' === $version) && \defined('CURLOPT_SHARE') && null === $this->shareHandle) {
            // Reuse TLS sessions and DNS results across the transfers of a
            // batch so each connection's handshake is as cheap as possible.
            $conf[(int) \constant('CURLOPT_SHARE')] = self::h2SessionShareHandle();
        }

CODE;
$src = str_replace($anchor, $anchor.$insert, $src);

$method = <<<'CODE'

    /**
     * @var \CurlShareHandle|resource|null
     */
    private static $h2SessionShareHandle;

    /**
     * Shared TLS-session / DNS cache attached to every HTTP/2 transfer so a
     * concurrent batch pays at most one full TLS handshake and one DNS
     * lookup per origin.
     *
     * @return \CurlShareHandle|resource
     */
    private static function h2SessionShareHandle()
    {
        if (null === self::$h2SessionShareHandle) {
            $sh = \curl_share_init();
            \curl_share_setopt($sh, \CURLSHOPT_SHARE, \CURL_LOCK_DATA_SSL_SESSION);
            \curl_share_setopt($sh, \CURLSHOPT_SHARE, \CURL_LOCK_DATA_DNS);
            self::$h2SessionShareHandle = $sh;
        }

        return self::$h2SessionShareHandle;
    }
CODE;

// Insert the helper just before the final closing brace of the class.
$pos = strrpos($src, "\n}");
if (false === $pos) {
    fwrite(STDERR, "class closing brace not found in $file\n");
    exit(1);
}
$src = substr($src, 0, $pos)."\n".$method."\n}\n";
file_put_contents($file, $src);
echo "naive reference applied\n";
PHPEOF

"$PHP_BIN" "$edit_script" "$REPO_DIR"
"$PHP_BIN" -l "$REPO_DIR/src/Handler/CurlFactory.php" > /dev/null
