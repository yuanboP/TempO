"""Grade a dyehouse drift-report patch."""

import sys

sys.path.insert(0, ".")

from dyehouse import blending, lots, recipes, reports, vats

THRESHOLD = 3


def card(code, seed):
    grams = [((seed * (i + 7)) % 17) * 0.3 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


def workload():
    cards = [card("W%03d" % i, i + 1) for i in range(40)]
    return lots.build_lot("W-1", cards, 1.25, 40)


def rowtuple(row):
    if hasattr(row, "code") and hasattr(row, "shade"):
        return (row.code, row.shade, getattr(row, "delta", None))
    return tuple(row)


def fail(kind, msg):
    print(msg)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    lot = workload()

    fn = getattr(reports, "drift_report", None)
    if fn is None or not callable(fn):
        fail("correctness", "reports.drift_report is missing")

    try:
        got = fn(lot)
    except Exception as exc:
        fail("correctness", "drift_report raised: %r" % (exc,))

    try:
        got = [rowtuple(r) for r in got]
    except Exception as exc:
        fail("correctness", "rows are not unpackable: %r" % (exc,))

    expected = []
    for recipe in lot.recipes:
        shade = round(blending.sample_shade(recipe, lot.capacity), 6)
        expected.append((recipe.code, shade, round(shade - lot.target, 6)))

    if len(got) != len(expected):
        fail("correctness", "expected %d rows, got %d" % (len(expected), len(got)))

    for i, (g, e) in enumerate(zip(got, expected)):
        if len(g) != 3:
            fail("correctness", "row %d has %d fields, expected 3" % (i, len(g)))
        if g[0] != e[0]:
            fail("correctness", "row %d code %r, expected %r" % (i, g[0], e[0]))
        for j in (1, 2):
            try:
                delta = abs(float(g[j]) - e[j])
            except Exception:
                fail("correctness", "row %d field %d is not numeric" % (i, j))
            if delta > 1e-6:
                fail(
                    "correctness",
                    "row %d field %d = %r, expected %r" % (i, j, g[j], e[j]),
                )

    vats.POOL = vats.VatPool()

    charges = [0]
    original = vats.charge_vat

    def counted(*args, **kwargs):
        charges[0] += 1
        return original(*args, **kwargs)

    vats.charge_vat = counted
    try:
        fn(workload())
    except Exception as exc:
        vats.charge_vat = original
        fail("correctness", "drift_report raised on second run: %r" % (exc,))
    vats.charge_vat = original

    print("vat charges on first report: %d (threshold <= %d)" % (charges[0], THRESHOLD))
    if charges[0] <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
