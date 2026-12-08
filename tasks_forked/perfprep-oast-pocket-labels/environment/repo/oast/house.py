from __future__ import annotations

from oast.bales import cut_tickets
from oast.intake import parse_intake
from oast.kiln import plan_charges
from oast.ledger import card_for
from oast.reports import daily_slate


class OastHouse:
    def __init__(self, name="East Kent"):
        self.name = name

    def intake(self, records):
        return parse_intake(records)

    def fire_kiln(self, lots):
        return plan_charges(lots)

    def press_pockets(self, lots):
        return cut_tickets(lots)

    def slate(self, lots):
        return daily_slate(lots)

    def card(self, code):
        return card_for(code)
