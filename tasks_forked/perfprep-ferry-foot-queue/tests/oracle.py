#!/usr/bin/env python3
"""Grade issue_foot_queue: correctness first, then send_to_skipper count."""
import sys
import unittest


THRESHOLD = 2
WORKLOAD = 12


def _fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _feature_tests():
    from ferrysheet.errors import Refusal
    from ferrysheet.office import FerryOffice, issue_chit, issue_foot_queue
    from ferrysheet.passenger import Passenger, WalkOn

    office = FerryOffice("harbour-isle")
    gate = [
        WalkOn(Passenger("Ada Marsh", "adult"), arrived_at=1, has_cycle=False),
        WalkOn(Passenger("Ned Pike", "elder"), arrived_at=2, has_cycle=True),
        WalkOn(Passenger("Tom Reed", "child"), arrived_at=3, has_cycle=False),
    ]
    chits = issue_foot_queue(office, gate)
    if [c.name for c in chits] != ["Ada Marsh", "Ned Pike", "Tom Reed"]:
        raise AssertionError("gate order")
    if chits[0].fare != 240 or chits[1].fare != 240 or chits[2].fare != 120:
        raise AssertionError("fares")
    if not chits[1].cycle or chits[0].cycle:
        raise AssertionError("cycle flags")
    if office.boarded != {"Ada Marsh", "Ned Pike", "Tom Reed"}:
        raise AssertionError("boarded set")

    empty = issue_foot_queue(FerryOffice("isle-harbour"), [])
    if empty != []:
        raise AssertionError("empty gate")

    office2 = FerryOffice("harbour-croft")
    issue_chit(office2, Passenger("Ada Marsh", "adult"))
    mixed = issue_foot_queue(
        office2,
        [
            WalkOn(Passenger("Ada Marsh", "adult"), arrived_at=1),
            WalkOn(Passenger("Bess Cole", "infant"), arrived_at=2),
        ],
    )
    if [c.name for c in mixed] != ["Bess Cole"]:
        raise AssertionError("already boarded skipped")
    if mixed[0].fare != 0:
        raise AssertionError("infant fare")

    office3 = FerryOffice("croft-harbour")
    try:
        issue_foot_queue(
            office3, [WalkOn(Passenger("  ", "adult"), arrived_at=1)]
        )
        raise AssertionError("blank name must refuse")
    except Refusal:
        pass

    try:
        issue_foot_queue(
            office3,
            [WalkOn(Passenger("Ivy Dunn", "sailor"), arrived_at=1)],
        )
        raise AssertionError("unknown class must refuse")
    except Refusal:
        pass


def main():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        _fail_correctness()

    try:
        from ferrysheet.office import issue_foot_queue  # noqa: F401
        _feature_tests()
    except Exception:
        _fail_correctness()

    import ferrysheet.sheet as sheet_mod

    original = sheet_mod.send_to_skipper
    observed = {"n": 0}

    def wrapped(*args, **kwargs):
        observed["n"] += 1
        return original(*args, **kwargs)

    sheet_mod.send_to_skipper = wrapped

    from ferrysheet.office import FerryOffice, issue_foot_queue
    from ferrysheet.passenger import Passenger, WalkOn

    office = FerryOffice("harbour-isle")
    walkons = [
        WalkOn(
            Passenger("P%02d" % i, "adult"),
            arrived_at=i,
            has_cycle=(i % 3 == 0),
        )
        for i in range(WORKLOAD)
    ]
    try:
        chits = issue_foot_queue(office, walkons)
    except Exception:
        _fail_correctness()

    if chits is None or len(chits) != WORKLOAD:
        _fail_correctness()
    if [c.name for c in chits] != ["P%02d" % i for i in range(WORKLOAD)]:
        _fail_correctness()

    count = observed["n"]
    print("count=%d threshold=%d" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
