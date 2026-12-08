from dataclasses import dataclass

from ropewalk.table import LaySpec
from ropewalk.yarns import Yarn


@dataclass(frozen=True)
class Coil:
    purpose: str
    length_m: float
    yarns: tuple
    specs: tuple
    mass_g: float


@dataclass(frozen=True)
class TicketLine:
    yarn: Yarn
    spec: LaySpec
    note: str


@dataclass
class CoilTicket:
    entries: list


def read_lay(yarn, card):
    return card.spec_for(yarn)


def ticket_note(yarn, spec):
    return (
        f"{yarn.fiber} {yarn.tex}tex {yarn.twist} "
        f"laid {spec.strand_count}x @ {spec.twists_per_m:.1f}/m "
        f"pitch {spec.pitch_mm:.1f}mm {spec.wax}"
    )


def form_coil(yarns, specs, length_m, purpose):
    yarns = tuple(yarns)
    specs = tuple(specs)
    if len(yarns) != len(specs):
        raise ValueError("yarns and specs must be the same length")
    length_m = float(length_m)
    if length_m <= 0:
        raise ValueError("length_m must be positive")
    # tex is grams per kilometre
    mass_g = sum(y.tex * length_m / 1000.0 for y in yarns)
    return Coil(purpose, length_m, yarns, specs, mass_g)
