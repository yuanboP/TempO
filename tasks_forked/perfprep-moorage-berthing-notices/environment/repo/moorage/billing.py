"""Overnight moorage charges."""

from .relocation import follow_relocation

PIER_RATE = {"North": 3.1, "South": 2.4, "Careening": 1.8}
DEFAULT_RATE = 2.0


def nightly_charges(harbour):
    """Return ``call_sign -> charge`` for every queued vessel that lies alongside."""
    records = harbour.registry.by_id()
    charges = {}
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            continue
        rate = PIER_RATE.get(berth.pier, DEFAULT_RATE)
        charges[vessel.call_sign] = round(rate * max(vessel.length_m, 1.0), 2)
    return charges
