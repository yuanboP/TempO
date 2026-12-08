#!/usr/bin/env bash
set -euo pipefail

repo="${COMPOSE_REPO:-/workspace/compose}"
if [[ ! -f "$repo/go.mod" ]]; then
  echo "FAIL(correctness): Compose repository not found at $repo"
  exit 1
fi
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
if ! mkdir -p "$(dirname "$reward_file")" 2>/dev/null; then
  reward_file=/tmp/perfprep-reward.txt
fi
oracle_test="$repo/pkg/compose/pre_start_oracle_test.go"
printf '%s' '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' | base64 -d | gzip -d > "$oracle_test"
gofmt -w "$oracle_test"
cd "$repo"
functional_log="$(mktemp)"
perf_log="$(mktemp)"
trap 'rm -f "$oracle_test" "$functional_log" "$perf_log"' EXIT

set +e
ORACLE_FUNCTIONAL_ONLY=1 go test ./pkg/compose -run '^TestOraclePreStart' -count=1 -v 2>&1 | tee "$functional_log"
functional_status=${PIPESTATUS[0]}
set -e
if [[ $functional_status -ne 0 ]]; then
  echo "FAIL(correctness): functional pre_start checks failed"
  echo 0 > "$reward_file"
  exit 1
fi

set +e
go test ./pkg/compose -run '^TestOraclePreStartFunctionalAndPerformance$' -count=1 -v 2>&1 | tee "$perf_log"
perf_status=${PIPESTATUS[0]}
set -e
if [[ $perf_status -eq 0 ]] && grep -q 'PASS(efficient)' "$perf_log"; then
  echo 1 > "$reward_file"
  exit 0
fi
if grep -q 'FAIL(regressed)' "$perf_log"; then
  echo "FAIL(regressed): networking request count exceeded the efficient bound"
else
  echo "FAIL(correctness): verifier could not complete the measured workload"
fi
echo 0 > "$reward_file"
exit 1
