import sys


def _almost(a, b):
    return abs(float(a) - float(b)) < 1e-9


def _fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _check_ticket(ticket, node, parent_run, yarn_run):
    expected = yarn_run(node)
    if not isinstance(ticket, dict):
        return False
    if ticket.get("mark") != node.mark:
        return False
    if not _almost(ticket.get("fathoms", object()), expected):
        return False
    if parent_run is None:
        if not _almost(ticket.get("share", object()), 1.0):
            return False
    elif parent_run:
        if not _almost(ticket.get("share", object()), expected / parent_run):
            return False
    else:
        if not _almost(ticket.get("share", object()), 0.0):
            return False
    children = ticket.get("children")
    parts = list(node.parts)
    if not isinstance(children, list) or len(children) != len(parts):
        return False
    for child_ticket, part in zip(children, parts):
        if not _check_ticket(child_ticket, part, expected, yarn_run):
            return False
    return True


def _functional_gate():
    try:
        from ropewalk.builders import cable_laid, three_strand_hawser, yarn
        from ropewalk.hemp import yarn_run
        from ropewalk.lay import Lay
        from ropewalk.marks import Bundle
        from ropewalk.tickets import serving_ticket
    except Exception:
        _fail_correctness()

    try:
        cases = []

        solo = yarn("solo", 12, ply=3)
        cases.append(Lay(solo))

        empty = Bundle(mark="empty", parts=(), kind="strand")
        cases.append(Lay(empty, walk_id="E"))

        h = three_strand_hawser("H", fathoms=7, ply=2)
        cases.append(Lay(h, walk_id="W"))

        c = cable_laid("Cab", fathoms=3, ply=1)
        cases.append(Lay(c, walk_id="N"))

        uneven = Bundle(
            mark="U",
            kind="hawser",
            parts=(
                Bundle(
                    mark="U.s0",
                    kind="strand",
                    parts=(yarn("U.s0.y0", 10, 1), yarn("U.s0.y1", 5, 2)),
                ),
                Bundle(
                    mark="U.s1",
                    kind="strand",
                    parts=(yarn("U.s1.y0", 4, 4),),
                ),
            ),
        )
        cases.append(Lay(uneven))

        zero_child = Bundle(
            mark="Z",
            kind="strand",
            parts=(yarn("Z.a", 0, 1), yarn("Z.b", 8, 1)),
        )
        cases.append(Lay(zero_child))

        for lay in cases:
            ticket = serving_ticket(lay)
            if not _almost(ticket["fathoms"], lay.yarn_run()):
                _fail_correctness()
            if not _check_ticket(ticket, lay.root, None, yarn_run):
                _fail_correctness()
    except Exception:
        _fail_correctness()


def _workload_root():
    from ropewalk.marks import Bundle, Yarn

    def bush(prefix, depth, breadth):
        if depth == 0:
            return Yarn(mark=prefix, fathoms=1.0, ply=1)
        kind = {1: "strand", 2: "hawser"}.get(depth, "cable")
        parts = tuple(
            bush("%s.%d" % (prefix, i), depth - 1, breadth) for i in range(breadth)
        )
        return Bundle(mark=prefix, parts=parts, kind=kind)

    return bush("W", 5, 2)


def main():
    _functional_gate()

    from ropewalk.lay import Lay
    from ropewalk.tickets import serving_ticket
    import ropewalk.hemp as hemp

    lay = Lay(_workload_root(), walk_id="LOAD")

    original = hemp.tally_yarn
    observed = [0]

    def wrapped(yarn):
        observed[0] += 1
        return original(yarn)

    hemp.tally_yarn = wrapped
    try:
        serving_ticket(lay)
    except Exception:
        hemp.tally_yarn = original
        _fail_correctness()
    hemp.tally_yarn = original

    count = observed[0]
    threshold = 16
    print("count=%s threshold=%s" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
