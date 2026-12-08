"""The ferry office: open a sailing, issue chits, keep the boarded list."""

from ferrysheet import roster
from ferrysheet import sheet as sheet_mod
from ferrysheet.errors import Refusal


class FerryOffice:
    def __init__(self, route):
        if not roster.known_route(route):
            raise Refusal("unknown route: %s" % route)
        self.route = route
        self.boarded = set()
        self.outbox = []
        self.serial = 0


def issue_chit(office, passenger, cycle=False):
    sailing = sheet_mod.SailingSheet(office)
    chit = sailing.add(passenger, cycle=cycle)
    sheet_mod.send_to_skipper(sailing)
    return chit


def issue_sailing(office, passengers):
    sailing = sheet_mod.SailingSheet(office)
    chits = []
    for passenger in passengers:
        chit = sailing.add(passenger, cycle=False)
        if chit is not None:
            chits.append(chit)
    sheet_mod.send_to_skipper(sailing)
    return chits
