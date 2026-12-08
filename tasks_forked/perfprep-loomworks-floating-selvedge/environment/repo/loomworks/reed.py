"""Reed and sley: how warp ends are grouped into dents."""


class Reed:
    def __init__(self, dents_per_inch, ends_per_dent=2):
        if dents_per_inch <= 0:
            raise ValueError("dents_per_inch must be positive")
        if ends_per_dent <= 0:
            raise ValueError("ends_per_dent must be positive")
        self.dents_per_inch = dents_per_inch
        self.ends_per_dent = ends_per_dent

    def sett(self):
        return self.dents_per_inch * self.ends_per_dent

    def width(self, ends):
        return ends / float(self.sett())

    def dents(self, ends):
        return -(-ends // self.ends_per_dent)

    def __repr__(self):
        return "<Reed %d dpi, %d ends/dent>" % (
            self.dents_per_inch, self.ends_per_dent)
