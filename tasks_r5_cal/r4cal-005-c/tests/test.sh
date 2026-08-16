#!/usr/bin/env bash
set -u

reward_file=${REWARD_FILE:-/logs/verifier/reward.txt}
tests_dir=${TESTS_DIR:-/tests}
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

repo=${REPO_DIR:-/workspace/external-dns}
result_file=$(mktemp)
cleanup() { rm -f "$result_file"; }
trap cleanup EXIT

if ! timeout 120s bash -c 'cd "$1" && go run "$2/oracle.go"' _ "$repo" "$tests_dir" >"$result_file" 2>&1; then
  while IFS= read -r line; do printf 'note: %s\n' "$line"; done < "$result_file"
  printf '%s\n' 'note: oracle build, execution, or timeout failure'
  printf '%s\n' 'FAIL(correctness)'
  exit 0
fi

while IFS= read -r line; do
  case "$line" in
    note:\ *) printf '%s\n' "$line" ;;
  esac
done < "$result_file"

result=$(sed -n 's/^RESULT=//p' "$result_file")
case "$result" in
  efficient)
    verdict='PASS(efficient)'
    ;;
  regressed)
    verdict='FAIL(regressed)'
    ;;
  correctness)
    verdict='FAIL(correctness)'
    ;;
  *)
    printf '%s\n' 'note: oracle returned an invalid or ambiguous result'
    verdict='FAIL(correctness)'
    ;;
esac

printf '%s\n' "$verdict"
if [ "$verdict" = 'PASS(efficient)' ] && [ "$(printf '%s\n' "$verdict" | grep -c '^PASS(efficient)$')" -eq 1 ]; then
  printf '1.0\n' > "$reward_file"
fi
