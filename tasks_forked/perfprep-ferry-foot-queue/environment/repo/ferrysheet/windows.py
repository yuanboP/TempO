"""Counter windows that already talk to the office."""

from ferrysheet import sheet as sheet_mod
from ferrysheet.office import issue_chit


def walkup_window(office, passenger, cycle=False):
    return issue_chit(office, passenger, cycle=cycle)


def book_coach_party(office, passengers):
    sailing = sheet_mod.SailingSheet(office)
    chits = []
    for passenger in passengers:
        chit = sailing.add(passenger, cycle=False)
        if chit is not None:
            chits.append(chit)
    sheet_mod.send_to_skipper(sailing)
    return chits


def book_cycle_rack(office, passengers):
    sailing = sheet_mod.SailingSheet(office)
    chits = []
    for passenger in passengers:
        chit = sailing.add(passenger, cycle=True)
        if chit is not None:
            chits.append(chit)
    sheet_mod.send_to_skipper(sailing)
    return chits
