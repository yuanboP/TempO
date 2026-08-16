#!/bin/bash
set -uo pipefail

TESTS_DIR="${TESTS_DIR:-/tests}"
VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
mkdir -p "$VERIFIER_LOG_DIR"
printf '0.0\n' > "$VERIFIER_LOG_DIR/reward.txt"

REPO="${TASKFLOW_REPO:-$PWD}"
if [[ ! -f "$REPO/taskflow/taskflow.hpp" && -f /app/taskflow/taskflow.hpp ]]; then
  REPO=/app
fi

RAW=$(mktemp)
FINAL=$(mktemp)
trap 'rm -f "$RAW" "$FINAL"' EXIT

set +e
timeout "${ORACLE_WRAPPER_TIMEOUT:-1200}" python3 "$TESTS_DIR/oracle.py" "$REPO" >"$RAW" 2>&1
STATUS=$?
set -e

COUNT=$(grep -E -c '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$RAW" || true)
LAST=$(tail -n 1 "$RAW" 2>/dev/null || true)

if [[ $STATUS -eq 0 && $COUNT -eq 1 && "$LAST" =~ ^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$ ]]; then
  cat "$RAW" > "$FINAL"
else
  grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$RAW" > "$FINAL" || true
  printf 'note=oracle wrapper failure status=%s verdict_count=%s\n' "$STATUS" "$COUNT" >> "$FINAL"
  printf 'FAIL(correctness)\n' >> "$FINAL"
fi

cat "$FINAL"
if tail -n 1 "$FINAL" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "$VERIFIER_LOG_DIR/reward.txt"
fi
