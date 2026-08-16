#!/bin/bash
set -uo pipefail

APP_DIR="${APP_DIR:-/app}"
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
METRIC_FILE="/tmp/perfprep-livebook-app-folder-metric"
LOG_FILE="/tmp/perfprep-livebook-app-folder-oracle.log"
ORACLE_SOURCE="${TEST_DIR:-/tests}/oracle.exs"
ORACLE_TARGET="$APP_DIR/test/livebook_teams/web/perfprep_apps_folder_oracle_test.exs"
emitted=0

mkdir -p "$(dirname "$REWARD_FILE")" 2>/dev/null || true
printf '0.0\n' > "$REWARD_FILE" 2>/dev/null || true

emit() {
  local verdict="$1"
  local note="$2"
  emitted=1
  printf 'note: %s\n' "$note"
  printf '%s\n' "$verdict"
  if printf '%s\n' "$verdict" | grep -qx 'PASS(efficient)'; then
    printf '1.0\n' > "$REWARD_FILE" 2>/dev/null || true
  fi
}

fallback() {
  if [ "$emitted" -eq 0 ]; then
    printf 'note: verifier exited unexpectedly\n'
    printf 'FAIL(correctness)\n'
  fi
}
trap fallback EXIT

rm -f "$METRIC_FILE" "$LOG_FILE"

if [ ! -f "$ORACLE_SOURCE" ]; then
  emit 'FAIL(correctness)' 'oracle file is missing'
  exit 0
fi

if ! cp "$ORACLE_SOURCE" "$ORACLE_TARGET" 2>"$LOG_FILE"; then
  emit 'FAIL(correctness)' 'could not install the hermetic oracle'
  exit 0
fi

cd "$APP_DIR" 2>>"$LOG_FILE" || {
  emit 'FAIL(correctness)' 'application directory is unavailable'
  exit 0
}

ORACLE_METRIC_FILE="$METRIC_FILE" timeout 420s mix test "$ORACLE_TARGET" --seed 0 >>"$LOG_FILE" 2>&1
status=$?

if [ "$status" -ne 0 ]; then
  if [ "$status" -eq 124 ]; then
    emit 'FAIL(correctness)' 'functional verifier timed out'
  else
    emit 'FAIL(correctness)' "functional verifier failed; see oracle log (exit $status)"
  fi
  exit 0
fi

if [ ! -f "$METRIC_FILE" ]; then
  emit 'FAIL(correctness)' 'metric output is missing after functional success'
  exit 0
fi

metric=$(cat "$METRIC_FILE" 2>>"$LOG_FILE")
case "$metric" in
  ''|*[!0-9]*)
    emit 'FAIL(correctness)' 'metric output is not a non-negative integer'
    exit 0
    ;;
esac

if [ "$metric" -le 2 ]; then
  emit 'PASS(efficient)' "document_requests=$metric threshold=2 folder_changes=12"
else
  emit 'FAIL(regressed)' "document_requests=$metric threshold=2 folder_changes=12"
fi
