#!/usr/bin/env bash
set -u
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
REWARD_DIR=${REWARD_DIR:-/logs/verifier}
mkdir -p "$REWARD_DIR" 2>/dev/null || true
printf '0.0\n' > "$REWARD_DIR/reward.txt" 2>/dev/null || true
OUT=$(mktemp)
if ! timeout 660s python3 "$SCRIPT_DIR/oracle.py" >"$OUT" 2>&1; then
  printf 'note=oracle timed out or terminated unexpectedly\n'
  printf 'FAIL(correctness)\n'
  rm -f "$OUT"
  exit 0
fi
COUNT=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUT" || true)
LAST=$(awk 'NF { line=$0 } END { print line }' "$OUT")
if [ "$COUNT" -ne 1 ] || ! printf '%s\n' "$LAST" | grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
  printf 'note=oracle emitted malformed verdict output\n'
  printf 'FAIL(correctness)\n'
  rm -f "$OUT"
  exit 0
fi
cat "$OUT"
if printf '%s\n' "$LAST" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "$REWARD_DIR/reward.txt" 2>/dev/null || true
fi
rm -f "$OUT"
