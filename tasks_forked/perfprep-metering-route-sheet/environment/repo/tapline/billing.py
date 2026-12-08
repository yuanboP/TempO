"""Cycle charges."""

from . import readings, registry

TARIFF = 0.0184


def cycle_charges(link, account_ids):
    """Charge line per account, plus any meters that did not answer."""
    wanted = []
    for account_id in account_ids:
        wanted.extend(registry.account_meters(account_id))
    taken = readings.snapshot(link, wanted)

    lines = {}
    for account_id in account_ids:
        units = 0
        unread = []
        for mid in registry.account_meters(account_id):
            if mid in taken:
                units += taken[mid]
            else:
                unread.append(mid)
        lines[account_id] = {
            "units": units,
            "charge": round(units * TARIFF, 2),
            "unread": unread,
        }
    return lines
