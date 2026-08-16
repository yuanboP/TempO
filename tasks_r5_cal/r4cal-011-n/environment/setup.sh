#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY_URL="https://github.com/square/okhttp.git"
readonly BASE_COMMIT="d41a755c7e51be330f1ee7fb9891221ac74e78ec"

rm -rf /workspace
mkdir -p /workspace
cd /workspace

git init -q
git remote add origin "$REPOSITORY_URL"
git fetch -q --depth=1 origin "$BASE_COMMIT"
git checkout -q --detach FETCH_HEAD

./gradlew :okhttp:jvmTest \
  --tests okhttp3.RequestBodyTest \
  --no-daemon \
  --console=plain \
  --max-workers=2

rm -rf .git
