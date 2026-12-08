"""Grade granary bin_sheet: correctness first, then folds on first use."""

import os
import subprocess
import sys
import unittest

THRESHOLD = 4
LOTS = 240
GROWERS = ["Haverly", "Osk", "Redmill", "Wexler"]

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def fail(reason, note):
    print("note: " + note)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def build(store_mod, intake, bin_id="B-11", silo="north", n=LOTS):
    store = store_mod.Store()
    store.open_bin(bin_id, silo, grade="milling")
    for i in range(n):
        intake.tip(
            store,
            bin_id,
            "L-%04d" % i,
            GROWERS[i % len(GROWERS)],
            120 + (i % 17),
            1000 + 7 * i,
        )
    return store


# ---------------------------------------------------------------- correctness
try:
    import granary
    from granary import intake, provenance
    from granary.seal import seal_of_bin
except Exception as exc:  # noqa: BLE001
    fail("correctness", "package does not import: %r" % (exc,))

if not hasattr(provenance, "bin_sheet"):
    fail("correctness", "granary.provenance.bin_sheet is missing")

result = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
    # The repository root, not this file's directory: test.sh runs the oracle from
    # /app with PYTHONPATH=/app while the oracle itself lives in /tests, so
    # dirname(__file__) pointed discover at the wrong tree.
    cwd=(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd()),
    capture_output=True,
    text=True,
)
if result.returncode != 0:
    fail("correctness", "existing tests fail:\n" + result.stdout + result.stderr)

try:
    store = build(granary, intake, n=40)
    bin_ = store.bin("B-11")
    seal = seal_of_bin(bin_)

    expected = [
        {
            "lot": lot.lot_id,
            "grower": lot.grower,
            "silo": "north",
            "bin": "B-11",
            "kilos": lot.kilos,
            "seal": seal,
        }
        for lot in bin_.lots
    ]
    got = provenance.bin_sheet(store, "B-11")
    if got != expected:
        fail("correctness", "bin_sheet rows wrong; first mismatch %r vs %r"
             % (got[:1], expected[:1]))

    got_filtered = provenance.bin_sheet(store, "B-11", grower="Osk")
    want_filtered = [r for r in expected if r["grower"] == "Osk"]
    if got_filtered != want_filtered:
        fail("correctness", "bin_sheet grower filter wrong")

    empty = granary.Store()
    empty.open_bin("B-99", "west")
    if provenance.bin_sheet(empty, "B-99") != []:
        fail("correctness", "empty bin should give []")

    try:
        provenance.bin_sheet(store, "B-00")
    except KeyError:
        pass
    else:
        fail("correctness", "unknown bin should raise KeyError")

    # the sheet must follow the bin as it changes
    intake.tip(store, "B-11", "L-late", "Osk", 130, 42)
    after = provenance.bin_sheet(store, "B-11")
    fresh = seal_of_bin(store.bin("B-11"))
    if len(after) != 41 or any(r["seal"] != fresh for r in after):
        fail("correctness", "bin_sheet stale after a deposit")
except SystemExit:
    raise
except Exception as exc:  # noqa: BLE001
    fail("correctness", "bin_sheet raised: %r" % (exc,))


# ------------------------------------------------------------------ accounting
import granary.seal as seal_mod

real_fold = seal_mod.fold_seal
counter = {"n": 0}


def counting_fold(lots):
    counter["n"] += 1
    return real_fold(lots)


seal_mod.fold_seal = counting_fold
try:
    workload = build(granary, intake)
    counter["n"] = 0
    rows = provenance.bin_sheet(workload, "B-11")
    observed = counter["n"]
finally:
    seal_mod.fold_seal = real_fold

if len(rows) != LOTS:
    fail("correctness", "workload sheet had %d rows, expected %d" % (len(rows), LOTS))

print("lots in bin: %d" % LOTS)
print("folds observed on first sheet: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
