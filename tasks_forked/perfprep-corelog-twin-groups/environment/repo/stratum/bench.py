"""The spectrometer bench.

The bench takes a *tray*: the lab loads cores into it, runs the panel, and gets
one profile back per core. A profile is a tuple of ``(oxide, share)`` pairs,
sorted by oxide, holding only the oxides that make up at least
:data:`TRACE_FLOOR` of the sample. Shares are rounded to three places, which is
the resolution the bench is specified to.
"""

from typing import Dict, Iterable, Tuple

#: Oxides below this share of the total are noise and are not reported.
TRACE_FLOOR = 0.01

#: Per-oxide response factors from the last calibration standard. These are a
#: property of the instrument, not of the tray.
RESPONSE = {
    "SiO2": 1.00,
    "Al2O3": 0.94,
    "Fe2O3": 1.12,
    "MgO": 0.88,
    "CaO": 1.05,
    "Na2O": 0.91,
    "K2O": 0.97,
    "TiO2": 1.20,
    "MnO": 1.08,
    "P2O5": 0.83,
}

Profile = Tuple[Tuple[str, float], ...]


def _normalise(readings: Dict[str, float]) -> Profile:
    corrected = {}
    for oxide, counts in readings.items():
        if counts <= 0:
            continue
        corrected[oxide] = counts * RESPONSE.get(oxide, 1.0)
    total = sum(corrected.values())
    if total <= 0:
        return ()
    out = []
    for oxide in sorted(corrected):
        share = round(corrected[oxide] / total, 3)
        if share >= TRACE_FLOOR:
            out.append((oxide, share))
    return tuple(out)


def run_panel(cores: Iterable) -> Dict[str, Profile]:
    """Run the panel over a tray of cores.

    Returns ``{core_id: profile}`` for every core in the tray. Loading the tray,
    purging the chamber and sweeping the standards happens per panel run, not
    per core.
    """
    tray = list(cores)
    _seat_tray(tray)
    return {core.core_id: _normalise(core.readings) for core in tray}


def _seat_tray(tray) -> None:
    """Seat every core in the carousel and purge the chamber."""
    for core in tray:
        if not core.core_id:
            raise ValueError("core with no id cannot be seated")
