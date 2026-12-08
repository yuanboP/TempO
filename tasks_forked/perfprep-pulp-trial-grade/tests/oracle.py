"""Grade a trial_cook patch.

Functional checks run first. compile_sheet is then wrapped on the module
objects that already import it, and the first trial_cook call is counted.
"""

from __future__ import annotations

import sys
import traceback
import unittest
from pathlib import Path

ROOT = Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

GUEST = """
name: guest-offset
fiber: spruce 0.40
fiber: pine 0.35
fiber: aspen 0.15
fiber: broke 0.10
freeness: 410
kappa: 36
moisture-max: 19.0
accept: north*
accept: east*
accept: west*
"""

NEWS = """
name: newsprint-48
fiber: spruce 0.55
fiber: balsam 0.25
fiber: broke 0.20
freeness: 340
kappa: 32
moisture-max: 18.5
accept: north*
accept: river*
"""

WORKLOAD = 24
THRESHOLD = 4


def _lot(i: int):
    from furnish.lots import ChipLot

    mills = ["north-decker", "east-chip", "west-yard", "south-pit", "north-bark"]
    moistures = [11.0, 13.5, 15.0, 17.2, 20.5]
    mixes = [
        {"spruce": 0.5, "pine": 0.3, "broke": 0.2},
        {"spruce": 0.4, "aspen": 0.4, "broke": 0.2},
        {"pine": 0.6, "balsam": 0.2, "broke": 0.2},
        {"spruce": 0.3, "pine": 0.3, "aspen": 0.3, "broke": 0.1},
    ]
    return ChipLot(
        lot_id="W%02d" % i,
        mill=mills[i % len(mills)],
        moisture=moistures[i % len(moistures)],
        species_mix=mixes[i % len(mixes)],
        brightness=56.0 + (i % 5),
        kappa=28.0 + (i % 7),
    )


def _fail_correctness() -> None:
    print("FAIL(correctness)")
    sys.exit(1)


def functional_gate() -> None:
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        _fail_correctness()

    from furnish.kitchen import Kitchen
    from furnish.sheets import cook_from_text

    kitchen = Kitchen()
    kitchen.register_grade("news", NEWS)
    before = kitchen.grades()
    before_news = kitchen.cook_lot("news", _lot(0))

    lots = [_lot(i) for i in range(8)]
    try:
        got = kitchen.trial_cook(GUEST, lots)
    except Exception:
        traceback.print_exc()
        _fail_correctness()

    if kitchen.grades() != before:
        _fail_correctness()
    if kitchen.cook_lot("news", _lot(0)) != before_news:
        _fail_correctness()
    if not isinstance(got, list) or len(got) != len(lots):
        _fail_correctness()
    expected = [cook_from_text(GUEST, lot) for lot in lots]
    if got != expected:
        _fail_correctness()
    if kitchen.trial_cook(GUEST, []) != []:
        _fail_correctness()


def count_first_use() -> int:
    import furnish.kitchen as kitchen_mod
    import furnish.sheets as sheets_mod

    from furnish.kitchen import Kitchen

    kitchen = Kitchen()
    kitchen.register_grade("news", NEWS)

    hits = {"n": 0}
    original = sheets_mod.compile_sheet

    def probe(*args, **kwargs):
        hits["n"] += 1
        return original(*args, **kwargs)

    sheets_mod.compile_sheet = probe
    if getattr(kitchen_mod, "compile_sheet", None) is not None:
        kitchen_mod.compile_sheet = probe

    lots = [_lot(i) for i in range(WORKLOAD)]
    kitchen.trial_cook(GUEST, lots)
    return hits["n"]


def main() -> None:
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        _fail_correctness()

    try:
        observed = count_first_use()
    except Exception:
        traceback.print_exc()
        _fail_correctness()

    print("observed=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
