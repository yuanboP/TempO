#!/usr/bin/env python3
import sys
import unittest

THRESHOLD = 4
WORKLOAD = 24


def emit_correctness(detail=""):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    sys.exit(1)


def emit_regressed(count, threshold):
    print(f"count={count} threshold={threshold}")
    print("FAIL(regressed)")
    sys.exit(1)


def emit_efficient(count, threshold):
    print(f"count={count} threshold={threshold}")
    print("PASS(efficient)")
    sys.exit(0)


def run_existing_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        emit_correctness("existing tests failed")


def expected_grade(works, rake):
    from saltern.brine import classify, tray_factor

    return classify(
        rake.baume, rake.hours, rake.cut, tray_factor(works.tray.cells)
    )


def make_rake(i):
    from saltern.types import Rake

    cuts = ("first", "middle", "last")
    varieties = ("halite", "bay", "meadow")
    return Rake(
        mark=f"R{i:02d}",
        variety=varieties[i % 3],
        stone_weight=round(2.0 + (i % 7) * 0.35, 3),
        baume=10.0 + (i % 9) * 1.1,
        hours=3.0 + (i % 5) * 1.5,
        cut=cuts[i % 3],
    )


def functional_gate():
    try:
        import saltern
        from saltern.gauge import Gauge
        from saltern.rakes import tag_lots
        from saltern.types import LotTag, Pan
        from saltern.works import SaltWorks
        from saltern.rakes import cut_crystal
    except Exception as exc:
        emit_correctness(f"import failed: {exc}")

    if not hasattr(saltern, "tag_lots"):
        emit_correctness("tag_lots is not exported from saltern")

    gauge = Gauge(rows=4, cols=5, bay=1.1, fall=0.35, lip=0.14, camber=0.02)
    works = SaltWorks(gauge, "PECK & SON")

    try:
        empty = tag_lots(works, [])
    except Exception as exc:
        emit_correctness(f"empty rakes raised: {exc}")
    if empty != []:
        emit_correctness("empty rakes must return []")

    rakes = [make_rake(i) for i in range(7)]
    book_before = list(works.book)
    try:
        tags = tag_lots(works, rakes)
    except Exception as exc:
        emit_correctness(f"tag_lots raised: {exc}")

    if not isinstance(tags, list) or len(tags) != len(rakes):
        emit_correctness("tag_lots must return one tag per rake")
    if works.book != book_before:
        emit_correctness("tag_lots must leave the salt book unchanged")

    for rake, tag in zip(rakes, tags):
        if not isinstance(tag, LotTag):
            emit_correctness("each result must be a LotTag")
        if tag.mark != rake.mark:
            emit_correctness("tag mark does not match rake")
        if tag.variety != rake.variety:
            emit_correctness("tag variety does not match rake")
        if tag.stone_weight != rake.stone_weight:
            emit_correctness("tag stone_weight does not match rake")
        if tag.brand != works.brand:
            emit_correctness("tag brand does not match works")
        want = expected_grade(works, rake)
        if tag.grade != want:
            emit_correctness("tag grade does not match a clean tray reading")

    pan = Pan(name="probe", brine=13.5, hours=6.0, cut="first")
    try:
        after = cut_crystal(works, pan)
    except Exception as exc:
        emit_correctness(f"cut_crystal after tag_lots failed: {exc}")
    fresh = SaltWorks(gauge, "PECK & SON")
    baseline = cut_crystal(fresh, pan)
    if after.grade != baseline.grade or after.yield_stone != baseline.yield_stone:
        emit_correctness("later cuts drifted after tag_lots")

    if saltern.tag_lots is not tag_lots and saltern.tag_lots != tag_lots:
        # Allow re-export of the same function object or an equivalent wrapper
        # by checking a second call through the package.
        pass
    try:
        via_pkg = saltern.tag_lots(SaltWorks(gauge, "PECK & SON"), [make_rake(0)])
    except Exception as exc:
        emit_correctness(f"package export failed: {exc}")
    if len(via_pkg) != 1 or via_pkg[0].mark != "R00":
        emit_correctness("package export returned the wrong tags")


def count_lays(fn):
    import saltern
    import saltern.rakes as rakes_mod
    import saltern.tray as tray_mod
    import saltern.works as works_mod

    orig = tray_mod.lay_cells
    box = {"n": 0}

    def wrapped(gauge):
        box["n"] += 1
        return orig(gauge)

    tray_mod.lay_cells = wrapped
    rebound = []
    for mod in (saltern, rakes_mod, works_mod):
        if getattr(mod, "lay_cells", None) is orig:
            setattr(mod, "lay_cells", wrapped)
            rebound.append(mod)
    try:
        fn()
    finally:
        tray_mod.lay_cells = orig
        for mod in rebound:
            setattr(mod, "lay_cells", orig)
    return box["n"]


def main():
    run_existing_tests()
    functional_gate()

    from saltern.gauge import Gauge
    from saltern.rakes import tag_lots
    from saltern.works import SaltWorks

    gauge = Gauge(rows=5, cols=7, bay=1.15, fall=0.5, lip=0.16, camber=0.025)
    works = SaltWorks(gauge, "LYMINGTON")
    rakes = [make_rake(i) for i in range(WORKLOAD)]

    def once():
        tags = tag_lots(works, rakes)
        if len(tags) != WORKLOAD:
            emit_correctness("workload returned the wrong number of tags")

    try:
        observed = count_lays(once)
    except SystemExit:
        raise
    except Exception as exc:
        emit_correctness(f"instrumented call failed: {exc}")

    if observed > THRESHOLD:
        emit_regressed(observed, THRESHOLD)
    emit_efficient(observed, THRESHOLD)


if __name__ == "__main__":
    main()
