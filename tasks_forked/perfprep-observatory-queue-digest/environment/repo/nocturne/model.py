"""The observation queue as the night assistant types it in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    ident: str
    instrument: str
    band: str
    exposure_s: int
    airmass_x100: int


def parse_queue(text):
    queue = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        ident, instrument, band, exposure, airmass = line.split(",")
        queue.append(
            Observation(
                ident.strip(),
                instrument.strip(),
                band.strip(),
                int(exposure),
                int(airmass),
            )
        )
    return queue
