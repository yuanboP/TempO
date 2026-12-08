class Sod:
    """A cut sod sitting in a clamp, identified by its iron brand."""

    def __init__(self, cut_week, bank, iron):
        self.cut_week = cut_week
        self.bank = bank
        self._iron = iron

    def iron_brand(self):
        return self._iron

    def __repr__(self):
        return "Sod(cut_week=%r, bank=%r, iron=%r)" % (
            self.cut_week,
            self.bank,
            self._iron,
        )
