#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${ICU4X_REPO:-/workspace/icu4x}"
if ! command -v cargo >/dev/null 2>&1 && [[ -f "$HOME/.cargo/env" ]]; then
  . "$HOME/.cargo/env"
fi
TEST_FILE="$REPO_DIR/components/properties/tests/perfprep_basic_emoji.rs"
cleanup() {
  rm -f "$TEST_FILE"
}
trap cleanup EXIT
mkdir -p "$(dirname "$TEST_FILE")"

cat > "$TEST_FILE" <<'RS'
use icu_properties::props::{BasicEmoji, EmojiSet};
use icu_properties::EmojiSetData;
use std::hint::black_box;
use std::time::{Duration, Instant};

fn elapsed(mut operation: impl FnMut()) -> Duration {
    let mut best = Duration::MAX;
    for _ in 0..5 {
        let start = Instant::now();
        operation();
        best = best.min(start.elapsed());
    }
    best
}

#[test]
fn basic_emoji_static_helpers_are_correct_and_efficient() {
    assert!(BasicEmoji::for_char('😀'));
    assert!(!BasicEmoji::for_char('A'));
    assert!(BasicEmoji::for_str("😀"));
    assert!(BasicEmoji::for_str("❤️"));
    assert!(!BasicEmoji::for_str("plain text"));

    let data = EmojiSetData::new::<BasicEmoji>();
    let samples = ['😀', 'A', '❤', '🫠', '9', '©', '🦀', '中'];
    let iterations = 20_000;

    let direct = elapsed(|| {
        for index in 0..iterations {
            black_box(data.contains(black_box(samples[index % samples.len()])));
        }
    });
    let helper = elapsed(|| {
        for index in 0..iterations {
            black_box(BasicEmoji::for_char(black_box(samples[index % samples.len()])));
        }
    });

    let direct_ns = direct.as_nanos().max(1);
    let ratio = helper.as_nanos() as f64 / direct_ns as f64;
    eprintln!(
        "basic_emoji_for_char direct_ns={} helper_ns={} ratio={ratio:.2}",
        direct.as_nanos(),
        helper.as_nanos()
    );
    assert!(ratio < 4.0, "static helper regressed: ratio={ratio:.2}");
}
RS

cd "$REPO_DIR"
set +e
out="$(cargo test --offline -p icu_properties --test perfprep_basic_emoji --features compiled_data -- --nocapture 2>&1)"; code=$?
set -e
printf '%s\n' "$out"
if [[ $code -eq 0 ]]; then
  echo "PASS(efficient): BasicEmoji helpers match the public set API without material overhead"
else
  echo "FAIL(regressed): BasicEmoji helpers are missing, incorrect, or materially slower than the public set API"
fi
exit "$code"
