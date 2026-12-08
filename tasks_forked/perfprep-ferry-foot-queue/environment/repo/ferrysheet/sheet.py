"""A sailing sheet holds chits until it is handed to the skipper."""

from ferrysheet import roster
from ferrysheet.errors import Refusal
from ferrysheet.passenger import Chit


class SailingSheet:
    def __init__(self, office):
        self.office = office
        self.chits = []
        self.sent = False

    def add(self, passenger, cycle=False):
        name = passenger.name
        if name is None or not str(name).strip():
            raise Refusal("blank passenger name")
        name = str(name).strip()
        fare = roster.fare_for(passenger.fare_class)
        if cycle:
            fare += roster.CYCLE_SUPPLEMENT
        if name in self.office.boarded:
            return None
        chit = Chit(
            name=name,
            fare=fare,
            cycle=bool(cycle),
            route=self.office.route,
        )
        self.office.boarded.add(name)
        self.chits.append(chit)
        return chit


def send_to_skipper(sailing):
    office = sailing.office
    office.serial += 1
    receipt = {
        "serial": office.serial,
        "route": office.route,
        "chits": list(sailing.chits),
    }
    office.outbox.append(receipt)
    sailing.sent = True
    return receipt
