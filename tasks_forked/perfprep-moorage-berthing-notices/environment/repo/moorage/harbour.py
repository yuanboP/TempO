"""The harbour object and the booking desk."""

from dataclasses import dataclass

from .registry import BerthRegistry
from .relocation import follow_relocation


class UnknownBerth(LookupError):
    """Raised when a berth id does not resolve to a live berth."""


@dataclass(frozen=True)
class Vessel:
    """A vessel waiting in the arrival queue."""

    call_sign: str
    berth_id: str
    draft_m: float
    length_m: float = 0.0


class Harbour:
    """Everything the marina knows about tonight."""

    def __init__(self, feed, queue=(), tide_m=0.0):
        self.feed = feed
        self.registry = BerthRegistry(feed)
        self.queue = list(queue)
        self.tide_m = float(tide_m)

    def enqueue(self, vessel):
        self.queue.append(vessel)
        return vessel

    def confirm_booking(self, vessel):
        """Confirm a single booking taken at the desk."""
        record = resolve_berth(self, vessel.berth_id)
        if record.out_of_service:
            raise UnknownBerth(vessel.berth_id)
        return record.berth_id


def resolve_berth(harbour, berth_id):
    """Return the live berth record ``berth_id`` resolves to."""
    records = {}
    for record in harbour.feed.fetch_all():
        records[record.berth_id] = record
    resolved = follow_relocation(records, berth_id)
    if resolved is None:
        raise UnknownBerth(berth_id)
    return resolved
