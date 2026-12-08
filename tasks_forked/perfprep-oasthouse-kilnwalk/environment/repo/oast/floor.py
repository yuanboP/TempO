from dataclasses import dataclass

from oast.intake import take_in


@dataclass(frozen=True)
class Bay:
    floor: int
    span: int
    door: str


def spread_floors(slip_text, bays, house="main"):
    intake = take_in(slip_text, house=house)
    laid = []
    for bay in bays:
        laid.append(intake.spread(bay))
    return laid
