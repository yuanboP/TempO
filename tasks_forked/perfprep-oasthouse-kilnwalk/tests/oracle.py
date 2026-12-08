import traceback

GATE_SLIP = """
HOUSE south-oast
LOT   gate-lot-7
GROWER mill-croft / acre 2
VARIETY fuggle
PICKED 09-sep
ALPHA 4.2
MOISTURE in 76
FLOORS 1 2
HAIR  open-weave
CURE pale
SULPHUR off
DRAUGHT mid
POCKET 80
FINISH floor 2
NOTES early-picked
"""

WORK_SLIP = """
HOUSE north-oast
LOT   work-lot-19
GROWER fen-bank / acre 8
VARIETY goldings
PICKED 21-sep
ALPHA 5.4
MOISTURE in 82
FLOORS 1 2 3
HAIR  plain
CURE deep
SULPHUR on
DRAUGHT open
POCKET 96
FINISH floor 3
NOTES late-picked / bine-on
"""


def _stations(floors_hours):
    from oast.cards import Station

    points = {1: "close", 2: "mid", 3: "open"}
    return [
        Station(floor=floor, hour=hour, cowl_point=points[floor])
        for floor, hour in floors_hours
    ]


def functional_gate():
    from oast.cards import Card
    from oast.walk import cards_for_cure

    stations = _stations([(1, 2), (1, 5), (2, 8), (2, 11)])
    cards = cards_for_cure(GATE_SLIP, stations)
    if len(cards) != 4:
        raise AssertionError("expected 4 cards, got %s" % len(cards))
    for card in cards:
        if not isinstance(card, Card):
            raise AssertionError("expected Card, got %r" % (card,))
        if card.lot != "gate-lot-7":
            raise AssertionError("lot %r" % (card.lot,))
        if card.variety != "fuggle":
            raise AssertionError("variety %r" % (card.variety,))
        if card.moisture_in != 76:
            raise AssertionError("moisture %r" % (card.moisture_in,))
        if card.cure != "pale":
            raise AssertionError("cure %r" % (card.cure,))
    if [c.floor for c in cards] != [1, 1, 2, 2]:
        raise AssertionError("floors %r" % ([c.floor for c in cards],))
    if [c.hour for c in cards] != [2, 5, 8, 11]:
        raise AssertionError("hours %r" % ([c.hour for c in cards],))
    if [c.cowl_point for c in cards] != ["close", "close", "mid", "mid"]:
        raise AssertionError("cowl %r" % ([c.cowl_point for c in cards],))
    if [c.finishing for c in cards] != [False, False, True, True]:
        raise AssertionError("finishing %r" % ([c.finishing for c in cards],))

    empty = cards_for_cure(GATE_SLIP, [])
    if empty != []:
        raise AssertionError("empty walk should return no cards")

    other = _stations([(3, 4)])
    try:
        cards_for_cure(GATE_SLIP, other)
    except Exception:
        pass
    # floor 3 is not on the slip; a card may still be emitted with
    # finishing False, or the house may refuse it. Either is accepted
    # so long as a booked finishing floor stays marked finishing.
    again = cards_for_cure(GATE_SLIP, _stations([(2, 1)]))
    if not again or not again[0].finishing:
        raise AssertionError("finish floor lost its flag")


def _patch_scan():
    import oast.desk as desk_mod
    import oast.scan as scan_mod
    import oast.slip as slip_mod
    import oast.walk as walk_mod

    orig = scan_mod.scan_slip
    box = {"n": 0}

    def wrapped(text, *a, **k):
        box["n"] += 1
        return orig(text, *a, **k)

    scan_mod.scan_slip = wrapped
    for mod in (slip_mod, desk_mod, walk_mod):
        if getattr(mod, "scan_slip", None) is orig:
            setattr(mod, "scan_slip", wrapped)
    return box


def main():
    try:
        functional_gate()
    except Exception:
        traceback.print_exc()
        print("FAIL(correctness)")
        return 1

    box = _patch_scan()
    from oast.walk import cards_for_cure

    stations = _stations(
        [
            (1, 1),
            (1, 2),
            (1, 3),
            (1, 4),
            (2, 5),
            (2, 6),
            (2, 7),
            (2, 8),
            (3, 9),
            (3, 10),
            (3, 11),
            (1, 12),
            (2, 13),
            (3, 14),
            (1, 15),
            (2, 16),
        ]
    )
    cards = cards_for_cure(WORK_SLIP, stations)
    if len(cards) != len(stations):
        print("FAIL(correctness)")
        return 1
    if any(c.lot != "work-lot-19" for c in cards):
        print("FAIL(correctness)")
        return 1

    observed = box["n"]
    threshold = 3
    print("observed=%s threshold=%s" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
