"""Views over a completed placement plan."""

from . import profiles
from . import trays as trays_mod


def capacity_rows(session, plan):
    """One row per tray: slots used, slots left."""
    book = profiles.load_book(session.store)
    used = {t.id: 0 for t in session.trays}
    for placement in plan:
        profile = book.profile(placement.clutch.breed)
        used[placement.tray] += placement.clutch.eggs + trays_mod.spacing_for(profile)
    rows = []
    for tray in session.trays:
        rows.append(
            {
                "tray": tray.id,
                "used": used[tray.id],
                "left": tray.slots - used[tray.id],
            }
        )
    return rows


def breed_summary(session, plan):
    """One row per breed present in the plan, with its shell colour."""
    book = profiles.load_book(session.store)
    totals = {}
    for placement in plan:
        breed = placement.clutch.breed
        entry = totals.setdefault(breed, {"breed": breed, "clutches": 0, "eggs": 0})
        entry["clutches"] += 1
        entry["eggs"] += placement.clutch.eggs
    rows = []
    for breed in sorted(totals):
        row = dict(totals[breed])
        row["shell"] = book.profile(breed).shell
        rows.append(row)
    return rows


def tolerance_rows(session, plan):
    """One row per placement with the drift permitted around its hatch."""
    book = profiles.load_book(session.store)
    rows = []
    for placement in plan:
        profile = book.profile(placement.clutch.breed)
        rows.append(
            {
                "clutch": placement.clutch.code,
                "tray": placement.tray,
                "drift": profile.tolerance_days,
            }
        )
    rows.sort(key=lambda r: r["clutch"])
    return rows


def heavy_frame_codes(session, plan):
    """Codes of the clutches whose breed needs spacing, in plan order."""
    book = profiles.load_book(session.store)
    codes = []
    for placement in plan:
        if book.profile(placement.clutch.breed).heavy:
            codes.append(placement.clutch.code)
    return codes
