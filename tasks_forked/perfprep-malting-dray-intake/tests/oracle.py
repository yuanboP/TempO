#!/usr/bin/env python3
"""Grade a fill_from_dray patch: behaviour first, then enter_steep count."""

from __future__ import annotations

import sys
import traceback
import unittest


def _fail_correctness(detail: str = "") -> None:
    if detail:
        print(detail)
    print("FAIL(correctness)")
    sys.exit(0)


def _sack(ticket, maltster="Gurney", stones=16.0, moisture=13.5, variety="Chevallier"):
    from malting.barley import Sack

    return Sack(
        ticket=ticket,
        maltster=maltster,
        stones=stones,
        moisture=moisture,
        variety=variety,
    )


def _house():
    from malting.house import MaltHouse

    return MaltHouse(["east", "west"], ["Gurney", "Paget"])


def functional_gate() -> None:
    loader = unittest.TestLoader()
    suite = loader.discover("tests", top_level_dir=".")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        _fail_correctness("existing tests failed")

    from malting.barley import Dray
    from malting.errors import LightSack, UnknownCistern, UnknownMaltster
    from malting.house import MaltHouse

    h = _house()
    if not hasattr(h, "fill_from_dray"):
        _fail_correctness("MaltHouse.fill_from_dray is missing")

    sacks = tuple(
        _sack(
            f"d{i}",
            maltster="Gurney" if i % 2 == 0 else "Paget",
            stones=12 + (i % 5),
            moisture=12.0 + (i % 4),
            variety="Otter" if i % 3 else "Chevallier",
        )
        for i in range(8)
    )
    note = h.fill_from_dray(Dray(haulier="Crisp", maltster="Gurney", sacks=sacks), "west")
    tickets = [slip.ticket for slip in note.slips]
    if tickets != [f"d{i}" for i in range(8)]:
        _fail_correctness(f"slips out of order: {tickets}")
    if any(slip.cistern != "west" for slip in note.slips):
        _fail_correctness("slip cistern mismatch")
    for s in sacks:
        held = h.held(s.ticket)
        if held is not s:
            _fail_correctness(f"held({s.ticket!r}) did not return the sack")

    empty_h = _house()
    empty = empty_h.fill_from_dray(
        Dray(haulier="Crisp", maltster="Gurney", sacks=()), "east"
    )
    if tuple(empty.slips) != ():
        _fail_correctness("empty dray must return an empty note")
    if empty_h.clerk.steeps != ():
        _fail_correctness("empty dray must leave the clerk unchanged")

    with _expect(UnknownCistern):
        _house().fill_from_dray(
            Dray(haulier="Crisp", maltster="Gurney", sacks=(_sack("x"),)), "north"
        )
    with _expect(UnknownMaltster):
        _house().fill_from_dray(
            Dray(haulier="Crisp", maltster="Fowler", sacks=()), "east"
        )
    with _expect(UnknownMaltster):
        _house().fill_from_dray(
            Dray(
                haulier="Crisp",
                maltster="Gurney",
                sacks=(_sack("x", maltster="Fowler"),),
            ),
            "east",
        )
    with _expect(LightSack):
        _house().fill_from_dray(
            Dray(haulier="Crisp", maltster="Gurney", sacks=(_sack("x", stones=0),)),
            "east",
        )


class _expect:
    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            _fail_correctness(f"expected {self.exc.__name__}")
        if not issubclass(exc_type, self.exc):
            return False
        return True


def measure() -> int:
    import malting.steep as steep_mod

    original = steep_mod.enter_steep
    seen = [0]

    def wrapped(*args, **kwargs):
        seen[0] += 1
        return original(*args, **kwargs)

    steep_mod.enter_steep = wrapped
    try:
        from malting.barley import Dray

        h = _house()
        load = tuple(_sack(f"w{i}") for i in range(30))
        h.fill_from_dray(Dray(haulier="Crisp", maltster="Gurney", sacks=load), "east")
        if [h.held(f"w{i}").ticket for i in range(30)] != [f"w{i}" for i in range(30)]:
            _fail_correctness("workload did not hold every sack")
        return seen[0]
    finally:
        steep_mod.enter_steep = original


def main() -> None:
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        _fail_correctness("functional gate raised")

    observed = measure()
    threshold = 4
    print(f"observed={observed} threshold={threshold}")
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
