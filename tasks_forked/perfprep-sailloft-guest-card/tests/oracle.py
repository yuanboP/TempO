import sys
import traceback

THRESHOLD = 4
WORKLOAD = 30


def fail_correctness(detail=""):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    sys.exit(0)


def expected_tags(desk, house_card, guest_spec, panels):
    from sailloft.cards import raise_card

    house = desk.card(house_card)
    guest = raise_card(guest_spec)
    return [p.tag for p in panels if house.score(p)["mark"] != guest.score(p)["mark"]]


def make_panels():
    from sailloft.cloth import Panel

    return [
        Panel("p-prime-flax", "flax", "duck", 14.0, 52, 48, ()),
        Panel("p-mid-cotton", "cotton", "plain", 10.0, 44, 40, ("slub",)),
        Panel("p-cull-jute", "jute", "plain", 12.0, 36, 32, ("mildew", "salt")),
        Panel("p-nick-hemp", "hemp", "cross", 16.0, 50, 46, ("nick",)),
        Panel("p-salt-flax", "flax", "plain", 11.0, 46, 42, ("salt",)),
        Panel("p-clean-cotton", "cotton", "duck", 12.0, 50, 46, ()),
        Panel("p-hemp-plain", "hemp", "plain", 13.0, 42, 38, ()),
        Panel("p-jute-clean", "jute", "twill", 11.0, 40, 36, ()),
    ]


def workload_panels(n=WORKLOAD):
    from sailloft.cloth import Panel

    fibres = ("flax", "cotton", "hemp", "jute")
    weaves = ("plain", "twill", "duck", "cross")
    defects = ((), ("slub",), ("nick",), ("salt",), ("mildew",), ("mildew", "salt"))
    out = []
    for i in range(n):
        out.append(
            Panel(
                tag="w%02d" % i,
                fibre=fibres[i % 4],
                weave=weaves[i % 4],
                ounces=8.0 + (i % 12) * 0.8,
                warp_count=36 + (i % 20),
                weft_count=32 + (i % 18),
                defects=defects[i % 6],
            )
        )
    return out


def install_counter():
    import sailloft
    import sailloft.cards as cards
    import sailloft.desk as desk
    import sailloft.ops as ops

    orig = cards.raise_card
    box = {"n": 0}

    def wrapped(spec):
        box["n"] += 1
        return orig(spec)

    for mod in (cards, desk, ops, sailloft):
        if getattr(mod, "raise_card", None) is orig:
            setattr(mod, "raise_card", wrapped)
    return box


def run_functional():
    from sailloft.desk import LoftDesk
    from sailloft.house import NORTH_HOUSE, VISITOR_DRAFT, YARD_SPARE
    from sailloft.ops import preview_guest_card

    desk = LoftDesk({"north": NORTH_HOUSE, "spare": YARD_SPARE})
    panels = make_panels()

    got = preview_guest_card(desk, "north", VISITOR_DRAFT, panels)
    want = expected_tags(desk, "north", VISITOR_DRAFT, panels)
    if got != want:
        fail_correctness("preview mismatch: got %r want %r" % (got, want))

    empty = preview_guest_card(desk, "north", VISITOR_DRAFT, [])
    if empty != []:
        fail_correctness("empty panels should return []")

    same = preview_guest_card(desk, "north", NORTH_HOUSE, panels)
    if same != []:
        fail_correctness("identical guest spec should change no marks")

    names_before = desk.card_names()
    marks_before = [desk.grade("north", p)["mark"] for p in panels]
    preview_guest_card(desk, "north", VISITOR_DRAFT, panels)
    if desk.card_names() != names_before:
        fail_correctness("desk card names changed")
    marks_after = [desk.grade("north", p)["mark"] for p in panels]
    if marks_after != marks_before:
        fail_correctness("standing house marks changed")

    if want == []:
        fail_correctness("fixture visitor draft must move at least one mark")


def run_cost():
    from sailloft.desk import LoftDesk
    from sailloft.house import NORTH_HOUSE, VISITOR_DRAFT, YARD_SPARE
    from sailloft.ops import preview_guest_card

    desk = LoftDesk({"north": NORTH_HOUSE, "spare": YARD_SPARE})
    panels = workload_panels()
    want = expected_tags(desk, "north", VISITOR_DRAFT, panels)
    box = install_counter()
    got = preview_guest_card(desk, "north", VISITOR_DRAFT, panels)
    if got != want:
        fail_correctness("workload preview mismatch: got %r want %r" % (got, want))
    print("observed=%d threshold=%d" % (box["n"], THRESHOLD))
    if box["n"] <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


def main():
    try:
        run_functional()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness()
    try:
        run_cost()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness()


if __name__ == "__main__":
    main()
