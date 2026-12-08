from oastworks.clerk import FloorClerk


def press_pockets(tray, tickets):
    clerk = FloorClerk(tray)
    pockets = []
    for ticket in tickets:
        poke = clerk.claim(ticket.tally)
        if poke is None:
            continue
        pockets.append(
            {
                "brewery": ticket.brewery,
                "pocket_no": ticket.pocket_no,
                "tally": ticket.tally,
                "variety": poke.variety,
                "kg": poke.kg,
                "poke": poke,
            }
        )
    return pockets


def weigh_out(tray, tallies):
    clerk = FloorClerk(tray)
    total = 0.0
    missing = []
    for mark in tallies:
        poke = clerk.claim(mark)
        if poke is None:
            missing.append(mark)
            continue
        total += poke.kg
    return total, missing
