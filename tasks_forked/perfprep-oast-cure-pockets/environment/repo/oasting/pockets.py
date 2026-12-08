from oasting.types import Pocket, FloorTicket
from oasting.varieties import lookup


def parse_ticket_line(line):
    # label | variety | green_kg | moisture
    parts = [p.strip() for p in line.split("|")]
    if len(parts) != 4:
        raise ValueError("ticket line must have four fields: %r" % line)
    label, variety, green, moisture = parts
    lookup(variety)
    return Pocket(
        label=label,
        variety=variety,
        green_kg=float(green),
        moisture=float(moisture),
    )


def parse_ticket(text):
    pockets = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        pockets.append(parse_ticket_line(line))
    return pockets


def make_floor_ticket(floor_id, grower, pockets):
    if not pockets:
        raise ValueError("a floor ticket needs at least one pocket")
    return FloorTicket(floor_id=floor_id, grower=grower, pockets=tuple(pockets))


def pocket_index(pockets):
    index = {}
    for pocket in pockets:
        if pocket.label in index:
            raise ValueError("duplicate pocket label: %s" % pocket.label)
        index[pocket.label] = pocket
    return index
