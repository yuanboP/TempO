from dataclasses import dataclass


@dataclass(frozen=True)
class CaskOrder:
    gallons: int
    stave_species: str
    char_level: int
    hoop_count: int
    heading_mm: int
    bilge_swell: float

    def fingerprint(self):
        return (
            self.gallons,
            self.stave_species,
            self.char_level,
            self.hoop_count,
            self.heading_mm,
            round(self.bilge_swell, 4),
        )
