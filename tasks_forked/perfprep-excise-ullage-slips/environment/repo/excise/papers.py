"""Paper forms the warehouse issues against a sealed bond."""


class UllageSlip:
    def __init__(self, mark, spirit, litres, dip):
        self.mark = mark
        self.spirit = spirit
        self.litres = litres
        self.dip = dip


class StockLine:
    def __init__(self, mark, spirit, litres, location, dip):
        self.mark = mark
        self.spirit = spirit
        self.litres = litres
        self.location = location
        self.dip = dip


class StockBook:
    def __init__(self, vault_id, quarter, dip, lines):
        self.vault_id = vault_id
        self.quarter = quarter
        self.dip = dip
        self.lines = list(lines)

    def total_litres(self):
        return sum(line.litres for line in self.lines)


class RemovalWarrant:
    def __init__(self, vault_id, quarter, marks, consignee, dip, refused):
        self.vault_id = vault_id
        self.quarter = quarter
        self.marks = list(marks)
        self.consignee = consignee
        self.dip = dip
        self.refused = list(refused)

    def allowed(self):
        return [mark for mark in self.marks if mark not in self.refused]


class LockSurvey:
    def __init__(self, vault_id, quarter, officer, count, dip):
        self.vault_id = vault_id
        self.quarter = quarter
        self.officer = officer
        self.count = count
        self.dip = dip
