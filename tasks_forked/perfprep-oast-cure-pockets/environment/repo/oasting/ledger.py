from oasting.floor import finish_floor, settle_draught
from oasting.pockets import pocket_index
from oasting.types import FloorTicket


def post_ticket(ticket, wind_from="west"):
    if not isinstance(ticket, FloorTicket):
        raise TypeError("post_ticket expects a FloorTicket")
    settle_draught(ticket.floor_id, wind_from)
    readings = finish_floor(list(ticket.pockets), ticket.floor_id, wind_from)
    by_label = pocket_index(ticket.pockets)
    rows = []
    for reading in readings:
        pocket = by_label[reading.label]
        rows.append(
            {
                "floor_id": ticket.floor_id,
                "grower": ticket.grower,
                "label": reading.label,
                "variety": reading.variety,
                "green_kg": pocket.green_kg,
                "dry_kg": reading.dry_kg,
                "moisture": reading.moisture,
            }
        )
    return rows


def tally_dry_kg(rows):
    return round(sum(row["dry_kg"] for row in rows), 3)
