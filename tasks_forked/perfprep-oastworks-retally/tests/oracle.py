import sys
import traceback


def fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _pokes(n, kiln="east"):
    from oastworks.poke import Poke

    varieties = ["Fuggle", "Goldings", "Target", "Cascade", "Challenger"]
    out = []
    for i in range(n):
        out.append(Poke(varieties[i % len(varieties)], 8.0 + (i % 7) * 0.5, kiln, i + 1))
    return out


def _tickets(tallies, brewery="Hook Norton"):
    from oastworks.ticket import PocketTicket

    out = []
    for i, mark in enumerate(tallies):
        out.append(PocketTicket(mark, brewery, i + 1))
    return out


def run_functional():
    from oastworks.poke import Poke, read_tally
    from oastworks.retally import Retally, retally_tray
    from oastworks.ticket import PocketTicket
    from oastworks.tray import CoolingTray

    a = Poke("Fuggle", 11.0, "east", 1)
    b = Poke("Goldings", 9.0, "east", 2)
    c = Poke("Target", 8.0, "west", 3)
    tray = CoolingTray([a, b, c], bay="north")
    original = list(tray.pokes)

    t_b = PocketTicket("east/002", "Hook Norton", 10)
    t_miss = PocketTicket("south/009", "Hook Norton", 11)
    t_a = PocketTicket("east/001", "Hook Norton", 12)
    t_dup = PocketTicket("east/002", "Hook Norton", 13)

    result = retally_tray(tray, [t_b, t_miss, t_a, t_dup])
    if not hasattr(result, "bound") or not hasattr(result, "fresh") or not hasattr(result, "released"):
        raise AssertionError("missing fields")
    if tray.pokes != original:
        raise AssertionError("tray mutated")
    if result.bound != [(b, t_b), (a, t_a)]:
        raise AssertionError("bound mismatch: %r" % (result.bound,))
    if result.fresh != [t_miss, t_dup]:
        raise AssertionError("fresh mismatch: %r" % (result.fresh,))
    if result.released != [c]:
        raise AssertionError("released mismatch: %r" % (result.released,))

    empty = retally_tray(tray, [])
    if empty.bound != [] or empty.fresh != [] or empty.released != [a, b, c]:
        raise AssertionError("empty tickets mismatch")

    vacant = CoolingTray([])
    t_only = PocketTicket("east/001", "X", 1)
    none = retally_tray(vacant, [t_only])
    if none.bound != [] or none.fresh != [t_only] or none.released != []:
        raise AssertionError("empty tray mismatch")

    all_hit = retally_tray(tray, [PocketTicket(read_tally(p), "Y", i) for i, p in enumerate([a, b, c])])
    if [p for p, _ in all_hit.bound] != [a, b, c]:
        raise AssertionError("all-hit bound order")
    if all_hit.fresh != [] or all_hit.released != []:
        raise AssertionError("all-hit leftovers")

    none_hit = retally_tray(tray, [PocketTicket("zz/001", "Y", 1), PocketTicket("zz/002", "Y", 2)])
    if none_hit.bound != [] or len(none_hit.fresh) != 2 or none_hit.released != [a, b, c]:
        raise AssertionError("none-hit mismatch")

    if not isinstance(result, Retally) and type(result).__name__ != "Retally":
        raise AssertionError("result type")


def run_workload():
    import oastworks.poke as poke_mod
    from oastworks.retally import retally_tray
    from oastworks.tray import CoolingTray

    n = 80
    pokes = _pokes(n)
    tray = CoolingTray(pokes)
    tickets = _tickets([p.tally for p in pokes])
    # Prime the slate the same way every other batch helper does.
    slate = tray.tally_slate()
    if len(slate) != n:
        raise AssertionError("slate size")

    orig = poke_mod.read_tally
    box = {"n": 0}

    def wrapped(poke):
        box["n"] += 1
        return orig(poke)

    poke_mod.read_tally = wrapped
    try:
        result = retally_tray(tray, tickets)
    finally:
        poke_mod.read_tally = orig

    if len(result.bound) != n or result.fresh != [] or result.released != []:
        raise AssertionError("workload result")
    for i, (poke, ticket) in enumerate(result.bound):
        if poke is not pokes[i] or ticket is not tickets[i]:
            raise AssertionError("workload pairing")
    return box["n"]


def main():
    try:
        from oastworks.retally import retally_tray  # noqa: F401
    except Exception:
        fail_correctness()

    try:
        run_functional()
    except Exception:
        traceback.print_exc()
        fail_correctness()

    try:
        observed = run_workload()
    except Exception:
        traceback.print_exc()
        fail_correctness()

    threshold = 250
    print("observed=%d threshold=%d" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
