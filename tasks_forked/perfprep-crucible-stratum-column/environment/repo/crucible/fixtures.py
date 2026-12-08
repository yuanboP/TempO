"""Deterministic dockets used by the tests and the bench demos."""

from .models import Batch, Specimen

_ALLOYS = ("ni718", "ti64", "al7075", "ss316", "ni625", "cu101", "zz000", "ti5553")
_FURNACES = ("f1", "f2", "f3", "f4", "f5")


def demo_batch(count, docket="D-0001"):
    specimens = []
    for i in range(count):
        specimens.append(
            Specimen(
                tag="S%05d" % i,
                alloy=_ALLOYS[(i * 5) % len(_ALLOYS)],
                furnace=_FURNACES[(i * 3) % len(_FURNACES)],
                mass_g=round(4.0 + ((i * 37) % 900) * 0.75, 3),
                drawn_shift=(i * 2) % 5,
            )
        )
    return Batch(docket, specimens)


def ragged_batch():
    """A short docket that exercises the fallback branches of every axis."""
    return Batch(
        "D-RAGGED",
        [
            Specimen("R001", "ni718", "f1", 10.0, 0),
            Specimen("R002", " NI718 ", "F1", 24.999, 0),
            Specimen("R003", "zz000", "f2", 120.0, 9),
            Specimen("R004", "ti64", "f2", 400.0, 3),
            Specimen("R005", "ti64", "f3", 400.001, 2),
        ],
    )
