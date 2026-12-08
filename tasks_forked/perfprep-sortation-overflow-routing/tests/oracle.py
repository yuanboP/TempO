import io
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 40


def verdict(tag):
    print(tag)
    raise SystemExit(0)


def gate():
    from sortation.lanes import Lane
    from sortation.parcels import Parcel
    from sortation.plan import Plan, OverflowRule
    from sortation.router import Router

    def p(code):
        return Parcel(code, 100, 3)

    # overflow places a parcel on a lane whose own pattern does not name it
    plan = Plan([Lane("A", "NW/##/*", 5), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("ZZ/44/TRAY")) == "B", "overflow rule ignored"
    assert r.tally() == {"A": 0, "B": 1}, "overflow booking not tallied"
    assert r.rejected == 0, "overflow placement counted as rejected"

    # direct lanes still win over the table
    plan = Plan([Lane("A", "NW/##/*", 5), Lane("B", "SE/##/*", 5)],
                [OverflowRule("NW/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("NW/44/TRAY")) == "A", "direct lane no longer preferred"

    # first matching rule in order wins
    plan = Plan([Lane("A", "NW/##/*", 5), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "B"), OverflowRule("**", "A")])
    r = Router(plan)
    assert r.dispatch(p("ZZ/44/TRAY")) == "B", "rule order not honoured"
    assert r.dispatch(p("QQ/44/TRAY")) == "A", "later rule not reached"

    # a full lane does not stop the walk
    plan = Plan([Lane("A", "NW/##/*", 1), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "A"), OverflowRule("ZZ/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("NW/01/TRAY")) == "A"
    assert r.dispatch(p("ZZ/01/TRAY")) == "B", "full overflow lane not skipped"

    # an out of service lane does not stop the walk
    plan = Plan([Lane("A", "NW/##/*", 5, False), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "A"), OverflowRule("ZZ/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("ZZ/01/TRAY")) == "B", "closed overflow lane not skipped"

    # nothing matches -> rejected, as before
    plan = Plan([Lane("A", "NW/##/*", 5)], [OverflowRule("ZZ/**", "A")])
    r = Router(plan)
    assert r.dispatch(p("QQ/01/TRAY")) is None, "unplaceable parcel not rejected"
    assert r.rejected == 1, "rejected tally not kept"

    # the repository suite
    suite = unittest.TestLoader().discover(".")
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    if not result.wasSuccessful():
        raise AssertionError("existing tests fail")


try:
    gate()
except Exception as exc:
    print("gate: %s" % (exc,))
    verdict("FAIL(correctness)")

import sortation.masks as masks
from sortation.parcels import Parcel
from sortation.plan import Plan
from sortation.router import Router

CONFIG = {
    "lanes": [
        {"id": "L1", "pattern": "NW/##/{BULK|SACK}", "capacity": 5000},
        {"id": "L2", "pattern": "NE/##/*", "capacity": 5000},
        {"id": "L3", "pattern": "SW/##/{BULK|TRAY}", "capacity": 5000},
        {"id": "L4", "pattern": "SE/##/TRAY", "capacity": 5000},
        {"id": "L5", "pattern": "EX/**", "capacity": 5000},
        {"id": "L6", "pattern": "RT/##/*", "capacity": 5000, "in_service": False},
    ],
    "overflow": [
        {"pattern": "NW/**", "lane": "L1"},
        {"pattern": "NE/**", "lane": "L2"},
        {"pattern": "SW/**", "lane": "L3"},
        {"pattern": "SE/**", "lane": "L4"},
        {"pattern": "RT/**", "lane": "L6"},
        {"pattern": "EX/**", "lane": "L5"},
        {"pattern": "HZ/##/{BULK|TRAY|SACK}", "lane": "L5"},
        {"pattern": "**", "lane": "L5"},
    ],
}

KINDS = ["BULK", "TRAY", "SACK"]
WORKLOAD = [Parcel("HZ/%02d/%s" % (i % 100, KINDS[i % 3]), 100 + i, i % 5)
            for i in range(300)]

plan = Plan.from_config(CONFIG)

seen = {"n": 0}
original = masks.compile_mask


def counting(pattern):
    seen["n"] += 1
    return original(pattern)


for module in list(sys.modules.values()):
    try:
        if getattr(module, "compile_mask", None) is original:
            setattr(module, "compile_mask", counting)
    except Exception:
        pass
masks.compile_mask = counting

router = Router(plan)
lanes = router.run(WORKLOAD)
observed = seen["n"]

masks.compile_mask = original
for module in list(sys.modules.values()):
    try:
        if getattr(module, "compile_mask", None) is counting:
            setattr(module, "compile_mask", original)
    except Exception:
        pass

if any(lane != "L5" for lane in lanes) or len(lanes) != len(WORKLOAD):
    print("workload routed to %r" % (sorted(set(lanes)),))
    verdict("FAIL(correctness)")

print("mask compilations during workload: %d (threshold %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
