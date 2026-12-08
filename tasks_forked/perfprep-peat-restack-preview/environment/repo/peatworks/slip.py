class Slip:
    """An intake slip naming the brand a restack should honour."""

    def __init__(self, slip_no, brand, cut_week=0, bank=""):
        self.slip_no = slip_no
        self.brand = brand
        self.cut_week = cut_week
        self.bank = bank

    def __repr__(self):
        return "Slip(slip_no=%r, brand=%r)" % (self.slip_no, self.brand)
