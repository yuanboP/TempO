#!/usr/bin/env bash
set -u

REPO_DIR="${REPO_DIR:-/app/tortoise-orm}"
VENV_DIR="${VENV_DIR:-/opt/tortoise-venv}"
TEST_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="${LOG_DIR:-/logs/verifier}"
OUTPUT_FILE="${OUTPUT_FILE:-/tmp/tortoise-only-oracle.out}"
mkdir -p "$LOG_DIR"
printf '0.0\n' > "$LOG_DIR/reward.txt"

cd "$REPO_DIR" || {
    printf 'note=repository directory is unavailable\n'
    printf 'FAIL(correctness)\n'
    exit 0
}

set +e
timeout 240s env -u PYTHONPATH "$VENV_DIR/bin/python" "$TEST_DIR/oracle.py" > "$OUTPUT_FILE" 2>&1
status=$?
set -e

if [ "$status" -ne 0 ]; then
    sed -E '/^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$/d' "$OUTPUT_FILE"
    printf 'note=oracle process exited with status %s\n' "$status"
    printf 'FAIL(correctness)\n'
    exit 0
fi

cat "$OUTPUT_FILE"
if tail -n 1 "$OUTPUT_FILE" | grep -x '^PASS(efficient)$' >/dev/null; then
    printf '1.0\n' > "$LOG_DIR/reward.txt"
fi
