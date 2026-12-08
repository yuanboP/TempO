import sys
import traceback


def fail_correctness(reason):
    print("FAIL(correctness)")
    sys.exit(0)


def main():
    try:
        from clewloft.yard import cloth_bill, cut_suit, cutting_tickets, preview_panel
        from clewloft.patterns import CROSSCUT, crosscut_main, radial_trysail, working_jib
        from clewloft.suit import Suit
    except Exception:
        traceback.print_exc()
        fail_correctness("import")

    try:
        empty = cutting_tickets(Suit(CROSSCUT))
        if empty != []:
            fail_correctness("empty")

        for builder in (working_jib, lambda: crosscut_main(4), lambda: radial_trysail(5)):
            suit = builder()
            tickets = cutting_tickets(suit)
            if not isinstance(tickets, list):
                fail_correctness("not-list")
            if len(tickets) != len(suit):
                fail_correctness("count")
            cuts = cut_suit(suit)
            bill = cloth_bill(suit)
            run_sum = 0
            weight_sum = 0
            for index, (ticket, cut) in enumerate(zip(tickets, cuts)):
                expected = preview_panel(suit, index)
                if ticket != expected:
                    fail_correctness("preview-mismatch")
                for key in (
                    "name",
                    "luff_mm",
                    "leech_mm",
                    "foot_mm",
                    "cloth_run_mm",
                    "weight_g",
                    "cloth",
                ):
                    if key not in ticket:
                        fail_correctness("key")
                if ticket["name"] != cut.name:
                    fail_correctness("name")
                if ticket["luff_mm"] != cut.luff_mm:
                    fail_correctness("luff")
                if ticket["leech_mm"] != cut.leech_mm:
                    fail_correctness("leech")
                if ticket["foot_mm"] != cut.foot_mm:
                    fail_correctness("foot")
                if ticket["cloth"] != suit.cloth.id:
                    fail_correctness("cloth")
                run_sum += ticket["cloth_run_mm"]
                weight_sum += ticket["weight_g"]
            if weight_sum != bill["weight_g"]:
                fail_correctness("weight-sum")
            if abs(run_sum - bill["metres"] * 1000) > 0.51:
                fail_correctness("run-sum")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("exception")

    import clewloft.lofting as lofting_mod

    original = lofting_mod.loft
    observed = [0]

    def wrapped(suit):
        observed[0] += 1
        return original(suit)

    for module in list(sys.modules.values()):
        if module is None:
            continue
        try:
            if getattr(module, "loft", None) is original:
                setattr(module, "loft", wrapped)
        except Exception:
            pass
    lofting_mod.loft = wrapped

    workload = radial_trysail(24)
    threshold = 4
    try:
        tickets = cutting_tickets(workload)
    except Exception:
        traceback.print_exc()
        fail_correctness("workload")
    if len(tickets) != 24:
        fail_correctness("workload-count")

    print("count=%d threshold=%d" % (observed[0], threshold))
    if observed[0] <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
