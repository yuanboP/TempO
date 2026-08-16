#!/usr/bin/env bash
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${REPO_DIR:-/workspace/fastapi}"
REWARD_FILE="${REWARD_FILE:-/root/reward.txt}"
PYTHON_BIN="${REPO_DIR}/.venv/bin/python"
RAW_OUTPUT="$(mktemp)"
NORMALIZED_OUTPUT="$(mktemp)"
trap 'rm -f "${RAW_OUTPUT}" "${NORMALIZED_OUTPUT}"' EXIT

mkdir -p "$(dirname "${REWARD_FILE}")"
printf '0.0\n' > "${REWARD_FILE}"

status=0
timeout 150 "${PYTHON_BIN}" "${SCRIPT_DIR}/oracle.py" > "${RAW_OUTPUT}" 2>&1 || status=$?
verdict_count="$(grep -xEc 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' "${RAW_OUTPUT}" || true)"
source_verdict="$(grep -xE 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' "${RAW_OUTPUT}" | tail -n 1 || true)"
grep -xEv 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' "${RAW_OUTPUT}" > "${NORMALIZED_OUTPUT}" || true

if [[ ${status} -eq 124 ]]; then
    printf 'note=verifier wrapper timeout after 150 seconds\n' >> "${NORMALIZED_OUTPUT}"
    final_verdict='FAIL(correctness)'
elif [[ ${status} -ne 0 ]]; then
    printf 'note=oracle process exited with status %s\n' "${status}" >> "${NORMALIZED_OUTPUT}"
    final_verdict='FAIL(correctness)'
elif [[ "${verdict_count}" != "1" ]]; then
    printf 'note=oracle emitted %s canonical verdict lines\n' "${verdict_count}" >> "${NORMALIZED_OUTPUT}"
    final_verdict='FAIL(correctness)'
else
    final_verdict="${source_verdict}"
fi

printf '%s\n' "${final_verdict}" >> "${NORMALIZED_OUTPUT}"
cat "${NORMALIZED_OUTPUT}"

if tail -n 1 "${NORMALIZED_OUTPUT}" | grep -x '^PASS(efficient)$' > /dev/null; then
    printf '1.0\n' > "${REWARD_FILE}"
fi
