#!/usr/bin/env python3
import sys

from maltings.booth import Booth
from maltings.hearth import Hearth
from maltings.shift import open_shift
from maltings.types import Brief, FloorError, Lot


def _lot(mark, **kw):
    fields = dict(
        mark=mark,
        grade="pale",
        moisture=4.5,
        season="keel",
        quarters=8,
        kiln_pass=0,
        held=False,
        stage="bin",
    )
    fields.update(kw)
    return Lot(**fields)


def _booth(lots):
    hearth = Hearth()
    booth = Booth(hearth)
    for item in lots:
        hearth.inscribe(item)
    open_shift(booth)
    return booth


def functional_gate():
    from maltings.shipment import compose

    lots = [
        _lot("m1", grade="pale", moisture=4.2, kiln_pass=3, quarters=5, season="keel"),
        _lot("m2", grade="pale", moisture=4.8, kiln_pass=1, quarters=4, season="keel"),
        _lot("m3", grade="amber", moisture=4.4, kiln_pass=1, quarters=20, season="keel"),
        _lot("m4", grade="pale", moisture=4.4, kiln_pass=1, quarters=3, season="keel"),
        _lot("m5", grade="pale", moisture=4.4, kiln_pass=2, quarters=6, season="lamb"),
        _lot("m6", grade="pale", moisture=5.5, kiln_pass=0, quarters=20, season="keel"),
        _lot("m7", grade="pale", moisture=4.1, kiln_pass=0, quarters=8, season="keel", held=True),
        _lot("m8", grade="pale", moisture=4.0, kiln_pass=4, quarters=10, season="keel"),
        _lot("m0", grade="pale", moisture=4.3, kiln_pass=1, quarters=2, season="keel"),
    ]
    booth = _booth(lots)

    brief = Brief(
        buyer="Holt",
        grade="pale",
        moisture_lo=4.2,
        moisture_hi=4.8,
        quarters=10,
        season="keel",
    )
    shipment = compose(booth, brief)
    if shipment.buyer != "Holt":
        raise AssertionError("buyer")
    marks = [sack.mark for sack in shipment.sacks]
    # matching keel pale in band, not held: m0(1,2), m2(1,4), m4(1,3), m1(3,5), m8(4,10)
    # fill 10: m0/2 + m2/4 + m4/3 + m1/1 = 10, skip m8
    if marks != ["m0", "m2", "m4", "m1"]:
        raise AssertionError("order {0}".format(marks))
    taken = [sack.quarters for sack in shipment.sacks]
    if taken != [2, 4, 3, 1]:
        raise AssertionError("takes {0}".format(taken))
    if sum(taken) != 10:
        raise AssertionError("sum")
    if any(sack.grade != "pale" for sack in shipment.sacks):
        raise AssertionError("grade")

    # season None includes lamb lot m5 (kiln_pass 2) between m4 and m1
    any_season = Brief(
        buyer="Holt",
        grade="pale",
        moisture_lo=4.2,
        moisture_hi=4.8,
        quarters=16,
        season=None,
    )
    shipment = compose(booth, any_season)
    marks = [sack.mark for sack in shipment.sacks]
    if marks != ["m0", "m2", "m4", "m5", "m1"]:
        raise AssertionError("any-season {0}".format(marks))
    if [sack.quarters for sack in shipment.sacks] != [2, 4, 3, 6, 1]:
        raise AssertionError("any-season takes")

    # moisture closed band includes 4.2 and excludes 4.1 held already; exact edge
    edge = Brief(
        buyer="Pike",
        grade="pale",
        moisture_lo=4.2,
        moisture_hi=4.2,
        quarters=5,
        season="keel",
    )
    shipment = compose(booth, edge)
    if [sack.mark for sack in shipment.sacks] != ["m1"]:
        raise AssertionError("edge marks")
    if shipment.sacks[0].quarters != 5:
        raise AssertionError("edge take")

    # short
    try:
        compose(
            booth,
            Brief(
                buyer="Pike",
                grade="porter",
                moisture_lo=0.0,
                moisture_hi=9.0,
                quarters=1,
                season=None,
            ),
        )
    except FloorError:
        pass
    else:
        raise AssertionError("expected FloorError on empty match")

    try:
        compose(
            booth,
            Brief(
                buyer="Pike",
                grade="pale",
                moisture_lo=4.2,
                moisture_hi=4.8,
                quarters=400,
                season="keel",
            ),
        )
    except FloorError:
        pass
    else:
        raise AssertionError("expected FloorError when short")

    # amber only m3
    amber = compose(
        booth,
        Brief(
            buyer="Nash",
            grade="amber",
            moisture_lo=4.0,
            moisture_hi=5.0,
            quarters=7,
            season="keel",
        ),
    )
    if [sack.mark for sack in amber.sacks] != ["m3"]:
        raise AssertionError("amber")
    if amber.sacks[0].quarters != 7:
        raise AssertionError("amber take")

    # slate lots are not reduced
    if booth.slate().by_mark("m3").quarters != 20:
        raise AssertionError("mutated slate")


def workload_booth():
    lots = []
    grades = ["pale", "amber", "porter", "pale"]
    seasons = ["keel", "lamb", "michaelmas", "keel"]
    for i in range(20):
        lots.append(
            _lot(
                "L{0:02d}".format(i),
                grade=grades[i % 4],
                moisture=4.0 + (i % 6) * 0.2,
                season=seasons[i % 4],
                quarters=3 + (i % 5),
                kiln_pass=i % 5,
                held=(i % 7 == 0),
                stage="bin",
            )
        )
    return _booth(lots)


def measure():
    import maltings.hearth as hearth_mod
    from maltings.shipment import compose

    original = hearth_mod.copy_folio
    box = {"n": 0}

    def wrapped(hearth, mark):
        box["n"] += 1
        return original(hearth, mark)

    booth = workload_booth()
    brief = Brief(
        buyer="Holt",
        grade="pale",
        moisture_lo=4.0,
        moisture_hi=5.2,
        quarters=12,
        season=None,
    )
    hearth_mod.copy_folio = wrapped
    try:
        compose(booth, brief)
    finally:
        hearth_mod.copy_folio = original
    return box["n"]


THRESHOLD = 2


def main():
    try:
        functional_gate()
    except Exception:
        print("FAIL(correctness)")
        sys.exit(1)

    observed = measure()
    print("observed={0} threshold={1}".format(observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
