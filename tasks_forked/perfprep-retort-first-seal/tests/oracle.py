"""Grade first_seals: correctness first, then charge_seal call count."""
import sys
import unittest

THRESHOLD = 220


def fail_correctness(exc=None):
    if exc is not None:
        print(exc)
    print("FAIL(correctness)")
    sys.exit(0)


def make_charge(seam="NineFoot", heat=12, slack_bits=None):
    from gasworks.charge import Bed, Charge, CoalLot, DrawSlip, RetortFace

    if slack_bits is None:
        slack_bits = ["fines", "nut"]
    return Charge(
        RetortFace("B", 3, heat),
        CoalLot(seam, 16, 0.12, slack_bits),
        DrawSlip(4, "cherry", 2),
        [Bed("oxide-1", "lime", 8), Bed("oxide-2", "iron", 6)],
    )


def functional_gate():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise AssertionError("existing tests failed")

    from gasworks.yard import first_seals
    from gasworks.alike import seals_agree

    if first_seals([]) != []:
        raise AssertionError("empty train")

    a1 = make_charge(seam="A", heat=1)
    a2 = make_charge(seam="A", heat=1)
    b1 = make_charge(seam="B", heat=1)
    c1 = make_charge(seam="C", heat=2)
    a3 = make_charge(seam="A", heat=1)
    train = [a1, a2, b1, c1, a3]
    kept = first_seals(train)
    if len(kept) != 3:
        raise AssertionError("expected 3 kept, got %s" % len(kept))
    if kept[0] is not a1 or kept[1] is not b1 or kept[2] is not c1:
        raise AssertionError("first occurrence order")
    if train != [a1, a2, b1, c1, a3]:
        raise AssertionError("input mutated")

    same = [make_charge(seam="Z", heat=9) for _ in range(5)]
    only = first_seals(same)
    if len(only) != 1 or only[0] is not same[0]:
        raise AssertionError("all-same seal")

    distinct = [make_charge(seam="S%s" % i, heat=i) for i in range(8)]
    kept_all = first_seals(distinct)
    if kept_all != distinct:
        raise AssertionError("all-distinct seals")

    mixed = [
        make_charge(seam="P", heat=1),
        make_charge(seam="Q", heat=1),
        make_charge(seam="P", heat=1),
        make_charge(seam="Q", heat=1),
        make_charge(seam="R", heat=1),
    ]
    kept_m = first_seals(mixed)
    if [c.coal.seam for c in kept_m] != ["P", "Q", "R"]:
        raise AssertionError("mixed seams")
    if not seals_agree(kept_m[0], mixed[0]):
        raise AssertionError("seal agreement")


def measure():
    import gasworks.seal as seal_mod

    calls = {"n": 0}
    real = seal_mod.charge_seal

    def wrapped(charge):
        calls["n"] += 1
        return real(charge)

    seal_mod.charge_seal = wrapped
    try:
        from gasworks.yard import first_seals

        workload = [make_charge(seam="W%02d" % i, heat=i) for i in range(36)]
        kept = first_seals(workload)
        if len(kept) != 36:
            raise AssertionError("workload should keep all 36")
    finally:
        seal_mod.charge_seal = real
    return calls["n"]


def main():
    try:
        functional_gate()
    except Exception as exc:
        fail_correctness(exc)

    try:
        count = measure()
    except Exception as exc:
        fail_correctness(exc)

    print("count=%s threshold=%s" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
