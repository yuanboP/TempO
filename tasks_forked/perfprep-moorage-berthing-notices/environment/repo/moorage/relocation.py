"""Relocation pointers.

The harbour master never deletes a berth row.  When a berth is taken out of
use the row stays and gains a ``relocated_to`` pointer at the berth that took
over its bookings; pointers may chain.
"""


def follow_relocation(records, berth_id):
    """Walk relocation pointers from ``berth_id`` and return the final record.

    ``records`` maps berth id to :class:`~moorage.feed.BerthRecord`.  Returns
    ``None`` when the chain leaves the table or loops back on itself.
    """
    seen = set()
    current = berth_id
    while current is not None and current not in seen:
        seen.add(current)
        record = records.get(current)
        if record is None:
            return None
        if record.relocated_to is None:
            return record
        current = record.relocated_to
    return None


def relocation_chain(records, berth_id):
    """Return the list of berth ids visited while resolving ``berth_id``."""
    chain = []
    current = berth_id
    while current is not None and current not in chain:
        chain.append(current)
        record = records.get(current)
        if record is None or record.relocated_to is None:
            break
        current = record.relocated_to
    return chain
