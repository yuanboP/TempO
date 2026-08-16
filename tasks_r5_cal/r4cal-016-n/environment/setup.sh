#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY_URL="https://github.com/TanStack/query.git"
readonly PRE_CHANGE_COMMIT="43049c5534973bda14e1249d146d8ee7b68456ef"

rm -rf /app
git clone --filter=blob:none --no-checkout "${REPOSITORY_URL}" /app
git -C /app checkout --detach "${PRE_CHANGE_COMMIT}"
rm -rf /app/.git

test -f /app/packages/query-core/src/streamedQuery.ts
test ! -e /app/.git
