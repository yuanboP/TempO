#!/usr/bin/env bash
# Evidence-mode wrapper for the Lodash By-method operation-count oracle.
# Prints exactly one of: PASS(efficient), FAIL(regressed), FAIL(correctness).
set -uo pipefail

R=/logs/verifier/reward.txt
mkdir -p /logs/verifier 2>/dev/null || true
{ printf '0.0\n' > "$R"; } 2>/dev/null || true

fallback() {
  { printf '0.0\n' > "$R"; } 2>/dev/null || true
  printf '{"functional":false,"metrics":{},"verdict":"FAIL(correctness)","error":"%s"}\n' "$1"
  printf 'reward=0.0\n' >&2
  exit 1
}

work="$(mktemp -d)" || fallback "oracle could not create its temporary directory"
trap 'rm -rf "$work"' EXIT
tmp="$work/oracle.js"
out="$work/stdout"
err="$work/stderr"

if ! base64 -d <<'ORACLE_DATA' | gzip -dc > "$tmp"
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
ORACLE_DATA
then
  fallback "oracle payload could not be decoded"
fi

timeout 120 node "$tmp" >"$out" 2>"$err"
code=$?

if { [ "$code" -eq 0 ] || [ "$code" -eq 1 ]; } && node - "$out" "$code" <<'VALIDATE'
'use strict';
var fs = require('fs');
var file = process.argv[2];
var code = Number(process.argv[3]);
var text = fs.readFileSync(file, 'utf8').trim();
var lines = text ? text.split(/\r?\n/) : [];
if (lines.length !== 1) process.exit(1);
var report;
try { report = JSON.parse(lines[0]); } catch (error) { process.exit(1); }
var verdicts = ['PASS(efficient)', 'FAIL(regressed)', 'FAIL(correctness)'];
if (!report || verdicts.indexOf(report.verdict) < 0) process.exit(1);
if (typeof report.functional !== 'boolean' || !report.metrics || typeof report.metrics !== 'object') process.exit(1);
if ((report.verdict === 'PASS(efficient)') !== (code === 0)) process.exit(1);
if (report.verdict !== 'FAIL(correctness)') {
  if (report.functional !== true || report.performance_complete !== true) process.exit(1);
  if (!report.metrics.calibration) process.exit(1);
  ['differenceBy', 'intersectionBy'].forEach(function(method) {
    var metric = report.metrics[method];
    if (!metric || typeof metric.observed_calls !== 'number' || typeof metric.max_efficient_calls !== 'number') process.exit(1);
  });
}
var matches = lines[0].match(/PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)/g) || [];
if (matches.length !== 1) process.exit(1);
VALIDATE
then
  if [ "$code" -eq 0 ]; then
    { printf '1.0\n' > "$R"; } 2>/dev/null || true
  fi
  cat "$out"
  printf 'reward=%s\n' "$(cat "$R" 2>/dev/null || printf '0.0')" >&2
  exit "$code"
fi

if [ "$code" -eq 124 ]; then
  fallback "oracle exceeded the 120s safety timeout"
fi
fallback "oracle crashed or emitted malformed output"
