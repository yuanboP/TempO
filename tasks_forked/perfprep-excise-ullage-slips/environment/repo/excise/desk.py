"""Officer's desk: every paper for a sealed bond is issued from here."""

from excise.papers import LockSurvey, RemovalWarrant, StockLine, UllageSlip


class ExciseDesk:
    def __init__(self, bond, dip):
        self.bond = bond
        self.dip = dip

    @classmethod
    def bind(cls, bond):
        return cls(bond, bond.dip)

    def stock_line(self, cask):
        return StockLine(
            mark=cask.mark,
            spirit=cask.spirit,
            litres=cask.litres,
            location=cask.location(),
            dip=self.dip,
        )

    def slip_for(self, cask):
        return UllageSlip(
            mark=cask.mark,
            spirit=cask.spirit,
            litres=cask.litres,
            dip=self.dip,
        )

    def warrant_for(self, marks, consignee):
        known = set(self.bond.marks())
        missing = [mark for mark in marks if mark not in known]
        return RemovalWarrant(
            vault_id=self.bond.vault_id,
            quarter=self.bond.quarter,
            marks=list(marks),
            consignee=consignee,
            dip=self.dip,
            refused=missing,
        )

    def survey(self):
        return LockSurvey(
            vault_id=self.bond.vault_id,
            quarter=self.bond.quarter,
            officer=self.bond.officer,
            count=len(self.bond.casks),
            dip=self.dip,
        )
