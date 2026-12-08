"""Grading script: functional gate first, then count file_blank on the new method."""
import traceback

THRESHOLD = 3
WORKLOAD = 15


def expected_kerf(bilge, depth):
    teeth = [(i * 7 + bilge) % 13 for i in range(bilge)]
    return (sum(teeth) % 17) + depth


def fail_correctness(reason):
    print(reason)
    print("FAIL(correctness)")
    raise SystemExit(0)


def functional_gate():
    from cooperage import Cooperage, Cask, Groove
    from cooperage.catalogue import house_cask

    if not hasattr(Cooperage, "croze_firkin"):
        fail_correctness("missing croze_firkin")

    coop = Cooperage()
    cask = house_cask("firkin")
    try:
        groove = coop.croze_firkin(cask)
    except Exception:
        traceback.print_exc()
        fail_correctness("croze_firkin raised")

    if not isinstance(groove, Groove):
        fail_correctness("not a Groove")

    depth = cask.stave_thickness - 2
    want = Groove(
        radius=cask.inner_diameter // 2,
        depth=depth,
        chime_inset=18,
        stave_count=cask.stave_count,
        kerf=expected_kerf(cask.bilge, depth),
    )
    if groove != want:
        print("got", groove)
        print("want", want)
        fail_correctness("groove fields")

    thin = Cask(
        kind="firkin",
        bilge=340,
        inner_diameter=310,
        stave_thickness=2,
        stave_count=10,
    )
    thin_groove = Cooperage().croze_firkin(thin)
    if thin_groove.depth != 1:
        fail_correctness("minimum depth")
    if thin_groove.kerf != expected_kerf(340, 1):
        fail_correctness("thin kerf")

    varied = Cask(
        kind="firkin",
        bilge=340,
        inner_diameter=322,
        stave_thickness=20,
        stave_count=11,
    )
    vg = Cooperage().croze_firkin(varied)
    if vg.radius != 161 or vg.depth != 18 or vg.stave_count != 11:
        fail_correctness("varied cask")
    if vg.kerf != expected_kerf(340, 18):
        fail_correctness("varied kerf")

    try:
        Cooperage().croze_firkin(house_cask("barrel"))
        fail_correctness("accepted non-firkin")
    except ValueError:
        pass
    except Exception:
        traceback.print_exc()
        fail_correctness("wrong exception for kind")

    few = Cask(
        kind="firkin",
        bilge=340,
        inner_diameter=310,
        stave_thickness=16,
        stave_count=7,
    )
    try:
        Cooperage().croze_firkin(few)
        fail_correctness("accepted too few staves")
    except ValueError:
        pass
    except Exception:
        traceback.print_exc()
        fail_correctness("wrong exception for staves")

    coop2 = Cooperage()
    g1 = coop2.croze_firkin(house_cask("firkin"))
    g2 = coop2.croze_firkin(house_cask("firkin"))
    if g1 != g2:
        fail_correctness("repeated cuts diverged")


def count_workload():
    import cooperage.jig as jig_mod
    from cooperage import Cooperage, Cask

    real = jig_mod.file_blank
    n = {"calls": 0}

    def wrapped(bilge):
        n["calls"] += 1
        return real(bilge)

    jig_mod.file_blank = wrapped

    coop = Cooperage()
    cask = Cask(
        kind="firkin",
        bilge=340,
        inner_diameter=310,
        stave_thickness=16,
        stave_count=10,
    )
    for _ in range(WORKLOAD):
        groove = coop.croze_firkin(cask)
        if groove.chime_inset != 18:
            fail_correctness("workload groove")

    return n["calls"]


def main():
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("functional gate crashed")

    try:
        observed = count_workload()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("workload crashed")

    print("file_blank_calls=%s threshold=%s" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
