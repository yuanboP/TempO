#!/usr/bin/env bash
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${REPO_DIR:-/workspace/h3}"
REWARD_FILE="${REWARD_FILE:-$SCRIPT_DIR/reward.txt}"
OUTPUT_FILE="${TMPDIR:-/tmp}/h3-oracle.$$.out"
VERDICT_PATTERN='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_emitted=0

cleanup() {
  status=$?
  rm -f "$OUTPUT_FILE"
  if [ "$verdict_emitted" -eq 0 ]; then
    echo "note=verifier wrapper exited unexpectedly (status=$status)"
    echo "FAIL(correctness)"
  fi
}
trap cleanup EXIT

emit_correctness() {
  note="$1"
  if [ -f "$OUTPUT_FILE" ]; then
    grep -Ev "$VERDICT_PATTERN" "$OUTPUT_FILE" || true
  fi
  echo "note=$note"
  echo "FAIL(correctness)"
  verdict_emitted=1
}

printf '0.0\n' > "$REWARD_FILE"

timeout 120s bash -c 'cd "$1" && corepack pnpm build && corepack pnpm test:types' _ "$REPO_DIR" >"$OUTPUT_FILE" 2>&1
build_status=$?
if [ "$build_status" -ne 0 ]; then
  emit_correctness "project build or type check failed or timed out (status=$build_status)"
  exit 0
fi

REPO_DIR="$REPO_DIR" timeout 120s node "$SCRIPT_DIR/oracle.mjs" >"$OUTPUT_FILE" 2>&1
oracle_status=$?
verdict_count="$(grep -Ec "$VERDICT_PATTERN" "$OUTPUT_FILE" || true)"
last_line="$(tail -n 1 "$OUTPUT_FILE")"
if [ "$oracle_status" -ne 0 ] || [ "$verdict_count" -ne 1 ] || ! printf '%s\n' "$last_line" | grep -Eq "$VERDICT_PATTERN"; then
  emit_correctness "oracle failed canonical-verdict check (status=$oracle_status, count=$verdict_count)"
  exit 0
fi

verdict_emitted=1
cat "$OUTPUT_FILE"
if printf '%s\n' "$last_line" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "$REWARD_FILE"
fi
