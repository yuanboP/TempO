#!/usr/bin/env bash
set -u

reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
app_dir="${APP_DIR:-/app}"
tests_dir="${TESTS_DIR:-/tests}"
mkdir -p "$(dirname "${reward_file}")"
printf '0.0\n' >"${reward_file}"

output_file="$(mktemp)"
cleanup() {
  rm -f "${output_file}"
}
trap cleanup EXIT

cd "${app_dir}" || {
  printf '%s\n' 'note: repository directory is unavailable'
  printf '%s\n' 'FAIL(correctness)'
  exit 0
}

export MIX_ENV=test
export HEX_OFFLINE=1

timeout 150s mix run "${tests_dir}/oracle.exs" >"${output_file}" 2>&1
status=$?

verdict_pattern='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_count="$(grep -Ec "${verdict_pattern}" "${output_file}" || true)"
verdict="$(grep -E "${verdict_pattern}" "${output_file}" | tail -n 1 || true)"

grep -Ev "${verdict_pattern}" "${output_file}" || true

if [[ ${status} -eq 124 ]]; then
  printf '%s\n' 'note: verifier timed out'
  verdict='FAIL(correctness)'
elif [[ ${status} -ne 0 ]]; then
  printf 'note: verifier command exited with status %s\n' "${status}"
  verdict='FAIL(correctness)'
elif [[ ${verdict_count} -ne 1 ]]; then
  printf 'note: verifier emitted %s canonical verdicts\n' "${verdict_count}"
  verdict='FAIL(correctness)'
fi

printf '%s\n' "${verdict}"

if [[ "${verdict}" == 'PASS(efficient)' ]]; then
  printf '1.0\n' >"${reward_file}"
fi
