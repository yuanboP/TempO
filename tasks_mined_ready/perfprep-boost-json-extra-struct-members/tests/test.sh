#!/usr/bin/env bash
set -u

REWARD=${REWARD_FILE:-/logs/verifier/reward.txt}
TEST_DIR=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$(dirname "$REWARD")"
printf '0.0\n' >"$REWARD"

BUILD_LOG=/tmp/boost-json-oracle-build.log
RUN_LOG=/tmp/boost-json-oracle-run.log
CLEAN_LOG=/tmp/boost-json-oracle-clean.log
BINARY=/tmp/boost-json-oracle
rm -f "$BUILD_LOG" "$RUN_LOG" "$CLEAN_LOG" "$BINARY" /tmp/boost-json-oracle-final.log

if ! timeout 180s g++ -std=c++17 -O2 \
    -I/workspace/boost-json/include \
    -I/workspace/deps/boost_1_86_0 \
    "$TEST_DIR/oracle.cpp" /workspace/boost-json/src/src.cpp \
    -o "$BINARY" >"$BUILD_LOG" 2>&1; then
    printf 'note=oracle build failed\n'
    printf 'FAIL(correctness)\n'
    exit 1
fi

timeout 60s "$BINARY" >"$RUN_LOG" 2>&1
RUN_STATUS=$?

grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$RUN_LOG" >"$CLEAN_LOG" || true
cat "$CLEAN_LOG"

if [ "$RUN_STATUS" -eq 124 ]; then
    printf 'note=oracle execution timed out\n'
    VERDICT='FAIL(correctness)'
else
    VERDICT=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$RUN_LOG" | tail -n 1 || true)
    if [ -z "$VERDICT" ]; then
        printf 'note=oracle produced no canonical verdict\n'
        VERDICT='FAIL(correctness)'
    fi
fi

printf '%s\n' "$VERDICT" | tee -a /tmp/boost-json-oracle-final.log
if tail -n 1 /tmp/boost-json-oracle-final.log | grep -x '^PASS(efficient)$' >/dev/null; then
    printf '1.0\n' >"$REWARD"
    exit 0
fi
exit 1
