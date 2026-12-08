from cordage import laying, proof
from cordage.types import HawserOrder


def fill_order(walk, order):
    if not isinstance(order, HawserOrder):
        raise TypeError("expected a HawserOrder")
    laid = []
    tickets = []
    for coil in order.coils:
        laid.append(laying.lay_hawser(walk, order.alley_id, coil))
        tickets.append(proof.proof_coil(walk, order.alley_id, coil))
    return laid, tickets


def order_held(walk, order):
    _laid, tickets = fill_order(walk, order)
    return all(ticket.held for ticket in tickets)
