#!/usr/bin/env python3
import sys
import traceback
import unittest

sys.path.insert(0, ".")


def fail_correctness(msg):
    print("FAIL(correctness)")
    sys.exit(0)


def functional_gate():
    try:
        suite = unittest.defaultTestLoader.discover("tests")
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
        if not result.wasSuccessful():
            fail_correctness("existing tests failed")
    except Exception:
        traceback.print_exc()
        fail_correctness("existing tests crashed")

    try:
        from peatworks.clamp import Clamp, chain_sods
        from peatworks.restack import preview_restack
        from peatworks.slip import Slip
        from peatworks.sod import Sod
    except Exception:
        traceback.print_exc()
        fail_correctness("import failed")

    try:
        empty = Clamp("empty")
        out = preview_restack(empty, [Slip(1, "A"), Slip(2, "B")])
        if out != [None, None]:
            fail_correctness("empty clamp")

        vacant = Clamp("vacant", chain_sods([Sod(1, "n", "X")]))
        if preview_restack(vacant, []) != []:
            fail_correctness("empty slips")

        a = Sod(2, "east", "E-A")
        b = Sod(2, "east", "E-B")
        c = Sod(2, "east", "E-C")
        d = Sod(3, "east", "E-A")
        clamp = Clamp("row", chain_sods([a, b, c, d]))
        lifts = clamp.lifts()
        unders = [lift.under for lift in lifts]
        sods = [lift.sod for lift in lifts]

        out = preview_restack(
            clamp,
            [
                Slip(1, "E-C"),
                Slip(2, "E-A"),
                Slip(3, "GONE"),
                Slip(4, "E-A"),
                Slip(5, "E-B"),
                Slip(6, "E-A"),
            ],
        )
        if out != [c, a, None, d, b, None]:
            fail_correctness("pairing mismatch: %r" % (out,))

        if clamp.lifts() != lifts:
            fail_correctness("lift objects changed")
        if [lift.under for lift in clamp.lifts()] != unders:
            fail_correctness("under links changed")
        if [lift.sod for lift in clamp.lifts()] != sods:
            fail_correctness("sods changed")
        if clamp.sods() != [a, b, c, d]:
            fail_correctness("sods reordered")
        if a.iron_brand() != "E-A" or d.iron_brand() != "E-A":
            fail_correctness("brands mutated")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("preview raised")


def measure():
    import peatworks.sod as sod_mod
    from peatworks.clamp import Clamp, chain_sods
    from peatworks.restack import preview_restack
    from peatworks.slip import Slip
    from peatworks.sod import Sod

    original = sod_mod.Sod.iron_brand
    observed = [0]

    def wrapped(self):
        observed[0] += 1
        return original(self)

    sod_mod.Sod.iron_brand = wrapped
    try:
        n = 80
        sods = [Sod(1, "bank", "B%03d" % i) for i in range(n)]
        clamp = Clamp("workload", chain_sods(sods))
        slips = [Slip(i, "B%03d" % i) for i in range(n - 1, -1, -1)]
        out = preview_restack(clamp, slips)
    except Exception:
        sod_mod.Sod.iron_brand = original
        traceback.print_exc()
        fail_correctness("workload raised")
    sod_mod.Sod.iron_brand = original
    if out != list(reversed(sods)):
        fail_correctness("workload pairing")
    return observed[0]


def main():
    functional_gate()
    count = measure()
    threshold = 400
    print("count=%d threshold=%d" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
