"""A suit is a cloth plus an ordered list of panels and the loft allowances."""


class Suit:
    """Collect panels onto a bolt. Each change returns a new suit."""

    def __init__(self, cloth, seam_mm=12, tabling_mm=25, panels=None):
        if seam_mm < 0 or tabling_mm < 0:
            raise ValueError("allowances must be non-negative")
        self.cloth = cloth
        self.seam_mm = int(seam_mm)
        self.tabling_mm = int(tabling_mm)
        self._panels = list(panels or ())

    def add(self, panel):
        return Suit(
            self.cloth,
            seam_mm=self.seam_mm,
            tabling_mm=self.tabling_mm,
            panels=self._panels + [panel],
        )

    def narrow(self, index):
        """Suit containing only the panel at *index*, same cloth and allowances."""
        if index < 0 or index >= len(self._panels):
            raise IndexError("panel index out of range")
        return Suit(
            self.cloth,
            seam_mm=self.seam_mm,
            tabling_mm=self.tabling_mm,
            panels=[self._panels[index]],
        )

    def panels(self):
        return tuple(self._panels)

    def panel(self, index):
        return self._panels[index]

    def stamp(self):
        return (
            self.cloth.id,
            self.cloth.width_mm,
            self.cloth.grams_per_m2,
            self.seam_mm,
            self.tabling_mm,
            tuple(
                (p.name, p.luff_mm, p.leech_mm, p.foot_mm, tuple(sorted(p.joins)))
                for p in self._panels
            ),
        )

    def __len__(self):
        return len(self._panels)

    def __iter__(self):
        return iter(self._panels)

    def __repr__(self):
        names = ", ".join(p.name for p in self._panels) or "empty"
        return "Suit(%s; %s)" % (self.cloth.id, names)
