"""Tonight's manifest: who lies where."""

from .relocation import follow_relocation


def daily_manifest(harbour):
    """Return one manifest row per queued vessel, in queue order."""
    records = harbour.registry.by_id()
    rows = []
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            rows.append((vessel.call_sign, None, "holding"))
            continue
        rows.append((vessel.call_sign, berth.berth_id, berth.pier))
    return rows


def pier_load(harbour):
    """Return the number of queued vessels resolving onto each pier."""
    records = harbour.registry.by_id()
    load = {}
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            continue
        load[berth.pier] = load.get(berth.pier, 0) + 1
    return load
