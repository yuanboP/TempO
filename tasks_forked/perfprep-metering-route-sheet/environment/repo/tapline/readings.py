"""Index readings taken off the concentrator."""

from . import transport


def snapshot(link, meter_ids):
    """Current index for each of ``meter_ids`` that answered.

    Meters that stay silent are simply absent from the returned mapping.
    """
    frames = [transport.Frame("IDX", mid) for mid in meter_ids]
    taken = {}
    for reply in link.poll(frames):
        if reply.ok:
            taken[reply.target] = reply.value
    return taken


def value_for(link, meter_id):
    """Current index for one meter, or ``None`` if it stayed silent."""
    return snapshot(link, [meter_id]).get(meter_id)


def spread(taken):
    """Highest minus lowest index in a snapshot, or ``None`` if it is empty."""
    if not taken:
        return None
    values = list(taken.values())
    return max(values) - min(values)
