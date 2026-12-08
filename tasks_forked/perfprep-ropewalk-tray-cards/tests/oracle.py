import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 120


def fail_correctness(detail=""):
    if detail:
        print(detail, file=sys.stderr)
    print("FAIL(correctness)")
    sys.exit(0)


def check_functional():
    from ropewalk.errors import UnknownMark
    from ropewalk.plan import LayPlan
    from ropewalk.spindle import Spindle
    from ropewalk.strand import Strand
    from ropewalk.blend import card_trays

    heart = Strand("heart-yarn", "Z", 3, heart=True)
    shroud = Strand("shroud", "S", 5, tarred=True)
    serving = Strand("serving", "S", 2)
    plan = LayPlan(
        [
            Spindle("H-1", heart, 4, hook="closed"),
            Spindle("H-1b", heart, 4),
            Spindle("S-3", shroud, 7),
            Spindle("S-4", shroud, 7, hook="closed"),
            Spindle("V-9", serving, 2),
        ]
    )

    cards = card_trays(
        plan,
        [
            {"S-3": 2.5, "V-9": 1.0},
            {"H-1": 3.0, "H-1b": 1.5, "S-4": 4.0},
            {},
        ],
    )
    if len(cards) != 3:
        raise AssertionError("expected one card per tray, got %r" % (cards,))
    if cards[0] != {"shroud": 2.5, "serving": 1.0}:
        raise AssertionError("first card mismatch: %r" % (cards[0],))
    if cards[1]["heart-yarn"] != 4.5:
        raise AssertionError("shared strand key should add weights: %r" % (cards[1],))
    if cards[1]["shroud"] != 4.0:
        raise AssertionError("second card shroud mismatch: %r" % (cards[1],))
    if cards[2] != {}:
        raise AssertionError("empty tray should be empty card: %r" % (cards[2],))

    empty = card_trays(plan, [])
    if empty != []:
        raise AssertionError("empty trays should be empty list: %r" % (empty,))

    try:
        card_trays(plan, [{"NOPE": 1.0}])
    except UnknownMark as exc:
        if getattr(exc, "mark", None) != "NOPE":
            raise AssertionError("UnknownMark.mark should be the missing mark")
    else:
        raise AssertionError("unknown mark must raise UnknownMark")

    # later trays must not leak weights from earlier ones
    isolated = card_trays(plan, [{"V-9": 9.0}, {"S-3": 1.0}])
    if isolated[0] != {"serving": 9.0} or isolated[1] != {"shroud": 1.0}:
        raise AssertionError("cards must be independent: %r" % (isolated,))


def make_workload_plan():
    from ropewalk.plan import LayPlan
    from ropewalk.spindle import Spindle
    from ropewalk.strand import Strand

    spindles = []
    for i in range(48):
        key = "strand-%02d" % (i // 2)
        strand = Strand(key, "S" if i % 2 == 0 else "Z", 2 + (i % 5), heart=(i < 2))
        spindles.append(Spindle("M%02d" % i, strand, 3 + (i % 6)))
    return LayPlan(spindles)


def make_trays():
    trays = []
    # marks near the tail so a walk over plan.spindles does real work
    names = ["M%02d" % i for i in range(40, 48)]
    for n in range(36):
        tray = {}
        for j, name in enumerate(names):
            tray[name] = float(n + j)
        trays.append(tray)
    return trays


def count_visits(plan, trays):
    import ropewalk.spindle as spindle_mod
    from ropewalk.blend import card_trays

    observed = [0]
    original = spindle_mod.read_mark

    def wrapped(spindle):
        observed[0] += 1
        return original(spindle)

    spindle_mod.read_mark = wrapped
    try:
        cards = card_trays(plan, trays)
    finally:
        spindle_mod.read_mark = original

    if len(cards) != len(trays):
        raise AssertionError("workload returned %d cards, expected %d" % (len(cards), len(trays)))
    first = cards[0]
    if "strand-20" not in first or "strand-23" not in first:
        raise AssertionError("workload cards missing expected strand keys: %r" % (first,))
    return observed[0]


def main():
    try:
        check_functional()
    except NotImplementedError:
        fail_correctness("card_trays is not implemented")
    except Exception:
        traceback.print_exc()
        fail_correctness()

    try:
        plan = make_workload_plan()
        trays = make_trays()
        observed = count_visits(plan, trays)
    except Exception:
        traceback.print_exc()
        fail_correctness()

    print("count=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
