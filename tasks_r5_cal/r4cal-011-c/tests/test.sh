#!/usr/bin/env bash
set +e

readonly REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
readonly PROJECT_DIR="${PROJECT_DIR:-/workspace}"
readonly ORACLE_SOURCE="${ORACLE_SOURCE:-/tests/oracle.kt}"
readonly ORACLE_DEST="$PROJECT_DIR/okhttp/src/jvmTest/kotlin/okhttp3/Sha256OracleTest.kt"
readonly VERDICT_FILE="/tmp/sha256-oracle-verdict"
readonly NOTES_FILE="/tmp/sha256-oracle-notes"
readonly BUILD_LOG="/tmp/sha256-oracle-gradle.log"
readonly CANONICAL_PATTERN='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'

mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"
finalized=0

emit_verdict() {
  local verdict="$1"
  if [[ "$verdict" == "PASS(efficient)" ]]; then
    printf '1.0\n' > "$REWARD_FILE"
  fi
  printf '%s\n' "$verdict"
  finalized=1
}

on_exit() {
  if [[ "$finalized" -eq 0 ]]; then
    printf 'note: verifier exited before producing a verdict\n'
    printf 'FAIL(correctness)\n'
  fi
}
trap on_exit EXIT

if [[ ! -d "$PROJECT_DIR" || ! -f "$ORACLE_SOURCE" ]]; then
  printf 'note: verifier inputs are missing\n'
  emit_verdict "FAIL(correctness)"
  exit 0
fi

mkdir -p "$(dirname "$ORACLE_DEST")"
cp "$ORACLE_SOURCE" "$ORACLE_DEST"
rm -f "$VERDICT_FILE" "$NOTES_FILE" "$BUILD_LOG"

cd "$PROJECT_DIR" || {
  printf 'note: unable to enter project directory\n'
  emit_verdict "FAIL(correctness)"
  exit 0
}

timeout --kill-after=10s 600s env \
  ORACLE_VERDICT_PATH="$VERDICT_FILE" \
  ORACLE_NOTES_PATH="$NOTES_FILE" \
  ./gradlew :okhttp:jvmTest \
    --tests okhttp3.Sha256OracleTest \
    --offline \
    --no-daemon \
    --console=plain \
    --max-workers=2 \
    --rerun-tasks \
    >"$BUILD_LOG" 2>&1
status=$?

if [[ -f "$NOTES_FILE" ]]; then
  sed 's/^/note: /' "$NOTES_FILE"
fi

if [[ "$status" -eq 124 || "$status" -eq 137 ]]; then
  printf 'note: verifier build or test timed out\n'
  emit_verdict "FAIL(correctness)"
  exit 0
fi

if [[ "$status" -ne 0 ]]; then
  printf 'note: Gradle exited with status %s\n' "$status"
  tail -n 80 "$BUILD_LOG" | sed 's/^/note: /'
  emit_verdict "FAIL(correctness)"
  exit 0
fi

if [[ ! -f "$VERDICT_FILE" ]]; then
  printf 'note: oracle did not create a verdict file\n'
  emit_verdict "FAIL(correctness)"
  exit 0
fi

canonical_count=$(grep -Ecx "$CANONICAL_PATTERN" "$VERDICT_FILE" 2>/dev/null)
line_count=$(wc -l < "$VERDICT_FILE" 2>/dev/null)
if [[ "$canonical_count" -ne 1 || "$line_count" -ne 1 ]]; then
  printf 'note: oracle verdict was missing, malformed, or non-unique\n'
  emit_verdict "FAIL(correctness)"
  exit 0
fi

verdict=$(cat "$VERDICT_FILE")
if [[ ! "$verdict" =~ $CANONICAL_PATTERN ]]; then
  printf 'note: oracle verdict was not canonical\n'
  emit_verdict "FAIL(correctness)"
  exit 0
fi

emit_verdict "$verdict"
exit 0
