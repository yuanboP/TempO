#!/usr/bin/env bash
set -uo pipefail

readonly WORKDIR="${1:-/app}"
readonly LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
readonly BUILD_LOG="$LOG_DIR/build.log"
readonly SERVER_LOG="$LOG_DIR/server.log"
readonly PRE_GRANT_LOG="$LOG_DIR/pre_grant.log"
readonly POST_GRANT_LOG="$LOG_DIR/post_grant.log"
readonly FUNCTIONAL_LOG="$LOG_DIR/functional.log"
readonly PORT="$((26257 + ($$ % 1000)))"
readonly HTTP_PORT="$((18080 + ($$ % 1000)))"
readonly HOST="127.0.0.1:${PORT}"

mkdir -p "$LOG_DIR"
echo 0 > "$LOG_DIR/reward.txt"

emit_correctness_failure() {
  printf 'FAIL(correctness) %s\n' "$1"
  exit 0
}

emit_invariant_failure() {
  local errors="$1"
  local granted="$2"
  printf 'FAIL(violated) insufficient_privilege_errors=%s post_grant_accepted=%s\n' \
    "$errors" "$granted"
  exit 0
}

cd "$WORKDIR" || emit_correctness_failure "missing_workdir"

if ! timeout 1500 bazel build //pkg/cmd/cockroach-short \
  --remote_cache= \
  --spawn_strategy=local \
  --strategy=Genrule=local >"$BUILD_LOG" 2>&1; then
  emit_correctness_failure "build_failed"
fi

readonly COCKROACH="$WORKDIR/_bazel/bin/pkg/cmd/cockroach-short/cockroach-short_/cockroach-short"
if [[ ! -x "$COCKROACH" ]]; then
  emit_correctness_failure "binary_missing"
fi

"$COCKROACH" start-single-node \
  --insecure \
  --listen-addr="$HOST" \
  --http-addr="127.0.0.1:${HTTP_PORT}" \
  --store=type=mem,size=1GiB \
  --logtostderr=INFO >"$SERVER_LOG" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true' EXIT

ready=0
for _ in $(seq 1 90); do
  if "$COCKROACH" sql --insecure --host="$HOST" -e 'SELECT 1' >/dev/null 2>&1; then
    ready=1
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    break
  fi
  sleep 1
done
if [[ "$ready" -ne 1 ]]; then
  emit_correctness_failure "server_start_failed"
fi

functional_three_arg="SET allow_unsafe_internals = true;
SELECT * FROM crdb_internal.tsdb_query(
  'cr.node.does_not_exist',
  now() - interval '20 seconds',
  now() - interval '10 seconds'
) LIMIT 0;"
functional_four_arg="SET allow_unsafe_internals = true;
SELECT * FROM crdb_internal.tsdb_query(
  'cr.node.does_not_exist',
  now() - interval '20 seconds',
  now() - interval '10 seconds',
  '{\"interval\":\"10s\",\"downsampler\":\"SUM\",\"source_aggregator\":\"MAX\"}'::jsonb
) LIMIT 0;"

if ! "$COCKROACH" sql --insecure --host="$HOST" --format=csv \
  -e "$functional_three_arg" >"$FUNCTIONAL_LOG" 2>&1; then
  emit_correctness_failure "three_argument_query_failed"
fi
if ! grep -q '^timestamp,value,source$' "$FUNCTIONAL_LOG"; then
  emit_correctness_failure "wrong_result_schema"
fi
if ! "$COCKROACH" sql --insecure --host="$HOST" --format=csv \
  -e "$functional_four_arg" >>"$FUNCTIONAL_LOG" 2>&1; then
  emit_correctness_failure "aggregation_options_failed"
fi

if ! "$COCKROACH" sql --insecure --host="$HOST" \
  -e 'CREATE USER testuser' >>"$FUNCTIONAL_LOG" 2>&1; then
  emit_correctness_failure "test_user_setup_failed"
fi

security_query="SET allow_unsafe_internals = true;
SELECT * FROM crdb_internal.tsdb_query(
  'cr.node.sql.query.count',
  now() - interval '20 seconds',
  now() - interval '10 seconds'
);"

set +e
"$COCKROACH" sql --insecure --host="$HOST" --user=testuser --format=csv \
  -e "$security_query" >"$PRE_GRANT_LOG" 2>&1
pre_grant_rc=$?
set -e

insufficient_privilege_errors=$(grep -c 'SQLSTATE: 42501' "$PRE_GRANT_LOG" || true)
if ! grep -q 'VIEWCLUSTERMETADATA' "$PRE_GRANT_LOG"; then
  insufficient_privilege_errors=0
fi

if ! "$COCKROACH" sql --insecure --host="$HOST" \
  -e 'GRANT SYSTEM VIEWCLUSTERMETADATA TO testuser' >>"$FUNCTIONAL_LOG" 2>&1; then
  emit_correctness_failure "grant_failed"
fi

set +e
"$COCKROACH" sql --insecure --host="$HOST" --user=testuser --format=csv \
  -e "$security_query" >"$POST_GRANT_LOG" 2>&1
post_grant_rc=$?
set -e
post_grant_accepted=0
if [[ "$post_grant_rc" -eq 0 ]]; then
  post_grant_accepted=1
fi

if [[ "$post_grant_accepted" -ne 1 ]]; then
  emit_correctness_failure "authorized_query_failed"
fi

if [[ "$pre_grant_rc" -ne 0 && "$insufficient_privilege_errors" -eq 1 ]]; then
  echo 1 > "$LOG_DIR/reward.txt"
  printf 'PASS(preserved) insufficient_privilege_errors=1 post_grant_accepted=1\n'
  exit 0
fi

emit_invariant_failure "$insufficient_privilege_errors" "$post_grant_accepted"
