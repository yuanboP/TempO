"""Grader for perfprep-font-metrics-cache."""

import os
import sys
import traceback
import types

THRESHOLD = 10


def fail(kind, message):
    print("NOTE: %s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    sys.path.insert(0, os.getcwd())
    try:
        import quire.metrics as metrics
    except Exception:
        traceback.print_exc()
        fail("correctness", "could not import quire.metrics")

    real_load = metrics.load_metrics
    calls = {"n": 0}

    def counted_load(font):
        calls["n"] += 1
        return real_load(font)

    metrics.load_metrics = counted_load

    try:
        import quire.table as table
    except Exception:
        traceback.print_exc()
        fail("correctness", "could not import quire.table")

    for mod in list(sys.modules.values()):
        if not isinstance(mod, types.ModuleType):
            continue
        try:
            attrs = list(vars(mod).items())
        except Exception:
            continue
        for name, value in attrs:
            if value is real_load:
                setattr(mod, name, counted_load)

    fn = getattr(table, "measure_columns", None)
    if fn is None:
        fail("correctness", "quire.table.measure_columns is missing")

    def expected_columns(rows, font, size):
        loaded = real_load(font)
        return [
            max(loaded.advance(row[i], size) for row in rows)
            for i in range(len(rows[0]))
        ]

    def check(rows, font, size, label):
        want = expected_columns(rows, font, size)
        try:
            got = list(fn(rows, font, size))
        except Exception:
            traceback.print_exc()
            fail("correctness", "measure_columns raised on %s" % label)
        if len(got) != len(want):
            fail("correctness", "%s: expected %d columns, got %d" % (label, len(want), len(got)))
        for a, b in zip(got, want):
            if abs(float(a) - b) > 1e-6:
                fail("correctness", "%s: expected widths %r, got %r" % (label, want, got))
        return got

    try:
        result = fn([], "Helvetica", 12)
    except Exception:
        traceback.print_exc()
        fail("correctness", "measure_columns raised on an empty table")
    if list(result) != []:
        fail("correctness", "an empty table should give an empty list, got %r" % (result,))

    raised = False
    try:
        fn([["a", "b"], ["c"]], "Helvetica", 12)
    except ValueError:
        raised = True
    except Exception:
        traceback.print_exc()
        fail("correctness", "ragged rows raised the wrong exception type")
    if not raised:
        fail("correctness", "ragged rows should raise ValueError")

    sample = [
        ["Item", "Qty", "Unit price", "Total"],
        ["Copper wire, 2mm", "40", "1.15", "46.00"],
        ["Junction box", "6", "3.80", "22.80"],
        ["Heat-shrink sleeve", "112", "0.09", "10.08"],
    ]
    check(sample, "Helvetica", 11, "invoice table in Helvetica 11")
    check(sample, "Courier", 9, "invoice table in Courier 9")
    check([["lone cell"]], "Times-Roman", 14, "single-cell table")

    words = [
        "ledger", "invoice", "carton", "pallet", "freight",
        "customs", "manifest", "gross", "net", "tare",
    ]
    big = []
    for r in range(60):
        row = []
        for c in range(5):
            row.append("%s %s %d" % (words[(r + c) % 10], words[(r * 3 + c) % 10], r * c))
        big.append(row)

    calls["n"] = 0
    check(big, "Times-Roman", 9, "60x5 manifest table")
    loads = calls["n"]

    print("NOTE: functional gate passed")
    print("NOTE: measuring the 60x5 table (300 cells) called load_metrics %d times" % loads)
    print("NOTE: threshold is %d" % THRESHOLD)
    if loads <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
