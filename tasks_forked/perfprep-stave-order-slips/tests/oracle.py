"""Grade apply_order_slips: correctness first, then walk count."""

import sys
import traceback


def _fail_correctness():
    print("FAIL(correctness)")
    raise SystemExit(0)


def _verdict(count, threshold):
    print("count=%s threshold=%s" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")
    raise SystemExit(0)


def _small_loft():
    from crozeloft.billet import Billet
    from crozeloft.croze import Croze
    from crozeloft.loft import Loft

    b1 = Billet(Croze("alder", (0, 8)), "chestnut", 1, 34)
    b2 = Billet(Croze("elm", (4, 2, 9)), "acacia", 2, 40)
    b3 = Billet(Croze("oak", (1, 1, 3)), "white-oak", 3, 36)
    return Loft([b1, b2, b3]), b1, b2, b3


def _functional_gate():
    try:
        from crozeloft.croze import brand_legend
        from crozeloft.slips import Fill, UnknownBrand, apply_order_slips, check_count
    except Exception:
        traceback.print_exc()
        _fail_correctness()

    try:
        loft, b1, b2, b3 = _small_loft()
        l1 = brand_legend(b1.croze)
        l2 = brand_legend(b2.croze)
        l3 = brand_legend(b3.croze)

        got = apply_order_slips(loft, [{l2: 3, l1: 1}])
        if len(got) != 1 or len(got[0]) != 2:
            _fail_correctness()
        f0, f1 = got[0]
        if not isinstance(f0, Fill) or f0.billet is not b2 or f0.count != 3:
            _fail_correctness()
        if f1.billet is not b1 or f1.count != 1:
            _fail_correctness()

        empty = apply_order_slips(loft, [{}])
        if empty != [[]]:
            _fail_correctness()
        none = apply_order_slips(loft, [])
        if none != []:
            _fail_correctness()

        two = apply_order_slips(loft, [{l3: 2}, {l1: 4, l3: 5}])
        if two[0][0].billet is not b3 or two[0][0].count != 2:
            _fail_correctness()
        if two[1][0].billet is not b1 or two[1][1].billet is not b3:
            _fail_correctness()
        if two[1][0].count != 4 or two[1][1].count != 5:
            _fail_correctness()

        try:
            apply_order_slips(loft, [{"nope/xxxx": 1}])
        except UnknownBrand as err:
            if err.args[0] != "nope/xxxx":
                _fail_correctness()
        else:
            _fail_correctness()

        try:
            apply_order_slips(loft, [{l1: 0}])
        except ValueError:
            pass
        else:
            _fail_correctness()

        if check_count(2) != 2:
            _fail_correctness()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        _fail_correctness()


def _install_counter():
    import crozeloft.loft as loft_mod

    orig = loft_mod.each_housed
    box = {"n": 0}

    def wrapped(loft):
        box["n"] += 1
        return orig(loft)

    for _name, mod in list(sys.modules.items()):
        if mod is None:
            continue
        if getattr(mod, "each_housed", None) is orig:
            setattr(mod, "each_housed", wrapped)
    loft_mod.each_housed = wrapped
    return box


def _workload():
    from crozeloft.billet import Billet, GRADES
    from crozeloft.croze import Croze, brand_legend
    from crozeloft.loft import Loft
    from crozeloft.slips import apply_order_slips

    mills = ("alder", "elm", "oak", "ash", "yew", "beech", "lime", "horn")
    billets = []
    pocket = 0
    for mill in mills:
        for a in range(5):
            bites = (a, (a * 3 + 1) % 10, (a * 7 + 2) % 10)
            grade = GRADES[pocket % len(GRADES)]
            billets.append(
                Billet(
                    croze=Croze(mill, bites),
                    grade=grade,
                    pocket=pocket,
                    length_in=30 + (pocket % 11),
                )
            )
            pocket += 1
    loft = Loft(billets)
    legends = [brand_legend(b.croze) for b in billets]
    slips = []
    for i in range(15):
        slip = {}
        for j in range(8):
            slip[legends[(i * 3 + j) % len(legends)]] = 1 + ((i + j) % 5)
        slips.append(slip)
    return apply_order_slips(loft, slips), loft, slips


def main():
    _functional_gate()
    box = _install_counter()
    try:
        filled, loft, slips = _workload()
    except Exception:
        traceback.print_exc()
        _fail_correctness()
    if len(filled) != len(slips):
        _fail_correctness()
    threshold = 5
    _verdict(box["n"], threshold)


if __name__ == "__main__":
    main()
