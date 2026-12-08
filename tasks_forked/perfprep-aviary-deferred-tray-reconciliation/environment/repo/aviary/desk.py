"""The desk in the ringing hut, where records are dictated one at a time."""

from .schemes import SchemeError


def log_single(station, entry):
    """Take one encounter called out at the desk."""
    try:
        receipt = station.record_encounter(entry)
    except SchemeError as exc:
        ring = entry.get("ring") if isinstance(entry, dict) else None
        return {"ring": ring, "reference": None, "state": "rejected",
                "note": str(exc)}
    receipt = dict(receipt)
    receipt["note"] = ""
    return receipt


def amend_handler(entry, handler):
    """Return a copy of *entry* credited to a different handler."""
    amended = dict(entry)
    amended["handler"] = handler
    return amended


def dictate(station, ring, species, site, day, handler=""):
    """Convenience wrapper for the hut terminal's keyboard shortcut."""
    return log_single(station, {
        "ring": ring,
        "species": species,
        "site": site,
        "day": day,
        "handler": handler,
    })
