#!/usr/bin/env bash
set -uo pipefail

RESULT=/tmp/harbor_oracle_result
RUN_LOG=/tmp/harbor_oracle_run.log
REWARD=${REWARD_PATH:-/logs/verifier/reward.txt}
TEST_DIR=$(cd "$(dirname "$0")" && pwd)

mkdir -p "$(dirname "$REWARD")"
printf '0.0\n' > "$REWARD"
rm -f "$RESULT" "$RUN_LOG"

verdict='FAIL(correctness)'
note='verifier did not produce a result'

if ! pg_isready -q; then
  service postgresql start > /tmp/postgresql-start.log 2>&1 || true
fi

if timeout 540s env MIX_ENV=test mix test "$TEST_DIR/oracle.exs" > "$RUN_LOG" 2>&1; then
  if [[ -f "$RESULT" ]]; then
    first_line=$(sed -n '1p' "$RESULT")
    second_line=$(sed -n '2p' "$RESULT")
    case "$first_line" in
      'PASS(efficient)'|'FAIL(regressed)'|'FAIL(correctness)')
        verdict="$first_line"
        note="${second_line:-verifier completed}"
        ;;
      *)
        note='verifier emitted an invalid verdict'
        ;;
    esac
  fi
else
  status=$?
  if [[ $status -eq 124 ]]; then
    note='verifier timeout'
  else
    note="verifier process failed with status $status"
  fi
fi

if [[ "$verdict" == 'PASS(efficient)' ]]; then
  printf '1.0\n' > "$REWARD"
fi

printf 'NOTE %s\n' "$note"
printf '%s\n' "$verdict"
