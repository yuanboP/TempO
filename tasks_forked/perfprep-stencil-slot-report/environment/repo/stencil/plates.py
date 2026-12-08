"""The plates the label desk ships with."""

PLATES = {
    "bay_tag": (
        "BAY {bay}  LOT {lot|--}\n"
        "[when hazmat]HAZMAT {un_code|UN0000}\n[/when]"
        "handler {handler|unassigned}"
    ),
    "pick_slip": (
        "PICK SLIP {slip_no}\n"
        "route {route|direct}\n"
        "[each cartons]  {carton_id} x{qty|1}[when chilled] COLD[/when]\n[/each]"
        "total {total_qty|0}"
    ),
    "return_note": (
        "RETURN {rma}\n"
        "from {shipper}\n"
        "[when inspected]checked by {inspector}\n[/when]"
        "[each faults]  fault {code}: {note|no note}\n[/each]"
    ),
    "blank_card": "-- spare card --\n",
}
