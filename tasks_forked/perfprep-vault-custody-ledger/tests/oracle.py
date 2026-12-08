#!/usr/bin/env python3
"""Grade custody_ledger: correctness gate first, then fold accounting."""
import os
import subprocess
import sys

ROOT = os.getcwd()
sys.path.insert(0, ROOT)

BUNDLES = 6
PER_BUNDLE = 20
THRESHOLD = 12


def fail(kind, message):
    print("oracle: " + message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


# ---------------------------------------------------------------- imports
try:
    import vault.sealing as sealing
    from vault.fixtures import synthetic_store
    import vault.custody as custody
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

ledger = getattr(custody, "custody_ledger", None)
if ledger is None:
    fail("correctness", "vault.custody.custody_ledger is missing")

# --------------------------------------------------- existing test suite
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    cwd=ROOT,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
if proc.returncode != 0:
    sys.stdout.write(proc.stdout.decode("utf-8", "replace")[-3000:])
    fail("correctness", "the package test suite does not pass")


# ------------------------------------------------------ expected answer
def expected_rows(store, leaf_ids):
    seals = {}
    places = {}
    for bundle_id in store.bundle_ids():
        entries = store.leaves_in(bundle_id)
        seals[bundle_id] = sealing.fold_payload(entries)
        for index, rec in enumerate(entries, start=1):
            places[rec.leaf_id] = index
    rows = []
    seen = set()
    for leaf_id in leaf_ids:
        if leaf_id in seen:
            continue
        seen.add(leaf_id)
        rec = store.leaf(leaf_id)
        rows.append(
            {
                "leaf": rec.leaf_id,
                "bundle": rec.bundle_id,
                "custodian": rec.custodian,
                "seal": seals[rec.bundle_id],
                "position": places[rec.leaf_id],
            }
        )
    rows.sort(key=lambda row: (row["bundle"], row["position"]))
    return rows


def interleaved(store):
    """Leaf ids ordered across bundles, so neighbours rarely share a bundle."""
    per = [store.leaves_in(b) for b in store.bundle_ids()]
    out = []
    for i in range(max(len(p) for p in per)):
        for column in per:
            if i < len(column):
                out.append(column[i].leaf_id)
    return out


check_store = synthetic_store(BUNDLES, PER_BUNDLE)
order = interleaved(check_store)

try:
    got = ledger(check_store, order)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "custody_ledger raised %r" % (exc,))

want = expected_rows(check_store, order)
if not isinstance(got, list):
    fail("correctness", "expected a list, got %r" % type(got).__name__)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))
for index, (a, b) in enumerate(zip(got, want)):
    if not isinstance(a, dict):
        fail("correctness", "row %d is not a dict" % index)
    if set(a) != set(b):
        fail("correctness", "row %d keys are %r, expected %r" % (index, sorted(a), sorted(b)))
    for key in b:
        if a[key] != b[key]:
            fail(
                "correctness",
                "row %d key %r is %r, expected %r" % (index, key, a[key], b[key]),
            )

# duplicates collapse
dupes = ledger(check_store, order[:5] + order[:5])
if [r["leaf"] for r in dupes] != [r["leaf"] for r in expected_rows(check_store, order[:5])]:
    fail("correctness", "repeated leaf ids did not collapse to one row each")

# empty input
if ledger(check_store, []) != []:
    fail("correctness", "empty input did not produce an empty list")

# unknown leaf id
try:
    ledger(check_store, ["lf-does-not-exist"])
except KeyError:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown leaf id raised %r, expected KeyError" % (exc,))
else:
    fail("correctness", "unknown leaf id did not raise KeyError")

# single bundle subset
subset = [r.leaf_id for r in check_store.leaves_in(check_store.bundle_ids()[2])][:4]
if ledger(check_store, subset) != expected_rows(check_store, subset):
    fail("correctness", "single-bundle subset did not match")

# ---------------------------------------------------------- measurement
folds = {"n": 0}
original = sealing.fold_payload


def counting_fold(records):
    folds["n"] += 1
    return original(records)


sealing.fold_payload = counting_fold
try:
    fresh = synthetic_store(BUNDLES, PER_BUNDLE)
    ids = interleaved(fresh)
    folds["n"] = 0
    result = ledger(fresh, ids)
finally:
    sealing.fold_payload = original

if len(result) != BUNDLES * PER_BUNDLE:
    fail("correctness", "measured run returned %d rows" % len(result))

observed = folds["n"]
print("leaves in workload: %d" % (BUNDLES * PER_BUNDLE))
print("distinct bundles:   %d" % BUNDLES)
print("payload folds:      %d" % observed)
print("threshold:          %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
