#!/usr/bin/env bash
set -u

VERDICT='FAIL(correctness)'
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
INNER_TIMEOUT=840
TEST_DIR="$(cd "$(dirname "$0")" && pwd)"

finish() {
    printf '%s\n' "$VERDICT"
    if [ "$VERDICT" = 'PASS(efficient)' ]; then
        printf '1.0\n' > "$REWARD_FILE"
    fi
}
trap finish EXIT

mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"

if [ -d /workspace/sea-orm ]; then
    REPO_DIR=/workspace/sea-orm
elif [ -d /testbed ]; then
    REPO_DIR=/testbed
else
    REPO_DIR="$PWD"
fi

if [ ! -f "$REPO_DIR/Cargo.toml" ]; then
    printf 'note=SeaORM checkout not found\n'
    exit 0
fi

VERIFY_DIR="$REPO_DIR/.harbor-select-four-many-verifier"
rm -rf "$VERIFY_DIR"
mkdir -p "$VERIFY_DIR/src"
bash "$TEST_DIR/oracle.sh" "$VERIFY_DIR/src/main.rs"
cat > "$VERIFY_DIR/Cargo.toml" <<TOML
[package]
name = "select-four-many-oracle"
version = "0.1.0"
edition = "2024"

[workspace]

[dependencies]
sea-orm = { path = "$REPO_DIR", features = ["mock"] }
futures-executor = "0.3"
TOML

export CARGO_HOME="${CARGO_HOME:-/workspace/.harbor-cargo}"
export RUSTUP_HOME="${RUSTUP_HOME:-/workspace/.harbor-rustup}"
export PATH="$RUSTUP_HOME/toolchains/1.94.0-x86_64-unknown-linux-gnu/bin:$CARGO_HOME/bin:$PATH"
OUTPUT="$VERIFY_DIR/oracle-output.txt"

timeout "$INNER_TIMEOUT" cargo run \
    --manifest-path "$VERIFY_DIR/Cargo.toml" \
    --release --offline >"$OUTPUT" 2>&1
STATUS=$?

grep -E -v '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT" || true
COUNT=$(grep -E -c '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT" || true)
CANDIDATE=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT" | tail -n 1 || true)

if [ "$STATUS" -ne 0 ]; then
    printf 'note=oracle command failed with status %s\n' "$STATUS"
elif [ "$COUNT" -ne 1 ]; then
    printf 'note=oracle emitted %s canonical verdict lines\n' "$COUNT"
else
    VERDICT="$CANDIDATE"
fi
