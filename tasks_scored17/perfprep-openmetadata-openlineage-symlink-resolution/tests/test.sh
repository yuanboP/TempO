#!/usr/bin/env bash
set -u
TASK_ROOT=$(cd "$(dirname "$0")/.." && pwd)
REPO=/workspace/OpenMetadata
# The task directory is mounted read-only under the docker environment, so a
# reward written there never appears and harbor reports no reward file at all
# even though the oracle printed its verdict. /logs/verifier is the writable
# location the other tasks already use.
REWARD=/logs/verifier/reward.txt; mkdir -p /logs/verifier
OUTPUT=$(mktemp)
printf '0.0\n' > "$REWARD"
if timeout 210s env PYTHONPATH="$REPO/ingestion/src" "$REPO/.venv/bin/python" "$TASK_ROOT/tests/oracle.py" >"$OUTPUT" 2>&1; then
  cat "$OUTPUT"
  if grep -x '^PASS(efficient)$' "$OUTPUT" >/dev/null && [ "$(tail -n 1 "$OUTPUT")" = 'PASS(efficient)' ]; then
    printf '1.0\n' > "$REWARD"
  fi
else
  status=$?
  sed -E '/^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$/d' "$OUTPUT"
  printf 'note=oracle wrapper failed or timed out with status %s\n' "$status"
  printf 'FAIL(correctness)\n'
fi
rm -f "$OUTPUT"
