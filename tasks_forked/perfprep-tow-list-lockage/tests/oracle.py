#!/usr/bin/env python3
"""Grade a pass_tow patch: correctness first, then flood_chamber count."""

import sys
import traceback
import unittest


THRESHOLD = 2
WORKLOAD = 12


def _fail_correctness(detail):
    print(detail)
    print("FAIL(correctness)")
    sys.exit(0)


def _run_existing_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests", top_level_dir=".")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
    return result.wasSuccessful()


def _functional_pass_tow():
    from canal.errors import (
        AlreadyLocked,
        CraftTooLong,
        CraftTooWide,
        DeepDraught,
        UnknownChamber,
    )
    from canal.lockage import pass_tow
    from canal.tables import standard_flight
    from canal.types import Craft, Tow
    from canal.yard import LockYard

    yard = LockYard(standard_flight())

    crafts = [
        Craft("c%d" % i, length=12.0, beam=3.2, draught=1.4) for i in range(6)
    ]
    tickets = pass_tow(yard, "rise-3", Tow("tow-a", crafts))
    if len(tickets) != 6:
        return "ticket count: %r" % (tickets,)
    if [t.craft_id for t in tickets] != [c.craft_id for c in crafts]:
        return "ticket order"
    if [t.chamber_id for t in tickets] != ["rise-3"] * 6:
        return "chamber on ticket"
    if any(t.rise != 2.8 for t in tickets):
        return "rise on ticket"
    if not all(c.locked for c in crafts):
        return "crafts not locked"

    empty = pass_tow(yard, "rise-3", Tow("empty", []))
    if empty != []:
        return "empty tow: %r" % (empty,)

    try:
        pass_tow(yard, "nope", Tow("x", [Craft("z", 8.0, 2.0, 0.5)]))
        return "missing UnknownChamber"
    except UnknownChamber:
        pass

    done = Craft("done", 10.0, 3.0, 1.0)
    done.locked = True
    try:
        pass_tow(yard, "rise-3", Tow("again", [done]))
        return "missing AlreadyLocked"
    except AlreadyLocked:
        pass

    deep = Craft("deep", 10.0, 3.0, 9.0)
    try:
        pass_tow(yard, "rise-3", Tow("d", [deep]))
        return "missing DeepDraught"
    except DeepDraught:
        pass
    if deep.locked:
        return "deep craft should stay unlocked"

    longc = Craft("long", 80.0, 3.0, 1.0)
    try:
        pass_tow(yard, "rise-3", Tow("l", [longc]))
        return "missing CraftTooLong"
    except CraftTooLong:
        pass

    wide = Craft("wide", 10.0, 20.0, 1.0)
    try:
        pass_tow(yard, "rise-3", Tow("w", [wide]))
        return "missing CraftTooWide"
    except CraftTooWide:
        pass

    first = Craft("ok", 10.0, 3.0, 1.0)
    second = Craft("no", 10.0, 3.0, 9.0)
    try:
        pass_tow(yard, "rise-3", Tow("part", [first, second]))
        return "partial tow should raise"
    except DeepDraught:
        if not first.locked:
            return "first craft of a partial tow should stay locked"
        if second.locked:
            return "faulting craft should stay unlocked"

    return None


def _patch_flood(count):
    import canal.chamber as chamber_mod
    import canal.lockage as lockage_mod
    import canal.yard as yard_mod

    real = chamber_mod.flood_chamber

    def wrapped(*args, **kwargs):
        count["n"] += 1
        return real(*args, **kwargs)

    chamber_mod.flood_chamber = wrapped
    if getattr(lockage_mod, "flood_chamber", None) is not None:
        lockage_mod.flood_chamber = wrapped
    if getattr(yard_mod, "flood_chamber", None) is not None:
        yard_mod.flood_chamber = wrapped
    return wrapped


def _measure():
    count = {"n": 0}
    _patch_flood(count)

    from canal.lockage import pass_tow
    from canal.tables import standard_flight
    from canal.types import Craft, Tow
    from canal.yard import LockYard

    yard = LockYard(standard_flight())
    crafts = [
        Craft("w%d" % i, length=11.0, beam=3.0, draught=1.2)
        for i in range(WORKLOAD)
    ]
    tickets = pass_tow(yard, "rise-3", Tow("work", crafts))
    if len(tickets) != WORKLOAD or not all(c.locked for c in crafts):
        return None, "workload did not lock the tow"
    return count["n"], None


def main():
    try:
        if not _run_existing_tests():
            _fail_correctness("existing tests failed")
    except Exception:
        _fail_correctness(traceback.format_exc())

    try:
        problem = _functional_pass_tow()
    except Exception:
        _fail_correctness(traceback.format_exc())
    if problem:
        _fail_correctness(problem)

    try:
        observed, problem = _measure()
    except Exception:
        _fail_correctness(traceback.format_exc())
    if problem:
        _fail_correctness(problem)

    print("observed=%s threshold=%s" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
