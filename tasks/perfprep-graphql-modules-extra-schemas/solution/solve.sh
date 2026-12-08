#!/usr/bin/env bash
set -euxo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/graphql-modules
git apply "$HERE/reference_careful.py"
/workspace/.tools/node_modules/.bin/yarn build
