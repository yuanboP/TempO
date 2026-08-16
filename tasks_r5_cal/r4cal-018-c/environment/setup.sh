#!/bin/sh
set -eu

REPO_URL="https://github.com/redis/redis-py.git"
PRE_CHANGE_PARENT="e229aa07eae4bdc165df4dd1ca1d2a19bf443eeb"

rm -rf /workspace
mkdir -p /workspace
git clone --quiet "$REPO_URL" /workspace
git -C /workspace checkout --quiet "$PRE_CHANGE_PARENT"
rm -rf /workspace/.git
