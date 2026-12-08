"""Grade a jointing_ticket patch. Run from the repository root."""

import sys
import traceback
import unittest


def _fail_correctness(reason=None):
    if reason:
        sys.stderr.write(reason + "\n")
    print("FAIL(correctness)")
    sys.exit(0)


def _dressed_run(piece):
    total = 0
    for stave in piece.staves:
        dressed = stave.bilge + 2 * stave.croze
        for sample in stave.grain:
            dressed += sample
        total += dressed - stave.shave
    for child in piece.parts:
        total += _dressed_run(child)
    return total


def _marks(piece):
    yield piece.mark
    for child in piece.parts:
        yield from _marks(child)


def _build_bush(prefix, depth, branch):
    from rivenloft.pieces import Piece, Stave

    if depth == 0:
        board = Stave(prefix + "s", bilge=9, croze=1, shave=1, grain=(1, 0))
        return Piece(prefix, "cluster", parts=[], staves=[board])
    kind = "cask" if prefix == "root" else "cant"
    parts = [
        _build_bush("%s.%d" % (prefix, i), depth - 1, branch)
        for i in range(branch)
    ]
    return Piece(prefix, kind, parts=parts, staves=[])


def _functional_gate():
    proc = unittest.TestLoader().discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(proc)
    if not result.wasSuccessful():
        _fail_correctness("existing tests failed")

    try:
        from rivenloft.catalog import sample_tun
        from rivenloft.raising import walk_pieces
        from rivenloft.tickets import jointing_ticket
    except Exception:
        traceback.print_exc()
        _fail_correctness("jointing_ticket could not be imported")

    try:
        tun = sample_tun()
        ticket = jointing_ticket(tun)
    except Exception:
        traceback.print_exc()
        _fail_correctness("jointing_ticket raised")

    if not isinstance(ticket, dict):
        _fail_correctness("jointing_ticket must return a dict")

    expected_marks = list(_marks(sample_tun()))
    if set(ticket.keys()) != set(expected_marks):
        _fail_correctness(
            "marks mismatch: got %r want %r" % (sorted(ticket), sorted(expected_marks))
        )

    fresh = sample_tun()
    want = {p.mark: _dressed_run(p) for p in walk_pieces(fresh)}
    for mark, run in want.items():
        if ticket[mark] != run:
            _fail_correctness(
                "run for %r: got %r want %r" % (mark, ticket[mark], run)
            )

    # Nested cask with a heading and an empty-cant-free cluster stack.
    from rivenloft.catalog import cant, cask, cluster, heading, stave

    keg = cask(
        "keg",
        [
            cant(
                "body",
                [
                    cluster(
                        "b1",
                        [
                            stave("s1", bilge=4, croze=1, shave=0, grain=(2,)),
                            stave("s2", bilge=3, croze=0, shave=1, grain=()),
                        ],
                    )
                ],
            ),
            heading("lid", [stave("h1", bilge=11, croze=2, shave=1, grain=(1, 1))]),
        ],
    )
    got = jointing_ticket(keg)
    twin = cask(
        "keg",
        [
            cant(
                "body",
                [
                    cluster(
                        "b1",
                        [
                            stave("s1", bilge=4, croze=1, shave=0, grain=(2,)),
                            stave("s2", bilge=3, croze=0, shave=1, grain=()),
                        ],
                    )
                ],
            ),
            heading("lid", [stave("h1", bilge=11, croze=2, shave=1, grain=(1, 1))]),
        ],
    )
    expect = {p.mark: _dressed_run(p) for p in walk_pieces(twin)}
    if got != expect:
        _fail_correctness("keg ticket %r != %r" % (got, expect))


def _efficiency_gate():
    import importlib
    import rivenloft.caliper as caliper
    import rivenloft.raising as raising
    import rivenloft.tickets as tickets

    original = caliper.caliper_stave
    count = [0]

    def wrapped(stave):
        count[0] += 1
        return original(stave)

    caliper.caliper_stave = wrapped
    importlib.reload(raising)
    importlib.reload(tickets)
    jointing_ticket = tickets.jointing_ticket

    bush = _build_bush("root", depth=5, branch=4)
    try:
        ticket = jointing_ticket(bush)
    except Exception:
        traceback.print_exc()
        _fail_correctness("jointing_ticket raised on workload")

    observed = count[0]
    threshold = 2500
    print("observed=%d threshold=%d" % (observed, threshold))

    if not isinstance(ticket, dict) or "root" not in ticket:
        _fail_correctness("workload ticket missing root")

    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


def main():
    _functional_gate()
    _efficiency_gate()


if __name__ == "__main__":
    main()
