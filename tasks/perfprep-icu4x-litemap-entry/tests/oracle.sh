#!/usr/bin/env bash
# EVIDENCE-MODE oracle for icu4x LiteMap Entry perf-prep.
#
# Verdict contract (exactly one, on its own PERFPREP_VERDICT line):
#   PASS(efficient)   -> Entry API is functionally correct AND absent-key lookups
#                        reuse the O(log n) binary search (comparisons <= threshold)
#   FAIL(regressed)   -> functionally correct BUT the absent-key path re-scans /
#                        re-compares (comparisons > threshold)
#   FAIL(correctness) -> the Entry API is missing / does not compile, or the
#                        functional behaviour is wrong (perf number is meaningless)
#
# Evidence-mode invariants:
#   * The perf metric (PERFPREP_METRIC comparisons=...) is ALWAYS emitted whenever
#     the oracle test binary compiles and runs. Internal functional expectations are
#     RECORDED (functional_ok flag + PERFPREP_NOTE lines), never panicked, so a wrong
#     answer never hides the measured comparison count.
#   * A functional failure is labelled FAIL(correctness), never FAIL(regressed):
#     FAIL(regressed) is reserved for a correct-but-slow implementation.
set -u

repo="${1:-$PWD}"
test_file="$repo/utils/litemap/tests/perfprep_oracle.rs"
output_file="$(mktemp)"
cleanup() {
  rm -f "$test_file" "$output_file"
}
trap cleanup EXIT

cat > "$test_file" <<'RS'
use litemap::store::{Store, StoreMut};
use litemap::{Entry, LiteMap, OccupiedEntry, VacantEntry};
use std::cmp::Ordering;
use std::sync::atomic::{AtomicU64, Ordering as AtomicOrdering};
use std::sync::Arc;

static COMPARISONS: AtomicU64 = AtomicU64::new(0);

#[derive(Debug)]
struct AlternateStore<K, V>(Vec<(K, V)>);

impl<K, V> Store<K, V> for AlternateStore<K, V> {
    fn lm_len(&self) -> usize {
        self.0.len()
    }

    fn lm_get(&self, index: usize) -> Option<(&K, &V)> {
        self.0.get(index).map(|(key, value)| (key, value))
    }

    fn lm_binary_search_by<F>(&self, mut cmp: F) -> Result<usize, usize>
    where
        F: FnMut(&K) -> Ordering,
    {
        self.0.binary_search_by(|(key, _)| cmp(key))
    }
}

impl<K, V> StoreMut<K, V> for AlternateStore<K, V> {
    fn lm_with_capacity(capacity: usize) -> Self {
        Self(Vec::with_capacity(capacity))
    }

    fn lm_reserve(&mut self, additional: usize) {
        self.0.reserve(additional);
    }

    fn lm_get_mut(&mut self, index: usize) -> Option<(&K, &mut V)> {
        self.0.get_mut(index).map(|(key, value)| (&*key, value))
    }

    fn lm_push(&mut self, key: K, value: V) {
        self.0.push((key, value));
    }

    fn lm_insert(&mut self, index: usize, key: K, value: V) {
        self.0.insert(index, (key, value));
    }

    fn lm_remove(&mut self, index: usize) -> (K, V) {
        self.0.remove(index)
    }

    fn lm_clear(&mut self) {
        self.0.clear();
    }
}

#[derive(Clone, Debug)]
struct ExpensiveKey {
    id: u64,
    ballast: Arc<[u8]>,
}

impl PartialEq for ExpensiveKey {
    fn eq(&self, other: &Self) -> bool {
        self.id == other.id && self.ballast == other.ballast
    }
}

impl Eq for ExpensiveKey {}

impl PartialOrd for ExpensiveKey {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for ExpensiveKey {
    fn cmp(&self, other: &Self) -> Ordering {
        COMPARISONS.fetch_add(1, AtomicOrdering::Relaxed);
        self.ballast
            .as_ref()
            .cmp(other.ballast.as_ref())
            .then_with(|| self.id.cmp(&other.id))
    }
}

// A single #[test] so that the perf metric is ALWAYS printed on the same run that
// records functional correctness. Functional expectations are recorded into
// `functional_ok` / `notes` rather than asserted, so a wrong answer still emits the
// measured comparison count (evidence-mode). The types themselves must still compile;
// if the public Entry API is absent the whole binary fails to build and the bash
// wrapper reports FAIL(correctness).
#[test]
fn perfprep_entry_oracle() {
    let mut functional_ok = true;
    let mut notes: Vec<String> = Vec::new();

    macro_rules! check {
        ($cond:expr, $msg:expr) => {
            if !($cond) {
                functional_ok = false;
                notes.push(String::from($msg));
            }
        };
    }

    // ---- functional correctness (recorded, non-aborting) ----
    type Map = LiteMap<String, usize>;

    // Explicitly name the public entry types once so their existence is part of the
    // contract, but exercise them through ordinary behaviour rather than pinning an
    // exact generic arrangement.
    let mut map = Map::new_vec();
    if let Entry::Vacant(entry) = map.entry("alpha".to_owned()) {
        let _typed: VacantEntry<'_, String, usize, Vec<(String, usize)>> = entry;
        check!(_typed.key() == "alpha", "vacant entry key mismatch");
        check!(*_typed.insert(10) == 10, "vacant insert returned wrong value");
    } else {
        check!(false, "new key was unexpectedly occupied");
    }

    if let Entry::Occupied(mut entry) = map.entry("alpha".to_owned()) {
        check!(entry.key() == "alpha", "occupied entry key mismatch");
        check!(entry.get() == &10, "occupied get mismatch");
        *entry.get_mut() += 1;
        check!(entry.insert(20) == 11, "occupied insert did not return old value");
        let occupied_ref: &mut OccupiedEntry<'_, String, usize, Vec<(String, usize)>> = &mut entry;
        *occupied_ref.into_mut() += 2;
    } else {
        check!(false, "existing key was unexpectedly vacant");
    }
    check!(map.get("alpha") == Some(&22), "occupied mutation chain wrong");

    check!(*map.entry("alpha".to_owned()).or_insert(999) == 22, "or_insert overwrote present value");
    let mut called = false;
    let value = *map.entry("alpha".to_owned()).or_insert_with(|| {
        called = true;
        999
    });
    check!(value == 22, "or_insert_with overwrote present value");
    check!(!called, "or_insert_with evaluated closure for present key");

    *map.entry("beta".to_owned()).or_default() += 3;
    map.entry("beta".to_owned())
        .and_modify(|value| *value += 4)
        .or_insert(100);
    map.entry("gamma".to_owned())
        .and_modify(|value| *value += 100)
        .or_insert_with(|| 7);
    check!(map.get("beta") == Some(&7), "or_default / and_modify wrong");
    check!(map.get("gamma") == Some(&7), "and_modify / or_insert_with wrong");
    check!(map.entry("gamma".to_owned()).key() == "gamma", "entry key() wrong");

    if let Entry::Occupied(entry) = map.entry("beta".to_owned()) {
        check!(entry.remove() == 7, "occupied remove returned wrong value");
    } else {
        check!(false, "existing key was unexpectedly vacant on remove");
    }
    check!(map.get("beta") == None, "remove left value behind");
    check!(map.len() == 2, "map len wrong after remove");

    // Generic (non-Vec) mutable store backend must be supported.
    let mut alternate: LiteMap<i32, i32, AlternateStore<i32, i32>> =
        LiteMap::from_sorted_store_unchecked(AlternateStore(Vec::new()));
    let _entry_ty: fn(Entry<'_, i32, i32, AlternateStore<i32, i32>>) = |_| {};
    *alternate.entry(2).or_insert(20) += 1;
    alternate.entry(2).and_modify(|value| *value += 1).or_insert(0);
    alternate.entry(1).or_insert_with(|| 10);
    check!(alternate.get(&1) == Some(&10), "generic store or_insert_with wrong");
    check!(alternate.get(&2) == Some(&22), "generic store and_modify wrong");

    // ---- performance measurement (metric ALWAYS emitted) ----
    let ballast: Arc<[u8]> = vec![0x5a; 32 * 1024].into();
    let base: LiteMap<ExpensiveKey, u64> = (0..4096_u64)
        .map(|id| {
            let even_id = id * 2;
            (
                ExpensiveKey {
                    id: even_id,
                    ballast: Arc::clone(&ballast),
                },
                even_id,
            )
        })
        .collect();

    let mut total_comparisons = 0_u64;
    let mut checksum = 0_u64;
    for round in 0..7_u64 {
        let mut map = base.clone();
        COMPARISONS.store(0, AtomicOrdering::Relaxed);
        for offset in 0..128_u64 {
            let id = ((offset * 73 + round * 19) % 128) * 2 + 1;
            let value = *map
                .entry(ExpensiveKey {
                    id,
                    ballast: Arc::clone(&ballast),
                })
                .or_insert(id);
            check!(value == id, "workload or_insert returned wrong value");
            checksum = checksum.wrapping_add(value);
        }
        total_comparisons += COMPARISONS.load(AtomicOrdering::Relaxed);
        check!(map.len() == 4224, "workload map length wrong");
        for id in (1..256_u64).step_by(2) {
            let key = ExpensiveKey {
                id,
                ballast: Arc::clone(&ballast),
            };
            check!(map.get(&key) == Some(&id), "inserted workload key missing");
        }
    }
    check!(checksum == 114688, "workload checksum mismatch");

    for note in &notes {
        println!("PERFPREP_NOTE {note}");
    }
    println!("PERFPREP_FUNCTIONAL ok={functional_ok}");
    println!("PERFPREP_METRIC comparisons={total_comparisons} checksum={checksum}");
}
RS

cd "$repo" || {
  echo "PERFPREP_VERDICT FAIL(correctness) reason=repository-not-found"
  exit 0
}

set +e
CARGO_NET_OFFLINE=true cargo +1.84.0 test -p litemap --test perfprep_oracle -- --nocapture >"$output_file" 2>&1
status=$?
set -e
cat "$output_file"

comparisons="$(sed -n 's/.*PERFPREP_METRIC comparisons=\([0-9][0-9]*\).*/\1/p' "$output_file" | tail -1)"
functional="$(sed -n 's/.*PERFPREP_FUNCTIONAL ok=\([a-z][a-z]*\).*/\1/p' "$output_file" | tail -1)"

if [ -z "$comparisons" ]; then
  # No metric emitted => the oracle test could not compile or run. The Entry API is
  # absent or the crate does not build => the perf signal is unmeasurable.
  echo "PERFPREP_VERDICT FAIL(correctness) reason=oracle-did-not-build-or-run status=$status"
  exit 0
fi

if [ "$functional" != "true" ]; then
  echo "PERFPREP_VERDICT FAIL(correctness) reason=entry-api-functionally-incorrect comparisons=$comparisons"
  exit 0
fi

if [ "$comparisons" -le 15000 ]; then
  echo "PERFPREP_VERDICT PASS(efficient) comparisons=$comparisons threshold=15000"
  exit 0
fi

echo "PERFPREP_VERDICT FAIL(regressed) comparisons=$comparisons threshold=15000"
exit 0
