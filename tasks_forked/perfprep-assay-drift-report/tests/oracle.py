"""Oracle for assay-drift-report. Run with python3 from the repo root."""

import sys

sys.path.insert(0, ".")

import assay.bank as bank_module
from assay.calibration import load_table, window_of
from assay.reports import drift_report
from assay.specimens import batch_from_rows

WINDOW_KEYS = ["uv", "vis", "nir", "swir"]
THRESHOLD = 3


def build_batch(ident, n):
    rows = []
    for i in range(n):
        window = WINDOW_KEYS[i % len(WINDOW_KEYS)]
        raw = round(0.05 + (i % 37) * 0.05, 4)
        nominal = round(raw - 0.02 * ((i % 5) - 2), 4)
        rows.append(("sp-%03d" % i, window, raw, nominal))
    return batch_from_rows(ident, rows)


def expected_rows(batch, tolerance):
    table = load_table()
    out = []
    for specimen in batch.specimens:
        gain, offset = table[specimen.window]
        observed = round(specimen.raw_counts * gain + offset, 4)
        drift = round(observed - specimen.nominal, 4)
        out.append(
            {
                "ident": specimen.ident,
                "window": window_of(specimen.window)["label"],
                "observed": observed,
                "nominal": specimen.nominal,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return out


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def check(batch, tolerance):
    want = expected_rows(batch, tolerance)
    if tolerance == 0.05:
        got = drift_report(batch)
    else:
        got = drift_report(batch, tolerance)
    if not isinstance(got, list):
        fail("correctness", "drift_report returned %r, expected a list" % type(got))
    if len(got) != len(want):
        fail("correctness", "returned %d rows, expected %d" % (len(got), len(want)))
    for i, (g, w) in enumerate(zip(got, want)):
        if not isinstance(g, dict):
            fail("correctness", "row %d is %r, expected a dict" % (i, type(g)))
        for key in ("ident", "window", "observed", "nominal", "drift", "flagged"):
            if key not in g:
                fail("correctness", "row %d is missing key %r" % (i, key))
            gv, wv = g[key], w[key]
            if isinstance(wv, bool):
                if bool(gv) is not wv:
                    fail("correctness", "row %d key %r: %r != %r" % (i, key, gv, wv))
            elif isinstance(wv, float):
                if abs(float(gv) - wv) > 1e-6:
                    fail("correctness", "row %d key %r: %r != %r" % (i, key, gv, wv))
            elif gv != wv:
                fail("correctness", "row %d key %r: %r != %r" % (i, key, gv, wv))


# --- functional gate ------------------------------------------------------
gate = build_batch("gate", 9)
check(gate, 0.05)
check(build_batch("gate-tol", 12), 0.5)
if not any(r["flagged"] for r in drift_report(build_batch("gate-flag", 9), 0.01)):
    fail("correctness", "no specimen flagged at tolerance 0.01")

# --- cost measurement -----------------------------------------------------
original = bank_module.InstrumentBank.open_channel
opens = {"n": 0}


def counted_open_channel(self):
    opens["n"] += 1
    return original(self)


bank_module.InstrumentBank.open_channel = counted_open_channel

workload = build_batch("bench-run", 48)
opens["n"] = 0
drift_report(workload)
observed = opens["n"]

bank_module.InstrumentBank.open_channel = original

print("specimens: %d" % len(workload.specimens))
print("channels warmed: %d" % observed)
print("threshold: %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
