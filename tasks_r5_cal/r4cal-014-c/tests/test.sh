#!/bin/sh
set -u

reward=/logs/verifier/reward.txt
output=
emitted=0

cleanup() {
    status=$?
    [ -z "$output" ] || rm -f "$output"
    if [ "$emitted" -eq 0 ]; then
        printf '%s\n' "note: verifier wrapper failed with status $status"
        printf '%s\n' 'FAIL(correctness)'
    fi
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

printf '0.0\n' > "$reward"
output=$(mktemp)

sanitize() {
    sed -E '/^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$/d' "$1"
}

if ! timeout 600s go run /tests/oracle.go >"$output" 2>&1; then
    sanitize "$output"
    printf '%s\n' 'note: verifier execution failed or timed out'
    emitted=1
    printf '%s\n' 'FAIL(correctness)'
    exit 0
fi

count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output" || true)
last=$(tail -n 1 "$output")
if [ "$count" -ne 1 ] || ! printf '%s\n' "$last" | grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
    sanitize "$output"
    printf '%s\n' 'note: verifier emitted a malformed verdict'
    emitted=1
    printf '%s\n' 'FAIL(correctness)'
    exit 0
fi

emitted=1
cat "$output"
if grep -qx 'PASS(efficient)' "$output"; then
    printf '1.0\n' > "$reward"
fi
