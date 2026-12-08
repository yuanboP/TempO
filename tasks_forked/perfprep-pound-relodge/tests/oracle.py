import sys
import traceback


def fail_correctness(detail=""):
    if detail:
        sys.stderr.write(detail + "\n")
    print("FAIL(correctness)")
    sys.exit(0)


def functional_gate():
    from waledock.desk import LockDesk
    from waledock.fixtures import dry_circular, hold_for, sample_craft, week_circular
    from waledock.types import EmptyHold, RelodgeTicket, UnknownCraft

    if not hasattr(LockDesk, "relodge_packet"):
        raise AssertionError("LockDesk.relodge_packet is missing")

    circ = week_circular()
    desk = LockDesk(circ)

    deep = sample_craft("c-deep", draft=8.10, beam=3.40, pound_id="upper")
    wide = sample_craft("c-wide", draft=6.00, beam=4.40, pound_id="upper")
    mid = sample_craft("c-mid", draft=7.80, beam=3.10, pound_id="lower")
    desk.turn_away(deep)
    desk.turn_away(wide)
    desk.turn_away(mid)

    h_deep = hold_for(deep, "h-deep", (1.00,))
    h_wide = hold_for(wide, "h-wide", (0.50,))
    h_mid = hold_for(mid, "h-mid", (2.20, 0.10))

    tickets = desk.relodge_packet([h_deep, h_wide, h_mid])
    if len(tickets) != 3:
        raise AssertionError("expected 3 tickets, got {0}".format(len(tickets)))
    if [t.hold_id for t in tickets] != ["h-deep", "h-wide", "h-mid"]:
        raise AssertionError("ticket order {0}".format([t.hold_id for t in tickets]))
    for ticket in tickets:
        if not isinstance(ticket, RelodgeTicket):
            raise AssertionError("ticket type {0}".format(type(ticket)))

    # upper sill is 7.30; deep reduces 8.10-1.00=7.10 -> clears, headroom 0.20
    if not tickets[0].clears:
        raise AssertionError("deep hold should clear")
    if abs(tickets[0].draft - 7.10) > 1e-9:
        raise AssertionError("deep reduced draft {0}".format(tickets[0].draft))
    if abs(tickets[0].headroom - 0.20) > 1e-9:
        raise AssertionError("deep headroom {0}".format(tickets[0].headroom))
    if abs(tickets[0].sill_margin - tickets[0].headroom) > 1e-9:
        raise AssertionError("sill_margin should match headroom")
    if tickets[0].craft_id != "c-deep" or tickets[0].pound_id != "upper":
        raise AssertionError("deep identity fields")

    # wide still too wide after relief
    if tickets[1].clears:
        raise AssertionError("wide hold should not clear")
    if abs(tickets[1].draft - 5.50) > 1e-9:
        raise AssertionError("wide reduced draft {0}".format(tickets[1].draft))
    if tickets[1].beam != 4.40:
        raise AssertionError("beam should be unchanged")

    # lower sill is 5.80; mid reduces 7.80-2.30=5.50 -> clears, headroom 0.30
    if not tickets[2].clears:
        raise AssertionError("mid hold should clear")
    if abs(tickets[2].draft - 5.50) > 1e-9:
        raise AssertionError("mid reduced draft {0}".format(tickets[2].draft))
    if abs(tickets[2].headroom - 0.30) > 1e-9:
        raise AssertionError("mid headroom {0}".format(tickets[2].headroom))

    try:
        desk.relodge_packet([hold_for(deep, "h-empty", ())])
        raise AssertionError("empty hold must raise EmptyHold")
    except EmptyHold:
        pass

    stranger = sample_craft("c-stranger", draft=4.0, pound_id="upper")
    try:
        desk.relodge_packet([hold_for(stranger, "h-str", (0.2,))])
        raise AssertionError("unknown craft must raise UnknownCraft")
    except UnknownCraft:
        pass

    # tickets follow the circular loaded on the desk
    dry = LockDesk(dry_circular())
    dry.turn_away(deep)
    dry_tickets = dry.relodge_packet([h_deep])
    if dry_tickets[0].clears:
        raise AssertionError("same hold must not clear on the dry circular")
    if dry_tickets[0].sill_water >= tickets[0].sill_water:
        raise AssertionError("dry sill should sit below the week sill")

    # clamp at zero
    light = sample_craft("c-light", draft=0.40, pound_id="sidearm")
    desk.turn_away(light)
    z = desk.relodge_packet([hold_for(light, "h-light", (1.50,))])[0]
    if abs(z.draft - 0.0) > 1e-9:
        raise AssertionError("draft should clamp at zero, got {0}".format(z.draft))
    if not z.clears:
        raise AssertionError("zero-draft craft on sidearm should clear")


def instrument_and_measure():
    import waledock.binding as binding

    orig = binding.bind_circular
    observed = {"n": 0}

    def wrapped(*args, **kwargs):
        observed["n"] += 1
        return orig(*args, **kwargs)

    binding.bind_circular = wrapped
    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        try:
            if getattr(mod, "bind_circular", None) is orig:
                setattr(mod, "bind_circular", wrapped)
        except Exception:
            pass

    from waledock.desk import LockDesk
    from waledock.fixtures import hold_for, sample_craft, week_circular

    circ = week_circular()
    desk = LockDesk(circ)
    holds = []
    for i in range(16):
        pound = ("upper", "lower", "sidearm")[i % 3]
        craft = sample_craft("w{0}".format(i), draft=8.0 + (i * 0.05), beam=3.2, pound_id=pound)
        desk.turn_away(craft)
        holds.append(hold_for(craft, "wh{0}".format(i), (1.2, 0.3)))
    tickets = desk.relodge_packet(holds)
    if len(tickets) != 16:
        raise AssertionError("workload expected 16 tickets")
    return observed["n"]


def main():
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())

    try:
        count = instrument_and_measure()
    except Exception:
        fail_correctness(traceback.format_exc())

    threshold = 2
    print("observed={0} threshold={1}".format(count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
