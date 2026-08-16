#!/usr/bin/env bash
set -euxo pipefail

# Pre-change commit: the parent of guzzle/guzzle 5e519346 ("Add tiered
# multiplex request option (#3741)"), i.e. the last commit before Guzzle
# learned to multiplex concurrent HTTP/2 requests over one connection.
git clone https://github.com/guzzle/guzzle.git /app/guzzle
cd /app/guzzle
git checkout af43f0694a53c204562e14aeee8257322c4cac72

# The history after this commit contains the upstream fix; the agent under
# test must not be able to see it.
rm -rf .git

# With .git gone composer cannot derive the root package version, and the dev
# dependency guzzlehttp/test-server pins guzzlehttp/guzzle to ^7.12.3, which
# an unversioned root package cannot satisfy. Pin the root version explicitly
# instead of keeping the history around.
export COMPOSER_ROOT_VERSION=7.15.99
composer install --no-interaction --no-progress
