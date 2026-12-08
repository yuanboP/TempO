"""Grading script for dyeworks-gamut-preview. Run with python3 from the repo root."""

import sys
import traceback

MAX_FORGES = 4


def fail(kind, why):
    print("reason: %s" % why)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        from dyeworks import blending, trays
        from dyeworks.orders import build_order
    except Exception:
        traceback.print_exc()
        fail("correctness", "package will not import")

    if not hasattr(blending, "preview_gamut"):
        fail("correctness", "dyeworks.blending.preview_gamut is missing")
    if not hasattr(blending, "GamutPreview"):
        fail("correctness", "dyeworks.blending.GamutPreview is missing")

    names = ("madder", "weld", "woad", "cochineal", "logwood", "quercitron", "indigo", "gallnut")
    rows = [
        ("L-%02d" % i, names[i % len(names)], 2.0 + 0.75 * i, 3 + 11 * i)
        for i in range(40)
    ]
    order = build_order("ORD-GAMUT", "Thackeray Mills", rows)

    # Expected ladders, built straight off the primitives the shade room uses.
    expected = []
    reference_tray = trays.forge_tray(len(blending.WATER_STEPS))
    for lot in order.lots:
        reference_tray.clear()
        steps = blending.ramp_density(reference_tray, lot, blending.WATER_STEPS)
        expected.append((lot.lot_id, min(steps), max(steps), tuple(steps)))

    original = trays.forge_tray
    counter = {"n": 0}

    def counted(*args, **kwargs):
        counter["n"] += 1
        return original(*args, **kwargs)

    trays.forge_tray = counted
    try:
        observed = blending.preview_gamut(order)
    except Exception:
        trays.forge_tray = original
        traceback.print_exc()
        fail("correctness", "preview_gamut raised")
    finally:
        trays.forge_tray = original

    forges = counter["n"]

    # --- functional gate -------------------------------------------------
    try:
        observed = list(observed)
    except TypeError:
        fail("correctness", "preview_gamut did not return a sequence")

    if len(observed) != len(expected):
        fail("correctness", "expected %d previews, got %d" % (len(expected), len(observed)))

    for got, (lot_id, floor, ceiling, steps) in zip(observed, expected):
        for field in ("lot_id", "floor", "ceiling", "steps"):
            if not hasattr(got, field):
                fail("correctness", "preview is missing field %r" % field)
        if got.lot_id != lot_id:
            fail("correctness", "lot order changed: %r != %r" % (got.lot_id, lot_id))
        if tuple(got.steps) != steps:
            fail("correctness", "ladder for %s does not match ramp_density" % lot_id)
        if round(got.floor, 9) != round(floor, 9):
            fail("correctness", "floor for %s is %r, expected %r" % (lot_id, got.floor, floor))
        if round(got.ceiling, 9) != round(ceiling, 9):
            fail("correctness", "ceiling for %s is %r, expected %r" % (lot_id, got.ceiling, ceiling))

    empty = build_order("ORD-EMPTY", "nobody", [])
    if list(blending.preview_gamut(empty)) != []:
        fail("correctness", "an empty order should preview as an empty list")

    single = build_order("ORD-ONE", "solo", [("S-1", "indigo", 6.0, 5)])
    one = list(blending.preview_gamut(single))
    if len(one) != 1 or one[0].lot_id != "S-1":
        fail("correctness", "single-lot order previewed incorrectly")
    if not (one[0].floor <= one[0].ceiling):
        fail("correctness", "floor is above ceiling")

    # --- workload gate ---------------------------------------------------
    print("lots in workload: %d" % len(order.lots))
    print("observed forge_tray calls on first use: %d" % forges)
    print("threshold: %d" % MAX_FORGES)

    if forges <= MAX_FORGES:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
