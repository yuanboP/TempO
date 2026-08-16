#!/usr/bin/env bash
set -o pipefail

repo="${COMPOSE_REPO:-/workspace/compose}"
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
oracle_test="$repo/pkg/compose/pre_start_oracle_test.go"
oracle_tmp=""
calibration_log=""
functional_log=""
perf_log=""
verdict=""
metric=""
exit_status=1

cleanup() {
  [[ -n "$oracle_tmp" ]] && rm -f "$oracle_tmp" 2>/dev/null
  rm -f "$oracle_test" 2>/dev/null
  [[ -n "$calibration_log" ]] && rm -f "$calibration_log" 2>/dev/null
  [[ -n "$functional_log" ]] && rm -f "$functional_log" 2>/dev/null
  [[ -n "$perf_log" ]] && rm -f "$perf_log" 2>/dev/null
}
trap cleanup EXIT

verifier_error() {
  verdict="FAIL(verifier-error): $1"
  return 1
}

prepare_reward_file() {
  if ! mkdir -p "$(dirname "$reward_file")" 2>/dev/null; then
    reward_file=/tmp/perfprep-reward.txt
  fi
}

write_reward() {
  local value="$1"
  if printf '%s\n' "$value" > "$reward_file" 2>/dev/null; then
    return 0
  fi
  reward_file=/tmp/perfprep-reward.txt
  printf '%s\n' "$value" > "$reward_file" 2>/dev/null
}

run_oracle() {
  local status error
  if [[ ! -f "$repo/go.mod" ]]; then
    verifier_error "Compose repository not found at $repo"
    return
  fi
  if ! command -v base64 >/dev/null 2>&1 || ! command -v gzip >/dev/null 2>&1 || ! command -v gofmt >/dev/null 2>&1 || ! command -v go >/dev/null 2>&1 || ! command -v timeout >/dev/null 2>&1; then
    verifier_error "required verifier tool is unavailable"
    return
  fi

  oracle_tmp="$(mktemp "$repo/pkg/compose/.pre_start_oracle_test.go.XXXXXX" 2>&1)" || {
    error="$oracle_tmp"
    oracle_tmp=""
    verifier_error "could not create oracle injection file: $error"
    return
  }
  if ! printf '%s' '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' | base64 -d | gzip -d > "$oracle_tmp"; then
    verifier_error "could not decode oracle test payload"
    return
  fi
  if ! gofmt -w "$oracle_tmp"; then
    verifier_error "could not format oracle test payload"
    return
  fi
  if ! mv -f "$oracle_tmp" "$oracle_test"; then
    verifier_error "could not inject oracle test"
    return
  fi
  oracle_tmp=""

  calibration_log="$(mktemp)" || {
    verifier_error "could not create calibration log"
    return
  }
  (
    cd "$repo" || exit 125
    timeout 300s go test ./pkg/compose -run '^TestOraclePreStartInstrumentationCalibration$' -count=1 -v
  ) > "$calibration_log" 2>&1
  status=$?
  if [[ $status -ne 0 ]] || ! grep -q 'ORACLE_CALIBRATION network_connect=2' "$calibration_log"; then
    if grep -q 'ORACLE_VERIFIER_ERROR' "$calibration_log"; then
      verifier_error "NetworkConnect instrumentation calibration recorded zero calls"
    elif [[ $status -eq 124 ]]; then
      verifier_error "instrumentation calibration timed out"
    else
      verifier_error "instrumentation calibration failed"
    fi
    return
  fi

  functional_log="$(mktemp)" || {
    verifier_error "could not create functional test log"
    return
  }
  (
    cd "$repo" || exit 125
    ORACLE_FUNCTIONAL_ONLY=1 timeout 600s go test ./pkg/compose -run '^(TestOraclePreStartFunctionalAndPerformance|TestOraclePreStartStopsOnFailure|TestOraclePreStartOlderAPICompatibility)$' -count=1 -v
  ) > "$functional_log" 2>&1
  status=$?
  if [[ $status -eq 124 ]]; then
    verdict="FAIL(correctness): functional pre_start checks timed out"
    return
  fi
  if [[ $status -ne 0 ]]; then
    verdict="FAIL(correctness): functional pre_start checks failed"
    return
  fi

  perf_log="$(mktemp)" || {
    verifier_error "could not create performance test log"
    return
  }
  (
    cd "$repo" || exit 125
    timeout 600s go test ./pkg/compose -run '^TestOraclePreStartFunctionalAndPerformance$' -count=1 -v
  ) > "$perf_log" 2>&1
  status=$?
  metric="$(grep -o 'ORACLE_METRIC container_create=[0-9]* network_connect=[0-9]* networking_mutations=[0-9]*' "$perf_log" | tail -n 1 | sed 's/^ORACLE_METRIC /METRIC /')"
  if [[ $status -eq 0 ]] && grep -q 'ORACLE_EFFICIENT' "$perf_log"; then
    verdict="PASS(efficient): networking request count is within the required bound"
    exit_status=0
    return
  fi
  if grep -q 'ORACLE_REGRESSED' "$perf_log"; then
    verdict="FAIL(regressed): networking request count exceeded the efficient bound"
    return
  fi
  if [[ $status -eq 124 ]]; then
    verdict="FAIL(correctness): measured workload timed out"
    return
  fi
  verdict="FAIL(correctness): measured workload failed"
}

prepare_reward_file
run_oracle
if [[ -z "$verdict" ]]; then
  verdict="FAIL(verifier-error): oracle exited without a verdict"
  exit_status=1
fi
reward=0
[[ $exit_status -eq 0 ]] && reward=1
if ! write_reward "$reward"; then
  verdict="FAIL(verifier-error): could not write verifier reward"
  exit_status=1
fi
[[ -n "$metric" ]] && printf '%s\n' "$metric"
printf '%s\n' "$verdict"
exit "$exit_status"
