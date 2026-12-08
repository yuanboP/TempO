"""Stave lots as they arrive on a wagon ticket."""


class StaveLot:
    """One ticketed pile of riven or sawn staves."""

    def __init__(self, tag, species, moisture, thickness_mm, kiln_hours, rived=True):
        self.tag = tag
        self.species = species
        self.moisture = float(moisture)
        self.thickness_mm = float(thickness_mm)
        self.kiln_hours = int(kiln_hours)
        self.rived = bool(rived)

    def __repr__(self):
        kind = "rived" if self.rived else "sawn"
        return (
            "StaveLot({tag!r}, {species!r}, moisture={moisture!r}, "
            "thickness_mm={thickness_mm!r}, kiln_hours={kiln_hours!r}, {kind})"
        ).format(
            tag=self.tag,
            species=self.species,
            moisture=self.moisture,
            thickness_mm=self.thickness_mm,
            kiln_hours=self.kiln_hours,
            kind=kind,
        )

    def __eq__(self, other):
        return isinstance(other, StaveLot) and self.tag == other.tag

    def __ne__(self, other):
        return not self.__eq__(other)
