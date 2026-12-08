#!/usr/bin/env python3
"""Grade a sack_tickets patch: correctness first, then post_book count."""

from __future__ import annotations

import importlib
import sys
import traceback


WORKLOAD = 12
THRESHOLD = 2


def _sample_book():
    from maltings.lots import BarleyLot, SteepBook

    return SteepBook(
        lot=BarleyLot(
            mark="OR-22",
            variety="maris otter",
            moisture=13.2,
            protein=9.4,
        ),
        wet_hours=50,
        air_rests=(8, 12),
        floor_days=5,
        kiln_curve=((12, 50), (8, 66), (4, 82)),
    )


def _expected_rows(stencils, book):
    from maltings import board

    posted = board.read_slate(board.post_book(book))
    rows = []
    for stencil in stencils:
        rows.append(
            {
                "stencil": stencil,
                "mark": posted.book.lot.mark,
                "variety": posted.book.lot.variety,
                "moisture": posted.book.lot.moisture,
                "protein": posted.book.lot.protein,
                "wet_hours": posted.book.wet_hours,
                "floor_days": posted.book.floor_days,
                "kiln_curve": posted.book.kiln_curve,
                "slate_hand": posted.hand,
            }
        )
    return rows


def _fail_correctness(reason: str) -> None:
    print(reason)
    print("FAIL(correctness)")
    sys.exit(0)


def functional_gate():
    try:
        from maltings import board
        from maltings import jobs
    except Exception as exc:
        _fail_correctness(f"import failed: {exc}")

    if not hasattr(jobs, "sack_tickets"):
        _fail_correctness("sack_tickets is missing")

    fn = jobs.sack_tickets
    book = _sample_book()
    keys = {
        "stencil",
        "mark",
        "variety",
        "moisture",
        "protein",
        "wet_hours",
        "floor_days",
        "kiln_curve",
        "slate_hand",
    }

    try:
        board.reset()
        empty = fn([], book)
        if empty != []:
            _fail_correctness(f"empty stencils should be [] , got {empty!r}")

        board.reset()
        one = fn(["SOLO"], book)
        want_one = _expected_rows(["SOLO"], book)
        if one != want_one:
            _fail_correctness(f"single ticket mismatch: {one!r} != {want_one!r}")

        board.reset()
        stencils = ["A/01", "A/02", "B/07"]
        got = fn(stencils, book)
        want = _expected_rows(stencils, book)
        if not isinstance(got, list) or len(got) != 3:
            _fail_correctness(f"expected 3 tickets, got {got!r}")
        for row in got:
            if set(row) != keys:
                _fail_correctness(f"keys {set(row)} != {keys}")
        if got != want:
            _fail_correctness(f"ticket mismatch: {got!r} != {want!r}")
    except SystemExit:
        raise
    except Exception:
        _fail_correctness(traceback.format_exc())


def _rebind(orig, wrapped):
    import sys as _sys

    for mod in list(_sys.modules.values()):
        if mod is None:
            continue
        try:
            if getattr(mod, "post_book", None) is orig:
                setattr(mod, "post_book", wrapped)
        except Exception:
            continue


def measure():
    from maltings import board
    from maltings import jobs

    orig = board.post_book
    count = [0]

    def wrapped(*args, **kwargs):
        count[0] += 1
        return orig(*args, **kwargs)

    board.post_book = wrapped
    _rebind(orig, wrapped)

    board.reset()
    book = _sample_book()
    stencils = [f"W{n:02d}" for n in range(WORKLOAD)]
    jobs.sack_tickets(stencils, book)
    return count[0]


def main():
    sys.path.insert(0, ".")
    for name in list(sys.modules):
        if name == "maltings" or name.startswith("maltings."):
            del sys.modules[name]

    functional_gate()

    for name in list(sys.modules):
        if name == "maltings" or name.startswith("maltings."):
            del sys.modules[name]
    importlib.invalidate_caches()

    observed = measure()
    print(f"posts={observed} threshold={THRESHOLD}")
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
