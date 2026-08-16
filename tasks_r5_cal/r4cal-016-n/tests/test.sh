#!/usr/bin/env bash
set -u

readonly REWARD_FILE="${LOGS_DIR:-/logs}/verifier/reward.txt"
readonly OUTPUT_FILE="$(mktemp)"
readonly TESTS_ROOT="${TESTS_DIR:-/tests}"
trap 'rm -f "${OUTPUT_FILE}"' EXIT

mkdir -p "$(dirname "${REWARD_FILE}")"
printf '0.0\n' > "${REWARD_FILE}"

status=0
timeout 120s tsx "${TESTS_ROOT}/oracle.mts" > "${OUTPUT_FILE}" 2>&1 || status=$?

verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "${OUTPUT_FILE}" || true)
pass_count=$(grep -Ec '^PASS\(efficient\)$' "${OUTPUT_FILE}" || true)
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "${OUTPUT_FILE}" || true

if [[ ${status} -ne 0 ]]; then
  printf 'note: oracle process failed or timed out with status %s\n' "${status}"
  printf 'FAIL(correctness)\n'
elif [[ ${verdict_count} -ne 1 ]]; then
  printf 'note: oracle emitted %s canonical verdict lines\n' "${verdict_count}"
  printf 'FAIL(correctness)\n'
elif [[ ${pass_count} -eq 1 ]]; then
  printf '1.0\n' > "${REWARD_FILE}"
  printf 'PASS(efficient)\n'
else
  grep -E '^(FAIL\(regressed\)|FAIL\(correctness\))$' "${OUTPUT_FILE}"
fi
