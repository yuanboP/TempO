"""Nursery intake forms."""

from .lookup import variety_record


def accept_intake(session, form):
    """Vet a single nursery intake form against the catalogue."""
    code = form.get("variety")
    try:
        record = variety_record(session, code)
    except KeyError:
        return {"accepted": False, "reason": "variety not in catalogue"}
    if int(form.get("trees", 0)) <= 0:
        return {"accepted": False, "reason": "tree count must be positive"}
    return {
        "accepted": True,
        "variety": record.code,
        "pollen_group": record.pollen_group,
        "trees": int(form["trees"]),
    }
