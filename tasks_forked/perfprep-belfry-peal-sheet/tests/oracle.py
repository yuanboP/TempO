#!/usr/bin/env python3
import sys
import traceback
import unittest


def fail_correctness(msg=""):
    if msg:
        print(msg)
    print("FAIL(correctness)")
    sys.exit(0)


def run_existing_tests():
    suite = unittest.defaultTestLoader.discover("tests")
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    if not result.wasSuccessful():
        fail_correctness("existing tests failed")


def functional_gate():
    try:
        from belfry.peal import compose_peal_sheet
        from belfry.sample import opened_tower
        from belfry.types import Bell, PealError, PealOrder
        from belfry.tower import Tower
        from belfry.parish import ParishBook
    except Exception:
        traceback.print_exc()
        fail_correctness("import failed")

    tower = opened_tower()
    order = PealOrder(
        method="Grandsire Triples",
        marks=(
            "Gabriel",
            "Cuthbert",
            "Bede",
            "Hilda",
            "Aidan",
            "Oswald",
            "Cuthburga",
            "Wilfrid",
            "MissingTom",
            "Alphege",
            "Wulstan",
            "Frideswide",
        ),
    )
    try:
        sheet = compose_peal_sheet(tower, order)
    except Exception:
        traceback.print_exc()
        fail_correctness("compose raised unexpectedly")

    got = [(ln.mark, ln.note, ln.cwt, ln.clapper) for ln in sheet.lines]
    expected = [
        ("Gabriel", "F#5", 4, "free"),
        ("Cuthbert", "E5", 5, "free"),
        ("Hilda", "C#5", 6, "free"),
        ("Oswald", "A4", 8, "free"),
        ("Cuthburga", "G#4", 9, "free"),
        ("Wilfrid", "F#4", 11, "free"),
        ("Alphege", "F#3", 32, "free"),
        ("Wulstan", "E3", 32, "free"),
        ("Frideswide", "G#3", 28, "free"),
    ]
    if got != expected:
        fail_correctness("lines mismatch: %r" % (got,))
    if sheet.method != "Grandsire Triples":
        fail_correctness("method mismatch")
    if sheet.tenor != "Wulstan":
        fail_correctness("tenor should be Wulstan, got %r" % (sheet.tenor,))

    try:
        compose_peal_sheet(
            tower,
            PealOrder("Plain Hunt", ("Gabriel", "Bede", "MissingTom")),
        )
    except PealError:
        pass
    except Exception:
        traceback.print_exc()
        fail_correctness("expected PealError for a short sheet")
    else:
        fail_correctness("expected PealError for a short sheet")

    try:
        compose_peal_sheet(tower, PealOrder("Nothing", ()))
    except PealError:
        pass
    except Exception:
        traceback.print_exc()
        fail_correctness("expected PealError for an empty order")
    else:
        fail_correctness("expected PealError for an empty order")

    tied = compose_peal_sheet(
        tower,
        PealOrder("Tie Check", ("Wulstan", "Gabriel", "Alphege", "Hilda")),
    )
    if tied.tenor != "Alphege":
        fail_correctness("tied tenor should prefer the later mark, got %r" % (tied.tenor,))
    if [ln.mark for ln in tied.lines] != ["Wulstan", "Gabriel", "Alphege", "Hilda"]:
        fail_correctness("tie-check order mismatch")

    small = ParishBook(
        [
            Bell("One", "C5", 4, "free", False, "front", "right"),
            Bell("Two", "D5", 5, "free", False, "front", "right"),
            Bell("Three", "E5", 6, "seized", False, "front", "left"),
            Bell("Four", "F5", 7, "free", False, "front", "right"),
        ]
    )
    other = Tower(small).open_for_practice()
    sheet2 = compose_peal_sheet(
        other, PealOrder("Minimus", ("One", "Two", "Three", "Four"))
    )
    if [ln.mark for ln in sheet2.lines] != ["One", "Two", "Four"]:
        fail_correctness("small-tower lines mismatch")
    if sheet2.tenor != "Four":
        fail_correctness("small-tower tenor mismatch")

    from belfry.band import mute_report
    from belfry.practice import weight_total

    if set(mute_report(tower)) != {"Bede", "Aidan", "Dunstan", "Botolph"}:
        fail_correctness("mute_report regression")
    if weight_total(tower, "front") != 4 + 5 + 5 + 6 + 7 + 8 + 9:
        fail_correctness("weight_total regression")


def measure():
    import belfry.parish as parish_mod
    from belfry.peal import compose_peal_sheet
    from belfry.sample import opened_tower
    from belfry.types import PealOrder

    tower = opened_tower()
    observed = {"n": 0}
    original = parish_mod.turn_folio

    def wrapped(book):
        observed["n"] += 1
        return original(book)

    parish_mod.turn_folio = wrapped
    order = PealOrder(
        method="Grandsire Triples",
        marks=(
            "Gabriel",
            "Cuthbert",
            "Bede",
            "Hilda",
            "Aidan",
            "Oswald",
            "Cuthburga",
            "Wilfrid",
            "MissingTom",
            "Alphege",
            "Wulstan",
            "Frideswide",
        ),
    )
    compose_peal_sheet(tower, order)
    parish_mod.turn_folio = original
    return observed["n"]


def main():
    try:
        run_existing_tests()
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("functional gate crashed")

    try:
        count = measure()
    except Exception:
        traceback.print_exc()
        fail_correctness("measurement crashed")

    threshold = 2
    print("count=%s threshold=%s" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
