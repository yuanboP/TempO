#!/usr/bin/env bash
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${REPO_DIR:-/workspace/repo}"
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
OUTPUT_FILE="$(mktemp)"
BACKUP_PACKAGE="$(mktemp)"
ORACLE_DIR="$REPO_DIR/BenchmarkOracle"

mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"

cleanup() {
  if [[ -f "$BACKUP_PACKAGE" ]]; then
    cp "$BACKUP_PACKAGE" "$REPO_DIR/Package.swift" 2>/dev/null || true
  fi
  rm -rf "$ORACLE_DIR" "$OUTPUT_FILE" "$BACKUP_PACKAGE"
}
trap cleanup EXIT

fail_correctness() {
  local note="$1"
  printf 'note: %s\n' "$note"
  printf 'FAIL(correctness)\n'
  exit 0
}

[[ -d "$REPO_DIR/Sources/Apollo" ]] || fail_correctness "repository is missing"
[[ -f "$SCRIPT_DIR/oracle.swift" ]] || fail_correctness "oracle source is missing"

cp "$REPO_DIR/Package.swift" "$BACKUP_PACKAGE" || fail_correctness "cannot back up Package.swift"
mkdir -p "$ORACLE_DIR" || fail_correctness "cannot create oracle target"
cp "$SCRIPT_DIR/oracle.swift" "$ORACLE_DIR/main.swift" || fail_correctness "cannot install oracle source"

cat > "$REPO_DIR/Package.swift" <<'PACKAGE'
// swift-tools-version:5.9
import PackageDescription

let package = Package(
  name: "Apollo",
  products: [
    .library(name: "Apollo", targets: ["Apollo"]),
    .library(name: "ApolloAPI", targets: ["ApolloAPI"]),
    .executable(name: "BenchmarkOracle", targets: ["BenchmarkOracle"]),
  ],
  targets: [
    .target(
      name: "Apollo",
      dependencies: ["ApolloAPI"],
      resources: [.copy("Resources/PrivacyInfo.xcprivacy")]
    ),
    .target(
      name: "ApolloAPI",
      dependencies: [],
      resources: [.copy("Resources/PrivacyInfo.xcprivacy")]
    ),
    .executableTarget(
      name: "BenchmarkOracle",
      dependencies: ["Apollo"],
      path: "BenchmarkOracle"
    ),
  ]
)
PACKAGE

if ! timeout 600 swift run --package-path "$REPO_DIR" -j 2 BenchmarkOracle >"$OUTPUT_FILE" 2>&1; then
  sed 's/^/note: build_or_run_output: /' "$OUTPUT_FILE" | tail -40
  fail_correctness "oracle build, execution, or timeout failure"
fi

verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT_FILE" || true)"
if [[ "$verdict_count" != "1" ]]; then
  sed 's/^/note: malformed_oracle_output: /' "$OUTPUT_FILE" | tail -40
  fail_correctness "oracle emitted an invalid verdict count"
fi

verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT_FILE")"
grep '^note:' "$OUTPUT_FILE" || true
printf '%s\n' "$verdict"

if [[ "$verdict" == "PASS(efficient)" ]]; then
  printf '1.0\n' > "$REWARD_FILE"
fi
