"""Intake: a delivery of eyed eggs arriving at the gate."""

from collections import namedtuple

from .facility import journal_book
from .ledger import TransferEntry

Arrival = namedtuple("Arrival", "cohort supplier count")

GATE = "GATE"


def register_arrival(ledger, facility, arrival, tank_code, operator):
    """Book one arriving delivery into ``tank_code`` and return its receipt."""
    tank = facility.tank(tank_code)
    if arrival.count > tank.headroom:
        raise ValueError("tank %s cannot hold %d more" % (tank_code, arrival.count))
    entry = TransferEntry(
        journal_book(tank.hall),
        arrival.cohort,
        GATE,
        tank_code,
        arrival.count,
        operator,
    )
    receipt = ledger.post_transfer(entry)
    tank.population += arrival.count
    if tank.cohort is None:
        tank.cohort = arrival.cohort
    return receipt
