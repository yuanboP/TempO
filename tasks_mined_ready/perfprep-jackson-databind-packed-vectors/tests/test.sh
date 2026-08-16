#!/usr/bin/env bash
set -u

readonly PROJECT_DIR=${PROJECT_DIR:-/app/jackson-databind}
readonly TESTS_DIR=${TESTS_DIR:-/tests}
readonly MAVEN_REPO=${MAVEN_REPO:-/root/.m2/repository}
readonly REWARD_FILE=${REWARD_FILE:-/logs/verifier/reward.txt}
readonly RESULT_FILE=${RESULT_FILE:-/tmp/perfprep-packed-vector-result}
readonly VERDICT_FILE=${VERDICT_FILE:-/tmp/perfprep-packed-vector-verdict}
readonly BUILD_LOG=${BUILD_LOG:-/tmp/perfprep-packed-vector-maven.log}
readonly TEST_SOURCE="$PROJECT_DIR/src/test/java/perfprep/PackedVectorOracleTest.java"

mkdir -p "$(dirname "$REWARD_FILE")" "$(dirname "$TEST_SOURCE")"
printf '0.0\n' > "$REWARD_FILE"
rm -f "$RESULT_FILE" "$VERDICT_FILE" "$BUILD_LOG"

finish() {
    local verdict="$1"
    local note="${2:-}"
    printf '%s\n' "$verdict" > "$VERDICT_FILE"
    if grep -qx 'PASS(efficient)' "$VERDICT_FILE"; then
        printf '1.0\n' > "$REWARD_FILE"
    fi
    cat "$VERDICT_FILE"
    if [[ -n "$note" ]]; then
        printf 'NOTE: %s\n' "$note"
    fi
    rm -f "$TEST_SOURCE"
    exit 0
}

if ! cp "$TESTS_DIR/oracle.java" "$TEST_SOURCE"; then
    finish 'FAIL(correctness)' 'could not install verifier source'
fi
cd "$PROJECT_DIR" || finish 'FAIL(correctness)' 'project directory is missing'

timeout 180s mvn -o -B \
    -Dcheckstyle.skip=true -Denforcer.skip=true -Djacoco.skip=true \
    test-compile > "$BUILD_LOG" 2>&1
compile_status=$?

if [[ $compile_status -eq 124 ]]; then
    finish 'FAIL(correctness)' 'verifier compilation timed out'
fi
if [[ $compile_status -ne 0 ]]; then
    finish 'FAIL(correctness)' "build or verifier compilation failed; see $BUILD_LOG"
fi

core_jar=$(find "$MAVEN_REPO/com/fasterxml/jackson/core/jackson-core" \
    -name 'jackson-core-*.jar' | sort | tail -n 1)
annotations_jar=$(find "$MAVEN_REPO/com/fasterxml/jackson/core/jackson-annotations" \
    -name 'jackson-annotations-*.jar' | sort | tail -n 1)
if [[ -z "$core_jar" || -z "$annotations_jar" ]]; then
    finish 'FAIL(correctness)' 'required offline runtime dependencies are missing'
fi

ORACLE_RESULT="$RESULT_FILE" timeout 45s java \
    -cp "target/test-classes:target/classes:$core_jar:$annotations_jar" \
    perfprep.PackedVectorOracleTest >> "$BUILD_LOG" 2>&1
run_status=$?
if [[ $run_status -eq 124 ]]; then
    finish 'FAIL(correctness)' 'verifier execution timed out'
fi
if [[ $run_status -ne 0 ]]; then
    finish 'FAIL(correctness)' "verifier execution failed; see $BUILD_LOG"
fi

if [[ ! -f "$RESULT_FILE" ]]; then
    finish 'FAIL(correctness)' 'oracle did not produce a result'
fi

status=$(sed -n 's/^status=//p' "$RESULT_FILE" | tail -n 1)
if [[ "$status" == 'correctness' ]]; then
    note=$(sed -n 's/^note=//p' "$RESULT_FILE" | tail -n 1)
    finish 'FAIL(correctness)' "${note:-functional verification failed}"
fi
if [[ "$status" != 'ok' ]]; then
    finish 'FAIL(correctness)' 'oracle result was malformed'
fi

metric=$(sed -n 's/^metric=//p' "$RESULT_FILE" | tail -n 1)
if [[ ! "$metric" =~ ^[0-9]+$ ]]; then
    finish 'FAIL(correctness)' 'oracle metric was malformed'
fi
if (( metric <= 4 )); then
    finish 'PASS(efficient)' "full-vector temporary writes=$metric, limit=4"
fi
finish 'FAIL(regressed)' "full-vector temporary writes=$metric, limit=4"
