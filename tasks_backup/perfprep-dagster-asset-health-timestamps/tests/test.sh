#!/usr/bin/env bash
set -uo pipefail
unset PYTHONPATH PYTHONHOME

TEST_DIR="$(cd "$(dirname "$0")" && pwd)"
if [[ -d /tests && -w /tests ]]; then
  REWARD_FILE="/tests/reward.txt"
else
  REWARD_FILE="$TEST_DIR/reward.txt"
fi
printf '0.0\n' > "$REWARD_FILE"
LOG_FILE="$TEST_DIR/oracle-output.log"
REPO_DIR="${REPO_DIR:-/workspace/dagster}"
if [[ ! -d "$REPO_DIR/python_modules/dagster-graphql" ]]; then
  echo "note=repository not found at $REPO_DIR"
  echo "FAIL(correctness)" | tee "$LOG_FILE"
  exit 0
fi
PYTHON="$REPO_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  PYTHON=python
fi

set +e
(
  cd "$REPO_DIR"
  timeout 150 "$PYTHON" "$TEST_DIR/oracle.py"
) 2>&1 | tee "$LOG_FILE"
ORACLE_STATUS=${PIPESTATUS[0]}
set -e

if [[ $ORACLE_STATUS -ne 0 ]]; then
  if ! grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$LOG_FILE"; then
    echo "note=oracle exited with status $ORACLE_STATUS" | tee -a "$LOG_FILE"
    echo "FAIL(correctness)" | tee -a "$LOG_FILE"
  fi
fi

VERDICT_COUNT="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$LOG_FILE" || true)"
if [[ "$VERDICT_COUNT" == "1" ]] && tail -n 1 "$LOG_FILE" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$REWARD_FILE"
fi
exit 0
