#!/usr/bin/env bash
mkdir -p /logs/verifier
set -u

TEST_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
printf '0.0\n' > "/logs/verifier/reward.txt"

find_repo() {
  local candidate
  for candidate in "${FARADAY_ROOT:-}" /workspace/faraday /app/faraday /root/faraday "$PWD" "$PWD/faraday"; do
    if [[ -n "$candidate" && -f "$candidate/lib/faraday/connection.rb" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

repo="$(find_repo || true)"
output_file="$(mktemp)"
trap 'rm -f "$output_file"' EXIT

if [[ -z "$repo" ]]; then
  printf '%s\n' 'note=Faraday repository not found'
  printf '%s\n' 'FAIL(correctness)'
  exit 0
fi

(
  cd "$repo" || exit 1
  timeout 30s bundle exec ruby "$TEST_DIR/oracle.rb"
) >"$output_file" 2>&1
status=$?
cat "$output_file"

last_verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" | tail -n 1)"
if [[ $status -ne 0 && -z "$last_verdict" ]]; then
  printf 'note=oracle wrapper exited with status %s\n' "$status"
  printf '%s\n' 'FAIL(correctness)'
elif [[ "$last_verdict" == 'PASS(efficient)' ]] && tail -n 1 "$output_file" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "/logs/verifier/reward.txt"
fi
