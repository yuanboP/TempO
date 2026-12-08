import os
import sys

sys.path.insert(0, os.getcwd())


def fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def slip(cask_no, cellar="west", aisle="A", gallons=120, wet=24):
    return {
        "cellar": cellar,
        "aisle": aisle,
        "cask_no": cask_no,
        "stated_gallons": gallons,
        "wet_inches": wet,
    }


def functional_gate():
    try:
        from caskhall import BadSlip, UnknownCellar, gauge_warrant
        from caskhall.desk import Desk
        from caskhall.marks import DEFAULT_EXCISE
        from caskhall.slips import Dip
    except Exception:
        return False

    try:
        empty = gauge_warrant([])
        if empty != []:
            return False

        one = gauge_warrant([slip(1)])
        if len(one) != 1 or not isinstance(one[0], Dip):
            return False
        if one[0].cask_no != 1:
            return False
        if one[0].excise_mark != DEFAULT_EXCISE:
            return False
        if one[0].remaining_gallons != 60.0:
            return False

        desk = Desk()
        desk.bind_excise(DEFAULT_EXCISE)
        slips = [slip(10 + i, wet=12 + i) for i in range(5)]
        got = gauge_warrant(slips)
        want = [desk.dip(s) for s in slips]
        if got != want:
            return False

        mixed = gauge_warrant(
            [
                slip(1, "west", "A"),
                slip(2, "east", "K"),
                slip(3, "vault", "M"),
            ]
        )
        if [d.cellar for d in mixed] != ["west", "east", "vault"]:
            return False
        if [d.cask_no for d in mixed] != [1, 2, 3]:
            return False

        try:
            gauge_warrant([slip(1, cellar="north")])
            return False
        except UnknownCellar:
            pass

        try:
            gauge_warrant([{"cellar": "west"}])
            return False
        except BadSlip:
            pass

        try:
            gauge_warrant([slip(0)])
            return False
        except BadSlip:
            pass
    except Exception:
        return False
    return True


def count_workload():
    import caskhall.rod as rod_mod

    orig = rod_mod.UllageRod.__init__
    box = {"n": 0}

    def wrapped(self, *args, **kwargs):
        box["n"] += 1
        return orig(self, *args, **kwargs)

    rod_mod.UllageRod.__init__ = wrapped

    from caskhall import gauge_warrant

    workload = [
        slip(100 + i, cellar="west", aisle="B", gallons=110, wet=22)
        for i in range(20)
    ]
    result = gauge_warrant(workload)
    if len(result) != 20:
        raise AssertionError("workload length")
    return box["n"]


def main():
    if not functional_gate():
        fail_correctness()

    try:
        observed = count_workload()
    except Exception:
        fail_correctness()

    threshold = 4
    print("observed=%s threshold=%s" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
