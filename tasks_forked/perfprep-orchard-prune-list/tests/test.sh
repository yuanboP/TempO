#!/bin/sh
set -u

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt

# The oracle lives outside the workspace but must see it as its own directory.
# Running a script by absolute path puts that script's directory on sys.path, not
# the workspace, so PYTHONPATH is what makes `import <package>` resolve here.
cd /app || exit 0
PYTHONPATH=/app
export PYTHONPATH

output_file=$(mktemp)
trap 'rm -f "$output_file"' EXIT

if timeout 120s python /tests/oracle.py >"$output_file" 2>&1; then
    verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)
    if [ "$verdict_count" -eq 1 ]; then
        cat "$output_file"
        if grep -qx 'PASS(efficient)' "$output_file"; then
            printf '1.0\n' > /logs/verifier/reward.txt
        fi
    else
        cat "$output_file"
        printf 'NOTE verifier emitted %s canonical verdict lines\n' "$verdict_count"
        printf 'FAIL(correctness)\n'
    fi
else
    status=$?
    cat "$output_file"
    printf 'NOTE oracle failed or timed out with status %s\n' "$status"
    printf 'FAIL(correctness)\n'
fi
exit 0
