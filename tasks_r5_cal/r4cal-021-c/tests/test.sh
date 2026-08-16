#!/bin/sh

reward=/logs/verifier/reward.txt
mkdir -p /logs/verifier
printf '0.0\n' > "$reward"

binary=/tmp/containing-range-oracle
stdout_file=/tmp/containing-range.stdout
stderr_file=/tmp/containing-range.stderr
rm -f "$binary" "$stdout_file" "$stderr_file"

if ! cc -std=c11 -D_DEFAULT_SOURCE -O2 -Wall -Wextra -Werror \
  -I/workspace/tree-sitter/lib/include \
  -I/workspace/tree-sitter/lib/src \
  /tests/oracle.c \
  /workspace/tree-sitter/lib/src/lib.c \
  /opt/tree-sitter-json/src/parser.c \
  -o "$binary" 2>"$stderr_file"; then
  printf 'note: oracle build failed\n' >&2
  cat "$stderr_file" >&2
  printf 'FAIL(correctness)\n'
  exit 0
fi

timeout 120s "$binary" >"$stdout_file" 2>"$stderr_file"
status=$?
if [ "$status" -ne 0 ]; then
  cat "$stderr_file" >&2
  printf 'note: oracle execution failed or timed out (status %s)\n' "$status" >&2
  printf 'FAIL(correctness)\n'
  exit 0
fi

cat "$stderr_file" >&2

if [ "$(wc -l < "$stdout_file" | tr -d ' ')" -ne 1 ] || \
   ! grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$stdout_file"; then
  printf 'note: oracle emitted a non-canonical verdict\n' >&2
  printf 'FAIL(correctness)\n'
  exit 0
fi

cat "$stdout_file"
if grep -qx 'PASS(efficient)' "$stdout_file"; then
  printf '1.0\n' > "$reward"
fi
